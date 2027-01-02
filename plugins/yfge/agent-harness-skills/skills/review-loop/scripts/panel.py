"""Compare blinded submissions or reconcile independently reproduced findings offline."""
import argparse
import hashlib
import json
from pathlib import Path
import unicodedata


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def text(value):
    return isinstance(value, str) and value and value == value.strip()


def distinct(*names):
    require(all(map(text, names)), 'invalid identity')
    ids = {unicodedata.normalize('NFKC', name).casefold().strip() for name in names}
    require('' not in ids and len(ids) == len(names), 'conflicting identities or labels')


def labels(values, minimum=1):
    require(isinstance(values, list) and len(values) >= minimum and all(map(text, values))
            and len(set(values)) == len(values), 'invalid or duplicate labels')
    return set(values)


def unique(pairs):
    data = dict(pairs)
    require(len(data) == len(pairs), 'duplicate field')
    return data


def arena(plan, data, evidence):
    authors = plan['candidates']
    require(isinstance(authors, dict), 'expected candidate map')
    names = labels(list(authors), 2)
    judges = labels(plan['judges'], 2)
    distinct(*judges, *authors.values(), *names)
    hard, rubric = labels(plan['hard']), labels(plan['rubric'])
    require(hard.isdisjoint(rubric), 'a hard check cannot also earn points')
    if data is None:
        return dict(order=sorted(names), reverse_order=sorted(names, reverse=True),
                    hard=sorted(hard), rubric=sorted(rubric))
    candidates, votes = data['candidates'], data['votes']
    require(isinstance(candidates, dict) and isinstance(votes, dict), 'invalid entries')
    if candidates.keys() != names or votes.keys() != judges:
        return dict(decision='incomplete', candidates=sorted(names ^ candidates.keys()),
                    judges=sorted(judges ^ votes.keys()))

    eligible = set()
    for name, row in candidates.items():
        require(text(row['revision']), 'missing candidate snapshot')
        evidence(row['evidence'])
        checks = row['checks']
        require(isinstance(checks, dict) and checks.keys() == hard
                and all(type(v) is bool for v in checks.values()), 'missing or invalid hard checks')
        if all(checks.values()):
            eligible.add(name)

    totals, leaders = {}, {}
    for judge, ballot in votes.items():
        require(isinstance(ballot, dict), 'invalid ballot')
        if ballot.keys() != names:
            return dict(decision='incomplete', judge=judge, candidates=sorted(names ^ ballot.keys()))
        totals[judge] = {}
        for name, vote in ballot.items():
            require(vote['revision'] == candidates[name]['revision'], 'stale ballot')
            evidence(vote['evidence'])
            scores = vote['scores']
            require(isinstance(scores, dict) and scores.keys() == rubric and all(
                type(v) is int and 0 <= v <= 2 for v in scores.values()), 'invalid rubric scores')
            totals[judge][name] = sum(scores.values())
        if eligible:
            best = max(totals[judge][name] for name in eligible)
            leaders[judge] = sorted(name for name in eligible if totals[judge][name] == best)
    result = dict(totals=totals, excluded=sorted(names - eligible), leaders=leaders)
    if not eligible:
        return dict(result, decision='no-eligible-candidate')
    if any(len(ids) > 1 for ids in leaders.values()):
        return dict(result, decision='tie')
    if len({ids[0] for ids in leaders.values()}) != 1:
        return dict(result, decision='disagreement')
    selected = next(iter(leaders.values()))[0]
    return dict(result, decision='selected', selected=selected,
                revision=candidates[selected]['revision'], needs_verification=True)


