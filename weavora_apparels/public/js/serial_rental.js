frappe.ui.form.on("Serial No", {
    async refresh(frm) {
        if (frm.is_new()) return;
        let item = await frappe.db.get_value("Item", frm.doc.item_code, "item_group")
        if (item.message.item_group !== "Rental Garments") return;
        if (frm.doc.company !== "Weavora Retail Pvt Ltd") return;
        if (!frappe.user_roles.includes("Rental Manager") &&
            !frappe.user_roles.includes("System Manager")) return;

        frm.add_custom_button("View Cost Recovery", () => {
            let d = new frappe.ui.Dialog({
                title: "Garment Cost Recovery",
                fields: [
                    {
                        label: "From Date",
                        fieldname: "start",
                        fieldtype: "Date"
                    },
                    {
                        label: "To Date",
                        fieldname: "end",
                        fieldtype: "Date"
                    },
                    {
                        fieldname: "result",
                        fieldtype: "HTML"
                    }
                ],
                primary_action_label: "Calculate",
                primary_action(values) {
                    frappe.call({
                        method: "weavora_apparels.rental.get_recovery",
                        args: {
                            serial_no: frm.doc.name,
                            start: values.start,
                            end: values.end
                        },
                        callback(r) {
                            let data = r.message;

                            d.fields_dict.result.$wrapper.html(`
                                <hr>
                                <p>Acquisition Cost: Rs.${data.cost ?? "-"}</p>
                                <p>Rental Income: Rs.${data.income}</p>
                                <p>Maintenance Cost: Rs.${data.expense}</p>
                                <p>Net Contribution: Rs.${data.net}</p>
                                <p>Recovery: ${data.recovery ?? "-"}%</p>
                                <p>Remaining Cost: Rs.${data.remaining ?? "-"}</p>
                                <p>Margin: ${data.margin ?? "-"}%</p>
                                <b>Status: ${data.status}</b>
                            `);
                        }
                    });
                }
            });

            d.show();
        });
    }
});