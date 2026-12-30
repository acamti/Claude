# Example Tasks

In English; a project in another language writes the headings and labels as `shared/language.md` says.

Story: « Stage or unstage a hunk of changes » (Brindle, .NET 10, projects `Core`, `Infrastructure`, `App`).

## Task 1 — `Parse the hunks of a unified diff`

```markdown
**Objective** Turn a file's `git diff` output into a list of usable hunks.

**Size** S

**Route** known

### To do
- `src/Core/Diff/`: types `FileDiff` (the file header) and `Hunk` (line `@@ -a,b +c,d @@`, lines with their kind added/removed/context).
- `DiffParser.Parse(string diffOutput)` in the same folder: returns one `FileDiff` per file; keeps each line's original line ending (CRLF or LF).
- Binary file (`Binary files … differ`): a `FileDiff` with no hunk, marked binary.

### Pointers
- Format: https://git-scm.com/docs/git-diff#_combined_diff_format (section « unified »).
- Output read with `git diff --no-color --no-ext-diff -- <file>`.

### Done when
- [ ] `src/Core.Tests/Diff/Describe_DiffParser.cs` covers: one hunk, several hunks, binary file, additions only, deletions only, CRLF.
- [ ] `dotnet test` green.
```

## Task 2 — `Build the patch of one hunk`

```markdown
**Objective** Produce the patch text of a single hunk, applicable to the index by `git apply --cached`.

**Size** S

**Route** known

### To do
- `src/Core/Diff/PatchBuilder.cs`: `string ForHunk(FileDiff file, Hunk hunk)` returns the file header followed by that hunk alone, its `@@` header unchanged.
- Line endings kept as they are in the `Hunk`.

### Depends on
- Task « Parse the hunks of a unified diff »

### Done when
- [ ] Tests in `src/Core.Tests/Diff/Describe_PatchBuilder.cs`: a file's first, last, and middle hunk; CRLF.
- [ ] `dotnet test` green.
```

## Task 3 — `Apply a patch to the index`

```markdown
**Objective** Stage or unstage a patch through the installed git.

**Size** S

**Route** known

### To do
- `src/Infrastructure/Git/GitIndex.cs`: `StageHunkAsync(string patch)` runs `git apply --cached --whitespace=nowarn -` (patch on standard input); `UnstageHunkAsync` adds `--reverse`.
- Non-zero exit code: throw the existing git error exception with git's error output.

### Pointers
- Existing git process runner in `src/Infrastructure/Git/`.

### Depends on
- Task « Build the patch of one hunk »

### Done when
- [ ] `src/Infrastructure.Tests/Git/Describe_GitIndex.cs`, with a fake process runner: arguments and standard input passed to git, `--reverse` when unstaging, an exception carrying git's message on a non-zero exit code.
- [ ] `dotnet test` green.
```

## Task 4 — `Stage a hunk from the diff view`

```markdown
**Objective** Wire hunk staging into the diff view, by keyboard and by mouse.

**Size** M

**Route** known

### To do
- Diff view (`src/App/Views/`): current hunk selected by keyboard (previous/next hunk) and by click.
- `Space` key and double-click: stage the hunk (« unstaged » view) or unstage it (« staged » view), then refresh the file lists and the view.
- Git error: the existing error dialog, then a refresh from the repository.
- Set aside: refreshing on a file watcher, which fires during git's own writes.
- Labels and key help in `Resources`, in English and French.

### Depends on
- Task « Apply a patch to the index »

### Done when
- [ ] A file with three hunks: stage the second, it alone moves to the « staged » list.
- [ ] Works by keyboard and by mouse, on Windows and Linux.
```

## Task 5 — `Automate the functional tests of hunk staging`

Functional test Task: the story has two `Proposed functional tests`; ordered last.

```markdown
**Objective** Automate the story's two proposed functional tests, end to end.

**Size** M

**Route** known

### To do
- `src/App.FunctionalTests/Describe_HunkStaging.cs`: the app started with Terminal.Gui's test driver, on a temporary git repository each test creates and deletes.
- One test per proposed scenario:
  - three changed hunks, stage the second: that hunk alone in `git diff --cached`;
  - file changed after it was shown: an error message, then the view refreshed.

### Depends on
- Task « Stage a hunk from the diff view »

### Done when
- [ ] `dotnet test src/App.FunctionalTests` green, on Windows and Linux.
- [ ] The functional tests' command added to the README.
```

## A Task whose route is open

From another story of the same project, « Open a large repository without waiting »:

```markdown
**Objective** Show the status of a repository of 100,000 files in under 2 seconds.

**Size** M

**Route** open: where the time goes is unknown until it is measured

### To do
- Measure `RepositoryStatus.LoadAsync` (`src/Infrastructure/Git/RepositoryStatus.cs`) on a generated repository of that size, then remove what dominates.
- To find: whether the time is git's own, its output's parsing, or the view's refresh.
- `LoadAsync` keeps its signature: the Task « Show the status while it loads » calls it.

### Done when
- [ ] A benchmark in `src/Infrastructure.Benchmarks/` shows under 2 seconds on 100,000 files.
- [ ] `dotnet test` green, `LoadAsync`'s existing tests unchanged.
```
