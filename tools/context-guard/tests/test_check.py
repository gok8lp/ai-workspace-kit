import json
import unittest

from helpers import FIXTURES, TOOL, VaultCase, fake_beyin

from cguard import check, config, tomlmini


class ClassifyTest(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(check.classify(850, 1000, 0.85), 'ok')
        self.assertEqual(check.classify(851, 1000, 0.85), 'warn')
        self.assertEqual(check.classify(1000, 1000, 0.85), 'warn')
        self.assertEqual(check.classify(1001, 1000, 0.85), 'over')


class SimulateTest(unittest.TestCase):
    def test_everything_fits(self):
        sim = check.simulate([('Rules', 500), ('Core', 2000)], 10000)
        self.assertIsNone(sim['cut_at'])
        self.assertEqual(sim['dropped_chars'], 0)

    def test_cut_at_first_file_that_does_not_fit(self):
        sim = check.simulate([('Rules', 600), ('Core', 4000), ('Threads', 8000), ('Last-Session', 3000)], 10000)
        self.assertEqual(sim['cut_at'], 'Threads')
        states = {r['name']: (r['state'], r['kept']) for r in sim['files']}
        self.assertEqual(states['Threads'], ('cut', 5400))
        self.assertEqual(states['Last-Session'], ('dropped', 0))
        self.assertEqual(sim['dropped_chars'], 600 + 4000 + 8000 + 3000 - 10000)


class DuplicateTest(unittest.TestCase):
    def test_normalized_lines_across_files(self):
        a = '- **Speak English** in every reply to the user.\nonly here and long enough to count\n'
        b = '1. speak english in every reply to the user\n# short\n'
        dups = check.duplicates([('AGENTS.md', a), ('CLAUDE.md', b)], 24)
        self.assertEqual(len(dups), 1)
        self.assertEqual(dups[0]['files'], ['AGENTS.md', 'CLAUDE.md'])

    def test_same_file_repeats_are_not_cross_file_duplicates(self):
        text = 'the same rule repeated in one file\n' * 2
        self.assertEqual(check.duplicates([('AGENTS.md', text)], 10), [])


class TomlTest(unittest.TestCase):
    def test_fallback_parser_matches_tomllib(self):
        text = (TOOL / 'budgets.toml').read_text(encoding='utf-8')
        mine = tomlmini.loads(text)
        try:
            import tomllib
        except ModuleNotFoundError:
            self.skipTest('no tomllib on this Python')
        self.assertEqual(mine, tomllib.loads(text))


class CheckRunTest(VaultCase):
    def test_finds_companion_and_flags_over(self):
        res = check.run(self.cfg, self.vault)
        self.assertTrue(res['companion_dir'].endswith('My-Companion'))
        by = {f['name']: f for f in res['files']}
        self.assertEqual(by['Rules']['file'], 'Kurallar.md')
        self.assertEqual(by['Core']['status'], 'ok')
        self.assertEqual(by['Last-Session']['status'], 'over')
        self.assertEqual(by['Threads']['status'], 'over')
        self.assertEqual(res['exit_code'], 2)

    def test_ok_vault_exits_zero(self):
        self.write('Last-Session.md', '# Last session\n')
        self.write('Threads.md', '# Threads\n')
        res = check.run(self.cfg, self.vault)
        self.assertEqual((res['status'], res['exit_code']), ('ok', 0))
        self.assertIn('context: ', check.summary_line(res))

    def test_warn_band(self):
        self.write('Last-Session.md', 'x' * 1400)  # 93% of 1500
        self.write('Threads.md', '# Threads\n')
        res = check.run(self.cfg, self.vault)
        self.assertEqual(res['exit_code'], 1)

    def test_missing_file_is_not_an_error(self):
        (self.comp / 'Journal.md').unlink()
        res = check.run(self.cfg, self.vault)
        self.assertEqual(next(f for f in res['files'] if f['name'] == 'Journal')['status'], 'missing')

    def test_instruction_files_and_render(self):
        rule = '- Always run the tests before you report the work as done.\n'
        (self.vault / 'AGENTS.md').write_text('# Agents\n' + rule, encoding='utf-8')
        (self.vault / 'CLAUDE.md').write_text(rule, encoding='utf-8')
        res = check.run(self.cfg, self.vault)
        self.assertEqual(len(res['instructions']['files']), 2)
        self.assertEqual(len(res['duplicates']), 1)
        self.assertIn('duplicate instruction lines: 1', check.render(res))

    def test_several_companion_folders_need_config(self):
        (self.vault / 'Other-Companion').mkdir()
        with self.assertRaises(SystemExit):
            config.companion_dir(self.cfg, self.vault)


class BeyinOpeningTest(VaultCase):
    """With beyin.py in the vault, VISIBLE comes from `beyin.py doctor --json` (companion_opening)."""

    def setUp(self):
        super().setUp()
        self.calls = self.tmp / 'calls.txt'
        self.doctor = json.loads((FIXTURES / 'doctor-opening.json').read_text(encoding='utf-8'))

    def run_check(self, doctor):
        fake_beyin(self.vault, self.calls, doctor=doctor)
        return check.run(self.cfg, self.vault)

    def test_uses_doctor_shares_not_first_file_cut(self):
        res = self.run_check(self.doctor)
        self.assertIn('--vault', self.calls.read_text())
        self.assertTrue(self.calls.read_text().strip().endswith('doctor --json'))
        view = res['opening_view']
        self.assertEqual((view['source'], view['budget'], view['client_units']), ('beyin doctor', 9000, 9005))
        by = {r['name']: r for r in view['files']}
        self.assertEqual([r['name'] for r in view['files']], ['Rules', 'Core', 'Threads', 'Last-Session', 'Journal'])
        self.assertEqual((by['Core']['chars'], by['Core']['visible'], by['Core']['state']), (4298, 841, 'clipped'))
        self.assertEqual((by['Rules']['visible'], by['Rules']['state']), (381, 'full'))
        self.assertEqual((by['Last-Session']['visible'], by['Threads']['visible']), (1332, 3636))
        self.assertEqual((by['Journal']['visible'], by['Journal']['state']), (123, 'full'))
        self.assertEqual(view['hidden_chars'], (4298 - 841) + (3054 - 1332) + (7557 - 3636))
        self.assertTrue(view['units_over'])  # 9005 UTF-16 units > 9000
        self.assertEqual(res['exit_code'], 2)
        files = {f['name']: f for f in res['files']}
        self.assertEqual(files['Core']['visible'], 841)  # the VISIBLE column of the table
        text = check.render(res)
        self.assertIn('VISIBLE', text)
        self.assertIn('beyin doctor', text)
        self.assertIn('Core: 841/4298 shown (clipped)', text)
        self.assertIn('9005 utf-16 units, over its 9000 budget', text)
        self.assertIn('opening clips Core, Threads, Last-Session', check.summary_line(res))
        self.assertNotIn('estimated', check.summary_line(res))

    def test_units_over_budget_alone_is_a_warning(self):
        self.write('Core.md', '# Core\n')
        self.write('Last-Session.md', '# L\n')
        self.write('Threads.md', '# T\n')
        opening = self.doctor['companion_opening']
        for entry in opening['files'].values():
            entry.update(clipped=False, rendered_chars=entry['chars'])
        res = self.run_check(self.doctor)
        self.assertEqual(check.view_status(res['opening_view']), 'warn')
        self.assertEqual(res['exit_code'], 1)

    def test_only_journal_clipped_is_a_warning(self):
        view = check.view_from_beyin(self.cfg, {'budget': 9000, 'client_units': 10, 'files': {
            'Core.md': {'chars': 10, 'rendered_chars': 10, 'clipped': False},
            'Journal.md': {'chars': 900, 'rendered_chars': 100, 'clipped': True}}})
        self.assertEqual(check.view_status(view), 'warn')

    def test_falls_back_to_estimate_when_doctor_has_no_opening(self):
        for doctor in ({'status': 'ok'}, 'not json', {'companion_opening': {'status': 'context_off'}}):
            res = self.run_check(doctor)
            self.assertEqual(res['opening_view']['source'], 'estimated')
            self.assertIn('estimated', check.render(res))

    def test_new_vault_says_why_it_shows_an_estimate(self):
        # What upstream doctor prints on a brand-new vault (no runtime store before the first session).
        res = self.run_check({'status': 'ok', 'companion_opening': {'status': 'unavailable', 'error': 'ValueError'}})
        self.assertEqual(res['opening_view']['source'], 'estimated')
        self.assertIn('note: beyin doctor gave no opening measurement (new vault?); showing estimate',
                      check.render(res))
        res = self.run_check('not json')
        self.assertIn('note: beyin doctor gave no readable JSON; showing estimate', check.render(res))
        res = self.run_check(self.doctor)
        self.assertNotIn('note:', check.render(res))

    def test_no_beyin_means_estimate(self):
        res = check.run(self.cfg, self.vault)
        self.assertEqual(res['opening_view']['source'], 'estimated')
        self.assertIsNone(res['opening_view']['client_units'])
        self.assertNotIn('note:', check.render(res))  # no beyin.py: nothing to explain

    def test_use_doctor_false_skips_beyin(self):
        fake_beyin(self.vault, self.calls, doctor=self.doctor)
        self.cfg['beyin']['use_doctor'] = False
        res = check.run(self.cfg, self.vault)
        self.assertEqual(res['opening_view']['source'], 'estimated')
        self.assertFalse(self.calls.exists())


if __name__ == '__main__':
    unittest.main()
