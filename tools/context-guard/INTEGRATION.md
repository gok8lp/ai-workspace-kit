# context-guard: integration notes for install.sh and README

`install.sh` now does all of this (`install_context_guard`, the hook entries in `settings/*.example.json`,
`--with-timer` for the weekly run) and `uninstall.sh` takes it back. This page stays as the reference for a
manual setup. The skill goes through the kit skill list (`<vault>/.agents/skills/context-budget`, linked by
`skill-sync`) instead of the copy shown below.

## 1. install.sh lines

Copy the tool to a stable place, put a launcher on PATH, keep user budgets outside the repo:

```sh
# --- context-guard ---------------------------------------------------------
CG_HOME="$HOME/.local/share/context-guard"
mkdir -p "$CG_HOME" "$HOME/.local/bin" "$HOME/.config/context-guard"
cp -R "$KIT_DIR/tools/context-guard/." "$CG_HOME/"
chmod +x "$CG_HOME/context_guard.py" "$CG_HOME/schedulers/context-guard-weekly.sh"
ln -sf "$CG_HOME/context_guard.py" "$HOME/.local/bin/context-guard"
# User budgets: created once, never overwritten (only changed keys are needed).
[ -f "$HOME/.config/context-guard/budgets.toml" ] || \
  printf '[companion]\nvault = "%s"\n' "$VAULT_DIR" > "$HOME/.config/context-guard/budgets.toml"
# Skill for agents
mkdir -p "$HOME/.claude/skills" && cp -R "$KIT_DIR/skills/context-budget" "$HOME/.claude/skills/"
# Optional weekly timer (Linux, systemd user)
if command -v systemctl >/dev/null 2>&1; then
  mkdir -p "$HOME/.config/systemd/user"
  cp "$CG_HOME/schedulers/context-guard.service" "$CG_HOME/schedulers/context-guard.timer" "$HOME/.config/systemd/user/"
  systemctl --user daemon-reload && systemctl --user enable --now context-guard.timer || true
fi
"$HOME/.local/bin/context-guard" check || true   # report only; 1/2 are not install errors
# ---------------------------------------------------------------------------
```

`$KIT_DIR` = repo checkout, `$VAULT_DIR` = the user's notes folder. Python 3.10+ is the only requirement
(3.10 uses the bundled TOML reader; 3.11+ uses `tomllib`).

## 2. Claude Code hooks (`~/.claude/settings.json`)

Merge into the existing `hooks` object; do not replace other hooks.

```json
{
  "hooks": {
    "SessionStart": [
      { "hooks": [ { "type": "command", "command": "$HOME/.local/bin/context-guard hook --event SessionStart", "timeout": 5 } ] }
    ],
    "Stop": [
      { "hooks": [ { "type": "command", "command": "$HOME/.local/bin/context-guard hook --event Stop", "timeout": 5 } ] }
    ]
  }
}
```

- **SessionStart** prints one line, e.g. `context: 7.2k/8k ok` or
  `context: 11.2k/8k over (Core 130%, Threads 150%); opening clips Core, Threads; run context-guard fix`
  (`(estimated)` is added when the vault has no beyin doctor data).
  Claude Code adds SessionStart stdout to the context. `--format json` prints
  `{"hookSpecificOutput":{"hookEventName":"SessionStart","additionalContext":"..."}}` instead.
- **Stop** reads the hook JSON on stdin. When the budget is **over** (exit level 2) it prints
  `{"decision":"block","reason":"context-guard: ... run context-guard fix ..."}` once per `session_id`;
  the agent gets the reason and continues. Every other case prints `{}`. It never blocks twice in one
  session (state: `~/.local/state/context-guard/hook-state.json`, entries kept 14 days) and never when
  `stop_hook_active` is true.
- Errors never break a session: the hook prints `{}` (Stop) or nothing (SessionStart), exit 0, and writes
  the reason to stderr.

## 3. Codex hooks (`~/.codex/hooks.json`)

Codex uses the same file shape and the same Stop contract (`{"decision":"block","reason":...}` continues
the turn with the reason, `{}` is a no-op), so the same commands work:

```json
{
  "hooks": {
    "SessionStart": [
      { "hooks": [ { "type": "command", "command": "/home/YOU/.local/bin/context-guard hook --event SessionStart", "timeout": 5 } ] }
    ],
    "Stop": [
      { "hooks": [ { "type": "command", "command": "/home/YOU/.local/bin/context-guard hook --event Stop", "timeout": 5 } ] }
    ]
  }
}
```

Use absolute paths (no `$HOME` expansion guaranteed). Codex asks the user to trust new hooks once on the
next interactive start. The Stop hook also accepts Codex-style `conversationId` / `continuationActive`
fields in place of `session_id` / `stop_hook_active`.

## 4. Vault discovery

`--vault`, else `$CONTEXT_GUARD_VAULT`, else `[companion] vault`. Inside the vault the companion folder is
`[companion] dir` if set, else the vault itself (if it holds Core.md + Last-Session.md), else the single
`*Companion*` folder, else the single folder one or two levels down that holds Core.md + Last-Session.md.
Several matches stop with a message: set `[companion] dir` (`beyin.py doctor` names it for avenoxbeyin vaults).

## 5. README snippet

> **context-guard** keeps the notes your AI client loads at session start inside a budget.
> `context-guard check` measures them (exit 0 ok / 1 warn / 2 over); `context-guard fix` moves old
> Last-Session cards and Threads history into the archive folder without deleting a line (backup first,
> automatic rollback). Details: [docs/context-budget.md](docs/context-budget.md).

## 6. Exit codes

| command | 0 | 1 | 2 | 3 |
|---|---|---|---|---|
| `check` | ok | warn (>85% of a budget) | over | – |
| `fix` | ok after fix | warn after fix | still over (manual edit needed) | rolled back, nothing changed |
| `fix --dry-run` | always 0 | | | |
| `hook` | always 0 | | | |
