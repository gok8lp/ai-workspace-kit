---
name: brain-maintenance
description: Use when the user says "do brain maintenance", or at session start when knowledge/brain-maintenance.md has open questions or agent jobs; asks the user the questions in one message and writes the answers into the right notes.
---

# Brain maintenance

`brain-maintenance` finds what went stale in the brain (old threads and tasks, reports missing from the index, broken links, health of the upstream brain) and writes the list to `knowledge/brain-maintenance.md`. Run it by hand or once a week with a timer (see the kit's `docs/brain.md`).

1. Run `brain-maintenance` (writes a fresh list). `--dry-run` only prints it.
2. Ask the "Questions for the user" section in ONE numbered message. Do not add other questions.
3. Write the answers into the companion threads, tasks and project notes with `python3 beyin.py note-read` / `note-edit`. For task status use `task-update` with the expected revision.
4. Do the "Agent jobs" section yourself: add unindexed reports as lines to `knowledge/reports-index.md`, fix real broken links, sort the inbox.
5. Run `brain-maintenance` again; check that no question or job is left.
6. Write a receipt (the `beyin.py receipt` flow); for critical work also write a report under `<vault>/reports/`.

Rule: the script only reads and writes one file; fixes happen in steps 3-4, in the notes.
