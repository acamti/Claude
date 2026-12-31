---
name: task
description: Split a user story or Bug of the project's backlog tracker (OpenProject, Azure DevOps, Gitea, GitHub, or files in the repo) into technical Tasks, in the project's language, each one self-contained enough for a developer with no context to build it, and together completing their parent. Use whenever splitting, breaking down, or planning the technical work of a user story or a bug fix, or creating, writing, or reviewing a Task, in any project with a backlog.
---

# Task

Turn one user story or Bug (the parent) into 1..n technical Tasks: together they build everything the parent requires, so the parent is complete when its Tasks are; each one gives a developer with no context enough to build it. How finely to split and what each Task's tests cover follow the coding practice in context. Read `${CLAUDE_SKILL_DIR}/example.md` before splitting the first parent of a session.

## Hard rules

- **All Task content is in the project's language** (`${CLAUDE_PLUGIN_ROOT}/shared/language.md`): subject and description. Code identifiers, paths, and commands stay as written in the code. The item's type stays `Task`.
- **Input is one user story or Bug** (its id in the tracker, the number at the end of its URL). A parent missing what the split needs (unclear behavior, missing acceptance criteria, an unreproducible Bug) goes back to its author through `acam-backlog:user-story` or `acam-backlog:bug`; Tasks never fill a gap in the parent.
- **The set covers the whole parent**: for a story, every behavior and acceptance criterion; for a Bug, its `Expected result`, reached from its `Starting point` and `Steps`. Each maps to at least one Task, and nothing outside the parent gets a Task except the preparatory restructuring the architecture step settles (Procedure step 4).
- Ground every Task in the real code base: actual projects, folders, files, conventions, commands. Name a file to create only where the code base's conventions place it.
- **Every Task settles the error paths and edge cases of what it builds that the parent leaves open**, a failure or interruption between two writes that must agree included, in its `To do` and `Done when`, so the developer, not the tester, meets them first.
- Ask the user (`AskUserQuestion`, 2–4 proposed answers, recommended first) about every choice that is open and matters: a new dependency, a public interface, a data format, an architecture direction, and an edge case's behavior that the parent leaves open and no obvious default settles. Decide yourself, and write the decision in the Task, whatever has an obvious default. Go as many rounds as needed; an unattended run takes the blocked path its caller defines instead of asking.
- **Once the split passes the Good-enough check and every open choice is settled, create the Tasks in the tracker without asking for approval.** The user reviews and edits them there; their full text never goes in the chat.
- **Tasks go under a Closed or Rejected parent only with the user's approval**: `create` refuses it until the JSON has `"confirmed": true`. Changing an existing Task goes through `acam-backlog:backlog`.

## Procedure

