"""Refuse a build command that the team's claims do not cover."""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from ..checks import compatibility
from ..core import models, policy, storage
from ..implement import actions
from ..install import hosts
from ..plan import ownership, sections
from . import team_state


def _repo_paths(target: Path, root: Path, paths) -> list[str]:
    try:
        prefix = target.resolve().relative_to(root.resolve())
    except ValueError as exc:
        raise models.TeamError('team-target-outside', 'The plan target must be inside the team repository.') from exc
    names = team_state.normalize_paths(list(paths))
    return team_state.normalize_paths([(prefix / name).as_posix() for name in names], root=root)


def group_selection(names) -> list[str]:
    if (not isinstance(names, list) or not 0 < len(names) <= 99
            or any(not isinstance(name, str) or not policy.SECTION_RE.fullmatch(name) for name in names)
            or len(set(names)) != len(names)):
        raise models.TeamError('team-invalid-plan', 'Choose distinct, valid section names for the group.')
    return sorted(names)


def selector_args(selected):
    if isinstance(selected, list):
        return ['--sections', *selected]
    return ['--section', selected] if selected else []


def board_section(selected):
    # Existing board readers understand a canonical plan read and exact write paths.
    return None if isinstance(selected, list) else selected


def _plan_key(planning: Path, target: Path, section: str | list[str] | None) -> str:
    identity = json.dumps([str(planning), str(target), section], separators=(',', ':'))
    return hashlib.sha256(identity.encode()).hexdigest()


def plan_scope(planning: Path, target: Path, repo_root: Path, section: str | list[str] | None, *, prepared,
                contracts: dict[str, str] | None = None) -> tuple[str, list[str]]:
    """Derive scope using the contract validated in this same observation."""
    planning, target, repo_root = planning.resolve(), target.resolve(), repo_root.resolve()
    progress = sections.check_section_progress(planning)
    known = progress.get('sections', [])
    names = [section] if section else known
    if isinstance(section, list):
        names = group_selection(section)
    if progress.get('state') != 'complete' or not known or not set(names).issubset(known):
        raise models.TeamError('team-invalid-plan', 'Choose a complete section manifest and a known section.')
    contracts = {} if contracts is None else contracts
    paths = []
    for name in names:
        if name not in contracts:
            contracts[name] = storage.read_text(planning / 'sections' / f'{name}.md')
        declared = ownership.extract_section_owned_paths(contracts[name])
        if not declared:
            raise models.TeamError('team-unknown-scope', 'Declare owned paths before reserving implementation work.', section=name)
        paths.extend(declared)
    repo_paths = _repo_paths(target, repo_root, sorted(set(paths)))
    if prepared is None and planning.is_relative_to(repo_root):
        repo_paths.append(planning.relative_to(repo_root).as_posix())
    return _plan_key(planning, target, section), team_state.normalize_paths(sorted(set(repo_paths)), root=repo_root)


def binding_scope(planning: Path, target: Path, section: str | list[str] | None, bindings: dict, *, actor=None):
    """Prefer the selected section, then its whole-plan binding for the same actor."""
    planning, target = planning.resolve(), target.resolve()
    candidates = [section]
    if isinstance(section, str):
        candidates.extend(binding['sections'] for binding in bindings.values()
                          if isinstance(binding, dict) and section in binding.get('sections', [])
                          and _plan_key(planning, target, binding['sections']) in bindings)
    if section is not None:
        candidates.append(None)
    for selected in candidates:
        binding = bindings.get(_plan_key(planning, target, selected))
        if binding is None:
            continue
        if actor is not None and (not isinstance(binding, dict) or
                (binding.get('session_id'), binding.get('generation')) != actor):
            continue
        return binding, selected
    return None, section


def declared_dependencies(contracts: dict[str, str], target: Path, repo_root: Path) -> dict | None:
    """Parse each bound section once; absence is unknown, malformed input is not."""
    paths, complete = [], True
    for name, text in contracts.items():
        try:
            declaration = compatibility.parse_declaration(text)
        except ValueError as exc:
            raise models.TeamError('team-invalid-plan', f'Invalid Compatibility declaration in {name}: {exc}',
                                   section=name) from exc
        if declaration is None or declaration['mode'] == 'not_required':
            complete = False
        else:
            paths.extend(declaration['source_paths'])
            paths.extend(declaration.get('source_moves', {}).values())
            paths.extend(declaration['check_paths'])
    return {'paths': _repo_paths(target, repo_root, sorted(set(paths))), 'complete': complete} if paths else None


def check_dependencies(row: dict, declared: dict | None) -> None:
    if row.get('dependencies') != declared:
        raise models.TeamError('team-dependency-binding',
                               'Declared inputs changed; explicitly refresh this task\'s actual plan binding before continuing.')


