# Backlog rules

This project keeps its backlog in its tracker (`.claude/backlog.json`). These rules say what the current work is and where what it finds is recorded.

- The current work is its Task, story, or Bug, or the user's request; a design direction given with the work is a Task's, from an architecture review.
- **The coding practice in context** for an activity (develop, change review, manual test, architecture review) is the skill loaded for that activity, or Claude's own judgment when none covers it.
- A **standalone Bug** is a Bug whose parent is anything but a `User story` (an Epic, or none): its own unit of work, delivered, reviewed, and tested like a story.
- Integration and functional tests: the work asks for them through its Task, and a functional test's scenario is one of its story's `Given` / `when` / `then` scenarios (`Proposed functional tests`).
- Everything written to the tracker is in the project's language, and its headings, labels, and comment markers are read and written in that language: `${CLAUDE_PLUGIN_ROOT}/shared/language.md`.
- A feature need beyond the current work goes in the report as a proposal for the `Later` version.
- Epics, User stories, Bugs, and Tasks are written with the `acam-backlog` skills, which carry their format and status rules, never through any other access to the tracker.
- Backlog, scope, and functional requirements live in the project's backlog in the tracker, never in a repo doc; the root CLAUDE.md points at it.
- `<scratchpad>` in the `acam-backlog` skills is a working folder outside the repo, created once per session; the tracker commands run from the project's directory, where they find `.claude/backlog.json`.
- Ownership: whoever notices missing work, a badly split Task, a defect, or design debt while working (developer, reviewer, tester, or orchestrator) files it in the tracker on the spot, whichever role owns it: work the current story needs is a Task under that story (`acam-backlog:task`); work the current standalone Bug needs is never a new item: its developer does it in the same run and lists it in its `**Delivered**` comment, and anyone else posts it on the Bug as a `**Findings**` comment, which sends it back to development; a defect, missing piece, or design debt elsewhere (other code, dev tooling, scripts, docs) is a Bug (`acam-backlog:bug`, Source `design debt` for design debt) with parent and version left empty, for the user to triage. A note in a report never replaces filing it. Whoever picks up a filed item rejects it with a comment when analysis shows it unneeded.
