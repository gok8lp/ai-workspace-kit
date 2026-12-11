"""brain-search grep fallback: finds the user's notes, never the tool folders inside the vault."""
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

    def note(self, rel):
        path = self.vault / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("# Note\nthe zanzibar plan\n", encoding="utf-8")

    def search(self, topic):
        # No beyin.py in the vault, so the script always takes the grep fallback.
        env = dict(os.environ, AI_KIT_VAULT=str(self.vault))
        result = subprocess.run([sys.executable, str(SCRIPT), topic, "--limit", "50"],
                                capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def test_only_user_notes_are_found(self):
        self.note("knowledge/travel.md")
        self.note("projects/zanzibar.md")
        for folder in (".agents/skills/x", ".claude", ".codex", ".gemini", ".kiro", ".omp", ".pi",
                       ".opencode", "receipts", "_arsiv", "_archive", ".git", ".obsidian"):
            self.note(f"{folder}/hit.md")
        out = self.search("zanzibar")
        self.assertIn("fallback search", out)
        self.assertIn("knowledge/travel.md", out)
        self.assertIn("projects/zanzibar.md", out)
        self.assertNotIn("hit.md", out)


if __name__ == "__main__":
    unittest.main()
