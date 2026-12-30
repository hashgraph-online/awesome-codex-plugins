"""Direct route: one record carries a small change from a failing check to a reviewed whole change."""

import json
import os
import shlex
import subprocess
import sys

import pytest

from attestation_support import fixture_git_env, init_quiet_git, read_only_git
from forge_test_helpers import ROOT
from runtime_support import load_runtime
from test_project_commands import BOUND_BY_PERMISSIONS, unreadable


REQUEST = "Trim label edges without changing case."
FIX = "def trim(value):\n    return value.strip()\n"
CHECK = [sys.executable, "-c", "import sys; sys.path.insert(0, 'src'); import labels; assert labels.trim(' a ') == 'a'"]
SUITE = [sys.executable, "-c", "import sys; sys.path.insert(0, 'src'); import labels; assert labels.trim('b') == 'b'"]
EDGE = [sys.executable, "-c", "import sys; sys.path.insert(0, 'src'); import labels; assert labels.trim('_a_') == 'a'"]
RULINGS = "Whole-change rulings: test-model: No findings."


def git(root, *args):
    return subprocess.run(["git", "-c", "user.name=Forge", "-c", "user.email=forge@example.invalid",
                           "-c", "commit.gpgSign=false", *args], cwd=root, check=True, capture_output=True,
                          env=fixture_git_env(), text=True).stdout


@pytest.fixture(scope="module")
def forge():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


@pytest.fixture
def run(forge, capsys):
    def invoke(*args):
        code = forge.entrypoint.main(list(args))
        return code, json.loads(capsys.readouterr().out)
    return invoke


@pytest.fixture
def workspace(tmp_path):
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / "src/labels.py").write_text("def trim(value):\n    return value\n")
    (root / "README.md").write_text("# Labels\n")
    (root / ".gitignore").write_text("__pycache__/\n")
    init_quiet_git(root)
    git(root, "add", "-A")
    git(root, "commit", "-qm", "Base")
    return root


def start(run, root, text=REQUEST):
    planning = root / ".planning/direct"
    return (planning, *run("direct", "--planning-dir", str(planning), "--stage", "start",
                           "--request", text, "--target-dir", str(root)))


def started(run, root, text=REQUEST):
    planning, code, payload = start(run, root, text)
    assert code == 0, payload
    return planning


def step(run, planning, stage, *argv, notes=None):
    return run("direct", "--planning-dir", str(planning), "--stage", stage,
               *(["--notes", notes] if notes else []), *(["--", *argv] if argv else []))


def record(planning):
    return json.loads((planning / "status.json").read_text())


@BOUND_BY_PERMISSIONS
def test_status_keeps_what_is_saved_when_it_cannot_read_the_code(forge, run, workspace, capsys):
    planning = started(run, workspace)
    saved = run("status", "--path", str(planning))[1]
    with unreadable(workspace / "src"):
        code, payload = run("status", "--path", str(planning))
        assert forge.entrypoint.main(["--pretty", "status", "--path", str(planning)]) == 0
    assert code == 0 and payload["next_action"] == saved["next_action"], payload
    assert payload["changed_since_status"] is None, payload
    warning = (f"Cannot tell whether files changed: [Errno 13] Permission denied: '{workspace / 'src'}'. "
               "Make it readable.")
    assert warning in payload["warnings"] and f"Warning: {warning}" in capsys.readouterr().out.splitlines(), payload


def test_status_names_a_target_gone_after_start(run, workspace, tmp_path):
    """Once Direct saw files in its target, a missing one was removed: status says so, not that every file went."""
    planning = tmp_path / "direct"
    code, payload = run("direct", "--planning-dir", str(planning), "--stage", "start", "--request", REQUEST,
                        "--target-dir", str(workspace))
    assert code == 0, payload
    workspace.rename(tmp_path / "moved")
    with pytest.raises(OSError) as gone:
        os.scandir(workspace)
    code, payload = run("status", "--path", str(planning))
    assert code == 0 and f"Cannot tell whether files changed: {gone.value}" in payload["warnings"], payload


