"""A whole backlog moved from one tracker to another (migrate-backlog): export from the source, import into the
destination, verify the destination against the export.

A run acts on one tracker (config.py), so the source and the destination are separate runs: the export on the
source's configuration, the import and the verification on the destination's, given with tracker.py --config until
the project switches to it.

<dir>/backlog-export.json: the project description, versions, items with their comments, dependencies with their
reasons, and the ranking board's columns, in the plugin's concepts. By default it holds the open work: the items
not resolved (Closed, Rejected) and their ancestors, the versions open or used by them; the other items stay in the
source, listed with their URLs, which references to them link to. --all exports every item. Comments the tracker writes itself are left
out, and so are Gitea's and GitHub's dependency-reason comments, which come back as the dependencies' reasons.

<dir>/backlog-map.json: source id -> destination id, saved after each item created. Every other step compares the
destination with the export and writes only what differs, so a stopped import resumes by running it again.
Item references (#<id>, ##<id>, ###<id>, and the source's item URLs) in descriptions, comments, and reasons are
renumbered to the destination's; one naming no exported item stays as written and is listed as UNRESOLVED.
"""
import datetime
import json
import re
import sys
from pathlib import Path

from config import CONFIG, LANGUAGE, PATH as CONFIG_PATH, term
from concepts import CONCEPTS
from trackers import backend as t

EXPORT, MAP, MAP_TABLE, NAMES = "backlog-export.json", "backlog-map.json", "backlog-map.md", "backlog-names.json"
FORMAT = 1
TRACKER_NAMES = {"openproject": "OpenProject", "azuredevops": "Azure DevOps", "gitea": "Gitea", "github": "GitHub",
                 "files": "files"}
REF = re.compile(r"(?<![\w&#/])(#{1,3})(\d+)\b")  # #12, ##12, ###12; not &#12; (an entity), a/#12, or x#12
SHOWN = 120  # characters of a differing value shown by verify
LISTED = 20  # ids listed on a summary line; the count gives the rest
RESOLVED = {"Closed", "Rejected"}  # work that is over; Tested still awaits the user's review
CLOSED_VERSION = {"closed", "locked"}  # a version's statuses once its work is over (OpenProject locks some)


def _save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def _read(path, what):
    if not path.is_file():
        sys.exit(f"No {path.name} in {path.parent}: {what}")
    return json.loads(path.read_text(encoding="utf-8"))


def _norm(text):
    """Text as compared: newlines unified, trailing spaces and blank edges dropped (Gitea and GitHub strip a body's
    final newline, OpenProject adds one)."""
    return "\n".join(line.rstrip() for line in (text or "").replace("\r\n", "\n").split("\n")).strip()


def _where():
    p = t.project()
    return {"tracker": CONFIG["tracker"], "language": LANGUAGE, "name": p["name"], "identifier": p["identifier"],
            "url": p["url"]}


# --- Export -------------------------------------------------------------------------------------------------------

def _board():
    """The ranking board (the configured one, else the first) as {"name", "columns": [{"name", "cards"}]}."""
    boards = t.boards()
    chosen = next((b for b in boards if b["name"] == getattr(t, "BOARD", None)), boards[0] if boards else None)
    return chosen and {"name": chosen["name"],
                       "columns": [{"name": c["name"], "cards": c["cards"]} for c in chosen["columns"]]}


def _kept(every):
    """The ids of the open work: every item not resolved, with its ancestors, resolved or not, so it keeps its
    place in the tree. An Epic is open work while it holds some, or holds no item yet (not split into stories)."""
    by_id = {i["id"]: i for i in every}
    children = {}
    for i in every:
        children.setdefault(i["parent"], []).append(i)
    kept = set()
    for i in every:
        own = i["status"] not in RESOLVED and (i["type"] != "Epic" or not children.get(i["id"]))
        k = i["id"] if own else None
        while k in by_id and k not in kept:
            kept.add(k)
            k = by_id[k]["parent"]
    return kept


