"""Files backend: the tracker primitives over markdown files in the project's own git repository (format:
shared/files-tracker.md).

The backlog lives on the orphan branch `backlog`, checked out as a worktree in `.backlog/` at the root of the
repository's main working tree, whichever branch or worktree a command runs from. Every command first pulls the
branch; every command that writes commits once at its end, then pushes. Names are the concepts themselves; a
free status is any other status a board column lists.
"""
import atexit
import datetime
import hashlib
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

from concepts import BOARD_TYPES, COLUMNS, CONCEPTS, LABEL
from config import CONFIG, CONFIG_DOC, PATH as CONFIG_PATH, PROJECT_DIR, term

SECTION = CONFIG.get("files") or {}
BRANCH = SECTION.get("branch") or "backlog"
FOLDERS = {"Epic": "epics", "User story": "stories", "Bug": "bugs", "Task": "tasks"}
BOARD = "Board"  # the one board; its columns are board.md's
LOCK_WAIT = 60  # seconds to wait for another command's lock: a write command runs for a few seconds
LOCK_STALE = 600  # seconds after which a lock is a crashed command's leftover
LOCK_POLL = 0.5  # seconds between tries for the lock: short against a command's few seconds, light on the disk
PUSH_TRIES = 3  # pushes racing another clone's: each retry first rebases on what that clone pushed
GIT_MIN = (2, 31)  # `git rev-parse --path-format=absolute`, used by every command, appeared in git 2.31
GIT_MIN_INIT = (2, 42)  # `git worktree add --orphan` (init) appeared in git 2.42
NET_TIMEOUT = 300  # seconds for a fetch, pull, or push: room for a credential manager's sign-in window; a stalled connection fails
# git reaching origin fails on a terminal password prompt, which no one sees; a credential manager's window still opens
NET_ENV = {**os.environ, "GIT_TERMINAL_PROMPT": "0"}
ERROR_SHOWN = 800  # characters of git's error shown: enough to name the cause, short in chat
COMMIT_SUBJECT = 200  # characters of the commit message: a long `update` lists many items; git log stays readable
MARK = "<!-- backlog:{} -->"
MARK_RE = re.compile(r"^<!-- backlog:(\w+)(?: (\S+))? -->$", re.M)
FIELDS = ["id", "type", "status", "priority", "version", "parent", "start", "finish", "updated"]


# --- Git and the worktree -----------------------------------------------------------------------------------------

def _sign_in_hint(cwd):
    return f"To sign in to origin, run `git -C \"{cwd}\" fetch` once in a terminal (or fix the network), then rerun"


def _git(*args, cwd=None, check=True, net=False):
    """net: the command reaches origin, so it runs without prompts and under NET_TIMEOUT."""
    try:
        r = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, encoding="utf-8", errors="replace",
                           env=NET_ENV if net else None, timeout=NET_TIMEOUT if net else None)
    except subprocess.TimeoutExpired:
        r = subprocess.CompletedProcess(["git", *args], 1, "", f"no answer from origin after {NET_TIMEOUT}s")
    if check and r.returncode:
        hint = f". {_sign_in_hint(cwd)}" if net else ""
        sys.exit(f"git {' '.join(args)} (in {cwd}) failed: {(r.stderr or r.stdout).strip()[:ERROR_SHOWN]}{hint}")
    return r


def _require_git(minimum=GIT_MIN):
    """git on PATH, at least `minimum`."""
    install = "install it from https://git-scm.com/downloads, with `brew install git`, or the system's package manager"
    if not shutil.which("git"):
        sys.exit(f"The files tracker keeps the backlog in the project's git repository and needs git {minimum[0]}."
                 f"{minimum[1]} or later on PATH: {install}, then rerun")
    found = re.search(r"(\d+)\.(\d+)", _git("--version").stdout)
    if found and tuple(map(int, found.groups())) < minimum:
        sys.exit(f"The files tracker needs git {minimum[0]}.{minimum[1]} or later; this is git {'.'.join(found.groups())}: "
                 f"{install}, then rerun")


