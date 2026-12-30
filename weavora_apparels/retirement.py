import frappe
from frappe.utils import now_datetime

ACTIVE = "In Rental Service"
PENDING = "Pending Review"
APPROVED = "Approved for Retirement"
SALE_WAREHOUSE = "Seconds Sale - WRPL"
COMPANY="Weavora Retail Pvt Ltd"

def is_rental(item):
    return frappe.db.get_value("Item", item, "item_group") == "Rental Garments"

def check_serial(doc, method=None):
    if doc.company != COMPANY or not is_rental(doc.item_code):
        return

    old = doc.get_doc_before_save()
    condition = (old and old.custom_physical_condition) or "Not Assessed"
    if condition != (doc.custom_physical_condition or "Not Assessed"):
        frappe.only_for("QC Inspector")

    doc.custom_approved_by = old.custom_approved_by if old else None
    doc.custom_approved_date__time = old.custom_approved_date__time if old else None
    if not old:
        doc.custom_rental_lifecycle_status = ACTIVE
        doc.custom_retirement_decision = None
        return

    before = old.custom_rental_lifecycle_status or ACTIVE
    after = doc.custom_rental_lifecycle_status or ACTIVE
    doc.custom_rental_lifecycle_status = after
    decision = doc.custom_retirement_decision or ""
    requesting = before == ACTIVE and after == PENDING
    approving = before == PENDING and after == APPROVED
    if not requesting and (doc.custom_review_reason or "") != (old.custom_review_reason or ""):
        frappe.throw("Change the reason only when requesting review")
    if not approving and decision != (old.custom_retirement_decision or ""):
        frappe.throw("Choose the decision only during approval")
    if before == after:
        return

    if (requesting or approving) and not (doc.custom_review_reason or "").strip():
        frappe.throw("Enter a review reason")
    frappe.only_for("Rental Manager" if requesting else "Retail Manager")
    if approving:
        if decision not in ["Seconds Sale", "Disposal"]:
            frappe.throw("Choose Seconds Sale or Disposal")
        if decision == "Seconds Sale" and doc.custom_physical_condition == "Irreparable":
            frappe.throw("Irreparable garments cannot be sold")
        doc.custom_approved_by = frappe.session.user
        doc.custom_approved_date__time = now_datetime()
        return
    if before == APPROVED and after == PENDING:
        if decision and old.custom_approved_by and old.custom_approved_date__time:
            frappe.throw("Only incomplete approvals can be reopened")
        if not doc.warehouse or doc.warehouse == SALE_WAREHOUSE:
            frappe.throw("Check the garment's warehouse before reopening")
    elif not requesting and not (before == PENDING and after == ACTIVE):
        frappe.throw("Invalid status change")
    doc.custom_retirement_decision = None
    doc.custom_approved_by = None
    doc.custom_approved_date__time = None

def check_transfer(doc, method=None):
    if doc.company != COMPANY or doc.purpose not in ["Material Transfer", "Material Issue"]:
        return

    sale = doc.purpose == "Material Transfer"
    decision = "Seconds Sale" if sale else "Disposal"
    for row in doc.items:
        if sale and row.t_warehouse != SALE_WAREHOUSE:
            continue
        if not is_rental(row.item_code):
            continue
        frappe.only_for("Stock User")
        if sale and row.s_warehouse != "FG Rental Garments - WRPL":
            frappe.throw("Transfer from rental stock only")

        bundles = frappe.get_all("Serial and Batch Bundle", pluck="name", filters={
            "company": COMPANY, "voucher_type": "Stock Entry", "voucher_no": doc.name,
            "voucher_detail_no": row.name, "type_of_transaction": "Outward",
            "item_code": row.item_code, "warehouse": row.s_warehouse,
            "docstatus": 1, "is_cancelled": 0
        })
        if len(bundles) != 1:
            frappe.throw("One valid outward bundle is required")

        bundle = frappe.get_doc("Serial and Batch Bundle", bundles[0])
        names = [entry.serial_no for entry in bundle.entries]
        if not names or not all(names) or len(names) != len(set(names)) or len(names) != row.transfer_qty:
            frappe.throw("Check serial numbers and quantity")

        for name in names:
            sn = frappe.get_doc("Serial No", name)
            if sn.company != COMPANY or sn.item_code != row.item_code:
                frappe.throw(f"Invalid garment {name}")
            if sn.custom_rental_lifecycle_status != APPROVED or sn.custom_retirement_decision != decision:
                frappe.throw(f"{name} needs approval for {decision}")
            if not sn.custom_approved_by or not sn.custom_approved_date__time:
                frappe.throw(f"Missing approval details for {name}")
            if sale and sn.custom_physical_condition == "Irreparable":
                frappe.throw(f"{name} cannot be sold")