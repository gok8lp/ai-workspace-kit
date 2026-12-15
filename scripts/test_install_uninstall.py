"""End-to-end: install.sh twice, uninstall.sh --dry-run, uninstall.sh in a temp HOME (no network).

Uses a custom $CLAUDE_CONFIG_DIR, so nothing outside the temp folder is touched.
"""

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

KIT = Path(__file__).resolve().parent.parent
OFFLINE = ["--no-brain", "--no-skills", "--no-mcp"]


class InstallUninstallTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        root = Path(self.tmp.name)
        self.home = root / "home"
        self.claude = root / "my-claude-config"
        self.vault = root / "vault"
        self.home.mkdir()
        self.claude.mkdir()
        self.env = {k: v for k, v in os.environ.items() if not k.startswith(("XDG_", "AI_KIT_", "SKILL_SYNC"))}
        self.env.update(HOME=str(self.home), CLAUDE_CONFIG_DIR=str(self.claude))

    def tearDown(self):
        self.tmp.cleanup()

    def run_kit(self, script, *args):
        result = subprocess.run(["bash", str(KIT / script), *args], capture_output=True, text=True,
                                env=self.env, timeout=300)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def test_round_trip(self):
        first = self.run_kit("install.sh", "--vault", str(self.vault), *OFFLINE)
        self.assertIn(f"created: {self.vault}/knowledge/", first)
        for template in (KIT / "templates" / "knowledge").glob("*.md"):
            self.assertIn(f"created: {self.vault}/knowledge/{template.name}", first)
        # Device files of the brain never travel through git.
        self.assertIn(".beyin-runtime.json", (self.vault / ".gitignore").read_text())
        # Kit skills (also brain-free ones) reach the custom Claude folder.
        self.assertTrue((self.claude / "skills" / "skill-manager").is_symlink())

        second = self.run_kit("install.sh", "--vault", str(self.vault), *OFFLINE)
        self.assertNotIn("created: ", second)
        self.assertIn(f"kept: {self.vault}/knowledge/", second)

        preview = self.run_kit("uninstall.sh", "--dry-run")
        lines = preview.splitlines()
        self.assertFalse([line for line in lines if line.startswith("removed")], preview)
        self.assertIn(f"would remove: {self.claude}/CLAUDE.md (created by install.sh", preview)
        self.assertNotIn("kept (has your content", preview)
        self.assertIn(f"find '{self.claude}/skills'", preview)
        self.assertTrue((self.claude / "CLAUDE.md").exists())

        done = self.run_kit("uninstall.sh")
        self.assertIn(f"removed: {self.claude}/CLAUDE.md", done)
        self.assertFalse((self.claude / "CLAUDE.md").exists())
        self.assertFalse((self.claude / "settings.json").exists())
        self.assertTrue((self.vault / "knowledge").is_dir())  # the vault stays
        self.assertFalse((self.vault / ".gitignore").exists())  # created by the kit, only the kit's part

    def test_user_content_is_kept(self):
        (self.claude / "CLAUDE.md").write_text("my own rules\n", encoding="utf-8")
        self.run_kit("install.sh", "--vault", str(self.vault), *OFFLINE)
        preview = self.run_kit("uninstall.sh", "--dry-run")
        self.assertNotIn(f"{self.claude}/CLAUDE.md (created by install.sh", preview)
        self.run_kit("uninstall.sh")
        self.assertEqual((self.claude / "CLAUDE.md").read_text(encoding="utf-8"), "my own rules\n")


if __name__ == "__main__":
    unittest.main()
