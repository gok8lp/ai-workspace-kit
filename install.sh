#!/usr/bin/env bash
# ai-workspace-kit installer (Linux, macOS; Windows through WSL).
#
# Usage: ./install.sh [options]
#   --workspace DIR   workspace folder for AGENTS.md / ONBOARDING.md (default: ~/ai-workspace)
#   --vault DIR       brain vault (default: <workspace>/brain)
#   --lang en|tr      language of the AGENTS.md / ONBOARDING.md templates (default: en)
#   --dry-run         show every step, write nothing
#   --no-brain        do not install the memory engine (layered-agent-memory, hafiza)
#   --no-skills       do not download third-party skills
#   --no-hooks        do not touch Claude Code / Codex hook settings
#   --no-mcp          do not register MCP servers
#   --with-timer      also run context-guard weekly (systemd user timer on Linux, launchd on macOS)
#                     and, on Linux, hafiza's 30-minute memory drain (hafiza-ram.timer)
#   -h, --help        this help
#
# Safe to run again: unchanged files are skipped. Every file it changes is first copied to
# ~/.local/state/ai-workspace-kit/backup-<date>/. uninstall.sh takes the changes back.
set -euo pipefail

KIT=$(cd "$(dirname "$(readlink -f "$0")")" && pwd)
STATE_DIR="$HOME/.local/state/ai-workspace-kit"
BACKUP="$STATE_DIR/backup-$(date +%Y%m%d-%H%M%S)"
CONFIG_DIR="$HOME/.config/ai-workspace-kit"
BIN_DIR="$HOME/.local/bin"
CLAUDE_DIR="${CLAUDE_CONFIG_DIR:-$HOME/.claude}"
# layered-agent-memory, the memory engine (`hafiza`). Bump HAFIZA_REF to update it.
HAFIZA_REPO="${AI_KIT_HAFIZA_REPO:-https://github.com/gok8lp/layered-agent-memory.git}"
HAFIZA_REF="3f2b9515485653a1e2b43e93491112aa1d20979f"
HAFIZA_HOME="$HOME/.local/share/layered-agent-memory"
HAFIZA_CONF="$HOME/.config/hafiza/env"
OWN_SKILLS="skill-manager ai-team agent-orchestration original-work brain-maintenance brain-audit brain-doctor brain-sync team-board context-budget"
BIN_TOOLS="ai-limits brain-search skill-sync brain-maintenance"
CG_HOME="$HOME/.local/share/context-guard"
CG_CONFIG="${XDG_CONFIG_HOME:-$HOME/.config}/context-guard/budgets.toml"

workspace="$HOME/ai-workspace"
vault=""
lang="en"
dry_run=0
with_brain=1
with_skills=1
with_hooks=1
with_mcp=1
with_timer=0
warnings=()
mcp_added=()
new_files=()  # files this run may create; record_install keeps the ones that exist afterwards
cg_config_sha=""
cg_timer=""
warned_clients=""  # clients already reported as "installed but no config folder"

# ---------- small helpers ----------

say() { printf '%s\n' "$*"; }
step() { printf '\n== %s\n' "$*"; }
warn() {
  printf 'warning: %s\n' "$*" >&2
  warnings+=("$*")
}
die() {
  printf 'error: %s\n' "$*" >&2
  exit 1
}

# Run a command, or only print it in dry-run mode.
act() {
  if [ "$dry_run" -eq 1 ]; then
    printf '[dry-run] %s\n' "$*"
  else
    "$@"
  fi
}

# Copy a file or folder into the backup folder, keeping its full path.
backup() {
  local path=$1
  [ -e "$path" ] || [ -L "$path" ] || return 0
  local copy="$BACKUP/files$path"
  if [ "$dry_run" -eq 1 ]; then
    say "[dry-run] back up $path"
    return 0
  fi
  mkdir -p "$(dirname "$copy")"
  cp -a "$path" "$copy"
}

sha256() {
  if command -v sha256sum >/dev/null 2>&1; then
    sha256sum "$1" | awk '{print $1}'
  else
    shasum -a 256 "$1" | awk '{print $1}'
  fi
}

# Remember a file that does not exist yet, so uninstall.sh can remove it again once it is empty.
track_new() {
  [ -e "$1" ] || [ -L "$1" ] || new_files+=("$1")
}

