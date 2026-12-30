# Copyright (c) 2026, Sowmiya and contributors
# For license information, please see license.txt

import frappe
from frappe.utils import cint, getdate
from weavora_apparels.rental import COMPANY, get_total

def execute(filters=None):

    frappe.only_for(["Rental Manager", "System Manager"])
    filters = filters or {}
    start = filters.get("from_date")
    end = filters.get("to_date")

    if start and end and getdate(start) > getdate(end):
        frappe.throw("Check the date range")

    columns = [
        "Serial No:Link/Serial No:165",
        "Income:Currency:120",
        "Maintenance:Currency:130",
        "Contribution:Currency:130",
        "Condition:Data:160",
        "Review:Data:110"
    ]
    data = []
    items = frappe.get_all("Item",filters={"item_group": "Rental Garments"},pluck="name")
    garments = frappe.get_list("Serial No",
        filters={"company": COMPANY,"item_code": ["in", items]},
        fields=["name", "custom_physical_condition"],
        limit_page_length=0)

    for garment in garments:
        income, expense = get_total(garment.name, start, end)
        contribution = income - expense
        condition = garment.custom_physical_condition or "Not Assessed"
        financial = expense > income
        physical = condition in ["Severely Damaged", "Irreparable"]
        review = "None"
        if financial and physical:
            review = "Combined"
        elif financial:
            review = "Financial"
        elif physical:
            review = "Physical"

        if cint(filters.get("only_review")) and review == "None":
            continue
        
        data.append([garment.name,income,expense,contribution,condition,review])
        return columns, data