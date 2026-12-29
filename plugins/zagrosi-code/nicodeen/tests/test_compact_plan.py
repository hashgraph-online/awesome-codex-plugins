from __future__ import annotations

import json
import shutil
from pathlib import Path
from types import SimpleNamespace

import pytest
from forge_test_helpers import expanded_section_prompt

ROOT = Path(__file__).resolve().parents[1]
SECTION = "section-01-normalize"


@pytest.fixture
def forge():
    from runtime_support import load_runtime
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


def make_plan(path: Path, depth: str = "lean") -> Path:
    (path / "sections").mkdir(parents=True)
    (path / "spec.md").write_text("REQ-001: Strip label edge whitespace; preserve internal whitespace and case.\n")
    marker = {"artifact_type": "compact_plan", "depth_mode": depth, "source": "spec.md"}
    (path / "sections/index.md").write_text(
        "<!-- FORGE_META\n" + json.dumps(marker) + "\nEND_FORGE_META -->\n"
        "<!-- PROJECT_CONFIG\nruntime: python-uv\ntest_command: uv run pytest tests/test_labels.py\nEND_PROJECT_CONFIG -->\n"
        f"<!-- SECTION_MANIFEST\n{SECTION}\nEND_MANIFEST -->\n"
        "Dependencies: none. Execution order: one section. Parallel: no siblings.\n"
    )
    (path / "sections" / f"{SECTION}.md").write_text(
        f"# {SECTION}\n\n## Goal\nREQ-001 strips label edges. Non-goals: case changes or new input types.\n\n"
        "## Dependencies\nNone.\n\n## Owned files\nThis section owns exactly these files:\n\n"
        "```text\nsrc/labels.py\ntests/test_labels.py\n```\n\n"
        "## Tests first\nREQ-001: `test_trim_edges` expects `\" Ada  Lovelace \" -> \"Ada  Lovelace\"`. "
        "Expected failure: current helper preserves edges. Run `uv run pytest tests/test_labels.py`.\n\n"
        "## Implementation contract\nModify `normalize(value: str) -> str` to return `value.strip()`. "
        "Empty input returns empty; repeated normalization is idempotent.\n\n"
        "## Evidence\nVerified `src/labels.py`, existing tests in `tests/test_labels.py`, and runtime `pyproject.toml` "
        "with `rg --files`. Assumption: callers supply strings.\n\n"
        "## Decisions\nDEC-001: reuse the function. Rationale: its ownership fits; reject a new abstraction.\n\n"
        "## Risks\nRISK-001: case drift; test exact result. Security/privacy: no I/O. Migration: none. "
        "Rollback: revert this section's files.\n\n"
        "## Review\nVerdict: pass\nReviewed: REQ-001 contract, edge cases, ownership, tests, and rollback; no material findings.\n\n"
        "## Acceptance\nDone when the targeted command passes and edge whitespace is removed without case changes.\n"
    )
    return path


def invoke(forge, capsys, *args: str) -> tuple[int, dict]:
    code = forge.entrypoint.main(list(args))
    return code, json.loads(capsys.readouterr().out)


SEMANTIC_GATES = (
    "lint-plan", "lint-plan-artifacts", "lint-sections", "traceability",
    "lint-implementation-readiness", "lint-artifact-schema", "lint-review-integration",
)


@pytest.mark.parametrize("depth", ["lean", "fast", "standard", "deep"])
def test_two_file_plan_passes_semantic_gates_at_each_depth(forge, tmp_path, capsys, depth):
    planning = make_plan(tmp_path / "planning", depth)
    initial_files = {p.relative_to(planning) for p in planning.rglob("*") if p.is_file()}
    source = (planning / "spec.md").read_bytes()
    for command in SEMANTIC_GATES:
        code, payload = invoke(forge, capsys, command, "--planning-dir", str(planning), "--strict")
        assert code == 0, (command, payload)
        assert payload["success"] is True
    assert forge.artifacts.planning_depth(planning) == depth
    assert forge.artifacts.implementation_plan_path(planning) == planning / "sections" / f"{SECTION}.md"
    assert (planning / "spec.md").read_bytes() == source
    assert {p.relative_to(planning) for p in planning.rglob("*") if p.is_file()} == initial_files


