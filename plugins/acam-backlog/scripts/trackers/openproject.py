"""OpenProject backend: the tracker primitives over API v3, on the project of .claude/backlog.json (config.py).

Items come back in the plugin's concepts and go out in the tracker's names (mapping: shared/config.md); any other
name (a free status, a version) passes unchanged. An item is a dict: id, type, subject, status, priority, parent,
versions, description, updated, start, finish.
"""
import base64
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

from concepts import CONCEPTS, LABEL
from config import CONFIG, CONFIG_DOC, PATH as CONFIG_PATH, run

LINK = {"types": "type", "statuses": "status", "priorities": "priority"}  # a work package's link of each kind
POSITION_STEP = 1024  # gap between board positions, so a later drag in the UI fits between two cards
PAGE = 1000  # cards per board column read; the embedded results otherwise stop at the instance's default page size
PAGE_SIZE = 500  # work packages per request; the instance caps larger pages
HTTP_TIMEOUT = 60  # seconds per request: a large page takes a few; an unreachable host fails instead of hanging
ERROR_SHOWN = 1000  # characters of an error response shown: enough for the instance's message, short in chat
STATUS_STEPS = 12  # transitions reach_status walks at most: a delivery's statuses, and room for free ones
DELIVERY_LINE = ["In progress", "Developed", "In testing", "Tested", "Closed"]  # a delivery's statuses, in order
SIDE_STATUSES = {"Rejected": -0.5, "On hold": 0.5, "Test failed": 2.5}  # each just after the line's status it leaves


def _section():
    section = CONFIG.get("openproject") or {}
    missing = [f"openproject.{key}" for key in ("url", "project", "token_command") if not section.get(key)]
    shared = []
    for kind, concepts in CONCEPTS.items():
        names = section.get(kind) if isinstance(section.get(kind), dict) else {}
        missing += [f"openproject.{kind}.{c}" for c in concepts if not names.get(c)]
        mapped = [names[c] for c in concepts if names.get(c)]
        shared += [f"openproject.{kind} maps {', '.join(c for c in concepts if names.get(c) == n)} all to '{n}'"
                   for n in sorted(set(mapped)) if mapped.count(n) > 1]
    if "board" in section and not (isinstance(section["board"], str) and section["board"]):
        missing.append("openproject.board (a board name)")
    errors = ([f"{', '.join(missing)} missing"] if missing else []) + shared
    if errors:
        sys.exit(f"{CONFIG_PATH}: {'; '.join(errors)} ({CONFIG_DOC})")
    return section


def _token(command):
    r = run(command)
    if r.returncode or not r.stdout.strip():
        sys.exit(f"openproject.token_command of {CONFIG_PATH} printed no token (exit {r.returncode})"
                 f"{': ' + r.stderr.strip()[:ERROR_SHOWN] if r.stderr.strip() else ''}. Run it in a terminal to see what it prints, then fix it")
    return r.stdout.strip()


_SECTION = _section()
BASE = _SECTION["url"].rstrip("/")
PROJECT = _SECTION["project"]
BOARD = _SECTION.get("board")  # the board the backlog is ranked on, or None
AUTH = "Basic " + base64.b64encode(f"apikey:{_token(_SECTION['token_command'])}".encode()).decode()
NAMES = {kind: {c: _SECTION[kind][c] for c in concepts} for kind, concepts in CONCEPTS.items()}  # concept -> tracker
_CONCEPT = {kind: {n: c for c, n in names.items()} for kind, names in NAMES.items()}  # tracker -> concept


# --- HTTP and names ---------------------------------------------------------------------------------------------

def call(method, path, body=None):
    """path is an API path (/api/v3/...)."""
    data = json.dumps(body).encode() if body is not None else None
    token_hint = f"token rejected: check openproject.token_command in {CONFIG_PATH}"
    try:
        req = urllib.request.Request(BASE + path, data=data, method=method,
                                     headers={"Authorization": AUTH, "Content-Type": "application/json"})
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as r:
            text = r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        hint = {401: f" ({token_hint})",
                403: f" (the account of openproject.token_command needs permission for this in project {PROJECT})",
                404: f" (check openproject.url and openproject.project in {CONFIG_PATH}, and that the token's "
                     f"account is a member of the project)"}.get(e.code, "")
        sys.exit(f"{method} {path} -> {e.code}{hint}: {e.read().decode('utf-8', errors='replace')[:ERROR_SHOWN]}")
    except (OSError, ValueError) as e:  # URLError (DNS, refused, TLS), timeout, a URL without http(s)://
        sys.exit(f"{method} {BASE}{path} failed ({getattr(e, 'reason', e)}): check openproject.url in {CONFIG_PATH}, "
                 f"the network or VPN, and that the instance opens in a browser")
    if not text.strip():
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        sys.exit(f"{method} {path} answered with a web page instead of JSON ({token_hint}, and that openproject.url "
                 f"is the instance's base URL): {text[:ERROR_SHOWN]}")


