from __future__ import annotations

import itertools
import json
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

import pytest

from detached_test_support import (
    file_sha256,
    implementation_source_args,
    planning_tree_snapshot,
    write_test_admission_pinner,
)
from forge_test_helpers import (
    DETACHED_POSIX_ONLY,
    MANUAL_WAIVER,
    load_zagrosi_module,
    run_cmd,
    run_raw,
    write_lean_plan_fixture,
    write_non_topological_section_fixture,
    write_quality_plan_fixture,
    write_required_plan_artifacts,
    write_single_section_fixture,
)
from test_compact_plan import SECTION, make_plan
from test_workflow_admission import two_sections


def test_implement_setup_and_record(tmp_path: Path) -> None:
    sections = write_single_section_fixture(tmp_path)

    setup = run_cmd(
        "implement-setup",
        "--sections-dir",
        str(sections),
        "--target-dir",
        str(tmp_path),
    )
    assert setup["success"] is True
    assert setup["next_section"] == "section-01-foundation"
    assert setup["preflight"]["phase"] == "implement"
    assert (tmp_path / "implementation" / "zagrosi_implement_config.json").exists()

    record = run_cmd(
        "implement-record-section",
        "--sections-dir",
        str(sections),
        "--section",
        "section-01-foundation",
        "--commit",
        "abc123",
        "--review-status",
        "pass",
        "--verification-outcome", "passed", "--verification-source", "attestation", "--verification",
        "pytest -q", *MANUAL_WAIVER,
    )
    assert record["success"] is True
    assert "postflight" not in record
    state = json.loads((tmp_path / "implementation" / "zagrosi_implement_state.json").read_text())
    assert state["completed_sections"]["section-01-foundation"]["commit"] == "abc123"

    impl_gate = run_cmd("lint-implementation-state", "--sections-dir", str(sections))
    assert impl_gate["success"] is True
    assert "section-01-foundation" in impl_gate["completed_sections"]


def test_implement_record_section_refreshes_traceability_matrix(tmp_path: Path) -> None:
    sections = write_single_section_fixture(tmp_path, "section-01-status")
    (tmp_path / "zagrosi_plan_config.json").write_text('{"depth_mode":"standard"}\n')
    (tmp_path / "codex-spec.md").write_text("# Spec\n\nREQ-001: Implement status.\nREQ-002: Document status.\n")
    plan = tmp_path / "codex-plan.md"
    plan.write_text(plan.read_text() + "\nREQ-002 documents the result in `README.md`.\n")
    (tmp_path / "codex-plan-tdd.md").write_text(
        "# TDD\n\nREQ-001: `test_status_flow`.\nREQ-002: `test_readme_status_docs`.\nRun `pytest -q`.\n"
    )
    index = sections / "index.md"
    index.write_text(index.read_text().replace("section-01-status\nEND_MANIFEST", "section-01-status\nsection-02-docs\nEND_MANIFEST"))
    first = sections / "section-01-status.md"
    first.write_text(first.read_text().replace("test_implement_setup_and_record", "test_status_flow"))
    (sections / "section-02-docs.md").write_text(
        first.read_text().replace("REQ-001", "REQ-002").replace("test_status_flow", "test_readme_status_docs")
    )
    (tmp_path / "traceability.md").write_text(
        "# Traceability Matrix\n\n"
        "| Requirement | Plan Coverage | Section Coverage | Test Coverage | Status |\n"
        "|-------------|---------------|------------------|---------------|--------|\n"
        "| REQ-001 | `codex-plan.md` | `section-01-status.md` | `test_status_flow` | Planned |\n"
        "| REQ-002 | `codex-plan.md` | `section-02-docs.md` | `test_readme_status_docs` | Planned |\n"
    )

    recorded = run_cmd(
        "implement-record-section",
        "--sections-dir",
        str(sections),
        "--section",
        "section-01-status",
        "--review-status",
        "pass",
        "--verification-outcome", "passed", "--verification-source", "attestation", "--verification",
        "pytest -q", *MANUAL_WAIVER,
        "--commit",
        "abc123",
        "--flight",
        "off",
    )

    matrix = (tmp_path / "traceability.md").read_text()
    assert recorded["traceability_matrix"] == str(tmp_path / "traceability.md")
    assert "| Requirement | Plan Coverage | Section Coverage | Test Coverage | Implementation Evidence | Status |" in matrix
    assert (
        "| REQ-001 | `codex-plan.md` | `section-01-status.md` | `test_status_flow` | commit `abc123`; verification: `pytest -q` | Implemented |"
        in matrix
    )
    assert (
        "| REQ-002 | `codex-plan.md` | `section-02-docs.md` | `test_readme_status_docs` | - | Planned |"
        in matrix
    )


