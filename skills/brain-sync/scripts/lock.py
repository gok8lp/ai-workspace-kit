"""One running copy at a time, on Linux, macOS and Windows (stdlib only)."""

import os
import time
from contextlib import contextmanager

from common import state_path

WAIT_SECONDS = 60


def _try_lock(handle):
    try:
        if os.name == "nt":
            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(handle.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


@contextmanager
def single_instance(name, wait=WAIT_SECONDS):
    """Yield True once the lock is held, False if another copy kept it for `wait` seconds.

    The operating system drops the lock when the process dies, so a crash never leaves it stuck.
    """
    path = state_path().with_name(f"{name}.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "a+") as handle:
        deadline = time.monotonic() + wait
        got = _try_lock(handle)
        while not got and time.monotonic() < deadline:
            time.sleep(0.5)
            got = _try_lock(handle)
        yield got
