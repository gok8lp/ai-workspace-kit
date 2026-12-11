#!/usr/bin/env bash
# Register the MCP servers for Claude Code (user scope). install.sh runs the same commands
# when `claude` and `uv` exist. Replace the two paths if you run this by hand.
set -euo pipefail
KIT="${KIT:-$HOME/ai-workspace-kit}"
VAULT="${VAULT:-$HOME/ai-workspace/brain}"

claude mcp add --scope user --transport http context7 https://mcp.context7.com/mcp
claude mcp add --scope user team-board -- \
  uv run --quiet --directory "$KIT/mcp/team-board" python -m team_board.server --who claude --vault "$VAULT"
