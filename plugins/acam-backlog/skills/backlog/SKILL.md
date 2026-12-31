---
name: backlog
description: Load a project's whole backlog from its tracker (OpenProject, Azure DevOps, Gitea, GitHub, or files in the repo) into context — Epics, user stories, Bugs, Tasks, description, boards — see what changed since the last load, and apply changes across it (a new feature's impact, edits spanning several items, the project description, items moved in its order), guarded by each item's status. Use whenever the user asks to load or get an overview of the backlog or the OpenProject project, asks what's new in it, asks for a change that may touch several Epics or stories, or asks to change, move, reprioritize, or reorder existing items.
---

# Backlog

Hold a project's whole backlog in context so changes are made with the full picture, then apply them to the tracker safely: an approved impact plan first, and never an edit to work in progress without the user's say.

## Hard rules

- **Locked items need the user's explicit approval before any change**, priority included. Locked statuses: In progress, Developed, In testing, Tested, Test failed, Closed, On hold, Rejected; moving any item into one of them is locked too. Every other status is free. Reading them is always fine.
- **The same applies to adding a child**: a story or Bug under a parent in a locked status; a Task under a Closed or Rejected parent. `acam-backlog:user-story`, `acam-backlog:bug`, and `acam-backlog:task` enforce it in their `create`. A Bug added or moved under a Closed or Tested story reopens it (`REOPENED`: the story to Test failed, its Closed Epic to In progress), so the impact plan gets a row for each.
- `update` refuses locked items unless their ids follow `--confirmed`; list only ids the user approved by name in this conversation.
- **Nothing changes in the tracker before the user approves the impact plan**; an exact move they ask for (Move items) is approved by the request. Their approval of a plan row marked LOCKED is the confirmation for that id.
- An edited description keeps its type's template and rules, read from the matching skill (`acam-backlog:epic`, `acam-backlog:user-story`, `acam-backlog:bug`, `acam-backlog:task`): the project's language (`${CLAUDE_PLUGIN_ROOT}/shared/language.md`), sections in order, never how to build it. New items are written with those skills.
- **The backlog's order is the user's.** An existing item moves only when they ask for that move; any other change (text, parent, priority) leaves it where it is.
- Items are never deleted. When one becomes obsolete, propose its new status or wording in the plan.
- **A stale item is reread, never overwritten.** `update` refuses an item or project description changed in the tracker since the last load; run `changes`, reread it, and revise the plan row.
- The tracker is changed only through `update` and `order`; calling its API by hand skips their checks.

## Load

The commands act on the project of `.claude/backlog.json`; one stopping on that file, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" load <scratchpad>            # every item -> <scratchpad>/backlog.md
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" load <scratchpad> --titles   # structure only, ~3% of the size
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" changes <scratchpad>         # since the last load -> <scratchpad>/backlog-changes.md
```

1. Run `load` (full by default; `--titles` when the request needs only the structure), then read the whole output file with `Read`, continuing with `offset` past 2000 lines.
2. Later in the session, or when the user asks what's new, run `changes` and read its file: the project description when it changed, then NEW, CHANGED (full text), REMOVED. It works across sessions, from the snapshot the last `load`, `changes`, or `update` saved.

The file opens with the project description (purpose, users, stack, where it runs) and the boards: each column with its filters and its cards in display order. Each item then opens with `=== #<id> [<type>] <subject>`, then a line with status (LOCKED when locked), priority, parent, and last update; children follow their parent.

## Version rules left in CLAUDE.md

The backlog has no versions. On the first load of a session, search the project's root `CLAUDE.md` for `MVP` and `Later`, and remove what still sorts stories or Bugs into versions or milestones, in any wording or language: `The MVP scope is the user stories in version MVP; features beyond it go to the Later version`.

- Remove the whole line when it says only that. When it also says something else (who decides the scope, where the backlog lives), keep that part and rewrite the line around it; a rule sending a need or an item to `Later` becomes: it is proposed to the user as a story.
- Leave any other use of the words (`a later step`, a product's own feature) as it is.
- This cleanup needs no approval. Tell the user in one line what was removed, and commit it as the project's git rule says; with uncommitted changes already in the file, edit it and leave the commit to the user.

## Procedures

### Change across the project

1. **Load** (Load), unless this session already holds it; then `changes` refreshes it.
2. **Clarify** the request with `AskUserQuestion` (2–4 proposed answers, recommended first) until its intent and limits are clear.
3. **Analyze impact**: every Epic, story, Bug, and Task the change touches — scope, acceptance criteria, `Out of scope`, dependencies — the project description when the change touches what it states, and the new items it needs.
4. **Show the impact plan** in chat, then wait for approval:

   | # | Type | Title | Status | Change |
   | --- | --- | --- | --- | --- |
   | 60 | User story | Show a file's diff | New | Adds a criterion: … |
   | 64 | User story | Create a commit | In testing · LOCKED | Removes … from `Out of scope` |
   | project | Description | — | — | Adds Linux to the platforms |
   | new | User story | … | — | Created with `acam-backlog:user-story` under #45 |

   One row per item, the change in one line; the full new texts stay out of the chat.
5. **Apply** the approved rows (Apply), then create the new items through their skills.
6. **Report** each updated or created item (subject and URL), and the project description when it changed.

### Move items

At the user's request only, for one item or the whole order.

1. **Load** (Load).
2. **Settle the order** with the user: where each item they named goes. When they give a criterion instead (usable as early as possible, foundations first…), rank by it, asking what is unclear with `AskUserQuestion`. Every item they left out keeps its place relative to the others.
3. **Check dependencies**: an item placed above one it needs (a relation, or a prerequisite its text names) is pointed out in the plan; the user decides.
4. **Show the impact plan** and wait for approval, one row per moved item (an exact move they asked for is applied at once):

   | # | Type | Title | Rank | Priority | Reason |
   | --- | --- | --- | --- | --- | --- |
   | 51 | User story | Configure Brindle with a YAML file | 6 → 1 | Normal | Foundation of the other stories |

   The priority changes only when the user asks for it.
5. **Apply**: `update` with each changed `priority` (Apply), then `order` with every id of the column in its new order, first = top:
   ```bash
   python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" order <id>,<id>,...
   ```
   It puts the ids first, in that order, in each board column holding them (the column's other cards keep their order after), reads the column back, and stops on `Order not saved`. `NOT ON A BOARD #<id>` names an id no column shows. Without a board, the backlog follows the priorities, Bugs before stories: tell the user, and move an item by its priority.
6. **Report** the new order and each priority changed.

## Apply

Write `<scratchpad>/changes.json`, then run `update`:

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" update <scratchpad>/changes.json [--confirmed <id>,<id>]
```
```json
{"changes": [{"id": 60, "subject": "...", "description": "<full new text>", "status": "<status>", "priority": "High", "parent": 45}], "project_description": "<full new text>"}
```

`changes` and `project_description` are each optional; in a change, every field but `id` is. Priorities: Low, Normal, High, Immediate. The project description is in the project's language. `update` checks every item before applying any: one refusal (`NOTHING APPLIED`, then a `LOCKED`, `STALE`, or `UNKNOWN` line per item) leaves the tracker untouched.

## Gotchas

- Priority and board order are separate: a board column sorts by its manual order, then id, whatever the priority.
- The manual order belongs to one column: a card that changes column (status change) leaves its position behind.
- Command output past ~30,000 characters is cut off, so the commands write files and `Read` loads them.
