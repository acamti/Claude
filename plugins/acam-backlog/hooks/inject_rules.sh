# SessionStart and SubagentStart hook: adds backlog-rules.md to the session's or agent's context.
# Usage: sh inject_rules.sh [subagent]
#
# backlog-rules.md says, in every project with acam-backlog attached, what the current work is and where
# what it finds is recorded in the tracker. SessionStart context never reaches subagents, so the deliver-story
# agents (story-developer, story-reviewer, story-tester) get the same text as SubagentStart JSON additionalContext.
# ${CLAUDE_PLUGIN_ROOT} in the rules becomes the plugin's path, read from ENVIRON so a Windows path keeps its
# backslashes.
#
# hooks.json starts this script through a command that sh and PowerShell both parse: Claude Code runs it in
# Git Bash or sh, and in PowerShell on Windows without Git for Windows, whose branch prints a warning instead.

file="$(dirname "$0")/backlog-rules.md"
PLUGIN_ROOT="${CLAUDE_PLUGIN_ROOT:-$(cd "$(dirname "$0")/.." && pwd)}"
export PLUGIN_ROOT

awk -v json="$([ "$1" = subagent ] && echo 1)" '
  BEGIN {
    token = "${CLAUDE_PLUGIN_ROOT}"
    if (json) printf "{\"hookSpecificOutput\":{\"hookEventName\":\"SubagentStart\",\"additionalContext\":\""
  }
  {
    sub(/\r$/, "")
    line = ""
    rest = $0
    while ((i = index(rest, token)) > 0) {
      line = line substr(rest, 1, i - 1) ENVIRON["PLUGIN_ROOT"]
      rest = substr(rest, i + length(token))
    }
    line = line rest
    if (json) {
      gsub(/\\/, "\\\\", line)
      gsub(/"/, "\\\"", line)
      gsub(/\t/, "\\t", line)
      printf "%s\\n", line
    } else {
      print line
    }
  }
  END { if (json) print "\"}}" }
' "$file"
