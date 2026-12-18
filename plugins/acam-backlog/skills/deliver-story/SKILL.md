---
name: deliver-story
description: "Deliver a user story, or a standalone Bug, of a dev project end to end, unattended: plan it, then loop agents that develop, review, and test it until it is Tested, resuming from its state in the tracker (OpenProject, Azure DevOps, Gitea, GitHub, or files in the repo) and git. Use whenever the user asks to develop, deliver, implement, build, code, fix, or work on a story or a Bug (\"develop story #48\", \"deliver #48\", \"fix bug #90\"), run the full pipeline on it, plan it, or resume a delivery."
argument-hint: <story or Bug id>
---

# Deliver story

Take one item from untouched to Tested with as little of the user as possible: plan it in one session, where they can answer, then deliver it from a fresh session that runs one fresh agent per phase (develop, review, test) and loops until the test passes and every finding is closed. The test runs only on a branch whose last review found nothing (`review: no findings`), since code a review sends back changes before it ships and its test would be redone. The item is a user story, or a **standalone Bug**: a Bug whose parent is no `User story` (`PARENT none` or an Epic). A standalone Bug is its own unit of work: nothing is created under it, and every finding on it is a `**Findings**` comment on it, which the next development handles.

## Hard rules

- **Input: the item's id.** Missing, or neither a `User story` nor a `Bug`: ask the user for it before anything else. A Bug under a `User story`: tell the user and deliver that story, which develops the Bug as one of its children.
- **This session orchestrates; agents do the work.** Each phase runs in a new background agent: `acam-backlog:story-developer`, `acam-backlog:story-reviewer`, `acam-backlog:story-tester`. Never develop, review, or test here; never run two agents at once (they share the checkout).
- **Every decision comes from state** (Next step), never from memory of earlier turns, so a stopped run resumes by running this skill again.
- **Planning and delivery run in separate sessions.** A run that interviewed the user in Plan stops after it (Plan's last step); they start delivery in a fresh session, since every orchestrator turn re-reads the whole session and the interview would ride along in all of them.
- **Fix rounds are capped**: 3, plus the rounds the user grants (Escalate). A round starts each time the developer runs after a finished review or test, since it then works on their findings (Bugs, or a standalone Bug's `**Findings**`). Every loop passes through Develop, so the cap bounds every run; only the user raises it, by a set number of rounds.
- **The user is needed only for** a planning question, an escalation (Escalate), a preflight failure, or the interview of an item filed from an agent's `NOTE`. Everything else is decided here or by the agents. Once the first agent has started, every question to them is preceded by a notification (Notify) when the project configures one.
- **Starting this skill approves**: the status moves the agents' skills make, with the dates and Epic closing `status` applies (Dates in `${CLAUDE_PLUGIN_ROOT}/scripts/backlog/delivery.py`), setting an interrupted In testing item back to Developed, the phase and `**Findings**` comments below, and the notifications (Notify), sent directly through the project's notifier.
- The item is never moved to Closed.
- **Every run keeps a log** (Run log), created right after the item's id is known; a run that misbehaved is diagnosed from its log first. Never log a secret (token, password, `.env` value).

## Tracker state

The commands act on the project of `.claude/backlog.json`; one stopping on that file, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" state <id>                         # compact: status, PARENT, LAST_DELIVERY, LAST_REVIEW, ROUND_LIMIT, OPEN_FINDINGS, HOLD, children (On hold: ANSWERED/WAITING)
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" show <id>                          # full text, only when a step needs it (Plan, Escalate)
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" comment <id> <scratchpad>/delivery-<n>.md   # a new name per comment; agents share the scratchpad and post its comment.md
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" status <id> "<status>"
```

`OPEN_FINDINGS`: the `**Findings**` comments posted on the item since its developer's last `**Delivered**` comment. `HOLD`: the item's own On hold, `ANSWERED` when a comment follows its `**Waiting**`.

After each agent, comment on the item: `**Delivery** — round <n> · <development | review | test>: <result> (`<sha>`)`, result being `done`, `partial` (`PARTIAL`, the rest handed over), `no findings`, `Bug #<id>`, `Bugs #<id>, …`, `<n> findings`, or `blocked`: <reason>, followed by ` · fixed in review: <n>` when a review's `FIXED` line has any, and ` · filed: #<id>, …` when its `FILED` line lists any. A step's round is `LAST_DELIVERY`'s round (1 when there is none), plus one for a Develop when that comment is a review or a test with any result but `blocked`. These comments are the run's memory, written with the markers and results of `${CLAUDE_PLUGIN_ROOT}/shared/language.md`, which `state` matches.

When the user grants fix rounds, comment `**Delivery** — extension: +<k> rounds`; `state` adds them to `ROUND_LIMIT` and keeps them out of `LAST_DELIVERY`.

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

Read the item with `state`, and its branch (a local or `origin` branch whose name clearly marks the item's id: `feature/48-…`, `bugfix/90-…`, `story-48`). Open child: any status but Developed, In testing, Tested, Closed, Rejected. Take the first row that matches:

| State | Step |
|---|---|
| Item Closed, Rejected, or Tested, or On hold with no `HOLD` line (held by the user) | Stop; report its status (Tested: Finish) |
| Item On hold, `HOLD WAITING` | Escalate |
| Item On hold, `HOLD ANSWERED` | `status <id> "In progress"`, then Develop |
| No branch | Plan: read `${CLAUDE_SKILL_DIR}/plan.md` and follow it |
| Item In testing (a test was interrupted) | `status <id> "Developed"`, then Test |
| A child On hold and `WAITING` | Escalate |
| An open child, or `OPEN_FINDINGS` above 0 | Develop |
| Item in a free status (`${CLAUDE_PLUGIN_ROOT}/shared/config.md`), or In progress (a development stopped before its push) | Develop |
| Item Test failed (its findings were settled outside a development) | `status <id> "Developed"`, then Next step |
| Item Developed, `LAST_REVIEW` a `review: no findings` at the branch's current HEAD | Test |
| Item Developed | Review |
| Anything else | Escalate |

After each step, return here.

### Develop, Review, Test

A Develop whose round would exceed `ROUND_LIMIT`: Escalate instead, asking whether to grant more fix rounds. Otherwise start the agent with the `Agent` tool, `run_in_background: true`, and wait for its notification. Task message, all on one line each, `<Item>` being `Story` or `Bug`:

| Step | `subagent_type` | Task message |
|---|---|---|
| Develop | `acam-backlog:story-developer` | `<Item> #<id>, branch <branch>, project <identifier>, repo <absolute repo path>, log <log>, tool <absolute path of run_log.py>.` |
| Review | `acam-backlog:story-reviewer` | the same, plus, when `LAST_REVIEW` exists, its outcome: `Previous review: Bug #<id>.`, `Previous review: findings at <sha>.`, or `Previous review: no findings at <sha>.` |
| Test | `acam-backlog:story-tester` | the same as Develop |

Read its `RESULT` block. Each `NOTE` naming missing work, a limit, or a defect that its `FILED` line doesn't cover: file it now (Ownership in the backlog rules); work the item needs is a Task under a story, or, on a standalone Bug, a comment `**Findings** — delivery · `<sha>`` with one `#### <n>. <title>` block per point, stating what is missing and its source. Comment on the item (Tracker state), then:

- Develop `DONE` → Next step; open work the developer had still left (a child, or a `**Findings**` comment posted before it started): Escalate. `PARTIAL` → Next step. `BLOCKED` → Escalate.
- Review or Test `DONE`/`BUGS` → Next step; the next development is a new round (Hard rules). `BLOCKED` → Escalate.
- No `RESULT` block (the agent died or hit its limit): start the same step once more; a second failure: Escalate.
- The agent can't start (the `Agent` call is denied): Escalate.

## Escalate

1. Notify (Notify) with the item, the reason, and the question or the item to look at.
2. Stop and tell the user in chat what is needed, with the log's path. For the fix-round cap, ask with `AskUserQuestion`: continue with +1, +2, or +3 rounds (or their own number), or stop here.
3. Act on their answer:
   - More rounds: post the extension comment (Tracker state), then Next step.
   - Stop: the run ends; the item keeps its status and open findings. A later run of this skill asks again.
   - Any other answer (in chat or as a comment in the tracker on the item concerned): an answer given in chat is posted as that comment (or as a comment on the item), so the next agent reads it; then Next step.

## Finish

Notify with the outcome, then report in chat: each round (phase, result, Bugs or findings, fixes made in review), the Tasks and Bugs closed (a standalone Bug: the findings handled), the items filed along the way (Tasks under the story, Bugs left for the user to triage), the UX/UI choices the developers made where neither the direction nor the reference settled them (their `HYPOTHESES`, or after a resume the `UX/UI hypotheses` lines of the `**Delivered**` comments), the hypotheses the tester assumed (its `HYPOTHESES`, or after a resume the findings whose source is `Hypothesis`), its `CHECKS` line, and the item's status. Every hypothesis is for the user to confirm or reject. End with the log's path, and ask them to run `/clear` before their next request, so it starts from a small context.

## Notify

Sent before each question to the user once the first agent has started (an escalation, an item's interview, any `AskUserQuestion`), and at Finish. Plan and Preflight ask in chat only, since they are at the terminal then.

Write the text to a new `<scratchpad>/notify-<n>.txt`, in the project's language: `[<identifier>] <Story | Bug> #<id> « <subject> » — <finished: Tested | needs you: <reason>>`, then the item's URL on its own line. `<subject>` is the item's subject, read from `show <id>`'s second line (`state` omits it). Send it with `python "${CLAUDE_PLUGIN_ROOT}/scripts/notify.py" send <scratchpad>/notify-<n>.txt`, which runs the project's notifier (`notify` in `.claude/backlog.json`, `${CLAUDE_PLUGIN_ROOT}/shared/config.md`): `SENT` and the notifier's output, or `NOTIFY none` when there is none, the chat report being the notification then.

A notification that fails (`NOTIFY FAILED`, or the shell itself is blocked, e.g. the auto mode classifier gives no verdict) is never dropped, since the user learns of a stop only through it:

1. Retry it once.
2. Still failing: tell the user in chat that it failed and why, and keep it pending.
3. Send it as the first command of the next turn where the shell works, before any other step, and log its output.
