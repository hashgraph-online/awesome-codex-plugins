"""attest-build binds finished evidence to the Git tree; attest-verify rechecks it offline."""

from __future__ import annotations

from datetime import datetime
import json
import os
from pathlib import Path
import re
import shlex
import shutil
import subprocess
import sys

import pytest

from attestation_support import (LATER, PLAN, STATEMENT, WAIVER, as_pre_gate, check, commit, finish,
                                 finished_repository, forge, git, new_repository, record_section, run)
from forge_test_helpers import ROOT, without_user_excludes
from runtime_support import module_file
from test_compact_plan import SECTION
from test_verification_symlinks import symlink


@pytest.fixture(scope="module")
def runtime():
    return forge()


def build(runtime, repo: Path, plan: str = PLAN) -> tuple[int, dict]:
    return run(runtime, "attest-build", "--planning-dir", str(repo / plan), "--target-dir", str(repo))


def verify(runtime, repo: Path, *args: str) -> tuple[int, dict]:
    return run(runtime, "attest-verify", "--target-dir", str(repo), *(args or ("--statement", str(repo / STATEMENT))))


@pytest.fixture(scope="module")
def attested(runtime, tmp_path_factory):
    """A finished run, with a Finish fix's red, whose statement is committed as a pull request would carry it."""
    repo = finished_repository(runtime, tmp_path_factory.mktemp("attested") / "repo", late_red=True)
    code, built = build(runtime, repo)
    assert code == 0, built
    commit(repo, "evidence")
    return repo


@pytest.fixture
def copy(attested, tmp_path):
    """Each check gets its own checkout at another path, as a CI runner would."""
    return Path(shutil.copytree(attested, tmp_path / "checkout", symlinks=True))


def statement(repo: Path) -> dict:
    return json.loads((repo / STATEMENT).read_text())


V1, V2 = (f"https://github.com/zagrosi-code/zagrosi-forge/attestations/evidence/{version}" for version in ("v1", "v2"))


def as_v1(data: dict) -> None:
    """A statement as releases before the red-run gate built it: v1, with neither `pre_gate` nor `waiver`."""
    data.update(predicateType=V1)
    data["predicate"]["builder"].update(version="0.0.1")
    for section in data["predicate"]["sections"].values():
        section.pop("pre_gate")
        section.pop("waiver", None)


def rewrite(repo: Path, change) -> None:
    """Apply `change` to the parsed statement and commit it."""
    data = statement(repo)
    change(data)
    (repo / STATEMENT).write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    commit(repo, "edit statement")


def test_build_writes_statement_bound_to_tree(runtime, tmp_path):
    repo = finished_repository(runtime, tmp_path / "repo")
    code, built = build(runtime, repo)

    assert code == 0, built
    data = statement(repo)
    tree = git(repo, "rev-parse", "HEAD^{tree}")
    assert built["tree"] == tree and Path(built["statement_path"]) == (repo / STATEMENT).resolve()
    assert data["_type"] == "https://in-toto.io/Statement/v1"
    assert data["subject"] == [{"name": "source", "digest": {"gitTree": tree}}]
    assert data["predicateType"] == runtime.attestation_records.PREDICATE_TYPE == V2
    assert data["predicate"]["source"] == {"tree": tree, "planning_path": PLAN}
    assert runtime.attestation_records.predicate_errors(data["predicate"]) == []
    commit(repo, "evidence")
    assert runtime.attestation.source_tree(repo) == tree
    (repo / ".nicodeen/evidence/notes.md").write_text("Other files stay source.\n")
    commit(repo, "evidence notes")
    git(repo, "rm", "-q", "--cached", STATEMENT)
    assert runtime.attestation.source_tree(repo) == git(repo, "write-tree") != tree
    assert runtime.attestation._private_paths({"a": ["/home/u/x", "rel"], "b": "/homeless"}, ("/home/u",)) == ["/a/0"]


def refused(runtime, repo: Path, code: str, words: str) -> dict:
    """Build refuses with `code`, and its message names the next step."""
    status, result = build(runtime, repo)
    assert status == 1 and result["error_code"] == code and words in result["error"], result
    return result


def test_build_refuses_until_the_run_is_finished(runtime, tmp_path):
    repo = new_repository(tmp_path / "repo")
    assert refused(runtime, repo, "incomplete-sections", "in the checkout where the sections ran")[
        "remaining_sections"] == [SECTION]
    record_section(runtime, repo)
    commit(repo)
    refused(runtime, repo, "stale-integration", "implement-verify without --section")
    finish(runtime, repo, rulings="Progress only.")
    commit(repo)
    refused(runtime, repo, "missing-finish-review", "--stage review --notes 'Whole-change rulings: ")
    (repo / "source.py").write_text("value = 2\n")
    code, result = build(runtime, repo)
    assert code == 1 and result["error_code"] == "dirty-worktree" and result["paths"] == ["source.py"], result
    commit(repo)
    refused(runtime, repo, "stale-integration", "implement-verify without --section")


CACHED = f"__pycache__/source.{sys.implementation.cache_tag}.pyc"


def test_bytecode_a_test_run_caches_is_no_change(runtime, tmp_path, monkeypatch):
    """A clean checkout lacks it, but Python never loads bytecode from `__pycache__` in place of a source."""
    repo = finished_repository(runtime, tmp_path / "repo")
    without_user_excludes(repo)  # Nor does the repository ignore __pycache__/.
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)
    monkeypatch.delenv("PYTHONPYCACHEPREFIX", raising=False)
    subprocess.run([sys.executable, "-c", "import source"], cwd=repo, check=True, timeout=60)
    assert git(repo, "status", "--porcelain", "--untracked-files=all") == f"?? {CACHED}"
    code, built = build(runtime, repo)
    assert code == 0, built
    code, result = verify(runtime, repo)
    assert code == 0 and result["statements"][0]["errors"] == [], result


