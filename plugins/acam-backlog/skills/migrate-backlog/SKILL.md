---
name: migrate-backlog
description: Move a project's backlog from one tracker to another — OpenProject, Azure DevOps, the issues of a Gitea or GitHub repository, or files on a branch of its repo, any source to any destination — its open work by default (resolved items stay in the old tracker, linked), with statuses, priorities, versions, dates, comments, dependencies, project description, and board order, ids renumbered, the result verified against the source, then switch the project to the new tracker. Use whenever the user asks to migrate, move, transfer, or copy the backlog to another tracker, to leave OpenProject or Azure DevOps, or to put the backlog in Gitea or GitHub issues or in files.
---

# Migrate backlog

Move a project's open work into an empty project of another tracker, verify the destination matches the source item by item, and switch the project's `.claude/backlog.json` to it. Open work: every item neither Closed nor Rejected, with its ancestors, and each Epic holding some or not yet split into stories; Tested items move, since they await the user's review. The rest stays in the old tracker, where references to it link. `export --all` moves every item instead, when the user asks to keep the history. Read `${CLAUDE_PLUGIN_ROOT}/shared/config.md` first: the destination's configuration follows it.

## Hard rules

- **Nothing is written to the destination before the user approves the migration plan** (Procedure, step 4). That approval also covers every locked item the plan lists: the import sets their statuses as the source has them, the one place a script sets a locked status without `--confirmed`.
- The backlog moves only through `export`, `import`, and `verify`: a hand-written script or API call skips their renumbering, filtering, resume, and checks.
- The destination is empty: `import` stops on any item it did not create. The migration leaves the source untouched, and it stays readable after the switch: the moved items link to the items left there. Archiving it is the user's call.
- **The project switches to the destination only after `VERIFIED`.**
- The destination's configuration is a file in `<scratchpad>`, given with `--config`, until the switch; every command runs from the project's directory (the `files` tracker's repository is the one there).

## Commands

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" export <scratchpad>/migration [--all]                              # source: the project's config
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" --config <scratchpad>/destination.json check                       # MAPPING OK, else MISSING lines
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" --config <scratchpad>/destination.json import <scratchpad>/migration --plan
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" --config <scratchpad>/destination.json import <scratchpad>/migration
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" --config <scratchpad>/destination.json verify <scratchpad>/migration
```

When the project's `.claude/backlog.json` already names the destination, the source's configuration is the `<scratchpad>` file and goes with `export` instead (`--config <scratchpad>/source.json export …`).

## Procedure

1. **Destination** — ask the user (`AskUserQuestion`) for the tracker and, as backlog-setup asks them (config.md), its URL, project or `<owner>/<repo>`, token command, and board; the language and `notify` stay the project's. The OpenProject or Azure DevOps project, or the Gitea or GitHub repository, exists: the user creates it. Write `<scratchpad>/destination.json`. With `files`, `gitea`, or `github`, run `--config <scratchpad>/destination.json init "<project name>"`. Run `check` until `MAPPING OK`; each `MISSING` line is fixed in the destination by the user, or in the mapping with them.
2. **Export** — run `export`. It writes `<scratchpad>/migration/backlog-export.json` and prints the counts (items per type, statuses, priorities, `LOCKED` items, versions, dated items, comments, dependencies, board columns, `LEFT IN THE SOURCE`). Then:
   - `LEFT EPIC #<id>`: an Epic left behind, not closed, every item in it resolved. When the user wants it moved, they add an open story to it in the source, or choose `--all`; then export again.
   - `TYPE #<id>`: a type outside Epic, User story, Bug, Task: the user changes it in the source, then export again.
   - `UNMAPPED #<id>`: a source name read as a concept outside the mapping: fix the source's mapping, then export again.
   - `PARENT #<id>`: its parent is no backlog item; it moves without one.
   - `UNRESOLVED #<n> in …`: a reference to no exported item (another project's item, a pull request), left as written.
3. **Plan** — run `import --plan`. Each `MISSING status|priority '<name>'` is a name the destination lacks (a free status such as Specified, absent from an Azure DevOps process): the user adds it to the destination, or picks a name for it, which goes in `<scratchpad>/migration/backlog-names.json`; then run `--plan` again until it passes.
   ```json
   {"statuses": {"Specified": "New"}, "priorities": {}, "versions": {"Iteration 1": null}}
   ```
   A version renamed to `null` stays behind and its items get none (a new Azure DevOps project's default iterations).
4. **Approve** — show the plan in chat and wait for the user's approval: source and destination with their URLs, the counts, the items left in the source and the `LEFT EPIC` lines, the `LOCKED` items (whose statuses the import sets), the renames, the `UNRESOLVED` references, and what stays behind (Gotchas).
5. **Import** — run `import`. It creates the items, parents first, then sets their fields, posts their comments, adds the dependencies, writes the project description, orders the board, and ends with `verify`. A run that stops (network, token, an error) resumes by running the same command again: `backlog-map.json` keeps each item created.
   - `STATUS FAILED #<id>` (OpenProject): its type's workflow has no path to that status. The user allows the transition or the status for that type in OpenProject's workflows, or picks another status (`backlog-names.json`); then rerun `import`.
   - `DIFF` lines: rerun `import` once; the ones left go to the user in the report.
   - `VERIFIED`: go on.
6. **Switch** — replace `.claude/backlog.json` with `destination.json`, keeping `language` and `notify`, then run `check` without `--config`. In the root CLAUDE.md, set the `Backlog:` line as backlog-setup step 6 writes it. Commit them per the project's git rule.
7. **Report** — the destination's URL; the counts from `VERIFIED`; the renames; the `UNRESOLVED` references; the `DIFF` lines left; what stays behind; the id map `<scratchpad>/migration/backlog-map.md` (old id, new id, both URLs; each item left behind with its URL in the source). Branches, commits, and docs cite the old ids: ask the user whether to keep the map in the repo (`docs/backlog-migration.md`). Each destination item's first comment also names its source id and URL.

## Gotchas

- What moves: the project description, the versions open or used by a moved item (name, due date, description), and per moved item its type, subject, description, status, priority, version, parent, start and finish dates, comments, dependencies on other moved items with their reasons, and its place in its board column.
- What stays behind: the resolved items (a resolved parent of open work moves, in its status); attachments; history; a version's closed state; issues and pull requests without a type label; a comment's author and date as tracker data: the comment is posted by the destination's token account, ending `_— <author>, <date>_`.
- References `#<id>`, `##<id>`, `###<id>`, and the source's item URLs in descriptions, comments, and dependency reasons point at the destination's items; one to an item left behind becomes a link to it in the source (a code span `` `#<id>` `` from `files`, whose items have no web address).
- Texts move as written: a destination configured in another language keeps the source's language (`LANGUAGE` line).
- OpenProject's own notes (rescheduling a parent, a cleared comment) stay behind. A parent there takes its dates from its children, so dates are compared only where the source has them.
- Gitea and GitHub keep a dependency's reason as a comment on the dependent issue: the export reads it as the reason, the import writes it back the same way.
- GitHub without a wiki page holds only the description's first paragraph, in the repository's description: `DIFF project description` until the user creates the wiki's first page in the browser and reruns `import`.
- OpenProject's workflows: the import walks a status through the allowed transitions along the delivery (In progress, Developed, In testing, Tested, Closed), never past the status sought.