@pytest.mark.parametrize("mutation", ["no-marker", "empty-legacy", "two-sections", "bad-depth", "malformed-depth", "source-is-section", "source-is-index", "missing-review", "blocked-review", "missing-tests", "missing-contract", "missing-owned-files"])
def test_malformed_compact_shape_cannot_admit_implementation(forge, tmp_path, capsys, mutation):
    planning = make_plan(tmp_path / "planning")
    index = planning / "sections/index.md"
    section = planning / "sections" / f"{SECTION}.md"
    if mutation == "no-marker":
        index.write_text(index.read_text().split("END_FORGE_META -->\n", 1)[1])
    elif mutation == "empty-legacy":
        (planning / "codex-plan.md").write_text("")
    elif mutation == "two-sections":
        index.write_text(index.read_text().replace("END_MANIFEST", "section-02-other\nEND_MANIFEST"))
        (planning / "sections/section-02-other.md").write_text("REQ-001: Other work.\n")
    elif mutation == "bad-depth":
        index.write_text(index.read_text().replace('"lean"', '"unknown"'))
    elif mutation == "malformed-depth":
        index.write_text(index.read_text().replace('"lean"', '["lean"]'))
    elif mutation.startswith("source-is-"):
        source = f"sections/{SECTION}.md" if mutation.endswith("section") else "sections/index.md"
        index.write_text(index.read_text().replace('"spec.md"', json.dumps(source)))
    elif mutation == "blocked-review":
        section.write_text(section.read_text().replace("Verdict: pass", "Verdict: blocked"))
    else:
        heading = {"missing-review": "Review", "missing-tests": "Tests first", "missing-contract": "Implementation contract", "missing-owned-files": "Owned files"}[mutation]
        before, body = section.read_text().split(f"## {heading}\n", 1)
        rest = body.split("\n## ", 1)
        section.write_text(before + ("## " + rest[1] if len(rest) == 2 else ""))
    code, payload = invoke(forge, capsys, "lint-plan-artifacts", "--planning-dir", str(planning), "--strict")
    assert code != 0, payload
    assert payload["success"] is False


def test_embedded_review_requires_real_scope_and_unambiguous_heading(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace("Reviewed:", "Unreviewed:") + "\n## Review\nVerdict: pass\n")
    code, payload = invoke(forge, capsys, "lint-plan", "--planning-dir", str(planning), "--strict")
    assert code == 1
    assert not payload["success"]


