#!/usr/bin/env python3
"""Leader guard (Claude Code hook).

Problem: a Claude session told "you are the lead, give work to sub-agents" hands out a few jobs
and then starts writing code itself. This hook stops that drift mechanically.

- UserPromptSubmit: a leader phrase in the prompt turns leader mode on for this session;
  "leader mode off" turns it off.
- PreToolUse (Edit|Write|NotebookEdit): in leader mode the MAIN agent may only edit allowed places.
  Sub-agents (hook input with agent_id) are free.
Allowed places: the vault's reports, knowledge, tasks, receipts and companion folders, plans,
Claude memory and temporary folders.
Vault: $AI_KIT_VAULT, otherwise the vault this script lives in
(<vault>/.agents/skills/agent-orchestration/scripts/leader_guard.py).
"""

import json
import os
import re
import sys
import tempfile
import time
from pathlib import Path

DURATION = 12 * 3600
TURN_ON = re.compile(
    r"(you are the (lead|leader)|leader mode (on|now)|be the (lead|leader)|act as (the )?(lead|leader)"
    r"|give (the )?work to (the )?sub.?agents|orchestrate (this|it|the)|team lead"
    r"|ana ajans[ıi]n|lider(\s+modu)?\s*(ol|sen|ac|aç)|sen\s+lider|orkestre\s+et|ekip\s+lideri"
    r"|alt(taki)?(lere|\s+ajanlara)\s+(i[sş]|g[öo]rev)\s+ver)", re.I)
TURN_OFF = re.compile(r"(leader\s+mode\s+off|turn\s+off\s+leader\s+mode|lider\s+modu(nu)?\s+kapat)", re.I)
VAULT_PARTS = ("reports", "knowledge", "tasks", "receipts", "plans")
ALLOWED_ANYWHERE = ("/.claude/projects/", "/plans/", "/scratchpad/")


def temp_prefixes():
    """Temporary folders where the leader may write. LEADER_GUARD_TEMP overrides (colon separated)."""
    raw = os.environ.get("LEADER_GUARD_TEMP")
    if raw is not None:
        return [p for p in raw.split(":") if p]
    return ["/tmp/", "/var/tmp/", tempfile.gettempdir().rstrip("/") + "/"]


def state_dir():
    return Path.home() / ".local/state/leader-guard"


def vault_path():
    env = os.environ.get("AI_KIT_VAULT")
    return Path(env) if env else Path(__file__).resolve().parents[4]


def flag_path(session):
    return state_dir() / (re.sub(r"[^A-Za-z0-9_-]", "", session or "none") + ".on")


def log(text):
    state_dir().mkdir(parents=True, exist_ok=True)
    with open(state_dir() / "events.log", "a", encoding="utf-8") as handle:
        handle.write(time.strftime("%F %T ") + text + "\n")


def inside_vault_part(path, vault):
    if not path.startswith(vault + os.sep):
        return False
    first = path[len(vault) + 1:].split(os.sep, 1)[0]
    # The upstream companion folder name ends with "Companion".
    return first in VAULT_PARTS or first.endswith("Companion")


def is_allowed(path):
    if not path:
        return False
    if any(part in path for part in ALLOWED_ANYWHERE):
        return True
    if any(path.startswith(prefix) for prefix in temp_prefixes()):
        return True
    vault = vault_path()
    paths = {path, os.path.realpath(path)}
    vaults = {str(vault), os.path.realpath(vault)}
    return any(inside_vault_part(p, v) for p in paths for v in vaults)


def on_prompt(data):
    text = data.get("prompt") or ""
    flag = flag_path(data.get("session_id"))
    if TURN_OFF.search(text):
        if flag.exists():
            flag.unlink()
        log(f"off {data.get('session_id')}")
    elif TURN_ON.search(text):
        flag.parent.mkdir(parents=True, exist_ok=True)
        flag.touch()
        log(f"on {data.get('session_id')}")
        print("LEADER MODE ON: give code and file edits to sub-agents (agent-orchestration). "
              "The main agent only writes plans, reports and brain notes; other edits are denied.")
    return 0


def is_on(session):
    flag = flag_path(session)
    return flag.exists() and time.time() - flag.stat().st_mtime < DURATION


def on_tool(data):
    if data.get("agent_id") or not is_on(data.get("session_id")):
        return 0
    tool_input = data.get("tool_input") or {}
    path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
    if is_allowed(path):
        return 0
    log(f"denied {data.get('session_id')} {data.get('tool_name')} {path}")
    reason = (f"Leader mode is on: the main agent may not edit '{path}'. Give this job to a sub-agent "
              "with a lane card (Agent tool, codex exec or agy; check the model with `ai-limits --pick <level>`). "
              "It turns off only when the user says 'leader mode off'.")
    print(json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": reason}}, ensure_ascii=False))
    return 0


def main():
    try:
        data = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(data, dict):
        return 0
    event = data.get("hook_event_name")
    if event == "UserPromptSubmit":
        return on_prompt(data)
    if event == "PreToolUse":
        return on_tool(data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
