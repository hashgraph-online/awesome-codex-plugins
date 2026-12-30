"""Completion evidence has explicit provenance, outcomes, and current inputs."""

import json
from pathlib import Path
import shlex
import subprocess
import sys
import time

import pytest

from forge_test_helpers import MANUAL_WAIVER, ROOT, declare_test_command, seed_red, write_test_command
from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan


def passing_plan(path: Path, depth: str = "lean") -> Path:
    """A plan declaring the passing argv these receipts capture as its test_command."""
    planning = make_plan(path, depth)
    declare_test_command(planning, sys.executable, "-c", "pass")
    return planning


@pytest.fixture
def workspace(tmp_path):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning = passing_plan(tmp_path / "plan")
    target = tmp_path / "repo"
    target.mkdir()
    (target / "source.py").write_text("value = 1\n")
    return forge, planning, target


def invoke(workspace, capsys, *args):
    forge, planning, target = workspace
    code = forge.entrypoint.main(list(args))
    return code, json.loads(capsys.readouterr().out)


def verify_args(workspace, *args):
    _, planning, target = workspace
    return ["implement-verify", "--planning-dir", str(planning), "--target-dir", str(target), *args]


def record_args(workspace, *args):
    _, planning, target = workspace
    return ["implement-record-section", "--sections-dir", str(planning / "sections"), "--target-dir", str(target),
            "--section", SECTION, "--review-status", "pass", "--flight", "off", *args]


@pytest.mark.parametrize("text", ["pytest: FAILED (3 failures)", "pytest passed", "pytest -q"])
def test_free_text_never_establishes_completion(workspace, capsys, text):
    code, result = invoke(workspace, capsys, *record_args(workspace, "--verification", text))
    assert code == 1 and not result["success"]
    assert workspace[0].state.completed_sections(workspace[1]) == set()


@pytest.mark.parametrize("outcome", ["failed", "timed_out", "skipped", "pending"])
@pytest.mark.parametrize("source", ["attestation", "inspection"])
def test_explicit_unsuccessful_outcomes_cannot_close_a_section(workspace, capsys, source, outcome):
    code, result = invoke(workspace, capsys, *record_args(
        workspace, "--verification", "Everything passed", "--verification-source", source, "--verification-outcome", outcome))
    assert code == 1 and not result["success"]


@pytest.mark.parametrize("source", ["attestation", "inspection"])
def test_manual_evidence_retains_its_source(workspace, capsys, source):
    code, result = invoke(workspace, capsys, *record_args(
        workspace, "--verification", "Checked Unicode and empty-label cases", "--verification-source", source,
        "--verification-outcome", "passed", *MANUAL_WAIVER))
    assert code == 0
    assert result["record"]["verification_result"]["source"] == source
    assert "exit_code" not in result["record"]["verification_result"]


@pytest.mark.parametrize("exit_code", [0, 3])
def test_captured_exit_status_overrides_output_text(workspace, capsys, exit_code):
    check = [sys.executable, "-c", f"print('passed'); raise SystemExit({exit_code})"]
    seed_red(workspace[1], SECTION, check)
    code, result = invoke(workspace, capsys, *verify_args(workspace, "--section", SECTION, "--", *check))
    assert (code == 0) is (exit_code == 0)
    assert result["exit_code"] == exit_code
    code, record = invoke(workspace, capsys, *record_args(workspace, "--verification-receipt", result["receipt_path"]))
    assert (code == 0) is (exit_code == 0)
    if exit_code == 0:
        assert record["record"]["verification_result"]["source"] == "captured"


def test_integration_receipt_runs_declared_test_command(workspace, capsys):
    forge, planning, target = workspace
    declare_test_command(planning, "PYTHONHASHSEED=0", "python3", "-c", "pass")
    for selectors in (["--section", SECTION, "--integration"], []):
        code, refused = invoke(workspace, capsys, *verify_args(workspace, *selectors, "--", sys.executable, "-c", "print('subset')"))
        assert code == 1 and "declared test_command" in refused["error"], refused
        assert not (planning / "implementation/verification").exists()
    # Leading NAME=value words are not argv; the declared program may run from another Python path.
    code, result = invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass"))
    assert code == 0 and forge.verification.integration_report(planning, target)["success"], result
    path = Path(result["receipt_path"])
    path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")),
                                "command": [sys.executable, "-c", "print('subset')"]}), encoding="utf-8")
    report = forge.verification.integration_report(planning, target)
    assert not report["success"] and "declared test_command" in report["error"]


def test_shell_syntax_in_test_command_cannot_bind(workspace, capsys):
    # Its literal words would run only the first program, which passes without running the suite.
    forge, planning, target = workspace
    write_test_command(planning, f"{shlex.join([sys.executable, '-c', 'pass'])} && npm run test")
    code, refused = invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass", "&&", "npm", "run", "test"))
    assert code == 1 and "shell syntax '&&'" in refused["error"], refused
    # A started plan learns what changing test_command costs.
    assert "re-verify and re-record each section" in refused["error"]
    assert not (planning / "implementation/verification").exists()


@pytest.mark.parametrize(("declared", "argv"), [
    ("PYTHONHASHSEED=0 python3 -c pass", (["PYTHONHASHSEED=0"], ["python3", "-c", "pass"])),
    ("pytest -k 'x|y' 'a b'", ([], ["pytest", "-k", "x|y", "a b"])),
    ('sh -c "cd web && npm test"', ([], ["sh", "-c", "cd web && npm test"])),
    (r".\gradlew.bat test", ([], [r".\gradlew.bat", "test"])),
    (r".venv\Scripts\python -m pytest tests\unit", ([], [r".venv\Scripts\python", "-m", "pytest", r"tests\unit"])),
    (r"python -m pytest tests\unit\test_x.py", ([], ["python", "-m", "pytest", r"tests\unit\test_x.py"])),
    (r"'C:\Program Files\Python\python.exe' -m pytest", ([], [r"C:\Program Files\Python\python.exe", "-m", "pytest"])),
])
def test_declared_test_command_reads_as_literal_argv(declared, argv):
    # Leading NAME=value words are for the host shell; the rest is the argv a receipt must run.
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    assert forge.verification.declared_command(declared) == argv


@pytest.mark.parametrize(("declared", "error"), [
    ("cd web && npm run test", "shell syntax '&&'"), ("npm test | tee log", "shell syntax '|'"),
    ("pytest; true", "shell syntax ';'"), ("pytest > out.txt", "shell syntax '>'"),
    ("pytest 2>&1", "shell syntax '>&'"), ("(cd web; npm test)", "shell syntax '('"),
    ("npm test &", "shell syntax '&'"), ('pytest "unterminated', "not literal argv"),
    ("PYTHONPATH=src", "names no command"), ("", "names no command"),
])
def test_unbindable_test_command_is_refused(declared, error):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    with pytest.raises(ValueError, match=error.replace("(", r"\(").replace("|", r"\|")):
        forge.verification.declared_command(declared)


@pytest.mark.parametrize("declared", [
    r"pytest tests/unit\ tests", "pytest tests/unit\\\ttests", "pytest \\\n  tests/unit", r"pytest -k \$HOME",
    r"pytest -k \`id\`", r'sh -c "npm test -- --grep \"login flow\""', r"pytest -k it\'s",
    r"python \\server\share\check.py", "pytest tests\\", r"pytest 'tests/unit\ tests'",
])
def test_shell_backslash_escape_is_refused(declared):
    # Backslashes stay literal for Windows paths, so argv would split or quote these unlike a shell; fail closed.
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    with pytest.raises(ValueError, match="has a backslash escape"):
        forge.verification.declared_command(declared)