def test_implement_record_section_stores_evidence_and_refreshes_traceability(tmp_path: Path) -> None:
    sections = write_single_section_fixture(tmp_path)
    (tmp_path / "zagrosi_plan_config.json").write_text('{"depth_mode":"standard"}\n')
    (tmp_path / "implementation" / "code_review" / "section-01-foundation-decisions.md").write_text(
        "# Decisions\n\nAccepted implementation evidence and traceability updates.\n"
    )

    recorded = run_cmd(
        "implement-record-section",
        "--sections-dir",
        str(sections),
        "--section",
        "section-01-foundation",
        "--commit",
        "abc123",
        "--file",
        "scripts/zagrosi_skills.py",
        "--file",
        "scripts/zagrosi_skills.py",
        "--test-file",
        "tests/test_zagrosi_skills.py",
        "--review-artifact",
        "implementation/code_review/section-01-foundation-review.md",
        "--review-artifact",
        "implementation/code_review/section-01-foundation-decisions.md",
        "--verification-outcome", "passed", "--verification-source", "attestation", "--verification",
        "uv run pytest", *MANUAL_WAIVER,
        "--flight",
        "off",
    )

    assert recorded["success"] is True
    record = recorded["record"]
    assert record["files_changed"] == ["scripts/zagrosi_skills.py"]
    assert record["test_files"] == ["tests/test_zagrosi_skills.py"]
    assert record["review_artifacts"] == [
        "implementation/code_review/section-01-foundation-review.md",
        "implementation/code_review/section-01-foundation-decisions.md",
    ]
    assert record["verification"] == ["uv run pytest"]
    assert record["commit_status"] == "recorded"

    state = json.loads((tmp_path / "implementation" / "zagrosi_implement_state.json").read_text())
    persisted = state["completed_sections"]["section-01-foundation"]
    assert persisted["files_changed"] == ["scripts/zagrosi_skills.py"]
    assert persisted["test_files"] == ["tests/test_zagrosi_skills.py"]

    matrix = (tmp_path / "traceability.md").read_text()
    assert "Implementation Evidence" in matrix
    assert "abc123" in matrix
    assert "scripts/zagrosi_skills.py" in matrix
    assert "tests/test_zagrosi_skills.py" in matrix


def test_traceability_handles_legacy_implementation_records(tmp_path: Path) -> None:
    write_single_section_fixture(tmp_path)
    state_path = tmp_path / "implementation" / "zagrosi_implement_state.json"
    state_path.write_text(
        json.dumps(
            {
                "completed_sections": {
                    "section-01-foundation": {
                        "completed_at": "2026-05-18T00:00:00+00:00",
                        "commit": "abc123",
                        "notes": "legacy record",
                    }
                }
            }
        )
    )

    trace = run_cmd("traceability", "--planning-dir", str(tmp_path), "--strict")
    assert trace["success"] is True
    assert trace["implementation_evidence"]["section-01-foundation"]["commit"] == "abc123"


def test_implementation_state_reuses_substantive_legacy_review(tmp_path: Path) -> None:
    sections = write_single_section_fixture(tmp_path)
    (tmp_path / "zagrosi_plan_config.json").write_text('{"depth_mode":"standard"}\n')
    run_cmd(
        "implement-record-section",
        "--sections-dir",
        str(sections),
        "--section",
        "section-01-foundation",
        "--commit",
        "abc123",
        "--file",
        "scripts/zagrosi_skills.py",
        "--test-file",
        "tests/test_zagrosi_skills.py",
        "--review-artifact",
        "implementation/code_review/section-01-foundation-review.md",
        "--verification-outcome", "passed", "--verification-source", "attestation", "--verification",
        "uv run pytest", *MANUAL_WAIVER,
        "--flight",
        "off",
    )
    passed = run_cmd("lint-implementation-state", "--sections-dir", str(sections), "--strict")
    assert passed["success"] is True
    (tmp_path / "implementation" / "code_review" / "section-01-foundation-review.md").write_text("")
    missing = run_raw("lint-implementation-state", "--sections-dir", str(sections), "--strict")
    assert missing.returncode != 0
    assert "missing-review-status" in {item["code"] for item in json.loads(missing.stdout)["findings"]}


