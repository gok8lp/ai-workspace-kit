"""Is the check timer installed on this device?"""

import os
from pathlib import Path

from common import now, read_state, run

UNIT = "brain-sync-check.timer"
TASK = "brain-sync-check"
RECENT = 45 * 60


def installed():
    if os.name == "nt":
        code, _ = run(["schtasks", "/Query", "/TN", TASK], timeout=15)
        return code == 0
    if (Path.home() / ".config/systemd/user" / UNIT).is_file():
        code, _ = run(["systemctl", "--user", "is-active", UNIT], timeout=10)
        if code == 0:
            return True
    # No systemd (macOS with cron or launchd): a recent run by the timer is enough.
    state = read_state()
    return state.get("trigger") == "timer" and now() - state.get("last_check", 0) < RECENT