def export(folder, everything=False):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    source = _where()
    every = t.items()
    ids = {i["id"] for i in every}
    kept = ids if everything else _kept(every)
    relations = t.relations(ids)  # all of them: Gitea's and GitHub's reason comments are told apart by them
    reason_comment = getattr(t, "reason_comment", None)
    items, warnings = [], []
    for i in every:
        if i["id"] not in kept:
            continue
        own = {_norm(reason_comment(a, r)) for (k, a), r in relations.items() if k == i["id"] and r} \
            if reason_comment else set()
        notes = [c for c in t.comments(i["id"]) if _norm(c["text"]) not in own]
        items.append({**{k: i[k] for k in ("id", "type", "subject", "status", "priority", "parent", "versions",
                                           "description", "start", "finish")},
                      "url": t.url(i["id"]), "comments": [{"text": c["text"], "created": c.get("created"),
                                                           "author": c.get("author")} for c in notes]})
        warnings += [f"UNMAPPED #{i['id']} {kind} '{i[kind]}': a name the source maps to no concept"
                     for kind in ("type", "status", "priority") if str(i[kind]).endswith(" (unmapped)")]
        if i["type"] not in CONCEPTS["types"] and not str(i["type"]).endswith(" (unmapped)"):
            warnings.append(f"TYPE #{i['id']} is a {i['type']}: no tracker of the plugin takes it; change its type")
        if i["parent"] and i["parent"] not in ids:
            warnings.append(f"PARENT #{i['id']}: parent #{i['parent']} is no backlog item; the item moves without it")
    used = {v for i in items for v in i["versions"]}
    board = _board()
    for c in (board or {"columns": []})["columns"]:
        c["cards"] = [k for k in c["cards"] if k in kept]
    data = {"format": FORMAT, "source": source, "scope": "all" if everything else "open",
            "exported": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
            "description": t.project()["description"],
            "versions": [v for v in t.versions() if everything or v["name"] in used or v["status"] not in CLOSED_VERSION],
            "items": items,
            "dependencies": [{"item": k, "after": a, "reason": r} for (k, a), r in sorted(relations.items())
                             if k in kept and a in kept],
            "left": [{k: i[k] for k in ("id", "type", "subject", "status")} | {"url": t.url(i["id"])}
                     for i in every if i["id"] not in kept],
            "board": board}
    _save(folder / EXPORT, data)
    print(f"EXPORTED {source['tracker']} {source['identifier']} -> {folder / EXPORT}")
    _summary(data)
    for line in warnings + _unresolved(data):
        print(line)


def _summary(data):
    items = data["items"]
    count = lambda key: ", ".join(f"{v} {n}" for v, n in sorted(
        {v: sum(i[key] == v for i in items) for v in {i[key] for i in items}}.items(), key=lambda x: -x[1]))
    print(f"ITEMS {len(items)}: {count('type')}")
    print(f"STATUSES {count('status')}")
    print(f"PRIORITIES {count('priority')}")
    locked = [i["id"] for i in items if i["status"] in CONCEPTS["statuses"]]
    print(f"LOCKED {len(locked)}" + (": " + ", ".join(f"#{k}" for k in locked[:LISTED])
                                     + (" …" if len(locked) > LISTED else "") if locked else ""))
    print(f"VERSIONS {len(data['versions'])}" + (": " + ", ".join(v["name"] for v in data["versions"])
                                                 if data["versions"] else ""))
    print(f"DATED {sum(bool(i['start'] or i['finish']) for i in items)}")
    print(f"COMMENTS {sum(len(i['comments']) for i in items)}")
    print(f"DEPENDENCIES {len(data['dependencies'])} ({sum(bool(d['reason']) for d in data['dependencies'])} with a reason)")
    board = data.get("board")
    print(f"BOARD {board['name']}: " + "; ".join(f"{c['name']} {len(c['cards'])}" for c in board["columns"])
          if board else "BOARD none")
    print(f"DESCRIPTION {len(data['description'])} characters")
    left = data.get("left") or []
    if data.get("scope") == "open":
        print(f"LEFT IN THE SOURCE {len(left)} items" + (": " + ", ".join(
            f"{n} {s}" for s, n in sorted({s: sum(i['status'] == s for i in left) for s in {i['status'] for i in left}}.items()))
            if left else "") + "; references to them link to the source")
        for i in left:
            if i["status"] not in RESOLVED:
                print(f"LEFT EPIC #{i['id']} {i['subject']} ({i['status']}): every item in it is resolved")


