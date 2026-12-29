"""A compact plan's contract: each requirement linked to its lines in the brief, and the draft a first plan starts from."""

from pathlib import Path
import json
import os
import re

from ..core import evidence_text as _evidence_text
from ..core import markdown as _markdown
from ..core import markdown_layout as _markdown_layout
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import term_groups as _term_groups

DELTA_BULLET_RE = re.compile(r"( {0,3})(?:[-*+]|\d{1,9}[.)]) +(?=\S)")
THEMATIC_BREAK_RE = re.compile(r" {0,3}([-*_])(?:[ \t]*\1){2,}[ \t]*")


def _unfenced(lines: list[str]) -> list[int]:
    """Line numbers outside fenced blocks, fence lines excluded."""
    numbers: list[int] = []
    fence = None
    for number, line in enumerate(lines, 1):
        if fence:
            if _markdown_layout.markdown_fence_closes(line, *fence):
                fence = None
            continue
        opening = _markdown_layout.markdown_fence_opening(line)
        if opening:
            fence = opening[:2]
        else:
            numbers.append(number)
    return numbers


def visible_source(text: str) -> tuple[list[str], dict[str, set[int]]]:
    """Keep source line positions; fenced examples cannot declare requirements."""
    lines = _markdown_layout.visible_markdown(text).splitlines()
    requirements: dict[str, set[int]] = {}
    for number in _unfenced(lines):
        for req_id in _markdown.requirement_ids(lines[number - 1]):
            requirements.setdefault(req_id, set()).add(number)
    return lines, requirements


def meaningful_lines(lines: list[str]) -> set[int]:
    """The brief line numbers a link may cover: neither blank nor a fence's opening line."""
    return {number for number, line in enumerate(lines, 1) if line.strip() and not _markdown_layout.markdown_fence_opening(line)}


def links_brief(planning_dir: Path, path: str, source: Path) -> bool:
    """Whether a link's path, read from the planning directory, names the brief itself."""
    return not Path(path).is_absolute() and _storage.real_path(planning_dir / path) == source.resolve()


def analyze_contract(source: Path, text: str, planning_dir: Path) -> dict | None:
    headings = _markdown.markdown_h2_sections(_markdown_layout.visible_markdown(text))
    contracts = [body for title, body in headings if title.casefold() == "contract"]
    if not contracts:
        return None
    body = contracts[0]
    blocks, prose = _markdown.split_markdown_fences_with_closure(body)
    errors = ["Contract must have one heading and closed fences."] if len(contracts) != 1 or any(not closed for _, _, closed in blocks) else []
    rows: list[tuple[str, list[str]]] = []
    for line in prose:
        heading = _markdown_layout.atx_heading(line)
        if heading and heading[0] == 3 and re.fullmatch(r"REQ-[A-Z0-9][A-Z0-9-]*", heading[1]):
            rows.append((heading[1], []))
        elif rows:
            rows[-1][1].append(line)
    source_lines, source_ids = visible_source(_storage.read_text(source))
    meaningful = meaningful_lines(source_lines)
    covered: set[int] = set()
    ids: list[str] = []
    source_spans: dict[str, tuple[int, int]] = {}
    for req_id, row in rows:
        contract = "\n".join(row)
        if req_id in ids:
            errors.append(f"Contract repeats {req_id}.")
        ids.append(req_id)
        fields = re.findall(r"(?im)^Source:\s*`?([^`\n]+?)`?\s*$", contract)
        link = re.fullmatch(r"(.+)#L([1-9]\d*)(?:-L([1-9]\d*))?", fields[0]) if len(fields) == 1 else None
        if link:
            path, start, end = link.groups()
            first, last = int(start), int(end or start)
            span = set(range(first, last + 1)) if first <= last <= len(source_lines) else set()
            if not links_brief(planning_dir, path, source) or not span.intersection(meaningful):
                link = None
            elif source_ids and not span.intersection(source_ids.get(req_id, set())):
                errors.append(f"{req_id} Source must include its visible, unfenced requirement ID.")
            else:
                covered.update(span)
                source_spans[req_id] = first, last
        if not link:
            errors.append(f"{req_id} needs a valid Source: path.md#L1-L2 in the selected brief.")
        gaps = _evidence_text.verification_gaps(contract)
        if not re.search(r"(?im)^Behavior:\s*\S", contract):
            gaps.insert(0, "Add a `Behavior:` line.")
        if gaps:
            errors.append(f"{req_id} needs Behavior, Expected, and runnable verification: {' '.join(gaps[:2])}")
        if _term_groups.UNFINISHED_FIELD_RE.search(contract):
            errors.append(f"{req_id} still has unfinished contract fields.")
    if not ids:
        errors.append("Contract needs visible ### REQ-* mappings.")
    if source_ids and set(ids) != set(source_ids):
        errors.append("Contract IDs must match every explicit requirement in the source brief.")
    if not source_ids and meaningful - covered:
        errors.append("Contract source links must cover the visible brief, including constraints.")
    return {"ids": sorted(source_ids) or ids, "text": body, "errors": errors, "source_spans": source_spans}


