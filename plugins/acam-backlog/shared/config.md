# Tracker configuration

Read by backlog-setup, for the locked statuses, and whenever a command stops on the file, its token, a name, or the files tracker's git. `scripts/tracker.py` reads `.claude/backlog.json`, found from the working directory upward, else in `$CLAUDE_PROJECT_DIR`; `tracker.py --config <file> <verb>` reads that file instead, for the project in the working directory (migrate-backlog's other tracker). The file is committed with the project and holds names and commands only; the token comes from `token_command`.

| Key | Value |
|---|---|
| `tracker` | `openproject` (an OpenProject project), `azuredevops` (an Azure DevOps project), `gitea` (the issues of a Gitea repository), `github` (the issues of a GitHub repository), or `files` (markdown files on a branch of the project's own repository) |
| `language` | The language of everything written to the tracker (`language.md`, beside this file): `en` (default), or a language with a table in `languages/` (`fr`) |
| `openproject` | With `tracker` `openproject`: its section (OpenProject) |
| `azuredevops` | With `tracker` `azuredevops`: its section (Azure DevOps) |
| `gitea` | With `tracker` `gitea`: its section (Gitea) |
| `github` | With `tracker` `github`: its section (GitHub) |
| `files` | Optional, with `tracker` `files`: its section (Files) |
| `notify.command` | Optional. A command that sends one notification to the user, run in `sh` by `scripts/notify.py`; `{file}` becomes the quoted path of a UTF-8 file holding the message, and exit code 0 means sent. Notifications always reach the user in chat; this command also sends each one elsewhere |

## Statuses

The 8 delivery statuses (In progress, Developed, In testing, Tested, Test failed, On hold, Closed, Rejected) **lock** an item: changing it, or adding a story or Bug under it, needs the user's approval, and so does adding a Task under a Closed or Rejected one. Every other status is **free**: an item not started yet, edited without the user's approval and ranked in the backlog.

## OpenProject

```json
{
  "tracker": "openproject",
  "language": "fr",
  "openproject": {
    "url": "https://openproject.example.com",
    "project": "<project identifier>",
    "token_command": "printenv OPENPROJECT_TOKEN",
    "types": {"Epic": "Epic", "User story": "User story", "Bug": "Bug", "Task": "Task"},
    "statuses": {"In progress": "In progress", "Developed": "Developed", "In testing": "In testing",
                 "Tested": "Tested", "Test failed": "Test failed", "On hold": "On hold",
                 "Closed": "Closed", "Rejected": "Rejected"},
    "priorities": {"Low": "Low", "Normal": "Normal", "High": "High", "Immediate": "Immediate"},
    "board": "Story board"
  },
  "notify": {
    "command": "curl -fsS -H 'Content-Type: text/plain; charset=utf-8' --data-binary @{file} https://ntfy.example.com/dev"
  }
}
```

| Key | Value |
|---|---|
| `openproject.url` | The instance's base URL, the part before `/api/v3` |
| `openproject.project` | The project's identifier (the `<identifier>` in `/projects/<identifier>`), the project every command acts on |
| `openproject.token_command` | A command that prints the API token of the account the scripts act as, run in `sh` (Git Bash on Windows) at each script run |
| `openproject.types`, `statuses`, `priorities` | Every concept the skills use (the keys above, all required) mapped to its name in the tracker, even when identical. The keys are OpenProject 17's default names; `statuses` holds the delivery's statuses (Statuses) |
| `openproject.board` | Optional. The board the backlog is ranked on; its column holding the most items to rank gets their order. With no board set, ranking sets the priorities and reports the order in chat |

The skills and the scripts' arguments, specs, and output use the concepts; the scripts translate to and from the tracker's names. Any other name (a free status, a version) passes unchanged; a tracker name outside the mapping that reads as a concept prints as `<name> (unmapped)`. The same holds for Azure DevOps, Gitea, and GitHub.

## Azure DevOps

```json
{
  "tracker": "azuredevops",
  "language": "fr",
  "azuredevops": {
    "organization": "https://dev.azure.com/<organization>",
    "project": "<project name>",
    "token_command": "printenv AZURE_DEVOPS_PAT",
    "types": {"Epic": "Epic", "User story": "User Story", "Bug": "Bug", "Task": "Task"},
    "statuses": {"In progress": "Active", "Developed": "Developed", "In testing": "In testing",
                 "Tested": "Tested", "Test failed": "Test failed", "On hold": "On hold",
                 "Closed": "Closed", "Rejected": "Rejected"},
    "priorities": {"Low": "4", "Normal": "3", "High": "2", "Immediate": "1"},
    "board": "Stories"
  }
}
```

| Key | Value |
|---|---|
| `azuredevops.organization` | The organization's URL |
| `azuredevops.project` | The project's name, the project every command acts on |
| `azuredevops.token_command` | A command that prints a personal access token with Work Items read, write & manage and Project and Team read, run in `sh` at each script run |
| `azuredevops.types`, `statuses`, `priorities` | As OpenProject's. Each status is a state of every mapped type, so the project's process is an inherited one adding the delivery states Agile lacks; priorities are the Priority field's values `1` to `4` |
| `azuredevops.board` | Optional. The default team's board the backlog is ranked on (`Stories` shows User Stories, and Bugs when the team ranks Bugs with the requirements); its column holding the most items to rank gets their order, kept in the Stack Rank field |

Versions are the project's iterations; descriptions and comments are stored as Markdown.

## Gitea

```json
{
  "tracker": "gitea",
  "language": "fr",
  "gitea": {
    "url": "https://gitea.example.com",
    "repo": "<owner>/<repository>",
    "token_command": "printenv GITEA_TOKEN",
    "types": {"Epic": "type/Epic", "User story": "type/User story", "Bug": "type/Bug", "Task": "type/Task"},
    "statuses": {"In progress": "status/In progress", "Developed": "status/Developed", "In testing": "status/In testing",
                 "Tested": "status/Tested", "Test failed": "status/Test failed", "On hold": "status/On hold",
                 "Closed": "status/Closed", "Rejected": "status/Rejected"},
    "priorities": {"Low": "priority/Low", "Normal": "priority/Normal", "High": "priority/High", "Immediate": "priority/Immediate"},
    "board": "Backlog"
  }
}
```

| Key | Value |
|---|---|
| `gitea.url` | The instance's base URL, the part before `/api/v1` |
| `gitea.repo` | The repository, `<owner>/<name>`, whose issues hold the backlog |
| `gitea.token_command` | A command that prints an access token with the `write:issue` and `write:repository` scopes, of an account with write access to the repository, run in `sh` at each script run |
| `gitea.types`, `statuses`, `priorities` | As OpenProject's, each name an exclusive label `<scope>/<name>`, one scope per kind. Any other label of the statuses' scope is a free status: `New` (a new item), `Specified`, `Scheduled` |
| `gitea.board` | Optional. The repository's project the backlog is ranked on; its column holding the most items to rank gets their order |
| `gitea.columns` | Optional. The board's columns, in order, each with the statuses it holds: `{"<column>": ["<status>", ...]}`. By default Backlog (New, Specified, Scheduled), In progress (In progress, Developed, In testing, Test failed), Ready to review (Tested), Blocked (On hold), Completed (Closed, Rejected) |
| `gitea.wiki_page` | Optional. The wiki page holding the project description, `Backlog` by default |

An item is an issue carrying a type label. `tracker.py init` creates the labels the mapping and the columns name, and the board with its columns, all missing ones only; `check` also needs the repository's issues, issue dependencies, and wiki enabled, and its projects with a board. Versions are milestones; Closed and Rejected close the issue, any other status reopens it; the finish date is the issue's deadline. Gitea has no parent link: an item's parent and start date live in a footer ending its issue's body (`<!-- backlog:meta parent=12 start=2026-12-14 -->`, then `Parent: #12`), which the scripts write and strip together with everything after it. Each status change moves a User story's or Bug's card to its status's column; a dependency's reason is a comment on the dependent issue.

## GitHub

```json
{
  "tracker": "github",
  "language": "fr",
  "github": {
    "repo": "<owner>/<repository>",
    "token_command": "printenv GITHUB_TOKEN",
    "types": {"Epic": "type/Epic", "User story": "type/User story", "Bug": "type/Bug", "Task": "type/Task"},
    "statuses": {"In progress": "status/In progress", "Developed": "status/Developed", "In testing": "status/In testing",
                 "Tested": "status/Tested", "Test failed": "status/Test failed", "On hold": "status/On hold",
                 "Closed": "status/Closed", "Rejected": "status/Rejected"},
    "priorities": {"Low": "priority/Low", "Normal": "priority/Normal", "High": "priority/High", "Immediate": "priority/Immediate"},
    "board": "Backlog"
  }
}
```

| Key | Value |
|---|---|
| `github.url` | Optional. A GitHub Enterprise Server's base URL; `https://github.com` by default |
| `github.repo` | The repository, `<owner>/<name>`, whose issues hold the backlog |
| `github.token_command` | A command that prints a token of an account with write access to the repository: a classic token with the `repo` and `project` scopes. Run in `sh` at each script run; the wiki's git commands sign in with it too |
| `github.types`, `statuses`, `priorities` | As Gitea's: labels `<scope>/<name>`, one scope per kind, the scripts keeping one label per scope on an issue |
| `github.board` | Optional. The project (Projects) linked to the repository that the backlog is ranked on; its column holding the most items to rank gets their order |
| `github.columns` | Optional. As Gitea's: the board's columns, each an option of the project's `Status` field |
| `github.wiki_page` | Optional. The wiki page holding the project description, `Backlog` by default |

An item is an issue carrying a type label. `tracker.py init` creates the labels the mapping and the columns name, and the board linked to the repository with its `Status` columns and a board view, all missing ones only; `check` also needs the repository's issues enabled. Versions are milestones; an item's parent is its parent issue (sub-issues) and its dependencies are the issues it is blocked by, a dependency's reason being a comment on the dependent issue. Closed closes the issue as completed, Rejected as not planned, any other status reopens it. An item's start and finish dates live in a footer ending its issue's body (`<!-- backlog:meta start=2026-12-14 finish=2026-12-20 -->`), which the scripts write and strip together with everything after it. Each status change sets a User story's or Bug's `Status` to its status's column, and takes the card off the board when no column holds the status.

The project description is the wiki page, read and written with git, once the wiki has its first page (created in the browser; a private repository has a wiki on paid plans only). Without one, it is the repository's description: `describe` writes the description's first paragraph there, cut to 350 characters, only while the repository's description is empty, and keeps it otherwise.

## Files

```json
{"tracker": "files", "language": "fr"}
```

The backlog is markdown files (format: `files-tracker.md`, beside this file) on the orphan branch `backlog` of the project's repository, checked out as a git worktree in `.backlog/` at the root of its main working tree; the clone's `.git/info/exclude` hides it from the code branches. `tracker.py init "<project name>"` creates the branch, or attaches it when it exists here or on `origin`; any command attaches it in a new clone. Every command pulls the branch first; every command that writes commits its change on it at its end, then pushes it, so the backlog is shared at once, apart from the code's commits. Names are the concepts, and an item's URL is its file's path.

| Key | Value |
|---|---|
| `files.branch` | Optional. The backlog's branch, `backlog` by default |

## When a command stops

Report its message to the user and stop; the user fixes the file, the tracker, the token, or the repository.

- On the file (missing, invalid, a key missing), a name absent from the tracker, `token_command` (no token printed), or a 401. `tracker.py check` (backlog-setup) verifies the whole configuration against the tracker: `MISSING` lines (a concept the tracker lacks), with `files` also `BROKEN` lines (an item file whose field names nothing that exists).
- With `files`: `BACKLOG DIVERGED` or `PULL FAILED` means another clone changed the same item: the change is committed in `.backlog/` only until the user merges `origin/backlog` there. `RENUMBERED #<a> -> #<b>` means another clone took the new item's id first: the item is `#<b>`.
