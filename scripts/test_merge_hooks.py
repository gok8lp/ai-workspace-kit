"""Tests for merge_hooks.py. Run: python3 -m pytest scripts  (or python3 -m unittest discover scripts)."""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE / "merge_hooks.py"
EXAMPLE = HERE.parent / "settings" / "claude-settings.example.json"


def run(*args):
    return subprocess.run([sys.executable, str(SCRIPT), "--example", str(EXAMPLE), *args],
                          capture_output=True, text=True, timeout=20)


class MergeHooksTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        self.target = self.base / "settings.json"
        self.own_hook = {"matcher": "Bash", "hooks": [{"type": "command", "command": "my-own-hook"}]}
        self.target.write_text(json.dumps({"theme": "dark", "hooks": {"PreToolUse": [self.own_hook]}}))
        self.common = ["--target", str(self.target), "--vault", "/v", "--backup-dir", str(self.base / "backup")]

    def data(self):
        return json.loads(self.target.read_text())

    def test_merge_keeps_other_settings_and_backs_up(self):
        out = run(*self.common)
        self.assertEqual(out.returncode, 0, out.stderr)
        data = self.data()
        self.assertEqual(data["theme"], "dark")
        self.assertIn(self.own_hook, data["hooks"]["PreToolUse"])
        self.assertIn("/v/.agents/skills/skill-manager/scripts/skill_router.py", self.target.read_text())
        self.assertEqual(len(list((self.base / "backup").iterdir())), 1)

    def test_merge_is_idempotent(self):
        run(*self.common)
        first = self.target.read_text()
        out = run(*self.common)
        self.assertIn("nothing to change", out.stdout)
        self.assertEqual(self.target.read_text(), first)

    def test_check(self):
        self.assertEqual(run(*self.common, "--check").returncode, 1)
        run(*self.common)
        self.assertEqual(run(*self.common, "--check").returncode, 0)

    def test_remove_restores_original_hooks(self):
        run(*self.common)
        run(*self.common, "--remove")
        self.assertEqual(self.data(), {"theme": "dark", "hooks": {"PreToolUse": [self.own_hook]}})

    def test_dry_run_writes_nothing(self):
        before = self.target.read_text()
        out = run(*self.common, "--dry-run")
        self.assertIn("dry run", out.stdout)
        self.assertEqual(self.target.read_text(), before)

    def test_missing_target_is_created(self):
        target = self.base / "new" / "settings.json"
        out = run("--target", str(target), "--vault", "/v")
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertIn("UserPromptSubmit", json.loads(target.read_text())["hooks"])

    def test_context_guard_hooks_use_home(self):
        out = run(*self.common, "--home", "/h")
        self.assertEqual(out.returncode, 0, out.stderr)
        hooks = self.data()["hooks"]
        for event in ("SessionStart", "Stop"):
            commands = [h["command"] for g in hooks[event] for h in g["hooks"]]
            self.assertIn(f"/h/.local/bin/context-guard hook --event {event}", commands)
        self.assertNotIn("__HOME__", self.target.read_text())
        run(*self.common, "--home", "/h", "--remove")
        self.assertEqual(self.data(), {"theme": "dark", "hooks": {"PreToolUse": [self.own_hook]}})

    def test_bad_json_not_touched(self):
        self.target.write_text("{bad")
        out = run(*self.common)
        self.assertEqual(out.returncode, 2)
        self.assertEqual(self.target.read_text(), "{bad")


if __name__ == "__main__":
    unittest.main()
