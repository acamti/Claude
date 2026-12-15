# Tracker configuration

Read by backlog-setup, for the locked statuses, and whenever a command stops on the file, its token, a name, or the files tracker's git. `scripts/tracker.py` reads `.claude/backlog.json`, found from the working directory upward, else in `$CLAUDE_PROJECT_DIR`. The file is committed with the project and holds no secret.

| Key | Value |
|---|---|
| `tracker` | `openproject` (an OpenProject project), `azuredevops` (an Azure DevOps project), or `files` (markdown files on a branch of the project's own repository) |
| `language` | The language of everything written to the tracker (`language.md`, beside this file): `en` (default), or a language with a table in `languages/` (`fr`) |
| `openproject` | With `tracker` `openproject`: its section (OpenProject) |
| `azuredevops` | With `tracker` `azuredevops`: its section (Azure DevOps) |
| `files` | Optional, with `tracker` `files`: its section (Files) |
| `notify.command` | Optional. A command that sends one notification to the user, run in `sh` by `scripts/notify.py`; `{file}` becomes the quoted path of a UTF-8 file holding the message, and exit code 0 means sent. Without `notify`, notifications reach the user in chat only |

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
| `openproject.url` | The instance's base URL, without `/api/v3` |
| `openproject.project` | The project's identifier (the `<identifier>` in `/projects/<identifier>`), the project every command acts on |
| `openproject.token_command` | A command that prints the API token of the account the scripts act as, run in `sh` (Git Bash on Windows) at each script run |
| `openproject.types`, `statuses`, `priorities` | Every concept the skills use (the keys above, all required) mapped to its name in the tracker, even when identical. The keys are OpenProject 17's default names; `statuses` holds the delivery's statuses (Statuses) |
| `openproject.board` | Optional. The board the backlog is ranked on; its column holding the most items to rank gets their order. Without it, ranking sets the priorities and the order is reported in chat only |

The skills and the scripts' arguments, specs, and output use the concepts; the scripts translate to and from the tracker's names. Any other name (a free status, a version) passes unchanged; a tracker name outside the mapping that reads as a concept prints as `<name> (unmapped)`. The same holds for Azure DevOps.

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

## Files

```json
{"tracker": "files", "language": "fr"}
```

The backlog is markdown files (format: `files-tracker.md`, beside this file) on the orphan branch `backlog` of the project's repository, checked out as a git worktree in `.backlog/` at the root of its main working tree; the clone's `.git/info/exclude` hides it from the code branches. `tracker.py init "<project name>"` creates the branch, or attaches it when it exists here or on `origin`; any command attaches it in a new clone. Every command pulls the branch first; every command that writes commits its change on it at its end, then pushes it, so the backlog never waits for the code's commits. Names are the concepts, and an item's URL is its file's path.

| Key | Value |
|---|---|
| `files.branch` | Optional. The backlog's branch, `backlog` by default |

## When a command stops

Report its message to the user and stop; the user fixes the file, the tracker, the token, or the repository.

- On the file (missing, invalid, a key missing), a name absent from the tracker, `token_command` (no token printed), or a 401. `tracker.py check` (backlog-setup) verifies the whole configuration against the tracker: `MISSING` lines (a concept the tracker lacks), with `files` also `BROKEN` lines (an item file whose field names nothing that exists).
- With `files`: `BACKLOG DIVERGED` or `PULL FAILED` means another clone changed the same item: the change is committed in `.backlog/` only until the user merges `origin/backlog` there. `RENUMBERED #<a> -> #<b>` means another clone took the new item's id first: the item is `#<b>`.
