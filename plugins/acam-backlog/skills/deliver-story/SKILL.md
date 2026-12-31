---
name: deliver-story
description: "Deliver a user story, or a standalone Bug, of a dev project end to end, unattended: plan it, then loop agents that develop, review, and test it until it is Tested, resuming from its state in the tracker (OpenProject, Azure DevOps, Gitea, GitHub, or files in the repo) and git. Use whenever the user asks to develop, deliver, implement, build, code, fix, or work on a story or a Bug (\"develop story #48\", \"deliver #48\", \"fix bug #90\"), to develop the next item of the backlog (\"develop the next story\", \"continue the backlog\"), run the full pipeline on it, plan it, or resume a delivery."
argument-hint: "[story or Bug id; the backlog's first item by default]"
---

# Deliver story

Take one item from untouched to Tested with as little of the user as possible: plan it with agents whose questions you put to the user, then run one fresh agent per phase (develop, review, test) and loop until the test passes and every finding is closed. The test runs only on a branch whose last review found nothing (`review: no findings`), since code a review sends back changes before it ships and its test would be redone. The item is a user story, or a **standalone Bug**: a Bug whose parent is no `User story` (`PARENT none` or an Epic). A standalone Bug is its own unit of work: nothing is created under it, and every finding on it is a `**Findings**` comment on it, which the next development handles.

## Hard rules

- **Input: the item's id**; without one, the backlog's first item (Default item). Neither a `User story` nor a `Bug`: ask the user for another before anything else. A Bug under a `User story`: tell the user and deliver that story, which develops the Bug as one of its children.
- **This session orchestrates; agents do the work**, each on the model and effort its definition sets: `acam-backlog:story-ux-designer`, `acam-backlog:story-architect`, and `acam-backlog:story-planner` in Plan (the planner also in Missing routes), then a new background agent per phase, `acam-backlog:story-developer` or `acam-backlog:story-senior-developer`, `acam-backlog:story-reviewer`, `acam-backlog:story-tester`. Never plan, develop, review, or test here, so this session stays small; never run two agents at once (they share the checkout).
- **Every decision comes from state** (Next step), never from memory of earlier turns, so a stopped run resumes by running this skill again.
- **The user is needed only for** a planning question, an escalation (Escalate), a preflight failure, or the interview of an item filed from an agent's `NOTE`. Everything else is decided here or by the agents. Once the first developer has started, every question to them is preceded by a notification (Notify) when the project configures one.
- **Starting this skill approves**: the status moves the agents' skills make, with the dates and Epic closing `status` applies (Dates in `${CLAUDE_PLUGIN_ROOT}/scripts/backlog/delivery.py`), setting an interrupted In testing item back to Developed, the phase and `**Findings**` comments below, filing or moving under the story what is linked to it, and the notifications (Notify), sent directly through the project's notifier.
- The item is never moved to Closed.
- **Every run keeps a log** (Run log), created right after the item's id is known; a run that misbehaved is diagnosed from its log first. Never log a secret (token, password, `.env` value).

## Default item

The user gave no id: run `next` (Tracker state). The backlog's order is the user's, so its first item is taken as it is, story or Bug, whatever its priority.

- `NEXT` alone: deliver that item; tell the user which one in one line, and go on.
- `STARTED` lines: ask with `AskUserQuestion` whether to resume one of them (recommended) or start `NEXT`. An item On hold is offered with its status.
- `WAITS FOR` lines: `NEXT` depends on an item not delivered yet. Ask whether to deliver that prerequisite first (recommended), `FIRST READY`, or `NEXT` anyway.
- `NOT IN THE ORDER` lines: items the board's backlog column lacks; name them to the user, since none of them can come first.
- `NEXT none`: the backlog has nothing to start; report it and stop.

One run delivers one item.

## Tracker state

The commands act on the project of `.claude/backlog.json`; one stopping on that file, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" next                               # no id given: the items already started, then the backlog's first item
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" state <id>                         # compact: status, PARENT, LAST_DELIVERY, LAST_REVIEW, OPEN_FINDINGS, HOLD, NEXT, children (On hold: ANSWERED/WAITING)
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" show <id>                          # full text, only when a step needs it (Plan, Escalate)
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" comment <id> <scratchpad>/delivery-<n>.md   # a new name per comment; agents share the scratchpad and post its comment.md
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" status <id> "<status>"
```

`OPEN_FINDINGS`: the `**Findings**` comments posted on the item since its developer's last `**Delivered**` comment. `HOLD`: the item's own On hold, `ANSWERED` when a comment follows its `**Waiting**`. `NEXT #<id> ROUTE <known | open | none>`: the work item to develop next and its route (`acam-backlog:task`, Route), `none` on a Task that states none; the line is absent when no work item is open.