def test_start_saves_one_record_and_says_why_direct_fits(run, workspace):
    planning, code, payload = start(run, workspace)
    assert code == 0 and payload["mode"] == "direct" and payload["criteria"]
    assert payload["commands"]["next"][2:] == ["direct", "--planning-dir", str(planning), "--stage", "red",
                                              "--", "<check>", "<argument>"]
    saved = record(planning)
    assert saved["mode"] == "direct" and saved["request"] == REQUEST and saved["reds"] == []
    assert len(saved["base_tree"]) in (40, 64) and saved["scope"]["lines"] == 0
    assert REQUEST in (planning / "notes.md").read_text()
    assert sorted(path.name for path in planning.iterdir()) == ["implementation", "notes.md", "status.json"]
    assert any("public contract" in item for item in payload["criteria"])
    # Git never reads the record's own files, including the lock held while it runs.
    assert ".planning" not in git(workspace, "ls-tree", "-r", "--name-only", saved["base_tree"])


@pytest.mark.parametrize("ignored", [".planning/", "implementation/", "*.json"])
def test_git_skips_the_record_however_it_is_ignored(run, workspace, ignored):
    (workspace / ".gitignore").write_text(f"__pycache__/\n{ignored}\n")
    planning = started(run, workspace)
    assert ".planning" not in git(workspace, "ls-tree", "-r", "--name-only", record(planning)["base_tree"])
    assert step(run, planning, "red", *CHECK)[0] == 0


@pytest.mark.parametrize(("text", "reason"), [
    ("Add OAuth sign-in to labels.", "risk term: oauth"),
    ("Rename the public API for labels.", "public interface: public api"),
    ("Trim labels. risk: shared parser", "risk: shared parser"),
    ("REQ-001: trim labels.", "requirement IDs: REQ-001"),
    ("Version the label schema.", "risk term: schema"),
    ("Round totals in PaymentService.", "risk term: payment"),
    ("Change the public contract of labels.", "risk term: public contract"),
])
def test_start_refuses_work_that_needs_a_plan(run, workspace, text, reason):
    planning, code, payload = start(run, workspace, text)
    assert code == 1 and payload["error_code"] == "direct-criteria" and reason in payload["reasons"]
    assert not (planning / "status.json").exists()


def test_start_needs_one_owner_git_and_a_fresh_planning_dir(run, workspace, tmp_path):
    (workspace / ".forge").mkdir()
    (workspace / ".forge/team.json").write_text("{}\n")
    _, code, payload = start(run, workspace)
    assert code == 1 and "team handoff: team coordination is configured" in payload["reasons"]
    (workspace / ".forge/team.json").unlink()
    plain = tmp_path / "plain"
    plain.mkdir()
    code, payload = run("direct", "--planning-dir", str(plain / "direct"), "--stage", "start",
                        "--request", REQUEST, "--target-dir", str(plain))
    assert code == 1 and payload["error_code"] == "direct-git"
    started(run, workspace)
    _, code, payload = start(run, workspace)
    assert code == 1 and payload["error_code"] == "direct-existing-plan" and "resume with status" in payload["error"]
    code, payload = step(run, tmp_path / "missing", "red", *CHECK)
    assert code == 1 and payload["error_code"] == "direct-record" and not (tmp_path / "missing").exists()
    code, payload = run("direct", "--planning-dir", str(tmp_path / "inside"), "--stage", "start",
                        "--request", REQUEST, "--target-dir", str(workspace / ".git"))
    assert code == 1 and payload["error_code"] == "direct-git" and not (tmp_path / "inside").exists()


@pytest.mark.parametrize(("name", "text", "reads"), [
    ("status.json", '{"mode": "direct", "sections": {}}', False),  # a damaged record
    ("status.json", '{"mode": "fast"}', False),  # another tool's file
    ("codex-plan.md", "# Plan\n", False),
    ("sections/notes.md", "# Notes\n", False),
    ("sections/index.md", "# Sections\n", True),
    ("zagrosi_plan_config.json", "{}", True),
])
def test_start_names_status_only_where_status_reads_the_folder(run, workspace, name, text, reads):
    saved = workspace / ".planning/direct" / name
    saved.parent.mkdir(parents=True)
    saved.write_text(text)
    planning, code, payload = start(run, workspace)
    assert code == 1 and payload["error_code"] == "direct-existing-plan"
    way = "resume with status, or start" if reads else "start"
    assert payload["error"].endswith(f" already holds {name.split('/')[0]}; {way} Direct in a new planning directory.")
    assert run("status", "--path", str(planning))[0] == (0 if reads else 1)


