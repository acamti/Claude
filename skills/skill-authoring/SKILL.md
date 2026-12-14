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

- `description` is in context **every session, for every skill** — it costs tokens even when unused, and it is the only thing that decides whether the skill gets invoked.
- The body is loaded **in full on every invocation**. Every line is paid for each use.
- Supporting files in the skill directory are loaded **only when the body tells Claude to read them**; a script the body says to run costs only its output. Use them for anything rarely needed.

## Location

- User-level (all projects): `~/.claude/skills/<name>/SKILL.md`. When that folder is a symlink or junction, edit its target, the source of truth.
- Project-level: `<repo>/.claude/skills/<name>/SKILL.md`
- Plugins: edit the source, `<marketplace dir>/<plugin>/skills/<name>/SKILL.md`, where `<marketplace dir>` is the folder `claude plugin marketplace list` shows as the marketplace's `Source`. Sessions run a copy in `~/.claude/plugins/cache/`, never edited, refreshed from source when the plugin is updated (`claude plugin update <plugin>@<marketplace>`); sessions started after the refresh get the edit, open sessions keep their copy. The skill is invoked as `<plugin>:<name>`. SKILL.md reaches its files as `${CLAUDE_PLUGIN_ROOT}/skills/<name>/…`; supporting files use `<skill dir>`, which SKILL.md defines, since only SKILL.md text gets substituted. Shared script code lives in the plugin's `scripts/`; reference text several skills read lives in its `shared/`, reached as `${CLAUDE_PLUGIN_ROOT}/shared/<file>.md`.
- `<name>`: matches the `name:` field and names the task or target, following the existing pattern of its family (`<service>-deploy`, `<doc>-doc`).

## Frontmatter

```yaml
---
name: <name>
description: <what it does>. Use whenever <triggers>.
---
```
- **name**: ≤64 characters, lowercase letters, digits, and hyphens only. Contains neither `anthropic` nor `claude` (reserved; the API rejects them).
- **description**: 1–3 sentences, ≤1,024 characters, no XML tags, never "I"/"you" as the subject. What it does + when to use it, with the words and nicknames the user actually says ("the staging box", "prod"). Add a constraint only if it changes *whether* to invoke. Everything else goes in the body.
- Wrap the description in double quotes when it contains `: ` or ` #` — unquoted, YAML reads ` #` as a comment start and silently truncates the description.
- Optional fields, only when needed: `disable-model-invocation: true` (user-triggered only), `allowed-tools`, `argument-hint`.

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
- **Emphasis is scarce.** Bold only the few hard rules and key terms. Constant MUST/NEVER/caps makes Claude over-apply rules to cases they weren't meant for.
- **Label who acts** when the user does some steps: `You:` / `User:`. Say when to stop and wait for them.
- **Match the user's world:** exact UI labels in the UI's language, exact names of hosts/services.
- **MCP tools by full name:** `mcp__<server>__<tool>` (`mcp__claude-in-chrome__tabs_context_mcp`), since several servers expose tools with the same short name.
- **Positive facts, not comparisons** ("uses X"), unless the contrast prevents a likely mistake.
- **Leave out**: changelog/history, date-conditional instructions ("before <date>, use…"), motivation essays, what the skill used to do, anything the user must read but Claude doesn't need.

## Scripts and supporting files

- Deterministic, fragile, or long operations (parsing, multi-command sequences, API calls) → a script in the skill dir. Cheaper and more reliable than Claude re-deriving it each time.
- Large reference material (full tables, long procedures used rarely) → a separate `.md` in the skill dir, referenced by path with a one-line "read this when …".
- **References are one level deep:** SKILL.md links every supporting file directly; a supporting file never sends Claude on to read another `.md` in the same skill (running a script it names is fine). Claude may only skim a file reached through another file.
- A supporting `.md` over 100 lines opens with a `## Contents` list, so a partial read still shows its full scope.
- Name files by content (`migrations.md`, `api-errors.md`, not `notes.md`), relative to the skill dir with forward slashes.
- For each script, the body says whether to **run** it (the default: "Run `fetch_issues.py --open`") or **read** it as reference.
- Scripts handle their own errors with messages that say what failed and what to do (`Field 'x' not found. Available: a, b`), instead of a raw traceback for Claude to decode. Every timeout, retry count, or other constant carries a short comment saying why that value.
- A script that needs a package or tool beyond the language's standard library: the body names it and how to install it.
- Keep SKILL.md under ~150 lines. Past that, split.

## Modifying an existing skill

Applies to every edit, including one to a supporting file only.

1. Read the whole skill first: SKILL.md and every supporting file.
2. Work out what the skill *should* look like after the change, as if writing it fresh: its current rules + the new change, laid out per "Body structure". Also recheck the description.
3. If that differs from the current layout, restructure the whole skill (reorder, merge, rewrite, delete, move content between SKILL.md and supporting files), even when the requested change was one line.
4. Grep other skills/docs for references to it (skill name, section headings, supporting-file names): keep referenced headings and facts intact, or update the referrers in the same pass.
5. Run the review checklist on the whole skill, not just the changed part. If an item fails, return to step 2.

## Reporting to the user

After creating or modifying a skill, always give a short summary: the skill's path, then one bullet per change — **what** changed and **why**. Include restructuring done beyond the requested change, and say so when the review found nothing else to fix. No full-file dumps.

## Review checklist

- [ ] Reads as if written in one pass: no bolted-on sections, no rules contradicted or qualified later.
- [ ] Frontmatter: `name` and `description` within limits; description says what + when, includes the user's trigger words, ≤3 sentences, quoted if it contains `: ` or ` #`.
- [ ] Body opens with `# <Skill name>` and a short goal; no table of contents.
- [ ] Hard rules come first; every prohibition is in them.
- [ ] Most-used info is near the top; one-time setup is last.
- [ ] Every line passes the line test (Writing rules): a local fact, a choice, a correction, or a fragile exact step.
- [ ] No fact stated twice, across SKILL.md and supporting files; no history or dates.
- [ ] Every command is copy-pasteable with `<placeholders>`; fragile steps are exact, judgment steps state goals.
- [ ] Steps that can fail end with a check and a return point.
- [ ] One term per concept; one default per choice; MCP tools by full name.
- [ ] Non-obvious rules carry a one-clause why; obvious ones don't.
- [ ] Nothing forbidden is presented as an option.
- [ ] Supporting files linked from SKILL.md only, one level deep; those over 100 lines open with Contents.
- [ ] Each script: run-or-read stated, errors handled with useful messages, constants explained, dependencies named.
- [ ] Under ~150 lines, or split into supporting files.
- [ ] Every heading another skill or doc references still exists.