def requirements(planning_dir: Path) -> tuple[list[str], list[str]]:
    """The plan's requirement IDs and the contract errors hiding them; a state-first plan.md may list more."""
    # Local imports avoid artifacts/contract and state-first dependency cycles.
    from . import artifacts
    from ..implement import state_first

    source = artifacts.requirement_source_spec(planning_dir)
    contract = _source_contract(planning_dir, source) if source else None
    if contract:
        ids, errors = contract["ids"], contract["errors"]
    else:
        listed = source or artifacts.implementation_plan_path(planning_dir)
        ids, errors = (sorted(visible_source(_storage.read_text(listed))[1]) if listed else []), []
    if state_first.active(planning_dir):
        ids = sorted({*ids, *state_first.parse_plan(planning_dir)["req_ids"]})
    return ids, errors


def _source_contract(planning_dir: Path, source: Path) -> dict | None:
    """A compact plan's Contract, analyzed against its source spec."""
    from . import artifacts

    plan = artifacts.implementation_plan_path(planning_dir)
    compact = artifacts.compact_plan_descriptor(planning_dir)
    return analyze_contract(source, _storage.read_text(plan), planning_dir) if compact and plan else None


def spec_delta_requirements(planning_dir: Path) -> set[str]:
    """Requirements a bullet under the spec's `## Spec deltas` changes: the first ID on its line, or, for a spec whose
    contract assigns the IDs, a Source link that reaches it. The block counts only as the spec's last section."""
    from . import artifacts

    source = artifacts.requirement_source_spec(planning_dir)
    if not source:
        return set()
    lines, ids = visible_source(_storage.read_text(source))
    unfenced = _unfenced(lines)
    # Headings inside fenced examples neither open nor close the block.
    headings = {number: heading for number in unfenced
                if (heading := _markdown_layout.atx_heading(lines[number - 1])) and heading[0] <= 2}
    start = max((number for number, (level, title) in headings.items()
                 if level == 2 and title.casefold() == "spec deltas"), default=None)
    if start is None:
        return set()
    if any(number > start for number in headings):
        return set()  # Deltas are appended, so a top-level section after the block voids it.
    # Each delta starts a top-level bullet; its wrapped lines, nested bullets, later IDs and lines outside any bullet
    # are references.
    bullets: set[int] = set()
    column, blank = None, False  # Where the open delta's text starts: a bullet indented that far nests in it.
    for number in (number for number in unfenced if number > start):
        line = lines[number - 1].expandtabs(4)
        indent = len(line) - len(line.lstrip(" "))
        bullet = None if THEMATIC_BREAK_RE.fullmatch(line) else DELTA_BULLET_RE.match(line)
        if bullet and (column is None or indent < column):
            bullets.add(number)
            column = bullet.end()
        elif not bullet and line.strip() and blank and column is not None and indent < column:
            column = None  # A paragraph after a blank line closes the list.
        blank = not line.strip()
    if ids:
        # A spec that names its requirements needs no contract span to find them.
        return {match[0] for number in bullets if (match := _policy.REQ_ID_RE.search(lines[number - 1]))}
    contract = _source_contract(planning_dir, source)
    spans = contract["source_spans"] if contract else {}
    return {req_id for req_id, (first, last) in spans.items() if bullets & set(range(first, last + 1))}


