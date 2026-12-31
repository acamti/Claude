# Backlog rules

This project keeps its backlog in its tracker (`.claude/backlog.json`). These rules say what the current work is and where what it finds is recorded.

- The current work is its Task, story, or Bug, or the user's request; a design direction given with the work is a Task's, from an architecture review; the interface's direction is the `**UX/UI direction**` comment of its story or Bug, from a UX/UI review.
- **A new feature the user asks for outside a story, Bug, or Task** (a capability they will see, or a change to a behavior they see): before any code, ask with `AskUserQuestion` whether to write its story first (`acam-backlog:user-story`, or `acam-backlog:backlog` when it changes other items; delivered later with `acam-backlog:deliver-story`), recommended when it is large or leaves questions open, or to develop it now: the session does the work under the coding practice in context, then records it with `acam-backlog:user-story` (Delivered work). Every other request is done as asked.
- **The coding practice in context** for an activity (develop, change review, manual test, architecture review, UX/UI review) is the skill loaded for that activity, or Claude's own judgment when none covers it.
- A **standalone Bug** is a Bug whose parent is anything but a `User story` (an Epic, or none): its own unit of work, delivered, reviewed, and tested like a story.
- Integration and functional tests: the work asks for them through its Task, and a functional test's scenario is one of its story's `Given` / `when` / `then` scenarios (`Proposed functional tests`).
- Everything written to the tracker is in the project's language, and its headings, labels, and comment markers are read and written in that language: `${CLAUDE_PLUGIN_ROOT}/shared/language.md`.
- **The backlog is one ordered list, without versions** (no MVP, no Later, whatever an older line of the project's docs says): its first item, story or Bug, is developed next. A new story or standalone Bug is placed once, at its creation; afterwards only the user moves it.
- A feature need beyond the current work goes in the report as a proposed story.
- Epics, User stories, Bugs, and Tasks are written with the `acam-backlog` skills, which carry their format and status rules, never through any other access to the tracker.
- Backlog, scope, and functional requirements live in the project's backlog in the tracker, never in a repo doc; the root CLAUDE.md points at it.
- `<scratchpad>` in the `acam-backlog` skills is a working folder outside the repo, created once per session; the tracker commands run from the project's directory, where they find `.claude/backlog.json`.
- Ownership: whoever notices missing work, a badly split Task, a defect, or design debt while working (developer, reviewer, tester, or orchestrator) fixes or files it on the spot by the rules below, whichever role owns it; a note in a report or a comment never replaces that. Whoever picks up a filed item rejects it with a comment when analysis shows it unneeded.
  - **One question decides: is it linked to the current item?** The link is taken broadly. It is linked when at least one of these holds:
    - the item needs it: an acceptance criterion, a `**UX/UI direction**` item, or work the item can't be complete without;
    - the item's change causes it or makes it worse;
    - it shows when someone (a person, or a program calling the app) uses what the item adds or changes, even when its cause is older code the item only reuses, and even when other features show it too;
    - it is a red or flaky automated test (one that both fails and passes on the same commit), whatever code it covers.

    Its age, size, severity, and the file holding its cause never make it unlinked. Being in the same app, screen, or file as the item's change is no link by itself: a defect of another feature on that screen, which using the item's feature never meets, is unlinked. In doubt, it is linked. Design debt is linked only when the item's change creates it or needs it gone.
  - **Linked: handled in the current item's delivery, before the item is Tested**, even when it is the only thing left and costs another round (development, review, test). One of three ways:
    - **Fixed now, with nothing filed**, by a developer who already has the code concerned in context, when the fix needs no decision from the user: test included, listed under `Added` in the `**Delivered**` comment.
    - **Fixed in the review, with nothing filed**, by the reviewer, only when the fix calls for no test change or addition, is a few lines with an evident cause in code already read, needs no decision, and leaves every test suite green (`acam-backlog:review-story`).
    - **Queued for a developer** otherwise. The tester and the orchestrator always queue it and never fix anything, however small: on a story, a child of it, a Bug for a defect (`acam-backlog:bug`, `"confirmed": true`) or a Task for missing work (`acam-backlog:task`); on a standalone Bug, a `**Findings**` comment on it, never a new item. While a story is still being planned (no Task yet), the planning agent names it in its hand-back instead, and the split gives it a Task.
  - **Unlinked: a Bug with its parent left empty** (`acam-backlog:bug`, Source `design debt` for design debt), for the user to triage and a later session to fix. Its `Additional information` says why it is unlinked: the feature it belongs to, and that using what the item delivers never meets it. It is the only case where a Bug found during a delivery has no parent, and it never sends the item back.