# Write rendered text to a file only when it changed; back up the old file first.
write_if_changed() {
  local target=$1 content=$2
  if [ -f "$target" ] && [ "$(cat "$target")" = "$content" ]; then
    say "unchanged: $target"
    return 0
  fi
  backup "$target"
  if [ "$dry_run" -eq 1 ]; then
    say "[dry-run] write $target"
    return 0
  fi
  mkdir -p "$(dirname "$target")"
  printf '%s\n' "$content" >"$target"
  say "wrote: $target"
}

# How far an AI client is set up: "config" (its config folder exists), "binary-only" (one of the
# commands is in PATH but the folder is not there yet) or "absent".
client_state() {
  local dir=$1 cmd
  shift
  if [ -d "$dir" ]; then
    echo config
    return 0
  fi
  for cmd in "$@"; do
    if command -v "$cmd" >/dev/null 2>&1; then
      echo binary-only
      return 0
    fi
  done
  echo absent
}

# Say what was skipped for a client without a config folder, and why. The kit never creates
# another client's config folder: the client makes it on its first start.
client_skipped() {
  local name=$1 dir=$2 state=$3 what=$4
  if [ "$state" = binary-only ]; then
    case " $warned_clients " in
      *" $name "*) say "$name: $what skipped too (no $dir yet)" ;;
      *)
        warned_clients="$warned_clients $name"
        warn "$name is installed but $dir does not exist yet: $what skipped, nothing created (start $name once, then run install.sh again)"
        ;;
    esac
  else
    say "$name not installed (no command in PATH, no $dir): $what skipped"
  fi
}

render_template() {
  sed -e "s|__WORKSPACE__|$workspace|g" -e "s|__VAULT__|$vault|g" "$1"
}

usage() {
  sed -n '2,20p' "$0" | sed 's/^# \{0,1\}//'
}

# ---------- arguments and checks ----------

parse_args() {
  while [ $# -gt 0 ]; do
    case "$1" in
      --workspace) workspace=$2; shift 2 ;;
      --vault) vault=$2; shift 2 ;;
      --lang) lang=$2; shift 2 ;;
      --dry-run) dry_run=1; shift ;;
      --no-brain) with_brain=0; shift ;;
      --no-skills) with_skills=0; shift ;;
      --no-hooks) with_hooks=0; shift ;;
      --no-mcp) with_mcp=0; shift ;;
      --with-timer) with_timer=1; shift ;;
      -h | --help) usage; exit 0 ;;
      *) die "unknown option: $1 (see --help)" ;;
    esac
  done
  case "$lang" in en | tr) ;; *) die "--lang must be en or tr" ;; esac
  workspace=$(absolute "$workspace")
  vault=$(absolute "${vault:-$workspace/brain}")
}

