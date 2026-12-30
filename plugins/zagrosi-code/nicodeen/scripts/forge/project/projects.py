"""Read and check a project's files: its brief or requirements, interview, manifest and split specs."""

from __future__ import annotations

from pathlib import Path
from typing import Any, NamedTuple
import argparse
import os
import re

from ..core import markdown as _markdown
from ..core import models as _models
from ..core import plan_blocks as _plan_blocks
from ..core import policy as _policy
from ..core import quality as _quality
from ..core import storage as _storage
from ..core import term_groups as _term_groups
from ..core import word_budgets as _word_budgets
from ..plan import artifacts as _artifacts
from ..plan import decisions as _decisions
from ..plan import ownership as _ownership
from . import brief as _brief

SPLIT_TOKEN_RE = re.compile(r"\b\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*\b")

INTERVIEW_PLACEHOLDER_RE = re.compile(
    r"\b(TBD|TODO|placeholder)\b|synthetic interview|generated without|not interviewed|no user interview|assumed answers?",
    re.I,
)


def ensure_markdown_file(path: Path, label: str) -> tuple[bool, str]:
    if not path.exists():
        return False, f"{label} not found: {path}"
    if not path.is_file():
        return False, f"Expected {label} file, got directory: {path}"
    if path.suffix.lower() != ".md":
        return False, f"Expected {label} to end with .md: {path}"
    if not _storage.read_text(path).strip():
        return False, f"{label} is empty: {path}"
    return True, ""


def unique_markdown_path(directory: Path, stem: str) -> Path:
    candidate = directory / f"{stem}.md"
    if not candidate.exists() or not _storage.read_text(candidate).strip():
        return candidate
    counter = 2
    while True:
        candidate = directory / f"{stem}-{counter}.md"
        if not candidate.exists() or not _storage.read_text(candidate).strip():
            return candidate
        counter += 1


def write_chat_requirements(planning_dir: Path, brief: str) -> tuple[Path, bool]:
    planning_dir.mkdir(parents=True, exist_ok=True)
    path = unique_markdown_path(planning_dir, "requirements")
    content = (
        "# Project Brief\n\n"
        f"Source: chat brief captured by {_policy.skill_ref('project')}.\n\n"
        f"{brief.strip()}\n"
    )
    path.write_text(content, encoding="utf-8")
    return path, True


def split_specs(planning_dir: Path) -> tuple[list[Path], list[Path]]:
    """A project's numbered split folders, and those among them whose spec holds text."""
    splits = sorted(path for path in (planning_dir.iterdir() if planning_dir.exists() else ())
                    if _policy.SPLIT_RE.match(path.name) and _storage.looked_up(path).is_dir())
    return splits, [path for path in splits if _storage.looked_up(path / "spec.md").exists()
                    and _storage.read_text(path / "spec.md").strip()]


def existing_project_initial_file(planning_dir: Path) -> Path | None:
    """The requirements file the first project session naming one that is there names. One the system cannot look up
    leaves the choice to the next session; with none left, its OSError is raised, as it may be the project's brief."""
    unread: OSError | None = None
    for _, state in _artifacts.project_sessions(planning_dir):
        initial_file = state.get("initial_file")
        if isinstance(initial_file, str):
            candidate = _storage.real_path(planning_dir / _storage.expand_home(initial_file))
            try:
                if os.path.isfile(_storage.looked_up(candidate)):
                    return candidate
            except OSError as exc:
                unread = unread or exc
    if unread:
        raise unread
    return None


