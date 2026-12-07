# -*- coding: utf-8 -*-
# Copyright (c) 2026, Mubtkir and contributors
# For license information, please see license.txt

"""Unified WhatsApp helper for Mubtkir ERP POS Next.

Routes text and PDF/media messages through `frappe_whatsapp` (`WhatsApp Message`
DocType using the configured default channel and active connected instance),
with fallback to any custom `mu_send_whatsapp` hook if `frappe_whatsapp` is not
installed.
"""

import re
import frappe


def _clean_first_phone(raw_value):
	"""Extract the first usable phone token when a field stores multiple numbers (e.g. '050..., 055...')."""
	if not raw_value:
		return ""
	text = str(raw_value).strip()
	if not text:
		return ""
	# Split on common separators if multiple numbers were typed into one field
	for part in re.split(r"[,;/|\n]+", text):
		candidate = part.strip()
		digits = re.sub(r"\D", "", candidate)
		if len(digits) >= 8:
			return candidate
	return text


def _extract_contact_phone(contact_name):
	"""Return the best mobile/phone number from a Contact record and its phone_nos child table."""
	if not contact_name:
		return ""
	row = frappe.db.get_value("Contact", contact_name, ["mobile_no", "phone"], as_dict=True) or {}
	mobile = _clean_first_phone(row.get("mobile_no")) or _clean_first_phone(row.get("phone"))
	if mobile:
		return mobile

	if frappe.db.exists("DocType", "Contact Phone"):
		phones = frappe.db.sql(
			"""
			SELECT phone
			FROM `tabContact Phone`
			WHERE parent = %s AND parenttype = 'Contact' AND IFNULL(phone, '') != ''
			ORDER BY is_primary_mobile_no DESC, is_primary_phone DESC, idx ASC
			LIMIT 1
			""",
			(contact_name,),
			as_dict=True,
		)
		if phones:
			return _clean_first_phone(phones[0].get("phone"))
	return ""


def resolve_active_whatsapp_instance(user=None):
	"""Resolve the best active Evolution WhatsApp instance.

	Prefers a Connected instance linked to `user`, then any Connected instance
	system-wide, before falling back to `resolve_instance_name` so a stale
	Disconnected user-linked instance never blocks outbound messages.
	"""
	from frappe_whatsapp.utils.messaging import resolve_instance_name

	user = user or getattr(getattr(frappe, "session", None), "user", None)
	if frappe.db.exists("DocType", "Whatsapp Instance"):
		if user and user != "Guest":
			linked_connected = frappe.db.get_value(
				"Whatsapp Instance",
				{"linked_user": user, "connection_status": "Connected"},
				"name",
			)
			if linked_connected:
				return linked_connected

		any_connected = frappe.db.get_value(
			"Whatsapp Instance",
			{"connection_status": "Connected"},
			"name",
			order_by="modified desc",
		)
		if any_connected:
			return any_connected

	return resolve_instance_name(None, user=user)


def get_public_site_url(explicit_site_url=None):
	"""Return an externally reachable site URL (safe for background workers)."""
	url = (explicit_site_url or "").strip().rstrip("/")
	if url and "localhost" not in url and "127.0.0.1" not in url and ":8000" not in url:
		return url

	current = (frappe.utils.get_url() or "").strip().rstrip("/")
	if current and "localhost" not in current and "127.0.0.1" not in current and ":8000" not in current:
		return current

	host_name = (frappe.local.conf.get("host_name") or "").strip().rstrip("/")
	if host_name:
		if not host_name.startswith(("http://", "https://")):
			host_name = f"https://{host_name}"
		return host_name

	return url or current


def get_last_whatsapp_error():
	"""Return the last recorded WhatsApp error in the current request, if any."""
	return getattr(frappe.local, "last_whatsapp_error", "") or ""


