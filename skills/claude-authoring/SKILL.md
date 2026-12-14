---
name: claude-authoring
description: Create, modify, or review a project's instruction files — CLAUDE.md (root and subfolder), CLAUDE.local.md, and path-scoped rules in .claude/rules/ — rewriting each whole file so it stays coherent. Use whenever touching any of them, running /init, or when the user states a lasting rule or preference ("from now on…", "always…", "remember that…") — those go in CLAUDE.md rather than the memory system.
---

# CLAUDE.md authoring

Keep a project's instruction files short, coherent, and limited to what applies to the sessions that load them.

## How instruction files load

- Root `CLAUDE.md` loads into every session and is re-read from disk after compaction: every line costs attention on every task.
- Files from the working directory and the directories above it are **concatenated**, top directory first; within a directory, `CLAUDE.local.md` comes after `CLAUDE.md`. Nothing overrides anything: when two loaded rules contradict, Claude may follow either.
- A subfolder `CLAUDE.md` loads once Claude reads or edits a file in that subfolder. Past 40,000 characters, Claude receives only its start.
- `.claude/rules/*.md` with `paths:` frontmatter loads once Claude reads or edits a matching file; without `paths:`, it loads every session like `CLAUDE.md`.
- `@<path>` outside backticks imports the whole file into the file that names it (up to four hops): it organizes, and costs the same as writing the content inline.
- Block HTML comments (`<!-- … -->`) are stripped before loading: notes for human maintainers cost no context.

## Hard rules

- **Every root CLAUDE.md contains the mandatory hard rules block below**, whatever the project. Add it if missing.
- **Rewrite, don't patch.** Each edit produces the file as if written fresh in one pass (see Procedure). Rewriting the whole file is expected.
- **Write in the project's working language** — the language its content and existing CLAUDE.md use. Translate the mandatory block, keeping its meaning.
- A path in a pointer sits in backticks (`` `docs/api.md` ``); `@<path>` appears only for a file every session needs in full.
- No two loaded files contradict each other: a rule that differs by folder or file type states its scope.

## Mandatory hard rules block

```markdown
## Hard rules

- Lasting rules and preferences live in this file. Use the memory system only when a fact has a reason to live outside the project (e.g. it's personal to <user> across all projects), and state that reason when saving it.
- Describe what a thing is and does. When a sentence would say what something lacks or doesn't do, rewrite the sentence around what it does instead of appending a negation or qualifier.
```

## Root file layout

Sections in this order; skip any that would be empty.

1. **Purpose** — what the repo is and what working in it consists of, stated positively ("Obsidian vault: work is reading and editing Markdown notes"). Names the repo's nature so Claude applies the right workflow — no assumed build/test steps in a notes vault.
2. **Hard rules** — the mandatory block plus project prohibitions.
3. **How to work here** — what Claude can't work out from the files themselves, for most tasks: the exact commands that check work (test, single test file, typecheck, lint), places where the code misleads (a live folder that looks dead, an old pattern new code must not copy), decisions made outside the repo, corrections the user has given twice.
4. **Skill routing** — a table of condition → skill to load, one row per condition:

   | When | Load |
   | --- | --- |
   | Creating or editing an endpoint in `api/` | `api-conventions` |
   | Adding a database migration | `db-migration` (with `api-conventions`) |

5. **Before finishing** — files kept in sync within the same response, each with its trigger ("endpoint created/renamed/deleted in `api/` → update `docs/API.md`").
6. **Pointers** — where reference knowledge lives (docs, indexes), each stated once.

When the repo has an `AGENTS.md` shared with other coding tools, the root `CLAUDE.md` opens with `@AGENTS.md` and holds only what is specific to Claude: Claude Code reads `AGENTS.md` only where no `CLAUDE.md` exists.

Move out anything else:

