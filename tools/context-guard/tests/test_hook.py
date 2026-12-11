import json
import os
import subprocess
import sys
import unittest

from helpers import TOOL, VaultCase

from cguard import hook


class HookTest(VaultCase):
    def stop(self, payload):
        return json.loads(hook.run(self.cfg, 'Stop', str(self.vault), stdin=json.dumps(payload)))

    def test_blocks_once_per_session(self):
        first = self.stop({'session_id': 's-1'})
        self.assertEqual(first['decision'], 'block')
        self.assertIn('context-guard fix', first['reason'])
        self.assertEqual(self.stop({'session_id': 's-1'}), {})
        self.assertEqual(self.stop({'session_id': 's-2'})['decision'], 'block')

    def test_no_block_when_stop_hook_active(self):
        self.assertEqual(self.stop({'session_id': 's-3', 'stop_hook_active': True}), {})

    def test_no_block_when_ok(self):
        self.write('Last-Session.md', '# L\n')
        self.write('Threads.md', '# T\n')
        self.assertEqual(self.stop({'session_id': 's-4'}), {})

    def test_session_start_one_line(self):
        out = hook.run(self.cfg, 'SessionStart', str(self.vault), stdin='{}')
        self.assertTrue(out.startswith('context: '))
        self.assertNotIn('\n', out)
        data = json.loads(hook.run(self.cfg, 'SessionStart', str(self.vault), fmt='json', stdin=''))
        self.assertEqual(data['hookSpecificOutput']['hookEventName'], 'SessionStart')

    def test_errors_never_break_the_session(self):
        out = hook.run(self.cfg, 'Stop', str(self.tmp / 'missing'), stdin='not json')
        self.assertEqual(out, '{}')

    def test_cli_end_to_end(self):
        env = dict(os.environ)
        cmd = [sys.executable, str(TOOL / 'context_guard.py'), 'hook', '--event', 'Stop', '--vault', str(self.vault)]
        run = lambda: subprocess.run(cmd, input='{"session_id": "cli"}', capture_output=True, text=True, env=env)
        self.assertEqual(json.loads(run().stdout)['decision'], 'block')
        self.assertEqual(json.loads(run().stdout), {})
        check = subprocess.run([sys.executable, str(TOOL / 'context_guard.py'), 'check', '--vault', str(self.vault)],
                               capture_output=True, text=True, env=env)
        self.assertEqual(check.returncode, 2)
        self.assertIn('result: OVER', check.stdout)


if __name__ == '__main__':
    unittest.main()
