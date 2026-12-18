---
name: brain-doctor
description: Checks that the brain setup actually works - commands on PATH, skill links, hooks, memory budget, timers, device sync. Use when the user says "brain doctor", "is the brain working", "memory is broken", "hooks don't run", or after an install or update. Not for checking whether the notes are true (brain-audit) or for writing notes.
---

# Brain doctor

Run the checks below from the vault root, read the output, then tell the user three things: what works, what is broken or not verified, and the one next fix. Short and concrete, no raw logs, no private note content. A command that exits 0 but prints nothing is "not verified", not "works".

| Check | Command | Healthy |
|---|---|---|
| skill links | `skill-sync --check` | `total missing: 0, broken: 0, indirect: 0` |
| start-of-session budget | `context-guard check` | `result: OK (exit 0)` |
| memory engine | `hafiza ram` | every file under its limit, no warning line |
| search | `brain-search "Topics"` | at least one hit in `memory/` |
| team board (Claude Code) | `claude mcp list` | `team-board` connected (run `claude` once in the vault and trust it first) |
| timers (Linux) | `systemctl --user list-timers 'hafiza-*' 'context-guard*' 'brain-sync*'` | each timer has a next run; a `failed` unit means its last run broke: `journalctl --user -u <unit> -n 20` |
| device sync (if set up) | `python3 .agents/skills/brain-sync/scripts/check.py --short` | no `problem` line |

Fixes, smallest first:
- **Missing command:** `~/.local/bin` is not on `PATH`, or the kit folder moved. Run `./install.sh` again from the kit folder.
- **Skill links broken:** `skill-sync`.
- **Over budget:** `context-guard fix --dry-run`, show the plan, then `context-guard fix`; or `hafiza ram --drain`. Both move old parts to the archive word for word; nothing is deleted. If `memory/Rules.md` or `memory/Profile.md` is the large one, suggest moving the long reasons to a separate note; do not rewrite them yourself.
- **Hook not firing:** open a new session in the vault folder; in Codex approve the hooks once ("Trust all"); in Claude Code check `settings.json` still has the kit's hook entries (`./install.sh --dry-run` shows what it would add).
- **Timer failed:** read its last 20 log lines, fix the cause, `systemctl --user start <unit>` once and check again.

Never make a check green by deleting state, notes or archives. A network failure during an update check does not prove the setup is current.