@pytest.mark.parametrize(("command", "declared", "binds"), [
    (["/usr/bin/python3.12", "-m", "pytest"], ["python", "-m", "pytest"], True),
    (["python3.13t", "-m", "pytest"], ["python3", "-m", "pytest"], True),
    ([r"C:\tools\gradlew.BAT", "test"], [r".\gradlew.bat", "test"], True),
    (["/opt/bin/uv", "run", "pytest"], ["uv", "run", "pytest"], True),
    (["pypy3", "-m", "pytest"], ["python", "-m", "pytest"], False),
    (["py", "-m", "pytest"], ["python", "-m", "pytest"], False),
    (["Pytest"], ["pytest"], False),
    (["uvx", "pytest"], ["uv", "run", "pytest"], False),
    (["python", "-m", "pytest", "tests/test_a.py"], ["python", "-m", "pytest"], False),
    (["python", "-m", "pytest"], ["python", "-m", "pytest", "-x"], False),
])
def test_only_program_location_suffix_or_python_version_may_differ(command, declared, binds):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    assert forge.verification.runs_declared_command(command, declared) is binds


def test_timeout_is_saved_and_cannot_complete(workspace, capsys):
    declare_test_command(workspace[1], sys.executable, "-c", "import time; time.sleep(10)")
    code, result = invoke(workspace, capsys, *verify_args(workspace, "--timeout", "0.1", "--", sys.executable,
                                                        "-c", "import time; time.sleep(10)"))
    assert code == 1 and result["outcome"] == "timed_out"
    assert json.loads(Path(result["receipt_path"]).read_text())["outcome"] == "timed_out"


@pytest.mark.parametrize("change", ["edit", "add", "remove", "contract", "linked"])
def test_changed_inputs_invalidate_final_receipt(workspace, capsys, change):
    forge, planning, target = workspace
    detail = planning / "detail.md"
    detail.write_text("REQ-001: Preserve Unicode.\n")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + "\nSee [detail](../detail.md).\n")
    code, _ = invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass"))
    assert code == 0
    assert forge.verification.integration_report(planning, target)["success"]
    if change == "edit":
        (target / "source.py").write_text("value = 2\n")
    elif change == "add":
        (target / "new.py").write_text("new = True\n")
    elif change == "remove":
        (target / "source.py").unlink()
    elif change == "contract":
        section.write_text(section.read_text().replace("value.strip()", "value.lower()"))
    else:
        detail.write_text("REQ-001: Reject Unicode.\n")
    assert not forge.verification.integration_report(planning, target)["success"]


def test_postflight_requires_and_reuses_integration_receipt(workspace, capsys, monkeypatch):
    forge, planning, target = workspace
    code, _ = invoke(workspace, capsys, *record_args(workspace, "--verification", "Targeted cases passed",
                                                  "--verification-source", "attestation", "--verification-outcome", "passed",
                                                  *MANUAL_WAIVER))
    assert code == 0
    args = ["postflight", "--phase", "implement", "--planning-dir", str(planning), "--target-dir", str(target), "--strict"]
    code, result = invoke(workspace, capsys, *args)
    assert code == 1 and "integration-verification" in result["blocking_gates"]
    code, _ = invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass"))
    assert code == 0
    monkeypatch.setattr(forge.verification, "run_check", lambda *a: pytest.fail("Postflight repeated verification"))
    for _ in range(2):
        code, result = invoke(workspace, capsys, *args)
        assert code == 0 and result["success"]


def test_one_full_run_can_record_section_and_final_integration(workspace, capsys, monkeypatch):
    forge, planning, target = workspace
    seed_red(planning, SECTION, [sys.executable, "-c", "pass"])
    code, result = invoke(workspace, capsys, *verify_args(workspace, "--section", SECTION, "--integration", "--",
                                                        sys.executable, "-c", "pass"))
    assert code == 0 and result["integration_receipt_path"]
    monkeypatch.setattr(forge.verification, "run_check", lambda *a: pytest.fail("Repeated full suite"))
    code, _ = invoke(workspace, capsys, *record_args(workspace, "--verification-receipt", result["receipt_path"]))
    assert code == 0
    code, result = invoke(workspace, capsys, "postflight", "--phase", "implement", "--planning-dir", str(planning),
                          "--target-dir", str(target), "--strict")
    assert code == 0 and result["integration_verification"]["source"] == "captured"


@pytest.mark.parametrize("override", [False, True])
def test_postflight_uses_saved_target_from_another_directory(workspace, capsys, monkeypatch, tmp_path, override):
    forge, planning, saved = workspace
    config = planning / "implementation/zagrosi_implement_config.json"
    config.parent.mkdir()
    config.write_text(json.dumps({"target_dir": str(saved)}))
    target = tmp_path / "explicit target" if override else saved
    target.mkdir(exist_ok=True)
    current = tmp_path / "unrelated current directory"
    current.mkdir()
    monkeypatch.chdir(current)
    active = forge, planning, target
    seed_red(planning, SECTION, [sys.executable, "-c", "pass"])
    code, verified = invoke(active, capsys, *verify_args(active, "--section", SECTION, "--integration", "--",
                                                        sys.executable, "-c", "pass"))
    assert code == 0
    assert invoke(active, capsys, *record_args(active, "--verification-receipt", verified["receipt_path"]))[0] == 0
    diff = tmp_path / "empty.diff"
    diff.write_text("")
    seen = []
    original = forge.gates.run_internal_gate_batch

    def collect(jobs):
        seen.extend(command[command.index("--repo") + 1] for _, command, _ in jobs if "--repo" in command)
        return original(jobs)

    monkeypatch.setattr(forge.gates, "run_internal_gate_batch", collect)
    args = ["postflight", "--phase", "implement", "--planning-dir", str(planning), "--strict", "--diff-file", str(diff),
            "--section-file", str(planning / "sections" / f"{SECTION}.md")]
    if override:
        args.extend(["--target-dir", str(target)])
    code, result = invoke(active, capsys, *args)
    assert code == 0 and result["integration_verification"]["success"]
    assert result["target_dir"] == str(target)
    assert seen == [str(target), str(target)]


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
def test_generated_reports_preserve_receipt_but_nested_source_changes_do_not(tmp_path, capsys, depth):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning = passing_plan(tmp_path / "planning with spaces", depth)
    source = planning / "implementation/source with spaces.py"
    source.parent.mkdir()
    source.write_text("value = 1\n")
    workspace = forge, planning, tmp_path
    seed_red(planning, SECTION, [sys.executable, "-c", "pass"])
    code, result = invoke(workspace, capsys, *verify_args(workspace, "--section", SECTION, "--integration", "--",
                                                        sys.executable, "-c", "pass"))
    assert code == 0
    code, _ = invoke(workspace, capsys, *record_args(workspace, "--verification-receipt", result["receipt_path"]))
    assert code == 0
    code, result = invoke(workspace, capsys, "postflight", "--phase", "implement", "--planning-dir", str(planning),
                          "--target-dir", str(tmp_path), "--strict", "--write-report")
    assert code == 0 and result["integration_verification"]["success"]
    assert forge.verification.integration_report(planning, tmp_path)["success"]
    source.write_text("value = 2\n")
    assert not forge.verification.integration_report(planning, tmp_path)["success"]


