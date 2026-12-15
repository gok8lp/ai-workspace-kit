"""Reconcile one vault copy with its remote without ever losing a change.

Used by sync.py. Steps: abort an unfinished rebase or merge, commit local changes, rebase onto the
remote branch. On a conflict the remote version of the file stays in place and the local version is
kept next to it as "<name>.conflict-<label>-<time>.<ext>", so nothing is lost and nothing blocks.
Ported from a server-side fix proven by a two-device conflict test suite (2026-12-14).
"""

import os
import socket
import subprocess
import time
from pathlib import Path

from common import config_value, git, state_path, vault

MAX_STEPS = 50  # a rebase that needs more steps than this is aborted


def label():
    """Short device name used in commit messages and conflict copies."""
    value = config_value("BRAIN_SYNC_LABEL") or socket.gethostname().split(".")[0] or "device"
    return "".join(c if c.isalnum() or c in "-_" else "-" for c in value)


def log(message):
    path = state_path().with_name("sync.log")
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(f"{time.strftime('%F %T')} | {label()} | {message}\n")


def rebase_running():
    folder = vault() / ".git"
    return (folder / "rebase-merge").exists() or (folder / "rebase-apply").exists()


def abort_unfinished():
    """A rebase or merge left behind by a crash would block every later sync."""
    if rebase_running():
        git("rebase", "--abort")
        log("unfinished rebase aborted")
    if (vault() / ".git" / "MERGE_HEAD").exists():
        git("merge", "--abort")
        log("unfinished merge aborted")


def commit_local():
    """False when there were changes but git could not commit them (most often: no user.name/email)."""
    _, dirty = git("status", "--porcelain")
    if not dirty:
        return True
    git("add", "-A")
    code, _ = git("commit", "-q", "-m", f"brain-sync ({label()}): {time.strftime('%F %T')}")
    if code:
        log("ERROR: commit failed; is git user.name and user.email set on this device?")
        return False
    return True


def copy_name(path, stamp):
    """notes/a.md -> notes/a.conflict-<label>-<stamp>.md"""
    p = Path(path)
    return str(p.with_name(f"{p.stem}.conflict-{label()}-{stamp}{p.suffix}"))


def conflicted_files():
    _, output = git("diff", "-z", "--name-only", "--diff-filter=U")
    return [name for name in output.split("\0") if name]


def keep_both(path, stamp):
    """During a rebase stage 2 is the remote (onto) side, stage 3 the replayed local commit."""
    root = vault()
    local = subprocess.run(["git", "show", f":3:{path}"], cwd=root, capture_output=True)  # bytes, exact
    if local.returncode == 0:
        copy = copy_name(path, stamp)
        (root / copy).write_bytes(local.stdout)
        git("add", "--", copy)
    code, _ = git("cat-file", "-e", f":2:{path}")
    if code == 0:
        git("checkout", "--ours", "--", path)
        git("add", "--", path)
    else:
        git("rm", "-q", "--cached", "--", path)
        (root / path).unlink(missing_ok=True)
    log(f"conflict: {path} -> remote version kept, local version in {copy_name(path, stamp)}")


def resolve_conflicts():
    """Walk the rebase to its end, keeping both sides of every conflict. False if it gave up."""
    stamp = time.strftime("%Y%m%d-%H%M%S")
    os.environ["GIT_EDITOR"] = "true"  # rebase --continue must not open an editor
    for _ in range(MAX_STEPS):
        if not rebase_running():
            return True
        for path in conflicted_files():
            keep_both(path, stamp)
        code, _ = git("rebase", "--continue")
        if code and not conflicted_files():
            git("rebase", "--skip")  # the change is already on the remote: an empty commit
    git("rebase", "--abort")
    log(f"ERROR: rebase did not finish in {MAX_STEPS} steps, aborted")
    return False


def rebase_onto(remote, branch):
    code, _ = git("rebase", "-q", f"{remote}/{branch}", timeout=90)
    return code == 0 or resolve_conflicts()