def _elements(path):
    return call("GET", path)["_embedded"]["elements"]


def _paged(path, query):
    found, page = [], 1
    while True:
        data = call("GET", f"{path}?" + urllib.parse.urlencode({**query, "pageSize": PAGE_SIZE, "offset": page}))
        found += data["_embedded"]["elements"]
        if len(found) >= data["total"] or not data["_embedded"]["elements"]:
            return found
        page += 1


def _concept(kind, name):
    """The concept of a tracker's name; any other name stays, marked when it reads as a concept so it never
    passes for one."""
    if name in _CONCEPT[kind]:
        return _CONCEPT[kind][name]
    return f"{name} (unmapped)" if name in NAMES[kind] else name


def _hrefs(kind, path):
    """{concept or own name: href} of the tracker's elements at path."""
    found = {e["name"]: e["_links"]["self"]["href"] for e in _elements(path)}
    return {_concept(kind, n): h for n, h in found.items()} if kind in NAMES else found


def _href(kind, found, name, where=""):
    if name not in found:
        mapped = f" (named '{NAMES[kind][name]}' in {CONFIG_PATH})" if name in NAMES.get(kind, {}) else ""
        sys.exit(f"{LABEL[kind]} '{name}'{mapped} not found{where}. Available: {', '.join(found) or 'none'}")
    return found[name]


def _types():
    return _hrefs("types", f"/api/v3/projects/{PROJECT}/types")


def available(kind):
    """The names an item's status, priority, or version can take (concepts, and the tracker's other names)."""
    path = {"statuses": "/api/v3/statuses", "priorities": "/api/v3/priorities",
            "versions": f"/api/v3/projects/{PROJECT}/versions"}[kind]
    return list(_hrefs(kind, path))


def _link_id(link):
    return int(link["href"].rsplit("/", 1)[1]) if link and link.get("href") else None


def _item(wp):
    links = wp["_links"]
    return {"id": wp["id"], "type": _concept("types", links["type"]["title"]), "subject": wp["subject"],
            "status": _concept("statuses", links["status"]["title"]),
            "priority": _concept("priorities", links["priority"]["title"]), "parent": _link_id(links.get("parent")),
            "versions": [v["title"] for v in links.get("targetVersions") or []],
            "description": (wp.get("description") or {}).get("raw") or "", "updated": wp["updatedAt"],
            "start": wp.get("startDate"), "finish": wp.get("dueDate")}


# --- Project and versions ---------------------------------------------------------------------------------------

def project():
    try:
        p = call("GET", f"/api/v3/projects/{urllib.parse.quote(PROJECT)}")
    except SystemExit as e:
        if "-> 404" not in str(e):
            raise
        sys.exit(f"Project '{PROJECT}' not found on {BASE}, or not visible to the token's account: {e}")
    return {"name": p["name"], "identifier": PROJECT, "url": f"{BASE}/projects/{PROJECT}",
            "description": (p.get("description") or {}).get("raw") or "", "updated": p["updatedAt"]}


def set_description(text):
    """Returns the project's new updated stamp."""
    return call("PATCH", f"/api/v3/projects/{PROJECT}", {"description": {"raw": text}})["updatedAt"]


def versions():
    return [{"name": v["name"], "status": v["status"], "due": v.get("endDate"),
             "description": (v.get("description") or {}).get("raw") or ""}
            for v in _elements(f"/api/v3/projects/{PROJECT}/versions")]


def create_version(name, due=None, description=""):
    pid = call("GET", f"/api/v3/projects/{PROJECT}")["id"]
    body = {"name": name, "status": "open", "sharing": "none", "description": {"raw": description},
            "_links": {"definingProject": {"href": f"/api/v3/projects/{pid}"}}}
    if due:
        body["endDate"] = due
    call("POST", "/api/v3/versions", body)


# --- Items --------------------------------------------------------------------------------------------------------

