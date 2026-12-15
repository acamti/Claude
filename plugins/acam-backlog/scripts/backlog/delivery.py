"""Reading and moving a delivered story or standalone Bug (develop-story, review-story, test-story, deliver-story,
task skills).

Dates, set by `status` to today, each only when still empty (or, for a start date, later than today: the tracker
schedules a dependent item after its prerequisite):
  In progress              -> start date on the item and every ancestor
  Closed, Rejected, Tested -> finish date (and a later start date), once no child is open (status other than
                              Closed, Rejected, Tested)
  each finish              -> every Epic ancestor whose children are now all Closed, Rejected, or Tested:
                              finish date, and status Closed

Comment markers (**Delivery**, **Waiting**, **Delivered**, **Findings**) are matched in the project's language
(shared/language.md).
"""
import datetime
import re
import sys
from pathlib import Path

from concepts import DONE
from config import term
from trackers import backend as t

DELIVERY, WAITING, DELIVERED, FINDINGS = (f"**{term(w)}**" for w in ("Delivery", "Waiting", "Delivered", "Findings"))
PHASE = re.compile(rf"{re.escape(DELIVERY)} — {re.escape(term('round'))} \d+ · ")
GRANT = re.compile(rf"{re.escape(DELIVERY)} — {re.escape(term('extension'))}\s*:\s*\+(\d+) {re.escape(term('round'))}s?")
REVIEW = re.compile(rf"· {re.escape(term('review'))}\s*:")
BASE_ROUND_LIMIT = 4  # round 1 plus 3 fix rounds


def _today():
    return datetime.date.today().isoformat()


def _parent(i):
    return t.item(i["parent"]) if i["parent"] else None


def _parent_line(i):
    p = _parent(i)
    return f"PARENT #{p['id']} [{p['type']}]" if p else "PARENT none"


def _children_done(item_id):
    return all(c["status"] in DONE for c in t.children(item_id))


def _hold(texts):
    """On hold answered when a comment follows the last **Waiting**; the orchestrator's own comments don't count."""
    texts = [x for x in texts if not x.startswith(DELIVERY)]
    holds = [n for n, x in enumerate(texts) if x.startswith(WAITING)]
    if not holds:
        return None
    return "ANSWERED" if holds[-1] < len(texts) - 1 else "WAITING"


def show(item_id):
    i = t.item(item_id)
    print(f"PROJECT {t.project()['identifier']}")
    print(f"#{i['id']} [{i['type']}] {i['subject']} (status {i['status']}, version {', '.join(i['versions']) or 'none'})")
    print(_parent_line(i))
    print(f"URL {t.url(i['id'])}")
    print(i["description"])
    for c in t.comments(item_id):
        if not c["text"].startswith(DELIVERY):  # deliver-story's run memory, read through `state`
            print(f"COMMENT {c['created'][:10]} {c['text']}")
    for c in t.children(item_id):
        print(f"CHILD #{c['id']} [{c['type']}] {c['subject']} ({c['status']})")


def state(item_id):
    """deliver-story's compact view: what Next step needs, without descriptions."""
    i = t.item(item_id)
    print(f"#{i['id']} [{i['type']}] status {i['status']}")
    print(_parent_line(i))
    texts = [c["text"] for c in t.comments(item_id)]
    delivery = [x for x in texts if x.startswith(DELIVERY)]
    phases = [x for x in delivery if PHASE.match(x)]
    print(f"LAST_DELIVERY {phases[-1] if phases else 'none'}")
    reviews = [x for x in phases if REVIEW.search(x)]
    print(f"LAST_REVIEW {reviews[-1] if reviews else 'none'}")
    granted = sum(int(m.group(1)) for m in map(GRANT.match, delivery) if m)
    print(f"ROUND_LIMIT {BASE_ROUND_LIMIT + granted}")
    delivered = [n for n, x in enumerate(texts) if x.startswith(DELIVERED)]
    since = texts[delivered[-1] + 1:] if delivered else texts
    print(f"OPEN_FINDINGS {sum(x.startswith(FINDINGS) for x in since)}")
    if i["status"] == "On hold" and _hold(texts):
        print(f"HOLD {_hold(texts)}")
    for c in t.children(item_id):
        line = f"CHILD #{c['id']} [{c['type']}] {c['status']} {c['subject']}"
        if c["status"] == "On hold":
            line += f" {_hold([x['text'] for x in t.comments(c['id'])]) or 'WAITING'}"
        print(line)


def _read(path):
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"{path}: {e}")


def comment(item_id, path, text=None):
    t.add_comment(item_id, _read(path) if text is None else text)
    print(f"COMMENTED #{item_id}")


def _start_ancestors(i):
    while (i := _parent(i)) is not None:
        if not i["start"]:
            t.update(i["id"], start=_today())
            print(f"START #{i['id']} {_today()}")


def _finished(i):
    """The date fields finishing item i today: the finish date, and the start date when the tracker scheduled it
    later (a dependency's automatic scheduling), since an item never finishes before it starts."""
    fields = {"finish": _today()}
    if i["start"] and i["start"] > _today():
        fields["start"] = _today()
    return fields


def _finish_epics(i):
    while (i := _parent(i)) is not None and i["type"] == "Epic":
        if i["status"] == "Closed":
            continue
        if not _children_done(i["id"]):
            return
        t.update(i["id"], status="Closed", **({} if i["finish"] else _finished(i)))
        print(f"FINISH #{i['id']} {_today()} · STATUS {i['status']} -> Closed")


def status(item_id, name, comment_path=None):
    text = _read(comment_path) if comment_path else None  # read first: an unreadable file changes nothing
    i = t.item(item_id)
    fields = {"status": name}
    if name == "In progress" and (not i["start"] or i["start"] > _today()):
        fields["start"] = _today()
    if name in DONE and not i["finish"] and _children_done(item_id):
        fields.update(_finished(i))
    t.update(item_id, **fields)
    print(f"STATUS #{item_id} {i['status']} -> {name}")
    if "start" in fields:
        print(f"START #{item_id} {_today()}")
    if "finish" in fields:
        print(f"FINISH #{item_id} {_today()}")
    if name == "In progress":
        _start_ancestors(i)
    if name in DONE:
        _finish_epics(i)
    if comment_path:
        comment(item_id, comment_path, text)
