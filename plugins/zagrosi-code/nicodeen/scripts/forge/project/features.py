"""Read a project's feature map. A journey declaration owns its check and evidence."""
from __future__ import annotations

from collections.abc import Callable
import json
from pathlib import Path
import re
from subprocess import TimeoutExpired
from typing import Any
import unicodedata

from ..core import output, storage, wording
from ..core.policy import FEATURE_MAP, SECTION_RE

SHOWN = 5  # Requirements of an adopted area that --pretty shows in full.
BINDING = {"plan", "section", "journey"}
FIELDS = BINDING | {"name", "aliases", "entry", "area", "driver", "route", "controls", "prerequisites",
                    "readiness", "cleanup"}
Join = Callable[[Path, list[dict[str, Any]], dict[str, list[dict[str, Any]]]], Callable[[dict[str, Any] | None, str], dict[str, Any]]]


def _key(text: str) -> str:
    # Route punctuation and case can change the destination.
    text = text.strip()
    if text.startswith("/"):
        return text
    return " ".join(re.findall(r"[^\W_]+", unicodedata.normalize("NFC", text).casefold()))


def _index(rows) -> dict[str, list[dict]]:
    from ..team.team_state import is_plain_text

    if not isinstance(rows, list) or not rows:
        raise ValueError("Supply a nonempty array of features.")
    index = {}
    names = set()
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict) or not {"name", "entry"} <= row.keys():
            raise ValueError(f"Feature {i} needs a name and entry.")
        if extra := row.keys() - FIELDS:
            raise ValueError(f"Feature {i} has unsupported fields: {', '.join(sorted(extra))}.")
        if BINDING.intersection(row) and not BINDING <= row.keys():
            raise ValueError(f"Feature {i} needs plan, section and journey together.")
        for field in row.keys() - {"aliases"}:
            if not is_plain_text(row[field], 1024):
                raise ValueError(f"Feature {i} needs plain text in {field}.")
        aliases = row.get("aliases", [])
        if not isinstance(aliases, list) or not all(is_plain_text(name, 256) for name in aliases):
            raise ValueError(f"Feature {i} needs a list of aliases.")
        keys = {_key(name) for name in [row["name"], *aliases]}
        if "" in keys or any(key.startswith("/") for key in keys):
            raise ValueError(f"Feature {i} needs names and aliases containing words. Use route for paths.")
        if (route := row.get("route")) is not None:
            if not re.fullmatch(r"/(?!/)[^\s\\]*", route):
                raise ValueError(f"Feature {i} needs a local route such as /orders.")
            keys.add(route)
        if _key(row["name"]) in names:
            raise ValueError(f"Feature {i} repeats a feature name.")
        names.add(_key(row["name"]))
        for key in keys:
            index.setdefault(key, []).append(row)
    return index


def _declaration(target: Path, row: dict) -> dict | None:
    from ..adopt import observed
    from ..changes import change_snapshot
    from . import journeys
    from ..core import plan_blocks
    from ..core.managed_path import check_managed_path

    def require(path):
        if not check_managed_path(target, path, single_link=True):
            raise ValueError(f"Missing {path.relative_to(target).as_posix()}. Repair its reference in {FEATURE_MAP}.")

    def resolve(field):
        try:
            return target / change_snapshot._path(row[field])
        except ValueError as exc:
            raise ValueError(f"Use a project-relative {field} path instead of {row[field]!r}.") from exc

    require(resolve("entry"))
    if "driver" in row:
        require(resolve("driver"))
    if "area" in row:
        require(spec := resolve("area") / "spec.md")
        if not observed.is_observed(storage.read_text(spec)):
            raise ValueError(f"{row['area']} is no adopted area. Repair its reference in {FEATURE_MAP}.")
    if "plan" not in row:
        return None
    planning = target if row["plan"] == "." else resolve("plan")
    section, name = row["section"], row["journey"]
    # The manifest loader reads every listed section, including siblings of this one.
    folder = planning / "sections"
    index = folder / "index.md"
    require(index)
    members, _ = plan_blocks.parse_numbered_manifest(storage.read_text(index), "SECTION_MANIFEST",
                                                     SECTION_RE, prefix="section-")
    for member in members:
        require(folder / f"{member}.md")
    cases = journeys.for_section(planning, section)
    if name not in cases:
        raise ValueError(f"Declare journey {name} in {section} or repair the map.")
    return cases[name]


def _load_map(target: Path) -> tuple[list[dict], dict[str, list[dict]]]:
    from ..team import team_git
    from ..core import managed_path

    path = target / FEATURE_MAP
    if not managed_path.check_managed_path(target, path, single_link=True):
        return [], {}
    raw = storage.read_no_follow(str(path), 256 * 1024)
    rows = json.loads(raw.decode("utf-8"), object_pairs_hook=team_git._object)
    return rows, _index(rows)


def _sources(row: dict) -> tuple[str, ...]:
    return tuple(row[field] for field in ("entry", "driver") if field in row)


