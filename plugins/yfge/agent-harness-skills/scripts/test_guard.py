"""Exercise the command on held-out inputs and counterexamples."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / 'skills/repo-contracts-and-boundaries/scripts/guard.py'


class GuardTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.examples = [
            dict(source='review-1', bad='return raw(x)', good='return public(x)'),
            dict(source='revert-2', bad='a = raw(y)', good='a = public(y)')]
        self.spec = dict(id='use-public', pattern='src/*.py', forbid='raw(',
                         hint='Use public()', examples=self.examples)
        (self.root / 'src').mkdir()

    def cli(self, expected, *args):
        (self.root / 'rule.json').write_text(json.dumps(self.spec))
        run = subprocess.run([sys.executable, str(TOOL), 'rule.json', *args],
                             cwd=self.root, text=True, capture_output=True)
        self.assertEqual(expected, run.returncode, run.stderr + run.stdout)
        return json.loads(run.stdout)

    def test_replay_and_detect_unseen_violation(self):
        self.assertEqual('calibrated', self.cli(0, 'replay')['status'])
        target = self.root / 'src/task.py'
        target.write_text('start()\nraw(z)\n')
        result = self.cli(1, 'check', 'src/task.py')
        self.assertEqual([dict(path='src/task.py', line=2)], result['violations'])
        self.assertEqual(self.spec['hint'], result['hint'])
        target.write_text('start()\npublic(z)\n')
        self.assertEqual('pass', self.cli(0, 'check', 'src/task.py')['status'])

    def test_first_occurrence_or_repeated_report_is_not_a_class(self):
        self.examples.pop()
        self.cli(2, 'replay')
        self.examples.append(self.examples[0])
        self.cli(2, 'replay')

    def test_replay_rejects_both_false_negatives_and_false_positives(self):
        self.examples[0]['bad'] = 'different(x)'
        self.cli(2, 'replay')
        self.examples[0]['bad'] = 'raw(x)'
        self.examples[1]['good'] = 'still_raw(x)'
        self.cli(2, 'replay')

    def test_require_and_fail_closed(self):
        del self.spec['forbid']
        self.spec['require'] = 'public('
        target = self.root / 'src/file.py'
        target.write_text('missing()')
        self.cli(1, 'check', 'src/file.py')
        target.write_text('public(v)')
        self.cli(0, 'check', 'src/file.py')
        self.cli(2, 'check', 'elsewhere.md')
        self.cli(2, 'check', 'src/missing.py')
        self.cli(2, 'check', '../src/file.py')
        (self.root / 'src/link.py').symlink_to(target)
        self.cli(2, 'check', 'src/link.py')
        self.spec['forbid'] = 'raw('
        self.cli(2, 'replay')

    def test_derive_single_common_bad_line_and_replay_it(self):
        del self.spec['forbid']
        for case in self.examples:
            case['bad'] = 'import legacy\n' + case['bad']
        output = self.cli(0, 'derive')
        self.assertEqual(output, dict(self.spec, forbid='import legacy'))
        self.spec = output
        self.cli(0, 'replay')
        del self.spec['forbid']
        self.spec['examples'][1]['good'] += '\nimport legacy'
        self.cli(2, 'derive')

    def test_derive_refuses_ambiguous_and_unrelated_violations(self):
        del self.spec['forbid']
        self.cli(2, 'derive')
        for case in self.examples:
            case['bad'] = 'import legacy\nimport older\n' + case['bad']
        self.cli(2, 'derive')