def guard(planning: Path, target: Path, section: str | list[str] | None = None, *, required_paths=()) -> dict | None:
    """Return None for solo work; configured work needs a fresh matching claim."""
    from ..parallel import parallel_marker
    from . import team, team_plans

    if parallel_marker.read(target):
        return None  # A parallel worker's coordinator holds the claim.
    scope_args = ['--planning-dir', str(planning)] + selector_args(section)

    def command(action, *args):
        return actions.command('team', action, '--target-dir', str(target), *args)

    commands = {'team_status': command('status')}
    try:
        prepared = team_plans.validate(planning, target)
        context = team.read_context(target)
        if context is None:
            return None
        repo, checkout = context['repo'], context['checkout']
        snapshot = context['snapshot']
        contracts = {}
        _, required = plan_scope(planning, target, repo.root, section, prepared=prepared, contracts=contracts)
        extra_paths = _repo_paths(target, repo.root, required_paths)
        bindings = checkout.get('bindings', {})
        binding, bound_section = binding_scope(planning, target, section, bindings)
        if section is not None and (binding is None or section != bound_section):
            plan_scope(planning, target, repo.root, bound_section if binding else None, prepared=prepared, contracts=contracts)
        binding_args = ['--planning-dir', str(planning)] + selector_args(bound_section)
        if binding is None:
            candidates = [{'id': identity, **row} for identity, row in snapshot.board['sessions'].items()
                          if (row['participant_id'], row['checkout_id'], row['generation']) == (
                              context['state']['participant_id'], checkout['checkout_id'],
                              checkout['sessions'].get(identity))]
            if candidates:
                for row in candidates:
                    name = 'team_update' if len(candidates) == 1 else f"team_update_{row['id']}"
                    paths = sorted(set(row['paths'] + extra_paths))
                    path_args = [value for path in paths for value in ('--path', path)]
                    commands[name] = command('update', '--session', row['id'], '--generation', row['generation'],
                                             *scope_args, *path_args)
                message = ('Bind the existing task to this plan and target before working.' if len(candidates) == 1 else
                           'Choose which existing task to bind to this plan and target before working.')
                raise models.TeamError('team-binding-required', message,
                                          candidates=[{key: row[key] for key in ('id', 'generation', 'host', 'task', 'state')}
                                                      for row in candidates])
            path_args = [value for path in extra_paths for value in ('--path', path)]
            commands['team_start'] = command('start', '--task', '<task>', '--host', hosts.detect_host(), *scope_args, *path_args)
            raise models.TeamError('team-binding-required', 'Start a team session for this plan and target before working.')
        if not isinstance(binding, dict) or any(
            not isinstance(binding.get(name), str) or not re.fullmatch(r'[a-f0-9]{32}', binding[name])
            for name in ('session_id', 'generation')
        ):
            raise models.TeamError('team-local-state', 'The saved plan binding is invalid; preserve local state before recovery.')
        session_id, generation = binding['session_id'], binding['generation']
        identity = ['--session', session_id, '--generation', generation]
        path_args = [value for path in extra_paths for value in ('--path', path)]
        commands['team_check'] = command('check', *identity, *scope_args, *path_args)
        commands['team_update'] = command('update', *identity, *binding_args, *path_args)
        required = sorted(set(required + extra_paths))
        try:
            checked = team.check(context, session_id, generation=generation, paths=required)
        except models.TeamError as exc:
            if exc.code == 'team-no-reservation':
                # This error follows the ownership and checkout checks. Binding
                # alone must not resume a handoff; offer an explicit user choice.
                row = snapshot.board['sessions'][session_id]
                if row['state'] == 'handoff':
                    paths = sorted(set(row['paths'] + extra_paths))
                    resume_paths = [value for path in paths for value in ('--path', path)]
                    commands['team_resume'] = command('update', *identity, *binding_args, *resume_paths,
                                                      '--state', 'working')
                    raise models.TeamError(exc.code, 'This task is handed off. If you choose to resume it, run team_resume before working.') from exc
            raise
        if prepared is not None and checked['session'].get('plan') != {**prepared, 'section': board_section(bound_section)}:
            raise models.TeamError('team-plan-binding', 'Update the team session to bind this prepared contract and section before working.')
        if checked.get('protocol_version') in (2, 4):
            check_dependencies(checked['session'], declared_dependencies(contracts, target, repo.root))
        return {'success': True, 'session_id': session_id, 'generation': generation,
                'revision': snapshot.revision, 'paths': required,
                **{key: checked[key] for key in ('protocol_version', 'dependency_awareness') if key in checked}}
    except models.TeamError as exc:
        if exc.code in {'join_required', 'team-join-required'}:
            commands['team_join'] = command('join', '--remote', '<remote-name>', '--name', '<display-name>')
        return {'success': False, 'error_code': exc.code, 'error': str(exc),
                'details': exc.details, 'next_action': str(exc), 'commands': commands}
