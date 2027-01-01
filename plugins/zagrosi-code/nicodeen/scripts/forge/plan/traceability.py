"""Trace each requirement to its sections, tests and status: the `traceability` command and its matrix file."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import argparse
import re

from ..core import evidence_text as _evidence_text
from ..core import markdown as _markdown
from ..core import markdown_layout as _markdown_layout
from ..core import models as _models
from ..core import quality as _quality
from ..core import storage as _storage
from ..implement import state as _state
from . import artifacts as _artifacts
from . import planning_contract as _contract


def traceability_analysis(planning_dir: Path) -> tuple[list[_models.Finding], dict[str, Any]]:
    spec_path = _artifacts.requirement_source_spec(planning_dir)
    plan_path = _artifacts.implementation_plan_path(planning_dir)
    tdd_path = _artifacts.planning_artifacts(planning_dir)["tdd"]
    sections_dir = planning_dir / "sections"

    plan_text = _markdown_layout.visible_markdown(_storage.read_text(plan_path)) if plan_path else ""
    tdd_text = _artifacts.planning_artifact_text(planning_dir, "tdd", tdd_path)
    section_files = _storage.entries(sections_dir, "section-*.md")
    section_text_by_file = {path.name: _storage.read_text(path) for path in section_files}
    req_ids, _ = _contract.requirements(planning_dir)

    plan_ids = set(_markdown.requirement_ids(plan_text))
    tdd_ids = set(_markdown.requirement_ids(_markdown_layout.visible_markdown(tdd_text)))
    verified_tdd = _evidence_text.has_verification(tdd_text)
    section_ids = {name: set(_markdown.requirement_ids(_markdown_layout.visible_markdown(text))) for name, text in section_text_by_file.items()}
    tested_sections = {
        name for name, text in section_text_by_file.items()
        if _evidence_text.has_verification(text)
    }
    coverage: dict[str, Any] = {}
    for req_id in req_ids:
        sections = [name for name, ids in section_ids.items() if req_id in ids]
        section_tests = [name for name in sections if name in tested_sections]
        in_tdd = req_id in tdd_ids and verified_tdd or bool(section_tests)
        coverage[req_id] = {
            "in_plan": req_id in plan_ids,
            "in_tdd": in_tdd,
            "sections": sections,
            "section_tests": section_tests,
            "covered": bool(req_id in plan_ids and in_tdd and sections),
        }

    from . import example_rounds
    from ..project import journeys

    journey_findings = []
    for filename, section_text in section_text_by_file.items():
        try:
            for case in journeys.declarations(section_text).values():
                requirement = case["requirement"]
                if requirement not in coverage:
                    raise ValueError(f"{case['id']}: unknown source requirement {requirement}.")
                coverage[requirement].setdefault("journeys", []).append({**case, "section": Path(filename).stem})
        except ValueError as exc:
            journey_findings.append(_quality.finding("high", "invalid-acceptance-journey", str(exc), sections_dir / filename))

    uncovered = [req_id for req_id, item in coverage.items() if not item["covered"]]
    findings = journey_findings + _debug_links(planning_dir, coverage, spec_path) + _artifacts.compact_plan_findings(planning_dir) + [
        _quality.finding("high", "traceability-gap", f"{req_id} is not fully covered.", spec_path or planning_dir)
        for req_id in uncovered
    ]
    findings += [_quality.finding("high", code, message, path)
                 for code, message, path in example_rounds.ruling_findings(planning_dir, coverage)]
    if not req_ids:
        findings.append(_quality.finding("medium", "no-requirement-ids", "No visible source requirements or source-linked canonical contract found.", spec_path or planning_dir))

    section_orphans = [
        name
        for name, ids in section_ids.items()
        if not ids.intersection(req_ids)
    ]
    if section_orphans:
        findings.append(
            _quality.finding(
                "medium",
                "orphan-sections",
                f"Section files do not reference known requirements: {', '.join(section_orphans)}",
                sections_dir,
            )
        )

    test_orphans = []
    if tdd_text and _markdown.contains_any(tdd_text, ["test_", "it(", "describe(", "pytest"]) and not tdd_ids:
        test_orphans.append(tdd_path.name if tdd_path else "codex-plan-tdd.md")
        findings.append(
            _quality.finding(
                "medium",
                "orphan-tests",
                "TDD plan names tests but does not tie them to REQ-* IDs.",
                tdd_path or planning_dir,
            )
        )

    extras = {
        "planning_dir": str(planning_dir),
        "requirement_ids": req_ids,
        "coverage": coverage,
        "implementation_evidence": _state.implementation_evidence_by_section(planning_dir),
        "orphans": {
            "sections": section_orphans,
            "tests": test_orphans,
        },
    }
    return findings, extras


def _debug_links(planning_dir: Path, coverage: dict[str, Any], spec_path: Path | None) -> list[_models.Finding]:
    """Attach recorded debug fixes to the requirements they name, and spec deltas to the requirements they change."""
    from ..implement import debugging

    record = debugging.record_path(planning_dir)
    changed = _contract.spec_delta_requirements(planning_dir)
    for req_id in changed & coverage.keys():
        coverage[req_id]["spec_delta"] = True
    try:
        fixes = debugging.requirement_fixes(planning_dir)
    except (OSError, ValueError) as exc:
        return [_quality.finding("high", "debug-record-damaged", str(exc), record)]
    findings = []
    for req_id, items in fixes.items():
        if req_id not in coverage:
            # The record is append-only, so a requirement a later plan dropped leaves history, not a blocker.
            findings.append(_quality.finding(
                "low", "debug-fix-unknown-requirement",
                f"Debug fix {', '.join(item['fix'] for item in items)} names {req_id}, which is not a requirement here.",
                record, recommendation=f"Keep the link as history, or restore {req_id} if it was dropped by mistake."))
            continue
        coverage[req_id]["fixes"] = items
        # Only a fix that held changed the requirement; a failed or superseded correction may leave the spec.
        deltas = [item["fix"] for item in items if item["spec_delta"] and item["held"]]
        if deltas and req_id not in changed:
            findings.append(_quality.finding(
                "high", "missing-spec-delta",
                f"Debug fix {', '.join(deltas)} changed {req_id}, but no bullet under ## Spec deltas changes it.",
                spec_path or planning_dir,
                recommendation=f"Restore the {req_id} bullet under ## Spec deltas, or make a plain line there one."))
    return findings


def existing_traceability_cells(path: Path) -> dict[str, dict[str, str]]:
    if not path.exists():
        return {}
    rows: dict[str, dict[str, str]] = {}
    header: list[str] | None = None
    for line in _storage.read_text(path).splitlines():
        stripped = line.strip()
        if not stripped.startswith("|") or not stripped.endswith("|"):
            continue
        cells = [cell.strip() for cell in stripped.strip("|").split("|")]
        if all(re.fullmatch(r":?-{3,}:?", cell.replace(" ", "")) for cell in cells):
            continue
        if header is None:
            header = cells
            continue
        if len(cells) != len(header) or not cells:
            continue
        row = dict(zip(header, cells, strict=False))
        requirement = row.get("Requirement")
        if requirement:
            rows[requirement] = row
    return rows


def requirement_implementation_status(item: dict[str, Any], completed: set[str]) -> str:
    if not item.get("covered"):
        return "Gap"
    section_names = {Path(section).stem for section in item.get("sections", [])}
    if section_names and section_names.issubset(completed):
        return "Implemented"
    if section_names.intersection(completed):
        return "Partially implemented"
    return "Planned"


def traceability_matrix_content(planning_dir: Path) -> str | None:
    findings, extras = traceability_analysis(planning_dir)
    coverage = extras.get("coverage", {})
    if not coverage:
        return None
    existing = existing_traceability_cells(planning_dir / "traceability.md")
    completed = _state.completed_sections(planning_dir)
    evidence = _state.implementation_evidence_by_section(planning_dir)
    artifacts = _artifacts.planning_artifacts(planning_dir)
    lines = [
        "# Traceability Matrix",
        "",
        "| Requirement | Plan Coverage | Section Coverage | Test Coverage | Implementation Evidence | Status |",
        "|-------------|---------------|------------------|---------------|-------------------------|--------|",
    ]
    for req_id, item in coverage.items():
        previous = existing.get(req_id, {})
        plan_path = artifacts["plan"]
        plan_reference = f"`{plan_path.relative_to(planning_dir).as_posix()}`" if plan_path and item.get("in_plan") else "-"
        plan_coverage = previous.get("Plan Coverage") or plan_reference
        sections = "; ".join(f"`{section}`" for section in item.get("sections", [])) or previous.get("Section Coverage") or "-"
        tdd_path = artifacts["tdd"]
        test_reference = (
            f"`{tdd_path.relative_to(planning_dir).as_posix()}`" if tdd_path and item.get("in_tdd")
            else "; ".join(f"`sections/{name}`" for name in item.get("section_tests", [])) or "-"
        )
        test_coverage = previous.get("Test Coverage") or test_reference
        evidence_items = [
            _state.compact_section_evidence(evidence[Path(section).stem])
            for section in item.get("sections", [])
            if Path(section).stem in evidence
        ]
        implementation_evidence = "; ".join(item for item in evidence_items if item and item != "-") or previous.get("Implementation Evidence") or "-"
        status = requirement_implementation_status(item, completed)
        lines.append(f"| {req_id} | {plan_coverage} | {sections} | {test_coverage} | {implementation_evidence} | {status} |")
    fixed = [(req_id, item) for req_id, item in coverage.items() if item.get("fixes")]
    if fixed:
        lines.extend(["", "Debug fixes:"])
        lines.extend(f"- {req_id}: " + "; ".join(
            f"{fix['fix']} {fix['outcome']} for {fix['case']}"
            + (f" (unchanged tree, seen passing in {fix['seen_passing']})" if fix.get("seen_passing") else "")
            for fix in item["fixes"]) + ("; spec delta" if item.get("spec_delta") else "") for req_id, item in fixed)
    if findings:
        lines.extend(["", "Open traceability findings:"])
        lines.extend(f"- {item.severity}: {item.code} - {item.message}" for item in findings)
    return "\n".join(lines) + "\n"


def refresh_traceability_matrix(planning_dir: Path) -> Path | None:
    content = traceability_matrix_content(planning_dir)
    if content is None:
        return None
    path = planning_dir / "traceability.md"
    path.write_text(content, encoding="utf-8")
    return path


def traceability(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir)
    findings, extras = traceability_analysis(planning_dir)
    payload = _quality.quality_from_args(
        "traceability",
        findings,
        args,
        extras,
    )
    return _quality.emit_payload(payload, args)
