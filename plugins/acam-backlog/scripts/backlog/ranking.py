"""The backlog's order (shared/placement.md): its context, a new item's place, and the item to develop next.

place.json: {"id": <id>, "priority": "<its level; optional for a Bug, which keeps its own>",
             "before": <id it goes above, or null for the bottom; without this key, the place its level gives>,
             "dependencies": [{"id": <dependent id>, "after": <prerequisite id>, "reason": "<one line>"}, ...]}
A list of them places several new items in one run, in the list's order.
"dependencies" holds only the new ones; each becomes "<id> follows <after>".
Only the placed items change: the others keep their priority and their order.
The current order is the ranking board's column holding the items; without a ranking board, nothing is ordered in
the tracker, and the current order is by level, highest first, Bugs before stories, then id.
"""
import sys
from pathlib import Path

from concepts import CONCEPTS, DONE, free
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


def _weight(i, priority=None):
    """The item's weight in the order: the higher goes first; a Bug beats a story of its level."""
    priority = priority or i["priority"]
    return (PRIORITIES.index(priority) if priority in PRIORITIES else -1, i["type"] == "Bug")


def _current_order(items):
    """(where, ids in their current order)."""
    ranked = _ranked(items)
    found = t.ranked_column({i["id"] for i in ranked})
    if found:
        return found
    by_weight = sorted(sorted(ranked, key=lambda i: i["id"]), key=_weight, reverse=True)  # stable: equals stay by id
    return "the level order (no board)", [i["id"] for i in by_weight]


def _line(i):
    return f"#{i['id']} [{i['type']}] {i['subject']} ({i['status']})"


def context(out_dir):
    p = t.project()
    items = _items()
    ranked = _ranked(items)
    deps = _dependencies(items, {i["id"] for i in ranked})
    out = [f"# {p['name']} ({p['identifier']}) — backlog", "", p["description"], "",
           f"## Items ({len(ranked)})", ""]
    for i in sorted(ranked, key=lambda i: i["id"]):
        epic = items.get(i["parent"])
        bugs = [c for c in items.values() if c["parent"] == i["id"] and c["type"] == "Bug"]
        out += [f"=== {_line(i)}",
                f"priority {i['priority']} · Epic {_line(epic) if epic else '—'}"]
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
    print(f"WROTE {path} ({len(ranked)} items, {len(deps)} existing dependencies)")


def _slot(sequence, weights, weight, above, below):
    """The index in sequence for a new item of this weight, under every id of above and over every id of below (above
    wins when both can't hold): among those, the one contradicting the weights the least, the lowest on a tie."""
    first = max((sequence.index(k) + 1 for k in above if k in sequence), default=0)
    last = min((sequence.index(k) for k in below if k in sequence), default=len(sequence))

    def contradictions(n):
        return (sum(weights[k] < weight for k in sequence[:n]) + sum(weights[k] >= weight for k in sequence[n:]))
    return min(range(first, max(first, last) + 1), key=lambda n: (contradictions(n), -n))


def _spec_errors(spec, items, ranked_ids):
    item, errors = spec.get("id"), []
    if item not in ranked_ids:
        return [f"#{item} is not a backlog item to place (a User story or a standalone Bug, not started)"]
    priority = _level(spec, items)
    if priority not in PRIORITIES:
        errors.append(f"#{item}: priority '{priority}' unknown, use one of {', '.join(PRIORITIES)}")
    elif items[item]["type"] == "User story" and priority == "Immediate":
        errors.append(f"#{item}: Immediate belongs to Bugs, a User story is at most High")
    for d in spec.get("dependencies") or []:
        pair = (d.get("id"), d.get("after"))
        errors += [f"dependency #{pair[0]} after #{pair[1]}: #{x} is not in this project" for x in pair if x not in items]
        if item not in pair or pair[0] == pair[1]:
            errors.append(f"dependency #{pair[0]} after #{pair[1]}: it must link #{item} to another item")
    return errors


def _level(spec, items):
    it = items[spec["id"]]
    return spec.get("priority") or (it["priority"] if it["type"] == "Bug" else None)