def url(item_id):
    return f"{BASE}/work_packages/{item_id}"


def item(item_id):
    return _item(call("GET", f"/api/v3/work_packages/{item_id}"))


def items(type_name=None):
    """Every item of the project, closed ones included, by id; only those of a type when given."""
    filters = []
    if type_name:
        type_id = _href("types", _types(), type_name, f" among the types enabled in project {PROJECT}").rsplit("/", 1)[1]
        filters = [{"type": {"operator": "=", "values": [type_id]}}]
    # Explicit filters: the default query hides closed work packages.
    return [_item(w) for w in _paged(f"/api/v3/projects/{PROJECT}/work_packages",
                                     {"filters": json.dumps(filters), "sortBy": '[["id","asc"]]'})]


def children(item_id):
    # Status "*" keeps closed children, which the API's default filter hides.
    filters = urllib.parse.quote(json.dumps([{"parent": {"operator": "=", "values": [str(item_id)]}},
                                             {"status": {"operator": "*", "values": []}}]))
    sort = urllib.parse.quote(json.dumps([["id", "asc"]]))
    return [_item(w) for w in _elements(f"/api/v3/work_packages?pageSize={PAGE_SIZE}&filters={filters}&sortBy={sort}")]


_user_names = {}


def _user_name(link):
    """The display name of an activity's user; its id when the account cannot read users."""
    href = (link or {}).get("href")
    if not href:
        return None
    if href not in _user_names:
        try:
            _user_names[href] = (link.get("title") or call("GET", href)["name"])
        except SystemExit:
            _user_names[href] = f"user {href.rsplit('/', 1)[1]}"
    return _user_names[href]


def _generated(activity):
    """A note OpenProject writes itself, one italic line in the reader's language: on a journal of field changes
    when it reschedules an item (a child's or predecessor's dates changed), or in place of a comment its author
    cleared later."""
    text = activity["comment"]["raw"].strip()
    marked = bool(activity.get("details")) or activity.get("updatedAt") != activity.get("createdAt")
    return marked and "\n" not in text and re.fullmatch(r"_[^_].*[^_]_", text) is not None


def comments(item_id):
    """[{"text", "created", "author"}], oldest first; OpenProject's own rescheduling notes left out."""
    return [{"text": a["comment"]["raw"], "created": a["createdAt"], "author": _user_name(a["_links"].get("user"))}
            for a in _elements(f"/api/v3/work_packages/{item_id}/activities")
            if (a.get("comment") or {}).get("raw") and not _generated(a)]


def add_comment(item_id, text):
    call("POST", f"/api/v3/work_packages/{item_id}/activities", {"comment": {"raw": text}})


def create(type_name, subject, description, version=None, parent=None):
    """A new item without dates; an item gets its start date only when it goes In progress."""
    links = {"type": {"href": _href("types", _types(), type_name, f" among the types enabled in project {PROJECT}")}}
    if version:
        links["targetVersions"] = [{"href": _href("versions", _hrefs("versions", f"/api/v3/projects/{PROJECT}/versions"),
                                                  version, f" in project {PROJECT}")}]
    if parent:
        links["parent"] = {"href": f"/api/v3/work_packages/{parent}"}
    wp = call("POST", f"/api/v3/projects/{PROJECT}/work_packages",
              {"subject": subject, "description": {"raw": description}, "_links": links,
               "startDate": None, "dueDate": None})
    # OpenProject copies a parent's start date into a new child despite the empty dates sent.
    if wp.get("startDate") or wp.get("dueDate"):
        wp = call("PATCH", f"/api/v3/work_packages/{wp['id']}",
                  {"lockVersion": wp["lockVersion"], "startDate": None, "dueDate": None})
    return _item(wp)


