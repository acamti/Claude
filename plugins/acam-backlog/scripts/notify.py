"""Sends a notification through the notify.command of .claude/backlog.json (shared/config.md).

Usage:
  python notify.py check            # NOTIFY <command> when one is configured, else NOTIFY none
  python notify.py send <message>   # runs the command with {file} = the message file; prints SENT and its output,
                                    # or NOTIFY none; a failure exits 1 with the command's error

The command runs in sh (Git Bash on Windows); exit code 0 means sent.
"""
import shlex
import sys
from pathlib import Path

from config import CONFIG, CONFIG_DOC, PATH, run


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
            sys.exit(f"NOTIFY FAILED (exit {r.returncode}): {(r.stderr or r.stdout).strip()[:1000]}")
        print(f"SENT {r.stdout.strip()}")
    else:
        sys.exit(__doc__)
