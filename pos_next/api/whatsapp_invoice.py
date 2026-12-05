# -*- coding: utf-8 -*-
# Copyright (c) 2026, MUBTKIR and contributors
# For license information, please see license.txt

"""Send a submitted Sales Invoice summary to the customer over WhatsApp.

Best-effort: uses the shared WhatsApp seam (``mu_send_whatsapp`` hook or the
``mu_wats_api`` app). Gives the cashier a clear message when the customer has
no mobile number or WhatsApp is not connected yet.
"""

import frappe
from frappe import _
from frappe.utils import fmt_money

from pos_next.api.security import require_pos_profile_access
from pos_next.api.whatsapp_hook import send_whatsapp


def _customer_mobile(customer):
	mobile = frappe.db.get_value("Customer", customer, "mobile_no")
	if not mobile:
		mobile = frappe.db.get_value(
			"Contact",
			{"link_doctype": "Customer", "link_name": customer},
			"mobile_no",
		)
	return mobile


@frappe.whitelist()
def send_invoice_whatsapp(invoice, pos_profile=None):
	"""Send a short invoice summary to the invoice customer via WhatsApp."""
	if pos_profile:
		require_pos_profile_access(pos_profile)

	inv = frappe.get_doc("Sales Invoice", invoice)
	if not inv.get("customer"):
		frappe.throw(_("This invoice has no customer."))

	mobile = _customer_mobile(inv.customer)
	if not mobile:
		frappe.throw(_("This customer has no mobile phone number to send the invoice."))

	cust_name = frappe.db.get_value("Customer", inv.customer, "customer_name") or inv.customer
	total = fmt_money(inv.grand_total, currency=inv.currency)
	message = _(
		"Dear {0}, thank you for dealing with {1}.\nYour invoice #{2} for total {3}."
	).format(cust_name, inv.company, inv.name, total)

	sent = send_whatsapp(mobile, message)
	if not sent:
		frappe.throw(_("WhatsApp service is not connected yet. Message was recorded without sending."))

	return {"ok": True, "invoice": inv.name}


def _send_doc_whatsapp_pdf(doctype, doc_name, mobile, print_format, caption, file_prefix, owner=None):
	"""Render a document as PDF and queue it as a WhatsApp document message."""
	if not mobile:
		return False

	pdf = frappe.get_print(
		doctype,
		doc_name,
		print_format=print_format or None,
		as_pdf=True,
		no_letterhead=0,
	)

	safe = f"{file_prefix}-{doc_name}.pdf".replace("/", "-")
	temp_name = f"wa-temp-{frappe.generate_hash(length=8)}-{safe}"
	file_doc = frappe.get_doc(
		{"doctype": "File", "file_name": temp_name, "content": pdf, "is_private": 0}
	).insert(ignore_permissions=True)

	from frappe_whatsapp.utils.messaging import (
		get_default_channel,
		normalize_number,
		resolve_instance_name,
	)

	data = {
		"doctype": "WhatsApp Message",
		"type": "Outgoing",
		"to": normalize_number(mobile),
		"message": caption,
		"message_type": "Manual",
		"content_type": "document",
		"attach": file_doc.file_url,
		"channel": get_default_channel(),
	}
	if data["channel"] == "Evolution":
		data["send_from_instance"] = resolve_instance_name(
			None, user=owner or frappe.session.user
		)
	frappe.get_doc(data).insert(ignore_permissions=True)
	return True


def queue_invoice_whatsapp_pdf(invoice_name, pos_profile=None, mobile_no=None):
	"""Queue background WhatsApp delivery of a Sales Invoice PDF."""
	if not invoice_name:
		return
	try:
		frappe.enqueue(
			"pos_next.api.whatsapp_invoice._send_invoice_whatsapp_pdf",
			queue="short",
			enqueue_after_commit=True,
			invoice_name=invoice_name,
			pos_profile=pos_profile,
			mobile_no=mobile_no,
			owner=frappe.session.user,
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "Invoice WhatsApp PDF queue failed")


def _send_invoice_whatsapp_pdf(invoice_name, pos_profile=None, mobile_no=None, owner=None):
	"""Background worker: render Sales Invoice PDF and queue WhatsApp document."""
	try:
		from pos_next.api.whatsapp_hook import get_recipient_mobile

		inv = frappe.get_doc("Sales Invoice", invoice_name)
		mobile = (mobile_no or "").strip() or get_recipient_mobile(
			inv.get("customer"), branch_address=inv.get("customer_address")
		)
		if not mobile:
			return

		print_format = None
		if pos_profile:
			profile = frappe.db.get_value(
				"POS Profile",
				pos_profile,
				["mu_thermal_print_format", "print_format"],
				as_dict=True,
			) or {}
			print_format = profile.get("mu_thermal_print_format") or profile.get("print_format")

		caption = _("Invoice {0} — {1} ({2})").format(
			inv.name,
			inv.company,
			fmt_money(inv.grand_total, currency=inv.currency),
		)
		_send_doc_whatsapp_pdf(
			"Sales Invoice",
			inv.name,
			mobile,
			print_format,
			caption,
			"Invoice",
			owner=owner,
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "Invoice WhatsApp PDF failed")


def queue_delivery_order_whatsapp(sales_order_name, pos_profile=None):
	"""Queue background WhatsApp delivery of a Sales Order PDF to the customer/branch."""
	if not sales_order_name:
		return
	try:
		frappe.enqueue(
			"pos_next.api.whatsapp_invoice._send_delivery_order_whatsapp",
			queue="short",
			enqueue_after_commit=True,
			sales_order_name=sales_order_name,
			pos_profile=pos_profile,
			owner=frappe.session.user,
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "Delivery Order WhatsApp queue failed")


def _send_delivery_order_whatsapp(sales_order_name, pos_profile=None, owner=None):
	"""Background worker: render Sales Order PDF (without invoice QR) and queue WhatsApp document."""
	try:
		from pos_next.api.whatsapp_hook import get_recipient_mobile

		so = frappe.get_doc("Sales Order", sales_order_name)
		mobile = get_recipient_mobile(so.get("customer"), branch_address=so.get("customer_address"))
		if not mobile:
			return

		print_format = None
		if pos_profile and frappe.db.has_column("POS Profile", "mu_delivery_print_format"):
			print_format = frappe.db.get_value("POS Profile", pos_profile, "mu_delivery_print_format") or None

		caption = _("Delivery Order {0} — {1}").format(so.name, so.company)
		_send_doc_whatsapp_pdf(
			"Sales Order",
			so.name,
			mobile,
			print_format,
			caption,
			"Delivery-Order",
			owner=owner,
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "Delivery Order WhatsApp failed")
