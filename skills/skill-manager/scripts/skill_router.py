#!/usr/bin/env python3
"""Skill router hook: adds the skills that should be opened for the user's message to the context.

Usage (hook command): skill_router.py --harness claude|codex|antigravity
- claude / codex: UserPromptSubmit event; the message is in the "prompt" field of the stdin JSON.
- antigravity (agy): PreInvocation event; there is no message field, so the last USER line of the
  file in transcriptPath is read.
It never fails and never stops the agent: on any problem it prints an empty JSON object.
Log: ~/.local/state/skill-router/log.jsonl (time, agent, matched skills; the message is not stored).
"""

import argparse
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from skill_rules import ACTION, COMPILED, VERIFY  # noqa: E402

MAX_SKILLS = 4
TAIL_BYTES = 512 * 1024  # only the end of a long agy transcript is read
MIN_MESSAGE = 8


def log_path():
    return Path.home() / ".local/state/skill-router/log.jsonl"


def lower(text):
    """Lower-case that also handles the Turkish dotted and dotless I."""
    return text.replace("I", "ı").replace("İ", "i").lower()


def matching_skills(message):
    """Return the skills that fit the message, in order, without repeats, plus the reasons."""
    text = lower(message)
    # Also try plain lower() so English words with a capital I still match.
    plain = message.lower()
    chosen, reasons = [], []
    for _name, pattern, skills, reason in COMPILED:
        if pattern.search(text) or pattern.search(plain):
            for skill in skills:
                if skill not in chosen:
                    chosen.append(skill)
            reasons.append(reason)
    chosen = chosen[:MAX_SKILLS]
    if (ACTION.search(text) or ACTION.search(plain)) and VERIFY not in chosen:
        chosen.append(VERIFY)
    return chosen, reasons


def skill_ref(harness, skill):
    """Codex and agy read the skill from a file; Claude opens it with the Skill tool."""
    if harness == "codex":
        return f"~/.codex/skills/{skill}/SKILL.md"
    if harness == "antigravity":
        return f"~/.gemini/config/skills/{skill}/SKILL.md"
    return skill


def message_text(harness, data):
    if harness != "antigravity":
        prompt = data.get("prompt")
        return prompt if isinstance(prompt, str) else ""
    if data.get("invocationNum") != 0:
        return ""  # agy calls the hook on every tool turn; only look at the start of the turn
    return last_user_message(data.get("transcriptPath"))


def last_user_message(path):
    if not isinstance(path, str) or not os.path.isfile(path):
        return ""
    last = ""
    with open(path, "rb") as handle:
        handle.seek(max(0, os.path.getsize(path) - TAIL_BYTES))
        lines = handle.read().decode("utf-8", errors="ignore").splitlines()
    for line in lines:
        if '"USER' not in line:
            continue
        try:
            record = json.loads(line)
        except ValueError:
            continue  # first line may be cut, or the record is damaged
        if str(record.get("source", "")).upper().startswith("USER"):
            content = record.get("content")
            last = content if isinstance(content, str) else last
    # agy keeps the message inside <USER_REQUEST>; extra blocks must not affect matching.
    if "<USER_REQUEST>" in last and "</USER_REQUEST>" in last:
        last = last.split("<USER_REQUEST>", 1)[1].split("</USER_REQUEST>", 1)[0]
    return last


def routing_text(harness, skills, reasons):
    names = ", ".join(skill_ref(harness, s) for s in skills)
    how = "open them with the Skill tool" if harness == "claude" else "read and follow the file"
    why = "; ".join(dict.fromkeys(reasons)) or "the message asks for a change"
    return (f"Skill router: for this request first {how}: {names}. "
            f"Why: {why}. If one does not fit, say why in one line. "
            f"Full table: skill-manager.")


def hook_output(harness, text):
    if harness == "antigravity":
        return {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}
    return {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": text}}


def write_log(harness, skills):
    try:
        path = log_path()
        path.parent.mkdir(parents=True, exist_ok=True)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write(json.dumps({"t": int(time.time()), "agent": harness, "skills": skills}) + "\n")
    except OSError:
        pass


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--harness", choices=("claude", "codex", "antigravity"), required=True)
    args = parser.parse_args()
    try:
        data = json.loads(sys.stdin.read() or "{}")
        message = message_text(args.harness, data if isinstance(data, dict) else {})
        if len(message.strip()) < MIN_MESSAGE:
            print("{}")
            return 0
        skills, reasons = matching_skills(message)
        if not skills:
            print("{}")
            return 0
        write_log(args.harness, skills)
        print(json.dumps(hook_output(args.harness, routing_text(args.harness, skills, reasons)), ensure_ascii=False))
    except Exception:  # the hook must never stop the agent
        print("{}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