def test_verifier_never_executes_plan_text_or_rewrites_child_arguments(workspace, capsys):
    _, planning, target = workspace
    declare_test_command(planning, "touch", "SHOULD_NOT_EXIST")
    code, _ = invoke(workspace, capsys, *verify_args(workspace))
    assert code == 1 and not (target / "SHOULD_NOT_EXIST").exists()
    argv = (sys.executable, "-c", "import sys; print(sys.argv[1:])", "$(touch SHOULD_NOT_EXIST)", "--pretty", "--full-output")
    declare_test_command(planning, *argv)
    code, result = invoke(workspace, capsys, *verify_args(workspace, "--", *argv))
    assert code == 0 and "$(touch SHOULD_NOT_EXIST)" in result["stdout_tail"]
    assert "--pretty" in result["stdout_tail"] and "--full-output" in result["stdout_tail"]
    assert not (target / "SHOULD_NOT_EXIST").exists()


def test_failed_new_execution_replaces_prior_passing_receipt(workspace, capsys, tmp_path):
    forge, planning, target = workspace
    status = tmp_path / "status"
    check = (sys.executable, "-c", "import sys; sys.exit(int(open(sys.argv[1]).read()))", str(status))
    declare_test_command(planning, *check)
    status.write_text("0")
    assert invoke(workspace, capsys, *verify_args(workspace, "--", *check))[0] == 0
    status.write_text("3")
    code, result = invoke(workspace, capsys, *verify_args(workspace, "--", *check))
    assert code == 1 and result["outcome"] == "failed"
    assert not forge.verification.integration_report(planning, target)["success"]
    missing = str(target / "missing-executable")
    declare_test_command(planning, missing)
    code, result = invoke(workspace, capsys, *verify_args(workspace, "--", missing))
    assert code == 1 and result["outcome"] == "failed"


def test_interrupted_execution_leaves_pending_receipt(workspace, capsys, monkeypatch):
    forge, planning, target = workspace
    assert invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass"))[0] == 0
    def interrupt(*args):
        raise KeyboardInterrupt
    monkeypatch.setattr(forge.verification, "run_check", interrupt)
    with pytest.raises(KeyboardInterrupt):
        invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass"))
    report = forge.verification.integration_report(planning, target)
    assert not report["success"] and report["outcome"] == "pending"


def test_receipt_cannot_hide_explicit_failed_outcome(workspace, capsys):
    _, result = invoke(workspace, capsys, *verify_args(workspace, "--section", SECTION, "--", sys.executable, "-c", "pass"))
    code, record = invoke(workspace, capsys, *record_args(workspace, "--verification-receipt", result["receipt_path"],
                                                       "--verification-outcome", "failed"))
    assert code == 1 and "not both" in record["error"]


def test_git_ignored_cache_does_not_invalidate_receipt(workspace, capsys):
    forge, planning, target = workspace
    subprocess.run(["git", "init", str(target)], check=True, capture_output=True)
    (target / ".gitignore").write_text("cache/\n")
    code, _ = invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass"))
    assert code == 0
    (target / "cache").mkdir()
    (target / "cache/result").write_text("derived")
    assert forge.verification.integration_report(planning, target)["success"]
    (target / "new-source.py").write_text("value = 3\n")
    assert not forge.verification.integration_report(planning, target)["success"]


@pytest.mark.parametrize("tracked", [False, True])
def test_ignored_nested_target_still_binds_untracked_source(tmp_path, capsys, tracked):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    repository = tmp_path / "ancestor"
    subprocess.run(["git", "init", str(repository)], check=True, capture_output=True)
    (repository / ".gitignore").write_text("scratch/\n")
    target = repository / "scratch/workspace"
    target.mkdir(parents=True)
    source = target / "source.py"
    source.write_text("value = 1\n")
    if tracked:
        (target / "tracked.py").write_text("tracked = True\n")
        subprocess.run(["git", "add", "-f", "scratch/workspace/tracked.py"], cwd=repository, check=True, capture_output=True)
    planning = passing_plan(tmp_path / "plan")
    workspace = forge, planning, target
    assert invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass"))[0] == 0
    assert forge.verification.integration_report(planning, target)["success"]
    source.write_text("value = 2\n")
    assert not forge.verification.integration_report(planning, target)["success"]


def test_nested_target_keeps_its_own_ignore_rules(tmp_path, capsys):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    repository = tmp_path / "ancestor"
    subprocess.run(["git", "init", str(repository)], check=True, capture_output=True)
    target = repository / "workspace"
    target.mkdir()
    (target / ".gitignore").write_text("*\n!.gitignore\n!source.py\n")
    (target / "source.py").write_text("value = 1\n")
    planning = passing_plan(tmp_path / "plan")
    workspace = forge, planning, target
    assert invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass"))[0] == 0
    (target / "derived.bin").write_bytes(b"cache")
    assert forge.verification.integration_report(planning, target)["success"]
    (target / "source.py").write_text("value = 2\n")
    assert not forge.verification.integration_report(planning, target)["success"]


@pytest.mark.parametrize("artifact", ["quality-gates.md", "codex-integration-notes.md", "codex-research.md",
                                      "codex-interview.md", "codex-evidence.md"])
def test_external_authoritative_artifact_changes_invalidate_final_receipt(workspace, capsys, artifact):
    forge, planning, target = workspace
    path = planning / artifact
    path.write_text("Approved checks: unit tests only.\n")
    assert invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass"))[0] == 0
    assert forge.verification.integration_report(planning, target)["success"]
    path.write_text("Require security and integration checks.\n")
    assert not forge.verification.integration_report(planning, target)["success"]


def test_source_changed_during_verification_cannot_pass(workspace, capsys):
    writer = (sys.executable, "-c", "from pathlib import Path; Path('source.py').write_text('value = 2')")
    declare_test_command(workspace[1], *writer)
    code, result = invoke(workspace, capsys, *verify_args(workspace, "--", *writer))
    assert code == 1 and result["outcome"] == "failed"


@pytest.mark.parametrize("phase", ["project", "plan"])
def test_failed_required_setup_gate_returns_failure_and_preserves_artifacts(workspace, capsys, monkeypatch, phase):
    forge, planning, target = workspace
    failure = {"success": False, "blocking_gates": ["doctor"]}
    monkeypatch.setattr(forge.flights, f"{phase}_preflight_report", lambda *a: failure)
    args = (["project-setup", "--brief", "Build a labels API", "--planning-dir", str(target)] if phase == "project" else
            ["plan-setup", "--file", str(planning / "spec.md")])
    code, result = invoke(workspace, capsys, *args)
    assert code == 1 and not result["success"]
    assert result["artifacts_created"] is True
    assert Path(result["state_dir"] if phase == "project" else result["config_path"]).exists()


@pytest.fixture
def serialization_lock(workspace, monkeypatch):
    original = workspace[0].storage.file_lock
    # Exercise the real OS lock without the full contention wait per case.
    monkeypatch.setattr(workspace[0].storage, "file_lock", lambda path: original(path, timeout_seconds=0))
    return original


@pytest.mark.parametrize("scope", ["integration", "section", "both", "manual"])
def test_serialization_refuses_held_state_lock_without_writes_or_execution(
        workspace, capsys, tmp_path, serialization_lock, scope):
    _, planning, _ = workspace
    assert invoke(workspace, capsys, *verify_args(
        workspace, "--section", SECTION, "--integration", "--", sys.executable, "-c", "pass"))[0] == 0
    receipts = planning / "implementation/verification"
    before = {path: path.read_bytes() for path in receipts.glob("*.json")}
    marker = tmp_path / "child-ran"
    selectors = [] if scope == "integration" else ["--section", SECTION]
    if scope in {"both", "manual"}:
        selectors.append("--integration")
    evidence = (["--source", "inspection", "--outcome", "passed", "--evidence", "Manual caller inspection"]
                if scope == "manual" else ["--", sys.executable, "-c",
                "import pathlib,sys; pathlib.Path(sys.argv[1]).touch(); raise SystemExit(3)", str(marker)])

    with serialization_lock(planning / "implementation/.mutable-state"):
        code, result = invoke(workspace, capsys, *verify_args(workspace, *selectors, *evidence))
        assert code == 1 and not result["success"]
        assert "Timed out waiting for state lock" in result["error"]
        assert {path: path.read_bytes() for path in receipts.glob("*.json")} == before
        assert not marker.exists()


