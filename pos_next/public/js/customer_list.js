(() => {
	const existing = frappe.listview_settings["Customer"] || {};
	const prevOnload = existing.onload;

	frappe.listview_settings["Customer"] = Object.assign({}, existing, {
		onload(listview) {
			if (typeof prevOnload === "function") {
				prevOnload.call(this, listview);
			}

			listview.page.add_action_item(__("Print QR Cards"), () => {
				const selected = listview.get_checked_items().map((d) => d.name);
				if (!selected.length) {
					frappe.msgprint(__("Please select at least one customer."));
					return;
				}

				frappe.call({
					method: "pos_next.operations.customer_branches.get_multiple_customers_qr_cards_html",
					args: { customers: selected },
					freeze: true,
					freeze_message: __("Generating QR cards..."),
					callback(r) {
						if (!r.message) return;
						const w = window.open("", "_blank");
						if (!w) {
							frappe.msgprint(__("Please allow popups to print QR cards."));
							return;
						}
						w.document.open();
						w.document.write(r.message);
						w.document.close();
					},
				});
			});
		},
	});
})();