def _texts(data):
    """(where, text) of every text that may cite items."""
    yield "project description", data["description"]
    for i in data["items"]:
        yield f"#{i['id']} description", i["description"]
        for n, c in enumerate(i["comments"], 1):
            yield f"#{i['id']} comment {n}", c["text"]
    for d in data["dependencies"]:
        yield f"#{d['item']} dependency reason", d["reason"]


def _unresolved(data):
    ids = {i["id"] for i in data["items"] + (data.get("left") or [])}
    found = {}
    for where, text in _texts(data):
        for m in REF.finditer(text or ""):
            if int(m.group(2)) not in ids:
                found.setdefault(m.group(0), []).append(where)
    return [f"UNRESOLVED {ref} in {', '.join(dict.fromkeys(places))}: no exported item, left as written"
            for ref, places in sorted(found.items())]


# --- Import -------------------------------------------------------------------------------------------------------

def _renumber(text, ids, urls, left):
    """text with its item references pointing at the destination's ids and URLs; ids, urls: source -> destination.
    A reference to an item left in the source (left: id -> its URL there) becomes a link to it; a code span when
    that URL is no web address (files), so the destination never links it to one of its own items."""
    if not text:
        return text or ""
    if urls:
        pattern = re.compile("|".join(re.escape(u) for u in sorted(urls, key=len, reverse=True)) + r"(?![\w/])")
        text = pattern.sub(lambda m: urls[m.group(0)], text)

    def ref(m):
        k = int(m.group(2))
        if k in ids:
            return m.group(1) + str(ids[k])
        if k in left:
            return f"[#{k}]({left[k]})" if left[k].startswith(("http://", "https://")) else f"`#{k}`"
        return m.group(0)
    return REF.sub(ref, text)


