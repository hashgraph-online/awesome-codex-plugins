"""The evidence predicate is lifted from nicodeen's own records and validated by its checked-in schema."""

from __future__ import annotations

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from attestation_support import (LATER, PLAN, STATEMENT, WAIVER, check, commit, finish, finished_repository, forge,
                                 git, new_repository, record_section, run)
from forge_test_helpers import ROOT
from test_compact_plan import SECTION
from test_verification_symlinks import symlink

SCHEMAS = ROOT / "scripts/forge/schemas"
SCHEMA = SCHEMAS / "forge-evidence-v2.schema.json"


@pytest.mark.parametrize("redirect", ["GIT_CONFIG", "GIT_DIR"])
def test_sandbox_setup_keeps_git_writes_in_its_own_repository(tmp_path, monkeypatch, redirect):
    settings = tmp_path / "settings"
    original = b"[user]\n\tname = Outside\n"
    settings.write_bytes(original)
    outside = tmp_path / "other.git"
    with monkeypatch.context() as env:
        env.setenv(redirect, str(settings if redirect == "GIT_CONFIG" else outside))
        repo = new_repository(tmp_path / "repo")
    assert settings.read_bytes() == original and not outside.exists()
    assert [git(repo, "config", "--local", key) for key in ("maintenance.auto", "gc.auto")] == ["false", "0"]


@pytest.fixture(scope="module")
def runtime():
    return forge()


@pytest.fixture(scope="module")
def finished(runtime, tmp_path_factory):
    return finished_repository(runtime, tmp_path_factory.mktemp("finished") / "repo", late_red=True)


@pytest.fixture
def copy(finished, tmp_path):
    return Path(shutil.copytree(finished, tmp_path / "copy", symlinks=True))


def test_collect_lifts_runs_rulings_and_record_hashes(runtime, finished):
    # No background maintenance runs while the copy fixture copies `.git`.
    assert [git(finished, "config", key) for key in ("maintenance.auto", "gc.auto")] == ["false", "0"]
    planning = finished / PLAN
    collected = runtime.attestation_records.collect(planning, finished)

    assert set(collected) == {"plan", "sections", "integration", "finish_review", "records"}
    assert collected["plan"] == {"depth": "lean", "requirements": ["REQ-001"], "sections": [SECTION]}
    entry = collected["sections"][SECTION]
    assert entry["requirements"] == ["REQ-001"] and entry["review"] == "pass"
    assert entry["notes"] == "Deferred: Unicode labels." and entry["compatibility"] is None and entry["journeys"] == []
    reds = {red["kind"]: red for red in entry["red"]}  # Progress events keep whole seconds, so pick by kind.
    assert len(entry["red"]) == 2 and reds["captured"]["exit_code"] == 1 and reds["captured"]["outcome"] == "failed"
    assert reds["declared"] == {"kind": "declared", "command": "pytest tests/test_labels.py", "result": "1 failed",
                                "recorded_at": reds["declared"]["recorded_at"]}
    [late] = entry["late_red"]
    assert late["command"] == "pytest tests/test_review_fix.py"
    green = entry["green"]
    assert green["kind"] == "captured" and green["exit_code"] == 0 and green["outcome"] == "passed"
    assert set(green) == {"kind", "command", "exit_code", "outcome", "started_at", "finished_at",
                          "output_digest", "source_digest"}
    assert collected["integration"]["exit_code"] == 0
    assert collected["finish_review"] == {"reviewed": True, "model": "test-model", "rulings": "No findings.",
                                          "recorded_at": collected["finish_review"]["recorded_at"]}
    implementation = f"{PLAN}/implementation"
    expected = {f"{PLAN}/spec.md", f"{PLAN}/sections/index.md", f"{PLAN}/sections/{SECTION}.md",
                f"{implementation}/zagrosi_implement_state.json", f"{implementation}/nicodeen-progress.json",
                f"{implementation}/verification/integration.json"}
    archives = {name for name in collected["records"] if "/history/" in name}
    assert set(collected["records"]) == expected | archives and len(archives) == 1
    for name, digest in collected["records"].items():
        assert hashlib.sha256((finished / name).read_bytes()).hexdigest() == digest
    assert str(finished) not in json.dumps(collected["records"]) + json.dumps(collected["plan"])


