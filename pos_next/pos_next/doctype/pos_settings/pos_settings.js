// Copyright (c) 2024, BrainWise and contributors
// For license information, please see license.txt

frappe.ui.form.on("POS Settings", {
	refresh(frm) {
		// Ensure Tax Inclusive remains visible even if an older DB schema had it hidden
		frm.set_df_property("tax_inclusive", "hidden", 0);

		// Only allow selectable (leaf) customer groups as the default for new customers.
		frm.set_query("default_customer_group", function () {
			return { filters: { is_group: 0 } };
		});

		// Exclude the current POS Profile from the sync targets dropdown.
		frm.set_query("synced_pos_profiles", function () {
			if (!frm.doc.pos_profile) {
				return {};
			}
			return {
				filters: {
					name: ["!=", frm.doc.pos_profile],
				},
			};
		});

		// Set query for loyalty program filtered by POS Profile company
		frm.set_query("default_loyalty_program", function () {
			if (!frm.doc.__company) {
				return { filters: {} };
			}
			return {
				filters: {
					company: frm.doc.__company,
				},
			};
		});

		// Fetch company when form loads
		if (frm.doc.pos_profile) {
			fetch_pos_profile_company(frm);
		}
	},

	pos_profile(frm) {
		// Clear company-bound financial settings when POS Profile changes.
		frm.set_value("default_loyalty_program", "");
		frm.doc.__company = null;

		if (frm.doc.pos_profile) {
			fetch_pos_profile_company(frm);
		}
	},
});

function fetch_pos_profile_company(frm) {
	frappe.db.get_value("POS Profile", frm.doc.pos_profile, "company", (r) => {
		if (r && r.company) {
			frm.doc.__company = r.company;
		}
	});
}