def journey_sources(planning: Path, target: Path, rows: list[dict] | None = None
                    ) -> dict[tuple[str, str], set[str] | None] | None:
    """Union all bindings for this plan. None means an unreadable map or an unsafe or missing case input."""
    from ..changes import change_snapshot
    from ..core import managed_path

    if not planning.is_relative_to(target):
        return {}
    if rows is None:
        try:
            rows, _ = _load_map(target)
        except (OSError, ValueError, RecursionError):
            return None
    sources = {}
    for row in rows:
        if "plan" not in row or target / row["plan"] != planning:
            continue
        key = row["section"], row["journey"]
        required = sources.setdefault(key, set())
        if required is None:
            continue
        try:
            for name in _sources(row):
                path = target / change_snapshot._path(name)
                if not managed_path.check_managed_path(target, path, single_link=True):
                    sources[key] = None
                    break
                required.add(name)
        except (OSError, ValueError):
            sources[key] = None
    return sources


def _report(target: Path, query: str | None, join: Join | None) -> dict:
    from . import journeys

    rows, index = _load_map(target)
    asked = join(target, rows, index) if join else lambda row, query: {}
    if not rows:
        return {"status": "unconfigured", "error": f"No {FEATURE_MAP} in this project."}
    names = [row["name"] for row in rows]
    selected = rows
    if query is not None:
        matches = index.get(_key(query), [])
        if not matches and (said := asked(None, query)):
            return {"status": "matched", **said}
        if not matches:
            return {"status": "unknown", "choices": names, "error": "Use a listed name or an exact alias or route."}
        if len(matches) > 1:
            return {"status": "ambiguous", "choices": [row["name"] for row in matches],
                    "error": "Choose a more specific name."}
        selected = matches
    errors = []
    for row in selected:
        try:
            case = _declaration(target, row)
        except ValueError as exc:
            message = f"{row['name']}: {exc}"
            if query is not None:
                return {"status": "stale", "error": message}
            errors.append(message)
            continue
        if query is not None:
            match = {"status": "matched", "feature": row, **asked(row, query)}
            if case:
                planning = target / row["plan"]
                # One check can serve several features. Every mapped entry and driver must be covered.
                coverage = journeys.source_coverage(planning, target, rows)
                match["journey"], = journeys.observed(planning, target, row["section"], {case["id"]: case},
                                                      coverage=coverage)
            return match
    return {"status": "stale" if errors else "valid", "features": names, "errors": errors,
            "ambiguous": {key: [row["name"] for row in group] for key, group in index.items() if len(group) > 1}}


def _text(report: dict) -> list[str]:
    lines = [f"Feature map {report['status']}"]
    if "feature" in report:
        row = report["feature"]
        lines += [f"{row['name']} · {row['entry']}"]
        for field in ("driver", "prerequisites", "route", "readiness", "controls", "cleanup"):
            if field in row:
                lines.append(f"{field.title()}: {row[field]}")
        if case := report.get("journey"):
            lines += [f"{row['plan']}/{row['section']} · {case['id']} ({case['status']})",
                      f"{case['actor']} · {case['starting_state']}", case["action"], f"Expected: {case['expected']}",
                      f"Observed: {case.get('observed', 'unknown')}"]
            if cause := case.get("cause"):
                lines.append(f"Failure cause: {cause}")
            lines.append(f"Declared argv: {json.dumps(case['argv'])}")
            if missing := case.get("uncovered_sources"):
                lines.append(f"Include {', '.join(missing)} in source control or section ownership and rerun the check.")
    for own in (asked := report.get("requirements", [])):
        lines.append(f"{own['id']} {own['title']} · {own['state']}")
        if len(asked) <= SHOWN:
            lines += [f"  {line}" for line in (own["says"], f"Code: {', '.join(own['code'])}", f"Proof: {', '.join(own['proof']) or 'none'}") if line]
    if "error" in report:
        lines.append(report["error"])
    lines.extend(report.get("errors", []))
    lines.extend(report.get("choices", report.get("features", [])))
    for key, names in report.get("ambiguous", {}).items():
        lines.append(f"{key} matches {', '.join(names)}")
    return wording.printable_lines(lines)


def lookup(target: Path, query: str | None, join: Join | None = None) -> dict:
    """Resolve one name, or validate the complete map when query is None. Never run a check. `join` adds what the map
    does not name to its rows and index, and returns what else to say of a matched row."""
    try:
        report = _report(storage.existing_path(target), query, join)
    except (ValueError, RecursionError, TypeError) as exc:
        report = {"status": "invalid", "error": f"Check {FEATURE_MAP} and its journey declarations: {exc}"}
    except (OSError, RuntimeError, TimeoutExpired) as exc:
        report = {"status": "unavailable", "error": str(exc)}
    success = report["status"] in {"matched", "valid"}
    return {"success": success, **report}


def run(args, join: Join | None = None):
    report = lookup(Path(args.target_dir), getattr(args, "query", None), join)
    return output.print_json(report, 0 if report["success"] else 1, text=_text)
