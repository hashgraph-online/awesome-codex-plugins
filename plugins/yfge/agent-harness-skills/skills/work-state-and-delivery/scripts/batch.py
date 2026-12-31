"""Plan independent work, record one decision at a time and prepare a read-only handoff."""
import argparse
from datetime import datetime, timezone
from graphlib import TopologicalSorter
import hashlib
import json
from pathlib import Path, PurePosixPath
import unicodedata


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def label(value):
    return isinstance(value, str) and value and value.strip() == value and value.isprintable()


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), 'duplicate field')
    return data


def load(path):
    data = json.loads(path.read_bytes(), object_pairs_hook=unique)
    require(isinstance(data, dict), 'expected an object')
    return data


def timestamp(value):
    date = datetime.fromisoformat(value)
    require(date.utcoffset() is not None, 'timestamp needs a time zone')
    return date


def sha(data):
    return hashlib.sha256(data).hexdigest()


def relative(name):
    require(label(name) and '\\' not in name and ':' not in name, 'invalid path')
    p = PurePosixPath(name)
    require(p.parts and not p.is_absolute() and '..' not in p.parts and name == str(p),
            'use canonical relative paths')
    return p


def validate(plan):
    require(set(plan) == {'goal', 'base', 'deadline', 'limit', 'tasks'} and label(plan['base'])
            and label(plan['goal']) and type(plan['limit']) is int and plan['limit'] > 0
            and isinstance(plan['tasks'], list) and plan['tasks'], 'invalid plan')
    timestamp(plan['deadline'])
    tasks = {}
    for t in plan['tasks']:
        require(isinstance(t, dict) and set(t) == {'id','goal','owner','depends','writes','checks'}
                and all(label(t[k]) for k in ('id','owner','goal')) and t['id'] not in tasks,
                'invalid or duplicate task')
        for key in ('depends','writes','checks'):
            items = t[key]
            require(isinstance(items, list) and all(map(label, items))
                    and len(items) == len(set(items)), f'invalid {key}')
        require(t['checks'], 'empty acceptance criteria')
        for path in t['writes']:
            relative(path)
        tasks[t['id']] = t
    graph = {k: t['depends'] for k, t in tasks.items()}
    require(all(set(deps) <= tasks.keys() for deps in graph.values()), 'unknown dependency')
    TopologicalSorter(graph).prepare()
    return tasks


def identity(name):
    return unicodedata.normalize('NFKC', name).casefold()


def conflict(a, b):
    def normalized(name):
        return relative(unicodedata.normalize('NFC', name.casefold()))
    if identity(a['owner']) == identity(b['owner']):
        return True
    for x in map(normalized, a['writes']):
        for y in map(normalized, b['writes']):
            if x == y or x in y.parents or y in x.parents:
                return True
    return False


def proof_hash(root, name):
    path = root / relative(name)
    require(not root.is_symlink() and path.resolve() == root.resolve() / relative(name)
            and path.is_file() and path.stat().st_nlink == 1, 'missing or aliased proof')
    data = path.read_bytes()
    require(data.decode('utf-8-sig', errors='replace').strip(), 'empty proof')
    return sha(data)


