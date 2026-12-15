"""Checks: each returns (ok: bool, detail: str)."""

import os
from pathlib import Path

from common import git, memory_dir, project_slug, run, vault, workspace


def remote_name():
    """$BRAIN_SYNC_REMOTE, otherwise 'origin', otherwise the first remote."""
    _, output = git("remote")
    names = output.split()
    wanted = os.environ.get("BRAIN_SYNC_REMOTE")
    if wanted:
        return wanted if wanted in names else None
    if "origin" in names:
        return "origin"
    return names[0] if names else None


def branch_name():
    """$BRAIN_SYNC_BRANCH, otherwise the current branch."""
    wanted = os.environ.get("BRAIN_SYNC_BRANCH")
    if wanted:
        return wanted
    code, output = git("rev-parse", "--abbrev-ref", "HEAD")
    return output if code == 0 and output and output != "HEAD" else "main"


def fetch_remote(remote, branch):
    """Fetch the remote branch; this is also the access check."""
    code, output = git("fetch", "-q", remote, f"+refs/heads/{branch}:refs/remotes/{remote}/{branch}", timeout=30)
    return code == 0, ("reachable" if code == 0 else f"not reachable (code {code}): {output[:80]}")


def unfinished_operation():
    folder = vault() / ".git"
    found = [n for n in ("MERGE_HEAD", "rebase-merge", "rebase-apply") if (folder / n).exists()]
    _, conflicts = git("diff", "--name-only", "--diff-filter=U")
    if conflicts:
        found.append("conflicted file: " + conflicts.splitlines()[0])
    return (not found), ("clean" if not found else "unfinished: " + ", ".join(found))


def conflict_copies():
    """Conflict copies left by sync.py wait for a person: compare, keep what matters, delete the copy."""
    _, output = git("ls-files", "-z")
    copies = [name for name in output.split("\0") if ".conflict-" in name.rsplit("/", 1)[-1]]
    if not copies:
        return True, "none"
    more = f" (+{len(copies) - 3} more)" if len(copies) > 3 else ""
    return False, f"{len(copies)} to review: " + ", ".join(copies[:3]) + more


def in_sync(remote, branch):
    """Is local HEAD equal to the remote? Any unpushed commits or uncommitted files?"""
    code1, ahead = git("rev-list", "--count", f"refs/remotes/{remote}/{branch}..HEAD")
    code2, behind = git("rev-list", "--count", f"HEAD..refs/remotes/{remote}/{branch}")
    _, dirty = git("status", "--porcelain")
    if code1 or code2:
        return False, "could not compare"
    parts = []
    if int(ahead or 0):
        parts.append(f"{ahead} unpushed commits")
    if int(behind or 0):
        parts.append(f"{behind} unpulled commits")
    if dirty:
        parts.append(f"{len(dirty.splitlines())} uncommitted files")
    return (not parts), ("in sync" if not parts else ", ".join(parts))


def dead_from_show(output):
    """Names of dead timers in `systemctl show -p Id -p ActiveState -p SubState -p NextElapse...` output.

    Dead = active, but neither a calendar nor a monotonic next run. A timer whose service is running
    right now (SubState=running) has no next run yet either; that is normal, not dead.
    Blocks are separated by a blank line.
    """
    empty = ("", "0", "n/a", "infinity")
    dead = []
    for block in output.strip().split("\n\n"):
        fields = dict(line.split("=", 1) for line in block.splitlines() if "=" in line)
        if fields.get("ActiveState") != "active" or fields.get("SubState") == "running":
            continue
        if (fields.get("NextElapseUSecRealtime", "") in empty
                and fields.get("NextElapseUSecMonotonic", "") in empty):
            dead.append(fields.get("Id", "?"))
    return dead


def dead_timers():
    """Is any brain-sync*.timer active but without a next run?"""
    code, output = run(["systemctl", "--user", "list-unit-files", "brain-sync*.timer", "--no-legend"], timeout=15)
    # Exit code 1 means no match or no systemd user manager; both mean nothing to check.
    names = [line.split()[0] for line in output.splitlines() if line.strip()] if code == 0 else []
    if not names:
        return True, "no brain-sync timers (skipped)"
    code, output = run(["systemctl", "--user", "show", *names, "-p", "Id", "-p", "ActiveState", "-p", "SubState",
                        "-p", "NextElapseUSecRealtime", "-p", "NextElapseUSecMonotonic"], timeout=15)
    if code != 0:
        return True, "could not read timer state (skipped)"
    dead = dead_from_show(output)
    if not dead:
        return True, "all alive"
    return False, "dead (no next run): " + ", ".join(dead) + "; run install-timer.sh again"


def memory_link():
    """Is the Claude Code memory folder of the workspace a link to the vault copy?"""
    projects = Path.home() / ".claude" / "projects"
    if not projects.is_dir():
        return True, "no Claude Code (skipped)"
    canonical = memory_dir()
    if not canonical.is_dir():
        return True, "no shared memory folder in the vault (skipped)"
    target = projects / project_slug(workspace()) / "memory"
    if not target.exists() and not target.is_symlink():
        return True, "no Claude memory for this project yet (skipped)"
    if target.resolve() == canonical.resolve():
        return True, "link ok"  # a Windows junction passes here too
    if target.is_symlink():
        return False, "link is broken or points elsewhere"
    return False, "memory is a real folder (not a link): not synced"
