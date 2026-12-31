"""The tracker's side of backlog-setup: the files tracker's init, the configuration check, the project description."""
import sys

from trackers import backend as t


def init(name):
    if not hasattr(t, "init"):
        sys.exit("This tracker's project is created in the tracker itself: have the user create it")
    t.init(name)


def check():
    p = t.project()
    print(f"PROJECT {p['name']} ({p['identifier']}) {p['url']}")
    missing = t.check()
    if missing:
        sys.exit("\n".join(missing))
    print("MAPPING OK")


def describe(text):
    t.set_description(text)
    print(f"DESCRIBED {t.project()['url']}")
