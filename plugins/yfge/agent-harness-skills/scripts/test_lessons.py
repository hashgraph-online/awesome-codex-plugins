"""Exercise the offline lesson collector using only synthetic session records."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILLS = Path(__file__).resolve().parents[1] / 'skills'
TOOL = SKILLS / 'repo-harness-assessment/scripts/lessons.py'
BATCH = SKILLS / 'work-state-and-delivery/scripts/batch.py'


class LessonsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cases = [dict(source='case-' + k, scope='export-v2', topic='stable-sort',
                           outcome='support', evidence='private-marker-' + k) for k in ('1','2')]

    def call(self, *args, rc=0):
        path = self.root / 'selected.jsonl'
        path.write_text(''.join(json.dumps(case) + '\n' for case in self.cases))
        result = subprocess.run([sys.executable, TOOL, '--scope', 'export-v2', path, *args],
                                text=True, capture_output=True)
        self.assertEqual(result.returncode, rc, result.stdout + result.stderr)
        self.assertNotIn('private-marker', result.stdout + result.stderr)
        if not rc:
            return json.loads(result.stdout)['topics']

    def pin(self, status='approved', **edits):
        decision = dict(status=status)
        if status == 'approved':
            decision.update(candidate=self.call()['stable-sort']['candidate'],
                            reviewer='maintainer', expires='2099-01-01',
                            guidance='Preserve the original order of equal keys.')
        decision.update(edits)
        path = self.root / 'review.json'
        path.write_text(json.dumps(dict(scope='export-v2', topics={'stable-sort':decision})))
        return ['--review', path, '--sha256', hashlib.sha256(path.read_bytes()).hexdigest()]

    def test_repetition_requires_independent_incidents_and_evidence(self):
        first, second = self.cases
        for item in (first, dict(first, evidence='another'), dict(second, scope='export-v3'),
                     dict(second, evidence=first['evidence'].upper())):
            self.cases = [first, item]
            self.assertEqual(self.call()['stable-sort']['state'], 'observe')
        self.cases = [first, second]
        result = self.call()['stable-sort']
        self.assertEqual(result['state'], 'review')
        self.assertNotIn('guidance', result)
        self.assertEqual(len(result['origins']), 2)
        self.cases.reverse()
        self.assertEqual(result['candidate'], self.call()['stable-sort']['candidate'])

    def test_evidence_drift_and_counterexamples_suspend_approved_practice(self):
        flags = self.pin()
        active = self.call(*flags)['stable-sort']
        self.assertEqual(active['state'], 'active')
        self.assertIn('Preserve', active['guidance'])
        self.cases[0]['evidence'] = self.cases[0]['evidence'].upper()
        stale = self.call(*flags)['stable-sort']
        self.assertEqual(stale['state'], 'stale')
        self.assertNotIn('guidance', stale)
        self.cases.append(dict(self.cases[1], outcome='counterexample'))
        contested = self.call(*self.pin())['stable-sort']
        self.assertEqual(contested['state'], 'contested')
        self.assertNotIn('guidance', contested)

    def test_cross_scope_or_empty_collection(self):
        flags = self.pin()
        self.cases = [dict(item, scope='export-v3') for item in self.cases]
        self.call(rc=2)
        self.call('--scope', 'export-v3', *flags, rc=2)

    def test_expiry_revocation_and_review_digest(self):
        self.assertEqual(self.call(*self.pin(expires='2000-05-01'))['stable-sort']['state'], 'expired')
        flags = self.pin('revoked')
        self.assertEqual(self.call(*flags)['stable-sort']['state'], 'revoked')
        flags[1].write_text('{}')
        self.call(*flags, rc=2)
        self.call(*flags[:2], rc=2)

    def test_no_instruction_or_review_from_history(self):
        for patch in [dict(topic='private-marker @ run'), dict(status='approved'),
                      dict(evidence=' '), dict(outcome='approved')]:
            self.cases.append(dict(self.cases[0], **patch))
            self.call(rc=2)
            self.cases.pop()
        self.call('--journal', self.root / 'private-marker', '0'*64, '0'*64, rc=2)

    def test_collect_real_batch_notes_without_echoing_them(self):
        args = []
        for i in range(2):
            plan, event, run = (self.root / (k + str(i)) for k in ('plan','event','run'))
            deadline = datetime.now(timezone.utc) + timedelta(hours=1)
            task = dict(id='sort', goal='test', owner='one', depends=[], writes=[], checks=['order'])
            plan.write_text(json.dumps(dict(goal='test', base='v'+str(i), deadline=deadline.isoformat(),
                                            limit=1, tasks=[task])))
            batch = [sys.executable, BATCH]
            digest = subprocess.check_output([*batch, 'init', plan, run], text=True).strip()
            event.write_text(json.dumps(dict(task='sort', actor='one', action='note', seq=1,
                                             why='private-marker', decision='private-marker decision',
                                             evidence='proof-' + str(i))))
            report = json.loads(subprocess.check_output([*batch, 'record', run, event, '--sha256',
                                                        digest, '--base', 'v'+str(i)]))
            args.extend(['--journal', run / 'decisions.jsonl', digest, report['tip']])
        result = self.call(*args)
        notes = [row for key, row in result.items() if key.startswith('note-')]
        self.assertEqual([row['state'] for row in notes], ['review'])
        altered = list(args)
        altered[-2] = '0'*64
        self.call(*altered, rc=2)
        args[-3].write_text(args[-3].read_text().replace('private-marker', 'edited'))
        self.call(*args, rc=2)
