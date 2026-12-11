---
name: brain-sync
description: Checks that the brain vault (and the shared Claude Code memory) is in sync with its git remote across devices, and sets it up on a new device. Use when `check.py --short` at session start says "problem" or "no check system", or when the user asks "is sync broken", "my notes are missing on the other computer", "set up the brain on a new device".
---

# brain-sync

Chain: device vault <-> one git remote (for example a **private** GitHub/GitLab repo, or a bare repo on a disk you own). Every device pulls and pushes the same branch. No server software is needed.

Claude Code memory (optional): the shared copy lives in the vault at `.agents/claude-memory/` and git carries it. On each device `~/.claude/projects/<workspace-slug>/memory` is a link to it, so a memory written on one device reaches the others with the next sync.

## Commands (`scripts/`)
- `check.py --short|--json`: remote access, age of the last good sync (over 20 min is a problem), unpushed or unpulled commits, unfinished merge/rebase, memory link, dead timers (active but no next run). Exit 0 ok, 1 problem, 2 no check system. State: `~/.local/state/brain-sync/state.json` (Windows: `%LOCALAPPDATA%\brain-sync\state.json`).
- `check.py --notify`: the mode the timer uses. If a problem lasts 20 minutes it shows a desktop notice (the same problem again only every 6 hours). Test flags: `--after-min 0 --fake-age 60`.
- `install-timer.sh <vault> [--with-sync]`: systemd user timers `brain-sync-check` (15 min; `MemoryMax=64M`, `Nice=19`, idle IO) and, with `--with-sync`, `brain-sync` (2 min). Both follow the clock (`OnCalendar`) and run once right after login (`OnStartupSec`), so a late login cannot leave them without a next run. Running it again restarts the timers with the current units. On macOS it prints crontab lines instead.
- `setup-device.sh <remote-url> [vault] [workspace]`, `setup-windows.ps1 -RemoteUrl <url>`: clone + memory link + timers on a new device. Run only when the user asks and agrees; an agent does not run them on its own.
- `sync.py`: commit, `pull --rebase`, push. Never force-pushes; on conflict it aborts the rebase and exits 1.
- Remote and branch: `origin` and the current branch by default; override with `BRAIN_SYNC_REMOTE` and `BRAIN_SYNC_BRANCH`.

## When something is wrong
- `remote: not reachable`: check the network and the credentials (`git -C <vault> fetch`). SSH keys with a passphrase need an agent; the timer runs with `BatchMode=yes` and cannot ask.
- `operation: unfinished: rebase-merge` or a conflicted file: fix the conflict by hand (`git status`), then `git rebase --continue` or `--abort`.
- `memory: real folder`: merge its content into `.agents/claude-memory/` with `merge_memory.py`, move the folder aside, create the link (`setup-device.sh` does all three).
- `no check system`: tell the user and suggest `install-timer.sh`.
- `timers: dead (no next run)`: the timer is on but will never fire (`systemctl --user list-timers` shows `-` under NEXT). Older installs used `OnBootSec` + `OnUnitActiveSec`, which dies when the login comes late. Run `install-timer.sh` again.

## Privacy
The vault holds personal notes. Use a **private** remote. Never push the vault to a public repo.
