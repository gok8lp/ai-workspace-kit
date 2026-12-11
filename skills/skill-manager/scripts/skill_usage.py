#!/usr/bin/env python3
"""Skill usage report: counts in how many sessions each skill was opened.

Usage: python3 skill_usage.py   (read only; changes no file)
Sources: Claude Code (~/.claude/projects, or $CLAUDE_CONFIG_DIR/projects), Codex (~/.codex/sessions),
agy (~/.gemini/antigravity/brain) and the router log ~/.local/state/skill-router/log.jsonl.
"""

import collections
import glob
import json
import os
import re

SKILL_PATH = re.compile(r"skills/([A-Za-z0-9_:.-]+)/SKILL\.md")


def json_lines(path):
    try:
        with open(path, encoding="utf-8", errors="ignore") as handle:
            for line in handle:
                try:
                    yield json.loads(line)
                except ValueError:
                    continue
    except OSError:
        return


def claude_skills(record):
    """Skills opened in one Claude transcript record (Skill tool, or SKILL.md read by Read/Bash)."""
    found = set()
    if record.get("type") != "assistant":
        return found
    for part in (record.get("message") or {}).get("content") or []:
        if not isinstance(part, dict) or part.get("type") != "tool_use":
            continue
        if part.get("name") == "Skill":
            found.add((part.get("input") or {}).get("skill"))
        elif part.get("name") in ("Read", "Bash"):
            found.update(SKILL_PATH.findall(json.dumps(part.get("input"))))
    return found


def codex_skills(record):
    payload = record.get("payload") or {}
    is_tool = payload.get("type") in ("function_call", "custom_tool_call", "local_shell_call")
    if is_tool or "tool" in (record.get("type") or ""):
        return set(SKILL_PATH.findall(json.dumps(record, ensure_ascii=False)))
    return set()


def agy_skills(record):
    found = set()
    for call in record.get("tool_calls") or []:
        if call.get("name") in ("read_file", "view_file", "run_command"):
            found.update(SKILL_PATH.findall(json.dumps(call.get("args"))))
    return found


def report(label, files, extract):
    sessions_with = 0
    by_skill = collections.Counter()
    for path in files:
        found = set()
        for record in json_lines(path):
            if isinstance(record, dict):
                found |= extract(record)
        found.discard(None)
        sessions_with += bool(found)
        by_skill.update(found)
    print(f"## {label}: sessions={len(files)}, sessions that opened a skill={sessions_with}")
    for name, count in by_skill.most_common():
        print(f"  {name}: {count} sessions")


def router_log():
    path = os.path.expanduser("~/.local/state/skill-router/log.jsonl")
    counts = collections.Counter(r.get("agent") for r in json_lines(path) if isinstance(r, dict))
    print("## router suggestions:", dict(counts))


def main():
    claude_dir = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
    report("claude", glob.glob(os.path.join(claude_dir, "projects/*/*.jsonl")), claude_skills)
    report("codex", glob.glob(os.path.expanduser("~/.codex/sessions/**/*.jsonl"), recursive=True), codex_skills)
    agy_glob = "~/.gemini/antigravity/brain/*/.system_generated/logs/transcript.jsonl"
    report("agy", glob.glob(os.path.expanduser(agy_glob)), agy_skills)
    router_log()


if __name__ == "__main__":
    main()