def test_serialization_blocks_competing_verify_and_record_during_capture(
        workspace, capsys, monkeypatch, serialization_lock):
    forge, planning, _ = workspace
    capture = forge.verification.run_check
    attempted = []

    def inspect_capture(*args):
        receipt = forge.verification.receipt_path(planning, SECTION)
        pending = receipt.read_bytes()
        assert json.loads(pending)["outcome"] == "pending"
        for command in (
            verify_args(workspace, "--section", SECTION, "--source", "inspection",
                        "--outcome", "passed", "--evidence", "Competing caller inspection"),
            record_args(workspace, "--verification-source", "inspection", "--verification-outcome",
                        "passed", "--verification", "Competing caller inspection"),
        ):
            code, result = invoke(workspace, capsys, *command)
            attempted.append(command[0])
            assert code == 1 and "Timed out waiting for state lock" in result["error"]
            assert receipt.read_bytes() == pending
        return capture(*args)

    monkeypatch.setattr(forge.verification, "run_check", inspect_capture)
    code, result = invoke(workspace, capsys, *verify_args(
        workspace, "--section", SECTION, "--integration", "--", sys.executable, "-c", "pass"))
    assert code == 0 and result["outcome"] == "passed"
    assert attempted == ["implement-verify", "implement-record-section"]
    assert forge.verification.integration_report(planning, workspace[2])["success"]


def test_serialization_keeps_other_plans_independent(workspace, capsys, tmp_path, monkeypatch, serialization_lock):
    forge, _, target = workspace
    other = passing_plan(tmp_path / "other-plan")
    capture = forge.verification.run_check

    def inspect_capture(*args):
        other_workspace = forge, other, target
        code, result = invoke(other_workspace, capsys, *verify_args(
            other_workspace, "--source", "inspection", "--outcome", "passed",
            "--evidence", "Independent plan caller inspection"))
        assert code == 0 and result["outcome"] == "passed"
        return capture(*args)

    monkeypatch.setattr(forge.verification, "run_check", inspect_capture)
    assert invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass"))[0] == 0
    assert forge.verification.integration_report(other, target)["success"]


@pytest.mark.parametrize("error", [KeyboardInterrupt, OSError])
def test_serialization_releases_lock_after_capture_error(workspace, capsys, monkeypatch, serialization_lock, error):
    forge, planning, target = workspace
    capture = forge.verification.run_check

    def fail_capture(*args):
        raise error("Interrupted capture")

    monkeypatch.setattr(forge.verification, "run_check", fail_capture)
    args = verify_args(workspace, "--", sys.executable, "-c", "pass")
    if error is KeyboardInterrupt:
        with pytest.raises(KeyboardInterrupt):
            invoke(workspace, capsys, *args)
    else:
        assert invoke(workspace, capsys, *args)[0] == 1
    assert forge.verification.integration_report(planning, target)["outcome"] == "pending"
    monkeypatch.setattr(forge.verification, "run_check", capture)
    code, result = invoke(workspace, capsys, *args)
    assert code == 0 and result["outcome"] == "passed"


def test_serialization_covers_both_final_receipt_writes(workspace, capsys, monkeypatch, serialization_lock):
    forge, planning, _ = workspace
    write = forge.storage.write_json
    published = []

    def inspect_write(path, value):
        if path.parent == planning / "implementation/verification" and value.get("outcome") == "passed":
            with pytest.raises(TimeoutError):
                with serialization_lock(planning / "implementation/.mutable-state", timeout_seconds=0):
                    pass
            published.append(path.name)
        return write(path, value)

    monkeypatch.setattr(forge.storage, "write_json", inspect_write)
    code, result = invoke(workspace, capsys, *verify_args(
        workspace, "--section", SECTION, "--integration", "--", sys.executable, "-c", "pass"))
    assert code == 0 and result["outcome"] == "passed"
    assert published == [f"{SECTION}.json", "integration.json"]


def fake(*parts):
    """Fake credentials are joined at run time, so no whole token sits in the repository."""
    return "".join(parts)


SECRETS = {
    "github": fake("gh", "p_", "a1B2c3D4e5" * 4),
    "anthropic": fake("sk-", "ant-", "api03-", "Xy9" * 10),
    "aws_id": fake("AK", "IA", "ABCDEFGHIJKLMNOP"),
    "aws_secret": fake("wJalrXUtnF", "EMI/K7MDEN", "G/bPxRfiCY", "zzzzzzzzzz"),
    "google": fake("AI", "za", "Sy" * 17, "Q"),
    "slack": fake("xo", "xb-", "1234567890-", "abcdefghij"),
    "jwt": fake("ey", "JhbGciOiJIUzI1NiJ9.", "ey", "JzdWIiOiIxMjM0NTY3ODkwIn0.", "SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV"),
    "bearer": fake("tok", "EnV4lue", "1234567890"),
    "password": fake("hunter2", "-correct-horse"),
    "url_password": fake("s3cr3t", "PassWord"),
    "api_key": fake("live", "-key-", "0123456789"),
    "key_body": fake("MIIEow", "IBAAKCAQEA", "q" * 48),
}
SECRET_OUTPUT = "\n".join([
    "tests/test_api.py::test_token_refresh FAILED",
    "E       assert {'token': None} == {'token': 'abc'}",
    f"GITHUB_TOKEN={SECRETS['github']}",
    f"export AWS_SECRET_ACCESS_KEY={SECRETS['aws_secret']}",
    f'{{"api_key": "{SECRETS["api_key"]}", "user": "ada"}}',
    f'{{"private_key": "-----BEGIN PRIVATE KEY-----\\n{SECRETS["key_body"]}\\n-----END PRIVATE KEY-----\\n"}}',
    f"> Authorization: Bearer {SECRETS['bearer']}",
    f"remote: https://ada:{SECRETS['url_password']}@git.example.com/repo.git",
    f"retry --password={SECRETS['password']} apiKey={SECRETS['api_key']}",
    f"DB_PASSWORD={SECRETS['password']} PATH=/usr/bin:/bin PWD=/work max_tokens=4096 TOKEN_FILE=/run/secrets/token",
    "-----BEGIN RSA PRIVATE KEY-----", SECRETS["key_body"], SECRETS["key_body"], "-----END RSA PRIVATE KEY-----",
    f"seen: {SECRETS['anthropic']} {SECRETS['aws_id']} {SECRETS['google']} {SECRETS['slack']} {SECRETS['jwt']}",
    "1 failed, 3 passed in 0.12s",
]) + "\n"
# The child copies bytes, so a captured tail ends its lines as the input does on every platform.
PRINT_FILES = ("import sys; sys.stdout.buffer.write(open('out.txt', 'rb').read()); "
               "sys.stderr.buffer.write(open('err.txt', 'rb').read()); raise SystemExit(1)")


def capture_files(workspace, capsys, stdout, stderr):
    _, _, target = workspace
    (target / "out.txt").write_bytes(stdout.encode())
    (target / "err.txt").write_bytes(stderr.encode())
    command = [sys.executable, "-c", PRINT_FILES]
    code, result = invoke(workspace, capsys, *verify_args(workspace, "--section", SECTION, "--", *command))
    receipt = json.loads(Path(result["receipt_path"]).read_text())
    assert code == 1 and receipt["outcome"] == "failed" and receipt["command"] == command
    return result, receipt