def _main_tree():
    """The root of the repository's main working tree, from any of its worktrees."""
    start = PROJECT_DIR
    r = _git("rev-parse", "--path-format=absolute", "--git-common-dir", cwd=start, check=False)
    if r.returncode:  # git is recent enough (_require_git), so this is a folder outside any repository
        sys.exit(f"{start} is not in a git repository ({r.stderr.strip()[:ERROR_SHOWN]}): the files tracker keeps "
                 f"the backlog on a branch of the project's repository ({CONFIG_DOC}). Run `git init` there first")
    return Path(r.stdout.strip()).parent


_require_git()
ROOT = _main_tree()
HOME = ROOT / ".backlog"
PROJECT = ROOT.name
_written = []  # what this command changed, for its commit message
_locked = False
_started = False
_identity_checked = False


def _has_remote():
    return bool(_git("remote", cwd=ROOT).stdout.strip())


def _remote_branch():
    if not _has_remote():
        return False
    if "origin" not in _git("remote", cwd=ROOT).stdout.split():
        return False
    return bool(_git("ls-remote", "--heads", "origin", BRANCH, cwd=ROOT, net=True).stdout.strip())


def _exclude():
    """Hides .backlog/ from the code branches through the clone's own exclude file, so no code commit holds it."""
    exclude = Path(_git("rev-parse", "--path-format=absolute", "--git-path", "info/exclude", cwd=ROOT).stdout.strip())
    lines = exclude.read_text(encoding="utf-8").splitlines() if exclude.exists() else []
    if "/.backlog/" not in lines:
        exclude.parent.mkdir(parents=True, exist_ok=True)
        exclude.write_text("\n".join(lines + ["/.backlog/"]) + "\n", encoding="utf-8")


def _attach():
    """Checks out an existing backlog branch (local or on origin) in .backlog/; False when there is none."""
    if (HOME / ".git").exists():
        return True
    local = _git("rev-parse", "--verify", "--quiet", f"refs/heads/{BRANCH}", cwd=ROOT, check=False).returncode == 0
    if not local and _remote_branch():
        _git("fetch", "origin", f"{BRANCH}:{BRANCH}", cwd=ROOT, net=True)
        local = True
    if not local:
        return False
    _git("worktree", "add", str(HOME), BRANCH, cwd=ROOT)
    if _has_remote() and _remote_branch():
        _git("branch", f"--set-upstream-to=origin/{BRANCH}", BRANCH, cwd=ROOT)
    _exclude()
    return True


def _ready():
    if not _attach():
        sys.exit(f"No backlog in {ROOT}: no branch '{BRANCH}' here or on origin. Run `tracker.py init` "
                 f"(acam-backlog:backlog-setup)")


def _lock():
    global _locked
    if _locked:
        return
    path = HOME / ".lock"
    deadline = time.time() + LOCK_WAIT
    while True:
        try:
            os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            break
        except FileExistsError:
            try:
                age = time.time() - path.stat().st_mtime
            except FileNotFoundError:
                continue  # released between the two calls: try again at once
            if age > LOCK_STALE:
                path.unlink(missing_ok=True)
            elif time.time() > deadline:
                sys.exit(f"{path} held for over {LOCK_WAIT}s by another backlog command; rerun once it ends "
                         f"(delete the file if no command runs)")
            else:
                time.sleep(LOCK_POLL)
    _locked = True
    atexit.register(_finish_at_exit)


def _finish_at_exit():
    """_finish at the end of the command; a failure there ends it with exit 1 and its message, which atexit alone
    would print as a traceback under exit 0."""
    try:
        _finish()
    except BaseException as e:  # SystemExit from _git, or any error while committing
        sys.stdout.flush()
        print(e.code if isinstance(e, SystemExit) else f"{type(e).__name__}: {e}", file=sys.stderr)
        sys.stderr.flush()
        os._exit(1)


