import unittest

from helpers import TOOL, VaultCase

from cguard import check, config, tomlmini


class ClassifyTest(unittest.TestCase):
    def test_thresholds(self):
        self.assertEqual(check.classify(850, 1000, 0.85), 'ok')
        self.assertEqual(check.classify(851, 1000, 0.85), 'warn')
        self.assertEqual(check.classify(1000, 1000, 0.85), 'warn')
        self.assertEqual(check.classify(1001, 1000, 0.85), 'over')


class SimulateTest(unittest.TestCase):
    def test_everything_fits(self):
        sim = check.simulate([('Rules', 500), ('Profile', 2000)], 10000)
        self.assertIsNone(sim['cut_at'])
        self.assertEqual(sim['dropped_chars'], 0)

    def test_cut_at_first_file_that_does_not_fit(self):
        sim = check.simulate([('Rules', 600), ('Profile', 4000), ('Topics', 8000), ('Sessions', 3000)], 10000)
        self.assertEqual(sim['cut_at'], 'Topics')
        states = {r['name']: (r['state'], r['kept']) for r in sim['files']}
        self.assertEqual(states['Topics'], ('cut', 5400))
        self.assertEqual(states['Sessions'], ('dropped', 0))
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
    def test_finds_notes_and_flags_over(self):
        res = check.run(self.cfg, self.vault)
        self.assertTrue(res['notes_dir'].endswith('memory'))
        by = {f['name']: f for f in res['files']}
        self.assertEqual(by['Rules']['file'], 'Rules.md')
        self.assertEqual(by['Profile']['status'], 'ok')
        self.assertEqual(by['Sessions']['status'], 'over')
        self.assertEqual(by['Topics']['status'], 'over')
        self.assertEqual(res['exit_code'], 2)

    def test_ok_vault_exits_zero(self):
        self.write('Sessions.md', '# Sessions\n')
        self.write('Topics.md', '# Topics\n')
        res = check.run(self.cfg, self.vault)
        self.assertEqual((res['status'], res['exit_code']), ('ok', 0))
        self.assertIn('context: ', check.summary_line(res))

    def test_warn_band(self):
        self.write('Sessions.md', 'x' * 1400)  # 93% of 1500
        self.write('Topics.md', '# Topics\n')
        res = check.run(self.cfg, self.vault)
        self.assertEqual(res['exit_code'], 1)

    def test_missing_file_is_not_an_error(self):
        (self.comp / 'Log.md').unlink()
        res = check.run(self.cfg, self.vault)
        self.assertEqual(next(f for f in res['files'] if f['name'] == 'Log')['status'], 'missing')

    def test_instruction_files_and_render(self):
        rule = '- Always run the tests before you report the work as done.\n'
        (self.vault / 'AGENTS.md').write_text('# Agents\n' + rule, encoding='utf-8')
        (self.vault / 'CLAUDE.md').write_text(rule, encoding='utf-8')
        res = check.run(self.cfg, self.vault)
        self.assertEqual(len(res['instructions']['files']), 2)
        self.assertEqual(len(res['duplicates']), 1)
        self.assertIn('duplicate instruction lines: 1', check.render(res))

    def test_missing_notes_folder_needs_config(self):
        empty = self.tmp / 'empty-vault'
        empty.mkdir()
        with self.assertRaises(SystemExit):
            config.notes_dir(self.cfg, empty)

    def test_estimate_is_labelled(self):
        res = check.run(self.cfg, self.vault)
        self.assertEqual(res['opening_view']['source'], 'estimated')
        self.assertIn('VISIBLE is a guess', check.render(res))


if __name__ == '__main__':
    unittest.main()
