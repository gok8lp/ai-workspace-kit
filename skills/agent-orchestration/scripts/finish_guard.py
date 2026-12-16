#!/usr/bin/env python3
"""Finish guard: if files changed but the session left no record in the vault, send it back once.

A record is a session card in <vault>/memory/Sessions.md or a report in <vault>/reports/: the
session counts as recorded when one of them was modified after the session started.
Runs as a Stop hook (and SessionStart, to remember the start time) for Codex and
Gemini / Antigravity. On any error it lets the session stop (fail open).

Environment:
  AI_KIT_VAULT          vault path (default: the vault this script lives in)
  AI_KIT_WORKSPACE      workspace folder (default: read from ~/.config/ai-workspace-kit/config.env)
  FINISH_GUARD_ROOTS    colon separated folders where the guard is active
                        (default: workspace, vault and ~/Projects)
"""

import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

SKIPPED_DIRS = {".git", "node_modules", "build", ".gradle", "__pycache__", ".venv"}
MAX_FILES, MAX_SECONDS, MAX_PATHS = 20000, 2.0, 5
CONFIG = Path.home() / ".config/ai-workspace-kit/config.env"


def vault_path():
    env = os.environ.get("AI_KIT_VAULT")
    return Path(env) if env else Path(__file__).resolve().parents[4]


def config_value(key):
    if os.environ.get(key):
        return os.environ[key]
    try:
        for line in CONFIG.read_text(encoding="utf-8").splitlines():
            name, _, value = line.partition("=")
            if name.strip() == key:
                return value.strip().strip('"')
    except OSError:
        pass
    return None


def default_roots():
    roots = [str(vault_path()), str(Path.home() / "Projects")]
    workspace = config_value("AI_KIT_WORKSPACE")
    if workspace:
        roots.insert(0, workspace)
    return ":".join(roots)


def instructions_path():
    workspace = config_value("AI_KIT_WORKSPACE")
    candidates = [Path(workspace) / "ONBOARDING.md"] if workspace else []
    candidates.append(vault_path() / "AGENTS.md")
    return str(next((c for c in candidates if c.exists()), candidates[-1]))


def field(data, *names):
    return next((data[n] for n in names if data.get(n)), None)


def session_id(data):
    raw = str(field(data, "session_id", "conversationId") or "unknown")
    return re.sub(r"[^A-Za-z0-9_.-]", "_", raw)


def working_dir(data):
    return field(data, "cwd") or (data.get("workspacePaths") or [None])[0]


def state_file(session):
    return Path.home() / ".local/state/finish-guard" / f"{session}.json"


def read_state(session):
    try:
        return json.loads(state_file(session).read_text())
    except (OSError, ValueError):
        return None


def write_state(session, state):
    path = state_file(session)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(state))


def inside_roots(cwd):
    raw = os.environ.get("FINISH_GUARD_ROOTS") or default_roots()
    roots = [Path(r).resolve() for r in raw.split(":") if r]
    path = Path(cwd).resolve()
    return any(path == r or r in path.parents for r in roots)


def mtime(path):
    try:
        return os.lstat(path).st_mtime
    except OSError:
        return 0.0


def changed_files(cwd, since):
    found, count = [], 0
    deadline = time.monotonic() + MAX_SECONDS
    for folder, subdirs, files in os.walk(cwd):
        subdirs[:] = [d for d in subdirs if d not in SKIPPED_DIRS]
        for name in files:
            count += 1
            if count > MAX_FILES or time.monotonic() > deadline:
                return found
            path = os.path.join(folder, name)
            if mtime(path) > since and len(found) < MAX_PATHS:
                found.append(path)
    return found


def newest_record(vault):
    """Newest modification time of the session log and the reports, or None if neither exists."""
    sessions = vault / "memory" / "Sessions.md"
    reports = vault / "reports"
    times = [mtime(sessions)] if sessions.is_file() else []
    if reports.is_dir():
        times += [mtime(os.path.join(folder, name)) for folder, _, files in os.walk(reports) for name in files]
        times.append(mtime(reports))
    return max(times) if times else None


def has_record(since):
    """True when a session card or report was written after `since`. No vault notes or any error: True."""
    try:
        newest = newest_record(vault_path())
        return newest is None or newest > since
    except Exception:
        return True


def reminder(harness, session, paths):
    vault = vault_path()
    return (
        f"Finish guard: files changed in this session ({', '.join(paths)}) but the vault has no record. "
        f"Follow the end steps in {instructions_path()}: for meaningful work a report in {vault}/reports/, "
        "a line in knowledge/reports-index.md and a session card at the top of "
        f"{vault}/memory/Sessions.md (heading: ## YYYY-MM-DD HH:MM · <label> · {harness}-{session[:12]}). "
        "If these were test files, or the sandbox cannot write, say so in one sentence and finish."
    )


def allow(harness):
    return {} if harness == "codex" else {"decision": "stop"}


def paths_to_block(data, state):
    """Changed paths when the stop should be blocked, otherwise None."""
    if field(data, "stop_hook_active", "continuationActive") or state is None or state.get("reminded"):
        return None
    cwd = working_dir(data) or state.get("cwd")
    if not cwd or not inside_roots(cwd):
        return None
    paths = changed_files(cwd, state["start"])
    if not paths or has_record(state["start"]):
        return None
    return paths


def on_stop(data, harness, session):
    state = read_state(session)
    paths = paths_to_block(data, state)
    if not paths:
        return allow(harness)
    state["reminded"] = True
    write_state(session, state)
    decision = "block" if harness == "codex" else "continue"
    return {"decision": decision, "reason": reminder(harness, session, paths)}


def handle(harness, raw):
    try:
        data = json.loads(raw)
        session = session_id(data)
        event = field(data, "hook_event_name", "hookEventName")
        if event == "SessionStart":
            if read_state(session) is None:
                write_state(session, {"start": time.time(), "cwd": working_dir(data)})
        elif event == "Stop":
            return on_stop(data, harness, session)
    except Exception:
        pass
    return allow(harness)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--harness", choices=["codex", "antigravity"], required=True)
    args = parser.parse_args()
    print(json.dumps(handle(args.harness, sys.stdin.read()), ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