@pytest.mark.parametrize(("name", "index"), [
    ("foo.pyc", None),  # Python imports this sourceless file as `foo`.
    (CACHED, "tracked"),
    (CACHED, "assume-unchanged"),
    (CACHED, "skip-worktree"),
])
def test_loadable_or_tracked_bytecode_stays_dirty(runtime, copy, name, index):
    without_user_excludes(copy)
    path = copy / name
    path.parent.mkdir(exist_ok=True)
    if index:
        path.write_bytes(b"\0tracked")
        commit(copy, "track bytecode")
        if index != "tracked":
            git(copy, "update-index", f"--{index}", "--", name)
    path.write_bytes(b"\0changed")
    code, result = build(runtime, copy)
    assert code == 1 and result["error_code"] == "dirty-worktree" and result["paths"] == [name], result
    assert f"dirty-worktree: {name}" in verify(runtime, copy)[1]["statements"][0]["errors"]


def naive_red_time(repo: Path) -> None:
    progress = repo / PLAN / "implementation/nicodeen-progress.json"
    data = json.loads(progress.read_text())
    red = next(event for event in data["events"] if event.get("stage") == "red")
    red["timestamp"] = red["timestamp"][:19]
    progress.write_text(json.dumps(data))


@pytest.mark.parametrize(("case", "code", "words"), [
    ("not-git", "not-git", "must be a Git work tree"), ("no-commit", "not-git", "has no commit"),
    ("missing-plan", "unsupported-plan", "No planning folder at "),
    ("unsupported-plan", "unsupported-plan", f"{Path(PLAN)} needs a compact plan"),
    ("external-plan-file", "external-plan-file", ""),
    ("failed-integration", "failed-integration", "implement-verify without --section"),
    ("untracked-record", "untracked-record", ""), ("linked-evidence", "invalid-evidence-path", ""),
    ("comma-in-plan-name", "invalid-evidence-path", ""), ("naive-red-time", "invalid-record", ""),
    ("ignored-evidence", "invalid-evidence-path", "Git ignores .nicodeen/evidence/"),
    ("failure-after-integration", "stale-integration", "after the integration run"),
    ("malformed-config", "invalid-record", ""),
])
def test_build_refuses_with_code(runtime, tmp_path, case, code, words):
    repo, plan = tmp_path / "repo", PLAN
    if case == "not-git":
        repo.mkdir()
    elif case == "no-commit":
        repo.mkdir()
        git(repo, "init", "-q")
    elif case == "missing-plan":
        new_repository(repo)
        plan = "planning/absent"
    elif case == "failed-integration":
        new_repository(repo)
        record_section(runtime, repo)
        check(runtime, repo, 1)
        commit(repo)
    elif case == "untracked-record":
        finished_repository(runtime, repo, ignore=f"{PLAN}/implementation/\n")
    elif case == "linked-evidence":
        new_repository(repo)
        (tmp_path / "elsewhere").mkdir()
        symlink(repo / ".nicodeen", tmp_path / "elsewhere")
        commit(repo)
        record_section(runtime, repo)
        finish(runtime, repo)
        commit(repo)
    elif case == "comma-in-plan-name":
        finished_repository(runtime, repo)
        plan = "planning/odd,name"
        git(repo, "mv", PLAN, plan)
        commit(repo)
    elif case == "naive-red-time":
        finished_repository(runtime, repo)
        naive_red_time(repo)
        commit(repo)
    elif case == "ignored-evidence":
        finished_repository(runtime, repo, ignore=".nicodeen/\n")
    elif case == "failure-after-integration":
        finished_repository(runtime, repo)
        check(runtime, repo, 1, "--section", SECTION)
        commit(repo)
    elif case == "malformed-config":
        finished_repository(runtime, repo)
        (repo / PLAN / "implementation/zagrosi_implement_config.json").write_text("{")
        commit(repo)
    else:
        new_repository(repo)
        index = repo / PLAN / "sections/index.md"
        if case == "unsupported-plan":
            index.write_text(index.read_text().replace('"artifact_type": "compact_plan"', '"artifact_type": "plan"'))
        else:
            (tmp_path / "brief.md").write_text((repo / PLAN / "spec.md").read_text())
            index.write_text(index.read_text().replace('"source": "spec.md"', '"source": "../../../brief.md"'))
        commit(repo)
    # Without --target-dir, build reads the target from the plan's configuration.
    target = () if case == "malformed-config" else ("--target-dir", str(repo))
    result = run(runtime, "attest-build", "--planning-dir", str(repo / plan), *target)
    assert result[0] == 1 and result[1]["error_code"] == code and words in result[1]["error"], result


def test_build_refuses_records_that_checkouts_convert(runtime, tmp_path):
    """Line-ending conversion gives CI other bytes than the digests the builder saw."""
    repo = finished_repository(runtime, tmp_path / "repo")
    receipt = f"{PLAN}/implementation/verification/integration.json"
    (repo / ".git/info").mkdir(exist_ok=True)
    (repo / ".git/info/attributes").write_text(f"/{receipt} text eol=crlf\n")
    git(repo, "add", "--renormalize", receipt)
    commit(repo, "normalize")
    (repo / receipt).unlink()
    git(repo, "checkout", "--", receipt)
    assert b"\r\n" in (repo / receipt).read_bytes() and git(repo, "status", "--porcelain") == ""
    code, result = build(runtime, repo)
    assert code == 1 and result["error_code"] == "converted-record" and result["paths"] == [receipt], result


