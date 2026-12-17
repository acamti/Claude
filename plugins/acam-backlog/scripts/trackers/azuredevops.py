"""Azure DevOps backend: the tracker primitives over the REST API 7.1, on the project of .claude/backlog.json (config.py).

Items come back in the plugin's concepts and go out in the tracker's names (mapping: shared/config.md); any other
name (a free state, a version) passes unchanged. Versions are the project's iterations; priorities are the
Priority field's values 1-4; descriptions and comments are stored as Markdown; the board order is the Stack Rank
field. An item is a dict: id, type, subject, status, priority, parent, versions, description, updated, start, finish.
"""
import base64
import datetime
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

from concepts import CONCEPTS, LABEL
from config import CONFIG, CONFIG_DOC, PATH as CONFIG_PATH, run

PAGE = 200  # work items per batch request: the API's maximum
OPERATION_WAIT = 60  # seconds for the project description's asynchronous update, usually a few
OPERATION_POLL = 1  # seconds between checks of that update: short against its usual few seconds, light on the API
RANK_STEP = 1000  # gap between Stack Rank values written by order, so a later drag in the UI fits between two cards
HTTP_TIMEOUT = 60  # seconds per request: a batch of 200 items takes a few; an unreachable host fails instead of hanging
ERROR_SHOWN = 1000  # characters of an error response shown: enough for the service's message, short in chat
F = {"type": "System.WorkItemType", "subject": "System.Title", "status": "System.State",
     "priority": "Microsoft.VSTS.Common.Priority", "version": "System.IterationPath",
     "description": "System.Description", "updated": "System.ChangedDate", "rank": "Microsoft.VSTS.Common.StackRank",
     "start": "Microsoft.VSTS.Scheduling.StartDate", "finish": "Microsoft.VSTS.Scheduling.FinishDate"}
PARENT = "System.LinkTypes.Hierarchy-Reverse"
PREDECESSOR = "System.LinkTypes.Dependency-Reverse"  # on the dependent item, pointing to what it waits for


def _section():
    section = CONFIG.get("azuredevops") or {}
    missing = [f"azuredevops.{key}" for key in ("organization", "project", "token_command") if not section.get(key)]
    for kind, concepts in CONCEPTS.items():
        names = section.get(kind) if isinstance(section.get(kind), dict) else {}
        missing += [f"azuredevops.{kind}.{c}" for c in concepts if not names.get(c)]
        mapped = [names[c] for c in concepts if names.get(c)]
        if len(set(mapped)) < len(mapped):
            missing.append(f"azuredevops.{kind} maps two concepts to one name")
    if missing:
        sys.exit(f"{CONFIG_PATH}: {'; '.join(missing)} ({CONFIG_DOC})")
    return section


def _token(command):
    r = run(command)
    if r.returncode or not r.stdout.strip():
        sys.exit(f"azuredevops.token_command of {CONFIG_PATH} printed no token (exit {r.returncode})"
                 f"{': ' + r.stderr.strip()[:ERROR_SHOWN] if r.stderr.strip() else ''}. Run it in a terminal to see what it prints, then fix it")
    return r.stdout.strip()


_SECTION = _section()
ORG = _SECTION["organization"].rstrip("/")
PROJECT = _SECTION["project"]
BOARD = _SECTION.get("board")  # the board the backlog is ranked on, or None
AUTH = "Basic " + base64.b64encode(f":{_token(_SECTION['token_command'])}".encode()).decode()
NAMES = {kind: {c: str(_SECTION[kind][c]) for c in concepts} for kind, concepts in CONCEPTS.items()}  # concept -> tracker
_CONCEPT = {kind: {n: c for c, n in names.items()} for kind, names in NAMES.items()}  # tracker -> concept
_P = urllib.parse.quote(PROJECT)


# --- HTTP and names ---------------------------------------------------------------------------------------------

def call(method, path, body=None, version="7.1", scope=_P, patch=False):
    """path is under _apis/; scope is the URL segment before it: the project, '<project>/<team>', or '' (organization)."""
    url = f"{ORG}/{scope + '/' if scope else ''}_apis/{path}{'&' if '?' in path else '?'}api-version={version}"
    token_hint = f"token rejected: check azuredevops.token_command in {CONFIG_PATH}"
    try:
        # X-TFS-FedAuthRedirect: a rejected token gets a 401, rather than a 203 with the sign-in page
        req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                     headers={"Authorization": AUTH, "X-TFS-FedAuthRedirect": "Suppress",
                                              "Content-Type":
                                              "application/json-patch+json" if patch else "application/json"})
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as r:
            status, text = r.status, r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        hint = {401: f" ({token_hint})",
                403: f" (the token needs the scopes Work Items read, write & manage and Project and Team read, and "
                     f"its account access to {PROJECT})",
                404: f" (check azuredevops.organization and azuredevops.project in {CONFIG_PATH}, and that the "
                     f"token's account can open the project)"}.get(e.code, "")
        sys.exit(f"{method} {path} -> {e.code}{hint}: {e.read().decode('utf-8', errors='replace')[:ERROR_SHOWN]}")
    except (OSError, ValueError) as e:  # URLError (DNS, refused, TLS), timeout, a URL without https://
        sys.exit(f"{method} {url} failed ({getattr(e, 'reason', e)}): check azuredevops.organization in "
                 f"{CONFIG_PATH}, the network or VPN, and that the organization opens in a browser")
    if status == 203:
        sys.exit(f"{method} {path} -> 203, the sign-in page ({token_hint})")
    if not text.strip():
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        sys.exit(f"{method} {path} answered with a web page instead of JSON ({token_hint}, and that "
                 f"azuredevops.organization is the organization's URL): {text[:ERROR_SHOWN]}")