def test_implement_setup_blocks_missing_core_plan_artifacts_even_with_flight_off(tmp_path: Path) -> None:
    sections = tmp_path / "sections"
    sections.mkdir()
    (tmp_path / "spec.md").write_text("# Fix Forge\n\nREQ-001: Fix workflow shortcuts.\n")
    (tmp_path / "decisions.md").write_text(
        "# Decision Log\n\n"
        "| ID | Date | Decision | Alternatives | Rationale | Impact |\n"
        "|----|------|----------|--------------|-----------|--------|\n"
        "| DEC-001 | TBD | TBD | TBD | TBD | TBD |\n"
    )
    (tmp_path / "risk-register.md").write_text(
        "# Risk Register\n\n"
        "| ID | Risk | Severity | Likelihood | Mitigation | Section | Verification |\n"
        "|----|------|----------|------------|------------|---------|--------------|\n"
        "| RISK-001 | TBD | TBD | TBD | TBD | TBD | TBD |\n"
    )
    (tmp_path / "traceability.md").write_text(
        "# Traceability Matrix\n\n"
        "| Requirement | Plan Coverage | Section Coverage | Test Coverage | Status |\n"
        "|-------------|---------------|------------------|---------------|--------|\n"
        "| REQ-001 | TBD | TBD | TBD | TBD |\n"
    )
    (tmp_path / "quality-gates.md").write_text("# Quality Gates\n\n- `lint-plan`\n")
    (sections / "index.md").write_text(
        "<!-- PROJECT_CONFIG\n"
        "runtime: python-uv\n"
        "test_command: uv run pytest\n"
        "END_PROJECT_CONFIG -->\n\n"
        "<!-- SECTION_MANIFEST\n"
        "section-01-shortcut\n"
        "END_MANIFEST -->\n"
    )
    (sections / "section-01-shortcut.md").write_text("# Section\n\nTests first in `tests/test_zagrosi_skills.py`.\n")

    result = run_raw(
        "implement-setup",
        "--sections-dir",
        str(sections),
        "--target-dir",
        str(tmp_path),
        "--flight",
        "off",
    )

    assert result.returncode != 0
    payload = json.loads(result.stdout)
    assert payload["success"] is False
    assert "lint-plan-artifacts" in payload["blocking_gates"]
    codes = {item["code"] for item in payload["diagnostics"]}
    assert {"missing-plan", "missing-review"} <= codes
    assert "missing-research" not in codes
    assert "placeholder-decisions" not in codes


def test_legacy_implementation_uses_dependency_ready_order_and_rejects_early_record(tmp_path: Path) -> None:
    sections = write_non_topological_section_fixture(tmp_path)
    setup = run_cmd(
        "implement-setup",
        "--sections-dir",
        str(sections),
        "--target-dir",
        str(tmp_path),
        "--flight",
        "off",
    )
    assert setup["next_section"] == "section-03-storage"
    assert setup["ready_sections"] == ["section-03-storage"]

    blocked = run_raw(
        "implement-record-section",
        "--sections-dir",
        str(sections),
        "--section",
        "section-01-foundation",
        "--commit",
        "abc123",
        "--flight",
        "off",
    )
    assert blocked.returncode != 0
    assert json.loads(blocked.stdout)["incomplete_predecessors"] == ["section-03-storage"]

    unknown = run_raw(
        "implement-record-section",
        "--sections-dir",
        str(sections),
        "--section",
        "section-99-missing",
        "--commit",
        "abc123",
        "--flight",
        "off",
    )
    assert unknown.returncode != 0
    assert json.loads(unknown.stdout)["error_code"] == "unknown-section"


def test_implement_progress_preserves_overlapping_writes(tmp_path: Path, monkeypatch) -> None:
    module = load_zagrosi_module()
    planning = tmp_path / "planning"
    planning.mkdir()
    start = threading.Barrier(2)
    original_write_json = module.storage.write_json

    def slow_progress_write(path: Path, payload: dict) -> None:
        if path.name == "nicodeen-progress.json":
            time.sleep(0.05)
        original_write_json(path, payload)

    monkeypatch.setattr(module.storage, "write_json", slow_progress_write)

    def record(stage: str) -> int:
        start.wait(timeout=2)
        return module.progress.implement_progress(
            SimpleNamespace(
                planning_dir=str(planning),
                section="section-01-progress",
                stage=stage,
                command=None,
                result=f"{stage} recorded",
                notes=None,
            )
        )

    threads = [threading.Thread(target=record, args=(stage,)) for stage in ("red", "green")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=2)
    assert not any(thread.is_alive() for thread in threads)

    state = json.loads((planning / "implementation" / "nicodeen-progress.json").read_text())
    assert sorted(event["stage"] for event in state["events"]) == ["green", "red"]


