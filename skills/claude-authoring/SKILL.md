---
name: claude-authoring
description: Create, modify, or review a project's CLAUDE.md files (root and subfolder), rewriting each whole file so it stays coherent. Use whenever touching any CLAUDE.md, running /init, or when the user states a lasting rule or preference ("from now on…", "always…", "remember that…") — those go in CLAUDE.md rather than the memory system.
---

CLAUDE.md is loaded into every session of the project, so every line costs attention on every task. It holds only what applies to nearly every session. A subfolder CLAUDE.md loads on top of the root one when Claude works in that subfolder.

## Hard rules

- **Every root CLAUDE.md contains the mandatory hard rules block below**, whatever the project. Add it if missing.
- **Rewrite, don't patch.** Each edit produces the file as if written fresh in one pass (see Procedure). Rewriting the whole file is expected.
- **Write in the project's working language** — the language its content and existing CLAUDE.md use. Translate the mandatory block, keeping its meaning.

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
3. **How to work here** — commands, conventions, and preferences that apply to most tasks.
4. **Skill routing** — a table of condition → skill to load, one row per condition:

   | When | Load |
   | --- | --- |
   | Creating or editing an endpoint in `api/` | `api-conventions` |
   | Adding a database migration | `db-migration` (with `api-conventions`) |

5. **Before finishing** — files kept in sync within the same response, each with its trigger ("endpoint created/renamed/deleted in `api/` → update `docs/API.md`").
6. **Pointers** — where reference knowledge lives (docs, indexes), each stated once.

Move out anything else:

| Content | Goes to |
| --- | --- |
| Task-specific procedures, host/tool how-to | A skill |
| Reference facts (inventories, IPs, schemas, structure) | A doc file, pointed to |
| Rules a tool can enforce (formatting, lint, forbidden commands) | Formatter, hook, or `permissions.deny` |
| Code snippets | `path:line` pointer |

Target under ~100 lines. Past that, move sections out.

## Subfolder CLAUDE.md

- Use one when a subfolder's work follows different rules from the root (e.g. user-facing guides in `docs/` vs. code elsewhere).
- Open with an **override list**: the root rules it replaces, named by their root heading. Every root rule absent from that list still applies.
- Contains only what differs or is specific to the subfolder; the mandatory block lives in the root file.
- Root and subfolder files are one system: when a root heading or rule is renamed, moved, or removed, update every override list that names it in the same pass.

## Procedure

1. Read the whole target CLAUDE.md, the root and every subfolder CLAUDE.md in the repo (`find . -name CLAUDE.md -not -path '*/node_modules/*'`), and any files they import.
2. Read the project's memory index (`~/.claude/projects/<project-slug>/memory/MEMORY.md`) and the memory files it lists. Any rule or preference in memory that applies to this project and has no reason to live outside it moves into CLAUDE.md: include it in the rewrite, then delete the memory file and its index line.
3. Draft the file fresh: existing content + the requested change + migrated memory rules, laid out per "Root file layout" or "Subfolder CLAUDE.md." Merge overlapping rules, drop stale or duplicated ones, reorder by importance. Check the mandatory block is present.
4. Write the whole file.
5. Update override lists in other CLAUDE.md files, and grep skills and docs for references to headings or rules you renamed or removed; fix them in the same pass.
6. Run the checklist.

## Writing rules

- Imperative and terse; bullets and tables over prose. One condition per bullet or row — split a rule that branches into several cases.
- Each fact once. No summary paragraph, no "as mentioned above," no second pointer to the same file.
- A one-clause why only when the rule isn't self-explanatory.
- Positive statements: say what something does and is, without comparing it to another project or file. Rewrite a sentence rather than bolting on "except…" or "but not…".
- Present tense, current state only. No history, changelog, or incident stories.
- Bold only the few rules that must never be missed.

## Reporting

After writing, give each file's path, then one bullet per change — what and why — including restructuring beyond the request, memory rules migrated, and override lists updated.

## Checklist

- [ ] Reads as written in one pass: no appended sections, no rule qualified or contradicted later.
- [ ] Written in the project's working language.
- [ ] Root file has the mandatory hard rules block.
- [ ] Purpose states what the repo is and what working in it consists of.
- [ ] Skill routing is a condition → skill table; sync duties sit under "Before finishing."
- [ ] Every subfolder CLAUDE.md lists its overrides by root heading, and every listed heading exists.
- [ ] Every line applies to most sessions; task-specific content moved to skills/docs.
- [ ] No negation-framed or comparative descriptions.
- [ ] No fact or pointer stated twice.
- [ ] Memory index holds only facts with a stated reason to live outside the project.
