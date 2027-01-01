"""Collect scoped evidence for reusable engineering practices from selected sources."""
import argparse
from collections import defaultdict, namedtuple
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import unicodedata


Case = namedtuple('Case', 'source receipt outcome snapshot')


def require(ok):
    if not ok:
        raise ValueError('invalid input')


def slug(value):
    return isinstance(value, str) and re.fullmatch('[a-z0-9][a-z0-9-]{0,63}', value)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def fingerprint(value):
    require(isinstance(value, str) and value.strip())
    normalized = unicodedata.normalize('NFKC', value).casefold()
    return digest(' '.join(normalized.split()).encode())


def unique(pairs):
    result = dict(pairs)
    require(len(result) == len(pairs))
    return result


def read(path):
    source = Path(path)
    require(source.is_file() and not source.is_symlink())
    return source.read_bytes()


def observations(path, scope, plan, tip):
    data = read(path)
    if tip is not None:
        require(data.endswith(b'\n') and re.fullmatch('[a-f0-9]{64}', plan))
    previous = plan
    for line, raw in enumerate(data.splitlines(), 1):
        row = json.loads(raw, object_pairs_hook=unique)
        require(isinstance(row, dict))
        if tip is None:
            require(row.keys() == {'scope', 'source', 'topic', 'outcome', 'evidence'})
            require(all(slug(row[k]) for k in ('scope', 'source', 'topic')))
            require(row['outcome'] in ('support', 'counterexample'))
            if row['scope'] != scope:
                continue
            source, topic, outcome = row['source'], row['topic'], row['outcome']
        else:
            source = plan
            require(row['previous'] == previous)
            previous = digest(raw)
            if row['action'] != 'note':
                continue
            topic = 'note-' + fingerprint(row['decision'])[:32]
            outcome = 'support'
        # Group aliases conservatively, but bind approval to the exact observations.
        snapshot = previous or digest(json.dumps(row, sort_keys=True).encode())
        yield topic, line, Case(source, fingerprint(row['evidence']), outcome, snapshot)
    require(previous == tip)


def reviews(path, expected, scope):
    if path is None:
        require(expected is None)
        return {}
    data = read(path)
    require(digest(data) == expected)
    register = json.loads(data, object_pairs_hook=unique)
    require(isinstance(register, dict) and set(register) == {'scope','topics'} and register['scope'] == scope)
    entries = register['topics']
    require(isinstance(entries, dict) and all(map(slug, entries)))
    for row in entries.values():
        if row == {'status':'revoked'}:
            continue
        require(isinstance(row, dict) and set(row) == {'status','candidate','reviewer','expires','guidance'})
        require(row['status'] == 'approved' and slug(row['reviewer']))
        require(re.fullmatch('[0-9a-f]{64}', row['candidate']))
        require(isinstance(row['guidance'], str) and row['guidance'].isprintable()
                and 0 < len(row['guidance'].strip()) <= 300)
        require(date.fromisoformat(row['expires']).isoformat() == row['expires'])
    return entries


def summarize(scope, topic, origins, review, today):
    cases = sorted(set(origins.values()))
    candidate = digest(json.dumps([scope, topic, cases]).encode())
    sources = {case.source for case in cases}
    receipts = {case.receipt for case in cases}
    result = dict(candidate=candidate, origins=list(origins), distinct_sources=len(sources))
    if review == {'status':'revoked'}:
        state = 'revoked'
    elif any(case.outcome == 'counterexample' for case in cases):
        state = 'contested'
    elif min(len(sources), len(receipts)) < 2:
        state = 'observe'
    elif not review:
        state = 'review'
    elif review['candidate'] != candidate:
        state = 'stale'
    elif date.fromisoformat(review['expires']) <= today:
        state = 'expired'
    else:
        state = 'active'
        result.update({key: review[key] for key in ('reviewer','guidance','expires')})
    return dict(result, state=state)


def collect(args):
    require(slug(args.scope) and (args.files or args.journal))
    register = reviews(args.review, args.sha256, args.scope)
    grouped = defaultdict(dict)
    for kind, inputs in [('file', [(path, None, None) for path in args.files]), ('journal', args.journal)]:
        for index, (path, plan, tip) in enumerate(inputs, 1):
            for topic, line, case in observations(path, args.scope, plan, tip):
                grouped[topic][f'{kind}-{index}:{line}'] = case
    require(grouped)
    today = datetime.now(timezone.utc).date()
    return dict(scope=args.scope, topics={
        key: summarize(args.scope, key, origins, register.get(key), today)
        for key, origins in grouped.items()
    })


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--scope', required=True)
    cli.add_argument('files', nargs='*', help='Selected redacted JSONL observations')
    cli.add_argument('--journal', nargs=3, metavar=('DECISIONS', 'PLAN_DIGEST', 'TIP'), action='append', default=[])
    cli.add_argument('--review', help='Human-maintained decision register')
    cli.add_argument('--sha256', help='Independently retained digest of the current register')
    try:
        print(json.dumps(collect(cli.parse_args()), sort_keys=True))
    except (KeyError, TypeError, ValueError, OSError, RuntimeError):
        cli.exit(2, 'Check scope, selected records, journal checkpoints and review register.\n')


if __name__ == '__main__':
    main()
