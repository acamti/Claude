---
name: testing
description: The standard for writing tests in a dev project, in any language and framework — naming, which behaviors get a test and at which layer, test doubles for back end and front end, test quality, and when and how integration and functional tests are written. Use whenever writing, changing, or reviewing a unit, component, integration, or functional test, including during TDD.
---

# Testing

Which behaviors get a test in a dev project, and how each test is written. The project's `CLAUDE.md` and existing tests supply the framework and command; a project rule there overrides the sections after Hard rules, which hold for every project.

## Hard rules

- **Integration tests are written whenever the change calls for one (Integration and functional tests); functional tests only when the work being implemented asks for them or the user does.**
- **A test touches a real counterpart only when every effect it has is reversible**: a disposable instance the test creates and destroys (database container, temporary git repo, temporary directory). Shared or live systems (shared databases and services, any external API) are never touched by a test. When a counterpart can't run disposable, that test is not written: report it to the user.
- No snapshot tests: they assert that output changed, not that it is correct.
- No fixed delays (`sleep`, `setTimeout`, `Thread.Sleep`) to wait for async work; await it, or use the framework's wait-until helper (`findBy*`, `waitFor`).
- Add a test dependency (mocking library, assertion library, test runner, Testcontainers, Playwright) only after the user approves it.

## Naming standard

| | Rule | Example |
|---|---|---|
| Test class (and its file) or top-level group | `Describe_<UnitName>`, the exact name of the class, module, or component under test | `Describe_AccountService` |
| Test | `It_Should_<behavior>`, stating the behavior that should happen | `It_Should_Throw_A_ValidationException_When_The_Amount_Is_Negative` |

Adapt the form to the language, keeping the words:

- Frameworks with `describe`/`it` blocks (Jest, Vitest, Mocha): the file keeps the runner's pattern (`<UnitName>.test.ts`), the top-level block is `describe('<UnitName>')`, tests are `it('should <behavior>')`, nested `describe` blocks group scenarios.
- Runners with configurable discovery: configure them to the standard instead of renaming tests (pytest, in `pyproject.toml`: `python_files = ["describe_*.py"]`, `python_classes = ["Describe_*"]`, `python_functions = ["it_should_*"]`).
- Runners with a fixed prefix or suffix (Go `TestXxx` in `_test.go`): keep it and put the standard after it (`TestDescribe_AccountService`, subtest `t.Run("It_Should_…")`).
- File names follow the language's casing (`describe_account_service.py`).

## Test doubles

| Code | Unit under test | Test doubles |
|---|---|---|
| Back end (API, services, domain, CLI and TUI logic) | One class or module | Every dependency with logic of its own (injected service, client, repository). A dependency's own logic gets its own `Describe_<DependencyName>`. Trivial collaborators with no logic (DTOs, records, plain mappers) are used for real |
| Front end (UI components, hooks) | One component or hook, with its own child components, hooks, and utilities running for real | Only the I/O boundary: API clients, data-store hooks that fetch, browser APIs the test environment lacks |

Doubles come from the project's mocking library, or a hand-written fake when it has none.

## What gets a test

Each behavior is tested once, where it lives; a test that repeats another's coverage is cost without protection.

- **The unit that owns a rule tests its variations.** A layer that forwards to it (view, window, controller, entry point) gets one test that the wiring reaches it, plus tests of its own logic. A key's action resolved in a key-binding class: every key and context in its tests; the window: one test that a key runs its action.
- **Data gets one test of the property that matters, not one assertion per value.** Default configuration, constant tables, theme colors, resource strings: one test that the defaults round-trip through the config writer and binder without warnings, or that every key has a value in each language. Never one test or row per default value, nor `Exactly_<N>_Items` counts.
- **A parameterized row exercises a path no other row does.** Rows that differ only in data the code passes through unchanged (each language when only the comment text varies, each value of a list copied as-is) are one row.
- **An adapter with an integration test** keeps unit tests only for what the real counterpart can't produce (missing executable, failed process, unexpected exit code, malformed output). Its success paths and the exact arguments it passes are proven by the integration test.
- **Tests describe what the code does now.** A test asserting that a removed or former behavior stays absent (an old key that no longer quits) exists only as a bug's reproducing test; how tests change with a behavior is in `acam-dev:tdd`.

## Writing a test

- **Test observable behavior**: return values, rendered output, state visible from outside, calls that leave the unit. Never assert on private members or internal state.
- One test per behavior; a parameterized test when the same behavior is checked across inputs that take different paths.
- Query UI by what a user perceives, most to least preferred: accessible role and name, label, text, test id. Never by CSS class or DOM structure. Drive interactions through the framework's user-event simulation.
- Each test reads arrange → act → assert. A private factory (`CreateService()`) wires the unit under test; small helpers hold repeated arrange steps; shared doubles are reset in the per-test setup.
- Assert with the most specific matcher (`toHaveBeenCalledWith`, `toBeDisabled`, `Assert.AreEqual`), never a bare truthy check. Assert an exception by its exact type, then its content, with the framework's throw assertion instead of a try/catch.
- Test files mirror the source path in the project's test location (`src/Core/Accounts/AccountService.cs` → `src/Core.Tests/Accounts/Describe_AccountService.cs`; `src/clients/accountClient.ts` → co-located `src/clients/accountClient.test.ts` when the project keeps tests next to the code). When the unit's test file already exists, add to it.

## Integration and functional tests

An integration test is written when the change:
- adds an adapter to an external system (repository, external API client, CLI runner) or changes an existing adapter's contract: the adapter's tests against its real counterpart;
- fixes a bug whose cause sits between components, where unit tests with doubles can't reproduce it: the bug's reproducing test is an integration test.

A functional test is written when the work or the user asks for it. Both come after the code they exercise exists, except a bug's reproducing test, which comes first (`acam-dev:tdd`, Bug fix).

| Kind | Exercises | Runs for real | Faked |
|---|---|---|---|
| Integration | One adapter (repository, external API client, CLI runner) against its real counterpart | Database in a container (Testcontainers), `git` in a temporary repo, the file system | Nothing on the adapter's path |
| Functional | One requirement scenario through the app's real entry point: HTTP (`WebApplicationFactory`, supertest), CLI process, browser (Playwright) | The whole app, with its database as a disposable container | Every shared or live system the app calls (external APIs, email, OAuth providers, other internal services) |

- They live in their own test project or folder (`src/<Project>.IntegrationTests`, `src/<Project>.FunctionalTests`, `e2e/`) with their own command, recorded in the README; the unit suite stays free of them.
- A functional test implements its scenario's given / when / then as arrange / act / assert, one test per scenario: `Describe_<Capability>`, `It_Should_<scenario outcome>`.
- Each test proves something no other test proves. A scenario whose path an existing functional test already exercises extends that test (a new assertion or case); a behavior a unit or integration test already proves gets no functional test, whatever the work lists: name the covering test in the report.
- Each test creates its own disposable counterpart (fresh container database, new temporary repo or directory) and destroys it in teardown, which runs even when the test fails.
- The code already exists, so confirm each test can fail: break its key assertion's expected value once, see it red, restore it.
