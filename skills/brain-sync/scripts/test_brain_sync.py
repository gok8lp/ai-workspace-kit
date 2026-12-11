"""Tests for brain-sync with a local bare repo as the remote. Needs git.

Run: python3 -m pytest scripts  (or python3 -m unittest discover scripts)
"""

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def git(cwd, *args):
    return subprocess.run(["git", "-C", str(cwd), *args], capture_output=True, text=True, check=True).stdout


class BrainSyncTest(unittest.TestCase):
    def setUp(self):
        self.base = Path(tempfile.mkdtemp())
        self.remote = self.base / "remote.git"
        self.vault = self.base / "vault"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.remote)], check=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.vault)], check=True)
        git(self.vault, "config", "user.email", "test@example.invalid")
        git(self.vault, "config", "user.name", "test")
        (self.vault / "note.md").write_text("first\n")
        git(self.vault, "add", "-A")
        git(self.vault, "commit", "-q", "-m", "init")
        git(self.vault, "remote", "add", "origin", str(self.remote))
        git(self.vault, "push", "-q", "origin", "main")
        self.env = dict(os.environ, HOME=str(self.base / "home"), AI_KIT_VAULT=str(self.vault),
                        XDG_STATE_HOME=str(self.base / "state"))

    def run_script(self, name, *args):
        return subprocess.run([sys.executable, str(HERE / name), *args], capture_output=True,
                              text=True, env=self.env, timeout=60)

    def check(self):
        result = self.run_script("check.py", "--json", "--no-timer-ok")
        return result.returncode, json.loads(result.stdout)

    def test_clean_vault_is_ok(self):
        code, out = self.check()
        self.assertEqual(code, 0, out)
        self.assertEqual(out["status"], "ok")

    def test_dirty_vault_is_problem_then_sync_fixes_it(self):
        (self.vault / "note.md").write_text("changed\n")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("uncommitted", " ".join(out["problems"]))
        result = self.run_script("sync.py")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("changed", git(self.remote, "show", "main:note.md"))
        self.assertEqual(self.check()[0], 0)

    def test_no_timer_reports_exit_2(self):
        result = self.run_script("check.py", "--short")
        self.assertEqual(result.returncode, 2)
        self.assertIn("no check system", result.stdout)

    def test_merge_memory_keeps_both(self):
        source, target = self.base / "device", self.base / "shared"
        source.mkdir()
        target.mkdir()
        (source / "a.md").write_text("device")
        (source / "b.md").write_text("new")
        (target / "a.md").write_text("vault")
        result = self.run_script("merge_memory.py", str(source), str(target))
        self.assertIn("1 new, 1 conflicts", result.stdout)
        self.assertEqual((target / "a.md").read_text(), "vault")
        self.assertEqual(len(list(target.glob("a.device-*.md"))), 1)


if __name__ == "__main__":
    unittest.main()
