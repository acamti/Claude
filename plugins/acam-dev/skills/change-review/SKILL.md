---
name: change-review
description: Review a change in a dev project — a branch since its base, a commit range, or the uncommitted work — against the acam-dev coding behaviors and skills and plain correctness, confirm its tests are green, fix its small findings (docs, comments, formatting, and code fixes of a few lines that call for no test change), and report every other non-minor finding with its rule, location, current and expected result, impact, cause, and suggested fix; also re-reviews earlier findings. Use whenever reviewing, checking, or auditing a branch, commits, or a coding session's changes in a dev project against its coding standards; use it over the built-in code-review.
argument-hint: "[branch and base | commit range | start sha for a re-review]"
---

# Change review

Check a whole change against the coding behaviors, the criteria its caller gives, and plain correctness, confirm its tests are green, fix the small findings, and report every other non-minor finding together.

## Hard rules

- **The review fixes only small findings; every other finding is reported**, for development to fix test-first. Small is one of:
  - a doc the change made stale or lacks (README, `CLAUDE.md`, architecture or decision doc, ADR, Mermaid diagram);
  - a code comment the behaviors forbid or call for;
  - formatting the project's `.editorconfig` or formatter settles;
  - a **small code fix**, when all of these hold:
    - no test to change or add: existing tests stay as they are, and the behavior corrected is not one a test should pin. Dead code, a plain duplication, a misleading internal name, a purely visual style qualify; wrong logic, a missed edge case, an unhandled error, a message or an accepted input do not, since green tests there mean a test is missing;
    - a few lines with an evident cause, in code this review already read, with no decision to take and no public interface, data format, config, dependency, or build file changed;
    - every test suite of the project is green after it (step 8).

    In doubt, it is reported.

  Fixing needs the reviewed change checked out here (step 3); in a review worktree, every finding is reported.
- **Fixes are committed and pushed only when the user or the caller authorized it**, the project's git rules allow it, and the working tree held no other uncommitted or untracked work; otherwise they stay uncommitted, and the report says so.
- A defect or design debt noticed in code the change doesn't touch is no finding: it is recorded under Ownership (behaviors), so the review stays about the change.
- **The review runs in this session.** No subagents and no built-in `code-review`: one reader, reading the diff once, keeps the cost down.
- **Only non-minor findings are reported** (Severity). Every finding cites the rule it breaks (`skill`, section), the caller's criterion it contradicts, or, for a defect outside both, the evidence that shows it.
- A review worktree is removed before finishing, whatever the outcome.

## Procedure

1. **Inputs** — from the caller or the user:
   - the scope, one of: a branch and its base; a commit range `<from>..<to>`; for a re-review, the sha of the previous review and its findings. None given: the current change, uncommitted and untracked work against `HEAD`; nothing there: ask what to review.
   - optionally, criteria the change answers to (what it must do, what it must not exceed), a test result vouched for at a given commit, and a commit message for the fixes.
2. **Rules** — load `acam-dev:tdd`, `acam-dev:testing`, `acam-dev:design-principles`, and `acam-dev:documentation`; with the rules in the session's behaviors, they are the checklist. Read the project's `CLAUDE.md` (test commands, conventions, sanctioned exceptions, doc map).
3. **Workspace** — a branch: run `git fetch --prune origin`; checked out here (`git branch --show-current`), review in place, uncommitted and untracked work included; otherwise review its committed work in a worktree at the local branch, else `origin/<branch>`, and run every later command there. A commit range ending at a commit other than `HEAD`: a worktree at `<to>`. The current change: in place.
   ```bash
   git worktree add --detach "<temp dir>/review-<branch or sha, / as ->" <ref>
   ```
4. **Scope** — set `mb`: a branch, `mb=$(git merge-base "<base>" HEAD)`; a range, `mb=<from>`; a re-review, `mb=<previous review sha>`; the current change, `mb=HEAD`. In the workspace:
   ```bash
   git log --oneline "$mb"..HEAD
   git diff --stat "$mb"
   git ls-files --others --exclude-standard
   git diff "$mb" -- . ':(exclude)*.lock' ':(exclude)*-lock.json' ':(exclude)*.min.*' ':(exclude)**/Migrations/*.Designer.cs'
   ```
   Also skip other generated files the stat reveals (build snapshots, vendored code). Read each untracked file. An empty diff, outside a re-review with findings: say so, go to step 10.
