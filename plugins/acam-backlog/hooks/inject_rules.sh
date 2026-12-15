# SessionStart and SubagentStart hook: adds backlog-rules.md to the session's or agent's context.
# Usage: sh inject_rules.sh [subagent]
#
# backlog-rules.md says, in every project with acam-backlog attached, what the current work is and where
# what it finds is recorded in the tracker. SessionStart context never reaches subagents, so the deliver-story
# agents (story-developer, story-reviewer, story-tester) get the same text as SubagentStart JSON additionalContext.
# ${CLAUDE_PLUGIN_ROOT} in the rules becomes the plugin's path, read from ENVIRON so a Windows path keeps its
# backslashes.
#
# At SessionStart it also finds the Python the scripts run with (3.9 or later, as `python`, `python3`, or `py -3`)
# and adds a line when it is other than `python` or absent; subagents get the rules alone, to start fast.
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
status=$?
[ "$1" = subagent ] && exit $status

# The first command running Python 3.9 or later; the test parses on Python 2 too. The Windows Store's `python`
# stub exits 9009 and is skipped.
python_cmd=
for cmd in python python3 "py -3"; do
  if $cmd -c 'import sys; sys.exit(sys.version_info < (3, 9))' >/dev/null 2>&1; then
    python_cmd=$cmd
    break
  fi
done
if [ -z "$python_cmd" ]; then
  echo "- acam-backlog's scripts need Python 3.9 or later, found on this machine as \`python\`, \`python3\`, or \`py -3\`: before any backlog work, tell the user to install it (python.org, \`brew install python\`, or the system's package manager) and start a new session."
elif [ "$python_cmd" != python ]; then
  echo "- The plugin's scripts run with \`$python_cmd\`: where the acam-backlog skills write \`python\`, run \`$python_cmd\` instead."
fi
exit $status
