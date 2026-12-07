# -*- coding: utf-8 -*-
# Copyright (c) 2025, BrainWise and contributors
# For license information, please see license.txt

"""POS Cash Disbursement API.

Phase 3 / security point 4 keeps every accounting decision on the server:
- the opening shift is the authority for profile/company/cashier;
- cash disbursement must be enabled in POS Settings;
- the cash Mode of Payment must belong to the POS Profile and be enabled;
- its Cash GL account is resolved from Mode of Payment Account;
- the debit account comes only from POS Settings and cannot be overridden;
- both GL accounts are validated as active leaf accounts in the same company.
"""

import frappe
from frappe import _
from frappe.utils import cint, cstr, flt, nowdate

from pos_next.api.payment_security import resolve_pos_payment_account
from pos_next.api.security import (
    require_company_access,
    require_pos_profile_access,
    require_shift_access,
    user_has_pos_profile_access,
)

# Marker prefix used in user_remark to identify POS disbursement entries
_MARKER = "pos_cash_disbursement"


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _get_disbursement_settings(pos_profile):
    """Return trusted cash-disbursement configuration from the POS Profile.

    Cash-disbursement control now lives entirely on the POS Profile
    (``mu_allow_cash_expense`` / ``mu_cash_expense_account`` / ``mu_cash_expense_limit``);
    the legacy POS Settings fields were retired in the settings audit.
    """
    profile = frappe.db.get_value(
        "POS Profile", pos_profile,
        ["mu_allow_cash_expense", "mu_cash_expense_limit", "mu_cash_expense_account"],
        as_dict=True,
    )
    if not profile or not cint(profile.mu_allow_cash_expense):
        frappe.throw(
            _("Cash disbursement is not allowed for this POS Profile."),
            frappe.PermissionError,
        )
    if not profile.mu_cash_expense_account:
        frappe.throw(
            _("Configure the cash expense account in the POS Profile first."),
            title=_("Missing Disbursement Account"),
        )
    return profile


def _get_cash_mode(pos_profile):
    """Return the profile's trusted cash Mode of Payment.

    Prefer `posa_cash_mode_of_payment` when enabled (and present on the profile),
    otherwise pick the first enabled Cash payment method on the POS Profile.
    """
    configured = frappe.db.get_value("POS Profile", pos_profile, "posa_cash_mode_of_payment")
    payment_methods = frappe.get_all(
        "POS Payment Method",
        filters={"parent": pos_profile, "parenttype": "POS Profile"},
        fields=["mode_of_payment"],
        order_by="idx asc",
    )
    profile_modes = [r.mode_of_payment for r in payment_methods if r.mode_of_payment]

    if configured and configured in profile_modes:
        if cint(frappe.db.get_value("Mode of Payment", configured, "enabled")):
            return configured

    for mode_name in profile_modes:
        mode = frappe.db.get_value(
            "Mode of Payment",
            mode_name,
            ["enabled", "type"],
            as_dict=True,
        )
        if mode and cint(mode.enabled) and mode.type == "Cash":
            return mode_name

    if configured and cint(frappe.db.get_value("Mode of Payment", configured, "enabled")):
        return configured

    # Fallback: check if any enabled profile payment method maps to a Cash GL account
    company = frappe.db.get_value("POS Profile", pos_profile, "company")
    for mode_name in profile_modes:
        if not cint(frappe.db.get_value("Mode of Payment", mode_name, "enabled")):
            continue
        acct = frappe.db.get_value(
            "Mode of Payment Account",
            {"parent": mode_name, "company": company},
            "default_account",
        )
        if acct and frappe.db.get_value("Account", acct, "account_type") == "Cash":
            return mode_name

    frappe.throw(
        _("No enabled Cash Mode of Payment is configured for this POS Profile."),
        frappe.ValidationError,
    )


def _get_cash_account(pos_profile, company):
    """Return and validate the Cash GL account used by the current POS Profile."""
    cash_mode = _get_cash_mode(pos_profile)
    in_profile_methods = frappe.db.exists(
        "POS Payment Method",
        {"parent": pos_profile, "parenttype": "POS Profile", "mode_of_payment": cash_mode},
    )
    if in_profile_methods:
        details = resolve_pos_payment_account(
            pos_profile,
            cash_mode,
            company=company,
            allow_wallet=False,
            required_mode_type=None,
            required_account_types={"Cash", "Bank", "", None},
        )
        return details.account, cash_mode

    # Explicitly configured posa_cash_mode_of_payment outside the payments table
    account_name = frappe.db.get_value(
        "Mode of Payment Account",
        {"parent": cash_mode, "company": company},
        "default_account",
    )
    if not account_name:
        frappe.throw(
            _("Mode of Payment {0} has no account configured for company {1}.").format(
                cash_mode, company
            ),
            frappe.ValidationError,
        )
    acct = frappe.db.get_value(
        "Account",
        account_name,
        ["name", "company", "is_group", "disabled", "account_type"],
        as_dict=True,
    )
    if (
        not acct
        or acct.company != company
        or cint(acct.is_group)
        or cint(acct.disabled)
        or acct.account_type in {"Receivable", "Payable"}
    ):
        frappe.throw(
            _("The account configured for Mode of Payment {0} is invalid for company {1}.").format(
                cash_mode, company
            ),
            frappe.ValidationError,
        )
    return acct.name, cash_mode


