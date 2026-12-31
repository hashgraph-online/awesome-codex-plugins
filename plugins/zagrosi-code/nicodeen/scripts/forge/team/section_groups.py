"""Hand a group of a plan's sections to another checkout, which checks it on that exact commit: `section-group`."""
from __future__ import annotations

from datetime import datetime, timezone
import re
import os
from pathlib import Path
import uuid


def _fail(message):
    from ..core import models

    raise models.TeamError('section-group-invalid', message)


def _describe(repo, target, planning, selected, pull_request):
    from . import group_evidence, team_plans

    prepared = team_plans.validate(planning, target)
    canonical = repo.root / prepared['path'] if prepared else planning
    identity = group_evidence.describe(repo, canonical.relative_to(repo.root).as_posix(),
                                       target.relative_to(repo.root).as_posix(), selected, pull_request,
                                       check_checkout=True)
    if prepared and prepared['digest'] != identity['plan_digest']:
        _fail('The prepared plan differs from the committed plan on this checkout.')
    return identity


def _read_handoff(path, repo, target):
    from . import group_evidence

    report = group_evidence.read_report(path)
    identity = group_evidence.validate_identity(repo, report['handoff'], checkout_target=target)
    # Receiving a handoff uses its identity and history. A fresh verify runs only the local argv.
    return identity, _received_history(report, identity['sections'])


def _local_history(planning, selected, repo):
    from ..checks import mutable_inputs
    from ..implement import state
    from . import team_git, team_plans

    path = state.implementation_state_path(planning)
    saved = None
    if path.exists():
        team_plans._no_links(path.parent, planning)
        saved = state.validate_implementation_state(team_git.decode_json(team_plans._read(path, 8 * 1024 * 1024)), path)
    rows = {}
    for name in selected:
        record = (saved or {}).get('completed_sections', {}).get(name)
        row = {'status': 'unknown' if saved is None else 'pending'}
        if isinstance(record, dict):
            row = {'status': 'recorded', 'record_sha256': mutable_inputs.digest(record)}
            result = record.get('verification_result')
            if isinstance(result, dict):
                if result.get('source') in ('captured', 'attestation', 'inspection'):
                    row['verification_source'] = result['source']
                if result.get('outcome') in ('passed', 'failed', 'skipped', 'unknown'):
                    row['verification_outcome'] = result['outcome']
                row['verification_sha256'] = mutable_inputs.digest(result)
            commit = record.get('commit')
            if isinstance(commit, str) and re.fullmatch(r'[0-9a-f]{7,64}', commit):
                raw = team_git._run(repo.root, 'rev-parse', '--verify', f'{commit}^{{commit}}', check=False)
                if raw['returncode'] == 0:
                    row['commit_sha'] = raw['stdout'].strip()
                    row['tree_sha'] = team_git._output(repo.root, 'rev-parse', f"{row['commit_sha']}^{{tree}}")
        rows[name] = row
    return {'sections': rows, 'group_check': None}


def _received_history(record, selected):
    # Sender-supplied summaries can travel again. They never enter implementation state.
    history = record.get('history')
    history = history if isinstance(history, dict) else {}
    reported = history.get('sections')
    reported = reported if isinstance(reported, dict) else {}
    sections = {}
    for name in selected:
        value = reported.get(name)
        row = {'status': 'unknown'}
        if isinstance(value, dict) and value.get('status') in ('recorded', 'pending', 'unknown'):
            row['status'] = value['status']
            if value.get('verification_source') in ('captured', 'attestation', 'inspection'):
                row['verification_source'] = value['verification_source']
            if value.get('verification_outcome') in ('passed', 'failed', 'skipped', 'unknown'):
                row['verification_outcome'] = value['verification_outcome']
            for key, pattern in [('record_sha256', r'[a-f0-9]{64}'), ('verification_sha256', r'[a-f0-9]{64}'), ('commit_sha', r'(?:[a-f0-9]{40}|[a-f0-9]{64})'),
                                 ('tree_sha', r'(?:[a-f0-9]{40}|[a-f0-9]{64})')]:
                if isinstance(value.get(key), str) and re.fullmatch(pattern, value[key]):
                    row[key] = value[key]
        sections[name] = row
    previous = history.get('group_check')
    check = None
    if isinstance(previous, dict):
        run = previous.get('run_id')
        duration = previous.get('seconds')
        if (isinstance(run, str) and re.fullmatch(r'[a-f0-9]{32}', run)
                and type(duration) in (int, float) and 0 <= duration <= 172800
                and type(previous.get('returncode')) is int and type(previous.get('passed')) is bool
                and isinstance(previous.get('command_sha256'), str)
                and re.fullmatch(r'[a-f0-9]{64}', previous['command_sha256'])):
            check = {k: previous[k] for k in ('run_id', 'seconds', 'returncode', 'passed', 'command_sha256')}
    return {'sections': sections, 'group_check': check}