After each development, review, and test agent, comment on the item: `**Delivery** — round <n> · <development | review | test>: <result> (`<sha>`)`, result being `done`, `partial` (`PARTIAL`, the rest handed over), `no findings`, `Bug #<id>`, `Bugs #<id>, …`, `<n> findings`, or `blocked`: <reason>, followed by ` · fixed in review: <n>` when a review's `FIXED` line has any, and ` · filed: #<id>, …` when its `FILED` line lists any. A step's round is `LAST_DELIVERY`'s round (1 when there is none), plus one for a Develop when that comment is a review or a test with any result but `blocked`. These comments are the run's memory, written with the markers and results of `${CLAUDE_PLUGIN_ROOT}/shared/language.md`, which `state` matches.

## Run log

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/run_log.py" new <identifier> <id>                    # prints <log>, outside the repo
python "${CLAUDE_PLUGIN_ROOT}/scripts/run_log.py" add <log> orchestrator "<text>"   # or @<file> for multi-line text
python "${CLAUDE_PLUGIN_ROOT}/scripts/run_log.py" list <identifier> <id>                   # the item's earlier runs
```

Log as `orchestrator`, one `add` per step, chained in the same Bash call as the step's commands, covering:

- each preflight check and its result;
- each Next step: the state read (item status, open findings, open and closed children, branch, last `**Delivery**` comment) and the row chosen;
- each agent: its type, task message, and agent id at start; its whole final message at the end;
- each status change, comment, branch, Task creation, and notification (with `notify.py`'s output);
- each escalation and the user's answer;
- each failed command, with the end of its output.

## Preflight

Once per run, before any change. A failure: tell the user and stop.

- The repo: the git repo holding the project's code. When the root `CLAUDE.md` names several code bases: sharing one repo, its root, and the item may change any of them; each in its own repo, the one the user picks for this item (ask once). Its git rule allows committing (pushing is optional).
- The repo's working tree, read live (`git status --porcelain`, `git branch --show-current`), is clean, or checked out on the item's branch.
- `python "${CLAUDE_PLUGIN_ROOT}/scripts/notify.py" check`: `NOTIFY none` means no notifier, so tell the user once that questions and the outcome reach them in chat only.
- Tell the user once: leave this checkout alone until the run ends, and keep the session in auto mode (or with an allowlist for the build, test, git, and `python` commands), since a permission prompt stalls an agent until answered.

## Next step

Read the item with `state`, and its branch (a local or `origin` branch whose name clearly marks the item's id: `feature/48-…`, `bugfix/90-…`, `story-48`). A branch whose every commit `<base>` (`${CLAUDE_PLUGIN_ROOT}/shared/integration-branch.md`) already holds, as a reopened story's, is first brought up to it: check it out, `git merge --ff-only <base>`, and push it when the git rule allows. Open child: any status but Developed, In testing, Tested, Closed, Rejected. Take the first row that matches:

| State | Step |
|---|---|
| Item Tested, with an open child or `OPEN_FINDINGS` above 0 (filed after its test) | `status <id> "Test failed"`, then Next step |
| Item Closed, Rejected, or Tested, or On hold with no `HOLD` line (held by the user) | Stop; report its status (Tested: Finish) |
| Item On hold, `HOLD WAITING` | Escalate |
| Item On hold, `HOLD ANSWERED` | `status <id> "In progress"`, then Develop |
| No branch | Plan: read `${CLAUDE_SKILL_DIR}/plan.md` and follow it |
| Item In testing (a test was interrupted) | `status <id> "Developed"`, then Test |
| A child On hold and `WAITING` | Escalate |
| `NEXT` with `ROUTE none` | Missing routes: read `${CLAUDE_SKILL_DIR}/plan.md`, section Missing routes, and follow it |
| An open child, or `OPEN_FINDINGS` above 0 | Develop |
| Item in a free status (`${CLAUDE_PLUGIN_ROOT}/shared/config.md`), or In progress (a development stopped before its push) | Develop |
| Item Test failed (its findings were settled outside a development) | `status <id> "Developed"`, then Next step |
| Item Developed, `LAST_REVIEW` a `review: no findings` at the branch's current HEAD | Test |
| Item Developed | Review |
| Anything else | Escalate |

After each step, return here.

### Shared branch

`acam-backlog:fix-bugs` delivers its standalone Bugs one after the other on one branch, a Bug branch or the integration branch, and names it. For such a Bug, everything in this skill holds except:

- **Branch**: `<branch>` is that branch, whatever its name, so the row "No branch" never matches and it is never fast-forwarded here. fix-bugs ran Preflight and checked the Bug.
- **Base**: the change of one Bug starts at the parent of its first commit. Add `Base: <sha>.` to the Review and Test task messages, `<sha>` being the output of:
  ```bash
  git rev-parse "$(git log --reverse --format=%H --fixed-strings --grep="(#<id>)" <branch> | head -1)^"
  ```
  An error (no commit names the Bug): Escalate.
- **Escalate**: follow fix-bugs, section Blocked Bug, instead.
- **Finish**: no notification and no `/clear`; return to fix-bugs with what Finish reports.

### Develop, Review, Test

Start the agent with the `Agent` tool, `run_in_background: true`, no `model`, and wait for its notification. Task message, all on one line each, `<Item>` being `Story` or `Bug`:

| Step | `subagent_type` | Task message |
|---|---|---|
| Develop, `NEXT` with `ROUTE known`, or no `NEXT` | `acam-backlog:story-developer` | `<Item> #<id>, branch <branch>, project <identifier>, repo <absolute repo path>, log <log>, tool <absolute path of run_log.py>.` |
| Develop, `NEXT` with `ROUTE open` | `acam-backlog:story-senior-developer` | the same |
| Review | `acam-backlog:story-reviewer` | the same, plus, when `LAST_REVIEW` exists, its outcome: `Previous review: Bug #<id>.`, `Previous review: findings at <sha>.`, or `Previous review: no findings at <sha>.` |
| Test | `acam-backlog:story-tester` | the same as Develop |

Read its `RESULT` block. Each `NOTE` naming missing work, a limit, or a defect that no line of the report shows filed: file it now by Ownership in the backlog rules, whatever the item's status and even when the agent calls it an edge case. Linked to the item: a Task or Bug under the story, or, on a standalone Bug, a comment `**Findings** — delivery · `<sha>`` with one `#### <n>. <title>` block per point, stating what is missing or wrong and its source. Unlinked: a Bug with no parent. Then check each Bug with no parent the agent's `FILED` line lists: one that its own text shows linked to the item is moved under the story (`acam-backlog:backlog`), or posted as a `**Findings**` comment on the standalone Bug. Comment on the item (Tracker state), then:

- Develop `DONE` → Next step; open work the developer had still left (a child, or a `**Findings**` comment posted before it started): Escalate. `PARTIAL` → Next step; two in a row that closed and rejected nothing: Escalate. `BLOCKED` → Escalate.
- Review or Test `DONE`/`BUGS` → Next step; the next development is a new round (Tracker state). `BLOCKED` → Escalate.
- No `RESULT` block (the agent died or hit its limit): start the same step once more; a second failure: Escalate.
- The agent can't start (the `Agent` call is denied): Escalate.

## Escalate

1. Notify (Notify) with the item, the reason, and the question or the item to look at.
2. Stop and tell the user in chat what is needed, with the log's path.
3. Act on their answer:
   - Stop: the run ends; the item keeps its status and open findings. A later run of this skill asks again.
   - Any other answer (in chat or as a comment in the tracker on the item concerned): an answer given in chat is posted as that comment (or as a comment on the item), so the next agent reads it; then Next step.

## Finish

Notify with the outcome, then report in chat: each round (phase, result, Bugs or findings, fixes made in review), the Tasks and Bugs closed (a standalone Bug: the findings handled), the items filed along the way (Tasks and Bugs under the story; each unlinked Bug left for the user to triage, with why it is unlinked), the UX/UI choices the developers made where neither the direction nor the reference settled them (their `HYPOTHESES`, or after a resume the `UX/UI hypotheses` lines of the `**Delivered**` comments), the hypotheses the tester assumed (its `HYPOTHESES`, or after a resume the findings whose source is `Hypothesis`), its `CHECKS` line, and the item's status. Every hypothesis is for the user to confirm or reject. End with the log's path, and ask them to run `/clear` before their next request, so it starts from a small context.

## Notify

Sent before each question to the user once the first developer has started (an escalation, an item's interview, any `AskUserQuestion`), and at Finish. Plan and Preflight ask in chat only, since they are at the terminal then.

Write the text to a new `<scratchpad>/notify-<n>.txt`, in the project's language: `[<identifier>] <Story | Bug> #<id> « <subject> » — <finished: Tested | needs you: <reason>>`, then the item's URL on its own line. `<subject>` is the item's subject, read from `show <id>`'s second line (`state` omits it). Send it with `python "${CLAUDE_PLUGIN_ROOT}/scripts/notify.py" send <scratchpad>/notify-<n>.txt`, which runs the project's notifier (`notify` in `.claude/backlog.json`, `${CLAUDE_PLUGIN_ROOT}/shared/config.md`): `SENT` and the notifier's output, or `NOTIFY none` when there is none, the chat report being the notification then.

A notification that fails (`NOTIFY FAILED`, or the shell itself is blocked, e.g. the auto mode classifier gives no verdict) is never dropped, since the user learns of a stop only through it:

1. Retry it once.
2. Still failing: tell the user in chat that it failed and why, and keep it pending.
3. Send it as the first command of the next turn where the shell works, before any other step, and log its output.
