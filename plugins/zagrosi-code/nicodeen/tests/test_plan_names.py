"""Host-neutral plan.md is read after the legacy host-prefixed plan names; new state takes nicodeen names."""

import json
from pathlib import Path
import shutil

import pytest

from detached_test_support import (
    canonical_json_bytes_for_test, file_sha256, implementation_source_args, make_detached_record_fixture,
)
from forge_test_helpers import DETACHED_POSIX_ONLY, ROOT, git_out, run_cmd, run_raw, run_script_raw
from runtime_support import load_runtime
from test_compact_plan import SECTION, invoke, make_plan
from test_compatibility_workflows import workspace
from test_project_commands import saved_files
from test_team_collaboration import repositories  # noqa: F401  (pytest fixture)


@pytest.fixture(scope="module")
def forge():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


def physical_plan(planning, name="plan.md"):
    """Move the canonical section into a named plan, as a multi-section compact plan does."""
    planning = make_plan(planning)
    index = planning / "sections/index.md"
    marker, rest = index.read_text().split("END_FORGE_META -->\n", 1)
    section = planning / "sections" / f"{SECTION}.md"
    (planning / name).write_text(marker + "END_FORGE_META -->\n" + section.read_text())
    index.write_text(rest)
    return planning


def test_plan_md_is_a_canonical_plan_name(forge, tmp_path):
    planning = physical_plan(tmp_path / "planning")
    assert forge.artifacts.implementation_plan_path(planning) == planning / "plan.md"
    assert forge.artifacts.plan_artifact_state(planning)["plan"] == planning / "plan.md"
    assert forge.artifacts.planning_depth(planning, "deep") == "lean"
    checked = run_cmd("planning-consistency", "--planning-dir", str(planning))["checked_artifacts"]
    assert checked["plan.md"]["requirement_ids"] == ["REQ-001"]


@pytest.mark.parametrize("legacy", ["codex-plan.md", "claude-plan.md"])
def test_legacy_plan_names_win_over_plan_md(forge, tmp_path, legacy):
    planning = physical_plan(tmp_path / "planning", legacy)
    (planning / "plan.md").write_text("# Unrelated notes\n")
    assert forge.artifacts.implementation_plan_path(planning) == planning / legacy


@pytest.mark.parametrize(("text", "scaffold"), [
    ("<!-- FORGE_META\n{\"artifact_type\":\"compact_plan\"}\nEND_FORGE_META -->\n# Plan\n", False),
    ("# Scratch notes\n", True),
])
def test_plan_setup_skips_the_scaffold_only_beside_a_forge_plan_md(tmp_path, text, scaffold):
    planning = tmp_path / "planning"
    planning.mkdir()
    (planning / "spec.md").write_text("REQ-001: Trim labels.\n")
    (planning / "plan.md").write_text(text)
    payload = run_cmd("plan-setup", "--file", str(planning / "spec.md"), "--target-dir", str(tmp_path), "--flight", "off")
    assert bool(payload["scaffold"]["created"]) is scaffold


def test_scratch_plan_md_leaves_a_compact_plan_unchanged(forge, tmp_path):
    planning = make_plan(tmp_path / "planning")
    before = run_cmd("lint-plan", "--planning-dir", str(planning), "--strict")
    (planning / "plan.md").write_text("# Scratch notes\n\nNo requirements here.\n")
    assert forge.artifacts.implementation_plan_path(planning) == planning / "sections" / f"{SECTION}.md"
    assert run_cmd("lint-plan", "--planning-dir", str(planning), "--strict")["findings"] == before["findings"]
    checked = run_cmd("planning-consistency", "--planning-dir", str(planning))["checked_artifacts"]
    assert "plan.md" not in checked


def test_unreadable_scratch_plan_md_is_not_a_plan(forge, tmp_path):
    planning = make_plan(tmp_path / "planning")
    (planning / "plan.md").write_text("# Notes\n", encoding="utf-16")
    assert forge.artifacts.plan_file(planning) is None
    assert run_cmd("lint-plan", "--planning-dir", str(planning), "--strict")["success"]


def test_plan_setup_stops_at_a_plan_md_in_another_encoding(tmp_path):
    """Its Forge metadata shows a plan, even through the encoding: taken for none, plan-setup would start a second."""
    planning = physical_plan(tmp_path / "planning")
    plan = planning / "plan.md"
    plan.write_text(plan.read_text(), encoding="utf-16")
    before = saved_files(planning)
    result = run_raw("plan-setup", "--file", "spec.md", cwd=planning)
    assert result.returncode == 1 and "codec can't decode" in result.stdout, result.stdout or result.stderr
    assert f"in {plan}" in result.stdout.replace("\\\\", "\\"), result.stdout
    assert saved_files(planning) == before