def resolve_project_input(args: argparse.Namespace, *, materialize_chat: bool = True) -> tuple[_models.ProjectInput | None, str | None]:
    file_arg = getattr(args, "file", None)
    brief = (getattr(args, "brief", None) or "").strip()
    planning_dir_arg = getattr(args, "planning_dir", None)

    if file_arg and brief:
        return None, "Use either --file or --brief for project setup, not both."

    if file_arg:
        input_file = _storage.resolve_path(file_arg)
        ok, error = ensure_markdown_file(input_file, "requirements file")
        if not ok:
            return None, error
        planning_dir = input_file.parent
    elif brief:
        planning_dir = _storage.resolve_path(planning_dir_arg) if planning_dir_arg else Path.cwd().resolve()
    else:
        return None, "Project setup needs either --file PATH or --brief TEXT from the chat."

    try:
        _artifacts.project_sessions(planning_dir)
    except ValueError as exc:
        return None, str(exc)
    if materialize_chat:  # Setup writes a brief and a session next, so a split it cannot read must stop it here.
        split_specs(planning_dir)

    if file_arg:
        return _models.ProjectInput(
            planning_dir=planning_dir,
            input_file=input_file,
            input_mode="file",
            generated_file=False,
            brief_word_count=_markdown.word_count(_storage.read_text(input_file)),
        ), None

    input_file: Path | None = None
    generated = False
    warnings: tuple[str, ...] = ()
    if materialize_chat:
        try:
            existing_file = existing_project_initial_file(planning_dir)
        except OSError as exc:
            return None, f"Cannot read the requirements file a project session names: {exc}"
        if existing_file:
            input_file = existing_file
            warnings = ("Existing project session found; reusing its initial requirements file.",)
        elif _storage.has_record(planning_dir / "project-manifest.md") and read_manifest(planning_dir, []).ownership.adopted and (known := requirement_source(planning_dir)):
            input_file = known
            warnings = (f"This folder holds a project already: add the new requirements to {known.name}, and units for them to its manifest.",)
        else:
            input_file, generated = write_chat_requirements(planning_dir, brief)
    return _models.ProjectInput(
        planning_dir=planning_dir,
        input_file=input_file,
        input_mode="chat",
        generated_file=generated,
        brief_word_count=_markdown.word_count(brief),
        warnings=warnings,
    ), None


def interview_findings(planning_dir: Path, phase: str) -> tuple[list[_models.Finding], dict[str, Any]]:
    names = _policy.INTERVIEW_FILES[phase]
    path = _artifacts.interview_artifact(planning_dir, phase)
    expected_path = planning_dir / names[0]
    findings: list[_models.Finding] = []
    if not path:
        findings.append(
            _quality.finding(
                "medium",
                "missing-interview",
                f"{phase} interview artifact is missing.",
                expected_path,
                f"Interview the user and write {names[0]}, or set interview_mode: skipped_with_reason with skip_reason.",
            )
        )
        return findings, {
            "planning_dir": str(planning_dir),
            "phase": phase,
            "interview": None,
            "user_interviewed": False,
            "interview_mode": None,
        }

    text = _storage.read_text(path)
    user_interviewed = re.search(r"(?im)^\s*user_interviewed\s*:\s*true\s*$", text) is not None
    skipped = re.search(r"(?im)^\s*interview_mode\s*:\s*skipped_with_reason\s*$", text) is not None
    reason_match = re.search(r"(?im)^\s*(?:skip_reason|reason)\s*:\s*(.+?)\s*$", text)
    skip_reason = reason_match.group(1).strip() if reason_match else ""

    if not text.strip():
        findings.append(_quality.finding("high", "empty-interview", "Interview artifact is empty.", path))
    if INTERVIEW_PLACEHOLDER_RE.search(text):
        findings.append(
            _quality.finding(
                "high",
                "placeholder-interview",
                "Interview artifact appears to be placeholder, fake, or synthetic.",
                path,
                "Replace it with actual user questions and answers, or explicitly skip with a concrete reason.",
            )
        )
    if user_interviewed and skipped:
        findings.append(
            _quality.finding(
                "medium",
                "conflicting-interview-mode",
                "Interview artifact says the user was interviewed and also says the interview was skipped.",
                path,
            )
        )
    if not user_interviewed and not skipped:
        findings.append(
            _quality.finding(
                "medium",
                "missing-interview-confirmation",
                "Interview artifact must include user_interviewed: true or interview_mode: skipped_with_reason.",
                path,
            )
        )
    if user_interviewed and not _artifacts.has_interview_exchange(text):
        findings.append(
            _quality.finding(
                "medium",
                "missing-interview-exchange",
                "Interview artifact marks user_interviewed: true but has no clear question/answer exchange.",
                path,
                "Record at least one Q:/A: pair or a Question/Answer table.",
            )
        )
    if skipped and (not skip_reason or INTERVIEW_PLACEHOLDER_RE.search(skip_reason)):
        findings.append(
            _quality.finding(
                "high",
                "missing-skip-reason",
                "Skipped interviews must include a concrete skip_reason.",
                path,
            )
        )

    return findings, {
        "planning_dir": str(planning_dir),
        "phase": phase,
        "interview": str(path),
        "user_interviewed": user_interviewed,
        "interview_mode": "skipped_with_reason" if skipped else ("completed" if user_interviewed else None),
        "skip_reason": skip_reason or None,
        "word_count": _markdown.word_count(text),
    }