@BOUND_BY_PERMISSIONS
def test_a_sandbox_that_closes_gits_folder_leaves_the_work_to_plan(run, workspace):
    (workspace / "src/new.py").write_text("NEW = True\n")
    with read_only_git(workspace):
        _, code, payload = start(run, workspace)
    assert code == 1 and payload["error"].endswith("in Git's own folder, which a sandbox can close: use Plan instead.")


def test_red_green_integration_review_complete_one_record(run, workspace):
    git(workspace, "config", "color.ui", "always")  # The saved diff stays a plain patch.
    head = git(workspace, "rev-parse", "HEAD")
    planning = started(run, workspace)
    code, payload = step(run, planning, "red", *CHECK)
    assert code == 0 and payload["check"]["outcome"] == "failed"
    code, payload = step(run, planning, "green", *CHECK)
    assert code == 1 and payload["error_code"] == "direct-green"
    (workspace / "src/labels.py").write_text(FIX)
    code, payload = step(run, planning, "green", *CHECK)
    assert code == 0 and payload["check"]["outcome"] == "passed"
    assert payload["scope"]["lines"] == 2 and payload["scope"]["files"] == ["src/labels.py"]
    code, payload = step(run, planning, "integration", *SUITE)
    assert code == 0 and payload["diff"].endswith("whole-change.diff")
    diff = (planning / "implementation/code_review/whole-change.diff").read_text()
    assert "+    return value.strip()" in diff and "status.json" not in diff and "\x1b" not in diff
    assert "review" in payload["next_action"]
    code, payload = step(run, planning, "review", notes=RULINGS)
    assert code == 0 and payload["postflight"]["success"] and payload["postflight"]["sections_recorded_complete"]
    saved = record(planning)
    assert [saved[key]["outcome"] for key in ("green", "final")] == ["passed", "passed"]
    assert len(saved["reds"]) == 1 and saved["review"]["notes"] == RULINGS
    assert list((planning / "implementation/verification/measurements").glob("*.json"))
    assert (planning / "notes.md").read_text().count("| direct |") == 5
    # Scope uses a scratch index: the real index, HEAD and staged files never change.
    assert git(workspace, "rev-parse", "HEAD") == head and git(workspace, "diff", "--cached", "--name-only") == ""


def test_build_report_counts_a_direct_records_checks(run, workspace, tmp_path):
    planning = started(run, workspace)
    assert step(run, planning, "red", *CHECK)[0] == 0
    (workspace / "src/labels.py").write_text(FIX.replace("strip", "lstrip"))
    assert step(run, planning, "green", *CHECK)[0] != 0
    (workspace / "src/labels.py").write_text(FIX)
    assert step(run, planning, "green", *CHECK)[0] == 0  # replaces the failed green in the record
    assert step(run, planning, "integration", *SUITE)[0] == 0
    code, report = run("build-report", "--planning-dir", str(planning))
    assert code == 0 and list(report["sections"]) == ["section-01-direct"], report
    assert report["sections"]["section-01-direct"]["check_outcomes"] == {"failed": 2, "passed": 1}
    assert report["integration"]["check_outcomes"] == {"passed": 1} and report["summary"]["checks"] == 4
    code, report = run("build-report", "--planning-dir", str(tmp_path))
    assert code == 1 and report["error"] == "Select a planning directory with sections.", report


def test_direct_names_files_changed_after_the_final_suite(run, workspace):
    planning = started(run, workspace)
    assert step(run, planning, "red", *CHECK)[0] == 0
    (workspace / "src/labels.py").write_text(FIX)
    assert step(run, planning, "green", *CHECK)[0] == 0
    assert step(run, planning, "integration", *SUITE)[0] == 0
    (workspace / "src/labels.py").write_text(FIX + "# edited\n")
    (workspace / "src/new.py").write_text("VALUE = 1\n")
    named = "Files changed after the final suite: src/labels.py, src/new.py; rerun it."
    code, payload = step(run, planning, "review", notes=RULINGS)
    assert code == 1 and payload["error"].startswith(named), payload
    code, payload = run("postflight", "--phase", "implement", "--planning-dir", str(planning))
    gate = next(gate for gate in payload["gates"] if gate["name"] == "final-verification")
    assert code == 1 and gate["payload"]["error"] == named, gate