def place(specs, plan_only=False):
    """Places each new item in turn. Those of the list still waiting for their place count for nothing in the others'."""
    specs = specs if isinstance(specs, list) else [specs]
    items = _items()
    ranked_ids = {i["id"] for i in _ranked(items)}
    new_ids = [s.get("id") for s in specs]
    errors = [line for s in specs for line in _spec_errors(s, items, ranked_ids)]
    errors += [f"#{k} appears twice" for k in sorted({k for k in new_ids if new_ids.count(k) > 1}, key=str)]
    if errors:
        sys.exit("NOTHING APPLIED\n" + "\n".join(errors))
    where, cards = _current_order(items)
    errors = [f"#{k} is not in {where}" for k in new_ids if k not in cards]
    if errors:
        sys.exit("NOTHING APPLIED\n" + "\n".join(errors))
    board = t.ranked_column(ranked_ids) is not None
    known = _dependencies(items, ranked_ids)
    deps = known | {(d["id"], d["after"]) for s in specs for d in s.get("dependencies") or []}
    # The ranked items are the anchors: a Bug under a story keeps its place right after it.
    order = [k for k in cards if k in ranked_ids and k not in new_ids]
    priorities = {k: items[k]["priority"] for k in order}
    sequence = [k for k in cards if k not in new_ids]

    def line(k):
        return f"{_line(items[k])} · priority {priorities[k]}" if k else "—"

    def links(item):
        """(what the item needs, what needs it)."""
        return {b for a, b in deps if a == item}, {a for a, b in deps if b == item}

    def conflicts(item, before, after):
        needs, needed_by = links(item)
        return [f"#{item} is above its prerequisite #{k}" for k in after if k in needs] \
            + [f"#{k} is above its prerequisite #{item}" for k in before if k in needed_by]
    for spec in specs:
        item = spec["id"]
        priorities[item] = _level(spec, items)
        weights = {k: _weight(items[k], priorities[k]) for k in order}
        weight = _weight(items[item], priorities[item])
        needs, needed_by = links(item)
        if not board:  # the tracker orders by level alone
            n = sum((weights[k], -k) > (weight, -item) for k in order)
        elif "before" in spec:
            before = spec["before"]
            if before is not None and before not in order:
                sys.exit(f"NOTHING APPLIED\n#{item}: #{before} is not a placed item of {where}: "
                         + ", ".join(f"#{k}" for k in order))
            n = order.index(before) if before is not None else len(order)
        else:
            n = _slot(order, weights, weight, needs, needed_by)
        if board and "before" in spec and (wrong := conflicts(item, order[:n], order[n:])):
            sys.exit("NOTHING APPLIED\n" + "\n".join(wrong))
        sequence.insert(sequence.index(order[n]) if n < len(order) else len(sequence), item)
        order.insert(n, item)
    for item in new_ids:  # read in the final order, once every new item has its place
        n, weight = order.index(item), _weight(items[item], priorities[item])
        print(f"{'PROPOSED' if plan_only else 'PLACE'} {n + 1}/{len(order)} in {where}: {line(item)}")
        print(f"ABOVE IT {line(order[n - 1] if n else None)}")
        print(f"BELOW IT {line(order[n + 1] if n + 1 < len(order) else None)}")
        for k in order[:n]:
            if k in links(item)[0] and _weight(items[k], priorities[k])[0] < weight[0]:
                print(f"HELD BY {line(k)}")
        for w in conflicts(item, order[:n], order[n + 1:]):
            print(f"CONFLICT {w}: the order of the other items leaves no place for both")
    if not board:
        print("NO BOARD: the tracker keeps no manual order, the backlog follows the levels")
    if plan_only:
        return

    for spec in specs:
        item = spec["id"]
        if priorities[item] != items[item]["priority"]:
            t.update(item, priority=priorities[item])
            print(f"PRIORITY #{item} {items[item]['priority']} -> {priorities[item]}")
        for d in spec.get("dependencies") or []:
            if (d["id"], d["after"]) not in known:
                t.add_dependency(d["id"], d["after"], d.get("reason", ""))
                known.add((d["id"], d["after"]))
                print(f"RELATION #{d['id']} follows #{d['after']}")
    if board:
        t.rank(sequence)
    for k in new_ids:
        print(f"URL {t.url(k)}")


def next_():
    """The backlog's first item, after the items already started: what deliver-story takes when it gets no id."""
    items = _items()
    print(f"PROJECT {t.project()['identifier']}")

    def standalone(i):
        return i["type"] == "User story" or (
            i["type"] == "Bug" and (items.get(i["parent"]) or {}).get("type") != "User story")
    for k, i in sorted(items.items()):
        if standalone(i) and not free(i["status"]) and i["status"] not in DONE:
            print(f"STARTED {_line(i)} · priority {i['priority']}")
    ranked_ids = {i["id"] for i in _ranked(items)}
    order = [k for k in _current_order(items)[1] if k in ranked_ids] if ranked_ids else []
    off = sorted(ranked_ids - set(order))
    if off:
        print("NOT IN THE ORDER " + ", ".join(_line(items[k]) for k in off) + ": the board's backlog column lacks them")
    if not order:
        print("NEXT none: the backlog holds no item to start")
        return
    deps = _dependencies(items, ranked_ids)

    def waits(k):
        return sorted(b for a, b in deps if a == k and items[b]["status"] not in DONE)
    print(f"NEXT {_line(items[order[0]])} · priority {items[order[0]]['priority']}")
    for b in waits(order[0]):
        print(f"WAITS FOR {_line(items[b])}")
    if waits(order[0]):
        ready = next((k for k in order if not waits(k)), None)
        print(f"FIRST READY {_line(items[ready]) if ready else 'none'}")