def test_team_preparation_accepts_plan_md_after_legacy_names(forge):
    plan, selected = forge.team_plans._seeds({"plan.md": {}, "sections/index.md": {}, "spec.md": {}})
    assert plan == "plan.md" and {"plan.md", "sections/index.md"} <= selected
    plan, selected = forge.team_plans._seeds({"codex-plan.md": {}, "plan.md": {}, "sections/index.md": {}})
    assert plan == "codex-plan.md" and "plan.md" not in selected


def test_eval_discovery_reads_only_forge_plan_md(forge, tmp_path):
    physical_plan(tmp_path / "examples/labels")
    for name, text in (("scratch", "# Notes\n"), ("state", "# Plan: x\n\n## Goal\nX.\n")):
        (tmp_path / "examples" / name).mkdir(parents=True)
        (tmp_path / "examples" / name / "plan.md").write_text(text)
    mode, _, _, benchmarks, errors = forge.evaluations.eval_suite_benchmarks(tmp_path / "examples", "lean")
    assert (mode, errors) == ("glob", [])
    assert [item["name"] for item in benchmarks] == ["labels"]


def _failure(*args):
    result = run_raw(*args)
    return result.returncode, json.loads(result.stdout)


def _same(path, expected):
    return Path(path).resolve() == expected.resolve()


def test_nicodeen_scaffold_and_metadata_for_new_plans(tmp_path):
    planning = tmp_path / "planning"
    planning.mkdir()
    (planning / "spec.md").write_text("REQ-001: Trim labels.\n")
    run_cmd("plan-setup", "--file", str(planning / "spec.md"), "--target-dir", str(tmp_path), "--flight", "off")
    for name in ("sections/index.md", "sections/section-01-contract.md"):
        text = (planning / name).read_text()
        assert text.startswith("<!-- NICODEEN_SCAFFOLD -->\n") and "FORGE" not in text
    assert "<!-- NICODEEN_META\n" in (planning / "sections/index.md").read_text()
    assert run_cmd("status", "--path", str(planning))["scaffold_unfinished"] is True


def test_nicodeen_state_directory_for_new_outputs(tmp_path):
    planning = make_plan(tmp_path / "planning")
    state = planning / ".nicodeen"
    packet = run_cmd("implementation-packet", "--planning-dir", str(planning), "--section", SECTION)["output"]
    skeleton = run_cmd("tdd-skeletons", "--planning-dir", str(planning))["output"]
    history = run_cmd("forge-score", "--planning-dir", str(planning), "--write-history")["history_path"]
    report = run_cmd("report", "--planning-dir", str(planning))["output"]
    trial = run_cmd("e2e-trial-record", "--planning-dir", str(planning), "--name", "first")["output"]
    assert _same(Path(packet).parent, state / "packets")
    assert _same(Path(skeleton).parent, state / "tdd-skeletons")
    assert _same(history, state / "scores/history.jsonl")
    assert _same(report, state / "report.html")
    assert _same(Path(trial).parent, state / "trials")
    assert not (planning / ".forge").exists()


def test_nicodeen_writes_follow_an_existing_forge_state_directory(tmp_path):
    planning = make_plan(tmp_path / "planning")
    (planning / ".forge").mkdir()
    packet = run_cmd("implementation-packet", "--planning-dir", str(planning), "--section", SECTION)["output"]
    assert _same(Path(packet).parent, planning / ".forge/packets")
    assert not (planning / ".nicodeen").exists()


def test_forge_era_outputs_keep_their_directory_beside_a_migrated_team_marker(tmp_path):
    planning = make_plan(tmp_path / "planning")
    history = planning / ".forge/scores/history.jsonl"
    history.parent.mkdir(parents=True)
    history.write_text("")
    (planning / ".nicodeen").mkdir()
    (planning / ".nicodeen/team.json").write_text("{}\n")  # what team migrate adds to a plan at a repository root
    packet = run_cmd("implementation-packet", "--planning-dir", str(planning), "--section", SECTION)["output"]
    assert _same(Path(packet).parent, planning / ".forge/packets")
    assert _same(run_cmd("forge-score", "--planning-dir", str(planning), "--write-history")["history_path"], history)
    assert history.read_text().strip()
    assert [path.name for path in (planning / ".nicodeen").iterdir()] == ["team.json"]


def test_plan_outputs_in_both_state_directories_fail_closed(tmp_path):
    planning = make_plan(tmp_path / "planning")
    for state in (".nicodeen", ".forge"):
        (planning / state / "packets").mkdir(parents=True)
    code, payload = _failure("implementation-packet", "--planning-dir", str(planning), "--section", SECTION)
    assert (code, payload["error_code"]) == (1, "ambiguous-state")
    assert ".nicodeen and .forge" in payload["error"]
    assert not any(any((planning / state / "packets").iterdir()) for state in (".nicodeen", ".forge"))


