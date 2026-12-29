"""Lint a plan: `lint-plan`, `lint-sections`, its evidence, review notes, artifacts and decision records."""

from __future__ import annotations

from pathlib import Path
from typing import Any
import argparse

from ..core import evidence_text as _evidence_text
from ..core import markdown as _markdown
from ..core import markdown_layout as _markdown_layout
from ..core import models as _models
from ..core import plan_blocks as _plan_blocks
from ..core import policy as _policy
from ..core import quality as _quality
from ..core import storage as _storage
from ..core import term_groups as _term_groups
from ..core import word_budgets as _word_budgets
from ..core import wording as _wording
from ..project import projects as _projects
from . import artifacts as _artifacts
from . import decisions as _decisions
from . import ownership as _ownership
from . import planning_contract as _contract
from . import sections as _sections

VAGUE_SECTION_NAMES = {"misc", "cleanup", "utils", "frontend", "backend", "api", "stuff", "polish"}


def lint_plan(args: argparse.Namespace) -> int:
    findings, extras = plan_analysis(_storage.resolve_path(args.planning_dir), args.depth)
    return _quality.emit_quality("plan", findings, args, extras)


def plan_analysis(planning_dir: Path, depth: str | None = None) -> tuple[list[_models.Finding], dict[str, Any]]:
    depth = depth or _artifacts.planning_depth(planning_dir)
    compact = _policy.is_lean_depth(depth)
    budgets = _word_budgets.budgets(depth)
    findings = _artifacts.compact_plan_findings(planning_dir, depth=depth)

    spec_path = _artifacts.requirement_source_spec(planning_dir)
    plan_path = _artifacts.implementation_plan_path(planning_dir)
    tdd_path = _artifacts.planning_artifacts(planning_dir)["tdd"]

    if not plan_path:
        findings.append(_quality.finding("critical", "missing-plan", "Implementation plan is missing.", planning_dir / "codex-plan.md"))
        return findings, {}

    interview_extras: dict[str, Any] = {"mode": "optional"}
    if _artifacts.interview_artifact(planning_dir, "plan"):
        interview_gate_findings, interview_extras = _projects.interview_findings(planning_dir, "plan")
        findings.extend(interview_gate_findings)

    plan_text = _storage.read_text(plan_path)
    descriptor = _artifacts.compact_plan_descriptor(planning_dir)
    meta, meta_errors = _plan_blocks.parse_forge_meta(_storage.read_text(descriptor["marker_path"]) if descriptor else plan_text)
    for error in meta_errors:
        findings.append(_quality.finding("low", "metadata", error, plan_path))
    if meta and meta.get("artifact_type") not in {"implementation_plan", "compact_plan"}:
        findings.append(_quality.finding("medium", "metadata-type", f"{_policy.META_BLOCKS[0][0]} artifact_type should be implementation_plan.", plan_path))

    plan_words = _quality.add_budget_finding(findings, plan_text, budgets["plan"], "Implementation plan", "plan-too-large", plan_path)
    mapped = bool(descriptor and descriptor["headings"].get("contract"))
    terms = {key: value for key, value in _term_groups.LEAN_PLAN_TERMS.items() if not mapped or key not in {"goal", "design-contract", "testing", "acceptance"}}
    _quality.add_term_findings(findings, plan_text, terms, plan_path)
    if not compact:
        _quality.add_term_findings(findings, plan_text, _term_groups.STANDARD_PLAN_TERMS, plan_path)
    if not _policy.FILE_PATH_RE.search(plan_text):
        findings.append(_quality.finding("high", "no-file-paths", "Plan does not name concrete files or paths.", plan_path))

    if not spec_path:
        findings.append(
            _quality.finding(
                "high",
                "missing-source-spec",
                "Source spec is missing.",
                planning_dir / "spec.md",
            )
        )
        spec_ids: list[str] = []
        spec_words = 0
    else:
        spec_text = _storage.read_text(spec_path)
        spec_words = _markdown.word_count(spec_text)
        normalized_spec = _artifacts.artifact(planning_dir, ["codex-spec.md", "claude-spec.md"])
        configured_source = _artifacts.configured_source_spec(planning_dir)
        if (
            normalized_spec
            and spec_path == normalized_spec
            and (configured_source is None or normalized_spec.resolve() != configured_source.resolve())
        ):
            _quality.add_budget_finding(findings, spec_text, budgets["spec"], "Normalized spec", "spec-too-large", spec_path)
        spec_ids, _ = _contract.requirements(planning_dir)
        if not spec_ids:
            findings.append(_quality.finding("medium", "no-requirement-ids", "Brief needs explicit requirements or a source-linked canonical contract.", spec_path))
        plan_ids = set(_markdown.requirement_ids(_markdown_layout.visible_markdown(plan_text)))
        missing_in_plan = [req_id for req_id in spec_ids if req_id not in plan_ids]
        if missing_in_plan:
            findings.append(
                _quality.finding(
                    "high",
                    "traceability-gap",
                    f"Requirement IDs missing from plan: {', '.join(missing_in_plan)}",
                    plan_path,
                )
            )

    findings.extend(_decisions.decision_findings(decision_records(planning_dir), decision_requirement_ids(planning_dir)))

    if not tdd_path:
        tdd_words = 0
    else:
        tdd_text = _artifacts.planning_artifact_text(planning_dir, "tdd", tdd_path)
        # A compact plan's tests live under one of its headings, not in a TDD file.
        tdd_label = (f"`## {_artifacts.compact_heading(descriptor, 'tdd').capitalize()}` in {tdd_path.name}"
                     if descriptor and tdd_path == descriptor["path"] else "TDD plan")
        tdd_words = _quality.add_budget_finding(findings, tdd_text, budgets["tdd"], tdd_label, "tdd-plan-too-large", tdd_path)
        if not _evidence_text.has_verification(tdd_text):
            findings.append(_quality.finding("medium", "thin-tdd-plan", "TDD plan needs a regression case and command, or justified inspection with an expected result.", tdd_path,
                                             _evidence_text.verification_hint(tdd_text)))
        tdd_ids = set(_markdown.requirement_ids(_markdown_layout.visible_markdown(tdd_text)))
        missing_in_tdd = [req_id for req_id in spec_ids if req_id not in tdd_ids]
        if missing_in_tdd:
            severity = "low" if compact else "medium"
            findings.append(_quality.finding(severity, "tdd-traceability-gap", f"Requirement IDs missing from TDD plan: {', '.join(missing_in_tdd)}", tdd_path))

    research_path = _artifacts.artifact(planning_dir, ["codex-research.md", "claude-research.md"])
    research_words = None
    if research_path:
        research_words = _quality.add_budget_finding(
            findings, _storage.read_text(research_path), budgets["research"], "Research artifact", "research-too-large", research_path,
        )
    interview_path = _artifacts.artifact(planning_dir, ["codex-interview.md", "claude-interview.md"])
    integration_path = _artifacts.artifact(planning_dir, ["codex-integration-notes.md", "claude-integration-notes.md"])
    integration_words = None
    if integration_path:
        integration_words = _quality.add_budget_finding(
            findings,
            _storage.read_text(integration_path),
            budgets["integration_notes"],
            "Integration notes",
            "integration-notes-too-large",
            integration_path,
        )

    review_files = _storage.entries(planning_dir / "reviews", "*.md")
    review_word_counts = {}
    for review_path in review_files:
        review_word_counts[review_path.name] = _quality.add_budget_finding(
            findings,
            _storage.read_text(review_path),
            budgets["review"],
            f"Review file {review_path.name}",
            "review-too-large",
            review_path,
        )

    return findings, {
        "planning_dir": str(planning_dir),
        "plan": str(plan_path),
        "requirement_ids": spec_ids,
        "depth_mode": depth,
        "interview": interview_extras,
        "word_budgets": budgets,
        "word_counts": {
            "spec": spec_words,
            "research": research_words,
            "interview": _markdown.word_count(_storage.read_text(interview_path)) if interview_path else None,
            "plan": plan_words,
            "tdd": tdd_words,
            "integration_notes": integration_words,
            "reviews": review_word_counts,
        },
    }