def interview_warning_messages(planning_dir: Path, phase: str) -> list[str]:
    findings, _ = interview_findings(planning_dir, phase)
    return [f"Interview gate: {item.code} - {item.message}" for item in findings if item.severity in {"critical", "high", "medium"}]


def lint_interview(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir)
    findings, extras = interview_findings(planning_dir, args.phase)
    return _quality.emit_quality("interview", findings, args, extras)


MANIFEST_COLUMNS = {
    "split": {"split", "unit"},
    "requirements": {"req", "reqs", "requirement", "requirements"},
    "dependencies": {"depends on", "dependencies", "dependency"},
    "boundary": {"owns boundary", "owns", "boundary", "owned boundary"},
    "command": {"next command", "command"},
}


def project_manifest_rows(text: str) -> list[dict[str, str]] | None:
    for table in _markdown.markdown_tables(text):
        if not table:
            continue
        normalized = [re.sub(r"[^a-z]+", " ", cell.lower()).strip() for cell in table[0]]
        indexes: dict[str, int] = {}
        for name, choices in MANIFEST_COLUMNS.items():
            match = next((index for index, value in enumerate(normalized) if value in choices), None)
            if match is None:
                break
            indexes[name] = match
        if len(indexes) != len(MANIFEST_COLUMNS):
            continue
        return [
            {name: row[index].strip() if index < len(row) else "" for name, index in indexes.items()}
            for row in table[1:]
        ]
    return None


def graph_cycle(graph: dict[str, list[str]]) -> list[str]:
    visited: set[str] = set()
    active: list[str] = []

    def visit(node: str) -> list[str]:
        if node in active:
            start = active.index(node)
            return [*active[start:], node]
        if node in visited:
            return []
        active.append(node)
        for dependency in graph.get(node, []):
            if cycle := visit(dependency):
                return cycle
        active.pop()
        visited.add(node)
        return []

    for node in graph:
        if cycle := visit(node):
            return cycle
    return []


def project_requirement_source(planning_dir: Path, meta: dict[str, Any] | None) -> Path | None:
    initial = [name for _, state in _artifacts.project_sessions(planning_dir)
               if isinstance(name := state.get("initial_file"), str) and name.strip()]
    candidates = [planning_dir / Path(name).name for name in initial]
    if isinstance(meta, dict) and isinstance(meta.get("source"), str):
        candidates.append(planning_dir / meta["source"])
    # A session's full path comes last: in another worktree or a moved project it leads to another copy's brief.
    candidates.extend([planning_dir / "requirements.md", *(planning_dir / _storage.expand_home(name) for name in initial)])
    # Up to Python 3.13, Path.is_file raises for a candidate it cannot look up.
    return next((path.resolve() for path in candidates if os.path.isfile(path)), None)


def requirement_source(planning_dir: Path) -> Path | None:
    """The project's requirements file, as its sessions and its manifest's metadata name it."""
    manifest = planning_dir / "project-manifest.md"
    meta = _plan_blocks.parse_forge_meta(_storage.read_text(manifest))[0] if _storage.has_record(manifest) else None
    return project_requirement_source(planning_dir, meta)


def compact_project_session(planning_dir: Path) -> bool:
    sessions = _artifacts.project_sessions(planning_dir)
    return bool(sessions and sessions[0][1].get("contract_version") == _policy.PROJECT_CONTRACT_VERSION)


def project_artifact_depth(planning_dir: Path, meta: dict[str, Any] | None) -> str:
    session_depth = _artifacts.project_depth(planning_dir, "")
    if session_depth in _policy.DEPTH_MODES:
        return session_depth
    meta_depth = meta.get("depth_mode") if isinstance(meta, dict) else None
    return meta_depth if isinstance(meta_depth, str) and meta_depth in _policy.DEPTH_MODES else _policy.DEFAULT_DEPTH


def split_spec_declarations(text: str) -> tuple[list[str], list[str]]:
    dependencies = re.findall(r"(?im)^\s*dependencies?\s*:\s*(.+?)\s*$", text)
    boundaries = re.findall(r"(?im)^\s*boundary\s*:\s*(.+?)\s*$", text)
    return ([item.strip() for item in dependencies], [item.strip() for item in boundaries])


def normalized_boundary(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("`", "").strip().lower()).removeprefix("owns ")


class _ProjectOwnership(NamedTuple):
    requirements: dict[str, set[str]]
    owners: dict[str, set[str]]
    dependencies: dict[str, list[str]]
    boundaries: dict[str, str]
    commands: dict[str, str]
    adopted: set[str]  # Areas of existing code, whose specs say what it does today.


