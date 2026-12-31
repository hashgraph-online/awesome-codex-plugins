"""Measure changes and skill trials from reported results, and draft handoffs without posting them: `outcomes`."""

from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
from statistics import median

from ..core import output, storage


def _read(path: Path | str):
    from ..core import models
    from ..team import team_git

    raw = storage.read_no_follow(str(Path(path).absolute()), 4 * 1024 * 1024)
    try:
        return team_git.decode_json(raw)
    except models.TeamError as exc:
        raise ValueError("Supply unambiguous JSON with unique keys.") from exc


def _short(value) -> bool:
    return isinstance(value, str) and value.isprintable() and len(value) <= 200 and bool(value.strip())


def score(changes: list) -> dict:
    """Each change contributes at most once per measure. Unknowns stay unknown."""
    if not isinstance(changes, list) or not changes:
        raise ValueError("Supply a nonempty array of changes.")
    ids = set()
    defects = Counter()
    by_change = []
    observed = affected = reverted = decisions = 0
    metrics = {"latency_ms": [], "reproduce_ms": [], "interventions": []}
    for row in changes:
        if not isinstance(row, dict) or not _short(row.get("id")) or row["id"].strip() in ids:
            raise ValueError("Each change needs a unique identifier.")
        ids.add(row["id"].strip())
        if row.get("reverted") is not None:
            if type(row["reverted"]) is not bool:
                raise ValueError("reverted must be true, false or null.")
            reverted += row["reverted"]
            decisions += 1
        if (causes := row.get("defects")) is not None:
            if not isinstance(causes, list) or not all(_short(cause) for cause in causes):
                raise ValueError("defects must list cause identifiers.")
            observed += 1
            affected += bool(causes)
            by_change.append({cause.strip() for cause in causes})
            defects.update(by_change[-1])
        for name, values in metrics.items():
            value = row.get(name)
            if value is None:
                continue
            types = (int,) if name == "interventions" else (int, float)
            if type(value) not in types or not 0 <= value <= 10**15:
                raise ValueError(f"Invalid {name} observation.")
            values.append(value)
    recurring = {cause for cause, count in defects.items() if count > 1}
    repeat_changes = sum(not causes.isdisjoint(recurring) for causes in by_change)
    return {
        "changes": len(ids),
        "reverts": {"observed": decisions, "count": reverted, "rate": reverted / decisions if decisions else None},
        "defects": {"observed": observed, "affected": affected,
                    "recurring": len(recurring), "repeat_changes": repeat_changes,
                    "repeat_rate": repeat_changes / observed if observed else None},
        **{name: {"observed": len(values), "median": median(values) if values else None}
           for name, values in metrics.items()},
    }


def packet(path: Path, target: Path) -> str:
    """Render only aggregates. Imported history cannot establish current build quality."""
    data = score(_read(path))
    reverts, defects = data["reverts"], data["defects"]
    lines = [f"Local history of {data['changes']} changes."]
    lines.append(f"Reverted {reverts['count']} of {reverts['observed']} observed."
                 if reverts["observed"] else "Revert rate unknown.")
    if defects["observed"]:
        lines.append(f"{defects['recurring']} recurring causes affected {defects['repeat_changes']} "
                     f"of {defects['observed']} observed changes.")
    else:
        lines.append("Recurring causes unknown.")
    for key, label in (("latency_ms", "Latency (ms)"), ("reproduce_ms", "Time to reproduce (ms)"),
                       ("interventions", "Interventions")):
        row = data[key]
        value = row["median"] if row["observed"] else "unknown"
        lines.append(f"{label} median {value} over {row['observed']} observations.")
    return "\n".join(lines)


def _preview(args) -> dict:
    from ..project import features

    if not _short(args.request) or not _short(args.decision):
        raise ValueError("Give a short single-line request reference and open decision.")
    result = features.lookup(storage.existing_path(args.target_dir), args.feature)
    if not result["success"]:
        raise ValueError("Resolve the feature with features lookup before drafting a preview.")
    feature = result["feature"]
    journey = result.get("journey") or {}
    status = journey.get("status", "unverified")
    path = feature.get("driver", feature["entry"])
    if not all(map(_short, (feature["name"], path))):
        raise ValueError("Use a short single-line feature name and path for handoff.")
    return {"note": f"{args.request} · {feature['name']} · {path} · {status} · {args.decision}",
            "journey": journey.get("id"), "receipt_digest": journey.get("receipt_digest"),
            "status": status, "check": journey.get("check"), "argv": journey.get("argv"), "shared": False}


def run(args) -> int:
    try:
        if args.action == "score":
            data = score(_read(args.changes))
        elif args.action in {"intake", "reproduce"}:
            from . import event_intake

            data = event_intake.run(args)
        elif args.action == "preview":
            data = _preview(args)
        else:
            from . import experiments

            spec = _read(args.spec)
            data = experiments.design(spec) if args.action == "design" else experiments.compare(spec, _read(args.runs))
    except (OSError, ValueError, RecursionError, RuntimeError) as exc:
        return output.print_json({"success": False, "error": str(exc)}, 1)
    expected = {"compare": "improved", "reproduce": "reproduced"}.get(args.action)
    success = expected is None or data["status"] == expected
    return output.print_json({"success": success, **data}, 0 if success else 1,
                             text=lambda report: json.dumps(report, indent=2).splitlines())