def _concept(kind, name):
    """The concept of a tracker's name; any other name stays, marked when it reads as a concept."""
    if name in _CONCEPT[kind]:
        return _CONCEPT[kind][name]
    return f"{name} (unmapped)" if name in NAMES[kind] else name


def _name(kind, concept):
    return NAMES[kind].get(concept, concept)


def _date(value):
    return value[:10] if value else None


def _id(url):
    return int(url.rstrip("/").rsplit("/", 1)[1])


def _item(w):
    f = w["fields"]
    relations = w.get("relations") or []
    parent = next((_id(r["url"]) for r in relations if r["rel"] == PARENT), None)
    path = f.get(F["version"]) or PROJECT
    version = path.split("\\", 1)[1] if "\\" in path else None
    priority = f.get(F["priority"])
    return {"id": w["id"], "type": _concept("types", f[F["type"]]), "subject": f[F["subject"]],
            "status": _concept("statuses", f[F["status"]]),
            "priority": _concept("priorities", str(priority)) if priority is not None else "Normal",
            "parent": parent, "versions": [version] if version else [], "description": f.get(F["description"]) or "",
            "updated": f[F["updated"]], "start": _date(f.get(F["start"])), "finish": _date(f.get(F["finish"])),
            "_rank": f.get(F["rank"]), "_relations": relations}


def _public(i):
    return {k: v for k, v in i.items() if not k.startswith("_")}


# --- Project and versions ---------------------------------------------------------------------------------------

def _project():
    return call("GET", f"projects/{_P}?includeCapabilities=true", scope="")


def project():
    p = _project()
    return {"name": p["name"], "identifier": p["name"], "url": f"{ORG}/{_P}",
            "description": p.get("description") or "", "updated": p["lastUpdateTime"]}


def set_description(text):
    """Returns the project's new updated stamp."""
    operation = call("PATCH", f"projects/{_project()['id']}", {"description": text}, scope="")
    deadline = time.time() + OPERATION_WAIT
    while (state := call("GET", f"operations/{operation['id']}", scope="")["status"]) not in ("succeeded", "failed",
                                                                                              "cancelled"):
        if time.time() > deadline:
            sys.exit(f"The project description's update is still running after {OPERATION_WAIT}s: rerun later")
        time.sleep(OPERATION_POLL)
    if state != "succeeded":
        sys.exit(f"The project description's update ended {state} in Azure DevOps: rerun, or set the description "
                 f"in the project's settings")
    return project()["updated"]


def _iterations():
    return call("GET", "wit/classificationnodes/Iterations?$depth=1").get("children", [])


def versions():
    return [{"name": n["name"], "status": "open", "due": _date((n.get("attributes") or {}).get("finishDate")),
             "description": ""}
            for n in _iterations()]


def create_version(name, due=None, description=""):
    """An iteration; Azure DevOps dates an iteration by both ends, so a due date also starts it today."""
    body = {"name": name}
    if due:
        body["attributes"] = {"startDate": datetime.date.today().isoformat() + "T00:00:00Z",
                              "finishDate": f"{due}T00:00:00Z"}
    call("POST", "wit/classificationnodes/Iterations", body)


def _types():
    return {w["name"] for w in call("GET", "wit/workitemtypes")["value"]}


def _states(type_name):
    return [s["name"] for s in call("GET", f"wit/workitemtypes/{urllib.parse.quote(type_name)}/states")["value"]]


def available(kind):
    """The names an item's status, priority, or version can take (concepts, and the tracker's other names)."""
    if kind == "statuses":
        found = dict.fromkeys(s for t in NAMES["types"].values() for s in _states(t))
        return [_concept("statuses", s) for s in found]
    if kind == "priorities":
        return [_concept("priorities", p) for p in ("1", "2", "3", "4")]
    return [v["name"] for v in versions()]


