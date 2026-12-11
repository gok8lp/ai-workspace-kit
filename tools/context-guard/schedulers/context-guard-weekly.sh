#!/bin/sh
# Weekly upkeep: fix (moves old history to the archive, deletes nothing), then check.
# Needs CONTEXT_GUARD_VAULT, or [companion] vault in ~/.config/context-guard/budgets.toml.
# Exit code is check's: 0 ok, 1 warn, 2 over (fix exits 3 if it had to roll back).
set -u
GUARD="${CONTEXT_GUARD_BIN:-$HOME/.local/bin/context-guard}"
"$GUARD" fix
fix_status=$?
"$GUARD" check
check_status=$?
[ "$fix_status" -eq 3 ] && exit 3
exit "$check_status"
