# Interview checklist

Each topic must end with a concrete, confirmed answer. Ask with `AskUserQuestion` (2–4 options each, a recommended option first when one is clearly better), and follow up on any answer that is vague, contradicts another, or opens a new question. Skip a topic only when the project's files or the user already answered it.

| # | Topic | Settled when you know |
|---|---|---|
| 1 | Identity | Project name (PascalCase), one-sentence purpose |
| 2 | Problem | The problem the project solves, beyond the one-sentence purpose |
| 3 | Users & MVP scope | Who uses it; features of the first usable version; what is explicitly later |
| 4 | Code bases | How many; each one's role and `<Spec>` folder name (`Api`, `Web`, `Collector`…) when there are several |
| 5 | Stack | Per code base: language, framework, and shape (API, web front end, console app, worker, script…) |
| 6 | Architecture | Per code base: its style (SKILL.md Architecture styles), recommended from the project's size and shape; its units and their references; where a feature's code goes |
| 7 | Data | Per code base: storage needed or none; for a database, its engine, new or existing, expected volume, and whether it holds sensitive or personal data |
| 8 | Auth & integrations | Login method (none, local, Entra ID, OAuth…); external APIs and services, and who owns their credentials |
| 9 | Participants | Who works on it (the user, Claude, others) and each one's role |
| 10 | License | None (all rights reserved) or a license by SPDX id (MIT, Apache-2.0, GPL-3.0…), and the copyright holder's name |
| 11 | Timeline & language | Milestones with target dates; UI language(s) and i18n |
| 12 | `.docker` | Per code base: nothing, Dockerfile only, or Dockerfile + `compose.yaml` |
| 13 | Stack options | Per code base, the choices that change scaffolding: test framework (MSTest, xUnit, NUnit; Vitest, Jest; pytest…), and the stack's own (.NET: the `AssemblyName` and `RootNamespace` prefix; .NET API: controllers or minimal API) |

Then write the draft brief (scratchpad `project-brief.md`): one short section per topic. Show it to the user and iterate until they approve it.
