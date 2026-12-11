"""Dead timer detection and the shipped timer units.

Run: python3 -m unittest discover scripts
"""

import unittest
from pathlib import Path

from checks import dead_from_show

UNITS = Path(__file__).resolve().parents[1] / "units"
ALIVE = "Id=a.timer\nActiveState=active\nNextElapseUSecRealtime=Fri 2026-12-11 22:30:00 UTC\nNextElapseUSecMonotonic=infinity"
DEAD = "Id=b.timer\nActiveState=active\nNextElapseUSecRealtime=\nNextElapseUSecMonotonic=0"
STOPPED = "Id=c.timer\nActiveState=inactive\nNextElapseUSecRealtime=\nNextElapseUSecMonotonic=0"
MONOTONIC = "Id=d.timer\nActiveState=active\nNextElapseUSecRealtime=n/a\nNextElapseUSecMonotonic=5min"
# Real systemd 262 output: a timer while its service runs, and a timer that will never fire again.
RUNNING = "Id=e.timer\nActiveState=active\nSubState=running\nNextElapseUSecRealtime=\nNextElapseUSecMonotonic=infinity"
ELAPSED = "Id=f.timer\nActiveState=active\nSubState=elapsed\nNextElapseUSecRealtime=\nNextElapseUSecMonotonic=infinity"


class DeadTimers(unittest.TestCase):
    def test_active_without_next_run_is_dead(self):
        self.assertEqual(dead_from_show(f"{ALIVE}\n\n{DEAD}\n\n{STOPPED}"), ["b.timer"])

    def test_all_alive(self):
        self.assertEqual(dead_from_show(ALIVE), [])

    def test_monotonic_next_run_counts(self):
        self.assertEqual(dead_from_show(MONOTONIC), [])

    def test_running_service_is_not_dead(self):
        self.assertEqual(dead_from_show(f"{RUNNING}\n\n{ELAPSED}"), ["f.timer"])


class ShippedUnits(unittest.TestCase):
    def test_timers_are_clock_based(self):
        timers = sorted(UNITS.glob("*.timer"))
        self.assertEqual(len(timers), 2)
        for path in timers:
            lines = [line for line in path.read_text().splitlines() if not line.startswith("#")]
            keys = {line.split("=", 1)[0] for line in lines if "=" in line}
            with self.subTest(timer=path.name):
                self.assertTrue({"OnCalendar", "OnStartupSec", "Persistent"} <= keys, keys)
                self.assertFalse({"OnBootSec", "OnUnitActiveSec"} & keys, keys)


if __name__ == "__main__":
    unittest.main()
