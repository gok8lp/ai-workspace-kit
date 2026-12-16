"""brain-search: finds the user's notes, never the tool folders inside the vault; hafiza facts are optional."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "brain-search"


class FallbackSearchTest(unittest.TestCase):
    def setUp(self):
        self.vault = Path(tempfile.mkdtemp(prefix="brain-search-test-"))
        self.addCleanup(shutil.rmtree, self.vault)
        self.bin = Path(tempfile.mkdtemp(prefix="brain-search-bin-"))
        self.addCleanup(shutil.rmtree, self.bin)
        self.path = f"{self.bin}:/usr/bin:/bin"

    def note(self, rel):
        path = self.vault / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Note\nthe zanzibar plan\n", encoding="utf-8")

    def search(self, topic):
        env = dict(os.environ, AI_KIT_VAULT=str(self.vault), PATH=self.path)
        result = subprocess.run([sys.executable, str(SCRIPT), topic, "--limit", "50"],
                                capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_only_user_notes_are_found(self):
        self.note("knowledge/travel.md")
        self.note("projects/zanzibar.md")
        for folder in (".agents/skills/x", ".claude", ".codex", ".gemini", "_arsiv", "_archive", ".git", ".obsidian"):
            self.note(f"{folder}/hit.md")
        out = self.search("zanzibar")
        self.assertNotIn("hafiza facts", out)  # no hafiza in PATH
        self.assertIn("knowledge/travel.md", out)
        self.assertIn("projects/zanzibar.md", out)
        self.assertNotIn("hit.md", out)

    def fake_hafiza(self, body):
        tool = self.bin / "hafiza"
        tool.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
        tool.chmod(0o755)

    def test_hafiza_facts_are_added(self):
        self.note("knowledge/travel.md")
        self.fake_hafiza('echo "2026-01-01 zanzibar trip booked (source: reports/x.md)"')
        out = self.search("zanzibar")
        self.assertIn("knowledge/travel.md", out)
        self.assertIn("## hafiza facts", out)
        self.assertIn("zanzibar trip booked", out)

    def test_hafiza_failure_is_ignored(self):
        self.note("knowledge/travel.md")
        self.fake_hafiza("echo broken >&2; exit 3")
        out = self.search("zanzibar")
        self.assertIn("knowledge/travel.md", out)
        self.assertNotIn("hafiza", out)


if __name__ == "__main__":
    unittest.main()