def compatibility_errors(planning_dir: Path) -> list[tuple[str, str, Path]]:
    """Validate declared boundaries; only newly configured mutable plans require them."""
    from . import artifacts, sections
    from ..checks import compatibility

    config = artifacts.planning_config(planning_dir)
    errors = []
    if "compatibility_policy" in config and config["compatibility_policy"] != "declared":
        errors.append(("invalid-compatibility-policy", "Saved compatibility_policy must be declared when present.", planning_dir))
    for section in sections.check_section_progress(planning_dir).get("sections", []):
        path = planning_dir / "sections" / f"{section}.md"
        if not path.is_file():
            continue  # Existing section admission reports missing files.
        try:
            declared = compatibility.parse_declaration(_storage.read_text(path))
        except ValueError as exc:
            errors.append(("invalid-compatibility", str(exc), path))
        else:
            if config.get("compatibility_policy") == "declared" and declared is None:
                errors.append(("missing-compatibility", "Declare required compatibility checks or a concrete not_required reason.", path))
    return errors


def plan_written(planning_dir: Path) -> bool:
    """Whether a plan, or a part of one, is there already."""
    from . import artifacts

    return artifacts.plan_file(planning_dir) is not None or any(
        os.path.lexists(planning_dir / name) for name in (*_policy.LEGACY_PLAN_FILES, "sections"))


def create_plan_scaffold(spec_file: Path, depth: str, *, detached: bool = False) -> dict:
    """Seed a draft once; existing files and detached authoring remain untouched."""
    planning_dir = spec_file.parent
    index = planning_dir / "sections/index.md"
    section = planning_dir / "sections/section-01-contract.md"
    created = []
    if not detached and not plan_written(planning_dir):
        lines, ids = visible_source(_storage.read_text(spec_file))
        ids = ids or ["REQ-001"]
        source = spec_file.relative_to(planning_dir).as_posix()
        meta = {"artifact_type": "compact_plan", "depth_mode": depth, "source": source}
        scaffold, (start, end) = _policy.SCAFFOLD_MARKERS[0], _policy.META_BLOCKS[0]
        bodies = [f"### {req_id}\nSource: {source}#L1-L{max(1, len(lines))}\nBehavior: TODO\nExpected: TODO\nCommand: TODO\n" for req_id in ids]
        drafts = {
            index: (f"{scaffold}\n<!-- {start}\n{json.dumps(meta)}\n{end} -->\n"
                    "<!-- PROJECT_CONFIG\nruntime: TODO\ntest_command: TODO\nEND_PROJECT_CONFIG -->\n"
                    "<!-- SECTION_MANIFEST\nsection-01-contract\nEND_MANIFEST -->\n"
                    "Dependencies: none. Execution order: section-01-contract. Parallel: no siblings.\n"),
            section: (scaffold + "\n# Draft: choose section boundaries before implementation\n\n"
                      "## Contract\n" + "\n".join(bodies) + "\n## Owned files\nTODO\n\n"
                      '## Compatibility\n```json\n{"version": 1, "mode": "TODO"}\n```\n\n'
                      "## Evidence\nTODO\nRisk: TODO\nRollback: TODO\n\n## Review\nVerdict: blocked\nReviewed: TODO\n"),
        }
        index.parent.mkdir()
        for path, content in drafts.items():
            with path.open("x", encoding="utf-8") as handle:
                handle.write(content)
            created.append(str(path))
    return {"created": created, "unfinished": scaffold_unfinished(planning_dir)}


def scaffold_unfinished(planning_dir: Path) -> bool:
    """Read draft state without creating or changing planning artifacts."""
    from . import artifacts

    index = planning_dir / "sections/index.md"
    descriptor = artifacts.compact_plan_descriptor(planning_dir)
    plan = descriptor["path"] if descriptor else planning_dir / "sections/section-01-contract.md"
    contents = "\n".join(_storage.read_text(path) for path in (index, plan) if path and path.is_file())
    if any(marker in contents for marker in _policy.SCAFFOLD_MARKERS):
        return bool(artifacts.compact_plan_findings(planning_dir) or compatibility_errors(planning_dir)) or bool(re.search(
            r"(?im)(?:^|:\s*)(?:TODO|TBD)\s*$", contents,
        ))
    return False
