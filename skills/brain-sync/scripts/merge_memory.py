"""Merge a device's old Claude memory folder into the vault copy (used by the setup scripts).

Usage: merge_memory.py <device-memory> <vault-memory>
A file missing in the vault is copied; an identical file is skipped; when contents differ the
vault file stays and the device file is added next to it as '<name>.device-<time><ext>'
(both are kept). Nothing is deleted.
"""

import shutil
import sys
import time
from pathlib import Path


def merge(source, target):
    source, target = Path(source), Path(target)
    stamp = time.strftime("%Y%m%d-%H%M%S")
    added = conflicts = 0
    for file in sorted(source.rglob("*")):
        if not file.is_file() or file.is_symlink():
            continue
        destination = target / file.relative_to(source)
        destination.parent.mkdir(parents=True, exist_ok=True)
        if not destination.exists():
            shutil.copy2(file, destination)
            added += 1
        elif destination.read_bytes() != file.read_bytes():
            shutil.copy2(file, destination.with_name(f"{destination.stem}.device-{stamp}{destination.suffix}"))
            conflicts += 1
    return added, conflicts


if __name__ == "__main__":
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    new, both = merge(*sys.argv[1:])
    print(f"memory merged: {new} new, {both} conflicts (both kept)")
