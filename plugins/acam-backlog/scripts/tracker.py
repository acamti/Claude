"""The backlog's one entry point, on the project and tracker of .claude/backlog.json (shared/config.md).

Usage: python tracker.py [--config <file>] <verb> ...
  --config <file>                           # acts on the tracker of this configuration file instead of the
                                            # project's .claude/backlog.json, for the project in the working directory
  Setup (backlog-setup)
    init "<project name>"                   # files: creates the backlog branch, or attaches the existing one;
                                            # gitea, github: creates the labels and board the repository lacks
    check                                  # config, token, project, mapping: the project's name and URL, then
                                            # each mapped name the tracker lacks (MISSING, exit 1), else MAPPING OK
    describe <description.md>               # replaces the project description
    versions <versions.json>                # creates the versions missing ([{"name", "due", "description"}])
  New items (epic, user-story, bug, task)
    context [<epic id>]                     # description, versions, Epics with their stories and Bugs, the Epic's text
    create <epic|story|bug|task> <spec.json>
        spec: one object or a list: {"subject", "description", "version" (optional; a Task takes its parent's),
              "parent" (an Epic or story id; required for a Task, none for an Epic),
              "priority" (Low, Normal, High, or Immediate; required for a Bug, Normal by default),
              "confirmed": true only when the user approved a parent in a locked status}
        A Bug under a Closed or Tested story reopens it (REOPENED: story Test failed, its Closed Epic In progress);
        so does moving an open Bug there with update
  Delivery (develop-story, review-story, test-story, deliver-story)
    show <id>                               # project, type, status, version, parent, URL, description, comments
                                            # (deliver-story's **Delivery** ones left out), children
    state <id>                              # status, parent, last Delivery and review comments, open Findings,
                                            # own hold, next work item and its route (known, open; none: a Task
                                            # that states none), children (On hold: ANSWERED/WAITING)
    status <id> "<status>" [<comment.md>]   # sets the status and its dates, then adds the comment if given
    comment <id> <comment.md>               # adds a comment
  Bug run (fix-bugs)
    bugs [--no-low] [--except <id>,<id>]    # open Bugs: FIX in the order to fix them, then those left out and why
  Whole project (backlog)
    load <out_dir> [--titles]               # every item -> <out_dir>/backlog.md, saves the snapshot
    changes <out_dir>                       # since the snapshot -> <out_dir>/backlog-changes.md
    update <changes.json> [--confirmed <id>,<id>]   # guarded edits; one refusal applies nothing
    order <id>,<id>,...                     # puts these cards first, in this order, in each board column holding them
  Ranking (prioritize-backlog)
    ranking <out_dir>                       # items to rank, dependencies, current order -> <out_dir>/backlog-ranking.md
    rank <plan.json>                        # priorities, new dependencies, then the whole order
    place <place.json>                      # priorities, new dependencies, then one item's slot
  Migration (migrate-backlog), the import and verify on the destination's --config
    export <dir> [--all]                    # the open work (items not Closed or Rejected, and their ancestors)
                                            # -> <dir>/backlog-export.json, and its summary; --all: every item
    import <dir> [--plan]                   # into the empty destination, resumable; --plan: checks and counts only
    verify <dir>                            # every difference between the destination and the export, else VERIFIED
"""
import sys

if sys.version_info < (3, 9):  # str.removeprefix and the rest of the scripts; this check parses on older Pythons
    sys.exit("acam-backlog's scripts need Python 3.9 or later; this is %s (%s): install a newer one (python.org, "
             "`brew install python`, or the system's package manager)" % (sys.version.split()[0], sys.executable))
sys.dont_write_bytecode = True  # the plugin's folder stays free of __pycache__ (it holds the machine's paths)

import json
import os
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _json(path):
    try:
        return json.loads(Path(path).read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as e:
        sys.exit(f"{path}: {e}")


def _text(path):
    try:
        return Path(path).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"{path}: {e}")


def _id(text):
    if not text.lstrip("#").isdigit():
        sys.exit(f"'{text}' is not an item id\n{__doc__}")
    return int(text.lstrip("#"))


def main(args):
    if args[:1] == ["--config"]:
        if len(args) < 3:
            sys.exit(__doc__)
        os.environ["ACAM_BACKLOG_CONFIG"] = args[1]  # config.OVERRIDE; config.py reads it once, at its import
        args = args[2:]
    verb, rest = (args[0], args[1:]) if args else (None, [])
    n = len(rest)
    if verb in ("init", "check", "describe", "versions"):
        from backlog import setup
        if verb == "init" and n == 1:
            return setup.init(rest[0])
        if verb == "check" and n == 0:
            return setup.check()
        if verb == "describe" and n == 1:
            return setup.describe(_text(rest[0]))
        if verb == "versions" and n == 1:
            return setup.versions(_json(rest[0]))
    elif verb in ("context", "create"):
        from backlog import create
        if verb == "context" and n <= 1:
            return create.context(_id(rest[0]) if rest else None)
        if verb == "create" and n == 2 and rest[0] in create.KINDS:
            return create.create(rest[0], _json(rest[1]))
    elif verb in ("show", "state", "status", "comment"):
        from backlog import delivery
        if verb in ("show", "state") and n == 1:
            return getattr(delivery, verb)(_id(rest[0]))
        if verb == "status" and n in (2, 3):
            return delivery.status(_id(rest[0]), *rest[1:])
        if verb == "comment" and n == 2:
            return delivery.comment(_id(rest[0]), rest[1])
    elif verb == "bugs":
        from backlog import bugs
        no_low = rest[:1] == ["--no-low"]
        rest = rest[no_low:]
        if not rest or (len(rest) == 2 and rest[0] == "--except"):
            return bugs.bugs(no_low, {_id(k) for k in rest[1].split(",")} if rest else set())
    elif verb in ("load", "changes", "update", "order"):
        from backlog import project
        if verb == "load" and n in (1, 2) and rest[1:] in ([], ["--titles"]):
            return project.load(rest[0], rest[1:] == ["--titles"])
        if verb == "changes" and n == 1:
            return project.changes(rest[0])
        if verb == "update" and (n == 1 or (n == 3 and rest[1] == "--confirmed")):
            return project.update(_json(rest[0]), {_id(k) for k in rest[2].split(",")} if n == 3 else set())
        if verb == "order" and n == 1:
            from trackers import backend
            return backend.order([_id(k) for k in rest[0].split(",")])
    elif verb in ("ranking", "rank", "place"):
        from backlog import ranking
        if verb == "ranking" and n == 1:
            return ranking.context(rest[0])
        if verb in ("rank", "place") and n == 1:
            return getattr(ranking, verb)(_json(rest[0]))
    elif verb in ("export", "import", "verify"):
        from backlog import migrate
        if verb == "export" and n in (1, 2) and rest[1:] in ([], ["--all"]):
            return migrate.export(rest[0], rest[1:] == ["--all"])
        if verb == "import" and n in (1, 2) and rest[1:] in ([], ["--plan"]):
            return migrate.import_(rest[0], rest[1:] == ["--plan"])
        if verb == "verify" and n == 1:
            return migrate.verify(rest[0])
    sys.exit(__doc__)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    main(sys.argv[1:])