def adopts(row: dict[str, str]) -> bool:
    """Whether a manifest's row is an area of existing code to take over, not a unit to build."""
    return any(name in row["command"].lower() for name in _policy.ADOPT_INVOCATIONS)


def _manifest_ownership(rows, splits, manifest_path, findings) -> _ProjectOwnership:
    """Validate row ownership once and retain its indexes for spec checks."""
    owned_requirements: dict[str, set[str]] = {split: set() for split in splits}
    requirement_owners: dict[str, set[str]] = {}
    dependencies: dict[str, list[str]] = {split: [] for split in splits}
    boundaries: dict[str, str] = {}
    commands: dict[str, str] = {}
    boundary_owners: dict[str, set[str]] = {}
    adopted: set[str] = set()
    if rows is None:
        return _ProjectOwnership(owned_requirements, requirement_owners, dependencies, boundaries, commands, adopted)
    seen_rows: set[str] = set()
    for row in rows:
        row_splits = SPLIT_TOKEN_RE.findall(row["split"])
        if not row_splits:
            findings.append(_quality.finding("high", "invalid-split-row", "Manifest table row has no valid split.", manifest_path))
            continue
        split = row_splits[0]
        if split not in owned_requirements:
            findings.append(_quality.finding("high", "unknown-split-row", f"Manifest table names unknown split: {split}.", manifest_path))
            continue
        if split in seen_rows:
            findings.append(_quality.finding("high", "duplicate-split-row", f"Manifest table repeats split: {split}.", manifest_path))
        seen_rows.add(split)
        if adopts(row):
            adopted.add(split)

        reqs = set(_markdown.requirement_ids(row["requirements"]))
        if not reqs and split not in adopted:  # An area that waits to be taken over has none yet.
            findings.append(_quality.finding("medium", "split-without-requirements", f"{split} owns no REQ-* IDs.", manifest_path))
        owned_requirements[split].update(reqs)
        for req_id in reqs:
            requirement_owners.setdefault(req_id, set()).add(split)

        deps = SPLIT_TOKEN_RE.findall(row["dependencies"])
        dependencies[split] = deps
        boundaries[split] = row["boundary"]
        commands[split] = row["command"]
        unknown = sorted(set(deps) - owned_requirements.keys())
        if unknown:
            findings.append(
                _quality.finding(
                    "high",
                    "unknown-split-dependency",
                    f"{split} depends on unknown split(s): {', '.join(unknown)}.",
                    manifest_path,
                )
            )

        for path in _ownership.extract_file_paths(row["boundary"]) if split not in adopted else ():  # A unit may change what an area has today.
            boundary_owners.setdefault(path, set()).add(split)
        planned = any(name in row["command"].lower() for name in _policy.PLAN_INVOCATIONS) and "spec.md" in row["command"]
        if split not in row["command"] or not planned and split not in adopted:  # An area that waits has no spec yet.
            findings.append(
                _quality.finding(
                    "medium",
                    "invalid-next-command",
                    f"{split} lacks its exact {_policy.skill_ref('plan')} spec command.",
                    manifest_path,
                )
            )

    for split in sorted(set(splits) - seen_rows):
        findings.append(_quality.finding("high", "missing-split-row", f"Manifest table omits split: {split}.", manifest_path))
    for owners_by_item, code, description in (
        (requirement_owners, "duplicate-requirement-owner", "has multiple split owners"),
        (boundary_owners, "cross-split-path-collision", "is owned by multiple splits"),
    ):
        for item, owners in sorted(owners_by_item.items()):
            if len(owners) > 1:
                findings.append(_quality.finding(
                    "high", code, f"{item} {description}: {', '.join(sorted(owners))}.", manifest_path,
                ))
    if cycle := graph_cycle(dependencies):
        findings.append(
            _quality.finding(
                "high",
                "split-dependency-cycle",
                f"Split dependency cycle: {' -> '.join(cycle)}.",
                manifest_path,
            )
        )
    return _ProjectOwnership(owned_requirements, requirement_owners, dependencies, boundaries, commands, adopted)


class Manifest(NamedTuple):
    """A project manifest parsed once, for its lint and its ledger."""
    path: Path
    text: str
    splits: list[str]
    rows: list[dict[str, str]] | None
    modern_contract: bool
    depth: str
    budgets: dict[str, int]
    ownership: _ProjectOwnership
    source: Path | None
    source_ids: list[str]


