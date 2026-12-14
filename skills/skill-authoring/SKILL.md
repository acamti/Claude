---
name: skill-authoring
description: Write, modify, restructure, or review a Claude Code skill (any SKILL.md or its supporting files, in any project or ~/.claude/skills). Use whenever creating a skill, editing one in any way (including a one-line fact change made in passing during another task), or asked whether a skill is well written. Use this over any other skill-creation skill (such as skill-creator) unless the user asks for evals or benchmarks.
---

# Skill authoring

Write skills that Claude reads fast, follows literally without mistakes, and pays few tokens for. The reader is Claude, not the user.

## Hard rules

- **Every edit to a skill triggers a full review of the whole skill**, however small the edit and whatever task prompted it (a cron value updated while changing a container counts). Follow "Modifying an existing skill" end to end. Never patch in place and stop: local edits pile up until the file as a whole rots.
- Project rules (CLAUDE.md, memory) about skills or docs override this skill.
- Change notes stay out of skill files; git has the history.

## How a skill is loaded

- **Listing**: every skill's `name` and `description` are in context every session, used or not, and they alone decide whether the skill gets invoked. Claude Code cuts each description at 1,536 characters, and when the listing outgrows its budget (1% of the context window) it drops the descriptions of the least-invoked skills first. Put the key use case first.
- **Body**: loaded in full on invocation, then stays in the conversation; Claude Code never re-reads the file on later turns. Write rules that hold for the whole task ("after every edit, run the tests"), not one-time steps.
- **Compaction**: Claude Code re-attaches only the first 5,000 tokens of each invoked skill, from a 25,000-token budget shared by all skills, most recent first. What matters most goes at the top.
- **Supporting files**: loaded only when the body tells Claude to read them; a script the body says to run costs only its output. Use them for anything rarely needed.

## Location

- User-level (all projects): `~/.claude/skills/<name>/SKILL.md`. When that folder is a symlink or junction, edit its target, the source of truth.
- Project-level: `<repo>/.claude/skills/<name>/SKILL.md`
- Plugins: edit the source, `<marketplace dir>/<plugin>/skills/<name>/SKILL.md`, where `<marketplace dir>` is the folder `claude plugin marketplace list` shows as the marketplace's `Source`. Sessions run a copy in `~/.claude/plugins/cache/`, never edited, refreshed from source when the plugin is updated (`claude plugin update <plugin>@<marketplace>`); sessions started after the refresh get the edit, open sessions keep their copy. The skill is invoked as `<plugin>:<name>`. Shared script code lives in the plugin's `scripts/`; reference text several skills read lives in its `shared/`.
- `<name>`: matches the `name:` field and names the task or target, following the existing pattern of its family (`<service>-deploy`, `<doc>-doc`).

## Frontmatter

