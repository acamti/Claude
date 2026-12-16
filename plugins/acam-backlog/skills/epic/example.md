# Example Epic

In English; a project in another language writes the headings and labels as `shared/language.md` says.

Subject: `Commit preparation`

```markdown
**Objective** Let the developer compose a commit exactly as they want without leaving their terminal or Brindle.

### Users concerned
- Developer preparing a commit in a local repository
- Developer reviewing their changes before sharing them

### Current context
The developer chains `git status`, `git diff`, `git add`, and `git add -p` in the terminal to see what changed and choose what goes into the commit. They never get an overview: the file list, the changed content, and the index state are in separate scrolling outputs. On a large file, `git add -p` asks for an answer hunk by hunk with no way back.

### Expected result
On one screen, the developer sees the staged and unstaged files, reads their diffs, chooses exactly what enters the index (file, hunk, or line), discards the changes they no longer want, and writes their commit message. They no longer return to the command line to prepare a commit.

### Why
Preparing a commit is the most frequent git operation of the day. Mixed commits make the history unreadable and prevent reverting an isolated change; the command line makes fine-grained splitting slow and error-prone.

### Scope
- See staged, unstaged, and untracked files
- Stage and unstage a whole file
- Stage and unstage a hunk or lines
- Discard a file's changes
- Read a file's diff, unified or side by side
- Write a message and create the commit
- Amend the last commit

### Out of scope
- Stashing changes — Epic « Working copy management »
- Resolving merge conflicts — Epic « Merging »
- Pushing the commit to the server — Epic « Sync with the remote repository »

### Constraints and dependencies
- Every operation goes through the installed `git`; the user's configuration and hooks apply.
- Windows and Linux, CRLF and LF line endings.
- Fully usable by keyboard and fully by mouse.
- Depends on Epic « Application foundation » (opening the repository, showing git errors).

### Done criteria
- [ ] A commit holding only part of a file's changes is prepared and created without leaving Brindle.
- [ ] After each action, the state shown matches `git status` and `git diff --cached`.
- [ ] A git error during preparation is shown and leaves the repository in a consistent state.
```