@pytest.mark.parametrize("renamed", [False, True])
def test_final_implement_postflight_requires_every_section_recorded(tmp_path: Path, renamed: bool) -> None:
    planning = write_quality_plan_fixture(tmp_path / "planning")
    write_required_plan_artifacts(planning)
    if renamed:
        # A record left by a renamed section routes postflight through state lint, whose
        # unrecorded-section findings block only under --flight strict.
        state = planning / "implementation" / "zagrosi_implement_state.json"
        state.parent.mkdir(exist_ok=True)
        state.write_text(json.dumps({"completed_sections": {"section-09-removed": {}}}), encoding="utf-8")
    # The default flight, as Implement's Finish runs it.
    postflight = ("postflight", "--phase", "implement", "--planning-dir", str(planning), "--sections-dir",
                  str(planning / "sections"), "--target-dir", str(tmp_path), "--depth", "fast")
    result = run_raw(*postflight)
    payload = json.loads(result.stdout)

    assert result.returncode == 1 and payload["success"] is False
    assert payload["sections_recorded_complete"] is False
    assert payload["remaining_sections"] == ["section-01-auth"]
    assert payload["blocking_gates"] == ["implementation-progress"]
    progress_gate = next(gate for gate in payload["gates"] if gate["name"] == "implementation-progress")
    assert progress_gate["success"] is False and progress_gate["required"] is True
    # Only invalid records are linted before every section is recorded.
    assert ("lint-implementation-state" in [gate["name"] for gate in payload["gates"]]) == renamed
    # The reason, with what remains, reaches the pretty report too.
    assert "remaining: section-01-auth" in progress_gate["payload"]["error"]
    assert "remaining: section-01-auth" in run_raw(*postflight, "--pretty").stdout


def test_section_record_flight_defers_state_lint_while_sections_remain(tmp_path: Path) -> None:
    planning = two_sections(tmp_path / "plan")
    record = run_cmd("implement-record-section", "--sections-dir", str(planning / "sections"), "--section", SECTION,
                     "--review-status", "pass", "--verification-outcome", "passed", "--verification-source",
                     "attestation", "--verification", "pytest -q", *MANUAL_WAIVER, "--flight", "strict")

    assert record["recorded"] is True and record["postflight"]["success"] is True
    progress_gate = next(gate for gate in record["postflight"]["gates"] if gate["name"] == "implementation-progress")
    assert progress_gate["success"] is True and progress_gate["required"] is False
    assert progress_gate["payload"]["deferred_gate"] == "lint-implementation-state"


def test_lean_implementation_uses_machine_record_and_one_final_gate(tmp_path: Path) -> None:
    planning = write_lean_plan_fixture(tmp_path)
    sections = planning / "sections"

    record = run_cmd(
        "implement-record-section",
        "--sections-dir",
        str(sections),
        "--target-dir",
        str(tmp_path),
        "--section",
        "section-01-lean-default",
        "--review-status",
        "pass",
        "--verification-outcome", "passed", "--verification-source", "attestation", "--verification",
        "pytest tests/test_zagrosi_skills.py -q", *MANUAL_WAIVER,
        "--flight",
        "off",
    )

    assert record["record"]["review_status"] == "pass"
    assert record["traceability_matrix"] is None
    assert record["next_section"] is None
    assert record["ready_sections"] == []
    assert record["remaining_sections"] == []
    assert record["blocked_sections"] == {}
    assert "postflight" not in record
    assert not (planning / "implementation" / "code_review").exists()

    state = run_cmd("lint-implementation-state", "--sections-dir", str(sections), "--strict")
    assert state["success"] is True

    run_cmd("implement-verify", "--planning-dir", str(planning), "--target-dir", str(tmp_path),
            "--source", "attestation", "--outcome", "passed", "--evidence", "Full test suite passed")

    postflight = run_cmd(
        "postflight",
        "--phase",
        "implement",
        "--planning-dir",
        str(planning),
        "--sections-dir",
        str(sections),
        "--target-dir",
        str(tmp_path),
        "--depth",
        "lean",
        "--flight",
        "strict",
    )
    gate_names = [gate["name"] for gate in postflight["gates"]]
    assert postflight["success"] is True
    assert "lint-implementation-state" in gate_names
    assert "forge-score" not in gate_names


def test_progress_saved_after_capture_keeps_integration_receipt(tmp_path: Path) -> None:
    # Finish saves its rulings with implement-progress after the last capture. This target has no Git
    # and holds the planning folder, so the first progress lock must not count as a source change.
    planning = write_lean_plan_fixture(tmp_path)
    sections = planning / "sections"
    run_cmd("implement-record-section", "--sections-dir", str(sections), "--target-dir", str(tmp_path),
            "--section", "section-01-lean-default", "--review-status", "pass", "--verification-outcome", "passed",
            "--verification-source", "attestation", "--verification", "pytest tests/test_zagrosi_skills.py -q", *MANUAL_WAIVER,
            "--flight", "off")
    run_cmd("implement-verify", "--planning-dir", str(planning), "--target-dir", str(tmp_path),
            "--source", "attestation", "--outcome", "passed", "--evidence", "Full test suite passed")
    run_cmd("implement-progress", "--planning-dir", str(planning), "--section", "section-01-lean-default",
            "--stage", "review", "--notes", "Whole-change rulings: model: No findings.")
    assert (planning / "implementation" / "nicodeen-progress.json.lock").is_file()
    postflight = run_raw("postflight", "--phase", "implement", "--planning-dir", str(planning), "--sections-dir",
                         str(sections), "--target-dir", str(tmp_path), "--depth", "lean", "--flight", "strict")
    assert postflight.returncode == 0, json.loads(postflight.stdout)["blocking_gates"]


