# Example Bugs

In English; a project in another language writes the headings and labels as `shared/language.md` says.

## From a functional test

Subject: `Staging a hunk fails on a CRLF file` · priority `Normal`: a capability broken, with a workaround

```markdown
**Source** functional test — Brindle v0.1.0 (commit `a1b2c3d`); Windows 11, Windows Terminal, git 2.56.0

### Starting point
A repository holding `notes.txt` with CRLF line endings, already committed, with `core.autocrlf=false`. The file is changed in two distant places (two hunks).

### Steps
1. Run `brindle` in the repository.
2. Select `notes.txt` in the « Unstaged » list.
3. In the diff view, put the selection on the first hunk.
4. Press `Space`.

### Actual result
An error box shows: `error: patch failed: notes.txt:3` / `error: notes.txt: patch does not apply`. No hunk is staged.

### Expected result
The first hunk moves to the « Staged » list; `git diff --cached` shows only that hunk, with its CRLF line endings.

*Source: criterion « Works on Windows and Linux, on CRLF and LF files » of story #42.*

### Impact
Every developer on Windows working on CRLF files cannot stage by hunk. Workaround: `git add -p` in another terminal.

### Additional information
Reproducibility: always. The repository's LF files stage correctly.
```

## From a code review

Subject: `A file path containing a space is cut in the file list` · priority `High`: actions fail on common file names, with no workaround

```markdown
**Source** code review — branch `feature/status-list`, before: `main` (`9f8e7d6`)

### Starting point
`main` reads the repository state with `git status --porcelain=v2 -z` in `src/Infrastructure/Git/GitStatusReader.cs`, separator `\0`.

### Steps
1. Commit `4d5e6f7` of branch `feature/status-list`: `src/Core/Status/StatusParser.cs:28` splits each entry on spaces and takes the last field as the path.

### Actual result
For the entry `1 .M N... 100644 100644 100644 <hash> <hash> docs/my file.md`, the path read is `file.md`.

### Expected result
The path is `docs/my file.md`: in porcelain v2 the path is the last field and may contain spaces; only the fields before it are space-delimited.

*Source: `git status` documentation, section « Porcelain Format Version 2 ».*

### Impact
Every file whose name contains a space shows under a wrong name, and the actions on it target a path that doesn't exist.
```

## Design debt

Subject: `Each new file state edits three switches` · priority `Normal`: it slows stories already planned

```markdown
**Source** design debt — `main` (`c3d4e5f`)

### Starting point
A file's git state (`FileState` in `src/Core/Status/FileState.cs`) is translated in three places by a `switch`: its label (`src/App/Views/StatusList.cs:41`), its color (`src/App/Views/StatusList.cs:77`), and the allowed actions (`src/Core/Status/ActionPolicy.cs:18`).

### Steps
1. Story #57 « Show conflicted files » adds the `Conflicted` state.
2. A case must be added to each of the three `switch`es, with nothing flagging a missed one.

### Actual result
Three files edited for one state; a missed case falls into each `switch`'s `default` (empty label, no action) with no compile error and no failing test.

### Expected result
A file state described in one place: its label, color, and allowed actions are read from a table keyed by `FileState`, covered by a test that fails for any state without an entry. App behavior unchanged.

*Source: open/closed design principle.*

### Impact
Every story that adds a state (conflict, ignored file, submodule: Epic #12) pays three edits and risks a state shown empty.
```