def session_finding(planning_dir: Path) -> _models.Finding | None:
    """An unreadable project session: manifest lint stops at it, and so does the project ledger."""
    try:
        _artifacts.project_sessions(planning_dir)
    except ValueError as exc:
        return _quality.finding("critical", "invalid-project-session", str(exc), planning_dir)
    return None


def read_manifest(planning_dir: Path, findings: list[_models.Finding]) -> Manifest:
    """Parse the manifest's metadata, splits, ownership table and source IDs, adding their findings in lint's order.
    The caller has ruled out an unreadable session with `session_finding`."""
    path = planning_dir / "project-manifest.md"
    text = _storage.read_text(path)
    meta: dict[str, Any] | None = None
    if _plan_blocks.has_meta_marker(text):
        meta, meta_errors = _plan_blocks.parse_forge_meta(text)
        for error in meta_errors:
            findings.append(_quality.finding("low", "metadata", error, path))
    if meta and meta.get("artifact_type") != "project_manifest":
        findings.append(_quality.finding("medium", "metadata-type", f"{_policy.META_BLOCKS[0][0]} artifact_type should be project_manifest.", path))

    splits, manifest_errors = _plan_blocks.parse_numbered_manifest(text, "SPLIT_MANIFEST", _policy.SPLIT_RE)
    for error in manifest_errors:
        findings.append(_quality.finding("critical", "manifest-format", error, path))
    rows = project_manifest_rows(text)
    compact_session = compact_project_session(planning_dir)
    modern_contract = rows is not None or compact_session
    depth = project_artifact_depth(planning_dir, meta)
    budgets = _word_budgets.PROJECT_WORD_BUDGETS[depth]
    if modern_contract:  # An adopted area's row names whatever its code does already.
        planned = "\n".join(line for line in text.splitlines() if not any(name in line.lower() for name in _policy.ADOPT_INVOCATIONS))
        _quality.add_budget_finding(findings, planned, budgets["manifest"], "Project manifest", "project-manifest-too-large", path)
    if rows is None and compact_session:
        findings.append(
            _quality.finding(
                "high",
                "missing-ownership-table",
                "Manifest lacks the compact Split/REQ/Depends on/Owns boundary/Next command table.",
                path,
            )
        )
    ownership = _manifest_ownership(rows, splits, path, findings)

    source = project_requirement_source(planning_dir, meta)
    source_ids = _markdown.requirement_ids(_storage.read_text(source)) if source else []
    unowned = sorted(set(source_ids) - ownership.owners.keys()) if rows is not None else []
    if unowned:
        findings.append(
            _quality.finding(
                "high",
                "unowned-source-requirements",
                f"Source requirements lack split owners: {', '.join(unowned)}.",
                source or path,
            )
        )
    return Manifest(path, text, splits, rows, modern_contract, depth, budgets, ownership, source, source_ids)


def _lint_spec_declarations(text, path, split, ownership, findings):
    dependencies, boundaries = split_spec_declarations(text)
    for label, declarations in (("Dependencies", dependencies), ("Boundary", boundaries)):
        code = label.lower()
        if not declarations:
            findings.append(_quality.finding("high", f"missing-spec-{code}", f"{split}/spec.md lacks a {label}: declaration.", path))
        elif len(declarations) != 1:
            findings.append(_quality.finding("high", f"duplicate-spec-{code}", f"{split}/spec.md must contain exactly one {label}: declaration.", path))
        elif label == "Dependencies":
            actual = set(SPLIT_TOKEN_RE.findall(declarations[0]))
            expected = set(ownership.dependencies[split])
            if actual != expected:
                findings.append(_quality.finding(
                    "high", "split-spec-dependency-mismatch",
                    f"{split}/spec.md dependencies differ from manifest: expected {sorted(expected)}, got {sorted(actual)}.", path,
                ))
        elif normalized_boundary(declarations[0]) != normalized_boundary(ownership.boundaries.get(split, "")):
            findings.append(_quality.finding(
                "high", "split-spec-boundary-mismatch", f"{split}/spec.md boundary differs from the manifest.", path,
            ))


