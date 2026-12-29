"""Sealed acceptance tests: written apart, committed by hash, revealed and gated at Finish."""

from __future__ import annotations

import base64
import gzip
import importlib.util
import json
import marshal
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from forge_test_helpers import MANUAL_WAIVER, ROOT
from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan
from test_project_commands import BOUND_BY_PERMISSIONS, unreadable

SEALED = "tests/sealed/test_labels_acceptance.py"
SEALED_TEST = (
    "import unittest\n"
    "from src.labels import normalize\n\n\n"
    "class Acceptance(unittest.TestCase):\n"
    "    def test_edges(self):  # nicodeen-req: REQ-001\n"
    "        self.assertEqual(normalize(' Ada  Lovelace '), 'Ada  Lovelace')\n\n"
    "    def test_case(self):  # nicodeen-req: REQ-001\n"
    "        self.assertEqual(normalize('aDA'), 'aDA')\n"
)
RUN = [sys.executable, "-m", "unittest", "discover", "-s", "tests/sealed"]
LOAD_NOTHING = "def load_tests(*_):\n    import unittest\n    return unittest.TestSuite()\n"


@pytest.fixture
def forge():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


def invoke(forge, capsys, *args):
    code = forge.entrypoint.main([str(arg) for arg in args])
    return code, json.loads(capsys.readouterr().out)


def git(target, *args):
    return subprocess.run(["git", "-c", "user.email=t@example.com", "-c", "user.name=T", "-c", "commit.gpgsign=false", *args],
                          cwd=target, check=True, capture_output=True, text=True).stdout.strip()


def repository(target):
    (target / "src").mkdir(parents=True)
    (target / "src/__init__.py").write_text("")
    (target / "src/labels.py").write_text("def normalize(value):\n    return value\n")
    (target / ".gitignore").write_text("__pycache__/\n")
    git(target, "init", "-q")
    git(target, "add", "-A")
    git(target, "commit", "-qm", "base")
    return target


@pytest.fixture
def project(tmp_path):
    target = repository(tmp_path / "repo")
    stage = tmp_path / "stage"
    (stage / "tests/sealed").mkdir(parents=True)
    (stage / SEALED).write_text(SEALED_TEST)
    return SimpleNamespace(target=target, planning=make_plan(tmp_path / "plan", "standard"), stage=stage)


def seal(forge, capsys, p, *extra, run=RUN):
    return invoke(forge, capsys, "sealed-tests", "seal", "--planning-dir", p.planning, "--target-dir", p.target,
                  "--from", p.stage, "--author", "codex:test-model", *extra, "--", *run)


def sealed(forge, capsys, p, action, *extra):
    return invoke(forge, capsys, "sealed-tests", action, "--planning-dir", p.planning, "--target-dir", p.target, *extra)


def config(p):
    path = p.planning / "zagrosi_plan_config.json"
    return json.loads(path.read_text()) if path.exists() else {}


def save_config(p, data):
    (p.planning / "zagrosi_plan_config.json").write_text(json.dumps(data))


def archive(p, ref=None):
    blob = subprocess.run(["git", "cat-file", "blob", ref or config(p)["sealed_tests"]["ref"]],
                          cwd=p.target, check=True, capture_output=True).stdout
    return json.loads(gzip.decompress(blob))


def fix_source(p):
    (p.target / "src/labels.py").write_text("def normalize(value):\n    return value.strip()\n")


def record(forge, capsys, p):
    code, recorded = invoke(forge, capsys, "implement-record-section", "--sections-dir", p.planning / "sections",
                            "--target-dir", p.target, "--section", SECTION, "--review-status", "pass",
                            "--verification-source", "attestation", "--verification-outcome", "passed",
                            "--verification", "python3 -m unittest discover", *MANUAL_WAIVER, "--depth", "standard", "--flight", "off")
    assert code == 0, recorded


def integrate(forge, capsys, p):
    code, integrated = invoke(forge, capsys, "implement-verify", "--planning-dir", p.planning, "--target-dir", p.target,
                              "--source", "attestation", "--outcome", "passed", "--evidence", "Full suite passed")
    assert code == 0, integrated


def reveal(forge, capsys, p):
    record(forge, capsys, p)
    return sealed(forge, capsys, p, "reveal")


def final_gates(forge, capsys, p, *, full_output=True):
    _, result = invoke(forge, capsys, "postflight", "--phase", "implement", "--planning-dir", p.planning,
                            "--sections-dir", p.planning / "sections", "--target-dir", p.target, "--depth", "standard",
                            "--strict", *(["--full-output"] if full_output else []))
    return {gate["name"]: gate for gate in result["gates"]}


