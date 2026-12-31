---
name: fix-bugs
description: "Fix every open Bug of a dev project's backlog in one run, one after the other by priority, including the Bugs filed while it runs, all on one branch: a Bug-fixing branch, offered for merge at the end, or main directly. Use whenever the user asks to fix, resolve, clear, or work through the bugs of the backlog (\"fix all the bugs\", \"go through the bug backlog\", \"bug bash\"), or to resume such a run. A single Bug (\"fix bug #90\") is acam-backlog:deliver-story."
argument-hint: "[with or without low] [branch or main]"
---

# Fix bugs

Take the backlog's open standalone Bugs (parent: none or an Epic) to Tested, highest priority first, until none is left in the user's scope. Each one goes through `acam-backlog:deliver-story` (develop, review, test) on the one branch the whole run shares.

## Hard rules

- **One branch for the whole run**, `<branch>`: every fix is committed there, and no Bug gets a branch of its own.
- **A Bug under a user story is never fixed here**, whatever the story's status: its story's delivery fixes it.
- **One Bug at a time**: the next one starts once the current one is Tested, Rejected, or set aside (Blocked Bug).
- **The next Bug always comes from a fresh `bugs`** (Tracker), never from an earlier list: Bugs are filed while the run works.
- **This session orchestrates**: deliver-story's agents develop, review, and test. Its hard rules, Tracker state, Next step, and Notify hold here.
- **Starting this skill approves**, on the Bugs it fixes, what starting deliver-story approves, and putting On hold a Bug that needs the user. Merging needs its own answer from the user.
- On the integration branch, the run ends with its report: no merge, pull request, or branch is proposed.

## Tracker

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" bugs [--no-low] [--except <id>,<id>]
```

`FIX` lines are the Bugs to fix, the first one next. The other lines are left out, with why: `HOLD` (`WAITING` for an answer, or `BY THE USER`), `WAITS` (on an item not delivered yet), `STORY` (under a user story), `LOW`, `EXCEPT`. A Low Bug that a Bug to fix depends on stays a `FIX`. A command stopping on `.claude/backlog.json`, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`.

## Start

1. **Preflight** — load `acam-backlog:deliver-story` with the Skill tool and run its Preflight, the checkout being clean or on the run's branch. Then `git fetch --prune origin` and find `<base>` with `${CLAUDE_PLUGIN_ROOT}/shared/integration-branch.md`; the integration branch is `<base>` without `origin/`.
2. **Bugs** — run `bugs`. No `FIX` and no `HOLD … WAITING`: report the lines left out and stop.
3. **Scope** — ask in one `AskUserQuestion` call what the user's request leaves open:
   - **Low Bugs**, asked even when there is none yet, since the run may file some: include them, or leave them out (`--no-low`).
   - **Branch**: a new Bug-fixing branch, by its name (step 5; recommended: the fixes reach the integration branch together, once tested), or the integration branch directly (each fix is there before its review and test). The branch an earlier run logged (`run_log.py list <identifier> fix-bugs`, step 6) that still exists with commits `<base>` lacks: offer to resume it too. The project's git rule forbids committing on the integration branch: say so and offer only Bug-fixing branches.
4. **Left out** — a started `FIX` (status In progress, Developed, In testing, Test failed, On hold) that has a branch of its own, whose name marks its id and whose commits `<branch>` lacks, belongs to another delivery: it goes in `--except`.
5. **Branch** — a new Bug-fixing branch is `bugfix/<slug>`, 2–5 lowercase ASCII words joined by `-`, no digits (they would read as an item's id): `bugfix/backlog-bugs` when it is free, else a slug saying what this run's Bugs are about. A name is free when `git ls-remote --heads origin <branch>` and `git branch --list <branch>` both print nothing; find one before asking step 3, and create it with `git branch --no-track <branch> <base>`, which refuses a name taken since: pick another then. Check `<branch>` out, and bring it to its remote with `git pull --ff-only` when it has an upstream. The integration branch holding local commits `origin` lacks: ask the user before going on, since the run would push them. Then `git push -u origin <branch>` when the git rule allows pushing.
6. **Log** — `python "${CLAUDE_PLUGIN_ROOT}/scripts/run_log.py" new <identifier> fix-bugs` (`<identifier>`: `bugs`' `PROJECT` line), then `add` one entry with the scope, `<branch>`, `<base>`, and the `--except` ids. After a compaction, read them back from the last file of `run_log.py list <identifier> fix-bugs`. Log each Bug's start and outcome there; its delivery keeps its own log.
7. **Questions** — while the user is there, settle what would stop a Bug later: `show` each `FIX` in a free status and check it against `acam-backlog:bug`'s Good-enough check, and read the `**Waiting**` comment of each `HOLD … WAITING`. Ask everything open in as few `AskUserQuestion` calls as possible, and post each answer as a comment on its Bug, where the developer reads it; an answered hold comes back as a `FIX`. Then show the order in chat and go on without waiting.

## Loop

1. Run `bugs` with the run's options. No `FIX`: go to End.
2. Take the first `FIX`. Filed since Start: check it as in Start, step 7; a question only the user can answer sets it aside (Blocked Bug).
3. Deliver it: follow deliver-story from its Run log and Next step, with its Shared branch section and `<branch>`, until it is Tested or set aside. Load deliver-story again when its text has left the context.
4. Tell the user in one line: the Bug, its outcome, the Bugs filed on the way, and how many remain. Then step 1.

## Blocked Bug

What deliver-story escalates falls in one of two cases:

- **It would stop the next Bugs too** (a refused push, an agent that can't start, an app that won't run, a denied command): notify, ask the user, and wait.
- **It concerns this Bug alone**: set it aside, and the run goes on.
  1. Uncommitted changes in the checkout: `git stash push -u -m "Bug #<id>"`.
  2. Comment on the Bug with `**Waiting** — <the question or the reason>`, the stash's name, and the commits already on `<branch>`, unless its last comment is a `**Waiting**` that says all of it.
  3. `status <id> "On hold"` unless it already is. `bugs` now lists it as `HOLD … WAITING`.

## End

1. **Bugs set aside** — each `HOLD … WAITING`: notify, then ask the user their questions together. An answer is posted as a comment on its Bug and the Loop resumes; a Bug they choose to leave stays On hold.
2. **Report** — notify with the outcome, then in chat: each Bug fixed (subject, rounds, URL), the Bugs filed on the way, the hypotheses to confirm, and each open Bug left with why: Low, on hold, waiting on an item, under a story (one under a Closed or Tested story, which nothing would deliver: propose to reopen that story with `acam-backlog:backlog`), in another delivery. End with the log's path.
3. **Merge**, on a Bug-fixing branch holding commits `<base>` lacks — ask with `AskUserQuestion` whether to merge it into the integration branch, naming the Bugs on hold whose commits it holds. Declined: leave the branch as it is. Accepted:
   1. `git fetch --prune origin`. `<base>` moved since the branch started: merge `<base>` into `<branch>` and run every test suite. A conflict whose resolution isn't evident, or a red test: stop and tell the user.
   2. Merge as the project's git rule says (a pull request when it asks for one). Without such a rule: check out the integration branch, `git pull --ff-only`, `git merge --no-ff <branch>`, then `git push` when the rule allows pushing.
   3. Check: `git merge-base --is-ancestor <branch> <integration branch>` succeeds, and after a push `git rev-parse <integration branch>` equals `git rev-parse <base>`. Report the merge commit or the pull request's URL.
