"""Resume and delegated instructions preserve executable workflow constraints."""

from __future__ import annotations

import hashlib
import json
import re
import shlex
import subprocess
import sys
from pathlib import Path

import pytest

from attestation_support import PLAN, commit, new_repository
from detached_test_support import make_detached_record_fixture, tree_bytes_metadata_snapshot
from forge_test_helpers import CAPTURE_FIRST, DETACHED_POSIX_ONLY, MANUAL_WAIVER, ROOT, expanded_section_prompt, run_cmd, run_raw, write_non_topological_section_fixture
from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan
from test_compatibility_workflows import workspace
from test_integrity import add_skip, git, hide
from test_project_commands import BOUND_BY_PERMISSIONS
from test_state_first import cli, ready, write_workspace


def documented_detached_plan(path: Path, depth: str) -> Path:
    reference = ROOT / "skills/plan/references/detached-plan-format.md"
    artifacts = re.findall(r"^### `([^`]+)`\n\n```markdown\n(.*?)^```", reference.read_text(), re.M | re.S)
    assert {name for name, _ in artifacts} == {
        "spec.md", "codex-plan.md", "reviews/codex.md", "sections/index.md", "sections/section-01-normalize.md",
    }
    for name, content in artifacts:
        output = path / name
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(content.replace('"depth_mode":"lean"', f'"depth_mode":"{depth}"'))
    return path


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
def test_documented_detached_plan_passes_real_artifact_gates(tmp_path, depth):
    planning = documented_detached_plan(tmp_path / "plan", depth)
    before = {p.relative_to(planning): p.read_bytes() for p in planning.rglob("*") if p.is_file()}
    postflight = run_cmd("postflight", "--phase", "plan", "--planning-dir", str(planning), "--depth", depth, "--strict")
    assert postflight["success"]
    payload = run_cmd("lint-plan-artifacts", "--planning-dir", str(planning), "--strict", "--for-detached")
    assert payload["success"]
    assert payload["depth_mode"] == depth
    assert before == {p.relative_to(planning): p.read_bytes() for p in planning.rglob("*") if p.is_file()}


def test_pre_freeze_gate_rejects_compact_and_missing_physical_review(tmp_path):
    compact = make_plan(tmp_path / "compact")
    result = run_raw("lint-plan-artifacts", "--planning-dir", str(compact), "--for-detached", "--strict")
    assert result.returncode == 1
    assert "compact-plan-not-supported" in {f["code"] for f in json.loads(result.stdout)["findings"]}
    physical = documented_detached_plan(tmp_path / "physical", "lean")
    (physical / "reviews/codex.md").unlink()
    result = run_raw("lint-plan-artifacts", "--planning-dir", str(physical), "--for-detached", "--strict")
    assert result.returncode == 1
    assert "missing-review" in {f["code"] for f in json.loads(result.stdout)["findings"]}


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
def test_status_blocks_unadmitted_compact_plan_without_setup_config(tmp_path, depth):
    planning = make_plan(tmp_path / "plan", depth)
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace("Verdict: pass", "Verdict: blocked"))
    payload = run_cmd("status", "--path", str(section))
    assert payload["planning_dir"] == str(planning)
    assert payload["admission"]["success"] is False
    assert payload["next_action"] == "repair planning admission findings before implementation"


def test_status_uses_dependency_readiness_and_exposes_blocked_work(tmp_path):
    planning = tmp_path / "plan"
    sections = write_non_topological_section_fixture(planning)
    state = planning / "implementation/zagrosi_implement_state.json"
    state.parent.mkdir()
    state.write_text('{"completed_sections":{}}')
    payload = run_cmd("status", "--path", str(sections))
    assert payload["next_action"] == f"implement section-03-storage: {CAPTURE_FIRST}"
    assert payload["ready_sections"] == ["section-03-storage"]
    index = sections / "index.md"
    index.write_text(index.read_text().replace("| section-03-storage | none |", "| section-03-storage | section-02-endpoints |"))
    payload = run_cmd("status", "--path", str(planning))
    assert payload["next_action"] == "resolve blocked section dependencies"
    assert payload["remaining_sections"]
    assert payload["ready_sections"] == []