5. **Tests** — restore dependencies and build. A test result the caller vouches for at the reviewed `HEAD`, with no uncommitted or untracked work: take its counts. Otherwise run the unit and component suites with the commands from `CLAUDE.md`, plus the integration and functional suites when the change touches what they cover, keeping only the summary and the failures in context (pipe through `tail`, or filter the output). A failed build or a red or skipped test is a finding, except a failure caused by a gitignored file the worktree lacks (`.env.local`): a note in the report.
6. **Review** — go through the diff once, file by file. Open surrounding code only to confirm a suspected finding (a caller, an interface, the test covering a line). Check:
   - every rule in the behaviors and the four skills that the change could break; the commit order shows no production commit before its test when they are split;
   - the caller's criteria: behavior that contradicts one, or code beyond them. A criterion the change doesn't touch yet is no finding unless the caller says the change must complete it;
   - defects anyone would catch: wrong logic, unhandled error or null, resource leak, race, injection or exposed data, broken contract with a caller;
   - a re-review: each previous finding, at its location in the current code. One not fixed is a finding again, its Rule `finding <n> of review <sha> not fixed`; one dismissed with a reason the caller passes is a finding again only when the reason doesn't hold in the code.
7. **Filter** — drop each candidate that fails Severity or that you could not confirm in the code: a finding shows the input or path that triggers it. Order the rest most severe first, each with its cause and a fix precise enough for a developer who never saw this review; the fix is a lead they check, so a cause you could not establish is written `unknown`.
8. **Fix** — the small findings, when fixing is allowed (Hard rules), following `acam-dev:documentation` and the behaviors' `.editorconfig` rule. Only comments or formatting changed in code files: build and run the unit and component suites. A small code fix made: build and run every test suite of the project; one that can't run here means the fix is reported instead. Anything red: undo that fix and keep it as a finding, never adapt a test to it. Committing authorized: commit the fixes alone, with the caller's message, else `Review: <what is fixed>`; with an upstream, `git push`, one retry on failure, then stop and report git's error verbatim. `<sha HEAD>` in the report is the `HEAD` after this commit.
9. **Report** — in the Report format.
10. **Clean up** — from the project, `git worktree remove --force "<temp dir>/review-<…>"` when step 3 created one; `git worktree list` no longer shows it.

## Severity

Reported (non-minor): a broken hard rule in any of the four skills or the behaviors, a failing test or build, a caller's criterion contradicted or code beyond the criteria, a defect from step 6, a stale doc, a design-principle violation that will cost a later change (wrong layer, missing abstraction a test needs, duplicated logic, a change forced into a shape it needed restructured first), a design direction given with the work not followed and no reason given.

Minor (dropped): naming or formatting taste that neither the project's conventions nor its `.editorconfig` settle, a slightly better alternative to correct code, anything else a formatter or linter fixes.

## Report format

Strict, in English unless the caller asks for another language; code, paths, commands, and quoted messages verbatim. Omit a line that would be empty.

```markdown
**Review** `<sha HEAD>` — <branch `<branch>` | range | current change>, base `<base>` (`<sha mb>`); uncommitted changes included: <yes | no>; re-review since `<sha>`
**Starting point** <n> commits, <n> files changed. Tests: `<command>` — <n> passed, <n> failed, <n> skipped (vouched for at `<sha>`, when step 5 took the caller's counts).
**Fixed** <n> (`<sha>` | uncommitted) — one line per fix: what, `path:line`; a small code fix also says why no test was needed and what to look at in the app
**Recorded outside the change** <title> — <where it was recorded>
**Notes** <a test failure from a missing gitignored file, a push error>
**Findings** <n> | none

#### 1. <short title>
- **Rule**: <`acam-dev:<skill>`, section | behavior “…” | caller's criterion | obvious defect>
- **Location**: `<path>:<line>` (commit `<sha>` | uncommitted)
- **Current result**: <what the code does, with the input that shows it, or the failing test's output>
- **Expected result**: <what it must do> *Source: <rule, documentation, criterion>*
- **Impact**: <who or what is affected, how badly>
- **Cause**: <why the code does it, `path:line`> | unknown: <what was checked>
- **Suggested fix**: <what to change, where, and the test that pins it> | none: <what is left to find>
```
