---
name: backlog-setup
description: Set up the backlog of a dev project, in an existing OpenProject or Azure DevOps project, in the issues of a Gitea or GitHub repository, or as markdown files on a branch of its git repository — write its tracker configuration, interview the user for its scope and milestones, describe the project, create its versions, write its Epics, and point the root CLAUDE.md at the backlog. Use whenever the user runs /acam-backlog:backlog-setup or asks to set up the backlog, the OpenProject, Azure DevOps, Gitea, or GitHub backlog, a backlog in files or in the repo, the versions, or the first Epics of a project.
---

# Backlog setup

Give a project its backlog: its tracker configuration, the project's description, its versions, and its first Epics, with the root CLAUDE.md pointing at it.

## Hard rules

- **An OpenProject or Azure DevOps project, or a Gitea or GitHub repository, exists in its tracker**: this skill fills it and never creates or renames it. `check` doesn't find it: stop and have the user create it, or give the account of `token_command` access to it. A `files` backlog is created by `init`, and a Gitea or GitHub repository gets its labels and board from `init` (Tracker).
- **A backlog that already holds an Epic is out of this skill's reach**: when `context` lists one, stop and tell the user its backlog already exists.
- **Ask until it's solid, and ask only what is still open**: a fact the project's files or the user's earlier answers give is used, never asked again, in this skill and in every Epic interview it runs. Write nothing to the tracker before the user approves the backlog brief.
- Everything written to the tracker is in the project's language (`${CLAUDE_PLUGIN_ROOT}/shared/language.md`).

## Procedure

1. **Read** everything the project holds about itself, among the files git tracks (`git ls-files`; outside a git repo, skip dependency and build folders such as `node_modules`, `.venv`, `bin`, `obj`): every `CLAUDE.md` and `README.md`, `project-brief.md` when present, the other docs (those on the `Docs:` map of the root CLAUDE.md, the `.md` files at the root and in `docs/`), and, when code exists, its manifests and entry points. Gather the purpose, problem, users, stack, where it runs, the capabilities already built, the scope, what is later, and the milestones: these facts answer the interview and feed the Epic split.
2. **Configure** — read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`. When the root has no `.claude/backlog.json`, ask the user (`AskUserQuestion`) for the tracker (OpenProject, Azure DevOps, the issues of a Gitea or GitHub repository, or files on a branch of the project's git repository), the language, and a command that notifies the user (none is a valid answer); for OpenProject, Azure DevOps, Gitea, or GitHub also its URL (the organization's, for Azure DevOps; none for github.com), the project (the repository's `<owner>/<name>`, for Gitea and GitHub), the token command, and the board the backlog is ranked on (none is a valid answer). Write the file per config.md, the mapping with each name as the user's tracker has it (config.md's example names unless the user says otherwise). With `files`, `gitea`, or `github`, run `init "<project name>"`. Run `check`: each `MISSING` line names a type not enabled in the project (a new OpenProject project often lacks Epic, User story, and Bug), a status absent from a type (an Azure DevOps process that lacks the delivery states), a priority, board, or label absent, a repository setting to enable (Gitea: issues, issue dependencies, wiki, projects; GitHub: issues), or a name mapped wrong; each `BROKEN` line names an item file to fix (`${CLAUDE_PLUGIN_ROOT}/shared/files-tracker.md`). The user fixes it in the tracker, or you fix the mapping with the user; run `check` again until it prints `MAPPING OK`. Then run `context`: an `EPIC` line stops the skill (Hard rules).
3. **Interview** — with `AskUserQuestion`, settle what step 1 leaves open: purpose and users; the problem it solves; the kind of product (web app, API, command-line tool, game…) and where it runs; the main capabilities users get; the MVP scope and what is explicitly later; milestones with target dates. Keep asking until the project's description and a list of Epics can be written from confirmed facts alone. Write the backlog brief (`<scratchpad>/backlog-brief.md`), one short section per topic, and iterate until the user approves it.
4. **Describe and version** — write `<scratchpad>/description.md` and `<scratchpad>/versions.json` from the backlog brief (Tracker), then run `describe` and `versions`.
5. **Epics** — propose the split first: the list of Epics, each a subject and its one-sentence objective, covering the capabilities of the backlog brief still to build, MVP and later alike, each capability in exactly one Epic. A capability already built is context for its Epic's `Current context`, and gets an Epic only when work on it remains. Settle the list with `AskUserQuestion` until the user approves it. Then write each Epic of the list with `acam-backlog:epic`, its interview starting from the backlog brief's facts on its area, and its Offer step skipped (the report hands out the story prompts); each one is created as soon as its interview passes. Stories are written later, one session per Epic, so each session starts small and reads what it needs from the tracker.
6. **CLAUDE.md** — in the root CLAUDE.md (created when absent), under a `## Pointers` section (added when absent), set the backlog line, replacing any existing `Backlog:` line: `Backlog: <tracker> project <identifier> — <URL printed by check>`; with `files`: `Backlog: .backlog/index.md, on branch backlog`. Add the scope rule when absent: the MVP scope is the user stories in version `MVP`; features beyond it go to the `Later` version, decided by the user.
7. **Report** — the project's URL, the Epics created, the `.claude/backlog.json` and CLAUDE.md changes to commit per its git rule, and one prompt per Epic to paste into a new session, in the project's language: `Write the user stories of Epic #<id> with the acam-backlog:user-story skill.`

## Tracker

The commands act on the project of `.claude/backlog.json`; one stopping on that file, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" init "<project name>"                  # files: creates the backlog branch in .backlog/, or attaches it; gitea, github: creates the labels and board the repository lacks
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" check                                  # the project's name and URL, then MISSING lines or MAPPING OK
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" context                                # project description, versions, and one EPIC line per Epic with its stories
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" describe <scratchpad>/description.md   # replaces the project description
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" versions <scratchpad>/versions.json    # creates the versions missing
```

- `description.md`: the project's purpose, users, stack, and where it runs; `acam-backlog:epic`, `acam-backlog:user-story`, and `acam-backlog:backlog` read it. The scope goes into the Epics' `Scope`, and what is MVP or later into their stories' versions, never into the description. With GitHub and no wiki page, `describe` writes the first paragraph, cut to 350 characters, as the repository's description, and only while that is empty: open with a one-paragraph summary.
- `versions.json`: `[{"name": "MVP", "due": "YYYY-MM-DD", "description": "..."}]`, one entry per milestone, always including `MVP` and `Later` (the scope rule names both; `due` only when the backlog brief sets a date). `versions` skips names that already exist, so a rerun is safe.
