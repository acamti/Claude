"""The backlog's ranking (prioritize-backlog skill): its context, then the whole order or one item's place.

plan.json:  {"order": [<id>, ...], "priorities": {"<id>": "<priority>", ...}, "dependencies": [<dependency>, ...]}
place.json: {"id": <id>, "before": <id it goes above, or null for the bottom>,
             "priorities": {"<id>": "<priority>", ...}, "dependencies": [<dependency>, ...]}
<dependency>: {"id": <dependent id>, "after": <prerequisite id>, "reason": "<one line, in the project's language>"}
"order" lists every ranked item (User stories in a free status and standalone Bugs), first = develop next.
"priorities" covers every item of "order" (rank), or the placed item and any prerequisite it raises (place).
"dependencies" holds only the new ones; each becomes "<id> follows <after>".
The current order is the ranking board's column holding the items; without a ranking board, nothing is ordered in
the tracker, and the current order is by priority, highest first, then id.
"""
import sys
from pathlib import Path

from concepts import CONCEPTS, free
from trackers import backend as t

PRIORITIES = CONCEPTS["priorities"]  # lowest first


def _items():
    return {i["id"]: i for i in t.items()}


def _ranked(items):
    """User stories in a free status, and Bugs in a free status whose parent is not a User story."""
    def under_story(i):
        return i["parent"] in items and items[i["parent"]]["type"] == "User story"
    return [i for i in items.values() if free(i["status"])
            and (i["type"] == "User story" or (i["type"] == "Bug" and not under_story(i)))]


def _dependencies(items, ranked_ids):
    """(dependent, prerequisite) pairs whose dependent is a ranked item: the only ones the ranking reads."""
    return t.dependencies(set(items), ranked_ids)


def _current_order(items):
    """(where, ids in their current order)."""
    ranked = _ranked(items)
    found = t.ranked_column({i["id"] for i in ranked})
    if found:
        return found
    level = {p: n for n, p in enumerate(PRIORITIES)}
    return "the priority order (no board)", [i["id"] for i in sorted(ranked, key=lambda i: (-level.get(i["priority"], -1), i["id"]))]


def _line(i):
    return f"#{i['id']} [{i['type']}] {i['subject']} ({i['status']})"


def context(out_dir):
    p = t.project()
    items = _items()
    ranked = _ranked(items)
    deps = _dependencies(items, {i["id"] for i in ranked})
    out = [f"# {p['name']} ({p['identifier']}) — backlog", "", p["description"], "",
           "## Versions"] + [f"- {v['name']} ({v['status']}, due {v['due'] or '—'})" for v in t.versions()]
    out += ["", f"## To rank ({len(ranked)})", ""]
    for i in sorted(ranked, key=lambda i: i["id"]):
        epic = items.get(i["parent"])
        bugs = [c for c in items.values() if c["parent"] == i["id"] and c["type"] == "Bug"]
        out += [f"=== {_line(i)}",
                f"priority {i['priority']} · version {', '.join(i['versions']) or '—'} · Epic {_line(epic) if epic else '—'}"]
        out += [f"DEPENDS ON {_line(items[b])}" for a, b in sorted(deps) if a == i["id"]]
        out += [f"BLOCKS {_line(items[a])}" for a, b in sorted(deps) if b == i["id"]]
        out += [f"CHILD BUG {_line(c)}" for c in bugs]
        out += [i["description"].strip(), ""]
    where, cards = _current_order(items)
    out += [f"## Current order — {where}"] + [f"{n}. {_line(items[k])} · priority {items[k]['priority']}"
                                               for n, k in enumerate(cards, 1) if k in items] + [""]
    others = [i for i in items.values() if i["type"] in ("Epic", "User story") and i not in ranked]
    out += ["## Outside the backlog (Epics and stories already started)"] + [f"- {_line(i)}" for i in others]
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    path = Path(out_dir) / "backlog-ranking.md"
    path.write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"WROTE {path} ({len(ranked)} items to rank, {len(deps)} existing dependencies)")


def _new_priorities(plan):
    return {int(k): v for k, v in plan.get("priorities", {}).items()}


def _order_errors(order, plan, items, deps, item=None):
    """New dependencies outside the project, and dependencies ranked above their prerequisite (only item's, if given)."""
    new = {(d["id"], d["after"]) for d in plan.get("dependencies", [])}
    errors = [f"dependency #{a} after #{b}: #{x} is not in this project" for a, b in sorted(new) for x in (a, b) if x not in items]
    rank = {k: n for n, k in enumerate(order)}
    errors += [f"#{a} is ranked before its prerequisite #{b}" for a, b in sorted(deps | new)
               if item in (None, a, b) and a in rank and b in rank and rank[a] < rank[b]]
    return errors


