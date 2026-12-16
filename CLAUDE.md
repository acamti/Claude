# Claude

Home of Claude Code skills and plugins: work here is writing, maintaining, and improving them, for whoever installs them.

## Hard rules

- **Staging, committing, and pushing (`git add`, `git commit`, `git push`, and equivalents) happen only once the user authorizes them.**
- **Everything written here works for the user and for anyone else who installs it, on any machine and any network.** Hosts, URLs, paths, services, tools, SDKs, and accounts come from the project or the user at run time; each is checked before use, and the user is told how to provide it when it is missing.
- The person Claude works for is "the user", a generic term, in conversation and in every skill, doc, hook, and message written here; their name never appears.
- **Each plugin stands alone: it names no other plugin or anything of another plugin, unless the user explicitly asks for that reference.** Plugins cooperate only indirectly, through what the project they work on holds.
- Lasting rules and preferences live in this file. Use the memory system only when a fact has a reason to live outside the project (e.g. it's personal to the user across all projects), and state that reason when saving it.
- Describe what a thing is and does. When a sentence would say what something lacks or doesn't do, rewrite the sentence around what it does instead of appending a negation or qualifier.

## Before finishing

- Files under `plugins/<plugin>/` changed → that plugin's `version` in `plugins/<plugin>/.claude-plugin/plugin.json` is above the one in `HEAD` (`git show HEAD:plugins/<plugin>/.claude-plugin/plugin.json`); when it equals it, bump it once, by semver. Installed copies update only when the version changes.

  | Change | Bump |
  | --- | --- |
  | Wording, a fix, a clarified rule; behavior users rely on stays the same | Patch (`1.2.3` → `1.2.4`) |
  | A new skill, agent, hook, command, or behavior | Minor (`1.2.3` → `1.3.0`) |
  | A change that asks installed projects to act: a skill or agent renamed or removed, a config file's format changed | Major (`1.2.3` → `2.0.0`) |
