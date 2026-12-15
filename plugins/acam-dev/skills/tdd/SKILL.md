---
name: tdd
description: Work test-first (red, green, refactor) on every change to production code in a dev project, in whatever language the project uses. Use whenever writing, changing, fixing, or refactoring production code — a feature, a work item, a bug fix.
---

# TDD

Every change to behavior starts with a failing test. This skill sets the order of work; load with it `acam-dev:testing` (how each test is written) and `acam-dev:design-principles` (how the code is designed at each step).

## Hard rules

- **No production code without a failing test that demands it.** Write the test, run it, see it fail for the expected reason (an assertion, or a missing member), then write code.
- **Exempt: code with no behavior of its own** — scaffolding, DI registration, configuration files, and pure layout/view code. Everything else, including a one-line fix, goes through the cycle.
- A test encodes the requirement. It changes only when the work changes the requirement, and before the code (Changed or removed behavior). A test that exposes a real bug in production code stays as written: fix the code, or report the bug to the user. Never weaken, rewrite, or delete an assertion to match broken behavior.
- Never skip, disable, or comment out a failing test to get to green.

## Before the first test

Read from the project, in this order, and follow what it says:

1. The project's `CLAUDE.md` and `README.md`: test commands, test conventions, sanctioned exceptions.
2. The manifest (`.csproj`, `package.json`, `pyproject.toml`…): test framework, mocking and assertion libraries already referenced.
3. The existing tests next to the code being changed: placement, helpers, fixtures, setup patterns to reuse, and the behaviors they already cover. A behavior already tested, in this unit or another, gets no new test.

When the code being changed has no test project or test folder, stop and ask the user where its tests go.

## The cycle

Repeat per behavior, smallest first, with unit tests (back end) or component tests (front end):

1. **Red** — design the unit (design-principles' Red section), then write one test for the next behavior. Run only that test (or its file); confirm it fails, and fails for the expected reason. A test that passes at once proves nothing: tighten it or pick the next behavior.
2. **Green** — write the minimum production code that makes it pass (design-principles' Green section). Run the test again.
3. **Refactor** — improve the production code inside the unit (design-principles' Refactor section), re-running the tests after each change. Tests stay unchanged; a change that would need a test edited is a structural change and starts a new cycle (design-principles' Structural change).

Then the next behavior. Cover the happy path plus each edge and error case the change touches, each in the unit that owns it (testing's What gets a test).

### Changed or removed behavior

When the work changes what existing code does, its tests change first, as the red step:

- **Changed behavior**: edit the existing test to the new expectation (rename it when its name states the old one), run it, see it fail, then change the code. The outdated test is replaced, never kept beside the new one.
- **Removed behavior**: delete its tests, then the code.
- **Moved behavior** (logic extracted into another unit, design-principles' Structural change): its variation tests move to the new unit's `Describe_<NewUnit>` and leave the former unit, which keeps one test that it calls its new collaborator.
- A test that turns red during green or refactor without the work asking for that change is a regression: fix the code (Hard rules).

### Bug fix

Start with a test that reproduces the bug and fails, then fix it through the cycle. When the cause sits between components, that test is an integration test (`acam-dev:testing`, Integration and functional tests).

### Refactoring existing code

Run the tests covering it first; they must be green. When the code has no tests, write tests pinning its current behavior before changing it. Changes inside a unit keep those tests unchanged; changes to a unit's collaborators or public surface go through design-principles' Structural change.

## Before finishing

- Run the whole unit and component suite; it passes. Run the integration and functional suites too when the change touches an adapter or an entry point they cover.
- In the report, name each change made without a test first and its exemption (scaffolding, DI, config, layout).
