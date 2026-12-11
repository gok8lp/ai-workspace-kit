---
name: context-budget
description: Use when writing or updating the companion notes an AI client loads at session start (Last-Session card, Threads, Core, Rules, Journal) or AGENTS.md/CLAUDE.md, when a hook says "context-guard" or "over budget", and at the end of any session that touched those notes. Keeps the opening context inside its budget without deleting anything.
---

# Context budget

The client loads these notes at every session start and cuts hook context at 10,000 characters.
Whatever grows past the budget is silently lost, usually the newest handoff. Keep notes short instead
of raising the budget.

## While you write

- **Last-Session card:** at most 400 characters. Result, open next step, links. No logs, no diffs.
- **Threads:** update the thread **in place**. Replace its `Status`/`Durum` and `Next`/`Sonraki adım`
  line; do not append a new dated line under the old one. Mark finished threads `(Closed)`.
- **Core / Rules / Journal:** the user owns them. Do not grow them; suggest a shorter wording instead.
- **AGENTS.md / CLAUDE.md:** do not copy a rule that the other file already states; link to it.

## When you finish

1. `context-guard check` (exit 0 ok, 1 warn, 2 over).
2. Over? `context-guard fix --dry-run`, then `context-guard fix`. It moves old Last-Session cards and
   old Threads lines verbatim to the archive folder (an existing `Arşiv/`, `Archive/` ..., else a new `Archive/`), backs up first and rolls back on any problem. It deletes nothing.
3. Still over in Core/Rules/Journal, or one card alone over budget: shorten that text by hand and tell the user.

If a Stop hook blocked you with a context-guard reason, do step 2 or shorten your card, then finish.
It blocks only once per session.

Details: `docs/context-budget.md`.
