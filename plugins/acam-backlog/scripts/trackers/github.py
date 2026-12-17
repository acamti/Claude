"""GitHub backend: the tracker primitives over GitHub's REST and GraphQL APIs, on the repository of
.claude/backlog.json (config.py).

Items are the repository's issues that carry a type label. Types, statuses, and priorities are labels
(`<scope>/<name>`, one scope per kind) the scripts keep to one per scope; any other label of the statuses' scope is
a free status. Versions are milestones; an item's parent is its parent issue (sub-issues), and its dependencies are
the issues it is blocked by. Its start and finish dates live in a footer ending its issue's body, behind an HTML
comment the scripts write and strip. Closed closes the issue as completed, Rejected as not planned, any other status
reopens it. The project description is a page of the repository's wiki once the wiki has its first page; without
one, it is the repository's description, written only while that is empty. The board, when set, is a project
(Projects) linked to the repository, whose Status field's options are its columns, each holding statuses; each
status change moves a User story's or Bug's card to its status's column. Items come back in the plugin's concepts
and go out in the tracker's names (shared/config.md).
"""
import atexit
import base64
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

from concepts import BOARD_TYPES, COLUMNS, CONCEPTS, LABEL
from config import CONFIG, CONFIG_DOC, PATH as CONFIG_PATH, run, term

GITHUB = "https://github.com"  # github.url by default
PAGE = 100  # elements per request: GitHub's largest page
HTTP_TIMEOUT = 60  # seconds per request; an unreachable host fails instead of hanging
ERROR_SHOWN = 1000  # characters of an error response shown: enough for GitHub's message, short in chat
NEW = "New"  # the free status of a new item, and of an open issue without a status label
NORMAL = "Normal"  # the priority of a new item, and of an issue without a priority label
STATE_REASON = {"Closed": "completed", "Rejected": "not_planned"}  # the statuses that close the issue, and how
WIKI_PAGE = "Backlog"  # the wiki page holding the project description, unless github.wiki_page names another
REPO_DESCRIPTION_MAX = 350  # characters GitHub accepts in a repository's description
STATUS_FIELD = "Status"  # the board's single-select field whose options are its columns
FOOTER = re.compile(r"\n*<!-- backlog:meta((?: \w+=\S+)*) -->.*\Z", re.S)  # the footer runs to the body's end
COLORS = {"types": "1d76db", "statuses": "fbca04", "priorities": "d93f0b"}  # labels created by init
COLUMN_COLOR = "GRAY"  # the color of a board column created by init


def _section():
    section = CONFIG.get("github") or {}
    missing = [f"github.{key}" for key in ("repo", "token_command") if not section.get(key)]
    errors = []
    if section.get("repo") and not re.fullmatch(r"[^/\s]+/[^/\s]+", str(section["repo"])):
        errors.append(f"github.repo is '{section['repo']}', not <owner>/<name>")
    scopes = []
    for kind, concepts in CONCEPTS.items():
        names = section.get(kind) if isinstance(section.get(kind), dict) else {}
        missing += [f"github.{kind}.{c}" for c in concepts if not names.get(c)]
        mapped = [str(names[c]) for c in concepts if names.get(c)]
        errors += [f"github.{kind} maps {', '.join(c for c in concepts if names.get(c) == n)} all to '{n}'"
                   for n in sorted(set(mapped)) if mapped.count(n) > 1]
        found = {n.rpartition("/")[0] for n in mapped}
        if "" in found or len(found) > 1:
            errors.append(f"github.{kind}: each label is '<scope>/<name>', one scope for all ({', '.join(mapped)})")
        scopes += found
    if len(scopes) == 3 and len(set(scopes)) < 3:
        errors.append("github.types, statuses, and priorities each need their own label scope")
    missing += [f"github.{key} (a name)" for key in ("url", "board", "wiki_page")
                if key in section and not (isinstance(section[key], str) and section[key])]
    columns = section.get("columns")
    if "columns" in section and not (isinstance(columns, dict) and columns and all(
            isinstance(s, list) and all(isinstance(x, str) for x in s) for s in columns.values())):
        errors.append('github.columns is {"<column>": ["<status>", ...], ...}')
    errors = ([f"{', '.join(missing)} missing"] if missing else []) + errors
    if errors:
        sys.exit(f"{CONFIG_PATH}: {'; '.join(errors)} ({CONFIG_DOC})")
    return section


