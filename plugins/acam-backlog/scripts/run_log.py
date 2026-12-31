"""Run log of a deliver-story or fix-bugs run: one Markdown file per run, appended by the orchestrator and its agents.

Usage:
  python run_log.py new <project> <story_id>        # creates the run's file, prints its path
  python run_log.py add <log> <who> "<text>"        # appends one timestamped entry
  python run_log.py add <log> <who> @<file>         # same, text read from a UTF-8 file (multi-line output)
  python run_log.py list <project> <story_id>       # the story's run files, oldest first

Files live under %LOCALAPPDATA%\\claude-backlog\\deliver-story\\<project>\\story-<id>\\ (~/.local/state/... elsewhere),
outside every repo. A fix-bugs run takes `fix-bugs` as its <story_id>, and its folder is <project>\\fix-bugs\\.
"""
import sys

if sys.version_info < (3, 9):  # the version the scripts are written for; this check parses on older Pythons
    sys.exit("acam-backlog's scripts need Python 3.9 or later; this is %s (%s): install a newer one (python.org, "
             "`brew install python`, or the system's package manager)" % (sys.version.split()[0], sys.executable))

import os
from datetime import datetime
from pathlib import Path


def story_dir(project, story_id):
    name = story_id.lstrip("#")
    root = os.environ.get("LOCALAPPDATA") or str(Path.home() / ".local" / "state")
    return Path(root) / "claude-backlog" / "deliver-story" / project / (f"story-{name}" if name.isdigit() else name)


def new(project, story_id):
    folder = story_dir(project, story_id)
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / f"{datetime.now():%Y%m%d-%H%M%S}.md"
    path.write_text(f"# deliver-story · {project} · {folder.name} · {datetime.now():%Y-%m-%d %H:%M}\n\n",
                    encoding="utf-8")
    print(path)


def add(log, who, text):
    path = Path(log)
    if not path.exists():
        sys.exit(f"Log {log} not found: create it with 'run_log.py new <project> <story_id>'")
    if text.startswith("@"):
        try:
            text = Path(text[1:]).read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as e:
            sys.exit(f"{text[1:]}: {e}")
    lines = text.rstrip().splitlines() or [""]
    entry = f"- {datetime.now():%H:%M:%S} [{who}] {lines[0]}\n"
    if len(lines) > 1:
        entry += "  ```\n" + "".join(f"  {line}\n" for line in lines[1:]) + "  ```\n"
    with path.open("a", encoding="utf-8") as f:
        f.write(entry)


def list_runs(project, story_id):
    for path in sorted(story_dir(project, story_id).glob("*.md")):
        print(path)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if args[:1] == ["new"] and len(args) == 3:
        new(args[1], args[2])
    elif args[:1] == ["add"] and len(args) == 4:
        add(args[1], args[2], args[3])
    elif args[:1] == ["list"] and len(args) == 3:
        list_runs(args[1], args[2])
    else:
        sys.exit(__doc__)
