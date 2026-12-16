"""Tests for leader_guard.py and finish_guard.py, run as subprocesses with a temporary HOME.

Run: python3 -m pytest scripts   (or python3 -m unittest discover scripts)
"""

import json
import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
LEADER = HERE / "leader_guard.py"
FINISH = HERE / "finish_guard.py"


def run(script, args, data, env):
    result = subprocess.run([sys.executable, str(script), *args], input=json.dumps(data),
                            capture_output=True, text=True, env=env, timeout=20)
    return result.stdout.strip()


class LeaderGuardTest(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.vault = self.home / "vault"
        (self.vault / "reports").mkdir(parents=True)
        # The test HOME lives in the temp folder, so turn off the temp-folder exception.
        self.env = dict(os.environ, HOME=str(self.home), AI_KIT_VAULT=str(self.vault),
                        LEADER_GUARD_TEMP="/no-temp-prefix-in-tests/")

    def prompt(self, text, session="s1"):
        return run(LEADER, [], {"hook_event_name": "UserPromptSubmit", "session_id": session,
                                "prompt": text}, self.env)

    def edit(self, path, session="s1", **extra):
        data = {"hook_event_name": "PreToolUse", "session_id": session, "tool_name": "Edit",
                "tool_input": {"file_path": str(path)}, **extra}
        out = run(LEADER, [], data, self.env)
        return json.loads(out) if out else {}

    def test_off_by_default(self):
        self.assertEqual(self.edit(self.home / "code.py"), {})

    def test_english_phrase_turns_on_and_denies(self):
        self.assertIn("LEADER MODE ON", self.prompt("You are the lead, give work to sub-agents"))
        out = self.edit(self.home / "code.py")
        self.assertEqual(out["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_turkish_phrase_turns_on(self):
        self.assertIn("LEADER MODE ON", self.prompt("sen ana ajansın, orkestre et"))

    def test_vault_reports_allowed(self):
        self.prompt("you are the lead")
        self.assertEqual(self.edit(self.vault / "reports" / "r.md"), {})

    def test_vault_other_folder_denied(self):
        self.prompt("you are the lead")
        self.assertIn("hookSpecificOutput", self.edit(self.vault / "projects" / "x.md"))

    def test_sub_agent_free(self):
        self.prompt("you are the lead")
        self.assertEqual(self.edit(self.home / "code.py", agent_id="a1"), {})

    def test_turn_off(self):
        self.prompt("you are the lead")
        self.prompt("leader mode off")
        self.assertEqual(self.edit(self.home / "code.py"), {})

    def test_other_session_not_affected(self):
        self.prompt("you are the lead", session="s1")
        self.assertEqual(self.edit(self.home / "code.py", session="s2"), {})


class FinishGuardTest(unittest.TestCase):
    def setUp(self):
        self.home = Path(tempfile.mkdtemp())
        self.root = self.home / "root"
        self.project = self.root / "project"
        self.project.mkdir(parents=True)
        self.vault = self.home / "vault"
        (self.vault / "memory").mkdir(parents=True)
        (self.vault / "reports").mkdir()
        self.sessions = self.vault / "memory" / "Sessions.md"
        self.sessions.write_text("# Sessions\n")
        old = time.time() - 3600
        for path in (self.sessions, self.vault / "reports"):
            os.utime(path, (old, old))
        self.env = dict(os.environ, HOME=str(self.home), FINISH_GUARD_ROOTS=str(self.root),
                        AI_KIT_VAULT=str(self.vault))

    def call(self, harness, event, cwd=None):
        if harness == "codex":
            data = {"hook_event_name": event, "session_id": "s1", "cwd": str(cwd or self.project)}
        else:
            data = {"hookEventName": event, "conversationId": "c1", "cwd": str(cwd or self.project)}
        return json.loads(run(FINISH, ["--harness", harness], data, self.env))

    def start_and_change(self, harness):
        self.call(harness, "SessionStart")
        time.sleep(0.05)
        (self.project / "new.txt").write_text("x")

    def add_session_card(self):
        with self.sessions.open("a") as handle:
            handle.write("## 2026-01-01 10:00 · test · s1\n")

    def test_no_change_allows(self):
        self.call("codex", "SessionStart")
        self.assertEqual(self.call("codex", "Stop"), {})

    def test_codex_change_without_record_blocks_once(self):
        self.start_and_change("codex")
        out = self.call("codex", "Stop")
        self.assertEqual(out["decision"], "block")
        self.assertIn("memory/Sessions.md", out["reason"])
        self.assertEqual(self.call("codex", "Stop"), {})

    def test_agy_change_without_record_continues(self):
        self.start_and_change("antigravity")
        self.assertEqual(self.call("antigravity", "Stop")["decision"], "continue")

    def test_session_card_allows(self):
        self.start_and_change("codex")
        self.add_session_card()
        self.assertEqual(self.call("codex", "Stop"), {})

    def test_report_allows(self):
        self.start_and_change("codex")
        (self.vault / "reports" / "2026-01-01-test.md").write_text("# Report\n")
        self.assertEqual(self.call("codex", "Stop"), {})

    def test_vault_without_notes_allows(self):
        self.env["AI_KIT_VAULT"] = str(self.home / "no-vault")
        self.start_and_change("codex")
        self.assertEqual(self.call("codex", "Stop"), {})

    def test_outside_roots_allows(self):
        outside = self.home / "elsewhere"
        outside.mkdir()
        self.call("codex", "SessionStart", cwd=outside)
        (outside / "new.txt").write_text("x")
        self.assertEqual(self.call("codex", "Stop", cwd=outside), {})

    def test_bad_input_allows(self):
        result = subprocess.run([sys.executable, str(FINISH), "--harness", "antigravity"], input="bad{",
                                capture_output=True, text=True, env=self.env, timeout=20)
        self.assertEqual(json.loads(result.stdout), {"decision": "stop"})


if __name__ == "__main__":
    unittest.main()
