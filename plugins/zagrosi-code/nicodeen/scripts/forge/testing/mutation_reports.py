"""Mutation testing with another tool: run it on the changed lines and read its Stryker, PIT or cosmic-ray report."""

from __future__ import annotations

import json
import os
from pathlib import Path
from xml.etree import ElementTree

from ..core import managed_path
from ..core.policy import ENV_PREFIXES, PRODUCT
from .changed_sources import line_ranges
from .mutants import split_lines
from .mutation_builtin import with_comment
from .project_copy import passed, run_tests, tails
from .sealed import SealError

# Stryker, PIT and cosmic-ray statuses, lower-cased, as review-map v1 statuses.
REPORT_STATUSES = {
    "killed": "killed", "timeout": "timeout", "timed_out": "timeout", "survived": "survived",
    "nocoverage": "no_coverage", "no_coverage": "no_coverage", "compileerror": "error", "runtimeerror": "error",
    "memory_error": "error", "run_error": "error", "non_viable": "error", "incompetent": "error",
    "ignored": "skipped", "pending": "skipped", "started": "skipped", "not_started": "skipped",
}


def _expanded(argv: list[str], files: list[str], ranges: list[str]) -> list[str]:
    expanded = []
    for token in argv:
        if token in {"{changed_files}", "{changed_ranges}"}:
            expanded.extend(files if token == "{changed_files}" else ranges)
        else:
            expanded.append(token.replace("{changed_files}", ",".join(files)).replace("{changed_ranges}", ",".join(ranges)))
    return expanded


def _report_rows(path: Path) -> tuple[str, list[dict]]:
    """Tool name and mutant rows of a Stryker JSON, PIT XML or cosmic-ray dump report."""
    text = path.read_text(encoding="utf-8")
    rows = []
    if text.lstrip().startswith("<"):
        for mutation in ElementTree.fromstring(text).iter("mutation"):
            package = (mutation.findtext("mutatedClass") or "").split("$", 1)[0].rpartition(".")[0].replace(".", "/")
            killers = mutation.findtext("killingTests") or mutation.findtext("killingTest") or ""
            line = int(mutation.findtext("lineNumber") or 0)
            rows.append({"path": "/".join(filter(None, (package, mutation.findtext("sourceFile") or ""))), "line": line,
                         "end_line": line, "operator": (mutation.findtext("mutator") or "").rpartition(".")[2],
                         "status": mutation.get("status", ""), "killed_by": [test for test in killers.split("|") if test],
                         "replacement": None})
        return "pit", rows
    try:
        report = json.loads(text)
    except json.JSONDecodeError:
        report = None
    if isinstance(report, dict) and isinstance(report.get("files"), dict):
        for name, entry in report["files"].items():
            for mutant in entry["mutants"]:
                start, end = mutant["location"]["start"], mutant["location"]["end"]
                replacement = mutant.get("replacement")
                rows.append({"path": str(name), "line": int(start["line"]), "end_line": int(end["line"]),
                             "operator": str(mutant.get("mutatorName", "")), "status": mutant["status"],
                             "killed_by": [str(test) for test in mutant.get("killedBy") or []],
                             "replacement": (int(start["column"]), int(end["column"]), replacement)
                             if isinstance(replacement, str) else None})
        return "stryker", rows
    for line in filter(str.strip, text.splitlines()):
        entry = json.loads(line)
        if not (isinstance(entry, list) and len(entry) == 2 and isinstance(entry[0], dict)
                and isinstance(entry[1], (dict, type(None)))):
            raise ValueError("cosmic-ray dump lines are [work item, result] pairs")
        item, result = entry
        for mutation in item.get("mutations") or [item]:
            start = int(mutation["start_pos"][0])
            rows.append({"path": str(mutation["module_path"]), "line": start,
                         "end_line": int((mutation.get("end_pos") or [start])[0]),
                         "operator": str(mutation.get("operator_name", "")),
                         "status": (result or {}).get("test_outcome") or "pending", "killed_by": [], "replacement": None})
    return "cosmic-ray", rows


def _match(name: str, copy: Path, changed: dict[str, set[int]]) -> str | None:
    path = Path(name)
    outside = path.is_absolute() and not path.is_relative_to(copy)
    name = (path.relative_to(copy).as_posix() if path.is_absolute() and not outside else name).replace("\\", "/")
    name = name.removeprefix("./")
    return next((item for item in changed if item == name or item.endswith("/" + name)
                 or (outside and name.endswith("/" + item))), None)


