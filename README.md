# Claude

Claude Code skills and plugins.

## Skills

The `skills` folder holds user-level skills, available in every session of every project.

| Skill | Purpose |
|---|---|
| [claude-authoring](skills/claude-authoring/SKILL.md) | Create, modify, or review a project's CLAUDE.md, CLAUDE.local.md, and `.claude/rules/` files |
| [skill-authoring](skills/skill-authoring/SKILL.md) | Write, modify, or review a Claude Code skill |

An install script links each of them into `~/.claude/skills`, so an edit in the repo reaches every session at once. Re-run it after adding, renaming, or removing a skill.

| OS | Command |
|---|---|
| Windows (built-in Windows PowerShell, or `pwsh`) | `powershell -ExecutionPolicy Bypass -File skills\install.ps1` |
| macOS, Linux | `sh skills/install.sh` |

## Plugins

This repository is the `acamti` plugin marketplace: its manifest is `.claude-plugin/marketplace.json`, and each plugin lives in `plugins/<plugin>`.

| Plugin | Purpose |
|---|---|
| [acam-dev](plugins/acam-dev/README.md) | Coding behaviors for development projects, and the setup of a new project |
| [acam-backlog](plugins/acam-backlog/README.md) | A development project's backlog in OpenProject, Azure DevOps, a Gitea or GitHub repository's issues, or markdown files, from a need's writing to its delivery |

### Installation

Add the marketplace from this repository's HTTPS clone URL, then install a plugin for each project that uses it:

```
/plugin marketplace add <repository URL>
/plugin install <plugin>@acamti
```

In `/plugin`, the **Marketplaces** tab turns auto-update on for `acamti`; each new plugin version then reaches every project on its own. A plugin reaches users only when its `version` in `plugins/<plugin>/.claude-plugin/plugin.json` changes. Each plugin's README covers its requirements and first steps.

A marketplace added from a local path instead (`/plugin marketplace add <clone path>`) reads the plugins straight from the clone: edits apply at the next session, or after `/reload-plugins`, which suits developing a plugin before publishing it.
