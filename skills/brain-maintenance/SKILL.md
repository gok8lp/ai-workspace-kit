---
name: brain-maintenance
description: Use when the user says "do brain maintenance", or at session start when knowledge/brain-maintenance.md has open questions or agent jobs; asks the user the questions in one message and writes the answers into the right notes.
---

# Brain maintenance

`brain-maintenance` finds what went stale in the vault (old topic cards, old open lines in `knowledge/tasks.md`, reports missing from the index, missing memory files) and writes the list to `knowledge/brain-maintenance.md`. When `hafiza` (layered-agent-memory) is installed it adds its checks: how full the memory files are (`hafiza ram`), undated or unsourced lines (`hafiza sources audit`) and lesson candidates (`hafiza lessons list`). Run it by hand or once a week with a timer (see the kit's `docs/brain.md`).

1. Run `brain-maintenance` (writes a fresh list). `--dry-run` only prints it.
2. Ask the "Questions for the user" section in ONE numbered message. Do not add other questions.
3. Write the answers into the notes: the topic cards in `memory/Topics.md`, the lines in `knowledge/tasks.md`, the project notes. Lasting facts: `hafiza write --topic "<topic>" --text "<fact>" --source <note path>`.
4. Do the "Agent jobs" section yourself: add unindexed reports as lines to `knowledge/reports-index.md`, run `hafiza ram --drain` when a memory file is full, add dates and sources, review lesson candidates.
5. Run `brain-maintenance` again; check that no question or job is left.
6. Add a session card at the top of `memory/Sessions.md`; for critical work also write a report under `<vault>/reports/`.

Rule: the script only reads and writes one file; fixes happen in steps 3-4, in the notes.