| Content | Goes to |
| --- | --- |
| What Claude can read from the code (directory layout, dependency list, architecture overview) | Deleted |
| Task-specific procedures, host/tool how-to | A skill |
| Rules for one subfolder | A subfolder `CLAUDE.md` |
| Rules for a file pattern across folders (`**/*.test.ts`, `migrations/**`) | A path-scoped rule |
| The user's personal preferences for this project | `CLAUDE.local.md`, listed in `.gitignore` |
| Reference facts (inventories, IPs, schemas, structure) | A doc file, pointed to |
| Rules a tool can enforce, or that must hold every time (formatting, lint, forbidden commands) | Formatter, hook, or `permissions.deny` |
| Code snippets | `path:line` pointer |

Target under ~100 lines. Past that, move sections out.

## Subfolder CLAUDE.md and path-scoped rules

- Each holds only what is specific to its folder or files; the mandatory block lives in the root file.
- A path-scoped rule lives in `.claude/rules/<topic>.md`, one topic per file, with globs relative to the folder that holds `.claude/`:

  ```markdown
  ---
  paths:
    - "src/api/**/*.ts"
  ---
  ```
- When a subfolder or file pattern follows a different rule from the rest of the repo, the root states its rule with its scope ("Outside `docs/`, …") and the subfolder file or rule states its own. Neither contradicts the other.
- Root, subfolder files, and rules are one system: when a rule's scope, heading, or wording changes in one, update every file that depends on it in the same pass.

## Procedure

1. Read every instruction file in the repo: `CLAUDE.md` and `CLAUDE.local.md` at every level, `AGENTS.md`, `.claude/rules/`, and the files they import (`find . \( -name CLAUDE.md -o -name CLAUDE.local.md -o -name AGENTS.md -o -path '*/.claude/rules/*.md' \) -not -path '*/node_modules/*'`).
2. Read the project's memory index (`~/.claude/projects/<project-slug>/memory/MEMORY.md`) and the memory files it lists. Any rule or preference in memory that applies to this project and has no reason to live outside it moves into CLAUDE.md: include it in the rewrite, then delete the memory file and its index line.
3. Draft each file fresh: existing content + the requested change + migrated memory rules, laid out per "Root file layout" or "Subfolder CLAUDE.md and path-scoped rules". Merge overlapping rules, drop stale, duplicated, or code-derivable ones, reorder by importance. Check the mandatory block is present.
4. Write the whole file.
5. Update the other instruction files that depend on a rule you rescoped, renamed, or removed, and grep skills and docs for references to headings or rules you renamed or removed; fix them in the same pass.
6. Run the checklist. If an item fails, return to step 3.

## Writing rules

- Imperative and terse; bullets and tables over prose. One condition per bullet or row — split a rule that branches into several cases.
- Concrete enough to check: "Use 2-space indentation", "Run `npm test` before committing" — over "format properly", "test your changes".
- Each fact once. No summary paragraph, no "as mentioned above," no second pointer to the same file.
- A one-clause why only when the rule isn't self-explanatory.
- Positive statements: say what something does and is, without comparing it to another project or file. Rewrite a sentence rather than bolting on "except…" or "but not…".
- Present tense, current state only. No history, changelog, or incident stories.
- Bold only the few rules that must never be missed. A line Claude keeps ignoring gets shorter surroundings or a hook, never more emphasis.

## Reporting

After writing, give each file's path, then one bullet per change — what and why — including restructuring beyond the request, memory rules migrated, and dependent files updated. Then tell the user that `/doctor prompt-audit` (Claude Code v2.1.283 or later) audits all their instruction files and skills for contradictions and stale references.

## Checklist

- [ ] Reads as written in one pass: no appended sections, no rule qualified or contradicted later.
- [ ] Written in the project's working language.
- [ ] Root file has the mandatory hard rules block.
- [ ] Purpose states what the repo is and what working in it consists of.
- [ ] Skill routing is a condition → skill table; sync duties sit under "Before finishing."
- [ ] Every line applies to every session that loads its file; nothing Claude can read from the code; task-specific content moved to skills/docs.
- [ ] Rules that differ by folder or file type state their scope; no two instruction files contradict each other.
- [ ] Pointers in backticks; `@` imports only for files every session needs.
- [ ] Rules concrete enough to check.
- [ ] No negation-framed or comparative descriptions.
- [ ] No fact or pointer stated twice.
- [ ] Memory index holds only facts with a stated reason to live outside the project.