def test_collect_keeps_a_failed_section_capture_left_in_place(runtime, tmp_path):
    repo = new_repository(tmp_path / "repo")
    record_section(runtime, repo, red=False)
    check(runtime, repo, 1, "--section", SECTION)  # A Finish fix's failing check, never replaced by a section capture.
    finish(runtime, repo)
    collected = runtime.attestation_records.collect(repo / PLAN, repo)
    entry = collected["sections"][SECTION]
    [late] = entry["late_red"]
    assert entry["red"] == [] and late["kind"] == "captured" and late["exit_code"] == 1
    assert f"{PLAN}/implementation/verification/{SECTION}.json" in collected["records"]


@pytest.mark.parametrize(("argv", "exit_code"), [
    (("nicodeen-no-such-command",), 127),  # The command never started.
    ((sys.executable, "-c", "raise SystemExit(125)"), 125),  # As a pass whose descendants escaped cleanup exits.
    ((sys.executable, "-c", "raise SystemExit(130)"), 130),  # As a cancelled run exits.
    ((sys.executable, "-c", "open('written.py', 'w').close(); raise SystemExit(1)"), 1),  # It changed its inputs.
])
def test_collect_ignores_failures_that_are_no_red_run(runtime, tmp_path, argv, exit_code):
    """Exits 125, 126, 127 and 130 are no verdict of the check, and a run that changed its inputs proves nothing."""
    repo = new_repository(tmp_path / "repo")
    result = run(runtime, "implement-verify", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo),
                 "--section", SECTION, "--", *argv)[1]
    assert (result["outcome"], result["exit_code"]) == ("failed", exit_code), result
    assert exit_code != 1 or result["error"].startswith("Inputs changed while the check ran"), result
    record_section(runtime, repo, red=False)
    finish(runtime, repo)
    assert runtime.attestation_records.collect(repo / PLAN, repo)["sections"][SECTION]["red"] == []


@pytest.mark.parametrize("typed", [False, True], ids=["captured green", "typed green"])
@pytest.mark.parametrize("reader", [False, True], ids=["elsewhere", "where it is read"])
def test_collect_leaves_out_a_failing_run_copied_from_another_plan_folder(runtime, copy, typed, reader):
    """It shows nothing about the builder's checkout, so no statement or packet counts it, not even one read in the
    folder that captured it."""
    plan = copy / PLAN
    if typed:
        path = plan / "implementation/zagrosi_implement_state.json"
        state = json.loads(path.read_text())
        record = state["completed_sections"][SECTION]
        record["verification_result"] = {
            "version": 1, "source": "attestation", "outcome": "passed", "evidence": ["Checked by hand."],
            "planning_dir": record["verification_result"]["snapshot"]["planning_dir"]}
        path.write_text(json.dumps(state))
    expected = runtime.attestation_records.collect(plan, copy)
    assert [run["kind"] for run in expected["sections"][SECTION]["red"]].count("captured") == 1
    history = plan / "implementation/verification/history" / SECTION
    [red] = history.glob("*.json")
    receipt = json.loads(red.read_text())
    receipt["snapshot"]["planning_dir"] = str(plan) if reader else "/home/alex/app/planning"
    (history / "copied.json").write_text(json.dumps({**receipt, "exit_code": 2}))
    assert runtime.attestation_records.collect(plan, copy) == expected


def test_collect_lifts_the_same_runs_wherever_a_moved_plan_is_read(runtime, copy, tmp_path):
    """A failure captured once the plan moved names neither its green's folder nor the one a verifier reads."""
    check(runtime, copy, 1, "--section", SECTION)
    check(runtime, copy, 0)
    clone = Path(shutil.copytree(copy, tmp_path / "clone", symlinks=True))
    lifted = runtime.attestation_records.collect(copy / PLAN, copy)
    assert [run["kind"] for run in lifted["sections"][SECTION]["late_red"]] == ["declared", "captured"]
    assert runtime.attestation_records.collect(clone / PLAN, clone) == lifted


def test_collect_refuses_a_failed_capture_after_integration(runtime, copy):
    check(runtime, copy, 1, "--section", SECTION)  # Such as a flaky rerun once the integration run passed.
    with pytest.raises(runtime.attestation_records.EvidenceError) as raised:
        runtime.attestation_records.collect(copy / PLAN, copy)
    assert raised.value.code == "stale-integration" and "after the integration run" in str(raised.value)