def test_lean_implement_preflight_uses_one_in_process_analysis(tmp_path: Path) -> None:
    planning = write_lean_plan_fixture(tmp_path / "planning")

    result = run_raw(
        "preflight",
        "--phase",
        "implement",
        "--sections-dir",
        str(planning / "sections"),
        "--target-dir",
        str(tmp_path),
    )

    assert result.returncode == 0, result.stderr + result.stdout
    assert len(result.stdout.encode()) <= 1_500
    preflight = json.loads(result.stdout)
    assert preflight["success"] is True
    names = {gate["name"] for gate in preflight["gates"]}
    assert names == {
        "sections-directory",
        "target-directory",
        "lint-plan",
        "lint-plan-artifacts",
        "lint-sections",
        "traceability",
        "lint-implementation-readiness",
    }
    assert {"doctor", "next-section", "suggest-section-splits", "status"}.isdisjoint(names)


def test_implement_preflight_preserves_readiness_findings_and_metrics(tmp_path: Path) -> None:
    planning = write_lean_plan_fixture(tmp_path / "planning")
    section = planning / "sections" / "section-01-lean-default.md"
    section.write_text(
        "# section-01-lean-default\n\n"
        "Goal: implement REQ-001. Dependencies: none.\n\n"
        "## Exact Path Ownership\n\n- Runtime module and focused tests.\n\n"
        "## Tests First\n\nAdd `test_missing_ownership`; expected failure comes first.\n\n"
        "## Implementation\n\nModify the runtime. Contract: explicit deep remains explicit.\n\n"
        "## Risks And Rollback\n\nRisk: missing coverage. Rollback: revert the change.\n\n"
        "## Acceptance And Verification\n\nREQ-001 is done when `pytest -q` passes.\n"
    )

    readiness_result = run_raw(
        "lint-implementation-readiness",
        "--planning-dir",
        str(planning),
        "--strict",
    )
    preflight_result = run_raw(
        "preflight",
        "--phase",
        "implement",
        "--sections-dir",
        str(planning / "sections"),
        "--target-dir",
        str(tmp_path),
        "--flight",
        "strict",
    )

    assert readiness_result.returncode != 0
    assert preflight_result.returncode != 0
    readiness = json.loads(readiness_result.stdout)
    preflight = json.loads(preflight_result.stdout)
    gate = next(gate for gate in preflight["gates"] if gate["name"] == "lint-implementation-readiness")
    assert gate["success"] is False
    assert [preflight["diagnostics"][index] for index in gate["payload"]["finding_refs"]] == readiness["findings"]
    full_report = json.loads(Path(preflight["full_report"]).read_text())
    assert next(gate for gate in full_report["gates"] if gate["name"] == "lint-implementation-readiness")["payload"] == readiness
    assert {item["code"] for item in readiness["findings"]} == {"no-file-ownership"}
    assert readiness["sections"][0]["section"] == "section-01-lean-default"
    assert readiness["sections"][0]["file_count"] == 0
    assert readiness["sections"][0]["files"] == []


def test_mutable_implement_setup_propagates_preflight_failure(tmp_path: Path) -> None:
    planning = write_lean_plan_fixture(tmp_path / "planning")
    sections = planning / "sections"
    (sections / "section-01-lean-default.md").write_text(
        "# section-01-lean-default\n\nREQ-001 changes `scripts/zagrosi_skills.py`.\n"
    )

    result = run_raw(
        "implement-setup",
        "--sections-dir",
        str(sections),
        "--target-dir",
        str(tmp_path),
        "--flight",
        "strict",
    )

    assert result.returncode == 1, result.stderr + result.stdout
    payload = json.loads(result.stdout)
    assert payload["success"] is False
    assert "lint-sections" in payload["blocking_gates"]
    assert "lint-implementation-readiness" in payload["blocking_gates"]


