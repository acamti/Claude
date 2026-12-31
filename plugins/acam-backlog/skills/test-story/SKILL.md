---
name: test-story
description: Run the manual test of a developed user story, or a fixed standalone Bug, in the running app — every acceptance criterion or expected result at least — and file what it finds in the project's backlog tracker (OpenProject, Azure DevOps, Gitea, GitHub, or files in the repo), in the project's language, moving the item to Tested or Test failed. Use whenever the user asks to test, QA, try out, or validate a story, a bug fix, a branch, or a feature of the backlog in the app. It is the test phase of acam-backlog:deliver-story, loaded by its story-tester agent.
argument-hint: <branch> [story or Bug id]
---

# Test story

Find the bugs in a developed item through a manual test in the running app, and file them in the tracker. The item is a user story, or a **standalone Bug** (one whose `PARENT` is no `User story`). Its acceptance criteria (a standalone Bug: its `Expected result`) and its UX/UI direction are the minimum the test checks. This skill reads the test's inputs from the tracker and files its outcome there; how to test follows the coding practice in context. The developer's `**Delivered**` comments and the previous test's `**Test**` comment say where to aim; they guide the test and never replace a check.

## Hard rules

- **Inputs: the branch to test and the developed item.** A missing branch or item: read `${CLAUDE_PLUGIN_ROOT}/shared/inputs.md` and resolve it before anything else.
- **Read-only on the code.** The test edits no tracked file, commits nothing, and fixes nothing; it reports.
- **Only a developed item is tested**: status Developed. Otherwise stop before any change and report why. An open child or open finding on it (one posted after the last `**Delivered**`) is a finding filed after its development (review, orchestrator) and not yet fixed.
- **Naming the item is the user's approval to file its findings (next rule) and to move it to In testing, Tested, or Test failed**, with the dates `status` sets: Tested gives the item its finish date and closes its Epic when that was the Epic's last open child (Dates in `${CLAUDE_PLUGIN_ROOT}/scripts/backlog/delivery.py`). Nothing else; the item is never moved to Closed, a human closes it.
- **Each bug linked to the item (Ownership in the backlog rules) is filed before the verdict, with `acam-backlog:bug`'s content**, in the project's language (`${CLAUDE_PLUGIN_ROOT}/shared/language.md`): on a story, one Bug per bug, a child of the story with `"confirmed": true`; on a standalone Bug, one finding per bug, all in one `**Findings**` comment on it (Findings comment), never a new Bug. One the item's feature shows is linked even when the base has the same cause, and even when it is the only bug found: the item is then Test failed. An unlinked bug is a Bug with no parent, and the item can be Tested. The `**Test**` comment and the report never stand in for a filing: `Beyond the criteria` names only contrived cases, which nobody using the app and no program calling it would meet.
- **The test is manual only**: the review vouches for the automated suite.

## Procedure

