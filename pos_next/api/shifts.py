# -*- coding: utf-8 -*-
# Copyright (c) 2024, POS Next and contributors
# For license information, please see license.txt

from __future__ import unicode_literals
import json
import frappe
from frappe import _
from frappe.utils import nowdate, nowtime, get_datetime, flt
from pos_next.api.utilities import get_wallet_payment_modes
from pos_next.api.security import require_pos_profile_access, require_shift_access
from pos_next.api.payment_security import resolve_pos_payment_account


@frappe.whitelist()
def get_opening_dialog_data():
	"""Get data required for opening shift dialog"""
	data = {}

	# Get POS Profiles where current user is defined in POS Profile User table
	pos_profiles_data = frappe.db.sql(
		"""
		SELECT DISTINCT p.name, p.company, p.currency, p.warehouse, p.selling_price_list
		FROM `tabPOS Profile` p
		INNER JOIN `tabPOS Profile User` u ON u.parent = p.name
		WHERE p.disabled = 0 AND u.user = %s
		ORDER BY p.name
		""",
		frappe.session.user,
		as_dict=1,
	)

	data["pos_profiles_data"] = pos_profiles_data

	# Derive companies from accessible POS Profiles
	company_names = []
	for profile in pos_profiles_data:
		if profile.company and profile.company not in company_names:
			company_names.append(profile.company)
	data["companies"] = [{"name": c} for c in company_names]

	# Get payment methods for POS profiles (exclude wallet payment methods)
	pos_profiles_list = [p.name for p in pos_profiles_data]

	if pos_profiles_list:
		# Exclude wallet payment modes from opening balance
		wallet_modes = get_wallet_payment_modes()

		payment_filters = {"parent": ["in", pos_profiles_list]}
		if wallet_modes:
			payment_filters["mode_of_payment"] = ["not in", wallet_modes]

		data["payments_method"] = frappe.get_list(
			"POS Payment Method",
			filters=payment_filters,
			fields=["*"],
			limit_page_length=0,
			order_by="parent",
			ignore_permissions=True,
		)

		# Do not offer disabled payment methods in the opening dialog. Creation
		# revalidates profile membership and account mapping server-side below.
		mode_names = [m.get("mode_of_payment") for m in data["payments_method"] if m.get("mode_of_payment")]
		enabled_modes = set()
		if mode_names:
			enabled_modes = set(
				frappe.get_all(
					"Mode of Payment",
					filters={"name": ["in", mode_names], "enabled": 1},
					pluck="name",
				)
			)
		data["payments_method"] = [
			m for m in data["payments_method"] if m.get("mode_of_payment") in enabled_modes
		]

		# Set currency from pos profile
		for mode in data["payments_method"]:
			mode["currency"] = frappe.get_cached_value("POS Profile", mode["parent"], "currency")
	else:
		data["payments_method"] = []

	return data


@frappe.whitelist()
def check_opening_shift(user=None):
	"""Check if the current user has an open shift.

	A caller cannot inspect another cashier's shift through this endpoint.
	"""
	requested_user = user or frappe.session.user
	if requested_user != frappe.session.user and frappe.session.user != "Administrator" and "System Manager" not in frappe.get_roles(frappe.session.user):
		frappe.throw(_("You cannot inspect another user's POS shift."), frappe.PermissionError)
	user = requested_user

	open_shifts = frappe.db.get_all(
		"POS Opening Shift",
		filters={
			"user": user,
			"pos_closing_shift": ["is", "not set"],
			"docstatus": 1,
			"status": "Open",
		},
		fields=["name", "pos_profile", "period_start_date"],
		order_by="period_start_date desc",
	)

	if not open_shifts:
		return None

	# Get the latest open shift
	shift_data = open_shifts[0]
	return _build_shift_payload(shift_data["name"], shift_data["pos_profile"])


def _build_shift_payload(shift_name, pos_profile_name=None):
	"""Build standard shift + profile + company payload for the frontend."""
	opening_doc = frappe.get_doc("POS Opening Shift", shift_name)
	profile_doc = frappe.get_doc("POS Profile", pos_profile_name or opening_doc.pos_profile)
	company_doc = frappe.get_doc("Company", profile_doc.company)
	return {
		"pos_opening_shift": opening_doc,
		"pos_profile": profile_doc,
		"company": company_doc,
		# Include server timestamp so frontend can compute shift duration
		# without timezone mismatch (period_start_date is in server timezone)
		"server_now": str(get_datetime()),
	}


