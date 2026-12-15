"""Sends a notification through the notify.command of .claude/backlog.json (shared/config.md).

Usage:
  python notify.py check            # NOTIFY <command> when one is configured, else NOTIFY none
  python notify.py send <message>   # runs the command with {file} = the message file; prints SENT and its output,
                                    # or NOTIFY none; a failure exits 1 with the command's error

The command runs in sh (Git Bash on Windows); exit code 0 means sent.
"""
import sys

if sys.version_info < (3, 9):  # the version the scripts are written for; this check parses on older Pythons
    sys.exit("acam-backlog's scripts need Python 3.9 or later; this is %s (%s): install a newer one (python.org, "
             "`brew install python`, or the system's package manager)" % (sys.version.split()[0], sys.executable))
sys.dont_write_bytecode = True  # the plugin's folder stays free of __pycache__ (it holds the machine's paths)

import shlex
from pathlib import Path

from config import CONFIG, CONFIG_DOC, PATH, run

ERROR_SHOWN = 1000  # characters of the command's error shown: enough to name the cause, short in chat


def command():
    notify = CONFIG.get("notify")
    if not notify:
        return None
    cmd = notify.get("command") if isinstance(notify, dict) else None
    if not cmd or "{file}" not in cmd:
        sys.exit(f"{PATH}: notify.command missing or without {{file}} ({CONFIG_DOC})")
    return cmd


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    args = sys.argv[1:]
    if args == ["check"]:
        print(f"NOTIFY {command() or 'none'}")
    elif len(args) == 2 and args[0] == "send":
        message = Path(args[1]).resolve()
        if not message.is_file():
            sys.exit(f"No message file {message}")
        cmd = command()
        if not cmd:
            print("NOTIFY none")
            sys.exit(0)
        r = run(cmd.replace("{file}", shlex.quote(message.as_posix())))
        if r.returncode:
            sys.exit(f"NOTIFY FAILED (exit {r.returncode}): {(r.stderr or r.stdout).strip()[:ERROR_SHOWN]}")
        print(f"SENT {r.stdout.strip()}")
    else:
        sys.exit(__doc__)