def test_nicodeen_progress_for_new_mutable_runs_and_ambiguity(tmp_path):
    planning = make_plan(tmp_path / "planning")
    run_cmd("implement-setup", "--sections-dir", str(planning / "sections"), "--target-dir", str(tmp_path), "--flight", "off")
    record = ("implement-progress", "--planning-dir", str(planning), "--section", SECTION,
              "--stage", "red", "--command", "uv run pytest", "--result", "failed")
    assert Path(run_cmd(*record)["state_path"]).name == "nicodeen-progress.json"
    implementation = planning / "implementation"
    (implementation / "forge-progress.json").write_text(json.dumps({"created_at": "2026-11-20T09:00:00Z", "events": []}))
    before = {path.name: path.read_bytes() for path in implementation.glob("*progress.json")}
    assert set(before) == {"nicodeen-progress.json", "forge-progress.json"}
    code, payload = _failure(*record)
    assert (code, payload["error_code"]) == (1, "ambiguous-progress")
    assert {path.name: path.read_bytes() for path in implementation.glob("*progress.json")} == before
    assert run_cmd("status", "--path", str(planning))["resume"]["error_code"] == "ambiguous-progress"


def test_required_compatibility_reports_ambiguous_progress(forge, tmp_path, capsys):
    planning, target = workspace(tmp_path)
    (planning / "implementation").mkdir()
    for name in ("nicodeen-progress.json", "forge-progress.json"):
        (planning / "implementation" / name).write_text(json.dumps({"created_at": "2026-11-20T09:00:00Z", "events": []}))
    assert forge.compatibility.status(planning, target, SECTION)["error_code"] == "ambiguous-progress"
    code, payload = invoke(forge, capsys, "implement-setup", "--sections-dir", str(planning / "sections"),
                           "--target-dir", str(target), "--section", SECTION, "--flight", "off")
    assert (code, payload["error_code"]) == (1, "ambiguous-progress")


def _rerun_detached_setup(fixture):
    return run_script_raw(
        fixture.script, "implement-setup", "--sections-dir", str(fixture.sections), "--target-dir", str(fixture.target),
        "--implementation-root", str(fixture.implementation_root), "--admission-pinner", str(fixture.admission_pinner),
        "--expected-admission-pinner-sha256", file_sha256(fixture.admission_pinner), *implementation_source_args(),
        "--flight", "off")


@DETACHED_POSIX_ONLY
def test_nicodeen_progress_for_new_detached_runs_and_forge_era_roots(tmp_path):
    fixture = make_detached_record_fixture(tmp_path)
    root = fixture.implementation_root
    assert {path.name for path in root.glob("*progress.json")} == {"nicodeen-progress.json"}
    # Rewrite the root as Forge 0.6.0 left it: same documents, Forge-era progress name.
    (root / "nicodeen-progress.json").rename(root / "forge-progress.json")
    config_path = root / "zagrosi_implement_config.json"
    config = json.loads(config_path.read_text())
    config["progress_path"] = str(root / "forge-progress.json")
    config_path.write_bytes(canonical_json_bytes_for_test(config))
    rerun = _rerun_detached_setup(fixture)
    assert rerun.returncode == 0, rerun.stdout + rerun.stderr
    progress = run_cmd("implement-progress", "--planning-dir", str(fixture.planning), "--implementation-root", str(root),
                       "--section", fixture.section, "--stage", "red", "--result", "failed")
    assert Path(progress["state_path"]).name == "forge-progress.json"
    assert {path.name for path in root.glob("*progress.json")} == {"forge-progress.json"}
    shutil.copy2(root / "forge-progress.json", root / "nicodeen-progress.json")
    rerun = _rerun_detached_setup(fixture)
    assert (rerun.returncode, json.loads(rerun.stdout)["error_code"]) == (1, "ambiguous-progress")
    code, payload = _failure("implement-progress", "--planning-dir", str(fixture.planning), "--implementation-root", str(root),
                             "--section", fixture.section, "--stage", "red", "--result", "failed")
    assert (code, payload["error_code"]) == (1, "ambiguous-progress")


