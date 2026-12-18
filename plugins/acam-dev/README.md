# acam-dev

Claude Code plugin for software development projects, in any language.

- **Coding behaviors**, injected into every session and every subagent: test-first work (TDD), a testing standard, design principles, documentation kept true to the code, no comments by default, `.editorconfig` compliance, the Boy Scout Rule, secrets kept out of committed files, architecture, UX/UI, and change reviews, and manual tests in the running app.
- **Skills**, loaded by Claude before the work they cover:

| Skill | Covers |
|---|---|
| `acam-dev:tdd` | Red, green, refactor on every change to production code |
| `acam-dev:testing` | How each test is named, written, and organized |
| `acam-dev:design-principles` | How code is designed and placed in the architecture |
| `acam-dev:documentation` | README, CLAUDE.md, architecture and decision docs |
| `acam-dev:architecture-review` | The design direction for an upcoming change, before it is planned |
| `acam-dev:ux-review` | The UX/UI direction for an upcoming change, from the project's UX/UI reference it keeps |
| `acam-dev:change-review` | Review of a branch, commit range, or uncommitted work against the behaviors |
| `acam-dev:manual-test` | Manual and exploratory test of a change in the running app |
| `acam-dev:new-dev-project-setup` | Interview, scaffolding, and docs of a new project (`/acam-dev:new-dev-project-setup`) |

## Requirements

- [Claude Code](https://claude.com/claude-code).
- Windows: [Git for Windows](https://git-scm.com/downloads/win), whose `sh` runs the plugin's hook. A session started without it shows a warning asking to install it.

## Installation

1. In Claude Code, add the `acamti` marketplace from this repository's HTTPS clone URL, then install the plugin:

   ```
   /plugin marketplace add <repository URL>
   /plugin install acam-dev@acamti
   ```

   Install it for each development project (project scope) rather than for your user account: its behaviors then apply only to code projects.

2. Turn on auto-update: in `/plugin`, open the **Marketplaces** tab, select `acamti`, and turn auto-update on. Each new version then reaches the project on its own.

3. Start a new session in the project. Its first context holds the coding behaviors.

Without auto-update, `/plugin marketplace update acamti` fetches the latest version.

## Starting a new project

In an empty project folder, run `/acam-dev:new-dev-project-setup`. Claude interviews you to an approved brief (purpose, scope, data, Docker and pipelines, stack, architecture, license…), recommends the stack that best fits the project's needs from current community practice, asks the rest in that stack's own conventions, shows each code base's folder tree for confirmation, scaffolds it on the latest stable SDKs, writes its README, CLAUDE.md, and `project-brief.md` (problem, users, MVP scope, milestones), then builds, tests, and starts it once.

When the setup hits a problem in the plugin itself (a stack trap, a wrong or missing instruction), it drafts an issue describing each problem and its fix, and, once you approve it, opens that issue in the repository the plugin was installed from, using the access your session has to that host.

## Project rules

A project's `CLAUDE.md` adds its own specifics to the behaviors: build, test, and run commands, its architecture rule, and sanctioned exceptions.

## License

[MIT](LICENSE)
