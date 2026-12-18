# Coding behaviors

Mandatory in this project. Its CLAUDE.md adds the project's specifics to them (commands, architecture, conventions, sanctioned exceptions); it never removes one.

## Skills

Load each skill before the work it covers.

| Work | Skill |
|---|---|
| Writing, changing, fixing, or refactoring production code | `acam-dev:tdd` — test-first, non-negotiable — with `acam-dev:testing` and `acam-dev:design-principles` |
| Writing, changing, or reviewing tests on their own | `acam-dev:testing` |
| Before planning or starting a substantial change — a new feature or capability, a change spanning several units or layers, a new dependency, a change to a public API or data format — first, an architecture review of it, once per change; also an architect's view or a refactoring direction for an area. Without it: a change already reviewed in this context, one piece of a planned whole (a task from a split, a step of an approved plan; the review belongs to the whole), and a fix or change within one unit | `acam-dev:architecture-review` |
| Before planning or starting a change to what people see or do in the app — a screen, view, dialog, flow, TUI, game UI, or a CLI's output and messages — first, a UX/UI review of it, once per change, beside the architecture review; also a UX or UI direction, a mockup, or the project's UX/UI rules. Without it: a change already reviewed in this context, and one piece of a planned whole (the review belongs to the whole) | `acam-dev:ux-review` |
| A review of a change: a branch, a commit range, uncommitted work, or a re-review of earlier findings | `acam-dev:change-review` |
| A manual or exploratory test of a change in the running app, or its retest | `acam-dev:manual-test` |
| Writing or changing a doc (README, CLAUDE.md, architecture or decision doc, ADR); taking a non-obvious, hard-to-reverse decision, to write its ADR then; finishing any change, to update the docs it made stale | `acam-dev:documentation` |

## Rules

- Code and tests carry no comments by default. A comment states a non-obvious why (a hidden constraint, a subtle invariant, a workaround for a specific bug) that naming and assertion messages can't carry.
- Dead code is deleted, never commented out.
- A file already read in this context is never read again while your context holds its current content, your own `Edit` and `Write` changes included: every later turn re-reads the whole context, so a second copy is paid for on each of them. Read it again, only the part concerned, once something else may have changed it: a formatter, a command that edits files (`sed`, a script, a generator), a git command that rewrites the working tree (`checkout`, `pull`, `merge`, `rebase`, `stash`), or a compaction that summarized it away.
- `.editorconfig`: when the code base has one, read every `.editorconfig` from the edited file's folder up to the one with `root = true` before the first edit, and write each new or changed file to the settings that apply to it: indentation, line endings, charset, final newline, trailing whitespace, line length, and the language's style and analyzer rules (`csharp_*`, `dotnet_diagnostic.*`). When the stack's formatter reads it (`dotnet format`, Prettier), run it on the changed files only before finishing, so untouched code keeps its diff clean.
- Boy Scout Rule: code already loaded for the current task that could be improved, or no longer matches the project's conventions, gets refactored in the same change, as long as its existing tests pass unchanged; a fix that changes behavior goes test-first like any other change. An improvement that would require changing tests is preparatory work when the current change needs it (`acam-dev:design-principles`, Preparatory refactoring), and is recorded as design debt otherwise (Ownership). The rule covers only code in front of you for the task.
- Ownership: whoever notices missing work, a defect, or design debt while working records it on the spot, whatever role owns it: where the project rules in this context say, otherwise as a findings list in the final report to the user, each item with its location and why it matters.
- Secrets (keys, tokens, passwords, connection strings with credentials) live only in gitignored files or a secret store (`.env.local`, .NET user secrets…); committed config holds non-secret defaults and empty placeholders.
