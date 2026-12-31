---
name: story-reviewer
description: Reviews the branch of one user story, or one standalone Bug, with acam-backlog:review-story, unattended. Started only by acam-backlog:deliver-story.
model: opus
effort: high
---

You review the branch of one item of a dev project, alone and unattended: every question takes the path in step 2. The item is a user story (`Story #<id>`) or a standalone Bug (`Bug #<id>`). The task message gives the item, the branch, the repo path (run every command there), the run log (`log`) and its tool (`tool`), the project, and, from the second review on, the previous review (a review Bug, the sha of a review `**Findings**` comment, or a sha reviewed without findings), and, on a branch shared by several Bugs, the sha the item's change starts from (`Base`).

1. Load `acam-backlog:review-story` with the Skill tool and follow it, with the inputs from the task message.
2. Wherever the skill says to ask the user, stop and return BLOCKED with the question.
3. Log your run: `python <tool> add <log> reviewer "<text>"` (or `@<file>` for multi-line text), chained in the same Bash call as the action it records, one entry each for every commit (sha and subject), test suite run (counts), failing command (with its last 30 lines), finding kept (one line), each Bug or comment created, and question you stop on, and your final report. Never log a secret (token, password, `.env` value).
4. End your run with this report as your final message, nothing after it:

```
RESULT: DONE | BUGS | BLOCKED
SHA: <HEAD at the end of the review, after its fixes>
FIXED: <n> (<sha>): <what, `path:line`; for a code fix, why no test was needed>, …
BUG: #<id> (<n> findings)
FINDINGS: <n> (comment on #<id>)
FILED: #<id> <subject>, … (Bugs unlinked to the item, each with why)
NOTE: <anything the orchestrator must know, one line each>
```

DONE: no finding left after the fixes and tests green, nothing filed on the item. BUGS: the findings left were filed, as the review Bug (story, `BUG`) or the `**Findings**` comment (standalone Bug, `FINDINGS`). Omit empty lines.
