"""Gitea backend: the tracker primitives over Gitea's API v1, on the repository of .claude/backlog.json (config.py).

Items are the repository's issues that carry a type label. Types, statuses, and priorities are exclusive labels
(`<scope>/<name>`, one scope per kind); any other label of the statuses' scope is a free status. Versions are
milestones; the project description is a page of the repository's wiki. An item's parent and start date live in a
footer ending its issue's body, behind an HTML comment the scripts write and strip; its finish date is the issue's
deadline. Closed and Rejected close the issue, any other status reopens it. The board, when set, is a project of
the repository whose columns each hold statuses; each status change moves a User story's or Bug's card to its
status's column. Items come back in the plugin's concepts and go out in the tracker's names (shared/config.md).
"""
import base64
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

from concepts import BOARD_TYPES, COLUMNS, CONCEPTS, LABEL
from config import CONFIG, CONFIG_DOC, PATH as CONFIG_PATH, run, term

PAGE = 50  # elements per request: the instance's max_response_items caps larger pages (50 by default)
POSITION_STEP = 1024  # gap between card positions, so a later drag in the UI fits between two cards
HTTP_TIMEOUT = 60  # seconds per request; an unreachable host fails instead of hanging
ERROR_SHOWN = 1000  # characters of an error response shown: enough for the instance's message, short in chat
NEW = "New"  # the free status of a new item, and of an open issue without a status label
NORMAL = "Normal"  # the priority of a new item, and of an issue without a priority label
CLOSING = {"Closed", "Rejected"}  # the statuses that close the issue
WIKI_PAGE = "Backlog"  # the wiki page holding the project description, unless gitea.wiki_page names another
DEADLINE_TIME = "T12:00:00Z"  # noon UTC: the deadline keeps its date in every server time zone
FOOTER = re.compile(r"\n*<!-- backlog:meta((?: \w+=\S+)*) -->.*\Z", re.S)  # the footer runs to the body's end
COLORS = {"types": "#1d76db", "statuses": "#fbca04", "priorities": "#d93f0b"}  # labels created by init


def _section():
    section = CONFIG.get("gitea") or {}
    missing = [f"gitea.{key}" for key in ("url", "repo", "token_command") if not section.get(key)]
    errors = []
    if section.get("repo") and not re.fullmatch(r"[^/\s]+/[^/\s]+", str(section["repo"])):
        errors.append(f"gitea.repo is '{section['repo']}', not <owner>/<name>")
    scopes = []
    for kind, concepts in CONCEPTS.items():
        names = section.get(kind) if isinstance(section.get(kind), dict) else {}
        missing += [f"gitea.{kind}.{c}" for c in concepts if not names.get(c)]
        mapped = [str(names[c]) for c in concepts if names.get(c)]
        errors += [f"gitea.{kind} maps {', '.join(c for c in concepts if names.get(c) == n)} all to '{n}'"
                   for n in sorted(set(mapped)) if mapped.count(n) > 1]
        found = {n.rpartition("/")[0] for n in mapped}
        if "" in found or len(found) > 1:
            errors.append(f"gitea.{kind}: each label is '<scope>/<name>', one scope for all ({', '.join(mapped)})")
        scopes += found
    if len(scopes) == 3 and len(set(scopes)) < 3:
        errors.append("gitea.types, statuses, and priorities each need their own label scope")
    missing += [f"gitea.{key} (a name)" for key in ("board", "wiki_page")
                if key in section and not (isinstance(section[key], str) and section[key])]
    columns = section.get("columns")
    if "columns" in section and not (isinstance(columns, dict) and columns and all(
            isinstance(s, list) and all(isinstance(x, str) for x in s) for s in columns.values())):
        errors.append('gitea.columns is {"<column>": ["<status>", ...], ...}')
    errors = ([f"{', '.join(missing)} missing"] if missing else []) + errors
    if errors:
        sys.exit(f"{CONFIG_PATH}: {'; '.join(errors)} ({CONFIG_DOC})")
    return section


def _token(command):
    r = run(command)
    if r.returncode or not r.stdout.strip():
        sys.exit(f"gitea.token_command of {CONFIG_PATH} printed no token (exit {r.returncode})"
                 f"{': ' + r.stderr.strip()[:ERROR_SHOWN] if r.stderr.strip() else ''}. Run it in a terminal to see what it prints, then fix it")
    return r.stdout.strip()


