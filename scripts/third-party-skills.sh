#!/usr/bin/env bash
# Install third-party skills into <vault>/.agents/skills from their own repos, at the commit
# recorded in skills/skill-manager/references/skill-sources.json. Nothing third-party is stored
# in this kit; each skill keeps its own license (the repo's LICENSE is copied next to it).
#
# Usage: third-party-skills.sh --vault DIR [--dry-run] [--only owner/repo] [--update]
#   --dry-run   show what would be installed, change nothing (no network)
#   --only      install from one repo only
#   --update    replace skills that are already installed (old folder is moved to the backup dir)
set -euo pipefail

kit_dir=$(cd "$(dirname "$(readlink -f "$0")")/.." && pwd)
sources="$kit_dir/skills/skill-manager/references/skill-sources.json"
vault=""
dry_run=0
only=""
update=0
backup_dir="${AI_KIT_BACKUP_DIR:-$HOME/.local/state/ai-workspace-kit/backup-$(date +%Y%m%d-%H%M%S)}"

while [ $# -gt 0 ]; do
  case "$1" in
    --vault) vault=$2; shift 2 ;;
    --dry-run) dry_run=1; shift ;;
    --only) only=$2; shift 2 ;;
    --update) update=1; shift ;;
    -h | --help) sed -n '2,11p' "$0"; exit 0 ;;
    *) echo "unknown option: $1" >&2; exit 2 ;;
  esac
done

if [ -z "$vault" ]; then
  echo "--vault is required" >&2
  exit 2
fi
target="$vault/.agents/skills"

# One line per skill: repo, commit, skill name, fixed path ("-" when the path is searched).
list_skills() {
  python3 - "$sources" "$only" <<'PY'
import json
import sys

data = json.load(open(sys.argv[1], encoding="utf-8"))
only = sys.argv[2]
for repo, info in data["repos"].items():
    if only and repo != only:
        continue
    for skill, commit in info["skills"].items():
        if commit:
            print(repo, commit, skill, info.get("paths", {}).get(skill, "-"))
PY
}

# Find the folder of a skill inside a repo at a commit.
find_skill_path() {
  local clone=$1 commit=$2 skill=$3
  git -C "$clone" ls-tree -r --name-only "$commit" |
    grep -E "(^|/)$skill/SKILL\.md$" |
    awk -v want="skills/$skill/SKILL.md" '{ print ($0 == want ? 0 : 1), gsub("/", "/"), $0 }' |
    sort -n -k1,1 -k2,2 | head -n 1 | awk '{ print $3 }' | xargs -r dirname
}

installed=0
skipped=0
failed=0
work=$(mktemp -d)

# Removing the temp clones can fail for a moment (for example "Directory not empty" on tmpfs while
# git still holds files). That never makes the install fail: retry once, then only warn.
cleanup_work() {
  [ -n "$work" ] && [ -d "$work" ] || return 0
  rm -rf "$work" 2>/dev/null && return 0
  sleep 1
  rm -rf "$work" 2>/dev/null && return 0
  echo "warning: could not remove the temp folder $work (delete it by hand; the skills are not affected)" >&2
  return 0
}
trap cleanup_work EXIT

while read -r repo commit skill fixed_path; do
  dest="$target/$skill"
  if [ -e "$dest" ] && [ "$update" -eq 0 ]; then
    echo "skip (already installed): $skill"
    skipped=$((skipped + 1))
    continue
  fi
  if [ "$dry_run" -eq 1 ]; then
    echo "would install: $skill from $repo@$commit"
    continue
  fi

  clone="$work/${repo//\//__}"
  if [ ! -d "$clone/.git" ]; then
    if ! git clone --quiet --filter=blob:none --no-checkout --sparse "https://github.com/$repo" "$clone" 2>/dev/null; then
      echo "FAILED (clone): $repo" >&2
      failed=$((failed + 1))
      continue
    fi
  fi

  path=$fixed_path
  if [ "$path" = "-" ]; then
    path=$(find_skill_path "$clone" "$commit" "$skill" || true)
  fi
  if [ -z "$path" ]; then
    echo "FAILED (not found at $commit): $skill in $repo" >&2
    failed=$((failed + 1))
    continue
  fi

  git -C "$clone" sparse-checkout set --no-cone "/$path/" "/LICENSE*" "/LICENCE*" >/dev/null
  if ! git -C "$clone" checkout --quiet "$commit" 2>/dev/null; then
    echo "FAILED (checkout $commit): $repo" >&2
    failed=$((failed + 1))
    continue
  fi

  if [ -e "$dest" ]; then
    mkdir -p "$backup_dir/third-party-skills"
    mv "$dest" "$backup_dir/third-party-skills/$skill"
  fi
  mkdir -p "$target"
  cp -R "$clone/$path" "$dest"
  for license in "$clone"/LICENSE* "$clone"/LICENCE*; do
    if [ -f "$license" ] && [ ! -e "$dest/$(basename "$license")" ]; then
      cp "$license" "$dest/"
    fi
  done
  echo "installed: $skill ($repo@$commit)"
  installed=$((installed + 1))
done < <(list_skills)

echo "third-party skills: installed $installed, skipped $skipped, failed $failed"
cleanup_work
trap - EXIT
# The exit code comes only from the failed count (install.sh reads the count from the line above).
if [ "$failed" -gt 0 ]; then
  exit 1
fi
exit 0
