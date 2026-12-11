"""Desktop notice for sync problems: notify-send (Linux), osascript (macOS), msg (Windows)."""

import os
import shutil

from common import run


def desktop(title, text):
    """Return (ok, channel). Never raises."""
    title, text = title[:120], text[:500]
    if os.name == "nt":
        if shutil.which("msg"):
            code, _ = run(["msg", "*", f"{title}: {text}"], timeout=10)
            return code == 0, "msg"
        return False, "no notifier on Windows"
    if shutil.which("notify-send"):
        code, _ = run(["notify-send", "-u", "critical", "-a", "brain-sync", title, text], timeout=10)
        return code == 0, "notify-send"
    if shutil.which("osascript"):
        # Pass text through argv, not inside the script, so quotes cannot break out.
        script = "on run argv\ndisplay notification (item 2 of argv) with title (item 1 of argv)\nend run"
        code, _ = run(["osascript", "-e", script, title, text], timeout=10)
        return code == 0, "osascript"
    return False, "no notifier"
