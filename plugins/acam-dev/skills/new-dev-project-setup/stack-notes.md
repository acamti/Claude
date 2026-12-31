# Stack notes

Per stack, only what the community standards found in the interview leave open or get wrong: the user's preferences for that stack, the questions to add to the interview, and traps found while scaffolding.

## .NET

`<Prefix>` = the namespace prefix from the brief, `<P>` = project name (PascalCase), `<Unit>` = each project from the confirmed tree.

### Interview

- The `AssemblyName` and `RootNamespace` prefix (`<Prefix>`).
- An API: controllers or minimal API.

### Preferences

- Every `.csproj`: `<AssemblyName><Prefix>.<P>.<Unit></AssemblyName>` and `<RootNamespace><Prefix>.<P>.<Unit></RootNamespace>`; fix the namespaces in files the templates generated. A console app's `AssemblyName` is the command name the user types, when the brief gives one.
- `.editorconfig` is a copy of `<skill dir>/editorconfig-dotnet`.
- Solution as the IDE shows it:

  ```
  <P>
  ├── SolutionFolder        .editorconfig, .gitignore, CLAUDE.md, README.md
  │   ├── Docker            every file in .docker/ (only when it has files)
  │   └── Pipelines         every file in .pipelines/ except .gitkeep (only when it has files)
  ├── Tests                 every *.Tests project       (dotnet sln add --solution-folder Tests)
  └── <source projects>     at the solution root        (dotnet sln add --in-root); on disk under src/
  ```

  `dotnet sln` adds projects only; add the `SolutionFolder` files by editing the `.slnx` (`<Folder Name="/SolutionFolder/">` with `<File Path="…" />`, subfolders `/SolutionFolder/Docker/` and `/SolutionFolder/Pipelines/`). A Docker or pipeline file added later goes into its solution folder in the same change.

### Traps

- xUnit: use `xunit.v3.mtp-off`, not `xunit`. xunit.v3 otherwise runs on Microsoft.Testing.Platform, which `dotnet test` on .NET 10+ accepts only with a `global.json` opt-in.
- Self-contained publishing: `PublishSingleFile` (and `IncludeNativeLibrariesForSelfExtract`) in the csproj, `-r <rid> --self-contained` on `dotnet publish`. `SelfContained` in the csproj breaks the test project's reference to it (NETSDK1151).
- The test templates pin old test packages; update them with the rest.

## Python (uv, pytest)

### Traps

- `uv init --package` writes a `README.md` that `pyproject.toml` names in `readme`: the build fails while that file is missing, so replace it in place with the real README.
- pytest exits with code 5 when it collects no tests. An empty suite passes with a `tests/conftest.py` whose `pytest_sessionfinish(session, exitstatus)` hook sets `session.exitstatus = pytest.ExitCode.OK` when `exitstatus == pytest.ExitCode.NO_TESTS_COLLECTED`.

## Vite / React (npm)

### Traps

- Vitest: set `test.passWithNoTests: true` in `vite.config.ts`.
- Playwright: add `--pass-with-no-tests` to the `test:e2e` script; `playwright test` exits with 1 ("No tests found") otherwise.
- The `react-ts` template of `create-vite` 9 ships oxlint (`.oxlintrc.json`, `lint: oxlint`) as its linter; type-aware linting adds `oxlint-tsgolint` and runs `oxlint --type-aware`.
- OpenAPI client with TypeScript 7: use Orval (8.57 works with 7.1); `@hey-api/openapi-ts` 0.99 and `openapi-typescript` 7.13 crash with it.

## ESP-IDF

### Traps

- Run `eim install` from a non-elevated shell, in a directory outside the project: it writes `eim_config.toml` to the working directory, and run elevated it leaves the installed files owned by Administrator (EIM-E503).
- `idf.py` runs in a PowerShell where the profile script EIM installs (`<EIM install dir>\tools\Microsoft.v<version>.PowerShell_profile.ps1`, `C:\Espressif` by default) has been dot-sourced; Git Bash has no activation script.
- `idf.py create-project -p <dir> <name>` names the main source `<name>.c`: rename it to `main.c` and update `main/CMakeLists.txt`.
- Host tests (`linux` target) run on Linux or macOS; on Windows, install ESP-IDF inside WSL to run them.