def test_verify_accepts_fresh_statement(runtime, copy):
    code, result = verify(runtime, copy)
    assert code == 0, result
    [report] = result["statements"]
    assert report["errors"] == [] and report["warnings"] == [] and report["records_checked"] is True


def test_waived_section_builds_and_verifies(runtime, tmp_path):
    """A section recorded with a waiver needs no red run; its statement carries the waiver."""
    repo = new_repository(tmp_path / "repo")
    record_section(runtime, repo, red=False)
    finish(runtime, repo)
    commit(repo, "implementation")
    assert build(runtime, repo)[0] == 0
    kind, reason = WAIVER
    entry = statement(repo)["predicate"]["sections"][SECTION]
    assert (entry["red"], entry["pre_gate"], entry["waiver"]) == ([], False, {"kind": kind, "reason": reason})
    commit(repo, "evidence")
    code, result = verify(runtime, repo)
    assert code == 0 and result["statements"][0]["warnings"] == [], result


def test_verify_warns_for_pre_gate_section_without_red_run(runtime, tmp_path):
    """A record saved before the red-run gate has neither red run nor waiver: labelled pre-gate, it only warns."""
    repo = new_repository(tmp_path / "repo")
    record_section(runtime, repo, red=False)
    as_pre_gate(repo)
    finish(runtime, repo)
    commit(repo, "implementation")
    assert build(runtime, repo)[0] == 0
    entry = statement(repo)["predicate"]["sections"][SECTION]
    assert entry["pre_gate"] is True and "waiver" not in entry
    commit(repo, "evidence")
    code, result = verify(runtime, repo)
    assert code == 0 and result["statements"][0]["warnings"] == [f"no-red-run: {SECTION} (pre-gate)"], result


def test_build_refuses_a_section_whose_red_run_is_gone(runtime, tmp_path):
    """Past the gate only a captured red of the green's check counts; the declared red is a resume note."""
    repo = new_repository(tmp_path / "repo")
    record_section(runtime, repo)
    finish(runtime, repo)
    delete_red_archive(repo)
    commit(repo, "implementation")
    code, result = build(runtime, repo)
    assert (code, result["error_code"], result["errors"]) == (1, "invalid-predicate", [f"no-red-run: {SECTION}"]), result


RED = {"kind": "captured", "command": ["check"], "source_digest": "a" * 64, "exit_code": 1, "outcome": "failed"}
GREEN = {**RED, "source_digest": "b" * 64, "exit_code": 0, "outcome": "passed"}
SAME_TREE = {**RED, "source_digest": GREEN["source_digest"]}
OTHER = {**RED, "command": ["other"]}
DECLARED, INSPECTED = {"kind": "declared"}, {"kind": "inspection"}
CONFIG, MANUAL = {"kind": "config", "reason": "Settings only."}, {"kind": "manual", "reason": "Read the page."}


@pytest.mark.parametrize(("entry", "errors", "warnings"), [
    ({"red": [RED], "green": GREEN, "pre_gate": False}, [], []),
    ({"red": [DECLARED, OTHER], "green": GREEN, "pre_gate": False}, ["no-red-run: S"], []),
    ({"red": [OTHER], "green": INSPECTED, "pre_gate": False}, [], []),  # Any captured red precedes a manual green.
    ({"red": [RED, SAME_TREE], "green": GREEN, "pre_gate": False}, ["unchanged-since-red: S"], []),
    ({"red": [RED, {**SAME_TREE, "command": ["other"]}], "green": GREEN, "pre_gate": False}, [], []),  # Another check.
    ({"red": [SAME_TREE], "green": GREEN, "pre_gate": False, "waiver": CONFIG}, ["unchanged-since-red: S"], []),
    ({"red": [], "green": GREEN, "pre_gate": False, "waiver": CONFIG}, [], []),
    ({"red": [], "green": INSPECTED, "pre_gate": False, "waiver": MANUAL}, [], []),
    ({"red": [], "green": GREEN, "pre_gate": False, "waiver": MANUAL},
     ["invalid-waiver: S waives a captured green as manual"], []),
    ({"red": [], "green": GREEN, "pre_gate": True, "waiver": CONFIG},
     ["invalid-waiver: S is pre-gate yet records a waiver"], []),
    ({"red": [DECLARED], "green": GREEN, "pre_gate": True}, [], []),  # Before the gate any red counted.
    ({"red": [SAME_TREE], "green": GREEN, "pre_gate": True}, [], ["unchanged-since-red: S (pre-gate)"]),
    ({"red": [], "green": GREEN}, [], ["no-red-run: S (pre-gate)"]),  # v1 statements, built before the gate.
    ({"red": [], "green": GREEN, "waiver": "unread"}, [], ["no-red-run: S (pre-gate)"]),  # v1 defines no waiver.
    # v1 collection lifted exits 125 and 130 as reds; v2 counts only exits with a verdict, pre-gate sections too.
    ({"red": [{**RED, "exit_code": 130}], "green": GREEN}, [], ["invalid-red: S has a red run that gave no verdict (pre-gate)"]),
    ({"red": [{**RED, "exit_code": 130}], "green": GREEN, "pre_gate": True},
     ["invalid-red: S has a red run that passed or gave no verdict"], []),
    ({"red": [RED], "late_red": [{**RED, "exit_code": 125}], "green": GREEN, "pre_gate": False},
     ["invalid-red: S has a red run that passed or gave no verdict"], []),
    ({"red": [{**RED, "exit_code": 127}], "green": GREEN}, ["invalid-red: S has a red run that passed or gave no verdict"], []),
])
def test_red_findings_follow_the_gate(runtime, entry, errors, warnings):
    v1 = "pre_gate" not in entry
    assert runtime.attestation.red_findings("S", {"late_red": [], **entry}, v1=v1) == (errors, warnings)


