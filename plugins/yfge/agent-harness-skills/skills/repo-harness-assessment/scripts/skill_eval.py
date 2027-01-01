"""Prepare blinded prompts and score independent probe records offline."""
import argparse
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
import secrets
from statistics import median
import sys


ARMS = ('full', 'domain', 'minimal')
CONDITIONS = ('base', 'model', 'budget')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def label(value):
    return isinstance(value, str) and value and value == value.strip()


def unique_fields(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), 'duplicate JSON field')
    return data


def validate(spec):
    require(isinstance(spec, dict) and all(label(spec[k]) for k in CONDITIONS),
            'provide fixed base, model and budget identifiers')
    arms = spec['arms']
    require(isinstance(arms, dict) and set(arms) == set(ARMS)
            and all(map(label, arms.values())) and len(set(arms.values())) == 3,
            'pin distinct full, domain and minimal instruction snapshots')
    require(type(spec['repeats']) is int and spec['repeats'] >= 3, 'need at least three trials')
    require(type(spec['min_gain_pp']) is int and 1 <= spec['min_gain_pp'] <= 100,
            'set a positive minimum gain in percentage points')
    tasks = spec['tasks']
    require(isinstance(tasks, dict) and tasks, 'missing tasks')
    for task, item in tasks.items():
        require(label(task) and isinstance(item, dict) and label(item['prompt'])
                and type(item.get('control', False)) is bool, 'invalid task')
        probes = item['probes']
        require(isinstance(probes, list) and probes and all(map(label, probes))
                and len(set(probes)) == len(probes), 'provide unique probe identifiers')
    require(any(not t.get('control') for t in tasks.values()), 'need a primary task')


def plan(spec, directory):
    require(isinstance(spec, dict), 'expected a specification object')
    spec.setdefault('repeats', 3)
    validate(spec)
    assignments = {secrets.token_hex(12): [task, arm] for task in spec['tasks']
                   for arm in ARMS for _ in range(spec['repeats'])}
    data = json.dumps(dict(spec=spec, assignments=assignments), sort_keys=True).encode()
    directory.mkdir(mode=0o700)
    (directory / 'plan.json').write_bytes(data)
    prompts = directory / 'prompts'
    prompts.mkdir()
    for key in sorted(assignments):
        item = spec['tasks'][assignments[key][0]]
        (prompts / (key + '.json')).write_text(json.dumps(dict(id=key, prompt=item['prompt'])))
    return hashlib.sha256(data).hexdigest()


def score(frozen, rows):
    spec, assignments = frozen['spec'], frozen['assignments']
    validate(spec)
    expected = Counter({(t, a): spec['repeats'] for t in spec['tasks'] for a in ARMS})
    require(isinstance(assignments, dict) and Counter(map(tuple, assignments.values())) == expected,
            'unbalanced plan')
    require(isinstance(rows, list), 'expected a results array')
    seen, evidence, gaps = set(), set(), {}
    groups = {pair: [] for pair in expected}
    costs = {pair: {} for pair in expected}
    for row in rows:
        key = row['id']
        require(key in assignments and key not in seen, 'unknown or repeated assignment')
        seen.add(key)
        task, arm = assignments[key]
        if row.get('audit') != 'clean':
            gaps[key] = 'absent or unsuccessful audit'
            continue
        if any(row.get(k) != spec[k] for k in CONDITIONS) or row.get('snapshot') != spec['arms'][arm]:
            gaps[key] = 'run conditions differ'
            continue
        ref = row.get('evidence')
        require(label(ref) and ref not in evidence, 'missing or reused evidence')
        evidence.add(ref)
        checks = row.get('probes')
        if not (isinstance(checks, dict) and set(checks) == set(spec['tasks'][task]['probes'])
                and all(type(value) is bool for value in checks.values())):
            gaps[key] = 'incomplete or invalid probes'
            continue
        for key in ('tokens', 'seconds', 'rework', 'interventions'):
            if key in row:
                value = row[key]
                valid = type(value) is int or (key == 'seconds' and type(value) is float and math.isfinite(value))
                require(valid and value >= 0, f'invalid {key}')
                costs[task, arm].setdefault(key, []).append(value)
        groups[task, arm].append(checks)

    gaps.update({k: 'missing run' for k in assignments.keys() - seen})
    report = dict(planned=len(assignments), received=len(rows), gaps=gaps)
    if gaps:
        return dict(report, decision='incomplete')

    report.update(tasks={}, regressions=[], inconclusive=[])
    for task, item in spec['tasks'].items():
        summary = {}
        for arm in ARMS:
            trials = groups[task, arm]
            scores = [100 * sum(p.values()) / len(p) for p in trials]
            cost = {name: dict(n=len(values), median=median(values), low=min(values), high=max(values))
                    for name, values in costs[task, arm].items()}
            summary[arm] = dict(cost=cost, median=median(scores), low=min(scores), high=max(scores),
                                passes={k: sum(p[k] for p in trials) for k in item['probes']})
        report['tasks'][task] = summary
        full = summary['full']
        for other in ('domain', 'minimal'):
            baseline = summary[other]
            for probe, count in full['passes'].items():
                if count < baseline['passes'][probe]:
                    report['regressions'].append([task, other, probe])
            if not item.get('control') and (full['low'] <= baseline['high'] or
                    round(full['median'] - baseline['median'], 9) < spec['min_gain_pp']):
                report['inconclusive'].append([task, other])
    decision = 'regression' if report['regressions'] else (
        'inconclusive' if report['inconclusive'] else 'gain')
    return dict(report, decision=decision)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    create = modes.add_parser('plan')
    create.add_argument('spec', type=Path)
    create.add_argument('directory', type=Path)
    grade = modes.add_parser('score')
    grade.add_argument('plan', type=Path)
    grade.add_argument('results', type=Path)
    grade.add_argument('--sha256', required=True)
    args = parser.parse_args()
    try:
        if args.mode == 'plan':
            print(plan(json.loads(args.spec.read_bytes(), object_pairs_hook=unique_fields), args.directory))
            return 0
        data = args.plan.read_bytes()
        require(hashlib.sha256(data).hexdigest() == args.sha256, 'plan digest mismatch')
        report = score(json.loads(data, object_pairs_hook=unique_fields),
                       json.loads(args.results.read_bytes(), object_pairs_hook=unique_fields))
        print(json.dumps(report, sort_keys=True))
        return 0 if report['decision'] == 'gain' else 1
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f'Invalid evaluation: {exc}', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