@DETACHED_POSIX_ONLY
def test_detached_implement_setup_propagates_preflight_failure_without_planning_writes(
    tmp_path: Path,
) -> None:
    planning = write_lean_plan_fixture(tmp_path / "planning")
    sections = planning / "sections"
    (sections / "section-01-lean-default.md").write_text(
        "# section-01-lean-default\n\nREQ-001 changes `scripts/zagrosi_skills.py`.\n"
    )
    target = tmp_path / "target"
    target.mkdir()
    implementation_root = tmp_path / "detached-implementation"
    admission_pinner = write_test_admission_pinner(
        tmp_path / "admission-pinner.json",
        planning_dir=planning,
    )
    expected_planning = planning_tree_snapshot(planning)

    result = run_raw(
        "implement-setup",
        "--sections-dir",
        str(sections),
        "--target-dir",
        str(target),
        "--implementation-root",
        str(implementation_root),
        "--admission-pinner",
        str(admission_pinner),
        "--expected-admission-pinner-sha256",
        file_sha256(admission_pinner),
        *implementation_source_args(),
        "--flight",
        "strict",
    )

    assert result.returncode == 1, result.stderr + result.stdout
    payload = json.loads(result.stdout)
    assert payload["success"] is False
    assert payload["mode"] == "detached-frozen"
    assert payload["preflight"]["success"] is False
    assert "lint-sections" in payload["preflight"]["blocking_gates"]
    assert "lint-implementation-readiness" in payload["preflight"]["blocking_gates"]
    assert planning_tree_snapshot(planning) == expected_planning


def test_lean_record_rejects_incomplete_review_or_verification(tmp_path: Path) -> None:
    planning = write_lean_plan_fixture(tmp_path)
    sections = planning / "sections"

    blocked = run_raw(
        "implement-record-section",
        "--sections-dir",
        str(sections),
        "--section",
        "section-01-lean-default",
        "--review-status",
        "blocked",
        "--verification-outcome", "passed", "--verification-source", "attestation", "--verification",
        "pytest -q", *MANUAL_WAIVER,
        "--flight",
        "off",
    )
    unverified = run_raw(
        "implement-record-section",
        "--sections-dir",
        str(sections),
        "--section",
        "section-01-lean-default",
        "--review-status",
        "pass",
        "--flight",
        "off",
    )

    assert blocked.returncode != 0
    assert unverified.returncode != 0
    assert json.loads(blocked.stdout)["error_code"] == "incomplete-lean-record"
    assert not (planning / "implementation" / "zagrosi_implement_state.json").exists()

    state_dir = planning / "implementation"
    state_dir.mkdir(exist_ok=True)
    (state_dir / "zagrosi_implement_state.json").write_text(
        json.dumps(
            {
                "completed_sections": {
                    "section-01-lean-default": {
                        "completed_at": "2026-09-01T00:00:00Z",
                        "review_status": "blocked",
                        "verification": [],
                    }
                }
            }
        )
    )
    postflight = run_raw(
        "postflight",
        "--phase",
        "implement",
        "--planning-dir",
        str(planning),
        "--sections-dir",
        str(sections),
        "--target-dir",
        str(tmp_path),
        "--depth",
        "lean",
    )

    assert postflight.returncode != 0
    payload = json.loads(postflight.stdout)
    assert "lint-implementation-state" in payload["blocking_gates"]


SECOND = "section-02-consumer"
RULINGS = "Whole-change rulings: claude-opus-5-5: "
RULED = f"{RULINGS}Reviewed: {SECTION}, {SECOND}. No findings."


def invoke(forge, capsys, *args: str) -> tuple[int, dict]:
    code = forge.entrypoint.main(list(args))
    return code, json.loads(capsys.readouterr().out)


def record_attested(forge, capsys, planning: Path, section: str, status: str, *extra: str) -> tuple[int, dict]:
    return invoke(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                  "--target-dir", str(planning.parent), "--section", section, "--review-status", status,
                  "--verification-outcome", "passed", "--verification-source", "attestation",
                  "--verification", "pytest -q", *MANUAL_WAIVER, "--flight", "off", *extra)


@pytest.mark.parametrize("depth", ["lean", "fast"])
def test_lean_sections_defer_their_fresh_review_to_finish(tmp_path: Path, capsys, depth: str) -> None:
    forge = load_zagrosi_module()
    planning = two_sections(tmp_path / "plan", depth=depth)
    # No section reviewer ran, so a deferred record names none.
    code, refused = record_attested(forge, capsys, planning, SECTION, "deferred", "--review-model", "claude-opus-5-5")
    assert code == 1 and "deferred-review-model" in {item["code"] for item in refused["findings"]}, refused
    code, first = record_attested(forge, capsys, planning, SECTION, "deferred", "--model", "claude-opus-5-5")
    assert code == 0, first
    # The deferred review still closes the section for its successor, whose returned record defers too.
    assert first["record"]["review_status"] == "deferred" and first["next_section"] == SECOND
    command = first["entry"]["commands"]["record"]
    assert command[command.index("--review-status") + 1] == "deferred" and "--review-model" not in command
    code, last = record_attested(forge, capsys, planning, SECOND, "deferred")
    assert code == 0, last
    # Finish names the sections its rulings must declare.
    assert last["whole_change_review"]["deferred_sections"] == [SECTION, SECOND]
    assert f"must declare Reviewed: {SECTION}, {SECOND}" in last["next_action"]


