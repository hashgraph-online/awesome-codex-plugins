"""The `parallel` commands: build one plan with several agents at once, and check what each of them claims."""

from __future__ import annotations

import argparse
from importlib import import_module
from typing import Any

from ..core import models as _models
from ..core import output as _output
from ..core import storage as _storage
from ..core import wording as _wording
from ..core.command_args import command
from . import parallel_choice as _choice
from . import parallel_hosts as _hosts


def act(args: argparse.Namespace) -> int:
    """Run a command, and answer with the reason when it cannot do its work."""
    module, name = args.act
    try:
        return getattr(import_module(f".{module}", __package__), name)(args)
    except _choice.ChoiceError as exc:
        return _output.print_json(exc.payload, 1)
    except _models.PlanningDepthError:
        raise
    except (OSError, ValueError) as exc:
        return _output.print_json({"success": False, "error": str(exc)}, 1, text=lambda answer: [answer["error"]])


def plan(args: argparse.Namespace) -> int:
    where = {"project_dir": str(_storage.resolve_path(args.project_dir))} if args.project_dir else {"planning_dir": str(_storage.resolve_path(args.planning_dir))}
    plans, others = _choice.plans(args)
    work = _choice.OpenWork(plans, share=args.share, apart=args.apart)
    pay = work.pays(args.workers)
    workers = args.workers or pay.enough
    now, waits = work.now(workers)
    layers = work.layers()
    stuck = sorted(set(work.tasks) - {name for layer in layers for name in layer})
    carried = {found.name(section): home for found in plans for section, home in found.readiness.get("carried_sections", {}).items()}
    report: dict[str, Any] = {
        "success": not stuck and not work.lost, **where,
        "completed_sections": sorted(found.name(section) for found in plans for section in found.readiness["completed_sections"]),
        **({"carried_sections": carried} if carried else {}),
        "layers": layers, "blocked_or_cyclic": stuck, "unproven_sections": work.ruled, "unknown_dependencies": work.lost,
        "workers": workers, "now": now, "waiting": [{"section": item.section, "for": item.on, "why": item.why} for item in waits],
        "collisions": [{"sections": [item.left, item.right], "path": item.path, "why": item.why, "apart": item.apart} for item in work.collisions],
        "pays": pay._asdict(), **({"other_units": others} if others else {}), **({"notes": work.notes} if work.notes else {}),
    }
    if pay.worth and report["success"]:
        flags = [("--workers", str(workers)), *(("--share", path) for path in args.share), *(("--apart", path) for path in args.apart)]
        report["next_command"] = _wording.shell_command(command("parallel", "run", *_choice.named(args), *(part for flag in flags for part in flag), *_hosts.named()))
    return _output.print_json(report, 0 if report["success"] else 1, text=_plan_text)


def _plan_text(report: dict[str, Any]) -> list[str]:
    lines = []
    if report["now"]:
        lines += [f"Can start now ({len(report['now'])} of {_wording.plural(report['workers'], 'worker')}):", *(f"  {name}" for name in report["now"])]
    waits = [*(f"  {item['section']}: {_choice.Wait(item['section'], item['for'], item['why']).text}" for item in report["waiting"]),
             *(f"  {unit}: {why}" for unit, why in report.get("other_units", {}).items())]
    lines += ["Wait:", *waits] if waits else []
    meet: dict[str, list[str]] = {}
    for item in report["collisions"]:
        if not item["apart"]:
            meet[item["path"]] = list(dict.fromkeys([*meet.get(item["path"], []), *item["sections"]]))
    if meet:
        most = sorted(meet.items(), key=lambda item: -len(item[1]))
        lines += ["Will meet in files that not all of them name. Each adds its own lines there, and the later one settles what the merge cannot:",
                  *(f"  {path}: {_choice.listed(names) if len(names) < 4 else f'{len(names)} sections'}" for path, names in most[:5]),
                  *([f"  and {_wording.plural(len(most) - 5, 'more file')}"] if len(most) > 5 else [])]
    lines += report.get("notes", [])
    pay = report["pays"]
    lines.append(f"Worth it: {pay['why']}." if pay["worth"] else f"Not worth it: {pay['why']}.")
    if "next_command" in report:
        lines.append(f"Start with: {report['next_command']}")
    return lines
