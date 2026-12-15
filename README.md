# Claude

Claude Code skills and plugins.

## Skills

The `skills` folder holds user-level skills, available in every session of every project.

| Skill | Purpose |
|---|---|
| [claude-authoring](skills/claude-authoring/SKILL.md) | Create, modify, or review a project's CLAUDE.md, CLAUDE.local.md, and `.claude/rules/` files |
| [skill-authoring](skills/skill-authoring/SKILL.md) | Write, modify, or review a Claude Code skill |

`pwsh skills/install.ps1` links each of them into `~/.claude/skills` (a junction on Windows, a symlink elsewhere), so an edit in the repo reaches every session at once. Re-run it after adding, renaming, or removing a skill.

## Plugins

The `plugins` folder is the `acamti` plugin marketplace.

| Plugin | Purpose |
|---|---|
| [acam-dev](plugins/acam-dev/README.md) | Coding behaviors for development projects, and the setup of a new project |
| [acam-backlog](plugins/acam-backlog/README.md) | A development project's backlog in OpenProject, Azure DevOps, or markdown files, from a need's writing to its delivery |
