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
        for folder in ("memory", "knowledge"):
            for template in (KIT / "templates" / "vault" / folder).glob("*.md"):
                self.assertIn(f"created: {self.vault}/{folder}/{template.name}", first)
        self.assertIn("## Active Topics", (self.vault / "memory" / "Topics.md").read_text())
        self.assertTrue((self.vault / "reports").is_dir())
        # Device files never travel through git.
        self.assertIn(".claude/settings.local.json", (self.vault / ".gitignore").read_text())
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
        self.assertTrue((self.vault / "memory" / "Sessions.md").is_file())
        self.assertFalse((self.vault / ".gitignore").exists())  # created by the kit, only the kit's part

    def test_existing_notes_are_not_overwritten(self):
        (self.vault / "memory").mkdir(parents=True)
        (self.vault / "memory" / "Topics.md").write_text("my topics\n", encoding="utf-8")
        out = self.run_kit("install.sh", "--vault", str(self.vault), "--lang", "tr", *OFFLINE)
        self.assertIn(f"kept: {self.vault}/memory/Topics.md", out)
        self.assertEqual((self.vault / "memory" / "Topics.md").read_text(encoding="utf-8"), "my topics\n")
        self.assertIn("Oturumlar", (self.vault / "memory" / "Sessions.md").read_text(encoding="utf-8"))

    def test_dry_run_writes_nothing(self):
        self.run_kit("install.sh", "--vault", str(self.vault), "--dry-run", "--no-skills", "--no-mcp")
        self.assertFalse(self.vault.exists())
        self.assertEqual(list(self.home.iterdir()), [])
        self.assertEqual(list(self.claude.iterdir()), [])

    def test_hafiza_from_local_source(self):
        source = Path(self.tmp.name) / "lam"
        (source / "hafiza").mkdir(parents=True)
        for name in ("hafiza.py", "acilis.py", "baglam_bekci.py", "bitti_bildir.py"):
            (source / "hafiza" / name).write_text("print('ok')\n", encoding="utf-8")
        # A stand-in for layered-agent-memory's install.sh: same paths, no network.
        (source / "install.sh").write_text("""#!/bin/sh
set -eu
DEST="$HOME/.local/share/layered-agent-memory"
if [ "${1:-}" = --uninstall ]; then rm -rf "$DEST" "$HOME/.local/bin/hafiza"; exit 0; fi
mkdir -p "$DEST" "$HOME/.local/bin" "$HOME/.config/hafiza"
cp -R "$(dirname "$0")/hafiza" "$DEST/"
printf '#!/bin/sh\\nexit 0\\n' > "$HOME/.local/bin/hafiza"; chmod +x "$HOME/.local/bin/hafiza"
[ -f "$HOME/.config/hafiza/env" ] || printf 'HAFIZA_VAULT=%s\\n' "$2" > "$HOME/.config/hafiza/env"
""", encoding="utf-8")
        self.env["AI_KIT_HAFIZA_SRC"] = str(source)
        self.run_kit("install.sh", "--vault", str(self.vault), "--no-skills", "--no-mcp")
        conf = (self.home / ".config/hafiza/env").read_text(encoding="utf-8")
        self.assertIn("HAFIZA_MEMORY_DIR=memory", conf)
        settings = (self.claude / "settings.json").read_text(encoding="utf-8")
        for script in ("acilis.py --hook claude", "baglam_bekci.py", "bitti_bildir.py"):
            self.assertIn(f"layered-agent-memory/hafiza/{script}", settings)
        again = self.run_kit("install.sh", "--vault", str(self.vault), "--no-skills", "--no-mcp")
        self.assertIn("nothing to change", again)
        self.run_kit("uninstall.sh")
        self.assertFalse((self.home / ".local/share/layered-agent-memory").exists())
        self.assertFalse((self.claude / "settings.json").exists())
        self.assertTrue((self.home / ".config/hafiza/env").exists())  # hafiza's own settings stay

    def test_user_content_is_kept(self):
        (self.claude / "CLAUDE.md").write_text("my own rules\n", encoding="utf-8")
        self.run_kit("install.sh", "--vault", str(self.vault), *OFFLINE)
        preview = self.run_kit("uninstall.sh", "--dry-run")
        self.assertNotIn(f"{self.claude}/CLAUDE.md (created by install.sh", preview)
        self.run_kit("uninstall.sh")
        self.assertEqual((self.claude / "CLAUDE.md").read_text(encoding="utf-8"), "my own rules\n")


if __name__ == "__main__":
    unittest.main()
