// Copyright (c) 2026, Sowmiya and contributors
// For license information, please see license.txt

frappe.query_reports["Rental Garment Expiration Monitor"] = {
    filters: [
        {
            fieldname: "from_date",
            label: "From Date",
            fieldtype: "Date"
        },
        {
            fieldname: "to_date",
            label: "To Date",
            fieldtype: "Date"
        },
        {
            fieldname: "only_review",
            label: "Show Only Review Required",
            fieldtype: "Check",
            default: 0
        }
    ]
};