def _pull():
    if _git("rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}", cwd=HOME, check=False).returncode:
        return  # no upstream: a repository without a remote
    r = _git("pull", "--rebase", "--autostash", "--quiet", cwd=HOME, check=False, net=True)
    if r.returncode:
        if not _rebasing():  # origin unreachable or the sign-in refused
            print(f"PULL FAILED, working on the local backlog ({(r.stderr or r.stdout).strip().rstrip(".")[:ERROR_SHOWN]}). "
                  f"Tell the user: {_sign_in_hint(HOME)}")
            return
        stuck = _resolve()
        if stuck:
            _git("rebase", "--abort", cwd=HOME, check=False)
            print(f"PULL FAILED, working on the local backlog ({', '.join(stuck)}). Tell the user: merge "
                  f"origin/{BRANCH} in {HOME}")
        else:
            _written.append("merged origin")  # regenerates board and index, commits and pushes at the end


def _push():
    """Pushes the backlog; when another clone pushed first, rebases on it and pushes again."""
    if _git("rev-parse", "--abbrev-ref", "@{u}", cwd=HOME, check=False).returncode:
        return  # no upstream: a repository without a remote
    for _ in range(PUSH_TRIES):
        r = _git("push", "--quiet", cwd=HOME, check=False, net=True)
        if not r.returncode:
            return
        pulled = _git("pull", "--rebase", "--quiet", cwd=HOME, check=False, net=True)
        if pulled.returncode and not _rebasing():  # origin unreachable or the sign-in refused
            print(f"PUSH FAILED (committed locally, the next command pushes it): "
                  f"{(pulled.stderr or r.stderr or r.stdout).strip().rstrip(".")[:ERROR_SHOWN]}. Tell the user: "
                  f"{_sign_in_hint(HOME)}")
            return
        if pulled.returncode:
            stuck = _resolve()
            if stuck:
                _git("rebase", "--abort", cwd=HOME, check=False)
                print(f"BACKLOG DIVERGED: origin/{BRANCH} changed {', '.join(stuck)} too; this change is committed "
                      f"in {HOME} only. Tell the user: merge origin/{BRANCH} there, then push")
                return
        _write_board(_board_columns())
        _write_index()
        _git("add", "-A", cwd=HOME)
        if _git("diff", "--cached", "--quiet", cwd=HOME, check=False).returncode:
            _git("commit", "--quiet", "-m", "backlog: board and index after merging origin", cwd=HOME)
    print(f"PUSH FAILED (committed locally, the next command pushes it): "
          f"{(r.stderr or r.stdout).strip()[:ERROR_SHOWN]}")


def _resolve():
    """Settles the conflicts of a rebase on another clone's push: a generated file takes origin's version (the
    caller regenerates it), and an item both clones created under the same id keeps origin's while ours takes the
    next free id. Returns the files left in conflict (the same item edited on both sides), none when the rebase
    completed."""
    while (HOME / ".git").exists() and _rebasing():
        conflicted = _git("diff", "--name-only", "--diff-filter=U", cwd=HOME, check=False).stdout.split()
        stuck = []
        for name in conflicted:
            if name in ("board.md", "index.md"):
                _git("checkout", "--ours", "--", name, cwd=HOME)  # during a rebase, "ours" is origin's side
            elif re.match(r"\w+/\d+\.md$", name) and not _git("ls-files", "-s", "--", name, cwd=HOME).stdout.count(" 1\t"):
                mine = _git("show", f":3:{name}", cwd=HOME).stdout  # added on both sides: ours is stage 3
                _git("checkout", "--ours", "--", name, cwd=HOME)
                new_id = max(_all(), default=0) + 1
                folder = name.split("/")[0]
                (HOME / folder / f"{new_id}.md").write_text(re.sub(r"^id: \d+$", f"id: {new_id}", mine, count=1,
                                                                   flags=re.M), encoding="utf-8", newline="\n")
                print(f"RENUMBERED #{name.split('/')[1][:-3]} -> #{new_id} (another clone took the id first)")
            else:
                stuck.append(name)
        if stuck:
            return stuck
        _git("add", "-A", cwd=HOME)
        r = subprocess.run(["git", "-c", "core.editor=true", "rebase", "--continue"], cwd=HOME, capture_output=True,
                           text=True, encoding="utf-8", errors="replace")
        if r.returncode and not _git("diff", "--name-only", "--diff-filter=U", cwd=HOME, check=False).stdout.split():
            return [f"rebase stopped: {(r.stderr or r.stdout).strip()[:ERROR_SHOWN]}"]
    return []