def test_v1_reads_every_section_as_pre_gate_whatever_it_holds(runtime):
    """v1 defines neither `pre_gate` nor `waiver`, so a v1 section holding them still reads as collected before the
    gate: lifted exits only warn and the waiver goes unread."""
    entry = {"red": [{**RED, "exit_code": 130}], "late_red": [], "green": GREEN, "pre_gate": False, "waiver": CONFIG}
    assert runtime.attestation.red_findings("S", entry, v1=True) == (
        [], ["invalid-red: S has a red run that gave no verdict (pre-gate)"])
    assert runtime.attestation.red_findings("S", {**entry, "red": []}, v1=True) == ([], ["no-red-run: S (pre-gate)"])


def test_v2_sections_without_pre_gate_read_as_collected_before_the_gate(runtime):
    """No v2 build leaves `pre_gate` out; a section without it reads as an older release collected it."""
    entry = {"red": [{**RED, "exit_code": 130}], "late_red": [], "green": GREEN}
    lifted = "invalid-red: S has a red run that gave no verdict (pre-gate)"
    assert runtime.attestation.red_findings("S", entry, v1=False) == ([], [lifted])
    assert runtime.attestation.red_findings("S", {**entry, "waiver": CONFIG}, v1=False) == (
        ["invalid-waiver: S is pre-gate yet records a waiver"], [lifted])


def test_verify_changed_since_and_predicate_output(runtime, copy, tmp_path):
    base = git(copy, "rev-parse", "HEAD~1")
    output = tmp_path / "predicate.json"
    code, result = verify(runtime, copy, "--changed-since", base, "--predicate-output", str(output))
    assert code == 0, result
    assert [Path(item["statement"]).name for item in result["statements"]] == ["feature.intoto.json"]
    assert json.loads(output.read_text()) == statement(copy)["predicate"]
    assert result["statements"][0]["predicate_type"] == V2  # The type signing gives the written predicate.
    code, result = verify(runtime, copy, "--changed-since", "HEAD")
    assert code == 0 and result["statements"] == []
    assert verify(runtime, copy, "--changed-since=--all")[1]["error_code"] == "invalid-revision"
    assert verify(runtime, copy, "--changed-since", "no-such-branch")[1]["error_code"] == "invalid-revision"
    unrelated = git(copy, "commit-tree", git(copy, "write-tree"), "-m", "unrelated history")
    code, result = verify(runtime, copy, "--changed-since", unrelated)
    assert code == 1 and result["error_code"] == "invalid-revision", result
    assert "exit code 1" in result["error"] and "full history" in result["error"], result
    shutil.copy(copy / STATEMENT, copy / ".nicodeen/evidence/copy.intoto.json")
    commit(copy, "second statement")
    two = tmp_path / "two.json"
    code, result = verify(runtime, copy, "--changed-since", base, "--predicate-output", str(two))
    assert code == 1 and result["error_code"] == "predicate-output" and not two.exists(), result


def test_forge_era_statements_and_progress_still_verify(runtime, tmp_path):
    """DEC-003: a run that kept `forge-progress.json` builds, and statements under `.forge/evidence/` verify."""
    repo = finished_repository(runtime, tmp_path / "repo")
    implementation = repo / PLAN / "implementation"
    (implementation / "nicodeen-progress.json").rename(implementation / "forge-progress.json")
    commit(repo, "Forge-era progress")
    code, built = build(runtime, repo)
    assert code == 0 and Path(built["statement_path"]) == (repo / STATEMENT).resolve(), built
    assert f"{PLAN}/implementation/forge-progress.json" in statement(repo)["predicate"]["records"]
    old = repo / ".forge/evidence" / f"{PLAN}.intoto.json"
    old.parent.mkdir(parents=True)
    (repo / STATEMENT).rename(old)
    commit(repo, "Forge-era statement")
    code, result = verify(runtime, repo, "--changed-since", "HEAD~1")
    assert code == 0 and [Path(report["statement"]).resolve() for report in result["statements"]] == [old.resolve()], result
    assert result["statements"][0]["records_checked"] is True


def test_pretty_reports_name_each_statement(runtime, copy, capsys):
    code = runtime.entrypoint.main(["attest-verify", "--pretty", "--target-dir", str(copy),
                                    "--statement", str(copy / STATEMENT)])
    text = capsys.readouterr().out
    assert code == 0 and "Status: PASS" in text and "feature.intoto.json (records rechecked)" in text, text
    report = {"statement": "a.intoto.json", "errors": ["tree-mismatch: x"], "warnings": ["no-red-run: s"],
              "records_checked": False}
    assert runtime.readable.format_pretty({"success": False, "statements": [report]}).splitlines() == [
        "nicodeen ATTESTATION", "Status: FAIL", "Statements: 1", "  [FAIL] a.intoto.json (records not rechecked)",
        "    error: tree-mismatch: x", "    warning: no-red-run: s"]
    assert runtime.readable.format_pretty({"success": True, "statements": []}).splitlines()[2] == "Statements: none"
    built = {"success": True, "statement_path": "s.intoto.json", "tree": "abc", "sections": ["one"],
             "warnings": ["private-path: /a"]}
    assert runtime.readable.format_pretty(built).splitlines() == [
        "nicodeen ATTESTATION", "Status: PASS", "Statement: s.intoto.json", "Tree: abc", "Sections: one",
        "Warning: private-path: /a"]
    for details, line in (({"paths": ["hidden.py", "b.py"]}, "Paths: hidden.py, b.py"),
                          ({"remaining_sections": [SECTION], "pending_sections": []}, f"Remaining Sections: {SECTION}")):
        refusal = {"success": False, "error_code": "dirty-worktree", "error": "Commit them.", **details}
        assert line in runtime.readable.format_pretty(refusal).splitlines()


