"""Evidence for a required compatibility section waits for activation, so an early capture cannot block it."""
from __future__ import annotations

import json
import sys

import pytest

from test_compact_plan import SECTION, forge, invoke
from test_compatibility_workflows import record, setup, verify, workspace, write_checks
from test_contract_amendments import progress, started


def capture(forge, capsys, planning, target, *argv):
    return invoke(forge, capsys, "implement-verify", "--planning-dir", str(planning), "--target-dir", str(target),
                  "--section", SECTION, "--", sys.executable, *argv)


def test_evidence_waits_for_activation(forge, tmp_path, capsys):
    # Replays the run of 2026-12-04: a red capture saved before activation blocked activation for good.
    planning, target = workspace(tmp_path)
    code, payload = capture(forge, capsys, planning, target, "-c", "raise SystemExit(1)")
    assert code == 1 and f"implement-setup --section {SECTION}" in payload["error"], payload
    code, payload = progress(forge, capsys, planning, "red", "--command", "pytest", "--result", "fails")
    assert (code, payload.get("error_code")) == (1, "section-not-activated"), payload
    assert f"implement-setup --section {SECTION}" in payload["error"]
    assert not (planning / "implementation/verification").exists()
    assert not (planning / "implementation/nicodeen-progress.json").exists()
    code, payload = setup(forge, capsys, planning, target, "--section", SECTION)
    assert code == 0, payload
    assert forge.compatibility.receipt_path(planning, SECTION).is_file()
    assert capture(forge, capsys, planning, target, "-c", "raise SystemExit(1)")[0] == 1
    assert json.loads(forge.verification.receipt_path(planning, SECTION).read_text())["outcome"] == "failed"
    assert progress(forge, capsys, planning, "red", "--command", "pytest", "--result", "fails")[0] == 0


def test_activation_still_refuses_retained_work(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    assert progress(forge, capsys, planning, "red", "--command", "pytest", "--result", "fails")[0] == 0
    pair = forge.compatibility.receipt_path(planning, SECTION)
    pair.unlink()
    before = {item: item.read_bytes() for item in planning.rglob("*") if item.is_file()}
    code, payload = capture(forge, capsys, planning, target, "-c", "pass")
    assert (code, payload.get("error_code")) == (1, "origin-missing"), payload
    assert "Retained work cannot establish a new origin" in payload["error"]
    # A receipt lost after activation is restored; one never written, as for work saved before activation by an
    # older helper, leaves only planning the remaining work anew.
    assert "remaining work anew" in payload["error"]
    code, payload = progress(forge, capsys, planning, "green")
    assert (code, payload.get("error_code")) == (1, "origin-missing"), payload
    assert "Retained work cannot establish a new origin" in payload["error"]
    code, payload = record(forge, capsys, planning, target)
    assert code == 1 and "restore the original receipt" in payload["error"], payload
    code, payload = setup(forge, capsys, planning, target, "--section", SECTION)
    assert code == 1 and "restore" in payload["error"].lower(), payload
    assert {item: item.read_bytes() for item in planning.rglob("*") if item.is_file()} == before


@pytest.mark.parametrize("stage", [
    ("blocked", "--reason", "The locale table is missing.", "--requirement", "REQ-001"),
    ("amended", "--reason", "Review finding 1: inner spaces stay."),
])
def test_outcomes_and_amendments_name_a_missing_origin(forge, tmp_path, capsys, stage):
    # Agents route on error_code, so every progress stage names the restore path with the code captures give.
    planning, _ = started(forge, capsys, tmp_path)
    assert progress(forge, capsys, planning, "red", "--command", "pytest", "--result", "fails")[0] == 0
    forge.compatibility.receipt_path(planning, SECTION).unlink()
    code, payload = progress(forge, capsys, planning, *stage)
    assert (code, payload.get("error_code")) == (1, "origin-missing"), payload
    assert "Retained work cannot establish a new origin" in payload["error"]


def test_outcomes_check_reasons_as_amendments_do(forge, tmp_path, capsys):
    planning, _ = started(forge, capsys, tmp_path)
    for reason in ("<reason>", "TBD", "One line.\nAnother line."):
        code, payload = progress(forge, capsys, planning, "blocked", "--reason", reason, "--requirement", "REQ-001")
        assert (code, payload.get("error_code")) == (1, "outcome-evidence") and "--reason" in payload["error"], payload
    code, payload = progress(forge, capsys, planning, "blocked", "--reason", "The locale table is missing.",
                             "--requirement", "REQ-001", section="section-09-unknown")
    assert (code, payload.get("error_code")) == (1, "outcome-evidence"), payload
    assert "not a section of this plan" in payload["error"]
    assert not (planning / "implementation/nicodeen-progress.json").exists()


@pytest.mark.parametrize("evidence", [
    ("implement-verify", "--source", "attestation", "--outcome", "failed", "--evidence", "The red run fails."),
    ("implement-verify", "--integration", "--", sys.executable, "-c", "pass"),
    ("implement-progress", "--stage", "started"),
    ("implement-progress", "--stage", "review", "--notes", "Review: no findings."),
])
def test_every_kind_of_evidence_waits_for_activation(forge, tmp_path, capsys, evidence):
    planning, target = workspace(tmp_path)
    command, *argv = evidence
    where = ("--target-dir", str(target)) if command == "implement-verify" else ()
    code, payload = invoke(forge, capsys, command, "--planning-dir", str(planning), *where, "--section", SECTION, *argv)
    assert (code, payload.get("error_code")) == (1, "section-not-activated"), payload
    assert f"implement-setup --section {SECTION}" in payload["error"]
    assert not (planning / "implementation/verification").exists()
    assert not list(planning.rglob("*progress.json"))


def test_recorded_section_takes_notes_without_its_live_pair(forge, tmp_path, capsys):
    # Finish saves whole-change rulings under the last section; its completion record keeps the pair.
    planning, target = workspace(tmp_path)
    assert setup(forge, capsys, planning, target)[0] == 0
    write_checks(target)
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0
    assert record(forge, capsys, planning, target)[0] == 0
    pair = forge.compatibility.receipt_path(planning, SECTION)
    pair.rename(pair.with_suffix(".saved"))
    code, payload = progress(forge, capsys, planning, "review", "--notes", "Whole-change rulings: m: No findings.")
    assert code == 0, payload


def test_progress_keeps_its_own_errors(forge, tmp_path, capsys):
    planning, _ = workspace(tmp_path)
    implementation = planning / "implementation"
    implementation.mkdir()
    for name in ("nicodeen-progress.json", "forge-progress.json"):
        (implementation / name).write_text(json.dumps({"created_at": "2026-11-20T09:00:00Z", "events": []}))
    code, payload = progress(forge, capsys, planning, "red", "--command", "pytest", "--result", "fails")
    assert (code, payload.get("error_code")) == (1, "ambiguous-progress"), payload
    (implementation / "forge-progress.json").unlink()
    state = forge.state.implementation_state_path(planning)
    state.write_text("not JSON")
    code, payload = progress(forge, capsys, planning, "red", "--command", "pytest", "--result", "fails")
    assert code == 1 and str(state) in payload["error"] and "error_code" not in payload, payload
    assert state.read_text() == "not JSON"
