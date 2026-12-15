[English](README.md) · [Türkçe](README.tr.md) · [Español](docs/i18n/README.es.md) · [Deutsch](docs/i18n/README.de.md) · [Français](docs/i18n/README.fr.md) · [Português](docs/i18n/README.pt.md) · [Русский](docs/i18n/README.ru.md) · [中文](docs/i18n/README.zh.md) · [日本語](docs/i18n/README.ja.md) · [العربية](docs/i18n/README.ar.md) · [हिन्दी](docs/i18n/README.hi.md)

# AI Workspace Kit

A ready-made working setup for people who use AI coding assistants in the terminal (Claude Code, Codex, Gemini CLI). It gives them a shared memory, shared rules and a way to work as a team. It runs on your own computer; no server is needed.

**What you get**
- A second brain: a folder of notes the assistants read at the start of a session and update at the end, so the next session knows what happened.
- Skills: short guides that tell an assistant the best way to do a kind of task (debugging, tests, UI, reviews, ...). A hook suggests the right one for each message.
- Team work: one assistant can lead and hand parts of the work to the others; a local message board lets them talk.
- House rules: back up before changing, verify after, write a report, never write secrets anywhere.

**Who it is for:** anyone on Linux or macOS (Windows through WSL) who uses at least one of Claude Code, Codex or Gemini CLI.

## Install in 3 steps

1. Get the kit:
   ```bash
   git clone https://github.com/gok8lp/ai-workspace-kit
   cd ai-workspace-kit
   ```
2. Try it without changing anything (give the same options you will use in step 3, so the preview matches):
   ```bash
   ./install.sh --dry-run                        # or: ./install.sh --dry-run --vault ~/Notes/brain
   ```
   The dry run writes nothing, but it still asks `api.github.com` for the latest brain release (add `--no-brain` to stay offline).
3. Install:
   ```bash
   ./install.sh                              # vault at ~/ai-workspace/brain
   ./install.sh --vault ~/Notes/brain        # or pick where the vault goes
   ```
   `--vault DIR` only chooses the folder for the brain (the "vault": your notes, plus the brain's scripts and the kit's skills). Without it the vault is `~/ai-workspace/brain`. Point it at an existing vault to add the kit to it; your notes are kept.

**What the installer writes** (all places it touches):

| | Where | What |
|---|---|---|
| a | the vault (`--vault`, default `~/ai-workspace/brain`) | the upstream brain (`beyin.py`, companion notes, its hooks in `<vault>/.claude/` and `<vault>/.codex/`), `knowledge/`, `reports/`, kit skills in `.agents/skills/` |
| b | the workspace (`~/ai-workspace/`, change with `--workspace`) | `AGENTS.md`, `ONBOARDING.md`, `CLAUDE.md`, `templates/report.md`. A file you changed yourself is kept; the kit version goes next to it as `*.kit-new` |
| c | your AI client config, only for clients whose config folder already exists | Claude Code: hook entries merged into `settings.json`, a short pointer block in `CLAUDE.md`, two MCP servers (`context7`, `team-board`) at user scope, skill links in `skills/`. Codex: `~/.codex/hooks.json`, pointer block in `~/.codex/AGENTS.md`, skill links. Gemini/agy: pointer block in `~/.gemini/GEMINI.md`, skill links |
| d | `~/.local/bin` | the commands `brain-search`, `skill-sync`, `ai-limits`, `brain-maintenance`, `context-guard` (links), plus `~/.config/ai-workspace-kit/config.env` and `~/.local/share/context-guard/` |
| e | state and config | `~/.local/state/ai-workspace-kit/` (backups and the install record), `~/.config/ai-workspace-kit/` (`config.env`, optional `models.json`), `~/.config/context-guard/` (budgets) |

The upstream brain also adds its own client folders to the vault (`.kiro/`, `.omp/`, `.opencode/`, `.pi/`) and a desktop file. **Keep the cloned kit folder where it is:** the commands and MCP entries point into it; if you must move it, run `./uninstall.sh` first, move, then install again. `ai-limits` (through `codexbar`) may start `codex` and so create `~/.codex`.

