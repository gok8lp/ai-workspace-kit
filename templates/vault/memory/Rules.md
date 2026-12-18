# Rules

Short rules every agent reads at session start. Keep this file under 800 characters:
one line per rule; put the long reasoning in a separate note (e.g. `knowledge/rules-detail.md`).

- Never write secrets, passwords, tokens or `.env` content into the vault.
- Write lasting facts with a source: `hafiza write --topic T --text M --source <path>`.
- Do not say "it works" about something you did not verify.
