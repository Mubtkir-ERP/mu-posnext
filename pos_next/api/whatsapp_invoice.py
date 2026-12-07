# -*- coding: utf-8 -*-
# Copyright (c) 2026, Mubtkir and contributors
# For license information, please see license.txt

"""Send Sales Invoices and Delivery Orders to customer/branch over WhatsApp."""

import frappe
from frappe import _
from frappe.utils import flt, fmt_money

from pos_next.api.security import require_pos_profile_access
from pos_next.api.whatsapp_hook import (
	get_last_whatsapp_error,
	get_public_site_url,
	get_recipient_mobile,
	send_whatsapp,
	send_whatsapp_document,
)


@frappe.whitelist()
def send_invoice_whatsapp(invoice, pos_profile=None):
	"""Send a short invoice summary to the invoice customer/branch via WhatsApp."""
	if pos_profile:
		require_pos_profile_access(pos_profile)

	inv = frappe.get_doc("Sales Invoice", invoice)
	if not inv.get("customer"):
		frappe.throw(_("This invoice has no customer."))

	branch_addr = inv.get("customer_address") or inv.get("shipping_address_name")
	mobile = get_recipient_mobile(inv.customer, branch_address=branch_addr)
	if not mobile:
		frappe.throw(_("This customer has no mobile phone number to send the invoice."))

	cust_name = frappe.db.get_value("Customer", inv.customer, "customer_name") or inv.customer
	total = fmt_money(inv.grand_total, currency=inv.currency)
	message = _(
		"Dear {0}, thank you for dealing with {1}.\nYour invoice #{2} for total {3}."
	).format(cust_name, inv.company, inv.name, total)

	sent = send_whatsapp(mobile, message)
	if not sent:
		detail = get_last_whatsapp_error()
		if detail:
			frappe.throw(_("Could not send WhatsApp message: {0}").format(detail))
		frappe.throw(_("WhatsApp service is not connected yet. Message was recorded without sending."))

	return {"ok": True, "invoice": inv.name}


def _render_pdf_as_admin(doctype, doc_name, print_format=None):
	"""Render document PDF safely inside background jobs regardless of cashier Desk permissions."""
	resolved_format = None
	if print_format and frappe.db.exists("Print Format", print_format):
		pf_doctype = frappe.db.get_value("Print Format", print_format, "doc_type")
		if pf_doctype == doctype:
			resolved_format = print_format

	prev_user = frappe.session.user
	try:
		frappe.set_user("Administrator")
		try:
			return frappe.get_print(
				doctype,
				doc_name,
				print_format=resolved_format,
				as_pdf=True,
				no_letterhead=0,
			)
		except Exception:
			# Retry without letterhead if letterhead rendering fails
			return frappe.get_print(
				doctype,
				doc_name,
				print_format=resolved_format,
				as_pdf=True,
				no_letterhead=1,
			)
	finally:
		frappe.set_user(prev_user)


def _send_doc_whatsapp_pdf(
	doctype,
	doc_name,
	mobile,
	print_format,
	caption,
	file_prefix,
	site_url=None,
	owner=None,
):
	"""Render a document as PDF and deliver it as a WhatsApp document message."""
	if not mobile:
		return False

	pdf = _render_pdf_as_admin(doctype, doc_name, print_format=print_format)
	safe_file = f"{file_prefix}-{doc_name}.pdf".replace("/", "-")
	return send_whatsapp_document(
		mobile_no=mobile,
		file_content=pdf,
		file_name=safe_file,
		caption=caption,
		content_type="document",
		site_url=site_url,
		owner=owner,
	)


def queue_invoice_whatsapp_pdf(invoice_name, pos_profile=None, mobile_no=None):
	"""Queue background WhatsApp delivery of a Sales Invoice PDF."""
	if not invoice_name:
		return
	try:
		site_url = get_public_site_url()
		frappe.enqueue(
			"pos_next.api.whatsapp_invoice._send_invoice_whatsapp_pdf",
			queue="short",
			enqueue_after_commit=True,
			invoice_name=invoice_name,
			pos_profile=pos_profile,
			mobile_no=mobile_no,
			site_url=site_url,
			owner=frappe.session.user,
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "Invoice WhatsApp PDF queue failed")


def _send_invoice_whatsapp_pdf(
	invoice_name,
	pos_profile=None,
	mobile_no=None,
	site_url=None,
	owner=None,
):
	"""Background worker: render Sales Invoice PDF and send via WhatsApp."""
	try:
		inv = frappe.get_doc("Sales Invoice", invoice_name)
		branch_addr = inv.get("customer_address") or inv.get("shipping_address_name")
		mobile = (mobile_no or "").strip() or get_recipient_mobile(
			inv.get("customer"), branch_address=branch_addr
		)
		if not mobile:
			return

		print_format = None
		if pos_profile:
			profile = (
				frappe.db.get_value(
					"POS Profile",
					pos_profile,
					["mu_thermal_print_format", "print_format"],
					as_dict=True,
				)
				or {}
			)
			print_format = profile.get("mu_thermal_print_format") or profile.get("print_format")

		caption = _("Invoice {0} — {1} ({2})").format(
			inv.name,
			inv.company,
			fmt_money(inv.grand_total, currency=inv.currency),
		)
		sent = False
		try:
			sent = _send_doc_whatsapp_pdf(
				"Sales Invoice",
				inv.name,
				mobile,
				print_format,
				caption,
				"Invoice",
				site_url=site_url,
				owner=owner,
			)
		except Exception:
			frappe.log_error(frappe.get_traceback(), "Invoice WhatsApp PDF render failed")

		if not sent:
			send_whatsapp(mobile, caption, owner=owner)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "Invoice WhatsApp PDF failed")