1. **Read the parent** with `show <id>` (Tracker). Note its existing children (`CHILD`); split only what they leave uncovered.
2. **Read the code base**: CLAUDE.md, README, the projects and files the parent touches, existing patterns to follow, test layout. For a Bug, locate its cause. A review the caller already ran (step 3 or 4) is not run again: its comment on the parent, or the outcome the caller gives, feeds the split as that step says.
3. **UX/UI**: run a UX/UI review of the parent's change before splitting it, giving it the parent, as the area's next changes the other children of its Epic (`show <epic id>`, its `CHILD` lines; for a Bug under a story, that story's Epic), and the app's whole scope: the project's description and every Epic with the subjects of its stories and Bugs (`context <epic id>`, or `context` when the parent has no Epic; Tracker). When the doc map in `CLAUDE.md` has no UX/UI reference yet, the review lays its foundations: give it also the full text of every Epic and of the other stories of the parent's Epic (`show` each). A direction other than `nothing to report` is posted on the parent as its `**UX/UI direction**` comment (`${CLAUDE_PLUGIN_ROOT}/shared/review-comments.md`): the developer builds the interface from it, and the tester checks it as part of the parent's expectations. It feeds the split:
   - each item of the direction: in the `To do` of the Task that builds it, named as the direction states it, and in that Task's `Done when` as a check observed in the app;
   - the reference rules the review added or replaced: already written by the review, no Task;
   - each `Hypothesis`: kept in the comment, and listed for the user in the report (step 7);
   - UX/UI debt kept out of the parent: a Bug under Ownership.
4. **Architecture**: run an architecture review of the parent's change, with the same inputs and the UX/UI direction, which says what the code must make possible. An orientation other than `nothing to report` is posted on the parent as its `**Architecture**` comment (same format), so the developer reads its why. It feeds the split:
   - nothing to report: split in the current shape;
   - a preparatory restructuring: its own Task or Tasks, ordered first;
   - a design direction: in the `To do` of the Task that builds that code, as the way it is built unless the code shows a better one;
   - an ADR: written by the review; the Task that applies the decision names it in its `Pointers`;
   - design debt kept out of the parent: a Bug under Ownership (backlog rules);
   - a design debt to deliver first: create no Task, and tell the user, or the caller, which Bug comes first.
5. **Split** into Tasks by the coding practice in context, ordered by dependency, each settling the error paths and edge cases of what it builds (Hard rules) and given its `Size` and `Route`. The Tasks are developed in the order they are created; where the dependencies allow, Tasks of the same route follow each other, since each change of route starts a new developer. Add the functional test Task the parent qualifies for (next section).
6. **Ask** about open choices, technical and edge-case (Hard rules), and settle them before drafting.
7. **Create** the Tasks with the Task template, in order (Tracker), and give the user their subjects and URLs with a coverage table: each acceptance criterion and proposed functional test (story) or the `Expected result` (Bug) → the Task(s) that deliver it, one row « preparation » → the preparatory restructuring Tasks, and one row « UX/UI direction » → the Tasks that build it. The docs the reviews wrote (ADRs, the UX/UI reference) stay uncommitted in the checkout: a calling skill commits them itself; a split the user asked for directly names each one in the report, for the user to commit with the work.

## Functional test Task

Functional tests enter a project through this Task: a story with `Proposed functional tests` gets one, ordered last since it depends on every Task that builds the flow. Its `To do` lists the story's scenarios; which tests they become follows the coding practice in context. A story without `Proposed functional tests` gets none.

## Size

Each Task's `Size` tells its developer how much of their context it takes, so they hand the rest over at the right time (`acam-backlog:develop-story`, Hand-over). Judge it from the Task alone, by what its developer must read, change, and run, the areas being the paths of its `To do`; whether its code is already known is the developer's call when they start it.

- **S**: one area of the code base to read and change (a module, a component), or a few lines in one or two files, with their tests.
- **M**: several areas or layers, such as a field or behavior carried from end to end, with their tests; the functional test Task.
- **L**: a new subsystem, or changes across most layers in many files.

Between two sizes, the larger.

## Route

Each Task's `Route` says whether its how can be written now; `acam-backlog:deliver-story` picks the developer from it, and it sets how much the Task spells out. Judge it once the code is read:

- **known**: every decision can be taken from the code as it is. The Task writes the whole how, for a developer who follows it literally: files, signatures, the order of the changes, the existing code to imitate, each error path with its behavior, each test to write with its case, and the routes set aside with their reason. It stops at the function bodies, which only code that runs can settle.
- **open**: `<what is left to find or makes it delicate>`: part of the how only appears while developing (an unknown cause, a performance target, a library's real behavior), or a mistake would pass the tests unseen (concurrency, data migration, security, a new subsystem). The Task gives the objective, the constraints, what the other Tasks rely on, the checks, and what is left to find; the developer picks the way.

A Task mixing both is split when its known part stands alone. Between the two, `open`. Either way, what another Task relies on (a signature, a format, a file) is stated as settled.

### Routing existing Tasks

For `acam-backlog:deliver-story`, on the open Tasks of an item and of its open Bugs that state no route in their description or a `**Route**` comment. The Tasks stay as they are; a comment on each adds what is missing.

1. `show` the item, then each open Task; read its `**Architecture**` and `**UX/UI direction**` comments and the code the Tasks touch.
2. Judge each Task's route as above. One whose decisions can all be taken from the code is `known`, however little of its how it writes: the comment takes them.
3. Post on each Task, with `comment <task id> <scratchpad>/<name>.md` (Tracker), labels per `shared/language.md`, the route's word first since `state` reads it:

```markdown
**Route** <known | open: <what is left to find or makes it delicate>>
- <on a `known` one: each part of the how the Task leaves out, as Route asks: files, signatures, error paths, tests>
```

## Good-enough check

The set:
- [ ] Everything the parent requires maps to a Task; no Task builds something the parent doesn't ask for, beyond the architecture step's preparatory restructuring.
- [ ] Every orientation item of the architecture step is in a Task, as step 4 places it.
- [ ] Every item of the UX/UI direction is in the `To do` and `Done when` of the Task that builds it, as step 3 places it.
- [ ] A functional test Task exists exactly when Functional test Task says.
- [ ] No two Tasks change the same thing.
- [ ] The order and dependencies let each Task start once its predecessors are done.

Each Task:
- [ ] A developer with the repo and this Task alone knows what to change, where, and how to verify it.
- [ ] Its `Done when` covers the error paths and edge cases it settles.
- [ ] Its `Size` follows Size, and its `Route` follows Route: on a `known` one, no decision is left to the developer; on an `open` one, what is left to find is named.
- [ ] Every path, type, and command it names exists, or is created by this Task or a predecessor.
- [ ] Holds only what the developer needs: no restated parent, no history.

## Task template

Description field (CommonMark), short, headings and labels per `shared/language.md`:

```markdown
**Objective** <the technical change, in one sentence>

**Size** <S | M | L>

**Route** <known | open: <what is left to find or makes it delicate>>

### To do
- <concrete change: where (`path/file`), what (type, method, behavior, format)>

### Pointers
- <existing code to follow or use (`path:line`), command, documentation>

### Depends on
- <Task « … »>

### Done when
- [ ] <check: test added and green, clean build, observable behavior>
```

The route's word is written as its entry in `shared/language.md`'s table, first on its line, since `state` reads it. Skip `Pointers` or `Depends on` when empty. Subject: a short imperative phrase (`Parse the hunk headers of a diff`). The parent is set in the tracker, so the description never links or restates it.

## Tracker

The commands act on the project of `.claude/backlog.json`; one stopping on that file, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" show <id>                             # an item's text, status, version, parent, URL, children
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" context [<epic id>]                   # the project's description, every Epic with its stories' and Bugs' subjects, the given Epic's text
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" create task <scratchpad>/tasks.json   # creates the Tasks, each in its parent's version
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" comment <id> <scratchpad>/<name>.md   # posts a review comment; a new name per comment
```

`tasks.json`, Tasks in dependency order; `"confirmed": true` on each only when the user approved a Closed or Rejected parent:

```json
[{"parent": <parent id>, "subject": "...", "description": "..."}]
```

Running `create` twice duplicates the Tasks.
