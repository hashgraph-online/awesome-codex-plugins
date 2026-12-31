"""Check a frozen review plan against an ordered JSON round log. Never executes fixes."""
import argparse
import hashlib
import json
from pathlib import Path


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def text(value):
    return isinstance(value, str) and bool(value) and value == value.strip()


def unique_pairs(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), 'duplicate JSON key')
    return data


def check(plan, rounds, head):
    require(isinstance(plan, dict) and isinstance(rounds, list) and rounds, 'missing plan or rounds')
    require(text(head) and text(plan['base']) and text(plan['author']), 'missing identity')
    limit = plan.get('limit', 5)
    require(type(limit) is int and limit > 0, 'invalid review limit')
    require(plan['mode'] in ('read-only', 'repair'), 'invalid mode')
    criteria = plan['criteria']
    require(isinstance(criteria, dict) and criteria and
            all(text(k) and text(v) for k, v in criteria.items()), 'invalid criteria')
    snapshots, review_refs, observations = set(), set(), {}
    previous = None
    decision = 'continue'
    for n, row in enumerate(rounds, 1):
        require(decision == 'continue', 'round after stop')
        require(isinstance(row, dict) and row['round'] == n and type(row['round']) is int,
                'missing or unordered round')
        revision = row['revision']
        require(text(revision) and text(row['reviewer']) and text(row['review_evidence']),
                'missing review identity or evidence')
        require(revision not in snapshots and row['review_evidence'] not in review_refs,
                'repeat candidate or reused review evidence')
        snapshots.add(revision)
        review_refs.add(row['review_evidence'])
        checks = row['checks']
        require(isinstance(checks, dict) and set(checks) == set(criteria), 'criteria changed')
        blockers = row['blockers']
        require(isinstance(blockers, dict) and all(text(k) and text(v) for k,v in blockers.items()),
                'invalid blockers')
        failures, missing = [], []
        for key, result in checks.items():
            require(isinstance(result, dict) and result['revision'] == revision, 'stale evidence')
            require(text(result['evidence']), 'missing evidence or reason')
            status = result['status']
            require(status in ('pass', 'fail', 'blocked', 'not-run'), 'invalid status')
            if status in ('pass', 'fail'):
                ref = (key, result['evidence'])
                require(ref not in observations, 'reused result for a different snapshot')
                observations[ref] = revision
            if status == 'fail':
                failures.append(key)
            elif status != 'pass':
                missing.append(key)
        require(not failures or blockers, 'failed checks require a stable defect record')
        unresolved = (sorted(failures), sorted(blockers))
        if row['reviewer'].strip() == plan['author'].strip() or missing:
            decision = 'incomplete'
        elif not failures and not blockers:
            decision = 'pass'
        elif plan['mode'] == 'read-only':
            decision = 'findings'
        elif previous == unresolved:
            decision = 'stalled'
        elif n >= limit:
            decision = 'budget'
        previous = unresolved
    require(revision == head, 'review does not match final revision')
    return dict(decision=decision, round=n, revision=head, failed=sorted(failures),
                blocked=sorted(missing), blockers=sorted(blockers))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('plan', type=Path)
    parser.add_argument('rounds', type=Path)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--head', required=True)
    args = parser.parse_args()
    try:
        raw = args.plan.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == args.sha256, 'plan changed')
        verdict = check(json.loads(raw, object_pairs_hook=unique_pairs),
                        json.loads(args.rounds.read_bytes(), object_pairs_hook=unique_pairs), args.head)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        verdict = dict(decision='invalid', reason=str(exc))
    print(json.dumps(verdict, ensure_ascii=False))
    return {'pass': 0, 'continue': 1}.get(verdict['decision'], 2)


if __name__ == '__main__':
    raise SystemExit(main())
