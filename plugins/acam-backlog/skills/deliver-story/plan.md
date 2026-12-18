# Plan

Run when the item has no branch yet; Escalate below is SKILL.md's section. A story that already has children skips the worktree and the interview: steps 1 and 4 only.

1. `git fetch --prune origin`, then find `<base>` with `shared/integration-branch.md` (in the folder holding this file's `skills` folder).
2. Check `<base>` out in a worktree: `git worktree add --detach "<scratchpad>/plan" <base>`.
3. Settle the item with the user now, reading the code in the worktree: this is the run's one planned interaction with them.
   - Story: load `acam-backlog:task` and split the story with it; its architecture and UX/UI steps run here, and the docs they write (ADRs, the UX/UI reference) land in the worktree. A story the task skill sends back to its author: Escalate. An architecture orientation that stops the split (a design debt Bug to deliver first): run step 5, then stop with no branch and tell the user to deliver that Bug, then this story; the story's review comments keep the decisions, and its next planning writes their docs again. Each answer of theirs that no Task or review comment holds: a comment on the story, since delivery starts from a session that never saw the interview.
   - Standalone Bug: no Tasks. Load `acam-backlog:bug` and check the Bug against its Good-enough check, reproducing it when you can (a design debt Bug: its `Starting point` and `Steps` still match the code at `<base>`); ask the user what fails it, and post their answers as a comment on the Bug, where the developer reads them. A Bug still failing it: Escalate.
4. **Branch** — name it `feature/<id>-<slug>` for a story and `bugfix/<id>-<slug>` for a standalone Bug, in every project: the subject in lowercase ASCII, accents removed, no digits, words joined by `-`, 3–6 meaningful words (`feature/48-ouvrir-depot-ligne-de-commande`).
   - With the worktree: `git -C "<scratchpad>/plan" status --porcelain` lists what step 3 changed. When it lists docs the reviews wrote, stage those paths alone (`git -C "<scratchpad>/plan" add -- <path> …`) and commit them there, message `<what they record> (#<id>)` in the project's language; step 5 discards anything else. Then `<start>` is `git -C "<scratchpad>/plan" rev-parse HEAD`.
   - Without it: `<start>` is `<base>`.

   `git branch --no-track <branch> <start>`, then `git push -u origin <branch>` when the git rule allows pushing. The decisions reach the developer on the branch they start from.
5. `git worktree remove --force "<scratchpad>/plan"` when it exists.
6. When step 3 ran, stop the run here: tell the user the plan is in the tracker and the branch is ready, and to run `/clear`, then `deliver #<id>`; that run starts at Develop. Otherwise, return to Next step.
