# The brain (second-brain vault)

The brain is a folder of Markdown notes (an Obsidian-compatible vault) plus a small Python tool, `beyin.py`, that hooks into your AI clients. It remembers what happened in earlier sessions and hands the important parts to the next one.

## Where it comes from
The brain tool is **not** part of this kit. It is the MIT-licensed upstream project [avenoxai/avenoxbeyin](https://github.com/avenoxai/avenoxbeyin). `install.sh`:

1. asks the GitHub API for the latest release (`releases/latest`),
2. downloads `beyin-v3-X.Y.Z.zip` and `beyin-v3-X.Y.Z.zip.sha256`,
3. checks the SHA-256 and stops if it does not match,
4. runs `python3 scripts/install_v3.py --vault <vault>` from the release,
5. runs `python3 <vault>/beyin.py doctor`.

If `<vault>/.beyin-version` already holds the latest version, steps 2-4 are skipped. `--no-brain` skips all of it. Upstream's own docs describe every `beyin.py` command; `python3 <vault>/beyin.py --help` lists them.

## Vault layout

```text
<vault>/
  AGENTS.md, CLAUDE.md     upstream managed block (do not put the kit rules here)
  beyin.py                 upstream entry point
  *850-Companion/          upstream companion notes: Core, Rules, Threads, Last-Session, Journal
  knowledge/               kit skeleton: index.md, decisions.md, lessons.md, reports-index.md
                           + brain-maintenance.md (written by the brain-maintenance command)
  reports/                 one report per finished critical job (kit rule)
  receipts/                upstream: proof that a session finished its end steps
  tasks/                   upstream: open work (beyin.py task-create / task-update)
  .agents/skills/          the kit's skills and the third-party skills
  .agents/claude-memory/   optional shared Claude Code memory (brain-sync)
```

The kit's own rules live one level up, in the **workspace** folder (`~/ai-workspace` by default): `AGENTS.md`, `ONBOARDING.md`, `CLAUDE.md`. Upstream manages a block inside the vault's own `AGENTS.md`; keeping the two apart avoids conflicts.

## Companion, knowledge, receipts
- **Companion** notes are what every session reads first: current threads, the last session card, core facts, rules. Upstream creates and loads them through its hooks.
- **knowledge/** holds durable notes. The kit adds four files: `decisions.md`, `lessons.md`, `index.md` and `reports-index.md` (one line per report). They are created only when missing; your edits are never overwritten.
- **receipts/** are written by `beyin.py receipt` at the end of a session. They prove the end steps were done. The finish guard (Codex, agy) and the upstream Claude hook check for them.

## Hooks that the brain adds
The upstream installer adds its bridge hooks (`SessionStart`, `UserPromptSubmit`, `Stop`, `PostToolUse`, `PreCompact`, `SessionEnd`) to the vault's **project-level** settings: `<vault>/.claude/settings.local.json` for Claude Code and `<vault>/.codex/hooks.json` for Codex (checked with release 3.25.1). They run when a client is started inside the vault. The kit does not add or change them. If you want the bridge in every folder, copy those entries into your global settings by hand; run `python3 <vault>/beyin.py doctor` afterwards.

## Maintenance
`brain-maintenance` (command) lists stale threads and tasks, reports missing from the index, real broken links and the health from `beyin.py doctor`, and writes `knowledge/brain-maintenance.md`. `--dry-run` only prints. To run it weekly with systemd:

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
`brain-search "<topic>"` tries `beyin.py context` first. A new vault has no search index yet, and read-only sandboxes cannot write the brain's state folder; in both cases it falls back to a plain text search over the vault.

## Updating the brain
Run `./install.sh` again. It installs the newest upstream release over the old one (upstream keeps your notes). The `beyin-guncelle` skill that upstream installs explains rollbacks.
