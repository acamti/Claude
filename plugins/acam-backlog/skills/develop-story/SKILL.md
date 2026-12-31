---
name: develop-story
description: Develop a user story's open Tasks and Bugs from the project's backlog tracker (OpenProject, Azure DevOps, Gitea, GitHub, or files in the repo), or a standalone Bug with its open findings, on a given branch, moving each work item through its statuses until the item is Developed. It is the development phase of acam-backlog:deliver-story, loaded by its story-developer agent; use it directly only when the user asks for the development phase alone (only develop, without review and test). Every other request to develop, implement, build, or fix a story or Bug uses acam-backlog:deliver-story.
argument-hint: <branch> [story or Bug id]
---

# Develop story

Deliver one item, built and tested, with a handoff comment for the tester, until the delivered work covers every acceptance criterion. This skill orchestrates the development through the tracker; how to write the code and its tests follows the coding practice in context. The item is a user story, worked through its open Tasks and Bugs, or a **standalone Bug** (one whose `PARENT` is no `User story`), worked as one unit: its divergence, then its open findings. A **work item** is one open child (Task or Bug), or a standalone Bug's own work.

## Hard rules

- **Inputs: the branch to work on and the item.** A missing branch or item: read `${CLAUDE_PLUGIN_ROOT}/shared/inputs.md` and resolve it before anything else.
- **Handing the rest over** (a deliver-story agent) is returning `PARTIAL` at step 4, never starting a subagent: deliver-story starts the fresh developer. It happens at step 4 when Hand-over says so, once this run has closed or rejected a work item, since a work item once started is always finished; the one exception is a route that turns out open (Route).
- **Naming the item is the user's approval** for, whatever their status:
  - a story: creating Tasks under it, commenting on its Tasks and Bugs, moving its Tasks and Bugs, and their Tasks, to In progress, Closed, On hold, or Rejected, and the story to In progress and Developed;
  - a standalone Bug: commenting on it, moving its existing Tasks as above, and the Bug to In progress, On hold, and Developed;
  - both: the start and finish dates `status` sets with each move, on the item's ancestors too, and closing an Epic it finishes (Dates in `${CLAUDE_PLUGIN_ROOT}/scripts/backlog/delivery.py`).
- **Work the item needs that nothing open holds is never left behind** (Ownership in the backlog rules): an edge case or error path left open, a criterion the split missed, a restructuring the change needs, a limit you would otherwise only mention in the report.
  - Story: it becomes a Task under the story the moment you notice it, written with `acam-backlog:task`'s template and created with `create task` (Tracker); it joins the order (step 3), and Hand-over decides whether this run or a later developer takes it.
  - Standalone Bug: nothing is created under it; build it in this run as part of the Bug, and list it under `Added` in its `**Delivered**` comment.
  - A side defect that rides along (Ownership): on a story, a Bug under the story the moment you notice it, written with `acam-backlog:bug`'s content and created with `create bug` (Tracker); it joins the order (step 3) like any open child, and Hand-over decides whether this run or a later developer takes it. A fix of a few minutes' effort is done now, in the work item at hand, and that Bug closed with it. On a standalone Bug, built as part of it and listed under `Added`. Any other work unrelated to the item is a Bug with no parent, for the user to triage.
- **Every red or flaky test belongs to the item**, whatever code it covers (Ownership): fixed at its cause in the work item that met it when it is in its scope or takes little effort, otherwise filed as a Bug under the story as a side defect is; never re-run until green, skipped, or filed for triage. Its fix needing a decision from the user: it is blocked.
- **Only an item with work left is developed**: its status is a free status, In progress, Developed, or Test failed, and it has open work (Tracker), or it has none while not yet Developed (an earlier run stopped before its push or at a context hand-back: step 2 continues at step 8). A Developed or Test failed item qualifies through open work, whoever added it. Otherwise stop before any change and report why.
- **The item is In progress while it is developed** (from the end of step 2), so the board shows the work, **and goes to Developed only when it is ready to be tested**: no open work, every acceptance criterion (a standalone Bug: its `Expected result`) covered, the whole suite green (step 8), and the branch pushed: HEAD equals `origin/<branch>` (step 9). Otherwise, a stopped run included, it stays In progress.
- **UX/UI: the interface is built as the item's `**UX/UI direction**` comment states it.** A case the direction leaves open follows the project's UX/UI reference (its doc on the doc map in `CLAUDE.md`). A case neither settles takes the option most consistent with the reference and goes on, so an interface choice never blocks the run: it is listed under `UX/UI hypotheses` in the work item's `**Delivered**` comment, for the user to confirm.
- **One work item at a time**: In progress before its first line of code, Closed only once its done check passes (step 6).
- **Blocked → On hold, comment, stop everything** and explain in chat; the work item put On hold is the blocked Task or Bug, or the standalone Bug itself. Blocked means it cannot be completed as written: a missing decision, a contradiction with the item or another work item, a dependency not delivered, a failure you cannot fix within its scope, a standalone Bug's divergence that no longer reproduces, an action needing the user (access, secret, approval the project's rules require).
- **Not needed → Rejected, comment, next one**, for a story's Task whose work is already delivered or adds nothing to any acceptance criterion, the comment naming what already delivers it, or a story's Bug whose divergence no longer reproduces, the comment giving the steps run and what was observed. An intermittent Bug (reproducibility `sometimes`) is never rejected for not reproducing: its cause is found in the code and fixed. A standalone Bug is never rejected; a finding on it that needs no change is answered `dismissed`: <reason> in the `**Delivered**` comment.
- Comments are in the project's language (`${CLAUDE_PLUGIN_ROOT}/shared/language.md`), state the reason in facts (`path:line`, command and output, the criterion), and say what would unblock it.
- **This run develops only**: `acam-backlog:review-story` and `acam-backlog:test-story` are never invoked; another process runs them.