def decision_requirement_ids(planning_dir: Path) -> set[str] | None:
    """The requirement IDs a decision-log row may link, or None when the contract declares none. Decision logs cite
    requirements, so an ID that only the source spec's logs name is unknown."""
    spec_path = _artifacts.requirement_source_spec(planning_dir)
    spec_ids = _contract.requirements(planning_dir)[0] if spec_path else []
    if not spec_ids:
        return None
    return set(spec_ids) - _decisions.logged_only_requirements(_storage.read_text(spec_path))


def decision_records(planning_dir: Path) -> list[tuple[Path, str]]:
    """Each record that may own decisions, once: the source and requirement specs and the plan, then the sections."""
    paths = (_artifacts.configured_source_spec(planning_dir), _artifacts.requirement_source_spec(planning_dir),
             _artifacts.implementation_plan_path(planning_dir))
    sections = (planning_dir / "sections" / f"{name}.md" for name in _sections.check_section_progress(planning_dir).get("sections", []))
    records = {path.resolve(): path for path in (*paths, *sections) if path and path.is_file()}
    return [(path, _storage.read_text(path)) for path in records.values()]


def lint_sections(args: argparse.Namespace) -> int:
    findings, extras = section_analysis(_storage.resolve_path(args.planning_dir), args.depth)
    return _quality.emit_quality("sections", findings, args, extras)


