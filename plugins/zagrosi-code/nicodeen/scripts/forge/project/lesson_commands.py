"""`lessons select` and `lessons add`: load the lessons one context needs within a budget, and save a new one."""

from __future__ import annotations

import argparse
from typing import Any

from ..core import output as _output
from ..core import wording as _wording
from . import lessons as _lessons
from .rule_limits import LESSON_BUDGET
from .rule_matching import BINDING, select
from .rule_scope import RuleError, Scope, refusal, scope, target_folder


def _loaded_as(match: dict[str, Any]) -> dict[str, Any]:
    """A rule match as `lessons select` names it: by path, or by the words of a lesson's title and `applies_when`."""
    return {**match, "by": "words"} if match["by"] == "title" else match


def _omitted(count: int, binding: int) -> str:
    one = count == 1
    return (f"{count} lesson{'' if one else 's'} that appl{'ies' if one else 'y'} here"
            f"{f' ({binding} MUST or MUST NOT)' if binding else ''} did not fit the {LESSON_BUDGET:,}-byte budget; "
            "work from the lessons returned and select once per start: a later start whose touched files and words "
            f"match fewer lessons can load {'it' if one else 'them'}.")


def _lessons_text(report: dict[str, Any]) -> list[str]:
    """`lessons select --pretty`: each lesson loaded under its file and line, then the warnings and next action. Tabs
    become spaces, and a line holding another control character shows as its repr, as a lesson's text is the
    repository's."""
    lines = [f"Lessons: {len(report['lessons'])} of {report['store']['lessons']} loaded ({report['status']}), "
             f"{report['used']:,} of {report['budget']:,} bytes"]
    for item in report["lessons"]:
        lines += ["", f"{item['source']}:{item['line']} ({item['match']['by']})",
                  *item["text"].expandtabs().split("\n")]
    lines += [f"Warning: {warning}" for warning in report["warnings"]]
    return _wording.printable_lines(lines + ([f"Next: {report['next_action']}"] if "next_action" in report else []))


def matching_lessons(lessons: list[dict[str, Any]], current: Scope) -> list[dict[str, Any]]:
    """The lessons that apply, ranked as rules are. An unscoped one matches by its title and by the `applies_when` that says when it holds."""
    titled = [{**lesson, "title": f"{lesson['title']}\n{lesson['applies_when']}"} for lesson in lessons]
    return select(titled, current.touched, current.context, None, current.folders)[0]


def lessons_command(args: argparse.Namespace) -> int:
    """The lessons one context needs, within a budget no call exceeds: every lesson that can load when all fit;
    otherwise the lessons that apply, MUST and MUST NOT ones first, keeping each that fits what is left. Each group
    holds those matching the touched paths and words, ranked as rules are, then the unmatched unscoped lessons of
    `lessons.md`, which apply across the project, in file order."""
    try:
        target_dir = target_folder(args, None)
        current = scope(None, target_dir, None, "\n".join(args.words), args.touched)
    except RuleError as exc:
        return refusal(exc)
    lessons, warnings, read = _lessons.loadable(target_dir)
    places = {(lesson["source"], lesson["line"]): lesson for lesson in lessons}
    sizes = {place: len(lesson["text"].encode()) for place, lesson in places.items()}
    # A lesson larger than the budget never loads, so no narrower call would reach it.
    fitting = [lesson for place, lesson in places.items() if sizes[place] <= LESSON_BUDGET]
    warnings += [f"{place[0]}: lesson '{lesson['title']}' never loads: its {sizes[place]:,} bytes exceed the "
                 f"{LESSON_BUDGET:,}-byte budget; split it into smaller lessons."
                 for place, lesson in places.items() if sizes[place] > LESSON_BUDGET]
    found = [((item["source"], item["line"]), _loaded_as(item["match"]), item["verdict_required"])
             for item in matching_lessons(fitting, current)]
    seen = {place for place, _, _ in found}
    # Lessons that apply across the project follow the matched ones in each group.
    found += [((lesson["source"], lesson["line"]), {"by": "root"}, lesson["level"] in BINDING) for lesson in fitting
              if (lesson["source"], lesson["line"]) not in seen and not lesson["paths"]
              and lesson["source"] in _lessons.PATHS]
    # A MUST or MUST NOT lesson that applies here never gives way to an advisory one.
    ranked = {place: match for place, match, _ in sorted(found, key=lambda row: not row[2])}
    binding = {place for place, _, required in found if required}
    whole = sum(sizes.values()) <= LESSON_BUDGET
    chosen, used = [], 0
    if whole:
        chosen = [*ranked.items(), *((place, {"by": "store"}) for place in places if place not in ranked)]
        used = sum(sizes.values())
    else:
        for place, match in ranked.items():
            if used + sizes[place] <= LESSON_BUDGET:
                chosen.append((place, match))
                used += sizes[place]
    omitted = len(ranked) - len(chosen) if not whole else 0
    left = len(binding.difference(place for place, _ in chosen))
    return _output.print_json({
        "success": True, "status": "none" if not chosen else "all" if whole else "selected",
        "budget": LESSON_BUDGET, "used": used, "store": {"files": read, "lessons": len(lessons)},
        "touched": current.touched,
        "lessons": [{key: places[place][key] for key in ("title", "source", "line", "text")} | {"match": match}
                    for place, match in chosen],
        "omitted": omitted, "warnings": [*warnings, *current.warnings],
        **({"next_action": _omitted(omitted, left)} if omitted else {})}, text=_lessons_text)


def add_lesson_command(args: argparse.Namespace) -> int:
    try:
        report = _lessons.add(target_folder(args, None), args.title, file=args.file, text=args.text, id=args.id, level=args.level, paths=args.paths,
                              applies_when=args.applies_when, retire_when=args.retire_when)
    except RuleError as exc:
        return refusal(exc)
    except (OSError, ValueError) as exc:
        return _output.print_json({"success": False, "error": str(exc)}, 1)
    return _output.print_json(report)