def interrogate(plan, data, evidence, head):
    require(text(head) and plan['head'] == data['head'] == head, 'stale or missing head')
    reviewers = labels(plan['reviewers'], 2)
    author = plan['author']
    distinct(author, *reviewers)
    checks = plan['checks']
    require(isinstance(checks, dict) and checks and all(text(k) and text(v)
            for k, v in checks.items()), 'missing checks or expected observations')
    reports = data['reports']
    require(isinstance(reports, dict) and reports.keys() <= reviewers, 'unexpected reviewers')
    gaps, confirmed, unresolved = reviewers - reports.keys(), {}, []
    for reviewer, row in reports.items():
        require(row['head'] == head, 'stale reviewer report')
        evidence(row['evidence'])
        require(row['status'] in ('complete', 'blocked') and isinstance(row['findings'], list),
                'invalid review')
        if row['status'] == 'blocked' or labels(row['checked']) != checks.keys():
            gaps.add(reviewer)
        for finding in row['findings']:
            require(finding['check'] in checks and all(text(finding[k]) for k in
                    ('root', 'command', 'expected', 'actual')), 'invalid finding')
            expected, actual = finding['expected'], finding['actual']
            require(expected == checks[finding['check']], 'changed expected behavior')
            require(expected != actual, 'reported observation matches expectation')
            evidence(finding['evidence'])
            root = finding['root']
            replay = finding.get('replay')
            if replay is None:
                reason = 'unverified'
            else:
                distinct(reviewer, author, replay['by'])
                require(replay['base_revision'] == plan['base'] and replay['head_revision'] == head,
                        'stale replay')
                require(text(replay['base']) and text(replay['head']), 'missing replay observations')
                evidence(replay['evidence'])
                if replay['head'] != actual:
                    reason = 'not-reproduced'
                elif replay['base'] != expected:
                    reason = 'baseline-failure'
                else:
                    confirmed.setdefault(root, set()).add(reviewer)
                    continue
            unresolved.append(dict(root=root, reviewer=reviewer, reason=reason))
    decision = 'findings' if confirmed else (
        'incomplete' if gaps or unresolved else 'no-verified-findings')
    return dict(decision=decision, head=head, gaps=sorted(gaps), unresolved=unresolved,
                confirmed={k: sorted(v) for k, v in confirmed.items()})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('mode', choices=('brief', 'arena', 'interrogate'))
    cli.add_argument('plan', type=Path)
    cli.add_argument('results', type=Path, nargs='?')
    cli.add_argument('--sha256', required=True)
    cli.add_argument('--head')
    args = cli.parse_args()
    try:
        raw = args.plan.read_bytes()
        require(hashlib.sha256(raw).hexdigest() == args.sha256, 'plan changed')
        plan = json.loads(raw, object_pairs_hook=unique)
        if args.mode == 'brief':
            require(not args.results and not args.head and text(plan['base']), 'use brief with a plan only')
            print(json.dumps(arena(plan, None, None)))
            return 0
        require(args.results, 'missing results')
        data = json.loads(args.results.read_bytes(), object_pairs_hook=unique)
        require(text(plan['base']) and data['base'] == plan['base'], 'base changed')
        directory = args.results.resolve().parent
        seen = {(s.st_dev, s.st_ino) for s in (args.plan.stat(), args.results.stat())}

        def evidence(name):
            require(text(name) and not Path(name).is_absolute(), 'expected relative evidence path')
            path = (directory / name).resolve()
            require(directory in path.parents and path.is_file(), 'missing or external evidence')
            stat = path.stat()
            identity = (stat.st_dev, stat.st_ino)
            require(stat.st_size and identity not in seen, 'empty, reused or self-referential evidence')
            with path.open(encoding='utf-8-sig', errors='replace') as stream:
                require(any(chunk.strip() for chunk in iter(lambda: stream.read(8192), '')),
                        'blank evidence')
            seen.add(identity)

        if args.mode == 'arena':
            require(args.head is None, 'use ballot revisions for arena')
            result = arena(plan, data, evidence)
        else:
            result = interrogate(plan, data, evidence, args.head)
        print(json.dumps(result, sort_keys=True))
        return 0 if result['decision'] in ('selected', 'no-verified-findings') else 1
    except (KeyError, OSError, RuntimeError, TypeError, ValueError) as exc:
        print(json.dumps(dict(decision='invalid', reason=str(exc))))
        return 2


if __name__ == '__main__':
    raise SystemExit(main())
