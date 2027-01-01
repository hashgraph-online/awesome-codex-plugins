"""Use temporary fixture evidence to exercise both panel commands."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / 'skills/review-loop/scripts/panel.py'


class PanelTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.plan = dict(base='v0', candidates={'K': 'owner1', 'N': 'owner2'},
                         judges=['judge1', 'judge2'], hard=['order'], rubric=['clarity'])
        self.results = dict(base='v0', candidates={}, votes={})
        for k in ('K', 'N'):
            self.results['candidates'][k] = dict(revision='rev'+k, checks={'order': True}, evidence=k)
            for j in self.plan['judges']:
                self.results['votes'].setdefault(j, {})[k] = dict(
                    revision='rev'+k, scores={'clarity': 2 if k == 'K' else 1}, evidence=k+j)
                (self.root / (k+j)).write_text('review')
            (self.root / k).write_text('check')

    def cli(self, code, *, digest=None, head=None):
        raw = json.dumps(self.plan).encode()
        (self.root / 'plan').write_bytes(raw)
        (self.root / 'results').write_text(json.dumps(self.results))
        args = ['interrogate' if head else 'arena', 'plan', 'results',
                '--sha256', digest or hashlib.sha256(raw).hexdigest()]
        if head:
            args += ['--head', head]
        p = subprocess.run([sys.executable, str(TOOL), *args], cwd=self.root,
                           capture_output=True, text=True)
        self.assertEqual(p.returncode, code, p.stderr+p.stdout)
        return json.loads(p.stdout)

    def test_blind_brief_with_reversed_order(self):
        raw = json.dumps(self.plan).encode()
        (self.root / 'plan').write_bytes(raw)
        cmd = [sys.executable, str(TOOL), 'brief', 'plan', '--sha256', hashlib.sha256(raw).hexdigest()]
        brief = json.loads(subprocess.check_output(cmd, cwd=self.root))
        self.assertEqual(brief, dict(order=['K','N'], reverse_order=['N','K'],
                                    hard=['order'], rubric=['clarity']))

    def test_hard_failure_cannot_win(self):
        self.assertEqual(self.cli(0)['selected'], 'K')
        self.results['candidates']['K']['checks']['order'] = False
        self.assertEqual(self.cli(0)['selected'], 'N')
        self.results['candidates']['N']['checks']['order'] = False
        self.assertEqual(self.cli(1)['decision'], 'no-eligible-candidate')

    def test_tie_then_disagreement(self):
        scores = self.results['votes']['judge1']['K']['scores']
        scores['clarity'] = 1
        self.assertEqual(self.cli(1)['decision'], 'tie')
        scores['clarity'] = 0
        self.assertEqual(self.cli(1)['decision'], 'disagreement')

    def test_missing_votes_and_dropout(self):
        del self.results['votes']['judge1']['N']
        self.assertEqual(self.cli(1)['decision'], 'incomplete')
        del self.results['candidates']['K']
        self.assertEqual(self.cli(1)['decision'], 'incomplete')

    def test_tampering_self_review_and_stale_inputs(self):
        self.cli(2, digest='0'*64)
        self.plan['candidates']['N'] = 'judge2'
        self.cli(2)
        self.plan['candidates']['N'] = 'owner2'
        self.results['votes']['judge1']['N']['revision'] = 'earlier'
        self.cli(2)
        self.results['votes']['judge1']['N']['revision'] = 'revN'
        self.results['votes']['judge1']['N']['scores']['clarity'] = True
        self.cli(2)

    def test_case_or_normalization_does_not_create_independence(self):
        for alias in ('JUDGE2', 'ｊｕｄｇｅ２', 'OWNER1'):
            self.plan['candidates']['N'] = alias
            self.cli(2)
        self.plan['candidates']['N'] = 'owner2'
        self.plan['judges'][1] = 'JUDGE1'
        self.results['votes']['JUDGE1'] = self.results['votes'].pop('judge2')
        self.cli(2)
        finding = self.challenge()
        for alias in ('ONE', 'ＷＲＩＴＥＲ'):
            finding['replay']['by'] = alias
            self.cli(2, head='v1')
        finding['replay']['by'] = 'peer'
        self.plan['reviewers'][1] = 'ONE'
        self.results['reports']['ONE'] = self.results['reports'].pop('two')
        self.cli(2, head='v1')

    def test_blank_evidence_is_never_coverage(self):
        self.challenge()
        for report in self.results['reports'].values():
            report['findings'].clear()
        (self.root / 'two').write_text('  \n\t\u3000 ')
        self.cli(2, head='v1')

    def test_replay_requires_both_pinned_revisions(self):
        replay = self.challenge()['replay']
        for k in ('base_revision', 'head_revision'):
            original = replay.pop(k)
            self.cli(2, head='v1')
            replay[k] = 'different'
            self.cli(2, head='v1')
            replay[k] = original

    def test_invalid_evidence(self):
        for path in ('results', 'plan', '../outside', 'missing', 'Kjudge1'):
            with self.subTest(path=path):
                self.results['candidates']['N']['evidence'] = path
                self.cli(2)

    def challenge(self):
        self.plan = dict(base='v0', head='v1', author='writer', reviewers=['one', 'two'],
                         checks={'order': 'a,b'})
        self.results = dict(base='v0', head='v1', reports={})
        for name in self.plan['reviewers']:
            for suffix in ('', '-run', '-rerun'):
                (self.root / (name+suffix)).write_text('fixture')
            finding = dict(root='unstable', check='order', command='sort records',
                           expected='a,b', actual='b,a', evidence=name+'-run',
                           replay=dict(by='peer', base_revision='v0', head_revision='v1',
                                       base='a,b', head='b,a', evidence=name+'-rerun'))
            self.results['reports'][name] = dict(evidence=name, head='v1', status='complete', checked=['order'], findings=[finding])
        return self.results['reports']['one']['findings'][0]

    def test_independent_replay_and_root_cause(self):
        self.challenge()
        report = self.cli(1, head='v1')
        self.assertEqual(report['decision'], 'findings')
        self.assertEqual(set(report['confirmed']['unstable']), {'one', 'two'})
        self.cli(2, head='v2')

    def test_inconclusive_preexisting_and_unreproduced(self):
        finding = self.challenge()
        self.results['reports']['two']['findings'].clear()
        replay = finding.pop('replay')
        self.assertEqual(self.cli(1, head='v1')['unresolved'][0]['reason'], 'unverified')
        finding['replay'] = replay
        replay['head'] = 'a,b'
        self.assertEqual(self.cli(1, head='v1')['unresolved'][0]['reason'], 'not-reproduced')
        replay['head'] = replay['base'] = 'b,a'
        self.assertEqual(self.cli(1, head='v1')['unresolved'][0]['reason'], 'baseline-failure')
        replay['by'] = 'writer'
        self.cli(2, head='v1')
        replay['by'] = 'one'
        self.cli(2, head='v1')

    def test_changed_expectation_and_stale_review(self):
        finding = self.challenge()
        finding['expected'] = 'changed'
        self.cli(2, head='v1')
        finding['expected'] = 'a,b'
        self.results['reports']['two']['head'] = 'v0'
        self.cli(2, head='v1')

    def test_empty_reviews_still_need_evidence(self):
        self.challenge()
        for report in self.results['reports'].values():
            report['findings'].clear()
        self.assertEqual(self.cli(0, head='v1')['decision'], 'no-verified-findings')
        self.results['reports']['two']['status'] = 'blocked'
        self.assertEqual(self.cli(1, head='v1')['decision'], 'incomplete')
        del self.results['reports']['two']
        self.assertEqual(self.cli(1, head='v1')['decision'], 'incomplete')


if __name__ == '__main__':
    unittest.main()