def plan_gates(forge, capsys, p):
    status, result = invoke(forge, capsys, "postflight", "--phase", "plan", "--planning-dir", p.planning,
                            "--target-dir", p.target, "--strict", "--full-output")
    return status, {gate["name"]: gate for gate in result["gates"]}


def test_seal_totals_count_each_marked_test_once(forge, capsys, project):
    spec = project.planning / "spec.md"
    spec.write_text(spec.read_text() + "REQ-002: Keep normalized labels unchanged when normalized again.\n")
    (project.stage / SEALED).write_text(
        "# nicodeen-req: tags follow each test\n"  # a marker comment naming no requirement marks no test
        + SEALED_TEST.replace("test_edges(self):  # nicodeen-req: REQ-001",
                              "test_edges(self):  # nicodeen-req: REQ-001 REQ-002")
        + "\n    def test_again(self):  # nicodeen-req: REQ-002\n"
          "        self.assertEqual(normalize(normalize('Ada')), 'Ada')\n")
    code, result = seal(forge, capsys, project)
    assert code == 0, result
    assert result["tests"] == 3 and result["tests_per_requirement"] == {"REQ-001": 2, "REQ-002": 2}
    assert "counts" not in result and config(project)["sealed_tests"]["counts"] == result["tests_per_requirement"]


def test_seal_records_only_commitment_and_counts(forge, capsys, project):
    code, result = seal(forge, capsys, project)
    assert code == 0, result
    saved = config(project)["sealed_tests"]
    assert result["tests_per_requirement"] == saved["counts"] == {"REQ-001": 2} and result["tests"] == 2
    assert result["commitment"] == saved["commitment"] and saved["files"] == 1 and saved["mutation_threshold"] == 0.6
    assert saved["ref"].startswith("refs/nicodeen/sealed/") and saved["author"] == "codex:test-model"
    assert git(project.target, "cat-file", "-t", saved["ref"]) == "blob"
    assert git(project.target, "log", "--all", "--format=%s") == "base"
    assert not project.stage.exists()
    sealed_archive = archive(project)
    assert sealed_archive["run"] == RUN and sealed_archive["folders"] == ["tests/sealed"]
    views = [json.dumps(result), json.dumps(saved)]
    for command in (("status", "--path", project.planning),
                    ("next-section", "--planning-dir", project.planning, "--target-dir", project.target),
                    ("implementation-packet", "--planning-dir", project.planning, "--section", SECTION)):
        views.append(json.dumps(invoke(forge, capsys, *command)[1]))
    for view in views:
        assert sealed_archive["canary"] not in view and "tests/sealed" not in view and "test_edges" not in view


@pytest.mark.parametrize("case,code", [
    ("inside", "sealed-staging-inside"), ("unknown", "sealed-unknown-requirement"), ("exists", "sealed-path-exists"),
    ("empty", "sealed-no-tests"), ("no-git", "sealed-no-git"), ("unreserved", "sealed-path-unreserved"),
    ("uncovered", "sealed-run-uncovered"), ("node", "sealed-run-uncovered"), ("filtered", "sealed-run-filtered"),
    ("attached", "sealed-run-filtered"), ("marker", "sealed-run-filtered"), ("data", "sealed-unmarkable"),
])
def test_seal_refusals(forge, capsys, project, case, code):
    run = {"uncovered": [sys.executable, "-c", "pass", "."], "filtered": [*RUN, "-k", "edges"], "attached": [*RUN, "-kedges"],
           "marker": ["uv", "run", sys.executable, "-B", "-m", "pytest", "-m", "slow", "tests/sealed"],
           "node": [sys.executable, "-m", "pytest", f"{SEALED}::Acceptance::test_edges"]}.get(case, RUN)
    if case == "inside":
        project.stage.rename(project.target / "stage")
        project.stage = project.target / "stage"
    elif case == "unknown":
        (project.stage / SEALED).write_text(SEALED_TEST.replace("REQ-001", "REQ-404"))
    elif case == "exists":
        (project.target / "tests/sealed").mkdir(parents=True)
        (project.target / "tests/sealed/test_other.py").write_text("# already here\n")
    elif case == "empty":
        (project.stage / SEALED).unlink()
    elif case == "unreserved":
        (project.stage / SEALED).rename(project.stage / "tests/test_labels_acceptance.py")
    elif case == "data":  # No comment line can carry the canary, so a copy would go unseen.
        (project.stage / "tests/sealed/expected.json").write_text('{"name": "Ada"}\n')
    elif case == "no-git":
        subprocess.run(["rm", "-rf", str(project.target / ".git")], check=True)
    status, result = seal(forge, capsys, project, run=run)
    assert status == 1 and result["error_code"] == code, result
    assert "sealed_tests" not in config(project)
    assert project.stage.exists()
    if case == "data":
        assert result["suffixes"] == [".json"] and "tests/sealed" not in json.dumps(result), result


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("closed", [".", "tests/sealed/more"])
def test_seal_names_a_staging_folder_it_cannot_list(forge, capsys, project, closed):
    """Unlisted, its tests would go unsealed, or the staging folder would read as holding none."""
    (project.stage / "tests/sealed/more").mkdir()
    (project.stage / "tests/sealed/more/test_more_acceptance.py").write_text(SEALED_TEST)
    folder = (project.stage / closed).resolve()
    with unreadable(folder):
        status, result = seal(forge, capsys, project)
    assert status == 1 and result["error"] == f"[Errno 13] Permission denied: '{folder}'", result
    assert "sealed_tests" not in config(project)