def test_receipts_redact_secrets_and_keep_failure_evidence(workspace, capsys):
    stderr = f"Traceback (most recent call last):\nValueError: rejected credentials for ada with password: {SECRETS['password']}\n"
    result, receipt = capture_files(workspace, capsys, SECRET_OUTPUT, stderr)
    for stored in (json.dumps(receipt), json.dumps(result)):
        assert [name for name, secret in SECRETS.items() if secret in stored] == []
    for evidence in ("tests/test_api.py::test_token_refresh FAILED", "assert {'token': None} == {'token': 'abc'}",
                     "GITHUB_TOKEN=[REDACTED]", "AWS_SECRET_ACCESS_KEY=[REDACTED]",
                     '{"api_key": "[REDACTED]", "user": "ada"}', '{"private_key": "[REDACTED]\\n"}',
                     "> Authorization: Bearer [REDACTED]", "https://ada:[REDACTED]@git.example.com/repo.git",
                     "retry --password=[REDACTED] apiKey=[REDACTED]",
                     "DB_PASSWORD=[REDACTED] PATH=/usr/bin:/bin PWD=/work max_tokens=4096 TOKEN_FILE=/run/secrets/token",
                     "\n[REDACTED]\nseen: " + " ".join(["[REDACTED]"] * 5) + "\n1 failed, 3 passed in 0.12s\n"):
        assert evidence in receipt["stdout_tail"] and evidence in result["stdout_tail"]
    assert receipt["stderr_tail"].endswith("ValueError: rejected credentials for ada with password: [REDACTED]\n")


def test_redaction_catches_keys_cut_by_the_tail_limit(workspace, capsys):
    body = "\n".join(fake("MIIEvQ", "IBADAN", "B" * 52) for _ in range(60))
    stdout = f"-----BEGIN PRIVATE KEY-----\n{body}\n-----END PRIVATE KEY-----\nFAILED tests/test_keys.py::test_load\n"
    stderr = ("FAILED tests/test_keys.py::test_dump\n-----BEGIN OPENSSH PRIVATE KEY-----\n"
              + fake("b3BlbnNz", "aC1rZXktdjEAAAAA") + "\nAAAABG5vbmUAAAAEbm9uZQ\n")
    _, receipt = capture_files(workspace, capsys, stdout, stderr)
    assert receipt["stdout_truncated"] is True
    assert receipt["stdout_tail"] == "[REDACTED]\nFAILED tests/test_keys.py::test_load\n"
    assert receipt["stderr_tail"] == "FAILED tests/test_keys.py::test_dump\n[REDACTED]\n"


def test_redaction_takes_every_body_line_of_a_key_whose_header_the_tail_limit_cut(workspace, capsys):
    redact = workspace[0].redaction.redact
    lines = [fake("MIIEvQ", "IBADAN", "B" * 50, "x9") for _ in range(60)]
    escaped = "\\n".join(lines[:4])
    assert redact(f'{escaped[9:]}", "client_email": "ci"}}', cut=True) == '[REDACTED]", "client_email": "ci"}'
    prefixed = "".join(f"E   + {line}\n" for line in lines[:4])
    assert redact(prefixed[3:] + "FAILED x\n", cut=True) == "[REDACTED]\nFAILED x\n"
    windows = prefixed[3:].replace("\n", "\r\n") + "E   + -----END PRIVATE KEY-----\r\nFAILED x\r\n"
    assert redact(windows, cut=True) == "[REDACTED]\r\nFAILED x\r\n"
    for kept in ("98b98\n" + "3f6b188da6c472a71c122bfe60048d59fc698b98\n" * 3, "rupt\nKeyboardInterrupt\n"):
        assert redact(kept, cut=True) == kept
    # The command stopped before the footer, so the tail holds neither marker; or the footer stays behind a prefix.
    stdout = "-----BEGIN PRIVATE KEY-----\n" + "\n".join(lines) + "\n"
    stderr = ("".join(f"E   + {line}\n" for line in lines) + "E   + 3Q==\nE   + -----END PRIVATE KEY-----\n"
              "FAILED tests/test_keys.py::test_dump\n")
    _, receipt = capture_files(workspace, capsys, stdout, stderr)
    assert receipt["stdout_truncated"] is True and receipt["stderr_truncated"] is True
    assert receipt["stdout_tail"] == "[REDACTED]\n"
    assert receipt["stderr_tail"] == "[REDACTED]\nFAILED tests/test_keys.py::test_dump\n"


def test_redaction_leaves_ordinary_output_alone_and_is_idempotent(workspace):
    redact = workspace[0].redaction.redact
    ordinary = "\n".join([
        "FAILED tests/test_auth.py::test_password_reset - AssertionError: assert token == expected",
        "E   AssertionError: Bearer tokens expire after 3600 seconds",
        "author=ada-lovelace sort_key=created_at_desc PATH=/usr/local/bin:/usr/bin",
        "TOKEN_FILE=/run/secrets/api-token max_tokens=4096 password=short",
        "commit 3f6b188da6c472a71c122bfe60048d59fc698b98 sha256:c1c3a0dc660492f8d98614e71173b3c56d0ea705",
        "postgres://ada@localhost:5432/app https://example.com:8443/path?page=2",
        "task-sk-assignments-for-the-next-sprint-ready",
        "FAILED t.py::test_header - AssertionError: missing -----BEGIN EC PRIVATE KEY-----",
        "FAILED t.py::test_roundtrip - ValueError: bad padding",
        "FAILED t.py::test_footer - AssertionError: missing -----END EC PRIVATE KEY-----",
        "E   assert pem.startswith('-----BEGIN PRIVATE KEY-----')",
        "GOOGLE_APPLICATION_CREDENTIALS=/home/runner/work/_temp/creds.json",
        'docker run -e "GOOGLE_APPLICATION_CREDENTIALS=/run/creds/app.json" app',
        ">       token = get_token(client)",
        '    PASSWORD = os.environ["PASSWORD"]',
        "src/auth/token.py:1024:13: E501 Line too long",
        "E   AssertionError: token: expected a JWT, got None",
        "E   KeyError: password=${DB_PASSWORD} in User(name='ada', password=None); authorization: required",
        '    print("token=" + token)',
        "token      = None",
        "> Authorization: Bearer undefined",
        "> Authorization: Bearer ${API_TOKEN}",
        "DEBUG token=undefined {'eos_token': '<|endoftext|>'}",
        "E   -  'token_expires_at': '2026-12-03T09:00:00Z',",
        "keyring.errors.PasswordDeleteError: Password not found",
        "BYPASS=enabled-for-ci pass=3",
        "ERROR    app.auth:auth.py:42 login failed",
        ">       token = user.auth_token",
        ">       token = _SETTINGS.auth_token",
        "GOOGLE_APPLICATION_CREDENTIALS=config/sa.json",
        "    key_test.go:15: want -----BEGIN RSA PRIVATE KEY-----",
        "FAIL",
        "FAIL\texample.com/keys\t0.002s",
    ])
    windows = ordinary.replace("\n", "\r\n")
    assert redact(ordinary) == ordinary and redact(windows) == windows
    once = redact(SECRET_OUTPUT)
    assert once != SECRET_OUTPUT and redact(once) == once