class Migration:
    def __init__(self, folder):
        self.folder = Path(folder)
        self.data = _read(self.folder / EXPORT, "run `tracker.py export` on the source first")
        if self.data.get("format") != FORMAT:
            sys.exit(f"{self.folder / EXPORT} has format {self.data.get('format')}; this plugin reads format {FORMAT}: "
                     "export again")
        self._rename()
        self.items = {i["id"]: i for i in self.data["items"]}
        self.left = {i["id"]: i["url"] for i in self.data.get("left") or []}
        path = self.folder / MAP
        self.map = {int(k): v for k, v in json.loads(path.read_text(encoding="utf-8"))["items"].items()} \
            if path.is_file() else {}
        self.destination = _where()
        source = self.data["source"]
        if (source["tracker"], source["identifier"]) == (self.destination["tracker"], self.destination["identifier"]):
            sys.exit(f"The destination ({CONFIG_PATH}) is the source itself, {source['tracker']} "
                     f"{source['identifier']}: give the destination's configuration with --config")
        self.urls = {}

    def _rename(self):
        """Applies <dir>/backlog-names.json: {"statuses"|"priorities"|"versions": {"<source name>": "<destination
        name>"}}, for names the destination lacks; a version renamed to null is left out, its items without one."""
        path = self.folder / NAMES
        if not path.is_file():
            return
        names = _read(path, "")
        unknown = set(names) - {"statuses", "priorities", "versions"}
        if unknown or not all(isinstance(v, dict) for v in names.values()) or None in [
                *(names.get("statuses") or {}).values(), *(names.get("priorities") or {}).values()]:
            sys.exit(f'{path}: {{"statuses"|"priorities"|"versions": {{"<source name>": "<destination name>"}}}}, '
                     f'a version only renamed to null')
        statuses, priorities, versions = (names.get(k) or {} for k in ("statuses", "priorities", "versions"))
        for i in self.data["items"]:
            i["status"] = statuses.get(i["status"], i["status"])
            i["priority"] = priorities.get(i["priority"], i["priority"])
            i["versions"] = [versions.get(v, v) for v in i["versions"] if versions.get(v, v) is not None]
        renamed = {}
        for v in self.data["versions"]:
            name = versions.get(v["name"], v["name"])
            if name is not None:
                renamed.setdefault(name, {**v, "name": name})
        self.data["versions"] = list(renamed.values())
        print("RENAMED " + "; ".join(f"{a} -> {b if b is not None else 'left out'}"
                                     for kind in (statuses, priorities, versions) for a, b in kind.items()))

    def save_map(self):
        _save(self.folder / MAP, {"source": self.data["source"], "destination": self.destination,
                                  "items": {str(k): v for k, v in sorted(self.map.items())}})

    def refresh_urls(self):
        self.urls = {self.items[k]["url"]: t.url(v) for k, v in self.map.items()
                     if self.items[k]["url"].startswith(("http://", "https://"))}

    def text(self, text):
        return _renumber(text, self.map, self.urls, self.left)

    def trace(self, i):
        source = self.data["source"]
        where = f"{TRACKER_NAMES.get(source['tracker'], source['tracker'])} `{source['identifier']}#{i['id']}`"
        return f"**{term('Migrated from')}** {where}: {i['url']}"

    def comments(self, i):
        """The destination comments the item gets: the trace, then each comment with its author and date."""
        wanted = [self.trace(i)]
        for c in i["comments"]:
            stamp = ", ".join(x for x in (c.get("author"), (c.get("created") or "")[:16].replace("T", " ")) if x)
            wanted.append(self.text(c["text"]).rstrip() + (f"\n\n_— {stamp}_" if stamp else ""))
        return wanted

    def fields(self, i):
        """The item's fields in the destination."""
        return {"subject": i["subject"], "description": self.text(i["description"]), "status": i["status"],
                "priority": i["priority"], "version": (i["versions"] or [""])[0],
                "parent": self.map.get(i["parent"]) if i["parent"] else None,
                "start": i["start"] or None, "finish": i["finish"] or None}

    def creation_order(self):
        """Source ids in id order, each parent before its children."""
        done, ordered = set(), []

        def visit(k, path=()):
            if k in done or k not in self.items:
                return
            if k in path:
                sys.exit(f"#{k} is its own ancestor in the export: fix its parent in the source, then export again")
            visit(self.items[k]["parent"], path + (k,))
            done.add(k)
            ordered.append(k)
        for k in sorted(self.items):
            visit(k)
        return ordered


def _present(m):
    """The destination's items by id; a mapped item the listing lacks is read alone (GitHub lists a new issue
    after a delay), and stays absent when it is gone."""
    present = {i["id"]: i for i in t.items()}
    for new in set(m.map.values()) - set(present):
        try:
            present[new] = t.item(new)
        except SystemExit:
            pass
    return present


