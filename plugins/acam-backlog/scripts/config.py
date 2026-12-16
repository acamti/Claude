"""The consumer project's .claude/backlog.json (format: shared/config.md), shared by the backlog scripts.

Found from the working directory upward, else in CLAUDE_PROJECT_DIR; ACAM_BACKLOG_CONFIG (set by tracker.py's
--config) names another file, read for the project in the working directory. Holds no secret: the tracker's token
comes from its token command, run by the tracker's client.
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

SHARED = Path(__file__).resolve().parents[1] / "shared"
CONFIG_DOC = SHARED / "config.md"
OVERRIDE = "ACAM_BACKLOG_CONFIG"  # a configuration file read instead of the project's own


def _path():
    if os.environ.get(OVERRIDE):
        path = Path(os.environ[OVERRIDE]).expanduser().resolve()
        if not path.is_file():
            sys.exit(f"{path} (--config) is not a file")
        return path
    starts = [Path.cwd()] + ([Path(os.environ["CLAUDE_PROJECT_DIR"])] if os.environ.get("CLAUDE_PROJECT_DIR") else [])
    for start in starts:
        for folder in [start, *start.parents]:
            path = folder / ".claude" / "backlog.json"
            if path.is_file():
                return path
    sys.exit(f"No .claude/backlog.json found from {Path.cwd()} upward: run the command from the project's "
             f"directory, or set up the project's backlog with /acam-backlog:backlog-setup ({CONFIG_DOC})")


def _load(path):
    """The file's JSON object; utf-8-sig also reads the BOM Windows PowerShell 5 writes."""
    try:
        config = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, UnicodeDecodeError) as e:
        sys.exit(f"{path} cannot be read as UTF-8 text ({e}): save it as UTF-8 ({CONFIG_DOC})")
    except json.JSONDecodeError as e:
        sys.exit(f"{path} is not valid JSON: {e}")
    if not isinstance(config, dict):
        sys.exit(f"{path} holds a JSON {type(config).__name__}; the configuration is one JSON object ({CONFIG_DOC})")
    return config


def _terms(language):
    """The language's table (shared/language.md): English text -> its form in that language; English needs none."""
    if language == "en":
        return {}
    table = SHARED / "languages" / f"{language}.json"
    if not table.is_file():
        sys.exit(f"{PATH}: language '{language}' has no table: add {table} (shared/language.md)")
    return _load(table)


def _git_bash():
    """Git for Windows' bash.exe: Claude Code's own setting, the machine-wide and per-user installs, then the one
    beside the git on PATH (winget, Scoop, a custom folder)."""
    git = shutil.which("git")
    candidates = [os.environ.get("CLAUDE_CODE_GIT_BASH_PATH"),
                  Path(os.environ.get("ProgramFiles", r"C:\Program Files")) / "Git" / "bin" / "bash.exe",
                  Path(os.environ.get("LOCALAPPDATA", "")) / "Programs" / "Git" / "bin" / "bash.exe"
                  if os.environ.get("LOCALAPPDATA") else None,
                  # git.exe sits in <Git>\cmd or <Git>\mingw64\bin (ucrt64\bin)
                  *[up / "bin" / "bash.exe" for up in (list(Path(git).resolve().parents)[1:3] if git else [])]]
    return next((str(c) for c in candidates if c and Path(c).is_file()), None)


def _path_bash():
    """A bash on PATH (MSYS2, Cygwin, a Scoop shim), WSL's launcher in the Windows folder excluded."""
    bash = shutil.which("bash")
    windir = os.path.normcase(os.environ.get("SystemRoot", r"C:\Windows"))
    return bash if bash and not os.path.normcase(bash).startswith(windir) else None


def shell():
    """The sh Claude Code runs commands in: Git Bash on Windows, by full path since a bare `bash` can resolve to WSL's."""
    if os.name != "nt":
        return "sh"
    bash = _git_bash() or _path_bash()
    if not bash:
        sys.exit("acam-backlog runs the commands of .claude/backlog.json in Git Bash: install Git for Windows "
                 "(https://git-scm.com/downloads/win), or set CLAUDE_CODE_GIT_BASH_PATH to its bash.exe")
    return bash


def run(command):
    """Runs a configured command in sh; returns the CompletedProcess."""
    sh = shell()
    try:
        return subprocess.run([sh, "-c", command], capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError as e:
        sys.exit(f"{sh} cannot run `{command}`: {e}")


PATH = _path()
# The project's folder: the one holding .claude/, or the working directory for a file given with --config.
PROJECT_DIR = Path.cwd() if os.environ.get(OVERRIDE) else PATH.parent.parent
CONFIG = _load(PATH)
LANGUAGE = CONFIG.get("language") or "en"
TERMS = _terms(LANGUAGE)


def term(english):
    """A heading, label, or marker of the skills' templates, in the project's language."""
    return TERMS.get(english, english)
