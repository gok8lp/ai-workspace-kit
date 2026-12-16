# Workflow

The rules every agent follows are in the workspace `AGENTS.md` (template: `templates/AGENTS.md`). This page explains the loop behind them. Diagram: [workflow.svg](workflow.svg).

## 1. Session start
1. Read `ONBOARDING.md` (one page).
2. `skill-sync --check`.
3. Pick skills from the `skill-manager` table (the router hook already suggests some).
4. `brain-search "<topic>"` for earlier work.
5. Before sub-agents: `ai-limits --pick <level>`.

In Claude Code the `hafiza` hook shows a short map of the topic cards at session start; `hafiza open "<title>"` opens a full card.

## 2. Work
- One task, one main agent. For 2+ independent parts the main agent becomes the **leader** (`agent-orchestration`): it writes a lane card for each part, sends the parts to sub-agents, and has a fresh agent check each result.
- Creative work goes through `original-work`; UI work ends with an `unslop` check.

## 3. Backup -> change -> verify -> rollback
For critical work (system files, services, packages, vault reorganisation, data moves):
1. full backup before starting (path + SHA-256 in the report),
2. backup of the files each step touches,
3. verification after each step,
4. on error: back to the step backup and a **different** method,
5. dead end: back to the start backup, tell the user.

The kit's own `install.sh` follows the same loop: every file it changes is copied to `~/.local/state/ai-workspace-kit/backup-<date>/` first.

## 4. Report
A critical job is not finished without a report in `<vault>/reports/` (template: `templates/report.md`): timed steps with who did them, full paths and diffs, backups, verification output, failed attempts, final state. Then one line in `knowledge/reports-index.md`.

## 5. Brain update
- Session card at the top of `memory/Sessions.md`: `## YYYY-MM-DD HH:MM · <label> · <session id>`, then done, verified, open.
- Lasting decision -> `knowledge/decisions.md`; lesson -> `knowledge/lessons.md`.
- Open work -> its topic card in `memory/Topics.md`, or a line in `knowledge/tasks.md`.
- Lasting facts -> `hafiza write --topic "<topic>" --text "<fact>" --source <report path>`.

If an agent changed files and tries to stop before a session card or report is written, the finish guard (Codex, agy) reminds it once.

## Leader mode in practice
```text
user:   You are the lead. Add CSV export to the report page and cover it with tests.
leader: (ai-limits --pick medium) -> lane card "csv-export" for a sub-agent, OWNS src/export/*
        (ai-limits --pick medium) -> lane card "check" for a different model, read only
        ... collects both reports, tells the user the result and the evidence
        Lanes sent: 2 / edits I made myself: 0
```
In Claude Code the leader guard hook enforces "no edits by the leader" mechanically.

## Team board
For multi-agent work the leader and the sub-agents can talk through the `team-board` MCP: one topic per job, `DONE: <report path>` at the end. See the `team-board` skill.
