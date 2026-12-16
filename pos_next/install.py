"""
Installation and Migration hooks for POS Next

This module relies on Frappe's fixture system for:
- Custom fields (custom_field.json)
- Roles (role.json)
- Custom DocPerm (custom_docperm.json)
- Print formats (print_format.json)

The fixtures are defined in hooks.py and synced automatically during install/migrate.
This module handles post-fixture tasks like setting defaults and clearing cache.
"""
import frappe
import logging

# Configure logger
logger = logging.getLogger(__name__)


def after_install():
	"""Hook that runs after app installation"""
	try:
		log_message("POS Next: Running post-install setup", level="info")

		# Setup default print format for POS Profiles
		setup_default_print_format()

		# Initialize branding with Mubtkir defaults and valid signature
		setup_branding()

		# Clear cache to ensure changes take effect
		frappe.clear_cache()
		frappe.db.commit()

		log_message("POS Next: Installation completed successfully", level="success")
	except Exception as e:
		frappe.db.rollback()
		frappe.log_error(
			title="POS Next Installation Error",
			message=frappe.get_traceback()
		)
		log_message(f"POS Next: Installation error - {str(e)}", level="error")
		raise


def _cleanup_obsolete_pos_profile_layout_fields():
	"""Remove deprecated layout Custom Fields and unwanted Property Setters on POS Profile."""
	for cf_name in ("POS Profile-mu_customer_section",):
		if frappe.db.exists("Custom Field", cf_name):
			frappe.delete_doc("Custom Field", cf_name, ignore_permissions=True, force=True)

	for ps_name in (
		"POS Profile-print_format-hidden",
		"POS Profile-hide_unavailable_items-hidden",
		"POS Profile-print_receipt_on_order_complete-hidden",
		"POS Profile-column_break_21-hidden",
		"POS Profile-country-insert_after",
		"POS Profile-payments-insert_after",
		"POS Profile-tc_name-insert_after",
		"POS Profile-select_print_heading-insert_after",
	):
		if frappe.db.exists("Property Setter", ps_name):
			frappe.delete_doc("Property Setter", ps_name, ignore_permissions=True, force=True)


def after_migrate():
	"""Hook that runs after bench migrate"""
	try:
		_cleanup_obsolete_pos_profile_layout_fields()

		# Setup default print format
		setup_default_print_format(quiet=True)

		# Initialize branding
		setup_branding(quiet=True)

		# Clear cache
		frappe.clear_cache()
		frappe.db.commit()

		log_message("POS Next: Migration completed successfully", level="success")
	except Exception as e:
		frappe.db.rollback()
		frappe.log_error(
			title="POS Next Migration Error",
			message=frappe.get_traceback()
		)
		log_message(f"POS Next: Migration error - {str(e)}", level="error")
		raise


def setup_branding(quiet=False):
	"""Ensure BrainWise Branding is initialized with Mubtkir branding and valid signature"""
	try:
		if not frappe.db.exists("DocType", "BrainWise Branding"):
			return

		doc = frappe.get_single("BrainWise Branding")
		dirty = False

		if not doc.brand_name or doc.brand_name == "BrainWise":
			doc.brand_name = "MUBTKIR"
			dirty = True
		if not doc.brand_url or "brainwise" in doc.brand_url:
			doc.brand_url = "https://mubtkir.com"
			dirty = True
		if not doc.brand_text:
			doc.brand_text = "Powered by"
			dirty = True
		if not doc.encrypted_signature:
			dirty = True

		if dirty:
			doc.flags.ignore_permissions = True
			doc.save(ignore_permissions=True)
			if not quiet:
				log_message("POS Next: Branding configuration initialized successfully", level="info")
	except Exception as e:
		log_message(f"POS Next: Branding setup warning - {str(e)}", level="warning")


def setup_default_print_format(quiet=False):
	"""
	Set POS Next Receipt as default print format for POS Profiles if not already set.

	Args:
		quiet (bool): If True, suppress detailed logs
	"""
	try:
		# Check if the print format exists
		if not frappe.db.exists("Print Format", "POS Next Receipt"):
			if not quiet:
				log_message("POS Next Receipt print format not found, skipping default setup", level="warning")
			return

		# Get all POS Profiles without a print format
		pos_profiles = frappe.get_all(
			"POS Profile",
			filters={"print_format": ["in", ["", None]]},
			fields=["name"]
		)

		if pos_profiles:
			updated_count = 0
			for profile in pos_profiles:
				try:
					frappe.db.set_value(
						"POS Profile",
						profile.name,
						"print_format",
						"POS Next Receipt",
						update_modified=False
					)
					if not quiet:
						log_message(f"Set default print format for: {profile.name}", level="info", indent=1)
					updated_count += 1
				except Exception as e:
					log_message(f"Error updating POS Profile {profile.name}: {str(e)}", level="error", indent=1)

			if updated_count > 0 and not quiet:
				log_message(f"Updated {updated_count} POS Profile(s) with default print format", level="success")

	except Exception as e:
		log_message(f"Error setting up default print format: {str(e)}", level="error")
		frappe.log_error(
			title="Default Print Format Setup Error",
			message=frappe.get_traceback()
		)


def log_message(message, level="info", indent=0):
	"""
	Standardized logging function with consistent formatting.

	Args:
		message (str): The message to log
		level (str): Log level - info, success, warning, error
		indent (int): Indentation level (0, 1, 2, etc.)
	"""
	indent_str = "  " * indent

	prefixes = {
		"info": "[INFO]",
		"success": "[SUCCESS]",
		"warning": "[WARNING]",
		"error": "[ERROR]",
	}

	prefix = prefixes.get(level, "[INFO]")
	formatted_message = f"{indent_str}{prefix} {message}"

	# Print to console
	print(formatted_message)

	# Also log to frappe logger
	if level == "error":
		logger.error(message)
	elif level == "warning":
		logger.warning(message)
	else:
		logger.info(message)