def _rebasing():
    git_dir = Path(_git("rev-parse", "--path-format=absolute", "--git-dir", cwd=HOME).stdout.strip())
    return (git_dir / "rebase-merge").exists() or (git_dir / "rebase-apply").exists()


def _finish():
    """At the end of a command: regenerate index and board, commit everything in .backlog/, push."""
    written = list(_written)
    _written.clear()  # init runs this itself; the exit's run then has nothing left to commit
    try:
        if written:
            _write_board(_board_columns())
            _write_index()
            _git("add", "-A", cwd=HOME)
            if _git("diff", "--cached", "--quiet", cwd=HOME, check=False).returncode:
                message = "backlog: " + "; ".join(dict.fromkeys(written))
                _git("commit", "--quiet", "-m", message[:COMMIT_SUBJECT], cwd=HOME)
                _push()
    finally:
        (HOME / ".lock").unlink(missing_ok=True)


def _require_identity():
    """The author name and email git commits the backlog under, checked before the command changes anything."""
    global _identity_checked
    if _identity_checked:
        return
    _identity_checked = True
    if _git("var", "GIT_COMMITTER_IDENT", cwd=ROOT, check=False).returncode:
        sys.exit(f"git needs a name and an email to commit the backlog in {ROOT}: run `git config --global "
                 f"user.name \"<name>\"` and `git config --global user.email <email>` (or without --global for this "
                 f"repository only), then rerun")


def _changed(what):
    _require_identity()
    _lock()
    _written.append(what)


def _start():
    """Every primitive, once per command: the worktree attached, locked, and up to date with origin."""
    global _started
    if not _started:
        _started = True
        _ready()
        _lock()
        _pull()


# --- Files --------------------------------------------------------------------------------------------------------

def _now():
    return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _stamp(text, updated):
    """The updated stamp: the last script write's time, then the content's hash, so a hand edit changes it too."""
    return f"{updated or '0000-00-00'} {hashlib.sha1(text.encode()).hexdigest()[:12]}"


def _split(text):
    """(front matter dict, body) of a file opening with --- key: value lines ---."""
    m = re.match(r"---\n(.*?)\n---\n?(.*)", text.replace("\r\n", "\n"), re.S)
    if not m:
        return {}, text
    fields = {}
    for line in m.group(1).splitlines():
        if ":" in line:
            k, v = line.split(":", 1)
            fields[k.strip()] = v.strip()
    return fields, m.group(2)


def _front(fields):
    return "---\n" + "".join(f"{k}: {fields.get(k) or ''}".rstrip() + "\n" for k in FIELDS if k in fields) + "---\n"


def _sections(body):
    """{name: [(argument, text)]} of the marked sections; "" holds the text before the first mark."""
    found, name, arg, start = {}, "", None, 0
    for m in MARK_RE.finditer(body):
        found.setdefault(name, []).append((arg, body[start:m.start()]))
        name, arg, start = m.group(1), m.group(2), m.end()
    found.setdefault(name, []).append((arg, body[start:]))
    return found


def _path(item_id):
    for folder in FOLDERS.values():
        p = HOME / folder / f"{item_id}.md"
        if p.exists():
            return p
    sys.exit(f"Item #{item_id} not found in {HOME}")


