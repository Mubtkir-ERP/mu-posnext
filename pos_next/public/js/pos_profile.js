// Copyright (c) 2026, Mubtkir and contributors
// For license information, please see license.txt

frappe.ui.form.on("POS Profile", {
	refresh(frm) {
		move_accounting_sections_under_settings(frm);
	},
});

function move_accounting_sections_under_settings(frm) {
	const settings_section = frm.fields_dict.section_break_14?.$wrapper;
	const accounts_section = frm.fields_dict.section_break_23?.$wrapper;
	const dimensions_section = frm.fields_dict.accounting_dimensions_section?.$wrapper;

	if (!settings_section || !accounts_section) {
		return;
	}

	accounts_section.insertAfter(settings_section);
	if (dimensions_section) {
		dimensions_section.insertAfter(accounts_section);
	}
}
