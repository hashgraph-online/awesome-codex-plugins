"""The project ledger: each requirement of a project manifest with its unit, its state and its evidence."""

from __future__ import annotations

from contextlib import redirect_stdout
from datetime import datetime
import hashlib
import io
import json
import os
from pathlib import Path
import shlex
import shutil
import sys
import time

import pytest

from attestation_support import RULINGS, commit, forge, git, new_repository, run
from forge_test_helpers import MANUAL_WAIVER, ROOT, declare_test_command, seed_red, write_test_command
from test_compact_plan import SECTION, make_plan
from test_project_commands import BOUND_BY_PERMISSIONS, cause_of, link_to_itself, unreadable
from test_verification_symlinks import symlink

AUTH, BILLING = "01-auth", "02-billing"
SECOND = "section-02-session"
# Every capture runs the unit's declared test_command; its exit code comes from the environment, LEDGER_EDIT names a
# file it rewrites while it runs, and a nonzero exit says so on stderr.
CHECK = (sys.executable, "-c", ("import os, pathlib, sys; edit = os.environ.get('LEDGER_EDIT'); "
         "edit and pathlib.Path(edit).write_text('edited = True\\n'); code = int(os.environ['NICODEEN_TEST_EXIT']); "
         "code and print('check exited', code, file=sys.stderr); raise SystemExit(code)"))
JOURNEY = {"id": "session", "requirement": "REQ-001", "actor": "member", "starting_state": "A signed-out member",
           "action": "Sign in", "expected": "The member is signed in", "check": "test_session",
           "argv": [sys.executable, "-c", "import sys; print(sys.argv[1])", "test_session"]}
UNITS = ((AUTH, "REQ-001", "none", "src/auth.py"), (BILLING, "REQ-002", AUTH, "src/billing.py"))
SOURCE = "# Requirements\n\nREQ-001: Sign users in.\nREQ-002: Bill signed-in users.\n"
STATE = f"{AUTH}/implementation/zagrosi_implement_state.json"


def project_repo(tmp_path: Path, units=UNITS, source: str = SOURCE) -> tuple[Path, Path]:
    """A Git work tree holding a compact project manifest, its source and one spec per unit."""
    repo = new_repository(tmp_path / "repo")
    project = repo / "project"
    project.mkdir()
    (project / "requirements.md").write_text(source)
    meta = {"artifact_type": "project_manifest", "depth_mode": "lean", "source": "requirements.md"}
    rows = "".join(f"| {unit} | {ids} | {after} | `{owns}` | `/nicodeen:plan {unit}/spec.md` |\n"
                   for unit, ids, after, owns in units)
    (project / "project-manifest.md").write_text(
        f"<!-- NICODEEN_META\n{json.dumps(meta)}\nEND_NICODEEN_META -->\n\n<!-- SPLIT_MANIFEST\n"
        + "".join(f"{unit}\n" for unit, *_ in units) + "END_MANIFEST -->\n\n# Project Manifest\n\n"
        "| Split | REQ | Depends on | Owns/boundary | Next command |\n|---|---|---|---|---|\n" + rows)
    for unit, ids, after, owns in units:
        (project / unit).mkdir()
        (project / unit / "spec.md").write_text(f"# {unit}\n\nDependencies: {after}\nBoundary: `{owns}`\n\n{ids}: behavior.\n")
    commit(repo, "project")
    return repo, project


def capture(runtime, repo: Path, unit: Path, code: int, *section: str) -> dict:
    os.environ["NICODEEN_TEST_EXIT"] = str(code)
    try:
        result = run(runtime, "implement-verify", "--planning-dir", str(unit), "--target-dir", str(repo),
                     *section, "--", *CHECK)[1]
    finally:
        del os.environ["NICODEEN_TEST_EXIT"]
    assert result["exit_code"] == code, result
    return result


def plan_auth(repo: Path, project: Path, *more: str) -> Path:
    """Unit 01's plan: a section owning src/auth.py and tests/test_auth.py for REQ-001, then each of `more`, a copy
    that runs after the section before it."""
    unit = project / AUTH
    make_plan(unit)
    index, first = unit / "sections/index.md", unit / "sections" / f"{SECTION}.md"
    for path in (index, first):
        path.write_text(path.read_text().replace("labels", "auth"))
    if more:  # Several sections take a plan file beside the index, as attestation_support.add_section writes it.
        names = [SECTION, *more]
        marker, rest = index.read_text().split("END_FORGE_META -->\n", 1)
        (unit / "codex-plan.md").write_text(marker + "END_FORGE_META -->\n" + first.read_text())
        index.write_text(rest.replace("END_MANIFEST", "".join(f"{name}\n" for name in more) + "END_MANIFEST")
                         + "\n| Section | Depends on |\n| --- | --- |\n"
                         + "".join(f"| {name} | {before} |\n" for before, name in zip(["none", *names], names)))
        for name in more:
            (unit / "sections" / f"{name}.md").write_text(first.read_text().replace(SECTION, name))
    declare_test_command(unit, *CHECK)
    commit(repo, "plan")
    return unit


def edit(repo: Path, auth: str) -> None:
    for path, text in (("src/auth.py", auth), ("tests/test_auth.py", "def test_sign_in():\n    assert True\n")):
        (repo / path).parent.mkdir(exist_ok=True)
        (repo / path).write_text(text)


def record(runtime, repo: Path, unit: Path, section: str = SECTION, auth: str = "def sign_in():\n    return True\n",
           review: str = "pass", *journeys: dict) -> None:
    """A red capture, the edit, each journey's capture, then the green, which the section receipt keeps, and the
    section record."""
    capture(runtime, repo, unit, 1, "--section", section)
    run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", section, "--stage", "red",
        "--command", "pytest tests/test_auth.py", "--result", "1 failed")
    edit(repo, auth)
    for journey in journeys:
        seed_red(unit, section, journey["argv"])
        code, result = run(runtime, "implement-verify", "--planning-dir", str(unit), "--target-dir", str(repo),
                           "--section", section, "--journey", journey["id"], "--", *journey["argv"])
        assert code == 0, result
    green = capture(runtime, repo, unit, 0, "--section", section)
    section_record(runtime, repo, unit, green["receipt_path"], section, review)


def section_record(runtime, repo: Path, unit: Path, receipt: str, section: str = SECTION, review: str = "pass") -> None:
    code, result = run(runtime, "implement-record-section", "--sections-dir", str(unit / "sections"),
                       "--target-dir", str(repo), "--section", section, "--review-status", review, "--flight", "off",
                       "--verification-receipt", receipt)
    assert code == 0, result


def finish(runtime, repo: Path, unit: Path, rulings: str = RULINGS) -> None:
    capture(runtime, repo, unit, 0)
    run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", SECTION, "--stage", "review",
        "--notes", rulings)
    commit(repo, "auth")


def build_auth(runtime, repo: Path, project: Path) -> Path:
    """Unit 01's one-section plan built to its rulings."""
    unit = plan_auth(repo, project)
    record(runtime, repo, unit)
    finish(runtime, repo, unit)
    return unit


def tree(repo: Path) -> dict[str, bytes]:
    return {str(path.relative_to(repo)): path.read_bytes() for path in sorted(repo.rglob("*"))
            if path.is_file() and ".git" not in path.relative_to(repo).parts}


def ledger(runtime, project: Path) -> tuple[dict, dict[str, dict]]:
    code, payload = run(runtime, "status", "--path", str(project))
    assert code == 0 and payload["mode"] == "project", payload
    return payload, {row["id"]: row for row in payload["ledger"]["requirements"]}


