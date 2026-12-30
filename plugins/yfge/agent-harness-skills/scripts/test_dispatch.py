"""Exercise both entrypoints against a real journal and disposable bare repository."""
from datetime import datetime, timedelta, timezone
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[1] / 'skills/work-state-and-delivery/scripts'


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class Harness(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.deadline = (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat()
        tasks = [dict(id=k, goal=k, owner=k+'-owner', checks=['behavior'], depends=[], writes=[])
                 for k in ['general', 'special']]
        self.plan = dict(goal='Verify candidate', base='basis', tasks=tasks,
                         deadline=self.deadline, limit=5)
        self.sha = self.cmd('batch', 'init', self.write('plan', self.plan), 'run')
        self.policy = dict(plan=self.sha, budget=10, merge=None, models={
            'a': dict(provides=['read','isolate'], cap=4),
            'b': dict(provides=['read'], cap=3)},
            tasks={'general':dict(pool=['a','b'], needs=['read']),
                   'special':dict(pool=['a','b'], needs=['read','isolate'])})
        self.live = dict(tip=self.sha, expires=self.deadline, slots={'a':1,'b':2}, usage=[])
        self.seq = dict.fromkeys(self.policy['tasks'], 1)
        self.heads = {}

    def write(self, filename, data):
        path = self.root/filename
        path.write_text(json.dumps(data))
        return path

    def cmd(self, tool, *args, rc=0):
        p = subprocess.run([sys.executable, TOOLS/(tool+'.py'), *args],
                           text=True, capture_output=True, cwd=self.root)
        self.assertEqual(p.returncode, rc, p.stdout+p.stderr)
        return p.stdout.strip()

    def record(self, task, action, **data):
        event = dict(task=task, action=action, why='exercise', evidence='receipt',
                     seq=self.seq[task], actor='peer' if action in ('verify','reject') else task+'-owner',
                     **data)
        out = json.loads(self.cmd('batch','record','run', self.write('event',event),
                                  '--sha256',self.sha,'--base','basis','--tip',self.live['tip'],
                                  '--heads',self.write('heads',self.heads)))
        self.live['tip'] = out['tip']
        self.seq = out['next_seq']
        return event['seq']

    def start(self, key, model, units):
        seq = self.record(key,'start')
        self.live['usage'].append(dict(task=key, seq=seq, model=model, units=units))

    def finish(self, key, rev):
        self.record(key,'submit',revision=rev)
        self.heads[key] = rev
        (self.root/'run/proofs'/key).write_text(key+' passed on '+rev)
        self.record(key,'verify',revision=rev,checks={'behavior':key})

    def invoke(self, tool='dispatch', *args, rc=0, policy_pin=None, live_pin=None):
        policy = self.write('policy',self.policy)
        self.live['policy'] = digest(policy)
        live = self.write('live',self.live)
        return json.loads(self.cmd(tool, 'run', policy, live,
                                   '--policy-sha256',policy_pin or digest(policy),
                                   '--live-sha256',live_pin or digest(live),
                                   '--base','basis','--heads',self.write('heads',self.heads),*args,rc=rc))


class AssignmentTests(Harness):
    def test_fallback_and_capacity(self):
        self.assertEqual(self.invoke()['assignments'], {'general':'b','special':'a'})
        self.live['slots']['b'] = 0
        self.assertEqual(self.invoke()['assignments'], {'special':'a'})
        self.policy['tasks']['general']['pool'] = ['b']
        self.live['slots']['a'] = 2
        self.assertNotIn('general',self.invoke()['assignments'])
        self.live['slots']['a'] = 0
        self.assertEqual(self.invoke(rc=1)['decision'],'hold')

    def test_retry_and_unsettled_cost(self):
        self.start('general','b',1)
        self.assertEqual(self.invoke()['used'],3)
        self.record('general','submit',revision='bad')
        self.record('general','reject',revision='bad')
        self.live['usage'][0]['units'] = None
        self.assertEqual(self.invoke()['used'],3)
        self.live['usage'][0]['units'] = 2
        self.live['slots']['a'] = 2
        self.assertEqual(self.invoke()['assignments']['general'],'a')
        self.policy['budget'] = 6
        self.assertEqual(self.invoke()['assignments'],{'special':'a'})
        self.policy['budget'] = 2
        self.invoke(rc=1)


    def test_charges_for_prior_attempt_are_settled(self):
        self.start('general','b',1)
        self.record('general','submit',revision='bad')
        self.record('general','reject',revision='bad')
        self.policy['budget'] = 9
        self.start('general','a',None)
        result = self.invoke()
        self.assertEqual(result['used'], 5)
        self.assertEqual(result['assignments'], {'special':'a'})

    def test_unscheduled_work_does_not_take_attempts_or_paths(self):
        for task in self.plan['tasks']:
            task['writes'] = ['shared']
        self.plan['limit'] = 1
        (self.root/'run').rename(self.root/'unused')
        self.sha = self.cmd('batch', 'init', self.write('plan',self.plan), 'run')
        self.policy['plan'] = self.live['tip'] = self.sha
        self.assertEqual(len(self.invoke()['assignments']),1)
        self.policy['tasks']['general']['pool'] = ['b']
        self.live['slots']['b'] = 0
        self.assertEqual(self.invoke()['assignments'], {'special':'a'})

    def test_receipts_match_starts(self):
        self.start('special','a',2)
        initial = self.live['usage'][0]
        for invalid in ([], [initial, initial], [dict(initial, units=True)], [dict(initial,units=-1)],
                        [dict(initial, seq=2)], [dict(initial, model='b')], [dict(initial, units=5)]):
            self.live['usage'] = invalid
            self.invoke(rc=2)

    def test_stale_policy_and_view(self):
        self.invoke(rc=2,policy_pin='0'*64)
        self.invoke(rc=2,live_pin='0'*64)
        self.live['expires'] = '2001-01-01T00:00:00Z'
        self.invoke(rc=2)
        self.live['expires'] = self.deadline
        self.live['tip'] = '1'*64
        self.invoke(rc=2)
        self.live['tip'] = self.sha
        self.policy['budget'] = True
        self.invoke(rc=2)


class MergeTests(Harness):
    def git(self,*args,stdin=None):
        return subprocess.check_output(['git','-C',str(self.repo),*args],text=True,input=stdin).strip()

    def prepare(self, *, nested=False, revert=False):
        self.repo = self.root/'isolated.git'
        subprocess.run(['git','init','-q','--bare',self.repo], check=True)
        def commit(text, *parents):
            blob = self.git('hash-object','-w','--stdin',stdin=text)
            tree = self.git('mktree',stdin=f'100644 blob {blob}\torder.txt\n')
            return self.git('-c','user.name=Test','-c','user.email=test@example.invalid',
                            'commit-tree',tree,*parents,'-m','fixture')
        self.base = commit('old')
        self.head = commit('changed','-p',self.base)
        if nested:
            self.git('config','diff.ignoreSubmodules','all')
            blob = self.git('hash-object','-w','--stdin',stdin='changed')
            tree = self.git('mktree', stdin=f'100644 blob {blob}\torder.txt\n160000 commit {self.head}\textra\n')
            self.head = self.git('-c','user.name=Test','-c','user.email=test@example.invalid',
                                 'commit-tree',tree,'-p',self.head,'-m','move nested project')
            if revert:
                self.head = commit('changed again','-p',self.head)
        self.git('update-ref','refs/heads/integration',self.base)
        self.git('update-ref','refs/heads/ready',self.head)
        self.rule = dict(action='local-fast-forward', repo=str(self.repo.resolve()),
                         target='integration', source='ready', base=self.base, head=self.head,
                         paths=['order.txt'], task='special', reviewer='peer', units=2)
        self.policy['merge'] = self.rule
        self.start('general','b',2)
        self.finish('general','receipt')
        self.start('special','a',3)
        self.finish('special',self.head)

    def test_merge_preview_apply_and_replay(self):
        self.prepare()
        self.assertEqual(self.invoke('merge')['decision'],'preview')
        self.assertEqual(self.git('rev-parse','integration'),self.base)
        self.assertEqual(self.invoke('merge','--apply')['decision'],'merged')
        self.assertEqual(self.git('rev-parse','integration'),self.head)
        self.invoke('merge','--apply',rc=2)

    def test_scope_and_proof_fail_closed(self):
        self.prepare()
        for field,value in [('paths',['other']),('reviewer','special-owner'),('task','general'),
                            ('action','deploy'),('base',self.head),('units',True)]:
            saved = self.rule[field]
            self.rule[field] = value
            self.invoke('merge','--apply',rc=2)
            self.rule[field] = saved
        self.policy['merge'] = None
        self.invoke('merge','--apply',rc=2)
        self.policy['merge'] = self.rule
        (self.root/'run/proofs/general').write_text('changed')
        self.invoke('merge','--apply',rc=2)
        self.assertEqual(self.git('rev-parse','integration'),self.base)

    def test_budget_and_live_source(self):
        self.prepare()
        self.policy['budget'] = 6
        self.invoke('merge','--apply',rc=2)
        self.policy['budget'] = 10
        self.live['usage'][0]['units'] = None
        self.invoke('merge','--apply',rc=2)
        self.live['usage'][0]['units'] = 2
        self.git('update-ref','refs/heads/ready',self.base)
        self.invoke('merge','--apply',rc=2)
        self.assertEqual(self.git('rev-parse','integration'),self.base)

    def test_hidden_submodule(self):
        self.prepare(nested=True)
        self.invoke('merge', rc=2)

    def test_reverted_out_of_scope_path(self):
        self.prepare(nested=True, revert=True)
        self.invoke('merge', rc=2)

    def test_target_movement(self):
        self.prepare()
        self.invoke('merge')
        self.git('update-ref','refs/heads/integration',self.head)
        self.invoke('merge','--apply',rc=2)

    def test_reverted_merge_cannot_consume_the_same_approval_twice(self):
        self.prepare()
        self.invoke('merge','--apply')
        self.git('update-ref','refs/heads/integration',self.base,self.head)
        self.invoke('merge','--apply',rc=2)
        self.assertEqual(self.git('rev-parse','integration'),self.base)