def update(item_id, **fields):
    """Sets any of subject, description, status, priority, version ("" for none), parent (None for none),
    start, finish (ISO dates); returns the updated item."""
    wp = call("GET", f"/api/v3/work_packages/{item_id}")
    body, links = {"lockVersion": wp["lockVersion"]}, {}
    if "subject" in fields:
        body["subject"] = fields["subject"]
    if "description" in fields:
        body["description"] = {"raw": fields["description"]}
    if fields.get("status"):
        links["status"] = {"href": _href("statuses", _hrefs("statuses", "/api/v3/statuses"), fields["status"])}
    if fields.get("priority"):
        links["priority"] = {"href": _href("priorities", _hrefs("priorities", "/api/v3/priorities"), fields["priority"])}
    if "version" in fields:  # targetVersions: the API silently ignores a "version" link
        found = _hrefs("versions", f"/api/v3/projects/{PROJECT}/versions")
        links["targetVersions"] = [{"href": _href("versions", found, fields["version"], f" in project {PROJECT}")}] \
            if fields["version"] else []
    if "parent" in fields:
        links["parent"] = {"href": f"/api/v3/work_packages/{fields['parent']}" if fields["parent"] else None}
    for field, key in (("start", "startDate"), ("finish", "dueDate")):
        if fields.get(field):
            # A parent scheduled automatically drops its own dates without scheduleManually.
            body.update({key: fields[field], "scheduleManually": True})
    if links:
        body["_links"] = links
    return _item(call("PATCH", f"/api/v3/work_packages/{item_id}", body))


def _allowed_statuses(item_id):
    """{concept or own name: href} of the statuses the workflow lets the item move to from its current one."""
    wp = call("GET", f"/api/v3/work_packages/{item_id}")
    form = call("POST", f"/api/v3/work_packages/{item_id}/form", {"lockVersion": wp["lockVersion"]})
    return {_concept("statuses", s["title"]): s["href"]
            for s in form["_embedded"]["schema"]["status"]["_links"].get("allowedValues", [])}


def reach_status(item_id, status):
    """Sets a status the workflow reaches only through others (a migration's New -> Developed), one allowed
    transition at a time along the delivery's line (DELIVERY_LINE), never past the status sought; toward a free
    status, through free statuses only. Returns the statuses passed through."""
    current = item(item_id)["status"]
    path, seen = [], {current}
    line = DELIVERY_LINE
    # How far along the line a status is: free ones before it, a side one just after the status it leaves.
    reach = lambda s: line.index(s) if s in line else SIDE_STATUSES.get(s, -1)
    while current != status:
        allowed = _allowed_statuses(item_id)
        if status in allowed:
            nxt = status
        else:
            if status in CONCEPTS["statuses"]:
                ahead = [s for s in allowed if s in line and reach(current) < reach(s) < reach(status)]
                nxt = max(ahead, key=reach, default=None)  # the furthest step short of the status sought
            else:
                nxt = next((s for s in allowed if s not in CONCEPTS["statuses"] and s not in seen), None)
            if not nxt or len(path) >= STATUS_STEPS:
                sys.exit(f"#{item_id} stays {current}: from there its type's workflow allows "
                         f"{', '.join(allowed) or 'no status'}, none leading to {status} (passed: "
                         f"{' -> '.join(path) or 'none'}). Allow the transition, or the status for this type, in "
                         f"OpenProject's workflows, then rerun")
        update(item_id, status=nxt)
        path.append(nxt)
        seen.add(nxt)
        current = nxt
    return path


# --- Dependencies -------------------------------------------------------------------------------------------------

# Relation types meaning "from" must wait for "to", and their reverse.
WAITS_FOR = {"follows", "blocked", "required"}
WAITED_BY = {"precedes", "blocks", "requires"}


def relations(ids):
    """{(dependent, prerequisite): reason} among ids, from the relations between them."""
    found = {}
    for r in _paged("/api/v3/relations", {}):
        a, b = _link_id(r["_links"]["from"]), _link_id(r["_links"]["to"])
        if a in ids and b in ids:
            pair = (a, b) if r["type"] in WAITS_FOR else (b, a) if r["type"] in WAITED_BY else None
            if pair:
                found[pair] = found.get(pair) or r.get("description") or ""
    return found


def dependencies(ids, dependents=None):
    """(dependent, prerequisite) pairs among ids, from the relations between them; only those whose dependent is in
    dependents, when given."""
    return {(k, a) for k, a in relations(ids) if dependents is None or k in dependents}


def add_dependency(item_id, after, reason=""):
    call("POST", f"/api/v3/work_packages/{item_id}/relations",
         {"type": "follows", "description": reason, "_links": {"to": {"href": f"/api/v3/work_packages/{after}"}}})


# --- Boards -------------------------------------------------------------------------------------------------------
# A board is a grid scoped to /projects/<p>/boards; each widget's options.queryId is one column's query. A column
# shows its cards by manual order, then id. The manual order belongs to the column's query, so a card that changes
# column (status change) leaves its position behind.