def _read(path):
    text = path.read_text(encoding="utf-8")
    fields, body = _split(text)
    sections = _sections(body)
    head = sections[""][0][1].strip("\n")
    title, _, description = head.partition("\n")
    deps = []
    for line in (sections.get("dependencies") or [(None, "")])[0][1].splitlines():
        m = re.match(r"- #(\d+)(?: — (.*))?$", line.strip())
        if m:
            deps.append((int(m.group(1)), m.group(2) or ""))
    comments = [{"created": arg, "text": t.strip("\n")} for arg, t in sections.get("comment", [])]
    try:
        item_id = int(fields["id"])
    except (KeyError, ValueError):
        sys.exit(f"{path}: its front matter has no numeric id (shared/files-tracker.md)")
    return {"id": item_id, "type": fields.get("type") or "", "subject": title.removeprefix("# ").strip(),
            "status": fields.get("status") or "New", "priority": fields.get("priority") or "Normal",
            "parent": int(fields["parent"]) if (fields.get("parent") or "").isdigit() else None,
            "versions": [fields["version"]] if fields.get("version") else [],
            "description": description.strip("\n"), "updated": _stamp(text, fields.get("updated")),
            "start": fields.get("start") or None, "finish": fields.get("finish") or None,
            "_deps": deps, "_comments": comments, "_path": path}


def _write(i):
    fields = {"id": i["id"], "type": i["type"], "status": i["status"], "priority": i["priority"],
              "version": (i["versions"] or [""])[0], "parent": i["parent"] or "", "start": i["start"] or "",
              "finish": i["finish"] or "", "updated": _now()}
    parts = [_front(fields), f"\n# {i['subject']}\n\n{i['description'].strip()}\n"]
    if i["_deps"]:
        parts.append(f"\n{MARK.format('dependencies')}\n## {term('Dependencies')}\n\n"
                     + "".join(f"- #{a}" + (f" — {r}" if r else "") + "\n" for a, r in i["_deps"]))
    if i["_comments"]:
        parts.append(f"\n{MARK.format('comments')}\n## {term('Comments')}\n")
        parts += [f"\n<!-- backlog:comment {c['created']} -->\n{c['text'].strip()}\n" for c in i["_comments"]]
    path = HOME / FOLDERS[i["type"]] / f"{i['id']}.md"
    path.parent.mkdir(exist_ok=True)
    path.write_text("".join(parts), encoding="utf-8", newline="\n")
    return path


def _public(i):
    return {k: v for k, v in i.items() if not k.startswith("_")}


def _all():
    found = {}
    for folder in FOLDERS.values():
        for p in sorted((HOME / folder).glob("*.md")) if (HOME / folder).is_dir() else []:
            i = _read(p)
            if i["id"] in found:
                sys.exit(f"Id #{i['id']} used twice: {found[i['id']]['_path']} and {p}")
            found[i["id"]] = i
    return found


# --- Project and versions -------------------------------------------------------------------------------------

def _project_file():
    path = HOME / "project.md"
    if not path.exists():
        sys.exit(f"{path} missing: run `tracker.py init` (acam-backlog:backlog-setup)")
    text = path.read_text(encoding="utf-8")
    fields, body = _split(text)
    sections = _sections(body)
    versions = []
    for line in (sections.get("versions") or [(None, "")])[0][1].splitlines():
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if line.strip().startswith("|") and len(cells) >= 3 and cells[0] not in ("Version", "") \
                and not set(cells[0]) <= set("-: "):
            versions.append({"name": cells[0], "status": cells[1] or "open", "due": cells[2] or None,
                             "description": cells[3] if len(cells) > 3 else ""})
    return fields, sections[""][0][1].strip("\n"), versions, text


def _write_project(name, description, versions):
    table = "".join(f"| {v['name']} | {v['status']} | {v.get('due') or ''} | "
                    f"{(v.get('description') or '').replace('|', '/')} |\n" for v in versions)
    (HOME / "project.md").write_text(
        f"---\nname: {name}\nupdated: {_now()}\n---\n\n{description.strip()}\n\n{MARK.format('versions')}\n"
        f"## Versions\n\n| Version | Status | Due | Description |\n| --- | --- | --- | --- |\n{table}",
        encoding="utf-8", newline="\n")