```yaml
---
name: <name>
description: <what it does>. Use whenever <triggers>.
---
```
- **name**: ≤64 characters, lowercase letters, digits, and hyphens only. A skill also used through the API or claude.ai contains neither `anthropic` nor `claude` (reserved there).
- **description**: 1–3 sentences, ≤1,024 characters (the API's limit), no `<` or `>` (Claude Code shows them as `&lt;`/`&gt;`), never "I"/"you" as the subject. What it does + when to use it, key use case first, with the words and nicknames the user actually says ("the staging box", "prod"). Add a constraint only if it changes *whether* to invoke. Everything else goes in the body.
- Wrap the description in double quotes when it contains `: ` or ` #` — unquoted, YAML reads ` #` as a comment start and silently truncates the description.
- Field names match exactly: Claude Code ignores an unknown field silently, and a frontmatter that fails to parse loads the skill with no fields at all.
- Other fields only when their case applies: read `${CLAUDE_SKILL_DIR}/frontmatter-fields.md` when the skill has side effects, takes arguments, runs bundled scripts, applies to some files only, needs a hook, or should run in a subagent.

## Body structure

Every body opens with **title and goal**: `# <Skill name>`, then one or two sentences stating the skill's goal, plus any "read X first" pointer. No table of contents — the body is always read in full, so one would only repeat the headings.

Then the sections, ordered by how often they're needed and how costly a mistake is:

1. **Hard rules** — the few things that must never/always happen. Put every prohibition here, even if it's explained again further down.
2. **Common path** — how to connect/run/do the usual thing. Copy-pasteable commands.
3. **Procedures** — numbered steps for multi-step tasks, one `###` per task. A step that can fail ends with a check (a validation script, a query, a re-read) and names the step to return to when the check fails. A long procedure can open with a checklist for Claude to copy and tick off.
4. **Gotchas** — non-obvious quirks that fit inside no procedure.
5. **Rare / one-time** — setup, key rotation, disaster recovery. Last, or moved to a supporting file.

Skip sections that would be empty.

## Writing rules

- **Every line must change what Claude does.** Test each one: without it, would Claude act differently from what the user wants? If not, delete it. Local facts (hosts, paths, names) always pass. A line about something Claude already knows passes only when it is:
  - **a choice** among valid options (which library, which convention);
  - **a correction** where Claude's knowledge is wrong or outdated (a tool's behavior that changed in a recent version);
  - **the exact steps of fragile work** (a restore, a migration), where knowing the commands doesn't guarantee running them right.

  Everything else Claude knows (concepts, how common tools work, a language's conventions) stays out.

- **Imperative, terse.** "Run X." not "You will want to consider running X." Bullets over prose; tables for lookup data (hosts, ports, paths).
- **Specificity matches fragility.** Fragile or order-sensitive work (migrations, restores, API writes) gets exact commands and "run exactly this". Judgment work (reviews, writing, analysis) gets the goal and criteria, and Claude picks the route. For output formats, say whether a template is strict or a default to adapt.
- **Why in one clause, only when it's not obvious.** A short reason lets Claude handle edge cases the rule doesn't name ("full path — `sudo` resets `$PATH`"). No incident stories or history.
- **Concrete over abstract.** Exact commands, paths, labels, with `<placeholders>`. One real example beats a paragraph describing it; when output style matters, give input/output pairs.
- **One default, not a menu.** Name the tool or method to use; add an alternative only for a named case ("for scanned PDFs, use X instead").
- **One term per concept.** Pick a word ("host", "project", "ticket") and use it everywhere in the skill.
- **State each fact once.** The goal line names what is covered; the facts themselves appear only in their section. No summary at the end, no "as mentioned above."
- **Forbidden options appear only as forbidden.** If a capability exists but must not be used, state it in Hard rules, apart from the allowed ones.
- **Emphasis is scarce.** Bold only the few hard rules and key terms. Constant MUST/NEVER/caps makes Claude over-apply rules to cases they weren't meant for. A rule that must hold every time goes in a hook (`hooks` field, settings, or the plugin's `hooks/hooks.json`), which runs whether or not Claude follows the skill.
- **Label who acts** when the user does some steps: `You:` / `User:`. Say when to stop and wait for them.
- **Match the user's world:** exact UI labels in the UI's language, exact names of hosts/services.
- **MCP tools by full name:** `mcp__<server>__<tool>` (`mcp__claude-in-chrome__tabs_context_mcp`), since several servers expose tools with the same short name.
- **Positive facts, not comparisons** ("uses X"), unless the contrast prevents a likely mistake.
- **Leave out**: changelog/history, date-conditional instructions ("before <date>, use…"), motivation essays, what the skill used to do, anything the user must read but Claude doesn't need.

## Scripts and supporting files

- Deterministic, fragile, or long operations (parsing, multi-command sequences, API calls) → a script in the skill dir. Cheaper and more reliable than Claude re-deriving it each time.
- Large reference material (full tables, long procedures used rarely) → a separate `.md` in the skill dir, referenced by path with a one-line "read this when …".
- SKILL.md reaches its own files as `${CLAUDE_SKILL_DIR}/<file>`, other plugin files as `${CLAUDE_PLUGIN_ROOT}/<path>`, and data that must survive plugin updates as `${CLAUDE_PLUGIN_DATA}/<path>`. Only SKILL.md and `allowed-tools` get these substituted: supporting files write `<skill dir>`, which SKILL.md defines.
- Live data the skill always needs (current branch, a config value) → `` !`<command>` `` at the start of a line or after a space: it runs before Claude reads the skill, and its output replaces it.
- **References are one level deep:** SKILL.md links every supporting file directly; a supporting file never sends Claude on to read another `.md` in the same skill (running a script it names is fine). Claude may only skim a file reached through another file.
- A supporting `.md` over 100 lines opens with a `## Contents` list, so a partial read still shows its full scope.
- Name files by content (`migrations.md`, `api-errors.md`, not `notes.md`), relative to the skill dir with forward slashes.
- For each script, the body says whether to **run** it (the default: "Run `fetch_issues.py --open`") or **read** it as reference.
- Scripts handle their own errors with messages that say what failed and what to do (`Field 'x' not found. Available: a, b`), instead of a raw traceback for Claude to decode. Every timeout, retry count, or other constant carries a short comment saying why that value.
- A script that needs a package or tool beyond the language's standard library: the body names it, says how to check it is present, and how to install it.
- Keep SKILL.md under ~150 lines. Past that, split.

