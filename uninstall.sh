#!/usr/bin/env bash
# ai-workspace-kit uninstaller.
#
# Usage: ./uninstall.sh [--dry-run]
#
# Takes back what install.sh changed outside the vault:
#   - command links in ~/.local/bin (an original file that install.sh replaced comes back from backup)
#   - the kit's hook entries in ~/.claude/settings.json and ~/.codex/hooks.json, including the
#     hafiza hooks (other hooks stay)
#   - layered-agent-memory (hafiza): its own `install.sh --uninstall` removes the program and the
#     ~/.local/bin/hafiza command; ~/.config/hafiza/env and ~/.local/state/hafiza stay
#   - the pointer blocks in ~/.claude/CLAUDE.md, ~/.codex/AGENTS.md, ~/.gemini/GEMINI.md
#   - the MCP registrations install.sh added for Claude Code
#   - context-guard: ~/.local/share/context-guard, the ~/.local/bin/context-guard link, its weekly
#     timer, and ~/.config/context-guard/budgets.toml if it is still the file install.sh wrote
#   - settings.json / hooks.json / CLAUDE.md / AGENTS.md / GEMINI.md files that install.sh created,
#     once they are empty again (files you had before stay)
#   - ~/.config/ai-workspace-kit
# Every file is backed up before it is changed. Your vault, notes, skills and workspace files are
# NOT deleted; remove them by hand if you want.
set -euo pipefail

KIT=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
STATE_DIR="$HOME/.local/state/ai-workspace-kit"
BACKUP="$STATE_DIR/uninstall-backup-$(date +%Y%m%d-%H%M%S)"
BIN_DIR="$HOME/.local/bin"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
BIN_TOOLS="ai-limits brain-search skill-sync brain-maintenance"
CG_HOME="$HOME/.local/share/context-guard"
CG_CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}/context-guard/budgets.toml"
dry_run=0

case "${1:-}" in
  --dry-run) dry_run=1 ;;
  -h | --help) sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'; exit 0 ;;
  "") ;;
  *) echo "unknown option: $1" >&2; exit 2 ;;
esac

say() { printf '%s\n' "$*"; }

# "removed: X", or "would remove: X" in a dry run.
removed() {
  if [ "$dry_run" -eq 1 ]; then say "would remove: $*"; else say "removed: $*"; fi
}

restored() {
  if [ "$dry_run" -eq 1 ]; then say "would restore from backup: $*"; else say "restored from backup: $*"; fi
}

act() {
  if [ "$dry_run" -eq 1 ]; then
    printf '[dry-run] %s\n' "$*"
  else
    "$@"
  fi
}

backup() {
  local path=$1
  [ -e "$path" ] || return 0
  if [ "$dry_run" -eq 1 ]; then
    say "[dry-run] back up $path"
    return 0
  fi
  mkdir -p "$(dirname "$BACKUP/files$path")"
  cp -a "$path" "$BACKUP/files$path"
}

read_state() {
  local key=$1 file="$STATE_DIR/install.env"
  [ -f "$file" ] && sed -n "s/^$key=//p" "$file" | tail -n 1
}

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  else
    shasum -a 256 "$1" | awk '{print $1}'
  fi
}

vault=$(read_state VAULT || true)
vault=${vault:-${AI_KIT_VAULT:-}}

# The oldest install backup of a path holds the file that was there before the kit.
original_backup() {
  local path=$1 found
  for found in "$STATE_DIR"/backup-*/files"$path"; do
    if [ -e "$found" ] || [ -L "$found" ]; then
      printf '%s' "$found"
      return 0
    fi
  done
  return 1
}

remove_bin_links() {
  say "== commands"
  local tool link original
  for tool in $BIN_TOOLS; do
    link="$BIN_DIR/$tool"
    if [ -L "$link" ] && [ "$(readlink "$link")" = "$KIT/bin/$tool" ]; then
      act rm -f "$link"
      if original=$(original_backup "$link"); then
        act cp -a "$original" "$link"
        restored "$link"
      else
        removed "$link"
      fi
    fi
  done
}