absolute() {
  case "$1" in
    /*) printf '%s' "${1%/}" ;;
    "~"*) printf '%s' "$HOME${1#\~}" ;;
    *) printf '%s/%s' "$PWD" "${1%/}" ;;
  esac
}

check_requirements() {
  step "checking requirements"
  for tool in python3 git; do
    command -v "$tool" >/dev/null 2>&1 || die "$tool is required"
  done
  python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || die "Python 3.10 or newer is required"
  for tool in claude codex agy gemini uv codexbar; do
    if command -v "$tool" >/dev/null 2>&1; then
      say "found: $tool"
    else
      say "not found (optional): $tool"
    fi
  done
  say "workspace: $workspace"
  say "vault:     $vault"
}

# ---------- steps ----------

# layered-agent-memory (the `hafiza` command): fetched at the pinned commit HAFIZA_REF and installed
# with its own install.sh. AI_KIT_HAFIZA_SRC=<local folder> installs from a local copy instead.
install_hafiza() {
  step "memory engine (layered-agent-memory, hafiza)"
  if [ "$with_brain" -eq 0 ]; then
    say "skipped (--no-brain)"
    return 0
  fi
  local src="${AI_KIT_HAFIZA_SRC:-}" ref="$HAFIZA_REF" copy="$STATE_DIR/layered-agent-memory"
  if [ -n "$src" ]; then
    src=$(absolute "$src")
    [ -f "$src/install.sh" ] || { warn "AI_KIT_HAFIZA_SRC=$src has no install.sh; hafiza not installed"; return 0; }
    ref="local:$src"
  fi
  if [ "$dry_run" -eq 1 ]; then
    if [ -n "$src" ]; then
      say "[dry-run] copy $src -> $copy, run its install.sh --vault $vault"
    else
      say "[dry-run] fetch $HAFIZA_REPO at $HAFIZA_REF -> $copy, run its install.sh --vault $vault"
    fi
    say "[dry-run] set HAFIZA_MEMORY_DIR=memory in $HAFIZA_CONF"
    return 0
  fi
  if [ -z "$src" ] && [ -f "$HAFIZA_HOME/hafiza/hafiza.py" ] && [ -f "$copy/.kit-ref" ] &&
    [ "$(cat "$copy/.kit-ref")" = "$ref" ]; then
    say "unchanged: hafiza at $ref"
  else
    fetch_hafiza "$src" "$copy" || return 0
    printf '%s\n' "$ref" >"$copy/.kit-ref"
    backup "$HAFIZA_CONF"
    if ! sh "$copy/install.sh" --vault "$vault"; then
      warn "layered-agent-memory install.sh failed; see its output above"
      return 0
    fi
  fi
  set_hafiza_layout
  if "$BIN_DIR/hafiza" ram >/dev/null 2>&1; then
    say "hafiza ram: ok"
  else
    warn "hafiza ram reported a problem: run $BIN_DIR/hafiza ram"
  fi
}

# Put a fresh copy of layered-agent-memory in $2: from the local folder $1, or from git at HAFIZA_REF.
fetch_hafiza() {
  local src=$1 copy=$2 work
  work=$(mktemp -d)
  if [ -n "$src" ]; then
    cp -R "$src" "$work/lam"
  elif ! git clone --quiet --no-checkout "$HAFIZA_REPO" "$work/lam" ||
    ! git -C "$work/lam" -c advice.detachedHead=false checkout --quiet "$HAFIZA_REF"; then
    warn "could not fetch $HAFIZA_REPO at $HAFIZA_REF; hafiza not installed (run again later or use --no-brain)"
    rm -rf "$work"
    return 1
  elif [ "$(git -C "$work/lam" rev-parse HEAD)" != "$HAFIZA_REF" ]; then
    warn "layered-agent-memory checkout is not at $HAFIZA_REF; not installed"
    rm -rf "$work"
    return 1
  fi
  rm -rf "$work/lam/.git"
  mkdir -p "$STATE_DIR"
  rm -rf "$copy"
  mv "$work/lam" "$copy"
  rm -rf "$work"
  say "layered-agent-memory source: $copy"
}

# hafiza reads Topics.md / Sessions.md from <vault>/memory.
# hafiza settings the kit owns: the memory/ layout and the same opening budget as context-guard
# (opening_total in budgets.toml), so the two never pull the notes toward different sizes.
# HAFIZA_KONU_HEDEF=1400: hafiza drains Topics.md when it reaches 1400 + 600 = 2000 chars (context-guard's
# Topics budget) and stops at 1400, under context-guard's 85% warning line (1700).
HAFIZA_KIT_SETTINGS="HAFIZA_MEMORY_DIR=memory HAFIZA_ACILIS_BUTCE=8000 HAFIZA_KONU_HEDEF=1400"

set_hafiza_layout() {
  [ -f "$HAFIZA_CONF" ] || return 0
  local -a missing=()
  local kv
  for kv in $HAFIZA_KIT_SETTINGS; do
    grep -qx "$kv" "$HAFIZA_CONF" || missing+=("$kv")
  done
  if [ "${#missing[@]}" -eq 0 ]; then
    say "unchanged: $HAFIZA_CONF"
    return 0
  fi
  backup "$HAFIZA_CONF"
  python3 - "$HAFIZA_CONF" "${missing[@]}" <<'PY'
import sys
from pathlib import Path

path, pairs = Path(sys.argv[1]), sys.argv[2:]
todo = {p.split("=", 1)[0]: p for p in pairs}
lines = []
for line in path.read_text(encoding="utf-8").splitlines():
    key = line.split("=", 1)[0]
    if key in todo:
        line = todo.pop(key)  # replace in place, next to its comment
    lines.append(line)
path.write_text("\n".join(lines + list(todo.values())) + "\n", encoding="utf-8")
PY
  say "wrote: $HAFIZA_CONF (${missing[*]})"
}

# hafiza-ram.timer: every 30 minutes, pages old topic cards out of memory/Topics.md to the archive when
# the start-of-session notes pass the opening budget (no model call). Linux + --with-timer only.
install_hafiza_timer() {
  [ "$with_timer" -eq 1 ] && [ "$with_brain" -eq 1 ] || return 0
  [ "$(uname -s)" = "Linux" ] && command -v systemctl >/dev/null 2>&1 || return 0
  local src="$STATE_DIR/layered-agent-memory/systemd" units="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
  if [ "$dry_run" -eq 1 ]; then
    say "[dry-run] copy hafiza-ram.service/.timer to $units and enable the timer"
    return 0
  fi
  [ -f "$src/hafiza-ram.timer" ] || { warn "hafiza-ram.timer not found in $src; memory drain timer not installed"; return 0; }
  mkdir -p "$units"
  cp "$src/hafiza-ram.service" "$src/hafiza-ram.timer" "$units/"
  if systemctl --user daemon-reload && systemctl --user enable --now hafiza-ram.timer; then
    say "memory drain timer: systemd user timer hafiza-ram.timer (every 30 min)"
  else
    warn "could not enable hafiza-ram.timer (no systemd user session?); units are in $units"
  fi
}

install_vault_skeleton() {
  step "vault skeleton (memory/, knowledge/, reports/)"
  local source_dir="$KIT/templates/vault" dir file target
  [ "$lang" = "tr" ] && source_dir="$KIT/templates/tr/vault"
  for dir in "$vault/memory" "$vault/knowledge" "$vault/reports" "$vault/.agents/skills"; do
    if [ -d "$dir" ]; then
      continue
    elif [ "$dry_run" -eq 1 ]; then
      say "[dry-run] would create: $dir/"
    else
      mkdir -p "$dir"
      say "created: $dir/"
    fi
  done
  # Your notes are never overwritten: an existing file is kept as it is.
  for file in "$source_dir"/memory/*.md "$source_dir"/knowledge/*.md; do
    target="$vault/$(basename "$(dirname "$file")")/$(basename "$file")"
    if [ -e "$target" ]; then
      say "kept: $target"
    elif [ "$dry_run" -eq 1 ]; then
      say "[dry-run] would create: $target"
    else
      cp "$file" "$target"
      say "created: $target"
    fi
  done
}

# Device files (client settings, caches) must not travel through git: a runtime file from
# another device points to that device's state folder. Adds the kit block once; untracks what it lists.
install_vault_gitignore() {
  step "vault .gitignore (device files stay on their device)"
  local file="$vault/.gitignore" start="# ai-workspace-kit:start"
  if [ -f "$file" ] && grep -qF "$start" "$file"; then
    say "unchanged: $file"
  elif [ "$dry_run" -eq 1 ]; then
    say "[dry-run] add device-file block to $file"
    return 0
  else
    backup "$file"
    track_new "$file"
    if [ -s "$file" ]; then printf '\n' >>"$file"; fi
    cat "$KIT/templates/vault-gitignore" >>"$file"
    say "added device-file block: $file"
  fi
  if [ "$dry_run" -eq 0 ] && git -C "$vault" rev-parse --git-dir >/dev/null 2>&1; then
    local tracked
    tracked=$(git -C "$vault" ls-files -ci --exclude-standard -z | tr '\0' '\n')
    if [ -n "$tracked" ]; then
      printf '%s\n' "$tracked" | git -C "$vault" rm -q --cached --pathspec-from-file=- 
      say "untracked $(printf '%s\n' "$tracked" | wc -l) device file(s); they stay on disk, the next sync commits the change"
    fi
  fi
}

install_workspace_templates() {
  step "workspace rules ($lang)"
  local source_dir="$KIT/templates"
  [ "$lang" = "tr" ] && source_dir="$KIT/templates/tr"
  act mkdir -p "$workspace/templates"
  local name rendered target
  for name in AGENTS.md ONBOARDING.md CLAUDE.md; do
    rendered=$(render_template "$source_dir/$name")
    target="$workspace/$name"
    if [ -f "$target" ] && [ "$(cat "$target")" != "$rendered" ] && ! grep -q "__kit_managed__" "$target" 2>/dev/null; then
      # The user's own file stays; the kit version goes next to it.
      if [ -f "$target.kit-new" ] && [ "$(cat "$target.kit-new")" = "$rendered" ]; then
        say "unchanged: $target.kit-new"
      else
        write_if_changed "$target.kit-new" "$rendered"
      fi
      warn "$target exists and differs; the kit version is in $target.kit-new"
    else
      write_if_changed "$target" "$rendered"
    fi
  done
  write_if_changed "$workspace/templates/report.md" "$(cat "$source_dir/report.md")"
}

install_own_skills() {
  step "kit skills -> $vault/.agents/skills"
  local name source target
  for name in $OWN_SKILLS; do
    source="$KIT/skills/$name"
    target="$vault/.agents/skills/$name"
    if [ -d "$target" ] && diff -rq -x __pycache__ -x .pytest_cache "$source" "$target" >/dev/null 2>&1; then
      say "unchanged: $name"
      continue
    fi
    if [ -d "$target" ]; then
      backup "$target"
      act rm -rf "$target"
    fi
    if [ "$dry_run" -eq 1 ]; then
      say "[dry-run] copy $source -> $target"
    else
      mkdir -p "$(dirname "$target")"
      cp -R "$source" "$target"
      find "$target" -name __pycache__ -type d -prune -exec rm -rf {} +
      say "installed: $name"
    fi
  done
}

install_third_party_skills() {
  step "third-party skills"
  if [ "$with_skills" -eq 0 ]; then
    say "skipped (--no-skills)"
    return 0
  fi
  local args=(--vault "$vault") log status=0 failed
  [ "$dry_run" -eq 1 ] && args+=(--dry-run)
  log=$(mktemp)
  AI_KIT_BACKUP_DIR="$BACKUP" bash "$KIT/scripts/third-party-skills.sh" "${args[@]}" | tee "$log" || status=$?
  # The script's last line: "third-party skills: installed N, skipped N, failed N".
  failed=$(sed -n 's/^third-party skills: .*, failed \([0-9][0-9]*\)$/\1/p' "$log" | tail -n 1)
  rm -f "$log"
  if [ -n "$failed" ] && [ "$failed" -gt 0 ]; then
    warn "$failed third-party skill(s) failed (see FAILED lines above); run scripts/third-party-skills.sh --vault $vault again later"
  elif [ "$status" -ne 0 ]; then
    warn "third-party skills step stopped early (exit $status); run scripts/third-party-skills.sh --vault $vault again later"
  fi
}

write_config() {
  step "config"
  write_if_changed "$CONFIG_DIR/config.env" "$(printf 'AI_KIT_DIR=%s\nAI_KIT_VAULT=%s\nAI_KIT_WORKSPACE=%s' "$KIT" "$vault" "$workspace")"
}

link_bin_tools() {
  step "commands -> $BIN_DIR"
  act mkdir -p "$BIN_DIR"
  local tool link
  for tool in $BIN_TOOLS; do
    link="$BIN_DIR/$tool"
    if [ -L "$link" ] && [ "$(readlink "$link")" = "$KIT/bin/$tool" ]; then
      say "unchanged: $link"
      continue
    fi
    if [ -e "$link" ] || [ -L "$link" ]; then
      backup "$link"
      act rm -f "$link"
    fi
    act ln -s "$KIT/bin/$tool" "$link"
    [ "$dry_run" -eq 1 ] || say "linked: $link"
  done
  case ":$PATH:" in
    *":$BIN_DIR:"*) ;;
    *) warn "$BIN_DIR is not in PATH; add it to your shell profile" ;;
  esac
}

toml_string() {
  python3 -c 'import json, sys; print(json.dumps(sys.argv[1], ensure_ascii=False))' "$1"
}

install_context_guard() {
  step "context-guard -> $CG_HOME"
  local source="$KIT/tools/context-guard" link="$BIN_DIR/context-guard"
  if [ -d "$CG_HOME" ] && diff -rq -x __pycache__ "$source" "$CG_HOME" >/dev/null 2>&1; then
    say "unchanged: $CG_HOME"
  else
    if [ -d "$CG_HOME" ]; then
      backup "$CG_HOME"
      act rm -rf "$CG_HOME"
    fi
    if [ "$dry_run" -eq 1 ]; then
      say "[dry-run] copy $source -> $CG_HOME"
    else
      mkdir -p "$(dirname "$CG_HOME")"
      cp -R "$source" "$CG_HOME"
      find "$CG_HOME" -name __pycache__ -type d -prune -exec rm -rf {} +
      chmod +x "$CG_HOME/context_guard.py" "$CG_HOME/schedulers/context-guard-weekly.sh"
      say "installed: $CG_HOME"
    fi
  fi
  if [ -L "$link" ] && [ "$(readlink "$link")" = "$CG_HOME/context_guard.py" ]; then
    say "unchanged: $link"
  else
    if [ -e "$link" ] || [ -L "$link" ]; then
      backup "$link"
      act rm -f "$link"
    fi
    act mkdir -p "$BIN_DIR"
    act ln -s "$CG_HOME/context_guard.py" "$link"
    [ "$dry_run" -eq 1 ] || say "linked: $link"
  fi
  # Your budgets: written once, never overwritten. Only the keys you change are needed.
  if [ -f "$CG_CONFIG" ]; then
    say "kept: $CG_CONFIG"
  elif [ "$dry_run" -eq 1 ]; then
    say "[dry-run] write $CG_CONFIG (vault = $vault)"
  else
    mkdir -p "$(dirname "$CG_CONFIG")"
    printf '# context-guard budgets. Defaults and all keys: %s/budgets.toml\n[notes]\nvault = %s\n' \
      "$CG_HOME" "$(toml_string "$vault")" >"$CG_CONFIG"
    cg_config_sha=$(sha256 "$CG_CONFIG")
    say "wrote: $CG_CONFIG"
  fi
  install_context_guard_timer
}

install_context_guard_timer() {
  if [ "$with_timer" -eq 0 ]; then
    say "weekly timer: not installed (add --with-timer)"
    return 0
  fi
  if [ "$(uname -s)" = "Darwin" ]; then
    local plist="$HOME/Library/LaunchAgents/io.github.ai-workspace-kit.context-guard.plist"
    if [ "$dry_run" -eq 1 ]; then
      say "[dry-run] write $plist and launchctl load it"
      return 0
    fi
    backup "$plist"
    mkdir -p "$(dirname "$plist")"
    sed -e "s|/Users/YOU|$HOME|g" -e "s|/path/to/your/vault|$vault|g" \
      "$CG_HOME/schedulers/io.github.ai-workspace-kit.context-guard.plist" >"$plist"
    launchctl unload "$plist" >/dev/null 2>&1 || true
    if launchctl load "$plist"; then
      cg_timer=launchd
      say "weekly timer: launchd ($plist)"
    else
      warn "launchctl load failed; the plist is at $plist"
    fi
  elif command -v systemctl >/dev/null 2>&1; then
    local units="${XDG_CONFIG_HOME:-$HOME/.config}/systemd/user"
    if [ "$dry_run" -eq 1 ]; then
      say "[dry-run] copy context-guard.service/.timer to $units and enable the timer"
      return 0
    fi
    mkdir -p "$units"
    cp "$CG_HOME/schedulers/context-guard.service" "$CG_HOME/schedulers/context-guard.timer" "$units/"
    if systemctl --user daemon-reload && systemctl --user enable --now context-guard.timer; then
      cg_timer=systemd
      say "weekly timer: systemd user timer context-guard.timer"
    else
      warn "could not enable context-guard.timer (no systemd user session?); units are in $units"
    fi
  else
    warn "no systemd or launchd: add tools/context-guard/schedulers/crontab.example with crontab -e"
  fi
}

report_context_guard() {
  step "context-guard check"
  if [ "$dry_run" -eq 1 ]; then
    say "[dry-run] $BIN_DIR/context-guard check"
    return 0
  fi
  local status=0
  "$BIN_DIR/context-guard" check || status=$?
  case "$status" in
    0) ;;
    1 | 2) say "(a report, not an install error: run context-guard fix --dry-run, see docs/context-budget.md)" ;;
    *) say "(context-guard could not measure the vault yet; it needs the notes in <vault>/memory/)" ;;
  esac
}

merge_hooks() {
  local example=$1 target=$2
  local args=(--example "$example" --target "$target" --vault "$vault" --home "$HOME" --backup-dir "$BACKUP/settings")
  track_new "$target"
  [ "$dry_run" -eq 1 ] && args+=(--dry-run)
  python3 "$KIT/scripts/merge_hooks.py" "${args[@]}"
}

install_hooks() {
  step "hooks"
  if [ "$with_hooks" -eq 0 ]; then
    say "skipped (--no-hooks)"
    return 0
  fi
  if [ -d "$CLAUDE_DIR" ] || command -v claude >/dev/null 2>&1; then
    merge_hooks "$KIT/settings/claude-settings.example.json" "$CLAUDE_DIR/settings.json"
  else
    say "Claude Code not found: skipped"
  fi
  local codex
  codex=$(client_state "$HOME/.codex" codex)
  if [ "$codex" = config ]; then
    merge_hooks "$KIT/settings/codex-hooks.example.json" "$HOME/.codex/hooks.json"
  else
    client_skipped Codex "$HOME/.codex" "$codex" "hooks.json"
  fi
  # The hafiza hooks (topic map at start, context watch, finish notice) only where hafiza is installed.
  if [ -f "$HAFIZA_HOME/hafiza/acilis.py" ] || { [ "$dry_run" -eq 1 ] && [ "$with_brain" -eq 1 ]; }; then
    if [ -d "$CLAUDE_DIR" ] || command -v claude >/dev/null 2>&1; then
      merge_hooks "$KIT/settings/hafiza-claude-hooks.example.json" "$CLAUDE_DIR/settings.json"
    fi
  else
    say "hafiza not installed: its hooks skipped"
  fi
}

add_pointer_block() {
  local file=$1
  local start="<!-- ai-workspace-kit:start -->"
  local block
  block=$(printf '%s\nBefore starting work, read %s/ONBOARDING.md (one page); for details see %s/AGENTS.md section 6.\n<!-- ai-workspace-kit:end -->' \
    "$start" "$workspace" "$workspace")
  if [ -f "$file" ] && grep -qF "$start" "$file"; then
    say "unchanged: $file"
    return 0
  fi
  backup "$file"
  track_new "$file"
  if [ "$dry_run" -eq 1 ]; then
    say "[dry-run] add pointer block to $file"
    return 0
  fi
  if [ -s "$file" ]; then
    printf '\n%s\n' "$block" >>"$file"
  else
    printf '%s\n' "$block" >"$file"
  fi
  say "added pointer block: $file"
}

install_pointers() {
  step "global pointers to the workspace rules"
  if [ -d "$CLAUDE_DIR" ] || command -v claude >/dev/null 2>&1; then
    act mkdir -p "$CLAUDE_DIR"
    add_pointer_block "$CLAUDE_DIR/CLAUDE.md"
  fi
  local codex gemini
  codex=$(client_state "$HOME/.codex" codex)
  if [ "$codex" = config ]; then
    add_pointer_block "$HOME/.codex/AGENTS.md"
  else
    client_skipped Codex "$HOME/.codex" "$codex" "AGENTS.md pointer"
  fi
  gemini=$(client_state "$HOME/.gemini" gemini agy)
  if [ "$gemini" = config ]; then
    add_pointer_block "$HOME/.gemini/GEMINI.md"
  else
    client_skipped "Gemini/agy" "$HOME/.gemini" "$gemini" "GEMINI.md pointer"
  fi
}

sync_skill_links() {
  step "skill links for each agent"
  if [ "$dry_run" -eq 1 ]; then
    if [ -d "$vault/.agents/skills" ]; then
      say "[dry-run] links skill-sync would make:"
      AI_KIT_VAULT="$vault" bash "$KIT/skills/skill-manager/scripts/skill-sync" --check || true
    else
      say "skill links: will be created after the vault is installed"
    fi
    return 0
  fi
  local sync="$vault/.agents/skills/skill-manager/scripts/skill-sync" result
  AI_KIT_VAULT="$vault" bash "$sync"
  # The result after linking (should be all zeros).
  result=$(AI_KIT_VAULT="$vault" bash "$sync" --check | tail -n 1)
  say "after linking: $result"
  case "$result" in
    "total missing: 0, broken: 0, indirect: 0") ;;
    *) warn "skill links still incomplete ($result); run skill-sync --check" ;;
  esac
}

claude_json() {
  if [ -n "${CLAUDE_CONFIG_DIR:-}" ]; then
    printf '%s/.claude.json' "$CLAUDE_CONFIG_DIR"
  else
    printf '%s/.claude.json' "$HOME"
  fi
}

install_mcp() {
  step "MCP servers (context7, team-board)"
  if [ "$with_mcp" -eq 0 ]; then
    say "skipped (--no-mcp)"
    return 0
  fi
  if ! command -v uv >/dev/null 2>&1; then
    warn "uv not found: team-board MCP not set up (install uv, then run install.sh again)"
  else
    act uv sync --quiet --no-dev --project "$KIT/mcp/team-board" || warn "uv sync for team-board failed"
  fi
  if ! command -v claude >/dev/null 2>&1; then
    say "Claude Code not found: see settings/ for Codex and Gemini registration examples"
    return 0
  fi
  if [ "$dry_run" -eq 1 ]; then
    # `claude mcp get` writes logs, so it is not called in a dry run.
    say "[dry-run] claude mcp add --scope user --transport http context7 https://mcp.context7.com/mcp (if missing)"
    say "[dry-run] claude mcp add --scope user team-board -- uv run ... --who claude --vault $vault (if missing)"
    return 0
  fi
  if claude mcp get context7 >/dev/null 2>&1; then
    say "unchanged: context7"
  else
    backup "$(claude_json)"
    act claude mcp add --scope user --transport http context7 https://mcp.context7.com/mcp && mcp_added+=(context7)
  fi
  if command -v uv >/dev/null 2>&1; then
    if claude mcp get team-board >/dev/null 2>&1; then
      say "unchanged: team-board"
    else
      backup "$(claude_json)"
      act claude mcp add --scope user team-board -- uv run --quiet --directory "$KIT/mcp/team-board" \
        python -m team_board.server --who claude --vault "$vault" && mcp_added+=(team-board)
    fi
  fi
  say "Codex / Gemini: copy the entries from settings/codex-config.example.toml and settings/gemini-mcp.example.json"
}

record_install() {
  [ "$dry_run" -eq 1 ] && return 0
  mkdir -p "$STATE_DIR"
  local previous="" old_created="" old_sha="" old_timer="" path
  if [ -f "$STATE_DIR/install.env" ]; then
    previous=$(sed -n 's/^MCP_ADDED=//p' "$STATE_DIR/install.env")
    old_created=$(sed -n 's/^CREATED=//p' "$STATE_DIR/install.env")
    old_sha=$(sed -n 's/^CG_CONFIG_SHA=//p' "$STATE_DIR/install.env" | tail -n 1)
    old_timer=$(sed -n 's/^CG_TIMER=//p' "$STATE_DIR/install.env" | tail -n 1)
  fi
  {
    printf 'KIT=%s\nVAULT=%s\nWORKSPACE=%s\n' "$KIT" "$vault" "$workspace"
    printf 'LAST_BACKUP=%s\n' "$BACKUP"
    # ${arr[@]+...} keeps bash 3.2 (macOS) happy with empty arrays under set -u.
    # $previous is a space separated list and is split on purpose.
    # shellcheck disable=SC2086
    printf 'MCP_ADDED=%s\n' "$(printf '%s\n' $previous ${mcp_added[@]+"${mcp_added[@]}"} | sort -u | tr '\n' ' ')"
    # Files the kit created (one per line); uninstall.sh deletes them only if they are empty again.
    {
      if [ -n "$old_created" ]; then printf '%s\n' "$old_created"; fi
      if [ -n "${new_files[*]+x}" ]; then printf '%s\n' "${new_files[@]}"; fi
    } | sort -u | while IFS= read -r path; do
      if [ -n "$path" ] && [ -e "$path" ]; then printf 'CREATED=%s\n' "$path"; fi
    done
    printf 'CG_CONFIG_SHA=%s\n' "${cg_config_sha:-$old_sha}"
    printf 'CG_TIMER=%s\n' "${cg_timer:-$old_timer}"
  } >"$STATE_DIR/install.env.tmp"
  mv "$STATE_DIR/install.env.tmp" "$STATE_DIR/install.env"
}

summary() {
  step "done"
  if [ "$dry_run" -eq 1 ]; then
    say "dry run: nothing was written"
  elif [ -d "$BACKUP" ]; then
    say "backups of changed files: $BACKUP"
  else
    say "nothing needed a backup"
  fi
  if [ -n "${warnings[*]+x}" ]; then
    say "warnings:"
    printf '  - %s\n' "${warnings[@]}"
  fi
  say "next: open a new Claude Code / Codex / Gemini session in $vault"
  say "      (the rules in $workspace reach every folder through the pointer blocks; hafiza shows the topic map at session start)"
}

main() {
  parse_args "$@"
  check_requirements
  install_vault_skeleton
  install_hafiza
  install_hafiza_timer
  install_vault_gitignore
  install_workspace_templates
  install_own_skills
  install_third_party_skills
  write_config
  link_bin_tools
  install_context_guard
  install_hooks
  install_pointers
  sync_skill_links
  install_mcp
  record_install
  report_context_guard
  summary
}

main "$@"