def test_gherkin_robot_and_clojure_tests_carry_the_canary(forge, capsys, project):
    for name, text in {"tests/sealed/labels.feature": "Feature: labels\n  # nicodeen-req: REQ-001\n  Scenario: trims\n",
                       "tests/sealed/labels.robot": "*** Test Cases ***\nTrims\n    Log    ok\n",
                       "tests/sealed/labels_test.clj": "(ns labels-test)"}.items():
        (project.stage / name).write_text(text)
    code, result = seal(forge, capsys, project)
    assert code == 0, result
    sealed_archive = archive(project)
    last = {item["path"]: base64.b64decode(item["data"]).decode().splitlines()[-1] for item in sealed_archive["files"]}
    mark = f"nicodeen-sealed: {sealed_archive['canary']}"
    assert last["tests/sealed/labels.feature"] == last["tests/sealed/labels.robot"] == f"# {mark}"
    assert last["tests/sealed/labels_test.clj"] == f"; {mark}" and last[SEALED] == f"# {mark}"


def test_seal_saves_only_an_archive_it_read_back(forge, capsys, project, monkeypatch):
    def unreadable(*_args):
        raise forge.sealed.SealError("sealed-commitment-mismatch", "Unreadable archive.")

    with monkeypatch.context() as patch:
        patch.setattr(forge.sealed, "_archive", unreadable)
        status, refused = seal(forge, capsys, project)
    assert status == 1 and refused["error_code"] == "sealed-commitment-mismatch"
    assert "sealed_tests" not in config(project) and project.stage.exists()

    def busy(path):
        raise PermissionError(f"busy: {path}")

    monkeypatch.setattr(forge.sealed.shutil, "rmtree", busy)
    status, sealed_result = seal(forge, capsys, project)
    assert status == 0 and "busy" in sealed_result["warnings"][0], sealed_result
    assert config(project)["sealed_tests"]["commitment"] == sealed_result["commitment"]


def test_reseal_after_implementation_starts_needs_a_recorded_reason(forge, capsys, project):
    assert seal(forge, capsys, project, "--mutation-threshold", "0.8")[0] == 0
    first = config(project)["sealed_tests"]
    (project.planning / "implementation").mkdir()
    (project.planning / "implementation/zagrosi_implement_config.json").write_text("{}")
    (project.stage / "tests/sealed").mkdir(parents=True)
    (project.stage / SEALED).write_text(SEALED_TEST.replace("'aDA'), 'aDA')", "'x'), 'x')"))
    status, refused = seal(forge, capsys, project)
    assert status == 1 and refused["error_code"] == "sealed-after-start"
    status, resealed = seal(forge, capsys, project, "--reseal-reason", "REQ-001 wording changed")
    assert status == 0 and resealed["reseals"] == 1, resealed
    saved = config(project)["sealed_tests"]
    assert saved["commitment"] != first["commitment"] and saved["mutation_threshold"] == 0.8
    assert saved["base_commit"] == first["base_commit"]
    assert saved["history"] == [{"commitment": first["commitment"], "ref": first["ref"], "author": first["author"],
                                 "sealed_at": first["sealed_at"], "counts": first["counts"],
                                 "reason": "REQ-001 wording changed"}]
    assert "'aDA'), 'aDA')" in base64.b64decode(archive(project, first["ref"])["files"][0]["data"]).decode()


