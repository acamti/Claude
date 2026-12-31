"""The open Bugs in the order they are fixed (fix-bugs skill), read again before each one, so a Bug filed meanwhile
takes its place.

One line per open Bug (any status but Closed, Rejected, Tested):
  FIX      to fix, first = next: a Bug whose work was interrupted, then by priority (highest first), board order,
           id. A Bug it depends on comes before it, whatever its priority, Low ones included.
  HOLD     On hold: WAITING for an answer to its **Waiting** comment, or held BY THE USER (no such comment)
  WAITS    its prerequisite is neither done nor among the Bugs to fix
  STORY    under a User story, whose delivery fixes it
  LOW      left out by --no-low, whatever its status, unless a Bug above depends on it
  EXCEPT   left out by --except
"""
from backlog.delivery import _hold
from backlog.ranking import PRIORITIES, _current_order, _ranked
from concepts import DONE, free
from trackers import backend as t


def _queue(fixable, wanted, deps, key):
    """wanted and the fixable Bugs they depend on, in order: the best key first, a prerequisite before its
    dependents."""
    queue, seen = [], set()

    def add(k):
        if k in seen:  # already queued, or a dependency cycle
            return
        seen.add(k)
        for b in sorted((b for a, b in deps if a == k and b in fixable), key=key):
            add(b)
        queue.append(k)

    for k in sorted(wanted, key=key):
        add(k)
    return queue


def bugs(no_low=False, left_out=()):
    items = {i["id"]: i for i in t.items()}
    open_bugs = {k: i for k, i in items.items() if i["type"] == "Bug" and i["status"] not in DONE}

    def line(word, k, more=""):
        i = items[k]
        print(f"{word} #{k} [{i['priority']}] {i['status']} · {i['subject']}{more}")

    out, fixable = [], set()
    for k, i in sorted(open_bugs.items()):
        parent = items.get(i["parent"])
        if k in left_out:
            out.append(("EXCEPT", k, ""))
        elif parent and parent["type"] == "User story":
            out.append(("STORY", k, f" · story #{parent['id']} {parent['status']}"))
        elif i["status"] == "On hold" and (hold := _hold([c["text"] for c in t.comments(k)])) != "ANSWERED":
            out.append(("HOLD", k, f" · {hold or 'BY THE USER'}"))
        else:
            fixable.add(k)

    deps = t.dependencies(set(items), fixable) if fixable else set()
    waiting = True
    while waiting:  # a Bug waiting on a Bug that waits is found on the next pass
        waiting = {}
        for a, b in sorted(deps):
            unmet = b in open_bugs and b not in fixable or items[b]["type"] != "Bug" and free(items[b]["status"])
            if a in fixable and unmet:
                waiting[a] = f" · after #{b} [{items[b]['type']}] {items[b]['status']}"
        out += [("WAITS", k, why) for k, why in waiting.items()]
        fixable -= waiting.keys()

    cards = _current_order(items)[1] if _ranked(items) else []
    place = {k: n for n, k in enumerate(cards)}
    level = {p: n for n, p in enumerate(PRIORITIES)}

    def key(k):
        i = items[k]
        started = not free(i["status"]) and i["status"] != "On hold"  # an answered hold waits for its turn
        return not started, -level.get(i["priority"], -1), place.get(k, len(place)), k

    queue = _queue(fixable, [k for k in fixable if not (no_low and items[k]["priority"] == "Low")], deps, key)
    needed = {b for _, b in deps}
    out = [("LOW", k, "") if no_low and items[k]["priority"] == "Low" and word in ("HOLD", "STORY") and k not in needed
           else (word, k, more) for word, k, more in out]
    out += [("LOW", k, "") for k in sorted(fixable - set(queue))]

    print(f"PROJECT {t.project()['identifier']}")
    for k in queue:
        line("FIX", k)
    for word, k, more in out:
        line(word, k, more)
    print(f"{len(queue)} to fix")