def _token(command):
    r = run(command)
    if r.returncode or not r.stdout.strip():
        sys.exit(f"github.token_command of {CONFIG_PATH} printed no token (exit {r.returncode})"
                 f"{': ' + r.stderr.strip()[:ERROR_SHOWN] if r.stderr.strip() else ''}. Run it in a terminal to see what it prints, then fix it")
    return r.stdout.strip()


_SECTION = _section()
WEB = (_SECTION.get("url") or GITHUB).rstrip("/")
# github.com serves its APIs on api.github.com; GitHub Enterprise Server under /api of its own host
API, GRAPHQL = (("https://api.github.com", "https://api.github.com/graphql") if WEB == GITHUB
                else (f"{WEB}/api/v3", f"{WEB}/api/graphql"))
REPO = _SECTION["repo"]
OWNER, NAME = REPO.split("/")
R = f"/repos/{urllib.parse.quote(OWNER)}/{urllib.parse.quote(NAME)}"
BOARD = _SECTION.get("board")  # the project the backlog is ranked on, or None
WIKI = _SECTION.get("wiki_page") or WIKI_PAGE
COLUMN_STATUSES = list((_SECTION.get("columns") or dict(COLUMNS)).items())  # [(column, statuses)], in board order
TOKEN = _token(_SECTION["token_command"])
NAMES = {kind: {c: str(_SECTION[kind][c]) for c in concepts} for kind, concepts in CONCEPTS.items()}  # concept -> label
_CONCEPT = {kind: {n: c for c, n in names.items()} for kind, names in NAMES.items()}  # label -> concept
SCOPE = {kind: next(iter(names.values())).rpartition("/")[0] for kind, names in NAMES.items()}
_labels_found = None  # the repository's labels by name, read once per command
_wiki_found = False  # the wiki's clone folder, or None when the repository has no wiki page yet; read once per command


# --- HTTP and names ---------------------------------------------------------------------------------------------

def _request(method, url, body=None):
    """The answer's text; an HTTPError is raised to the caller."""
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": f"Bearer {TOKEN}", "Content-Type": "application/json",
        "Accept": "application/vnd.github+json", "X-GitHub-Api-Version": "2022-11-28"})
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT) as r:
            return r.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError:
        raise
    except (OSError, ValueError) as e:  # URLError (DNS, refused, TLS), timeout, a URL without http(s)://
        sys.exit(f"{method} {url} failed ({getattr(e, 'reason', e)}): check github.url in {CONFIG_PATH}, the network "
                 f"or VPN, and that {WEB} opens in a browser")


def _json(method, where, text):
    if not text.strip():
        return None
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        sys.exit(f"{method} {where} answered with a web page instead of JSON (check github.url in {CONFIG_PATH}): "
                 f"{text[:ERROR_SHOWN]}")


def _http_error(method, where, e):
    hint = {401: f" (token rejected: check github.token_command in {CONFIG_PATH})",
            403: f" (the account of github.token_command needs write access to {REPO}, and a token with the repo "
                 f"and project scopes)",
            404: f" (check github.repo in {CONFIG_PATH}, and that the token's account sees the repository)"}
    sys.exit(f"{method} {where} -> {e.code}{hint.get(e.code, '')}: "
             f"{e.read().decode('utf-8', errors='replace')[:ERROR_SHOWN]}")


def call(method, path, body=None, query=None, missing_ok=False):
    """path is a REST path under the API's root; returns the JSON answer, or None when empty (or a 404 with
    missing_ok)."""
    url = f"{API}{path}" + (f"?{urllib.parse.urlencode(query)}" if query else "")
    try:
        text = _request(method, url, body)
    except urllib.error.HTTPError as e:
        if e.code == 404 and missing_ok:
            return None
        _http_error(method, path, e)
    return _json(method, path, text)