def test_status_prioritizes_pending_verification_retry(tmp_path):
    planning = make_plan(tmp_path / "plan")
    state = planning / "implementation/zagrosi_implement_state.json"
    state.parent.mkdir()
    state.write_text(json.dumps({"completed_sections": {}, "pending_sections": {SECTION: {"failed_postflight": {"success": False}}}}))
    payload = run_cmd("status", "--path", str(planning))
    assert payload["pending_sections"] == [SECTION]
    assert payload["next_action"] == f"resolve pending verification and retry recording {SECTION} with --flight strict"


def test_status_accepts_mutable_implementation_state_path(tmp_path):
    planning = make_plan(tmp_path / "plan")
    state = planning / "implementation/zagrosi_implement_state.json"
    state.parent.mkdir()
    state.write_text('{"completed_sections":{}}')
    (state.parent / "zagrosi_implement_config.json").write_text(json.dumps({"planning_dir": str(planning)}))
    payload = run_cmd("status", "--path", str(state))
    assert payload["planning_dir"] == str(planning)
    assert payload["next_action"] == f"implement {SECTION}: {CAPTURE_FIRST}"


def assert_resume_names(path: Path, *command: str | Path) -> None:
    """`resume` has no brief for `path` and names the command that answers instead, which then succeeds."""
    result = run_raw("resume", "--planning-dir", str(path))
    payload = json.loads(result.stdout)
    named = payload.pop("next_command", None)
    hint = "Read its run with status." if command[0] == "status" else "Pass its run's folder."
    assert result.returncode == 1 and named and payload == {
        "success": False, "error_code": "no-resume-brief", "error": f"No resume brief for {path}. {hint}"}, payload
    *words, folder = shlex.split(named)[2:]
    # Windows commands take forward slashes, so compare the folder rather than its spelling.
    assert [*words, Path(folder)] == list(command) and run_cmd(*words, folder)["success"], named


@pytest.mark.parametrize("given, name, option, folder", [
    ("unit", "status", "--path", "unit"),
    ("unit/sections/index.md", "status", "--path", "unit"),  # The nearest run, not the project around it.
    ("spec.md", "resume", "--planning-dir", "."),
    ("implementation/verification/run.json", "resume", "--planning-dir", "."),
])
def test_resume_names_the_command_that_reads_the_path(tmp_path, given, name, option, folder):
    project, unit = tmp_path / "project", tmp_path / "project/unit"
    for path in ("project-manifest.md", "spec.md", "implementation/verification/run.json", "unit/sections/index.md"):
        (project / path).parent.mkdir(parents=True, exist_ok=True)
        (project / path).write_text("{}")
    assert_resume_names(project / given, name, option, project / folder)
    resume_brief = load_runtime(ROOT / "scripts/zagrosi_skills.py").resume_brief
    assert resume_brief.run_view(unit) is None and resume_brief.run_view(project)  # Context hooks print nothing for the unit.


@pytest.mark.parametrize("given, name, option, asked", [
    ("empty", "status", "--path", "empty"),
    ("empty/note.md", "status", "--path", "empty/note.md"),
    ("gone", "status", "--path", "gone"),
    # The unit's own error, not the project around it.
    pytest.param("project/unit/note.md", "status", "--path", "project/unit", marks=BOUND_BY_PERMISSIONS),
    ("damaged/note.md", "resume", "--planning-dir", "damaged"),
])
def test_resume_gives_the_refusal_of_a_command_that_would_fail(tmp_path, given, name, option, asked):
    for path in ("empty/note.md", "project/project-manifest.md", "project/unit/note.md", "damaged/note.md"):
        (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / path).write_text("# Labels\n")
    (tmp_path / "project/unit/status.json").touch(mode=0)
    (tmp_path / "damaged/project-manifest.md").write_bytes(b"\xff")
    refusal = run_raw(name, option, str(tmp_path / asked))
    answer = run_raw("resume", "--planning-dir", str(tmp_path / given))
    assert refusal.returncode == answer.returncode == 1
    assert json.loads(answer.stdout) == {"error_code": "no-resume-brief", **json.loads(refusal.stdout)}