def test_red_must_fail_and_a_failing_green_is_kept(run, workspace):
    planning = started(run, workspace)
    code, payload = step(run, planning, "red", str(workspace / "missing-tool"))
    assert code == 1 and payload["error_code"] == "direct-red" and record(planning)["reds"] == []
    code, payload = step(run, planning, "red", *SUITE)
    assert code == 1 and payload["error_code"] == "direct-red" and record(planning)["reds"] == []
    assert step(run, planning, "red", *CHECK)[0] == 0
    (workspace / "src/labels.py").write_text("def trim(value):\n    return value.upper()\n")
    code, payload = step(run, planning, "green", *CHECK)
    assert code == 1 and payload["error_code"] == "direct-check"
    assert record(planning)["green"]["outcome"] == "failed"
    assert payload["commands"]["next"][2:] == ["direct", "--planning-dir", str(planning), "--stage", "green", "--", *CHECK]


def test_baseline_needs_untouched_source_and_green_reruns_it(run, workspace):
    planning = started(run, workspace)
    (workspace / "tests").mkdir()
    (workspace / "tests/test_labels.py").write_text("def test_trim():\n    pass\n")
    code, payload = step(run, planning, "baseline", *SUITE)
    assert code == 0 and payload["check"]["outcome"] == "passed"
    (workspace / "src/labels.py").write_text(FIX)
    code, payload = step(run, planning, "baseline", *SUITE)
    assert code == 1 and payload["error_code"] == "direct-baseline" and "src/labels.py" in payload["error"]
    code, payload = step(run, planning, "green", *CHECK)
    assert code == 1 and payload["error_code"] == "direct-green"
    assert step(run, planning, "green", *SUITE)[0] == 0


def test_integration_and_review_follow_green_on_the_current_tree(run, workspace):
    planning = started(run, workspace)
    code, payload = step(run, planning, "integration", *SUITE)
    assert code == 1 and payload["error_code"] == "direct-integration"
    code, payload = step(run, planning, "review", notes=RULINGS)
    assert code == 1 and payload["error_code"] == "direct-review"
    code, payload = step(run, planning, "review", notes="Looks fine.")
    assert code == 1 and payload["error_code"] == "direct-stage"
    assert step(run, planning, "red", *CHECK)[0] == 0
    (workspace / "src/labels.py").write_text(FIX)
    assert step(run, planning, "green", *CHECK)[0] == 0
    assert step(run, planning, "integration", *SUITE)[0] == 0
    (workspace / "README.md").write_text("# Labels\n\nTrimmed.\n")
    code, payload = step(run, planning, "review", notes=RULINGS)
    assert code == 1 and payload["error_code"] == "direct-review"
    assert step(run, planning, "integration", *SUITE)[0] == 0
    assert step(run, planning, "review", notes="Not reviewed: one-line fix.")[0] == 0
    assert step(run, planning, "integration", *SUITE)[0] == 0
    assert "review" not in record(planning)


def test_scope_growth_blocks_until_convert_keeps_the_work(run, workspace):
    planning = started(run, workspace)
    assert step(run, planning, "red", *CHECK)[0] == 0
    (workspace / "src/labels.py").write_text(FIX + "".join(f"# note {index}\n" for index in range(120)))
    code, payload = step(run, planning, "green", *CHECK)
    assert code == 1 and payload["error_code"] == "direct-scope"
    assert payload["scope"]["lines"] > 100 and payload["scope"]["files"] == ["src/labels.py"]
    assert "green" not in record(planning) and not record(planning)["scope"]["within"]
    code, payload = step(run, planning, "convert")
    assert code == 0 and payload["mode"] == "state-first" and payload["converted_from"] == "direct"
    status = record(planning)
    assert status["mode"] == "state-first" and status["spec"] == "request.md"
    entry = status["sections"]["section-01-direct"]
    assert entry["state"] == "active" and entry["files"] == ["src/labels.py"] and entry["red"]["result"]
    assert REQUEST in (planning / "request.md").read_text()
    plan = (planning / "plan.md").read_text()
    assert "| section-01-direct | src/labels.py |" in plan and "section-02-todo" in plan
    assert "Converted from Direct (1 changed file)." in (planning / "notes.md").read_text()
    code, payload = step(run, planning, "red", *CHECK)
    assert code == 1 and payload["error_code"] == "state-first-plan"
    (planning / "plan.md").write_text(plan.replace("- TODO: what the grown change must also deliver.\n", "").replace(
        "| section-02-todo | TODO | TODO: the targeted check that proves it |",
        "| section-02-docs | README.md | README names trimming |"))
    code, payload = run("plan-setup", "--file", str(planning / "request.md"), "--state-first",
                        "--target-dir", str(workspace))
    assert code == 0, payload
    code, payload = run("implement-progress", "--planning-dir", str(planning), "--section", "section-01-direct",
                        "--stage", "done", "--notes", "Trimmed labels.", "--", *CHECK)
    assert code == 0, payload