remove_hooks() {
  say "== hooks"
  if [ -z "$vault" ]; then
    say "vault unknown (no install record): hooks not changed"
    return 0
  fi
  local example target args
  for target in "$CLAUDE_DIR/settings.json" "$HOME/.codex/hooks.json"; do
    [ -f "$target" ] || continue
    while IFS= read -r example; do
      args=(--example "$example" --target "$target" --vault "$vault" --backup-dir "$BACKUP/settings" --remove)
      [ "$dry_run" -eq 1 ] && args+=(--dry-run)
      python3 "$KIT/scripts/merge_hooks.py" "${args[@]}"
    done < <(hook_examples_for "$target")
  done
}

# layered-agent-memory has its own uninstaller; the kit keeps a copy of the source it installed from.
remove_hafiza() {
  say "== hafiza (layered-agent-memory)"
  local copy="$STATE_DIR/layered-agent-memory"
  if [ ! -f "$copy/install.sh" ]; then
    say "not installed by the kit"
    return 0
  fi
  if [ "$dry_run" -eq 1 ]; then
    say "[dry-run] sh $copy/install.sh --uninstall"
    return 0
  fi
  sh "$copy/install.sh" --uninstall || say "hafiza uninstall reported a problem; see above"
  rm -rf "$copy"
  removed "$copy"
}

strip_pointer_block() {
  python3 - "$1" <<'PY'
import re
import sys

path = sys.argv[1]
text = open(path, encoding="utf-8").read()
text = re.sub(r"\n?<!-- ai-workspace-kit:start -->.*?<!-- ai-workspace-kit:end -->\n?", "\n", text, flags=re.S)
text = re.sub(r"\n?# ai-workspace-kit:start.*?# ai-workspace-kit:end\n?", "\n", text, flags=re.S)  # vault .gitignore
open(path, "w", encoding="utf-8").write(text.strip("\n") + ("\n" if text.strip() else ""))
PY
}

# The kit's hook examples for a settings file (one per line), if it is one the kit merges hooks into.
hook_examples_for() {
  case "$1" in
    "$CLAUDE_DIR/settings.json")
      printf '%s\n' "$KIT/settings/claude-settings.example.json" "$KIT/settings/hafiza-claude-hooks.example.json" ;;
    "$HOME/.codex/hooks.json") printf '%s\n' "$KIT/settings/codex-hooks.example.json" ;;
    *) return 1 ;;
  esac
}

remove_pointer_blocks() {
  say "== pointer blocks"
  local file
  for file in "$CLAUDE_DIR/CLAUDE.md" "$HOME/.codex/AGENTS.md" "$HOME/.gemini/GEMINI.md" ${vault:+"$vault/.gitignore"}; do
    if [ ! -f "$file" ] || ! grep -qF "ai-workspace-kit:start" "$file"; then
      continue
    fi
    backup "$file"
    if [ "$dry_run" -eq 1 ]; then
      say "[dry-run] remove pointer block from $file"
      continue
    fi
    strip_pointer_block "$file"
    say "removed pointer block: $file"
  done
}

remove_mcp() {
  say "== MCP"
  local added name
  added=$(read_state MCP_ADDED || true)
  if [ -z "$added" ] || ! command -v claude >/dev/null 2>&1; then
    say "nothing registered by the kit"
    return 0
  fi
  backup "${CLAUDE_CONFIG_DIR:-$HOME}/.claude.json"
  for name in $added; do
    act claude mcp remove --scope user "$name" || say "could not remove $name (maybe already gone)"
  done
}

