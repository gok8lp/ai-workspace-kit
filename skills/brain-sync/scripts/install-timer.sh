#!/usr/bin/env bash
# Install the brain-sync timers for the current user.
#
# Usage: install-timer.sh <vault> [--with-sync]
#   --with-sync   also install the 2-minute sync timer (commit, pull --rebase, push)
#
# Linux: systemd user units in ~/.config/systemd/user.
# macOS (no systemd): prints crontab lines to add with `crontab -e`; nothing is changed.
# On a machine without a login session, run `loginctl enable-linger "$USER"` yourself if needed.
set -euo pipefail

if [ $# -lt 1 ]; then
  echo "usage: install-timer.sh <vault> [--with-sync]" >&2
  exit 2
fi

vault=$(cd "$1" && pwd -P)
with_sync=0
if [ "${2:-}" = "--with-sync" ]; then
  with_sync=1
fi

python=$(command -v python3)
units_dir="$vault/.agents/skills/brain-sync/units"
scripts_dir="$vault/.agents/skills/brain-sync/scripts"

units=(brain-sync-check)
if [ "$with_sync" -eq 1 ]; then
  units+=(brain-sync)
fi

if ! command -v systemctl >/dev/null 2>&1; then
  echo "systemd not found. Add these lines with 'crontab -e':"
  echo "*/15 * * * * $python $scripts_dir/check.py --notify --short >/dev/null 2>&1"
  if [ "$with_sync" -eq 1 ]; then
    echo "*/2 * * * * $python $scripts_dir/sync.py >/dev/null 2>&1"
  fi
  exit 0
fi

target="$HOME/.config/systemd/user"
mkdir -p "$target"
for unit in "${units[@]}"; do
  for kind in service timer; do
    sed -e "s|@VAULT@|$vault|g" -e "s|@PYTHON@|$python|g" \
      "$units_dir/$unit.$kind" >"$target/$unit.$kind"
  done
done

systemctl --user daemon-reload
for unit in "${units[@]}"; do
  systemctl --user enable "$unit.timer"
  # restart, not start: a timer that is already active picks up the new schedule
  systemctl --user restart "$unit.timer"
done
systemctl --user list-timers --no-pager | grep brain-sync || true
