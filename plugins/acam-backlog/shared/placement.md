# Backlog placement

How a new User story or standalone Bug gets its level and its place in the backlog, right after its creation (`acam-backlog:user-story`, `acam-backlog:bug`). The backlog is one ordered list of the User stories in a free status and the standalone Bugs in a free status; its first item is developed next. `<plugin root>` in the commands is the folder holding this file's `shared` folder.

## Rules

- **A new item is placed once, and it is the only one that moves.** Every other item keeps its place and its priority; afterwards only the user moves an item, by hand or by asking (`acam-backlog:backlog`).
- **A dependency beats the level**: an item goes below everything it needs and above everything that needs it.
- Every dependency cites its source: the relation, or the sentence of the item that implies it.

## Level

The level is the item's Priority field, on one scale for Bugs and stories.

- **Bug**: the priority it was created with (`acam-backlog:bug`, Priority).
- **User story**: its value, moved one step by its effort; at most High, at least Low. `Immediate` belongs to Bugs.

| Value | Level |
| --- | --- |
| High: a frequent need with no workaround, or several backlog items need it | High |
| Medium: a real gain, today's workaround being acceptable | Normal |
| Low: comfort, or a rare use | Low |

| Effort | Step |
| --- | --- |
| Small: one place of the app, by a pattern the code already has | One level up |
| Medium: several parts of the app, with known solutions | None |
| Large: a new subsystem, a data migration, an unknown to settle, or a hard constraint | One level down |

Value comes from the story's `Why`, `Current workaround`, and `So that`; effort from its `Expected functionality`, `Technical details`, and the existing code.

## Place

`place` finds the place by itself, from the level: Immediate Bug, High Bug, High story, Normal Bug, Normal story, Low Bug, Low story, a new item going after those equal to it. Where the user ordered items differently, it takes the place that contradicts this order the least.

1. **Load** with the Bash tool:
   ```bash
   python "<plugin root>/scripts/tracker.py" ranking <scratchpad>
   ```
   Read `<scratchpad>/backlog-ranking.md`: every item of the backlog with its `DEPENDS ON`/`BLOCKS` relations and text, then `## Current order`.
2. **Dependencies** of the new item, both ways: a dependency exists where one of the two cannot be built, or tested by its acceptance criteria, without the other (it uses a screen, data, command, or setting the other creates, or its text names it).
3. **Level** of the new item (Level).
4. **Propose** — write `<scratchpad>/place.json`, then run `place --plan`, which writes nothing to the tracker:
   ```json
   {"id": 60, "priority": "High", "dependencies": [{"id": 60, "after": 51, "reason": "..."}]}
   ```
   ```bash
   python "<plugin root>/scripts/tracker.py" place <scratchpad>/place.json --plan
   ```
   `dependencies` holds only the new ones, each written as `<id>` follows `<after>`, the new item on either side, the reason in the project's language. Several new items go in one list, `[{…}, {…}]`, never one run each: those still waiting at the bottom would distort the places of the others. It prints the place and its neighbours, and a `HELD BY` line for each prerequisite of a lower level that keeps the item down.
5. **Confirm**, for a User story only (a Bug skips to step 6): ask with `AskUserQuestion`, giving the story's value, effort, and level, each with its reason in a few words, its rank, the items just above and below, and each `HELD BY`. Options: this place (recommended), then the level above and the level below, where a story can have them; the user can also name another place. Another level goes in `place.json`: run `place --plan` again to tell them the place it gives. A place they name is `"before": <id>` in `place.json`, the item of `## Current order` it goes above, `null` for the bottom.
6. **Apply**: run `place` without `--plan`. On `NOTHING APPLIED` nothing changed: fix the listed lines and rerun. `Order not saved` comes after the priority and relations were written: rerun, which skips what is already set. `NO BOARD`: the tracker keeps no manual order, and the backlog follows the levels.
7. **Report** its rank and level, one clause on why, each new dependency, and each `HELD BY`, whose prerequisite the user may want to move up.