def _check_name(kind, name):
    found = available(kind)
    if name not in found:
        mapped = f" (named '{NAMES[kind][name]}' in {CONFIG_PATH})" if name in NAMES.get(kind, {}) else ""
        sys.exit(f"{LABEL[kind]} '{name}'{mapped} not found in {PROJECT}. Available: {', '.join(found) or 'none'}")


# --- Items --------------------------------------------------------------------------------------------------------

def url(item_id):
    return f"{ORG}/{_P}/_workitems/edit/{item_id}"


def _get(item_id):
    return _item(call("GET", f"wit/workitems/{item_id}?$expand=relations"))


def item(item_id):
    return _public(_get(item_id))


def _query(where="", order="[System.Id]"):
    wiql = f"Select [System.Id] From WorkItems Where [System.TeamProject] = @project {where} Order By {order}"
    return [w["id"] for w in call("POST", "wit/wiql", {"query": wiql})["workItems"]]


def _batch(ids):
    found = []
    for n in range(0, len(ids), PAGE):
        found += call("POST", "wit/workitemsbatch", {"ids": ids[n:n + PAGE], "$expand": "Relations"})["value"]
    by_id = {w["id"]: w for w in found}
    return [_item(by_id[i]) for i in ids if i in by_id]


def _all(type_name=None):
    where = f"And [System.WorkItemType] = '{_name('types', type_name)}'" if type_name else ""
    return _batch(_query(where))


def items(type_name=None):
    """Every item of the project, closed ones included, by id; only those of a type when given."""
    return [_public(i) for i in _all(type_name)]


def children(item_id):
    return [_public(i) for i in _batch(_query(f"And [System.Parent] = {int(item_id)}"))]


def comments(item_id):
    """[{"text", "created"}], oldest first."""
    found, token = [], None
    while True:
        page = call("GET", f"wit/workItems/{item_id}/comments?order=asc&$top=200"
                           + (f"&continuationToken={token}" if token else ""), version="7.1-preview.4")
        found += [{"text": c["text"], "created": c["createdDate"],
                   "author": (c.get("createdBy") or {}).get("displayName")}
                  for c in page["comments"] if not c.get("isDeleted")]
        token = page.get("continuationToken")
        if not token:
            return found


def add_comment(item_id, text):
    call("POST", f"wit/workItems/{item_id}/comments?format=markdown", {"text": text}, version="7.1-preview.4")


def _ops(fields):
    return [{"op": "add", "path": f"/fields/{F[k]}", "value": v} for k, v in fields.items()]


def _iteration(version):
    return f"{PROJECT}\\{version}" if version else PROJECT


def _relation(rel, target, comment=""):
    value = {"rel": rel, "url": f"{ORG}/_apis/wit/workItems/{target}"}
    if comment:
        value["attributes"] = {"comment": comment}
    return {"op": "add", "path": "/relations/-", "value": value}


def create(type_name, subject, description, version=None, parent=None):
    """A new item, priority Normal, without dates."""
    if type_name not in NAMES["types"]:
        sys.exit(f"Type '{type_name}' not found. Available: {', '.join(NAMES['types'])}")
    if version:
        _check_name("versions", version)
    ops = _ops({"subject": subject, "description": description, "priority": int(_name("priorities", "Normal")),
                "version": _iteration(version)})
    ops.append({"op": "add", "path": f"/multilineFieldsFormat/{F['description']}", "value": "Markdown"})
    if parent:
        ops.append(_relation(PARENT, parent))
    w = call("POST", f"wit/workitems/${urllib.parse.quote(_name('types', type_name))}", ops, patch=True)
    return item(w["id"])


def update(item_id, **fields):
    """Sets any of subject, description, status, priority, version ("" for none), parent (None for none),
    start, finish (ISO dates); returns the updated item."""
    current = _get(item_id)
    values = {}
    for key in ("subject", "description"):
        if key in fields:
            values[key] = fields[key]
    if fields.get("status"):
        _check_name("statuses", fields["status"])
        values["status"] = _name("statuses", fields["status"])
    if fields.get("priority"):
        values["priority"] = int(_name("priorities", fields["priority"]))
    if "version" in fields:
        if fields["version"]:
            _check_name("versions", fields["version"])
        values["version"] = _iteration(fields["version"])
    for key in ("start", "finish"):
        if fields.get(key):
            values[key] = f"{fields[key]}T00:00:00Z"
    ops = _ops(values)
    if "description" in fields:
        ops.append({"op": "add", "path": f"/multilineFieldsFormat/{F['description']}", "value": "Markdown"})
    if "parent" in fields:
        for n, r in sorted(enumerate(current["_relations"]), reverse=True):
            if r["rel"] == PARENT:
                ops.append({"op": "remove", "path": f"/relations/{n}"})
        if fields["parent"]:
            ops.append(_relation(PARENT, fields["parent"]))
    if ops:
        call("PATCH", f"wit/workitems/{item_id}", ops, patch=True)
    return item(item_id)


