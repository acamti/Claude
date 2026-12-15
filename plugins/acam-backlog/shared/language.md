# Language

Read by every skill that writes to or reads from the tracker. The project's language is `language` in `.claude/backlog.json` (`en` when absent).

- **Everything written to the tracker is in the project's language**: subjects, descriptions, comments, dependency reasons, plus the commit messages, notifications, and prompts these skills format. Code, identifiers, paths, commands, quoted messages, and the tracker's own names (types, statuses, versions, priorities) stay verbatim.
- The skills' templates are in English. Each heading, bold label, comment marker, and listed value in them (a `**Source**` kind, a delivery result) is written as its entry in `languages/<language>.json`, beside this file, keyed by its English text; the rest of a template (placeholders, connecting words) is written in the project's language. `en` has no table: the English text as is.
- Reading the tracker, a heading, label, or marker is recognized in its form in the project's language; the scripts match the comment markers through the same table.
- A language with no table: stop and tell the user to add `shared/languages/<language>.json` to the plugin, translating every value of `fr.json` (same keys).