remove_context_guard() {
  say "== context-guard"
  local link="$BIN_DIR/context-guard" original timer units sha
  timer=$(read_state CG_TIMER || true)
  if [ "$timer" = "systemd" ] && command -v systemctl >/dev/null 2>&1; then
    units="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
    act systemctl --user disable --now context-guard.timer || say "could not disable context-guard.timer"
    act rm -f "$units/context-guard.service" "$units/context-guard.timer"
    act systemctl --user daemon-reload || true
  elif [ "$timer" = "launchd" ]; then
    local plist="$HOME/Library/LaunchAgents/io.github.ai-workspace-kit.context-guard.plist"
    act launchctl unload "$plist" || true
    act rm -f "$plist"
  fi
  if [ -L "$link" ] && [ "$(readlink "$link")" = "$CG_HOME/context_guard.py" ]; then
    act rm -f "$link"
    if original=$(original_backup "$link"); then
      act cp -a "$original" "$link"
      restored "$link"
    else
      removed "$link"
    fi
  fi
  if [ -d "$CG_HOME" ]; then
    act rm -rf "$CG_HOME"
    removed "$CG_HOME"
  fi
  sha=$(read_state CG_CONFIG_SHA || true)
  if [ -f "$CG_CONFIG" ]; then
    if [ -n "$sha" ] && [ "$(sha256 "$CG_CONFIG")" = "$sha" ]; then
      act rm -f "$CG_CONFIG"
      act rmdir "$(dirname "$CG_CONFIG")" 2>/dev/null || true
      removed "$CG_CONFIG"
    else
      say "kept: $CG_CONFIG (yours or changed since install)"
    fi
  fi
  say "kept: ~/.local/state/context-guard (backups made by context-guard fix)"
}

# Files install.sh created that are empty again now ("{}" JSON or blank text) are deleted.
remove_created_files() {
  say "== files the installer created"
  local file="$STATE_DIR/install.env" path probe example scratch=""
  [ -f "$file" ] || return 0
  while IFS= read -r path; do
    if [ -z "$path" ] || [ ! -f "$path" ]; then continue; fi
    probe=$path
    if [ "$dry_run" -eq 1 ]; then
      # Nothing was taken out yet: judge a copy with the kit's block and hooks taken out.
      [ -n "$scratch" ] || scratch=$(mktemp -d)
      probe="$scratch/$(basename "$path")"
      cp "$path" "$probe"
      if grep -qF "ai-workspace-kit:start" "$probe"; then
        strip_pointer_block "$probe"
      fi
      if [ -n "$vault" ]; then
        while IFS= read -r example; do
          python3 "$KIT/scripts/merge_hooks.py" --example "$example" --target "$probe" --vault "$vault" \
            --remove >/dev/null || true
        done < <(hook_examples_for "$path" || true)
      fi
    fi
    if python3 - "$probe" <<'PY'
import json
import sys

text = open(sys.argv[1], encoding="utf-8").read()
if sys.argv[1].endswith(".json"):
    try:
        sys.exit(0 if not text.strip() or json.loads(text) == {} else 1)
    except ValueError:
        sys.exit(1)
sys.exit(0 if not text.strip() else 1)
PY
    then
      backup "$path"
      act rm -f "$path"
      removed "$path (created by install.sh, empty without the kit's part)"
    else
      say "kept (has your content beyond the kit's part): $path"
    fi
  done < <(sed -n 's/^CREATED=//p' "$file")
  if [ -n "$scratch" ]; then rm -rf "$scratch"; fi
}

remove_config() {
  say "== config"
  if [ -d "$HOME/.config/ai-workspace-kit" ]; then
    backup "$HOME/.config/ai-workspace-kit"
    act rm -rf "$HOME/.config/ai-workspace-kit"
  fi
  if [ -f "$STATE_DIR/install.env" ]; then
    act mv "$STATE_DIR/install.env" "$STATE_DIR/install.env.removed-$(date +%Y%m%d-%H%M%S)"
  fi
}

remove_bin_links
remove_hooks
remove_hafiza
remove_pointer_blocks
remove_mcp
remove_context_guard
remove_created_files
remove_config

say "== done"
if [ "$dry_run" -eq 1 ]; then
  say "dry run: nothing was changed"
elif [ -d "$BACKUP" ]; then
  say "backups: $BACKUP"
fi
if [ -n "$vault" ]; then
  say "kept: vault $vault (memory/, knowledge/, reports/, skills). Skill links in agent folders point into it; remove them with:"
  say "  find '$CLAUDE_DIR/skills' ~/.codex/skills ~/.gemini/config/skills -maxdepth 1 -lname '$vault/*' -delete"
fi
