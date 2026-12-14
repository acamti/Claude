# Stack notes

Per stack, only what general knowledge of it gets wrong: the user's preferences specific to that stack, and traps found while scaffolding. A stack without a section here follows the generic Scaffolding rules alone; a trap found on it is written up as its section in the plugin suggestion file.

## .NET

`<Prefix>` = the namespace prefix from the brief, `<P>` = project name (PascalCase), `<Unit>` = each project from the confirmed tree.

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
- An existing `.sln` becomes `.slnx` with `dotnet sln <P>.sln migrate`, which copies every solution item, local files included (`.claude/settings.local.json`, `.claude/skills/`, `.claude/agents/`): rewrite the generated folders to the solution layout above, then delete the `.sln`.
- After that migration, rename `<P>.sln.DotSettings` and `<P>.sln.DotSettings.user` to `<P>.slnx.DotSettings` and `<P>.slnx.DotSettings.user`: Rider reads the settings file named after the solution file.
