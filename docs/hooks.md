# Hooks

Hooks are commands that an AI client runs at fixed moments (a new message, before a file edit, at the end of a session). The kit adds three small Python hooks and the three hooks of its memory engine, `hafiza`.

## What the kit adds

| Client | Event | Command | What it does |
|---|---|---|---|
| Claude Code | `UserPromptSubmit` | `leader_guard.py` | Turns leader mode on/off from the message ("you are the lead", "leader mode off") |
| Claude Code | `UserPromptSubmit` | `skill_router.py --harness claude` | Suggests skills for the message |
| Claude Code | `PreToolUse` (Edit, Write, NotebookEdit) | `leader_guard.py` | In leader mode, denies the main agent's edits outside the vault's reports, knowledge, tasks, memory and plans folders and temp folders |
| Codex | `UserPromptSubmit` | `skill_router.py --harness codex` | Suggests skills |
| Codex | `SessionStart`, `Stop` | `finish_guard.py --harness codex` | If files changed but neither `memory/Sessions.md` nor `reports/` changed, sends the session back once with the end steps |
| Claude Code, Codex | `SessionStart` | `context-guard hook --event SessionStart` | Prints one line about the size of the start-of-session notes (`context: 7.2k/8k ok`) |
| Claude Code, Codex | `Stop` | `context-guard hook --event Stop` | When the notes are over budget, sends the session back once with "run context-guard fix" ([context-budget.md](context-budget.md)) |
| Claude Code | `SessionStart` | `hafiza/acilis.py --hook claude` | Shows a short map of the topic cards (title, next step) and a warning when the memory notes are full |
| Claude Code | `PostToolUse` | `hafiza/baglam_bekci.py` | Counts tool output per session; at 120k, 250k and 400k characters it asks once to write facts down and hand heavy reads to sub-agents |
| Claude Code | `Stop` | `hafiza/bitti_bildir.py` | Sends a phone or desktop notice when a prompt took 5 minutes or more |

Templates with `__VAULT__` and `__HOME__` placeholders: `settings/claude-settings.example.json`, `settings/codex-hooks.example.json`, `settings/hafiza-claude-hooks.example.json` (only merged when hafiza is installed; the scripts live in `~/.local/share/layered-agent-memory/hafiza/`).

## How install.sh merges them
`scripts/merge_hooks.py` reads the template, replaces `__VAULT__` and `__HOME__`, and adds only the entries that are missing from `~/.claude/settings.json` (or `$CLAUDE_CONFIG_DIR/settings.json`) and `~/.codex/hooks.json`. Other settings and your own hooks stay. Before writing it copies the file to `~/.local/state/ai-workspace-kit/backup-<date>/settings/`.

```bash
python3 scripts/merge_hooks.py --example settings/claude-settings.example.json \
  --target ~/.claude/settings.json --vault ~/ai-workspace/brain --check    # are all present?
python3 scripts/merge_hooks.py ... --remove                               # take them out
```

`uninstall.sh` uses `--remove`.

Codex asks once to trust new hooks. Open `codex` in a terminal and approve them.

## Gemini / Antigravity (agy)
The router and the finish guard also understand agy's events (`--harness antigravity`: `PreInvocation` for the router, `Stop` for the finish guard). agy's hook settings file differs between versions, so the kit does not edit it. Add the two commands by hand where your agy version keeps hooks:

```text
python3 <vault>/.agents/skills/skill-manager/scripts/skill_router.py --harness antigravity
python3 <vault>/.agents/skills/agent-orchestration/scripts/finish_guard.py --harness antigravity
```

## The memory engine
The `hafiza` hooks read the vault from `~/.config/hafiza/env` (`HAFIZA_VAULT`, `HAFIZA_MEMORY_DIR=memory`), so they work in every folder. See [brain.md](brain.md).

## Safety of the hooks
- Every hook fails open: on bad input or an error it prints `{}` (or allows the stop). A broken hook never locks you out of your client.
- The finish guard reminds only once per session and only for folders under the workspace, the vault and `~/Projects` (change with `FINISH_GUARD_ROOTS`).
- State files: `~/.local/state/leader-guard/`, `~/.local/state/finish-guard/`, `~/.local/state/skill-router/`.
