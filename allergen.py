import frappe

def missing_allergen(doc):
    prev = frappe.db.get_value("Job Card" , 
                {"workstation" : doc.workstation , 
                 "docstatus" : 1 ,
                 "name" : ["!=" , doc.name] } , 
                 "production_item" , 
                 order_by = "creation desc")

    if not prev:
        return None , set()
    
    return prev , get_allergen(prev) - get_allergen(doc.production_item)

def get_allergen(item):
    lst = frappe.get_all("Item Allergen" , 
        filters={"parent": item},
        pluck = "item_allergen"
    )
    if not lst:
        return set()

    return set(lst) 

def warn(doc):
    prev , allergen = missing_allergen(doc)
    if not allergen:
        return
    if allergen and not doc.custom_changeover_reference:
        frappe.throw("The previous item contain allergen .Please enter the changeover reference to proceed")


# import frappe
# from frappe import _
# from frappe.utils import add_days, date_diff, flt, now, now_datetime, today


# # =====================================================
# # CUS-01: Allergen management
# # =====================================================

# def get_allergens(item):
#     """Set of allergen names declared on an item."""
#     if not item:
#         return set()
#     return set(frappe.get_all(
#         "Item Allergen",
#         filters={"parent": item},
#         pluck="allergen",
#     ))


# def missing_allergens(doc):
#     """Return (previous_item, allergens the previous item had that this item lacks)."""
#     if not doc.workstation:
#         return None, set()

#     prev = frappe.db.get_value(
#         "Job Card",
#         {
#             "workstation": doc.workstation,
#             "docstatus": ["<", 2],
#             "name": ["!=", doc.name],
#         },
#         "production_item",
#         order_by="creation desc",
#     )
#     if not prev:
#         return None, set()

#     return prev, get_allergens(prev) - get_allergens(doc.production_item)


# def warn(doc, method=None):
#     """Job Card validate: show a warning on save."""
#     prev, missing = missing_allergens(doc)
#     if missing and not doc.custom_changeover_ref:
#         frappe.msgprint(
#             _("Previous product {0} on {1} contains: {2}. "
#               "Clean the line and enter a Changeover Reference.").format(
#                 prev, doc.workstation, ", ".join(sorted(missing))),
#             title=_("Allergen Warning"),
#             indicator="red",
#         )


# def block(doc, method=None):
#     """Job Card before_submit: stop submission until the reference is entered."""
#     prev, missing = missing_allergens(doc)
#     if missing and not doc.custom_changeover_ref:
#         frappe.throw(
#             _("Changeover Reference is required: {0} contains {1}.").format(
#                 prev, ", ".join(sorted(missing))),
#             title=_("Allergen Changeover"),
#         )


# # =====================================================
# # CUS-03: Production loss alert
# # =====================================================

# LOSS_THRESHOLD = 4  # percent
# def find_loss(doc):
#     i = doc.custom_input_weight or 0
#     o = doc.custom_output_weight or 0
#     diff = round((i - o)/i * 100, 2)
#     doc.custom_process_loss1 = diff

# def check_loss(doc, method=None):
#     doc.meta.get_field("custom_loss_reason").read_only = 0
#     """Stock Entry validate: compute loss, warn, and require a reason above the threshold."""
#     if doc.purpose != "Manufacture":
#         return

#     inp = doc.custom_input_weight or 0
#     out = doc.custom_output_weight or 0

#     if inp <= 0:
#         frappe.throw(_("Measured Input Weight must be greater than zero."))
#     if out < 0:
#         frappe.throw(_("Measured Good Output Weight cannot be negative."))
#     if out > inp:
#         frappe.throw(_("Good Output Weight cannot be more than Input Weight."))

#     loss = round((inp - out) / inp * 100, 2)
#     doc.custom_process_loss1 = loss

#     if loss > LOSS_THRESHOLD and not doc.custom_loss_reason:
#         frappe.msgprint(
#             _("Process loss is {0}%, above the {1}% limit. Please enter a Loss Reason.").format(
#                 loss, LOSS_THRESHOLD),
#             title=_("Production Loss Alert"),
#             indicator="red",
#         )
#         if not (doc.custom_loss_reason or "").strip():
#             frappe.throw(_("Loss Reason is required when process loss is above {0}%.").format(
#                 LOSS_THRESHOLD))