def _filter_value(query_filter, title):
    kind = {"status": "statuses", "type": "types"}.get(query_filter["_links"]["filter"]["href"].rsplit("/", 1)[1])
    return _concept(kind, title) if kind else title


def _boards():
    scope = urllib.parse.quote(json.dumps([{"scope": {"operator": "=", "values": [f"/projects/{PROJECT}/boards"]}}]))
    found = []
    for grid in call("GET", f"/api/v3/grids?filters={scope}")["_embedded"]["elements"]:
        columns = []
        for widget in sorted(grid["widgets"], key=lambda w: w["startColumn"]):
            query = call("GET", f"/api/v3/queries/{widget['options']['queryId']}?pageSize={PAGE}")
            filters = {f["_links"]["filter"]["title"]: [_filter_value(f, v["title"]) for v in f["_links"]["values"]]
                       for f in query["filters"]}
            cards = [w["id"] for w in query["_embedded"]["results"]["_embedded"]["elements"]]
            columns.append({"query": query["id"], "name": query["name"], "filters": filters, "cards": cards})
        found.append({"name": grid["name"], "columns": columns})
    return found


def boards():
    """[{"name", "columns": [{"name", "filters": {name: [values]}, "cards": [ids in display order]}]}]."""
    return [{"name": b["name"], "columns": [{k: c[k] for k in ("name", "filters", "cards")} for c in b["columns"]]}
            for b in _boards()]


def boards_url():
    return f"{BASE}/projects/{PROJECT}/boards"


def ranked_column(ids):
    """(where, card ids in display order) of the ranking board's column holding the most of ids, or None without
    a ranking board."""
    if not BOARD:
        return None
    board = next((b for b in boards() if b["name"] == BOARD), None)
    if not board:
        sys.exit(f"No board '{BOARD}' in {PROJECT} (openproject.board of {CONFIG_PATH}): create it in OpenProject, "
                 "a column holding the User stories and Bugs in a free status, or fix the config, then rerun")
    column = max(board["columns"], key=lambda c: sum(i in ids for i in c["cards"]))  # first column on a tie
    return f"column '{BOARD}' / '{column['name']}'", column["cards"]


def rank(sequence):
    """Orders the ranking board's column by sequence; False without a ranking board."""
    if not BOARD:
        return False
    order(sequence, BOARD)
    print(f"BOARD {boards_url()}")
    return True


def order(ids, board_name=None):
    """Puts ids first, in this order, in every column holding them (of board_name, else of every board); the
    column's other cards keep their order after."""
    selected = [b for b in _boards() if board_name in (None, b["name"])]
    if not selected:
        sys.exit(f"No board{' ' + board_name if board_name else ''} in {PROJECT}")
    placed = set()
    for board in selected:
        for c in board["columns"]:
            mine = [i for i in ids if i in c["cards"]]
            if not mine:
                continue
            sequence = mine + [i for i in c["cards"] if i not in mine]
            call("PATCH", f"/api/v3/queries/{c['query']}/order",
                 {"delta": {str(i): (n + 1) * POSITION_STEP for n, i in enumerate(sequence)}})
            shown = [w["id"] for w in
                     call("GET", f"/api/v3/queries/{c['query']}?pageSize={PAGE}")["_embedded"]["results"]["_embedded"]["elements"]]
            if shown != sequence:
                sys.exit(f"Order not saved in {board['name']} / {c['name']}: expected {sequence}, board shows {shown}")
            print(f"ORDERED {board['name']} / {c['name']}: " + ", ".join(f"#{i}" for i in mine))
            placed.update(mine)
    missing = [i for i in ids if i not in placed]
    if missing:
        print("NOT ON A BOARD " + ", ".join(f"#{i}" for i in missing) + " (no column's filters match them)")


# --- Check --------------------------------------------------------------------------------------------------------

def check():
    """Lines naming each mapped name the tracker lacks (empty when the mapping is complete)."""
    missing = []
    for kind, found, where in (("types", _types(), "enabled in the project"),
                               ("statuses", _hrefs("statuses", "/api/v3/statuses"), "on the instance"),
                               ("priorities", _hrefs("priorities", "/api/v3/priorities"), "on the instance")):
        missing += [f"MISSING {LABEL[kind].lower()} {c} (named '{NAMES[kind][c]}'): not {where}"
                    for c in CONCEPTS[kind] if c not in found]
    if BOARD and not any(b["name"] == BOARD for b in _boards()):
        missing.append(f"MISSING board '{BOARD}' in the project")
    return missing

