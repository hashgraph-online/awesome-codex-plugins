"""Map exact changed paths to downstream checks and compare full verification inventories."""
import argparse
from collections import defaultdict, deque
import hashlib
import json
from pathlib import Path


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'duplicate JSON field')
    return obj


def load(path):
    data = json.loads(path.read_bytes(), object_pairs_hook=unique)
    require(isinstance(data, dict) and data, 'expected a nonempty object')
    return data


def label(value):
    return isinstance(value, str) and value and value.strip() == value


def relative(value):
    require(label(value), 'empty path')
    path = Path(value)
    require(path.parts and not path.is_absolute() and '..' not in path.parts,
            'expected a path under the workspace root')
    return path.as_posix()


def downstream(seeds, consumers):
    paths = {key: [key] for key in sorted(seeds)}
    pending = deque(paths)
    while pending:
        key = pending.popleft()
        for other in sorted(consumers[key]):
            if other not in paths:
                paths[other] = paths[key] + [other]
                pending.append(other)
    return paths


def inspect(features, root, changed, baseline):
    root = root.resolve(strict=True)
    require(root.is_dir(), 'workspace root is not a directory')
    owners, consumers = defaultdict(set), defaultdict(set)
    fingerprints, missing = {}, set()
    for name, item in features.items():
        require(label(name) and isinstance(item, dict) and label(item['claim'])
                and label(item['surface']), 'missing feature, claim or surface')
        unknown = item.keys() - {'claim', 'surface', 'sources', 'driver', 'depends'}
        require(not unknown, f'{name} has unexpected fields {sorted(unknown)}')
        sources, deps = item['sources'], item.get('depends', [])
        require(isinstance(sources, list) and sources and isinstance(deps, list)
                and set(deps) <= features.keys(), f'invalid sources or dependencies for {name}')
        for parent in deps:
            consumers[parent].add(name)
        digest = hashlib.sha256(json.dumps(item, sort_keys=True).encode())
        for src in [*sources, item['driver']]:
            filename = relative(src)
            owners[filename].add(name)
            path = (root / filename).resolve()
            require(root in path.parents, 'path resolves outside workspace')
            if not path.is_file() or not path.stat().st_size:
                missing.add(filename)
                continue
            with path.open('rb') as stream:
                digest.update(hashlib.file_digest(stream, 'sha256').digest())
        fingerprints[name] = digest.hexdigest()

    drift = set()
    if baseline:
        saved = load(baseline)
        old = saved['inventory']
        require(saved['mode'] == 'inventory' and not saved['missing'] and isinstance(old, dict)
                and old and all(label(v) and len(v) == 64 for v in old.values()),
                'expected a complete inventory')
        drift = {k for k in old.keys() | features.keys() if old.get(k) != fingerprints.get(k)}
    changed = {relative(p) for p in changed}
    direct = {name for path in changed for name in owners.get(path, ())}
    paths = downstream(direct if changed else features.keys(), consumers)
    affected = {k: dict(via=via, claim=features[k]['claim'], surface=features[k]['surface'],
                        driver=features[k]['driver']) for k, via in paths.items()}
    return dict(mode='plan' if changed else 'inventory', affected=affected,
                inventory=fingerprints, unmapped=sorted(changed - owners.keys()),
                missing=sorted(missing), drift=sorted(drift),
                recheck=sorted(downstream(drift & features.keys(), consumers)))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('features', type=Path)
    cli.add_argument('--root', type=Path, required=True)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument('--changed', action='append', default=[])
    modes.add_argument('--all', action='store_true')
    cli.add_argument('--baseline', type=Path)
    args = cli.parse_args()
    try:
        require(not args.baseline or args.all, 'use --all for inventory comparisons')
        result = inspect(load(args.features), args.root, args.changed, args.baseline)
        print(json.dumps(result, sort_keys=True))
        return int(bool(result['missing'] or result['unmapped'] or result['drift']))
    except (ValueError, OSError, KeyError, TypeError, RuntimeError) as exc:
        cli.exit(2, f'Cannot inspect coverage: {exc}\n')


if __name__ == '__main__':
    raise SystemExit(main())