def _validate_disbursement_account(account_name, company, cash_account=None):
    """Validate the server-configured debit account for a cash disbursement.

    The dialog does not collect Party details, so Receivable/Payable accounts are
    rejected. Active leaf Expense, Asset (e.g. Petty Cash / Custody), or Liability
    accounts in the same company (other than the drawer's own cash account) are allowed.
    """
    account = frappe.db.get_value(
        "Account",
        account_name,
        ["name", "company", "account_type", "root_type", "is_group", "disabled"],
        as_dict=True,
    )
    if (
        not account
        or account.company != company
        or cint(account.is_group)
        or cint(account.disabled)
    ):
        frappe.throw(
            _("Invalid cash disbursement account for this company (must be an active non-group account)."),
            frappe.PermissionError,
        )

    if account.name == cash_account:
        frappe.throw(
            _("Cash disbursement debit account cannot be the same as the POS cash account."),
            frappe.ValidationError,
        )

    if account.root_type not in {"Asset", "Expense", "Liability"}:
        frappe.throw(
            _("Cash Disbursement Account must be an Expense, Asset, or Liability account."),
            frappe.ValidationError,
        )

    if account.account_type in {"Receivable", "Payable"}:
        frappe.throw(
            _("Cash Disbursement Account cannot be a Receivable or Payable account because it requires a Party."),
            frappe.ValidationError,
        )

    return account


def _get_disbursement_account(pos_profile, company, cash_account=None):
    """Return the trusted debit account from the POS Profile."""
    profile = _get_disbursement_settings(pos_profile)
    account_name = profile.mu_cash_expense_account
    _validate_disbursement_account(account_name, company, cash_account=cash_account)
    return account_name


def _available_cash(shift_name, pos_profile, company):
    """Physical cash currently in the drawer for an OPEN shift.

    opening float + cash collected on invoices + cash received via Payment
    Entries - change given back to customers - cash already disbursed. This
    mirrors the cash math the closing screen uses, so the disbursement guard
    matches exactly what the cashier will have to reconcile at close.
    """
    cash_mode = _get_cash_mode(pos_profile)

    opening = frappe.db.sql(
        """select coalesce(sum(amount), 0)
           from `tabPOS Opening Shift Detail`
           where parent = %s and mode_of_payment = %s""",
        (shift_name, cash_mode),
    )[0][0]

    inv_cash = frappe.db.sql(
        """select coalesce(sum(sip.amount), 0)
           from `tabSales Invoice Payment` sip
           join `tabSales Invoice` si on si.name = sip.parent
           where si.docstatus = 1
             and si.posa_pos_opening_shift = %s
             and sip.mode_of_payment = %s""",
        (shift_name, cash_mode),
    )[0][0]

    change_back = frappe.db.sql(
        """select coalesce(sum(change_amount), 0)
           from `tabSales Invoice`
           where docstatus = 1 and posa_pos_opening_shift = %s""",
        (shift_name,),
    )[0][0]

    pe_cash = frappe.db.sql(
        """select coalesce(sum(paid_amount), 0)
           from `tabPayment Entry`
           where docstatus = 1 and payment_type = 'Receive'
             and reference_no = %s and mode_of_payment = %s""",
        (shift_name, cash_mode),
    )[0][0]

    disbursed = frappe.db.sql(
        """select coalesce(sum(total_debit), 0)
           from `tabJournal Entry`
           where docstatus = 1 and user_remark like %s""",
        (f"{_MARKER}|{shift_name}|%",),
    )[0][0]

    return flt(opening) + flt(inv_cash) + flt(pe_cash) - flt(change_back) - flt(disbursed)


@frappe.whitelist()
def get_available_cash(shift_name):
    """Public: cash currently available in the drawer for the open shift.

    The dialog uses this to show the balance and warn/block before the cashier
    even presses confirm.
    """
    if not shift_name:
        return 0.0
    shift = require_shift_access(shift_name, require_open=True)
    return flt(_available_cash(shift.name, shift.pos_profile, shift.company))