## Tracker

The commands act on the project of `.claude/backlog.json`; one stopping on that file, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" show <id>                                     # description, parent, comments, children by id
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" state <id>                                    # NEXT: the work item to develop next and its route
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" status <id> "<status>" [<scratchpad>/comment.md]  # status and its dates, then comment
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" comment <id> <scratchpad>/comment.md              # comment only
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" create task <scratchpad>/tasks.json               # new Tasks under the story
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" create bug <scratchpad>/bug.json                  # a side defect's or red test's Bug under the story
```

`tasks.json`: `[{"parent": <story id>, "subject": "...", "description": "..."}]`. `bug.json`: `{"parent": <story id>, "confirmed": true, "subject": "...", "description": "..."}`.

Open work:

- an open child: any status but Developed, In testing, Tested, Closed, Rejected. One already In progress or On hold comes from an earlier run: resume it, except an On hold one whose comment's blocker still holds, which stops the run as blocked;
- a standalone Bug's own divergence, until its first `**Delivered**` comment;
- its open findings: each numbered finding of every `**Findings**` comment posted after its last `**Delivered**` comment, from the reviewer, the tester, or the orchestrator.

## Procedure

1. **Inputs** — resolve them (Hard rules). Run `git fetch --prune origin`. The working tree has uncommitted changes and `<branch>` is not checked out: stop and ask the user. Check out `<branch>` (tracking `origin/<branch>` when only the remote has it), and pull it when it has an upstream.
2. **Understand** — `show` the item and check it has work left (Hard rules), then `show` each open child and each open Bug's children. On a standalone Bug, read every comment after its last `**Delivered**`: the open findings and the user's answers. Read the item's `**Architecture**` and `**UX/UI direction**` comments, when it has them, and the project's `CLAUDE.md`. Know what each acceptance criterion (a standalone Bug: its `Expected result` and each finding's) needs and which work delivers it. Something unclear or contradictory: ask the user now, before any status changes.
   Then `status <item id> "In progress"` unless it already is, then go to step 3 (or step 8 on a resume with no open work).
3. **Order** — `state <item id>` names the next work item on its `NEXT` line, with its route: started ones first, then Tasks in the order they were created, then Bugs, each after its own Tasks. On a standalone Bug, after its open Tasks: its divergence, then its open findings in their order, all one work item. A Task or Bug created during the run joins this order, except one an open work item depends on: develop it next, whatever its route.
4. **Start** the next child, or hand the rest over when Hand-over says so. Handing the rest over (Hard rules): `git push -u origin <branch>` (a failure gets one retry, then stop as at step 9), and report (step 10) with the item In progress; a deliver-story agent returns `PARTIAL`. Otherwise: `status <id> "In progress"`; a standalone Bug's own work keeps the Bug In progress.
5. **Develop** it as its description says (Route), by the coding practice in context, its interface as the UX/UI rule says (Hard rules): a Task's `To do`; a Bug's divergence (a review Bug: each finding; a design debt Bug, Source `design debt`: the target shape of its `Expected result`, app behavior unchanged); a finding's `Expected result`, its `Suggested fix` being a lead to check against the code. A finding the code disproves is answered `dismissed`, with the evidence.
6. **Done check** — every `Done when` item holds (a Bug or a finding: its `Expected result` observed), and the tests covering what the work item changed pass. Commit as the project's git rule allows, message `<subject> (#<id>)`. A check you cannot make pass within its scope: it is blocked (Hard rules).
7. **Close** — write the handoff comment (Handoff comment) to `<scratchpad>/comment.md`, then `status <id> "Closed" <scratchpad>/comment.md`; a Bug whose Tasks are now all done closes the same way. A standalone Bug's own work: `comment <bug id> <scratchpad>/comment.md` once its divergence and every open finding are done, with no status change. Then step 4 for the next one; none left: step 8.
8. **Coverage** — `show` the item again: open work added during the run by anyone goes back to step 3, so the item is never Developed with work left. Then map each `Acceptance criteria` item (a standalone Bug: its `Expected result`) to the delivered work and its test, and run every test suite of the project. A red or flaky test (Hard rules): fix it, commit `<cause> (#<item id>)`, and run the whole suite again; one filed as a Bug instead goes back to step 3. A criterion nothing delivered: on a story, create its Task (Hard rules) and go back to step 4; on a standalone Bug, build it, then post a new `**Delivered**` comment for it.
9. **Push, then Developed** — `git push -u origin <branch>`; a failure gets one retry. Then `git fetch origin <branch>` and compare `git rev-parse HEAD` with `git rev-parse origin/<branch>`. Equal: write `<scratchpad>/comment.md` with the step 8 run that ended green, `**Green suite** — `<sha HEAD>`: `<command>` — <n> passed, <n> failed, <n> skipped` (one line per suite command, labels per `${CLAUDE_PLUGIN_ROOT}/shared/language.md`), then `status <item id> "Developed" <scratchpad>/comment.md`; the reviewer reuses that run instead of repeating it. The retry failed, or they differ: the item stays In progress; stop and report git's error verbatim (a deliver-story agent returns `BLOCKED` with it). A git rule forbidding the push: the item stays In progress, and the report lists the unpushed commits for the user to push.
10. **Report** in chat — each work item and its outcome (Closed, Rejected and why), on a standalone Bug each finding and its outcome, commits made and the push (or the uncommitted or unpushed changes the user must commit or push, when the git rule forbids it), the coverage map (not at a hand-back), each Task or Bug created during the run, each UX/UI hypothesis, and the item's status.

## Route

A work item's `Route` (`acam-backlog:task`) says whether its how is written. A deliver-story agent develops the route its definition gives and hands the other over, except the small `known` work items an agent on route `open` finishes itself (Hand-over); a run the user started develops both.

- **known**: follow the written how, in the description and its `**Route**` comment. A plain Bug or finding (`acam-backlog:bug`, Route) may state no cause: find it first. Where the code contradicts it, take the closest way that keeps what the other work items rely on, and give the departure with its reason in `**Delivered**`.
- **open**: the objective, the constraints, and what the other work items rely on are settled; find the way.

A `known` work item whose check still fails after two different attempts, or whose cause proves unknown, has an open route. A deliver-story agent on route `known` then:

1. restores the files this work item changed since the last commit (`git restore` those paths, and deletes the files it created), so the next developer starts clean;
2. writes `<scratchpad>/comment.md`, `**Route** open: <what was tried, what was observed, what is ruled out>`, and posts it with `comment <work item id> <scratchpad>/comment.md`, the work item staying In progress;
3. hands the rest over as at step 4, even with nothing closed yet.

## Hand-over

A developer cannot measure their context, so the work this run has done stands in for it. A fresh developer reads the skills, the item, and its code before their first change (about 90k tokens), while every turn re-reads the whole context; the points weigh one against the other.

**Points**: S = 1, M = 2, L = 4, from the work item's `Size` (`acam-backlog:task`). A work item with none (a Bug, a finding) counts M; a Task you create gets its `Size` from the Task template. Each work item closed in this run adds its points; a rejected one adds 1.

At step 4, once this run has closed or rejected a work item, take the first that matches:

1. **The next work item's route is not this agent's** (`NEXT`): hand the rest over. An agent on route `open` treats a `known` one as its own when it is an S, a Bug, or a finding, since a new developer would cost more than the work: go on to the next rules.
2. **6 points or more**: go on only when the points done plus those of every open work item stay within 8; otherwise hand the rest over.
3. **The next work item is an L**: hand the rest over.
4. Otherwise go on.

## Handoff comment

Strict, in the project's language with its labels per `shared/language.md`, posted on every Task and Bug closed and on a standalone Bug at step 7; the tester reads it to aim its test. The last two lines appear on a standalone Bug only:

```markdown
**Delivered** — `<sha>`
- **Done**: <what was built, key files; each departure from the Task's written how, with its reason>
- **Automated tests**: <scenarios covered, test files>
- **Checked in the app**: <what was driven, platform> | none: <reason>
- **Not covered**: <each case seen and left, with the Task or Bug created for it> | nothing
- **UX/UI hypotheses**: <each interface choice neither the direction nor the reference settled: the case, the option taken, the reference rule it follows most closely> | none
- **Findings**: <each open finding (source, `<sha>`, no.): fixed | dismissed: <reason>> | none
- **Added**: <each piece of work the Bug required that no finding named> | nothing
```

## Stopping on a blocked one

1. Write `<scratchpad>/comment.md`: `**Waiting** — <reason>` then what would unblock it.
2. `status <id> "On hold" <scratchpad>/comment.md`.
3. Leave the code as it is (no revert, no commit of the partial work) and stop: report in chat the blocked work item, the reason, what is done so far, and what remains.

A rejection is the same with `**Rejected** — <reason>` and `"Rejected"`, then continue at step 4.