def project():
    _start()
    fields, description, _, text = _project_file()
    return {"name": fields.get("name") or PROJECT, "identifier": PROJECT, "url": _url(HOME / "index.md"),
            "description": description, "updated": _stamp(text, fields.get("updated"))}


def set_description(text):
    """Returns the project's new updated stamp."""
    _start()
    fields, _, versions, _ = _project_file()
    _changed("project description")
    _write_project(fields.get("name") or PROJECT, text, versions)
    return project()["updated"]


def versions():
    _start()
    return [{k: v.get(k) or ("" if k == "description" else None) for k in ("name", "status", "due", "description")}
            for v in _project_file()[2]]


def create_version(name, due=None, description=""):
    _start()
    fields, text, found, _ = _project_file()
    _changed(f"version {name}")
    _write_project(fields.get("name") or PROJECT, text,
                   found + [{"name": name, "status": "open", "due": due, "description": description}])


def available(kind):
    """The names an item's status, priority, or version can take."""
    _start()
    if kind == "statuses":
        return list(dict.fromkeys(s for _, statuses, _ in _board_columns() for s in statuses))
    if kind == "priorities":
        return list(CONCEPTS["priorities"])
    return [v["name"] for v in versions()]


def _check_name(kind, name):
    found = available(kind)
    if name not in found:
        sys.exit(f"{LABEL[kind]} '{name}' not found in {HOME}. Available: {', '.join(found) or 'none'}")


# --- Items --------------------------------------------------------------------------------------------------------

def _url(path):
    return path.as_posix()


def url(item_id):
    _start()
    return _url(_path(item_id))


def item(item_id):
    _start()
    return _public(_read(_path(item_id)))


def items(type_name=None):
    """Every item of the project, closed ones included, by id; only those of a type when given."""
    _start()
    return [_public(i) for k, i in sorted(_all().items()) if type_name in (None, i["type"])]


def children(item_id):
    _start()
    return [_public(i) for k, i in sorted(_all().items()) if i["parent"] == item_id]


def comments(item_id):
    """[{"text", "created"}], oldest first."""
    _start()
    return _read(_path(item_id))["_comments"]


def add_comment(item_id, text):
    _start()
    i = _read(_path(item_id))
    _changed(f"#{item_id} comment")
    i["_comments"].append({"created": _now(), "text": text})
    _write(i)


def create(type_name, subject, description, version=None, parent=None):
    """A new item, status New, priority Normal, without dates."""
    _start()
    if type_name not in FOLDERS:
        sys.exit(f"Type '{type_name}' not found. Available: {', '.join(FOLDERS)}")
    if version:
        _check_name("versions", version)
    every = _all()
    if parent and parent not in every:
        sys.exit(f"Parent #{parent} not found in {HOME}")
    new_id = max(every, default=0) + 1
    _changed(f"#{new_id} created")
    i = {"id": new_id, "type": type_name, "subject": subject, "description": description, "status": "New",
         "priority": "Normal", "versions": [version] if version else [], "parent": parent, "start": None,
         "finish": None, "_deps": [], "_comments": []}
    _write(i)
    return _public(_read(_path(new_id)))


def update(item_id, **fields):
    """Sets any of subject, description, status, priority, version ("" for none), parent (None for none),
    start, finish (ISO dates); returns the updated item."""
    _start()
    i = _read(_path(item_id))
    if fields.get("status"):
        _check_name("statuses", fields["status"])
    if fields.get("priority"):
        _check_name("priorities", fields["priority"])
    if fields.get("version"):
        _check_name("versions", fields["version"])
    if fields.get("parent"):
        _path(fields["parent"])
    for key in ("subject", "description", "status", "priority", "start", "finish"):
        if fields.get(key) is not None and (key in ("subject", "description") or fields[key]):
            i[key] = fields[key]
    if "version" in fields:
        i["versions"] = [fields["version"]] if fields["version"] else []
    if "parent" in fields:
        i["parent"] = fields["parent"] or None
    _changed(f"#{item_id} " + ", ".join(f"{k} {fields[k]}" if k in ("status", "priority", "version") else k
                                        for k in fields))
    _write(i)
    return _public(_read(_path(item_id)))


