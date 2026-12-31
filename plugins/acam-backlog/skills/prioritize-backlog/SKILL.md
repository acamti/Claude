---
name: prioritize-backlog
description: Decide the order in which a dev project's backlog user stories (and standalone Bugs) are developed — dependencies first, then the greatest value next — record new dependencies as relations in the tracker (OpenProject, Azure DevOps, Gitea, GitHub, or files in the repo), and set each item's priority and, when the project has a board, its backlog column's order to match. Use when the user runs /acam-backlog:prioritize-backlog or asks to prioritize, rank, or order the backlog.
disable-model-invocation: true
---

# Prioritize backlog

Rank every item in a project's backlog so the highest-ranked item is always the one to develop next: no item ahead of something it depends on, and among the items free to start, the one with the most value first. Read `${CLAUDE_SKILL_DIR}/ranking.md` (Rules, Dependencies, Value, Priority) before ranking; its "Place a new item" section serves the user-story and bug skills. The order lands on the ranking board of `.claude/backlog.json`, in its column holding the items to rank; without a board, it lives in the priorities and the chat.

## Hard rules

- **Nothing changes in the tracker before the user approves the ranking.** Rerun `ranking` before `rank` when the approval came after a pause, since a story may have changed.
- This skill reads stories and writes only relations, the ranked items' Priority, and the board column's order. A story's text, status, or version that looks wrong is reported in chat for `acam-backlog:backlog`.

## Procedure

1. **Load.** Run (a command stopping on `.claude/backlog.json`, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`):
   ```bash
   python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" ranking <scratchpad>
   ```
   Read all of `<scratchpad>/backlog-ranking.md`: project description and versions, then each item to rank with its Epic, `DEPENDS ON`/`BLOCKS` relations, `CHILD BUG`s, and full text, then `## Current order` (the board column, or the priority order without a board), then the stories already in progress or done.
2. **Dependencies** of every item (ranking.md, Dependencies).
3. **Rank.** Give each item its priority (ranking.md, Priority), then repeatedly take, among the items whose prerequisites are all ranked, the one with the most value (ranking.md, Value).
4. **Show the plan** in chat and wait for approval:

   | Rank | # | Type | Title | Priority | Depends on | Why here |
   | --- | --- | --- | --- | --- | --- | --- |
   | 1 | 51 | User story | Configure Brindle with a YAML file | Normal → High | — | Foundation: 6 stories depend on it |

   Then the new dependencies, one line each: `#54 after #53 — <reason>`, the reason in the project's language (`${CLAUDE_PLUGIN_ROOT}/shared/language.md`). Then any story that looks underspecified or wrong, for `acam-backlog:backlog`. If the user changes a rank or a dependency, redo step 3 for the items below the change and show the plan again.
5. **Apply** the approved plan: write `<scratchpad>/plan.json`, then run `rank`:
   ```json
   {"order": [51, 49, 53], "priorities": {"51": "High", "49": "High", "53": "Normal"},
    "dependencies": [{"id": 54, "after": 53, "reason": "..."}]}
   ```
   ```bash
   python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" rank <scratchpad>/plan.json
   ```
   `order` lists every item from `## To rank`, and `priorities` gives each one; `dependencies` holds only the new ones, each written as `<id>` follows `<after>`. `rank` checks the whole plan first and on `NOTHING APPLIED` changes nothing: fix the listed lines (a missing or extra item, an item above its prerequisite, a prerequisite with a lower priority) and rerun. `Order not saved` comes after the priorities and relations were written: rerun `rank`, which skips what is already set.
6. **Report** the ranked list `rank` printed, and the board URL when it printed one.