def section_analysis(planning_dir: Path, depth: str | None = None, *, allow_compatibility: bool = True) -> tuple[list[_models.Finding], dict[str, Any]]:
    depth = depth or _artifacts.planning_depth(planning_dir)
    budgets = _word_budgets.budgets(depth)
    findings = _artifacts.compact_plan_findings(planning_dir, depth=depth)
    canonical = _artifacts.compact_plan_descriptor(planning_dir)
    canonical_path = canonical["path"] if canonical and not canonical["errors"] else None
    shared = _artifacts.shared_contract_text(planning_dir)
    progress = _sections.check_section_progress(planning_dir)
    if progress["state"] == "invalid_index":
        for error in progress.get("errors", []):
            findings.append(_quality.finding("critical", "invalid-section-index", error, planning_dir / "sections" / "index.md"))
        return findings, {"section_progress": progress}
    if progress["state"] == "no_index":
        findings.append(_quality.finding("critical", "missing-section-index", "sections/index.md is missing.", planning_dir / "sections" / "index.md"))
        return findings, {"section_progress": progress}

    if allow_compatibility:
        findings.extend(_quality.finding("critical", code, message, path)
                        for code, message, path in _contract.compatibility_errors(planning_dir))
    index_path = planning_dir / "sections" / "index.md"
    index_text = _storage.read_text(index_path)
    index_words = _quality.add_budget_finding(
        findings,
        index_text,
        budgets["section_index"],
        "Section index",
        "section-index-too-large",
        index_path,
    )
    dependencies = _sections.parse_section_dependencies(index_text, progress["sections"])
    _quality.add_term_findings(findings, index_text, _term_groups.SECTION_INDEX_TERMS, index_path)

    spec_ids, _ = _contract.requirements(planning_dir)
    all_section_text = ""
    estimates: list[dict[str, Any]] = []
    section_texts: dict[str, str] = {}
    owned_path_owners: dict[str, set[str]] = {}

    for section in progress["sections"]:
        section_path = planning_dir / "sections" / f"{section}.md"
        if not section_path.exists():
            continue
        section_texts[section] = _storage.read_text(section_path)
        for owned_path in _ownership.extract_section_owned_paths(section_texts[section]):
            owned_path_owners.setdefault(owned_path, set()).add(section)

    predecessor_closure = {
        section: _sections.transitive_section_predecessors(section, dependencies)
        for section in progress["sections"]
    }

    for section, deps in dependencies.items():
        unknown = [dep for dep in deps if dep not in progress["sections"]]
        if unknown:
            findings.append(
                _quality.finding(
                    "high",
                    "unknown-section-dependency",
                    f"{section} depends on unknown section(s): {', '.join(unknown)}",
                    index_path,
                )
            )

    for section in progress["sections"]:
        section_path = planning_dir / "sections" / f"{section}.md"
        slug = section.split("-", 2)[2] if len(section.split("-", 2)) == 3 else section
        if slug in VAGUE_SECTION_NAMES:
            findings.append(
                _quality.finding(
                    "high",
                    "vague-section-name",
                    f"{section} is too vague to be a strong implementation boundary.",
                    section_path,
                    "Rename the section around a capability, data model, integration, or risk boundary.",
                )
            )
        if not section_path.exists():
            findings.append(_quality.finding("critical", "missing-section-file", f"Section file missing: {section}.md", section_path))
            continue
        text = section_texts[section]
        metrics = _sections.section_metrics(section, section_path, dependencies)
        estimates.append(metrics)
        all_section_text += "\n" + text
        _quality.add_budget_finding(
            findings,
            text,
            budgets["plan"] if section_path == canonical_path else budgets["section"],
            section,
            "section-too-large",
            section_path,
        )
        if metrics["word_count"] > 5000:
            findings.append(_quality.finding("low", "section-too-large", f"{section} may be too large for focused implementation.", section_path))
        if metrics["file_count"] > 12:
            findings.append(
                _quality.finding(
                    "high",
                    "section-too-many-files",
                    f"{section} names {metrics['file_count']} files; split or narrow the section.",
                    section_path,
                )
            )
        elif metrics["file_count"] > 7:
            findings.append(
                _quality.finding(
                    "medium",
                    "section-many-files",
                    f"{section} names {metrics['file_count']} files; verify this stays implementable in one pass.",
                    section_path,
                )
            )
        if metrics["dependency_count"] > 4:
            findings.append(
                _quality.finding(
                    "medium",
                    "section-many-dependencies",
                    f"{section} has {metrics['dependency_count']} dependencies.",
                    section_path,
                )
            )
        # A verified contract supplies tests, implementation and acceptance, as in the canonical section.
        mapped = (section_path == canonical_path and canonical["headings"].get("contract")
                  or bool(shared) and _evidence_text.has_verification(text))
        terms = {key: value for key, value in _term_groups.LEAN_SECTION_TERMS.items() if not mapped or key == "risks"}
        for term_text, groups in _quality.shared_term_texts(terms, text, shared):
            _quality.add_term_findings(findings, term_text, groups, section_path)
        if not _policy.FILE_PATH_RE.search(text):
            findings.append(_quality.finding("medium", "section-no-file-paths", f"{section} does not name concrete files.", section_path))
        allowed_owners = predecessor_closure[section] | {section}
        referenced_paths, malformed_shell_gate = _ownership.shell_gate_owned_path_references(text, set(owned_path_owners))
        if malformed_shell_gate:
            findings.append(
                _quality.finding(
                    "high",
                    "malformed-shell-gate",
                    f"{section} contains shell gate syntax that cannot be lexically closed.",
                    section_path,
                    "Close every shell quote and escape before relying on the gate.",
                )
            )
        for referenced_path in sorted(referenced_paths):
            owners = owned_path_owners[referenced_path]
            if not owners.isdisjoint(allowed_owners):
                continue
            owner_text = ", ".join(sorted(owners))
            findings.append(
                _quality.finding(
                    "high",
                    "section-gate-non-predecessor-owned-path",
                    f"{section} shell gate names {referenced_path}, owned by non-predecessor section(s): {owner_text}.",
                    section_path,
                    "Defer the gate to an owning section, or add a dependency only when the implementation boundary genuinely requires it.",
                )
            )

    section_ids = set(_markdown.requirement_ids(_markdown_layout.visible_markdown(all_section_text)))
    missing_requirements = [req_id for req_id in spec_ids if req_id not in section_ids]
    if missing_requirements:
        findings.append(
            _quality.finding(
                "high",
                "section-traceability-gap",
                f"Requirement IDs missing from all sections: {', '.join(missing_requirements)}",
                planning_dir / "sections",
            )
        )

    return findings, {
        "planning_dir": str(planning_dir),
        "depth_mode": depth,
        "word_budgets": budgets,
        "section_progress": progress,
        "requirement_ids": spec_ids,
        "section_index_word_count": index_words,
        "section_estimates": estimates,
    }


