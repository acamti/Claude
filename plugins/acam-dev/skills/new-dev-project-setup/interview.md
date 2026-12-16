# Interview checklist

Each topic must end with a concrete, confirmed answer. Ask with `AskUserQuestion` (2–4 options each, a recommended option first when one is clearly better); without it, ask the same questions in chat. Skip a topic only when the project's files or the user already answered it.

Order: topics 1–8 are the needs the stack is chosen from. Then topic 9 for every code base, so a shared language can be weighed across them, then topics 10–11 one code base at a time, then 12–13.

| # | Topic | Settled when you know |
|---|---|---|
| 1 | Identity | Project name (PascalCase), one-sentence purpose |
| 2 | Problem | The problem the project solves, beyond the one-sentence purpose |
| 3 | Users & MVP scope | Who uses it and on what (browser, desktop OS, phone, terminal, another system); UI language(s) and i18n; features of the first usable version; what is explicitly later |
| 4 | Participants | Who works on it (the user, Claude, others) and each one's role |
| 5 | Code bases | How many; each one's role, shape (API, web front end, desktop or mobile app, console app, worker, script…), and `<Spec>` folder name (`Api`, `Web`, `Collector`…) when there are several |
| 6 | Data | Per code base: storage needed or none; for a database, its engine, new or existing, expected volume, and whether it holds sensitive or personal data |
| 7 | Auth & integrations | Login method (none, local, Entra ID, OAuth…); external APIs and services, and who owns their credentials |
| 8 | Docker & pipelines | Per code base: Docker: none, Dockerfile only, or Dockerfile + `compose.yaml`; CI/CD pipelines: yes or no |
| 9 | Stack | Per code base: language and framework, chosen per Recommending the stack |
| 10 | Stack conventions | Per code base, the choices that change scaffolding, per Interviewing in the chosen stack |
| 11 | Architecture | Per code base: its style (SKILL.md Architecture styles) in the stack's idiom, recommended from the project's size and shape; its units and their references; where a feature's code goes |
| 12 | License | None (all rights reserved) or a license by SPDX id (MIT, Apache-2.0, GPL-3.0…), and the copyright holder's name |
| 13 | Timeline & docs language | Milestones with target dates; the language the project's docs are written in |

## Recommending the stack

Guide the choice: the user decides, from candidates researched for this project (SKILL.md Research).

1. Per code base, search for what the community recommends today for its shape and needs.
2. Weigh each candidate on topics 1–8: fit to the shape and the platforms it runs on, performance and resource needs, libraries for the UI languages, data, and integrations named, and the maturity and long-term support of the language and framework. With several code bases, weigh one shared language (shared types, one toolchain) against the best fit for each.
3. Check each candidate's toolchain on this machine (`dotnet --list-sdks`, `node -v`, `uv --version`, `go version`…), and Docker (`docker --version`, `docker compose version`) when topic 8 asks for it.
4. Ask with 2–3 candidates, the best fit first as recommended; each option's description gives its main strength for this project, its main trade-off, and whether its toolchain is installed here. A stack the user names up front still gets this check: when it fits the needs poorly, say why once, with the better fit, and go with their decision.
5. A chosen stack whose toolchain is missing: give the user the install command for this OS and wait, then re-check. When they cannot install it, return to step 4.

## Interviewing in the chosen stack

Once a code base's stack is chosen:

1. Search for the stack's current community standards: official scaffolder and template, project structure and naming idioms, package manager, test framework, linter, formatter and style guide, and the idiomatic architecture for this shape. Prefer the sources the community treats as authoritative: official docs, the framework's own guides, its style guide.
2. Ask topic 10 from what that search found: each choice that changes scaffolding (test framework, formatter, routing or API style, state management…), the community standard as the recommended option.
3. Ask topics 10 and 11 in the stack's own vocabulary (its words for project, package, module, app), with unit and folder names the stack's community uses.

## The brief

Write the draft brief (scratchpad `project-brief.md`): one short section per topic, each stack convention with the source that backs it. Show it to the user and iterate until they approve it.