def _preflight(m):
    """Stops before any write when the destination cannot take the export; returns the destination's items."""
    missing = t.check()
    if missing:
        sys.exit("NOTHING IMPORTED: the destination's configuration does not match its tracker "
                 "(run `tracker.py --config <file> check`)\n" + "\n".join(missing))
    problems = []
    for kind, key in (("statuses", "status"), ("priorities", "priority")):
        found = set(t.available(kind))
        problems += [f"MISSING {key} '{v}' in the destination (#{', #'.join(str(i['id']) for i in m.data['items'] if i[key] == v)})"
                     for v in sorted({i[key] for i in m.data["items"]}) if v not in found]
    problems += [f"TYPE #{i['id']} is a {i['type']}, a type the plugin has no concept for: change its type in the "
                 f"source, then export again" for i in m.data["items"]
                 if i["type"] not in CONCEPTS["types"] and not str(i["type"]).endswith(" (unmapped)")]
    problems += [f"UNMAPPED #{i['id']} {kind} '{i[kind]}': map it in the source's configuration, then export again"
                 for i in m.data["items"] for kind in ("type", "status", "priority") if str(i[kind]).endswith(" (unmapped)")]
    if problems:
        names = {kind: sorted(t.available(kind)) for kind in ("statuses", "priorities")}
        sys.exit("NOTHING IMPORTED\n" + "\n".join(problems) + f"\nThe destination has statuses "
                 f"{', '.join(names['statuses'])}; priorities {', '.join(names['priorities'])}. Add the names to the "
                 f'destination, or rename them in {m.folder / NAMES}: {{"statuses": {{"<source>": "<destination>"}}}}')
    present = _present(m)
    gone = [k for k, v in m.map.items() if v not in present]
    if gone:
        sys.exit(f"NOTHING IMPORTED: {MAP} maps #{', #'.join(map(str, gone))} to destination items that no longer "
                 f"exist; restore them, or empty the destination and delete {m.folder / MAP}")
    mapped = set(m.map.values())
    strays = [i for k, i in sorted(present.items()) if k not in mapped]
    for stray in list(strays):  # an item created by a run stopped before it saved the map
        candidates = [k for k in m.creation_order() if k not in m.map and m.items[k]["type"] == stray["type"]
                      and m.items[k]["subject"] == stray["subject"]]
        if len(candidates) == 1:
            m.map[candidates[0]] = stray["id"]
            strays.remove(stray)
            print(f"ADOPTED #{candidates[0]} -> #{stray['id']} (created by a stopped run)")
    if strays:
        named = ", ".join("#%s %s" % (i["id"], i["subject"]) for i in strays[:20]) + (" …" if len(strays) > 20 else "")
        sys.exit(f"NOTHING IMPORTED: the destination holds items this migration did not create ({named}). "
                 f"An import goes into an empty project")
    m.save_map()
    return present