def graphql(query, **variables):
    """The data of a GraphQL query or mutation."""
    try:
        text = _request("POST", GRAPHQL, {"query": query, "variables": variables})
    except urllib.error.HTTPError as e:
        _http_error("POST", GRAPHQL, e)
    answer = _json("POST", GRAPHQL, text) or {}
    if answer.get("errors"):
        scopes = " (a classic token needs the project scope for boards)" if "scope" in text.lower() else ""
        sys.exit(f"GraphQL{scopes}: " + "; ".join(e.get("message", str(e)) for e in answer["errors"])[:ERROR_SHOWN])
    return answer.get("data") or {}


def _paged(path, query=None):
    found, page = [], 1
    while True:
        batch = call("GET", path, query={**(query or {}), "page": page, "per_page": PAGE}) or []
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


def _label(kind, name):
    """The label of a concept or free name, checked to exist in the repository."""
    label = _label_name(kind, name)
    if label not in _labels():
        mapped = f" (label '{label}' in {CONFIG_PATH})" if name in NAMES[kind] else f" (label '{label}')"
        sys.exit(f"{LABEL[kind]} '{name}'{mapped} not found in {REPO}. Available: {', '.join(available(kind)) or 'none'}. "
                 f"`tracker.py init` creates the plugin's labels")
    return label


def _in_scope(kind, label):
    return label.startswith(SCOPE[kind] + "/")


def available(kind):
    """The names an item's status, priority, or version can take (concepts, and the repository's other names)."""
    if kind == "versions":
        return [m["title"] for m in _milestones()]
    return [_concept(kind, n) for n in _labels() if _in_scope(kind, n)]


# --- Project and versions ---------------------------------------------------------------------------------------
# The wiki has no API: its page is read and written in a shallow clone of the wiki's git repository, which exists
# once the wiki's first page is created in the browser.

def _repo():
    return call("GET", R)