def test_scope_ignores_earlier_edits_and_blocks_risky_paths(run, workspace):
    (workspace / "README.md").write_text("".join(f"line {index}\n" for index in range(150)))
    (workspace / ".gitignore").write_text("__pycache__/\n.planning/\n")  # Git refuses ignored paths in add.
    planning = started(run, workspace)
    (workspace / "src/AuthService.py").write_text("ROLE = 1\n")
    code, payload = step(run, planning, "red", *CHECK)
    assert code == 1 and payload["error_code"] == "direct-scope"
    assert payload["scope"]["risky_paths"] == ["src/AuthService.py"] and payload["scope"]["lines"] == 1
    (workspace / "src/AuthService.py").unlink()
    code, payload = step(run, planning, "red", *CHECK)
    assert code == 0 and payload["scope"]["lines"] == 0 and payload["scope"]["within"]
    (workspace / "src/labels.py").write_text(FIX)
    assert step(run, planning, "green", *CHECK)[0] == 0
    assert step(run, planning, "integration", *SUITE)[0] == 0
    diff = (planning / "implementation/code_review/whole-change.diff").read_text()
    assert "src/labels.py" in diff and "README.md" not in diff


def test_a_binary_change_outgrows_direct(run, workspace):
    planning = started(run, workspace)
    (workspace / "src/logo.png").write_bytes(b"\x89PNG\r\n\x1a\n\0" * 4096)  # Git counts no lines in it.
    code, payload = step(run, planning, "red", *CHECK)
    assert code == 1 and payload["error_code"] == "direct-scope" and "binary" in payload["error"]
    assert payload["scope"]["binary_paths"] == ["src/logo.png"] and not payload["scope"]["within"]
    assert payload["commands"]["next"][-2:] == ["--stage", "convert"]


def test_convert_before_work_drafts_a_plan_without_sections(run, workspace):
    planning = started(run, workspace)
    (planning / "plan.md").write_text("scratch\n")
    code, payload = step(run, planning, "convert")
    assert code == 1 and payload["error_code"] == "direct-convert" and record(planning)["mode"] == "direct"
    (planning / "plan.md").unlink()
    assert step(run, planning, "convert")[0] == 0
    assert record(planning)["sections"] == {}
    plan = (planning / "plan.md").read_text()
    assert "section-01-direct" not in plan and "| section-01-todo | TODO |" in plan


def test_modes_route_by_their_key_only(forge, run, workspace):
    planning = started(run, workspace, "state-first")
    assert forge.direct.active(planning) and not forge.state_first.active(planning)
    other = workspace / "other"
    other.mkdir()
    (other / "status.json").write_text(json.dumps({"mode": "state-first", "sections": {"a": {"note": "direct"}}}))
    assert forge.state_first.active(other) and not forge.direct.active(other)
    (other / "status.json").write_text('{"mode": "direct", broken')
    assert forge.direct.active(other) and not forge.state_first.active(other)


def test_green_reruns_the_latest_red_after_the_red_run_settles(run, workspace):
    planning = started(run, workspace)
    writes = [sys.executable, "-c", "import pathlib; pathlib.Path('snapshot.txt').write_text('1'); raise SystemExit(1)"]
    assert step(run, planning, "red", *writes)[0] == 0
    code, payload = step(run, planning, "green", *writes)
    assert code == 1 and payload["error_code"] == "direct-green" and "Nothing changed" in payload["error"]
    (workspace / "src/labels.py").write_text(FIX)
    code, payload = step(run, planning, "green", sys.executable, "-c", "pass")
    assert code == 1 and payload["error_code"] == "direct-green" and shlex.join(writes) in payload["error"]


