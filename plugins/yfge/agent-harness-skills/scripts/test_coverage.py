"""Verify selection, invalidation and lost coverage against actual files."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / 'skills/validation-harness-design/scripts/coverage.py'


class CoverageTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.features = {}
        for name, deps in [('base', []), ('list', ['base']), ('sort', ['list']), ('save', [])]:
            self.features[name] = dict(sources=[name], driver=name+'.test', depends=deps,
                                       claim=name+' invariant', surface='command')
            for file in (name, name+'.test'):
                (self.root/file).write_text('initial')
        self.features['base']['depends'] = ['list']

    def call(self, status, *extra):
        (self.root/'map.json').write_text(json.dumps(self.features))
        run = subprocess.run([sys.executable, str(TOOL), 'map.json', '--root', '.', *extra],
                             cwd=self.root, capture_output=True, text=True)
        self.assertEqual(status, run.returncode, run.stderr+run.stdout)
        if status != 2:
            return json.loads(run.stdout)

    def test_cycle_and_multiple_hops(self):
        plan = self.call(0, '--changed', 'base')
        self.assertEqual(set(plan['affected']), {'base', 'list', 'sort'})
        self.assertEqual(plan['affected']['sort']['via'], ['base','list','sort'])
        self.assertEqual(plan['mode'], 'plan')
        self.assertEqual(set(self.call(0, '--changed', 'save.test')['affected']), {'save'})

    def test_missing_and_unknown(self):
        (self.root/'save.test').unlink()
        result = self.call(1, '--changed', 'other', '--changed', 'save')
        self.assertIn('other', result['unmapped'])
        self.assertIn('save.test', result['missing'])

    def test_drift_and_removed_feature(self):
        saved = self.call(0, '--all')
        (self.root/'last.json').write_text(json.dumps(saved))
        self.call(0, '--all', '--baseline', 'last.json')
        (self.root/'base.test').write_text('changed')
        del self.features['save']
        result = self.call(1, '--all', '--baseline', 'last.json')
        self.assertEqual(set(result['drift']), {'base','save'})
        self.assertEqual(result['recheck'], ['base','list','sort'])

    def test_bad_map_or_previous_inventory(self):
        self.call(2)
        self.call(2, '--changed', '../other')
        self.features['list']['depends'] = ['ghost']
        self.call(2, '--all')
        self.features['list']['depends'] = []
        self.call(2, '--all', '--baseline', 'map.json')
        self.features['save']['driver'] = '../test'
        self.call(2, '--all')

    def test_misspelled_dependency_cannot_silently_drop_a_consumer(self):
        self.features['sort']['depends_on'] = self.features['sort'].pop('depends')
        self.call(2, '--changed', 'list')