def test_packet_and_context_do_not_duplicate_the_canonical_section(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning")
    for command in ("context-brief", "implementation-packet"):
        code, payload = invoke(forge, capsys, command, "--planning-dir", str(planning), "--section", SECTION)
        assert code == 0, payload
        content = payload.get("content") or Path(payload["output"]).read_text()
        assert content.count(f"# {SECTION}") == 1
        assert content.count("DEC-001:") == 1
    assert payload["requirements"] == ["REQ-001"]
    assert payload["files"] == ["src/labels.py", "tests/test_labels.py"]
    assert payload["tests"] == ["test_trim_edges"]


def test_compact_views_preserve_physical_multisection_plans(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning", "deep")
    index = planning / "sections/index.md"
    marker, rest = index.read_text().split("END_FORGE_META -->\n", 1)
    section = planning / "sections" / f"{SECTION}.md"
    (planning / "codex-plan.md").write_text(marker + "END_FORGE_META -->\n" + section.read_text())
    index.write_text(rest.replace("END_MANIFEST", "section-02-other\nEND_MANIFEST"))
    (planning / "sections/section-02-other.md").write_text(section.read_text())
    code, payload = invoke(forge, capsys, "lint-plan-artifacts", "--planning-dir", str(planning), "--strict")
    assert code == 0, payload
    assert forge.artifacts.implementation_plan_path(planning) == planning / "codex-plan.md"
    assert forge.artifacts.planning_artifact_text(planning, "review").startswith("Verdict: pass")


def unfinished_plan(path: Path) -> tuple[Path, Path]:
    """A physical compact plan with an embedded review, whose manifest names sections not written yet."""
    planning = make_plan(path, "deep")
    index = planning / "sections/index.md"
    marker, rest = index.read_text().split("END_FORGE_META -->\n", 1)
    section = planning / "sections" / f"{SECTION}.md"
    plan = planning / "codex-plan.md"
    plan.write_text(marker + "END_FORGE_META -->\n" + section.read_text())
    index.write_text(rest.replace("END_MANIFEST", "section-02-other\nEND_MANIFEST"))
    section.unlink()
    return planning, plan


def resume_without_sections(forge, capsys, planning: Path) -> tuple[str, str]:
    """What status and plan-setup say with no section index yet, where a review is first recorded."""
    shutil.rmtree(planning / "sections")
    code, setup = invoke(forge, capsys, "plan-setup", "--file", str(planning / "spec.md"), "--plugin-root", str(ROOT),
                         "--flight", "off", "--depth", "deep")
    assert code == 0, setup
    # Setup writes the plan config that makes status treat the directory as a plan in progress.
    return invoke(forge, capsys, "status", "--path", str(planning))[1]["next_action"], setup["resume_label"]


@pytest.mark.parametrize("verdict", ["pass", "fixed"])
def test_recorded_embedded_review_is_honored_before_the_sections_are_complete(forge, tmp_path, capsys, verdict):
    planning, plan = unfinished_plan(tmp_path / "planning")
    plan.write_text(plan.read_text().replace("Verdict: pass", f"Verdict: {verdict}"))

    found = invoke(forge, capsys, "status", "--path", str(planning))[1]
    assert found["next_action"] == "write missing concise section files"
    # Only the review is honored; the incomplete manifest still holds back every other plan artifact.
    assert found["plan_artifacts"]["review"] == str(plan)
    assert [found["plan_artifacts"][name] for name in ("spec", "research", "tdd", "integration_notes")] == [None] * 4
    code, payload = invoke(forge, capsys, "lint-plan-artifacts", "--planning-dir", str(planning), "--strict")
    assert code == 1 and "invalid-compact-plan" in {item["code"] for item in payload["findings"]}, payload
    assert resume_without_sections(forge, capsys, planning) == ("create concise sections/index.md", "create_section_index")


@pytest.mark.parametrize("edit", [
    lambda text: text.replace("Verdict: pass", "Verdict: blocked"),
    lambda text: text.replace("Reviewed:", "Unreviewed:"),
    lambda text: text + "\n## Review\nVerdict: pass\nReviewed: a second look at the contract.\n",
], ids=["blocked", "no-scope", "repeated-heading"])
def test_embedded_review_is_asked_for_again_unless_it_passes_without_other_errors(forge, tmp_path, capsys, edit):
    planning, plan = unfinished_plan(tmp_path / "planning")
    plan.write_text(edit(plan.read_text()))

    asked = invoke(forge, capsys, "status", "--path", str(planning))[1]
    assert asked["next_action"] == "review plan and record the verdict" and asked["plan_artifacts"]["review"] is None
    assert resume_without_sections(forge, capsys, planning) == ("review plan and record the verdict", "review_plan")


def test_detached_artifact_gate_does_not_admit_the_new_compact_shape(forge, tmp_path):
    planning = make_plan(tmp_path / "planning")
    payload = forge.validation.plan_artifacts_payload(planning, SimpleNamespace(profile="solo", strict=True, allow_compact=False))
    assert not payload["success"]
    assert "compact-plan-not-supported" in {item["code"] for item in payload["findings"]}


@pytest.mark.parametrize("source", ["/tmp/spec.md", "missing.md", "other-plan.md"])
def test_compact_source_must_be_an_existing_relative_spec(forge, tmp_path, capsys, source):
    planning = make_plan(tmp_path / "planning")
    index = planning / "sections/index.md"
    (planning / "other-plan.md").write_text(index.read_text())
    index.write_text(index.read_text().replace('"spec.md"', json.dumps(source)))
    code, payload = invoke(forge, capsys, "lint-plan-artifacts", "--planning-dir", str(planning), "--strict")
    assert code == 1, payload
    assert "invalid-compact-plan" in {item["code"] for item in payload["findings"]}


def test_explicit_compact_source_wins_over_stale_normalized_copy(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning")
    (planning / "codex-spec.md").write_text("REQ-999: Obsolete normalized requirements.\n")
    code, payload = invoke(forge, capsys, "traceability", "--planning-dir", str(planning), "--strict")
    assert code == 0, payload
    assert forge.artifacts.requirement_source_spec(planning) == planning / "spec.md"
    assert "REQ-999" not in payload["coverage"]


def test_compact_depth_cannot_be_downgraded_by_lint_flag(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning", "deep")
    for command in ("lint-plan", "lint-sections"):
        code, payload = invoke(forge, capsys, command, "--planning-dir", str(planning), "--depth", "lean", "--strict")
        assert code == 1, payload
        assert "compact-depth-mismatch" in {item["code"] for item in payload["findings"]}


def test_fenced_review_example_cannot_count_as_review(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace("## Review\n", "## Review\n```text\n").replace("\n## Acceptance", "\n```\n\n## Acceptance"))
    for command in ("lint-plan-artifacts", "context-brief"):
        code, payload = invoke(forge, capsys, command, "--planning-dir", str(planning))
        assert code == 1, payload
        assert not payload["success"]


@pytest.mark.parametrize("heading", ["## Dependencies\n", "## Review\n"])
def test_one_line_code_span_keeps_plan_gates_reading(forge, tmp_path, capsys, heading):
    planning = make_plan(tmp_path / "planning")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace(heading, heading + "```normalize``` stays the only entry point.\n"))
    failing = {}
    for command in SEMANTIC_GATES:
        code, payload = invoke(forge, capsys, command, "--planning-dir", str(planning), "--strict")
        if code:
            failing[command] = sorted({item["code"] for item in payload.get("findings", [])})
    assert not failing


def test_context_budget_counts_canonical_section_once(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning")
    code, payload = invoke(forge, capsys, "context-budget", "--planning-dir", str(planning))
    assert code == 0, payload
    expected = sum(forge.markdown.word_count(path.read_text()) for path in (planning / "sections").glob("*.md"))
    assert payload["total_words"] == expected


def test_optional_physical_governance_artifacts_keep_their_schema(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning")
    (planning / "decisions.md").write_text("# Decisions\n\nDEC-001: No table.\n")
    code, payload = invoke(forge, capsys, "lint-artifact-schema", "--planning-dir", str(planning), "--strict")
    assert code == 1, payload
    assert "invalid-decisions-table" in {item["code"] for item in payload["findings"]}


def test_full_context_does_not_repeat_embedded_artifacts(forge, tmp_path, capsys):
    planning = make_plan(tmp_path / "planning", "deep")
    code, payload = invoke(forge, capsys, "context-brief", "--planning-dir", str(planning), "--lines", "1000")
    assert code == 0, payload
    assert payload["content"].count("DEC-001:") == 1
    assert payload["content"].count("test_trim_edges") == 1


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
def test_only_canonical_section_receives_the_plan_word_budget(forge, tmp_path, capsys, depth):
    planning = make_plan(tmp_path / "planning", depth)
    section = planning / "sections" / f"{SECTION}.md"
    budgets = forge.word_budgets.budgets(depth)
    text = section.read_text()
    case = 1
    while forge.markdown.word_count(text) <= budgets["section"]:
        text += f"\nREQ-001 fixture {case}: preserve exactly {case} internal spaces while removing edge whitespace.\n"
        case += 1
    assert budgets["section"] < forge.markdown.word_count(text) < budgets["plan"]
    section.write_text(text)
    code, payload = invoke(forge, capsys, "lint-sections", "--planning-dir", str(planning), "--strict")
    assert code == 0, payload
    assert "section-too-large" not in {item["code"] for item in payload["findings"]}

    index = planning / "sections/index.md"
    marker, rest = index.read_text().split("END_FORGE_META -->\n", 1)
    (planning / "codex-plan.md").write_text(marker + "END_FORGE_META -->\n" + text)
    index.write_text(rest)
    code, payload = invoke(forge, capsys, "lint-sections", "--planning-dir", str(planning), "--strict")
    assert code == 1, payload
    assert "section-too-large" in {item["code"] for item in payload["findings"]}


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
def test_canonical_section_prompts_include_budget_format_and_engineering(forge, tmp_path, capsys, depth):
    planning = make_plan(tmp_path / "planning", depth)
    code, payload = invoke(forge, capsys, "plan-generate-section-prompts", "--planning-dir", str(planning), "--all")
    assert code == 0, payload
    prompt = Path(payload["prompt_files"][0])
    raw = prompt.read_text(encoding="utf-8")
    text = expanded_section_prompt(prompt)
    assert (raw == text) == (forge.markdown.word_count(text) <= 300)
    assert f'{forge.word_budgets.budgets(depth)["plan"]} words max' in text
    assert str(planning / "spec.md") in text
    assert str(planning / "sections/index.md") in text
    assert str(planning / "sections" / f"{SECTION}.md") in text
    assert str(ROOT / "skills/plan/references/depth-standards.md") in text
    assert str(ROOT / "skills/implement/references/engineering.md") in text
    assert str(ROOT / "skills/plan/references/section-format.md") in text
    assert all(f"## {heading}" in text for heading in ("Evidence", "Decisions", "Review"))
    assert "Reviewed:" in text
    assert "latest stable" in text and "to the planner" in text
    assert forge.markdown.word_count(raw) <= 300


def test_long_prompt_paths_preserve_inputs_across_partial_batches(forge, tmp_path, capsys, monkeypatch):
    from forge_test_helpers import write_lean_plan_fixture

    planning = write_lean_plan_fixture(tmp_path / "plan")
    # Rendering only needs the supplied install location. Keep every actual file under a short path.
    plugin_root = Path(tmp_path.anchor) / ("a-" * 48 + "plugin")
    guides = {
        "depth_path": "skills/plan/references/depth-standards.md",
        "format_path": "skills/plan/references/section-format.md",
        "engineering_path": "skills/implement/references/engineering.md",
    }
    monkeypatch.setattr(forge.storage, "current_plugin_root", lambda: plugin_root)
    index = planning / "sections/index.md"
    index.write_text(index.read_text().replace("END_MANIFEST", "section-02-next\nEND_MANIFEST"))
    config_path = planning / "zagrosi_plan_config.json"
    config = json.loads(config_path.read_text())
    original = tmp_path / "external brief.md"
    updated = tmp_path / "revised brief.md"
    for source in (original, updated):
        source.write_text("REQ-001: Read this external brief.", encoding="utf-8")
    config["initial_file"] = str(original)
    config_path.write_text(json.dumps(config))
    args = ("plan-generate-section-prompts", "--planning-dir", str(planning), "--all")
    code, result = invoke(forge, capsys, *args)
    assert code == 0, result
    first, second = map(Path, result["prompt_files"])
    inputs, = first.parent.glob("section-inputs-*.json")
    for prompt in (first, second):
        text = prompt.read_text(encoding="utf-8")
        assert inputs.name in text and forge.markdown.word_count(text) <= 300
    paths = {
        "index_path": index, "plan_path": planning / "codex-plan.md", "source_path": original,
        **{key: plugin_root / relative for key, relative in guides.items()},
    }
    assert json.loads(inputs.read_text()) == {key: str(path) for key, path in paths.items()}
    assert all(f"`{key}`" in text for key in paths)

    config["initial_file"] = str(updated)
    config_path.write_text(json.dumps(config))
    code, result = invoke(forge, capsys, *args, "--batch-size", "1")
    assert code == 0 and result["prompt_files"] == [str(first)]
    replacement, = set(first.parent.glob("section-inputs-*.json")) - {inputs}
    assert replacement.name in first.read_text() and json.loads(replacement.read_text())["source_path"] == str(updated)
    assert inputs.name in second.read_text() and json.loads(inputs.read_text())["source_path"] == str(original)


def test_agent_prompts_link_the_engineering_standard(forge, tmp_path, capsys):
    code, payload = invoke(forge, capsys, "agent-prompts", "--planning-dir", str(tmp_path), "--type", "all")
    assert code == 0, payload
    for path in payload["prompt_files"]:
        text = Path(path).read_text()
        assert str(ROOT / "skills/implement/references/engineering.md") in text
        assert "Use only evidence from the repository and named planning artifacts" in text
        if Path(path).stem == "section-writer":
            assert "latest stable" in text and "to the planner" in text
        assert forge.markdown.word_count(text) <= 300


def test_deep_review_board_shares_dependency_evidence_once(forge, tmp_path, capsys):
    code, payload = invoke(forge, capsys, "review-board-prompts", "--planning-dir", str(tmp_path))
    assert code == 0, payload
    context = Path(payload["shared_prompt"]).read_text()
    assert "supplied release evidence" in context and "latest stable" in context
    assert all("Read `context.md`" in Path(path).read_text() for path in payload["prompt_files"])
    assert forge.markdown.word_count(context) <= 300


@pytest.mark.parametrize("source_name", ["spec.md", "custom-source.md"])
def test_first_canonical_section_prompt_uses_selected_path_before_file_exists(forge, tmp_path, capsys, source_name):
    planning = make_plan(tmp_path / "planning")
    if source_name != "spec.md":
        (planning / "spec.md").rename(planning / source_name)
        index = planning / "sections/index.md"
        index.write_text(index.read_text().replace('"spec.md"', json.dumps(source_name)))
    section = planning / "sections" / f"{SECTION}.md"
    section.unlink()
    code, payload = invoke(forge, capsys, "plan-generate-section-prompts", "--planning-dir", str(planning))
    assert code == 0, payload
    text = expanded_section_prompt(Path(payload["prompt_files"][0]))
    assert "800 words max" in text
    assert str(section) in text
    assert str(planning / source_name) in text
    assert "codex-plan.md" not in text