def _lint_split_spec(planning_dir, split, ownership, has_table, modern_contract, budgets, findings) -> tuple[Path, str] | None:
    """Lint one split spec; return it as a decision record when it exists."""
    from ..adopt import observed as _observed

    split_dir = planning_dir / split
    spec_path = split_dir / "spec.md"
    if split in ownership.adopted and not ownership.requirements[split] and not _storage.has_record(spec_path):
        return None  # It waits to be taken over.
    if not _storage.looked_up(split_dir).exists():
        findings.append(_quality.finding("medium", "missing-split-dir", f"Split directory is missing: {split}", split_dir))
        return None
    spec_text = _storage.read_text(spec_path) if _storage.looked_up(spec_path).exists() else ""
    if not spec_text.strip():
        findings.append(_quality.finding("medium", "missing-split-spec", f"Split spec is missing or empty: {split}/spec.md", spec_path))
        return None
    observed = split in ownership.adopted and _observed.is_observed(spec_text)
    if modern_contract and not observed:
        _quality.add_budget_finding(findings, spec_text, budgets["spec"], f"{split}/spec.md", "split-spec-too-large", spec_path)
    spec_ids = set(_observed.read(split_dir).behaviors) if observed else set(_markdown.requirement_ids(spec_text))
    missing_owned = sorted(ownership.requirements[split] - spec_ids)
    if missing_owned:
        findings.append(
            _quality.finding(
                "high",
                "split-spec-missing-requirements",
                f"{split}/spec.md omits owned IDs: {', '.join(missing_owned)}.",
                spec_path,
            )
        )
    foreign = sorted(
        req_id
        for req_id in spec_ids - ownership.requirements[split]
        if req_id in ownership.owners
    )
    if foreign:
        findings.append(
            _quality.finding(
                "high",
                "split-spec-foreign-requirements",
                f"{split}/spec.md claims IDs owned elsewhere: {', '.join(foreign)}.",
                spec_path,
            )
        )
    if has_table:
        _lint_spec_declarations(spec_text, spec_path, split, ownership, findings)
    if not observed:
        _quality.add_term_findings(findings, spec_text, _term_groups.SPLIT_SPEC_TERMS, spec_path, "low")
    return spec_path, spec_text


def compare_brief(planning_dir: Path, manifest: Manifest, findings: list[_models.Finding]) -> _brief.Comparison | None:
    """How the brief differs from its saved wording, for lint and the ledger; what keeps that from being told is a finding
    that leads both."""
    try:
        return _brief.compare(planning_dir, manifest)
    except _brief.BriefError as exc:
        findings.append(_quality.finding("high", "brief-not-compared", str(exc), planning_dir / _brief.RECORD))
        return None


def lint_project_manifest(args: argparse.Namespace) -> int:
    planning_dir = _storage.resolve_path(args.planning_dir)
    manifest_path = planning_dir / "project-manifest.md"
    findings: list[_models.Finding] = []
    if session := session_finding(planning_dir):
        findings.append(session)
        return _quality.emit_quality("project-manifest", findings, args)

    if not _storage.has_record(manifest_path):
        findings.append(_quality.finding("critical", "missing-manifest", "project-manifest.md is missing.", manifest_path))
        return _quality.emit_quality("project-manifest", findings, args)

    interview_extras: dict[str, Any] = {"mode": "optional"}
    if _artifacts.interview_artifact(planning_dir, "project"):
        interview_gate_findings, interview_extras = interview_findings(planning_dir, "project")
        findings.extend(interview_gate_findings)

    manifest = read_manifest(planning_dir, findings)
    ownership = manifest.ownership
    _quality.add_term_findings(findings, manifest.text, _term_groups.PROJECT_MANIFEST_TERMS, manifest_path)

    records = [record for split in manifest.splits
               if (record := _lint_split_spec(planning_dir, split, ownership, manifest.rows is not None,
                                              manifest.modern_contract, manifest.budgets, findings))]
    findings.extend(_decisions.decision_findings(records, set(ownership.owners) | set(manifest.source_ids) or None))
    compared = compare_brief(planning_dir, manifest, findings)
    findings.extend(_quality.finding("high", "unsettled-change", f"{_brief.step([change])[0]}.", manifest.source or manifest_path)
                    for change in (compared.changes if compared else []) if not change.respecified)

    payload = _quality.quality_from_args(
        "project-manifest",
        findings,
        args,
        {
            "planning_dir": str(planning_dir),
            "manifest": str(manifest_path),
            "source": str(manifest.source) if manifest.source else None,
            "splits": manifest.splits,
            "requirement_owners": {req_id: sorted(owners) for req_id, owners in sorted(ownership.owners.items())},
            "dependencies": ownership.dependencies,
            "depth_mode": manifest.depth,
            "word_budgets": manifest.budgets,
            "interview": interview_extras,
        },
    )
    return _quality.emit_payload(payload, args)
