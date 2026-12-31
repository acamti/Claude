---
name: documentation
description: Write and maintain a dev project's documentation as code — README, architecture and decision docs, ADRs, Mermaid diagrams — with one canonical doc per topic, and update the docs a change made stale before finishing it. Use whenever writing, changing, or reviewing a README, CLAUDE.md, architecture, security, or other design doc, or an ADR, and at the end of every code change or decision about direction.
---

# Documentation

Docs are plain Markdown in the code base's repo, written for developers and AI agents arriving with no context, and kept true to the code in the same change that alters it.

## Hard rules

- **A change that makes a doc stale updates it in the same change**, before finishing: commands, folder structure, stack, conventions, prerequisites, architecture, a decision.
- **The doc map decides where a topic goes.** It is the `Docs:` entry in the Pointers section of the project's `CLAUDE.md`: one line per doc with the topics it owns. Every doc in the repo is on it, and every topic has one owner.
- **One canonical doc per topic.** Every other doc gets at most a one- or two-sentence pointer with a link, never a second explanation.
- **Current state only.** History lives in git. The why of a non-obvious, hard-to-reverse decision lives in its ADR, superseded ones included; other docs state the decision and link to its ADR.
- Docs state intent, contract, and the why behind non-obvious choices too small for an ADR. How the code does it lives in the code: point to `path` or `Type.Method` instead of retelling a loop or a calculation in prose.
- Diagrams are Mermaid, inline in the `.md`. No image exports, no external diagram tool, no class diagrams (they go stale with the code).
- Docs are written in the language the project's existing docs use.

## The doc map

A new project's map, seeded by `new-dev-project-setup`:

```markdown
- Docs:
  - `README.md` — purpose, setup, commands, folder structure, stack, architecture, conventions
  - `project-brief.md` — problem, users, scope and what is out of it, target date if any
  - `docs/adr/` — architecture decisions and why they were taken
```

- A topic missing from the map belongs to `README.md`; add it to the README's line when it becomes a section there.
- A project without a `Docs:` entry (created before this skill): build it from the docs in the repo and what each one covers, and add it to CLAUDE.md in the same change.
- A map without the `docs/adr/` line gets it with the project's first ADR.
- A project with a user interface gets the line `` `docs/ux-ui.md` — UX/UI reference: users, visual identity, components, patterns, wording, interaction, platforms `` with its first UX/UI review (`acam-dev:ux-review`), which owns that doc's content.

### Splitting a topic out

Move a topic from its owner to a root-level `<topic>.md` when its section passes about 40 lines, or when it needs its own rule table or flow diagram. Decide and do it in the change that crosses the threshold, then report it to the user. In that change:

1. Create `<topic>.md` (Subsystem doc shape) with the moved content.
2. Replace the section in the old owner with a one- or two-sentence pointer and a link.
3. Move the topic on the map to a new line for `<topic>.md`.

## README format

Sections, in order: purpose (one paragraph), prerequisites, usage, build/test/run commands, publish or deploy commands when they exist, then **Technical overview**:

| Subsection | Content |
|---|---|
| Folder structure | Annotated tree of the code base; when the stack has a solution or workspace file, also how it looks in the IDE |
| Stack | Table of SDK, framework, language, key packages, and external tools, with exact versions |
| Architecture | The architecture style, linked to the ADR that chose it; projects or modules, their references, and role; auth and integrations; where it runs (host, domain, database) and where its secrets are; the conventions that apply across the code (naming, config locations, how external systems are called, deliberate deviations and their reason); links to the subsystem docs |

## Subsystem doc shape

1. Opening paragraph: what it covers, and links to the docs it sits beside.
2. Where it fits: the entry point or request flow that reaches it, linked to the README's Architecture subsection.
3. Core behavior, split along the subsystem's natural seams (per strategy, per flow): intent, inputs and outputs, dependencies, and the why of non-obvious choices; a table or diagram only where prose would carry it worse.
4. Known gaps: ordered High, Medium, Low, each with why it's a gap and a suggested direction.

## Diagrams

- **System context**: one diagram for the whole system, in the doc owning architecture on the doc map: the app as containers, surrounded by its users, database, and external services. Other docs link to it; change it in place when the system's shape changes.
- **Flow**: a sequence or flow diagram inside a subsystem doc, only when a flow has enough branches or actors that prose is harder to follow.
- Reuse the existing diagrams' `classDef` styles when adding one.

## ADRs

Write one when a decision is non-obvious and hard to reverse (a storage engine, a token strategy, a framework, an architecture style), not for routine choices. The session that takes the decision writes its ADR as soon as it is taken, before or with the code that applies it; a later task applying it reads the ADR. File `docs/adr/NNNN-<kebab-title>.md`, four-digit sequential number:

```markdown
# NNNN. <Title>

## Status
Accepted

## Context
The problem and the forces that required a decision.

## Decision
What was decided.

## Consequences
What it makes easier, what it makes harder, what it rules out.
```

An accepted ADR never changes: a new decision gets a new ADR, and the old one's Status becomes `Superseded by NNNN`. Link each ADR from the doc covering its subsystem.

A doc that explains why such a decision was taken (a README's Architecture section written before ADRs) moves that why into an ADR in the change that touches the doc: Context and Decision from the doc and git history, Status `Accepted`, and a link left in its place.

## Before finishing a change

1. List what the change touched: commands, structure, stack, conventions, behavior of a documented subsystem, a decision.
2. For each, find its owner on the doc map and update it there; a decision the ADRs section qualifies has its ADR.
3. A section that crossed the split threshold → split it (Splitting a topic out).
4. Fix any doc/code mismatch noticed along the way in the same change.

Nothing of note changed → no edit.
