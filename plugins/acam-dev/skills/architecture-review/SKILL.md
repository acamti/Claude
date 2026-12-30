---
name: architecture-review
description: Review the architecture of a dev project ahead of an upcoming change, before it is planned or split into work — read the code the change will touch and propose the direction that keeps the code base growing well (restructure, extract, merge, replace, or remove units, a design direction for the new code, an ADR recording a decision or superseding a past one), or nothing when the current design carries it. Use first, once, before planning or starting any substantial change in a dev project (a new feature, a change across several units or layers, a new dependency, a public API or data format change), and whenever an architecture review, an architect's view, or a refactoring direction is wanted for a feature, a fix, or an area.
---

# Architecture review

Before an upcoming change is planned, check whether the current design carries it and the changes planned after it, and orient the developers where it doesn't. The result is an **orientation** the planning builds on: preparatory restructuring, a design direction for the new code, an ADR, design debt recorded for later, or nothing.

## Hard rules

- **Nothing to propose is a valid outcome.** When the current design carries the change cleanly, the orientation is `nothing to report`; never invent work to justify the review.
- **Propose a direction, never dictate the design.** The orientation names which units change, their responsibilities and boundaries, and what is extracted, merged, replaced, or removed. The design inside that direction stays the developer's, decided at TDD's red step, who may take a better route the code reveals (`acam-dev:design-principles`). No method signatures, class internals, or patterns imposed for their own sake.
- **The change earns every proposal**: it removes friction the change would hit, or friction the change would make worse. Debt in code the change doesn't touch, or not in its way, is recorded as design debt (Procedure step 5), never added to the change.
- **The planned changes guide the direction; YAGNI governs the code.** Between two routes of similar cost, choose the one the area's planned changes fit. Never propose an abstraction, extension point, or unit that only a planned change would use.
- **A restructure keeps behavior**: it changes nothing the change doesn't ask to change, and starts from tests pinning the current behavior (`acam-dev:tdd`, Refactoring existing code).
- **The user decides** (`AskUserQuestion`, 2–4 proposed answers, recommended first) on: a change to the code base's architecture rule; replacing a framework, library, or storage; superseding an ADR; changing a public API or data format something outside the code base depends on; and a restructure whose work exceeds the change's own. Decide everything else yourself. When the user is reachable only through a caller that passes questions on, hand back the questions (their answers, the recommended one first) with the orientation as far as it is settled, and finish once the answers come. When nobody can answer (an unattended run), each such proposal is recorded as design debt, and the change goes on in the current shape.

## Procedure

1. **Inputs** — the upcoming change (a request, a work item's text) and, when the caller has them, the changes planned next in the same area. Without planned changes, work from the change alone.
2. **Survey** the code the change will touch, in the current checkout:
   - the architecture rule in the code base's `CLAUDE.md` (none: infer the style from the code, as `acam-dev:design-principles` Red says, and work from it), the README's Architecture section, and the ADRs on the doc map covering the area;
   - each unit the change will touch or extend, with its consumers, collaborators, and tests;
   - where the area keeps changing: `git log --since="6 months ago" --format= --name-only -- <area path> | sort | uniq -c | sort -rn | head -15`, then the size of those files.
3. **Assess** against what the change will do there. Signals, each confirmed at a `path:line`:
   - a unit the change would give a second reason to change;
   - a rule, constant, or format the change would copy into another unit, or a `switch`/`if` chain it would extend in several places;
   - a dependency crossing the architecture rule's layers, or business logic constructing its own I/O, in the change's path;
   - an abstraction that no longer fits: too narrow (callers work around it), too wide (consumers use a fraction), or unused (remove it);
   - dead code, or a replaced mechanism still running beside its replacement, in the area;
   - a past decision (an ADR, a library, a structure) whose context no longer holds;
   - a non-obvious, hard-to-reverse decision the change requires (`acam-dev:documentation`, ADRs);
   - code the change needs to test that has no seam for a test double.
   None confirmed: the orientation is `nothing to report`; go to step 6.
4. **Propose** — for each confirmed signal, one of:
   - **Preparatory restructuring**: the reshaping done before the change, as its own unit of work ordered first, naming what it extracts, merges, replaces, or removes, why, and the tests that pin current behavior first.
   - **Design direction**: how the new code is shaped (where it lives, which unit owns what, what it replaces), given to the work that builds it as its default route.
   - **ADR**: a decision `acam-dev:documentation`'s ADRs section qualifies. Once the user confirms it, write the ADR now, in that skill's format, and the superseded one's Status; the work that applies it reads the ADR.
   A proposal the user must decide (Hard rules): ask, all of them in as few rounds as the tool's 4-question limit allows. For a restructure that exceeds the change's own work, the answers are: within the change, before it (Recommended when the change can't be built cleanly without it); recorded as design debt to deliver first, the change waiting until it is done; or recorded as design debt for later, the change built in the current shape.
5. **Record design debt** — each signal kept out of the change (Hard rules, step 4's answers), under Ownership (behaviors): where the project rules in context say, otherwise in the findings list of the report. Each item: its location, the friction it causes, and the suggested direction as its expected outcome.
6. **Hand back** the orientation, short, in this format, one line per item and no empty kind:

```
Orientation: nothing to report
```
```
Orientation:
- Preparatory restructuring: <what is extracted, merged, replaced, or removed, where (`path`), why; the tests pinning current behavior>
- Design direction: <where the new code lives, which unit owns what, what it replaces>
- ADR: <the decision; the ADR file written; the ADR it supersedes, if any>
- Design debt: <short title> — <where it was recorded>
- Deliver first: <design debt title> — the change waits until it is done
```