def _cash_otp_settings(pos_profile):
    """Return the cash-disbursement OTP config from the POS Profile.

    Newer custom fields; read each defensively so a site whose columns have not
    been migrated yet simply behaves as "OTP off" instead of raising.
    """
    cfg = frappe._dict({"enabled": 0, "mobile": None})
    try:
        cfg["enabled"] = cint(frappe.db.get_value("POS Profile", pos_profile, "mu_cash_otp_enabled"))
    except Exception:
        cfg["enabled"] = 0
    try:
        cfg["mobile"] = frappe.db.get_value("POS Profile", pos_profile, "mu_cash_otp_mobile")
    except Exception:
        cfg["mobile"] = None
    try:
        cfg["templates"] = frappe.db.get_value("POS Profile", pos_profile, "mu_otp_message_templates")
    except Exception:
        cfg["templates"] = None
    return cfg


def _remark(shift_name, reason):
    return f"{_MARKER}|{shift_name}|{reason}"


def _parse_remark(remark):
    parts = cstr(remark).split("|", 2)
    if len(parts) < 3 or parts[0] != _MARKER:
        return None, None
    reason = parts[2]
    if "|REQ:" in reason:
        reason = reason.split("|REQ:", 1)[0]
    return parts[1], reason


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------


@frappe.whitelist()
def create_cash_disbursement(
    shift_name,
    amount,
    reason,
    pos_profile=None,
    company=None,
    disbursement_account=None,
    request_id=None,
    otp_code=None,
):
    """Create a Journal Entry recording cash paid out from the active POS shift.

    When OTP protection is enabled for the profile, the first call (no
    ``otp_code``) sends a code to the configured SUPERVISOR/branch-manager
    WhatsApp number and returns ``{"otp_required": True, ...}`` without paying
    out; the second call carries the code, which is verified before the Journal
    Entry is created.
    """
    amount = flt(amount)
    if amount <= 0:
        frappe.throw(_("Disbursement amount must be greater than zero."))

    reason = cstr(reason).strip()
    if not reason:
        frappe.throw(_("Please provide a reason for the cash disbursement."))
    reason = reason[:500]

    if not shift_name:
        frappe.throw(_("No active POS shift found."))

    # The database shift is authoritative; client profile/company are only
    # consistency checks and may be omitted by newer clients.
    shift = require_shift_access(
        shift_name,
        pos_profile=pos_profile,
        company=company,
        require_open=True,
    )
    pos_profile = shift.pos_profile
    company = shift.company

    # Serialize mutations for one shift so a double click / retry cannot create
    # two Journal Entries before either response reaches the browser.
    opening = frappe.qb.DocType("POS Opening Shift")
    (
        frappe.qb.from_(opening)
        .select(opening.name)
        .where(opening.name == shift_name)
        .for_update()
        .run()
    )

    request_id = cstr(request_id or "").strip()[:140]
    request_marker = f"|REQ:{request_id}" if request_id else ""
    if request_id:
        existing = frappe.get_all(
            "Journal Entry",
            filters={
                "docstatus": 1,
                "company": company,
                "cheque_no": shift_name,
                "user_remark": ["like", f"%|REQ:{request_id}%"],
            },
            fields=["name", "posting_date", "user_remark"],
            limit=1,
        )
        if existing:
            _ignored_shift, existing_reason = _parse_remark(existing[0].user_remark)
            return {
                "name": existing[0].name,
                "amount": flt(amount),
                "reason": existing_reason or reason,
                "posting_date": existing[0].posting_date,
                "already_processed": True,
                "request_id": request_id,
            }

    # Both global and branch-level feature flags must authorize the movement.
    branch = frappe.db.get_value(
        "POS Profile", pos_profile,
        ["mu_cash_expense_limit", "mu_cash_expense_account"], as_dict=True,
    )
    branch_limit = flt(branch.mu_cash_expense_limit)
    if branch_limit > 0 and amount > branch_limit:
        frappe.throw(
            _("Disbursement amount {0} exceeds the allowed limit {1} for this POS Profile.").format(amount, branch_limit),
            frappe.PermissionError,
        )

    # Never pay out more cash than is physically in the drawer. If the drawer is
    # empty (e.g. opening float was zero and no cash sale has happened yet) no
    # disbursement is allowed at all.
    available = _available_cash(shift_name, pos_profile, company)
    if available <= 0:
        frappe.throw(
            _("No cash currently in drawer; cash disbursement cannot be processed."),
            frappe.ValidationError,
        )
    if amount > available:
        frappe.throw(
            _("The requested disbursement amount ({0}) is greater than available cash in drawer ({1}).").format(
                frappe.utils.fmt_money(amount, currency=frappe.get_cached_value("Company", company, "default_currency")),
                frappe.utils.fmt_money(available, currency=frappe.get_cached_value("Company", company, "default_currency")),
            ),
            frappe.ValidationError,
        )

    _get_disbursement_settings(pos_profile)
    cash_account, cash_mode = _get_cash_account(pos_profile, company)
    configured_debit_account = _get_disbursement_account(
        pos_profile,
        company,
        cash_account=cash_account,
    )

    if disbursement_account and disbursement_account != configured_debit_account:
        frappe.throw(
            _("Cash disbursement account cannot be overridden from POS."),
            frappe.PermissionError,
        )
    debit_account = configured_debit_account

    # WhatsApp OTP gate (sent to the SUPERVISOR / branch-manager number from the
    # POS Profile). Everything above has passed, so a code is only sent for a
    # disbursement that would otherwise go through. First call (no code) sends
    # and returns otp_required; second call carries the code and is verified.
    otp_cfg = _cash_otp_settings(pos_profile)
    if cint(otp_cfg.get("enabled")):
        from pos_next.api import otp
        otp_ref = cstr(shift_name)
        if not otp_code:
            return otp.generate_and_send(
                "cash_disbursement", otp_ref, otp_cfg.get("mobile"),
                label=_("Cash Disbursement"), digits=4,
                templates=otp_cfg.get("templates"),
            )
        otp.verify("cash_disbursement", otp_ref, otp_code)

    # Resolve cost center and accounting dimensions from POS Profile (falling back to Company)
    profile_doc = frappe.get_cached_doc("POS Profile", pos_profile)
    cost_center = profile_doc.get("cost_center") or frappe.get_cached_value("Company", company, "cost_center")

    dimension_values = {}
    try:
        from erpnext.accounts.doctype.accounting_dimension.accounting_dimension import (
            get_accounting_dimensions,
        )
        for dim_field in get_accounting_dimensions() or []:
            val = profile_doc.get(dim_field)
            if val:
                dimension_values[dim_field] = val
    except Exception:
        if hasattr(profile_doc, "branch") and profile_doc.get("branch"):
            dimension_values["branch"] = profile_doc.get("branch")

    je = frappe.new_doc("Journal Entry")
    je.voucher_type = "Cash Entry"
    je.company = company
    je.posting_date = nowdate()
    je.user_remark = _remark(shift_name, reason) + request_marker
    je.cheque_no = shift_name
    je.cheque_date = nowdate()

    debit_row = {
        "account": debit_account,
        "debit_in_account_currency": amount,
        "credit_in_account_currency": 0,
        "cost_center": cost_center,
        "user_remark": reason,
    }
    debit_row.update(dimension_values)
    je.append("accounts", debit_row)

    credit_row = {
        "account": cash_account,
        "debit_in_account_currency": 0,
        "credit_in_account_currency": amount,
        "cost_center": cost_center,
        "user_remark": reason,
    }
    credit_row.update(dimension_values)
    je.append("accounts", credit_row)

    try:
        # Note: Document.insert(ignore_permissions=True) resets self.flags.ignore_permissions
        # to False before returning in Frappe v15, so re-assert ignore_permissions before submit()
        # and enable ignore_account_permission for restricted cashier roles.
        prev_ignore_acct = getattr(frappe.flags, "ignore_account_permission", False)
        frappe.flags.ignore_account_permission = True
        je.flags.ignore_permissions = True
        try:
            je.insert(ignore_permissions=True)
            je.flags.ignore_permissions = True
            je.submit()
        finally:
            frappe.flags.ignore_account_permission = prev_ignore_acct
            je.flags.ignore_permissions = False
    except frappe.exceptions.ValidationError as e:
        err_msg = str(e).lower()
        if "party" in err_msg or "الطرف" in err_msg or "نوع الطرف" in err_msg:
            frappe.throw(
                _(
                    "The configured Disbursement Account requires a Party. "
                    "Please use a non-party Asset or Expense account in POS Settings."
                ),
                title=_("Invalid Account Configuration"),
            )
        raise

    frappe.logger().info(
        "POS Cash Disbursement: %s | shift=%s | profile=%s | cash_mode=%s | amount=%s",
        je.name,
        shift_name,
        pos_profile,
        cash_mode,
        amount,
    )

    return {
        "name": je.name,
        "amount": amount,
        "reason": reason,
        "already_processed": False,
        "request_id": request_id or None,
        "journal_entry": je.name,
        "posting_date": je.posting_date,
        "mode_of_payment": cash_mode,
    }