def import_(folder, plan_only=False):
    m = Migration(folder)
    source, dest = m.data["source"], m.destination
    print(f"FROM {source['tracker']} {source['identifier']} ({source['language']}) TO {dest['tracker']} "
          f"{dest['identifier']} ({dest['language']}) {dest['url']}")
    if source["language"] != dest["language"]:
        print(f"LANGUAGE the texts stay in {source['language']}; the destination's configuration says {dest['language']}")
    _preflight(m)
    if plan_only:
        _summary(m.data)
        todo = [k for k in m.creation_order() if k not in m.map]
        existing = {v["name"] for v in t.versions()}
        print(f"PLAN create {len(todo)} items ({len(m.map)} already imported), "
              f"{sum(v['name'] not in existing for v in m.data['versions'])} versions; then fields, comments, "
              f"dependencies, description, board order")
        for line in _unresolved(m.data):
            print(line)
        return
    existing = {v["name"] for v in t.versions()}
    for v in m.data["versions"]:
        if v["name"] not in existing:
            t.create_version(v["name"], v.get("due"), v.get("description") or "")
            print(f"VERSION {v['name']}")
    for k in m.creation_order():
        if k in m.map:
            continue
        i = m.items[k]
        m.refresh_urls()
        f = m.fields(i)
        created = t.create(i["type"], i["subject"], f["description"], f["version"] or None, f["parent"])
        m.map[k] = created["id"]
        m.save_map()
        print(f"CREATED #{k} -> #{created['id']} [{i['type']}] {i['subject']}")
    m.refresh_urls()
    present = _present(m)
    for k in m.creation_order():
        changes = _differences(m.fields(m.items[k]), present[m.map[k]])
        if changes:
            fields = {key: wanted for key, (wanted, _) in changes.items()}
            walk = getattr(t, "reach_status", None) if "status" in fields else None
            if walk:  # a tracker whose workflow allows some transitions only
                try:
                    print(f"STATUS #{m.map[k]} {' -> '.join(walk(m.map[k], fields.pop('status')))}")
                except SystemExit as e:  # verify lists the status; the other items go on
                    print(f"STATUS FAILED {e}")
            if fields:
                t.update(m.map[k], **fields)
                print(f"UPDATED #{m.map[k]} {', '.join(fields)}")
    for k in m.creation_order():
        missing = _missing_comments(m.comments(m.items[k]), t.comments(m.map[k]))
        for text in missing:
            t.add_comment(m.map[k], text)
        if missing:
            print(f"COMMENTED #{m.map[k]} {len(missing)}")
    have = t.relations(set(m.map.values()))
    for d in m.data["dependencies"]:
        pair = (m.map.get(d["item"]), m.map.get(d["after"]))
        if None not in pair and pair not in have:
            t.add_dependency(*pair, m.text(d["reason"]))
            print(f"DEPENDENCY #{pair[0]} after #{pair[1]}")
    if _norm(m.data["description"]) and _norm(t.project()["description"]) != _norm(m.text(m.data["description"])):
        t.set_description(m.text(m.data["description"]))
        print("DESCRIBED")
    if _order_differences(m):
        t.order(_sequence(m))
    _write_table(m)
    sys.exit(_verify(m))


# --- Verify -------------------------------------------------------------------------------------------------------

def _differences(wanted, found):
    """{field: (wanted, found)} of the fields the destination item lacks. A date the source lacks is the
    destination's to set: OpenProject dates a parent from its children."""
    found = {**found, "version": (found["versions"] or [""])[0]}
    differ = {}
    for key, value in wanted.items():
        if key in ("start", "finish") and not value:
            continue
        have = found.get(key)
        same = _norm(value) == _norm(have) if key in ("subject", "description") else (value or None) == (have or None)
        if not same:
            differ[key] = (value, have)
    return differ


def _missing_comments(wanted, found):
    """The wanted comments the destination lacks, in order; each found comment counts once."""
    left = [_norm(c["text"]) for c in found]
    missing = []
    for text in wanted:
        if _norm(text) in left:
            left.remove(_norm(text))
        else:
            missing.append(text)
    return missing


def _sequence(m):
    board = m.data.get("board") or {"columns": []}
    return [m.map[k] for c in board["columns"] for k in c["cards"] if k in m.map]


def _order_differences(m):
    """Lines naming each destination board column whose migrated cards are out of the source's order."""
    sequence = _sequence(m)
    if not sequence or not t.boards():
        return []
    lines = []
    for b in t.boards():
        for c in b["columns"]:
            shown = [k for k in c["cards"] if k in sequence]
            if shown != [k for k in sequence if k in shown]:
                lines.append(f"ORDER {b['name']} / {c['name']}: {', '.join(f'#{k}' for k in shown)}, expected "
                             f"{', '.join(f'#{k}' for k in sequence if k in shown)}")
    return lines


def _short(value):
    text = json.dumps(value, ensure_ascii=False)
    return text if len(text) <= SHOWN else text[:SHOWN] + "…"