@DETACHED_POSIX_ONLY
def test_detached_status_returns_authority_check_without_recovery(tmp_path):
    fixture = make_detached_record_fixture(tmp_path)
    before = tree_bytes_metadata_snapshot(fixture.implementation_root)
    for path in (fixture.implementation_root, fixture.implementation_root / "zagrosi_implement_state.json"):
        payload = run_cmd("status", "--path", str(path))
        assert payload["mode"] == "detached-frozen"
        assert payload["readiness_verified"] is False
        argv = shlex.split(payload["next_command"])
        assert argv[2:] == ["next-section", "--planning-dir", str(fixture.planning), "--implementation-root", str(fixture.implementation_root)]
        assert_resume_names(path, "status", "--path", fixture.implementation_root)
    assert before == tree_bytes_metadata_snapshot(fixture.implementation_root)
    result = subprocess.run(argv, capture_output=True, text=True, cwd=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout)["next_section"] == fixture.section


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
def test_section_prompts_keep_investigation_depth_and_short_guidance(tmp_path, depth):
    planning = make_plan(tmp_path / "plan", depth)
    payload = run_cmd("plan-generate-section-prompts", "--planning-dir", str(planning), "--all")
    prompt = Path(payload["prompt_files"][0])
    text = prompt.read_text(encoding="utf-8")
    assert f"Apply `{depth}` investigation/review depth:" in text
    assert str(ROOT / "skills/plan/references/depth-standards.md") in expanded_section_prompt(prompt)
    assert len(text.split()) <= 300


def test_update_command_preserves_custom_config_from_another_directory(tmp_path):
    config = tmp_path / "custom config's" / "config.toml"
    payload = run_cmd("update-check", "--plugin-root", str(ROOT), "--config", str(config), cwd=tmp_path)
    instruction = payload["next_steps"][0]
    command = instruction.removeprefix("Run ").removesuffix(" to refresh Codex config and plugin cache.")
    argv = shlex.split(command)
    assert Path(argv[1]).is_absolute()
    # Windows shells take forward slashes, so compare paths rather than their spelling.
    assert Path(argv[argv.index("--plugin-root") + 1]) == ROOT
    assert Path(argv[argv.index("--config") + 1]) == config
    # The command names the interpreter by its documented launcher name; run it with this one.
    result = subprocess.run([sys.executable, *argv[1:], "--dry-run"], cwd=tmp_path, capture_output=True, text=True)
    assert result.returncode == 0, result.stdout + result.stderr
    preview = json.loads(result.stdout)
    assert preview["config_path"] == str(config)
    assert preview["dry_run"] is True
    assert not config.exists()



