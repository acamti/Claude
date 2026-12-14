---
name: new-dev-project-setup
description: Set up a new dev project in the session's folder — interview the user to an approved brief, create each code base's folders, scaffold it on its stack and architecture style with the latest SDKs, and write the README and CLAUDE.md content. Use whenever the user runs /acam-dev:new-dev-project-setup or asks to set up, bootstrap, or scaffold a new dev project, app, API, or front end.
---

# New project setup

Turn the session's folder into a ready-to-code project: an approved brief, and every code base scaffolded so that it builds and opens in any IDE. `<skill dir>` = `${CLAUDE_PLUGIN_ROOT}/skills/new-dev-project-setup`; `<Project>` = the session's root folder.

## Hard rules

- **Ask until it's solid.** Stop and ask whenever an answer is missing, vague, or contradicts another; go as many rounds as needed. Build nothing before the user approves the brief.
- **The user confirms each code base's folder tree** (shown as a tree) before scaffolding, every time.
- A `<Project>` that already holds source code: stop and ask, since this skill sets up projects with no code yet.
- Existing `CLAUDE.md` and `.claude/settings.json` content stays as written; this skill adds its sections to `CLAUDE.md` around it.
- Git is the user's: no `git init`, commit, branch, or remote. A `.gitignore` is written only when `<Project>` is a git repo.
- Databases and hosting are provisioned outside this skill: the brief records the need, and the report asks the user for what the code must receive.
- No placeholder classes or empty domain code: only the files the toolchain needs to build, run, and test.

## Procedure

1. **Read** what `<Project>` already holds (`CLAUDE.md`, `README.md`, `.claude/settings.json`): facts there count as answers.
2. **Interview** — read `<skill dir>/interview.md` and follow it to an approved brief.
3. **Layout** — per code base, show the folder tree from its architecture style (Architecture styles, Folder layout) and wait for confirmation.
4. **Versions** — look up the latest stable SDK/framework/CLI on the web; compare with `dotnet --list-sdks`, `node -v`, `uv --version`, etc. When this machine is behind, stop and ask the user to install or update it, then re-check.
5. **Scaffold** each code base (Scaffolding), then add the standard files (Folder layout).
6. **Docs** — from the brief, write each code base's README with `acam-dev:documentation` (its README format; a database the brief needs is listed with "connection details to come" until the user supplies them), and the CLAUDE.md files (Claude structure).
7. **Verify** each code base: build, run its tests, and start it once (stop it after it serves). A code base needing a database without its connection details yet: build and test only. Fix until clean; return to step 5 for any scaffold gap.
8. **Plugin suggestions** — when steps 1–7 hit a stack trap or an instruction of this plugin that was wrong, missing, or unclear, write `<Project>/acam-dev-plugin-suggestion.md`: one section per problem with what happened, the plugin file concerned, and the suggested fix (a stack trap as a ready-to-paste section for `stack-notes.md`).
9. **Report** — code base paths; each database the brief needs, with what the user must supply (host, port, database name, user, and where the secret goes: the gitignored file or secret store the code reads); and, when step 8 wrote the suggestion file, its path, with the suggestion to open an issue from it in the plugin's repository.

## Architecture styles

The interview recommends one per code base; the user decides. Unit names are defaults, adjusted in the confirmed tree.

| Style | Fits | Units and references |
|---|---|---|
| Single script | One task, no persistent state | One script file and its test file |
| Single project | Small app, one concern | One project; folders by functional area |
| Core-centered layers | App with I/O worth isolating (git, database, files) | `Api`/`App` → `Core`, `Infrastructure`; `Infrastructure` → `Core`; `Core` references nothing |
| Clean architecture | Rich business rules, several entry points | `Domain` (references nothing), `Application` → `Domain`, `Infrastructure` → `Application`, `Api`/`App` → `Application` and `Infrastructure` (composition only) |
| Vertical slices | Many independent features | One project, or the units of a layered style; a feature is `<Domain>/<Feature>/` holding everything it needs, in each unit |

## Scaffolding