@pytest.mark.parametrize("depth,sections", [("standard", 2), ("deep", 2), ("lean", 1)])
def test_only_lean_plans_with_several_sections_defer_reviews(tmp_path: Path, capsys, depth: str, sections: int) -> None:
    forge = load_zagrosi_module()
    planning = two_sections(tmp_path / "plan", depth=depth) if sections == 2 else make_plan(tmp_path / "plan", depth)
    code, result = record_attested(forge, capsys, planning, SECTION, "deferred")
    assert code == 1, result
    finding = next(item for item in result["findings"] if item["code"] == "review-not-deferrable")
    assert "a lean plan with more than one section" in finding["message"]
    assert SECTION not in forge.state.load_implementation_state(planning)["completed_sections"]
    # Their returned record command still asks for the fresh review and its model.
    code, entry = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert code == 0, entry
    assert {"<review-status>", "<review-model>"} <= set(entry["commands"]["record"])


@pytest.mark.parametrize("statuses,notes,uncovered", [
    # Missing rulings, findings without rulings and a review that never ran cover no deferred section.
    (("deferred", "deferred"), (), [SECTION, SECOND]),
    (("deferred", "deferred"), (f"Whole-change findings: claude-opus-5-5: {SECTION} drops case.",), [SECTION, SECOND]),
    (("deferred", "deferred"), (f"Whole-change rulings: Not reviewed: no subagent for {SECTION} or {SECOND}.",),
     [SECTION, SECOND]),
    (("deferred", "deferred"), (f"Whole-change rulings: Not reviewed: Reviewed: {SECTION}, {SECOND}.",),
     [SECTION, SECOND]),
    # Only a declaration right after the model covers a section: naming one elsewhere, even to say it was
    # skipped or not reviewed, covers nothing.
    (("deferred", "deferred"), (f"{RULINGS}{SECTION} was not reviewed.",), [SECTION, SECOND]),
    (("deferred", "deferred"), (f"{RULINGS}Fixed one. {SECTION} and {SECOND} were skipped.",), [SECTION, SECOND]),
    (("deferred", "deferred"), (f"{RULINGS}No findings. Reviewed: {SECTION}, {SECOND}.",), [SECTION, SECOND]),
    (("deferred", "deferred"), (f"{RULINGS}Not Reviewed: {SECTION}, {SECOND}.",), [SECTION, SECOND]),
    (("deferred", "deferred"), (f"Whole-change rulings: Reviewed: {SECTION}, {SECOND}.",), [SECTION, SECOND]),
    # The declaration holds exact section IDs and nothing else; a longer ID declares another section.
    (("deferred", "deferred"), (f"{RULINGS}Reviewed: {SECTION}, {SECOND} was not reviewed.",), [SECTION, SECOND]),
    (("deferred", "deferred"), (f"{RULINGS}Reviewed: {SECTION} skipped, {SECOND}.",), [SECTION, SECOND]),
    (("deferred", "deferred"), (RULED.replace(SECTION, SECTION + "s"),), [SECTION]),
    (("deferred", "deferred"), (f"{RULINGS}Reviewed: {SECOND}. Not reviewed: {SECTION}.",), [SECTION]),
    (("deferred", "deferred"), (f"Whole-change findings: claude-opus-5-5: {SECTION} drops case.", RULED), []),
    # As in the attestation, the latest rulings count.
    (("deferred", "deferred"), (RULED, f"{RULINGS}Reviewed: {SECOND}. Fixed one."), [SECTION]),
    # A model ID may hold a colon, and two reviewers' models share the declaration.
    (("deferred", "deferred"),
     (f"Whole-change rulings: us.anthropic.claude-opus-5-5-v1:0 and gpt-6.2-astra: Reviewed: {SECTION}, {SECOND}.",), []),
    # Only deferred sections need declaring, and a run without them keeps its gates.
    (("pass", "deferred"), (f"{RULINGS}Reviewed: {SECOND}. No findings.",), []),
    (("pass", "fixed"), (), None),
])
def test_final_postflight_needs_rulings_declaring_each_deferred_section(
        tmp_path: Path, capsys, statuses: tuple[str, str], notes: tuple[str, ...], uncovered: list[str] | None) -> None:
    forge = load_zagrosi_module()
    planning = two_sections(tmp_path / "plan")
    code, result = invoke(forge, capsys, "implement-setup", "--sections-dir", str(planning / "sections"),
                          "--target-dir", str(tmp_path), "--flight", "off")
    assert code == 0, result
    for section, status in zip((SECTION, SECOND), statuses, strict=True):
        code, result = record_attested(forge, capsys, planning, section, status)
        assert code == 0, result
    code, result = invoke(forge, capsys, "implement-verify", "--planning-dir", str(planning), "--target-dir",
                          str(tmp_path), "--source", "attestation", "--outcome", "passed", "--evidence", "Suite passed")
    assert code == 0, result
    for note in notes:
        code, result = invoke(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECOND,
                              "--stage", "review", "--notes", note)
        assert code == 0, result
    code, status = invoke(forge, capsys, "status", "--path", str(planning))
    assert code == 0, status
    code, result = invoke(forge, capsys, "postflight", "--phase", "implement", "--planning-dir", str(planning),
                          "--sections-dir", str(planning / "sections"), "--target-dir", str(tmp_path), "--full-output")
    gate = next((gate for gate in result["gates"] if gate["name"] == "whole-change-review"), None)
    if uncovered is None:
        assert code == 0 and gate is None, result
        return
    assert gate is not None and gate["success"] is (not uncovered) and (code == 0) is (not uncovered), result
    # The Finish action names what the rulings still miss, and the failing gate says how to declare it.
    assert ("must declare Reviewed: " + ", ".join(uncovered) in status["next_action"]) is bool(uncovered), status["next_action"]
    if uncovered:
        assert gate["payload"]["uncovered_sections"] == uncovered
        assert ("--stage review --notes 'Whole-change rulings: <model>: Reviewed: <section>, <section>. <rulings>'"
                in gate["payload"]["message"]), gate["payload"]["message"]


