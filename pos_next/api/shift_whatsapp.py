# -*- coding: utf-8 -*-
# Copyright (c) 2026, POS Next and contributors
# For license information, please see license.txt

"""Send the shift-closing print format to the supervisor over WhatsApp.

On POS Closing Shift submit, the configured closing Print Format is rendered to
a PDF and delivered as a WhatsApp document to the supervisor number set on the
POS Profile. Entirely best-effort: a missing number, a disabled toggle, or a
WhatsApp failure must never block closing the shift.
"""

import frappe
from frappe import _
from frappe.utils import cint


def _settings(pos_profile):
	"""Read the shift-WhatsApp config from the POS Profile, defensively.

	These are newer custom fields; a site whose columns have not been migrated
	yet simply behaves as "disabled" instead of raising.
	"""
	cfg = frappe._dict({"enabled": 0, "mobile": None, "print_format": None})
	for field, key in (
		("mu_shift_whatsapp_enabled", "enabled"),
		("mu_shift_whatsapp_mobile", "mobile"),
		("mu_shift_whatsapp_print_format", "print_format"),
	):
		try:
			cfg[key] = frappe.db.get_value("POS Profile", pos_profile, field)
		except Exception:
			cfg[key] = None
	return cfg


def notify_shift_close(doc, method=None):
	"""doc_events hook: Queue WhatsApp delivery of the closing print format."""
	try:
		pos_profile = doc.get("pos_profile")
		if not pos_profile:
			return

		cfg = _settings(pos_profile)
		if not cint(cfg.get("enabled")) or not cfg.get("mobile"):
			return

		frappe.enqueue(
			"pos_next.api.shift_whatsapp._send_shift_close_whatsapp",
			queue="short",
			enqueue_after_commit=True,
			closing_shift_name=doc.name,
			mobile=cfg.get("mobile"),
			print_format=cfg.get("print_format") or None,
			cashier=doc.get("user") or frappe.session.user,
			owner=doc.get("owner") or frappe.session.user,
		)
	except Exception:
		# Never block closing the shift because of a notification problem.
		frappe.log_error(frappe.get_traceback(), "Shift close WhatsApp queue failed")


def _send_shift_close_whatsapp(closing_shift_name, mobile, print_format=None, cashier=None, owner=None):
	"""Background worker: render closing PDF and insert WhatsApp Message."""
	try:
		pdf = frappe.get_print(
			"POS Closing Shift", closing_shift_name, print_format=print_format, as_pdf=True
		)

		# Persist as a temporary PUBLIC file — Evolution/Meta must fetch it over
		# HTTP. The ``wa-temp-`` prefix is cleaned up automatically after 48h.
		safe = f"POS-Closing-{closing_shift_name}.pdf".replace("/", "-")
		temp_name = f"wa-temp-{frappe.generate_hash(length=8)}-{safe}"
		file_doc = frappe.get_doc(
			{"doctype": "File", "file_name": temp_name, "content": pdf, "is_private": 0}
		).insert(ignore_permissions=True)

		cashier = cashier or frappe.session.user
		caption = _("POS Shift Closing Details {0} — Cashier: {1}").format(
			closing_shift_name, cashier
		)

		# Build and queue the outgoing WhatsApp document message via the app's
		# central router (same mechanism the scheduled-report feature uses).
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
	except Exception:
		frappe.log_error(frappe.get_traceback(), "Shift close WhatsApp failed")