def test_collect_ignores_a_run_with_no_verdict_after_integration(runtime, finished, copy):
    """Only a red run after integration stales it; a cancelled run is no red run."""
    result = run(runtime, "implement-verify", "--planning-dir", str(copy / PLAN), "--target-dir", str(copy),
                 "--section", SECTION, "--", sys.executable, "-c", "raise SystemExit(130)")[1]
    assert result["exit_code"] == 130, result
    collect = runtime.attestation_records.collect
    assert collect(copy / PLAN, copy)["sections"] == collect(finished / PLAN, finished)["sections"]


def record_typed(runtime, repo: Path, *waiver: str) -> tuple[dict, dict]:
    """A captured failing run, the change, then a green typed at recording: the run and the section's record."""
    red = json.loads(Path(check(runtime, repo, 1, "--section", SECTION)["receipt_path"]).read_text())
    (repo / "labels.py").write_text("labels = True\n")
    code, result = run(runtime, "implement-record-section", "--sections-dir", str(repo / PLAN / "sections"),
                       "--target-dir", str(repo), "--section", SECTION, "--review-status", "pass", "--flight", "off",
                       "--verification-source", "inspection", "--verification-outcome", "passed",
                       "--verification", "Opened the labels page", *waiver)
    assert code == 0, result
    return red, result["record"]


@pytest.mark.parametrize("waiver", [(), ("--red-waiver", *WAIVER)], ids=["paired", "waived"])
@pytest.mark.parametrize("older", [False, True], ids=["this release", "a release that saved no folder"])
def test_a_typed_green_keeps_its_failing_run_once_its_plan_moves(runtime, tmp_path, monkeypatch, waiver, older):
    """The integration run captured after the move and the reader's own path both name another folder."""
    repo, moved = new_repository(tmp_path / "repo"), "planning/renamed"
    red, record = record_typed(runtime, repo, *waiver)
    assert record["verification_result"]["planning_dir"] == red["snapshot"]["planning_dir"]
    plan = (repo / PLAN).rename(repo / moved)
    if older:
        path = plan / "implementation/zagrosi_implement_state.json"
        state = json.loads(path.read_text())
        del state["completed_sections"][SECTION]["verification_result"]["planning_dir"]
        path.write_text(json.dumps(state, indent=2, sort_keys=True) + "\n")
    teammate = {**red["snapshot"], "planning_dir": "/home/alex/app/planning/feature", "target_dir": "/home/alex/app"}
    history = plan / "implementation/verification/history" / SECTION
    history.mkdir(parents=True)
    (history / "copied.json").write_text(json.dumps({**red, "exit_code": 2, "snapshot": teammate}))
    commit(repo, "move the plan")
    monkeypatch.setattr("attestation_support.PLAN", moved)
    finish(runtime, repo)
    commit(repo, "implementation")
    lifted = runtime.attestation_records.collect(plan, repo)
    assert [run["finished_at"] for run in lifted["sections"][SECTION]["red"]] == [red["finished_at"]]
    code, built = run(runtime, "attest-build", "--planning-dir", str(plan), "--target-dir", str(repo))
    assert code == 0, built
    clone = Path(shutil.copytree(repo, tmp_path / "clone", symlinks=True))
    assert runtime.attestation_records.collect(clone / moved, clone) == lifted


def test_collect_counts_a_red_from_the_second_a_manual_green_was_recorded(runtime, tmp_path):
    """Records keep whole seconds, so collection compares a manual green's reds as the red-run gate does."""
    repo = new_repository(tmp_path / "repo")
    red, record = record_typed(runtime, repo)
    assert record["red_run"]["finished_at"] == red["finished_at"], record
    # Recorded within the second the red run ended, as a fast record can be.
    second = datetime.fromisoformat(red["finished_at"]).replace(microsecond=0).isoformat()
    state = repo / PLAN / "implementation/zagrosi_implement_state.json"
    saved = json.loads(state.read_text())
    saved["completed_sections"][SECTION]["completed_at"] = second
    state.write_text(json.dumps(saved, indent=2, sort_keys=True) + "\n")
    finish(runtime, repo)
    entry = runtime.attestation_records.collect(repo / PLAN, repo)["sections"][SECTION]
    assert [run["finished_at"] for run in entry["red"]] == [red["finished_at"]] and entry["late_red"] == [], entry
    commit(repo, "implementation")
    code, built = run(runtime, "attest-build", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))
    assert code == 0, built


