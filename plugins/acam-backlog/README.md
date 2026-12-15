# acam-backlog

Claude Code plugin that runs a development project's backlog in its tracker, from a need's writing to its testing.

- **Trackers**: an OpenProject project, an Azure DevOps project, or markdown files on a `backlog` branch of the project's own git repository, chosen by the project's `.claude/backlog.json` (format: [shared/config.md](shared/config.md)).
- **Delivery**: a story or a standalone Bug is planned, then developed, reviewed, and tested by hand by agents until it is Tested, every step and finding recorded in the tracker. How to develop, review, and test follows the coding practice in context.
- **Skills**:

| Skill | Covers |
|---|---|
| `acam-backlog:backlog-setup` | Tracker configuration, scope, versions, and Epics of a project's backlog (`/acam-backlog:backlog-setup`) |
| `acam-backlog:epic` | Epics, after an interview |
| `acam-backlog:user-story` | User stories, after an interview |
| `acam-backlog:bug` | Bugs and design debt |
| `acam-backlog:task` | Technical Tasks of a story or Bug |
| `acam-backlog:backlog` | The whole backlog loaded into context, its changes, and edits across it |
| `acam-backlog:prioritize-backlog` | Development order by dependencies and value (`/acam-backlog:prioritize-backlog`) |
| `acam-backlog:deliver-story` | End-to-end delivery of a story or Bug (`/acam-backlog:deliver-story <id>`) |
| `acam-backlog:develop-story` | Development phase, run by the `story-developer` agent |
| `acam-backlog:review-story` | Change review phase, run by the `story-reviewer` agent |
| `acam-backlog:test-story` | Manual test phase, run by the `story-tester` agent |

## Requirements

- [Claude Code](https://claude.com/claude-code).
- Python 3 on the `PATH` as `python`, which runs the plugin's scripts (standard library only).
- Git, for the `files` tracker and for delivery branches.
- Windows: [Git for Windows](https://git-scm.com/downloads/win), whose `sh` runs the plugin's hook. A session started without it shows a warning asking to install it.
- For OpenProject or Azure DevOps: a project there and a command that prints an API token (`token_command` in `.claude/backlog.json`).

## Installation

1. Clone this repository:

   ```sh
   git clone <repository URL>
   ```

2. In Claude Code, add the marketplace held in the clone's `plugins` folder, then install the plugin:

   ```
   /plugin marketplace add <clone path>/plugins
   /plugin install acam-backlog@acamti
   ```

   Install it for each development project (project scope).

3. In the project, run `/acam-backlog:backlog-setup`. Claude asks for the tracker, writes `.claude/backlog.json`, and sets up the backlog.

To update, run `git pull` in the clone, then `/plugin marketplace update acamti`.

## Notifications

`deliver-story` reports its progress in chat. Add `notify.command` to `.claude/backlog.json` to also send each message elsewhere (a chat webhook, ntfy, a script): see [shared/config.md](shared/config.md).

## License

[MIT](LICENSE)
