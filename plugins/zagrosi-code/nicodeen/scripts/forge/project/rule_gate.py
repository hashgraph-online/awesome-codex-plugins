"""The final postflight's `rules` gate: the verdicts Finish recorded, held against the change as it now reads."""

from __future__ import annotations

import functools
import json
from pathlib import Path
from typing import Any

from . import lessons as _lessons
from . import rule_sources as _rule_sources
from .rule_limits import DEFAULT_LIMIT, MAX_LIMIT
from .rule_matching import BINDING
from .rule_scope import RuleError, scope
from .rule_verdicts import (MAX_VERDICT_BYTES, NO_RULES, PASSING, RECORD, RULED, SIDES, binding_count, decision_rows,
                            evaluate, listed_verdicts, ruling_problem, unique_keys)

# DEC-010: the first implement-setup writes this key, so a run without it started before the gate and only warns.
CONFIG_KEY = "rules_gate"
# The record holds the verdicts beside the words, touched paths and rule ids the check selected with.
MAX_RECORD_BYTES = 4 * MAX_VERDICT_BYTES
RECORD_KEYS = frozenset({"version", "stage", "base", "words", "limit", "touched", "verdicts", "known", "quoted",
                         "checked_at"})

UNREAD_HINT = ("Tell the user which rule file or ADR to fix for each warning under unread, as nicodeen never edits "
               "them, then run rules check --stage finish again.")


def _strings(value: object) -> bool:
    return isinstance(value, list) and all(isinstance(item, str) for item in value)


def _record(planning_dir: Path) -> dict[str, Any] | None:
    """Finish's record, read strictly as a regular file of at most MAX_RECORD_BYTES; None before any check."""
    from ..delivery.attestation import read_regular

    path = planning_dir / RECORD
    if not path.exists() and not path.is_symlink():
        return None
    try:
        record: object = json.loads(read_regular(path, MAX_RECORD_BYTES).decode("utf-8"), object_pairs_hook=unique_keys)
    except (OSError, UnicodeDecodeError, ValueError, RecursionError) as exc:
        raise RuleError("rules-bad-record", f"{path} cannot be read: {exc}") from exc
    if (not isinstance(record, dict) or set(record) != RECORD_KEYS or type(record["version"]) is not int
            or record["version"] != 1 or record["stage"] != "finish" or not isinstance(record["words"], str)
            or not isinstance(record["base"], (str, type(None))) or not isinstance(record["checked_at"], str)
            or not (record["limit"] is None or (type(record["limit"]) is int and 1 <= record["limit"] <= MAX_LIMIT))
            or not _strings(record["touched"]) or not _strings(record["known"])
            or not isinstance(record["quoted"], dict)
            or not all(isinstance(side, str) and side in SIDES for side in record["quoted"].values())):
        raise RuleError("rules-bad-record", f"Unexpected rules record: {path}")
    listed_verdicts({"verdicts": record["verdicts"]}, "rules-bad-record", str(path))
    return record


def _dropped(planning_dir: Path, record: dict[str, Any], binding: set[str]) -> list[str]:
    """A warning for each conflicting or requires_decision verdict the check recorded whose rule no longer binds, as
    after Learn retires it, and which no user ruling settles: the gate never judges it again."""
    rows = functools.cache(lambda: decision_rows(planning_dir))
    return [f"{item['id']} no longer binds, so its {item['verdict']} verdict is dropped without the user's ruling."
            for item in record["verdicts"] if item["verdict"] in RULED and item["id"] not in binding
            and ruling_problem(item["id"], item.get("ruling"), rows()) is not None]


def _started_before(planning_dir: Path) -> bool:
    """Whether this run was set up before the rules gate, which its implementation config shows."""
    from ..implement.state import load_implementation_config

    try:
        return not load_implementation_config(planning_dir).get(CONFIG_KEY)
    except (OSError, ValueError) as exc:
        raise RuleError("rules-bad-config", f"The implementation config cannot be read: {exc}") from exc


def _unread(count: int) -> str:
    return f"blocked: {count} rule source warning{'' if count == 1 else 's'} may hide rules"


def gate_report(planning_dir: Path, target_dir: Path) -> dict[str, Any]:
    """The final postflight's check of Finish's recorded verdicts against the change as it now reads. Rule file or
    ADR text that was not read may hold a rule, so the gate fails closed on it, except in runs set up before the
    gate."""
    try:
        record = _record(planning_dir)
        rules, warnings, unread = _rule_sources.scan(target_dir)
        # Read only when needed: a run set up before the gate passes what the gate would hold it to.
        pre_gate = functools.cache(lambda: record is None and _started_before(planning_dir))
        binding = {rule["id"] for rule in rules if rule["level"] in BINDING}
        if record is not None:
            warnings.extend(_dropped(planning_dir, record, binding))
        if not binding:
            # Advisory rules need no verdict, so the gate reads no change for them.
            if unread and not pre_gate():
                return {"success": False, "state": _unread(len(unread)), "next_action": UNREAD_HINT,
                        "unread": unread, "warnings": warnings}
            return {"success": True, "state": NO_RULES, "warnings": warnings}
        verdicts, text, limit, touched, sides, waiting = [], "", DEFAULT_LIMIT, [], {}, {}
        if record is not None:
            # Learn writes lessons after the check, so a lesson the check never saw waits for the next run; a
            # verdict whose rule no longer binds is dropped.
            known = set(record["known"])
            waiting = {rule["id"]: rule["level"] for rule in rules if _lessons.is_lesson_path(rule["source"])
                       and rule["id"] is not None and rule["id"] not in known}
            rules = [rule for rule in rules if rule["id"] not in waiting]
            verdicts = [item for item in record["verdicts"] if item["id"] in binding]
            text, limit, touched, sides = record["words"], record["limit"], record["touched"], record["quoted"]
        current = scope(planning_dir, target_dir, "finish", text, touched)
        # Verdicts given against another base judged another change.
        moved = record is not None and record["base"] != current.base
        result = evaluate(planning_dir, target_dir, "finish", current, rules, [] if moved else verdicts, limit,
                          sides)
        success, hint, state = result["status"] in PASSING, None, result["summary"]
        if not success and pre_gate():
            missing = len(result["problems"]) + len(result["unchecked"])
            success, result["summary"] = True, (f"pre-gate: {binding_count(missing)} not checked; this run started before "
                                                "the rules gate")
            state = result["summary"]
            warnings.append(result["summary"])
        elif not success and record is None:
            hint = "Record verdicts with rules check --stage finish."
        elif moved and not success:
            hint = "The check read the change from another base: run rules check --stage finish again."
        elif not success:
            hint = "Fix each problem or record new verdicts, then run rules check --stage finish again."
        blocked = bool(unread) and not pre_gate()
        if blocked:
            if success:
                state = f"{_unread(len(unread))}; {state}"
            success, hint = False, " ".join(filter(None, (hint, UNREAD_HINT)))
        # The state stays the check's own summary; what the gate adds goes beside it.
        held = [identifier for identifier, level in waiting.items() if level in BINDING]
        if held:
            warnings.append(f"{', '.join(held)} written after the check wait{'s' if len(held) == 1 else ''} for the "
                            "next run")
    except RuleError as exc:
        return {"success": False, "error_code": exc.code, "error": str(exc)}
    return {"success": success, "state": state, **result, **({"next_action": hint} if hint else {}),
            **({"unread": unread} if blocked else {}), "warnings": [*warnings, *current.warnings, *result["warnings"]]}