@frappe.whitelist()
def get_available_shifts():
	"""Return all accessible POS Profiles with their current shift status and open shifts."""
	profiles = frappe.db.sql(
		"""
		SELECT DISTINCT p.name, p.company, p.currency, p.warehouse,
			p.selling_price_list, p.write_off_account, p.write_off_cost_center
		FROM `tabPOS Profile` p
		INNER JOIN `tabPOS Profile User` u ON u.parent = p.name
		WHERE p.disabled = 0 AND u.user = %s
		ORDER BY p.name
		""",
		frappe.session.user,
		as_dict=1,
	)

	profile_names = [p["name"] for p in profiles]
	open_by_profile = {}
	closed_by_profile = {}
	open_shifts = []

	if profile_names:
		raw_open = frappe.db.get_all(
			"POS Opening Shift",
			filters={
				"pos_profile": ["in", profile_names],
				"pos_closing_shift": ["is", "not set"],
				"docstatus": 1,
				"status": "Open",
			},
			fields=["name", "pos_profile", "user", "period_start_date", "company", "status"],
			order_by="period_start_date desc",
		)

		user_ids = list({s["user"] for s in raw_open if s.get("user")})
		user_names = {}
		if user_ids:
			for u in frappe.db.get_all(
				"User",
				filters={"name": ["in", user_ids]},
				fields=["name", "full_name"],
			):
				user_names[u["name"]] = u.get("full_name") or u["name"]

		for s in raw_open:
			s["user_full_name"] = user_names.get(s["user"], s["user"])
			s["period_start_date"] = str(s["period_start_date"])
			open_shifts.append(s)
			if s["pos_profile"] not in open_by_profile:
				open_by_profile[s["pos_profile"]] = s

		# Check closed shifts for profiles that do not currently have an open shift
		profiles_without_open = [name for name in profile_names if name not in open_by_profile]
		if profiles_without_open:
			raw_closed = frappe.db.get_all(
				"POS Opening Shift",
				filters={
					"pos_profile": ["in", profiles_without_open],
					"docstatus": 1,
					"status": "Closed",
				},
				fields=["name", "pos_profile", "user", "period_start_date", "pos_closing_shift"],
				order_by="period_start_date desc",
			)
			for c in raw_closed:
				if c["pos_profile"] not in closed_by_profile:
					c["period_start_date"] = str(c["period_start_date"])
					closed_by_profile[c["pos_profile"]] = c

	for p in profiles:
		if p["name"] in open_by_profile:
			p["shift_status"] = "open"
			p["open_shift"] = open_by_profile[p["name"]]
			p["last_closed_shift"] = None
		elif p["name"] in closed_by_profile:
			p["shift_status"] = "closed"
			p["open_shift"] = None
			p["last_closed_shift"] = closed_by_profile[p["name"]]
		else:
			p["shift_status"] = "new"
			p["open_shift"] = None
			p["last_closed_shift"] = None

	multi_shift_enabled = False
	if profile_names and frappe.db.has_column("POS Settings", "mu_enable_multi_shift"):
		multi_shift_enabled = bool(
			frappe.db.exists(
				"POS Settings",
				{
					"pos_profile": ["in", profile_names],
					"enabled": 1,
					"mu_enable_multi_shift": 1,
				},
			)
		)

	return {
		"profiles": profiles,
		"open_shifts": open_shifts,
		"multi_shift_enabled": multi_shift_enabled,
		"server_now": str(get_datetime()),
	}


@frappe.whitelist()
def switch_shift(opening_shift):
	"""Switch the active POS session to an open shift on an accessible POS Profile."""
	shift = require_shift_access(opening_shift, require_open=True)
	return _build_shift_payload(shift.name, shift.pos_profile)