def _verify(m):
    """Prints every difference between the destination and the export; returns the exit code (0: identical)."""
    m.refresh_urls()
    lines = [f"NOT IMPORTED #{k} {m.items[k]['subject']}" for k in m.creation_order() if k not in m.map]
    present = _present(m)
    comments = 0
    for k in m.creation_order():
        if k not in m.map:
            continue
        new = m.map[k]
        if new not in present:
            lines.append(f"GONE #{k} -> #{new}: not in the destination")
            continue
        if present[new]["type"] != m.items[k]["type"]:
            lines.append(f"DIFF #{k} -> #{new} type: {m.items[k]['type']} expected, {present[new]['type']} found")
        for key, (wanted, have) in _differences(m.fields(m.items[k]), present[new]).items():
            lines.append(f"DIFF #{k} -> #{new} {key}: {_short(wanted)} expected, {_short(have)} found")
        wanted, found = m.comments(m.items[k]), t.comments(new)
        comments += len(wanted)
        lines += [f"DIFF #{k} -> #{new} comment missing: {_short(text)}" for text in _missing_comments(wanted, found)]
        counts = [_norm(c["text"]) for c in found]
        lines += [f"DIFF #{k} -> #{new} comment posted {counts.count(text)} times: {_short(text)}"
                  for text in dict.fromkeys(map(_norm, wanted)) if counts.count(text) > [*map(_norm, wanted)].count(text)]
    have = t.relations(set(m.map.values()))
    for d in m.data["dependencies"]:
        pair = (m.map.get(d["item"]), m.map.get(d["after"]))
        if None in pair:
            continue
        if pair not in have:
            lines.append(f"DIFF dependency #{pair[0]} after #{pair[1]} missing")
        elif _norm(have[pair]) != _norm(m.text(d["reason"])):
            lines.append(f"DIFF dependency #{pair[0]} after #{pair[1]} reason: {_short(m.text(d['reason']))} "
                         f"expected, {_short(have[pair])} found")
    found_versions = {v["name"]: v for v in t.versions()}
    for v in m.data["versions"]:
        if v["name"] not in found_versions:
            lines.append(f"DIFF version {v['name']} missing")
        elif (v.get("due") or None) != (found_versions[v["name"]].get("due") or None):
            lines.append(f"DIFF version {v['name']} due: {v.get('due')} expected, "
                         f"{found_versions[v['name']].get('due')} found")
    if _norm(m.text(m.data["description"])) != _norm(t.project()["description"]):
        lines.append("DIFF project description")
    lines += _order_differences(m)
    for line in lines:
        print(line)
    if lines:
        print(f"DIFFERENCES {len(lines)}")
        return 1
    print(f"VERIFIED {len(m.map)} items, {comments} comments, {len(m.data['dependencies'])} dependencies, "
          f"{len(m.data['versions'])} versions, description, board order — {m.folder / MAP_TABLE}")
    return 0


def verify(folder):
    m = Migration(folder)
    if not m.map:
        sys.exit(f"No {MAP} in {m.folder}: nothing imported yet")
    _write_table(m)
    sys.exit(_verify(m))


def _write_table(m):
    source, dest = m.data["source"], m.destination
    rows = [f"| {k} | {m.map[k]} | {m.items[k]['type']} | {m.items[k]['subject'].replace('|', '/')} | "
            f"{m.items[k]['url']} | {t.url(m.map[k])} |" for k in sorted(m.map)]
    rows += [f"| {i['id']} | left in the source ({i['status']}) | {i['type']} | {i['subject'].replace('|', '/')} | "
             f"{i['url']} | — |" for i in m.data.get("left") or []]
    (m.folder / MAP_TABLE).write_text(
        f"# Backlog migration\n\n{TRACKER_NAMES.get(source['tracker'])} `{source['identifier']}` ({source['url']}) "
        f"-> {TRACKER_NAMES.get(dest['tracker'])} `{dest['identifier']}` ({dest['url']}), exported "
        f"{m.data['exported']}.\n\n| Old id | New id | Type | Subject | Old URL | New URL |\n"
        "| --- | --- | --- | --- | --- | --- |\n" + "\n".join(rows) + "\n", encoding="utf-8")