def test_verify_reports_an_empty_statement_path_per_statement(runtime, copy):
    code, result = run(runtime, "attest-verify", "--target-dir", str(copy), "--statement", "")
    assert code == 1 and result["statements"][0]["errors"][0].startswith("invalid-statement"), result


def test_statement_names_hold_regular_files_only(runtime, copy):
    """A link or submodule at a statement name would drop out of the attested tree."""
    symlink(copy / ".nicodeen/evidence/linked.intoto.json", "../../source.py", directory=False)
    commit(copy, "link at a statement name")
    code, result = verify(runtime, copy)
    assert code == 1 and result["error_code"] == "invalid-evidence-path", result


def test_trees_holding_a_symlinked_gitignore_still_hash(runtime, tmp_path):
    """Git's fsck refuses such trees as new objects; the source tree only hashes what Git already holds."""
    repo = new_repository(tmp_path / "repo")
    (repo / ".gitignore").unlink(missing_ok=True)
    symlink(repo / ".gitignore", "source.py", directory=False)
    commit(repo, "linked ignore file")
    record_section(runtime, repo)
    finish(runtime, repo)
    commit(repo, "implementation")
    assert build(runtime, repo)[0] == 0
    commit(repo, "evidence")
    code, result = verify(runtime, repo)
    assert code == 0, result


@pytest.mark.parametrize(("red", "late", "expected"), [
    ("green", None, []), (None, "green", ["late-red-out-of-order"]), (None, "integration", []),
])
def test_red_runs_at_boundaries(runtime, attested, red, late, expected):
    """A red run may end as its green run starts; a late one must end after it, and no later than integration."""
    data = statement(attested)
    times = {"green": entry(data)["green"]["started_at"], "integration": data["predicate"]["integration"]["started_at"]}
    declared = lambda at: [{"kind": "declared", "command": None, "result": None, "recorded_at": times[at]}] if at else []
    # The section's captured red stays: past the red-run gate a section without one fails `no-red-run`.
    entry(data).update(red=[first_red(data, "captured"), *declared(red)], late_red=declared(late))
    assert [error.split(":")[0] for error in runtime.attestation.statement_errors(data) if "red" in error] == expected


def test_verify_accepts_unknown_fields(runtime, copy):
    """Extensions stay valid: only the schema's own times are parsed."""
    rewrite(copy, lambda data: data["predicate"].update(extension={"recorded_at": "soon", "finished_at": 5}))
    code, result = verify(runtime, copy)
    assert code == 0, result


def test_verify_refuses_statement_names_that_signing_would_split(runtime, copy):
    """actions/attest splits subject-path on commas and line breaks and expands globs."""
    base = git(copy, "rev-parse", "HEAD~1")
    shutil.copy(copy / STATEMENT, copy / ".nicodeen/evidence/odd,name.intoto.json")
    commit(copy, "statement with a comma in its name")
    code, result = verify(runtime, copy, "--changed-since", base)
    assert code == 1 and result["error_code"] == "invalid-statement-path", result


