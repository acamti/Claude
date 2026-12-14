# SessionStart and SubagentStart hook: adds behaviors.md to the session's or agent's context.
# Usage: sh inject_behaviors.sh [subagent]
#
# A SessionStart hook's plain stdout becomes context, so every session in a project with this plugin attached
# starts with the mandatory coding behaviors. SessionStart context never reaches subagents, so coding agents
# (an agent named <plugin>:developer, reviewer, or tester, or ending in -developer, -reviewer, or -tester) get
# the same text as SubagentStart JSON additionalContext.
#
# hooks.json starts this script through a command that sh and PowerShell both parse: Claude Code runs it in
# Git Bash or sh, and in PowerShell on Windows without Git for Windows, whose branch prints a warning instead.

file="$(dirname "$0")/behaviors.md"

if [ "$1" = subagent ]; then
  awk '
    BEGIN { printf "{\"hookSpecificOutput\":{\"hookEventName\":\"SubagentStart\",\"additionalContext\":\"" }
    {
      sub(/\r$/, "")
      gsub(/\\/, "\\\\")
      gsub(/"/, "\\\"")
      gsub(/\t/, "\\t")
      printf "%s\\n", $0
    }
    END { print "\"}}" }
  ' "$file"
else
  cat "$file"
fi