def plan_artifact_findings(planning_dir: Path, *, allow_compact: bool = True) -> tuple[list[_models.Finding], dict[str, Any]]:
    artifacts = _artifacts.planning_artifacts(planning_dir)
    config = _artifacts.planning_config(planning_dir)
    depth = _artifacts.planning_depth(planning_dir)
    required = {
        "source_spec": "source spec",
        "plan": "implementation plan",
    }
    expected_names = {
        "research": "codex-research.md",
        "evidence": "codex-evidence.md",
        "interview": "codex-interview.md",
        "spec": "codex-spec.md",
        "plan": "codex-plan.md",
        "integration_notes": "codex-integration-notes.md",
        "tdd": "codex-plan-tdd.md",
        "decisions": "decisions.md",
        "risks": "risk-register.md",
        "traceability": "traceability.md",
        "quality": "quality-gates.md",
        "source_spec": "spec.md",
    }
    findings = _artifacts.compact_plan_findings(planning_dir, allow_compact=allow_compact)
    if allow_compact:
        findings.extend(_quality.finding("critical", code, message, path)
                        for code, message, path in _contract.compatibility_errors(planning_dir))
    present: dict[str, str] = {}

    def has_placeholder_cell(text: str) -> bool:
        blocks, lines = _markdown.split_markdown_fences_with_closure(text)
        for _, content, closed in blocks:
            if not closed:
                lines.extend(content)
        for line in lines:
            stripped = line.strip()
            if stripped.lower() in {"tbd", "todo"} or stripped.lower().startswith("[todo:"):
                return True
            if "|" not in stripped:
                continue
            cells = [cell.strip().lower() for cell in stripped.strip("|").split("|")]
            if any(cell in {"tbd", "todo"} or cell.startswith("[todo:") for cell in cells):
                return True
        return False

    for key, label in required.items():
        path = _artifacts.requirement_source_spec(planning_dir) if key == "source_spec" else artifacts.get(key)
        expected = path or planning_dir / expected_names[key]
        if not path or not path.exists():
            findings.append(
                _quality.finding(
                    "critical",
                    f"missing-{key}",
                    f"Missing {label}. Complete {_policy.skill_ref('plan')} before implementation.",
                    expected,
                )
            )
            continue
        text = _storage.read_text(path)
        if not text.strip():
            findings.append(
                _quality.finding(
                    "critical",
                    f"empty-{key}",
                    f"The {label} is empty. Complete {_policy.skill_ref('plan')} before implementation.",
                    path,
                )
            )
            continue
        present[key] = str(path)
        if has_placeholder_cell(text):
            findings.append(
                _quality.finding(
                    "critical",
                    f"placeholder-{key}",
                    f"The {label} still contains placeholder text.",
                    path,
                    "Replace setup stubs with the completed planning artifact before implementation.",
                )
            )

    reviews_dir = planning_dir / "reviews"
    review_files = sorted(path for path in reviews_dir.glob("*.md") if path.is_file()) if reviews_dir.exists() else []
    nonempty_review_files = [path for path in review_files if _storage.read_text(path).strip()]
    review_required = config.get("review_mode", "agent_review") != "skip"
    compact = _artifacts.compact_plan_descriptor(planning_dir)
    embedded_review = bool(compact and not compact["errors"] and compact["headings"].get("review"))
    if review_required and not nonempty_review_files and not embedded_review:
        findings.append(
            _quality.finding(
                "critical",
                "missing-review",
                "Missing plan review file under reviews/.",
                reviews_dir,
                "Run the review step and write at least one concrete review artifact before implementation.",
            )
        )
    elif embedded_review:
        present["reviews"] = [str(compact["path"])]
    elif nonempty_review_files:
        present["reviews"] = [str(path) for path in nonempty_review_files]
        for review_path in nonempty_review_files:
            review_text = _storage.read_text(review_path)
            if has_placeholder_cell(review_text):
                findings.append(
                    _quality.finding(
                        "critical",
                        "placeholder-review",
                        f"Plan review contains placeholder text: {review_path.name}.",
                        review_path,
                    )
                )
            if not _evidence_text.passing_review(review_text, allow_legacy=True):
                findings.append(
                    _quality.finding(
                        "high",
                        "review-missing-verdict",
                        f"Plan review lacks a passing verdict and reviewed scope: {review_path.name}.",
                        review_path,
                        "Resolve blocked findings; record pass/fixed with reviewed scope or a supported legacy review summary.",
                    )
                )

    progress = _sections.check_section_progress(planning_dir)
    if progress.get("state") == "no_index":
        findings.append(
            _quality.finding(
                "critical",
                "missing-section-index",
                "Missing sections/index.md. Complete sectioning before implementation.",
                planning_dir / "sections" / "index.md",
            )
        )
    elif progress.get("state") != "complete":
        findings.append(
            _quality.finding(
                "critical",
                "incomplete-sections",
                f"Section files are not complete: {progress.get('progress', 'unknown progress')}.",
                planning_dir / "sections",
                "Write every section in SECTION_MANIFEST before implementation.",
            )
        )

    return findings, {
        "planning_dir": str(planning_dir),
        "depth_mode": depth,
        "required_artifacts": sorted(required),
        "present_artifacts": present,
        "section_progress": progress,
    }


