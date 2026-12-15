# Plan

Run when the item has no branch yet; Escalate below is SKILL.md's section.

1. `git fetch --prune origin`, then find `<base>` with `shared/integration-branch.md` (in the folder holding this file's `skills` folder). Check it out in a worktree: `git worktree add --detach "<scratchpad>/plan" <base>`.
2. Settle the item with the user now, reading the code in the worktree: this is the run's one planned interaction with them.
   - Story: load `acam-backlog:task` and split the story with it; its architecture step runs here. A story the task skill sends back to its author: Escalate. An architecture orientation that stops the split (a design debt Bug to deliver first): run step 3, then stop with no branch and tell the user to deliver that Bug, then this story. Each answer of theirs that no Task holds: a comment on the story, since delivery starts from a session that never saw the interview.
   - Standalone Bug: no Tasks. Load `acam-backlog:bug` and check the Bug against its Good-enough check, reproducing it when you can (a design debt Bug: its `Starting point` and `Steps` still match the code at `<base>`); ask the user what fails it, and post their answers as a comment on the Bug, where the developer reads them. A Bug still failing it: Escalate.
3. `git worktree remove --force "<scratchpad>/plan"`.
4. Name the branch `feature/<id>-<slug>` for a story and `bugfix/<id>-<slug>` for a standalone Bug, in every project: the subject in lowercase ASCII, accents removed, no digits, words joined by `-`, 3–6 meaningful words (`feature/48-ouvrir-depot-ligne-de-commande`). `git branch --no-track <branch> <base>`, then `git push -u origin <branch>` when the git rule allows pushing.
5. When step 2 ran, stop the run here: tell the user the plan is in the tracker and the branch is ready, and to run `/clear`, then `deliver #<id>`; that run starts at Develop. When only step 4 ran, return to Next step.
