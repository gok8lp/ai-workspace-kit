#!/usr/bin/env python3
"""brain-sync: commit local changes, pull --rebase, push. Run by the sync timer every few minutes.

Does nothing while a merge or rebase is unfinished. On a pull conflict it aborts the rebase and
exits with 1, so a person can look. It never force-pushes.
"""

import sys

import checks
from common import git, vault


def main():
    folder = vault() / ".git"
    if not folder.is_dir():
        print("the vault is not a git repository")
        return 1
    if any((folder / n).exists() for n in ("MERGE_HEAD", "rebase-merge", "rebase-apply", "index.lock")):
        return 0
    remote = checks.remote_name()
    if not remote:
        print("no git remote")
        return 1
    branch = checks.branch_name()
    _, dirty = git("status", "--porcelain")
    if dirty:
        git("add", "-A")
        git("commit", "-q", "-m", "brain-sync: automatic commit")
    code, _ = git("pull", "--rebase", "-q", remote, branch, timeout=90)
    if code:
        git("rebase", "--abort")
        print("pull conflict: fix it by hand (git status)")
        return 1
    code, _ = git("push", "-q", remote, f"HEAD:{branch}", timeout=90)
    return 0 if code == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
