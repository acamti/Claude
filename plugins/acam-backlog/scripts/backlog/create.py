"""New items (epic, user-story, bug, task skills): the project's context, and creation guarded by the parent's status."""
import sys

from concepts import CONCEPTS, TASK_PARENT_LOCKED, free
from trackers import backend as t

KINDS = {"epic": "Epic", "story": "User story", "bug": "Bug", "task": "Task"}


def context(epic_id=None):
    """Project description, versions, each Epic with its stories and Bugs, and the Epic's full text when given."""
    print("PROJECT DESCRIPTION")
    print(t.project()["description"])
    for v in t.versions():
        print(f"VERSION {v['name']} ({v['status']})")
    every = t.items()
    for e in (i for i in every if i["type"] == "Epic"):
        print(f"EPIC #{e['id']} {e['subject']} ({e['status']})")
        for c in (i for i in every if i["parent"] == e["id"] and i["type"] in ("User story", "Bug")):
            print(f"  {'STORY' if c['type'] == 'User story' else 'BUG'} #{c['id']} {c['subject']} ({c['status']})")
    if epic_id:
        e = t.item(epic_id)
        print(f"\nEPIC #{e['id']} {e['subject']} — DESCRIPTION")
        print(e["description"])


def parent_lock(parent_id, child_type):
    """Status of a parent that needs the user's confirmation before adding a child of child_type, else None."""
    status = t.item(parent_id)["status"]
    locked = status in TASK_PARENT_LOCKED if child_type == "Task" else not free(status)
    return status if locked else None


def reopen(story_id):
    """Reopens a finished story that gets a Bug, so its delivery fixes it: a Closed or Tested User story goes to Test
    failed, and its Closed Epics to In progress. Returns the items changed."""
    story = t.item(story_id)
    if story["type"] != "User story" or story["status"] not in ("Closed", "Tested"):
        return []
    changed, i, status = [], story, "Test failed"
    while i:
        if i["status"] in ("Closed", "Tested"):
            changed.append(t.update(i["id"], status=status))
            print(f"REOPENED #{i['id']} {i['subject']}: {i['status']} -> {status}")
        i, status = t.item(i["parent"]) if i["parent"] else None, "In progress"
    return changed


def create(kind, specs):
    """Creates every spec once all pass their checks; a refusal creates none."""
    type_name = KINDS[kind]
    specs = specs if isinstance(specs, list) else [specs]
    required = ("subject", "description") + {"task": ("parent",), "bug": ("priority",)}.get(kind, ())
    errors = []
    for n, s in enumerate(specs, 1):
        missing = [k for k in required if not s.get(k)]
        if missing:
            errors.append(f"spec {n}: {', '.join(missing)} missing")
        elif s.get("priority") and s["priority"] not in CONCEPTS["priorities"]:
            errors.append(f"spec {n}: priority '{s['priority']}' unknown, use one of {', '.join(CONCEPTS['priorities'])}")
        elif kind == "epic" and s.get("parent"):
            errors.append(f"spec {n}: an Epic has no parent")
        elif s.get("parent") and not s.get("confirmed") and (locked := parent_lock(s["parent"], type_name)):
            errors.append(f"spec {n}: parent #{s['parent']} is {locked}: ask the user, then add \"confirmed\": true")
    if errors:
        sys.exit("NOTHING CREATED\n" + "\n".join(errors))
    for s in specs:
        version = s.get("version")
        if kind == "task" and not version:
            version = next(iter(t.item(s["parent"])["versions"]), None)  # a Task takes its parent's version
        i = t.create(type_name, s["subject"], s["description"], version, s.get("parent"))
        print(f"{kind.upper()} #{i['id']} {i['subject']} {t.url(i['id'])}")
        if s.get("priority") and s["priority"] != i["priority"]:  # after the line above: the item exists if this fails
            t.update(i["id"], priority=s["priority"])
        if kind == "bug" and s.get("parent"):
            reopen(s["parent"])
