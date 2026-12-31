---
name: review-story
description: Run the change review of a branch for one user story, or one standalone Bug, against the item and the project's coding practice, confirm its tests are green, and file its findings in the project's backlog tracker (OpenProject, Azure DevOps, Gitea, GitHub, or files in the repo), in the project's language. Use whenever the user asks to review, check, or audit a branch, its changes, or the work of a coding session for a story or Bug of the backlog. It is the review phase of acam-backlog:deliver-story, loaded by its story-reviewer agent.
argument-hint: "<branch> [story or Bug id] [previous review Bug id or sha]"
---

# Review story

Review a branch's whole change for one item and file every finding left together in the tracker. The item is a user story, or a **standalone Bug**: a Bug whose `PARENT` is no `User story`. This skill reads the review's inputs from the tracker and files its outcome there; how to review follows the coding practice in context.

## Hard rules

- **Inputs: the branch to review and the developed item**, plus the previous review when there is one. A missing branch or item: read `${CLAUDE_PLUGIN_ROOT}/shared/inputs.md` and resolve it before anything else.
- **The review fixes a finding itself only when the fix calls for no test change or addition**, is a few lines with an evident cause in code it already read, needs no decision, and leaves every test suite of the project green. Such a fix is no finding and needs no new round: the review can end with no findings at the commit that holds it, and the test checks it. Every other change to code, a test, a config, or a build file is a finding for a developer, and the review undoes any it made.
- **One review, one filing**, holding every finding left after the review's fixes, made without asking for approval: on a story, one Bug under it; on a standalone Bug, one `**Findings**` comment on it, never a new Bug. Naming the item for the review is the user's approval for that filing in any status, and for committing and pushing the review's fixes when the project's git rule allows. A defect linked to the item (Ownership in the backlog rules) is a finding of this filing (`Rule`: linked defect), wherever its cause is and even when it is the only one; the previous rule says when the review fixes it instead. An unlinked one gets its own Bug with no parent and is no finding. No finding left and green tests: nothing filed, say so in chat. The format is Findings format below, not `acam-backlog:bug`'s one-divergence format, and it needs no interview.
- Every finding cites the rule it breaks with its source, the item criterion it contradicts, or, for a defect outside both, the evidence that shows it.

## Procedure

1. **Inputs** — resolve them (Hard rules). Run `git fetch --prune origin`; the ref is the local `<branch>` when it exists, else `origin/<branch>`. `<base>` is the `Base` sha the task message gives (a branch shared by several Bugs, or the integration branch itself); without one, find it with `${CLAUDE_PLUGIN_ROOT}/shared/integration-branch.md`.
2. **Item** — run `python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" show <id>` (a command stopping on `.claude/backlog.json`, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`): project identifier, type, status, parent, description, comments, children. Collect:
   - the criteria: a story's `Expected functionality`, `Acceptance criteria`, and Tasks with their `To do`; a standalone Bug's `Expected result` reached from its `Starting point` and `Steps`, and its findings; on both, the work the `**Delivered**` comments list under `Added`, which belongs to the item;
   - the item's last `**Green suite**` comment: the developer's test result at its sha;
   - on a re-review: the previous review's sha (the given one, or the review Bug's `<sha HEAD>` from its Source line) and its findings (its Bug, or its `**Findings**` comment), and on a standalone Bug the findings its `**Delivered**` comments answer `dismissed`, with their reasons.
3. **Review** — run a change review of `<branch>` against `<base>` (a re-review: since the previous review's sha) by the coding practice in context, giving it what step 2 collected. With a given `Base`, the change is the commits since it whose message names the item (`(#<id>)`); the others belong to other items:
   - the criteria the change answers to: behavior contradicting a story's criterion or a standalone Bug's `Expected result`, code beyond the item and its Tasks and Bugs, and a Task's written how or design direction not followed with no reason in its `**Delivered**` comment are findings; on a story, a criterion the change leaves untouched is left to the other Task that may cover it;
   - on a re-review, the previous findings and the reasons of the dismissed ones: one not fixed, or dismissed for a reason that doesn't hold in the code, is a finding again;
   - the `**Green suite**` as the test result vouched for at its sha; a failed build, or a red, flaky (both fails and passes on the same commit), or skipped test at the reviewed HEAD, whatever code it covers, is a finding;
   - the commit message of its fixes: `Review: <what is fixed> (#<item id>)`, a code fix naming the feature where the app shows it, since the tester aims from this message (`Review` per `${CLAUDE_PLUGIN_ROOT}/shared/language.md`, the rest in the project's language), committed and pushed when the git rule allows. Every later `<sha HEAD>` is the HEAD after that commit.
4. **File** — none left and tests green: report that in chat, with each fix. Otherwise, in Findings format, most severe first:
   - story: write `<scratchpad>/review-bug.json`, run `python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" create bug <scratchpad>/review-bug.json`, and give the user the Bug's subject, URL, one line per finding, and one per fix;
   - standalone Bug: write `<scratchpad>/findings.md`, run `python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" comment <bug id> <scratchpad>/findings.md`, and give the user the Bug's URL, one line per finding, and one per fix.

## Findings format

Strict. All text in the project's language, labels and markers per `shared/language.md`; code, paths, commands, and quoted messages verbatim. On a story, `review-bug.json`, with the story id from step 2:

```json
{"parent": <story id>, "confirmed": true, "priority": "<the gravest finding's, by acam-backlog:bug, Priority>", "subject": "Code review of branch <branch>: <n> findings", "description": "..."}
```

Its description, and on a standalone Bug the whole of `findings.md`, in CommonMark. It opens with one of the two first lines below: `**Source**` on a story, `**Findings**` on a standalone Bug:

```markdown
**Source** code review — story #<id>, branch `<branch>` (`<sha HEAD>`), base: `<base>` (`<sha merge-base>`); uncommitted changes included: <yes | no>; re-review since `<sha>` (#<id> when the previous review has a Bug; re-review only)
**Findings** — code review · `<sha HEAD>` — branch `<branch>`, base: `<base>` (`<sha merge-base>`); uncommitted changes included: <yes | no>; re-review since `<sha>` (re-review only)

**Route** <known | open: <…>>

### Starting point
<n> commits, <n> files changed. Tests: `<command>` — <n> passed, <n> failed, <n> skipped (the developer's green suite at `<sha>`, when the review took its counts). Fixed in the review: <n> (`<sha>`) | none.

### Findings

#### 1. <short title of the finding>
- **Rule**: <the rule and its source (skill and section, `CLAUDE.md`, convention) | story #<id> criterion | Bug #<id> expected result | Task #<id> design direction | linked defect: <its link to the item> | obvious defect>
- **Location**: `<path>:<line>` (commit `<sha>` | uncommitted)
- **Actual result**: <what the code does, with the input that shows it, or the failing test's output>
- **Expected result**: <what it must do> *Source: <rule, documentation, story criterion, Bug's expected result>*
- **Impact**: <who or what is affected, severity>
- **Cause**: <why the code does it, `path:line`> | unknown: <what was checked>
- **Suggested fix**: <what to change, where, and the test that pins it> | none: <what is left to find>
```

`Route` picks the developer: `known` when every finding has its `Cause` and `Suggested fix`; `open: <the findings concerned and what is left to find>` when one lacks either, or comes back unfixed or wrongly fixed from the previous review. Its word comes first on its line, since `state` reads it. A suggested fix is a lead: the developer checks it against the code, and may dismiss a finding the code disproves.