def _priority_errors(plan, items, ranked_ids, deps):
    """Unknown priorities, and prerequisites left below an item that waits on them (pairs touching a changed item)."""
    changed = _new_priorities(plan)
    errors = [f"#{k}: priority '{p}' unknown, use one of {', '.join(PRIORITIES)}" for k, p in changed.items() if p not in PRIORITIES]
    errors += [f"#{k} is not a backlog item to rank, so its priority stays" for k in changed if k not in ranked_ids]
    if errors:
        return errors
    prio = {k: changed.get(k, items[k]["priority"]) for k in ranked_ids}
    level = {p: n for n, p in enumerate(PRIORITIES)}
    new = {(d["id"], d["after"]) for d in plan.get("dependencies", [])}
    return [f"#{b} ({prio[b]}) is a prerequisite of #{a} ({prio[a]}): raise #{b} to at least {prio[a]}"
            for a, b in sorted(deps | new)
            if (a in changed or b in changed) and a in prio and b in prio
            and prio[a] in level and prio[b] in level and level[prio[b]] < level[prio[a]]]


def _apply(plan, items, deps):
    for k, p in _new_priorities(plan).items():
        if p != items[k]["priority"]:
            t.update(k, priority=p)
            print(f"PRIORITY #{k} {items[k]['priority']} -> {p}")
    for d in plan.get("dependencies", []):
        if (d["id"], d["after"]) not in deps:
            t.add_dependency(d["id"], d["after"], d.get("reason", ""))
            print(f"RELATION #{d['id']} follows #{d['after']}")


def rank(plan):
    items = _items()
    ranked_ids = {i["id"] for i in _ranked(items)}
    deps = _dependencies(items, ranked_ids)
    order = plan["order"]
    errors = [f"#{k} is not a backlog item to rank" for k in order if k not in ranked_ids]
    errors += [f"#{k} is missing from order" for k in sorted(ranked_ids - set(order))]
    errors += [f"#{k} appears twice in order" for k in sorted({k for k in order if order.count(k) > 1})]
    errors += [f"#{k} is missing from priorities" for k in order if k not in _new_priorities(plan)]
    errors += _order_errors(order, plan, items, deps)
    errors += _priority_errors(plan, items, ranked_ids, deps)
    if errors:
        sys.exit("NOTHING APPLIED\n" + "\n".join(errors))
    _current_order(items)  # stops before any write when the ranking board is missing
    _apply(plan, items, deps)
    # Free Bugs under a ranked story sit right after it, highest priority first.
    level = {p: n for n, p in enumerate(PRIORITIES)}
    sequence = []
    for k in order:
        bugs = [c for c in items.values() if c["parent"] == k and c["type"] == "Bug" and free(c["status"])]
        sequence += [k] + [c["id"] for c in sorted(bugs, key=lambda c: (-level.get(c["priority"], -1), c["id"]))]
    if not t.rank(sequence):
        print("NO BOARD: the order lives in the priorities and in chat")
    for n, k in enumerate(order, 1):
        print(f"{n}. #{k} {items[k]['subject']} ({_new_priorities(plan)[k]}) {t.url(k)}")


def place(plan):
    items = _items()
    item, before = plan["id"], plan.get("before")
    ranked_ids = {i["id"] for i in _ranked(items)}
    if item not in ranked_ids:
        sys.exit(f"NOTHING APPLIED\n#{item} is not a backlog item to rank")
    where, cards = _current_order(items)
    if item not in cards:
        sys.exit(f"NOTHING APPLIED\n#{item} is not in {where}")
    sequence = [k for k in cards if k != item]
    # A ranked item as anchor keeps the Bugs under a story right after it.
    if before is not None and (before not in sequence or before not in ranked_ids):
        sys.exit(f"NOTHING APPLIED\n#{before} is not a ranked item of {where}: "
                 + ", ".join(f"#{k}" for k in sequence if k in ranked_ids))
    sequence.insert(sequence.index(before) if before is not None else len(sequence), item)
    deps = _dependencies(items, ranked_ids)
    errors = _order_errors(sequence, plan, items, deps, item)
    errors += [f"#{item} is missing from priorities"] if item not in _new_priorities(plan) else []
    errors += _priority_errors(plan, items, ranked_ids, deps)
    if errors:
        sys.exit("NOTHING APPLIED\n" + "\n".join(errors))
    _apply(plan, items, deps)
    if not t.rank(sequence):
        print("NO BOARD: the order lives in the priorities and in chat")
    print(f"RANK {sequence.index(item) + 1}/{len(sequence)} in {where}: #{item} {items[item]['subject']} "
          f"({_new_priorities(plan)[item]}) {t.url(item)}")
