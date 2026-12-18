# New agent: one-page start

Rules owner: the user. Details: `__WORKSPACE__/AGENTS.md` section 6.

## Start in one minute
1. `skill-sync --check` (if something is missing: `skill-sync`).
2. Pick skills for the task: the table in `__VAULT__/.agents/skills/skill-manager/SKILL.md`.
3. `brain-search "<topic>"`.
4. Before calling a sub-agent: `ai-limits --pick <level>` (level: `simple|medium|heavy|image|team`).
5. If `__VAULT__/knowledge/brain-maintenance.md` has open questions or agent jobs, follow the `brain-maintenance` skill: ask the user the questions in ONE message and write the answers into the notes.
6. Secrets, passwords, tokens and `.env` content are never written anywhere (brain, report, chat).
7. If limits cannot be read, check the usage page `ai-limits` prints; if you cannot check it, treat that provider as full.

## Leader / team
- If the user says leader / team / orchestrate, or the work has 2+ parts, open the `agent-orchestration` skill.
- In Claude Code the guard hook turns on with a leader phrase ("you are the lead"); "leader mode off" turns it off.

## Creative work
- The `original-work` skill. If sub-agents are not allowed, do the slop check yourself with the list and say so in the answer.

## End
Meaningful work = changed files, produced a decision, or left work unfinished. A one-question answer needs no record.
- Report: under `__VAULT__/reports/`.
- Index line: `knowledge/reports-index.md`.
- Session card at the top of `memory/Sessions.md` (heading `## YYYY-MM-DD HH:MM · <label> · <session id>`; time from `date '+%F %H:%M'`; first line `- Agent: <client/account name>`; no session id -> the client name, e.g. `· codex`, never invented).
- Decision `knowledge/decisions.md`, lesson `knowledge/lessons.md`.
- Open work: its topic card in `memory/Topics.md`, or a line in `knowledge/tasks.md`.
- Lasting facts: `hafiza write --topic "<topic>" --text "<fact>" --source <report path>`.
- If you cannot write in the sandbox, put the report in your answer; the leader writes it.

## Known traps
- Codex and agy finish guard: if you change files under the workspace or `~/Projects` and try to stop before a session card or report is written, the session is sent back once with a reminder. Codex asks once to trust new hooks; the user approves that in an interactive `codex` session.
- `agy -p` needs an allow list for tools; without it the agent does nothing and still exits with 0.
- At session start the `hafiza` hook shows a short map of the topic cards; open a full card with `hafiza open "<title>"`.

<!-- __kit_managed__: install.sh updates this file and keeps a backup of the old one. Remove this line to keep your own version. -->