Every changed file is backed up first (to `~/.local/state/ai-workspace-kit/backup-<date>/`), your own entries are kept, and `./uninstall.sh` removes only what the kit added. The kit never creates a client's config folder: if `codex` or `gemini`/`agy` is installed but `~/.codex` or `~/.gemini` does not exist yet, the installer says what it skipped; start that client once and run `./install.sh` again.

Good to know before you run step 3:
- **PATH:** the commands are linked into `~/.local/bin`. That folder must be on your `PATH`. If `echo $PATH` does not show it, add this line to `~/.bashrc` (or `~/.zshrc`) and open a new terminal: `export PATH="$HOME/.local/bin:$PATH"`. The installer warns you when it is missing.
- **Claude config folder:** if you keep your Claude config somewhere else, the installer uses `$CLAUDE_CONFIG_DIR` instead of `~/.claude`. Check `echo $CLAUDE_CONFIG_DIR` before you install.
- **"action needed: the brain added hook files" in the installer's output** (the upstream installer calls it `trust_review_required`; its full JSON result is kept in `~/.local/state/ai-workspace-kit/brain-install-result.json`): the upstream brain added or changed hook files in the vault, and your client must approve them once before they run. Claude Code: start `claude` in the vault and accept the folder trust question. Codex: start `codex` in the vault and approve the hooks (`/hooks`, "Trust all and continue"). Gemini/Antigravity: trust the vault folder. Then open a new session. This is not an error.

Then open your AI client in the vault folder.

## First run: check it works

Run these checks in a new terminal. Each one tells you what you should see. The first three are for every client; the MCP rows are one per client: use the row of the client you have.

| Command | You should see | If not |
|---|---|---|
| `skill-sync --check` | last line `total missing: 0, broken: 0, indirect: 0`. A line `skipped: <folder> (client not set up)` only means that client has no config folder yet | run `skill-sync` once, then check again |
| `context-guard check` | last line `result: OK (exit 0)` | `WARN` or `OVER` means the start-of-session notes are long: run `context-guard fix --dry-run` |
| `brain-search "<any word you wrote in a note>"` | matching notes (it syncs the search index first, so new notes are found). Rules not found? Try `Kurallar`. In a new, empty vault you get a note that says it used the plain text search (fallback); that is normal | command not found: fix `PATH` (above) |
| Claude Code: `claude mcp list` | `context7` and `team-board` in the list (the installer adds them) | not listed: `uv` is missing; install it and run `./install.sh` again |
| Codex: `codex mcp list` | `context7` and `team-board`, once you copied them from `settings/codex-config.example.toml` into `~/.codex/config.toml` (the installer does not edit that file) | not listed: copy the entries, replacing `__KIT__` and `__VAULT__` |
| Gemini CLI: `gemini mcp list` (or `/mcp` inside `gemini`); Antigravity: `agy mcp list` | `context7` and `team-board`, once you merged them from `settings/gemini-mcp.example.json` (Gemini CLI: `~/.gemini/settings.json`; Antigravity: `~/.gemini/config/mcp_config.json`) | not listed: merge the `mcpServers` block, replacing `__KIT__` and `__VAULT__` |

**team-board says "Not checked"?** That is expected at first. Claude Code only checks MCP servers in folders you trust. Run `claude` once inside the vault folder (`cd ~/ai-workspace/brain && claude`), accept the trust question, then run `claude mcp list` again.

**What changes after installing:** your assistants start each session with the notes of the last one, get a skill suggestion for every message, follow the same rules, and have five new commands: `brain-search`, `skill-sync`, `ai-limits`, `brain-maintenance`, `context-guard`. Every file the installer touches is backed up first; `./uninstall.sh` takes it all back.

**Context budget guard:** several assistants add to the same start-of-session notes every day, so the notes keep growing until the client cuts them and the newest handoff is lost. The kit measures them at every session start, reminds the assistant once when they are over budget, and moves old history to an archive folder without deleting a line.

![Architecture](docs/architecture.svg)

---

# Details