def plan_artifacts_payload(planning_dir: Path, args: argparse.Namespace) -> dict[str, Any]:
    findings, extras = plan_artifact_findings(planning_dir, allow_compact=getattr(args, "allow_compact", True))
    return _quality.quality_from_args("plan-artifacts", findings, args, extras)


def lint_evidence(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir)
    texts = _artifacts.existing_artifact_texts(planning_dir)
    plan_path = _artifacts.planning_artifacts(planning_dir)["plan"] or planning_dir / "codex-plan.md"
    combined = "\n\n".join(texts.values())
    findings: list[_models.Finding] = []
    if not texts.get("plan"):
        findings.append(_quality.finding("critical", "missing-plan", "Implementation plan is missing.", plan_path))
    _quality.add_term_findings(findings, combined, _term_groups.EVIDENCE_TERMS, plan_path, "medium")
    paths = _ownership.extract_file_paths(combined)
    if len(paths) < args.min_files:
        findings.append(
            _quality.finding(
                "medium",
                "thin-file-evidence",
                f"Only {_wording.plural(len(paths), 'concrete file path')} found; expected at least {args.min_files}.",
                plan_path,
                "Name inspected files, tests, config files, and implementation targets.",
            )
        )
    req_ids = _markdown.requirement_ids(combined)
    if not req_ids:
        findings.append(_quality.finding("medium", "no-requirement-ids", "No REQ-* IDs found in evidence surface.", plan_path))
    assumptions = [
        line.strip()
        for line in combined.splitlines()
        if _markdown.contains_any(line, ["assumption", "unknown", "open question", "stop-line", "stop line"])
    ]
    payload = _quality.quality_from_args(
        "evidence",
        findings,
        args,
        {
            "planning_dir": str(planning_dir),
            "artifacts": sorted(path.name for path in _artifacts.planning_artifacts(planning_dir).values() if path and path.exists()),
            "files": paths,
            "file_count": len(paths),
            "requirement_ids": req_ids,
            "assumption_lines": assumptions[:25],
            "artifact_word_counts": {name: _markdown.word_count(text) for name, text in texts.items()},
        },
    )
    return _quality.emit_payload(payload, args)