KEY_LINE = fake("MIIEvQ", "IBADANBgkqhkiG9w0BAQEFAASC")
REDACTIONS = {
    "escaped key cut at its start": (f'{KEY_LINE}==\\n{KEY_LINE}+/\\n-----END PRIVATE KEY-----\\n", "client_email": "ci"}}\n',
                                     '[REDACTED]\\n", "client_email": "ci"}\n'),
    "escaped key cut at its end": (f'{{"private_key": "-----BEGIN PRIVATE KEY-----\\n{KEY_LINE}\\n{KEY_LINE}',
                                   '{"private_key": "[REDACTED]'),
    "pytest diff prefix": (f"E         + -----BEGIN PRIVATE KEY-----\nE         + {KEY_LINE}\n"
                           "E         ...Full output truncated (28 lines hidden), use '-vv' to show\n",
                           "E         + [REDACTED]\nE         ...Full output truncated (28 lines hidden), use '-vv' to show\n"),
    "container prefix": (f"app-1  | {KEY_LINE}\napp-1  | -----END PRIVATE KEY-----\napp-1 exited with code 1\n",
                         "app-1  | [REDACTED]\napp-1 exited with code 1\n"),
    "encrypted key headers": ("-----BEGIN RSA PRIVATE KEY-----\nProc-Type: 4,ENCRYPTED\nDEK-Info: AES-128-CBC,"
                              f"3F17F5316E2BAC89\n\n{KEY_LINE}\n-----END RSA PRIVATE KEY-----\ndone\n", "[REDACTED]\ndone\n"),
    "key marked in words": (f"-----BEGIN PGP PRIVATE KEY BLOCK-----\nComment: keys start with -----BEGIN \n\n{KEY_LINE}\n-----END PGP PRIVATE KEY BLOCK-----\ndone\n", "[REDACTED]\ndone\n"),
    "key marked in a sentence": (f"-----BEGIN PGP PRIVATE KEY BLOCK-----\nComment: made from -----BEGIN PGP PRIVATE KEY BLOCK----- by hand\n\n{KEY_LINE}\n",
                                 "[REDACTED]\n"),
    "quoted key without its end, marked in comments": ("> -----BEGIN PGP PRIVATE KEY BLOCK-----\n" + "> Comment: made from -----BEGIN PGP PRIVATE KEY BLOCK-----\n" * 3 + f"> \n> {KEY_LINE}\n> and so on\n",
                                                       "> [REDACTED]\n> and so on\n"),
    "base64 key in kubeconfig": ("    client-key-data: " + fake("LS0tLS1CRUdJTi", "BSU0EgUFJJVkFURSBLRVktLS0tLQ=="),
                                 "    client-key-data: [REDACTED]"),
    "set -x trace": (f"+ PGPASSWORD={SECRETS['password']} psql -h db", "+ PGPASSWORD=[REDACTED] psql -h db"),
    "joined name": (f"dbpassword: {SECRETS['password']}", "dbpassword: [REDACTED]"),
    "long names": (f"java -D{'spring.' * 40}password={SECRETS['password']} --{'a-' * 120}token={SECRETS['password']}",
                   f"java -D{'spring.' * 40}password=[REDACTED] --{'a-' * 120}token=[REDACTED]"),
    "connection string": ("AccountName=ci;AccountKey=" + fake("Zm9v" * 22, "==") + ";EndpointSuffix=core.windows.net",
                          "AccountName=ci;AccountKey=[REDACTED];EndpointSuffix=core.windows.net"),
    "short name": (f"MYSQL_PWD={SECRETS['password']}", "MYSQL_PWD=[REDACTED]"),
    "auth and pat names": (f"NPM_AUTH={SECRETS['api_key']} GITHUB_PAT={SECRETS['api_key']}",
                           "NPM_AUTH=[REDACTED] GITHUB_PAT=[REDACTED]"),
    "comma in value": ("DB_PASSWORD=" + fake("Xy7,9kLm", "2pQ8rT"), "DB_PASSWORD=[REDACTED]"),
    "semicolon in value": ("password=" + fake("correct", "horse;battery"), "password=[REDACTED]"),
    "escaped quote in value": ('{"password": "' + fake('ab\\"cd', "efghijkl") + '"}', '{"password": "[REDACTED]"}'),
    "spaces on an env line": ("PASSPHRASE=correct horse battery staple", "PASSPHRASE=[REDACTED]"),
    "spaces in a quoted pair": ('docker run -e "PASSPHRASE=correct horse battery staple" app',
                                'docker run -e "PASSPHRASE=[REDACTED]" app'),
    "fat arrow": (f"{{:api_key => '{SECRETS['api_key']}'}}", "{:api_key => '[REDACTED]'}"),
    "at sign in URL password": ("https://ci:" + fake("p@ss", "w0rd") + "@db.example.com/app",
                                "https://ci:[REDACTED]@db.example.com/app"),
    "username token in URL": ("https://" + fake("a1" * 26) + "@dev.azure.com/org/_git/repo",
                              "https://[REDACTED]@dev.azure.com/org/_git/repo"),
    "authorization without scheme": ("> Authorization: " + fake("lin_api_", "0123456789abcdef"), "> Authorization: [REDACTED]"),
    "authorization custom scheme": ("Authorization: Api-Key " + fake("0123456789", "abcdef0123"),
                                    "Authorization: Api-Key [REDACTED]"),
    "authorization masked before": ("`Authorization: Bearer [REDACTED]` and (authorization: Basic [REDACTED]) fail, so does Authorization: [REDACTED].",) * 2,
    "authorization behind a mask": ("Authorization: Bearer [REDACTED]" + fake("abc123", "def456", "ghi789"), "Authorization: Bearer [REDACTED]"),
    "basic auth": ("authorization: Basic " + fake("Y2k6", "aHVudGVyMg=="), "authorization: Basic [REDACTED]"),
    "bearer outside authorization": (f'curl -H "X-Api: Bearer {SECRETS["bearer"]}"', 'curl -H "X-Api: Bearer [REDACTED]"'),
    "brackets in a password": ("DB_PASSWORD=" + fake("k3(Zq]9{", "xPw8LmN2"), "DB_PASSWORD=[REDACTED]"),
    "flag in a quoted argv list": ("Command '['mysql', '--password=" + fake("Xy7(9kLm", "2pQ8rT")
                                   + "']' returned non-zero exit status 1.",
                                   "Command '['mysql', '--password=[REDACTED]']' returned non-zero exit status 1."),
    "spaces in a quoted flag": ("Command '['mysql', '--password=correct horse battery staple']' returned 1.",
                                "Command '['mysql', '--password=[REDACTED]']' returned 1."),
    "note after a yaml value": ("  token: " + fake("ya29.a0Af", "H6SMBxQ") + " (expires in 3599s)",
                                "  token: [REDACTED] (expires in 3599s)"),
    "authorization in a wsgi environ": ("{'HTTP_AUTHORIZATION': 'Token " + fake("9944b09199c6", "2bcf9418ad84") + "'}",
                                        "{'HTTP_AUTHORIZATION': 'Token [REDACTED]'}"),
    "authorization in escaped headers": ("send: b'GET / HTTP/1.1\\r\\nHost: api\\r\\nAuthorization: Basic "
                                         + fake("Y2k6aHVu", "dGVyMg==") + "\\r\\n\\r\\n'",
                                         "send: b'GET / HTTP/1.1\\r\\nHost: api\\r\\nAuthorization: Basic [REDACTED]"
                                         "\\r\\n\\r\\n'"),
    "pass, secret id and fernet names": ("RABBITMQ_DEFAULT_PASS=" + fake("guest", "Pa55word9") + " secret_id="
                                         + fake("5b3e7f2a-", "9c1d-4e8b") + " FERNET_KEY=" + fake("ZmDfcTF7", "_60GrrY167"),
                                         "RABBITMQ_DEFAULT_PASS=[REDACTED] secret_id=[REDACTED] FERNET_KEY=[REDACTED]"),
    "key on one line": (f"-----BEGIN PRIVATE KEY----- {KEY_LINE} {KEY_LINE} -----END PRIVATE KEY-----", "[REDACTED]"),
    "key without a space": (f"-----BEGIN RSA PRIVATE KEY-----{KEY_LINE}{KEY_LINE}-----END RSA PRIVATE KEY-----", "[REDACTED]"),
    "key escaped twice": ('{"body": "{\\"key\\": \\"-----BEGIN PRIVATE KEY-----\\\\n' + KEY_LINE
                          + '\\\\n-----END PRIVATE KEY-----\\\\n\\"}"}',
                          '{"body": "{\\"key\\": \\"[REDACTED]\\\\n\\"}"}'),
    "unterminated quoted pair": ('run -e "PASSWORD=' + SECRETS["password"] + "\nnext", 'run -e "PASSWORD=[REDACTED]\nnext'),
    "name of two words": (f"Invalid API key: {SECRETS['api_key']}", "Invalid API key: [REDACTED]"),
    "user of a request": (f"+ curl -sS -u admin:{SECRETS['password']} https://api.example.com",
                          "+ curl -sS -u admin:[REDACTED] https://api.example.com"),
    "stars before a password": (f"with DB_PASSWORD=**{SECRETS['password']} postgres://app:*{SECRETS['password']}@db.test/shop postgres://app:**@{SECRETS['password']}@db.test/shop",
                                "with DB_PASSWORD=[REDACTED] postgres://app:[REDACTED]@db.test/shop postgres://app:[REDACTED]@db.test/shop"),
    "client with a long name": (f"mysql{'-client' * 9} -uroot -p{SECRETS['password']} shop", f"mysql{'-client' * 9} -uroot -p[REDACTED] shop"),
    "value like a template field": ("DB_PASSWORD=" + fake("<k3Zq9x", "PwLm"), "DB_PASSWORD=[REDACTED]"),
    "fixpoint": ("https://u:'password':'" + fake("ab/cd", "efgh") + "'@host", "https://u:'password':'[REDACTED]'@host"),
}


