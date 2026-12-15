"""The backend of the tracker named by .claude/backlog.json: one module per tracker, exposing the same primitives
(trackers/openproject.py lists them)."""
import importlib
import sys

from config import CONFIG, CONFIG_DOC, PATH as CONFIG_PATH

TRACKERS = ("openproject", "files", "azuredevops", "gitea", "github")

if CONFIG.get("tracker") not in TRACKERS:
    sys.exit(f"{CONFIG_PATH}: tracker is {CONFIG.get('tracker')!r}; supported: {', '.join(TRACKERS)} ({CONFIG_DOC})")
backend = importlib.import_module(f"trackers.{CONFIG['tracker']}")