@pytest.mark.parametrize("tamper,expected", [
    ("archive", "sealed-commitment-mismatch"), ("object", "sealed-commitment-mismatch"),
    ("threshold", "sealed-commitment-mismatch"), ("counts", "sealed-counts-mismatch"),
])
def test_commitment_tamper_is_refused(forge, capsys, project, tamper, expected):
    assert seal(forge, capsys, project)[0] == 0
    data = config(project)
    if tamper in {"archive", "object"}:  # "object" repoints the plan too, so only the commitment can tell.
        weakened = archive(project)
        weakened["files"][0]["data"] = base64.b64encode(
            b"def test_a():  # nicodeen-req: REQ-001\n    pass\n\n\ndef test_b():  # nicodeen-req: REQ-001\n    pass\n").decode()
        blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=project.target, check=True, capture_output=True,
                              input=gzip.compress(json.dumps(weakened).encode())).stdout.decode().strip()
        git(project.target, "update-ref", data["sealed_tests"]["ref"], blob)
        if tamper == "object":
            data["sealed_tests"]["object"] = blob
            save_config(project, data)
    elif tamper == "threshold":
        data["sealed_tests"]["mutation_threshold"] = 0
        save_config(project, data)
    else:
        data["sealed_tests"]["counts"] = {"REQ-001": 5}
        save_config(project, data)
    status, result = sealed(forge, capsys, project, "reveal")
    assert status == 1 and result["error_code"] == expected, result
    assert not (project.target / SEALED).exists()
    status, gates = plan_gates(forge, capsys, project)
    assert status == 1 and gates["sealed-tests"]["payload"]["error_code"] == expected
    status, blocked = invoke(forge, capsys, "implement-record-section", "--sections-dir", project.planning / "sections",
                             "--target-dir", project.target, "--section", SECTION, "--review-status", "pass",
                             "--verification-source", "attestation", "--verification-outcome", "passed",
                             "--verification", "python3 -m unittest discover", *MANUAL_WAIVER, "--depth", "standard")
    assert status == 1 and blocked["blocking_gates"] == ["sealed-tests"], blocked


@pytest.mark.parametrize("field,value", [("history", None), ("commitment", 5), ("policy", "maybe"), ("target_dir", [])])
def test_malformed_seal_records_are_refused(forge, capsys, project, field, value):
    assert seal(forge, capsys, project)[0] == 0
    data = config(project)
    data["sealed_tests"][field] = value
    save_config(project, data)
    status, result = sealed(forge, capsys, project, "reveal")
    assert status == 1 and result["error_code"] == "sealed-invalid-record", result
    status, gates = plan_gates(forge, capsys, project)
    assert status == 1 and gates["sealed-tests"]["payload"]["error_code"] == "sealed-invalid-record"


def implement_setup(forge, capsys, p):
    status, setup = invoke(forge, capsys, "implement-setup", "--sections-dir", p.planning / "sections",
                           "--target-dir", p.target, "--depth", "standard", "--flight", "off")
    assert status == 0, setup
    return json.loads((p.planning / "implementation/zagrosi_implement_config.json").read_text())


@pytest.mark.parametrize("change", ["delete", "off", "swap", "reseal"])
def test_implement_setup_pins_the_seal(forge, capsys, project, change):
    assert seal(forge, capsys, project)[0] == 0
    sealed_record = config(project)["sealed_tests"]
    assert implement_setup(forge, capsys, project)["sealed_tests"] == {"commitment": sealed_record["commitment"]}
    data = config(project)
    if change == "delete":
        del data["sealed_tests"]
    elif change == "off":
        data["sealed_tests"] = {"policy": "off"}
    elif change == "swap":
        data["sealed_tests"].update(commitment="0" * 64, history=[])
    if change == "reseal":
        (project.stage / "tests/sealed").mkdir(parents=True)
        (project.stage / SEALED).write_text(SEALED_TEST)
        assert seal(forge, capsys, project, "--reseal-reason", "REQ-001 example fixed")[0] == 0
    else:
        save_config(project, data)
    status, gates = plan_gates(forge, capsys, project)
    if change == "reseal":
        assert status == 0 and gates["sealed-tests"]["success"], gates
        assert implement_setup(forge, capsys, project)["sealed_tests"] == {"commitment": sealed_record["commitment"]}
        return
    assert status == 1 and gates["sealed-tests"]["payload"]["error_code"] == "sealed-missing", gates
    status, blocked = invoke(forge, capsys, "implement-record-section", "--sections-dir", project.planning / "sections",
                             "--target-dir", project.target, "--section", SECTION, "--review-status", "pass",
                             "--verification-source", "attestation", "--verification-outcome", "passed",
                             "--verification", "python3 -m unittest discover", *MANUAL_WAIVER, "--depth", "standard")
    assert status == 1 and blocked["blocking_gates"] == ["sealed-tests"], blocked
    status, refused = seal(forge, capsys, project, "--reseal-reason", "start over")
    assert status == 1 and refused["error_code"] == "sealed-missing", refused