@frappe.whitelist()
def create_opening_shift(pos_profile, company, balance_details):
	"""Create a new POS Opening Shift"""
	balance_details = json.loads(balance_details) if isinstance(balance_details, str) else balance_details

	# Authorize the cashier against the profile and never trust company from the client.
	profile = require_pos_profile_access(pos_profile, company=company)
	company = profile.company

	# Prevent opening a duplicate open shift on the same POS Profile
	existing_profile_shift = frappe.db.get_value(
		"POS Opening Shift",
		{
			"pos_profile": pos_profile,
			"pos_closing_shift": ["is", "not set"],
			"docstatus": 1,
			"status": "Open",
		},
		"name",
	)
	if existing_profile_shift:
		frappe.throw(
			_("POS Profile {0} already has an open shift: {1}").format(
				pos_profile, existing_profile_shift
			)
		)

	new_pos_opening = frappe.get_doc(
		{
			"doctype": "POS Opening Shift",
			"period_start_date": get_datetime(),
			"posting_date": nowdate(),
			"posting_time": nowtime(),
			"user": frappe.session.user,
			"pos_profile": pos_profile,
			"company": company,
			"status": "Open",
		}
	)

	# Add balance details only for payment modes configured on this profile.
	allowed_modes = set(
		frappe.get_all(
			"POS Payment Method",
			filters={"parent": pos_profile, "parenttype": "POS Profile"},
			pluck="mode_of_payment",
		)
	)
	formatted_balance_details = []
	seen_modes = set()
	for detail in balance_details or []:
		mode = detail.get("mode_of_payment")
		if not mode or mode not in allowed_modes:
			frappe.throw(
				_("Mode of Payment {0} is not configured for POS Profile {1}.").format(mode or "", pos_profile),
				frappe.PermissionError,
			)

		# Phase 3 / Point 4: an opening balance can only reference an enabled,
		# non-wallet payment method with a valid Cash/Bank account for this company.
		resolve_pos_payment_account(
			pos_profile,
			mode,
			company=company,
			allow_wallet=False,
		)

		if mode in seen_modes:
			frappe.throw(_("Mode of Payment {0} is duplicated in opening balances.").format(mode))
		seen_modes.add(mode)

		opening_amount = flt(detail.get("opening_amount", 0))
		if opening_amount < 0:
			frappe.throw(_("Opening balance for {0} cannot be negative.").format(mode))

		formatted_balance_details.append({
			"mode_of_payment": mode,
			"amount": opening_amount
		})

	new_pos_opening.set("balance_details", formatted_balance_details)
	# Bounded permission bypass after profile/user/company authorization above.
	new_pos_opening.flags.ignore_permissions = True
	try:
		new_pos_opening.insert(ignore_permissions=True)
		new_pos_opening.submit()
	finally:
		new_pos_opening.flags.ignore_permissions = False

	data = {}
	data["pos_opening_shift"] = new_pos_opening.as_dict()
	data["pos_profile"] = frappe.get_doc("POS Profile", pos_profile)
	data["company"] = frappe.get_doc("Company", company)

	return data


@frappe.whitelist()
def get_closing_shift_data(opening_shift):
	"""Get data for closing shift for the current cashier only."""
	from pos_next.pos_next.doctype.pos_closing_shift.pos_closing_shift import make_closing_shift_from_opening

	try:
		require_shift_access(opening_shift, require_open=True)
		# Get the trusted opening shift document
		opening_shift_doc = frappe.get_doc("POS Opening Shift", opening_shift)

		# Convert to dict with proper datetime serialization
		opening_shift_dict = opening_shift_doc.as_dict()
		opening_shift_json = json.dumps(opening_shift_dict, default=str)

		# Create closing shift from opening shift (returns a dict)
		closing_data = make_closing_shift_from_opening(opening_shift_json)

		# Ensure datetime values are JSON serializable
		return json.loads(json.dumps(closing_data, default=str))
	except Exception as e:
		frappe.log_error(frappe.get_traceback(), "Get Closing Shift Data Error")
		frappe.throw(_("Error getting closing shift data: {0}").format(str(e)))


@frappe.whitelist()
def submit_closing_shift(closing_shift):
	"""Submit a POS Closing Shift with idempotent retry semantics.

	A weak connection may let the first request reach the server while the
	response is lost. Retrying the same opening shift must return the existing
	closing shift instead of throwing or creating a duplicate.
	"""
	from pos_next.pos_next.doctype.pos_closing_shift.pos_closing_shift import submit_closing_shift as submit_shift

	try:
		payload = json.loads(closing_shift) if isinstance(closing_shift, str) else dict(closing_shift or {})
		if payload.get("doctype") not in (None, "", "POS Closing Shift"):
			frappe.throw(_("Invalid document type for POS closing."), frappe.PermissionError)

		opening_shift = payload.get("pos_opening_shift")
		if not opening_shift:
			frappe.throw(_("POS Opening Shift is required."))

		# Authorize even when already closed so retries can safely recover the
		# server result after a lost HTTP response.
		shift = require_shift_access(
			opening_shift,
			pos_profile=payload.get("pos_profile"),
			company=payload.get("company"),
			require_open=False,
		)

		existing = shift.get("pos_closing_shift") or frappe.db.get_value(
			"POS Closing Shift",
			{"pos_opening_shift": opening_shift, "docstatus": 1},
			"name",
		)
		if existing:
			return {"name": existing, "status": "success", "already_closed": True}

		# Normal first-time close still requires an open shift.
		require_shift_access(
			opening_shift,
			pos_profile=payload.get("pos_profile"),
			company=payload.get("company"),
			require_open=True,
		)

		result = submit_shift(json.dumps(payload))
		return {"name": result, "status": "success", "already_closed": False}
	except Exception as e:
		frappe.log_error(frappe.get_traceback(), "Submit Closing Shift Error")
		frappe.throw(_("Error submitting closing shift: {0}").format(str(e)))
