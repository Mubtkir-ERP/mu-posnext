// Copyright (c) 2026, Mubtkir and contributors
// For license information, please see license.txt

frappe.ui.form.on("POS Profile", {
	refresh(frm) {
		arrange_top_section(frm);
		arrange_users_and_payments(frm);
		arrange_profile_settings_section(frm);
		arrange_print_settings_section(frm);
		move_accounting_sections_under_settings(frm);
	},
});

function arrange_top_section(frm) {
	// Move Country into the middle column right after Warehouse without touching Disabled
	const country = frm.fields_dict.country?.$wrapper;
	const warehouse = frm.fields_dict.warehouse?.$wrapper;
	if (country && warehouse) {
		country.insertAfter(warehouse);
	}
}

function arrange_users_and_payments(frm) {
	// Place Payments table side-by-side next to Applicable for Users
	const users_ctrl = frm.fields_dict.applicable_for_users?.$wrapper;
	const payments_ctrl = frm.fields_dict.payments?.$wrapper;
	if (!users_ctrl || !payments_ctrl) {
		return;
	}

	const users_section = users_ctrl.closest(".form-section");
	const payments_section = payments_ctrl.closest(".form-section");
	if (!users_section.length) {
		return;
	}

	const section_body = users_section.find("> .section-body");
	let cols = section_body.find("> .form-column");
	if (cols.length < 2) {
		section_body.append('<div class="form-column col-sm-6"></div>');
		cols = section_body.find("> .form-column");
	}
	cols.removeClass("col-sm-12 col-sm-4 col-sm-3").addClass("col-sm-6");
	cols.eq(0).append(users_ctrl);
	cols.eq(1).append(payments_ctrl);

	if (payments_section.length && !payments_section.is(users_section)) {
		if (payments_section.find(".frappe-control").length === 0) {
			payments_section.hide();
		}
	}
}

function arrange_three_column_section(frm, section_fieldname, columns_spec) {
	const section_wrapper = frm.fields_dict[section_fieldname]?.$wrapper;
	if (!section_wrapper || !section_wrapper.length) {
		return;
	}

	const section_body = section_wrapper.find("> .section-body");
	if (!section_body.length) {
		return;
	}

	let cols = section_body.find("> .form-column");
	while (cols.length < 3) {
		section_body.append('<div class="form-column col-sm-4"></div>');
		cols = section_body.find("> .form-column");
	}
	cols.slice(0, 3).removeClass("col-sm-12 col-sm-6 col-sm-3").addClass("col-sm-4");

	columns_spec.forEach((fieldnames, col_idx) => {
		const target_col = cols.eq(col_idx);
		fieldnames.forEach((fieldname) => {
			const ctrl = frm.fields_dict[fieldname]?.$wrapper;
			if (ctrl && ctrl.length) {
				target_col.append(ctrl);
			}
		});
	});
}

function arrange_profile_settings_section(frm) {
	arrange_three_column_section(frm, "section_break_14", [
		[
			"update_stock",
			"validate_stock_on_save",
			"posa_block_sale_beyond_available_qty",
			"auto_add_item_to_cart",
			"hide_unavailable_items",
		],
		[
			"ignore_pricing_rule",
			"allow_rate_change",
			"allow_discount_change",
			"mu_allow_item_discount",
			"mu_allow_additional_discount",
		],
		[
			"mu_max_discount_percent",
			"mu_use_percentage_discount",
			"allow_partial_payment",
			"posa_cash_mode_of_payment",
		],
	]);
}

function arrange_print_settings_section(frm) {
	arrange_three_column_section(frm, "section_break_16", [
		[
			"letter_head",
			"tc_name",
			"select_print_heading",
			"print_format",
			"print_receipt_on_order_complete",
		],
		[
			"mu_default_print_method",
			"mu_thermal_print_format",
			"mu_cashier_printer",
		],
		[
			"mu_a4_print_format",
			"mu_closing_print_format",
			"mu_delivery_print_format",
			"mu_allow_whatsapp_invoice",
		],
	]);
}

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
