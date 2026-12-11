"""Temporary vault fixture shared by the tests. No real notes, no network."""
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

TOOL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TOOL))

from cguard import config  # noqa: E402


FIXTURES = Path(__file__).resolve().parent / 'fixtures'


def fake_beyin(vault, calls, doctor=None, compact_output=None):
    """A stand-in beyin.py: logs its arguments to `calls`, answers `doctor --json` with `doctor`
    (a dict, or raw text) and `companion-compact` with `compact_output`."""
    doctor_text = doctor if isinstance(doctor, str) else json.dumps(doctor or {'status': 'ok'})
    compact_text = json.dumps(compact_output or {'status': 'ok', 'files': {}})
    (vault / 'beyin.py').write_text(
        'import sys\n'
        f'open({str(calls)!r}, "a").write(" ".join(sys.argv[1:]) + "\\n")\n'
        f'print({doctor_text!r} if "doctor" in sys.argv else {compact_text!r})\n',
        encoding='utf-8')


def card(date, time_, words):
    return f'## {date} {time_} · test · abcd1234\n' + ('- ' + 'x' * 70 + '\n') * words + '\n'


LAST_SESSION = (
    '# Last session\n\n'
    + card('2026-12-10', '09:00', 4)
    + card('2026-12-09', '18:00', 4)
    + card('2026-11-30', '08:00', 4)
    + card('2026-11-20', '08:00', 4)
    + card('2026-11-10', '08:00', 4)
    + '## Older sessions\nSee the archive.\n'
)

THREADS = (
    '# Threads\n\n## Active Threads\n'
    '### Garden project\n'
    '- **Owner:** someone.\n'
    '- **Status (2026-12-10):** seeds planted ' + 'y' * 80 + '\n'
    '- **Status (2026-12-01):** soil bought ' + 'y' * 80 + '\n'
    '  continued detail line\n'
    '- **Durum (2026-11-15):** plan drawn ' + 'y' * 80 + '\n'
    '- **Next (2026-12-10):** water daily\n'
    '- **Sonraki adım (2026-11-15):** buy soil ' + 'y' * 60 + '\n'
    '- **Note:** undated line stays ' + 'z' * 60 + '\n'
    '- 2026-12-09: log three ' + 'l' * 60 + '\n'
    '- 2026-12-05: log two ' + 'l' * 60 + '\n'
    '- 2026-11-01: log one ' + 'l' * 60 + '\n'
    '### Old migration (Kapandı)\n'
    '- **Status (2026-11-02):** finished ' + 'm' * 200 + '\n'
    '### Server move\n'
    '- **Durum (2026-11-20):** BİTTİ, all moved ' + 's' * 200 + '\n'
    '### Reading list\n'
    '- **Status:** ongoing ' + 'r' * 100 + '\n'
    '```\n### not a heading inside a fence\n```\n'
    '## Closed Threads\n'
    '### Ancient thing\n'
    '- **Status (2026-10-01):** done ' + 'a' * 300 + '\n'
)


class VaultCase(unittest.TestCase):
    """Builds vault/My-Companion/ with notes, and isolates config + state in a temp dir."""

    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix='cg-test-'))
        self.vault = self.tmp / 'vault'
        self.comp = self.vault / 'My-Companion'
        self.comp.mkdir(parents=True)
        self.state = self.tmp / 'state'
        self._env = {k: os.environ.get(k) for k in ('CONTEXT_GUARD_STATE_DIR', 'CONTEXT_GUARD_CONFIG', 'HOME')}
        os.environ['CONTEXT_GUARD_STATE_DIR'] = str(self.state)
        os.environ['CONTEXT_GUARD_CONFIG'] = str(config.BUNDLED)
        os.environ['HOME'] = str(self.tmp / 'home')  # no global CLAUDE.md / memory from the real machine
        self.cfg = config.load()
        self.write('Kurallar.md', '# Rules\n' + 'r' * 300 + '\n')
        self.write('Core.md', '# Core\n' + 'c' * 1500 + '\n')
        self.write('Journal.md', '# Journal\n')
        self.write('Last-Session.md', LAST_SESSION)
        self.write('Threads.md', THREADS)

    def tearDown(self):
        for key, value in self._env.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value
        shutil.rmtree(self.tmp)

    def write(self, name, text):
        (self.comp / name).write_text(text, encoding='utf-8')

    def read(self, name):
        return (self.comp / name).read_text(encoding='utf-8')

    def tree(self):
        return {str(p.relative_to(self.comp)): p.read_bytes() for p in sorted(self.comp.rglob('*')) if p.is_file()}
