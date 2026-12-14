---
name: design-principles
description: Design production code in a dev project by SOLID, KISS, YAGNI, DRY, and maintainability while writing it, in whatever language and paradigm the project uses, restructuring the code a change touches when its current shape no longer fits. Use whenever writing, changing, fixing, or refactoring production code — alongside acam-dev:tdd, at its red, green, and refactor steps.
---

# Design principles

Code is built to the standard an external senior reviewer would expect, while it is written. Back-end unit tests mock every collaborator, so a unit's structure lives in its tests: structure is decided at TDD's red step, kept minimal at green, and polished inside the unit at refactor.

## Hard rules

- **The project's documented conventions win.** When one conflicts with a principle below, follow the convention and record the conflict as design debt (Ownership in the behaviors) with the suggested change as its expected outcome; never deviate silently.
- **Build only what the current work asks for, plus the restructuring it needs** (Preparatory refactoring). A feature need beyond it never goes into the code: it goes in the report as a proposal for later.
- **A design direction given with the work is the default route, not an order.** When the code shows a better route at red, take it and state the deviation and its reason in the report.
- **The refactor step never edits a test.** A structural change found there (a unit doing two things, logic to extract into a new collaborator, an interface to split) starts a new TDD cycle: red test for the new or changed unit first (Structural change).
- Apply each principle in the project's paradigm: SOLID reads differently in functional React code than in a C# service; never force class hierarchies where functions and composition fit.

## Red: structure (SOLID)

Writing the test designs the unit: where it lives, its public surface, and on the back end every collaborator it receives and calls.

**Placement comes from the architecture rule** in the code base's CLAUDE.md (How to work here): the style, its units and references, and where a feature's code goes. Place the unit and its test there, following the folder shape of an existing feature.
- A design the work needs that doesn't fit the rule: never bend the architecture. Stop and ask the user, and record the rule's limit as design debt.
- No architecture rule in CLAUDE.md → infer the style from the projects, references, and folders; propose the rule to the user; write it into CLAUDE.md once they confirm. The style is their decision.

Then decide the rest:

- **Single responsibility**: the unit has one reason to change. A name or summary that needs "and" means two units, each with its own test. In UI code, data fetching lives in hooks or services, rendering in components.
- **Dependency inversion**: business logic depends on abstractions it owns and receives its dependencies (constructor injection, parameters, props); it never constructs its own I/O. On the back end, every dependency with logic gets an interface even with a single implementation, since unit tests replace it (`acam-dev:testing`).
- **Interface segregation**: an interface exposes what its consumers use; a consumer needing part of a large interface gets a smaller one.
- **Open/closed**: when a new case means editing the same `switch` or `if` chain in several places, the test for that case introduces data (a table, a map) or polymorphism instead, at the second case, not before.
- **Liskov**: an implementation honors its abstraction's whole contract; no override that throws "not supported" or narrows what it accepts.
- Adding the next obvious feature touches few files, in predictable places.

## Green: KISS and YAGNI

- The simplest code that passes the tests: no layer, pattern, base class, generic, or indirection the current requirement doesn't use.
- No parameters, options, configuration, or extension points for cases nobody has asked for.
- Straightforward code over clever code: a reader understands each function without tracing it.

## Refactor: inside the unit

Everything here keeps every test unchanged and green:

- **DRY** — one source for each piece of knowledge (a business rule, a constant, a format) within the unit: extract a private method, a constant, a local helper. Code that looks alike but changes for different reasons stays separate.
- **Names** state intent; a function does one thing at one level of abstraction.
- **Simplify**: flatten nesting, remove dead branches, replace a hand-written loop with the language's idiom.
- **Efficiency**, concrete only: a query per item in a loop (N+1), O(n²) where O(n) is as simple, a call or computation repeated when its result is at hand, work redone on every render. No speculative micro-optimization.
- Front end: extracting a child component, hook, or utility from the unit under test is a refactor, since component tests run them for real and stay unchanged.

## Structural change

A change that alters a back-end unit's collaborators or public surface is new design, never a refactor. This includes the same knowledge appearing in two units (a shared unit to extract).

1. **Red** — write `Describe_<NewUnit>` for the extracted or changed unit; then change the consumer's test to expect its new collaborator through a test double. Both fail.
2. **Green** — build the new unit, rewire the consumer; all tests pass.
3. **Refactor** — inside each unit, as above.

## Preparatory refactoring

When the change in front of you would be awkward in the current shape (a unit taking a second responsibility, a third copy of a rule, the same `switch` extended in several places, an abstraction that no longer fits or is no longer used), reshape first, then make the change. The reshaping keeps behavior: tests pin it first (`acam-dev:tdd`, Refactoring existing code), and it goes through Structural change, in its own commits before the change it prepares.

| The reshaping | Goes |
|---|---|
| Within the code the current work touches, or named by its design direction | In the current work |
| Larger than the current work, within its feature or item | Its own work, before the current one (Ownership in the behaviors) |
| Reaching features or code beyond it | Recorded as design debt (Ownership); the change is made in the current shape |

## Before finishing

Check the changed code once against the list:

- [ ] Nothing built beyond the current work and the restructuring it needed; no unused flexibility.
- [ ] Each unit has one reason to change; dependencies are injected; business logic constructs no I/O.
- [ ] No knowledge written twice, within a unit or across units.
- [ ] No N+1, redundant call, or needless quadratic work.
- [ ] Every conflict between a convention and a principle, and every architecture-rule limit met, is recorded as design debt; every deviation from a design direction is in the report.
