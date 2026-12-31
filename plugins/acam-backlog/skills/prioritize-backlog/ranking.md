# Backlog ranking

The rules that order a project's backlog, first = develop next, on the ranking board of `.claude/backlog.json` when the project has one, and set each item's Priority field. Items to rank are the User stories in a free status and the standalone Bugs; a Bug under a ranked story sits right after it. Used to rank the whole backlog (`acam-backlog:prioritize-backlog`) and to place one new item (`acam-backlog:user-story`, `acam-backlog:bug`). `<plugin root>` in its commands is the folder holding this file's `skills` folder.

## Rules

- **A dependency always beats value.** An item never ranks above an item it depends on, however valuable.
- Every dependency, existing or inferred, cites its source: the relation, or the sentence of the story that implies it. Write none from a guess.

## Dependencies

Start from the existing relations (`DEPENDS ON`/`BLOCKS` in the context file). Add an inferred one where an item cannot be built, or tested by its acceptance criteria, without another backlog item: it uses a screen, data, command, or setting the other creates, or its text names it (`Why`, `Technical details`). A dependency on an item outside the backlog counts as met when it is In progress or later, and blocks nothing in the ranking.

## Value

Among items free to go at a rank (every prerequisite above), the one with the most value goes first, weighing in this order:

1. Highest priority (Priority).
2. Earliest version; items without a version last.
3. Bugs before new capabilities.
4. Unlocking: the number of items that depend on it, directly or not.
5. User value: the cost of today's workaround and the consequence in `Why`.
6. Completing a usable flow: an item that finishes an Epic's first end-to-end use beats starting a new Epic.
7. Risk: an item whose `Technical details` hold an unknown or a hard constraint goes earlier, so surprises surface early.

## Priority

- **A Bug's priority is its severity and likelihood**, whatever its version or lack of one: it keeps the one it has. When its `Impact` clearly supports another by the scale of `<plugin root>/skills/bug/SKILL.md` (Priority), ranking the whole backlog proposes that one, with the reason in the plan.
- **A User story's priority follows its version**: High in the earliest version (the nearest due date, `MVP` when none has one), Normal in a later one, Low without a version.

Then raise every prerequisite to the highest priority among the items depending on it, directly or not; `rank` and `place` refuse a prerequisite left lower.

## Place a new item

Right after creating a User story, or a standalone Bug, place it in the ranking with its Priority, instead of leaving it at the bottom. The other items keep their order; the user reviews the placement on the board, or in chat without one.

1. **Load** with the Bash tool:
   ```bash
   python "<plugin root>/scripts/tracker.py" ranking <scratchpad>
   ```
   Read `<scratchpad>/backlog-ranking.md`: the new item, the items its text touches, and `## Current order` (the board column as it stands, or the priority order without a board).
2. **Dependencies** of the new item, both ways (Dependencies): what it needs, and which items need it.
3. **Priority** of the new item (Priority; a Bug's is the one it was created with), and of each prerequisite it raises.
4. **Slot**: below its lowest prerequisite and above its highest dependent; within that range, walking down from the top of the range, above the first item it outranks by Value.
5. **Place**: write `<scratchpad>/place.json`, then run `place`:
   ```json
   {"id": 60, "before": 53, "priorities": {"60": "High", "51": "High"},
    "dependencies": [{"id": 60, "after": 51, "reason": "..."}]}
   ```
   ```bash
   python "<plugin root>/scripts/tracker.py" place <scratchpad>/place.json
   ```
   `before` is the item of `## Current order` it goes above, `null` for the bottom; `priorities` holds the new item and each raised prerequisite; `dependencies` holds only the new ones, each written as `<id>` follows `<after>`, the new item on either side. On `NOTHING APPLIED` nothing changed: fix the listed lines and rerun. `Order not saved` comes after the priorities and relations were written: rerun, which skips what is already set.
6. **Report** its rank and priority, one clause on why it sits there, each raised prerequisite, and each new dependency.
