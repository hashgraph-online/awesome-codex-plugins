import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / 'skills/repo-harness-assessment/scripts/skill_eval.py'
module = runpy.run_path(str(SCRIPT))
plan, score = module['plan'], module['score']


class SkillEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.directory = Path(self.tmp.name) / 'run'
        self.spec = dict(base='rev1', model='m1', budget='10k', min_gain_pp=25,
                         arms=dict(full='v1', domain='v2', minimal='v3'),
                         tasks={'sort': dict(prompt='Sort entries.', probes=['stable', 'order']),
                                'count': dict(prompt='Count entries.', probes=['count'], control=True)})
        self.digest = plan(self.spec, self.directory)
        self.record = json.loads((self.directory / 'plan.json').read_bytes())
        self.rows = []
        for key, (task, arm) in self.record['assignments'].items():
            outcomes = {k: k != 'stable' or arm == 'full' for k in self.spec['tasks'][task]['probes']}
            self.rows.append(dict(id=key, base='rev1', model='m1', budget='10k',
                                  snapshot=self.spec['arms'][arm], audit='clean',
                                  probes=outcomes, evidence='ref-' + key))

    def test_plan_blinds_prompts_and_balances_groups(self):
        prompts = list((self.directory / 'prompts').glob('*.json'))
        self.assertEqual(len(prompts), 18)
        for path in prompts:
            task, _ = self.record['assignments'][path.stem]
            self.assertEqual(json.loads(path.read_bytes()), dict(id=path.stem,
                             prompt=self.spec['tasks'][task]['prompt']))
        result = score(self.record, self.rows[::-1])
        self.assertEqual(result['decision'], 'gain')
        self.assertEqual(result['tasks']['sort']['domain']['median'], 50)
        self.assertEqual(result['tasks']['sort']['full']['passes']['stable'], 3)

    def test_no_recommendation_when_conditions_or_observations_are_missing(self):
        for changes in [dict(model='m2'), dict(base='rev2'), dict(budget='20k'), dict(snapshot='wrong'),
                        dict(audit='leak'), dict(audit=None), dict(probes={}), dict(probes={'count': 1})]:
            with self.subTest(changes=changes):
                rows = [dict(self.rows[0], **changes)] + self.rows[1:]
                self.assertEqual(score(self.record, rows)['decision'], 'incomplete')
        self.assertEqual(score(self.record, [])['decision'], 'incomplete')
        self.assertEqual(len(score(self.record, self.rows[1:])['gaps']), 1)

    def test_regression_in_control_overrides_gain(self):
        next(r for r in self.rows if r['snapshot'] == 'v1' and 'count' in r['probes'])['probes']['count'] = False
        result = score(self.record, self.rows)
        self.assertEqual(result['decision'], 'regression')
        self.assertIn(['count', 'domain', 'count'], result['regressions'])

    def test_overlap_or_small_gain_is_inconclusive(self):
        self.record['spec']['min_gain_pp'] = 60
        self.assertEqual(score(self.record, self.rows)['decision'], 'inconclusive')
        self.record['spec']['min_gain_pp'] = 25
        next(r for r in self.rows if r['snapshot'] == 'v2' and 'stable' in r['probes'])['probes']['stable'] = True
        self.assertEqual(score(self.record, self.rows)['decision'], 'inconclusive')

    def test_cost_summary_and_missing_observations(self):
        for row in self.rows:
            row['tokens'] = 123
        next(r for r in self.rows if r['snapshot'] == 'v1' and 'stable' in r['probes'])['seconds'] = 22.5
        summary = score(self.record, self.rows)['tasks']['sort']['full']['cost']
        self.assertEqual(summary['tokens'], dict(n=3, median=123, low=123, high=123))
        self.assertEqual(summary['seconds']['n'], 1)
        self.rows[1]['tokens'] = -1
        with self.assertRaises(ValueError):
            score(self.record, self.rows)

    def test_invalid_plan_and_duplicate_records(self):
        for changes in [dict(repeats=2), dict(min_gain_pp=True), dict(arms={}), dict(tasks={})]:
            with self.assertRaises(ValueError):
                plan(dict(self.spec, **changes), self.directory / 'bad')
        with self.assertRaises(FileExistsError):
            plan(self.spec, self.directory)
        with self.assertRaises(ValueError):
            score(self.record, self.rows + self.rows[:1])
        self.rows[0]['evidence'] = self.rows[1]['evidence']
        with self.assertRaises(ValueError):
            score(self.record, self.rows)

    def test_cli_exit_codes_and_frozen_plan(self):
        spec = self.directory / 'spec.json'
        spec.write_text(json.dumps(self.spec))
        result = subprocess.run([sys.executable, str(SCRIPT), 'plan', str(spec),
                                 str(self.directory / 'new')], capture_output=True, check=True)
        self.assertEqual(len(result.stdout.strip()), 64)
        frozen, rows = self.directory / 'plan.json', self.directory / 'results.json'
        command = [sys.executable, str(SCRIPT), 'score', str(frozen), str(rows), '--sha256', self.digest]
        rows.write_text(json.dumps(self.rows))
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 0)
        rows.write_text('[]')
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 1)
        rows.write_text('[{"id":"x","id":"y"}]')
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)
        frozen.write_text('{}')
        rows.write_text(json.dumps(self.rows))
        self.assertEqual(subprocess.run(command, capture_output=True).returncode, 2)


if __name__ == '__main__':
    unittest.main()