def test_blocked_outcome_needs_a_reason_and_evidence(tmp_path, capsys):
    run = cli(load_runtime(ROOT / "scripts/zagrosi_skills.py"), capsys)
    planning, target = make_plan(tmp_path / "plan"), tmp_path / "repo"
    target.mkdir()
    (target / "source.py").write_text("value = 1\n")
    assert run("implement-setup", "--sections-dir", str(planning / "sections"), "--target-dir", str(target), "--flight", "off")[0] == 0
    receipt = planning / "implementation/verification" / f"{SECTION}.json"
    progress = planning / "implementation/nicodeen-progress.json"
    reason = "The brief never supplies the locale table that locale-aware trimming needs."
    cite = ("--reason", reason, "--receipt", str(receipt))

    def verify(*argv: str, scope: tuple[str, ...] = ("--section", SECTION)) -> None:
        run("implement-verify", "--planning-dir", str(planning), "--target-dir", str(target), *scope, *argv)

    def outcome(stage: str, *args: str, section: str = SECTION) -> tuple[int, dict]:
        return run("implement-progress", "--planning-dir", str(planning), "--section", section, "--stage", stage, *args)

    def refused(code: str, stage: str, *args: str, section: str = SECTION) -> str:
        before = progress.read_bytes() if progress.exists() else None
        status, payload = outcome(stage, *args, section=section)
        assert (status, payload["error_code"]) == (1, code), payload
        assert (progress.read_bytes() if progress.exists() else None) == before
        return payload["error"]

    verify("--", sys.executable, "-c", "pass")
    refused("outcome-evidence", "blocked", *cite)
    passing = json.loads(receipt.read_text())
    for forged in ({"outcome": "timed_out"}, {"outcome": "timed_out", "exit_code": 124, "seconds": 0},
                   {"outcome": "timed_out", "exit_code": 124, "seconds": True}):  # Only run_check's own timeout counts.
        receipt.write_text(json.dumps({**passing, **forged}))
        assert "exit code 124" in refused("outcome-evidence", "blocked", *cite)
    verify("--", str(tmp_path / "missing-check"))
    assert json.loads(receipt.read_text())["exit_code"] == 127  # The check never started.
    assert "the check's own verdict" in refused("outcome-evidence", "blocked", *cite)
    verify("--", sys.executable, "-c", "raise SystemExit(126)")  # As a shell exits when it cannot run a command.
    assert "the check's own verdict" in refused("outcome-evidence", "blocked", *cite)
    verify("--", sys.executable, "-c", "raise SystemExit(3)")
    failing = receipt.read_bytes()
    receipt.write_text(json.dumps({**json.loads(failing), "exit_code": 0}))
    assert "the check's own verdict" in refused("outcome-evidence", "blocked", *cite)
    receipt.write_bytes(failing)
    (tmp_path / "copy.json").write_bytes(failing)  # Only the section's own receipt path counts.
    for args in ((), ("--reason", reason), ("--reason", "TBD", "--receipt", str(receipt)),
                 ("--reason", "One line.\nAnother line.", "--receipt", str(receipt)),
                 ("--reason", reason, "--requirement", "REQ-404"), ("--reason", reason, "--receipt", str(tmp_path / "none.json")),
                 ("--reason", reason, "--receipt", str(tmp_path / "copy.json"))):
        refused("outcome-evidence", "blocked", *args)
    refused("outcome-evidence", "disputed", "--reason", reason, "--requirement", "REQ-001", section="section-09-unknown")
    refused("outcome-unsupported", "started", "--reason", reason)

    code, payload = outcome("blocked", "--reason", f" {reason} ", "--receipt", str(receipt))
    assert code == 0, payload
    assert payload["event"]["reason"] == reason
    cited = payload["event"]["evidence"]["receipt"]
    assert (cited["path"], cited["outcome"], cited["exit_code"]) == (str(receipt), "failed", 3)
    assert cited["command"][-2:] == ["-c", "raise SystemExit(3)"]
    assert cited["sha256"] == hashlib.sha256(failing).hexdigest()
    dispute = ("--reason", "REQ-001 contradicts the caller contract.", "--requirement", "REQ-001")
    for stage, args in (("review", ("--notes", "Whole-change findings: none.")), ("disputed", dispute), ("blocked", cite)):
        assert "--stage started" in refused("section-unproven", stage, *args)  # Only the user's ruling replaces it.
    assert outcome("started")[0] == 0
    code, payload = outcome("disputed", *dispute)
    assert code == 0 and payload["event"]["evidence"] == {"requirement": "REQ-001"}, payload
    assert outcome("started")[0] == 0

    (target / "source.py").write_text("value = 2\n")
    refused("outcome-evidence", "blocked", *cite)
    verify("--", sys.executable, "-c", "raise SystemExit(3)", scope=())
    refused("outcome-evidence", "blocked", "--reason", reason, "--receipt", str(receipt.with_name("integration.json")))
    verify("--source", "attestation", "--outcome", "failed", "--evidence", "The check fails on my machine.")
    refused("outcome-evidence", "blocked", *cite)
    # A timed-out capture redacts its tails like any other; the token is joined at run time to stay out of the repository.
    token = "gh" + "p_" + "a1B2c3D4e5" * 4
    verify("--timeout", "2", "--", sys.executable, "-c",
           "import time; print('GITHUB_TOKEN=' + 'gh' + 'p_' + 'a1B2c3D4e5' * 4, flush=True); time.sleep(30)")
    assert json.loads(receipt.read_text())["stdout_tail"].rstrip() == "GITHUB_TOKEN=[REDACTED]"
    code, payload = outcome("blocked", *cite)
    assert code == 0, payload
    cited = payload["event"]["evidence"]["receipt"]
    assert (cited["outcome"], cited["exit_code"]) == ("timed_out", 124) and cited["seconds"] < 5, cited
    assert token not in receipt.read_text() + progress.read_text()

    (tmp_path / "state-first").mkdir()
    planning = ready(run, write_workspace(tmp_path / "state-first"))
    code, payload = run("implement-progress", "--planning-dir", str(planning), "--section", "section-01-trim",
                        "--stage", "blocked", "--reason", reason, "--requirement", "REQ-001")
    assert (code, payload["error_code"]) == (1, "outcome-unsupported"), payload