1. **Inputs** — resolve them (Hard rules). Run `git fetch --prune origin`; the ref is the local `<branch>` when it exists, else `origin/<branch>`.
2. **Item** — run `python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" show <id>` (a command stopping on `.claude/backlog.json`, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`): project identifier, status, parent, description, comments, children. Check it is ready to test (Hard rules). Its latest `**Test**` comment, when there is one, makes this run a retest since that comment's sha. Collect:
   - **the expected behaviors**, each with its source: a story's `Acceptance criteria`, starting from its `Proposed functional tests`; each item of the item's `**UX/UI direction**` comment, when it has one, checked by comparing what the app shows and does with what that direction item states; a standalone Bug's `Expected result` reached from its `Starting point` and `Steps`, and each finding answered `fixed` in its `**Delivered**` comments; a design debt Bug (Source `design debt`) changes nothing users see, so its expected behavior is each feature its `Starting point` and `Steps` name, unchanged, the target shape being the review's to check;
   - **the priorities**: each bug fixed since the previous test (a story's child Bug closed since then, a standalone Bug's finding answered `fixed`) with its `Expected result`; each defect a `**Delivered**` posted since then lists under `Added`; each code fix a review made since then (the branch's `Review: …` commits, marker per `${CLAUDE_PLUGIN_ROOT}/shared/language.md`, read by their messages alone, never their diff, since the test knows the app and not its code); what a `**Delivered**` posted since that test (every one on a first test; on a story, on each child closed since then) marks `Checked in the app`: `none`, or `Not covered`; what the previous `**Test**` lists as not tested;
   - **the known defects**: each open child (`show` it) and open finding.

   Then `python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" status <id> "In testing"`.
3. **Test** — run a manual test of the change of `<branch>` (since the task message's `Base` when it gives one, the branch then holding other items' work too; a retest: since the previous test's sha) in the running app, by the coding practice in context, giving it the expected behaviors, the priorities first, and the known defects. A known defect met is noted for step 6. An intermittent failure (seen, then not reproduced on retries) is a candidate bug like any other, its `Additional information` giving reproducibility `sometimes` with the tries made, since a failure that comes and goes has a cause to fix. Each candidate bug comes back with its exact steps, its observed result, and the commit tested, so it can be written with `acam-backlog:bug`'s content, and the logs that go with it. The test says what the app does, and leaves the cause and its fix to the developer: reading the code to find them would have it test what the code does rather than what the item asks.
4. **File** — write each candidate with `acam-backlog:bug`'s content, Source `functional test`, `Route` judged from the symptom alone (`acam-backlog:bug`, Route: `known` for a plain Bug, otherwise `open: <the cause to find>`): on a story, a Bug created with `create bug` (`acam-backlog:bug`, Tracker) with `"parent": <story id>`, `"confirmed": true`, and its `"priority"` (`acam-backlog:bug`, Priority); on a standalone Bug, a finding in `<scratchpad>/findings.md` (Findings comment), posted once every candidate is written with `python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" comment <bug id> <scratchpad>/findings.md`. The expected result's source is the item's criterion, `Expected result`, or UX/UI direction item; when nothing in the item, the docs, or the platform's documented behavior settles it, it is a question for the user, or a `Hypothesis` in an unattended run (`acam-backlog:bug`). Gather the open questions of every candidate into as few `AskUserQuestion` calls as its 4-question limit allows. A candidate matching a bug fixed earlier is a regression: it cites that Bug or finding in `Additional information`.
5. **Verdict** — first go through every failure and oddity noted during the test: each is filed (step 4), a known defect, or a contrived case. Then write the test summary (Test comment) to `<scratchpad>/comment.md`. Zero Bugs, Tasks, or findings filed under or on the item, and zero open children or open findings: `status <id> "Tested" <scratchpad>/comment.md`. Otherwise: `status <id> "Test failed" <scratchpad>/comment.md`, so the item goes back to development. A test that could not finish for a reason outside the app (the local setup won't start, an answer from the user is missing): the item stays In testing.
6. **Report** in chat — one line per acceptance criterion, `Expected result`, or UX/UI direction item (passed, or the Bug or finding that breaks it), what the test tried beyond them, each Bug's subject and URL or each finding's title, the known defects met, and the item's status.

## Test comment

Strict, in the project's language with its labels per `shared/language.md`, posted on the item with the verdict; the next retest starts from it:

```markdown
**Test** — `<sha tested>`: <Tested | Test failed, Bugs #<id>, … | Test failed, <n> findings | Test failed, open findings: <#<id> | finding no. <n>>, …>
- **Criteria checked**: <n>/<n>
- **UX/UI items checked**: <n>/<n> | none
- **Beyond the criteria**: <what the test tried past them, each contrived case that failed with what happened> | nothing
- **Not tested**: <each criterion or case not tested, and why> | nothing
```

## Findings comment

Strict, in the project's language with its labels per `shared/language.md`, one per test of a standalone Bug that finds anything, its findings most severe first; the developer works through it:

```markdown
**Findings** — test · `<sha tested>`

**Route** <known, when every finding is plain | open: <the causes to find>>

#### 1. <the symptom, as a Bug's subject>
<the sections Starting point, Steps, Actual result, Expected result (with its source), Impact, and Additional information of `acam-backlog:bug`'s template, as ##### headings>
```