def test_verify_ignores_repository_environment(runtime, copy, tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_DIR", str(tmp_path / "elsewhere.git"))
    code, result = verify(runtime, copy)
    assert code == 0, result


def test_ignored_planning_folder_is_checked_only_where_present(runtime, tmp_path):
    repo = finished_repository(runtime, tmp_path / "repo", ignore="/planning/\n")
    assert build(runtime, repo)[0] == 0
    commit(repo, "evidence")
    code, result = verify(runtime, repo)
    assert code == 0 and result["statements"][0]["records_checked"] is True, result
    edit_receipt(repo)
    code, result = verify(runtime, repo)
    assert code == 1 and result["statements"][0]["errors"] == [
        f"record-digest-mismatch: {PLAN}/implementation/verification/integration.json"]
    top_level_planning = lambda folder, names: ["planning"] if Path(folder) == repo else []
    checkout = Path(shutil.copytree(repo, tmp_path / "ci", symlinks=True, ignore=top_level_planning))
    unchecked = f"records-not-checked: {PLAN} is not in the checkout"
    code, result = verify(runtime, checkout)
    [report] = result["statements"]
    assert code == 0 and report["records_checked"] is False and report["warnings"] == [unchecked], result
    code, result = verify(runtime, checkout, "--statement", str(checkout / STATEMENT), "--require-records")
    assert code == 1 and result["statements"][0]["errors"] == [unchecked]


@pytest.mark.parametrize(("exit_code", "error"), [(125, False), (130, False), (127, True), (0, True)])
def test_older_statements_keep_reds_their_release_lifted(runtime, copy, exit_code, error):
    """Collection before the gate lifted exits 125 and 130 as reds, so an older statement may still hold them."""
    def older(data):
        as_v1(data)
        first_red(data, "captured").update(exit_code=exit_code)

    rewrite(copy, older)
    code, result = verify(runtime, copy)
    [report] = result["statements"]
    invalid = [message for message in report["errors"] + report["warnings"] if message.startswith("invalid-red:")]
    if error:
        assert code == 1 and invalid == [f"invalid-red: {SECTION} has a red run that passed or gave no verdict"], result
    else:
        assert code == 0 and invalid == [f"invalid-red: {SECTION} has a red run that gave no verdict (pre-gate)"], result
        assert invalid[0] in report["warnings"]


@pytest.mark.parametrize("pre_gate", [None, False])
def test_older_statements_order_a_late_red_by_its_exact_time(runtime, copy, pre_gate):
    """Collection before the gate filed a red that ended in the second a manual green was recorded as late; a v1
    section reads so even when it holds a `pre_gate` v1 does not define."""
    def older(data):
        as_v1(data)
        section = entry(data)
        if pre_gate is not None:
            section["pre_gate"] = pre_gate
        second = section["recorded_at"]  # Records keep whole seconds.
        late = {**first_red(data, "captured"), "started_at": second,
                "finished_at": datetime.fromisoformat(second).replace(microsecond=400_000).isoformat()}
        section.update(red=[], late_red=[late], green={"kind": "inspection", "outcome": "passed",
                                                       "evidence": ["Opened the labels page"], "completed_at": None})

    rewrite(copy, older)
    code, result = verify(runtime, copy)
    [report] = result["statements"]
    assert code == 0 and report["errors"] == [], result


@pytest.mark.parametrize(("version", "errors", "warnings"), [
    (V2, [f"no-red-run: {SECTION}"], []),
    (V1, [], [f"no-red-run: {SECTION} (pre-gate)"]),
])
def test_each_predicate_version_verifies_by_its_own_rules(runtime, copy, version, errors, warnings):
    """v2 carries the red-run gate. v1 statements, built before it, stay verifiable: each section reads as pre-gate,
    and fields v1 does not define, such as a `waiver`, go unread."""
    def without_reds(data):
        data["predicate"]["builder"].update(version="0.0.1")
        if version == V1:
            as_v1(data)
            entry(data).update(waiver="unread")
        entry(data).update(red=[])

    rewrite(copy, without_reds)
    code, result = verify(runtime, copy)
    [report] = result["statements"]
    assert (code, report["errors"]) == (1 if errors else 0, errors), result
    assert report["predicate_type"] == version  # What signing names, so a v1 predicate is never signed as v2.
    assert [warning for warning in report["warnings"] if not warning.startswith("recollect-skipped:")] == warnings


def test_verify_skips_recollection_across_versions(runtime, copy):
    rewrite(copy, lambda data: data["predicate"]["builder"].update(version="0.0.1"))
    code, result = verify(runtime, copy)
    [report] = result["statements"]
    [warning] = report["warnings"]
    assert code == 0 and warning.startswith("recollect-skipped: built by nicodeen 0.0.1, running "), result
    assert "verify with nicodeen 0.0.1" in warning
    assert report["records_checked"] is False
    code, result = verify(runtime, copy, "--statement", str(copy / STATEMENT), "--require-records")
    assert code == 1 and result["statements"][0]["errors"] == [warning]


def edit_receipt(repo: Path) -> None:
    path = repo / PLAN / "implementation/verification/integration.json"
    path.write_text(path.read_text().replace('"exit_code": 0', '"exit_code": 0 '))


def add_requirement(repo: Path) -> None:
    spec = repo / PLAN / "spec.md"
    spec.write_text(spec.read_text() + "REQ-001 also: reject tabs.\n")


def delete_red_archive(repo: Path) -> None:
    [archive] = (repo / PLAN / "implementation/verification/history" / SECTION).glob("*.json")
    archive.unlink()


def duplicate_key(repo: Path) -> None:
    text = (repo / STATEMENT).read_text()
    (repo / STATEMENT).write_text(text.replace("{", '{"predicateType": "https://example.test/other", ', 1))


def infinite_number(repo: Path) -> None:
    """1e999 parses to infinity, which strict JSON writers and signers reject."""
    text = (repo / STATEMENT).read_text()
    (repo / STATEMENT).write_text(text.replace('"predicate": {', '"predicate": {"extension": 1e999, ', 1))


def oversized(repo: Path) -> None:
    (repo / STATEMENT).write_bytes((repo / STATEMENT).read_bytes() + b" " * (16 * 1024 * 1024))


def deeply_nested(repo: Path) -> None:
    data, nested = statement(repo), {}
    for _ in range(100):
        nested = {"deeper": nested}
    data["predicate"]["extension"] = nested
    (repo / STATEMENT).write_text(json.dumps(data))


def link_statement(repo: Path) -> None:
    (repo / STATEMENT).unlink()
    symlink(repo / STATEMENT, os.devnull, directory=False)


STATEMENT_EDITS = {"linked-statement": link_statement, "deleted-statement": lambda repo: (repo / STATEMENT).unlink(),
                   "oversized-statement": oversized, "deeply-nested-statement": deeply_nested}


def entry(data: dict) -> dict:
    return data["predicate"]["sections"][SECTION]


def first_red(data: dict, kind: str) -> dict:
    return next(red for red in entry(data)["red"] if red["kind"] == kind)


CONTENT_EDITS = {
    "dropped-red-entry": lambda data: entry(data)["red"].remove(first_red(data, "declared")),
    "dropped-captured-red": lambda data: entry(data)["red"].remove(first_red(data, "captured")),
    "dropped-late-red": lambda data: entry(data)["late_red"].pop(),
    "late-red-after-integration": lambda data: entry(data)["late_red"][0].update(recorded_at=LATER),
    "passing-red": lambda data: first_red(data, "captured").update(exit_code=0),
    "unrunnable-red": lambda data: first_red(data, "captured").update(exit_code=127),
    "escaped-red": lambda data: first_red(data, "captured").update(exit_code=125),
    "cancelled-red": lambda data: first_red(data, "captured").update(exit_code=130),
    "same-tree-red": lambda data: first_red(data, "captured").update(source_digest=entry(data)["green"]["source_digest"]),
    "manual-waiver": lambda data: entry(data).update(waiver={"kind": "manual", "reason": "Checked by hand."}),
    "waived-pre-gate": lambda data: entry(data).update(pre_gate=True, waiver={"kind": "config", "reason": "Settings."}),
    "uncovered-refactor-waiver": lambda data: entry(data).update(waiver={"kind": "refactor", "reason": "Renames."}),
    "forged-pre-gate": lambda data: entry(data).update(pre_gate=True),
    "dropped-pre-gate": lambda data: entry(data).pop("pre_gate"),
    "relabeled-v1": lambda data: data.update(predicateType=V1),
    "unknown-predicate-type": lambda data: data.update(predicateType=V2.replace("/v2", "/v3")),
    "listed-predicate-type": lambda data: data.update(predicateType=[V2]),
    "red-after-green": lambda data: first_red(data, "captured").update(finished_at=LATER),
    "declared-red-extra-time": lambda data: first_red(data, "declared").update(finished_at=5),
    "failed-green": lambda data: entry(data)["green"].update(exit_code=1),
    "reversed-green": lambda data: entry(data)["green"].update(started_at=LATER),
    "reversed-integration": lambda data: data["predicate"]["integration"].update(started_at=LATER),
    "failed-integration": lambda data: data["predicate"]["integration"].update(exit_code=1),
    "uncovered-requirement": lambda data: entry(data).update(requirements=[]),
    "undeclared-deferred-review": lambda data: entry(data).update(review="deferred"),
    "unknown-requirement": lambda data: entry(data)["requirements"].append("REQ-999"),
    "removed-section": lambda data: data["predicate"]["sections"].pop(SECTION),
    "unknown-section": lambda data: data["predicate"]["sections"].update({"section-99-extra": entry(data)}),
    "extra-subject": lambda data: data["subject"].append({"name": "release.tar.gz", "digest": {"sha256": "0" * 64}}),
    "second-subject-digest": lambda data: data["subject"][0]["digest"].update(sha256="0" * 64),
    "impossible-time": lambda data: data["predicate"].update(built_at="2026-13-01T00:00:00+00:00"),
    "non-finite-number": lambda data: data["predicate"].update(extension=float("nan")),
}
FILE_EDITS = {"deleted-red-archive": delete_red_archive, "edited-receipt": edit_receipt,
              "added-requirement": add_requirement, "duplicate-key": duplicate_key, "infinite-number": infinite_number}
SOURCE_EDITS = {
    "uncommitted-source": lambda repo: (repo / "source.py").write_text("value = 2\n"),
    "status-hidden-source": lambda repo: (git(repo, "update-index", "--skip-worktree", "source.py"),
                                          (repo / "source.py").write_text("value = 2\n")),
    "renamed-source": lambda repo: git(repo, "mv", "source.py", ".nicodeen/evidence/moved.intoto.json"),
}


@pytest.mark.parametrize(("change", "expected"), [
    ("committed-source", "tree-mismatch: .* verify at the commit that last changed the statement"),
    ("uncommitted-source", "dirty-worktree: source.py"),
    ("status-hidden-source", "dirty-worktree: source.py"),
    ("renamed-source", "dirty-worktree: source.py"),
    ("deleted-red-archive", "missing-record"),
    ("dropped-red-entry", f"recollect-mismatch: sections/{SECTION}$"),
    ("dropped-late-red", f"recollect-mismatch: sections/{SECTION}$"),
    ("late-red-after-integration", f"late-red-out-of-order: {SECTION}"),
    ("passing-red", f"invalid-red: {SECTION}"),
    ("unrunnable-red", f"invalid-red: {SECTION}"),
    ("escaped-red", f"invalid-red: {SECTION}"),
    ("cancelled-red", f"invalid-red: {SECTION}"),
    ("dropped-captured-red", f"no-red-run: {SECTION}$"),
    ("same-tree-red", f"unchanged-since-red: {SECTION}$"),
    ("manual-waiver", f"invalid-waiver: {SECTION} waives a captured green as manual"),
    ("waived-pre-gate", f"invalid-waiver: {SECTION} is pre-gate"),
    ("uncovered-refactor-waiver", f"schema: /sections/{SECTION}/waiver: must match exactly one"),
    ("forged-pre-gate", f"recollect-mismatch: sections/{SECTION}$"),
    ("dropped-pre-gate", f"recollect-mismatch: sections/{SECTION}$"),
    ("relabeled-v1", "recollect-mismatch: predicateType"),
    ("unknown-predicate-type", f"invalid-statement: predicateType must be {V2} or {V1}"),
    ("listed-predicate-type", f"invalid-statement: predicateType must be {V2} or {V1}"),
    ("red-after-green", f"red-after-green: {SECTION}"),
    ("declared-red-extra-time", f"recollect-mismatch: sections/{SECTION}$"),
    ("failed-green", f"failed-green: {SECTION}"),
    ("reversed-green", f"invalid-time: /sections/{SECTION}/green: finishes before it starts"),
    ("reversed-integration", "invalid-time: /integration: finishes before it starts"),
    ("failed-integration", "failed-integration"),
    ("unknown-requirement", "unknown-requirement: REQ-999"),
    ("unknown-section", "unknown-section: section-99-extra"),
    ("extra-subject", "subject-mismatch"),
    ("second-subject-digest", "subject-mismatch"),
    ("infinite-number", "invalid-statement"),
    ("oversized-statement", "invalid-statement: larger than"),
    ("deeply-nested-statement", "invalid-statement: nested deeper than"),
    ("edited-receipt", "record-digest-mismatch"),
    ("uncovered-requirement", "uncovered-requirement: REQ-001"),
    ("undeclared-deferred-review", f"uncovered-deferred-review: {SECTION}"),
    ("added-requirement", "record-digest-mismatch"),
    ("removed-section", f"unbuilt-section: {SECTION}"),
    ("linked-statement", "invalid-statement: not a regular file"),
    ("deleted-statement", "invalid-statement: no such file"),
    ("impossible-time", "invalid-time: /built_at"),
    ("non-finite-number", "invalid-statement"),
    ("duplicate-key", "invalid-statement"),
])
def test_tamper_fails_with_named_error(runtime, copy, change, expected):
    if change == "committed-source":
        (copy / "source.py").write_text("value = 2\n")
        commit(copy)
    elif change in SOURCE_EDITS:
        SOURCE_EDITS[change](copy)
    elif change in FILE_EDITS:
        FILE_EDITS[change](copy)
        commit(copy)
    elif change in STATEMENT_EDITS:
        STATEMENT_EDITS[change](copy)
    else:
        rewrite(copy, CONTENT_EDITS[change])
    code, result = verify(runtime, copy)
    assert code == 1 and result["success"] is False
    assert any(re.match(expected, error) for error in result["statements"][0]["errors"]), result


def test_documented_attestation_commands_parse(runtime, capsys):
    doc = (ROOT / "docs/attestations.md").read_text(encoding="utf-8")
    commands = [match[1].split(" > ")[0] for line in doc.splitlines()
                if (match := re.search(r'zagrosi_skills\.py"? (attest-.*)', line))]
    assert {shlex.split(command)[0] for command in commands} == {"attest-build", "attest-verify"}
    parser = runtime.cli.build_parser()
    for command in commands:
        parser.parse_args(shlex.split(command))
    with pytest.raises(SystemExit):  # Records are rechecked only at the statement's own planning path.
        parser.parse_args(["attest-verify", "--statement", "s.intoto.json", "--planning-dir", "planning/other"])
    capsys.readouterr()
    for command in ("attest-build", "attest-verify"):
        with pytest.raises(SystemExit):
            parser.parse_args([command, "--help"])
    usage = " ".join(capsys.readouterr().out.split())
    for text in ("finished compact plan", "configured target", "relative to the current directory"):
        assert text in usage, text
    # The sign job signs one statement and must see every failure in the log; pull requests meet the same checks.
    recipe = [command for command in commands if "--changed-since" in command]
    assert len(recipe) == 2 and all("--require-records" in command and "--predicate-output" in command
                                    for command in recipe), recipe
    assert '|| { cat "$RUNNER_TEMP/report.json"; exit 1; }' in doc
    # Two predicate types are live, so signing and checking read each statement's own instead of naming one.
    for text in ("jq -r '.statements[0].predicate_type // empty'", "predicate-type: ${{ steps.verify.outputs.type }}",
                 '--predicate-type "$(jq -r .predicateType '):
        assert text in doc, text
    assert "predicate-type: https://" not in doc and "--predicate-type https://" not in doc
    assert "reads the statement's own type with `jq`" in doc  # The local recipe's one extra tool.
    for text in (runtime.attestation_records.PREDICATE_TYPE, "actions/attest@v4", "gh attestation verify",
                 "--signer-workflow", "--source-ref", "id-token: write", "attestations: write", "fetch-depth: 0",
                 "persist-credentials: false", "--require-records", "-text"):
        assert text in doc
    source = "".join(module_file(name).read_text(encoding="utf-8") for name in ("attestation", "attestation_records"))
    codes = {*re.findall(r'(?:_refuse|EvidenceError)\("([a-z-]+)"', source), *re.findall(r'f?"([a-z]+(?:-[a-z]+)+): ', source)}
    assert {"not-git", "tree-mismatch", "invalid-red", "subject-mismatch", "recollect-skipped"} <= codes, codes
    assert [code for code in sorted(codes) if f"`{code}`" not in doc] == []


@pytest.mark.parametrize(("rulings", "change", "uncovered"), [
    (f"Reviewed: {SECTION}. No findings.", {}, []),
    ("No findings.", {}, [SECTION]),
    (f"No findings. Reviewed: {SECTION}.", {}, [SECTION]),
    (f"Reviewed: {SECTION}. No findings.", {"reviewed": False, "model": None}, [SECTION]),
    (f"Reviewed: {SECTION}. No findings.", {"recorded_at": "2000-01-01T00:00:00+00:00"}, [SECTION]),
])
def test_deferred_reviews_need_finish_rulings_that_declare_them(runtime, attested, rulings, change, uncovered):
    """A deferred section had no fresh review, so only the Finish rulings, saved after its record by a review that
    ran, can cover it by declaring it right after the model."""
    data = statement(attested)
    entry(data)["review"] = "deferred"
    data["predicate"]["finish_review"].update(rulings=rulings, **change)
    assert runtime.attestation.statement_errors(data) == [f"uncovered-deferred-review: {name}" for name in uncovered]
