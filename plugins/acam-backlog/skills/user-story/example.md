# Example story

In English; a project in another language writes the headings and labels as `shared/language.md` says.

Subject: `Stage or unstage a hunk of changes`

```markdown
**As a** developer preparing a commit in GitDeck

**I want** to stage or unstage a single hunk of a file's changes from the diff view

**So that** each commit holds only the changes that belong together

### Current context
The developer often works on several topics in the same file before committing. GitDeck lets them stage a whole file: all of the file's changes then go into the same commit, even those about another topic.

### Expected functionality
In a file's diff view, the developer selects a hunk (by keyboard or mouse) and stages it with one key or click. The hunk moves from the « unstaged » list to the « staged » list and the view refreshes at once. The reverse operation takes a staged hunk out of the index. A file only partly staged shows in both lists. If git refuses the operation (file changed meanwhile, conflict), a message explains the error and the state shown stays the repository's.

### Why
Coherent commits keep the history readable and let one change be reverted without reverting others. Without partial staging, the developer must choose between a mixed commit and leaving GitDeck.

### Current workaround
Leave GitDeck and run `git add -p` in the terminal, answering the prompts hunk by hunk, then come back to GitDeck. Slow, with no overview of the file, and easy to get wrong on a large file.

### Technical details
- `git apply --cached` accepts a patch holding only some of a file's hunks; `git apply --cached --reverse` takes them out of the index.
- The line numbers of the hunk headers (`@@ -a,b +c,d @@`) must stay consistent with the index when the patch is applied.
- Binary files, untracked files, and conflicted files have no stageable hunks.
- CRLF and LF line endings coexist on Windows; the patch must keep them as they are.
- Depends on the story « Show a file's unified diff ».

### Acceptance criteria
- [ ] A hunk selected in the « unstaged » view is staged by keyboard and by mouse.
- [ ] A hunk selected in the « staged » view is unstaged by keyboard and by mouse.
- [ ] After the operation, `git diff --cached` holds exactly the staged hunk, and `git diff` the others.
- [ ] A partly staged file shows in both lists.
- [ ] A git error is shown in a message and the state shown matches the repository.
- [ ] Works on Windows and Linux, on CRLF and LF files.

#### Proposed functional tests
1. Given a file with three changed hunks, when I stage the second, then only that hunk shows in `git diff --cached`.
2. Given a file changed by another tool after it was shown, when I stage a hunk, then an error message shows and the view refreshes.
```