def test_status_reads_each_requirement_of_a_project(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    build_auth(runtime, repo, project)
    before = tree(repo)
    payload, rows = ledger(runtime, project)
    assert tree(repo) == before, "status only reads"

    assert [row["id"] for row in payload["ledger"]["requirements"]] == ["REQ-001", "REQ-002"]
    auth = rows["REQ-001"]
    assert (auth["unit"], auth["state"]) == (AUTH, "verified") and "stale_files" not in auth
    [entry] = auth["sections"]
    assert (entry["section"], entry["status"], entry["state"]) == (SECTION, "recorded", "verified")
    assert entry["recorded_at"] and entry["receipt"]["source"] == "captured"
    assert entry["receipt"]["outcome"] == "passed" and entry["receipt"]["command"] == list(CHECK)
    assert entry["receipt"]["run_id"] and entry["receipt"]["completed_at"]
    assert rows["REQ-002"] == {"id": "REQ-002", "unit": BILLING, "state": "unplanned", "sections": []}

    units = {unit["unit"]: unit for unit in payload["ledger"]["units"]}
    assert units[AUTH]["state"] == "done" and units[AUTH]["requirements"] == ["REQ-001"]
    assert units[AUTH]["commands"]["status"][-2:] == ["--path", str(project / AUTH)]
    assert "reverify" not in units[AUTH]["commands"]
    assert units[BILLING] == {"unit": BILLING, "state": "unplanned", "requirements": ["REQ-002"], "depends_on": [AUTH],
                              "commands": {}, "plan_command": f"/nicodeen:plan {BILLING}/spec.md"}
    assert payload["ledger"]["summary"] == {"verified": 1, "unplanned": 1}
    assert payload["ledger"]["findings"] == []
    assert payload["next_action"] == f"plan unit {BILLING}: /nicodeen:plan {BILLING}/spec.md"
    assert "next_command" not in payload
    assert runtime.agent_view.agent_view(payload) == payload


@pytest.mark.skipif(shutil.which("env") is None, reason="needs env")
def test_a_check_that_sets_a_variable_proves_its_unit_through_env(tmp_path):
    """A session that nobody watches cannot set one in its shell, where a host asks first."""
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    write_test_command(unit, shlex.join(["NICODEEN_TEST_EXIT=0", "CI=a b", *CHECK]))
    record(runtime, repo, unit)
    verify = ("implement-verify", "--planning-dir", str(unit), "--target-dir", str(repo), "--")
    for other in (["env", "NICODEEN_TEST_EXIT=0", *CHECK], ["env", "CI=a b", "NICODEEN_TEST_EXIT=0", *CHECK], ["env", *CHECK]):
        assert "must run the declared test_command" in run(runtime, *verify, *other)[1]["error"]
    assert run(runtime, *verify, "env", "NICODEEN_TEST_EXIT=0", "CI=a b", *CHECK)[0] == 0
    run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", SECTION, "--stage", "review", "--notes", RULINGS)
    commit(repo, "auth")
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"


def test_ledger_lists_unowned_uncovered_and_untracked_requirements(tmp_path):
    runtime = forge()
    units = ((AUTH, "REQ-001, REQ-004", "none", "src/auth.py"), (BILLING, "REQ-002", AUTH, "src/billing.py"))
    source = SOURCE + "REQ-003: Export invoices.\nREQ-004: Lock accounts.\n"
    repo, project = project_repo(tmp_path, units, source)
    build_auth(runtime, repo, project)
    (project / BILLING / "status.json").write_text(json.dumps({"version": 1, "mode": "state-first"}))
    payload, rows = ledger(runtime, project)

    assert [row["id"] for row in payload["ledger"]["requirements"]] == ["REQ-001", "REQ-004", "REQ-002", "REQ-003"]
    assert rows["REQ-004"] == {"id": "REQ-004", "unit": AUTH, "state": "uncovered", "sections": []}
    assert rows["REQ-002"]["state"] == "untracked"
    assert rows["REQ-003"] == {"id": "REQ-003", "unit": None, "state": "unowned", "sections": []}
    assert {unit["unit"]: unit["state"] for unit in payload["ledger"]["units"]} == {AUTH: "done", BILLING: "untracked"}
    [finding] = payload["ledger"]["findings"]
    assert finding["code"] == "unowned-source-requirements" and "REQ-003" in finding["message"]
    assert payload["next_action"].startswith("repair the project manifest: ")
    assert " lint-project-manifest --planning-dir " in payload["next_command"]


def test_edited_evidence_turns_its_requirement_stale(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    build_auth(runtime, repo, project)
    (repo / "source.py").write_text("value = 2\n")
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"

    (repo / "src/auth.py").write_text("def sign_in():\n    return False\n")
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "stale" and rows["REQ-001"]["stale_files"] == ["src/auth.py"]
    assert rows["REQ-001"]["sections"][0]["stale_files"] == ["src/auth.py"]
    reverify = payload["ledger"]["units"][0]["commands"]["reverify"]
    assert reverify[2:] == ["project-reverify", "--planning-dir", str(project), "--unit", AUTH]
    assert payload["next_action"] == f"re-verify {AUTH}: files its evidence hashed changed (src/auth.py)"
    assert payload["next_command"] == runtime.wording.shell_command(reverify)

    (repo / "tests/test_auth.py").unlink()
    assert ledger(runtime, project)[1]["REQ-001"]["stale_files"] == ["src/auth.py", "tests/test_auth.py"]


def test_changed_contract_reads_invalid_and_unbound_records_unchecked(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    section = unit / "sections" / f"{SECTION}.md"
    original = section.read_text()
    section.write_text(original + "\nREQ-001 also trims tabs.\n")
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "invalid" and rows["REQ-001"]["sections"][0]["status"] == "invalid"
    assert payload["next_action"] == f"record {AUTH}'s {SECTION} again: its record no longer validates"
    code, result = reverify(runtime, project, "--section", SECTION)
    assert code == 1 and result["error"] == (f"{SECTION}'s record no longer validates: record it again. Only valid "
                                             f"section records re-verify; {AUTH}'s recorded sections: none.")

    section.write_text(original)
    saved = json.loads((project / STATE).read_text())
    del saved["completed_sections"][SECTION]["input_snapshot"]
    (project / STATE).write_text(json.dumps(saved))
    (repo / "src/auth.py").write_text("changed = True\n")
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "unchecked" and "stale_files" not in rows["REQ-001"]
    assert payload["next_action"] == f"plan unit {BILLING}: /nicodeen:plan {BILLING}/spec.md"  # It never blocks.


def test_a_finished_project_names_evidence_that_hashed_no_files(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path, UNITS[:1], "# Requirements\n\nREQ-001: Sign users in.\n")
    build_auth(runtime, repo, project)
    assert ledger(runtime, project)[0]["next_action"] == (
        "project complete: every unit is done and no recorded evidence changed")
    saved = json.loads((project / STATE).read_text())
    for code in (None, [], {}):  # The last for a section that owned and named no file.
        saved["completed_sections"][SECTION]["input_snapshot"]["code"] = code
        (project / STATE).write_text(json.dumps(saved))
        payload, rows = ledger(runtime, project)
        assert rows["REQ-001"]["state"] == "unchecked" and "next_command" not in payload
    assert payload["next_action"] == (f"project complete: every unit is done; {AUTH}'s {SECTION} hashed no files, so "
                                      "the ledger cannot see that evidence change: record it again with --file for "
                                      "each file it rests on")


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="needs a named pipe")
def test_unobservable_evidence_reads_stale_with_its_error(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    build_auth(runtime, repo, project)
    (repo / "src/auth.py").unlink()
    os.mkfifo(repo / "src/auth.py")
    payload, rows = ledger(runtime, project)
    entry = rows["REQ-001"]
    assert entry["state"] == "stale"
    assert "not a regular file: src/auth.py" in entry["sections"][0]["error"]
    assert "reverify" not in payload["ledger"]["units"][0]["commands"]  # No rerun can hash it.
    repair = f"repair what {AUTH}'s {SECTION} cannot read or write: "
    assert payload["next_action"].startswith(repair)
    assert payload["next_command"] == runtime.wording.shell_command(payload["ledger"]["units"][0]["commands"]["status"])
    code, result = reverify(runtime, project)
    assert code == 1 and result["error"].startswith(f"Nothing can re-verify {AUTH}: {repair}")
    code, result = reverify(runtime, project, "--section", SECTION)
    assert code == 1 and result["error"].startswith(f"{SECTION} cannot be re-verified, so nothing ran: ")


def test_pretty_ledger_prints_a_line_per_unit_and_requirement(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    build_auth(runtime, repo, project)
    (repo / "src/auth.py").write_text("changed = True\n")
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        assert runtime.entrypoint.main(["status", "--path", str(project), "--pretty"]) == 0
    lines = buffer.getvalue().splitlines()
    assert lines[0] == f"Project ledger · {project}"
    assert f"Unit {AUTH} · done · REQ-001" in lines and f"Unit {BILLING} · unplanned · REQ-002 · after {AUTH}" in lines
    assert f"REQ-001 · {AUTH} · stale · changed: src/auth.py" in lines and f"REQ-002 · {BILLING} · unplanned" in lines
    assert f"Next action: re-verify {AUTH}: files its evidence hashed changed (src/auth.py)" in lines

    buffer = io.StringIO()
    with redirect_stdout(buffer):
        assert runtime.entrypoint.main(["project-reverify", "--planning-dir", str(project), "--unit", AUTH,
                                        "--pretty"]) == 1
    lines = buffer.getvalue().splitlines()
    assert lines[:3] == [f"Project re-verification · {AUTH} · approval needed",
                         f"{SECTION} · stale: src/auth.py · in {repo}",
                         f"  {runtime.wording.pretty_command(list(CHECK))}"]
    assert lines[3].startswith("Checks digest: ") and lines[-1].startswith("Next command: ")
    assert lines[4] == "Approval: Recorded checks never run unseen: check what these run, then run next_command."


def test_a_project_folder_holding_a_plan_still_reruns_its_units(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    build_auth(runtime, repo, project)
    (project / "zagrosi_plan_config.json").write_text("{}")  # Status now reads the plan here, not the ledger.
    (repo / "src/auth.py").write_text("changed = True\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    code, result = approve(runtime, project)
    assert code == 0 and [(row["id"], row["state"]) for row in result["requirements"]] == [("REQ-001", "verified")]
    code, idle = reverify(runtime, project)
    assert code == 0 and idle["sections"] == [] and idle["next_action"].startswith("nothing to re-verify: ")


def test_plan_directories_keep_their_status(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    code, payload = run(runtime, "status", "--path", str(unit))
    assert code == 0 and "ledger" not in payload and payload.get("mode") is None


def test_unit_states_follow_their_records(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    (project / BILLING / "spec.md").unlink()
    unit = plan_auth(repo, project, SECOND)
    payload, rows = ledger(runtime, project)
    assert [unit["state"] for unit in payload["ledger"]["units"]] == ["planning", "missing"]
    assert (rows["REQ-001"]["state"], rows["REQ-002"]["state"]) == ("planning", "unplanned")
    assert payload["next_action"] == f"continue unit {AUTH} (planning) as its status directs"

    record(runtime, repo, unit)
    payload, rows = ledger(runtime, project)
    assert payload["ledger"]["units"][0]["state"] == "building"
    assert [(entry["status"], entry["state"]) for entry in rows["REQ-001"]["sections"]] == [
        ("recorded", "verified"), ("unrecorded", "in-progress")]
    assert rows["REQ-001"]["state"] == "in-progress"

    record(runtime, repo, unit, SECOND, "def sign_in():\n    return 1\n")
    finish(runtime, repo, unit)
    payload, rows = ledger(runtime, project)
    assert payload["ledger"]["units"][0]["state"] == "done"
    assert payload["next_action"] == f"write {BILLING}/spec.md: the project's unit specs are unfinished"

    (unit / "sections/index.md").write_text("<!-- SECTION_MANIFEST\nEND_MANIFEST -->\n")
    payload, rows = ledger(runtime, project)
    [auth, _] = payload["ledger"]["units"]
    assert auth["state"] == "unreadable" and "index.md is invalid" in auth["error"]
    assert rows["REQ-001"] == {"id": "REQ-001", "unit": AUTH, "state": "unreadable", "sections": []}
    assert payload["next_action"].startswith(f"repair unit {AUTH}'s records: ")


def test_a_later_section_of_a_unit_rebaselines_the_files_it_shares(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project, SECOND)
    record(runtime, repo, unit)
    record(runtime, repo, unit, SECOND, "def sign_in():\n    return 1\n")
    finish(runtime, repo, unit)
    rows = ledger(runtime, project)[1]
    assert [entry["state"] for entry in rows["REQ-001"]["sections"]] == ["verified", "verified"]

    (repo / "src/auth.py").write_text("changed = True\n")
    rows = ledger(runtime, project)[1]
    assert [entry["stale_files"] for entry in rows["REQ-001"]["sections"]] == [["src/auth.py"], ["src/auth.py"]]

    second = unit / "sections" / f"{SECOND}.md"
    second.write_text(second.read_text() + "\nREQ-001 also trims tabs.\n")
    time.sleep(1)  # Records and receipts save whole seconds; one in the same second as the run counts as before it.
    record(runtime, repo, unit, SECOND, "def sign_in():\n    return 2\n")  # Again, after Finish.
    payload, rows = ledger(runtime, project)
    first, later = rows["REQ-001"]["sections"]
    assert payload["ledger"]["units"][0]["state"] == "finishing"  # Its integration run predates that record.
    assert (first["state"], first["stale_files"], later["state"]) == ("stale", ["src/auth.py"], "verified")
    assert payload["next_action"] == f"continue unit {AUTH} (finishing) as its status directs"
    capture(runtime, repo, unit, 0)
    payload, rows = ledger(runtime, project)
    assert payload["ledger"]["units"][0]["state"] == "done"
    assert [entry["state"] for entry in rows["REQ-001"]["sections"]] == ["verified", "verified"]


def test_a_section_with_journeys_takes_no_later_records_hash(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project, SECOND)
    path = unit / "sections" / f"{SECTION}.md"
    path.write_text(path.read_text() + "\n## Acceptance journeys\n\n```json\n" + json.dumps([JOURNEY]) + "\n```\n")
    commit(repo, "journey")
    record(runtime, repo, unit, SECTION, "def sign_in():\n    return True\n", "pass", JOURNEY)
    record(runtime, repo, unit, SECOND, "def sign_in():\n    return 1\n")
    finish(runtime, repo, unit)
    payload, rows = ledger(runtime, project)
    first, later = rows["REQ-001"]["sections"]
    assert payload["ledger"]["units"][0]["state"] == "done" and later["state"] == "verified"
    assert (first["state"], first["stale_files"]) == ("stale", ["src/auth.py"])  # The suite never ran its journey.
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    code, result = approve(runtime, project)
    assert code == 0 and [entry["section"] for entry in result["sections"]] == [SECTION], result
    assert [check["command"] for check in result["sections"][0]["checks"]] == [list(CHECK), JOURNEY["argv"]]
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"


def test_attested_evidence_takes_no_later_records_hash(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project, SECOND)
    edit(repo, "def sign_in():\n    return True\n")
    code, result = run(runtime, "implement-record-section", "--sections-dir", str(unit / "sections"),
                       "--target-dir", str(repo), "--section", SECTION, "--review-status", "pass", "--flight", "off",
                       "--verification-outcome", "passed", "--verification-source", "attestation",
                       "--verification", "pytest tests/test_auth.py", *MANUAL_WAIVER)
    assert code == 0, result
    time.sleep(1)  # Evidence given by hand saves whole seconds; a run proves it once its second is over.
    record(runtime, repo, unit, SECOND, "def sign_in():\n    return 1\n")
    finish(runtime, repo, unit)
    payload, rows = ledger(runtime, project)
    first, later = rows["REQ-001"]["sections"]
    assert payload["ledger"]["units"][0]["state"] == "done" and later["state"] == "verified"
    assert (first["state"], first["stale_files"]) == ("stale", ["src/auth.py"])  # No suite re-attests it.
    code, result = reverify(runtime, project)
    assert code == 1 and [(entry["section"], entry["outcome"]) for entry in result["sections"]] == [(SECTION, "manual")]


def test_hand_given_integration_evidence_moves_no_baseline():
    ledger_module = forge().ledger
    started = datetime.fromisoformat("2026-12-18T12:00:05+00:00")
    record = {"verification_result": {"finished_at": "2026-12-18T12:00:01+00:00"},
              "input_snapshot": {"target_dir": "/repo", "code": {"src/auth.py": "sha256:1"}},
              "completed_at": "2026-12-18T12:00:01+00:00"}
    for captured, expected in ((True, {("/repo", "src/auth.py")}), (False, set())):
        integration = forge().unit_evidence._Integration(started, ("source", "contract"), captured)
        assert set(forge().unit_evidence._baselines({SECTION: record}, [SECTION], integration)) == expected


def test_a_unit_finishes_on_the_suite_run_its_last_capture_shared(tmp_path):
    """The lean route captures its last green with --integration, then reviews and records it; Finish reuses that run."""
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    capture(runtime, repo, unit, 1, "--section", SECTION)
    run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", SECTION, "--stage", "red",
        "--command", "pytest tests/test_auth.py", "--result", "1 failed")
    edit(repo, "def sign_in():\n    return True\n")
    green = capture(runtime, repo, unit, 0, "--section", SECTION, "--integration")
    time.sleep(1)  # The review takes time: the record is saved after the run it cites.
    section_record(runtime, repo, unit, green["receipt_path"])
    run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", SECTION, "--stage", "review",
        "--notes", RULINGS)
    commit(repo, "auth")
    payload, rows = ledger(runtime, project)
    assert payload["ledger"]["units"][0]["state"] == "done" and rows["REQ-001"]["state"] == "verified"
    assert payload["next_action"] == f"plan unit {BILLING}: /nicodeen:plan {BILLING}/spec.md"

    time.sleep(1)  # A recapture that changes no file, as a journey's rewrites the section receipt, leaves it done.
    section_record(runtime, repo, unit, capture(runtime, repo, unit, 0, "--section", SECTION)["receipt_path"])
    assert ledger(runtime, project)[0]["ledger"]["units"][0]["state"] == "done"


def test_a_suite_run_after_an_edit_leaves_the_evidence_stale(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    (repo / "src/auth.py").write_text("changed = True\n")
    capture(runtime, repo, unit, 0)  # The unit's own status asks for it; the section's own checks never ran.
    payload, rows = ledger(runtime, project)
    assert payload["ledger"]["units"][0]["state"] == "done"
    assert (rows["REQ-001"]["state"], rows["REQ-001"]["stale_files"]) == ("stale", ["src/auth.py"])
    assert payload["next_action"] == f"re-verify {AUTH}: files its evidence hashed changed (src/auth.py)"


def test_a_folder_a_later_section_edits_reads_stale_until_re_verified(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project, SECOND)
    first = unit / "sections" / f"{SECTION}.md"
    first.write_text(first.read_text().replace("src/auth.py\n", "src\n", 1))  # It owns the folder its successor edits.
    commit(repo, "own src")
    record(runtime, repo, unit)
    record(runtime, repo, unit, SECOND, "def sign_in():\n    return 1\n")
    finish(runtime, repo, unit)
    payload, rows = ledger(runtime, project)
    earlier, later = rows["REQ-001"]["sections"]
    assert payload["ledger"]["units"][0]["state"] == "done"  # No record hashed the folder after the edit inside it.
    assert (earlier["state"], earlier["stale_files"], later["state"]) == ("stale", ["src"], "verified")
    assert payload["next_action"] == f"re-verify {AUTH}: files its evidence hashed changed (src)"
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    code, result = approve(runtime, project)
    assert code == 0 and [entry["section"] for entry in result["sections"]] == [SECTION]
    payload, rows = ledger(runtime, project)
    assert [entry["state"] for entry in rows["REQ-001"]["sections"]] == ["verified", "verified"]
    assert payload["next_action"] == f"plan unit {BILLING}: /nicodeen:plan {BILLING}/spec.md"


def test_a_building_unit_redoes_records_first_and_records_lapsed_behind_a_pending_section_wait(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project, SECOND)
    record(runtime, repo, unit)
    record(runtime, repo, unit, SECOND, "def sign_in():\n    return 1\n")
    finish(runtime, repo, unit)
    second = unit / "sections" / f"{SECOND}.md"
    second.write_text(second.read_text() + "\nREQ-001 also trims tabs.\n")
    payload, rows = ledger(runtime, project)
    first, later = rows["REQ-001"]["sections"]
    assert (first["state"], first["stale_files"]) == ("stale", ["src/auth.py"])  # Its later record no longer counts.
    assert later["status"] == "invalid" and "waiting_on" not in later and rows["REQ-001"]["state"] == "invalid"
    assert payload["ledger"]["units"][0]["state"] == "building"  # Its own Finish answers for changed evidence.
    assert payload["next_action"] == f"record {AUTH}'s {SECOND} again: its record no longer validates"

    second.write_text(second.read_text().replace("\nREQ-001 also trims tabs.\n", ""))
    saved = json.loads((project / STATE).read_text())
    saved["pending_sections"] = {SECTION: saved["completed_sections"][SECTION]}  # Its record again, interrupted.
    (project / STATE).write_text(json.dumps(saved))
    payload, rows = ledger(runtime, project)
    first, later = rows["REQ-001"]["sections"]
    assert first["status"] == "pending"
    assert (later["status"], later["state"], later["waiting_on"]) == ("invalid", "in-progress", [SECTION])
    assert rows["REQ-001"]["state"] == "pending"
    assert payload["next_action"] == f"continue unit {AUTH} (building) as its status directs"


@pytest.mark.parametrize("outcome", ["blocked", "disputed"])
def test_unproven_sections_ask_for_the_users_ruling(tmp_path, outcome):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project, SECOND)
    record(runtime, repo, unit)
    code, result = run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", SECOND, "--stage", outcome,
                       "--reason", "Sessions need a store the brief does not name.", "--requirement", "REQ-001")
    assert code == 0, result
    payload, rows = ledger(runtime, project)
    later = rows["REQ-001"]["sections"][1]
    assert (later["status"], later["state"], rows["REQ-001"]["state"]) == (outcome, "blocked", "blocked")
    assert payload["next_action"] == f"ask the user to rule on {AUTH}'s blocked or disputed {SECOND}"
    assert payload["next_command"] == runtime.wording.shell_command(payload["ledger"]["units"][0]["commands"]["status"])


def test_a_ruling_outranks_a_record_that_lapsed(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    path = unit / "sections" / f"{SECTION}.md"
    path.write_text(path.read_text() + "\nREQ-001 also trims tabs.\n")
    assert ledger(runtime, project)[1]["REQ-001"]["sections"][0]["status"] == "invalid"
    code, result = run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", SECTION, "--stage",
                       "blocked", "--reason", "Tabs need a rule the brief does not give.", "--requirement", "REQ-001")
    assert code == 0, result
    payload, rows = ledger(runtime, project)
    entry = rows["REQ-001"]["sections"][0]
    assert (entry["status"], entry["state"], rows["REQ-001"]["state"]) == ("blocked", "blocked", "blocked")
    assert payload["next_action"] == f"ask the user to rule on {AUTH}'s blocked or disputed {SECTION}"


def test_deferred_reviews_keep_a_unit_finishing_until_rulings_declare_them(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project, SECOND)
    record(runtime, repo, unit, review="deferred")
    record(runtime, repo, unit, SECOND, "def sign_in():\n    return 1\n", "deferred")
    finish(runtime, repo, unit)
    payload = ledger(runtime, project)[0]
    assert payload["ledger"]["units"][0]["state"] == "finishing"
    assert payload["next_action"] == f"continue unit {AUTH} (finishing) as its status directs"

    run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", SECTION, "--stage", "review",
        "--notes", f"Whole-change rulings: test-model: Reviewed: {SECTION}, {SECOND}. No findings.")
    assert ledger(runtime, project)[0]["ledger"]["units"][0]["state"] == "done"

    progress = unit / "implementation/nicodeen-progress.json"
    progress.write_text("{")
    [auth, _] = ledger(runtime, project)[0]["ledger"]["units"]
    assert auth["state"] == "unreadable" and str(progress) in auth["error"]


@pytest.mark.parametrize("name, damage, cause", [
    ("zagrosi_plan_config.json", lambda path: path.write_text("{"), "is not valid JSON"),
    ("zagrosi_plan_config.json", lambda path: path.write_text("[]"), "Planning configuration must be an object"),
    ("zagrosi_plan_config.json", lambda path: path.unlink() or link_to_itself(path), None),
    pytest.param("spec.md", None, "Permission denied", marks=BOUND_BY_PERMISSIONS),
], ids=["cut-settings", "settings-no-object", "looping-settings", "closed-spec"])
def test_a_unit_whose_contract_cannot_be_read_is_unreadable(tmp_path, name, damage, cause):
    """Not a contract that changed, which would ask to record its sections again."""
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    (unit / "zagrosi_plan_config.json").write_text(json.dumps({"review_mode": "agent_review"}))
    record(runtime, repo, unit)
    finish(runtime, repo, unit)
    path = unit / name
    if damage:
        damage(path)
    cause = cause or cause_of(path)
    with unreadable(*[path] * (damage is None)):
        [auth, _] = ledger(runtime, project)[0]["ledger"]["units"]
    assert auth["state"] == "unreadable" and cause in auth["error"], auth
    assert str(path) in auth["error"].replace("\\\\", "\\"), auth


@pytest.mark.parametrize("disputed", [False, True])
@pytest.mark.parametrize("damage", ["loop", pytest.param("closed", marks=BOUND_BY_PERMISSIONS)])
def test_a_unit_whose_linked_contract_cannot_be_read_says_to_restore_it(tmp_path, damage, disputed):
    """Recording its section again would read the same file; only restoring it helps. Restored unchanged, its record
    holds again and outranks a dispute raised meanwhile, so restoring comes before the user's ruling."""
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    limits = unit / "docs/limits.md"
    limits.parent.mkdir()
    limits.write_text("# Limits\n\nAuth stays short.\n")
    section = unit / "sections" / f"{SECTION}.md"
    section.write_text(f"{section.read_text()}\nKeep [the limits](../docs/limits.md).\n")
    record(runtime, repo, unit)
    finish(runtime, repo, unit)
    if damage == "loop":
        limits.unlink()
        link_to_itself(limits)
    with unreadable(*[limits.parent] * (damage == "closed")):
        cause = cause_of(limits)
        if disputed:
            code, result = run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", SECTION,
                               "--stage", "disputed", "--reason", "The limits cannot be read.", "--requirement",
                               "REQ-001")
            assert code == 0, result
        action = ledger(runtime, project)[0]["next_action"]
        code, result = run(runtime, "project-reverify", "--planning-dir", str(project), "--unit", AUTH, "--section",
                           SECTION)
    restore = f"repair what {AUTH}'s {SECTION} cannot read or write: "
    assert action.startswith(restore) and cause in action, action
    assert str(limits) in action.replace("\\\\", "\\"), action
    assert code == 1 and result["error"].startswith(restore) and cause in result["error"], result


@pytest.mark.parametrize("command", ["status --path", "project-reverify --unit auth --planning-dir",
                                     "lint-project-manifest --planning-dir", "project-create-dirs --planning-dir"])
def test_project_commands_name_a_manifest_they_cannot_look_up(tmp_path, command):
    """Not a project without one."""
    runtime = forge()
    project = project_repo(tmp_path)[1]
    manifest = project / "project-manifest.md"
    manifest.unlink()
    link_to_itself(manifest)
    code, payload = run(runtime, *command.split(), str(project))
    assert code == 1 and cause_of(manifest) in payload["error"], payload
    assert str(manifest) in payload["error"].replace("\\\\", "\\"), payload


def test_direct_and_state_first_units_lead_until_their_final_suite_passed(tmp_path):
    runtime = forge()
    units = ((AUTH, "REQ-001, REQ-004", "none", "src/auth.py"), (BILLING, "REQ-002", AUTH, "src/billing.py"))
    repo, project = project_repo(tmp_path, units, SOURCE + "REQ-004: Lock accounts.\n")
    build_auth(runtime, repo, project)
    status = project / BILLING / "status.json"
    status.write_text(json.dumps({"version": 1, "mode": "state-first"}))
    payload = ledger(runtime, project)[0]
    assert payload["ledger"]["units"][1]["finished"] is False
    assert payload["next_action"] == f"continue unit {BILLING} (untracked) as its status directs"

    final = {"source": "captured", "outcome": "passed"}
    status.write_text(json.dumps({"version": 1, "mode": "direct", "final": final}))
    assert ledger(runtime, project)[0]["ledger"]["units"][1]["finished"] is False  # Direct needs its review too.
    status.write_text(json.dumps({"version": 1, "mode": "state-first", "final": final}))
    payload = ledger(runtime, project)[0]
    assert payload["ledger"]["units"][1]["finished"] is True
    assert payload["next_action"] == f"cover REQ-004 in {AUTH}'s plan: no section names it"
    status.write_text(json.dumps({"version": 1, "mode": "state-first", "final": final,
                                  "sections": {"section-02-tax": {"state": "pending"}}}))
    payload = ledger(runtime, project)[0]
    assert payload["ledger"]["units"][1]["finished"] is False  # A section planned after its final suite ran.
    assert payload["next_action"] == f"continue unit {BILLING} (untracked) as its status directs"
    done = {"state": "done", "completed_at": "2026-12-18T11:00:00+00:00"}
    status.write_text(json.dumps({"version": 1, "mode": "state-first", "sections": {"section-02-tax": done},
                                  "final": {**final, "at": "2026-12-18T10:00:00+00:00"}}))
    assert ledger(runtime, project)[0]["ledger"]["units"][1]["finished"] is False  # Reopened and done after it ran.
    status.write_text(json.dumps({"version": 1, "mode": "state-first", "sections": {"section-02-tax": done},
                                  "final": {**final, "at": "2026-12-18T11:00:00+00:00"}}))
    assert ledger(runtime, project)[0]["ledger"]["units"][1]["finished"] is False  # The same second tells nothing.
    status.write_text(json.dumps({"version": 1, "mode": "state-first", "sections": {"section-02-tax": done},
                                  "final": {**final, "at": "2026-12-18T11:00:01+00:00"}}))
    assert ledger(runtime, project)[0]["ledger"]["units"][1]["finished"] is True
    unzoned = {**done, "completed_at": "2026-12-18T11:00:00"}
    status.write_text(json.dumps({"version": 1, "mode": "state-first", "sections": {"section-02-tax": unzoned},
                                  "final": {**final, "at": "2026-12-18T12:00:00+00:00"}}))
    assert ledger(runtime, project)[0]["ledger"]["units"][1]["finished"] is False  # No order to trust.
    for started, finished in (("2026-12-18T11:00:00.900000+00:00", False), ("2026-12-18T11:00:01+00:00", True)):
        status.write_text(json.dumps({"version": 1, "mode": "state-first", "sections": {"section-02-tax": done},
                                      "final": {**final, "at": "2026-12-18T11:00:09+00:00", "started_at": started}}))
        assert ledger(runtime, project)[0]["ledger"]["units"][1]["finished"] is finished, started

    manifest = project / "project-manifest.md"
    manifest.write_text(manifest.read_text().replace("REQ-001, REQ-004", "REQ-001"))
    (project / "requirements.md").write_text(SOURCE)
    payload = ledger(runtime, project)[0]
    assert payload["next_action"] == (f"project complete: every other unit is done and {BILLING} passed its own final "
                                      "suite; Direct and state-first records prove the tree, not each requirement")
    assert "next_command" not in payload  # A finished project asks for nothing more.


def test_an_active_debug_case_leads_without_the_ledgers_command(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    build_auth(runtime, repo, project)
    (repo / "src/auth.py").write_text("changed = True\n")
    assert "next_command" in ledger(runtime, project)[0]
    code, result = run(runtime, "debug-record", "--planning-dir", str(project), "--target-dir", str(repo),
                       "--symptom", "Sign-in fails", "--", sys.executable, "-c", "raise SystemExit(3)")
    assert code == 0 and result["debug"]["state"] == "investigating", result
    payload = ledger(runtime, project)[0]
    assert payload["next_action"] == payload["debug"]["next_action"] and "next_command" not in payload
    assert payload["ledger"]["requirements"][0]["state"] == "stale"
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    code, result = approve(runtime, project)
    assert code == 0 and result["requirements"][0]["state"] == "verified"
    assert result["next_action"] == payload["debug"]["next_action"] and "next_command" not in result
    (repo / "src/auth.py").write_text("changed = 2\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "1")
    code, result = approve(runtime, project)  # A failing rerun gives the step status gives too.
    assert code == 1 and result["next_action"] == payload["debug"]["next_action"] and "next_command" not in result
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    assert approve(runtime, project)[0] == 0
    (repo / "src/auth.py").write_text("changed = 3\n")
    code, result = run(runtime, "debug-record", "--planning-dir", str(project), "--target-dir", str(repo),
                       "--escalation", "The user narrows the failure first", "--route", "user")
    assert code == 0 and result["debug"]["state"] == "awaiting_user", result
    payload = ledger(runtime, project)[0]  # A case that is not investigating leaves the ledger's step in place.
    assert payload["next_action"] == f"re-verify {AUTH}: files its evidence hashed changed (src/auth.py)"
    assert "next_command" in payload and payload["debug"]["state"] == "awaiting_user"



def test_an_unreadable_session_asks_for_its_repair(tmp_path):
    runtime = forge()
    project = project_repo(tmp_path)[1]
    (project / ".zagrosi-project").mkdir()
    (project / ".zagrosi-project/session.json").write_text("[]")
    payload = ledger(runtime, project)[0]
    assert payload["next_action"].startswith("repair the project session: ")
    assert [item["code"] for item in payload["ledger"]["findings"]] == ["invalid-project-session"]


def test_requirements_no_unit_owns_keep_a_project_open(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path, ((AUTH, "REQ-001", "none", "src/auth.py"),), "REQ-001: Sign users in.\n")
    manifest = project / "project-manifest.md"
    manifest.write_text(manifest.read_text().split("| Split |")[0])  # A manifest saved before split tables.
    commit(repo, "legacy manifest")
    build_auth(runtime, repo, project)
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "unowned" and payload["ledger"]["findings"] == []
    assert payload["next_action"] == ("give REQ-001 an owning unit in the project manifest's split table: no unit "
                                      "owns it") and "next_command" not in payload

def test_hooks_read_the_ledger_only_where_they_show_its_action(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    build_auth(runtime, repo, project)
    quiet = runtime.status.status_payload(str(project), check_fresh=False)
    assert quiet["mode"] == "project" and "ledger" not in quiet
    assert runtime.resume_brief.scope_line(runtime.resume_brief.run_view(project, check_fresh=False)) is None
    view = runtime.resume_brief.run_view(project)
    assert view["mode"] == "project" and view["section"] is None
    assert f"- Next action: plan unit {BILLING}: /nicodeen:plan {BILLING}/spec.md" in runtime.resume_brief.brief_text(view)


def test_manifest_lint_keeps_its_finding_order(tmp_path):
    runtime = forge()
    units = ((AUTH, "REQ-001", "99-gone", "src/auth.py"), (BILLING, "REQ-002", AUTH, "src/billing.py"))
    project = project_repo(tmp_path, units)[1]
    manifest = project / "project-manifest.md"
    manifest.write_text(manifest.read_text() + "\n" + "Context words. " * 200 + "\n")
    result = run(runtime, "lint-project-manifest", "--planning-dir", str(project))[1]
    codes = [finding["code"] for finding in result["findings"]]
    assert codes.index("project-manifest-too-large") < codes.index("unknown-split-dependency")
    payload = ledger(runtime, project)[0]
    assert [finding["code"] for finding in payload["ledger"]["findings"]] == [
        "project-manifest-too-large", "unknown-split-dependency"]
    assert payload["next_action"] == f"repair the project manifest: {AUTH} depends on unknown split(s): 99-gone."


def reverify(runtime, project: Path, *args: str) -> tuple[int, dict]:
    return run(runtime, "project-reverify", "--planning-dir", str(project), "--unit", AUTH, *args)


def approve(runtime, project: Path, *args: str) -> tuple[int, dict]:
    """List the checks, then run them with the listing's approval."""
    code, listing = reverify(runtime, project, *args)
    assert code == 1 and listing["error_code"] == "reverify-approval-needed", listing
    return reverify(runtime, project, *args, "--approve", listing["checks_sha256"])


def reruns(unit: Path) -> list[str]:
    """The re-verification records a unit keeps."""
    return sorted(path.name for path in (unit / "implementation/verification/ledger").glob("*.json"))


def kept(unit: Path) -> dict[str, bytes]:
    """Every receipt and record but re-verification's own, which it never writes."""
    root = unit / "implementation"
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in sorted(root.rglob("*.json"))
            if "ledger" not in path.relative_to(root).parts}


def test_reverify_lists_recorded_checks_then_reruns_them_on_approval(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    code, idle = reverify(runtime, project)
    assert code == 0 and idle["success"] and idle["sections"] == []
    assert idle["next_action"] == (f"nothing to re-verify: no section of {AUTH} is failing or stale; next, plan unit "
                                   f"{BILLING}: /nicodeen:plan {BILLING}/spec.md")
    assert "next_command" not in idle

    (repo / "src/auth.py").write_text("changed = True\n")
    before = kept(unit)
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    monkeypatch.setenv("LEDGER_EDIT", "src/auth.py")
    code, listing = reverify(runtime, project)
    assert (repo / "src/auth.py").read_text() == "changed = True\n", "a listing runs nothing"
    monkeypatch.delenv("LEDGER_EDIT")
    assert code == 1 and listing["error_code"] == "reverify-approval-needed"
    [listed] = listing["runs"]
    assert (listed["section"], listed["target_dir"], listed["checks"]) == (SECTION, str(repo), [list(CHECK)])
    approval = runtime.command_args.command("project-reverify", "--planning-dir", str(project), "--unit", AUTH,
                                            "--timeout", "540", "--approve", listing["checks_sha256"])
    assert listing["next_command"] == runtime.wording.shell_command(approval)
    assert listing["reasons"] == {SECTION: {"state": "stale", "stale_files": ["src/auth.py"]}}
    assert not (unit / "implementation/verification/ledger").exists()

    code, result = reverify(runtime, project, "--approve", listing["checks_sha256"].upper())  # Hex reads either case.
    assert code == 0 and result["success"], result
    [section] = result["sections"]
    assert section["outcome"] == "passed" and [check["command"] for check in section["checks"]] == [list(CHECK)]
    assert section["record_path"] == str(unit / f"implementation/verification/ledger/{SECTION}.json")
    assert [(row["id"], row["state"]) for row in result["requirements"]] == [("REQ-001", "verified")]
    assert kept(unit) == before, "re-verification writes no section receipt or completion record"
    assert reruns(unit) == [f"{SECTION}.json"]
    def untracked(*rules: str) -> list[str]:
        return [name for name in git(repo, "ls-files", "--others", *rules, "--", "project").splitlines()
                if "/verification/ledger/" in name]

    assert untracked() and not untracked("--exclude-standard"), "other units' snapshots never read them"
    rows = ledger(runtime, project)[1]
    assert rows["REQ-001"]["state"] == "verified"
    assert rows["REQ-001"]["sections"][0]["reverification"]["outcome"] == "passed"

    (repo / "src/auth.py").write_text("changed = 2\n")
    assert ledger(runtime, project)[1]["REQ-001"]["stale_files"] == ["src/auth.py"]


def test_a_failing_rerun_reads_failing_until_a_rerun_passes(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    (repo / "src/auth.py").write_text("changed = True\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "1")
    code, result = approve(runtime, project)
    failed = (f"find why the re-verification of {AUTH}'s {SECTION} failed with the Debug skill in {project / AUTH}, fix "
              "it, then rerun project-reverify")
    assert code == 1 and result["sections"][0]["outcome"] == "failed" and result["next_action"] == failed
    assert result["error"] == f"Re-verification of {AUTH} did not pass: {SECTION} failed."
    listing = runtime.wording.shell_command(runtime.command_args.command("project-reverify", "--planning-dir",
                                                                        str(project), "--unit", AUTH))
    assert result["next_command"] == listing
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "failing" and payload["next_action"] == failed
    assert payload["next_command"] == listing
    reverification = rows["REQ-001"]["sections"][0]["reverification"]
    assert reverification.pop("completed_at") and reverification == {
        "outcome": "failed", "checks": [{"command": list(CHECK), "outcome": "failed", "exit_code": 1}],
        "record": str(unit / f"implementation/verification/ledger/{SECTION}.json")}
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        assert runtime.entrypoint.main(["status", "--path", str(project), "--pretty"]) == 0
    assert f"REQ-001 · {AUTH} · failing · {SECTION} failed (exit 1)" in buffer.getvalue().splitlines()

    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    code, result = approve(runtime, project)
    assert code == 0 and ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"
    assert len(list((unit / "implementation/verification/ledger/history" / SECTION).glob("*.json"))) == 1


def test_a_requirement_shows_each_reason_it_holds(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project, SECOND)
    record(runtime, repo, unit)
    record(runtime, repo, unit, SECOND, "def sign_in():\n    return 1\n")
    finish(runtime, repo, unit)
    (repo / "src/auth.py").write_text("changed = True\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "1")
    assert approve(runtime, project, "--section", SECTION)[0] == 1
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        assert runtime.entrypoint.main(["status", "--path", str(project), "--pretty"]) == 0
    assert (f"REQ-001 · {AUTH} · failing · {SECTION} failed (exit 1) · changed: src/auth.py"
            in buffer.getvalue().splitlines())


def test_reverification_keeps_no_record_when_evidence_or_its_record_moves(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    (repo / "src/auth.py").write_text("changed = True\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    monkeypatch.setenv("LEDGER_EDIT", "src/auth.py")
    code, result = approve(runtime, project)
    [section] = result["sections"]
    assert code == 1 and (section["outcome"], section["changed_files"], section["record_path"]) == (
        "changed", ["src/auth.py"], None)
    assert result["next_action"] == (f"rerun project-reverify once edits stop: files changed while the checks ran "
                                     f"(src/auth.py) for {AUTH}'s {SECTION}; where a check writes those files itself, "
                                     "record its section again instead")
    assert not reruns(unit)
    monkeypatch.delenv("LEDGER_EDIT")

    capture_check = runtime.verification.run_check

    def review_during_the_run(*args, **kwargs):
        result = capture_check(*args, **kwargs)
        saved = json.loads((project / STATE).read_text())
        saved["completed_sections"][SECTION]["notes"] = "Reviewed during the run."
        (project / STATE).write_text(json.dumps(saved))
        return result

    monkeypatch.setattr(runtime.verification, "run_check", review_during_the_run)
    code, result = approve(runtime, project)
    [section] = result["sections"]
    assert code == 1 and (section["outcome"], section["changed_files"], section["record_changed"]) == (
        "changed", [], True)
    assert not reruns(unit)
    monkeypatch.setattr(runtime.verification, "run_check", capture_check)

    listing = reverify(runtime, project)[1]
    saved = json.loads((project / STATE).read_text())
    saved["completed_sections"][SECTION]["notes"] = "Reviewed again."
    (project / STATE).write_text(json.dumps(saved))
    code, refused = reverify(runtime, project, "--approve", listing["checks_sha256"])
    assert code == 1 and refused["error_code"] == "reverify-approval-needed"
    assert refused["error"].startswith("The approved digest does not match these checks: they changed since that listing")
    assert refused["checks_sha256"] != listing["checks_sha256"]
    for value in (listing["checks_sha256"][:12], f"sha256:{listing['checks_sha256']}"):
        code, refused = reverify(runtime, project, "--approve", value)
        assert code == 1 and refused["error"].startswith("--approve takes a listing's checks_sha256, 64 hex digits")
    assert not reruns(unit)


def test_manual_evidence_has_nothing_to_rerun(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    edit(repo, "def sign_in():\n    return True\n")
    code, result = run(runtime, "implement-record-section", "--sections-dir", str(unit / "sections"),
                       "--target-dir", str(repo), "--section", SECTION, "--review-status", "pass", "--flight", "off",
                       "--verification-outcome", "passed", "--verification-source", "attestation",
                       "--verification", "pytest tests/test_auth.py", *MANUAL_WAIVER)
    assert code == 0, result
    (repo / "src/auth.py").write_text("changed = True\n")
    code, result = reverify(runtime, project)
    [section] = result["sections"]
    assert code == 1 and (section["outcome"], section["checks"], section["record_path"]) == ("manual", [], None)
    assert result["next_action"] == (f"inspect {AUTH}'s {SECTION} again and record it: its evidence was attested or "
                                     "inspected, so nothing reruns")


def test_reverification_reruns_recorded_journeys_and_leaves_their_receipts(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    path = unit / "sections" / f"{SECTION}.md"
    path.write_text(path.read_text() + "\n## Acceptance journeys\n\n```json\n" + json.dumps([JOURNEY]) + "\n```\n")
    commit(repo, "journey")
    record(runtime, repo, unit, SECTION, "def sign_in():\n    return True\n", "pass", JOURNEY)
    finish(runtime, repo, unit)
    (repo / "src/auth.py").write_text("changed = True\n")
    before = kept(unit)
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    code, result = approve(runtime, project)
    assert code == 0, result
    [section] = result["sections"]
    assert [(check["command"], check["outcome"]) for check in section["checks"]] == [
        (list(CHECK), "passed"), (JOURNEY["argv"], "passed")]
    assert kept(unit) == before and any(name.startswith("verification/journeys/") for name in before)


def test_reverify_refuses_unknown_units_other_workflows_and_unrecorded_sections(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    code, result = run(runtime, "project-reverify", "--planning-dir", str(project), "--unit", "03-nope")
    assert code == 1 and "03-nope is not a unit of" in result["error"]
    assert result["error"].endswith(f"; its units: {AUTH}, {BILLING}.")
    code, result = run(runtime, "project-reverify", "--planning-dir", str(project / AUTH), "--unit", AUTH)
    assert code == 1 and "project-manifest.md" in result["error"]
    code, result = run(runtime, "project-reverify", "--planning-dir", str(project), "--unit", BILLING)
    assert code == 1 and f"{BILLING} has no section records to re-verify (unplanned)" in result["error"]
    (project / BILLING / "status.json").write_text(json.dumps({"version": 1, "mode": "state-first"}))
    code, result = run(runtime, "project-reverify", "--planning-dir", str(project), "--unit", BILLING)
    assert code == 1 and "Direct or state-first" in result["error"]
    assert not (project / BILLING / "implementation").exists()

    unit = plan_auth(repo, project, SECOND)
    record(runtime, repo, unit)
    code, result = reverify(runtime, project, "--section", SECOND)
    assert code == 1 and result["error"] == (f"{SECOND} has no section record yet (in-progress). Only valid section "
                                             f"records re-verify; {AUTH}'s recorded sections: {SECTION}.")
    code, result = reverify(runtime, project, "--section", "section-09-nope")
    assert code == 1 and result["error"].startswith(f"section-09-nope is not a section of {AUTH}. Only valid")
    code, result = reverify(runtime, project, "--timeout", "0")
    assert code == 1 and "timeout" in result["error"]


def test_a_check_that_never_ran_gives_no_verdict(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    (repo / "src/auth.py").write_text("changed = True\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "127")
    code, result = approve(runtime, project)
    [section] = result["sections"]
    assert code == 1 and (section["outcome"], section["record_path"]) == ("no_verdict", None)
    assert result["next_action"] == (f"rerun project-reverify once {AUTH}'s checks can run, or record {SECTION} again "
                                     f"with checks that do: {SECTION} gave no verdict "
                                     "(the command never started)")
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "stale"
    assert not reruns(unit)


def test_sections_sharing_a_check_keep_no_record_when_either_moves(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project, SECOND)
    later = unit / "sections" / f"{SECOND}.md"
    later.write_text(later.read_text().replace("```text\nsrc/auth.py\n", "```text\n", 1))  # Only the test file.
    commit(repo, "own tests")
    record(runtime, repo, unit)
    record(runtime, repo, unit, SECOND, "def sign_in():\n    return 1\n")
    finish(runtime, repo, unit)
    rows = ledger(runtime, project)[1]  # The later section edited a file it neither owns nor names with --file.
    assert [entry.get("stale_files") for entry in rows["REQ-001"]["sections"]] == [["src/auth.py"], None]
    (repo / "tests/test_auth.py").write_text("def test_sign_in():\n    assert 1\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    monkeypatch.setenv("LEDGER_EDIT", "src/auth.py")  # Only the first section's evidence moves.
    code, result = approve(runtime, project)
    first, second = result["sections"]
    assert code == 1 and (first["outcome"], first["changed_files"]) == ("changed", ["src/auth.py"])
    assert (second["outcome"], second["changed_files"], second["shared_with"]) == ("changed", ["src/auth.py"], [SECTION])
    assert not reruns(unit)
    monkeypatch.delenv("LEDGER_EDIT")

    capture_check = runtime.verification.run_check

    def review_during_the_run(*args, **kwargs):  # Only the first section's record changes.
        result = capture_check(*args, **kwargs)
        saved = json.loads((project / STATE).read_text())
        saved["completed_sections"][SECTION]["notes"] = "Reviewed during the run."
        (project / STATE).write_text(json.dumps(saved))
        return result

    monkeypatch.setattr(runtime.verification, "run_check", review_during_the_run)
    code, result = approve(runtime, project)
    first, second = result["sections"]
    assert code == 1 and (first["outcome"], first["record_changed"]) == ("changed", True)
    assert second["outcome"] == "passed" and second["record_path"].endswith(f"{SECOND}.json")


def test_a_damaged_rerun_record_names_its_path_and_a_rerun_replaces_it(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    (repo / "src/auth.py").write_text("changed = True\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    assert approve(runtime, project)[0] == 0
    path = unit / f"implementation/verification/ledger/{SECTION}.json"
    path.write_text("{")
    payload, rows = ledger(runtime, project)
    entry = rows["REQ-001"]["sections"][0]
    assert entry["state"] == "stale" and str(path) in entry["reverification"]["error"]
    assert payload["next_action"] == f"re-verify {AUTH}: its re-verification record cannot be read"
    assert approve(runtime, project)[0] == 0
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"


def test_pretty_output_escapes_text_that_would_not_print_as_itself():
    ledger_module = forge().ledger
    lines = forge().ledger_text.rerun_text({"unit": AUTH, "error": "moved \x1b[2J", "next_action": "rerun"})
    assert "Error: moved \x1b[2J" not in lines and repr("Error: moved \x1b[2J") in lines
    assert "Next action: rerun" in lines  # Printable lines print as they are.


def test_pretty_reruns_show_each_outcome_with_its_output_and_record(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    (repo / "src/auth.py").write_text("changed = True\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "1")
    listing = reverify(runtime, project)[1]
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        assert runtime.entrypoint.main(["project-reverify", "--planning-dir", str(project), "--unit", AUTH,
                                        "--approve", listing["checks_sha256"], "--pretty"]) == 1
    lines = buffer.getvalue().splitlines()
    assert lines[:5] == [f"Project re-verification · {AUTH}", f"{SECTION} · failed",
                         f"  {runtime.wording.pretty_command(list(CHECK))} · failed (exit 1)", "    check exited 1",
                         f"  Record: {unit / 'implementation/verification/ledger' / f'{SECTION}.json'}"]
    assert "REQ-001 · failing" in lines and f"Error: Re-verification of {AUTH} did not pass: {SECTION} failed." in lines

    (repo / "src/auth.py").write_text("changed = 2\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "127")
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        assert runtime.entrypoint.main(["project-reverify", "--planning-dir", str(project), "--unit", AUTH,
                                        "--pretty"]) == 1
    assert buffer.getvalue().splitlines()[1] == f"{SECTION} · failing · in {repo}"  # Why it reruns.
    approved = reverify(runtime, project)[1]["checks_sha256"]
    buffer = io.StringIO()
    with redirect_stdout(buffer):
        runtime.entrypoint.main(["project-reverify", "--planning-dir", str(project), "--unit", AUTH, "--approve",
                                 approved, "--pretty"])
    assert (f"  {runtime.wording.pretty_command(list(CHECK))} · no verdict (exit 127: the command never started)"
            in buffer.getvalue().splitlines())


def test_a_suite_run_tests_a_record_once_its_evidence_was_taken():
    ledger_module = forge().ledger
    started = datetime.fromisoformat("2026-12-18T12:00:05.500000+00:00")
    integration = forge().unit_evidence._Integration(started, ("source", "contract"), True)

    def tested(saved: str = "2026-12-18T12:00:09+00:00", **result) -> bool:
        return forge().unit_evidence._integration_tested({"completed_at": saved, "verification_result": result}, integration)

    assert tested(snapshot={"source_digest": "source", "contract_digest": "contract"})  # The run's very tree.
    assert tested(finished_at="2026-12-18T12:00:05.400000+00:00", completed_at="2026-12-18T12:00:05+00:00")
    assert not tested(finished_at="2026-12-18T12:00:05.600000+00:00", completed_at="2026-12-18T12:00:05+00:00")
    assert tested(completed_at="2026-12-18T12:00:04+00:00")  # Whole seconds: over by 12:00:05.
    assert not tested(completed_at="2026-12-18T12:00:05+00:00")  # Its second may end after the run started.
    assert tested("2026-12-18T12:00:03+00:00") and not tested()  # Evidence given by hand: the record's own time.
    assert not tested("2026-12-18T12:00:03")  # A time without its zone orders nothing.
    assert not forge().unit_evidence._integration_tested({"completed_at": "2026-12-18T12:00:03+00:00"}, None)


def test_uncovered_requirements_are_named_one_unit_at_a_time():
    action = forge().ledger_steps.unit_action
    units = [{"unit": name, "state": "done", "commands": {"status": ["status", name]}} for name in (AUTH, BILLING)]
    rows = [{"id": req_id, "unit": split, "state": "uncovered"}
            for req_id, split in (("REQ-001", AUTH), ("REQ-002", BILLING))]
    assert action(units, rows, []) == (f"cover REQ-001 in {AUTH}'s plan: no section names it", ["status", AUTH])


def test_a_check_that_failed_outranks_one_that_gave_no_verdict():
    outcome = forge().project_reverify._outcome
    failed, never_ran = {"outcome": "failed", "exit_code": 1}, {"outcome": "failed", "exit_code": 127}
    assert outcome([never_ran, failed]) == outcome([failed, never_ran]) == "failed"
    assert outcome([{"outcome": "timed_out", "exit_code": 124}, failed]) == "timed_out"
    assert outcome([{"outcome": "passed", "exit_code": 0}, never_ran]) == "no_verdict"
    assert outcome([{"outcome": "failed", "exit_code": 125}]) == "no_verdict"  # Its children outlived it.


def test_a_record_path_no_rerun_can_write_asks_for_repair_and_runs_nothing(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    (repo / "src/auth.py").write_text("changed = True\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    assert approve(runtime, project)[0] == 0
    path = unit / f"implementation/verification/ledger/{SECTION}.json"
    archive = path.parent / "history" / SECTION / f"{hashlib.sha256(path.read_bytes()).hexdigest()}.json"
    archive.mkdir(parents=True)
    (repo / "src/auth.py").write_text("changed = 2\n")
    monkeypatch.setenv("LEDGER_EDIT", "src/auth.py")
    code, result = approve(runtime, project)
    assert code == 1 and result["error"] == ("Re-verification records cannot be kept, so nothing ran: Unsafe "
                                             f"verification path: {archive}")
    assert (repo / "src/auth.py").read_text() == "changed = 2\n", "nothing ran"
    archive.rmdir()

    path.unlink()
    path.mkdir()
    payload, rows = ledger(runtime, project)
    entry = rows["REQ-001"]["sections"][0]
    assert entry["state"] == "stale" and entry["error"] == f"Unsafe verification path: {path}"
    assert "reverify" not in payload["ledger"]["units"][0]["commands"]
    repair = f"repair what {AUTH}'s {SECTION} cannot read or write: "
    assert payload["next_action"] == repair + entry["error"]
    code, result = reverify(runtime, project)
    assert code == 1 and result["error"] == f"Nothing can re-verify {AUTH}: {repair}{entry['error']}."
    code, result = reverify(runtime, project, "--section", SECTION, "--approve", "0" * 64)
    assert code == 1 and result["error"].startswith(f"{SECTION} cannot be re-verified, so nothing ran: ")
    assert (repo / "src/auth.py").read_text() == "changed = 2\n", "nothing ran"
    path.rmdir()
    monkeypatch.delenv("LEDGER_EDIT")
    assert approve(runtime, project)[0] == 0 and reruns(unit) == [f"{SECTION}.json"]


def set_up(runtime, target: Path, unit: Path) -> None:
    """The unit's implement setup, which every real build starts with: it saves where the plan and its target are."""
    code, result = run(runtime, "implement-setup", "--sections-dir", str(unit / "sections"), "--target-dir", str(target),
                       "--flight", "off")
    assert code == 0, result


def checkout(repo: Path, kind: str) -> Path:
    """The same commit in another checkout: a clone, or a worktree where Claude Code keeps them, inside the first."""
    if kind == "clone":  # Configured as `new_repository` configures the first, which a worktree shares.
        git(repo, "clone", "-q", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", ".", "../clone")
        return repo.parent / "clone"
    git(repo, "worktree", "add", "-q", "--detach", ".claude/worktrees/task")
    return repo / ".claude/worktrees/task"


@pytest.mark.parametrize("kind", ["clone", "worktree"])
def test_another_checkout_answers_for_its_own_files(tmp_path, kind):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    set_up(runtime, repo, unit)
    record(runtime, repo, unit)
    finish(runtime, repo, unit)
    other = checkout(repo, kind)
    payload, rows = ledger(runtime, other / "project")
    assert (payload["ledger"]["units"][0]["state"], rows["REQ-001"]["state"]) == ("done", "verified")

    (other / "src/auth.py").write_text("changed = True\n")
    (repo / "tests/test_auth.py").write_text("changed = True\n")
    payload, rows = ledger(runtime, other / "project")
    assert (rows["REQ-001"]["state"], rows["REQ-001"]["stale_files"]) == ("stale", ["src/auth.py"])
    again = f"re-verify {AUTH}: files its evidence hashed changed (src/auth.py)"
    assert payload["next_action"] == again
    assert ledger(runtime, project)[1]["REQ-001"]["stale_files"] == ["tests/test_auth.py"]
    (other / "src/auth.py").unlink()
    assert ledger(runtime, other / "project")[0]["next_action"] == again, "its place is as sure without it"


@pytest.mark.parametrize("kind", ["clone", "worktree"])
def test_a_rerun_checks_the_checkout_it_is_asked_in(tmp_path, monkeypatch, kind):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    monkeypatch.setitem(globals(), "CHECK", (*CHECK, str(repo / "tools/check.py")))  # A full path, as to a `.venv`.
    unit = build_auth(runtime, repo, project)
    other = checkout(repo, kind)
    (other / "src/auth.py").write_text("changed = True\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    monkeypatch.setenv("LEDGER_EDIT", "ran.txt")  # Each check writes it where it runs.
    code, listing = reverify(runtime, other / "project", "--section", SECTION)
    [listed] = listing["runs"]
    assert code == 1 and listed["target_dir"] == str(other)
    assert listed["checks"] == [[*CHECK[:-1], str(other / "tools/check.py")]]
    code, result = reverify(runtime, other / "project", "--section", SECTION, "--approve", listing["checks_sha256"])
    assert code == 0 and [entry["outcome"] for entry in result["sections"]] == ["passed"], result
    assert (other / "ran.txt").is_file() and not (repo / "ran.txt").exists()
    assert ledger(runtime, other / "project")[1]["REQ-001"]["state"] == "verified"
    assert reruns(other / unit.relative_to(repo)) == [f"{SECTION}.json"] and not reruns(unit)


def test_a_section_without_any_of_its_files_left_is_recorded_again(tmp_path, monkeypatch):
    """A rerun that passed would bind nothing and leave it `verified` for good."""
    runtime = forge()
    repo, project = project_repo(tmp_path)
    build_auth(runtime, repo, project)
    (repo / "src/auth.py").unlink()
    assert ledger(runtime, project)[0]["next_action"].startswith(f"re-verify {AUTH}: ")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "1")
    assert approve(runtime, project)[0] == 1
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "failing"
    (repo / "tests/test_auth.py").unlink()
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "stale" and "reverify" not in payload["ledger"]["units"][0]["commands"]
    again = f"record {AUTH}'s {SECTION} again: the files hashed as evidence are gone, or may be others"
    assert payload["next_action"] == again and " status --path " in payload["next_command"]
    code, result = reverify(runtime, project)
    assert code == 1 and result["error"] == f"Nothing can re-verify {AUTH}: {again}."
    code, result = reverify(runtime, project, "--section", SECTION)
    assert code == 1 and result["error"] == f"Nothing can re-verify {SECTION}: {again}."


def test_a_place_only_the_files_tell_counts_while_they_are_unchanged(tmp_path, monkeypatch):
    """The worktree that built the unit was removed after its merge, and the project folder moved since. A rerun might check
    other files, even after one that failed while the place was sure."""
    runtime = forge()
    repo, project = project_repo(tmp_path)
    tree = checkout(repo, "worktree")
    unit = plan_auth(tree, tree / "project")
    set_up(runtime, tree, unit)
    record(runtime, tree, unit)
    finish(runtime, tree, unit)
    git(repo, "merge", "-q", "--no-edit", git(tree, "rev-parse", "HEAD"))
    git(repo, "worktree", "remove", "--force", str(tree))
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "1")
    assert approve(runtime, project, "--section", SECTION)[0] == 1
    (repo / "docs").mkdir()
    project = project.rename(repo / "docs/project")
    again = f"record {AUTH}'s {SECTION} again: the files hashed as evidence are gone, or may be others"
    payload, rows = ledger(runtime, project)
    assert (rows["REQ-001"]["state"], payload["next_action"]) == ("stale", again)
    (project / AUTH / "implementation/verification/ledger" / f"{SECTION}.json").unlink()
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"
    assert "cannot be re-verified here" in reverify(runtime, project, "--section", SECTION)[1]["error"]
    changed = repo / "src/auth.py"
    for change in lambda: changed.write_text("changed = True\n"), changed.unlink, (repo / "tests/test_auth.py").unlink:
        change()
        payload, rows = ledger(runtime, project)
        assert (rows["REQ-001"]["state"], payload["next_action"]) == ("stale", again)
        assert rows["REQ-001"]["stale_files"] == ["src/auth.py", "tests/test_auth.py"][:1 if (repo / "tests/test_auth.py").exists() else 2]
        assert "Nothing can re-verify" in reverify(runtime, project, "--section", SECTION)[1]["error"]


def test_a_command_leads_here_however_it_spells_the_first_checkout(tmp_path, monkeypatch):
    runtime = forge()
    first, here = tmp_path / "first one", tmp_path / "here now"
    (first / "bin").mkdir(parents=True)
    for name in ("link", "a link"):
        symlink(tmp_path / name, first)
    monkeypatch.setenv("HOME", str(tmp_path))
    spelled = {str(tmp_path / "a link/bin/check"): str(here / "bin/check"), str(first / "bin"): str(here / "bin"),
               f"--root={first}": f"--root={here}", f"cd '{first}' && check": f"cd '{here}' && check"}
    if os.sep == "/":  # Within a word, no other spelling of a Windows path is looked for.
        shell = str(here).replace(" ", "\\ ")
        spelled |= {f"{first}/a:{tmp_path}/link/b": f"{here}/a:{here}/b", f"cd {tmp_path}/first\\ one && check": f"cd {shell} && check",
                    f"cd ~/a\\ link; A={tmp_path}/link/a:b check": f"cd {shell}; A={shell}/a:b check",
                    "cd $HOME/link && ${HOME}/link/check": f"cd {shell} && {shell}/check",
                    'cd "$HOME/a link/bin" && check': f'cd "{here}/bin" && check', 'cd "${HOME}"/link/bin; ls': f"cd {shell}/bin; ls",
                    "sh -c '~/link/run $HOME/link/a --in=~/link/b'": f"sh -c '{here}/run {here}/a --in={here}/b'"}
    # No system looks the last two up.
    others = [f"{first}-old", f"x{first}", "bin/check", "s/link/bin/", "http://link/bin", "pass; " * 99, "/" + "x" * 999]
    moved = runtime.moved_commands.Moved(first / "plan", first, here, here)
    assert runtime.moved_commands.led_paths([*spelled, *others], moved) == [*spelled.values(), *others]


def test_a_moved_project_stays_verified(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    set_up(runtime, repo, unit)
    record(runtime, repo, unit)
    finish(runtime, repo, unit)
    (repo / "src/auth.py").write_text("changed = True\n")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "0")
    assert approve(runtime, project)[0] == 0  # A rerun's record moves with the folder too.
    moved = repo.rename(tmp_path / "moved")
    payload, rows = ledger(runtime, moved / "project")
    assert (payload["ledger"]["units"][0]["state"], rows["REQ-001"]["state"]) == ("done", "verified")
    (moved / "src/auth.py").write_text("changed = 2\n")
    assert ledger(runtime, moved / "project")[1]["REQ-001"]["stale_files"] == ["src/auth.py"]


def test_a_plan_was_where_its_last_setup_saved_it(tmp_path):
    """Setup runs again after a move, so it knows later than a receipt or evidence typed by hand; they count without it."""
    config = tmp_path / "implementation/zagrosi_implement_config.json"
    config.parent.mkdir()

    def was(**evidence) -> Path | None:
        moved = forge().mutable_inputs.recorded_move(tmp_path, {
            "input_snapshot": {"target_dir": str(tmp_path / "gone"), "code": {}}, "verification_result": evidence})
        return moved and moved.home

    captured = {"planning_dir": "typed", "snapshot": {"planning_dir": "captured"}}
    assert (was(**captured), was(planning_dir="typed"), was()) == (Path("captured"), Path("typed"), None)
    config.write_text(json.dumps({"planning_dir": "set-up"}))
    assert was(**captured) == Path("set-up")
    config.write_text(json.dumps({"planning_dir": str(tmp_path)}))
    assert was(**captured) is None, "it never moved"


@pytest.mark.parametrize("where", ["repo", "app"])
def test_a_compatibility_pair_and_a_shared_document_move_with_their_checkout(tmp_path, where):
    """The record keeps the absolute path of both the pair's folders and the document. Its target moves too, or stays in
    a repository of its own."""
    runtime = forge()
    repo, project = project_repo(tmp_path)
    target = repo if where == "repo" else new_repository(tmp_path / where)
    unit = plan_auth(repo, project)
    index, path, argv = unit / "sections/index.md", unit / "sections" / f"{SECTION}.md", [sys.executable, "-c", "pass"]
    index.write_text(index.read_text().replace('"source": "spec.md"', '"source": "spec.md", "shared_documents": ["limits.md"]'))
    path.write_text(path.read_text() + "\nKeep [the limits](../../../limits.md).\n\n## Compatibility\n\n```json\n" + json.dumps(
        {"version": 1, "mode": "required", "source_paths": ["source.py"], "check_paths": ["callers.py"],
         "check_provenance": {"source": "existing", "author": "Its callers"}}) + "\n```\n")
    (repo / "limits.md").write_text("# Limits\n\nAuth stays short.\n")
    (target / "callers.py").write_text("import source\n")
    set_up(runtime, target, unit)
    for stage in ("baseline", "candidate"):
        code, result = run(runtime, "implement-verify", "--planning-dir", str(unit), "--target-dir", str(target),
                           "--section", SECTION, "--stage", stage, "--", *argv)
        assert code == 0, result
        if stage == "baseline":
            capture(runtime, target, unit, 1, "--section", SECTION)
            edit(target, "def sign_in():\n    return True\n")
    section_record(runtime, target, unit, capture(runtime, target, unit, 0, "--section", SECTION)["receipt_path"])
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"
    moved = repo.rename(tmp_path / "moved") / "project"
    assert ledger(runtime, moved)[1]["REQ-001"]["state"] == "verified"
    limits = moved.parent / "limits.md"
    limits.write_text(limits.read_text().replace("short", "long"))
    [entry] = ledger(runtime, moved)[1]["REQ-001"]["sections"]
    assert (entry["state"], entry["changed_contract"]) == ("invalid", [f"link:{limits}"])
    limits.write_text(limits.read_text().replace("long", "short"))
    code, status = run(runtime, "status", "--path", str(moved / AUTH))
    assert status["remaining_sections"] == [SECTION], "a unit's own status counts only records made where it is"
    saved = (moved / STATE).read_text()
    record = json.loads(saved)
    record["completed_sections"][SECTION]["compatibility"]["planning_dir"] += "-other"
    (moved / STATE).write_text(json.dumps(record))
    assert ledger(runtime, moved)[1]["REQ-001"]["state"] == "invalid", "another plan's pair proves nothing here"
    (moved / STATE).write_text(saved)
    settings = moved / AUTH / "implementation/zagrosi_implement_config.json"
    kept = settings.rename(tmp_path / settings.name)
    assert ledger(runtime, moved)[1]["REQ-001"]["state"] == "verified", "a checkout may lack its setup"
    kept.rename(settings)
    (tmp_path / "elsewhere").mkdir()
    symlink(repo, tmp_path / "elsewhere")  # Nor does it matter where the old path leads now.
    assert ledger(runtime, moved)[1]["REQ-001"]["state"] == "verified"


def attest(runtime, target: Path, unit: Path) -> None:
    edit(target, "def sign_in():\n    return True\n")
    code, result = run(runtime, "implement-record-section", "--sections-dir", str(unit / "sections"),
                       "--target-dir", str(target), "--section", SECTION, "--review-status", "pass", "--flight", "off",
                       "--verification-outcome", "passed", "--verification-source", "attestation",
                       "--verification", "pytest tests/test_auth.py", *MANUAL_WAIVER)
    assert code == 0, result


def test_a_link_left_in_place_of_a_target_is_another_target(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit, target = plan_auth(repo, project), tmp_path / "app"
    target.mkdir()
    set_up(runtime, target, unit)
    attest(runtime, target, unit)
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"
    symlink(target, target.rename(tmp_path / "app-2"))
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "invalid"


def test_a_brief_outside_the_project_folder_is_found_from_wherever_that_moves(tmp_path):
    """A plan names it by its path from the unit, and the record by its full path."""
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    index, source = Path("sections/index.md"), '"source": "../../brief.md"'
    (repo / "brief.md").write_text("REQ-001: Sign users in.\n")
    (unit / index).write_text((unit / index).read_text().replace('"source": "spec.md"', source))
    set_up(runtime, repo, unit)
    attest(runtime, repo, unit)
    (repo / "docs").mkdir()
    project = project.rename(repo / "docs/project")
    moved = project / AUTH / index
    moved.write_text(moved.read_text().replace(source, '"source": "../../../brief.md"'))
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"
    commit(repo, "move the project folder")
    clone = checkout(repo, "clone")
    assert ledger(runtime, clone / "docs/project")[1]["REQ-001"]["state"] == "verified"
    repo.rename(tmp_path / "gone")
    assert ledger(runtime, clone / "docs/project")[1]["REQ-001"]["state"] == "verified"
    (clone / "brief.md").write_text("REQ-001: Sign users in with a passkey.\n")
    [entry] = ledger(runtime, clone / "docs/project")[1]["REQ-001"]["sections"]
    assert (entry["state"], entry["changed_contract"]) == ("invalid", ["spec"])


PLAN = "planning/shop/01-auth"


@pytest.mark.parametrize("home, target, now, place, gone", [
    pytest.param(f"a/{PLAN}", "a", f"b/{PLAN}", "b", "", id="clone"),
    pytest.param(f"a/{PLAN}", "a", f"a/trees/w/{PLAN}", "a/trees/w", "", id="worktree-inside"),
    pytest.param(f"a/trees/w/{PLAN}", "a/trees/w", f"a/{PLAN}", "a", "", id="built-in-a-worktree"),
    pytest.param(f"a/trees/w/{PLAN}", "a/trees/w", "a/docs/01-auth", "a", "", id="built-in-a-worktree-plan-moved"),
    pytest.param("b/p/q/r/01-auth", "b", "a/trees/w/plans/01-auth", "a/trees/w", "", id="plan-moved-up-below-another-checkout"),
    pytest.param(f"a/trees/x/{PLAN}", "a/trees/x", f"a/{PLAN}", "a", "a/trees/x", id="removed-since"),
    pytest.param(f"a/trees/x/{PLAN}", "a/trees/x", f"a/trees/w/{PLAN}", "a/trees/w", "a/trees/x", id="next"),
    pytest.param(f"a/trees/x/{PLAN}", "a/trees/x", "a/docs/01-auth", "a?", "a/trees/x", id="next-plan-moved"),
    pytest.param(f"a/trees/x/{PLAN}", "a/trees/x/app", f"a/{PLAN}", "a/app", "a/trees/x", id="next-beside-it"),
    pytest.param(f"a/trees/x/{PLAN}", "a/trees/x/app", "a/docs/01-auth", "a/app?", "a/trees/x", id="next-beside-it-plan-moved"),
    pytest.param(f"a/trees/x/docs/{PLAN}", "a/trees/x", f"a/trees/w/{PLAN}", "a/trees/w?", "a/trees/x", id="next-plan-up"),
    pytest.param(f"a/apps/web/{PLAN}", "a/apps/web", f"b/apps/web/{PLAN}", "b/apps/web", "", id="target-in-a-folder"),
    pytest.param(f"a/lib/{PLAN}", "a/lib", f"a/libs/{PLAN}", "a/libs?", "a/lib", id="target-renamed-with-its-plan"),
    pytest.param(f"a/lib/{PLAN}", "a/lib", f"b/libs/{PLAN}", "b/libs?", "", id="target-renamed-with-its-plan-elsewhere"),
    pytest.param(f"a/{PLAN}", "a", f"b/lib/{PLAN}", "b/lib?", "", id="root-moved-into-a-folder-elsewhere"),
    pytest.param("a/01-auth", "a/01-auth", "b/01-auth", "b/01-auth", "", id="plan-at-the-target"),
    pytest.param(f"a/{PLAN}", "a", "a/docs/01-auth", "a", f"a/{PLAN}", id="plan-moved"),
    pytest.param("a/01-auth", "a", "a/apps/web/01-auth", "a", "a/01-auth", id="plan-moved-into-a-package"),
    pytest.param(f"a/{PLAN}", "a", f"a/docs/{PLAN}", "a?", f"a/{PLAN}", id="plan-moved-beside-files-of-the-same-names"),
    pytest.param(f"a/{PLAN}", "a", "a/docs/01-auth", "a", "", id="plan-copied-alone"),
    pytest.param(f"a/{PLAN}", "a", "b/docs/01-auth", "b", "", id="plan-moved-in-a-clone"),
    pytest.param(f"a/{PLAN}", "a", "b/docs/01-auth", "b", f"a/{PLAN}", id="plan-moved-then-cloned"),
    pytest.param("a/apps/web/01-auth", "a/apps/web", f"a/{PLAN}", "a/apps/web", "a/apps/web/01-auth", id="plan-left-it"),
    pytest.param(f"a/apps/web/{PLAN}", "a/apps/web", f"a/apps/api/{PLAN}", "a/apps/web", "", id="copied-within"),
    pytest.param(f"a/{PLAN}", "a/apps/web", f"b/docs/{PLAN}", "b/apps/web", f"a/{PLAN}", id="beside-it-plan-moved-cloned"),
    pytest.param(f"a/{PLAN}", "a/apps/web", f"a/docs/{PLAN}", "a/apps/web", f"a/{PLAN}", id="beside-it-then-moved"),
    pytest.param("a/one/plans", "a/one/app", "a/two/plans", "a/one/app", "", id="beside-it-then-copied-within"),
    pytest.param(f"a/{PLAN}", "a/vendor", f"a/trees/w/{PLAN}", "a/vendor", "", id="another-repository-inside"),
    pytest.param(f"a/{PLAN}", "a/vendor", f"b/{PLAN}", "b/vendor", "", id="another-repository-in-both"),
    pytest.param("one/plans/01", "one/app", "two/plans/01", "one/app", "", id="another-repository-beside"),
    pytest.param("one/plans/app/01", "one/app", "one/moved/app/01", "one/app", "one/plans", id="another-repository-stays"),
    pytest.param("one/plans/01", "one", "two/plans/01", "one", "", id="another-repository-around"),
    pytest.param(f"a/{PLAN}", "a", f"out/{PLAN}", "out?", "", id="exported"),
    pytest.param(f"a/{PLAN}", "a", f"out/a/{PLAN}", "out/a?", "", id="exported-below-by-the-same-name"),
    pytest.param(f"a/{PLAN}", "a", "out/docs/01-auth", None, f"a/{PLAN}", id="plan-moved-then-exported"),
    pytest.param(f"a/{PLAN}", "a/apps/web", "out/shop/01-auth", None, f"a/{PLAN}", id="beside-it-then-exported"),
    pytest.param(f"plain/{PLAN}", "plain", f"out/{PLAN}", "out?", "", id="outside-git"),
    pytest.param(f"plain/{PLAN}", "plain", f"plain/docs/{PLAN}", "plain", f"plain/{PLAN}", id="outside-git-plan-moved"),
    pytest.param(f"plain/{PLAN}", "plain", "plain/shop/01-auth", "plain", f"plain/{PLAN}", id="outside-git-plan-moved-up"),
    pytest.param("plain/plans", "plain/app", "out/plans", "out/app?", "", id="outside-git-beside-it"),
    pytest.param("plain/plans", "plain/app", "out/plans", "plain/app", "plain/plans", id="outside-git-plans-moved-alone"),
    pytest.param(f"plain/{PLAN}", "plain", "out/docs/01-auth", None, f"plain/{PLAN}", id="outside-git-both"),
])
def test_where_a_recorded_target_is_now(tmp_path, home, target, now, place, gone):
    """`place` has a `?` where only the target's files tell, and is None where nothing does. The first copy may lack those
    files, as on another branch. Where the plan's own lacks them, none of the same name elsewhere answers for them."""
    sure, place = not (place or "?").endswith("?"), place and tmp_path / place.rstrip("?")
    first, code = tmp_path / target, {"auth.py": "0", "README.md": "0", "deleted.py": None}
    kept = {path for path in (tmp_path / home, first, tmp_path / now, *([place] if place else ()))
            if not gone or not path.is_relative_to(tmp_path / gone)}
    for folder in kept:
        folder.mkdir(parents=True, exist_ok=True)
    for root in ("a", "a/trees/w", "a/vendor", "b", "b/vendor", "one/plans", "one/moved", "one/app", "two/plans"):
        if root != gone:
            (tmp_path / root / ".git").mkdir(parents=True)
    for folder in ("a", "a/docs", "a/libs", "a/trees/w", "b", "out", "plain/docs"):  # Files of the same name are common.
        (tmp_path / folder).mkdir(parents=True, exist_ok=True)
        (tmp_path / folder / "README.md").touch()
    for without in (None, first, place):
        for folder in kept & {first, place}:
            for name in ("auth.py", "README.md"):
                (folder / name).unlink(missing_ok=True) if folder == without else (folder / name).touch()
        found = forge().mutable_inputs.relocation(tmp_path / now, tmp_path / home, first, code)
        if without is None:
            assert (found.target, found.sure) == (place, sure)
            if place and not sure:  # What came along, for the documents and paths a record names.
                assert found.then == Path(os.path.commonpath([tmp_path / home, first]))
        elif without != place:
            assert found.target == place and (found.sure is sure or gone)
        else:
            there = [(found.target / name).exists() for name in ("auth.py", "README.md")] if found.target else [False]
            assert not any(there) or not found.sure and not all(there), found


@pytest.mark.parametrize("now", ["a/apps/old", "b/apps/old"])
def test_what_took_the_name_of_a_target_that_moved_with_its_plan_is_not_it(tmp_path, now):
    """`git mv apps/web apps/old`, here or in another checkout, and a rewrite in `apps/web`."""
    code = {"auth.py": "0", "package.json": "0"}
    for folder in ("a/apps/web", "b/apps/web", now):
        (tmp_path / folder).mkdir(parents=True)
        (tmp_path / folder.split("/")[0] / ".git").mkdir(exist_ok=True)
        for name in code:
            (tmp_path / folder / name).touch()
    first, relocation = tmp_path / "a/apps/web", forge().mutable_inputs.relocation
    assert relocation(tmp_path / now / PLAN, first / PLAN, first, code)[3:] == (tmp_path / now, False)
    (tmp_path / now / "auth.py").unlink()
    assert not relocation(tmp_path / now / PLAN, first / PLAN, first, code).sure


@pytest.mark.parametrize("now", ["a/apps/web-2", "b/apps/web-2"])
def test_a_package_copied_with_its_plan_answers_for_itself(tmp_path, now):
    """Though it lacks a file that the first one, whose plan is still there, has unchanged."""
    first, copy = tmp_path / "a/apps/web", tmp_path / now
    for folder in (first, tmp_path / "b/apps/web", copy):
        (folder / PLAN).mkdir(parents=True)
        for name in ("auth.py", "package.json"):
            (folder / name).touch()
    for checkout in ("a", "b"):
        (tmp_path / checkout / ".git").mkdir()
    (copy / "auth.py").unlink()
    found = forge().mutable_inputs.relocation(copy / PLAN, first / PLAN, first, {"auth.py": "0", "package.json": "0"})
    assert (found.target, found.sure) == (copy, False)


def test_a_folder_left_where_a_worktree_was_is_no_checkout(tmp_path):
    """Such as one that an editor or a server opened in it wrote to again."""
    (tmp_path / ".git").mkdir()
    left = tmp_path / "trees/x"
    for folder in (tmp_path / PLAN, left / "node_modules"):
        folder.mkdir(parents=True)
    (tmp_path / "auth.py").touch()
    found = forge().mutable_inputs.relocation(tmp_path / PLAN, left / PLAN, left, {"auth.py": "0"})
    assert (found.target, found.sure) == (tmp_path, True)


def test_a_target_outside_the_checkout_of_its_plan_stays_whatever_lies_beside_a_clone_of_that(tmp_path):
    """Even once some of its files are gone, and once the first checkout is."""
    for folder in ("first/plans/.git", f"first/plans/{PLAN}", "first/app/.git", "second/plans/.git", f"second/plans/{PLAN}", "second/app"):
        (tmp_path / folder).mkdir(parents=True)
    for file in ("first/app/auth.py", "second/app/auth.py", "second/app/README.md"):
        (tmp_path / file).touch()
    target, home = tmp_path / "first/app", tmp_path / "first/plans" / PLAN
    for _ in range(2):
        found = forge().mutable_inputs.relocation(tmp_path / "second/plans" / PLAN, home, target, {"auth.py": "0", "README.md": "0"})
        assert (found.target, found.sure) == (target, True)
        if home.exists():
            (tmp_path / "first/plans").rename(tmp_path / "gone")


def test_a_copy_of_a_plain_folder_inside_itself_answers_for_its_own_files(tmp_path):
    for folder in (tmp_path, tmp_path / "backup"):
        (folder / PLAN).mkdir(parents=True)
        (folder / "auth.py").touch()
    found = forge().mutable_inputs.relocation(tmp_path / "backup" / PLAN, tmp_path / PLAN, tmp_path, {"auth.py": "0"})
    assert (found.target, found.sure) == (tmp_path / "backup", False)


def test_a_repository_inside_the_first_checkout_stays_where_a_worktree_has_none(tmp_path):
    """Though the worktree has files of the same names, as most repositories have."""
    here, home, vendor = tmp_path / "trees/w" / PLAN, tmp_path / PLAN, tmp_path / "vendor"
    for folder in (home, here, tmp_path / ".git", vendor / ".git"):
        folder.mkdir(parents=True)
    (tmp_path / "trees/w/.git").touch()
    for folder in (vendor, tmp_path / "trees/w"):
        (folder / "README.md").touch()
    assert forge().mutable_inputs.relocation(here, home, vendor, {"README.md": "0"})[3:] == (vendor, True)


def test_a_copy_of_a_target_elsewhere_in_its_checkout_is_not_it(tmp_path):
    """Its own files were deleted in a clone, whose first checkout has them, lacks them too or is gone."""
    for folder in ("a/.git", "a/apps/api", "b/.git", "b/apps/api", f"a/{PLAN}", f"b/{PLAN}", "b/web", "a/apps/web"):
        (tmp_path / folder).mkdir(parents=True)
    target = tmp_path / "a/apps/web"
    for file in (target / "auth.py", tmp_path / "b/auth.py", tmp_path / "b/web/auth.py"):
        file.touch()

    def place() -> Path | None:
        return forge().mutable_inputs.relocation(tmp_path / "b" / PLAN, tmp_path / "a" / PLAN, target, {"auth.py": "0"}).target

    assert place() is None
    (target / "auth.py").unlink()
    assert place() is None
    (tmp_path / "a").rename(tmp_path / "gone")
    assert place() is None


def test_the_checkout_around_the_one_that_holds_a_plan_never_answers_for_it(tmp_path):
    inner, home = tmp_path / "trees/w", tmp_path / "first/p/q/r/01"
    for folder in (tmp_path / ".git", inner / ".git", inner / "plans/01", home, tmp_path / "first/.git"):
        folder.mkdir(parents=True)
    (tmp_path / "auth.py").touch()
    found = forge().mutable_inputs.relocation(inner / "plans/01", home, tmp_path / "first", {"auth.py": "0"})
    assert (found.target, found.sure) == (inner, False)


def test_a_folder_named_as_the_worktree_that_was_removed_is_not_it(tmp_path):
    """Though it has files of the same names, as each package of a monorepo has."""
    for folder in (".git", PLAN, "trees", "api"):
        (tmp_path / folder).mkdir(parents=True)
    for file in ("package.json", "api/package.json"):
        (tmp_path / file).touch()
    gone = tmp_path / "trees/api"
    found = forge().mutable_inputs.relocation(tmp_path / PLAN, gone / PLAN, gone, {"package.json": "0"})
    assert (found.target, found.sure) == (tmp_path, True)


def test_files_of_the_same_names_at_a_longer_end_of_the_path_make_a_place_unsure(tmp_path):
    """Once the first checkout is gone: a plan that left its package for the root has the place of one always there. The
    root may well have files of the same names as a package whose plan stayed in it."""
    (tmp_path / ".git").mkdir()
    web, gone = tmp_path / "apps/web", tmp_path / "gone/apps/web"
    for folder in (web, tmp_path / "plans/01", tmp_path / "docs/old/01"):
        folder.mkdir(parents=True)
    code = {"auth.py": "0", "package.json": "0"}

    def place(here: str) -> tuple[Path | None, bool]:
        return forge().mutable_inputs.relocation(tmp_path / here, gone / "plans/01", gone, code)[3:]

    for file, sure in ("package.json", False), ("auth.py", True), ("apps/web/auth.py", True), ("apps/web/package.json", False):
        (tmp_path / file).touch()
        assert place("plans/01") == (tmp_path, sure), file
    assert place("apps/web/plans/01") == (web, True)
    assert place("docs/old/01") == (web, False), "the longest end, once the plan has another place"


def moved_record(target: str, home: str, code: dict) -> dict:
    return {"input_snapshot": {"target_dir": target, "code": code}, "verification_result": {"snapshot": {"planning_dir": home}}}


def test_a_section_that_only_deleted_files_follows_its_checkout(tmp_path):
    (tmp_path / ".git").mkdir()
    first, second = (tmp_path / "trees" / name for name in ("first", "second"))
    for folder in (".git", "plan", "apps/web"):
        (first / folder).mkdir(parents=True)
        (second / folder).mkdir(parents=True)
    record = moved_record(str(first / "apps/web"), str(first / "plan"), {"legacy.py": None})
    recorded_target = forge().mutable_inputs.recorded_target
    assert recorded_target(second / "plan", record) == (second / "apps/web", True)
    first.rename(tmp_path / "removed")
    assert recorded_target(second / "plan", record) == (second / "apps/web", True)
    (second / "docs").mkdir()
    assert recorded_target((second / "plan").rename(second / "docs/plan"), record) == (None, False), "no file tells"


def test_paths_saved_on_windows_lead_to_a_checkout_anywhere(tmp_path):
    (tmp_path / ".git").mkdir()
    (tmp_path / "apps/web").mkdir(parents=True)
    (tmp_path / "apps/web/auth.py").touch()
    record = moved_record("C:\\work\\shop\\apps\\web", "C:\\work\\shop\\plans\\01", {"auth.py": "0"})
    assert forge().mutable_inputs.recorded_target(tmp_path / "plans/01", record) == (tmp_path / "apps/web", True)


def test_a_plan_reads_its_own_spec_wherever_it_is(tmp_path):
    """An older plan names it only in the settings of its setup, by its full path."""
    first, copy = (make_plan(tmp_path / name) for name in ("first", "copy"))
    for plan in (first, copy):
        index = plan / "sections/index.md"
        index.write_text(index.read_text().split("END_FORGE_META -->\n", 1)[1])
        (plan / "zagrosi_plan_config.json").write_text(json.dumps(
            {"initial_file": str(first / "brief.md"), "planning_dir": str(first)}))
        (plan / "brief.md").write_text("REQ-001: Sign users in.\n")
        assert forge().artifacts.requirement_source_spec(plan) == plan / "brief.md"


@pytest.mark.parametrize("target, judged, tools", [("repo/apps/web", "clone/apps/web", "clone"), ("app", "app", "repo")])
def test_a_clone_reads_its_own_target_beside_the_project_folder(tmp_path, monkeypatch, target, judged, tools):
    """Even once that folder moved, and with it whatever a command names in the checkout. A target in a repository of its
    own stays where it is."""
    runtime = forge()
    repo, project = project_repo(tmp_path)
    monkeypatch.setitem(globals(), "CHECK", (*CHECK, str(repo / "tools/check.py")))
    unit, first = plan_auth(repo, project), tmp_path / target
    first.mkdir(parents=True)
    if target == "app":
        git(first, "init", "-q")
    set_up(runtime, first, unit)
    record(runtime, first, unit)
    finish(runtime, repo, unit)
    (repo / "docs").mkdir()
    project.rename(repo / "docs/project")
    commit(repo, "move the project folder")
    clone = checkout(repo, "clone") / "docs/project"
    assert ledger(runtime, clone)[1]["REQ-001"]["state"] == "verified"
    (tmp_path / judged / "src/auth.py").write_text("changed = True\n")
    assert ledger(runtime, clone)[1]["REQ-001"]["stale_files"] == ["src/auth.py"]
    [listed] = reverify(runtime, clone)[1]["runs"]
    assert listed["target_dir"] == str(tmp_path / judged)
    assert listed["checks"] == [[*CHECK[:-1], str(tmp_path / tools / "tools/check.py")]]


def test_the_catalog_describes_the_rerun_where_verbose_listings_show_it():
    runtime = forge()
    parser = runtime.cli.build_parser()
    verbose = {row["name"]: row for row in run(runtime, "commands", "--verbose")[1]["commands"]}
    for name in ("status", "project-reverify"):
        assert {parser.parse_args(shlex.split(example)).command for example in verbose[name]["examples"]} == {name}
    assert "verbose_only" not in verbose["project-reverify"]
    assert "project-reverify" not in {row["name"] for row in run(runtime, "commands")[1]["commands"]}
    assert verbose["project-reverify"]["summary"] in " ".join(parser.format_help().split())


def test_the_nicodeen_route_and_the_project_skill_resume_from_the_ledger():
    rerun = ("`project-reverify` first lists a unit's recorded checks: approve only test commands the unit's plan or "
             "journeys name, asking the user about any other, by running its `next_command` with a host timeout above "
             "`--timeout` times its checks, or in the background. Debug a failing rerun in that unit's folder.")
    assert forge().ledger_steps.EVIDENCE_ORDER[:2] == ("failing", "stale")  # What both skills say comes first.
    for skill, folder in (("nicodeen", "project_dir"), ("project", "planning_dir")):
        text = " ".join((ROOT / "skills" / skill / "SKILL.md").read_text(encoding="utf-8").split())
        assert f'status --path "{{{folder}}}"' in text, skill
        assert "follow the `next_action` each call returns, which takes failing and stale evidence first" in text, skill
        assert rerun in text, skill
    assert "then each ready unit; resume from its ledger" in (ROOT / "skills/nicodeen/SKILL.md").read_text(encoding="utf-8")
    project = (ROOT / "skills/project/SKILL.md").read_text(encoding="utf-8")
    assert project.index("postflight --phase project") < project.index("Resume with `status --path")
