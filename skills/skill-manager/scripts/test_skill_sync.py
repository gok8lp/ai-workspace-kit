"""Tests for skill-sync: $CLAUDE_CONFIG_DIR targets and the "skipped:" report."""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "skill-sync"


class SkillSyncTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.home = root / "home"
        self.claude = root / "custom-claude-config"  # no ".claude" in the name on purpose
        self.vault = root / "vault"
        for name in ("plain-skill", "other-skill"):
            skill = self.vault / ".agents" / "skills" / name
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: x\n---\n", encoding="utf-8")
        self.claude.mkdir()
        (self.home / ".codex").mkdir(parents=True)
        (self.home / ".gemini").mkdir()  # Gemini present but ~/.gemini/config not set up

    def tearDown(self):
        self.tmp.cleanup()

    def run_sync(self, *args):
        env = dict(os.environ, HOME=str(self.home), CLAUDE_CONFIG_DIR=str(self.claude),
                   AI_KIT_VAULT=str(self.vault), SKILL_SYNC_TARGETS="")
        result = subprocess.run(["bash", str(SCRIPT), *args], capture_output=True, text=True, env=env, timeout=60)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_custom_claude_dir_gets_every_skill(self):
        self.assertIn(f"missing: {self.claude}/skills/other-skill", self.run_sync("--check"))
        self.run_sync()
        self.assertTrue((self.claude / "skills" / "other-skill").is_symlink())
        self.assertTrue((self.claude / "skills" / "plain-skill").is_symlink())
        self.assertTrue((self.home / ".codex" / "skills" / "other-skill").is_symlink())
        self.assertTrue((self.home / ".codex" / "skills" / "plain-skill").is_symlink())

    def test_missing_client_is_reported_in_both_modes(self):
        line = f"skipped: {self.home}/.gemini/config/skills (client not set up)"
        self.assertIn(line, self.run_sync("--check"))
        self.assertIn(line, self.run_sync())
        self.assertFalse((self.home / ".gemini" / "config").exists())
        self.assertTrue(self.run_sync("--check").strip().endswith("total missing: 0, broken: 0, indirect: 0"))


if __name__ == "__main__":
    unittest.main()
