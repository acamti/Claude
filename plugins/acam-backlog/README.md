# acam-backlog

Claude Code plugin that runs a development project's backlog in its tracker, from a need's writing to its testing.

- **Trackers**: an OpenProject project, an Azure DevOps project, the issues of a Gitea or GitHub repository, or markdown files on a `backlog` branch of the project's own git repository, chosen by the project's `.claude/backlog.json` (format: [shared/config.md](shared/config.md)).
- **Order**: the backlog is one ordered list of stories and Bugs, the first one developed next. Each new item is placed once: a Bug by its severity and likelihood, a story by its value against its effort, at the place you confirm. After that, only you move it ([shared/placement.md](shared/placement.md)).
- **Delivery**: a story or a standalone Bug is planned by agents whose questions reach you in chat (UX/UI direction, then architecture, both recorded on the story, then its Tasks; the decisions are committed on its branch), then developed, reviewed, and tested by hand by agents until it is Tested, every step and finding recorded in the tracker. How to develop, review, and test follows the coding practice in context.
- **Skills**:

| Skill | Covers |
|---|---|
| `acam-backlog:backlog-setup` | Tracker configuration, scope, and Epics of a project's backlog (`/acam-backlog:backlog-setup`) |
| `acam-backlog:epic` | Epics, after an interview |
| `acam-backlog:user-story` | User stories, after an interview; a feature developed right away, recorded as a closed story |
| `acam-backlog:bug` | Bugs and design debt |
| `acam-backlog:task` | Technical Tasks of a story or Bug |
| `acam-backlog:backlog` | The whole backlog loaded into context, its changes, edits across it, and items moved at your request |
| `acam-backlog:migrate-backlog` | A backlog's open work (or all of it) moved to another tracker, verified, and the project switched to it |
| `acam-backlog:deliver-story` | End-to-end delivery of a story or Bug, the backlog's first item by default (`/acam-backlog:deliver-story [id]`) |
| `acam-backlog:fix-bugs` | Every open Bug of the backlog fixed one after the other by priority, those filed meanwhile included, on one Bug branch or directly on the integration branch (`/acam-backlog:fix-bugs`) |
| `acam-backlog:develop-story` | Development phase, run by the `story-developer` or `story-senior-developer` agent |
| `acam-backlog:review-story` | Change review phase, run by the `story-reviewer` agent |
| `acam-backlog:test-story` | Manual test phase, run by the `story-tester` agent |

- **Agents** of `deliver-story` and `fix-bugs`, each on the model its work needs:

| Agent | Work | Model, effort |
|---|---|---|
| `story-ux-designer` | UX/UI direction of a story | Opus, medium |
| `story-architect` | Architecture orientation and blockers of a story | Opus, high |
| `story-planner` | Tasks of a story; the route of existing Tasks that state none | Opus, high |
| `story-developer` | Work items whose route is `known`: the Task writes the whole how, or the Bug is plain (a visible defect with an exact target) | Sonnet, high |
| `story-senior-developer` | Work items whose route is `open`: the how is found while developing; it also finishes the small `known` ones that follow | Opus, medium |
| `story-reviewer` | Change review | Opus, high |
| `story-tester` | Manual test | Opus, high |

## Requirements

- [Claude Code](https://claude.com/claude-code).
- Python 3.9 or later, callable as `python`, `python3`, or `py -3`; each session finds it. It runs the plugin's scripts on its standard library.
- Git, for delivery branches; the `files` tracker needs git 2.31 or later, and 2.42 or later to create its backlog branch.
- Windows: [Git for Windows](https://git-scm.com/downloads/win), whose `sh` runs the plugin's hook. Each session checks for it and asks the user to install it when it is missing.
- For OpenProject or Azure DevOps: a project there and a command that prints an API token (`token_command` in `.claude/backlog.json`).
- For Gitea: a repository with issues, issue dependencies, and the wiki enabled (and projects, for a board), on an instance whose API serves repository projects (Gitea 28 does), and a command that prints an access token with write access to it.
- For GitHub (github.com or GitHub Enterprise Server): a repository with issues enabled, a command that prints a token with write access to its issues and to the owner's projects (a classic token with the `repo` and `project` scopes), and git, which reads and writes the wiki page holding the project description.

## Installation

1. In Claude Code, add the `acamti` marketplace from this repository's HTTPS clone URL, then install the plugin:

   ```
   /plugin marketplace add <repository URL>
   /plugin install acam-backlog@acamti
   ```

   Install it for each development project (project scope).

2. Turn on auto-update: in `/plugin`, open the **Marketplaces** tab, select `acamti`, and turn auto-update on. Each new version then reaches the project on its own.

3. In the project, run `/acam-backlog:backlog-setup`. Claude asks for the tracker, writes `.claude/backlog.json`, and sets up the backlog.

Without auto-update, `/plugin marketplace update acamti` fetches the latest version.

## Upgrading from 1.x

- The backlog has no versions any more: the scope rule naming the `MVP` and `Later` versions leaves the project's root CLAUDE.md the next time `acam-backlog:backlog` loads the backlog. Versions already in the tracker stay there, unread.
- `prioritize-backlog` is gone: new items are placed when they are created, and `acam-backlog:backlog` moves the ones you ask for.

## Notifications

`deliver-story` and `fix-bugs` report their progress in chat. Add `notify.command` to `.claude/backlog.json` to also send each message elsewhere (a chat webhook, ntfy, a script): see [shared/config.md](shared/config.md).

## License

[MIT](LICENSE)
