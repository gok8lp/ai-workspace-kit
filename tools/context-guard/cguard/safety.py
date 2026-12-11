"""Backups, atomic writes, rollback and the no-line-lost check."""
import hashlib
import json
import os
import tempfile
import time
from collections import Counter
from pathlib import Path


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def atomic_write(path, text):
    """Write next to the target, fsync, then rename over it: readers see old or new, never half."""
    path = Path(path)
    data = text.encode('utf-8') if isinstance(text, str) else text
    mode = path.stat().st_mode & 0o777 if path.exists() else 0o644
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix=f'.{path.name}.', suffix='.cg-tmp')
    try:
        with os.fdopen(fd, 'wb') as fh:
            fh.write(data)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp, mode)
        os.replace(tmp, path)
    except BaseException:
        if os.path.exists(tmp):
            os.unlink(tmp)
        raise


def snapshot(folder):
    """{relative path: bytes} of every Markdown file under the companion folder (archive included)."""
    folder = Path(folder)
    return {str(p.relative_to(folder)): p.read_bytes()
            for p in sorted(folder.rglob('*.md')) if p.is_file() and '.cg-tmp' not in p.name}


def backup(folder, state, snap):
    """Copy the snapshot to <state>/backup-<ts>/ with a SHA-256 manifest, and verify the copy."""
    stamp = time.strftime('%Y%m%d-%H%M%S')
    target = Path(state) / f'backup-{stamp}'
    n = 1
    while target.exists():
        n += 1
        target = Path(state) / f'backup-{stamp}-{n}'
    (target / 'files').mkdir(parents=True)
    manifest = {'source': str(folder), 'created': stamp, 'files': {}}
    for rel, data in snap.items():
        dest = target / 'files' / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(data)
        if sha256(dest.read_bytes()) != sha256(data):
            raise OSError(f'backup copy of {rel} does not match')
        manifest['files'][rel] = sha256(data)
    (target / 'manifest.json').write_text(json.dumps(manifest, indent=1, ensure_ascii=False), encoding='utf-8')
    return target


def restore(folder, snap):
    """Put every file back as it was and remove Markdown files that did not exist before."""
    folder = Path(folder)
    for rel, data in snap.items():
        path = folder / rel
        if not path.exists() or path.read_bytes() != data:
            path.parent.mkdir(parents=True, exist_ok=True)
            atomic_write(path, data)
    for rel in snapshot(folder):
        if rel not in snap:
            (folder / rel).unlink()


def lost_lines(before, after):
    """Non-blank lines present before but missing after (counted, across all files)."""
    def count(snap):
        c = Counter()
        for data in snap.values():
            c.update(l.rstrip('\r') for l in data.decode('utf-8', 'replace').split('\n') if l.strip())
        return c
    b, a = count(before), count(after)
    return [line for line, n in b.items() if a[line] < n]
