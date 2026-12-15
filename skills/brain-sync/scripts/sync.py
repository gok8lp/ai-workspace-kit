#!/usr/bin/env python3
"""brain-sync: commit local changes, rebase onto the remote, push. Run by the sync timer every few minutes.

Never blocks and never loses a change: an unfinished rebase or merge is aborted first, and on a
conflict the remote version wins while the local one is kept as a "*.conflict-<device>-<time>.*"
copy (check.py reports it until someone reviews it). Never force-pushes. Only one sync runs at a
time. When new commits arrive, the brain's search index is refreshed so new notes are found at once.
"""

import sys

import checks
import reconcile
from common import git, run, vault
from lock import single_instance

PUSH_TRIES = 3  # another device may push between our rebase and our push


def head():
    return git("rev-parse", "HEAD")[1]


def refresh_index():
    """Incremental `beyin.py sync` (about half a second) if the brain tool is in the vault."""
    tool = vault() / "beyin.py"
    if not tool.exists():
        return
    code, _ = run([sys.executable, str(tool), "--vault", str(vault()), "sync"], cwd=str(vault()), timeout=300)
    if code:
        reconcile.log(f"index refresh failed (code {code})")


def sync(remote, branch):
    reconcile.abort_unfinished()
    if not reconcile.commit_local():
        print("commit failed: set git user.name and user.email (see sync.log)")
        return 1
    before = head()
    for attempt in range(1, PUSH_TRIES + 1):
        code, _ = git("fetch", "-q", remote, f"+refs/heads/{branch}:refs/remotes/{remote}/{branch}", timeout=90)
        if code:
            reconcile.log("ERROR: fetch failed")
            return 1
        if not reconcile.rebase_onto(remote, branch):
            return 1
        _, ahead = git("rev-list", "--count", f"{remote}/{branch}..HEAD")
        if int(ahead or 0) == 0:
            break
        code, _ = git("push", "-q", remote, f"HEAD:{branch}", timeout=90)
        if code == 0:
            reconcile.log(f"pushed {head()[:7]}")
            break
        reconcile.log(f"push rejected (try {attempt})")
    else:
        reconcile.log(f"ERROR: push failed {PUSH_TRIES} times")
        return 1
    if head() != before:
        refresh_index()
    return 0


def main():
    if not (vault() / ".git").is_dir():
        print("the vault is not a git repository")
        return 1
    remote = checks.remote_name()
    if not remote:
        print("no git remote")
        return 1
    with single_instance("sync") as got_it:
        if not got_it:
            return 0  # another sync is running; it will pick up our changes
        return sync(remote, checks.branch_name())


if __name__ == "__main__":
    sys.exit(main())
