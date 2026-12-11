"""Tests for brain-maintenance. Run: python3 -m pytest scripts  (or python3 -m unittest discover scripts)."""

import importlib.machinery
import importlib.util
import os
import subprocess
import sys
import tempfile
import time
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
    for folder in ("knowledge", "tasks", "reports", "X-Companion"):
        (vault / folder).mkdir(parents=True)
    return vault


class BrainMaintenanceTest(unittest.TestCase):
    def test_stale_thread(self):
        vault = make_vault()
        (vault / "X-Companion/Threads.md").write_text("### Old work\nupdated 2020-01-01\n### New\n2999-01-01\n")
        out = bm.stale_threads(vault, date(2026, 1, 1))
        self.assertEqual(len(out), 1)
        self.assertIn("Old work", out[0])

    def test_no_companion(self):
        vault = make_vault()
        (vault / "X-Companion").rmdir()
        self.assertEqual(bm.stale_threads(vault, date.today()), [])

    def test_stale_open_task_only(self):
        vault = make_vault()
        old = time.time() - 30 * 86400
        for name, status in (("open", "active"), ("closed", "done")):
            path = vault / "tasks" / f"{name}.md"
            path.write_text(f"---\ntitle: {name} task\nstatus: {status}\n---\n")
            os.utime(path, (old, old))
        out = bm.stale_tasks(vault)
        self.assertEqual(out, ["open task: still valid, or done?"])

    def test_unindexed_reports(self):
        vault = make_vault()
        (vault / "reports/a.md").write_text("x")
        (vault / "reports/b.md").write_text("x")
        (vault / "knowledge/reports-index.md").write_text("- a.md: done\n")
        self.assertEqual(bm.unindexed_reports(vault / "reports", vault), ["b.md"])

    def test_doctor_missing(self):
        jobs, health = bm.doctor_items(None, None)
        self.assertEqual(jobs, [])
        self.assertIn("could not read", health[0])

    def test_dry_run_without_brain(self):
        vault = make_vault()
        (vault / "reports/r.md").write_text("x")
        result = subprocess.run([sys.executable, str(SCRIPT), "--dry-run", "--vault", str(vault)],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Report missing from the index: `r.md`", result.stdout)
        self.assertIn("lint: could not read", result.stdout)
        self.assertFalse((vault / bm.OUTPUT).exists())

    def test_write_mode(self):
        vault = make_vault()
        result = subprocess.run([sys.executable, str(SCRIPT), "--vault", str(vault), "--no-notify"],
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("# Brain maintenance", (vault / bm.OUTPUT).read_text())


if __name__ == "__main__":
    unittest.main()