# --- Dependencies -------------------------------------------------------------------------------------------------

def relations(ids):
    """{(dependent, prerequisite): reason} among ids, from the Predecessor and Successor links between them."""
    found = {}
    for i in _batch(sorted(ids)):
        for r in i["_relations"]:
            other = _id(r["url"]) if r["rel"].startswith("System.LinkTypes.Dependency") else None
            if other in ids:
                pair = (i["id"], other) if r["rel"] == PREDECESSOR else (other, i["id"])
                found[pair] = found.get(pair) or (r.get("attributes") or {}).get("comment") or ""
    return found


def dependencies(ids, dependents=None):
    """(dependent, prerequisite) pairs among ids, from the Predecessor and Successor links between them; only those
    whose dependent is in dependents, when given."""
    return {(k, a) for k, a in relations(ids) if dependents is None or k in dependents}


def add_dependency(item_id, after, reason=""):
    call("PATCH", f"wit/workitems/{item_id}", [_relation(PREDECESSOR, after, reason)], patch=True)


# --- Boards -------------------------------------------------------------------------------------------------------
# A board belongs to the project's default team and shows one backlog level; each column holds the states its
# stateMappings name per type. Cards show by Stack Rank (ascending), the order the backlog and the board share.

def _team():
    return f"{_P}/{urllib.parse.quote(_project()['defaultTeam']['name'])}"


def _boards():
    team = _team()
    found = []
    for b in call("GET", "work/boards", scope=team)["value"]:
        board = call("GET", f"work/boards/{urllib.parse.quote(b['name'])}", scope=team)
        columns = []
        for c in board["columns"]:
            mapping = c["stateMappings"]
            if not mapping:
                continue
            where = " Or ".join(f"([System.WorkItemType] = '{t}' And [System.State] = '{s}')" for t, s in mapping.items())
            cards = _query(f"And ({where})", f"[{F['rank']}], [System.Id]")
            columns.append({"name": c["name"], "filters": {"Type": [_concept("types", t) for t in mapping],
                                                           "Status": sorted({_concept("statuses", s) for s in mapping.values()})},
                            "cards": cards})
        found.append({"name": b["name"], "columns": columns})
    return found


def boards():
    """[{"name", "columns": [{"name", "filters": {name: [values]}, "cards": [ids in display order]}]}]."""
    return _boards()


def boards_url():
    return f"{ORG}/{_P}/_boards"


def ranked_column(ids):
    """(where, card ids in display order) of the ranking board's column holding the most of ids, or None without
    a ranking board."""
    if not BOARD:
        return None
    board = next((b for b in boards() if b["name"] == BOARD), None)
    if not board:
        sys.exit(f"No board '{BOARD}' in {PROJECT} (azuredevops.board of {CONFIG_PATH}): fix the config, then rerun")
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
    column's other cards keep their order after. The column's cards take Stack Rank values from its lowest one
    upward, so the cards of other columns keep their place around them."""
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
            ranks = [i["_rank"] for i in _batch(sequence) if i["_rank"] is not None]
            base = min(ranks) if ranks else RANK_STEP
            for n, i in enumerate(sequence):
                call("PATCH", f"wit/workitems/{i}", _ops({"rank": base + n * RANK_STEP}), patch=True)
            where = " Or ".join(f"[System.Id] = {i}" for i in sequence)
            shown = _query(f"And ({where})", f"[{F['rank']}], [System.Id]")
            if shown != sequence:
                sys.exit(f"Order not saved in {board['name']} / {c['name']}: expected {sequence}, board shows {shown}")
            print(f"ORDERED {board['name']} / {c['name']}: " + ", ".join(f"#{i}" for i in mine))
            placed.update(mine)
    missing = [i for i in ids if i not in placed]
    if missing:
        print("NOT ON A BOARD " + ", ".join(f"#{i}" for i in missing) + " (no column's states match them)")


# --- Check --------------------------------------------------------------------------------------------------------

def check():
    """Lines naming each mapped name the tracker lacks (empty when the mapping is complete)."""
    missing = []
    types = _types()
    for concept, name in NAMES["types"].items():
        if name not in types:
            missing.append(f"MISSING type {concept} (named '{name}'): not in the project's process")
            continue
        states = _states(name)
        missing += [f"MISSING status {c} (named '{s}') on type {name}: not in the project's process"
                    for c, s in NAMES["statuses"].items() if s not in states]
    missing += [f"MISSING priority {c} (named '{p}'): Azure DevOps priorities are 1 to 4"
                for c, p in NAMES["priorities"].items() if p not in ("1", "2", "3", "4")]
    if BOARD and not any(b["name"] == BOARD for b in _boards()):
        missing.append(f"MISSING board '{BOARD}' in the project's default team")
    return missing