def test_a_receipt_collection_skips_is_no_red_run_to_the_gate(runtime, finished):
    """A run that finishes before it starts orders nothing, for collection and the red-run gate alike."""
    [red] = (finished / PLAN / "implementation/verification/history" / SECTION).glob("*.json")
    data = json.loads(red.read_text())
    assert runtime.red_runs.red_problem(data) is None
    assert "finishes before it starts" in runtime.red_runs.red_problem(data | {"started_at": LATER})


@pytest.mark.parametrize(("waiver", "valid"), [
    ({"kind": "docs", "reason": "Prose only."}, True), ({"kind": "config", "reason": "Settings only."}, True),
    ({"kind": "manual", "reason": "Read the page."}, True),
    ({"kind": "refactor", "reason": "Renames.", "coverage": "baseline"}, True),
    ({"kind": "refactor", "reason": "Renames.", "coverage": "differential"}, True),
    ({"kind": "refactor", "reason": "Renames."}, False), ({"kind": "refactor", "reason": "Renames.", "coverage": "x"}, False),
    ({"kind": "config", "reason": ""}, False), ({"kind": "skip", "reason": "Later."}, False), (None, False),
])
def test_schema_admits_each_waiver_kind(runtime, waiver, valid):
    schema = json.loads(SCHEMA.read_text())
    assert (runtime.json_schema.errors(waiver, schema["$defs"]["waiver"], schema) == []) is valid


def test_collect_skips_unreadable_history(runtime, finished, copy):
    history = copy / PLAN / "implementation/verification/history" / SECTION
    [red] = history.glob("*.json")
    reversed_red = json.loads(red.read_text()) | {"started_at": LATER}  # It finishes before it starts.
    (history / "reversed.json").write_text(json.dumps(reversed_red))
    (history / "empty.json").write_bytes(b"")
    (history / "legacy.json").write_text("[]\n")
    partial = {"version": 1, "source": "captured", "outcome": "failed", "exit_code": 1, "command": ["x"],
               "started_at": "2026-12-03T00:00:00+00:00", "finished_at": "2026-12-03T00:00:01+00:00"}
    (history / "partial.json").write_text(json.dumps(partial))  # Without a snapshot it binds no source.
    collected = runtime.attestation_records.collect(copy / PLAN, copy)
    assert collected == runtime.attestation_records.collect(finished / PLAN, finished)


MALFORMED = {
    "naive-red-time": ("nicodeen-progress.json", lambda data: data["events"].append(
        {"section": SECTION, "stage": "red", "timestamp": "2026-12-03T10:00:00", "command": "x", "result": "failed"})),
    "numeric-start": ("verification/integration.json", lambda data: data.update(started_at=5)),
    "reversed-integration": ("verification/integration.json", lambda data: data.update(started_at=LATER)),
    "reversed-green": ("zagrosi_implement_state.json",
                       lambda data: data["completed_sections"][SECTION]["verification_result"].update(started_at=LATER)),
    "journeys": ("zagrosi_implement_state.json", lambda data: data["completed_sections"][SECTION].update(journeys=5)),
}


@pytest.mark.parametrize("case", [*MALFORMED, "folder-record"])
def test_collect_refuses_malformed_records_with_a_code(runtime, copy, case):
    implementation = copy / PLAN / "implementation"
    if case == "folder-record":
        (implementation / "verification/integration.json").unlink()
        (implementation / "verification/integration.json").mkdir()
    else:
        name, change = MALFORMED[case]
        data = json.loads((implementation / name).read_text())
        change(data)
        (implementation / name).write_text(json.dumps(data))
    with pytest.raises(runtime.attestation_records.EvidenceError) as raised:
        runtime.attestation_records.collect(copy / PLAN, copy)
    assert raised.value.code == "invalid-record"


@pytest.mark.parametrize(("notes", "expected"), [
    ("Whole-change rulings: m-1: 1 fixed: label: kept", (True, "m-1", "1 fixed: label: kept")),
    ("Whole-change rulings: No findings.", (True, None, "No findings.")),
    ("Whole-change rulings: 1 fixed: label", (True, None, "1 fixed: label")),
    ("Whole-change rulings: Not reviewed: reviewer unavailable", (False, None, "reviewer unavailable")),
    ("Not reviewed: one section, reviewed fresh", None),  # Finish's status needs the prefix too.
])
def test_rulings_forms(runtime, notes, expected):
    events = [{"stage": "review", "notes": notes, "timestamp": "2026-12-03T00:00:00+00:00"},
              {"stage": "green", "notes": "Whole-change rulings: other: ignored"}, {"stage": "review", "notes": "Done."}]
    review = runtime.attestation_records._rulings(events)
    assert (review and (review["reviewed"], review["model"], review["rulings"])) == expected
    assert runtime.attestation_records._rulings(events[1:]) is None