# --- Dependencies -------------------------------------------------------------------------------------------------

def dependencies(ids, dependents=None):
    """(dependent, prerequisite) pairs among ids; only those whose dependent is in dependents, when given."""
    _start()
    return {(k, a) for k, i in _all().items() if k in ids and (dependents is None or k in dependents)
            for a, _ in i["_deps"] if a in ids}


def relations(ids):
    """{(dependent, prerequisite): reason} among ids."""
    _start()
    return {(k, a): reason for k, i in _all().items() if k in ids for a, reason in i["_deps"] if a in ids}


def add_dependency(item_id, after, reason=""):
    _start()
    i = _read(_path(item_id))
    _path(after)
    if after not in [a for a, _ in i["_deps"]]:
        _changed(f"#{item_id} after #{after}")
        i["_deps"].append((after, reason.replace("\n", " ")))
        _write(i)


# --- Board and index ----------------------------------------------------------------------------------------------
# board.md lists the columns, each with the statuses it holds and its cards in order. A card is a User story or Bug
# whose status the column holds; its place is its line, so the user reorders the backlog by moving lines. Every
# write regenerates the cards (new ones at the bottom, moved ones dropped), keeping the order of the rest.

def _board_columns():
    """[(name, statuses, [card ids as listed])] of board.md, or the default columns when it is absent."""
    path = HOME / "board.md"
    if not path.exists():
        return [(n, s, []) for n, s in COLUMNS]
    columns = []
    for block in re.split(r"^## ", path.read_text(encoding="utf-8").replace("\r\n", "\n"), flags=re.M)[1:]:
        name, _, rest = block.partition("\n")
        m = re.search(r"^Statuses: (.*)$", rest, re.M)
        statuses = [s.strip() for s in m.group(1).split(",") if s.strip()] if m else []
        cards = [int(c) for c in re.findall(r"^- \[?#(\d+)", rest, re.M)]
        columns.append((name.strip(), statuses, cards))
    return columns


def _cards(columns, every):
    shown = []
    for name, statuses, listed in columns:
        match = {k for k, i in every.items() if i["type"] in BOARD_TYPES and i["status"] in statuses}
        shown.append((name, statuses, [k for k in listed if k in match] + sorted(match - set(listed))))
    return shown


def _write_board(columns):
    every = _all()
    lines = [f"# {BOARD}", "", "Each column's cards in order: the first one is developed next. Move a line to reorder.",
             ""]
    for name, statuses, cards in _cards(columns, every):
        lines += [f"## {name}", "", f"Statuses: {', '.join(statuses)}", ""]
        lines += [f"- [#{k}]({_relative(every[k])}) {every[k]['subject']} · {every[k]['type']} · "
                  f"{every[k]['priority']}" for k in cards] + ([""] if cards else [])
    (HOME / "board.md").write_text("\n".join(lines).rstrip() + "\n", encoding="utf-8", newline="\n")


def _relative(i):
    return i["_path"].relative_to(HOME).as_posix()


