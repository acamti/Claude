# Optional frontmatter fields

Add a field only when its case applies.

| Field | When |
| --- | --- |
| `disable-model-invocation: true` | Side effects or timing the user controls (deploy, commit, send): only `/<name>` runs it |
| `user-invocable: false` | Background knowledge that is no command: hidden from the `/` menu |
| `allowed-tools` | Tools the skill uses without a permission prompt. `Bash("${CLAUDE_SKILL_DIR}/scripts/<script>" *)` pre-approves exactly the bundled script the body runs |
| `disallowed-tools` | Tools removed while the skill runs (`AskUserQuestion` in an unattended loop) |
| `argument-hint`, `arguments` | The skill takes arguments: the body uses `$ARGUMENTS`, `$0`, `$1`, or `$<name>` from `arguments: [<name>, …]`; a literal `$1` is written `\$1` |
| `context: fork`, `agent` | Self-contained task whose working output would flood the conversation. The subagent sees none of the conversation, so the body states everything it needs. It runs in the background unless `background: false` |
| `paths` | Knowledge that applies to some files only: globs, relative to the primary working directory, that activate the skill when Claude touches a matching file |
| `hooks` | A rule that must hold every time while the skill is active (a check before each edit), as a map keyed by hook event (`PreToolUse`) |
| `model`, `effort` | The task needs another model or effort level than the session's |
| `shell: powershell` | Its `` !`<command>` `` lines are PowerShell commands |