def test_latest_rulings_without_text_are_missing(runtime):
    valid = {"stage": "review", "notes": "Whole-change rulings: m-1: No findings."}
    for empty in ("Whole-change rulings:", "Whole-change rulings: m-1: ", "Whole-change rulings: Not reviewed: "):
        assert runtime.attestation_records._rulings([valid, {"stage": "review", "notes": empty}]) is None


def test_manual_results_and_compatibility_modes(runtime):
    records = runtime.attestation_records
    manual = {"source": "attestation", "outcome": "passed", "evidence": "CI run 12 passed"}
    assert records._run(manual, "manual") == {"kind": "attestation", "outcome": "passed",
                                               "evidence": "CI run 12 passed", "completed_at": None}
    with pytest.raises(records.EvidenceError):
        records._run({"source": "captured", "outcome": "passed"}, "partial")
    assert [records._compatibility(value) for value in (None, {"mode": "not_required"}, {"mode": "required"})] == [
        None, "not_required", "required"]


def test_collected_predicate_matches_schema(runtime, finished):
    records = runtime.attestation_records
    predicate = {"builder": {"id": records.BUILDER_ID, "version": "0.7.5"}, "built_at": "2026-12-03T00:00:00+00:00",
                 "source": {"tree": "a" * 40, "planning_path": PLAN}, **records.collect(finished / PLAN, finished)}
    assert records.predicate_errors(predicate) == []
    assert records.predicate_errors({**predicate, "review_map": {"version": 1}}) == []
    captured = next(red for red in predicate["sections"][SECTION]["red"] if red["kind"] == "captured")
    captured["command"] = [*captured["command"], ""]  # An empty argument, as in `pytest -k ""`, is still argv.
    assert records.predicate_errors(predicate) == []
    for path in ("/abs", "a/../b", "a//b", "a\\b", "a\nb", "a/", "a\x7fb", "a\x9bb", "x\u2028/../y"):
        assert records.predicate_errors({**predicate, "records": {path: "0" * 64}}) == [
            f"/records/{path.replace('/', '~1')}: invalid name"]


def test_schema_validator_reports_paths_and_rejects_bool_integers(runtime):
    errors = runtime.json_schema.errors
    schema = {"type": "object", "required": ["count"], "properties": {"count": {"type": "integer"},
              "items": {"type": "array", "items": {"enum": ["a"]}}}, "additionalProperties": False}
    assert errors({"count": 1, "items": ["a"]}, schema) == []
    assert errors({"count": True, "items": ["b"], "x/y": 1}, schema) == [
        "/count: expected integer", "/items/0: must be one of 'a'", "/x~1y: unexpected property"]
    assert errors({}, schema) == ["/: missing count"]
    digest = {"type": "string", "pattern": "^[0-9a-f]{2}$"}
    assert errors("ab", digest) == []
    assert errors("ab\n", digest) == ["/: does not match ^[0-9a-f]{2}$"]  # ECMA-262 `$` ends the input.
    assert errors("١", {"type": "string", "pattern": "^\\d$"}) == ["/: does not match ^\\d$"]
    for unsupported in ({"format": "date-time"}, {"type": "string", "$defs": {"unused": {"format": "date-time"}}}):
        with pytest.raises(ValueError, match="Unsupported schema keywords: format"):
            errors("x", unsupported)


def test_schema_validator_counts_one_in_the_singular(runtime):
    errors = runtime.json_schema.errors
    assert errors([], {"type": "array", "minItems": 1}) == ["/: fewer than 1 item"]
    assert errors([], {"type": "array", "minItems": 2}) == ["/: fewer than 2 items"]
    assert errors("", {"type": "string", "minLength": 1}) == ["/: shorter than 1 character"]