# # =====================================================
# # CUS-04: 30-day expiry alert
# # =====================================================
# EXPIRY_WINDOW_DAYS = 30   # use 10000 only for testing
# ALERT_ROLES = ["Stock Manager", "Sales Manager"]


# def get_recipients():
#     users = frappe.get_all(
#         "Has Role",
#         filters={
#             "role": ["in", ALERT_ROLES],
#             "parenttype": "User",
#         },
#         pluck="parent",
#         distinct=True,
#     )
#     if not users:
#         return []
#     return frappe.get_all(
#         "User",
#         filters={"name": ["in", users], "enabled": 1, "user_type": "System User"},
#         pluck="email",
#     )


# def get_expiring_batches():
#     """Batches with positive stock expiring within the window, per warehouse."""
#     from erpnext.stock.doctype.batch.batch import get_batch_qty

#     batches = frappe.get_all(
#         "Batch",
#         filters={
#             "expiry_date": ["between", [today(), add_days(today(), EXPIRY_WINDOW_DAYS)]],
#         },
#         fields=["name", "item", "expiry_date"],
#     )

#     rows = []
#     for b in batches:
#         stock_list = get_batch_qty(b.name) or []
#         for stock in stock_list:
#             if flt(stock.get("qty")) > 0:
#                 rows.append(frappe._dict(
#                     batch=b.name,
#                     item_code=b.item,
#                     expiry_date=b.expiry_date,
#                     warehouse=stock.get("warehouse"),
#                     qty=flt(stock.get("qty")),
#                 ))
#     return rows


# def already_alerted(batch, expiry_date):
#     return frappe.db.exists(
#         "Expiry Alert Log", {"batch": batch, "expiry_date": expiry_date}
#     )


# def send_expiry_alerts():
#     """Daily scheduler job."""
#     try:
#         # Filter once, so the email and the log always use the same rows
#         rows = [
#             r for r in get_expiring_batches()
#             if r.get("batch") and not already_alerted(r.batch, r.expiry_date)
#         ]
#         if not rows:
#             return

#         recipients = get_recipients()
#         if not recipients:
#             frappe.log_error("No recipients for expiry alert", "Expiry Alert")
#             return

#         for r in rows:
#             r["days_left"] = date_diff(r.expiry_date, today())

#         # Render the Email Template
#         template = frappe.get_doc("Email Template", "Expiry Alert")
#         mail = template.get_formatted_email({
#             "rows": rows,
#             "count": len(rows),
#             "days": EXPIRY_WINDOW_DAYS,
#         })

#         # Send first. If this fails, nothing is logged and the next run retries.
#         frappe.sendmail(
#             recipients=recipients,
#             subject=mail["subject"],
#             message=mail["message"],
#             now=True,
#         )

#         # Log only after a successful send (one log per batch + expiry date)
#         pairs = {(r.batch, r.expiry_date) for r in rows}
#         for batch, expiry in pairs:
#             frappe.get_doc({
#                 "doctype": "Expiry Alert Log",
#                 "batch": batch,
#                 "expiry_date": expiry,
#                 "alerted_on": now_datetime(),
#                 "recipients": ", ".join(recipients),
#             }).insert(ignore_permissions=True)
#         frappe.db.commit()

#     except Exception:
#         frappe.log_error(frappe.get_traceback(), "Expiry Alert Failed")


# # =====================================================
# # CUS-05: FSSAI / compliance reminders
# # =====================================================
# def send_compliance_reminders():
#     """Daily scheduler job: one reminder per record per due date."""
#     records = frappe.get_all(
#         "Food Compliance Record",
#         fields=["name", "document_type", "document_number", "facility",
#                 "due_date", "responsible_user", "reminder_days", "last_reminded_for"],
#     )

#     for r in records:
#         try:
#             days_left = date_diff(r.due_date, today())
#             if days_left > (r.reminder_days or 30):
#                 continue                      # not within the lead time yet
#             if r.last_reminded_for == r.due_date:
#                 continue                      # already reminded for this due date

#             status = "is overdue" if days_left < 0 else "is due in {0} day(s)".format(days_left)

#             frappe.sendmail(
#                 recipients=[r.responsible_user],
#                 subject=_("{0} {1} {2}").format(r.document_type, r.document_number, status),
#                 message=(
#                     "<p>{0} <b>{1}</b> for <b>{2}</b> {3} (due date {4}).</p>"
#                     "<p>Please renew it and update the Due Date on the record.</p>"
#                 ).format(r.document_type, r.document_number, r.facility,
#                          status, frappe.utils.formatdate(r.due_date)),
#                 reference_doctype="Food Compliance Record",
#                 reference_name=r.name,
#                 now=True,
#             )