@pytest.mark.parametrize("output,expected", REDACTIONS.values(), ids=REDACTIONS)
def test_redaction_covers_printed_secret_forms(workspace, output, expected):
    redact = workspace[0].redaction.redact
    assert redact(output) == expected and redact(expected) == expected
    # Windows output ends its lines with \r\n, and redaction keeps them.
    assert redact(output.replace("\n", "\r\n")) == expected.replace("\n", "\r\n")


BODY = "a1B2c3D4e5" * 7
ISSUED = [fake("glrt", "-", BODY[:20]), fake("xapp", "-1-A0-", BODY[:20]), fake("SG", ".", BODY[:22], ".", BODY[:43]), fake("GOCSPX", "-", BODY[:28]), fake("ya29", ".", BODY[:40]),
          fake("sbp", "_", BODY[:40]), fake("dop", "_v1_", BODY[:64]), fake("lin", "_api_", BODY[:40]), fake("ntn", "_", BODY[:46]), fake("gsk", "_", BODY[:52]), fake("r8", "_", BODY[:37]),
          fake("re", "_", BODY[:8], "_", BODY[:24]), fake("shp", "at_", BODY[:32]), fake("vcp", "_", BODY[:24]), fake("dckr", "_pat_", BODY[:27]), fake("figd", "_", BODY[:40]),
          fake("hv", "s.", BODY[:24]), fake("N", BODY[:23], ".", BODY[:6], ".", BODY[:27]), fake("hooks.slack.com/", "services/T0", BODY[:8], "/B0", BODY[:8], "/", BODY[:24]),
          fake("discord.com/", "api/webhooks/", "1234567890", "/", BODY[:60]), fake("bot", "123456789", ":AA", BODY[:33])]


def test_redaction_knows_what_services_issue_and_not_what_only_starts_alike(workspace):
    redact = workspace[0].redaction.redact
    assert [form for form in ISSUED if redact(f"got {form}: 401") != "got [REDACTED]: 401"] == []
    for kept in ("npm_config_registry_of_the_project", "napi_get_value_string_utf8", "xai-grok-4-fast-reasoning-latest", "re_exported_internationalization", "bot:123456789",
                 "hooks.slack.com/services", "Navigation-with-many-words.module.css", "do_v1_migration_of_everything_at_once"):
        assert redact(f"got {kept}: 401") == f"got {kept}: 401"


NAMED = fake("hunter2", "-prod-", "9f3k")


@pytest.mark.parametrize("note,line", [(note, line) for note, lines in {False: [
    "GH_TOKEN: ${{ github.token }}", "DB_PASSWORD=<see 1Password>", "DB_PASSWORD=op://shop/db/password", "password: 1Password", "DB_PASSWORD: .env.local", "    token = get_token(client) if client else None",
    "primary key: customer_id2", "private key: certs/server.pem", 'curl -u "$USER:$PASS" x', "curl -u admin: x", "docker run -u www-data:www-data shop",
    '"password": "********"', "DB_PASSWORD=••••••••", "postgres://app:" + "****@db.test/shop"], True: [
    "Password: kept in 1Password, entry shop-db", "- DB_PASSWORD: see .env.local on this machine", "Password: at least 12 characters", "Passwords: hashed with argon2id, not bcrypt.", "Token: short-lived, refreshed hourly",
    "`token: string` becomes `token: Promise<SessionToken>` in `src/a.ts`.", "password=os.environ['DB_PASSWORD'] stays as it is.", "The token is base64url-encoded.", "| `API_TOKEN` | string, required |",
    'It says "password must have 8 to 72 characters".', "The secret is sha256-hashed, as `auth_token` was in 2026-12-20.", "| password | varchar(255) |", "Password (staging): ask Maria",
    "Secrets: `STRIPE_KEY_2` in Vercel", "Password hash — argon2id, 64 MiB", 'It answers {"password": "required"} without one.', "| password | 'optional' |", 'password: "DB_PASSWORD"',
    'Password: "kept in the vault"', 'token: "SessionToken"', "The log now shows password=********.", "Password: ********.", "|password|********|"]}.items() for line in lines])
def test_redaction_leaves_what_only_says_where_a_secret_is_or_what_it_is_like(workspace, note, line):
    assert workspace[0].redaction.redact(line, note=note) == line


@pytest.mark.parametrize("line", [
    f"- **Password:** {NAMED}", f"***DB password:*** {NAMED}", f"password=***{NAMED}", f"Use ***DB_PASSWORD=*** {NAMED} to log in.", f"****Password:**** {NAMED}", f"- **DB password**: `{NAMED}`", f"- `DB_PASSWORD` is `{NAMED}`", f"| Admin password | {NAMED} |", f"The admin password is {NAMED}", f"**API key:** `{NAMED}`",
    f"Set `STRIPE_SECRET_KEY` to `{NAMED}`", f"Log in with password `{NAMED}`", f"- *Password (staging)*: *{NAMED}", f"API key for staging: {NAMED} (until Friday)", f"Password: {NAMED} for the admin",
    f"The password for the admin user is {NAMED}", f"DB_PASSWORD (see .env): {NAMED}", f"DB password — {NAMED}", f"- password -> `{NAMED}`", f"Token → {NAMED}",
    f"export DB_PASSWORD={NAMED}", f"`curl -u admin:{NAMED} https://api.shop.test`"])
def test_redaction_reads_a_note_past_its_markdown(workspace, line):
    redact = workspace[0].redaction.redact
    once = redact(line, note=True)
    assert once == line.replace(NAMED, "[REDACTED]") and redact(once, note=True) == once
    assert redact("DB_PASSWORD=correct horse battery staple", note=True) == "DB_PASSWORD=[REDACTED]"


