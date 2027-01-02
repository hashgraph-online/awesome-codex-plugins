"""Offline queue scenarios with isolated working state."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOL = Path(__file__).resolve().parents[1] / 'skills/work-state-and-delivery/scripts/batch.py'


def task(key, writes, depends=None):
    return dict(id=key, owner=key + '-owner', goal='Verify ' + key,
                depends=depends or [], writes=writes, checks=['order'])


class BatchTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.run_dir = self.root / 'run'
        self.now = datetime.now(timezone.utc)
        self.plan = dict(goal='Release review', base='b1', limit=7,
                         deadline=(self.now + timedelta(hours=2)).isoformat(),
                         tasks=[task('core', ['src/order']), task('ui', ['docs']),
                                task('overlap', ['src/order/driver']), task('export', [], ['core'])])
        self.heads = {}
        self.seq = {}
        self.flags = ['--base','b1','--heads','heads.json']

    def call(self, *args, rc=0):
        (self.root/'heads.json').write_text(json.dumps(self.heads))
        result = subprocess.run([sys.executable, str(TOOL), *args], cwd=self.root,
                                text=True, capture_output=True)
        self.assertEqual(rc, result.returncode, result.stdout + result.stderr)
        return result.stdout.strip()

    def init(self, rc=0):
        (self.root/'source.json').write_text(json.dumps(self.plan))
        digest = self.call('init', 'source.json', 'run', rc=rc)
        if not rc:
            self.assertEqual(digest, hashlib.sha256((self.run_dir/'plan.json').read_bytes()).hexdigest())
            self.flags += ['--sha256', digest]

    def send(self, action, key='core', rc=0, actor=None, **fields):
        row = dict(task=key, seq=self.seq.get(key, 1), action=action, actor=actor or key+'-owner', why='fixture',
                   evidence='record-'+key, **fields)
        (self.root/'event.json').write_text(json.dumps(row))
        text = self.call('record','run','event.json',*self.flags,rc=rc)
        if not rc:
            self.seq[key] = row['seq'] + 1
            return json.loads(text)

    def status(self, rc=0):
        text = self.call('status','run',*self.flags,rc=rc)
        if not rc:
            return json.loads(text)

    def finish(self, key='core'):
        rev = key+'-v1'
        self.send('submit', key, revision=rev)
        self.heads[key] = rev
        (self.run_dir/'proofs'/key).write_text('Order held at ' + rev)
        return self.send('verify',key,actor='peer',revision=rev,checks={'order':key})

    def test_parallel_split_and_resume(self):
        self.init()
        self.assertEqual(self.status()['next'], ['core','ui'])
        self.send('start')
        self.send('start','overlap',rc=2)
        self.send('start','export',rc=2)
        self.send('start','ui')
        self.send('note', decision='Keep earlier tie order')
        self.send('block','ui')
        summary = self.finish()
        self.assertEqual(summary['next'], ['overlap','export'])
        self.assertEqual(summary['blocked'], ['ui'])
        self.assertEqual(self.status(), summary)
        self.assertIn('Keep earlier tie order',self.call('status','run',*self.flags,'--handoff'))
        self.send('start','ui',rc=2)
        self.send('resume','ui',rc=2)
        (self.run_dir/'proofs/record-ui').write_text('workspace is clear')
        self.send('resume','ui')
        self.assertIn('ui',self.status()['next'])

    def test_handoff_requires_review_and_fresh_evidence(self):
        self.plan['tasks'] = self.plan['tasks'][:1]
        self.init()
        self.send('start')
        self.send('submit', revision='v2')
        review = dict(revision='v2', checks={'order':'r.log'})
        self.send('verify',actor='peer',rc=2,**review)
        self.heads['core'] = 'v2'
        self.send('verify',actor='peer',rc=2,**review)
        proof = self.run_dir/'proofs/r.log'
        proof.write_text('passed')
        self.send('verify',rc=2,**review)
        for fields in [dict(checks={}),dict(revision='v3'),dict(checks={'order':'../plan.json'})]:
            self.send('verify',actor='peer',rc=2,**(review | fields))
        outcome = self.send('verify',actor='peer',**review)
        self.assertEqual(outcome['decision'],'handoff')
        self.assertEqual(outcome['attempts'],1)
        self.assertIn('peer',self.call('status','run',*self.flags,'--handoff'))
        self.heads.clear()
        self.assertEqual(self.status()['decision'],'hold')
        self.heads['core'] = 'v3'
        self.assertEqual(self.status()['decision'],'hold')
        self.heads['core'] = 'v2'
        proof.write_text('replacement')
        self.assertEqual(self.status()['decision'],'hold')
        self.assertEqual(len((self.run_dir/'decisions.jsonl').read_text().splitlines()),3)

    def test_frozen_plan_and_stale_base(self):
        self.init()
        self.call('init','source.json','run',rc=2)
        self.flags[1] = 'b2'
        self.status(rc=2)
        self.flags[1] = 'b1'
        (self.run_dir/'plan.json').write_text('{}')
        self.status(rc=2)

    def test_attempt_budget_rejection_and_owner_locks(self):
        self.plan['limit'] = 1
        self.plan['tasks'][1]['owner']='core-owner'
        self.init()
        self.send('start',actor='somebody',rc=2)
        self.send('start')
        self.send('submit',revision='old')
        self.send('reject',actor='peer',revision='old')
        self.assertEqual(self.status()['decision'],'hold')
        self.send('start',rc=2)
        self.send('start','ui',actor='core-owner',rc=2)

    def test_reject_requires_new_revision(self):
        self.init()
        self.send('start')
        self.send('submit',revision='old')
        self.send('reject',actor='peer',revision='old')
        self.send('start')
        self.send('submit',revision='old',rc=2)
        self.send('submit',revision='new')

    def test_dangerous_or_incomplete_plans(self):
        for update in [dict(depends=['export']),dict(depends=['absent']),dict(writes=['../src']),
                       dict(writes=['/root']),dict(checks=[]),dict(owenr='typo'),dict(id='ui')]:
            old = self.plan['tasks'][0].copy()
            self.plan['tasks'][0].update(update)
            self.init(rc=2)
            self.plan['tasks'][0] = old
        self.plan['deadline'] = '2030-01-01'
        self.init(rc=2)

    def test_deadline(self):
        self.plan['deadline'] = (self.now-timedelta(minutes=1)).isoformat()
        self.init()
        self.assertEqual(self.status()['decision'],'hold')
        self.send('start',rc=2)

    def test_blocked_or_rejected_writes_remain_reserved(self):
        self.init()
        self.send('start')
        self.send('block')
        self.send('start','overlap',rc=2)
        (self.run_dir/'proofs/record-core').write_text('recovered')
        self.send('resume')
        self.send('start')
        self.send('submit',revision='v1')
        self.send('reject',revision='v1',actor='independent')
        self.send('start','overlap',rc=2)
        self.assertIn('core',self.status()['next'])
        self.send('start')

    def test_duplicate_or_truncated_events_and_changed_plan(self):
        self.init()
        self.send('start')
        first = (self.root/'event.json').read_bytes()
        self.send('submit',revision='r')
        self.send('reject',revision='r',actor='peer')
        (self.root/'event.json').write_bytes(first)
        self.call('record','run','event.json',*self.flags,rc=2)
        log = self.run_dir/'decisions.jsonl'
        raw = log.read_bytes()
        log.write_bytes(raw.rstrip())
        self.send('start',rc=2)
        log.write_bytes(raw)
        changed = (self.run_dir/'plan.json').read_bytes().replace(b'Release review',b'Different review')
        (self.run_dir/'plan.json').write_bytes(changed)
        self.flags[-1] = hashlib.sha256(changed).hexdigest()
        self.status(rc=2)

    def test_cross_task_evidence_reuse(self):
        self.init()
        self.send('start')
        self.finish()
        self.send('start','ui')
        self.send('submit','ui',revision='s2')
        self.heads['ui'] = 's2'
        self.send('verify','ui',actor='peer',revision='s2',checks={'order':'core'},rc=2)
        self.send('note','ui',actor='guest',decision='verify')
        output = self.call('status','run',*self.flags,'--handoff')
        self.assertIn('guest | note | verify',output)
        self.assertIn('submit | s2',output)

    def test_ancestor_aliases_and_same_owner(self):
        self.plan['tasks'][2]['writes'] = ['SRC/ORDER']
        self.plan['tasks'][1]['owner'] = 'CORE-owner'
        self.init()
        self.assertEqual(self.status()['next'], ['core'])
        self.send('start')
        self.send('start','overlap',rc=2)
        self.send('start','ui',actor='CORE-owner',rc=2)

    def test_retained_tip_detects_lost_tail(self):
        self.init()
        self.send('start')
        log = self.run_dir/'decisions.jsonl'
        prefix = log.read_bytes()
        tip = self.send('note', decision='Check large inputs separately')['tip']
        self.call('status','run',*self.flags,'--tip',tip)
        log.write_bytes(prefix)
        self.call('status','run',*self.flags,'--tip',tip,rc=2)

    def test_recovery_must_remain_available(self):
        self.init()
        self.send('start')
        self.send('block')
        receipt = self.run_dir/'proofs/record-core'
        receipt.write_text('restored original state')
        self.send('resume')
        receipt.unlink()
        self.send('start','overlap',rc=2)
        self.assertEqual(self.status()['decision'],'hold')

    def test_one_proof_per_check(self):
        self.plan['tasks'][0]['checks'].append('ties')
        self.init()
        self.send('start')
        self.send('submit',revision='a')
        self.heads['core'] = 'a'
        proof = self.run_dir/'proofs'
        (proof/'x').write_text('recorded order')
        for invalid in ('recorded order', '\u3000\n'):
            (proof/'y').write_text(invalid)
            self.send('verify',actor='peer',revision='a',checks={'order':'x','ties':'y'},rc=2)
        (proof/'y').write_text('ties preserved')
        self.send('verify',actor='peer',revision='a',checks={'order':'x','ties':'y'})
