---
name: user-story
description: Write user stories in the project's backlog tracker (OpenProject, Azure DevOps, Gitea, GitHub, or files in the repo) in this skill's format, in the project's language, after interviewing the user until the need is fully understood, and record a feature developed right away as a closed story. Use whenever creating, drafting, writing, rewriting, or reviewing a user story, or recording work already delivered as a story, in any project with a backlog.
---

# User story

Write user stories the user can plan from: each one states who needs what and why, the user's current reality, and how to prove it's done. A new story comes from an interview that goes as many rounds as it takes; a story of work already delivered comes from that work. Read `${CLAUDE_SKILL_DIR}/example.md` before drafting the first story of a session.

## Hard rules

- **All story content is in the project's language** (`${CLAUDE_PLUGIN_ROOT}/shared/language.md`): subject, description, acceptance criteria, tests. The item's type stays `User story`.
- **Interview until a new story passes the Good-enough check.** Go back to the user as many rounds as needed; write only what the user confirmed or a source backs. A story of delivered work takes no interview and no question (Delivered work).
- **A story never says how to build it.** It holds facts, needs, constraints, and observable outcomes. Implementation steps, designs, class or method names to create, code, and solution choices belong to the people building it.
- **One story = one coherent slice of its Epic**: the capabilities a user exercises together in the same context (same flow, screen, or subsystem), delivered and tested together. Group related capabilities into one story rather than giving each its own story; split only capabilities from different contexts, or a story too large for one delivery run.
- **Once the interview passes the Good-enough check, create the story in the tracker without asking for approval.** The user reviews and edits it there; the full text never goes in the chat. Its place in the backlog is theirs to confirm (New story, step 5).
- **A story goes under an Epic in a locked status (`${CLAUDE_PLUGIN_ROOT}/shared/config.md`) only with the user's approval**: `create` refuses it until the JSON has `"confirmed": true`. For delivered work, the user's choice to develop the feature right away is that approval. Changing an existing story goes through `acam-backlog:backlog`.

## Procedures

### New story

1. **Gather** what's already known: the request, CLAUDE.md, docs, existing code, and `context <epic id>` (Tracker): the project description (purpose, users, stack), every Epic with its status and its stories' and Bugs' titles, and the target Epic's full text. Titles are enough to avoid overlap; read another item in full (`show`) only when a title leaves an overlap unclear. Ask only about what these leave open.
2. **Interview** with `AskUserQuestion`, up to 4 questions per round. Each question offers 2–4 proposed answers built from what you know (recommended first); the user picks one, edits it, or writes their own. Cover, in order of what's missing:
   - who exactly the user is and what they do today (`Current context`, `Current workaround`);
   - the need and its benefit (`I want`, `So that`, `Why`);
   - the expected behavior, including empty states, errors, limits, and volumes (`Expected functionality`);
   - known constraints (`Technical details`);
   - what proves it's done (`Acceptance criteria`, `Proposed functional tests`).
3. **Follow up** on every answer that is vague, contradicts another, or opens a new question, and on every Good-enough item still failing. Repeat until all pass.
4. **Create** it with the Story template (Tracker), and give the user its subject and URL.
5. **Place** it in the backlog: read `${CLAUDE_PLUGIN_ROOT}/shared/placement.md` and follow it, from the story's level (its value against its effort) to the place the user confirms. Stories written in the same request are placed together, in one `place.json` list and one `AskUserQuestion` call (up to 4 stories per call).

### Delivered work

Once a feature the user chose to develop right away, without its story first (backlog rules), is done:

1. **Gather** the user's request, the change the session delivered, and `context` (Tracker) without an Epic id. The parent is the Epic whose `Scope` covers the work; when none covers it, the story has no parent.
2. **Write** the story with the Story template, from the request and the work: `Expected functionality` and `Acceptance criteria` state the delivered behavior, every criterion checked (`- [x]`); a section the request and the work say little about stays short.
3. **Create** it, with `"confirmed": true` when the Epic is locked.
4. **Close** it: write `<scratchpad>/delivered.md`, one sentence saying the work was delivered outside `acam-backlog:deliver-story`, with no review or test, then run `status <id> "Closed" <scratchpad>/delivered.md`. A closed story is out of the backlog's order, so it is never placed.
5. **Report** its subject and URL, and each Epic the `status` output shows closed (`FINISH` line).

## Good-enough check

- [ ] The story holds every related capability of its context, and none from another context.
- [ ] The role is specific, and the need is one sentence in the user's words.
- [ ] `So that` states an outcome for the user rather than restating the need.
- [ ] `Current context` describes concretely what the user does today: tools, frequency, where it hurts.
- [ ] `Expected functionality` covers the normal path, edge cases, and errors as the user sees them.
- [ ] `Why` names a concrete consequence (time, risk, errors, a blocked story).
- [ ] `Current workaround` names the actual workaround and its cost, or states there is none and what that blocks.
- [ ] `Technical details` holds only facts and constraints.
- [ ] Each acceptance criterion is observable and binary; together they cover the whole `Expected functionality`, edge cases included.
- [ ] No open question remains, and every statement comes from the user or a source.

## Story template

Description field (CommonMark; blank lines keep the three opening lines separate), headings and labels per `shared/language.md`:

```markdown
**As a** <specific user role>

**I want** <the need, from the user's point of view>

**So that** <the benefit>

### Current context
<…>

### Expected functionality
<…>

### Why
<…>

### Current workaround
<…>

### Technical details
<…>

### Acceptance criteria
- [ ] <…>

#### Proposed functional tests
1. <…>
```

Subject: a short phrase naming what the story delivers (`Stage a file by hunk`), without the `As a` wording.

## Writing each section

| Section | Content |
| --- | --- |
| As a | The specific user role (`developer preparing a commit`), never just « user » |
| I want | The need in the user's words, one sentence |
| So that | The benefit the need delivers, one sentence |
| Current context | Detailed current reality of that user: what they do today, with which tools, where it hurts |
| Expected functionality | Detailed behavior the story delivers, as the user sees it: what they can do, what they see, what happens in edge cases (empty state, errors, large volumes) |
| Why | Detailed reason the capability matters: time lost, risk, errors, dependency of other stories |
| Current workaround | How the user gets the result today without this story (command, tool, manual step), and its cost |
| Technical details | Facts that help whoever builds it: existing constraints, data and formats involved, interfaces and commands the system already offers, platforms, limits, performance or security targets, related stories. Each item is a fact or a constraint (`git apply --cached accepts a partial patch`), never a step or a design (`create a PatchBuilder class`) |
| Acceptance criteria | Checkbox list of observable, binary outcomes; together they prove the story is complete |
| Proposed functional tests | Optional numbered scenarios, `Given`… `when`… `then`…: the user paths that prove the story end to end through the app's real entry point (a full flow, several components together), never one per criterion. Each scenario states a concrete starting state, one action, and an observable result. Leave the section out when the story has no such path |

## Tracker

The commands act on the project of `.claude/backlog.json`; one stopping on that file, its token, or a name: read `${CLAUDE_PLUGIN_ROOT}/shared/config.md`.

```bash
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" context [<epic id>]                      # project description, Epics and their items, the Epic's full text
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" show <id>                                # one item in full
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" create story <scratchpad>/story.json     # creates the User story
python "${CLAUDE_PLUGIN_ROOT}/scripts/tracker.py" status <id> "Closed" <comment.md>        # Delivered work: closes it with its comment
```

`story.json`; `parent`: the target Epic; `confirmed` only when they approved a locked Epic:

```json
{"subject": "...", "description": "...", "parent": 12}
```

Running `create` twice duplicates the story.