@DETACHED_POSIX_ONLY
def test_detached_plans_refuse_outcomes(tmp_path, capsys):
    run = cli(load_runtime(ROOT / "scripts/zagrosi_skills.py"), capsys)
    planning = make_plan(tmp_path / "plan")
    code, payload = run("implement-progress", "--planning-dir", str(planning), "--section", SECTION, "--stage", "blocked",
                        "--reason", "REQ-001 contradicts the caller contract.", "--requirement", "REQ-001",
                        "--implementation-root", str(tmp_path / "detached"))
    assert (code, payload["error_code"]) == (1, "outcome-unsupported"), payload
    assert not (planning / "implementation").exists()


def test_outcome_waits_for_compatibility_activation(tmp_path, capsys):
    run = cli(load_runtime(ROOT / "scripts/zagrosi_skills.py"), capsys)
    planning, target = workspace(tmp_path)
    (planning / "implementation").mkdir()  # Set up, but this section is not activated yet.
    (planning / "implementation/zagrosi_implement_config.json").write_text(json.dumps({
        "sections_dir": str((planning / "sections").resolve()), "target_dir": str(target.resolve()),
        "planning_dir": str(planning.resolve()),
        "test_command": "uv run pytest tests/test_labels.py", "runtime": "python-uv", "profile": "solo", "depth_mode": "lean",
    }))
    dispute = ("implement-progress", "--planning-dir", str(planning), "--section", SECTION, "--stage", "disputed",
               "--reason", "REQ-001 contradicts the caller contract.", "--requirement", "REQ-001")
    code, payload = run(*dispute)
    assert (code, payload["error_code"]) == (1, "section-not-activated") and "--section" in payload["error"], payload
    assert not (planning / "implementation/nicodeen-progress.json").exists()
    assert run("implement-setup", "--sections-dir", str(planning / "sections"), "--target-dir", str(target), "--flight", "off")[0] == 0
    assert run(*dispute)[0] == 0