def _write_index():
    every = _all()
    kids = {}
    for k, i in sorted(every.items()):
        kids.setdefault(i["parent"] if i["parent"] in every else None, []).append(i)
    lines = ["# Index", "", f"[Project](project.md) · [{BOARD}](board.md)", ""]

    def walk(key, depth):
        for i in kids.get(key, []):
            version = f" · {i['versions'][0]}" if i["versions"] else ""
            lines.append(f"{'  ' * depth}- [#{i['id']}]({_relative(i)}) {i['subject']} · {i['type']} · "
                         f"{i['status']}{version}")
            walk(i["id"], depth + 1)
    walk(None, 0)
    (HOME / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def boards():
    """[{"name", "columns": [{"name", "filters": {name: [values]}, "cards": [ids in display order]}]}]."""
    _start()
    return [{"name": BOARD, "columns": [{"name": n, "filters": {"Type": BOARD_TYPES, "Status": s}, "cards": c}
                                        for n, s, c in _cards(_board_columns(), _all())]}]


def boards_url():
    return _url(HOME / "board.md")


def ranked_column(ids):
    """(where, card ids in display order) of the board's column holding the most of ids."""
    column = max(boards()[0]["columns"], key=lambda c: sum(i in ids for i in c["cards"]))  # first column on a tie
    return f"column '{BOARD}' / '{column['name']}'", column["cards"]


def rank(sequence):
    """Orders the board's column by sequence."""
    order(sequence)
    print(f"BOARD {boards_url()}")
    return True


def order(ids, board_name=None):
    """Puts ids first, in this order, in every column holding them; the column's other cards keep their order after."""
    _start()
    columns, placed = [], set()
    for name, statuses, cards in _cards(_board_columns(), _all()):
        mine = [i for i in ids if i in cards]
        if mine:
            print(f"ORDERED {BOARD} / {name}: " + ", ".join(f"#{i}" for i in mine))
            placed.update(mine)
        columns.append((name, statuses, mine + [i for i in cards if i not in mine]))
    _changed("order " + ", ".join(f"#{i}" for i in ids))
    _write_board(columns)
    missing = [i for i in ids if i not in placed]
    if missing:
        print("NOT ON A BOARD " + ", ".join(f"#{i}" for i in missing) + " (no column's statuses match them)")


# --- Setup and check ----------------------------------------------------------------------------------------------

def init(name):
    """Creates the backlog branch with an empty backlog, or attaches the existing one; pushes it when the
    repository has a remote."""
    if _attach():
        print(f"BACKLOG exists on branch '{BRANCH}': attached in {HOME}")
        return
    if HOME.exists():
        sys.exit(f"{HOME} holds other files, and init checks out branch '{BRANCH}' there: move it away, then rerun")
    _require_identity()
    _require_git(GIT_MIN_INIT)
    _git("worktree", "add", "--orphan", "-b", BRANCH, str(HOME), cwd=ROOT)
    _exclude()
    _lock()
    (HOME / ".gitignore").write_text(".lock\n", encoding="utf-8", newline="\n")
    _write_project(name, "", [])
    _written.append("init")
    _finish()
    if _has_remote():
        _git("push", "--quiet", "-u", "origin", BRANCH, cwd=HOME, net=True)
    print(f"BACKLOG created on branch '{BRANCH}' in {HOME}")


def check():
    """Lines naming each concept the board lacks and each broken item (empty when all is consistent)."""
    _start()
    missing = []
    statuses = available("statuses")
    missing += [f"MISSING status {s}: no column of {HOME / 'board.md'} lists it" for s in CONCEPTS["statuses"]
                if s not in statuses]
    every = _all()
    known = available("versions")
    for k, i in sorted(every.items()):
        where = f"#{k} ({_relative(i)})"
        if i["type"] not in FOLDERS:
            missing.append(f"BROKEN {where}: type '{i['type']}'")
        if i["status"] not in statuses:
            missing.append(f"BROKEN {where}: status '{i['status']}' in no board column")
        if i["priority"] not in CONCEPTS["priorities"]:
            missing.append(f"BROKEN {where}: priority '{i['priority']}'")
        if i["versions"] and i["versions"][0] not in known:
            missing.append(f"BROKEN {where}: version '{i['versions'][0]}' not in project.md")
        if i["parent"] and i["parent"] not in every:
            missing.append(f"BROKEN {where}: parent #{i['parent']} not found")
        missing += [f"BROKEN {where}: depends on #{a}, not found" for a, _ in i["_deps"] if a not in every]
    return missing