def _build_delivery_text_fallback(so, branch_addr=None, delivery_note_name=None):
	"""Build a clear Arabic/localized text summary when PDF generation is unavailable."""
	branch_title = ""
	if branch_addr and frappe.db.exists("Address", branch_addr):
		branch_title = (
			frappe.db.get_value("Address", branch_addr, "address_title")
			or frappe.db.get_value("Address", branch_addr, "address_line1")
			or branch_addr
		)
	doc_ref = delivery_note_name or so.name
	lines = [f"*{so.company}*"]
	lines.append(_("Delivery Order: {0}").format(doc_ref))
	if so.get("customer_name"):
		lines.append(f"👤 {so.customer_name}")
	if branch_title:
		lines.append(f"🏢 {branch_title}")
	for item in so.get("items") or []:
		qty_val = flt(item.get("qty"), 2)
		qty_str = int(qty_val) if qty_val == int(qty_val) else qty_val
		lines.append(f"• {item.get('item_name') or item.get('item_code')}: {qty_str} {item.get('uom') or ''}".strip())
	return "\n".join(lines)


def queue_delivery_order_whatsapp(
	sales_order_name,
	pos_profile=None,
	delivery_note_name=None,
	branch_address=None,
):
	"""Queue background WhatsApp delivery of a Delivery/Sales Order PDF to the branch mobile."""
	if not sales_order_name:
		return
	try:
		site_url = get_public_site_url()
		frappe.enqueue(
			"pos_next.api.whatsapp_invoice._send_delivery_order_whatsapp",
			queue="short",
			enqueue_after_commit=True,
			sales_order_name=sales_order_name,
			pos_profile=pos_profile,
			delivery_note_name=delivery_note_name,
			branch_address=branch_address,
			site_url=site_url,
			owner=frappe.session.user,
		)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "Delivery Order WhatsApp queue failed")


def _send_delivery_order_whatsapp(
	sales_order_name,
	pos_profile=None,
	delivery_note_name=None,
	branch_address=None,
	site_url=None,
	owner=None,
):
	"""Background worker: render Delivery/Sales Order PDF and send to branch mobile."""
	try:
		so = frappe.get_doc("Sales Order", sales_order_name)
		resolved_branch = (
			branch_address
			or so.get("customer_address")
			or so.get("shipping_address_name")
		)
		mobile = get_recipient_mobile(so.get("customer"), branch_address=resolved_branch)
		if not mobile:
			frappe.logger("pos_next.whatsapp").warning(
				f"No branch/customer mobile found for Delivery Order {sales_order_name} (branch={resolved_branch})"
			)
			return

		print_format = None
		if pos_profile and frappe.db.has_column("POS Profile", "mu_delivery_print_format"):
			print_format = (
				frappe.db.get_value("POS Profile", pos_profile, "mu_delivery_print_format") or None
			)

		# Support both Sales Order and Delivery Note print formats seamlessly
		target_doctype = "Sales Order"
		target_name = so.name
		if (
			print_format
			and delivery_note_name
			and frappe.db.exists("Delivery Note", delivery_note_name)
			and frappe.db.exists("Print Format", print_format)
			and frappe.db.get_value("Print Format", print_format, "doc_type") == "Delivery Note"
		):
			target_doctype = "Delivery Note"
			target_name = delivery_note_name

		branch_title = ""
		if resolved_branch and frappe.db.exists("Address", resolved_branch):
			branch_title = (
				frappe.db.get_value("Address", resolved_branch, "address_title") or ""
			)

		caption = _("Delivery Order {0} — {1}").format(target_name, so.company)
		if branch_title:
			caption = f"{caption}\n🏢 {branch_title}"

		sent = False
		try:
			sent = _send_doc_whatsapp_pdf(
				target_doctype,
				target_name,
				mobile,
				print_format,
				caption,
				"Delivery-Order",
				site_url=site_url,
				owner=owner,
			)
		except Exception:
			frappe.log_error(frappe.get_traceback(), "Delivery Order WhatsApp PDF render failed")

		if not sent:
			# Fallback to text message so the branch mobile always receives the delivery order
			fallback_msg = _build_delivery_text_fallback(
				so, branch_addr=resolved_branch, delivery_note_name=delivery_note_name
			)
			send_whatsapp(mobile, fallback_msg, owner=owner)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "Delivery Order WhatsApp failed")