def test_unproven_sections_are_never_covered_by_the_whole_change_review(tmp_path: Path, capsys, monkeypatch) -> None:
    forge = load_zagrosi_module()
    # Every saved time is a second later than the one before, so rulings saved before a record predate it.
    start, ticks = datetime.now(timezone.utc).replace(microsecond=0), itertools.count()
    monkeypatch.setattr(forge.storage, "now_iso", lambda: (start + timedelta(seconds=next(ticks))).isoformat())
    planning = two_sections(tmp_path / "plan")

    def run(*args: str) -> dict:
        code, result = invoke(forge, capsys, *args)
        assert code == 0, result
        return result

    def finish(rulings: str | None) -> tuple[int, list[str], dict]:
        run("implement-verify", "--planning-dir", str(planning), "--target-dir", str(tmp_path), "--source",
            "attestation", "--outcome", "passed", "--evidence", "Suite passed")
        if rulings:
            run("implement-progress", "--planning-dir", str(planning), "--section", SECTION, "--stage", "review",
                "--notes", rulings)
        code, result = invoke(forge, capsys, "postflight", "--phase", "implement", "--planning-dir", str(planning),
                              "--sections-dir", str(planning / "sections"), "--target-dir", str(tmp_path), "--full-output")
        return code, [gate["name"] for gate in result["gates"]], result

    run("implement-setup", "--sections-dir", str(planning / "sections"), "--target-dir", str(tmp_path), "--flight", "off")
    assert record_attested(forge, capsys, planning, SECTION, "deferred")[0] == 0
    run("implement-progress", "--planning-dir", str(planning), "--section", SECOND, "--stage", "disputed",
        "--reason", "REQ-001 contradicts the caller contract.", "--requirement", "REQ-001")
    # Rulings declaring the disputed section never make it reviewed or done: the run stops on unproven-sections,
    # and the whole-change-review gate waits until every section is recorded, so the two never meet.
    code, names, result = finish(RULED)
    assert code == 1 and "unproven-sections" in names and "whole-change-review" not in names, names
    # Reopened and recorded after those rulings, the section stays uncovered until rulings saved since declare it.
    run("implement-progress", "--planning-dir", str(planning), "--section", SECOND, "--stage", "started")
    assert record_attested(forge, capsys, planning, SECOND, "deferred")[0] == 0
    code, names, result = finish(None)
    assert code == 1 and "unproven-sections" not in names, names
    gate = next(gate for gate in result["gates"] if gate["name"] == "whole-change-review")
    assert gate["payload"]["uncovered_sections"] == [SECOND], gate
    code, names, result = finish(RULED)
    assert code == 0 and "whole-change-review" in names and "unproven-sections" not in names, result