#             # Write only after a successful send, so a failed send retries next run
#             frappe.db.set_value("Food Compliance Record", r.name,
#                                 "last_reminded_for", r.due_date)
#             frappe.db.commit()
#         except Exception:
#             frappe.log_error(frappe.get_traceback(), "Compliance Reminder Failed: " + r.name)


# # =====================================================
# # CUS-08: Complaint-driven BOM revision
# # =====================================================

# COMPLAINT_THRESHOLD = 2
# COMPLAINT_WINDOW_DAYS = 30
# PRODUCTION_ROLE = "Manufacturing Manager"   # or "Production Manager" if you created it


# def get_production_manager():
#     """First enabled user holding the production role."""
#     users = frappe.get_all("Has Role",
#         filters={"role": PRODUCTION_ROLE},
#         pluck="parent")
#     if not users:
#         return None


# def count_complaints(item):

#     since = add_days(today(), -30)

#     batches = frappe.get_all(
#         "Batch",
#         filters={"item": item},
#         pluck="name"
#     )

#     if not batches:
#         return 0

#     complaints = frappe.db.count(
#         "Issue",
#         {
#             "custom_batch_no": ["in", batches],
#             "custom_verified": 1,
#             "custom_defect_category": "Recipe-related",
#             "creation": [">=", since]
#         }
#     )

#     return complaints



# def create_recipe_request(item, count):
#     """Create one request for the item (if none is open) and assign it."""
#     if frappe.db.exists("Recipe Change Request", {
#         "item": item,
#         "workflow_state": ["not in", ["Active", "Rejected"]],
#     }):
#         return None

#     doc = frappe.get_doc({
#         "doctype": "Recipe Change Request",
#         "item": item,
#         "complaint_count": count,
#         "window_days": COMPLAINT_WINDOW_DAYS,
#         "current_bom": frappe.db.get_value(
#             "BOM", {"item": item, "is_default": 1, "docstatus": 1}, "name"),
#         # proposed_bom is intentionally left empty
#     }).insert(ignore_permissions=True)

#     manager = get_production_manager()

#     if manager:
#         from frappe.desk.form.assign_to import add as assign
#         assign({
#             "assign_to": [manager ,],
#             "doctype": doc.doctype,
#             "name": doc.name,
#             "description": ("{0} verified recipe complaints for {1} in {2} days. "
#                              "Investigate and propose a revised BOM.").format(
#                 count, item, COMPLAINT_WINDOW_DAYS),
#         })
#     else:
#         frappe.log_error("No user has role " + PRODUCTION_ROLE, "Recipe Request Not Assigned")
#     return doc 


# def check_complaint_threshold(doc):
#     """Issue on_update: create the request as soon as the threshold is reached."""
#     if not (doc.get("custom_verified") and doc.get("custom_batch_no")
#             and doc.get("custom_defect_category") == "Recipe-related"):
#         return
#     item = frappe.db.get_value("Batch", doc.custom_batch_no, "item")
#     if not item:
#         return
#     count = count_complaints(item)
#     if count >= COMPLAINT_THRESHOLD:
#         create_recipe_request(item, count)    


# # ct = 5
# # w  = 30

# # def check_count(batch, item):
# #     since = add_days(today() , -30)
# #     b = frappe.get_all("Batch" , filters = {"item" : item} , pluck="name")
# #     complaint = frappe.db.count("Issue" , {
# #         "custom_batch_no" : ["in" , "batch"] , 
# #         "custom_verified" : 1 ,
# #         "custom_defect_category" : "Recipe-related" ,
# #         "creation": [">=" , "since"]

# #     }) 


# # # def create_recipe_request(item , count):


     
# # def check_complaint_threshold(doc):
# #     if not doc.custom_verfied or not doc.custom_batch_no or doc.custom_defect_category != "Recipe-related":
# #         return
# #     item = frappe.db.get_value("Batch" , doc.custom_batch_no , "item")
# #     cnt = check_count(doc.custom_batch_no , item)
# #     if(cnt>= ct):
# #         create_recipe_request(item , cnt)

# #     return doc






