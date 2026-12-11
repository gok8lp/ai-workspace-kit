#!/usr/bin/env bash
# ai-workspace-kit installer (Linux, macOS; Windows through WSL).
#
# Usage: ./install.sh [options]
#   --workspace DIR   workspace folder for AGENTS.md / ONBOARDING.md (default: ~/ai-workspace)
#   --vault DIR       brain vault (default: <workspace>/brain)
#   --lang en|tr      language of the AGENTS.md / ONBOARDING.md templates (default: en)
#   --dry-run         show every step, write nothing
#   --no-brain        do not download or update the upstream brain
#   --no-skills       do not download third-party skills
#   --no-hooks        do not touch Claude Code / Codex hook settings
#   --no-mcp          do not register MCP servers
#   --with-timer      also run context-guard weekly (systemd user timer on Linux, launchd on macOS)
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
BRAIN_REPO="avenoxai/avenoxbeyin"
OWN_SKILLS="skill-manager ai-team agent-orchestration original-work brain-maintenance brain-sync team-board context-budget"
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
  if [ "$with_brain" -eq 1 ]; then
    for tool in curl unzip; do
      command -v "$tool" >/dev/null 2>&1 || die "$tool is required to download the brain (or use --no-brain)"
    done
  fi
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

install_brain() {
  step "brain (upstream $BRAIN_REPO)"
  if [ "$with_brain" -eq 0 ]; then
    say "skipped (--no-brain)"
    return 0
  fi
  local api="https://api.github.com/repos/$BRAIN_REPO/releases/latest"
  local release version zip_url sha_url
  if ! release=$(curl -fsSL --max-time 30 "$api"); then
    warn "could not reach the GitHub API; brain not installed (run again later or use --no-brain)"
    return 0
  fi
  version=$(printf '%s' "$release" | python3 -c 'import json, sys; print(json.load(sys.stdin)["tag_name"].lstrip("v"))')
  zip_url=$(printf '%s' "$release" | python3 -c '
import json, sys
for asset in json.load(sys.stdin).get("assets", []):
    if asset["name"].startswith("beyin-v3-") and asset["name"].endswith(".zip"):
        print(asset["browser_download_url"])
        break
')
  [ -n "$zip_url" ] || { warn "release $version has no beyin-v3-*.zip asset"; return 0; }
  sha_url="$zip_url.sha256"
  say "latest release: $version"

  if [ -f "$vault/.beyin-version" ] && grep -q "$version" "$vault/.beyin-version" 2>/dev/null; then
    say "already at $version"
  elif [ "$dry_run" -eq 1 ]; then
    say "[dry-run] download $zip_url, check sha256, run install_v3.py --vault $vault"
  else
    download_and_install_brain "$zip_url" "$sha_url" || return 0
  fi
  if [ "$dry_run" -eq 0 ] && [ -f "$vault/beyin.py" ]; then
    say "running beyin.py doctor"
    if python3 "$vault/beyin.py" --vault "$vault" doctor >/dev/null 2>&1; then
      say "doctor: ok"
    else
      warn "beyin.py doctor reported problems: run python3 $vault/beyin.py --vault $vault doctor"
    fi
  fi
}

download_and_install_brain() {
  local zip_url=$1 sha_url=$2 work expected actual
  work=$(mktemp -d)
  mkdir -p "$work/download" "$work/release"
  if ! curl -fsSL --max-time 300 -o "$work/download/brain.zip" "$zip_url" ||
    ! curl -fsSL --max-time 60 -o "$work/download/brain.zip.sha256" "$sha_url"; then
    warn "brain download failed"
    rm -rf "$work"
    return 1
  fi
  expected=$(awk '{print $1; exit}' "$work/download/brain.zip.sha256")
  actual=$(sha256 "$work/download/brain.zip")
  if [ -z "$expected" ] || [ "$expected" != "$actual" ]; then
    warn "brain sha256 mismatch (expected $expected, got $actual); not installed"
    rm -rf "$work"
    return 1
  fi
  say "sha256 ok: $actual"
  unzip -q "$work/download/brain.zip" -d "$work/release"
  mkdir -p "$vault"
  if (cd "$work/release" && python3 scripts/install_v3.py --vault "$vault"); then
    say "brain installed into $vault"
  else
    warn "upstream install_v3.py failed; see its output above"
  fi
  rm -rf "$work"
}

install_vault_skeleton() {
  step "vault skeleton (knowledge/, reports/)"
  act mkdir -p "$vault/knowledge" "$vault/reports" "$vault/.agents/skills"
  local file
  for file in "$KIT"/templates/knowledge/*.md; do
    local target
    target="$vault/knowledge/$(basename "$file")"
    if [ -e "$target" ]; then
      say "kept: $target"
    else
      act cp "$file" "$target"
    fi
  done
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
  local args=(--vault "$vault")
  [ "$dry_run" -eq 1 ] && args+=(--dry-run)
  AI_KIT_BACKUP_DIR="$BACKUP" bash "$KIT/scripts/third-party-skills.sh" "${args[@]}" ||
    warn "some third-party skills failed; run scripts/third-party-skills.sh --vault $vault again later"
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
    printf '# context-guard budgets. Defaults and all keys: %s/budgets.toml\n[companion]\nvault = %s\n' \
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
    *) say "(context-guard could not measure the vault yet; it works once the brain has its companion notes)" ;;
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
  if [ -d "$HOME/.codex" ]; then
    merge_hooks "$KIT/settings/codex-hooks.example.json" "$HOME/.codex/hooks.json"
  else
    say "Codex not found: skipped"
  fi
  say "note: the brain bridge hooks are added by the upstream brain installer to <vault>/.claude/settings.local.json and <vault>/.codex/hooks.json, not by this kit"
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
  if [ -d "$HOME/.codex" ]; then
    add_pointer_block "$HOME/.codex/AGENTS.md"
  fi
  if [ -d "$HOME/.gemini" ]; then
    add_pointer_block "$HOME/.gemini/GEMINI.md"
  fi
}

sync_skill_links() {
  step "skill links for each agent"
  if [ "$dry_run" -eq 1 ]; then
    AI_KIT_VAULT="$vault" bash "$KIT/skills/skill-manager/scripts/skill-sync" --check || true
  else
    AI_KIT_VAULT="$vault" bash "$vault/.agents/skills/skill-manager/scripts/skill-sync"
  fi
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
  say "      (the brain hooks are project hooks of the vault; the rules in $workspace reach every folder through the pointer blocks)"
}

main() {
  parse_args "$@"
  check_requirements
  install_brain
  install_vault_skeleton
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