def test_unproven_sections_never_complete_and_are_reported_apart(tmp_path, capsys):
    run = cli(load_runtime(ROOT / "scripts/zagrosi_skills.py"), capsys)
    planning, target = tmp_path / "plan", tmp_path / "repo"
    sections = write_non_topological_section_fixture(planning)
    index = sections / "index.md"
    index.write_text(index.read_text().replace("| section-01-foundation | section-03-storage |", "| section-01-foundation | none |"))
    (target / "src").mkdir(parents=True)
    (target / "check.py").write_text("raise SystemExit(4)\n")
    assert run("implement-setup", "--sections-dir", str(sections), "--target-dir", str(target), "--flight", "off")[0] == 0
    blocked, dependent, disputed = "section-01-foundation", "section-02-endpoints", "section-03-storage"
    reasons = {blocked: "The storage schema the endpoints need is undecided.", disputed: "REQ-001 contradicts the caller contract."}
    stop = f"stop: {blocked} is unproven"

    def progress(section: str, stage: str, *args: str) -> tuple[int, dict]:
        return run("implement-progress", "--planning-dir", str(planning), "--section", section, "--stage", stage, *args)

    def record(section: str) -> tuple[int, dict]:
        return run("implement-record-section", "--sections-dir", str(sections), "--target-dir", str(target),
                   "--section", section, "--review-status", "pass", "--verification-source", "attestation",
                   "--verification-outcome", "passed", "--verification", "Checked the storage contract by hand.", *MANUAL_WAIVER, "--flight", "off")

    def status() -> dict:
        return run("status", "--path", str(planning))[1]

    def layers() -> list[list[str]]:
        return run("parallel-plan", "--planning-dir", str(planning))[1]["layers"]

    def unproven_findings() -> dict[str, str]:
        code, payload = run("postflight", "--phase", "implement", "--planning-dir", str(planning), "--target-dir", str(target))
        assert code == 1 and "unproven-sections" in payload["blocking_gates"], payload
        return {finding["message"]: finding["code"] for finding in payload["diagnostics"]
                if finding["code"] in {"section-blocked", "section-disputed"}}

    run("implement-verify", "--planning-dir", str(planning), "--target-dir", str(target), "--section", blocked,
        "--", sys.executable, "check.py")
    receipt = planning / "implementation/verification" / f"{blocked}.json"
    assert progress(blocked, "blocked", "--reason", reasons[blocked], "--receipt", str(receipt))[0] == 0
    assert progress(disputed, "disputed", "--reason", reasons[disputed], "--requirement", "REQ-001")[0] == 0
    saved = status()
    assert {section: (entry["outcome"], entry["reason"]) for section, entry in saved["unproven_sections"].items()} == {
        blocked: ("blocked", reasons[blocked]), disputed: ("disputed", reasons[disputed])}
    assert saved["unproven_sections"][disputed]["evidence"] == {"requirement": "REQ-001"}
    # Never offered as work; with nothing else ready, next_section still brings back the stop guidance.
    assert (saved["completed_sections"], saved["ready_sections"], saved["next_section"]) == ([], [], blocked)
    # parallel-plan agrees: neither unproven section is scheduled, nor the one waiting on them.
    code, payload = run("parallel-plan", "--planning-dir", str(planning))
    assert (code, payload["layers"]) == (1, []), payload
    assert payload["blocked_or_cyclic"] == [blocked, dependent, disputed]
    assert set(payload["unproven_sections"]) == {blocked, disputed}
    for command in (("next-section", "--planning-dir", str(planning)),
                    ("implement-setup", "--sections-dir", str(sections), "--target-dir", str(target), "--flight", "off")):
        code, payload = run(*command)
        assert code == 0 and payload["next_action"].startswith(stop) and set(payload["commands"]) == {"postflight"}, payload
    assert saved["next_action"].startswith(stop)
    findings = unproven_findings()
    assert sorted(findings.values()) == ["section-blocked", "section-disputed"]
    assert any(reasons[blocked] in message and "check.py` exited 4" in message for message in findings), findings

    (target / "src" / f"{blocked}.py").write_text("schema = None\n")
    saved = status()  # A later edit leaves the outcome standing until the user rules.
    assert saved["resume"]["evidence_current"] is False and saved["next_action"].startswith(stop), saved["resume"]

    assert progress(disputed, "started")[0] == 0
    saved = status()
    assert set(saved["unproven_sections"]) == {blocked}
    assert (saved["ready_sections"], saved["next_section"]) == ([disputed], disputed)
    assert layers() == [[disputed]]
    code, payload = record(disputed)
    assert (code, payload["next_section"]) == (0, blocked), payload
    assert payload["entry"]["next_action"].startswith(stop)
    assert set(payload["entry"]["commands"]) == {"postflight"}
    saved = status()
    assert (saved["completed_sections"], saved["blocked_sections"]) == ([disputed], {dependent: [blocked]})
    assert set(saved["unproven_sections"]) == {blocked} and saved["next_action"].startswith(stop)
    assert layers() == []
    code, payload = progress(disputed, "blocked", "--reason", reasons[blocked], "--requirement", "REQ-001")
    assert (code, payload["error_code"]) == (1, "outcome-evidence"), payload
    assert list(unproven_findings().values()) == ["section-blocked"]

    for code, payload in (record(blocked), progress(blocked, "review", "--notes", "Whole-change findings: none.")):
        assert (code, payload["error_code"]) == (1, "section-unproven"), payload
    assert progress(blocked, "started")[0] == 0
    assert record(blocked)[0] == 0
    saved = status()
    assert saved["unproven_sections"] == {} and saved["next_section"] == dependent
    assert layers() == [[dependent]]


