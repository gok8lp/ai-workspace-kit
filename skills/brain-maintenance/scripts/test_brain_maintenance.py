"""Tests for brain-maintenance. Run: python3 -m pytest scripts  (or python3 -m unittest discover scripts)."""

import importlib.machinery
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent / "brain-maintenance"
loader = importlib.machinery.SourceFileLoader("brain_maintenance", str(SCRIPT))
spec = importlib.util.spec_from_loader("brain_maintenance", loader)
bm = importlib.util.module_from_spec(spec)
loader.exec_module(bm)


def make_vault():
    vault = Path(tempfile.mkdtemp()) / "vault"
    for folder in ("knowledge", "reports", "memory"):
        (vault / folder).mkdir(parents=True)
    return vault


class BrainMaintenanceTest(unittest.TestCase):
    def setUp(self):
        self.bin = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.bin)
        self.env = dict(os.environ, PATH=f"{self.bin}:/usr/bin:/bin")

    def run_script(self, vault, *args):
        result = subprocess.run([sys.executable, str(SCRIPT), "--vault", str(vault), *args],
                                capture_output=True, text=True, timeout=30, env=self.env)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def fake_hafiza(self, body):
        tool = self.bin / "hafiza"
        tool.write_text("#!/bin/sh\n" + body + "\n", encoding="utf-8")
        tool.chmod(0o755)

    def test_stale_topic(self):
        vault = make_vault()
        (vault / "memory/Topics.md").write_text("## Active Topics\n### Old work\nupdated 2020-01-01\n### New\n2999-01-01\n")
        out = bm.stale_topics(vault, date(2026, 1, 1))
        self.assertEqual(len(out), 1)
        self.assertIn("Old work", out[0])

    def test_no_topics_file(self):
        self.assertEqual(bm.stale_topics(make_vault(), date.today()), [])

    def test_stale_open_task_only(self):
        vault = make_vault()
        (vault / bm.TASKS).write_text("- [ ] 2025-01-01 old open task\n- [x] 2025-01-01 closed task\n"
                                      "- [ ] 2025-12-30 new task\n")
        self.assertEqual(bm.stale_tasks(vault, date(2026, 1, 1)), ["old open task: still valid, or done?"])

    def test_unindexed_reports(self):
        vault = make_vault()
        (vault / "reports/a.md").write_text("x")
        (vault / "reports/b.md").write_text("x")
        (vault / "knowledge/reports-index.md").write_text("- a.md: done\n")
        self.assertEqual(bm.unindexed_reports(vault / "reports", vault), ["b.md"])

    def test_ram_items(self):
        jobs, health = bm.ram_items("Topics.md    1000/8000   (%12.5)\nSessions.md  2900/3000   (%96.7)\n")
        self.assertEqual(len(health), 2)
        self.assertEqual(jobs, ["Sessions.md is 97% full: run `hafiza ram --drain`"])

    def test_dry_run_without_hafiza(self):
        vault = make_vault()
        (vault / "reports/r.md").write_text("x")
        out = self.run_script(vault, "--dry-run")
        self.assertIn("Report missing from the index: `r.md`", out)
        self.assertIn("hafiza not installed", out)
        self.assertIn("Missing memory file: `memory/Topics.md`", out)
        self.assertFalse((vault / bm.OUTPUT).exists())

    def test_hafiza_checks(self):
        vault = make_vault()
        (vault / "knowledge/decisions.md").write_text("# Decisions\n")
        self.fake_hafiza('case "$1" in\n'
                         '  ram) echo "Sessions.md  2900/3000 (%96.7)";;\n'
                         '  sources) echo "Total 2 undated or unsourced lines.";;\n'
                         '  lessons) printf -- "- \\`a1\\` x\\n- \\`b2\\` y\\n";;\n'
                         'esac')
        out = self.run_script(vault, "--dry-run")
        self.assertIn("Sessions.md is 97% full", out)
        self.assertIn("- Undated or unsourced lines: 2", out)
        self.assertIn("2 lesson candidates", out)

    def test_hafiza_failure_degrades(self):
        vault = make_vault()
        self.fake_hafiza("exit 5")
        out = self.run_script(vault, "--dry-run")
        self.assertIn("hafiza ram: could not read", out)
        self.assertIn("hafiza lessons list: could not read", out)

    def test_write_mode(self):
        vault = make_vault()
        self.run_script(vault, "--no-notify")
        self.assertIn("# Brain maintenance", (vault / bm.OUTPUT).read_text())


if __name__ == "__main__":
    unittest.main()
