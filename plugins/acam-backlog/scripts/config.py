"""The consumer project's .claude/backlog.json (format: shared/config.md), shared by the backlog scripts.

Found from the working directory upward, else in CLAUDE_PROJECT_DIR. Holds no secret: the tracker's token
comes from its token command, run by the tracker's client.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

SHARED = Path(__file__).resolve().parents[1] / "shared"
CONFIG_DOC = SHARED / "config.md"


def _path():
    starts = [Path.cwd()] + ([Path(os.environ["CLAUDE_PROJECT_DIR"])] if os.environ.get("CLAUDE_PROJECT_DIR") else [])
    for start in starts:
        for folder in [start, *start.parents]:
            path = folder / ".claude" / "backlog.json"
            if path.is_file():
                return path
    sys.exit(f"No .claude/backlog.json found from {Path.cwd()} upward: run the command from the project's "
             f"directory, or create the file in the project's root ({CONFIG_DOC})")


def _load(path):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        sys.exit(f"{path} is not valid JSON: {e}")


def _terms(language):
    """The language's table (shared/language.md): English text -> its form in that language; English needs none."""
    if language == "en":
        return {}
    table = SHARED / "languages" / f"{language}.json"
    if not table.is_file():
        sys.exit(f"{PATH}: language '{language}' has no table: add {table} (shared/language.md)")
    return json.loads(table.read_text(encoding="utf-8"))


def shell():
    """The sh Claude Code runs commands in: Git Bash on Windows, by full path since a bare `bash` can resolve to WSL's."""
    if os.name != "nt":
        return "sh"
    candidates = [os.environ.get("CLAUDE_CODE_GIT_BASH_PATH"),
                  Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "bin" / "bash.exe"]
    return next((str(c) for c in candidates if c and Path(c).is_file()), "bash")


def run(command):
    """Runs a configured command in sh; returns the CompletedProcess."""
    return subprocess.run([shell(), "-c", command], capture_output=True, text=True, encoding="utf-8", errors="replace")


PATH = _path()
CONFIG = _load(PATH)
LANGUAGE = CONFIG.get("language") or "en"
TERMS = _terms(LANGUAGE)


def term(english):
    """A heading, label, or marker of the skills' templates, in the project's language."""
    return TERMS.get(english, english)