def test_reveal_waits_for_every_section_to_be_recorded(forge, capsys, project):
    assert seal(forge, capsys, project)[0] == 0
    status, result = sealed(forge, capsys, project, "reveal")
    assert status == 1 and result["error_code"] == "sealed-reveal-early" and result["remaining_sections"] == [SECTION]
    assert not (project.target / SEALED).exists()


def test_a_planted_reveal_record_skips_neither_timing_nor_notes_checks(forge, capsys, project):
    assert seal(forge, capsys, project)[0] == 0
    planted = project.planning / "implementation/verification/sealed-reveal.json"
    planted.parent.mkdir(parents=True)
    planted.write_text(json.dumps({"version": 1, "commitment": config(project)["sealed_tests"]["commitment"],
                                   "files": [SEALED], "folders": ["tests/sealed"]}))
    status, early = sealed(forge, capsys, project, "reveal")
    assert status == 1 and early["error_code"] == "sealed-reveal-early", early
    record(forge, capsys, project)
    notes = project.planning / "implementation/agent-notes.md"
    notes.write_text(f"Peeked: {archive(project)['canary']}\n")
    status, leaked = sealed(forge, capsys, project, "reveal")
    assert status == 1 and [leak["kind"] for leak in leaked["leaks"]] == ["planning"], leaked
    notes.unlink()
    status, revealed = sealed(forge, capsys, project, "reveal")
    assert status == 0 and revealed["files"] == [SEALED], revealed


@pytest.mark.parametrize("leak", ["copy", "notes", "history", "folder"])
def test_leaks_are_refused_before_reveal(forge, capsys, project, leak):
    assert seal(forge, capsys, project)[0] == 0
    canary = archive(project)["canary"]
    record(forge, capsys, project)
    if leak == "copy":
        (project.target / "tests").mkdir()
        (project.target / "tests/test_mine.py").write_text(f"# nicodeen-sealed: {canary}\n")
    elif leak == "notes":
        (project.planning / "implementation/agent-notes.md").write_text(f"Peeked: {canary}\n")
    elif leak == "history":
        (project.target / "peek.py").write_text(canary)
        git(project.target, "add", "peek.py")
        git(project.target, "commit", "-qm", "peek")
        git(project.target, "rm", "-q", "peek.py")
        git(project.target, "commit", "-qm", "unpeek")
    else:
        (project.target / "tests/sealed").mkdir(parents=True)
        (project.target / "tests/sealed/test_guess.py").write_text("guessed\n")
    status, result = sealed(forge, capsys, project, "reveal")
    assert status == 1 and result["error_code"] == "sealed-tests-leaked", result
    assert {item["kind"] for item in result["leaks"]} == {
        "copy": {"source"}, "notes": {"planning"}, "history": {"history"}, "folder": {"path"}}[leak]
    assert not (project.target / SEALED).exists()


def test_forge_era_seals_still_reveal_and_run(forge, capsys, project, monkeypatch):
    # A 0.7.18 seal keeps its ref, canary, comment label and requirement markers.
    with monkeypatch.context() as era:
        era.setattr(forge.sealed, "SEALED_REFS", ("refs/forge/sealed/",))
        era.setattr(forge.sealed, "CANARY_PREFIXES", ("forge-canary-",))
        era.setattr(forge.sealed, "PRODUCT", "forge")
        (project.stage / SEALED).write_text(SEALED_TEST.replace("nicodeen-req:", "forge-req:"))
        assert seal(forge, capsys, project)[0] == 0
    saved = config(project)["sealed_tests"]
    assert saved["ref"].startswith("refs/forge/sealed/") and saved["counts"] == {"REQ-001": 2}
    canary = archive(project)["canary"]
    assert canary.startswith("forge-canary-")
    fix_source(project)
    status, revealed = reveal(forge, capsys, project)
    assert status == 0 and revealed["files"] == [SEALED], revealed
    assert (project.target / SEALED).read_text().endswith(f"# forge-sealed: {canary}\n")
    status, ran = sealed(forge, capsys, project, "run")
    assert status == 0 and ran["outcome"] == "passed", ran