class Batch:
    def __init__(self, plan, run):
        self.tasks = validate(plan)
        self.state = {k:'ready' for k in self.tasks}
        self.submissions = {k:set() for k in self.tasks}
        self.deadline = timestamp(plan['deadline'])
        self.limit = plan['limit']
        self.attempts = 0
        self.history = []
        self.candidates = {}
        self.passed = {}
        self.receipts = set()
        self.recoveries = {}
        self.sequence = {k:1 for k in self.tasks}
        self.proofs = run / 'proofs'

    def available(self, key, reserved):
        return (self.state[key] in ('ready', 'rework')
                and set(self.tasks[key]['depends']) <= self.passed.keys()
                and not any(conflict(self.tasks[key], self.tasks[other]) for other in reserved if other != key))

    def active(self):
        return [k for k,s in self.state.items() if s in ('running','review')]

    def reserved(self):
        return [k for k,s in self.state.items() if s in ('running','review','blocked','rework')]

    def apply(self, row, at, replay=False):
        key, actor, action = row['task'], row['actor'], row['action']
        extra = {'start':set(), 'submit':{'revision'}, 'verify':{'revision','checks'},
                 'reject':{'revision'}, 'block':set(), 'resume':set(), 'note':{'decision'}}
        require(action in extra, 'unknown action')
        require(type(row['seq']) is int and row['seq'] == self.sequence[key], 'unexpected task sequence')
        fields = {'task','actor','action','why','evidence','seq'} | extra[action]
        require(all(label(row[k]) for k in fields - {'checks','seq'}), 'missing decision context')
        if replay:
            fields |= {'at','outcome'}
            if action == 'verify':
                fields.add('hashes')
            if action == 'resume' and self.tasks[key]['writes']:
                fields.add('recovery')
        require(set(row) == fields, 'unexpected decision fields')
        require(at < self.deadline or action in ('block','note'), 'deadline reached')
        task, state = self.tasks[key], self.state[key]
        owner = identity(actor) == identity(task['owner'])
        if action in ('verify','reject'):
            require(not owner and state == 'review' and row['revision'] == self.candidates[key],
                    'need independent review on submitted revision')
        elif action != 'note':
            require(owner, 'only the assigned owner may change this task')
        if action == 'start':
            require(self.attempts < self.limit and self.available(key, self.reserved()),
                    'unavailable task, conflict or attempt budget exhausted')
            self.attempts += 1
            state = 'running'
        elif action == 'submit':
            revision = row['revision']
            require(state == 'running' and revision not in self.submissions[key], 'invalid submission')
            self.submissions[key].add(revision)
            self.candidates[key] = revision
            state = 'review'
        elif action == 'verify':
            proofs = row['checks']
            require(isinstance(proofs, dict) and proofs.keys() == set(task['checks']),
                    'review must cover the frozen checks')
            if not replay:
                row['hashes'] = {k:proof_hash(self.proofs, path) for k,path in proofs.items()}
            require(isinstance(row['hashes'],dict) and row['hashes'].keys() == proofs.keys(),
                    'incomplete proof inventory')
            self.claim(row['hashes'].values())
            self.passed[key] = row
            state = 'verified'
        elif action == 'reject':
            state = 'rework'
            self.candidates.pop(key)
        elif action == 'block':
            require(state in ('running','review'), 'block only started work')
            self.candidates.pop(key, None)
            state = 'blocked'
        elif action == 'resume':
            require(state == 'blocked', 'resume only blocked work')
            if task['writes']:
                if not replay:
                    row['recovery'] = proof_hash(self.proofs, row['evidence'])
                self.claim([row['recovery']])
                self.recoveries[row['evidence']] = (key, row['recovery'])
            state = 'ready'
        self.sequence[key] += 1
        self.state[key] = state
        if replay:
            require(row['outcome'] == state, 'inconsistent decision')
        row.update(at=at.isoformat(), outcome=state)
        self.history.append(row)

    def claim(self, receipts):
        digests = set(receipts)
        require(len(digests) == len(receipts) and self.receipts.isdisjoint(digests),
                'supply distinct proof for each check and recovery')
        self.receipts.update(digests)

    def matches(self, ref, digest):
        try:
            return proof_hash(self.proofs, ref) == digest
        except (OSError, ValueError, RuntimeError):
            return False

    def stale(self, heads):
        gaps = {key:'missing or changed recovery proof'
                for ref,(key,digest) in self.recoveries.items() if not self.matches(ref, digest)}
        for key, row in self.passed.items():
            if heads.get(key) != row['revision']:
                gaps[key] = 'current revision missing or changed'
                continue
            for check, ref in row['checks'].items():
                if self.matches(ref, row['hashes'][check]):
                    continue
                gaps[key] = f'missing or changed proof for {check}'
                break
        return gaps

    def summary(self, heads, now):
        stale = self.stale(heads)
        active, wave = self.active(), []
        expired = now >= self.deadline
        if not stale and not expired:
            for k in self.tasks:
                if len(wave) + self.attempts >= self.limit:
                    break
                if self.available(k, self.reserved() + wave):
                    wave.append(k)
        if len(self.passed) == len(self.tasks) and not stale:
            decision = 'handoff'
        elif stale or expired or not (wave or active):
            decision = 'hold'
        else:
            decision = 'dispatch' if wave else 'waiting'
        return dict(decision=decision, next=wave, active=active, states=self.state,
                    blocked=[k for k,s in self.state.items() if s == 'blocked'],
                    reserved=self.reserved(), next_seq=self.sequence,
                    stale=stale, attempts=self.attempts, remaining=self.limit-self.attempts,
                    deadline=self.deadline.isoformat(), expired=expired, candidates=self.candidates)

    def handoff(self, report):
        lines = [f"Batch — {report['decision']} ({self.attempts}/{self.limit} attempts)",
                 f"Deadline {self.deadline.isoformat()} | expired {report['expired']}",
                 f"Journal {report['tip']}",
                 'Next ' + (', '.join(report['next']) or 'none')]
        for k,t in self.tasks.items():
            state = report['stale'].get(k, self.state[k])
            lines.append(f"- {k} | {t['owner']} | {state} | {self.candidates.get(k,'-')} | {t['goal']}")
        lines.append('Decisions')
        for r in self.history:
            lines.append(f"- {r['at']} | {r['task']} | {r['actor']} | {r['action']}"
                         f" | {r.get('decision', r.get('revision','-'))}"
                         f" | {r['why']} | {r['evidence']} | {r['outcome']}")
        return '\n'.join(lines)


