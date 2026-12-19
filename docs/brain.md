# The brain (second-brain vault)

The brain is a folder of Markdown notes (an Obsidian-compatible vault). The kit creates it from its own templates. The memory engine is [layered-agent-memory](https://github.com/gok8lp/layered-agent-memory), a small Python tool with no dependencies. Its command is `hafiza`. It shows the next session what happened in the earlier ones and keeps the memory notes small.

## What install.sh does
1. Creates the vault skeleton from `templates/vault/` (`templates/tr/vault/` with `--lang tr`): `memory/`, `knowledge/`, `reports/`. A file that already exists is kept as it is.
2. Fetches layered-agent-memory at a pinned commit (`HAFIZA_REF` in `install.sh`) with `git`, checks that the checkout is that commit and runs its own `install.sh --vault <vault>`. That puts the program in `~/.local/share/layered-agent-memory`, the command in `~/.local/bin/hafiza` and the settings in `~/.config/hafiza/env`.
3. Sets `HAFIZA_MEMORY_DIR=memory`, `HAFIZA_ACILIS_BUTCE=8000` (the opening budget, same as context-guard's 8,000) and `HAFIZA_KONU_HEDEF=1400` (Topics.md drains at 2,000 = context-guard's Topics budget, stops at 1,400) in `~/.config/hafiza/env`. With `--with-timer` on Linux it also enables `hafiza-ram.timer`.
4. Adds the three `hafiza` hooks to Claude Code (see [hooks.md](hooks.md)).

`--no-brain` skips steps 2-4; the skeleton is always created. To try a local copy of layered-agent-memory, set `AI_KIT_HAFIZA_SRC=<folder>`. To update hafiza, change `HAFIZA_REF` and run `./install.sh` again.

## Vault layout

```text
<vault>/
  memory/                  read at every session start; keep them short (see context-budget.md)
    Rules.md               short rules for every agent
    Profile.md             who the user is and how they work
    Topics.md              one ### topic card per active subject, under "## Active Topics"
    Sessions.md            newest session card on top: ## YYYY-MM-DD HH:MM · label · id
    Log.md                 one dated line per notable day
  knowledge/               durable notes: index, decisions, lessons, tasks, reports-index
                           + brain-maintenance.md (written by the brain-maintenance command)
  reports/                 one report per finished critical job
  .agents/skills/          the kit's skills and the third-party skills
  .agents/claude-memory/   optional shared Claude Code memory (brain-sync)
```

The kit's own rules live one level up, in the **workspace** folder (`~/ai-workspace` by default): `AGENTS.md`, `ONBOARDING.md`, `CLAUDE.md`.

## End of work
For every meaningful job (changed files, a decision, or unfinished work) the agent writes:
- a report in `reports/` and one line in `knowledge/reports-index.md`,
- a session card at the top of `memory/Sessions.md` (first line `- Agent: <client/account name>`; no session id -> the client name, never invented),
- decisions in `knowledge/decisions.md`, lessons in `knowledge/lessons.md`,
- open work as a topic card in `memory/Topics.md` or a line in `knowledge/tasks.md`,
- lasting facts with a source: `hafiza write --topic "<topic>" --text "<fact>" --source <report path>`.

The finish guard (Codex, agy) checks that `memory/Sessions.md` or `reports/` changed during the session.

## Useful hafiza commands
- `hafiza map`: the short topic map the session-start hook shows.
- `hafiza open "<title>"`: one full topic card.
- `hafiza ram`: how full the memory notes are; `hafiza ram --drain` moves old session cards to an archive.
  When the notes pass the opening budget it also pages the oldest topic cards out of `Topics.md` (word for word, with a one-line trace under `## Closed Topics`). `hafiza-ram.timer` (`--with-timer`, Linux) runs this every 30 minutes, no model call.
- `hafiza facts search <words>`: sourced facts.
- `hafiza sources audit <files>`: lines without a date or a source.

`hafiza --help` lists every command; layered-agent-memory's README explains them.

## Maintenance
`brain-maintenance` (command) lists stale topic cards, old open lines in `knowledge/tasks.md`, reports missing from the index and missing memory files. With `hafiza` installed it adds `hafiza ram`, `hafiza sources audit` and `hafiza lessons list`. It writes `knowledge/brain-maintenance.md`; `--dry-run` only prints. To run it weekly with systemd:

```ini
# ~/.config/systemd/user/brain-maintenance.service
[Service]
Type=oneshot
ExecStart=%h/.local/bin/brain-maintenance

# ~/.config/systemd/user/brain-maintenance.timer
[Timer]
OnCalendar=Sun 10:00
Persistent=true
[Install]
WantedBy=timers.target
```

`systemctl --user enable --now brain-maintenance.timer`. On macOS use `crontab -e`: `0 10 * * 0 $HOME/.local/bin/brain-maintenance`.

## Search
`brain-search "<topic>"` is a plain text search over the notes, so it also works in read-only sandboxes. With `hafiza` installed it adds `hafiza facts search` results.

## Removing it
`./uninstall.sh` runs layered-agent-memory's own `install.sh --uninstall` and takes the hooks out. Your vault, `~/.config/hafiza/env` and `~/.local/state/hafiza` stay.
