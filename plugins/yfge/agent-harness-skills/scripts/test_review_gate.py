import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile
import unittest


GATE = Path(__file__).resolve().parents[1] / 'skills/review-loop/scripts/gate.py'
check = runpy.run_path(str(GATE))['check']


def review(n, status='fail', defect='D1'):
    rev = f'candidate-{n}'
    return dict(round=n, revision=rev, reviewer='peer', review_evidence=f'review-{n}',
                checks={'order': dict(status=status, revision=rev, evidence=f'test-{n}')},
                blockers={defect: 'unstable sort at line 14'} if status == 'fail' else {})


class GateTests(unittest.TestCase):
    def setUp(self):
        self.plan = dict(base='a', author='builder', mode='repair', criteria={'order': 'stable order'})

    def outcome(self, *rows):
        return check(self.plan, list(rows), rows[-1]['revision'])['decision']

    def test_repair(self):
        self.assertEqual(self.outcome(review(1)), 'continue')
        self.assertEqual(self.outcome(review(1), review(2, 'pass')), 'pass')

    def test_stall(self):
        self.assertEqual(self.outcome(review(1), review(2)), 'stalled')
        with self.assertRaises(ValueError):
            self.outcome(review(1), review(2), review(3, 'pass'))

    def test_limits(self):
        self.assertEqual(self.outcome(*(review(n, defect=str(n)) for n in range(1, 6))), 'budget')
        self.plan.update(limit=1)
        self.assertEqual(self.outcome(review(1)), 'budget')
        self.assertEqual(self.outcome(review(1, 'pass')), 'pass')
        self.plan.update(mode='read-only')
        self.assertEqual(self.outcome(review(1)), 'findings')

    def test_incomplete(self):
        for status in ['blocked', 'not-run']:
            self.assertEqual(self.outcome(review(1, status)), 'incomplete')
        self.assertEqual(self.outcome(dict(review(1, 'pass'), reviewer='builder')), 'incomplete')

    def test_invalid_records(self):
        for row in [review(1, 'skip'), review(1, defect='D1 '), dict(review(1), checks={}),
                    dict(review(1), blockers={}), dict(review(1), review_evidence='')]:
            with self.assertRaises(ValueError):
                self.outcome(row)
        with self.assertRaises(ValueError):
            check(self.plan, [review(1, 'pass')], 'changed')

    def test_recycled_evidence(self):
        for kind in ['snapshot', 'check', 'review', 'stale']:
            row = review(2, 'pass')
            if kind == 'snapshot':
                row['revision'] = row['checks']['order']['revision'] = 'candidate-1'
            elif kind == 'check':
                row['checks']['order']['evidence'] = 'test-1'
            elif kind == 'review':
                row['review_evidence'] = 'review-1'
            else:
                row['checks']['order']['revision'] = 'candidate-1'
            with self.assertRaises(ValueError):
                self.outcome(review(1), row)

    def test_cli_freeze(self):
        with tempfile.TemporaryDirectory() as tmp:
            plan, log = Path(tmp)/'plan', Path(tmp)/'log'
            plan.write_text(json.dumps(self.plan))
            log.write_text(json.dumps([review(1, 'pass')]))
            digest = hashlib.sha256(plan.read_bytes()).hexdigest()
            args = [sys.executable, str(GATE), str(plan), str(log), '--sha256', digest,
                    '--head', 'candidate-1']
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 0)
            plan.write_text(json.dumps(dict(self.plan, criteria={'order': 'any order'})))
            self.assertEqual(subprocess.run(args, capture_output=True).returncode, 2)
