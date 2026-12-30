"""Assign the current batch wave using an approved model pool and fresh capacity."""
import argparse
import json
from pathlib import Path

import batch
from batch import label, require, sha, timestamp


def natural(n):
    return type(n) is int and n >= 0


def labels(values):
    return (isinstance(values, list) and values and all(map(label, values))
            and len(values) == len(set(values)))


def pinned(path, expected):
    raw = path.read_bytes()
    require(sha(raw) == expected, 'changed input')
    data = json.loads(raw, object_pairs_hook=batch.unique)
    require(isinstance(data, dict), 'expected object')
    return data


def context(args):
    policy = pinned(args.policy, args.policy_sha256)
    live = pinned(args.live, args.live_sha256)
    require(set(policy) == {'plan','budget','models','tasks','merge'} and natural(policy['budget']),
            'invalid policy')
    require(set(live) == {'policy','tip','slots','expires','usage'}
            and live['policy'] == args.policy_sha256 and isinstance(live['usage'], list)
            and label(live['tip']), 'invalid capacity report')
    args.sha256, args.tip = policy['plan'], live['tip']
    run, heads, now, tip = batch.replay(args)
    require(now < timestamp(live['expires']), 'capacity report expired')
    models, tasks = policy['models'], policy['tasks']
    require(isinstance(tasks, dict) and tasks.keys() == run.tasks.keys(), 'cover all tasks')
    require(isinstance(models, dict) and models and all(map(label, models))
            and isinstance(live['slots'], dict) and live['slots'].keys() == models.keys()
            and all(map(natural, live['slots'].values())), 'missing capacity')
    for m in models.values():
        require(set(m) == {'provides','cap'} and labels(m['provides']) and natural(m['cap']),
                'invalid model capabilities or cost cap')
    eligible = {}
    for key,t in tasks.items():
        require(set(t) == {'pool','needs'} and labels(t['pool']) and labels(t['needs'])
                and set(t['pool']) <= models.keys(), 'invalid requirements')
        eligible[key] = [m for m in t['pool'] if set(t['needs']) <= set(models[m]['provides'])]

    starts = [(r['task'],r['seq']) for r in run.history if r['action'] == 'start']
    require(len(starts) == len(live['usage']), 'missing or duplicate usage')
    latest = dict(starts)
    active = set(run.active())
    used, previous = 0, {}
    for (key,seq),receipt in zip(starts,live['usage']):
        require(set(receipt) == {'task','seq','model','units'} and receipt['task'] == key
                and natural(receipt['seq']) and receipt['seq'] == seq
                and receipt['model'] in eligible[key], 'usage does not match the authorized attempt')
        model, units = receipt['model'], receipt['units']
        cap = models[model]['cap']
        require(units is None or natural(units) and units <= cap, 'invalid or excessive charge')
        used += cap if units is None or (key in active and seq == latest[key]) else units
        previous[key] = model
    approval = policy['merge']
    require(approval is None or isinstance(approval, dict) and natural(approval['units']),
            'invalid merge reserve')
    reserve = approval['units'] if approval else 0
    return run, run.summary(heads,now), policy, live, used, reserve, eligible, previous


def assign(args):
    run, status, policy, live, used, reserve, eligible, previous = context(args)
    free = policy['budget'] - used - reserve
    slots = live['slots'].copy()
    models = policy['models']
    assigned, skipped = {}, {}

    def choices(key):
        return [m for m in eligible[key] if slots[m] and models[m]['cap'] <= free]

    # Serve the most constrained task first, preserving batch order on ties.
    reserved = run.reserved()
    pending = ([k for k in run.tasks if run.available(k, reserved)]
               if status['decision'] == 'dispatch' else [])
    while pending:
        key = min(pending, key=lambda k: (len(choices(k)), len(eligible[k])))
        pending.remove(key)
        if len(assigned) >= status['remaining']:
            skipped[key] = 'attempt limit'
            continue
        if not run.available(key, reserved + list(assigned)):
            skipped[key] = 'shared scope'
            continue
        options = choices(key)
        if not options:
            skipped[key] = ('no eligible model' if not eligible[key] else
                            'capacity' if not any(slots[m] for m in eligible[key]) else 'budget')
            continue
        model = min(options, key=lambda m: (m == previous.get(key), models[m]['cap']))
        assigned[key] = model
        slots[model] -= 1
        free -= models[model]['cap']
    decision = status['decision']
    if free < 0 or (decision == 'dispatch' and not assigned):
        decision = 'hold'
    return dict(decision=decision, assignments=assigned, skipped=skipped, tip=live['tip'],
                used=used, reserved_for_merge=reserve, remaining=free, stale=status['stale'])


def cli(doc, process, *, allow_apply=False):
    parser = argparse.ArgumentParser(description=doc, allow_abbrev=False)
    for key in ('run','policy','live'):
        parser.add_argument(key, type=Path)
    for key in ('--policy-sha256','--live-sha256','--base'):
        parser.add_argument(key, required=True)
    parser.add_argument('--heads', type=Path, required=True)
    if allow_apply:
        parser.add_argument('--apply', action='store_true')
    args = parser.parse_args()
    try:
        result = process(args)
    except (KeyError, ValueError, OSError, TypeError, RuntimeError) as exc:
        print(json.dumps(dict(decision='invalid', reason=str(exc))))
        return 2
    print(json.dumps(result, sort_keys=True))
    return int(result['decision'] == 'hold')


if __name__ == '__main__':
    raise SystemExit(cli(__doc__, assign))
