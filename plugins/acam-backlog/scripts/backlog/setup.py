"""The tracker's side of backlog-setup: the files tracker's init, the configuration check, the project description,
the versions.

versions.json: [{"name": "MVP", "due": "YYYY-MM-DD or omitted", "description": "..."}]
"""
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


def versions(specs):
    specs = specs if isinstance(specs, list) else [specs]
    unnamed = [n for n, v in enumerate(specs) if not (isinstance(v, dict) and v.get("name"))]
    if unnamed:
        sys.exit(f"NOTHING CREATED\nversions.json entries {', '.join(map(str, unnamed))} (from 0) need a \"name\": "
                 f'[{{"name", "due", "description"}}]')
    present = {v["name"] for v in t.versions()}
    for v in specs:
        if v["name"] in present:
            print(f"VERSION {v['name']} already exists, skipped")
            continue
        t.create_version(v["name"], v.get("due"), v.get("description", ""))
        print(f"VERSION {v['name']}")