## Creating a skill

1. List what Claude got wrong or had to be told without the skill: the context the user supplied in the session that prompted the skill. The skill holds that and little else.
2. Write it per "Body structure", "Writing rules", and "Frontmatter".
3. Run "Testing". If it fails, return to step 2.
4. Run the review checklist. If an item fails, return to step 2.

## Modifying an existing skill

Applies to every edit, including one to a supporting file only.

1. Read the whole skill first: SKILL.md and every supporting file.
2. Work out what the skill *should* look like after the change, as if writing it fresh: its current rules + the new change, laid out per "Body structure". Also recheck the description.
3. If that differs from the current layout, restructure the whole skill (reorder, merge, rewrite, delete, move content between SKILL.md and supporting files), even when the requested change was one line.
4. Grep other skills/docs for references to it (skill name, section headings, supporting-file names): keep referenced headings and facts intact, or update the referrers in the same pass.
5. When the frontmatter changed, run "Testing". If it fails, return to step 2.
6. Run the review checklist on the whole skill, not just the changed part. If an item fails, return to step 2.

## Testing

Run from the folder of a project where the skill is installed.

1. **Frontmatter**: `claude plugin validate <skills dir>` reports a `SKILL.md` whose frontmatter fails to parse.
2. **Trigger**: `claude -p "Which skill would you load for this request: <realistic request>? Answer with its name only."` starts a fresh session that sees the skill listing as any later session will. Ask it with two requests that must trigger the skill and one nearby request that must not. A miss means the description lacks the user's words.

## Reporting to the user

After creating or modifying a skill, always give a short summary: the skill's path, then one bullet per change — **what** changed and **why**. Include restructuring done beyond the requested change, the tests run and their result, and say so when the review found nothing else to fix. No full-file dumps.

## Review checklist

- [ ] Reads as if written in one pass: no bolted-on sections, no rules contradicted or qualified later.
- [ ] Frontmatter: `name` and `description` within limits; description says what + when, key use case first, includes the user's trigger words, ≤3 sentences, no `<`/`>`, quoted if it contains `: ` or ` #`; optional fields only where their case applies.
- [ ] Body opens with `# <Skill name>` and a short goal; no table of contents.
- [ ] Hard rules come first; every prohibition is in them.
- [ ] Most-used and most important info is near the top; one-time setup is last.
- [ ] Rules hold for the whole task, not only the first response.
- [ ] Every line passes the line test (Writing rules): a local fact, a choice, a correction, or a fragile exact step.
- [ ] No fact stated twice, across SKILL.md and supporting files; no history or dates.
- [ ] Every command is copy-pasteable with `<placeholders>`; fragile steps are exact, judgment steps state goals.
- [ ] Steps that can fail end with a check and a return point.
- [ ] One term per concept; one default per choice; MCP tools by full name.
- [ ] Non-obvious rules carry a one-clause why; obvious ones don't.
- [ ] Nothing forbidden is presented as an option; rules without exceptions sit in hooks.
- [ ] Supporting files linked from SKILL.md only, one level deep; those over 100 lines open with Contents.
- [ ] Each script: run-or-read stated, errors handled with useful messages, constants explained, dependencies named.
- [ ] Tests run when the frontmatter changed.
- [ ] Under ~150 lines, or split into supporting files.
- [ ] Every heading another skill or doc references still exists.
