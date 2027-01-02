"""Owned-state publication contract; no I/O until a writer requests validation.

Unchanged historical violations are tolerated by merge unit, never by matching
error strings. Task records are indivisible across all their owned maps/lists.
"""
from __future__ import annotations

import json
import re
import warnings
from typing import Mapping, Optional

from .schema_validator import load_schema, validate_document

TASK_RECORD_MAPS = (
    'task_status', 'task_status_reasons', 'task_decision_facts', 'task_check_findings',
    'task_batch_check', 'task_own_text', 'task_own_check_note', 'task_batch_check_accepted',
    'task_batch_check_repeats', 'task_check_trees', 'implement_task_reset_at',
    'human_task_decisions', 'dependency_overrides', 'apply_fix_batch_checks',
)
TASK_RECORD_LISTS = ('task_own_check_ran',)
PHASE_RECORD_MAPS = ('phases_completed', 'phases_started', 'phases_skipped')
WHOLE_UNITS = (
    ('task_titles', 'implement_task_ids', 'implement_human_task_ids', 'implement_task_depends_on'),
    ('plan_hash', 'plan_changed'),
)


class StateContractError(ValueError, OSError):
    """Candidate was rejected; the last published state and journal still stand."""
    def __init__(self, errors: list[str]):
        self.errors = errors
        self.candidate: object = None
        super().__init__('State publication refused: ' + '; '.join(errors) +
                         '. Existing state is unchanged; completed file edits are not rolled back.')


def _same(left: object, right: object) -> bool:
    # JSON equality must distinguish bool from number, including inside records.
    return json.dumps(left, sort_keys=True, allow_nan=False) == json.dumps(right, sort_keys=True, allow_nan=False)


def _task(doc: Mapping[str, object], task: str, maps=TASK_RECORD_MAPS, lists=TASK_RECORD_LISTS) -> dict[str, object]:
    result = {key: value[task] for key in maps
              if isinstance(value := doc.get(key), dict) and task in value}
    result.update({key: task in value for key in lists
                   if isinstance(value := doc.get(key), list)})
    return result


def _by_path(value: object) -> Optional[dict[str, object]]:
    if not isinstance(value, list):
        return None
    result: dict[str, object] = {}
    for entry in value:
        if not isinstance(entry, dict) or not isinstance(entry.get('path'), str) or entry['path'] in result:
            return None
        result[entry['path']] = entry
    return result


def _map_units(doc: Mapping[str, object], keys: tuple[str, ...]) -> dict[str, object]:
    return {key: doc[key] for key in keys if key in doc}