def lint_review_integration(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir)
    compact = _artifacts.compact_plan_descriptor(planning_dir)
    if compact:
        review = compact["headings"].get("review", "")
        return _quality.emit_quality("review-integration", _artifacts.compact_plan_findings(planning_dir), args, {
            "planning_dir": str(planning_dir),
            "review_files": [str(compact["path"])] if review else [],
            "integration_notes": str(compact["path"]) if review else None,
            "integration_word_count": _markdown.word_count(review),
        })
    findings: list[_models.Finding] = []
    reviews_dir = planning_dir / "reviews"
    integration = _artifacts.planning_artifacts(planning_dir)["integration_notes"]
    plan = _artifacts.planning_artifacts(planning_dir)["plan"]
    review_files = sorted(reviews_dir.glob("*.md")) if reviews_dir.exists() else []
    if not review_files:
        findings.append(_quality.finding("medium", "missing-reviews", "No review files found.", reviews_dir))
    if not integration or not integration.exists():
        findings.append(_quality.finding("medium", "missing-integration-notes", "Integration notes are missing.", planning_dir / "codex-integration-notes.md"))
        integration_text = ""
    else:
        integration_text = _storage.read_text(integration)
        _quality.add_term_findings(findings, integration_text, _term_groups.REVIEW_INTEGRATION_TERMS, integration)
    if plan and plan.exists() and review_files and not _markdown.contains_any(_storage.read_text(plan), ["review integration", "review-integrated", "accepted review"]):
        findings.append(_quality.finding("medium", "plan-missing-review-integration", "Plan does not mention review integration.", plan))
    return _quality.emit_quality(
        "review-integration",
        findings,
        args,
        {
            "planning_dir": str(planning_dir),
            "review_files": [str(path) for path in review_files],
            "integration_notes": str(integration) if integration else None,
            "integration_word_count": _markdown.word_count(integration_text),
        },
    )


