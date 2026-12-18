# Agent working rules

Every AI agent working in this workspace (Claude Code, Codex, Gemini CLI / agy, others) follows these rules. The owner of the rules is the user. One-page summary: `__WORKSPACE__/ONBOARDING.md`.

Paths used below:
- Workspace: `__WORKSPACE__`
- Brain vault: `__VAULT__` (memory files in `__VAULT__/memory/`)
- Reports: `__VAULT__/reports/`

## 1. Secrets and permissions
- Passwords, tokens, API keys and `.env` content are never written to any file, note, commit, log, report or chat.
- If a command needs a password or a login code, the user types it in their own terminal. The agent never types it.
- Permission given for one task does not carry over to the next task.
- What was refused or blocked in one agent's session is not handed to another agent.

## 2. Backup -> change -> verify -> rollback loop
1. **Start-of-work backup:** before critical work (system files, services, packages, reorganising the vault, moving data) take a full backup of everything it will touch. Write the backup path and its SHA-256 in the report.
2. **Step backup:** before each critical step, back up the files that step will touch.
3. **Verify:** test the result after each step (does the service run, does the command work, is lint clean).
4. **On error:** go back to the last step backup. Do not try the same method again; analyse the error, find a **different method** and write it down.
5. **Dead end:** if the work cannot be untangled, go back to the start-of-work backup, verify the state and tell the user.

## 3. Reports are required
After every critical job write a report under `__VAULT__/reports/` (template: `__WORKSPACE__/templates/report.md` if present, otherwise the kit's `templates/report.md`). The report holds:
- For every step the **date and time with seconds** (`date '+%F %T'`) and **who** did it (agent name/model or the user).
- The **full path** of every touched file and its content or diff before and after the change.
- Backups taken (path + SHA-256), verification results, failed attempts and why another method was chosen, rollbacks.
- The final state and open issues.

A missing report means unfinished work.

## 4. AI team
Claude Code, Codex (`codex exec`) and Gemini (`agy -p` or `gemini -p`) can call each other as sub-agents; any of them may be missing. How and under which rules: the `ai-team` skill. Which job goes to which model: the `agent-orchestration` skill and its `references/models.md`. Check quota first with `ai-limits --pick <level>`.

## 5. Other
- Results go into the brain through the end steps in section 6; no secrets or personal data of other people.
- Prefer moving to an archive folder (`_archive/`) over deleting.
- Do not say "it works" about something you did not verify.

## 6. Start and end of every AI session
Start:
1. Read `__WORKSPACE__/ONBOARDING.md` (one page) and this section.
2. `skill-sync --check`; if something is missing, `skill-sync`.
3. Pick skills from the `skill-manager` table and open them.
4. Search the brain: `brain-search "<topic>"`.
5. If you will call sub-agents: `ai-limits --pick <level>`.
6. If the brain sync is set up: `python3 __VAULT__/.agents/skills/brain-sync/scripts/check.py --short`.
7. If `__VAULT__/knowledge/brain-maintenance.md` has open questions or agent jobs, follow the `brain-maintenance` skill.

While working:
- In multi-part work the leader rules and the no-drifting rule of `agent-orchestration` apply.
- In creative work (free style, design, text) use `original-work`.
- If you built a UI (screen, site, app, dashboard), check it with `unslop` before delivery even if the task was something else.

End (for every meaningful job). Meaningful = changed files, produced a decision, or left work unfinished. A one-question answer needs no record.
- Report under `__VAULT__/reports/` (section 3).
- One line in `__VAULT__/knowledge/reports-index.md`: `- YYYY-MM-DD <report file name>: <one sentence>`.
- A session card at the top of `__VAULT__/memory/Sessions.md`: heading `## YYYY-MM-DD HH:MM · <label> · <session id>` (time from `date '+%F %H:%M'`; no session id from the client -> write the client name, e.g. `· codex`, never invent one). First line `- Agent: <client/account name>`, then three lines: done, verified, open.
- Lasting decision -> `knowledge/decisions.md`; lesson -> `knowledge/lessons.md`.
- Open work -> update its topic card in `__VAULT__/memory/Topics.md` (a `###` card under `## Active Topics`), or add a line to `knowledge/tasks.md`.
- Lasting facts -> `hafiza write --topic "<topic>" --text "<fact>" --source <report path>`.
- If the sandbox cannot write, put the report in your answer; the leader writes it.

<!-- __kit_managed__: install.sh updates this file and keeps a backup of the old one. Remove this line to keep your own version. -->