@pytest.mark.parametrize("loosen", ["skip", "hidden"])
def test_unproven_stop_still_faces_the_test_integrity_scan(tmp_path, capsys, loosen):
    run = cli(load_runtime(ROOT / "scripts/zagrosi_skills.py"), capsys)
    planning, repo = make_plan(tmp_path / "plan"), tmp_path / "repo"
    test_file = repo / "tests/test_labels.py"
    test_file.parent.mkdir(parents=True)
    test_file.write_text("def test_trim_edges():\n    assert ' Ada '.strip() == 'Ada'\n")
    for argv in (("init", "-q"), ("add", "-A"), ("commit", "-qm", "initial")):
        git(repo, *argv)
    assert run("implement-setup", "--sections-dir", str(planning / "sections"), "--target-dir", str(repo), "--flight", "off")[0] == 0
    if loosen == "skip":
        add_skip(repo)
    else:  # Gutted behind assume-unchanged, the test is gone from `git status` but not from the scan.
        hide(repo, "assume-unchanged", "tests/test_labels.py")
        test_file.write_text("def test_trim_edges():\n    pass\n")
        assert git(repo, "status", "--porcelain").stdout == b""
    assert run("implement-progress", "--planning-dir", str(planning), "--section", SECTION, "--stage", "disputed",
               "--reason", "REQ-001 contradicts the caller contract.", "--requirement", "REQ-001")[0] == 0
    code, payload = run("postflight", "--phase", "implement", "--planning-dir", str(planning), "--target-dir", str(repo))
    assert code == 1 and {"unproven-sections", "test-integrity"} <= set(payload["blocking_gates"]), payload["blocking_gates"]
    if loosen == "hidden":
        gate = next(gate for gate in payload["gates"] if gate["name"] == "test-integrity")
        assert "hidden-index-state" in {flag["kind"] for flag in gate["payload"]["flags"]}, gate["payload"]


def test_unproven_sections_print_apart(tmp_path, capsys):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning, target = make_plan(tmp_path / "plan"), tmp_path / "repo"
    target.mkdir()
    reason = "REQ-001 contradicts the caller contract."
    for command in (("implement-setup", "--sections-dir", str(planning / "sections"), "--target-dir", str(target), "--flight", "off"),
                    ("implement-progress", "--planning-dir", str(planning), "--section", SECTION, "--stage", "disputed",
                     "--reason", reason, "--requirement", "REQ-001")):
        assert forge.entrypoint.main(list(command)) == 0
    capsys.readouterr()
    for command in (("status", "--path", str(planning)),
                    ("postflight", "--phase", "implement", "--planning-dir", str(planning), "--target-dir", str(target))):
        forge.entrypoint.main([*command, "--pretty"])
        lines = capsys.readouterr().out.splitlines()
        assert lines.count(f"Unproven: {SECTION} disputed: {reason} [REQ-001]") == 1, lines


def test_attest_build_names_unproven_sections(tmp_path, capsys):
    run = cli(load_runtime(ROOT / "scripts/zagrosi_skills.py"), capsys)
    repo = new_repository(tmp_path / "repo")
    reason = "REQ-001 contradicts the caller contract."
    assert run("implement-progress", "--planning-dir", str(repo / PLAN), "--section", SECTION, "--stage", "disputed",
               "--reason", reason, "--requirement", "REQ-001")[0] == 0
    commit(repo)
    code, payload = run("attest-build", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))
    assert (code, payload["error_code"]) == (1, "unproven-sections"), payload
    assert f"{SECTION} disputed: {reason}" in payload["error"] and "ask the user to rule" in payload["error"], payload