def test_a_later_red_reopens_proof_and_integration(run, workspace):
    planning = started(run, workspace)
    assert step(run, planning, "red", *CHECK)[0] == 0
    (workspace / "src/labels.py").write_text(FIX)
    assert step(run, planning, "green", *CHECK)[0] == 0
    assert step(run, planning, "integration", *SUITE)[0] == 0
    assert step(run, planning, "review", notes=RULINGS)[0] == 0
    assert step(run, planning, "red", *EDGE)[0] == 0
    code, payload = run("status", "--path", str(planning))
    assert payload["steps"]["green"] is None and payload["commands"]["next"][-len(EDGE):] == EDGE
    code, payload = run("postflight", "--phase", "implement", "--planning-dir", str(planning))
    assert code == 1 and "direct-proof" in payload["blocking_gates"]
    code, payload = step(run, planning, "integration", *SUITE)
    assert code == 1 and payload["error_code"] == "direct-integration"


def test_completion_needs_a_change_since_start(run, workspace):
    planning = started(run, workspace)
    assert step(run, planning, "baseline", *SUITE)[0] == 0
    code, payload = step(run, planning, "green", *SUITE)
    assert code == 1 and payload["error_code"] == "direct-green" and "since start" in payload["error"]
    code, payload = step(run, planning, "integration", *SUITE)
    assert code == 1 and payload["error_code"] == "direct-integration"


def test_every_red_needs_its_own_green(run, workspace):
    planning = started(run, workspace)
    assert step(run, planning, "red", *CHECK)[0] == 0
    assert step(run, planning, "red", *EDGE)[0] == 0
    (workspace / "src/labels.py").write_text("def trim(value):\n    return value.strip(' _')\n")
    assert step(run, planning, "green", *EDGE)[0] == 0
    code, payload = step(run, planning, "integration", *SUITE)
    assert code == 1 and payload["error_code"] == "direct-integration"
    assert run("status", "--path", str(planning))[1]["commands"]["next"][-len(CHECK):] == CHECK
    assert step(run, planning, "green", *CHECK)[0] == 0
    assert step(run, planning, "integration", *SUITE)[0] == 0


def test_convert_keeps_unproven_work_open_and_flags_risk(run, workspace):
    planning = started(run, workspace)
    assert step(run, planning, "red", *CHECK)[0] == 0
    (workspace / "src/labels.py").write_text(FIX)
    assert step(run, planning, "green", *CHECK)[0] == 0
    (workspace / "src/auth_roles.py").write_text("ROLE = 1\n")
    code, payload = step(run, planning, "integration", *SUITE)
    assert code == 1 and payload["error_code"] == "direct-scope"
    assert step(run, planning, "convert")[0] == 0
    entry = record(planning)["sections"]["section-01-direct"]
    assert entry["state"] == "active" and entry["check"]["outcome"] == "passed"
    archived = json.loads((planning / "implementation/direct-record.json").read_text())
    assert archived["mode"] == "direct" and len(archived["reds"]) == 1
    plan = (planning / "plan.md").read_text()
    (planning / "plan.md").write_text(plan.replace("- TODO: what the grown change must also deliver.\n", "").replace(
        "| section-02-todo | TODO | TODO: the targeted check that proves it |",
        "| section-02-docs | README.md | README names trimming |"))
    assert run("plan-setup", "--file", str(planning / "request.md"), "--state-first",
               "--target-dir", str(workspace))[0] == 0
    # The risk-term path that forced conversion asks state-first for standard evidence.
    code, payload = run("implement-progress", "--planning-dir", str(planning), "--section", "section-01-direct",
                        "--stage", "done", "--notes", "Trimmed labels.", "--", *CHECK)
    assert code == 1 and payload["error_code"] == "state-first-evidence" and "risk: auth" in payload["error"]


def test_convert_survives_a_pruned_starting_tree(run, workspace):
    (workspace / "README.md").write_text("# Labels\n\nDraft.\n")  # No ref keeps a dirty starting tree.
    planning = started(run, workspace)
    assert step(run, planning, "red", *CHECK)[0] == 0
    (workspace / "src/labels.py").write_text(FIX)
    assert step(run, planning, "green", *CHECK)[0] == 0
    git(workspace, "prune", "--expire=now")
    code, payload = step(run, planning, "integration", *SUITE)
    assert code == 1 and payload["error_code"] == "direct-record" and "pruned" in payload["error"]
    code, payload = step(run, planning, "convert")
    assert code == 0 and "last stage measured" in payload["warning"]
    entry = record(planning)["sections"]["section-01-direct"]
    assert entry["files"] == ["src/labels.py"] and entry["state"] == "done" and entry["completed_at"]


