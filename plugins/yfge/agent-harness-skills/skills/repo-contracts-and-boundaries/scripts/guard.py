"""Replay a recurring text mistake and apply its calibrated rule to named files."""
import argparse
from fnmatch import fnmatchcase
import json
from pathlib import Path


def require(value, reason):
    if not value:
        raise ValueError(reason)


def string(value):
    return isinstance(value, str) and value.strip() and value.strip() == value


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'duplicate key')
    return obj


def run(rule, command, files):
    require(isinstance(rule, dict), 'expected a rule object')
    examples = rule['examples']
    require(isinstance(examples, list) and len(examples) >= 2, 'need two independent incidents')
    for case in examples:
        require(all(isinstance(case[k], str) and case[k].strip() for k in ('bad', 'good')),
                'expected nonempty text fixtures')
    if command == 'derive':
        require(not files and not {'require', 'forbid'} & set(rule), 'derive needs unlabeled examples')
        lines = [{line.strip() for line in case['bad'].splitlines() if line.strip()} for case in examples]
        markers = [line for line in set.intersection(*lines)
                   if not any(line in case['good'] for case in examples)]
        require(len(markers) == 1, 'no unique shared bad line, specify the invariant explicitly')
        candidate = dict(rule, forbid=markers[0])
        run(candidate, 'replay', [])
        return candidate

    tests = {'require', 'forbid'} & set(rule)
    require(len(tests) == 1, 'specify one literal to require or forbid')
    kind = tests.pop()
    fields = {'id', 'pattern', 'hint', kind}
    require(set(rule) == fields | {'examples'} and all(string(rule[k]) for k in fields),
            'invalid rule fields')
    marker = rule[kind]

    def violation(content):
        return (marker in content) == (kind == 'forbid')

    seen = set()
    for case in examples:
        ref = case['source']
        require(string(ref) and ref not in seen, 'missing or duplicate incident')
        seen.add(ref)
        require(violation(case['bad']) and not violation(case['good']),
                f'{ref} failed replay, refine the rule')
    result = dict(rule=rule['id'], incidents=len(seen), status='calibrated')
    if command == 'replay':
        require(not files, 'replay takes no files')
        return result

    checked, violations = [], []
    for name in dict.fromkeys(files):
        path = Path(name)
        require(not path.is_absolute() and '..' not in path.parts, 'use relative paths under cwd')
        name = path.as_posix()
        if not fnmatchcase(name, rule['pattern']):
            continue
        require(not any(p.is_symlink() for p in (path, *path.parents)) and path.is_file(),
                f'not a regular local file: {name}')
        content = path.read_text(encoding='utf-8')
        checked.append(name)
        if violation(content):
            line = 1 + content.count('\n', 0, content.find(marker)) if kind == 'forbid' else None
            violations.append(dict(path=name, line=line))
    require(checked, 'no input files matched the rule')
    return dict(result, status='violations' if violations else 'pass', checked=checked,
                violations=violations, hint=rule['hint'])


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('rule', type=Path)
    cli.add_argument('command', choices=('derive', 'replay', 'check'))
    cli.add_argument('files', nargs='*')
    args = cli.parse_args()
    try:
        rule = json.loads(args.rule.read_text(encoding='utf-8'), object_pairs_hook=unique)
        result = run(rule, args.command, args.files)
    except (ValueError, TypeError, OSError, KeyError) as exc:
        print(json.dumps(dict(status='invalid', error=str(exc))))
        return 2
    print(json.dumps(result, sort_keys=True))
    return int(result.get('status') == 'violations')


if __name__ == '__main__':
    raise SystemExit(main())
