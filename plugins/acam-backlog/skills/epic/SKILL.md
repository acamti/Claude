---
name: epic
description: Write Epics in the project's backlog tracker (OpenProject, Azure DevOps, or files in the repo) in this skill's format, in the project's language, after interviewing the user until the area and its outcome are fully understood. Use whenever creating, drafting, writing, rewriting, splitting, or reviewing an Epic, in any project with a backlog.
---

# Epic

Write Epics that frame an area of capability: who it serves, the outcome it aims for, what it covers and excludes. Every Epic comes from an interview that goes as many rounds as it takes. Read `${CLAUDE_SKILL_DIR}/example.md` before drafting the first Epic of a session.

## Hard rules

- **All Epic content is in the project's language** (`${CLAUDE_PLUGIN_ROOT}/shared/language.md`): subject and description. The item's type stays `Epic`.
- **Interview until the Epic passes the Good-enough check.** Go back to the user as many rounds as needed; write nothing they didn't confirm and nothing a source doesn't back.
- **An Epic never says how to build it.** It holds outcomes, scope, facts, and constraints. Designs, architecture, and solution choices belong to the people building it.
- Stories carry the target versions, since they are prioritized one by one and an Epic may span several versions. Set a version on an Epic only when the user asks.
- **Once the interview passes the Good-enough check, create the Epic in the tracker without asking for approval.** The user reviews and edits it there; the full text never goes in the chat.
- Changing an existing Epic goes through `acam-backlog:backlog`: its stories may need the change too, and its status may lock it.

## Procedure

1. **Gather** what's already known: the request, the project description in the tracker (purpose, users, stack), CLAUDE.md, docs, existing code, the project's other Epics and stories: `context` (Tracker) prints them. Ask only about what these leave open.
2. **Interview** with `AskUserQuestion`, up to 4 questions per round. Each question offers 2–4 proposed answers built from what you know (recommended first); the user picks one, edits it, or writes their own. Cover, in order of what's missing:
   - the outcome and who it serves (`Objective`, `Users concerned`);
   - what those users do today and why it must change (`Current context`, `Why`);
   - what changes once the area is delivered (`Expected result`);
   - the capabilities in and out of scope (`Scope`, `Out of scope`);
   - dependencies and constraints (`Constraints and dependencies`);
   - what shows the objective is reached (`Done criteria`).
3. **Follow up** on every answer that is vague, contradicts another, or opens a new question, and on every Good-enough item still failing. Repeat until all pass.
4. **Create** it with the Epic template (Tracker), and give the user its subject and URL.
5. **Offer** to write its stories with `acam-backlog:user-story`, starting from the `Scope` items.

## Good-enough check

- [ ] `Objective` is one outcome for users, in one sentence.
- [ ] Each role in `Users concerned` is specific and can open a story's `As a`.
- [ ] `Current context` and `Why` are concrete: tools, frequency, consequences.
- [ ] Each `Scope` item is a capability a user can see, and overlaps no other Epic of the project.
- [ ] `Out of scope` names what a reader would likely assume is included, and where it goes.
- [ ] The `Scope` serves the single `Objective`; items serving another outcome move to another Epic.
- [ ] `Constraints and dependencies` holds only facts and constraints.
- [ ] Each `Done criteria` item is an observable outcome showing the `Objective` is reached.
- [ ] No open question remains, and every statement comes from the user or a source.

## Epic template

Description field (CommonMark), headings and labels per `shared/language.md`:

```markdown
**Objective** <the outcome aimed for users, in one sentence>

### Users concerned
- <specific role>

### Current context
<…>

### Expected result
<…>

### Why
<…>

### Scope
- <capability the user can see>

### Out of scope
- <excluded capability> — <where it goes: another Epic, version Later, no project>

### Constraints and dependencies
- <…>

### Done criteria
- [ ] <…>
```

Subject: a short noun phrase naming the area (`Commit preparation`).

## Writing each section

| Section | Content |
| --- | --- |
| Objective | The single outcome the area aims for, from the users' point of view |
| Users concerned | Specific roles (`developer preparing a commit`), never just « user » |
| Current context | Detailed current reality across the whole area: what these users do today, with which tools, where it hurts |
| Expected result | What changes for these users once the area is delivered: what they can do, what they no longer need to leave for |
| Why | Concrete value: time saved, risk removed, other Epics that depend on it |
| Scope | Bullet list of user-visible capabilities; a story groups the items of one context |
| Out of scope | Capabilities a reader could expect here, each with where it goes |
| Constraints and dependencies | Facts: other Epics or stories it relies on, external systems, platforms, limits, security or performance targets. Each item is a fact or a constraint (`remote operations go through the installed git and its credentials`), never a design (`create a sync service`) |
| Done criteria | Checkbox list of observable outcomes showing the `Objective` is reached (`a complete commit is prepared without leaving GitDeck`) |

## Tracker

The commands act on the project of `.claude/backlog.json`; one stopping on that file, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" context                              # project description, versions, Epics and their stories
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" create epic <scratchpad>/epic.json    # creates the Epic
```

`epic.json`; `version` only when the user asks for one:

```json
{"subject": "...", "description": "..."}
```

Running `create` twice duplicates the Epic.
