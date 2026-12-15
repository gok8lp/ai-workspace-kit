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
# Stands in for the user's systemd, so the tests never read the real timers.
FAKE_SYSTEMCTL = """#!/bin/sh
case "$*" in
  *list-unit-files*) for t in $FAKE_TIMERS; do echo "$t enabled enabled"; done ;;
  *show*) printf '%s\\n' "$FAKE_SHOW" ;;
esac
"""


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
        bin_dir = self.base / "bin"
        bin_dir.mkdir()
        (bin_dir / "systemctl").write_text(FAKE_SYSTEMCTL)
        (bin_dir / "systemctl").chmod(0o755)
        self.env = dict(os.environ, HOME=str(self.base / "home"), AI_KIT_VAULT=str(self.vault),
                        XDG_STATE_HOME=str(self.base / "state"), FAKE_TIMERS="", FAKE_SHOW="",
                        PATH=str(bin_dir) + os.pathsep + os.environ["PATH"])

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

    def test_dead_timer_is_problem(self):
        self.env["FAKE_TIMERS"] = "brain-sync-check.timer"
        self.env["FAKE_SHOW"] = ("Id=brain-sync-check.timer\nActiveState=active\n"
                                 "NextElapseUSecRealtime=\nNextElapseUSecMonotonic=infinity")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("dead (no next run): brain-sync-check.timer", " ".join(out["problems"]))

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


    # --- Two devices on one remote (ported from the 2026-12-14 hard test) ---

    def other_device(self):
        """A second clone of the remote, like a laptop next to a server."""
        other = self.base / "other"
        subprocess.run(["git", "clone", "-q", str(self.remote), str(other)], check=True)
        git(other, "config", "user.email", "test@example.invalid")
        git(other, "config", "user.name", "other")
        return other

    def push_from(self, clone, name, text):
        (clone / name).write_text(text, encoding="utf-8")
        git(clone, "add", "-A")
        git(clone, "commit", "-q", "-m", "other device")
        git(clone, "push", "-q", "origin", "main")

    def test_same_line_conflict_keeps_both_and_does_not_block(self):
        other = self.other_device()
        self.push_from(other, "note.md", "remote\n")
        (self.vault / "note.md").write_text("local\n")
        result = self.run_script("sync.py")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((self.vault / ".git" / "rebase-merge").exists())
        self.assertEqual(git(self.remote, "show", "main:note.md"), "remote\n")
        copies = [n for n in git(self.remote, "ls-tree", "--name-only", "main").split() if ".conflict-" in n]
        self.assertEqual(len(copies), 1, copies)
        self.assertEqual(git(self.remote, "show", f"main:{copies[0]}"), "local\n")
        code, out = self.check()
        self.assertEqual(code, 1)
        self.assertIn("conflicts: 1 to review", " ".join(out["problems"]))

    def test_different_lines_both_survive(self):
        (self.vault / "note.md").write_text("a\nb\nc\nd\ne\n")
        self.assertEqual(self.run_script("sync.py").returncode, 0)
        other = self.other_device()
        self.push_from(other, "note.md", "A\nb\nc\nd\ne\n")
        (self.vault / "note.md").write_text("a\nb\nc\nd\nE\n")
        self.assertEqual(self.run_script("sync.py").returncode, 0)
        self.assertEqual(git(self.remote, "show", "main:note.md"), "A\nb\nc\nd\nE\n")

    def test_unfinished_rebase_is_cleared(self):
        other = self.other_device()
        self.push_from(other, "note.md", "remote\n")
        (self.vault / "note.md").write_text("local\n")
        git(self.vault, "commit", "-qam", "local")
        git(self.vault, "fetch", "-q", "origin")
        subprocess.run(["git", "-C", str(self.vault), "rebase", "origin/main"], capture_output=True)
        self.assertTrue((self.vault / ".git" / "rebase-merge").exists())  # stuck, like after a crash
        result = self.run_script("sync.py")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertFalse((self.vault / ".git" / "rebase-merge").exists())
        problems = " ".join(self.check()[1]["problems"])
        self.assertNotIn("unfinished", problems)
        self.assertIn("conflicts: 1 to review", problems)
        self.assertEqual(git(self.vault, "rev-parse", "HEAD"), git(self.remote, "rev-parse", "main"))

    def test_unicode_name_and_delete_travel(self):
        name = "Çığ şölen 🔮 not.md"
        (self.vault / name).write_text("x\n", encoding="utf-8")
        self.assertEqual(self.run_script("sync.py").returncode, 0)
        self.assertIn(name, git(self.remote, "-c", "core.quotepath=off", "ls-tree", "--name-only", "main"))
        (self.vault / name).unlink()
        self.assertEqual(self.run_script("sync.py").returncode, 0)
        self.assertNotIn(name, git(self.remote, "-c", "core.quotepath=off", "ls-tree", "--name-only", "main"))

    def test_index_is_refreshed_when_commits_arrive(self):
        (self.vault / "beyin.py").write_text(
            "import pathlib, sys\npathlib.Path(sys.argv[2], 'refreshed').write_text('1')\n")
        (self.vault / ".gitignore").write_text("refreshed\n")
        self.assertEqual(self.run_script("sync.py").returncode, 0)
        self.assertFalse((self.vault / "refreshed").exists())  # nothing new arrived
        self.push_from(self.other_device(), "new.md", "new\n")
        self.assertEqual(self.run_script("sync.py").returncode, 0)
        self.assertTrue((self.vault / "refreshed").exists())

    def test_commit_failure_is_not_silent(self):
        (self.vault / "note.md").write_text("changed\n")
        git(self.vault, "config", "user.useConfigOnly", "true")
        git(self.vault, "config", "--unset", "user.email")
        self.env.update(GIT_CONFIG_GLOBAL=str(self.base / "none"), EMAIL="")
        result = self.run_script("sync.py")
        self.assertEqual(result.returncode, 1, result.stdout)
        self.assertIn("user.name", result.stdout)


if __name__ == "__main__":
    unittest.main()