@frappe.whitelist()
def get_shift_disbursements(shift_name):
    """Return submitted disbursements linked to an authorized POS shift."""
    require_shift_access(shift_name, require_open=False)
    marker_prefix = f"{_MARKER}|{shift_name}|%"

    rows = frappe.db.sql(
        """
        SELECT name, posting_date, user_remark, total_debit AS amount
        FROM `tabJournal Entry`
        WHERE user_remark LIKE %s
          AND docstatus = 1
        ORDER BY creation ASC
        """,
        (marker_prefix,),
        as_dict=True,
    )

    result = []
    for row in rows:
        _, reason = _parse_remark(row.user_remark)
        result.append(
            {
                "name": row.name,
                "posting_date": str(row.posting_date),
                "amount": flt(row.amount),
                "reason": reason or "",
            }
        )
    return result


@frappe.whitelist()
def cancel_disbursement(journal_entry_name):
    """Cancel a POS cash-disbursement Journal Entry while its shift is open."""
    je = frappe.get_doc("Journal Entry", journal_entry_name)
    if je.docstatus != 1:
        frappe.throw(_("This disbursement entry is not submitted and cannot be cancelled."))

    shift_name, _ignored_reason = _parse_remark(je.user_remark or "")
    if not shift_name:
        frappe.throw(
            _("This Journal Entry is not a POS cash disbursement."),
            frappe.PermissionError,
        )

    shift = require_shift_access(shift_name, require_open=True)
    if (
        je.company != shift.company
        or je.cheque_no != shift.name
        or je.voucher_type != "Cash Entry"
    ):
        frappe.throw(
            _("This Journal Entry is not a valid disbursement for the current POS shift."),
            frappe.PermissionError,
        )

    prev_ignore_acct = getattr(frappe.flags, "ignore_account_permission", False)
    frappe.flags.ignore_account_permission = True
    je.flags.ignore_permissions = True
    try:
        je.cancel()
    finally:
        frappe.flags.ignore_account_permission = prev_ignore_acct
        je.flags.ignore_permissions = False
    return {"status": "cancelled", "name": journal_entry_name}


