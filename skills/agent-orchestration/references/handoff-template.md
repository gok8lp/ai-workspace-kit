# Handoff and unfinished-work template

80-90% progress is not a close. Fill the card below with links to sources; turn the remaining work into a topic card in `<vault>/memory/Topics.md` or a line in `<vault>/knowledge/tasks.md`. If writing those notes is outside the current lane's OWNS, hand those steps to the leader instead.

```text
Lane / goal / who takes over:
Finished work: <only proven results>
Touched files: <full paths and a short diff summary>
Verification: <command, rc, short output and evidence path>
Remaining acceptance criteria: <numbered, measurable list>
Blockers: <reason, evidence, needed permission or outside condition>
Next step: <one concrete action, precondition and duration>
Open work: <topic card title or tasks.md line; if not written, say so>
```

## Writing the open work down

Search first (`brain-search "<topic>"`, `hafiza open "<title>"`); if a topic card for the work exists, update it in place instead of adding a copy.

A topic card is a `###` heading under `## Active Topics` in `<vault>/memory/Topics.md`. Keep it short: a dated status and the next step.

```markdown
### Agent fleet independent check
- **Status (YYYY-MM-DD):** lane card ready; process tests not run yet. Source: reports/YYYY-MM-DD-agent-fleet.md
- **Blocker:** waiting for an independent check.
- **Next step:** a fresh checker runs the fleet tests and checks the delivery.
```

Small open items without a topic of their own go to `<vault>/knowledge/tasks.md`:

```markdown
- [ ] YYYY-MM-DD Run the fleet tests and check the delivery (owner: user, source: reports/YYYY-MM-DD-agent-fleet.md)
```

Read the file back after writing it. A blocker stays open; writing a card down does not mean the work is done.
