"""The whole project in context, its changes since the last load, and guarded edits across it (backlog skill).

Snapshot: %LOCALAPPDATA%\\claude-backlog\\snapshots\\<project>.json (~/.local/state/... elsewhere): each item's
updated stamp, and the project's under "project", at the last load, changes, or update.
"""
import json
import os
import re
import sys
from pathlib import Path

from concepts import CONCEPTS, DONE, free
from trackers import backend as t
from backlog.create import parent_lock, reopen

SNAPSHOTS = Path(os.environ.get("LOCALAPPDATA") or Path.home() / ".local" / "state") / "claude-backlog" / "snapshots"
TYPE_ORDER = {"Epic": 0, "User story": 1, "Bug": 2, "Task": 3}
FIELDS = {"status": "statuses", "priority": "priorities", "version": "versions"}


def _block(i, titles_only):
    lock = "" if free(i["status"]) else " · LOCKED"
    parent = f"#{i['parent']}" if i["parent"] else "—"
    lines = [f"=== #{i['id']} [{i['type']}] {i['subject']}",
             f"status {i['status']}{lock} · priority {i['priority']} · version {', '.join(i['versions']) or '—'} "
             f"· parent {parent} · updated {i['updated'][:10]}"]
    if not titles_only:
        lines += [i["description"].strip(), ""]
    return "\n".join(lines)


def _tree_order(items):
    by_id = {i["id"]: i for i in items}
    children = {}
    for i in items:
        children.setdefault(i["parent"] if i["parent"] in by_id else None, []).append(i)
    ordered = []

    def walk(key):
        for i in sorted(children.get(key, []), key=lambda i: (TYPE_ORDER.get(i["type"], 9), i["id"])):
            ordered.append(i)
            walk(i["id"])
    walk(None)
    return ordered


def _snapshot_path(p):
    # A Gitea or GitHub identifier is owner/repo; characters a file name cannot hold become _
    return SNAPSHOTS / (re.sub(r'[\\/:*?"<>|]', "_", p["identifier"]) + ".json")


def _write_snapshot(p, snapshot):
    SNAPSHOTS.mkdir(parents=True, exist_ok=True)
    _snapshot_path(p).write_text(json.dumps({str(k): v for k, v in snapshot.items()}, indent=0), encoding="utf-8")


def _read_snapshot(p):
    path = _snapshot_path(p)
    if not path.exists():
        sys.exit(f"No snapshot for {p['identifier']}: run load first")
    return {(k if k == "project" else int(k)): v for k, v in json.loads(path.read_text(encoding="utf-8")).items()}


def _save(p, items):
    _write_snapshot(p, {**{i["id"]: i["updated"] for i in items}, "project": p["updated"]})


def _out(out_dir, name):
    folder = Path(out_dir)
    folder.mkdir(parents=True, exist_ok=True)
    return folder / name


def _boards():
    lines = []
    for b in t.boards():
        lines.append(f"### Board {b['name']}")
        for c in b["columns"]:
            filters = " · ".join(f"{k} {', '.join(v)}" for k, v in c["filters"].items())
            lines.append(f"- Column {c['name']} ({filters}): " + (", ".join(f"#{i}" for i in c["cards"]) or "empty"))
    return lines


def load(out_dir, titles_only):
    p = t.project()
    items = t.items()
    head = [f"# {p['name']} ({p['identifier']}) — {p['url']}", "", p["description"], "",
            "## Versions"] + [f"- {v['name']} ({v['status']})" for v in t.versions()]
    head += ["", "## Boards (cards in display order)"] + (_boards() or ["none"])
    head += ["", f"## Items ({len(items)}) — LOCKED (status {', '.join(CONCEPTS['statuses'])}) = "
                 "ask the user before changing; any other status is free", ""]
    out = _out(out_dir, "backlog.md")
    out.write_text("\n".join(head + [_block(i, titles_only) for i in _tree_order(items)]) + "\n", encoding="utf-8")
    _save(p, items)
    locked = sum(not free(i["status"]) for i in items)
    print(f"WROTE {out} ({out.stat().st_size} bytes, {len(items)} items, {locked} locked)")


def changes(out_dir):
    p = t.project()
    before = _read_snapshot(p)
    items = t.items()
    now = {i["id"]: i for i in items}
    changed = [i for i in _tree_order(items) if before.get(i["id"]) != i["updated"]]
    removed = sorted(k for k in set(before) - set(now) if k != "project")
    project_changed = before.get("project") != p["updated"]
    lines = [f"CHANGED project (description below)\n{p['description']}\n"] if project_changed else []
    lines += [f"{'NEW' if i['id'] not in before else 'CHANGED'} " + _block(i, False) for i in changed]
    lines += [f"REMOVED #{k}" for k in removed]
    out = _out(out_dir, "backlog-changes.md")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")
    _save(p, items)
    if project_changed:
        print("CHANGED project")
    for i in changed:
        print(f"{'NEW' if i['id'] not in before else 'CHANGED'} #{i['id']} [{i['type']}] {i['subject']} ({i['status']})")
    for k in removed:
        print(f"REMOVED #{k}")
    print(f"WROTE {out}" if changed or removed or project_changed else "NO CHANGES")


def update(spec, confirmed):
    """Applies every change once all pass their checks; one refusal applies nothing."""
    p = t.project()
    snapshot = _read_snapshot(p)
    known = {kind: t.available(kind) for kind in FIELDS.values()}
    plan, blocked = [], []
    if "project_description" in spec and p["updated"] != snapshot.get("project"):
        blocked.append("STALE project changed in the tracker since the last load: run changes, reread it")
    for c in spec.get("changes", []):
        for field, kind in FIELDS.items():
            if c.get(field) and c[field] not in known[kind]:
                blocked.append(f"UNKNOWN #{c['id']} {field} '{c[field]}'. Available: {', '.join(known[kind])}")
        i = t.item(c["id"])
        if snapshot.get(i["id"]) != i["updated"]:
            blocked.append(f"STALE #{i['id']} changed in the tracker since the last load: run changes, reread it")
            continue
        reasons = []
        if not free(i["status"]):
            reasons.append(f"status {i['status']}")
        if c.get("status") and not free(c["status"]):
            reasons.append(f"new status {c['status']}")
        if c.get("parent") and (locked := parent_lock(c["parent"], i["type"])):
            reasons.append(f"new parent #{c['parent']} is {locked}")
        if reasons and i["id"] not in confirmed:
            blocked.append(f"LOCKED #{i['id']} {i['subject']}: {'; '.join(reasons)}")
        plan.append(c)
    if blocked:
        sys.exit("NOTHING APPLIED\n" + "\n".join(blocked))
    for c in plan:
        fields = {k: v for k, v in c.items() if k in ("subject", "description", "version", "parent")}
        fields.update({k: c[k] for k in ("status", "priority") if c.get(k)})
        i = t.update(c["id"], **fields)
        snapshot[i["id"]] = i["updated"]
        print(f"UPDATED #{i['id']} {i['subject']} {t.url(i['id'])}")
        if c.get("parent") and i["type"] == "Bug" and i["status"] not in DONE:
            snapshot.update({r["id"]: r["updated"] for r in reopen(c["parent"])})
    if "project_description" in spec:
        snapshot["project"] = t.set_description(spec["project_description"])
        print(f"UPDATED project description {p['url']}")
    _write_snapshot(p, snapshot)