@frappe.whitelist()
def get_disbursement_accounts(company=None, pos_profile=None):
    """Return only server-configured disbursement accounts visible to this user.

    Older clients may call this endpoint by company. Newer clients should pass
    ``pos_profile``. Unlike the previous implementation this never exposes the
    company's whole chart of accounts to a cashier.
    """
    profiles = []

    if pos_profile:
        profile = require_pos_profile_access(pos_profile, company=company)
        company = profile.company
        profiles = [profile.name]
    else:
        require_company_access(company)
        filters = {"company": company, "disabled": 0}
        profile_names = frappe.get_all("POS Profile", filters=filters, pluck="name")
        profiles = [p for p in profile_names if user_has_pos_profile_access(p)]

    if not profiles:
        return []

    rows = frappe.get_all(
        "POS Profile",
        filters={
            "name": ["in", profiles],
            "disabled": 0,
            "mu_allow_cash_expense": 1,
        },
        fields=["name as pos_profile", "mu_cash_expense_account as cash_disbursement_account"],
    )

    result = []
    seen = set()
    for row in rows:
        account_name = row.cash_disbursement_account
        if not account_name or account_name in seen:
            continue
        account = frappe.db.get_value(
            "Account",
            account_name,
            ["name", "account_name", "account_type", "root_type", "company", "is_group", "disabled"],
            as_dict=True,
        )
        if not account or account.company != company or cint(account.is_group) or cint(account.disabled):
            continue
        if account.root_type not in {"Asset", "Expense", "Liability"}:
            continue
        if account.account_type in {"Receivable", "Payable"}:
            continue
        seen.add(account.name)
        result.append(
            {
                "name": account.name,
                "account_name": account.account_name,
                "account_type": account.account_type,
                "root_type": account.root_type,
            }
        )
    return result


@frappe.whitelist()
def get_total_disbursements(shift_name):
    """Return total submitted cash disbursements for an authorized shift."""
    require_shift_access(shift_name, require_open=False)
    marker_prefix = f"{_MARKER}|{shift_name}|%"
    result = frappe.db.sql(
        """
        SELECT COALESCE(SUM(total_debit), 0) AS total
        FROM `tabJournal Entry`
        WHERE user_remark LIKE %s
          AND docstatus = 1
        """,
        (marker_prefix,),
        as_dict=True,
    )
    return flt(result[0].total) if result else 0.0