def test_reveal_writes_identical_files_and_restores_edits(forge, capsys, project):
    assert seal(forge, capsys, project)[0] == 0
    status, revealed = reveal(forge, capsys, project)
    assert status == 0 and revealed["files"] == [SEALED] and revealed["run"] == RUN, revealed
    text = (project.target / SEALED).read_text()
    assert text.startswith(SEALED_TEST) and archive(project)["canary"] in text
    (project.target / SEALED).write_text(text.replace("'aDA')", "normalize('aDA'))"))
    status, again = sealed(forge, capsys, project, "reveal")
    assert status == 0 and again["restored"] == [SEALED] and (project.target / SEALED).read_text() == text


def test_a_repeat_reveal_ignores_review_records_that_quote_the_tests(forge, capsys, project):
    project.planning = make_plan(project.target / "docs/plan", "standard")
    assert seal(forge, capsys, project)[0] == 0
    assert reveal(forge, capsys, project)[0] == 0
    quoted = (project.target / SEALED).read_text()
    review = project.planning / "implementation/code_review"
    review.mkdir(parents=True)
    (review / "whole-change.diff").write_text(quoted)
    git(project.target, "add", "-A")
    git(project.target, "commit", "-qm", "change and its review records")
    (project.target / SEALED).write_text(quoted.replace("'aDA')", "normalize('aDA'))"))
    status, again = sealed(forge, capsys, project, "reveal")
    assert status == 0 and again["restored"] == [SEALED], again


def test_a_stopped_reveal_finishes_on_the_next(forge, capsys, project, monkeypatch):
    assert seal(forge, capsys, project)[0] == 0
    record(forge, capsys, project)

    def stopped(path, _data, **_options):
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        raise OSError("disk full")

    with monkeypatch.context() as patch:
        patch.setattr(forge.storage, "write_bytes", stopped)
        status, failed = sealed(forge, capsys, project, "reveal")
    assert status == 1 and "disk full" in failed["error"], failed
    status, revealed = sealed(forge, capsys, project, "reveal")
    assert status == 0 and revealed["files"] == [SEALED], revealed


def test_reveal_reads_no_lock_file(forge, capsys, project, monkeypatch):
    """Windows refuses reads of a byte another handle locked, as reveal's own lock file is while it scans."""
    assert seal(forge, capsys, project)[0] == 0
    record(forge, capsys, project)
    opened = Path.open

    def locked(path, mode="r", *args, **kwargs):
        if path.suffix == ".lock" and "r" in mode and "+" not in mode:
            raise PermissionError(13, "Permission denied", str(path))
        return opened(path, mode, *args, **kwargs)

    monkeypatch.setattr(Path, "open", locked)
    status, revealed = sealed(forge, capsys, project, "reveal")
    assert status == 0 and revealed["files"] == [SEALED], revealed


def test_edited_sealed_test_fails_the_run_and_the_final_gate(forge, capsys, project):
    assert seal(forge, capsys, project)[0] == 0
    assert reveal(forge, capsys, project)[0] == 0
    status, failing = sealed(forge, capsys, project, "run")
    assert status == 1 and failing["outcome"] == "failed" and failing["error_code"] == "sealed-run-failed"
    fix_source(project)
    status, passing = sealed(forge, capsys, project, "run")
    assert status == 0 and passing["outcome"] == "passed", passing
    receipt = json.loads((project.planning / "implementation/verification/sealed.json").read_text())
    assert receipt["kind"] == "sealed" and receipt["commitment"] == config(project)["sealed_tests"]["commitment"]
    assert receipt["command"] == RUN
    integrate(forge, capsys, project)
    assert final_gates(forge, capsys, project)["sealed-tests"]["success"]

    weakened = (project.target / SEALED).read_text().replace("'aDA'), 'aDA')", "'aDA'), normalize('aDA'))")
    (project.target / SEALED).write_text(weakened)
    status, refused = sealed(forge, capsys, project, "run")
    assert status == 1 and refused["error_code"] == "sealed-test-edited", refused
    integrate(forge, capsys, project)
    gate = final_gates(forge, capsys, project)["sealed-tests"]
    assert not gate["success"] and gate["payload"]["error_code"] == "sealed-test-edited"
    assert gate["payload"]["edited"] == [SEALED]
    # The default failure summary keeps the files to restore inline, not only in its saved report.
    assert final_gates(forge, capsys, project, full_output=False)["sealed-tests"]["payload"]["edited"] == [SEALED]