def send_whatsapp(mobile_no, message, owner=None):
	"""Best-effort WhatsApp text send. Never raises into the caller."""
	frappe.local.last_whatsapp_error = ""
	mobile_clean = _clean_first_phone(mobile_no)
	if not mobile_clean or not message:
		return False

	try:
		# 1) Native frappe_whatsapp integration via WhatsApp Message DocType
		if frappe.db.exists("DocType", "WhatsApp Message"):
			try:
				from frappe_whatsapp.utils.messaging import (
					get_default_channel,
					normalize_number,
				)

				normalized = normalize_number(mobile_clean)
				if not normalized:
					frappe.local.last_whatsapp_error = "Invalid recipient mobile number"
					return False

				channel = get_default_channel()
				data = {
					"doctype": "WhatsApp Message",
					"type": "Outgoing",
					"to": normalized,
					"message": str(message),
					"message_type": "Manual",
					"content_type": "text",
					"channel": channel,
				}
				if channel == "Evolution":
					data["send_from_instance"] = resolve_active_whatsapp_instance(
						user=owner or frappe.session.user
					)

				msg_doc = frappe.get_doc(data)
				# Unique delivery scope ensures legitimate repeat sends (e.g. resending QR card) are not suppressed
				msg_doc.flags.delivery_scope = ("pos_next_text", frappe.generate_hash(length=20))
				msg_doc.insert(ignore_permissions=True)
				return True
			except Exception as wa_err:
				frappe.local.last_whatsapp_error = str(wa_err)
				frappe.log_error(frappe.get_traceback(), "POS Next WhatsApp Message send failed")

		# 2) Fallback: custom external hooks registered under `mu_send_whatsapp`
		for method in frappe.get_hooks("mu_send_whatsapp") or []:
			if method == "frappe_whatsapp.api.send_text" and frappe.db.exists("DocType", "WhatsApp Message"):
				# Already attempted directly above with superior channel & instance routing
				continue
			try:
				frappe.call(method, mobile_no=mobile_clean, message=message)
				return True
			except Exception as hook_err:
				frappe.local.last_whatsapp_error = str(hook_err)
				frappe.log_error(frappe.get_traceback(), "mu_send_whatsapp hook failed")

		if not frappe.local.last_whatsapp_error:
			frappe.logger("pos_next.voucher").info(
				f"WhatsApp not wired; skipped message to {mobile_clean}: {str(message)[:80]}"
			)
		return False
	except Exception as err:
		frappe.local.last_whatsapp_error = str(err)
		frappe.log_error(frappe.get_traceback(), "send_whatsapp unexpected error")
		return False


def send_whatsapp_document(
	mobile_no,
	file_content,
	file_name,
	caption="",
	content_type="document",
	site_url=None,
	owner=None,
):
	"""Save a public temporary file and send it as a WhatsApp document/media message."""
	frappe.local.last_whatsapp_error = ""
	mobile_clean = _clean_first_phone(mobile_no)
	if not mobile_clean or not file_content:
		return False

	try:
		if not frappe.db.exists("DocType", "WhatsApp Message"):
			return send_whatsapp(mobile_clean, caption, owner=owner) if caption else False

		from frappe_whatsapp.utils.messaging import (
			get_default_channel,
			normalize_number,
		)

		normalized = normalize_number(mobile_clean)
		if not normalized:
			frappe.local.last_whatsapp_error = "Invalid recipient mobile number"
			return False

		safe_name = str(file_name or "document.pdf").replace("/", "-").replace("\\", "-")
		temp_name = f"wa-temp-{frappe.generate_hash(length=8)}-{safe_name}"
		file_doc = frappe.get_doc(
			{
				"doctype": "File",
				"file_name": temp_name,
				"content": file_content,
				"is_private": 0,
			}
		).insert(ignore_permissions=True)

		public_base = get_public_site_url(site_url)
		attach_url = file_doc.file_url
		if public_base and attach_url and attach_url.startswith("/"):
			attach_url = f"{public_base}/{attach_url.lstrip('/')}"

		channel = get_default_channel()
		data = {
			"doctype": "WhatsApp Message",
			"type": "Outgoing",
			"to": normalized,
			"message": caption or "",
			"message_type": "Manual",
			"content_type": content_type or "document",
			"attach": attach_url,
			"channel": channel,
		}
		if channel == "Evolution":
			data["send_from_instance"] = resolve_active_whatsapp_instance(
				user=owner or frappe.session.user
			)

		msg_doc = frappe.get_doc(data)
		msg_doc.flags.delivery_scope = ("pos_next_doc", frappe.generate_hash(length=20))
		msg_doc.insert(ignore_permissions=True)
		return True
	except Exception as err:
		frappe.local.last_whatsapp_error = str(err)
		frappe.log_error(frappe.get_traceback(), "POS Next WhatsApp document send failed")
		return False


