"""Behaviour tests for fleet.py. Run: python3 -m pytest scripts  (or python3 scripts/test_fleet.py)."""

import json
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

FLEET = Path(__file__).resolve().parent / "fleet.py"


def fleet(*args, timeout=30):
    return subprocess.run([sys.executable, str(FLEET), *args], capture_output=True, text=True, timeout=timeout)


class FleetTest(unittest.TestCase):
    def setUp(self):
        self.logs = Path(tempfile.mkdtemp()) / "fleet"

    def start(self, name, seconds, *command):
        return fleet("start", "--name", name, "--timeout", str(seconds), "--log-dir", str(self.logs),
                     "--", *command)

    def record(self, name):
        return json.loads((self.logs / f"{name}.json").read_text())

    def test_success_and_log(self):
        out = self.start("ok", 20, sys.executable, "-c", "print('hello')")
        self.assertEqual(out.returncode, 0, out.stderr)
        waited = fleet("wait", "--log-dir", str(self.logs))
        self.assertEqual(waited.returncode, 0, waited.stdout + waited.stderr)
        self.assertEqual(self.record("ok")["rc"], 0)
        self.assertIn("hello", (self.logs / "ok.log").read_text())

    def test_failure_code_kept(self):
        self.start("bad", 20, sys.executable, "-c", "raise SystemExit(3)")
        waited = fleet("wait", "--log-dir", str(self.logs))
        self.assertEqual(waited.returncode, 1)
        self.assertEqual(self.record("bad")["rc"], 3)

    def test_timeout(self):
        self.start("slow", 0.5, sys.executable, "-c", "import time; time.sleep(30)")
        fleet("wait", "--log-dir", str(self.logs))
        self.assertEqual(self.record("slow")["rc"], 124)

    def test_stop(self):
        self.start("long", 60, sys.executable, "-c", "import time; time.sleep(30)")
        time.sleep(0.3)
        out = fleet("stop", "--name", "long", "--log-dir", str(self.logs))
        self.assertEqual(out.returncode, 0, out.stderr)
        self.assertEqual(self.record("long")["rc"], 143)

    def test_duplicate_name_refused(self):
        self.start("dup", 20, sys.executable, "-c", "pass")
        again = self.start("dup", 20, sys.executable, "-c", "pass")
        self.assertEqual(again.returncode, 2)
        self.assertIn("already exists", again.stderr)
        fleet("wait", "--log-dir", str(self.logs))

    def test_bad_lane_name(self):
        out = self.start("../x", 5, "true")
        self.assertNotEqual(out.returncode, 0)

    def test_status_lists_lane(self):
        self.start("seen", 20, sys.executable, "-c", "pass")
        fleet("wait", "--log-dir", str(self.logs))
        out = fleet("status", "--log-dir", str(self.logs))
        self.assertIn("seen: finished (rc=0)", out.stdout)


if __name__ == "__main__":
    unittest.main()