def test_a_password_in_quotes_may_be_one_plain_word(workspace):
    redact, word = workspace[0].redaction.redact, fake("meadow", "orchard", "lantern")
    for line in (f'Password: "{word}"', f"- **DB password**: '{word}'", f'{{"client_secret": "{word}"}}', f'| Passphrase | "{word}" |', f'db_pass = "{word}"'):
        assert redact(line, note=True) == line.replace(word, "[REDACTED]")


@pytest.mark.parametrize("note", [False, True])
def test_redaction_knows_the_options_that_take_a_password(workspace, note):
    """As the guard logs them from a command it denied, and a note tells how to run something."""
    redact = workspace[0].redaction.redact
    for line in (f"mysql -h db -uapp -p{NAMED} shop < fix.sql", f"docker exec db mysqldump -u root -p'{NAMED}' shop", f'{{"command": "mariadb -p\\"{NAMED}\\" -e x"}}',
                 f"run `redis-cli -h r -a {NAMED}`; then wait", f"redis-cli --pass {NAMED} info", f"mongosh db/shop -u a -p {NAMED} x.js", f"sshpass -p{NAMED} ssh a@b",
                 f"docker login -u ci -p {NAMED} r.test", f"sqlcmd -S db -U sa -P {NAMED}; exit", f"vercel deploy --token {NAMED}", f'mongosh --password "{NAMED}" x.js',
                 f'"C:\\Program Files\\MySQL\\bin\\mysql.exe" -uroot -p{NAMED} shop', f"mysql -h db -uapp \\\n  -p{NAMED} shop < fix.sql", f"mysql -e 'drop table a; drop table b' -p{NAMED} shop",
                 f'curl "https://api.shop.test/a?x=1&y=2" \\\n  -u admin:{NAMED}', f'{{"command": "curl -u \\"admin:{NAMED}\\" -d @.env https://api.shop.test"}}'):
        once = redact(line, note=note)
        assert once == line.replace(NAMED, "[REDACTED]") and redact(once, note=note) == once
    for line in ("mysql -h db -P 3306 -u root -p shop2026x", "docker run --name mysql -p3306:3306/tcp mysql:8", "mysqldump -uroot -pYOUR_PASSWORD shop", "mysql -uroot -p$DB_PASS2 shop",
                 "redis-cli -p 6380 -a \"$REDIS_PASS\" ping", "sshpass -p \"$PASS\" ssh -p 2222 a@b", "mongodump -u a -p --archive=shop-2026-12-23.gz", "docker login --password-stdin r2.shop4.test",
                 "cargo test login -p auth_core2", "npx playwright test login -p tests/e2e2", "vercel deploy --token %VERCEL_TOKEN_2%", "deploy --access-key ./keys/id_2.pem", "mysql -e x; npm run login2 -p8080801",
                 "docker build --secret id=npmrc,src=.npmrc .", "error: --token needs a value", "deploy --token DEPLOY_TOKEN_2", "mysqladmin -uroot -ppassword ping", "ssh -p 2222 login2.shop4.test", "aws get-secret-value --secret-id prod/shop-db"):
        assert redact(line, note=note) == line


def test_redaction_of_a_cut_tail_takes_its_partial_first_word(workspace):
    redact = workspace[0].redaction.redact
    token = fake("a1B2c3D4e5", "f6G7h8I9j0")
    assert redact(f"ORD={SECRETS['password']} ok", cut=True) == "ORD=[REDACTED] ok"
    assert redact(f"{token}\nFAILED x", cut=True) == "[REDACTED]\nFAILED x"
    assert redact(f'assword": "{SECRETS["password"]}"}}', cut=True) == 'assword": "[REDACTED]"}'
    jwt_payload = fake("J9.eyJzdWIiOiIx", "MjM0NTY3ODkwIn0.dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U")
    assert redact(f"{jwt_payload} rest", cut=True) == "[REDACTED] rest"
    for kept in ("retained tail", "é" * 20, "_" * 40 + " test_x " + "_" * 40, f"ORD={SECRETS['password']} ok"):
        assert redact(kept, cut=not kept.startswith("ORD")) == kept


def test_redaction_catches_json_keys_and_pair_names_cut_by_the_tail_limit(workspace, capsys):
    body = "\\n".join(fake("MIIEvQ", "IBADAN", "B" * 52) for _ in range(40))
    stdout = ('{"type": "service_account", "private_key": "-----BEGIN PRIVATE KEY-----\\n' + body
              + '\\n-----END PRIVATE KEY-----\\n", "client_email": "ci"}\n')
    kept = f"ORD={SECRETS['password']}\n"
    filler = "." * (2000 - len(kept) - len("FAILED tests/test_db.py::test_connect\n") - 1) + "\n"
    _, receipt = capture_files(workspace, capsys, stdout, f"DB_PASSW{kept}{filler}FAILED tests/test_db.py::test_connect\n")
    assert receipt["stdout_truncated"] is True and receipt["stderr_truncated"] is True
    assert receipt["stdout_tail"] == '[REDACTED]\\n", "client_email": "ci"}\n'
    assert receipt["stderr_tail"] == f"ORD=[REDACTED]\n{filler}FAILED tests/test_db.py::test_connect\n"


def test_redaction_stays_fast_on_adversarial_output(workspace):
    redact = workspace[0].redaction.redact
    blobs = ["A\n" * 1000, "-a" * 1000, "a=" * 1000, "a:" * 1000, "x" * 2000, "\\n" * 1000, " " * 2000, "=" * 2000,
             "-----BEGIN PRIVATE KEY-----" * 74, "-----BEGIN PRIVATE KEY-----\n" + "A\n" * 985,
             "Authorization: " * 130, "app-1  | A\n" * 180, "password=" * 220, "\n" * 1999 + "-----END PRIVATE KEY-----",
             "-----BEGIN PRIVATE KEY-----\n" + " " * 1970 + "!", "PASSWORD=x" + " " * 1990 + "y"]
    started = time.perf_counter()
    for blob in [*blobs, "curl " * 400, "mysql login " * 170, "--token 1a" * 200, "password (" * 200, "password is " * 170, "password`*" * 200, "secret for " * 180]:
        redact(blob, cut=True)
        redact(blob, note=True)
    assert time.perf_counter() - started < 2


def test_redaction_stays_fast_on_what_anyone_may_post(workspace):
    """An issue holds 65,536 characters, and a few that fit a pattern in two ways each were enough to keep it busy for ever. Where a name
    of a secret stands before what goes on to the end, each such name had it read again."""
    for text in ("token=" + "_." * 40 + "-", "--a" * 20_000, "mysql-" * 10_000, "curl --user" + "=" * 60_000, "password is 7" + "a" * 60_000, "pat:" * 16_000, "pat:{{" * 10_000 + "}}",
                 'pat:"op://' * 6500, ("Comment: -----BEGIN " + "PRIVATE KEY-----\n") * 1700, (" " * 60 + "A\n") * 1000 + "-----END " + "PRIVATE KEY-----"):
        started = time.process_time()
        for note in (False, True):
            workspace[0].redaction.redact(text, note=note)
        assert time.process_time() - started < 3, text[:40]


def test_redaction_stays_fast_on_a_long_list(workspace):
    """Each of its lines could be the first of a key whose start was cut off."""
    redact, footer = workspace[0].redaction.redact, "-----END " + "PRIVATE KEY-----"
    numbers = "\n".join(map(str, range(20_000)))
    started = time.perf_counter()
    assert redact(numbers) == numbers and redact(f"{footer}\n{numbers}") == f"{footer}\n{numbers}"
    shown = redact(f"one\n{numbers}\n{footer}\ntwo")
    assert shown.startswith("one\n0\n1\n") and shown.endswith("\n[REDACTED]\ntwo") and "19500" not in shown
    assert time.perf_counter() - started < 2
