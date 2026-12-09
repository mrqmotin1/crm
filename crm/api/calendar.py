"""Calendar page (crm fork, Mondaysys, Dec 2026): CRM tasks with a time, in month / week / day views, one colour per
person. Apps can supply the items and behaviour through hooks (the last one registered wins):
	crm_calendar_events(start, end) -> [item]     crm_calendar_people() -> [{user, name, color}]
	crm_calendar_move(id, start, notify) -> {...}  crm_calendar_action(id, action) -> {...}
	crm_calendar_new(start, reference_doctype, reference_name, person, title, demo_type, notify) -> {id}
	crm_calendar_reschedule(id, start, reason, notify, person) -> {...}   crm_calendar_unscheduled() -> [row]
A row of "Needs a time": {lead, label, owner, owner_name, why, requested_at, demo_type}.
An item: {id, title, start, end, color, person, person_name, kind, kind_label, status, reference_doctype, reference_name,
record_label, movable, actions: [{key, label}], ...extra fields the side panel shows when present (meet_link, phone…)}.
Without an app: open and done tasks of leads and deals that have a time, coloured by assignee."""

from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import get_datetime

PALETTE = ("blue", "green", "violet", "orange", "cyan", "pink", "amber")


def _hook(name):
	methods = frappe.get_hooks(name)
	return frappe.get_attr(methods[-1]) if methods else None


def _check():
	if not frappe.has_permission("CRM Task", "read"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)


@frappe.whitelist()
def get_people():
	_check()
	hook = _hook("crm_calendar_people")
	if hook:
		return hook()
	users = sorted(set(frappe.get_all("CRM Task", filters={"assigned_to": ("is", "set")}, pluck="assigned_to", distinct=True)))
	return [{"user": u, "name": frappe.db.get_value("User", u, "full_name") or u, "color": PALETTE[i % len(PALETTE)]}
		for i, u in enumerate(users)]


@frappe.whitelist()
def get_events(start: str, end: str):
	_check()
	hook = _hook("crm_calendar_events")
	if hook:
		return hook(start=start, end=end)
	colours = {p["user"]: p["color"] for p in get_people()}
	out = []
	for t in frappe.get_all("CRM Task", filters={"due_date": ("between", [get_datetime(start), get_datetime(end)]),
			"status": ("in", ("Backlog", "Todo", "In Progress", "Done"))},
			fields=["name", "title", "status", "due_date", "assigned_to", "reference_doctype", "reference_docname"], limit=2000):
		at = get_datetime(t.due_date)
		if at.hour == 0 and at.minute == 0:
			continue
		open_ = t.status != "Done"
		out.append({
			"id": t.name, "title": t.reference_docname or t.title, "type_label": _("Task"), "icon": "phone",
			"subtitle": t.title, "task_title": t.title,
			"start": str(at), "end": str(at + timedelta(minutes=30)), "kind": "task", "kind_label": _("Task"),
			"status": "open" if open_ else "done", "person": t.assigned_to,
			"person_name": frappe.db.get_value("User", t.assigned_to, "full_name") if t.assigned_to else None,
			"color": colours.get(t.assigned_to) or "gray", "reference_doctype": t.reference_doctype,
			"reference_name": t.reference_docname, "record_label": t.reference_docname,
			"movable": open_ and frappe.has_permission("CRM Task", "write", doc=t.name),
			"actions": [{"key": "done", "label": _("Mark done")}] if open_ else [],
		})
	return out


@frappe.whitelist(methods=["POST"])
def move_event(id: str | int, start: str, notify: int = 1):
	# Task names are numbers (autoincrement): the page sends 1081, not "1081"
	id = str(id)
	hook = _hook("crm_calendar_move")
	if hook:
		return hook(id=id, start=start, notify=notify)
	doc = frappe.get_doc("CRM Task", id)
	doc.check_permission("write")
	doc.due_date = get_datetime(start)
	doc.save()
	return {"start": str(doc.due_date)}


@frappe.whitelist(methods=["POST"])
def event_action(id: str | int, action: str):
	id = str(id)
	hook = _hook("crm_calendar_action")
	if hook:
		return hook(id=id, action=action)
	if action != "done":
		frappe.throw(_("Unknown action"))
	doc = frappe.get_doc("CRM Task", id)
	doc.check_permission("write")
	doc.status = "Done"
	doc.save()
	return {"status": "Done"}


@frappe.whitelist(methods=["POST"])
def reschedule_event(id: str | int, start: str, reason: str | None = None, notify: int = 1, person: str | None = None):
	"""The card's Reschedule: a new time (and presenter) with a reason (hook crm_calendar_reschedule; without it a move)."""
	id = str(id)
	hook = _hook("crm_calendar_reschedule")
	if hook:
		return hook(id=id, start=start, reason=reason, notify=notify, person=person)
	return move_event(id, start, notify)


@frappe.whitelist()
def get_unscheduled():
	"""Records that need a meeting time ("Needs a time" in the sidebar; hook crm_calendar_unscheduled)."""
	_check()
	hook = _hook("crm_calendar_unscheduled")
	return hook() if hook else []


@frappe.whitelist(methods=["POST"])
def new_event(start: str, reference_doctype: str, reference_name: str, person: str | None = None, title: str | None = None,
		demo_type: str | None = None, notify: int = 1):
	"""A click on an empty slot: a meeting at that time for a lead or deal (hook crm_calendar_new; without it a task)."""
	if reference_doctype not in ("CRM Lead", "CRM Deal"):
		frappe.throw(_("Pick a lead or a deal."))
	if not frappe.has_permission(reference_doctype, "write", doc=reference_name):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	hook = _hook("crm_calendar_new")
	if hook:
		return hook(start=start, reference_doctype=reference_doctype, reference_name=reference_name, person=person,
			title=title, demo_type=demo_type, notify=notify)
	doc = frappe.get_doc({"doctype": "CRM Task", "title": title or _("Meeting"), "reference_doctype": reference_doctype,
		"reference_docname": reference_name, "assigned_to": person or frappe.session.user, "due_date": get_datetime(start),
		"status": "Todo", "priority": "Medium"}).insert()
	return {"id": doc.name}