def _mutated(lines: list[str], replacement) -> str | None:
    """Replacement text for the mutant's lines from 1-based columns, when the tool reports them."""
    if replacement is None or not lines:
        return None
    start, end, text = replacement
    if not (1 <= start <= len(lines[0]) + 1 and 1 <= end <= len(lines[-1]) + 1):
        return None
    return lines[0][:start - 1] + text + lines[-1][end - 1:]


def _mark(copy: Path, names: list[str]) -> list[str]:
    """Append a comment line to each changed file that takes one, so suites that check source bytes fail the tool's
    own first run; return the files marked."""
    marked = []
    for name in names:
        path = copy / name
        if (commented := with_comment(name, path.read_bytes())) is not None:
            marked.append(name)
            path.write_bytes(commented)
    return marked


def _report_path(copy: Path, report: Path) -> None:
    try:
        managed_path.check_managed_path(copy, report)
    except ValueError as exc:
        raise SealError("mutation-report-invalid", "The report must be a plain file inside the copy, outside linked folders.") from exc


def run_external(copy: Path, env: dict[str, str], argv: list[str], report_name: str, changed: dict[str, set[int]],
                 timeout: float, estimate: bool, *, stryker: bool = False) -> dict:
    relative = Path(report_name)
    if relative.anchor or ".." in relative.parts:
        raise ValueError("Name the report relative to the target, inside it.")
    files = list(changed)
    ranges = [f"{name}:{start}-{end}" for name in files for start, end in line_ranges(changed[name])]
    command = _expanded(argv, files, ranges)
    if estimate:
        return {"tool": "external", "command": command}
    report = copy / relative
    _report_path(copy, report)
    if os.path.lexists(report):
        report.unlink()
    marked = _mark(copy, files)
    exported = {"FILES": "\n".join(files), "RANGES": "\n".join(ranges)}
    result = run_tests(command, copy, {**env, **{f"{prefix}_CHANGED_{kind}": value for prefix in ENV_PREFIXES
                                                 for kind, value in exported.items()}}, timeout)
    if result["timed_out"]:
        raise SealError("mutation-tool-timeout", f"The mutation command was stopped at the {timeout:g}-second timeout, so "
                        "its report may be partial and is not scored. Raise --timeout or narrow the run.", **tails(result))
    if stryker and not passed(result):
        raise SealError("mutation-tool-failed", "Stryker failed. Its report cannot be scored.", **tails(result))
    _report_path(copy, report)
    if not report.is_file():
        raise SealError("mutation-report-missing", f"The mutation command did not write {report_name} in the copy. If the "
                        f"tool's first test run failed there, note that {PRODUCT} appends a comment line to changed files "
                        "in the copy, so suites that check source bytes fail.", **tails(result))
    try:
        tool, rows = _report_rows(report)
        if stryker and tool != "stryker":
            raise ValueError("expected a Stryker JSON report")
        records, seen = [], set()
        for row in rows:
            status = REPORT_STATUSES.get(str(row["status"]).lower().replace(" ", "_"))
            if status is None:
                raise ValueError(f"unknown mutant status {row['status']!r}")
            name = row["path"].replace("\\", "/") if stryker else _match(row["path"], copy, changed)
            if stryker and (name not in changed or not 1 <= row["line"] <= row["end_line"]):
                raise ValueError("unexpected Stryker source or line range")
            if name is None:
                continue
            seen.add(name)
            line, end_line = row["line"], max(row["end_line"], row["line"])
            if not changed[name].intersection(range(line, end_line + 1)):
                continue
            lines = split_lines((copy / name).read_text(encoding="utf-8", errors="replace"))[line - 1:end_line]
            records.append({"id": f"M{len(records) + 1:03d}", "path": name, "line": line, "end_line": end_line,
                            "operator": row["operator"], "description": row["operator"], "original": "\n".join(lines),
                            "mutated": _mutated(lines, row["replacement"]), "status": status, "suite": None,
                            "killed_by": row["killed_by"]})
    except (AttributeError, KeyError, TypeError, ValueError, IndexError, RecursionError, ElementTree.ParseError) as exc:
        raise SealError("mutation-report-invalid", f"Unreadable mutation report {report_name}: {exc}") from exc
    return {"tool": tool, "command": command, "tool_exit_code": result["returncode"], "available": len(records),
            "unmutated": [name for name in files if name not in seen], "controls": {"negative": "appended" if marked else "none", "marked": marked},
            "mutants": records, "paths": []}
