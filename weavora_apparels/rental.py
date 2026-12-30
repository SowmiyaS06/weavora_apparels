import frappe
from frappe.utils import flt,getdate

COMPANY="Weavora Retail Pvt Ltd"
RENT="Garment Rental Income - WRPL"
CLEAN="Garment Cleaning Expense - WRPL"
REPAIR="Garment Repair Expense - WRPL"

def get_incoming_rate(serial):
    rows = frappe.db.sql("""
        select a.incoming_rate, b.voucher_type, b.voucher_no
        from `tabSerial and Batch Entry` a join `tabSerial and Batch Bundle` b ON a.parent = b.name
        where a.serial_no = %s and b.company = %s
        and b.docstatus = 1 and b.is_cancelled = 0
        and b.type_of_transaction = 'Inward' and a.qty > 0
        order by b.posting_datetime, b.creation LIMIT 1""", (serial, COMPANY), as_dict=True)

    if rows and rows[0].voucher_type == "Stock Entry":
        receipt = {"name": rows[0].voucher_no,"purpose": "Material Receipt","company": COMPANY,"docstatus": 1}
        if frappe.db.exists("Stock Entry", receipt):
            return flt(rows[0].incoming_rate)
    return 0

def get_total(serial,start=None,end=None):
    filters={"company": COMPANY, "rental_garment": serial,"is_cancelled": 0, "account": ["in", [RENT, CLEAN, REPAIR]]}
    if start and end:
        if(getdate(start)>getdate(end)):
            frappe.throw("Check the date range")
        filters["posting_date"] = ["between", [getdate(start), getdate(end)]]
    elif start:
        filters["posting_date"] = [">=", getdate(start)]
    elif end:
        filters["posting_date"] = ["<=", getdate(end)]

    income = expense = 0
    rows = frappe.get_all("GL Entry", filters=filters,
                          fields=["account", "credit", "debit"])
    for row in rows:
        if row.account == RENT:
            income += flt(row.credit) - flt(row.debit)
        else:
            expense += flt(row.debit) - flt(row.credit)
    return income, expense

@frappe.whitelist()
def get_recovery(serial_no, start=None, end=None):
    frappe.only_for(["Rental Manager", "System Manager"])
    if not isinstance(serial_no, str) or not serial_no:
        frappe.throw("Select a Serial No")
    doc = frappe.get_doc("Serial No", serial_no)
    doc.check_permission("read")
    item_group = frappe.db.get_value("Item", doc.item_code, "item_group")
    if doc.company != COMPANY or item_group != "Rental Garments":
        frappe.throw("Select a WRPL rental garment")

    cost = get_incoming_rate(serial_no)
    income, expense = get_total(serial_no, start, end)
    net = income - expense
    status = "Recovered" if net >= cost else "Unrecovered"
    return {
        "income": income, "expense": expense, "net": net,
        "cost": cost if cost > 0 else None,
        "recovery": round(net * 100 / cost, 2) if cost > 0 else None,
        "remaining": max(cost - net, 0) if cost > 0 else None,
        "margin": round(net * 100 / income, 2) if income else None,
        "status": status if cost > 0 else "Check cost"
    }