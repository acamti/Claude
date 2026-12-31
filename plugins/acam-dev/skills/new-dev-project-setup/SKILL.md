---
name: new-dev-project-setup
description: Set up a new dev project in the session's folder — interview the user to an approved brief, create each code base's folders, scaffold it on its stack and architecture style with the latest SDKs, and write the README and CLAUDE.md content. Use whenever the user runs /acam-dev:new-dev-project-setup or asks to set up, bootstrap, or scaffold a new dev project, app, API, or front end.
---

# New project setup

Turn the session's folder into a ready-to-code project: an approved brief, and every code base scaffolded so that it builds and opens in any IDE. `<skill dir>` = `${CLAUDE_SKILL_DIR}`; `<Project>` = the session's root folder.

## Hard rules

- **Ask until it's solid.** Stop and ask whenever an answer is missing, vague, or contradicts another; go as many rounds as needed. Build nothing before the user approves the brief.
- **The user confirms each code base's folder tree** (shown as a tree) before scaffolding, every time.
- A `<Project>` that already holds source code: stop and ask, since this skill sets up projects with no code yet.
- Existing `CLAUDE.md` and `.claude/settings.json` content stays as written; this skill adds its sections to `CLAUDE.md` around it.
- Git is the user's: no `git init`, commit, branch, or remote.
- `<Project>` holds only the project: suggestions about this plugin go to its repository as an issue (step 8).
- Databases and hosting are provisioned outside this skill: the brief records the need, and the report asks the user for what the code must receive.
- No placeholder classes or empty domain code: only the files the toolchain needs to build, run, and test.
- No shared build-config layer across projects (`Directory.Build.props`, `Directory.Packages.props`, `global.json`): each project's manifest holds its own settings.

## Procedure

1. **Read** what `<Project>` already holds (`CLAUDE.md`, `README.md`, `.claude/settings.json`): facts there count as answers.
2. **Interview** — read `<skill dir>/interview.md` and follow it to an approved brief. Once a code base's stack is chosen, read that stack's section in `<skill dir>/stack-notes.md`, when it has one: its preferences settle interview choices, and its Interview questions are asked.
3. **Layout** — per code base, show the folder tree from its architecture style (Architecture styles, Folder layout) and wait for confirmation.
4. **Versions** — look up the latest stable SDK, framework, CLI, and package versions (Research) and compare them with this machine's toolchain. When this machine is behind, stop and ask the user to update it, then re-check.
5. **Scaffold** each code base (Scaffolding), then add the standard files (Folder layout).
6. **Docs** — from the brief, write `<Project>/project-brief.md` (Folder layout), each code base's README with `acam-dev:documentation` (its README format; a database the brief needs is listed with "connection details to come" until the user supplies them), the CLAUDE.md files (Claude structure), and per code base, in its `docs/adr/` with the ADR format of `acam-dev:documentation`, one ADR for each of its stack, its architecture style, and its database engine when it has one: the needs it was chosen from as Context, the choice (with its conventions and their sources, for the stack) as Decision, the candidates set aside and why under Consequences.
7. **Verify** each code base: build, run its tests, build its Docker image when it has one, and start it once in the way its shape allows, then stop it. A code base this machine can only build (one needing a database without its connection details yet, a display, or an emulator): build and test, and the report says so. Fix until clean, returning to step 5 for any scaffold gap; ask the user when a fix would change the brief or the confirmed tree.
8. **Plugin suggestions** — when steps 1–7 hit a stack trap or an instruction of this plugin that was wrong, missing, or unclear, you open the issue for it; the user only approves:
   1. Draft one issue in the conversation: title `new-dev-project-setup: <stacks or topic>`, body with one section per problem — what happened, the plugin file concerned, and the suggested fix (a stack trap as a ready-to-paste section for `stack-notes.md`).
   2. Find the plugin's repository: the `Source` of its marketplace in `claude plugin marketplace list`; for a local folder, its git remote (`git -C <folder> remote get-url origin`).
   3. Show the draft and the repository, and ask the user (`AskUserQuestion`) whether to open it. Declined: drop it.
   4. Accepted: open it with the credentials this session has for that host — on GitHub, `gh issue create --repo <owner>/<repo> --title "<title>" --body-file -` with the body on stdin; elsewhere, the forge's CLI or issues API. Check by reading back the issue URL. When no credential works, tell the user how to give this session access (`gh auth login`, or a token for the forge's API), then retry.
9. **Report** — code base paths; each database the brief needs, with what the user must supply (host, port, database name, user, and where the secret goes: the gitignored file or secret store the code reads); and, when step 8 opened an issue, its URL.

## Research

The interview's stack recommendation and conventions, and step 4's versions, come from current sources searched at run time.

- Before the first search, load `WebSearch` and `WebFetch` (`ToolSearch` with `select:WebSearch,WebFetch`). When they are unavailable or fail, tell the user, go on from general knowledge, and mark each convention and version in the brief `unverified`.
- Run each code base's research in a subagent (`Agent` tool) that returns only its findings with their source URLs, keeping fetched pages out of this session's context; without the `Agent` tool, run it here.
- Package versions come from the stack's registry (`npm view <pkg> version`, `dotnet package search <pkg> --exact-match`, `pip index versions <pkg>`, `go list -m -versions <module>`, `cargo search <crate>`); SDK and runtime versions from the official release page.

## Architecture styles

The interview recommends one per code base, in the chosen stack's idiom; the user decides. Unit names below are defaults, renamed to the stack's own conventions and adjusted in the confirmed tree.

