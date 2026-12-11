# Hooks

Hooks are commands that an AI client runs at fixed moments (a new message, before a file edit, at the end of a session). The kit adds three small Python hooks; the upstream brain adds its own bridge.

## What the kit adds

| Client | Event | Command | What it does |
|---|---|---|---|
| Claude Code | `UserPromptSubmit` | `leader_guard.py` | Turns leader mode on/off from the message ("you are the lead", "leader mode off") |
| Claude Code | `UserPromptSubmit` | `skill_router.py --harness claude` | Suggests skills for the message |
| Claude Code | `PreToolUse` (Edit, Write, NotebookEdit) | `leader_guard.py` | In leader mode, denies the main agent's edits outside reports, knowledge, tasks, receipts, companion, plans and temp folders |
| Codex | `UserPromptSubmit` | `skill_router.py --harness codex` | Suggests skills |
| Codex | `SessionStart`, `Stop` | `finish_guard.py --harness codex` | If files changed but no brain receipt was written, sends the session back once with the end steps |
| Claude Code, Codex | `SessionStart` | `context-guard hook --event SessionStart` | Prints one line about the size of the start-of-session notes (`context: 7.2k/8k ok`) |
| Claude Code, Codex | `Stop` | `context-guard hook --event Stop` | When the notes are over budget, sends the session back once with "run context-guard fix" ([context-budget.md](context-budget.md)) |

Templates with `__VAULT__` and `__HOME__` placeholders: `settings/claude-settings.example.json`, `settings/codex-hooks.example.json`.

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

## The brain bridge
The upstream brain installer adds its own hooks (events `SessionStart`, `UserPromptSubmit`, `Stop`, `PostToolUse`, `PreCompact`, `SessionEnd`) to the vault's project-level settings (`<vault>/.claude/settings.local.json`, `<vault>/.codex/hooks.json`). See [brain.md](brain.md).

## Safety of the hooks
- Every hook fails open: on bad input or an error it prints `{}` (or allows the stop). A broken hook never locks you out of your client.
- The finish guard reminds only once per session and only for folders under the workspace, the vault and `~/Projects` (change with `FINISH_GUARD_ROOTS`).
- State files: `~/.local/state/leader-guard/`, `~/.local/state/finish-guard/`, `~/.local/state/skill-router/`.