@pytest.mark.parametrize("version", ["v1", "v2"])
def test_schema_files_match_pinned_digests(runtime, monkeypatch, version):
    records = runtime.attestation_records
    predicate_type = f"{records.BUILDER_ID}/attestations/evidence/{version}"
    name, digest = records.SCHEMAS[predicate_type]
    assert name == f"forge-evidence-{version}.schema.json"
    assert hashlib.sha256((SCHEMAS / name).read_bytes()).hexdigest() == digest
    assert json.loads((SCHEMAS / name).read_text())["$id"] == f"{predicate_type}/schema.json"
    if version == "v1":  # Statements already signed name v1, so its schema never changes.
        assert digest == "1f099314745064fe7d67c812f546bd4614e298b6028256ebeb30a9febb842592"
    monkeypatch.setitem(records.SCHEMAS, predicate_type, (name, "0" * 64))
    with pytest.raises(records.EvidenceError) as raised:
        records.predicate_errors({}, predicate_type)
    assert raised.value.code == "invalid-schema"


def test_statements_do_not_stale_receipts(runtime, tmp_path):
    repo = new_repository(tmp_path / "repo")
    snapshot = lambda: runtime.mutable_inputs.verification_snapshot(repo / PLAN, repo)["source_digest"]
    before = snapshot()
    (repo / STATEMENT).parent.mkdir(parents=True)
    (repo / STATEMENT).write_text("{}\n")
    git(repo, "add", "-A")
    assert snapshot() == before
    for name in (".nicodeen/evidence/fixtures.py", "src/fixture.intoto.json", ".nicodeen/evidence-old/a.intoto.json",
                 ".forge/evidence/fixtures.py"):
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        baseline = snapshot()
        (repo / name).write_text("value = 2\n")
        assert snapshot() != baseline, name


def test_what_another_run_is_writing_does_not_stale_receipts(runtime, tmp_path):
    repo = new_repository(tmp_path / "repo")
    snapshot = lambda: runtime.mutable_inputs.verification_snapshot(repo / PLAN, repo)["source_digest"]
    before, implementation = snapshot(), repo / PLAN / "implementation"
    implementation.mkdir(exist_ok=True)
    with runtime.storage._atomic_write(implementation / ".gitignore", "wb"):
        [written] = implementation.iterdir()
        assert runtime.storage.replaced_by(written) == implementation / ".gitignore" and snapshot() == before
    (implementation / ".gitignore").unlink()
    assert snapshot() == before
    (implementation / ".notes.txt.a1b2c3_4").touch()  # What replaces no record of the plan counts like any file.
    assert snapshot() != before


@pytest.mark.parametrize("case", ["source", "link", "folder-link"])
def test_collect_refuses_plan_files_outside_the_target(runtime, tmp_path, case):
    repo = new_repository(tmp_path / "repo")
    planning = repo / PLAN
    outside = tmp_path / "brief.md"
    outside.write_text((planning / "spec.md").read_text())
    if case == "source":
        index = planning / "sections/index.md"
        index.write_text(index.read_text().replace('"source": "spec.md"', '"source": "../../../brief.md"'))
    elif case == "link":
        symlink(planning / "notes.md", outside, directory=False)
    else:  # Inside the target, but a walk cannot vouch for what lies behind a folder link.
        (repo / "docs").mkdir()
        symlink(planning / "docs", repo / "docs")
    with pytest.raises(runtime.attestation_records.EvidenceError) as raised:
        runtime.attestation_records.collect(planning, repo)
    assert raised.value.code == "external-plan-file"


@pytest.mark.skipif(os.name != "nt", reason="Junctions are Windows folder links that need no privilege")
def test_junctions_count_as_links(runtime, tmp_path):
    folder, junction = tmp_path / "folder", tmp_path / "junction"
    folder.mkdir()
    made = subprocess.run(["cmd", "/d", "/c", "mklink", "/J", str(junction), str(folder)],
                          capture_output=True, text=True, timeout=10, check=False)
    assert made.returncode == 0, made.stdout + made.stderr
    assert runtime.attestation_records.is_link(junction) and not runtime.attestation_records.is_link(folder)


def test_collect_refuses_a_plan_that_fails_its_checks(runtime, tmp_path):
    repo = new_repository(tmp_path / "repo")
    section = repo / PLAN / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace("Verdict: pass", "Verdict: blocked"))
    with pytest.raises(runtime.attestation_records.EvidenceError) as raised:
        runtime.attestation_records.collect(repo / PLAN, repo)
    assert raised.value.code == "unsupported-plan" and "review" in str(raised.value)
