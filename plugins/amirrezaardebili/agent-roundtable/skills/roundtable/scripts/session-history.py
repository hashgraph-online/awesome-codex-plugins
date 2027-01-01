#!/usr/bin/env python3
"""Private, consented offline session snapshots and review-only continuation plans."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import stat
import sys

MAX_REPORT = 16 * 1024 * 1024
MAX_SNAPSHOT = 1024 * 1024
MAX_SNAPSHOTS = 64
MAX_ROWS = 1500
MAX_NUMBER = 10**18
STAGES = {'independent', 'moderator', 'challenge-1', 'challenge-2'}
ROSTER_STATES = {'selected', 'eligible', 'received', 'failed', 'disabled',
                 'not_applicable', 'budget_deferred', 'unavailable', 'not_attempted', 'planned', 'unknown'}
RECORD_STATES = {'complete', 'failed', 'unavailable', 'unknown'}
METRICS = ('input_tokens', 'output_tokens', 'total_tokens')
CATALOG = Path(__file__).resolve().parents[1] / 'references' / 'roles.md'
ROLE_PATTERN = re.compile(r'^\| `(roundtable_[a-z0-9_]+)` \|', re.MULTILINE)
FILENAME = re.compile(r'snapshot-([0-9]{4})\.json\Z')
DIGEST = re.compile(r'[a-f0-9]{64}\Z')

class HistoryError(ValueError):
    pass

def require(condition):
    if not condition:
        raise HistoryError('Invalid or unsafe history input.')

def unique(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result)
        result[key] = value
    return result

def reject(_):
    raise HistoryError('Invalid JSON number.')

def decode(raw):
    return json.loads(raw, object_pairs_hook=unique, parse_constant=reject, parse_float=reject)

def canonical(value):
    return json.dumps(value, ensure_ascii=True, separators=(',', ':'), sort_keys=True).encode('ascii')

def digest(value):
    return hashlib.sha256(canonical(value)).hexdigest()

def number(value):
    require(value is None or type(value) is int and 0 <= value <= MAX_NUMBER)
    return value

def public_roles():
    # Only IDs explicitly present in the bundled public role directory are copied.
    return set(ROLE_PATTERN.findall(CATALOG.read_text(encoding='utf-8')))

def identity(value):
    require(type(value) is str and 0 < len(value) <= 300)
    return value

def regular(info):
    require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1 and not
            getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)

def directory_fd(path):
    # Secure descriptor-relative traversal. Fail closed where permission and
    # no-follow semantics cannot be verified with the Python standard library.
    require(os.name == 'posix' and os.open in os.supports_dir_fd and
            hasattr(os, 'O_NOFOLLOW') and hasattr(os, 'O_DIRECTORY'))
    path = Path(path).absolute()
    require('..' not in path.parts and path.anchor == '/')
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    fd = os.open('/', flags)
    try:
        for part in path.parts[1:]:
            child = os.open(part, flags, dir_fd=fd)
            os.close(fd)
            fd = child
        return fd
    except BaseException:
        os.close(fd)
        raise

def read_file(fd, name, maximum, private=False):
    file_fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fd)
    with os.fdopen(file_fd, 'rb') as stream:
        info = os.fstat(stream.fileno())
        regular(info)
        require(info.st_size <= maximum)
        if private:
            require(info.st_uid == os.getuid() and info.st_mode & 0o077 == 0)
        raw = stream.read(maximum + 1)
        require(len(raw) <= maximum)
    return decode(raw)

def load_report(path):
    path = Path(path).absolute()
    fd = directory_fd(path.parent)
    try:
        return read_file(fd, path.name, MAX_REPORT)
    finally:
        os.close(fd)

def normalize_report(report):
    require(type(report) is dict)
    roster, records = report.get('roster', []), report.get('records', [])
    require(type(roster) is list and type(records) is list and len(roster) <= MAX_ROWS and len(records) <= MAX_ROWS)
    status = report.get('status', 'unknown')
    require(status in {'complete', 'incomplete', 'planned', 'unknown'})
    planned, attempted = number(report.get('planned_calls')), number(report.get('attempted_calls'))
    require(attempted is None or attempted == len(records))
    require(planned is None or planned >= len(records))
    known = public_roles(); aliases = {}; roster_out = []; record_out = []; states = {}; seen = set()
    def role_id(name):
        identity(name)
        if name in known:
            return name
        if name not in aliases:
            aliases[name] = f'role-{len(aliases)+1:03d}'
        return aliases[name]
    for row in roster:
        require(type(row) is dict)
        role = role_id(row.get('role')); state = row.get('state'); enabled = row.get('enabled')
        require(role not in states and state in ROSTER_STATES and state != 'unknown' and type(enabled) is bool)
        require((state == 'disabled') == (not enabled))
        states[role] = state
        roster_out.append({'role': role, 'state': state, 'enabled': enabled})
    for row in records:
        require(type(row) is dict)
        role = role_id(row.get('role')); stage = row.get('stage'); outcome = row.get('status')
        require(stage in STAGES and outcome in {'ok', 'failed', 'unavailable', 'unknown'})
        require('truncated' not in row or type(row['truncated']) is bool)
        require((role, stage) not in seen and states.get(role) not in {'disabled', 'not_applicable', 'budget_deferred', 'not_attempted'})
        seen.add((role, stage))
        if role not in states:
            states[role] = 'unknown'; roster_out.append({'role': role, 'state': 'unknown', 'enabled': None})
        if outcome == 'ok':
            text = row.get('text')
            outcome = 'complete' if isinstance(text, str) and text.strip() and row.get('truncated') is not True else 'unknown'
        usage = row.get('usage', {})
        require(type(usage) is dict)
        evidence = {metric: number(usage.get(metric)) for metric in METRICS}
        if 'conflicting_total' in usage:
            require(type(usage['conflicting_total']) is bool)
            if usage['conflicting_total']:
                require(evidence['total_tokens'] is None)
                evidence['conflicting_total'] = True
        validate_usage(evidence)
        record_out.append({'role': role, 'stage': stage, 'status': outcome, **evidence})
    require(len(roster_out) <= MAX_ROWS)
    # API reports explicitly identify themselves with a distinct model count.
    # A complete API panel requires actual independent opinions and one
    # matching moderator synthesis, unlike native reports without this field.
    if status == 'complete' and 'distinct_successful_panel_models' in report:
        count = number(report['distinct_successful_panel_models'])
        independently_successful = [r for r in records if r['stage'] == 'independent' and
                                    r['status'] == 'ok' and isinstance(r.get('text'),str) and
                                    r['text'].strip() and not r.get('truncated')]
        models = {(r.get('provider'),r.get('model')) for r in independently_successful
                  if isinstance(r.get('provider'),str) and r['provider'] and
                     isinstance(r.get('model'),str) and r['model']}
        moderators = [r for r in records if r['stage'] == 'moderator' and r['status'] == 'ok']
        require(count == len(models) and count >= 2 and len(moderators) == 1 and
                isinstance(report.get('verdict'), str) and report['verdict'].strip() and
                moderators[0].get('text') == report['verdict'])
    return {'report_status':status, 'planned_calls':planned, 'attempted_calls':attempted,
            'roster':roster_out, 'records':record_out, 'evidence':'supplied-unverified'}

def validate_usage(row):
    inp, out, total = (number(row[k]) for k in METRICS)
    if total is not None:
        require(not any(v is not None and v > total for v in (inp, out)))
        require(inp is None or out is None or inp + out == total)

def validate_payload(payload):
    require(type(payload) is dict and set(payload) == {'sequence','previous_sha256','report_status',
            'planned_calls','attempted_calls','roster','records','evidence'})
    require(type(payload['sequence']) is int and 1 <= payload['sequence'] <= MAX_SNAPSHOTS)
    prev = payload['previous_sha256']
    require(prev is None or type(prev) is str and DIGEST.fullmatch(prev) is not None)
    require(payload['evidence'] == 'supplied-unverified' and payload['report_status'] in {'complete','incomplete','planned','unknown'})
    known = public_roles(); roles = {}; aliases = set(); seen = set()
    require(type(payload['roster']) is list and type(payload['records']) is list and
            len(payload['roster']) <= MAX_ROWS and len(payload['records']) <= MAX_ROWS)
    planned, attempted = number(payload['planned_calls']), number(payload['attempted_calls'])
    require(planned is None or planned >= len(payload['records']))
    require(attempted is None or attempted == len(payload['records']))
    for row in payload['roster']:
        require(type(row) is dict and set(row) == {'role','state','enabled'})
        role, state, enabled = identity(row['role']), row['state'], row['enabled']
        match = re.fullmatch(r'role-([0-9]{3,4})', role)
        require(role in known or match is not None)
        if match:
            n = int(match.group(1)); require(1 <= n <= MAX_ROWS and role == f'role-{n:03d}'); aliases.add(n)
        require(role not in roles and state in ROSTER_STATES)
        require((state == 'unknown' and enabled is None) or (state != 'unknown' and type(enabled) is bool and (state == 'disabled') == (not enabled)))
        roles[role] = state
    require(aliases == set(range(1, len(aliases)+1)))
    for row in payload['records']:
        required = {'role','stage','status',*METRICS}
        require(type(row) is dict and required <= set(row) <= required | {'conflicting_total'})
        if 'conflicting_total' in row:
            require(row['conflicting_total'] is True and row['total_tokens'] is None)
        role, stage, status = row['role'], row['stage'], row['status']
        require(role in roles and stage in STAGES and status in RECORD_STATES and (role,stage) not in seen)
        require(roles[role] not in {'disabled','not_applicable','budget_deferred','not_attempted'})
        seen.add((role,stage)); validate_usage(row)
    if payload['report_status'] == 'complete':
        require(payload['records'] and planned == attempted == len(payload['records']))
        require(all(row['status'] == 'complete' for row in payload['records']))
        require(any(row['stage'] == 'independent' for row in payload['records']))
        require(all(roles[row['role']] in {'received','unknown'} for row in payload['records']
                    if row['stage'] in {'independent','moderator'}))
        require(all(row['enabled'] is not True or row['state'] == 'received' for row in payload['roster']))
        completed = {row['role'] for row in payload['records'] if row['stage'] in {'independent','moderator'}}
        require(all(row['enabled'] is not True or row['role'] in completed for row in payload['roster']))

def history_fd(path, create=False):
    path = Path(path).absolute()
    if create:
        require(path.name not in {'','.','..'})
        parent = directory_fd(path.parent)
        try:
            try:
                os.mkdir(path.name, 0o700, dir_fd=parent)
            except FileExistsError:
                pass
        finally:
            os.close(parent)
    fd = directory_fd(path)
    try:
        info = os.fstat(fd)
        require(info.st_uid == os.getuid() and info.st_mode & 0o077 == 0)
        return fd
    except BaseException:
        os.close(fd)
        raise

def completed(payload):
    return {(r['role'],r['stage']) for r in payload['records'] if r['status']=='complete'}

def has_aliases(payload):
    return any(row['role'].startswith('role-') for row in payload['roster'])

def read_history(fd):
    names = []
    with os.scandir(fd) as entries:
        for entry in entries:
            require(FILENAME.fullmatch(entry.name) is not None and len(names) < MAX_SNAPSHOTS)
            names.append(entry.name)
    previous = None; snapshots = []; prior_complete = set()
    for sequence, name in enumerate(sorted(names), 1):
        require(name == f'snapshot-{sequence:04d}.json')
        envelope = read_file(fd, name, MAX_SNAPSHOT, private=True)
        require(type(envelope) is dict and set(envelope) == {'schema_version','sha256','payload'} and
                type(envelope['schema_version']) is int and envelope['schema_version'] == 1)
        payload = envelope['payload']; validate_payload(payload)
        require(payload['sequence'] == sequence and payload['previous_sha256'] == previous)
        require(envelope['sha256'] == digest(payload))
        require(sequence == 1 or not (has_aliases(payload) or has_aliases(snapshots[-1]['payload'])))
        require(prior_complete <= completed(payload))
        prior_complete = completed(payload)
        previous = envelope['sha256']; snapshots.append(envelope)
    return snapshots

def save(report, path):
    data = normalize_report(report)
    # Validate report before creating any directory.
    validate_payload(dict(data, sequence=1, previous_sha256=None))
    fd = history_fd(path, create=True)
    try:
        snapshots = read_history(fd)
        require(len(snapshots) < MAX_SNAPSHOTS)
        previous = snapshots[-1] if snapshots else None
        payload = dict(data, sequence=len(snapshots)+1, previous_sha256=previous['sha256'] if previous else None)
        if previous:
            require(not (has_aliases(previous['payload']) or has_aliases(payload)))
            require(completed(previous['payload']) <= completed(payload))
        envelope = {'schema_version':1,'sha256':digest(payload),'payload':payload}
        encoded = canonical(envelope)+b'\n'; require(len(encoded)<=MAX_SNAPSHOT)
        name = f"snapshot-{payload['sequence']:04d}.json"
        new_fd = os.open(name, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600, dir_fd=fd)
        with os.fdopen(new_fd,'wb') as stream:
            stream.write(encoded); stream.flush(); os.fsync(stream.fileno())
        return envelope
    finally:
        os.close(fd)

def plan(envelope):
    payload = envelope['payload']; records = payload['records']; items = []
    for row in payload['roster']:
        role= row['role']; stages=[r for r in records if r['role']==role]
        if row['enabled'] is False or row['state'] in {'disabled','not_applicable'}:
            continue
        if not any(r['stage'] in {'moderator','independent'} for r in stages):
            state = row['state'] if row['state'] in {'not_attempted','failed','unavailable','budget_deferred'} else 'missing'
            items.append({'role':role,'stage':None,'state':state,'action':'review'})
        for r in stages:
            if r['status'] != 'complete':
                items.append({'role':role,'stage':r['stage'],'state':r['status'],'action':'review'})
    return {'schema_version':1,'source_sha256':envelope['sha256'],'sequence':payload['sequence'],
            'dispatch_authorized':False,'items':items,
            'unallocated_planned_calls': None if payload['planned_calls'] is None else payload['planned_calls']-len(records),
            'note':'Review only. No retries or calls authorized. Re-identify anonymous aliases from the explicitly selected cumulative source report. Unallocated calls do not identify a role or stage.'}

def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    for command in ('save','list','view','plan'):
        p=sub.add_parser(command);p.add_argument('--history',required=True,type=Path)
        if command=='save':
            p.add_argument('--report',required=True,type=Path);p.add_argument('--confirm-write',action='store_true')
        elif command in {'view','plan'}:
            p.add_argument('--sequence',type=int)
    args=parser.parse_args(argv)
    try:
        if args.command=='save':
            require(args.confirm_write); result=save(load_report(args.report),args.history)
        else:
            fd=history_fd(args.history)
            try:snapshots=read_history(fd)
            finally:os.close(fd)
            if args.command=='list':
                result={'schema_version':1,'snapshots':[{'sequence':e['payload']['sequence'],'sha256':e['sha256'],'report_status':e['payload']['report_status']} for e in snapshots]}
            else:
                sequence=len(snapshots) if args.sequence is None else args.sequence
                require(1<=sequence<=len(snapshots));e=snapshots[sequence-1]
                require(args.command != 'plan' or sequence == len(snapshots))
                result=e if args.command=='view' else plan(e)
        print(json.dumps(result,ensure_ascii=True,indent=2)); return 0
    except (OSError,ValueError,TypeError,KeyError,UnicodeError,RecursionError):
        print('Session history refused: invalid input, permissions, integrity or path. No calls made.',file=sys.stderr); return 2

if __name__=='__main__':
    raise SystemExit(main())