def test_nicodeen_team_init_writes_new_names(repositories):
    first, _, remote = repositories
    run_cmd("team", "init", "--target-dir", str(first), "--remote", "origin", "--name", "Alex")
    marker = json.loads((first / ".nicodeen/team.json").read_text())
    assert marker["ref"] == "refs/heads/nicodeen/team"
    assert not (first / ".forge").exists()
    remote_refs = git_out(remote, "for-each-ref", "--format=%(refname)").split()
    assert "refs/heads/nicodeen/team" in remote_refs and not any("forge" in ref for ref in remote_refs)
    assert git_out(remote, "log", "-1", "--format=%an <%ae>", "refs/heads/nicodeen/team") == "nicodeen <nicodeen@example.invalid>"
    assert not git_out(first, "for-each-ref", "refs/forge")


def _forge_era_board(remote, board_id):
    """Publish a board the way Forge 0.6.0 did, under its ref."""
    board = json.dumps({"version": 2, "board_id": board_id, "sessions": {}}, sort_keys=True, separators=(",", ":"))
    blob = git_out(remote, "hash-object", "-w", "--stdin", stdin=board + "\n")
    tree = git_out(remote, "mktree", stdin=f"100644 blob {blob}\tboard.json\n")
    commit = git_out(remote, "-c", "user.name=Forge", "-c", "user.email=forge@example.invalid",
                  "commit-tree", tree, "-m", "Forge team initialized")
    git_out(remote, "update-ref", "refs/heads/forge/team", commit)


def test_nicodeen_team_init_refuses_beside_a_forge_era_board(repositories):
    first, _, remote = repositories
    _forge_era_board(remote, "a" * 32)
    code, payload = _failure("team", "init", "--target-dir", str(first), "--remote", "origin", "--name", "Alex")
    assert (code, payload["error_code"]) == (1, "team-already-initialized")
    assert "nicodeen" not in git_out(remote, "for-each-ref", "--format=%(refname)")
    assert not (first / ".nicodeen").exists()


def test_nicodeen_release_drops_a_forge_era_pending_ref(forge, repositories):
    first, _, _ = repositories
    head = git_out(first, "rev-parse", "HEAD")
    git_out(first, "update-ref", f"refs/forge/team-pending/{head}", head)
    receipt = {"revision": head, "expected": None, "board_id": "a" * 32}
    forge.team_git.GitBoard(forge.team_git.Repository.discover(first)).release(receipt)
    assert not git_out(first, "for-each-ref", "refs/forge", "refs/nicodeen")


def test_forge_era_interrupted_team_init_finishes_under_forge_names(forge, repositories):
    first, _, remote = repositories
    _forge_era_board(remote, "b" * 32)
    repo = forge.team_git.Repository.discover(first)
    local = forge.team_config.LocalTeam(repo)
    local.write_marker("b" * 32, "refs/heads/forge/team")
    marker = (first / ".forge/team.json").read_bytes()
    # Forge 0.6.0 recorded no ref; this setup stopped after publishing its board and discovery file.
    with local.locked():
        state = local.load()
        state["pending_init"] = {"board_id": "b" * 32, "pin": forge.team_git.GitBoard(repo, "origin").pin(), "name": "Alex"}
        local.save(state)
    result = run_cmd("team", "init", "--target-dir", str(first), "--remote", "origin", "--name", "Alex")
    assert result["joined"] and ".forge/team.json" in result["next_action"]
    assert (first / ".forge/team.json").read_bytes() == marker
    assert local.load()["pending_init"] is None and not (first / ".nicodeen").exists()
    assert "nicodeen" not in git_out(remote, "for-each-ref", "--format=%(refname)")


def test_nicodeen_team_init_retry_refuses_a_forge_era_board_that_appeared(forge, repositories, capsys, monkeypatch):
    first, _, remote = repositories
    arguments = ["team", "init", "--target-dir", str(first), "--remote", "origin", "--name", "Alex"]
    with monkeypatch.context() as patch:
        patch.setattr(forge.team_git.GitBoard, "_push",
                      lambda *args: {"returncode": 124, "stdout": "", "stderr": "", "timed_out": True})
        assert invoke(forge, capsys, *arguments)[1]["error_code"] == "team-write-unknown"
    local = forge.team_config.LocalTeam(forge.team_git.Repository.discover(first))
    pending = local.path.read_bytes()
    assert json.loads(pending)["pending_init"]["ref"] == "refs/heads/nicodeen/team"
    _forge_era_board(remote, "c" * 32)
    assert invoke(forge, capsys, *arguments)[1]["error_code"] == "team-already-initialized"
    assert local.path.read_bytes() == pending
    assert not (first / ".nicodeen").exists()


@pytest.mark.parametrize("name", ["plan-format.md", "detached-plan-format.md"])
def test_documented_plan_templates_write_the_current_marker(forge, name):
    text = (ROOT / "skills/plan/references" / name).read_text(encoding="utf-8")
    (current, end), (forge_era, _) = forge.policy.META_BLOCKS
    assert f"{current}\n" in text and end in text and f"{forge_era}\n" not in text
