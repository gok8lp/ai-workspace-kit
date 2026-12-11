# FAQ and troubleshooting

## General

**Do I need a server?**
No. Everything runs on your computer. The only network use: downloading the brain release and third-party skills from GitHub, the context7 MCP, and your AI clients themselves. Syncing between devices is optional and uses any git remote you choose.

**Do I need all three clients (Claude Code, Codex, Gemini)?**
No. Each step checks what is installed and skips the rest. One client is enough.

**Windows?**
Use WSL and run `install.sh` inside it. `skills/brain-sync/scripts/setup-windows.ps1` exists for syncing a vault on native Windows, but the installer itself is for Linux and macOS.

**Where are my files changed?**
Only these, and each one is backed up first: `~/.local/bin/{ai-limits,brain-search,skill-sync,brain-maintenance}` (links), `~/.config/ai-workspace-kit/config.env`, the `hooks` part of `~/.claude/settings.json` and `~/.codex/hooks.json`, a marked block in `~/.claude/CLAUDE.md`, `~/.codex/AGENTS.md`, `~/.gemini/GEMINI.md`, skill links in the agents' skill folders, the MCP list of Claude Code. Plus your workspace and vault folders.

**Can I move the kit folder after installing?**
The command links point into the kit folder. After moving it, run `./install.sh` again from the new place.

## Troubleshooting

**`ai-limits` says "codexbar CLI not found"**
Install the CodexBar CLI (https://github.com/steipete/CodexBar), or check the usage pages it prints by hand. `--pick` still gives a careful answer.

**`brain-search` always says "fallback search"**
Normal for a new vault: the brain's search index fills up as sessions run. It also happens in read-only sandboxes.

**Hooks do not run in Codex**
Open `codex` in a terminal once and approve the new hooks. Check `~/.codex/hooks.json` has the entries: `python3 scripts/merge_hooks.py --example settings/codex-hooks.example.json --target ~/.codex/hooks.json --vault <vault> --check`.

**Leader mode blocks an edit I want to make**
Say "leader mode off" in the chat. Or edit inside an allowed folder (vault reports, knowledge, tasks, receipts, companion, plans, temp).

**`claude mcp list` shows team-board as "Not checked (folder not trusted)"**
Claude Code checks servers only in trusted folders. Start `claude` once in the vault folder (`cd ~/ai-workspace/brain && claude`) and accept the trust question, then run `claude mcp list` again.

**team-board fails to start**
Run it by hand to see the error: `uv run --directory <kit>/mcp/team-board python -m team_board.server --who test`. It must wait silently for input (stop with Ctrl+C). `uv` must be on the `PATH` that your client uses.

**`install.sh` wrote `AGENTS.md.kit-new`**
Your workspace already had an `AGENTS.md` that is not managed by the kit. Your file stays. Compare the two and merge by hand, or delete yours and run `install.sh` again.

**brain-sync check says "no check system"**
The timer is not installed on this device: `bash <vault>/.agents/skills/brain-sync/scripts/install-timer.sh <vault>`.

**brain-sync says a timer is dead (no next run)**
The timer is on but will never fire again. Installs from before the clock-based units used `OnBootSec` + `OnUnitActiveSec`, which never start when you log in late. Run `install-timer.sh <vault>` (add `--with-sync` if you use it) again: it writes the new units and restarts the timers.

**brain-sync says "remote not reachable"**
`git -C <vault> fetch` shows the real error. Timers run without a terminal, so SSH keys with a passphrase need an agent, or use an HTTPS token stored by a git credential helper.

**I want to undo everything**
`./uninstall.sh` (try `--dry-run` first). Your vault and notes stay.
