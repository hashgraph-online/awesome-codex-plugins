"""Look at the plan a command names before its handler writes: a record this user cannot open, or a prepared plan gone stale, refuses it.

It runs before every command, so it imports little; `team_plans` loads only for a command that names a plan.
"""

from __future__ import annotations

import os
from collections.abc import Iterator
from pathlib import Path

from ..core import models, policy, storage

# What decides how a command treats a plan. Taken for missing, as a closed one would be, it lets the command write a
# second plan over a run, skip checks the plan requires or go on with work a user must rule on. Of the names one had
# over time, the first present is the one in use.
_RECORDS = (('.zagrosi-project', '.deep-project'), ('sections',), ('reviews',), (policy.STATUS_FILE,), policy.PLAN_FILES,
            policy.PLAN_CONFIGS, ('implementation',), tuple(f'implementation/{name}' for name in policy.PROGRESS_FILES),
            ('implementation/code_review',), ('implementation/verification',))


def _named_paths(args, read=storage.absolute_path_no_follow) -> Iterator[tuple[str, Path]]:
    """The path arguments a command was given, by name, as `read` gives them. The first one picks its planning
    directory; a project set up from a brief alone goes to the current folder."""
    for name in ('planning_dir', 'sections_dir', 'section_file', 'file', 'path'):
        if value := getattr(args, name, None):
            yield name, read(value)
    if args.handler[1] == 'project_setup' and not (args.planning_dir or args.file):
        yield 'planning_dir', read(os.getcwd())


def _plan_folder(name: str, path: Path) -> Path:
    """The planning directory that a path given as the argument `name` belongs to."""
    if name == 'section_file':
        return path.parent.parent
    if name in {'sections_dir', 'file'}:
        return path.parent
    if name == 'path':
        # Before Python 3.14, Path.is_file raises for a path it cannot read; validation reports that path instead.
        if os.path.isfile(path) or path.name in {'zagrosi_implement_config.json', 'deep_implement_config.json',
                                                 'zagrosi_implement_state.json', 'deep_implement_state.json',
                                                 *policy.PROGRESS_FILES}:
            path = path.parent
        return path.parent if path.name in {'sections', 'implementation'} else path
    return path


def check_records(planning: Path) -> None:
    """Refuse a plan holding a record this user cannot open, before a command that takes it for missing writes."""
    for names in _RECORDS:
        path = planning / next((name for name in names if os.path.lexists(planning / name)), names[0])
        try:
            if storage.has_record(path, folder=True):
                try:
                    os.scandir(path).close()
                    os.stat(f'{path}/.')  # Listing a folder needs no permission to open what it holds.
                except NotADirectoryError:
                    path.open('rb').close()
        except FileNotFoundError:
            pass  # Another command has removed it since.
        except OSError as exc:
            raise models.TeamError('planning-unreadable', f'Cannot read {path}: {exc.strerror}.') from exc


def planning_from_args(args) -> Path | None:
    """The planning directory a command's path arguments name, before any validation."""
    return next((_plan_folder(name, path) for name, path in _named_paths(args)), None)


def prepared_plans(given: list[Path], target: Path | None = None) -> list[Path]:
    """The prepared plans among the given paths and the folders above them, each one validated."""
    from . import team_plans

    # Nested contract files may also have ordinary directories named forge-plans.
    # Only validation can identify the actual prepared ancestor.
    candidates = dict.fromkeys([*given, *(parent for path in given for parent in path.parents
                                          if parent.parent.name == 'forge-plans')])
    return [path for path in candidates if team_plans.validate(path, target) is not None]


def check_command(args) -> None:
    """Reject stale prepared inputs before handlers create locks or generated files."""
    if (getattr(args, 'implementation_root', None) or args.handler[0] == 'team.team_commands'
            or getattr(args, 'hook', None) == 'stop'):  # The Stop gate validates its plan itself, to block on an error.
        return

    # Check every path given, and where its links lead, as a command follows them: one may loop, lie in a closed folder
    # or name a prepared plan the first one does not.
    named = [item for read in (storage.absolute_path_no_follow, storage.real_path) for item in _named_paths(args, read)]
    if not named:
        return
    from . import team_plans

    target, refused = getattr(args, 'target_dir', None), None
    try:
        target = storage.resolve_path(target) if target else None
    except OSError as exc:  # The command itself reports it, with a code of its own, unless its plan is a prepared one.
        target, refused = None, exc
    plans = dict.fromkeys(_plan_folder(name, path) for name, path in named)
    prepared = prepared_plans([*(path for _, path in named), *plans], target)
    # A hook reports a closed record itself, and those beside a file read on its own, such as a delivery artifact,
    # belong to no plan.
    alone = args.handler[0] == 'delivery.delivery_artifacts' or args.handler[1] == 'extract_requirements'
    if not alone and getattr(args, 'hooks_action', None) != 'run':
        for plan in plans:
            check_records(plan)
    if not prepared:
        return
    if refused:
        raise refused
    planning = prepared[0]
    handler = args.handler[1]
    if handler in {'project_setup', 'create_split_folders', 'plan_setup',
                   'deep_plan_generate_section_prompts', 'agent_prompts', 'review_board_prompts',
                   'e2e_trial_record', 'write_governance_stubs', 'migrate', 'examples_round', 'examples_record'} or handler in {'extract_requirements', 'codebase_evidence'} and getattr(args, 'write', False):
        raise models.TeamError('team-plan-readonly', 'Author the canonical plan before preparing it; prepared contracts are immutable.')
    for name in ('output', 'output_dir', 'export'):
        if value := getattr(args, name, None):
            if not team_plans.mutable_path(planning, storage.absolute_path_no_follow(value)):
                raise models.TeamError('team-plan-output', 'Prepared-plan output must stay in its private generated-artifact locations.')