def get_customer_mobile(customer):
	"""Return a customer's best-known mobile number, or '' if none."""
	if not customer:
		return ""
	try:
		mobile = _clean_first_phone(frappe.db.get_value("Customer", customer, "mobile_no"))
		if mobile:
			return mobile

		# Check Contacts linked to this Customer (primary contact first)
		contacts = frappe.db.sql(
			"""
			SELECT c.name
			FROM `tabContact` c
			INNER JOIN `tabDynamic Link` dl ON dl.parent = c.name AND dl.parenttype = 'Contact'
			WHERE dl.link_doctype = 'Customer' AND dl.link_name = %s
			ORDER BY c.is_primary_contact DESC, c.modified DESC
			""",
			(customer,),
			as_dict=True,
		)
		for c in contacts:
			mobile = _extract_contact_phone(c.get("name"))
			if mobile:
				return mobile

		# Fallback to primary Address phone linked to this Customer
		addrs = frappe.db.sql(
			"""
			SELECT addr.phone
			FROM `tabAddress` addr
			INNER JOIN `tabDynamic Link` dl ON dl.parent = addr.name AND dl.parenttype = 'Address'
			WHERE dl.link_doctype = 'Customer' AND dl.link_name = %s AND IFNULL(addr.phone, '') != ''
			ORDER BY addr.is_primary_address DESC, addr.creation ASC
			LIMIT 1
			""",
			(customer,),
			as_dict=True,
		)
		if addrs:
			return _clean_first_phone(addrs[0].get("phone"))
		return ""
	except Exception:
		frappe.log_error(frappe.get_traceback(), "get_customer_mobile failed")
		return ""


def get_branch_mobile(branch_address):
	"""Return a branch/address best-known phone or mobile number, or '' if none."""
	if not branch_address:
		return ""
	try:
		# 1) Direct phone / mobile fields on Address doctype
		addr_meta = frappe.get_meta("Address")
		addr_fields = ["phone"]
		for extra_field in ("mobile_no", "custom_mobile_no", "custom_mobile", "whatsapp_no"):
			if addr_meta.has_field(extra_field):
				addr_fields.append(extra_field)

		addr_row = frappe.db.get_value("Address", branch_address, addr_fields, as_dict=True) or {}
		for f in addr_fields:
			cleaned = _clean_first_phone(addr_row.get(f))
			if cleaned:
				return cleaned

		# 2) Check Contacts pointing directly to this Address via Contact.address
		direct_contacts = frappe.get_all(
			"Contact",
			filters={"address": branch_address},
			fields=["name"],
			order_by="is_primary_contact desc, modified desc",
		)
		for dc in direct_contacts:
			mobile = _extract_contact_phone(dc.get("name"))
			if mobile:
				return mobile

		# 3) Check Contacts linked to this Address via Dynamic Link
		dl_contacts = frappe.db.sql(
			"""
			SELECT dl.parent AS name
			FROM `tabDynamic Link` dl
			WHERE dl.link_doctype = 'Address'
			  AND dl.link_name = %s
			  AND dl.parenttype = 'Contact'
			""",
			(branch_address,),
			as_dict=True,
		)
		for dlc in dl_contacts:
			mobile = _extract_contact_phone(dlc.get("name"))
			if mobile:
				return mobile
	except Exception:
		frappe.log_error(frappe.get_traceback(), "get_branch_mobile failed")
	return ""


def get_recipient_mobile(customer, branch_address=None):
	"""Resolve recipient phone: branch mobile if branch selected, else customer mobile."""
	if branch_address:
		bm = get_branch_mobile(branch_address)
		if bm:
			return bm
	return get_customer_mobile(customer)


def notify_customer(customer, message, branch_address=None):
	"""Resolve customer/branch mobile and send a WhatsApp message (best-effort)."""
	if not customer or not message:
		return False
	try:
		mobile = get_recipient_mobile(customer, branch_address=branch_address)
		if not mobile:
			return False
		return send_whatsapp(mobile, message)
	except Exception:
		frappe.log_error(frappe.get_traceback(), "notify_customer failed")
		return False
