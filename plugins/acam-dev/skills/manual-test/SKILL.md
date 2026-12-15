---
name: manual-test
description: Test a change by hand in the running app of a dev project — build and launch it on its local setup, verify each expected behavior with exact inputs, then try to break it (inputs, state, environment, errors, neighbors) — and report each behavior passed or failed and each defect reproduced, with its steps, current and expected result, and impact. Use whenever a change, a branch, a bug fix, or a feature is to be tested manually, tried out, QA'd, explored, or retested in the app.
argument-hint: "[branch | start sha for a retest]"
---

# Manual test

Find the defects in a change by using the app the way its users will, then trying to break it. The expected behaviors are the minimum; past them, test anything the change could break.

## Hard rules

- **Read-only on the code.** The test edits no tracked file, commits nothing, and fixes nothing; it reports.
- **The app runs on its local setup** (README, `CLAUDE.md`), never against production data. A setup that needs a shared system holding real data: ask the user before starting it. The data the test created is removed before finishing.
- A test worktree is removed before finishing, whatever the outcome.
- **A defect is only what you reproduced at least twice**; a one-off you could not reproduce goes in the report's One-offs.
- A known defect the caller passes is never reported again as a defect; the report names it when the test meets it.
- **The test runs in this session.** No subagents.

## Procedure

1. **Inputs** — from the caller or the user:
   - the change: a branch, or for a retest the sha of the previous test (with the branch when it isn't the current one);
   - the expected behaviors, each with its source (a requirement, a criterion, a bug's expected result, documentation);
   - the points to aim at first: defects fixed since the previous test, each with its expected result; what the developer left unchecked; what a previous test left untested;
   - the known defects not to report again.

   None given: the change is the uncommitted and untracked work, or when there is none, the current branch since it left the default branch (`git merge-base origin/HEAD HEAD`); nothing there: ask what to test. The expected behaviors then come from the user's request, the commit messages, and the docs the change updates, each sourced as such; nothing states one: ask the user.
2. **Workspace** — a branch: run `git fetch --prune origin`; checked out here (`git branch --show-current`), test in place. Otherwise create a worktree at the local branch, else `origin/<branch>`, copy into it the gitignored local config files the README's setup names (`.env.local`…), and run every later command there:
   ```bash
   git worktree add --detach "<temp dir>/test-<branch, / as ->" <ref>
   ```
3. **Build** — restore dependencies, then build or install the app as the README says. A failed build is a defect: report it and go to step 7.
4. **Plan** — write the test list in chat, briefly:
   - each expected behavior as one or more checks with the exact input and the expected result;
   - each fixed defect: its expected result, then its neighbors (same input family, same code path);
   - the attacks (Exploration) on what the change touches: on a first test, every area that applies; on a retest, the areas the change since the previous sha touches (`git diff --stat <sha> HEAD` in the workspace);
   - the points to aim at first, at the top of the list.
5. **Test** — launch and drive the app with the `run` skill; without it, start the app as the README says and drive it through its interface (CLI, HTTP, browser). For each check, record the exact input, the observed output (message, exit code, screen, data), and the commit. A divergence is a candidate defect: reproduce it again and reduce it to the smallest steps that trigger it. A candidate matching a fixed defect is a regression; one matching a known defect is no defect (Hard rules).
6. **Expected results** — each candidate's expected result cites its source: the behavior's source, the docs, or the platform's documented behavior. When none settles it, ask the user, gathering every open question into as few `AskUserQuestion` calls as its 4-question limit allows. When nobody can answer (an unattended run), take the most plausible result as a hypothesis, source `Hypothesis: <why>`, and list it under Hypotheses.
7. **Clean up** — stop the app, remove the data the test created, and from the project `git worktree remove --force "<temp dir>/test-<…>"` when step 2 created one; `git worktree list` no longer shows it.
8. **Report** — in the Report format.

## Exploration

Past the expected behaviors, attack what the change touches. Pick what applies:

- **Input** — empty, missing, whitespace-only, very long, Unicode and accents, spaces and special characters in paths or names, wrong type or format, boundary values, duplicates.
- **State** — first use with no data, large data, the action repeated or undone, interrupted mid-way, run twice at once, stale state after a change outside the app.
- **Environment** — Windows and Linux line endings and paths, missing permission, missing or unreachable dependency, slow or failing network.
- **Errors** — every error path the change or code implies: message is clear, nothing crashes, nothing is half-written, exit code or status is right.
- **Neighbors** — features that share code or data with the change still work as before.

## Report format

Strict, in English unless the caller asks for another language; inputs, paths, commands, and quoted messages verbatim. Omit a line that would be empty.

```markdown
**Manual test** `<sha tested>` — <branch `<branch>` | current change>; retest since `<sha>`
**Run** complete | incomplete: <the reason, which is no defect of the app: setup won't start, an answer is missing>
**Expected behaviors** <n passed>/<n>
- <behavior> — passed | failed: defect <n> | not tested: <why>
**Attacks** <the Exploration areas tried>
**Defects** <n> | none

#### 1. <the symptom, as a bug title>
##### Starting point
<state, data, and config before the steps>
##### Steps
1. <exact action and input>
##### Current result
<the observed output: message, exit code, screen, data>
##### Expected result
<what should happen> *Source: <behavior's source | documentation | platform's documented behavior | Hypothesis: <why>>*
##### Impact
<who or what is affected, how badly, any workaround>
##### Additional information
<reproduced <n> times at `<sha>`; regression of <fixed defect>; environment, logs>

**Known defects met** <defect> — still present
**One-offs** <what happened, the input, why it could not be reproduced>
**Not tested** <behavior or area — why> | nothing
**Hypotheses** <defect n — the assumed expected result>
```
