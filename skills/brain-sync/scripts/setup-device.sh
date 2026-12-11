#!/usr/bin/env bash
# Set up brain sync on a new Linux or macOS device.
#
# Usage: setup-device.sh <git-remote-url> [vault-path] [workspace-path]
#   git-remote-url   where the vault is pushed, e.g. git@github.com:<you>/<private-brain>.git
#   vault-path       default ~/ai-workspace/brain
#   workspace-path   folder where you start Claude Code; default: the vault's parent folder
#
# Steps: clone the vault (if missing), link the Claude Code memory folder of the workspace into
# the vault (old notes are merged first, nothing is deleted), install the timers, run one check.
# The user runs this; an agent does not run it on its own.
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "usage: setup-device.sh <git-remote-url> [vault-path] [workspace-path]" >&2
  exit 2
fi

remote_url=$1
vault=${2:-$HOME/ai-workspace/brain}
for tool in git python3; do
  if ! command -v "$tool" >/dev/null 2>&1; then
    echo "$tool is not installed" >&2
    exit 1
  fi
done

if [ ! -d "$vault/.git" ]; then
  mkdir -p "$(dirname "$vault")"
  git clone "$remote_url" "$vault"
fi
if ! git -C "$vault" remote get-url origin >/dev/null 2>&1; then
  git -C "$vault" remote add origin "$remote_url"
fi

vault=$(cd "$vault" && pwd -P)
workspace=${3:-$(dirname "$vault")}
scripts="$vault/.agents/skills/brain-sync/scripts"
shared_memory="$vault/.agents/claude-memory"
mkdir -p "$shared_memory"

# Claude Code names the project folder after the path, with every non letter/digit as '-'.
slug=$(printf '%s' "$workspace" | sed 's/[^A-Za-z0-9]/-/g')
memory="$HOME/.claude/projects/$slug/memory"
mkdir -p "$(dirname "$memory")"
if [ -d "$memory" ] && [ ! -L "$memory" ]; then
  python3 "$scripts/merge_memory.py" "$memory" "$shared_memory"
  mv "$memory" "$memory.old-$(date +%Y%m%d-%H%M%S)"
fi
if [ ! -L "$memory" ]; then
  ln -s "$shared_memory" "$memory"
fi

bash "$scripts/install-timer.sh" "$vault" --with-sync
AI_KIT_VAULT="$vault" python3 "$scripts/check.py" --short --no-timer-ok || true