_SECTION = _section()
BASE = _SECTION["url"].rstrip("/")
REPO = _SECTION["repo"]
OWNER, NAME = REPO.split("/")
R = f"/repos/{urllib.parse.quote(OWNER)}/{urllib.parse.quote(NAME)}"
BOARD = _SECTION.get("board")  # the project the backlog is ranked on, or None
WIKI = _SECTION.get("wiki_page") or WIKI_PAGE
COLUMN_STATUSES = list((_SECTION.get("columns") or dict(COLUMNS)).items())  # [(column, statuses)], in board order
AUTH = "token " + _token(_SECTION["token_command"])
NAMES = {kind: {c: str(_SECTION[kind][c]) for c in concepts} for kind, concepts in CONCEPTS.items()}  # concept -> label
_CONCEPT = {kind: {n: c for c, n in names.items()} for kind, names in NAMES.items()}  # label -> concept
SCOPE = {kind: next(iter(names.values())).rpartition("/")[0] for kind, names in NAMES.items()}
_labels_found = None  # the repository's labels by name, read once per command


# --- HTTP and names ---------------------------------------------------------------------------------------------

def call(method, path, body=None, query=None, missing_ok=False):
    """path is an API path under /api/v1; returns the JSON answer, or None when empty (or a 404 with missing_ok)."""
    url = f"{BASE}/api/v1{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    data = json.dumps(body).encode() if body is not None else None
    token_hint = f"token rejected: check gitea.token_command in {CONFIG_PATH}"
    try:
        req = urllib.request.Request(url, data=data, method=method, headers={
            "Authorization": AUTH, "Content-Type": "application/json", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as r:
            text = r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        if e.code == 404 and missing_ok:
            return None
        hint = {401: f" ({token_hint})",
                403: f" (the account of gitea.token_command needs write access to {REPO}, and a token with the "
                     f"write:issue and write:repository scopes)",
                404: f" (check gitea.url and gitea.repo in {CONFIG_PATH}, and that the token's account sees the "
                     f"repository)"}.get(e.code, "")
        sys.exit(f"{method} {path} -> {e.code}{hint}: {e.read().decode('utf-8', errors='replace')[:ERROR_SHOWN]}")
    except (OSError, ValueError) as e:  # URLError (DNS, refused, TLS), timeout, a URL without http(s)://
        sys.exit(f"{method} {BASE}{path} failed ({getattr(e, 'reason', e)}): check gitea.url in {CONFIG_PATH}, "
                 f"the network or VPN, and that the instance opens in a browser")
    if not text.strip():
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        sys.exit(f"{method} {path} answered with a web page instead of JSON ({token_hint}, and that gitea.url is "
                 f"the instance's base URL): {text[:ERROR_SHOWN]}")


def _paged(path, query=None):
    found, page = [], 1
    while True:
        batch = call("GET", path, query={**(query or {}), "page": page, "limit": PAGE}) or []
        found += batch
        if len(batch) < PAGE:
            return found
        page += 1


def _labels():
    global _labels_found
    if _labels_found is None:
        _labels_found = {label["name"]: label for label in _paged(f"{R}/labels")}
    return _labels_found


def _concept(kind, label):
    """The concept of a label; any other label of the kind's scope is its name after the scope, marked when it
    reads as a concept so it never passes for one."""
    if label in _CONCEPT[kind]:
        return _CONCEPT[kind][label]
    name = label[len(SCOPE[kind]) + 1:]
    return f"{name} (unmapped)" if name in NAMES[kind] else name


def _label_name(kind, name):
    return NAMES[kind].get(name) or f"{SCOPE[kind]}/{name}"


def _label_id(kind, name):
    label = _label_name(kind, name)
    if label not in _labels():
        mapped = f" (label '{label}' in {CONFIG_PATH})" if name in NAMES[kind] else f" (label '{label}')"
        sys.exit(f"{LABEL[kind]} '{name}'{mapped} not found in {REPO}. Available: {', '.join(available(kind)) or 'none'}. "
                 f"`tracker.py init` creates the plugin's labels")
    return _labels()[label]["id"]


def _in_scope(kind, label):
    return label.startswith(SCOPE[kind] + "/")


def available(kind):
    """The names an item's status, priority, or version can take (concepts, and the repository's other names)."""
    if kind == "versions":
        return [m["title"] for m in _milestones()]
    return [_concept(kind, n) for n in _labels() if _in_scope(kind, n)]


# --- Project and versions ---------------------------------------------------------------------------------------

def _repo():
    return call("GET", R)


def _wiki():
    return call("GET", f"{R}/wiki/page/{urllib.parse.quote(WIKI)}", missing_ok=True)


def project():
    repo, page = _repo(), _wiki()
    text = base64.b64decode(page["content_base64"]).decode("utf-8", errors="replace") if page else ""
    return {"name": repo["name"], "identifier": REPO, "url": f"{repo['html_url']}/issues",
            "description": text.replace("\r\n", "\n").strip(),
            "updated": ((page or {}).get("last_commit") or {}).get("sha") or ""}


def set_description(text):
    """Returns the project's new updated stamp."""
    body = {"title": WIKI, "content_base64": base64.b64encode(text.encode("utf-8")).decode(),
            "message": "Project description"}
    if _wiki():
        call("PATCH", f"{R}/wiki/page/{urllib.parse.quote(WIKI)}", body)
    else:
        call("POST", f"{R}/wiki/new", body)
    return project()["updated"]


def _milestones():
    return _paged(f"{R}/milestones", {"state": "all"})


def _milestone_id(name):
    found = {m["title"]: m["id"] for m in _milestones()}
    if name not in found:
        sys.exit(f"Version '{name}' not found in {REPO}. Available: {', '.join(found) or 'none'}")
    return found[name]


def versions():
    return [{"name": m["title"], "status": m["state"], "due": (m.get("due_on") or "")[:10] or None,
             "description": m.get("description") or ""}
            for m in _milestones()]


def create_version(name, due=None, description=""):
    body = {"title": name, "description": description}
    if due:
        body["due_on"] = due + DEADLINE_TIME
    call("POST", f"{R}/milestones", body)


# --- Items --------------------------------------------------------------------------------------------------------

def _split(body):
    """(description, {"parent", "start"}) of an issue's body."""
    body = (body or "").replace("\r\n", "\n")
    m = FOOTER.search(body)
    if not m:
        return body.strip(), {}
    return body[:m.start()].strip(), dict(p.split("=", 1) for p in m.group(1).split())


def _body(description, meta):
    """An issue's body: the description, then the footer when the item has a parent or a start date."""
    meta = {k: v for k, v in meta.items() if v}
    if not meta:
        return description
    footer = [f"<!-- backlog:meta{''.join(f' {k}={v}' for k, v in meta.items())} -->"]
    if meta.get("parent"):
        footer.append(f"{term('Parent')}: #{meta['parent']}")
    return f"{description}\n\n" + "\n".join(footer)


def _item(issue):
    labels = [label["name"] for label in issue.get("labels") or []]
    found = {kind: next((n for n in labels if _in_scope(kind, n)), None) for kind in CONCEPTS}
    description, meta = _split(issue.get("body"))
    closed = issue["state"] == "closed"
    return {"id": issue["number"], "type": _concept("types", found["types"]) if found["types"] else None,
            "subject": issue["title"],
            "status": _concept("statuses", found["statuses"]) if found["statuses"] else "Closed" if closed else NEW,
            "priority": _concept("priorities", found["priorities"]) if found["priorities"] else NORMAL,
            "parent": int(meta["parent"]) if meta.get("parent", "").isdigit() else None,
            "versions": [issue["milestone"]["title"]] if issue.get("milestone") else [],
            "description": description, "updated": issue["updated_at"],
            "start": meta.get("start"), "finish": (issue.get("due_date") or "")[:10] or None}


def _issue(item_id):
    issue = call("GET", f"{R}/issues/{item_id}", missing_ok=True)
    if not issue or issue.get("pull_request"):
        sys.exit(f"#{item_id} is not an issue of {REPO}")
    if not any(_in_scope("types", label["name"]) for label in issue.get("labels") or []):
        sys.exit(f"#{item_id} has no {SCOPE['types']}/ label: it is not a backlog item")
    return issue


def url(item_id):
    return f"{BASE}/{REPO}/issues/{item_id}"


def item(item_id):
    return _item(_issue(item_id))


def items(type_name=None):
    """Every item of the project, closed ones included, by id; only those of a type when given."""
    if type_name and type_name not in NAMES["types"]:
        sys.exit(f"Type '{type_name}' not found. Available: {', '.join(NAMES['types'])}")
    # Several labels in the filter match the issues carrying all of them, so "any type" is filtered here.
    query = {"state": "all", "type": "issues", **({"labels": NAMES["types"][type_name]} if type_name else {})}
    found = [_item(i) for i in _paged(f"{R}/issues", query)]
    return sorted((i for i in found if i["type"] in NAMES["types"]), key=lambda i: i["id"])


def children(item_id):
    return [i for i in items() if i["parent"] == item_id]


def comments(item_id):
    """[{"text", "created", "author"}], oldest first."""
    return [{"text": c["body"], "created": c["created_at"],
             "author": (c.get("user") or {}).get("full_name") or (c.get("user") or {}).get("login")}
            for c in call("GET", f"{R}/issues/{item_id}/comments") or [] if c.get("body")]


def add_comment(item_id, text):
    call("POST", f"{R}/issues/{item_id}/comments", {"body": text})


def create(type_name, subject, description, version=None, parent=None):
    """A new open item, status New, priority Normal, without dates."""
    if type_name not in NAMES["types"]:
        sys.exit(f"Type '{type_name}' not found. Available: {', '.join(NAMES['types'])}")
    if parent:
        _issue(parent)
    body = {"title": subject, "body": _body(description, {"parent": parent}),
            "labels": [_label_id("types", type_name), _label_id("statuses", NEW), _label_id("priorities", NORMAL)]}
    if version:
        body["milestone"] = _milestone_id(version)
    issue = call("POST", f"{R}/issues", body)
    _place(issue, type_name, NEW)
    return item(issue["number"])


def update(item_id, **fields):
    """Sets any of subject, description, status, priority, version ("" for none), parent (None for none),
    start, finish (ISO dates); returns the updated item."""
    issue = _issue(item_id)
    before = _item(issue)
    edit, swap = {}, {}
    if fields.get("status"):
        swap["statuses"] = _label_id("statuses", fields["status"])
        edit["state"] = "closed" if fields["status"] in CLOSING else "open"
    if fields.get("priority"):
        swap["priorities"] = _label_id("priorities", fields["priority"])
    if "subject" in fields:
        edit["title"] = fields["subject"]
    description, meta = _split(issue.get("body"))
    if "description" in fields:
        description = fields["description"]
    if "parent" in fields:
        if fields["parent"]:
            _issue(fields["parent"])
        meta["parent"] = fields["parent"] or None
    if fields.get("start"):
        meta["start"] = fields["start"]
    if "description" in fields or "parent" in fields or fields.get("start"):
        edit.update({"body": _body(description, meta), "content_version": issue.get("content_version")})
    if fields.get("finish"):
        edit["due_date"] = fields["finish"] + DEADLINE_TIME
    if "version" in fields:
        edit["milestone"] = _milestone_id(fields["version"]) if fields["version"] else 0
    if edit:
        call("PATCH", f"{R}/issues/{item_id}", edit)
    if swap:
        kept = [label["id"] for label in issue.get("labels") or []
                if not any(_in_scope(kind, label["name"]) for kind in swap)]
        call("PUT", f"{R}/issues/{item_id}/labels", {"labels": kept + list(swap.values())})
    if fields.get("status") and fields["status"] != before["status"]:
        _place(issue, before["type"], fields["status"])
    return item(item_id)


# --- Dependencies -------------------------------------------------------------------------------------------------

def _blockers(item_id):
    """The numbers of the issues of the repository that item_id waits for."""
    return {i["number"] for i in _paged(f"{R}/issues/{item_id}/dependencies")
            if (i.get("repository") or {}).get("full_name", REPO) == REPO}


def dependencies(ids, dependents=None):
    """(dependent, prerequisite) pairs among ids; only those whose dependent is in dependents, when given.
    Each dependent read costs one request, so callers name the few they need."""
    wanted = ids if dependents is None else set(ids) & set(dependents)
    return {(k, a) for k in wanted for a in _blockers(k) if a in ids}


def reason_comment(after, reason):
    """The comment on the dependent issue that holds a dependency's reason."""
    return f"{term('Depends on')} #{after}: {reason}"


def relations(ids):
    """{(dependent, prerequisite): reason} among ids; the reason is read from its comment on the dependent issue."""
    found = {}
    for k, a in sorted(dependencies(ids)):
        prefix = reason_comment(a, "")
        texts = [c["text"].strip() for c in comments(k) if c["text"].strip().startswith(prefix)]
        found[(k, a)] = texts[-1][len(prefix):].strip() if texts else ""
    return found


def add_dependency(item_id, after, reason=""):
    if after in _blockers(item_id):
        return
    call("POST", f"{R}/issues/{item_id}/dependencies", {"owner": OWNER, "repo": NAME, "index": after})
    if reason:
        add_comment(item_id, reason_comment(after, reason))


# --- Board --------------------------------------------------------------------------------------------------------
# The board is a project of the repository; gitea.columns (concepts.COLUMNS by default) names the statuses each
# column holds. Gitea's columns ignore labels, so create and update move each card; a column lists its cards by
# their sorting value, which order writes.

def _project(missing_ok=False):
    found = next((p for p in _paged(f"{R}/projects", {"state": "open"}) if p["title"] == BOARD), None)
    if not found and not missing_ok:
        sys.exit(f"No open project '{BOARD}' in {REPO} (gitea.board of {CONFIG_PATH}): run `tracker.py init` to "
                 "create it, or fix the config, then rerun")
    return found


def _board():
    """{"id", "url", "columns": [{"id", "name", "statuses", "cards": [(number, global id) in display order]}]}."""
    p = _project()
    statuses = dict(COLUMN_STATUSES)
    columns = [{"id": c["id"], "name": c["title"], "statuses": statuses.get(c["title"], []),
                "cards": [(i["number"], i["id"]) for i in _paged(f"{R}/projects/{p['id']}/columns/{c['id']}/issues")]}
               for c in sorted(_paged(f"{R}/projects/{p['id']}/columns"), key=lambda c: c.get("sorting", 0))]
    return {"id": p["id"], "url": p.get("html_url") or boards_url(), "columns": columns}


def _place(issue, type_name, status):
    """Puts a User story's or Bug's card at the end of the board column holding its status; off the board when
    no column holds it."""
    if not BOARD or type_name not in BOARD_TYPES:
        return
    board = _board()
    target = next((c for c in board["columns"] if status in c["statuses"]), None)
    current = next((c for c in board["columns"] if issue["number"] in [n for n, _ in c["cards"]]), None)
    if target and target is not current:
        call("POST", f"{R}/projects/{board['id']}/columns/{target['id']}/issues/{issue['id']}")
    elif not target and current:
        call("DELETE", f"{R}/projects/{board['id']}/columns/{current['id']}/issues/{issue['id']}")


def boards():
    """[{"name", "columns": [{"name", "filters": {name: [values]}, "cards": [ids in display order]}]}]."""
    if not BOARD:
        return []
    return [{"name": BOARD, "columns": [{"name": c["name"], "filters": {"Type": BOARD_TYPES, "Status": c["statuses"]},
                                         "cards": [n for n, _ in c["cards"]]} for c in _board()["columns"]]}]


def boards_url():
    return f"{BASE}/{REPO}/projects"


def ranked_column(ids):
    """(where, card ids in display order) of the board's column holding the most of ids, or None without a board."""
    if not BOARD:
        return None
    column = max(boards()[0]["columns"], key=lambda c: sum(i in ids for i in c["cards"]))  # first column on a tie
    return f"column '{BOARD}' / '{column['name']}'", column["cards"]


def rank(sequence):
    """Orders the board's column by sequence; False without a board."""
    if not BOARD:
        return False
    order(sequence)
    print(f"BOARD {boards_url()}")
    return True


def order(ids, board_name=None):
    """Puts ids first, in this order, in every column holding them; the column's other cards keep their order after."""
    if not BOARD or board_name not in (None, BOARD):
        sys.exit(f"No board{' ' + board_name if board_name else ''} in {REPO} (gitea.board of {CONFIG_PATH})")
    board, placed = _board(), set()
    for c in board["columns"]:
        global_id = dict(c["cards"])
        mine = [i for i in ids if i in global_id]
        if not mine:
            continue
        sequence = mine + [n for n, _ in c["cards"] if n not in mine]
        for n, k in enumerate(sequence):
            call("POST", f"{R}/projects/{board['id']}/issues/{global_id[k]}/move",
                 {"column_id": c["id"], "sorting": (n + 1) * POSITION_STEP})
        shown = [i["number"] for i in _paged(f"{R}/projects/{board['id']}/columns/{c['id']}/issues")]
        if shown != sequence:
            sys.exit(f"Order not saved in {BOARD} / {c['name']}: expected {sequence}, board shows {shown}")
        print(f"ORDERED {BOARD} / {c['name']}: " + ", ".join(f"#{i}" for i in mine))
        placed.update(mine)
    missing = [i for i in ids if i not in placed]
    if missing:
        print("NOT ON A BOARD " + ", ".join(f"#{i}" for i in missing) + " (no column holds their status)")


# --- Setup and check ----------------------------------------------------------------------------------------------

def _wanted_labels():
    """[(kind, label)] the plugin uses: the mapped names, then the free statuses of the board's columns and New."""
    wanted = [(kind, NAMES[kind][c]) for kind, concepts in CONCEPTS.items() for c in concepts]
    free = [s for _, statuses in COLUMN_STATUSES for s in statuses if s not in NAMES["statuses"]]
    wanted += [("statuses", _label_name("statuses", s)) for s in dict.fromkeys([NEW] + free)]
    return wanted


def init(name):
    """Creates the labels, and the board with its columns, that the repository lacks, and puts the User stories
    and Bugs off the board in their columns; the repository itself and name stay as they are, so a rerun is safe."""
    global _labels_found
    labels = _labels()
    for kind, label in _wanted_labels():
        if label not in labels:
            call("POST", f"{R}/labels", {"name": label, "color": COLORS[kind], "exclusive": True})
            print(f"LABEL {label}")
        elif not labels[label].get("exclusive"):
            call("PATCH", f"{R}/labels/{labels[label]['id']}", {"exclusive": True})
            print(f"LABEL {label} made exclusive")
    _labels_found = None
    if not BOARD:
        print(f"LABELS ready in {REPO}; no board (gitea.board)")
        return
    p = _project(missing_ok=True)
    if not p:
        p = call("POST", f"{R}/projects", {"title": BOARD, "template_type": "none"})
        print(f"BOARD {BOARD}")
    titles = {c["title"]: c for c in _paged(f"{R}/projects/{p['id']}/columns")}
    for title, _ in COLUMN_STATUSES:
        if title not in titles:
            titles[title] = call("POST", f"{R}/projects/{p['id']}/columns", {"title": title})
            print(f"COLUMN {BOARD} / {title}")
    first = titles[COLUMN_STATUSES[0][0]]
    if not first.get("default"):
        call("POST", f"{R}/projects/{p['id']}/columns/{first['id']}/default")
    call("POST", f"{R}/projects/{p['id']}/columns/move", {"column_ids": [titles[t]["id"] for t, _ in COLUMN_STATUSES]
                                                          + [c["id"] for t, c in titles.items()
                                                             if t not in dict(COLUMN_STATUSES)]})
    on_board = {n for c in _board()["columns"] for n, _ in c["cards"]}
    for t in BOARD_TYPES:
        for i in items(t):
            if i["id"] not in on_board:
                _place(call("GET", f"{R}/issues/{i['id']}"), t, i["status"])
                print(f"CARD #{i['id']} {i['status']}")
    print(f"BOARD ready {boards_url()}")


def check():
    """Lines naming each thing the repository lacks for the mapping (empty when it is complete)."""
    repo = _repo()
    missing = []
    if not repo.get("has_issues"):
        missing.append(f"MISSING issues: enable them in the settings of {REPO}")
    if not (repo.get("internal_tracker") or {}).get("enable_issue_dependencies"):
        missing.append(f"MISSING issue dependencies: enable them in the settings of {REPO}")
    if not repo.get("has_wiki"):
        missing.append(f"MISSING wiki (it holds the project description): enable it in the settings of {REPO}")
    labels = _labels()
    for kind, label in _wanted_labels():
        if label not in labels:
            missing.append(f"MISSING label '{label}' ({LABEL[kind].lower()}): `tracker.py init` creates it")
        elif not labels[label].get("exclusive"):
            missing.append(f"MISSING exclusive label '{label}': `tracker.py init` makes it exclusive")
    if BOARD:
        if not repo.get("has_projects"):
            missing.append(f"MISSING projects (the board): enable them in the settings of {REPO}")
        p = _project(missing_ok=True)
        if not p:
            missing.append(f"MISSING board '{BOARD}': `tracker.py init` creates it")
        else:
            titles = {c["title"] for c in _paged(f"{R}/projects/{p['id']}/columns")}
            missing += [f"MISSING column '{t}' of board '{BOARD}': `tracker.py init` creates it"
                        for t, _ in COLUMN_STATUSES if t not in titles]
    return missing