def replay(args):
    run = args.run
    path = run/'plan.json'
    log = run/'decisions.jsonl'
    require(not log.is_symlink() and not path.is_symlink() and log.stat().st_nlink == 1,
            'unexpected run file link')
    raw = path.read_bytes()
    require(sha(raw) == args.sha256, 'frozen plan changed')
    plan = json.loads(raw, object_pairs_hook=unique)
    require(plan['base'] == args.base, 'input snapshot changed')
    batch = Batch(plan, run)
    heads = load(args.heads) if args.heads else {}
    require(heads.keys() <= batch.tasks.keys() and all(map(label, heads.values())), 'invalid heads')
    now = datetime.now(timezone.utc)
    prior = None
    tip = args.sha256
    rawlog = log.read_bytes()
    require(not rawlog or rawlog.endswith(b'\n'), 'incomplete journal')
    for line in rawlog.splitlines():
        item = json.loads(line, object_pairs_hook=unique)
        require(isinstance(item, dict) and item.pop('previous', None) == tip, 'journal chain changed')
        tip = sha(line)
        at = timestamp(item['at'])
        require((prior is None or prior <= at) and at <= now, 'invalid decision ordering')
        batch.apply(item, at, replay=True)
        prior = at
    require(args.tip is None or args.tip == tip, 'journal checkpoint mismatch')
    return batch, heads, now, tip


def execute(args):
    run = args.run
    path = run/'plan.json'
    log = run/'decisions.jsonl'
    if args.command == 'init':
        raw = args.source.read_bytes()
        validate(json.loads(raw, object_pairs_hook=unique))
        run.mkdir(mode=0o700)
        path.write_bytes(raw)
        log.touch()
        (run/'proofs').mkdir()
        return sha(raw)
    batch, heads, now, tip = replay(args)
    if args.command == 'record':
        for source in (args.event, args.heads):
            if source:
                require(batch.proofs.resolve() not in source.resolve().parents,
                        'keep coordinator inputs outside the proof directory')
        event = load(args.event)
        if event['action'] not in ('block','note'):
            require(not batch.stale(heads), 'stale completed work, stop for reassessment')
        if event['action'] == 'verify':
            require(heads.get(event['task']) == event['revision'], 'check the current revision')
        batch.apply(event, now)
        event['previous'] = tip
        encoded = json.dumps(event, ensure_ascii=False).encode()
        with log.open('ab') as output:
            output.write(encoded + b'\n')
        tip = sha(encoded)
    report = batch.summary(heads, now)
    report['tip'] = tip
    return batch.handoff(report) if args.handoff else json.dumps(report, sort_keys=True)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest='command',required=True)
    init = commands.add_parser('init')
    init.add_argument('source', type=Path)
    init.add_argument('run', type=Path)
    for name in ('record','status'):
        cmd = commands.add_parser(name)
        cmd.add_argument('run',type=Path)
        if name == 'record':
            cmd.add_argument('event',type=Path)
        cmd.add_argument('--sha256', required=True)
        cmd.add_argument('--base', required=True)
        cmd.add_argument('--tip', help='Require the last independently retained checkpoint')
        cmd.add_argument('--heads', type=Path)
        cmd.add_argument('--handoff', action='store_true')
    args = cli.parse_args()
    try:
        if args.command == 'record':
            lock = args.run/'.writer'
            with lock.open('x'):
                try:
                    print(execute(args))
                finally:
                    lock.unlink()
        else:
            print(execute(args))
    except (ValueError, OSError, TypeError, KeyError, RuntimeError) as exc:
        cli.exit(2,f'Cannot process batch: {exc}\n')


if __name__ == '__main__':
    main()