| Style | Fits | Units and references |
|---|---|---|
| Single script | One task, no persistent state | One script file and its test file |
| Single project | Small app, one concern | One project; folders by functional area |
| Core-centered layers | App with I/O worth isolating (git, database, files) | `Api`/`App` → `Core`, `Infrastructure`; `Infrastructure` → `Core`; `Core` references nothing |
| Clean architecture | Rich business rules, several entry points | `Domain` (references nothing), `Application` → `Domain`, `Infrastructure` → `Application`, `Api`/`App` → `Application` and `Infrastructure` (composition only) |
| Vertical slices | Many independent features | One project, or the units of a layered style; a feature is `<Domain>/<Feature>/` holding everything it needs, in each unit |

## Scaffolding

Every stack follows these rules, with the community conventions the brief recorded for it. A stack with a section in `<skill dir>/stack-notes.md` follows that section exactly, above both.

- The latest stable SDK and framework, created with the official scaffolder (`dotnet new`, `npm create vite@latest`, `ng new`, `uv init`…). Where none exists, build the minimal standard project files and ask about anything uncertain.
- With several code bases, run each one's commands in a subshell from its absolute path, `( cd "<absolute path>" && … )` (PowerShell: `Push-Location "<absolute path>"; …; Pop-Location`): the shell's working directory persists between calls, so a bare `cd` lands the next code base inside this one.
- One project or package per unit of the confirmed tree where the stack has a project unit (`.csproj`, workspace package, Python package); folders under `src/` otherwise.
- Each source project gets its tests where the stack's convention puts them (`src/<Unit>.Tests`, co-located `*.test.ts`, `tests/`), with test discovery configured to the naming standard of `acam-dev:testing` where the runner allows it.
- Keep the config files the scaffolder generates in each project.
- When the stack has a solution or workspace file, the IDE shows the root files (`.editorconfig`, `.gitignore`, `CLAUDE.md`, `README.md`) and the files of `.docker/` and `.pipelines/` when the code base has them.
- Every package on its latest stable version.
- Remove the scaffolder's demo content (sample classes, endpoints, pages, counters, logos, sample tests) while keeping the app building and starting, and the test run passing with no tests.

## Folder layout

| Code bases | Code base folder |
|---|---|
| One | `<Project>` itself |
| Several | `<Project>/<Spec>` each, `<Spec>` from the brief (`Api`, `Web`, `Collector`) |

`<Project>/LICENSE`, once for the whole project, holds the brief's license text fetched from `https://raw.githubusercontent.com/spdx/license-list-data/main/text/<SPDX id>.txt`, its copyright line filled with the current year and the copyright holder; when the fetch fails, ask the user for the text. A brief with no license gets no `LICENSE` file.

`<Project>/project-brief.md`, once for the whole project, keeps the brief's topics no other doc owns, one `##` section each: Problem, Users, MVP scope (with what is explicitly later), Milestones (with target dates). The README and CLAUDE.md own the other topics.

Per code base:

```
.docker/         only when the brief gives the code base Docker: its Dockerfile, plus compose.yaml when the brief asks for it
.pipelines/      only when the brief gives the code base CI/CD pipelines: .gitkeep until a pipeline exists
docs/adr/        the code base's ADRs, starting with those of step 6
src/             all source, one folder per project; a stack whose convention uses another source root (Go `cmd/` + `internal/`, Ruby `lib/`) uses it instead
.gitignore       written whether or not <Project> is a git repo: the stack's generator output (`dotnet new gitignore`, scaffolder's own), adapted to this project — the local secret files its code reads (`.env`, `.env.local`…) and the build, cache, and tool output of what the brief chose (coverage reports, Docker, IDE files); for a code base at `<Project>` itself, merged into an existing root `.gitignore`
.editorconfig    the file stack-notes.md names for the stack, or else the community standard the brief recorded
README.md        the README format of `acam-dev:documentation`
CLAUDE.md        see Claude structure
<solution or manifest file>   .slnx, package.json, pyproject.toml…
```

## Claude structure

| Code bases | Files |
|---|---|
| One | `<Project>/CLAUDE.md` (root file) |
| Several | `<Project>/CLAUDE.md` with the project-wide rules (purpose, participants, UI language, conventions shared by all code bases, the code base list with each one's role), plus `<Project>/<Spec>/CLAUDE.md` for each code base with rules of its own: its overrides of the root rules, its architecture rule, and its stack-specific commands |

- The root file opens with the project name and one-sentence purpose; its Pointers hold the doc map seeded with `README.md`, `project-brief.md`, and, for a single code base, `docs/adr/` (format in `acam-dev:documentation`, The doc map); a code base's own CLAUDE.md holds its own map, with its `README.md` and `docs/adr/`.
- Each code base's CLAUDE.md holds its **architecture rule** under How to work here, which `acam-dev:design-principles` reads before placing any code:

  ```markdown
  - Architecture: <style>.
    - Units: `<Unit>` (<role>), … ; references: `<Unit>` → `<Unit>`, … ; `<Unit>` references nothing.
    - A feature's code: <where each part goes, e.g. `Core/<Area>/` for logic, `Infrastructure/<Area>/` for I/O>.
    - A new feature follows the folder shape of an existing one.
  ```

- The plugin's SessionStart hook injects the coding behaviors every project follows (`${CLAUDE_PLUGIN_ROOT}/hooks/behaviors.md`), so CLAUDE.md holds only this project's rules: its architecture rule, its build, test, and run commands, the topics its subsystem docs own, and any test convention or sanctioned exception specific to it.