Every stack follows these rules, with the stack's own conventions from general knowledge. For a stack with a section in `<skill dir>/stack-notes.md` (preferences and known traps for it), read that section first and follow it exactly.

- The latest stable SDK and framework, created with the official scaffolder (`dotnet new`, `npm create vite@latest`, `ng new`, `uv init`…). Where none exists, build the minimal standard project files and ask about anything uncertain.
- One project or package per unit of the confirmed tree where the stack has a project unit (`.csproj`, workspace package, Python package); folders under `src/` otherwise.
- Each source project gets its tests where the stack's convention puts them (`src/<Unit>.Tests`, co-located `*.test.ts`, `tests/`), with test discovery configured to the naming standard of `acam-dev:testing` where the runner allows it.
- Each project's manifest holds its own settings: keep the config files the scaffolder generates, and add no shared build-config layer across projects on top of them (`Directory.Build.props`, `Directory.Packages.props`, `global.json`).
- When the stack has a solution or workspace file, the IDE shows the root files (`.editorconfig`, `.gitignore`, `CLAUDE.md`, `README.md`) and the `.docker/` and `.pipelines/` files in it.
- Every package on its latest stable version.
- Remove the scaffolder's demo content (sample classes, endpoints, pages, counters, logos, sample tests) while keeping the app building and starting, and the test run passing with no tests.

## Folder layout

| Code bases | Code base folder |
|---|---|
| One | `<Project>` itself |
| Several | `<Project>/<Spec>` each, `<Spec>` from the brief (`Api`, `Web`, `Collector`) |

`<Project>/LICENSE`, once for the whole project, holds the full standard text of the brief's license with the current year and the copyright holder; a brief with no license gets no `LICENSE` file.

Per code base:

```
.docker/         per interview: stays empty, Dockerfile, or Dockerfile + compose.yaml
.pipelines/      .gitkeep until a pipeline exists
src/             all source, one folder per project; a stack whose convention uses another source root (Go `cmd/` + `internal/`, Ruby `lib/`) uses it instead
.gitignore       git repo only: from the stack's generator (`dotnet new gitignore`, scaffolder's own), plus `.env` and the local secret files the stack uses (`.env.local`…); for a code base at `<Project>` itself, merged into an existing root `.gitignore`
.editorconfig    the community standard of the stack, unless stack-notes.md names a file
README.md        the README format of `acam-dev:documentation`
CLAUDE.md        see Claude structure
<solution or manifest file>   .slnx, package.json, pyproject.toml…
```

## Claude structure

| Code bases | Files |
|---|---|
| One | `<Project>/CLAUDE.md` (root file) |
| Several | `<Project>/CLAUDE.md` with the project-wide rules (purpose, participants, UI language, conventions shared by all code bases, the code base list with each one's role), plus `<Project>/<Spec>/CLAUDE.md` for each code base with rules of its own: its overrides of the root rules, its architecture rule, and its stack-specific commands |

- The root file opens with the project name and one-sentence purpose; its Pointers hold the doc map seeded with `README.md` (format in `acam-dev:documentation`, The doc map); a code base's own CLAUDE.md holds its own map.
- Each code base's CLAUDE.md holds its **architecture rule** under How to work here, which `acam-dev:design-principles` reads before placing any code:

  ```markdown
  - Architecture: <style>.
    - Units: `<Unit>` (<role>), … ; references: `<Unit>` → `<Unit>`, … ; `<Unit>` references nothing.
    - A feature's code: <where each part goes, e.g. `Core/<Area>/` for logic, `Infrastructure/<Area>/` for I/O>.
    - A new feature follows the folder shape of an existing one.
  ```

- The plugin's SessionStart hook injects the coding behaviors every project follows (`${CLAUDE_PLUGIN_ROOT}/hooks/behaviors.md`: TDD, testing standard, design principles, documentation, comments, .editorconfig, Boy Scout Rule, secrets), so CLAUDE.md holds only this project's rules: its architecture rule, its build, test, and run commands, the topics its subsystem docs own, and any test convention or sanctioned exception specific to it.