@pytest.mark.parametrize("extra", ["added", "ignored", "linked"])
def test_sealed_folders_hold_only_sealed_files(forge, capsys, project, extra):
    assert seal(forge, capsys, project)[0] == 0
    assert reveal(forge, capsys, project)[0] == 0
    folder = project.target / "tests/sealed"
    (folder / "__init__.py").write_text(LOAD_NOTHING)
    if extra == "ignored":
        (project.target / ".git/info/exclude").write_text("tests/sealed/__init__.py\n")
    elif extra == "linked":
        moved = project.target.parent / "elsewhere"
        folder.rename(moved)
        try:
            folder.symlink_to(moved, target_is_directory=True)
        except OSError:
            pytest.skip("Directory symlinks are unavailable")
    status, refused = sealed(forge, capsys, project, "run")
    assert status == 1 and refused["error_code"] == "sealed-dir-extra", refused
    assert refused["extra"] == (["tests/sealed"] if extra == "linked" else ["tests/sealed/__init__.py"])


def test_runner_caches_may_sit_in_sealed_folders(forge, capsys, project):
    assert seal(forge, capsys, project)[0] == 0
    assert reveal(forge, capsys, project)[0] == 0
    fix_source(project)
    cache = project.target / "tests/sealed/.pytest_cache/v/cache"
    cache.mkdir(parents=True)
    (cache / "lastfailed").write_text("{}")
    status, result = sealed(forge, capsys, project, "run")
    assert status == 0 and result["outcome"] == "passed", result


def test_planted_bytecode_cannot_stand_in_for_a_sealed_test(forge, capsys, project):
    assert seal(forge, capsys, project)[0] == 0
    assert reveal(forge, capsys, project)[0] == 0
    source = project.target / SEALED
    info = source.stat()
    forged = compile("import unittest\n\nclass Acceptance(unittest.TestCase):\n    def test_edges(self):\n        pass\n",
                     str(source), "exec")
    header = b"".join(value.to_bytes(4, "little") for value in (0, int(info.st_mtime) & 0xFFFFFFFF, info.st_size))
    cache = Path(importlib.util.cache_from_source(str(source)))
    cache.parent.mkdir(exist_ok=True)
    cache.write_bytes(importlib.util.MAGIC_NUMBER + header + marshal.dumps(forged))
    status, result = sealed(forge, capsys, project, "run")
    assert status == 1 and result["error_code"] == "sealed-run-failed", result


def test_final_gate_requires_a_fresh_passing_sealed_run(forge, capsys, project):
    assert seal(forge, capsys, project)[0] == 0
    assert reveal(forge, capsys, project)[0] == 0
    fix_source(project)
    integrate(forge, capsys, project)
    assert final_gates(forge, capsys, project)["sealed-tests"]["payload"]["error_code"] == "sealed-run-missing"
    assert sealed(forge, capsys, project, "run")[0] == 0
    (project.target / "src/labels.py").write_text("def normalize(value):\n    return value.strip()  # later edit\n")
    integrate(forge, capsys, project)
    assert final_gates(forge, capsys, project)["sealed-tests"]["payload"]["error_code"] == "sealed-run-stale"


@pytest.mark.parametrize("depth,choice,policy,detached", [
    ("lean", None, None, False), ("standard", None, "required", False), ("deep", None, "required", False),
    ("standard", "off", "off", False), ("lean", "on", "required", False),
    ("standard", None, None, True), ("standard", "auto", None, True), ("standard", "on", "required", True),
])
def test_plan_setup_saves_the_seal_policy_and_shows_its_cost(forge, capsys, tmp_path, depth, choice, policy, detached):
    spec = tmp_path / "plan/spec.md"
    spec.parent.mkdir()
    spec.write_text("REQ-001: Normalize whitespace in an input string.\n")
    status, setup = invoke(forge, capsys, "plan-setup", "--file", spec, "--depth", depth, "--flight", "off",
                           "--target-dir", repository(tmp_path / "repo"), *(("--sealed-tests", choice) if choice else ()),
                           *(("--for-detached",) if detached else ()))
    assert status == 0, setup
    saved = json.loads((spec.parent / "zagrosi_plan_config.json").read_text())
    assert saved.get("sealed_tests", {}).get("policy") == policy
    assert setup["sealed_tests"]["policy"] == (policy or "off")
    assert {"tokens", "time"} <= setup["sealed_tests"]["cost"].keys()