def _check_snapshot(root, expected):
    from ..changes import git_listing
    from . import team_git

    try:
        git_listing.refuse_unseen(root, shared=True)
    except (OSError, ValueError) as exc:  # Status passes over a folder the check closed.
        _fail(f'The verification checkout may hold changes Git cannot see: {git_listing.named_from(root, exc)}')
    if (team_git._output(root, 'rev-parse', 'HEAD') != expected
            or team_git._output(root, 'status', '--porcelain', '--untracked-files=normal')):
        _fail('The verification checkout changed during setup or execution.')


def verify(repo, identity, argv, timeout):
    from ..core import child_process
    from ..core import models
    from ..core.throwaway import ThrowawayFolder
    from . import team_git

    if not argv or not 0 < timeout <= 86400:
        _fail('Supply a local check command after -- and a timeout between 1 and 86400 seconds.')
    with ThrowawayFolder(prefix='forge-section-group-') as private:
        clone = Path(private) / 'checkout'
        team_git._run(Path(private), 'clone', '--shared', '--no-checkout', '--', str(repo.root), str(clone))
        team_git._run(clone, '-c', f'core.hooksPath={Path(private) / "empty-hooks"}',
                      'checkout', '--detach', identity['commit_sha'])
        _check_snapshot(clone, identity['commit_sha'])
        env = {key: value for key, value in os.environ.items() if key not in team_git._REPOSITORY_ENV}
        env['GIT_NO_REPLACE_OBJECTS'] = '1'
        started_at = datetime.now(timezone.utc).isoformat()
        workspace = clone / identity['target_path']
        command = argv
        if os.path.dirname(argv[0]) and not os.path.isabs(argv[0]):
            command = [str(workspace / argv[0]), *argv[1:]]
        observed = child_process.execute(command, workspace, timeout=timeout, inherit_env=False, env=env)
        finished_at = datetime.now(timezone.utc).isoformat()
        try:
            _check_snapshot(clone, identity['commit_sha'])
        except models.TeamError as exc:
            observed['snapshot_error'] = str(exc)
        return {'run_id': uuid.uuid4().hex, 'command': argv, 'started_at': started_at,
                'finished_at': finished_at, **observed}


def run(args):
    from . import group_evidence, team_git, team_workflow
    from ..core import output, storage

    try:
        target = storage.resolve_path(args.target_dir)
        repo = team_git.Repository.discover(target)
        if args.group_action == 'create':
            planning = storage.resolve_path(args.planning_dir)
            selected = team_workflow.group_selection(args.sections)
            identity = _describe(repo, target, planning, selected, args.pr)
            history = _local_history(planning, selected, repo)
        else:
            identity, history = _read_handoff(Path(args.handoff), repo, target)
        result = {'success': True, 'handoff': identity, 'history': history}
        if args.group_action == 'verify':
            argv = args.argv[1:] if args.argv[:1] == ['--'] else args.argv
            observed = verify(repo, identity, argv, args.timeout)
            if args.omit_output:
                observed.pop('stdout', None)
                observed.pop('stderr', None)
            summary = group_evidence.run_summary(observed)
            result.update(success=summary['passed'], verification=observed)
            if observed.get('snapshot_error'):
                result['error'] = observed['snapshot_error']
            history['group_check'] = summary
        return output.print_json(result, 0 if result['success'] else 1)
    except (OSError, ValueError, RuntimeError) as exc:
        return output.print_json({'success': False, 'error': str(exc)}, 1)
