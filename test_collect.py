import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

CLI = Path(__file__).resolve().parent / 'plugins/move-to-master/skills/move-to-master/scripts/move_to_master.py'


class Evidence(unittest.TestCase):
    def command(self, *args):
        return subprocess.check_output(args, cwd=self.root, stderr=subprocess.PIPE, text=True).strip()

    def cli(self, *args):
        return self.command(sys.executable, CLI, *args)

    def commit(self, name, value):
        (self.root / name).write_text(value)
        self.command('git', 'add', '--', name)
        self.command('git', '-c', 'user.email=test@example.org', '-c', 'user.name=Test',
                     'commit', '-qm', 'fixture')
        return self.command('git', 'rev-parse', 'HEAD')

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.command('git', 'init', '-q')
        self.base = self.commit('a file', 'first')
        self.fix = self.commit('a file', 'second')
        self.command('git', 'checkout', '-qb', 'target', self.base)
        self.cli('init', 'demo')

    def collect(self, *opts):
        return json.loads(self.cli('collect', 'demo', '--before', self.base,
                                   '--after', self.fix, '--target', 'target', *opts))

    def test_target_drift(self):
        x = self.collect()
        self.assertEqual(x['skills'], ['differential-review'])
        self.assertFalse(x['comparisons']['BC']['cache_hit'])
        self.assertTrue(self.collect()['comparisons']['BA']['cache_hit'])
        self.commit('a file', 'third')
        y = self.collect()
        self.assertTrue(y['comparisons']['BC']['cache_hit'])
        self.assertFalse(y['comparisons']['BA']['cache_hit'])
        self.assertEqual(y['overlap'], ['a file'])
        self.assertIn('variant-analysis', y['skills'])

    def test_corruption_refresh_and_ledger(self):
        row = self.collect()['comparisons']['BC']
        Path(row['artifact']).write_text('{}')
        self.assertFalse(self.collect()['comparisons']['BC']['cache_hit'])
        self.assertFalse(self.collect('--refresh')['comparisons']['BC']['cache_hit'])
        self.assertEqual(json.loads(self.cli('ledger', 'demo', '--json')), [])
        self.assertEqual(json.loads(self.cli('resume', 'demo', '--json'))['verified'], 0)

    def test_phase(self):
        self.assertEqual(len(self.collect('--high-risk')['skills']), 2)
        with self.assertRaises(subprocess.CalledProcessError):
            self.collect('--phase', 'verify')
        with self.assertRaises(subprocess.CalledProcessError):
            self.collect('--after', '--help')
        args = ['--phase', 'verify', '--candidate', self.fix]
        self.assertEqual(self.collect(*args)['skills'], ['differential-review', 'post-patch-validation'])
        self.assertIn('regression-hunt', self.collect(*args, '--regression')['skills'])

    def test_configuration(self):
        self.fix = self.commit('config.json', '{}')
        self.assertIn('configuration path', self.collect()['escalation'])