def _git(*args, cwd=None):
    auth = base64.b64encode(f"x-access-token:{TOKEN}".encode()).decode()
    try:
        return subprocess.run(["git", "-c", f"http.extraHeader=Authorization: Basic {auth}", *args], cwd=cwd,
                              capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError as e:
        sys.exit(f"git cannot run ({e}): the project description lives in the wiki of {REPO}, read and written with "
                 f"git; install git (https://git-scm.com/downloads)")


def _remove(folder):
    def writable(func, path, _):  # git's object files are read-only on Windows
        os.chmod(path, stat.S_IWRITE)
        func(path)
    shutil.rmtree(folder, **({"onexc": writable} if sys.version_info >= (3, 12) else {"onerror": writable}))


def _wiki():
    """The folder of the wiki's clone, or None when the repository has no wiki or no wiki page yet."""
    global _wiki_found
    if _wiki_found is False:
        _wiki_found = None
        if _repo().get("has_wiki"):
            folder = tempfile.mkdtemp(prefix="acam-backlog-wiki-")
            atexit.register(_remove, folder)
            if _git("clone", "--quiet", "--depth", "1", f"{WEB}/{REPO}.wiki.git", folder).returncode == 0:
                _wiki_found = Path(folder)
    return _wiki_found


def _page():
    return _wiki() / f"{WIKI.replace(' ', '-')}.md"


def project():
    repo, wiki = _repo(), _wiki()
    if wiki:
        text = _page().read_text(encoding="utf-8", errors="replace") if _page().is_file() else ""
        updated = _git("rev-parse", "HEAD", cwd=wiki).stdout.strip()
    else:
        text = repo.get("description") or ""
        updated = "description:" + hashlib.sha1(text.encode("utf-8")).hexdigest()
    return {"name": repo["name"], "identifier": REPO, "url": f"{repo['html_url']}/issues",
            "description": text.replace("\r\n", "\n").strip(), "updated": updated}


def _summary(text):
    """The description's first paragraph as one line of plain text, cut at a word to fit a repository's description."""
    paragraph = next((p for p in re.split(r"\n\s*\n", text.strip()) if p.strip() and not p.lstrip().startswith("#")),
                     text.strip())
    line = " ".join(re.sub(r"[*_`>#]", "", paragraph).split())
    if len(line) <= REPO_DESCRIPTION_MAX:
        return line
    return line[:REPO_DESCRIPTION_MAX - 1].rsplit(" ", 1)[0] + "…"


def set_description(text):
    """Writes the wiki page, or the repository's description while it is empty; returns the project's new updated
    stamp."""
    wiki = _wiki()
    if wiki:
        _page().write_text(text.replace("\r\n", "\n"), encoding="utf-8")
        for args in (("add", "--all"), ("commit", "--quiet", "-m", "Project description"), ("push", "--quiet")):
            r = _git(*args, cwd=wiki)
            if r.returncode and not (args[0] == "commit" and "nothing to commit" in r.stdout):
                sys.exit(f"git {args[0]} in the wiki of {REPO} failed: {(r.stderr or r.stdout).strip()[:ERROR_SHOWN]}")
    elif (_repo().get("description") or "").strip():
        print(f"DESCRIPTION KEPT {REPO} has no wiki page and its description is already set")
    else:
        call("PATCH", R, {"description": _summary(text)})
        print(f"DESCRIPTION in the repository's description ({REPO} has no wiki page): its first paragraph, "
              f"{REPO_DESCRIPTION_MAX} characters at most")
    return project()["updated"]


def _milestones():
    return _paged(f"{R}/milestones", {"state": "all"})


def _milestone_number(name):
    found = {m["title"]: m["number"] for m in _milestones()}
    if name not in found:
        sys.exit(f"Version '{name}' not found in {REPO}. Available: {', '.join(found) or 'none'}")
    return found[name]


def versions():
    return [{"name": m["title"], "status": m["state"], "due": (m.get("due_on") or "")[:10] or None,
             "description": m.get("description") or ""} for m in _milestones()]


def create_version(name, due=None, description=""):
    body = {"title": name, "description": description}
    if due:
        body["due_on"] = due + "T12:00:00Z"  # noon UTC: the date stays the same in every time zone
    call("POST", f"{R}/milestones", body)


# --- Items --------------------------------------------------------------------------------------------------------

def _split(body):
    """(description, {"start", "finish"}) of an issue's body."""
    body = (body or "").replace("\r\n", "\n")
    m = FOOTER.search(body)
    if not m:
        return body.strip(), {}
    return body[:m.start()].strip(), dict(p.split("=", 1) for p in m.group(1).split())


def _body(description, meta):
    """An issue's body: the description, then the footer when the item has dates."""
    meta = {k: v for k, v in meta.items() if v}
    if not meta:
        return description
    return f"{description}\n\n<!-- backlog:meta{''.join(f' {k}={v}' for k, v in meta.items())} -->"


def _parent(issue):
    """The number of the issue's parent issue in the repository, or None."""
    found = re.fullmatch(re.escape(f"{API}{R}/issues/") + r"(\d+)", issue.get("parent_issue_url") or "")
    return int(found.group(1)) if found else None


def _item(issue):
    labels = [label["name"] for label in issue.get("labels") or []]
    found = {kind: next((n for n in labels if _in_scope(kind, n)), None) for kind in CONCEPTS}
    description, meta = _split(issue.get("body"))
    closed = issue["state"] == "closed"
    return {"id": issue["number"], "type": _concept("types", found["types"]) if found["types"] else None,
            "subject": issue["title"],
            "status": _concept("statuses", found["statuses"]) if found["statuses"] else "Closed" if closed else NEW,
            "priority": _concept("priorities", found["priorities"]) if found["priorities"] else NORMAL,
            "parent": _parent(issue),
            "versions": [issue["milestone"]["title"]] if issue.get("milestone") else [],
            "description": description, "updated": issue["updated_at"],
            "start": meta.get("start"), "finish": meta.get("finish")}


def _issue(item_id):
    issue = call("GET", f"{R}/issues/{item_id}", missing_ok=True)
    if not issue or issue.get("pull_request"):
        sys.exit(f"#{item_id} is not an issue of {REPO}")
    if not any(_in_scope("types", label["name"]) for label in issue.get("labels") or []):
        sys.exit(f"#{item_id} has no {SCOPE['types']}/ label: it is not a backlog item")
    return issue


def _issues(query=None):
    return [i for i in _paged(f"{R}/issues", {"state": "all", **(query or {})}) if not i.get("pull_request")]


def url(item_id):
    return f"{WEB}/{REPO}/issues/{item_id}"


def item(item_id):
    return _item(_issue(item_id))


def items(type_name=None):
    """Every item of the project, closed ones included, by id; only those of a type when given."""
    if type_name and type_name not in NAMES["types"]:
        sys.exit(f"Type '{type_name}' not found. Available: {', '.join(NAMES['types'])}")
    # Several labels in the filter match the issues carrying all of them, so "any type" is filtered here.
    found = [_item(i) for i in _issues({"labels": NAMES["types"][type_name]} if type_name else None)]
    return sorted((i for i in found if i["type"] in NAMES["types"]), key=lambda i: i["id"])


def children(item_id):
    found = [_item(i) for i in _paged(f"{R}/issues/{item_id}/sub_issues")]
    return sorted((i for i in found if i["type"] in NAMES["types"]), key=lambda i: i["id"])


def comments(item_id):
    """[{"text", "created", "author"}], oldest first."""
    return [{"text": c["body"], "created": c["created_at"], "author": (c.get("user") or {}).get("login")}
            for c in _paged(f"{R}/issues/{item_id}/comments") if c.get("body")]


def add_comment(item_id, text):
    call("POST", f"{R}/issues/{item_id}/comments", {"body": text})


def _set_parent(issue, parent, before=None):
    """Makes issue a sub-issue of parent (a number), or of none."""
    if before and before != parent:
        call("DELETE", f"{R}/issues/{before}/sub_issue", {"sub_issue_id": issue["id"]})
    if parent and parent != before:
        call("POST", f"{R}/issues/{parent}/sub_issues", {"sub_issue_id": issue["id"], "replace_parent": True})


def create(type_name, subject, description, version=None, parent=None):
    """A new open item, status New, priority Normal, without dates."""
    if type_name not in NAMES["types"]:
        sys.exit(f"Type '{type_name}' not found. Available: {', '.join(NAMES['types'])}")
    if parent:
        _issue(parent)
    body = {"title": subject, "body": description,
            "labels": [_label("types", type_name), _label("statuses", NEW), _label("priorities", NORMAL)]}
    if version:
        body["milestone"] = _milestone_number(version)
    issue = call("POST", f"{R}/issues", body)
    _set_parent(issue, parent)
    _place(issue, type_name, NEW)
    return item(issue["number"])


def update(item_id, **fields):
    """Sets any of subject, description, status, priority, version ("" for none), parent (None for none),
    start, finish (ISO dates); returns the updated item."""
    issue = _issue(item_id)
    before = _item(issue)
    edit, swap = {}, {}
    if fields.get("status"):
        swap["statuses"] = _label("statuses", fields["status"])
        reason = STATE_REASON.get(fields["status"])
        edit.update({"state": "closed", "state_reason": reason} if reason else {"state": "open"})
    if fields.get("priority"):
        swap["priorities"] = _label("priorities", fields["priority"])
    if "subject" in fields:
        edit["title"] = fields["subject"]
    description, meta = _split(issue.get("body"))
    if "description" in fields:
        description = fields["description"]
    for date in ("start", "finish"):
        if fields.get(date):
            meta[date] = fields[date]
    if "description" in fields or fields.get("start") or fields.get("finish"):
        edit["body"] = _body(description, meta)
    if "version" in fields:
        edit["milestone"] = _milestone_number(fields["version"]) if fields["version"] else None
    if "parent" in fields:
        if fields["parent"]:
            _issue(fields["parent"])
        _set_parent(issue, fields["parent"] or None, before["parent"])
    if edit:
        call("PATCH", f"{R}/issues/{item_id}", edit)
    if swap:
        kept = [label["name"] for label in issue.get("labels") or []
                if not any(_in_scope(kind, label["name"]) for kind in swap)]
        call("PUT", f"{R}/issues/{item_id}/labels", {"labels": kept + list(swap.values())})
    if fields.get("status") and fields["status"] != before["status"]:
        _place(issue, before["type"], fields["status"])
    return item(item_id)


# --- Dependencies -------------------------------------------------------------------------------------------------

def _blockers(item_id):
    """The numbers of the issues of the repository that item_id is blocked by."""
    return {i["number"] for i in _paged(f"{R}/issues/{item_id}/dependencies/blocked_by")
            if i.get("repository_url") == f"{API}{R}"}


def dependencies(ids, dependents=None):
    """(dependent, prerequisite) pairs among ids; only those whose dependent is in dependents, when given."""
    blocked = {i["number"] for i in _issues() if (i.get("issue_dependencies_summary") or {}).get("blocked_by", 1)}
    wanted = ids if dependents is None else set(ids) & set(dependents)
    return {(k, a) for k in wanted if k in blocked for a in _blockers(k) if a in ids}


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
    call("POST", f"{R}/issues/{item_id}/dependencies/blocked_by", {"issue_id": _issue(after)["id"]})
    if reason:
        add_comment(item_id, reason_comment(after, reason))


# --- Board --------------------------------------------------------------------------------------------------------
# The board is a project (Projects) linked to the repository; its Status field's options are the columns, and
# github.columns (concepts.COLUMNS by default) names the statuses each one holds. A card's column is its Status
# value, which create and update set. Cards keep one order across the project, which order writes.

_PROJECT_FIELDS = f"""id title url closed
  field(name: "{STATUS_FIELD}") {{ ... on ProjectV2SingleSelectField {{ id options {{ id name color description }} }} }}"""


def _project(missing_ok=False):
    data = graphql(f"""query($owner: String!, $name: String!) {{ repository(owner: $owner, name: $name) {{
        projectsV2(first: 100) {{ nodes {{ {_PROJECT_FIELDS} }} }} }} }}""", owner=OWNER, name=NAME)
    found = next((p for p in data["repository"]["projectsV2"]["nodes"] if p["title"] == BOARD and not p["closed"]),
                 None)
    if not found and not missing_ok:
        sys.exit(f"No open project '{BOARD}' linked to {REPO} (github.board of {CONFIG_PATH}): run `tracker.py init` "
                 "to create it, or fix the config, then rerun")
    if found and not found.get("field") and not missing_ok:
        sys.exit(f"Project '{BOARD}' has no single-select field '{STATUS_FIELD}': its columns")
    return found


def _cards(project_id):
    """[(number, item id, option id or None)] of the repository's issues on the board, in the board's order."""
    cards, after = [], None
    while True:
        data = graphql(f"""query($id: ID!, $after: String) {{ node(id: $id) {{ ... on ProjectV2 {{
            items(first: 100, after: $after) {{ pageInfo {{ hasNextPage endCursor }} nodes {{ id
              content {{ ... on Issue {{ number repository {{ nameWithOwner }} }} }}
              fieldValueByName(name: "{STATUS_FIELD}") {{ ... on ProjectV2ItemFieldSingleSelectValue {{ optionId }} }}
            }} }} }} }} }}""", id=project_id, after=after)
        page = data["node"]["items"]
        cards += [(n["content"]["number"], n["id"], (n.get("fieldValueByName") or {}).get("optionId"))
                  for n in page["nodes"]
                  if (n.get("content") or {}).get("repository", {}).get("nameWithOwner", "").lower() == REPO.lower()]
        if not page["pageInfo"]["hasNextPage"]:
            return cards
        after = page["pageInfo"]["endCursor"]


def _board():
    """{"id", "url", "field", "columns": [{"id", "name", "statuses", "cards": [(number, item id) in display order]}]}."""
    p = _project()
    statuses = dict(COLUMN_STATUSES)
    cards = _cards(p["id"])
    columns = [{"id": o["id"], "name": o["name"], "statuses": statuses.get(o["name"], []),
                "cards": [(n, k) for n, k, option in cards if option == o["id"]]} for o in p["field"]["options"]]
    return {"id": p["id"], "url": p["url"], "field": p["field"]["id"], "columns": columns}


def _place(issue, type_name, status):
    """Puts a User story's or Bug's card in the board column holding its status; off the board when no column
    holds it."""
    if not BOARD or type_name not in BOARD_TYPES:
        return
    p = _project()
    statuses = dict(COLUMN_STATUSES)
    target = next((o for o in p["field"]["options"] if status in statuses.get(o["name"], [])), None)
    if target:
        card = graphql("""mutation($project: ID!, $content: ID!) {
            addProjectV2ItemById(input: {projectId: $project, contentId: $content}) { item { id } } }""",
                       project=p["id"], content=issue["node_id"])["addProjectV2ItemById"]["item"]["id"]
        graphql("""mutation($project: ID!, $item: ID!, $field: ID!, $option: String!) {
            updateProjectV2ItemFieldValue(input: {projectId: $project, itemId: $item, fieldId: $field,
              value: {singleSelectOptionId: $option}}) { projectV2Item { id } } }""",
                project=p["id"], item=card, field=p["field"]["id"], option=target["id"])
        return
    for number, card, _ in _cards(p["id"]):
        if number == issue["number"]:
            graphql("""mutation($project: ID!, $item: ID!) {
                deleteProjectV2Item(input: {projectId: $project, itemId: $item}) { deletedItemId } }""",
                    project=p["id"], item=card)


def boards():
    """[{"name", "columns": [{"name", "filters": {name: [values]}, "cards": [ids in display order]}]}]."""
    if not BOARD:
        return []
    return [{"name": BOARD, "columns": [{"name": c["name"], "filters": {"Type": BOARD_TYPES, "Status": c["statuses"]},
                                         "cards": [n for n, _ in c["cards"]]} for c in _board()["columns"]]}]


def boards_url():
    return _project()["url"] if BOARD else f"{WEB}/{REPO}/projects"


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


def _move(project_id, card, after=None):
    graphql("""mutation($project: ID!, $item: ID!, $after: ID) {
        updateProjectV2ItemPosition(input: {projectId: $project, itemId: $item, afterId: $after}) { clientMutationId } }""",
            project=project_id, item=card, after=after)


def order(ids, board_name=None):
    """Puts ids first, in this order, in every column holding them; the column's other cards keep their order after."""
    if not BOARD or board_name not in (None, BOARD):
        sys.exit(f"No board{' ' + board_name if board_name else ''} in {REPO} (github.board of {CONFIG_PATH})")
    board, placed = _board(), set()
    for c in board["columns"]:
        card = dict(c["cards"])
        mine = [i for i in ids if i in card]
        if not mine:
            continue
        sequence = mine + [n for n, _ in c["cards"] if n not in mine]
        previous = None
        for k in mine:  # the first card goes to the top of the board, each next one after the one before
            _move(board["id"], card[k], previous)
            previous = card[k]
        shown = [n for n, _, option in _cards(board["id"]) if option == c["id"]]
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
    """Creates the labels, and the board with its columns and board view, that the repository lacks, and puts the
    User stories and Bugs off the board in their columns; the repository itself and name stay as they are, so a
    rerun is safe."""
    global _labels_found
    labels = _labels()
    for kind, label in _wanted_labels():
        if label not in labels:
            call("POST", f"{R}/labels", {"name": label, "color": COLORS[kind]})
            print(f"LABEL {label}")
    _labels_found = None
    if not BOARD:
        print(f"LABELS ready in {REPO}; no board (github.board)")
        return
    p, created = _project(missing_ok=True), False
    if not p:
        repo = graphql("""query($owner: String!, $name: String!) { repository(owner: $owner, name: $name) {
            id owner { id } } }""", owner=OWNER, name=NAME)["repository"]
        graphql("""mutation($owner: ID!, $repo: ID!, $title: String!) {
            createProjectV2(input: {ownerId: $owner, repositoryId: $repo, title: $title}) { projectV2 { id } } }""",
                owner=repo["owner"]["id"], repo=repo["id"], title=BOARD)
        p, created = _project(), True
        print(f"BOARD {BOARD}")
    if not p.get("field"):
        sys.exit(f"Project '{BOARD}' has no single-select field '{STATUS_FIELD}': add it in the browser, then rerun")
    options = {o["name"]: o for o in p["field"]["options"]}
    wanted = [t for t, _ in COLUMN_STATUSES]
    if wanted != [o["name"] for o in p["field"]["options"]][:len(wanted)]:
        # A new board drops GitHub's default options; an existing one keeps its other columns after the plugin's.
        kept = [] if created else [o for n, o in options.items() if n not in wanted]
        graphql("""mutation($field: ID!, $options: [ProjectV2SingleSelectFieldOptionInput!]) {
            updateProjectV2Field(input: {fieldId: $field, singleSelectOptions: $options}) { clientMutationId } }""",
                field=p["field"]["id"], options=[
                    {**({"id": options[t]["id"]} if t in options else {}), "name": t, "description": "",
                     "color": options[t]["color"] if t in options else COLUMN_COLOR} for t in wanted]
                + [{"id": o["id"], "name": o["name"], "color": o["color"], "description": o.get("description") or ""}
                   for o in kept])
        print(f"COLUMNS {BOARD}: " + ", ".join(wanted))
        p = _project()
    views = graphql("""query($id: ID!) { node(id: $id) { ... on ProjectV2 { views(first: 50) {
        nodes { id layout } } } } }""", id=p["id"])["node"]["views"]["nodes"]
    if not any(v["layout"] == "BOARD_LAYOUT" for v in views):
        graphql("""mutation($project: ID!, $name: String!) {
            createProjectV2View(input: {projectId: $project, name: $name, layout: BOARD_LAYOUT}) { clientMutationId } }""",
                project=p["id"], name=BOARD)
        print(f"VIEW {BOARD} (board layout)")
    placed = {n for n, _, option in _cards(p["id"]) if option}
    for t in BOARD_TYPES:
        for i in items(t):
            if i["id"] not in placed:
                _place(call("GET", f"{R}/issues/{i['id']}"), t, i["status"])
                print(f"CARD #{i['id']} {i['status']}")
    print(f"BOARD ready {p['url']}")


def check():
    """Lines naming each thing the repository lacks for the mapping (empty when it is complete)."""
    repo = _repo()
    missing = []
    if not repo.get("has_issues"):
        missing.append(f"MISSING issues: enable them in the settings of {REPO}")
    labels = _labels()
    missing += [f"MISSING label '{label}' ({LABEL[kind].lower()}): `tracker.py init` creates it"
                for kind, label in _wanted_labels() if label not in labels]
    if BOARD:
        p = _project(missing_ok=True)
        if not p:
            missing.append(f"MISSING board '{BOARD}' (a project linked to {REPO}): `tracker.py init` creates it")
        elif not p.get("field"):
            missing.append(f"MISSING field '{STATUS_FIELD}' of board '{BOARD}': add it as a single-select field")
        else:
            options = {o["name"] for o in p["field"]["options"]}
            missing += [f"MISSING column '{t}' of board '{BOARD}': `tracker.py init` creates it"
                        for t, _ in COLUMN_STATUSES if t not in options]
    if not _wiki():
        print(f"NOTE no wiki page in {REPO}: the project description is the repository's description, written only "
              f"while empty; create the wiki's first page in the browser ({WEB}/{REPO}/wiki) to hold it there")
    return missing
