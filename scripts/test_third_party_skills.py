"""Tests for scripts/third-party-skills.sh: the exit code comes only from the failed count."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
SCRIPT = KIT / "scripts" / "third-party-skills.sh"
SOURCES = KIT / "skills" / "skill-manager" / "references" / "skill-sources.json"


def first_repo():
    return next(iter(json.loads(SOURCES.read_text(encoding="utf-8"))["repos"]))


class ThirdPartySkillsTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.fake_bin = self.root / "bin"
        self.fake_bin.mkdir()
        self.vault = self.root / "vault"

    def tearDown(self):
        self.tmp.cleanup()

    def fake(self, name, body):
        path = self.fake_bin / name
        path.write_text(f"#!/usr/bin/env bash\n{body}\n", encoding="utf-8")
        path.chmod(0o755)

    def run_script(self, *args):
        env = dict(os.environ, PATH=f"{self.fake_bin}:{os.environ['PATH']}", HOME=str(self.root))
        return subprocess.run(["bash", str(SCRIPT), "--vault", str(self.vault), *args],
                              capture_output=True, text=True, env=env, timeout=120)

    def test_cleanup_failure_is_only_a_warning(self):
        # rm fails every time (like "Directory not empty" on tmpfs): still exit 0 with 0 failed.
        self.fake("rm", 'echo "rm: cannot remove: Directory not empty" >&2; exit 1')
        result = self.run_script("--dry-run")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("failed 0", result.stdout)
        self.assertIn("warning: could not remove the temp folder", result.stderr)

    def test_failed_count_sets_exit_code(self):
        self.fake("git", "exit 1")  # every clone fails
        result = self.run_script("--only", first_repo())
        self.assertEqual(result.returncode, 1)
        self.assertIn("FAILED (clone)", result.stderr)
        self.assertRegex(result.stdout, r"failed [1-9][0-9]*$")


if __name__ == "__main__":
    unittest.main()