- [File layout](#file-layout)
- [The brain](#the-brain)
- [Skills and the skill router](#skills-and-the-skill-router)
- [Leader mode and the AI team](#leader-mode-and-the-ai-team)
- [Team board MCP](#team-board-mcp)
- [Commands](#commands)
- [Context budget guard](#context-budget-guard)
- [Hooks](#hooks)
- [Working rules](#working-rules)
- [Sync between devices](#sync-between-devices)
- [Install options, update, uninstall](#install-options-update-uninstall)
- [Troubleshooting](#troubleshooting)
- [Known issues](#known-issues)
- [Third-party licenses](#third-party-licenses)

## File layout

```text
ai-workspace-kit/
  install.sh               installer (Linux, macOS)
  uninstall.sh             takes the installer's changes back
  bin/                     ai-limits, brain-search, skill-sync, brain-maintenance (linked into ~/.local/bin)
  skills/                  the kit's own skills (copied into <vault>/.agents/skills)
    skill-manager/         task -> skill table, skill router hook, update and usage scripts
    ai-team/               calling Claude Code / Codex / Gemini as sub-agents, brain-search
    agent-orchestration/   leader mode, leader guard, finish guard, fleet supervisor, lane cards
    original-work/         creative work without AI slop
    brain-maintenance/     weekly brain upkeep
    brain-sync/            git sync of the vault, shared Claude memory, timers
    team-board/            how to use the team-board MCP
    context-budget/        how agents keep the start-of-session notes short (goes with tools/context-guard)
  mcp/team-board/          local stdio MCP server (Python, SQLite)
  settings/                example settings for Claude Code, Codex, Gemini
  templates/               AGENTS.md, ONBOARDING.md, CLAUDE.md, report.md, knowledge/ skeleton
    tr/                    Turkish versions
  scripts/                 third-party-skills.sh, merge_hooks.py, verify.sh
  docs/                    architecture.svg, workflow.svg, detail pages, i18n/
  tools/context-guard/     context-guard: check / fix / hook for the start-of-session notes (docs/context-budget.md)
    cguard/                check, fix, hook, archive planning, backups
    schedulers/            weekly systemd timer, launchd plist, crontab line
    tests/                 unit tests (run by scripts/verify.sh)
```

After installing:

```text
~/ai-workspace/            workspace: AGENTS.md, ONBOARDING.md, CLAUDE.md, templates/report.md
~/ai-workspace/brain/      the vault (brain)
~/.config/ai-workspace-kit/config.env
~/.local/share/context-guard/              context-guard (command: ~/.local/bin/context-guard)
~/.config/context-guard/budgets.toml       your budgets (written once, never overwritten)
~/.local/state/ai-workspace-kit/backup-<date>/   backups of every changed file
```

## The brain

The brain tool comes from the MIT-licensed upstream project [avenoxai/avenoxbeyin](https://github.com/avenoxai/avenoxbeyin); this repo does not copy it. The installer downloads the latest release (`beyin-v3-X.Y.Z.zip`), checks its SHA-256 file, runs the release's `install_v3.py --vault <vault>` and then `beyin.py doctor`.

- **Companion** notes (threads, last session, core facts, rules): created and loaded by upstream at session start.
- **knowledge/**: the kit adds `index.md`, `decisions.md`, `lessons.md`, `reports-index.md` (only when missing).
- **reports/**: one report per critical job.
- **receipts/**: written by `beyin.py receipt` at the end of a session.

**Turkish-first names.** The upstream brain and its companion notes and starter skills are written in Turkish first. You will see Turkish file and folder names in your vault even if you install with the English templates. The main ones:

| You will see | It means |
|---|---|
| `🔮 850-Companion/` | the companion folder (the notes read at every session start) |
| `Kurallar.md` | Rules |
| `Kurallar-Detay.md` | full text of the rules (when `Kurallar.md` is cut short) |
| `Threads.md`, `Last-Session.md`, `Core.md`, `Journal.md` | open threads, last session card, core facts, journal (English names already) |
| `Arşiv/` | Archive (old history) |
| `🏰 300-Projects/<project>/Kurallar.md` | rules for one project |
| `beyin`, `beyin-doktor`, `beyin-guncelle`, `beyin-kontrol`, `veri-cek` | brain skills: memory work, health check, update, memory audit, import what another chat app knows about you |

`context-guard` finds the companion folder by the word `Companion` in its name and accepts both `Rules.md` and `Kurallar.md`. The kit's own notes, skills and docs are in English (`--lang tr` gives Turkish workspace templates).

Optional add-on: [layered-agent-memory](https://github.com/gok8lp/layered-agent-memory) puts a scored, layered memory on top of the brain (opening by score, a context guard, a nightly sleep pass). It is a separate install.

More: [docs/brain.md](docs/brain.md).

## Skills and the skill router

A fresh install has three kinds of skills, 61 in total:

| Kind | Count | Where they come from |
|---|---|---|
| Kit skills | 8 | this repo (`skills/`) |
| Brain starter skills | 5 | the upstream brain installer (`beyin*`, `veri-cek`); they are in Turkish |
| Third-party skills | 48 | downloaded from their original repos at a fixed commit (see the license table); skipped with `--no-skills` |

With `--no-skills` you get 13. `skill-sync` links them into `~/.claude/skills`, `~/.codex/skills` and `~/.gemini/config/skills`.

The skill router hook reads each message and suggests matching skills (English and Turkish keywords; easy to extend). It never blocks the assistant.

More: [docs/skills.md](docs/skills.md).

## Leader mode and the AI team

Say "you are the lead" and the session becomes a team leader (`agent-orchestration`): it plans, writes a lane card per part, hands parts to sub-agents (Claude, Codex, Gemini; whichever is installed), and has a different, fresh agent check each result. In Claude Code a hook enforces it: the leader cannot edit project files, only plans, reports and brain notes. "leader mode off" ends it.

Before each sub-agent call `ai-limits --pick simple|medium|heavy|image|team` reads the subscription usage (through the CodexBar CLI) and picks a provider with room left. Model names per level: `skills/agent-orchestration/references/models.md` and `~/.config/ai-workspace-kit/models.json`.

| Client | Used for | If missing |
|---|---|---|
| Claude Code | leader, code, brain upkeep | skipped |
| Codex (`codex exec`) | code, second opinion | skipped |
| Gemini CLI / Antigravity (`gemini`, `agy`) | long context, second opinion | skipped |

## Team board MCP

`mcp/team-board` is a small local MCP server (stdio, Python, `uv`). Tools and their arguments:

| Tool | Arguments |
|---|---|
| `send` | `to` (agent name or `all`), `topic`, `text`, `sender` (optional; default: this client's name) |
| `inbox` | `who` (optional; default: this client), `unread_only` (default true), `limit` (default 20) |
| `reply` | `message_id`, `text`, `sender` (optional) |
| `topics` | none |
| `brain_search` | `query`, `limit` (default 5) |
| `read_note` | `path` (inside the vault) |

Example: `send(to="codex", topic="review", text="Please review the diff in ~/proj")`. Messages live in `~/.local/share/team-board/team.db` for 90 days. `read_note` cannot leave the vault and refuses `.claude`, `_archive`, `receipts` and private notes. The installer also registers [context7](https://context7.com) for library docs.

More: [docs/mcp.md](docs/mcp.md).

## Commands

| Command | What it does |
|---|---|
| `brain-search "<topic>"` | search the brain (falls back to plain text search) |
| `skill-sync [--check]` | link vault skills into every agent's skill folder |
| `ai-limits [--pick LEVEL] [--json]` | subscription usage and model choice |
| `brain-maintenance [--dry-run]` | stale threads/tasks, unindexed reports, brain health |
| `context-guard check\|fix\|hook` | size of the start-of-session notes; see below |

## Context budget guard

The client loads the companion notes (Rules, Core, Threads, Last-Session, Journal) and AGENTS.md / CLAUDE.md at every session start, and cuts hook-added context at 10,000 characters. `context-guard` keeps them inside a budget. Full page: [docs/context-budget.md](docs/context-budget.md).

```bash
context-guard check            # sizes, budgets, VISIBLE = what the opening really shows; exit 0 ok / 1 warn / 2 over
context-guard fix --dry-run    # what fix would move; writes nothing
context-guard fix              # old Last-Session cards + Threads history -> archive folder (backup, verify, rollback)
context-guard hook --event SessionStart|Stop   # used by the hooks below
```

| Note | Budget | `fix` changes it? |
|---|---|---|
| Rules / Kurallar.md | 800 | no, report only |
| Core.md | 2,500 | no, report only |
| Threads.md | 2,000 | yes: closed threads and older dated lines move |
| Last-Session.md | 1,500 | yes: older cards move to `Last-Session-YYYY-MM.md` |
| Journal.md | 400 | no, report only |
| all companion notes | 8,000 (client cut: 10,000) | |
| AGENTS.md + CLAUDE.md (+ global) | 8,000 | no, report only |
| MEMORY.md | 150 lines (client loads 200) | no, report only |

- With avenoxbeyin in the vault, VISIBLE comes from `beyin.py doctor --json` (the bridge gives each note a share of its budget); without it, check prints an estimate and labels it `estimated`.
- `fix` uses an archive folder that already exists (`Arşiv`, `Archive`, `_arsiv` ...; list in `budgets.toml`), else creates `Archive/`.
- Hooks: SessionStart prints one line (`context: 7.2k/8k ok`); Stop reminds once per session when over budget.
- `./install.sh --with-timer` also runs `fix` + `check` every Sunday (systemd user timer or launchd).

## Hooks

| Client | Event | Hook |
|---|---|---|
| Claude Code | UserPromptSubmit | leader guard, skill router |
| Claude Code | PreToolUse (Edit, Write, NotebookEdit) | leader guard |
| Codex | UserPromptSubmit | skill router |
| Codex | SessionStart, Stop | finish guard (reminds once if files changed but no receipt was written) |
| Claude Code, Codex | SessionStart, Stop | context-guard (one-line size report; one reminder per session when over budget) |

The brain's own hooks are installed by upstream into the vault's project settings. The kit merges its entries with `scripts/merge_hooks.py`, keeps your own hooks, and backs up the file first. More: [docs/hooks.md](docs/hooks.md).

## Working rules

`templates/AGENTS.md` becomes `~/ai-workspace/AGENTS.md`; a one-page `ONBOARDING.md` sits next to it, and a short pointer block in `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md` and `~/.gemini/GEMINI.md` sends every session there. The core loop:

1. back up before a critical change,
2. change one step at a time,
3. verify after each step,
4. on error go back and try a different method,
5. write a report and a receipt.

![Workflow](docs/workflow.svg)

More: [docs/workflow.md](docs/workflow.md). Turkish templates: `./install.sh --lang tr`.

## Sync between devices

Optional. Push the vault to a **private** git remote and use the `brain-sync` skill:

```bash
bash <vault>/.agents/skills/brain-sync/scripts/install-timer.sh <vault> --with-sync   # this device
bash <vault>/.agents/skills/brain-sync/scripts/setup-device.sh <remote-url> <vault>   # a new device
python3 <vault>/.agents/skills/brain-sync/scripts/check.py --short                    # health
```

It commits, rebases and pushes every 2 minutes and checks every 15 minutes. It never force-pushes and never blocks: on a conflict the other device's version stays and yours is kept next to it as a `*.conflict-*` copy for you to review, and a note written on another device is searchable right after it arrives. The timers follow the clock, so a late login does not stop them, and the check reports a timer that has no next run. It can also share the Claude Code memory folder between devices.

## Install options, update, uninstall

```text
./install.sh [--workspace DIR] [--vault DIR] [--lang en|tr] [--dry-run]
             [--no-brain] [--no-skills] [--no-hooks] [--no-mcp] [--with-timer]
```

- **Safe to rerun:** unchanged files are skipped. A workspace `AGENTS.md` you wrote yourself is kept; the kit version is saved as `AGENTS.md.kit-new`.
- **Update:** `git pull && ./install.sh` (updates the kit skills and the brain to the latest release). Third-party skills: `scripts/third-party-skills.sh --vault <vault> --update`, or `skill-source-update --dry-run` first.
- **Uninstall:** `./uninstall.sh --dry-run`, then `./uninstall.sh`. It removes the command links (restoring any file they replaced), the kit's hook entries, the pointer blocks, the MCP entries it added, context-guard (with its timer, and its `budgets.toml` if you did not change it), the settings/instruction files the installer itself created once they are empty again, and the config. Your vault, notes and context-guard backups stay.
- **Check the kit itself:** `scripts/verify.sh` (syntax, tests, shellcheck, JSON/SVG, privacy scan).

Requirements: `bash`, `git`, `python3` 3.10+, `curl` and `unzip` (brain download). Optional: `uv` (team-board MCP), `codexbar` (`ai-limits`), `claude`, `codex`, `agy`/`gemini`.

## Troubleshooting

Common cases (codexbar missing, Codex hooks not running, leader mode blocking, team-board not starting, sync errors): [docs/faq.md](docs/faq.md).

## Known issues

- context-guard's VISIBLE column is exact only with avenoxbeyin (`beyin.py doctor --json`); other setups get an estimate of a 10,000-character cut in load order.
- `fix` only moves Last-Session cards and Threads lines. Core, Rules, Journal and AGENTS.md / CLAUDE.md over budget must be shortened by hand.
- The hooks run `beyin.py doctor` (about 1 s on a typical vault, at most 3 s); a slower doctor falls back to the estimate.
- `--with-timer` is tested on Linux (systemd user timer); the macOS launchd path is not tested in CI.
- `uninstall.sh` leaves the skill links in `~/.claude/skills` etc. that point into the vault; it prints the command to remove them.
- Gemini / Antigravity hooks are not set up automatically (their hook file differs between versions); see [docs/hooks.md](docs/hooks.md).

## Third-party licenses

The kit itself is MIT ([LICENSE](LICENSE)). The following are **not** included in this repo; the installer downloads them from their sources, and each keeps its own license (the repo's LICENSE file is copied next to each skill).

| Source | License | Used for |
|---|---|---|
| [avenoxai/avenoxbeyin](https://github.com/avenoxai/avenoxbeyin) | MIT | the brain (`beyin.py`, companion, receipts) |
| [obra/superpowers](https://github.com/obra/superpowers) | MIT | brainstorming, writing-plans, executing-plans, subagent-driven-development, dispatching-parallel-agents, systematic-debugging, test-driven-development, verification-before-completion, requesting/receiving-code-review, using-superpowers |
| [anthropics/skills](https://github.com/anthropics/skills) | Apache-2.0 | frontend-design, webapp-testing, mcp-builder |
| [zarazhangrui/frontend-slides](https://github.com/zarazhangrui/frontend-slides) | MIT | frontend-slides |
| [trailofbits/skills](https://github.com/trailofbits/skills) | CC-BY-SA-4.0 | static-analysis-semgrep, supply-chain-risk-auditor, firebase-apk-scanner, differential-review, modern-python, rust-review, sharp-edges, property-based-testing |
| [K-Dense-AI/claude-scientific-skills](https://github.com/K-Dense-AI/claude-scientific-skills) | MIT | scientific-writing |
| [cloudflare/security-audit-skill](https://github.com/cloudflare/security-audit-skill) | MIT | security-audit |
| [android/skills](https://github.com/android/skills) | Apache-2.0 | testing-setup, anr-audit-and-fix, android-permissions-security, android-intent-security, jetpack-compose-performance, r8-analyzer, edge-to-edge, agp-9-upgrade |
| [Kotlin/kotlin-agent-skills](https://github.com/Kotlin/kotlin-agent-skills) | Apache-2.0 | kotlin-tooling-agp9-migration, kotlin-tooling-java-to-kotlin |
| [caru-ini/stack-diagram](https://github.com/caru-ini/stack-diagram) | MIT | stack-diagram |
| [nextlevelbuilder/ui-ux-pro-max-skill](https://github.com/nextlevelbuilder/ui-ux-pro-max-skill) | MIT | ui-ux-pro-max |
| [DietrichGebert/ponytail](https://github.com/DietrichGebert/ponytail) | MIT | ponytail |
| [affaan-m/ECC](https://github.com/affaan-m/ECC) | MIT | kotlin-patterns, kotlin-coroutines-flows, kotlin-testing, android-clean-architecture, python-patterns, python-testing, docker-patterns, search-first |
| [heydamir/unslop](https://github.com/heydamir/unslop) | CC-BY-4.0 | unslop |
| [erkamyaman/unslop-anything](https://github.com/erkamyaman/unslop-anything) | MIT | unslop-anything |
| [modelcontextprotocol/python-sdk](https://github.com/modelcontextprotocol/python-sdk) (`mcp`, via uv) | MIT | team-board MCP server |
| [Context7](https://context7.com) | remote service | library docs MCP |

Exact commits: `skills/skill-manager/references/skill-sources.json`. Licenses are as recorded there; check each repo before redistributing anything.
