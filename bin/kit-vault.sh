# shellcheck shell=bash
# Sourced by the bin wrappers. Sets VAULT from $AI_KIT_VAULT or from
# ~/.config/ai-workspace-kit/config.env (written by install.sh). The file is read, not run.
config_file="$HOME/.config/ai-workspace-kit/config.env"
VAULT="${AI_KIT_VAULT:-}"
if [ -z "$VAULT" ] && [ -f "$config_file" ]; then
  VAULT=$(sed -n 's/^AI_KIT_VAULT=//p' "$config_file" | tail -n 1 | tr -d '"')
fi
if [ -z "$VAULT" ] || [ ! -d "$VAULT" ]; then
  echo "ai-workspace-kit: vault not found. Run install.sh or set AI_KIT_VAULT." >&2
  exit 1
fi
export AI_KIT_VAULT="$VAULT"