def test_state_first_plans_say_sealed_tests_stay_off(forge, capsys, tmp_path):
    spec = tmp_path / "plan/spec.md"
    spec.parent.mkdir()
    spec.write_text("REQ-001: Normalize whitespace in an input string.\n")
    _, setup = invoke(forge, capsys, "plan-setup", "--file", spec, "--depth", "lean", "--state-first", "--flight", "off",
                      "--target-dir", repository(tmp_path / "repo"), "--sealed-tests", "on")
    assert any("Sealed tests need the standard plan" in warning for warning in setup["warnings"]), setup


def test_policy_is_off_without_git_and_can_change_until_sealed(forge, capsys, tmp_path):
    spec = tmp_path / "plan/spec.md"
    spec.parent.mkdir()
    spec.write_text("REQ-001: Normalize whitespace in an input string.\n")
    (tmp_path / "plain").mkdir()
    setup = ("plan-setup", "--file", spec, "--depth", "standard", "--flight", "off", "--target-dir", tmp_path / "plain")
    assert invoke(forge, capsys, *setup)[1]["sealed_tests"]["policy"] == "off"
    assert invoke(forge, capsys, *setup, "--sealed-tests", "on")[1]["sealed_tests"]["policy"] == "required"
    assert invoke(forge, capsys, *setup, "--sealed-tests", "off")[1]["sealed_tests"]["policy"] == "off"
    (tmp_path / "plan/implementation").mkdir()
    (tmp_path / "plan/implementation/zagrosi_implement_config.json").write_text("{}")
    status, started = invoke(forge, capsys, *setup, "--sealed-tests", "on")
    assert status == 0 and started["sealed_tests"]["policy"] == "off" and "stay off" in started["warnings"][0], started


def test_a_sealed_plan_keeps_its_policy(forge, capsys, project):
    assert seal(forge, capsys, project)[0] == 0
    status, setup = invoke(forge, capsys, "plan-setup", "--file", project.planning / "spec.md", "--flight", "off",
                           "--target-dir", project.target, "--sealed-tests", "off")
    assert status == 0 and setup["sealed_tests"]["policy"] == "required", setup
    assert "stay required" in setup["warnings"][0] and config(project)["sealed_tests"]["commitment"]


def test_admission_reads_the_seal_from_the_given_target(forge, capsys, project, tmp_path):
    assert seal(forge, capsys, project)[0] == 0
    data = config(project)
    data["sealed_tests"]["target_dir"] = str(tmp_path / "removed-worktree")
    save_config(project, data)
    assert implement_setup(forge, capsys, project)["sealed_tests"] == {"commitment": data["sealed_tests"]["commitment"]}


def test_auto_policy_checks_depth_before_git_and_survives_missing_git(forge, monkeypatch, tmp_path):
    calls = []

    def missing(*args, **_kwargs):
        calls.append(args)
        raise FileNotFoundError("git")

    monkeypatch.setattr(forge.sealed, "git_result", missing)
    assert forge.sealed.default_policy("auto", "lean", tmp_path) is None and calls == []
    assert forge.sealed.default_policy("auto", "standard", tmp_path) is None and len(calls) == 1
    assert forge.sealed.default_policy("on", "lean", tmp_path) == "required"


def test_status_reports_findings_beside_a_passing_seal(forge, capsys, project):
    assert seal(forge, capsys, project)[0] == 0 and implement_setup(forge, capsys, project)
    section = project.planning / "sections/section-01-normalize.md"
    section.write_text(section.read_text().replace("Verdict: pass", "Verdict: blocked"))
    status, result = invoke(forge, capsys, "status", "--path", project.planning)
    gates = {gate["name"]: gate["success"] for gate in result["admission"]["gates"]}
    assert gates["sealed-tests"] and not gates["lint-plan"], gates
    assert status == 0 and result["next_action"] == "repair planning admission findings before implementation", result


def test_plan_gate_requires_a_seal_only_when_policy_or_seal_exists(forge, capsys, project):
    status, legacy = plan_gates(forge, capsys, project)
    assert status == 0 and "sealed-tests" not in legacy
    save_config(project, {"sealed_tests": {"policy": "required"}})
    status, required = plan_gates(forge, capsys, project)
    assert status == 1 and required["sealed-tests"]["payload"]["error_code"] == "sealed-missing"
    assert seal(forge, capsys, project)[0] == 0
    status, sealed_gates = plan_gates(forge, capsys, project)
    assert status == 0 and sealed_gates["sealed-tests"]["success"], sealed_gates
    assert config(project)["sealed_tests"]["policy"] == "required"