def test_a_failed_convert_can_be_retried(forge, run, workspace, monkeypatch):
    planning = started(run, workspace)
    original = forge.state_first.write_status

    def fail_once(*args, **kwargs):
        monkeypatch.setattr(forge.state_first, "write_status", original)
        raise OSError("disk full")

    monkeypatch.setattr(forge.state_first, "write_status", fail_once)
    code, payload = step(run, planning, "convert")
    assert code == 1 and "disk full" in payload["error"] and record(planning)["mode"] == "direct"
    assert step(run, planning, "convert")[0] == 0


def test_a_hand_edited_record_reports_its_shape(run, workspace, tmp_path):
    planning = started(run, workspace)
    saved = record(planning)
    red = {"command": ["x"], "tree": "t", "tree_after": "u", "outcome": "failed", "result": "", "at": "now"}
    for change in ({"reds": [{"outcome": "failed"}]}, {"base_tree": f"--output={tmp_path / 'written'}"},
                   {"reds": [{key: red[key] for key in ("command", "tree", "tree_after")}]},
                   {"reds": [{**red, "command": [1]}]}):
        (planning / "status.json").write_text(json.dumps({**saved, **change}))
        code, payload = step(run, planning, "red", *CHECK)
        assert code == 1 and payload["error_code"] == "direct-record", change
    assert not (tmp_path / "written").exists()


def test_notes_belong_to_stages_that_record_them(run, workspace):
    planning, code, payload = (workspace / ".planning/direct", *run(
        "direct", "--planning-dir", str(workspace / ".planning/direct"), "--stage", "start", "--request", REQUEST,
        "--target-dir", str(workspace), "--notes", "Chose Direct."))
    assert code == 1 and payload["error_code"] == "direct-stage" and not planning.exists()
    planning = started(run, workspace)
    code, payload = step(run, planning, "convert", notes="Grew.")
    assert code == 1 and payload["error_code"] == "direct-stage" and record(planning)["mode"] == "direct"


def test_a_subdirectory_target_with_planning_outside_it(run, workspace, tmp_path):
    planning, target = tmp_path / "plans/direct", workspace / "src"
    git(workspace, "config", "diff.noprefix", "true")  # The saved diff keeps a/ and b/ prefixes.
    code, payload = run("direct", "--planning-dir", str(planning), "--stage", "start", "--request", REQUEST,
                        "--target-dir", str(target))
    assert code == 0, payload
    check = [sys.executable, "-c", "import labels; assert labels.trim(' a ') == 'a'"]
    assert step(run, planning, "red", *check)[0] == 0
    (target / "labels.py").write_text(FIX)
    (workspace / "README.md").write_text("# Outside the target\n")
    code, payload = step(run, planning, "green", *check)
    assert code == 0 and payload["scope"]["files"] == ["labels.py"]
    assert step(run, planning, "integration", *check)[0] == 0
    diff = (planning / "implementation/code_review/whole-change.diff").read_text()
    assert "a/labels.py" in diff and "README" not in diff


def test_hidden_index_tests_are_refused_and_hidden_code_edits_count(run, workspace):
    (workspace / "tests").mkdir()
    (workspace / "tests/test_labels.py").write_text("def test_trim():\n    assert True\n")
    git(workspace, "add", "-A")
    git(workspace, "commit", "-qm", "Tests")
    clear = "git update-index --no-assume-unchanged -- tests/test_labels.py"
    git(workspace, "update-index", "--assume-unchanged", "tests/test_labels.py")
    planning, code, payload = start(run, workspace)
    assert code == 1 and payload["error_code"] == "direct-start" and clear in payload["error"], payload
    assert not (planning / "status.json").exists()

    git(workspace, "update-index", "--no-assume-unchanged", "tests/test_labels.py")
    planning = started(run, workspace)
    git(workspace, "update-index", "--assume-unchanged", "src/labels.py")
    (workspace / "src/labels.py").write_text("def trim(value):\n    return value  # hidden\n")
    assert git(workspace, "diff", "--name-only") == ""  # Git alone misses the edit
    code, payload = step(run, planning, "red", *CHECK)
    assert code == 0 and payload["scope"]["files"] == ["src/labels.py"] and payload["scope"]["lines"] == 2, payload

    git(workspace, "update-index", "--assume-unchanged", "tests/test_labels.py")
    code, payload = step(run, planning, "red", *CHECK)
    assert code == 1 and payload["error_code"] == "direct-record" and clear in payload["error"], payload