def validate_publication(candidate: object, previous: Optional[dict], *, partial: bool = False) -> None:
    """Reject new/replaced invalid units. ``partial`` names raw bookkeeping input.

    Partial documents omit manager identity fields; every present owned value is
    still checked. Only tracking/metrics callers declare that creation contract.
    Existing historical omissions remain allowed, with a warning.
    """
    schema = load_schema('state_file.schema.json')
    try:
        json.dumps(candidate, allow_nan=False)
    except (TypeError, ValueError) as exc:
        raise StateContractError([f'<root>: not JSON serializable: {exc}']) from exc
    if not isinstance(candidate, dict):
        raise StateContractError(['<root>: expected object'])
    old = previous if isinstance(previous, dict) else {}
    errors: list[str] = []
    preserved: list[str] = []
    for key in schema['required']:
        if key not in candidate:
            problem = f'{key}: missing required field'
            if previous is not None and key not in old:
                preserved.append(problem)
            elif not partial:
                errors.append(problem)
    properties = schema.get('properties', {})
    patterns = schema.get('patternProperties', {})
    for key, value in candidate.items():
        fragments = ([properties[key]] if key in properties else []) + [
            sub for pattern, sub in patterns.items() if re.search(pattern, key)]
        if not fragments:
            continue  # unknown extensions remain open
        # Per-entry maps are merge units. A changed sibling is unrelated, except
        # task maps: any task field change replaces the entire task record.
        for fragment in fragments:
            if key == 'tracked_files' and (paths := _by_path(value)) is not None and (old_paths := _by_path(old.get(key, []))) is not None:
                for member, item in paths.items():
                    problems = validate_document(item, fragment['items'], f'{key}[{member}]', schema)
                    unchanged = member in old_paths and _same(old_paths[member], item)
                    (preserved if unchanged else errors).extend(problems)
                problems = validate_document(value, {k: v for k, v in fragment.items() if k != 'items'}, key, schema)
            elif key == 'metrics' and isinstance(value, dict):
                old_metrics = old.get(key, {})
                for phase, rows in value.items():
                    old_rows = old_metrics.get(phase) if isinstance(old_metrics, dict) else None
                    row_schema = next((sub for pattern, sub in fragment['patternProperties'].items() if re.search(pattern, phase)), None)
                    if row_schema is None or not isinstance(rows, list):
                        problems = validate_document({phase: rows}, fragment, key, schema)
                        (preserved if _same(rows, old_rows) else errors).extend(problems)
                        continue
                    for index, row in enumerate(rows):
                        problems = validate_document(row, row_schema['items'], f'{key}.{phase}[{index}]', schema)
                        unchanged = isinstance(old_rows, list) and index < len(old_rows) and _same(old_rows[index], row)
                        (preserved if unchanged else errors).extend(problems)
                    errors.extend(validate_document(rows, {k: v for k, v in row_schema.items() if k != 'items'}, f'{key}.{phase}', schema))
                problems = validate_document(value, {k: v for k, v in fragment.items() if k not in ('patternProperties', 'additionalProperties')}, key, schema)
            elif isinstance(value, dict) and fragment.get('type') == 'object' and isinstance(fragment.get('additionalProperties'), dict):
                for member, item in value.items():
                    problems = validate_document(item, fragment['additionalProperties'], f'{key}.{member}', schema)
                    old_map = old.get(key)
                    unchanged = isinstance(old_map, dict) and member in old_map and _same(old_map[member], item)
                    if key in TASK_RECORD_MAPS:
                        unchanged = unchanged and _same(_task(old, member), _task(candidate, member))
                    elif key in PHASE_RECORD_MAPS:
                        unchanged = unchanged and _same(_task(old, member, PHASE_RECORD_MAPS, ()), _task(candidate, member, PHASE_RECORD_MAPS, ()))
                    for unit in WHOLE_UNITS:
                        if key in unit:
                            unchanged = unchanged and _same(_map_units(old, unit), _map_units(candidate, unit))
                    (preserved if unchanged else errors).extend(problems)
                # Object-level constraints (currently none except type) still
                # apply; child errors are handled above by entry identity.
                shallow = {k: v for k, v in fragment.items() if k != 'additionalProperties'}
                problems = validate_document(value, shallow, key, schema)
            else:
                problems = validate_document(value, fragment, key, schema)
            unchanged = key in old and _same(old[key], value)
            # A malformed record container has no separable member identity.
            if key in TASK_RECORD_MAPS and not isinstance(value, dict):
                unchanged = unchanged and _same(_map_units(old, TASK_RECORD_MAPS + TASK_RECORD_LISTS), _map_units(candidate, TASK_RECORD_MAPS + TASK_RECORD_LISTS))
            if key in PHASE_RECORD_MAPS and not isinstance(value, dict):
                unchanged = unchanged and _same(_map_units(old, PHASE_RECORD_MAPS), _map_units(candidate, PHASE_RECORD_MAPS))
            for unit in WHOLE_UNITS:
                if key in unit:
                    unchanged = unchanged and _same({k: old[k] for k in unit if k in old}, {k: candidate[k] for k in unit if k in candidate})
            (preserved if unchanged else errors).extend(problems)
    if errors:
        raise StateContractError(errors)
    if preserved:
        warnings.warn('Preserved legacy state violations: ' + '; '.join(preserved), UserWarning, stacklevel=2)