def lint_artifact_schema(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir)
    findings = _artifacts.compact_plan_findings(planning_dir)
    compact = _artifacts.compact_plan_descriptor(planning_dir)
    artifacts = _artifacts.planning_artifacts(planning_dir)
    checks = [
        ("decisions", ["ID", "Date", "Decision", "Alternatives", "Rationale", "Impact"]),
        ("risks", ["ID", "Risk", "Severity", "Likelihood", "Mitigation", "Section", "Verification"]),
        ("traceability", ["Requirement", "Plan Coverage", "Section Coverage", "Test Coverage", "Status"]),
    ]
    for name, required in checks:
        path = artifacts[name]
        if not path or not path.exists() or (compact and path == compact["path"]):
            continue
        text = _storage.read_text(path)
        tables = _markdown.markdown_tables(text)
        if not _markdown.table_has_columns(tables, required):
            findings.append(
                _quality.finding(
                    "medium",
                    f"invalid-{name}-table",
                    f"{path.name} does not contain the required columns: {', '.join(required)}.",
                    path,
                    "Use the nicodeen governance table schema so automated checks can reason over the artifact.",
                )
            )
    sections_state = _sections.check_section_progress(planning_dir)
    if sections_state["state"] == "invalid_index":
        findings.append(_quality.finding("critical", "invalid-section-index", "sections/index.md does not parse.", planning_dir / "sections" / "index.md"))
    return _quality.emit_quality(
        "artifact-schema",
        findings,
        args,
        {"planning_dir": str(planning_dir), "section_progress": sections_state},
    )


def lint_plan_artifacts(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir)
    payload = plan_artifacts_payload(planning_dir, args)
    return _quality.emit_payload(payload, args)
