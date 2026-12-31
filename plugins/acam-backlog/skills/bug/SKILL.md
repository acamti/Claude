---
name: bug
description: Write Bugs in the project's backlog tracker (OpenProject, Azure DevOps, Gitea, GitHub, or files in the repo) in this skill's format, in the project's language — starting point, steps, actual and expected outcome — from a functional test, a code review, a report, or design debt (code whose shape makes the next changes costly or risky), interviewing the user until the bug is reproducible and the divergence is clear. Use whenever reporting, logging, filing, writing, or reviewing a single bug, defect, or piece of technical or design debt, in any project with a backlog.
---

# Bug

Write Bugs anyone can reproduce: a starting point, steps, the actual outcome, and the expected outcome that diverges from it. A Bug sits at the level of a user story and is split into Tasks with `acam-backlog:task`. A **design debt** Bug (Source `design debt`) uses the same template for a divergence in the code's shape: what the current design makes costly or risky, against the shape it should have, with the app's behavior unchanged. Read `${CLAUDE_SKILL_DIR}/example.md` before writing the first Bug of a session.

## Hard rules

- **All Bug content is in the project's language** (`${CLAUDE_PLUGIN_ROOT}/shared/language.md`): subject and description. Code, paths, commands, and quoted messages stay verbatim. The item's type stays `Bug`.
- **A Bug exists only when the actual and expected outcomes diverge.** An expected outcome needs a source or the user's confirmation; until it has one, it is a question for the user, and a new need is a user story (`acam-backlog:user-story`). Design debt is filed when it costs something concrete in a change the project makes or plans, and cites what it diverges from (an architecture rule or convention of the code base, an ADR, a design principle of the coding practice in context); a matter of taste is no Bug.
- **Interview until the Bug passes the Good-enough check**, unless the run is unattended (next rule). Go back to the user as many rounds as needed, with `AskUserQuestion` and 2–4 proposed answers (recommended first); write only what the user confirmed or a source backs.
- **An unattended run (`acam-backlog:deliver-story`'s agents) interviews nobody.** A crash, hang, data loss, unhandled error, or unclear error message is a Bug with source `expected behavior of any software`. Design debt cites the rule, convention, or ADR it diverges from. Any other expected outcome no source settles is the one a user would expect, with source `Hypothesis`: <what is assumed>, and the agent reports each hypothesis.
- **The Bug describes the divergence**, and the cause when the evidence shows it (`Additional information`). Its Tasks hold the correction. Design debt's `Expected result` states the target shape (which units, what each owns, what goes away), never the steps to reach it.
- One Bug = one divergence. Split a report showing several. A branch review is the exception: `acam-backlog:review-story` files all its findings in one Bug, in its own format.
- **Once the interview passes the Good-enough check, create the Bug in the tracker and place it in the backlog without asking for approval.** The user reviews and edits it there; the full text never goes in the chat.
- **A Bug goes under an Epic in a locked status (`${CLAUDE_PLUGIN_ROOT}/shared/config.md`) only with the user's approval**: `create` refuses it until the JSON has `"confirmed": true`. A Bug found while a story is delivered and linked to it (Ownership in the backlog rules) goes under that story instead, already approved; its version and parent come from the calling skill. On a standalone Bug they post their findings as a comment on it, in their own format. A Bug added under a Closed or Tested story reopens the story (`create` sets it to Test failed, and its Closed Epic to In progress), since only a story's delivery fixes its Bugs: say so when asking for the approval, and tell the user to deliver the story again. Changing an existing Bug goes through `acam-backlog:backlog`.

## Sources

| Section | Functional test | Code review | Design debt |
| --- | --- | --- | --- |
| Starting point | Environment, version or commit, data and state before the steps | The code base before the change: branch or commit, files involved | The current design at a commit: the units involved (`path:line`), what each owns, the decision behind it when one is recorded (ADR, convention) |
| Steps | User actions, numbered | The change: commit or PR, and the `path:line` locations of the faulty lines | A concrete change the project makes or plans (a story, a known next feature, a recurring kind of change), and what it requires in the current design, `path:line` by `path:line` |
| Actual result | What happens: screen, message, data | What the changed code does, with the input that shows it | The cost those steps show: units edited, knowledge duplicated, layers crossed, code untestable without a real dependency |
| Expected result | What should happen, and its source | What it should do or why it must differ, and its source | The target shape the same change would meet, the app's behavior unchanged, and its source |

Sources for the expected outcome: a story's acceptance criterion, a spec or doc, the language's or framework's documented behavior, a project convention or architecture rule (CLAUDE.md), an ADR, a design principle (design debt), or the user.

## Procedure

1. **Gather** evidence: reproduce it yourself when you can (run the steps, read the code, run a test; for design debt, locate every place the steps touch), and collect exact messages, logs, versions, commits. Find the related story or Epic (`context`, Tracker).
2. **Interview** the user about what the evidence leaves open, typically: the expected outcome and its source, the impact, how often it happens, the version and Epic to attach it to.
3. **Follow up** on every answer that is vague or contradicts the evidence, and on every Good-enough item still failing. Repeat until all pass.
4. **Create** it with the Bug template and its priority (Priority, Tracker), and give the user its subject, priority, and URL.
5. **Place** a standalone Bug in the backlog ranking, by the backlog ranking rules: read `${CLAUDE_PLUGIN_ROOT}/skills/prioritize-backlog/ranking.md` and follow its "Place a new item". A Bug under a story follows its story there.

## Good-enough check

- [ ] Someone with no context reaches the actual outcome from the `Starting point` and the `Steps` alone, or the Bug states how often it occurs and under which conditions.
- [ ] `Starting point` identifies the version or commit and the environment (design debt: the commit).
- [ ] `Actual result` is factual: what is observed, messages quoted verbatim (design debt: each cost at its `path:line`).
- [ ] `Expected result` is concrete, cites its source, and clearly diverges from `Actual result`.
- [ ] `Impact` names who is affected, how badly, and the workaround if any (design debt: what slows or breaks, and the risk if it is left).
- [ ] The priority follows Priority, and `Impact` states the severity and likelihood behind it.
- [ ] One divergence, with no proposed fix.
- [ ] `Route` follows Route.
- [ ] No open question remains, and every statement comes from evidence, a source, or the user.

## Priority

Every Bug gets its priority when it is created, from the harm it does and how likely someone using the app normally is to meet it. Its version, its parent, and the effort of its fix play no part.

| Priority | Bug |
| --- | --- |
| Immediate | Data loss or corruption, a security hole, or an unusable app, met in normal use |
| High | A capability broken with no workaround, or one of Immediate's harms under rare conditions |
| Normal | A nuisance with an acceptable workaround, or a capability broken only under rare conditions |
| Low | Cosmetic, or an edge case unlikely to be met and with no serious harm |

- Design debt: Normal when it slows or endangers a change already planned, Low otherwise.
- A red or flaky test: the priority of the defect it shows, High while that is unknown.
- A Bug holding several findings (a code review's): the priority of its gravest one.
- Under a story, the priority orders the fixes; a Low Bug is still fixed before the story is Tested.

## Route

`Route` picks the developer who fixes the Bug (`acam-backlog:deliver-story`):

- **known**: the evidence shows the cause at its `path:line` and a single obvious correction, or the Bug is **plain**. Plain means all of these: it reproduces every time; it lies in what one screen, message, or output shows (a size, a spacing, a color, a text, a label, an order, a missing attribute); its `Expected result` gives the exact target (`44 px high`, the exact text); a wrong fix would be seen at once by running the `Steps`. Its developer finds the cause, and the route opens by itself when two attempts fail.
- **open**: `<what is left to find>`: everything else, including any Bug on data, timing, concurrency, security, or state kept between two actions, and one a previous fix failed to correct.

Between the two, `open`.

## Bug template

Description field (CommonMark), headings and labels per `shared/language.md`:

```markdown
**Source** <functional test | code review | report | design debt> — <version, commit, or branch; environment>

**Route** <known | open: <what is left to find>>

### Starting point
<…>

### Steps
1. <…>

### Actual result
<…>

### Expected result
<…>

*Source: <story #… criterion, documentation, convention, architecture rule, ADR, design principle, the user's decision>*

### Impact
<who is affected, severity, likelihood; workaround if any>

### Additional information
<logs, screenshots, related story or commit; the cause, `path:line`, when known; reproducibility: always / sometimes (frequency)>
```

`Route`'s word comes first on its line, since `state` reads it. Skip `Additional information` when empty. Subject: a short phrase naming the symptom (`Staging a hunk fails on a CRLF file`; design debt: the friction, `Each new file state edits three switches`).

## Tracker

The commands act on the project of `.claude/backlog.json`; one stopping on that file, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" context                            # versions, Epics with their stories and Bugs, to place the Bug
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" create bug <scratchpad>/bug.json   # creates the Bug
```

`bug.json`; `priority` is required: `Low`, `Normal`, `High`, or `Immediate`, in English whatever the project's language; `version` and `parent` (the Epic, or the story being delivered) only when the user or the calling skill chose them; `confirmed`: `true` when the user approved a locked Epic, and on a Bug that `acam-backlog:develop-story`, `acam-backlog:review-story`, or `acam-backlog:test-story` files under the story being delivered:

```json
{"subject": "...", "description": "...", "priority": "Normal", "version": "MVP", "parent": 12}
```

Running `create` twice duplicates the Bug.
