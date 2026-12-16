import json
import time
import unittest
from collections import Counter
from unittest import mock

from helpers import VaultCase

from cguard import compact, config, fix

GENERATED = '<!-- context-guard'


def nonblank(text):
    return Counter(l for l in text.split('\n') if l.strip() and not l.startswith(GENERATED))


class FixTest(VaultCase):
    def archive_text(self):
        folder = self.comp / 'Archive'
        return ''.join(p.read_text(encoding='utf-8') for p in sorted(folder.glob('*.md'))) if folder.exists() else ''

    def test_no_line_is_lost(self):
        before = nonblank(self.read('Sessions.md') + self.read('Topics.md'))
        report = fix.run(self.cfg, self.vault)
        self.assertIsNone(report['rolled_back'])
        after = nonblank(self.read('Sessions.md') + self.read('Topics.md'))
        archived = nonblank(self.archive_text())
        self.assertEqual(before, after + archived)  # every line: kept or archived, exactly once

    def test_sessions_keeps_newest_cards_in_budget(self):
        fix.run(self.cfg, self.vault)
        text = self.read('Sessions.md')
        self.assertLessEqual(len(text), 1500)
        self.assertIn('## 2026-12-10 09:00', text)
        self.assertIn('## Older sessions', text)  # non-card sections stay
        self.assertNotIn('## 2026-11-10', text)
        self.assertIn('## 2026-11-10', (self.comp / 'Archive' / 'Sessions-2026-11.md').read_text(encoding='utf-8'))

    def test_topics_rules(self):
        fix.run(self.cfg, self.vault)
        text = self.read('Topics.md')
        history = (self.comp / 'Archive' / f'Topics-{time.strftime("%Y-%m")}.md').read_text(encoding='utf-8')
        self.assertIn('Status (2026-12-10)', text)
        self.assertNotIn('Status (2026-12-01)', text)
        self.assertIn('  continued detail line', history)  # continuation moves with its entry
        self.assertIn('Next (2026-12-10)', text)
        self.assertNotIn('Sonraki adım (2026-11-15)', text)
        self.assertIn('undated line stays', text)
        self.assertIn('log three', text)
        self.assertIn('log two', text)
        self.assertNotIn('log one', text)
        for closed in ('Old migration', 'Server move', 'Ancient thing'):
            self.assertNotIn(closed, text)
            self.assertIn(closed, history)
        self.assertIn('### Reading list', text)
        self.assertIn('### not a heading inside a fence', text)
        self.assertIn('## Closed Topics', text)

    def test_idempotent(self):
        fix.run(self.cfg, self.vault)
        first = self.tree()
        report = fix.run(self.cfg, self.vault)
        self.assertEqual(self.tree(), first)
        self.assertFalse(any(f['changed'] for f in report['files']))

    def test_dry_run_writes_nothing(self):
        first = self.tree()
        report = fix.run(self.cfg, self.vault, dry_run=True)
        self.assertEqual(self.tree(), first)
        self.assertFalse(self.state.exists())  # not even a backup
        self.assertTrue(any(f['changed'] for f in report['files']))
        self.assertEqual(fix.exit_code(report), 0)

    def test_backup_has_manifest_with_hashes(self):
        report = fix.run(self.cfg, self.vault)
        manifest = json.loads((self.state / report['backup'].rsplit('/', 1)[-1] / 'manifest.json').read_text())
        self.assertIn('Sessions.md', manifest['files'])
        self.assertEqual(len(manifest['files']['Sessions.md']), 64)

    def test_profile_rules_log_untouched(self):
        self.write('Profile.md', '# Profile\n' + 'c' * 3000 + '\n')
        profile = self.read('Profile.md')
        report = fix.run(self.cfg, self.vault)
        self.assertEqual(self.read('Profile.md'), profile)
        self.assertIn('Profile', [f['name'] for f in report['manual']])

    def test_rolls_back_when_a_line_would_be_lost(self):
        first = self.tree()
        real = compact.sessions

        def lossy(*a, **kw):
            plan = real(*a, **kw)
            plan.archive = {k: '' for k in plan.archive}  # "forget" the moved text
            return plan

        with mock.patch.object(compact, 'sessions', lossy):
            report = fix.run(self.cfg, self.vault)
        self.assertIn('lost', report['rolled_back'])
        self.assertEqual(fix.exit_code(report), 3)
        self.assertEqual(self.tree(), first)  # new archive files removed too

    def test_within_budget_does_nothing(self):
        self.write('Sessions.md', '# Sessions\n' + '## 2026-12-10 09:00 · t\nshort\n')
        self.write('Topics.md', '# Topics\n### A\n- **Status (2026-12-01):** x\n- **Status (2026-11-01):** y\n')
        first = self.tree()
        fix.run(self.cfg, self.vault)
        self.assertEqual({k: v for k, v in self.tree().items()}, first)


class ArchiveFolderTest(VaultCase):
    """fix uses an archive folder that already exists (Arşiv, Archive, _arsiv ...) and its file names."""

    def test_existing_arsiv_folder_is_used(self):
        arsiv = self.comp / 'Arşiv'
        arsiv.mkdir()
        old = '## 2026-11-01 08:00 · earlier · 00000000\n- archived before\n'
        (arsiv / 'Sessions-2026-11.md').write_text(old, encoding='utf-8')
        report = fix.run(self.cfg, self.vault)
        self.assertIsNone(report['rolled_back'])
        self.assertEqual(report['archive_dir'], 'Arşiv')
        self.assertFalse((self.comp / 'Archive').exists())
        month = (arsiv / 'Sessions-2026-11.md').read_text(encoding='utf-8')
        self.assertTrue(month.startswith(old))  # appended, nothing overwritten
        self.assertIn('## 2026-11-10 08:00', month)
        self.assertTrue((arsiv / f'Topics-{time.strftime("%Y-%m")}.md').is_file())

    def test_candidate_match_ignores_case_and_unicode_form(self):
        folder = self.comp / '_ARSIV'
        folder.mkdir()
        self.assertEqual(config.archive_dir(self.cfg, self.comp), folder)
        decomposed = self.comp / 'Ars\u0327iv'  # "Arşiv" in NFD, as macOS may store it
        decomposed.mkdir()
        self.assertEqual(config.archive_dir(self.cfg, self.comp), decomposed)  # earlier in the candidate list

    def test_no_candidate_creates_archive(self):
        self.assertEqual(config.archive_dir(self.cfg, self.comp), self.comp / 'Archive')
        fix.run(self.cfg, self.vault)
        self.assertTrue((self.comp / 'Archive' / 'Sessions-2026-11.md').is_file())


class CompactUnitTest(unittest.TestCase):
    def test_single_huge_card_is_reported_not_moved(self):
        plan = compact.sessions('# L\n## 2026-12-10 10:00 · a\n' + 'x' * 3000 + '\n', 1500, 0.85)
        self.assertFalse(plan.changed)
        self.assertIn('by hand', plan.note)

    def test_turkish_markers_fold(self):
        self.assertEqual(compact.fold('KAPANDI'), compact.fold('kapandı'))
        self.assertEqual(compact.fold('BİTTİ'), 'bitti')


if __name__ == '__main__':
    unittest.main()
