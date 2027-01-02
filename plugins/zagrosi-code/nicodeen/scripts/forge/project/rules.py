"""Path-scoped rules: which rules cover a change (`rules select`) and a verdict on each binding one (`rules check`).

The final postflight's `rules` gate reads the verdicts Finish recorded. Rules come from `rule_sources` and are never
written. Selection is deterministic: no model, network or child process runs except Git reading the change.
"""

from __future__ import annotations

import argparse
from typing import Any

from ..core import output as _output
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from . import lessons as _lessons
from . import rule_sources as _rule_sources
from .rule_limits import LESSON_BUDGET, MAX_LIMIT
from .rule_matching import label, one_line, select
from .rule_scope import RuleError, path_inside, refusal, scope, target_folder
from .rule_verdicts import PASSING, RECORD, evaluate, read_verdicts


def _limit(value: str) -> int | None:
    """A cap from 1 to MAX_LIMIT, or None for `all`, which selects every match so any number of MUST rules can be
    checked."""
    text = str(value).strip()
    if text == "all":
        return None
    if not (text.isascii() and text.isdigit() and len(text) <= 3 and 1 <= int(text) <= MAX_LIMIT):
        raise RuleError("rules-bad-limit", f"--limit must be a whole number from 1 to {MAX_LIMIT}, or all, not "
                                           f"{value!r}.")
    return int(text)


def _within_budget(matched: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[str], int]:
    """Matched rules with each lesson that needs no verdict kept while the text of the lessons kept stays within the
    lessons budget, in rank order as `lessons select` keeps them, so lessons that need no verdict never flood the
    list; a MUST or MUST NOT lesson always stays, as it needs a verdict. Also warnings about the budget, and how many
    lessons it left out."""
    kept: list[dict[str, Any]] = []
    warnings: list[str] = []
    used = left = binding = bound = 0
    for entry in matched:
        if _lessons.is_lesson_path(entry["source"]):
            size = len(entry["text"].encode())
            if entry["verdict_required"]:
                binding, bound = binding + 1, bound + size
            elif size > LESSON_BUDGET:
                warnings.append(f"{entry['source']}: the lesson on line {entry['line']} is left out: its {size:,} "
                                f"bytes exceed the {LESSON_BUDGET:,}-byte lessons budget; split it into smaller "
                                "lessons.")
                continue
            elif used + size > LESSON_BUDGET:
                left += 1
                continue
            used += size
        kept.append(entry)
    if left:
        warnings.append(_left_out(left))
    if bound > LESSON_BUDGET:
        warnings.append(_binding_over(binding, bound))
    return kept, warnings, len(matched) - len(kept)


def _left_out(count: int) -> str:
    one = count == 1
    return (f"{count} more lesson{'' if one else 's'} that need{'s' if one else ''} no verdict "
            f"match{'es' if one else ''} here but {'is' if one else 'are'} left out past the "
            f"{LESSON_BUDGET:,}-byte lessons budget.")


def _binding_over(count: int, size: int) -> str:
    if count == 1:
        return (f"The MUST or MUST NOT lesson that matches here holds {size:,} bytes, past the "
                f"{LESSON_BUDGET:,}-byte lessons budget; it is listed, as it needs a verdict. Shorten it to keep "
                "reviews within the budget.")
    return (f"The {count} MUST or MUST NOT lessons that match here hold {size:,} bytes, past the "
            f"{LESSON_BUDGET:,}-byte lessons budget; all are listed, as each needs a verdict. Merge, shorten or "
            "retire some, or narrow their paths, to keep reviews within the budget.")


def select_command(args: argparse.Namespace) -> int:
    try:
        limit = _limit(args.limit)
        if bool(args.planning_dir) != bool(args.stage):
            raise RuleError("rules-bad-arguments", "--planning-dir and --stage go together.")
        planning_dir = _storage.resolve_path(args.planning_dir) if args.planning_dir else None
        target_dir = target_folder(args, planning_dir)
        current = scope(planning_dir, target_dir, args.stage, args.words, args.touched)
        rules, warnings = _rule_sources.load(target_dir)
        matched, budget, dropped = _within_budget(select(rules, current.touched, current.context, None,
                                                         current.folders)[0])
    except RuleError as exc:
        return refusal(exc)
    cut = len(matched) if limit is None else limit
    selected, omitted = matched[:cut], matched[cut:]
    reason = {} if selected else {
        "reason": f"the lessons that match are left out past the {LESSON_BUDGET:,}-byte lessons budget" if dropped
        else "no rule matches the touched files or words" if rules else "no governing rule exists in the target"}
    return _output.print_json({"success": True, "status": "selected" if selected else "none", **reason,
                               "touched": current.touched, "rules": selected, "omitted": omitted,
                               "warnings": [*warnings, *current.warnings, *budget]}, text=_select_text)


def _select_text(payload: dict[str, Any]) -> list[str]:
    """Readable `rules select` output: each selected rule with its level, id, source, why it matched and its text,
    or why none matched."""
    lines = [f"{_policy.PRODUCT} RULES", f"Status: {_wording.plain_status(payload['success'])}"]
    if payload["touched"]:
        lines.append(f"Touched: {', '.join(payload['touched'])}")
    for rule in payload["rules"]:
        match = rule["match"]
        why = (f"by path {match['pattern']} on {match['file']}" if match["by"] == "path"
               else f"by title words {', '.join(match['words'])}")
        lines.append(f"{label(rule)} {why}: {one_line(rule)}")
    if not payload["rules"]:
        lines.append(f"Rules: none, as {payload['reason']}")
    if payload["omitted"]:
        lines.append(f"Omitted: {len(payload['omitted'])}; --limit all lists every match.")
    lines.extend(f"Warning: {warning}" for warning in payload["warnings"])
    return _wording.printable_lines(lines)


def check_command(args: argparse.Namespace) -> int:
    try:
        limit = _limit(args.limit)
        planning_dir = _storage.resolve_path(args.planning_dir)
        target_dir = target_folder(args, planning_dir)
        verdicts = read_verdicts(args.verdicts, target_dir, planning_dir)
        rules, warnings = _rule_sources.load(target_dir)
        known = sorted({rule["id"] for rule in rules if rule["id"] is not None})
        if unknown := [item["id"] for item in verdicts if item["id"] not in known]:
            raise RuleError("rules-unknown-rule", f"No governing rule has the id {', '.join(unknown)}; drop "
                                                  "verdicts for retired or misspelled rules.")
        touched = sorted({path_inside(target_dir, value) for value in args.touched})
        current = scope(planning_dir, target_dir, args.stage, args.words, touched)
        result = evaluate(planning_dir, target_dir, args.stage, current, rules, verdicts, limit)
        if args.stage == "finish":
            # DEC-007: only Finish records verdicts; the final gate checks them against the change it then reads.
            record = {"version": 1, "stage": "finish", "base": current.base, "words": args.words, "limit": limit,
                      "touched": touched, "verdicts": verdicts, "known": known,
                      "quoted": {item["id"]: item["quoted"] for item in result["results"] if item["quoted"]},
                      "checked_at": _storage.now_iso()}
            try:
                with _storage.file_lock(planning_dir / RECORD):
                    _storage.write_json(planning_dir / RECORD, record)
            except OSError as exc:
                raise RuleError("rules-write-failed", f"The rules record cannot be written: {exc}") from exc
    except RuleError as exc:
        return refusal(exc)
    success = result["status"] in PASSING
    return _output.print_json({"success": success, "stage": args.stage, **result,
                               "warnings": [*warnings, *current.warnings, *result["warnings"]]},
                              0 if success else 1)
