# Plan

The steps below run when the item has no branch yet; Missing routes, when `state` prints `NEXT` with `ROUTE none`. Escalate is SKILL.md's section. A story that already has children skips the worktree and the interview: steps 1, 7, and 9 only. A standalone Bug: steps 1, 2, 6, 7, 8, and 9.

1. `git fetch --prune origin`, then find `<base>` with `shared/integration-branch.md` (in the folder holding this file's `skills` folder).
2. Check `<base>` out in a worktree: `git worktree add --detach "<scratchpad>/plan" <base>`. `<sha>` below is its HEAD.
3. **UX/UI** — run `acam-backlog:story-ux-designer` (Planning agent), then post its direction on the story as the `**UX/UI direction**` comment (`shared/review-comments.md`, in the same folder as step 1's file). Skip it when `show <id>` leaves no doubt that the story changes nothing a person sees or operates.
4. **Architecture** — run `acam-backlog:story-architect` the same way, then post its orientation as the `**Architecture**` comment. A `BLOCKER` still standing: Escalate. An orientation with a `Deliver first`: run step 8, then stop with no branch and tell the user to deliver that Bug, then this story; the story's review comments keep the decisions, and its next planning writes their docs again.
5. **Split** — run `acam-backlog:story-planner` the same way; it creates the Tasks. Each answer of the user that no Task or review comment holds: a comment on the story, since the developers never see this session. Then tell the user the Tasks (subject, size, route), the coverage table, and each `Hypothesis` of the direction, in chat, and go on without waiting.
6. **Standalone Bug** — no Tasks and no agent. Load `acam-backlog:bug` and check the Bug against its Good-enough check, reproducing it when you can (a design debt Bug: its `Starting point` and `Steps` still match the code at `<base>`); ask the user what fails it, and post their answers as a comment on the Bug, where the developer reads them. A Bug still failing it: Escalate.
7. **Branch** — name it `feature/<id>-<slug>` for a story and `bugfix/<id>-<slug>` for a standalone Bug, in every project: the subject in lowercase ASCII, accents removed, no digits, words joined by `-`, 3–6 meaningful words (`feature/48-ouvrir-depot-ligne-de-commande`).
   - With the worktree: `git -C "<scratchpad>/plan" status --porcelain` lists what the planning changed. When it lists docs the reviews wrote, stage those paths alone (`git -C "<scratchpad>/plan" add -- <path> …`) and commit them there, message `<what they record> (#<id>)` in the project's language; step 8 discards anything else. Then `<start>` is `git -C "<scratchpad>/plan" rev-parse HEAD`.
   - Without it: `<start>` is `<base>`.

   `git branch --no-track <branch> <start>`, then `git push -u origin <branch>` when the git rule allows pushing. The decisions reach the developer on the branch they start from.
8. `git worktree remove --force "<scratchpad>/plan"` when it exists.
9. Return to Next step: the delivery starts in this session.

## Missing routes

Tasks that state no route (written by hand, or by another version of these skills) are judged once, all together, before their development, so each reaches the developer its work needs.

1. Check out the item's branch: the planner reads the code there.
2. Run `acam-backlog:story-planner` (Planning agent) with this task message on one line: `<Story | Bug> #<id>, worktree <absolute repo path>, project <identifier>, log <log>, tool <absolute path of run_log.py>. Routes only.` It posts a `**Route**` comment on each open Task of the item, and of its open Bugs, that states none.
3. Run `state <id>` again. `NEXT` still has `ROUTE none`: post `**Route** open: <not judged by the planner>` on that Task, labels per `shared/language.md`.
4. Return to Next step.

## Planning agent

1. Start it with the `Agent` tool, no `model`, and its task message: the one Missing routes gives, or, in the steps above, on one line: `Story #<id>, worktree <absolute path of the worktree>, project <identifier>, log <log>, tool <absolute path of run_log.py>.`, followed, for the architect and the planner, by the outcome of each earlier review: `UX/UI review: <posted on the story | nothing to report | no interface>.`, and for the planner `Architecture review: <posted on the story | nothing to report>.` A comment of this review already on the story, from an earlier run that stopped: add `Already decided: see its <**UX/UI direction** | **Architecture**> comment; write the docs it names that the worktree lacks.`
2. Read its report:
   - `DONE`: go on with the step, posting the direction or orientation unless it says `nothing to report`. One already on the story is posted again only when it changed.
   - `QUESTIONS`: ask the user (`AskUserQuestion`, as few calls as its 4-question limit allows), each question with the agent's answers and the path of its mockup. Then send the answers to the same agent with `SendMessage` (its agent id), which keeps the code it read in context, and read its new report here. An answer that contradicts the story's text: correct the story first with `acam-backlog:backlog`, the answer being the user's approval, so its criteria, the review, and the test agree with it. The message cannot reach it: start a new agent of the same type, its task message followed by the preliminary report, the questions, and their answers.
   - `BLOCKED`: a story its author must complete, or a question with no answer to propose: Escalate.
   - No `RESULT` block: start it once more; a second failure: Escalate.
