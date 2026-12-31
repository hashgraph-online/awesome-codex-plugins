"""Resume uses actual saved progress without recycling evidence after input drift."""

from __future__ import annotations

import json
from pathlib import Path
import signal
import sys
from types import ModuleType

import pytest

from forge_test_helpers import CAPTURE_FIRST, MANUAL_WAIVER, simulate_detached_host
from runtime_support import load_runtime, module_name
from test_compact_plan import SECTION, make_plan


@pytest.fixture
def forge():
    return load_runtime(Path(__file__).resolve().parents[1] / "scripts/zagrosi_skills.py")


@pytest.fixture
def workspace(tmp_path):
    planning = make_plan(tmp_path / ".planning")
    (tmp_path / "src").mkdir()
    (tmp_path / "tests").mkdir()
    (tmp_path / "src/labels.py").write_text("def normalize(value):\n    return value.strip()\n")
    (tmp_path / "tests/test_labels.py").write_text("def test_trim_edges():\n    assert True\n")
    implementation = planning / "implementation"
    implementation.mkdir()
    (implementation / "zagrosi_implement_config.json").write_text(json.dumps({"target_dir": str(tmp_path)}))
    (implementation / "zagrosi_implement_state.json").write_text(json.dumps({"completed_sections": {}}))
    return tmp_path, planning


def invoke(forge, capsys, *args):
    code = forge.entrypoint.main(list(args))
    return code, json.loads(capsys.readouterr().out)


def save_progress(forge, capsys, planning, stage="green"):
    code, payload = invoke(forge, capsys, "implement-progress", "--planning-dir", str(planning),
                           "--section", SECTION, "--stage", stage, "--command", "pytest tests/test_labels.py",
                           "--result", "13 passed", "--notes", "Only review and final integration remain.")
    assert code == 0, payload
    assert "snapshot" in payload["event"], payload
    return payload


@pytest.mark.parametrize("stage,action", [
    ("red", "implement section-01-normalize until the recorded regression passes"),
    ("green", "review section-01-normalize"),
    ("refactor", "rerun targeted regressions for section-01-normalize"),
    ("verified", "record section-01-normalize"),
])
def test_saved_progress_guides_status_and_next_section(forge, workspace, capsys, stage, action):
    _, planning = workspace
    save_progress(forge, capsys, planning, stage)
    for command in (("status", "--path"), ("next-section", "--planning-dir")):
        code, payload = invoke(forge, capsys, *command, str(planning))
        assert code == 0, payload
        assert payload["next_action"] == action
        assert payload["resume"]["evidence_current"] is True
        assert payload["resume"]["result"] == "13 passed"
        assert payload["resume"]["notes"] == "Only review and final integration remain."
        if command[0] == "next-section":
            assert payload["packet"]["success"]
            assert "REQ-001" in payload["packet"]["content"]


@pytest.mark.parametrize("changed", ["code", "test", "section", "source", "decision", "deleted-code"])
def test_changed_inputs_require_revalidation_and_keep_notes(forge, workspace, capsys, changed):
    root, planning = workspace
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + "\nUse [rounding](../decisions.md#rounding).\n")
    (planning / "decisions.md").write_text("## Rounding\n\nPreserve exact whitespace behavior.\n")
    save_progress(forge, capsys, planning)
    paths = {"code": root / "src/labels.py", "test": root / "tests/test_labels.py",
             "section": section, "source": planning / "spec.md", "decision": planning / "decisions.md"}
    if changed == "deleted-code":
        (root / "src/labels.py").unlink()
    else:
        path = paths[changed]
        path.write_text(path.read_text() + "\n# Changed observed input\n")
    code, result = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert code == 0, result
    assert result["resume"]["evidence_current"] is False
    assert result["resume"]["changed_inputs"]
    assert result["next_action"].startswith("revalidate changed inputs")
    assert result["resume"]["notes"] == "Only review and final integration remain."


def test_a_started_section_keeps_its_start_action_as_its_files_change(forge, workspace, capsys):
    """A started section saved no verification to revalidate: its own edits lead on to its red run and green."""
    root, planning = workspace
    save_progress(forge, capsys, planning, stage="started")
    (root / "src/labels.py").write_text("def normalize(value):\n    return value\n")
    code, result = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert code == 0, result
    assert result["resume"]["evidence_current"] is False and result["resume"]["changed_inputs"], result
    assert result["next_action"] == f"implement {SECTION}: {CAPTURE_FIRST}"


def test_unrelated_file_changes_do_not_discard_current_progress(forge, workspace, capsys):
    root, planning = workspace
    save_progress(forge, capsys, planning)
    unrelated = root / "user-notes.txt"
    unrelated.write_text("Unrelated work must stay intact.\n")
    before = unrelated.read_bytes()
    _, result = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert result["resume"]["evidence_current"]
    assert result["next_action"] == f"review {SECTION}"
    assert unrelated.read_bytes() == before


def test_legacy_notes_survive_but_cannot_establish_fresh_evidence(forge, workspace, capsys):
    _, planning = workspace
    event = {"section": SECTION, "stage": "verified", "result": "passed", "notes": "Review preserved."}
    (planning / "implementation/forge-progress.json").write_text(json.dumps({"events": [event]}))
    _, result = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert result["resume"]["evidence_current"] is False
    assert result["next_action"].startswith("revalidate ")
    assert result["resume"]["notes"] == "Review preserved."


@pytest.mark.parametrize("command", ["next-section", "parallel-plan"])
def test_scheduling_rejects_a_blocked_plan_review(forge, workspace, capsys, command):
    _, planning = workspace
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace("Verdict: pass", "Verdict: blocked"))
    code, result = invoke(forge, capsys, command, "--planning-dir", str(planning))
    assert code == 1
    assert not result["success"]
    assert result["ready_sections"] == []
    assert result["next_section"] is None
    if command == "parallel-plan":
        assert result["layers"] == []


def test_next_section_reports_a_broken_contract_before_coding(forge, workspace, capsys):
    _, planning = workspace
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + "\n[decision](../missing.md#rule)\n")
    code, result = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert code == 1
    assert not result["packet"]["success"]
    assert "missing.md" in result["next_action"]


def test_mutable_setup_exposes_selected_packet_and_resume(forge, workspace, capsys):
    root, planning = workspace
    save_progress(forge, capsys, planning)
    code, result = invoke(forge, capsys, "implement-setup", "--sections-dir", str(planning / "sections"),
                          "--target-dir", str(root), "--flight", "off")
    assert code == 0, result
    assert result["packet"]["success"]
    assert result["next_action"] == f"review {SECTION}"


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
@pytest.mark.parametrize("profile", ["solo", "enterprise"])
def test_returned_record_command_preserves_paths_depth_and_evidence(forge, tmp_path, capsys, depth, profile):
    root = tmp_path / "repo with spaces"
    planning = make_plan(root / ".planning", depth)
    code, result = invoke(forge, capsys, "implement-setup", "--sections-dir", str(planning / "sections"),
                          "--target-dir", str(root), "--depth", depth, "--profile", profile, "--flight", "off")
    assert code == 0, result
    command = result["commands"]["record"]
    values = {"<review-status>": "pass", "<changed-file>": "src/labels.py", "<model>": "claude-opus-5-5",
              "<review-model>": "host default"}
    args = forge.cli.build_parser().parse_args([values.get(arg, arg) for arg in command[2:]])
    assert (args.model, args.review_model) == (["claude-opus-5-5"], ["host default"])
    assert args.sections_dir == str(planning / "sections")
    assert args.target_dir == str(root)
    assert args.depth == depth
    assert args.profile == profile
    assert args.files_changed == ["src/labels.py"]
    assert args.verification == []
    assert args.verification_receipt == str(planning / "implementation/verification" / f"{SECTION}.json")
    assert result["commands"]["verify_section"][-3:] == ["--", "<command>", "<argument>"]
    assert result["record_options"]["--test-file"]
    _, resumed = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert forge.cli.build_parser().parse_args([values.get(arg, arg) for arg in resumed["commands"]["record"][2:]]).profile == profile


@pytest.mark.parametrize("operation", ["implement-setup", "implement-record-section"])
@pytest.mark.parametrize("override", [None, "solo"])
@pytest.mark.parametrize("portable", [False, True])
def test_mutable_profile_resume_preserves_saved_value_and_allows_override(forge, workspace, capsys, monkeypatch, operation, override, portable):
    if portable:
        monkeypatch.delattr(signal, "setitimer", raising=False)
    root, planning = workspace
    common = ["--sections-dir", str(planning / "sections"), "--target-dir", str(root), "--flight", "off"]
    code, result = invoke(forge, capsys, "implement-setup", *common, "--profile", "enterprise")
    assert code == 0, result
    checked_profiles = []
    run_batch = forge.gates.run_internal_gate_batch
    execute = forge.child_process.execute
    workers = []

    def checked(jobs):
        checked_profiles.extend(argv[argv.index("--profile") + 1] for _, argv, _ in jobs if "--profile" in argv)
        return run_batch(jobs)

    def worker(argv, *args, **kwargs):
        workers.append(argv)
        return execute(argv, *args, **kwargs)

    monkeypatch.setattr(forge.gates, "run_internal_gate_batch", checked)
    monkeypatch.setattr(forge.child_process, "execute", worker)
    arguments = ["--profile", override] if override else []
    if operation == "implement-record-section":
        arguments += ["--section", SECTION, "--review-status", "pass", "--verification-outcome", "passed", "--verification-source", "attestation", "--verification", "pytest passed", *MANUAL_WAIVER]
    code, result = invoke(forge, capsys, operation, *common, *arguments)
    assert code == 0, result
    expected = override or "enterprise"
    assert checked_profiles and all(profile == expected for profile in checked_profiles)
    if portable:
        assert workers and all(argv[2] == "gate-batch" for argv in workers)
    command = result["commands"]["postflight"]
    assert command[command.index("--profile") + 1] == expected
    if operation == "implement-setup":
        assert json.loads((planning / "implementation/zagrosi_implement_config.json").read_text())["profile"] == expected


@pytest.mark.parametrize(("operation", "module", "handler"), [
    ("implement-setup", "detached_setup", "detached_implement_setup"),
    ("implement-record-section", "detached_record", "detached_implement_record_section"),
])
@pytest.mark.parametrize("override", [None, "enterprise"])
def test_detached_profile_default_remains_solo(forge, workspace, monkeypatch, operation, module, handler, override):
    root, planning = workspace
    (planning / "implementation/zagrosi_implement_config.json").write_text('{"profile":"enterprise"}')
    profiles = []

    def dispatch(args):
        profiles.append(args.profile)
        return 0

    # Exercise real profile dispatch without importing the Unix-only implementation.
    monkeypatch.setitem(sys.modules, "fcntl", None)
    simulate_detached_host(monkeypatch, forge, "posix")
    detached = ModuleType(module_name(forge.package, module))
    setattr(detached, handler, dispatch)
    monkeypatch.setitem(sys.modules, detached.__name__, detached)
    arguments = [operation, "--sections-dir", str(planning / "sections"), "--implementation-root", str(root / "detached")]
    if operation == "implement-record-section":
        arguments += ["--section", SECTION]
    if override:
        arguments += ["--profile", override]
    assert forge.entrypoint.main(arguments) == 0
    assert profiles == [override or "solo"]


def test_record_returns_next_packet_after_publication(forge, tmp_path, capsys):
    from test_workflow_admission import two_sections
    planning = two_sections(tmp_path / "plan")
    code, result = invoke(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                          "--section", SECTION, "--review-status", "pass", "--verification-outcome", "passed", "--verification-source", "attestation", "--verification", "pytest -q", *MANUAL_WAIVER, "--flight", "off")
    assert code == 0, result
    assert result["recorded"] is True
    assert result["next_section"] == "section-02-consumer"
    assert result["entry"]["success"] is True
    assert "section-02-consumer" in result["entry"]["commands"]["record"]
    assert result["entry"]["packet"]["success"] is True


def test_next_packet_failure_does_not_report_record_failure(forge, tmp_path, capsys, monkeypatch):
    from test_workflow_admission import two_sections
    planning = two_sections(tmp_path / "plan")

    def fail_entry(*args, **kwargs):
        raise OSError("Cannot read next contract")

    monkeypatch.setattr(forge.resume, "section_entry", fail_entry)
    code, result = invoke(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                          "--section", SECTION, "--review-status", "pass", "--verification-outcome", "passed", "--verification-source", "attestation", "--verification", "pytest -q", *MANUAL_WAIVER, "--flight", "off")
    assert code == 0, result
    assert result["success"] and result["recorded"]
    assert not result["entry"]["success"]
    assert result["entry"]["error"] == "Cannot read next contract"
    assert SECTION in forge.state.load_implementation_state(planning)["completed_sections"]


def test_mutable_setup_ignores_commented_contract_links(forge, workspace, capsys):
    root, planning = workspace
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + "\n<!-- [obsolete](../missing.md) -->\n")
    code, result = invoke(forge, capsys, "implement-setup", "--sections-dir", str(planning / "sections"),
                          "--target-dir", str(root), "--flight", "off")
    assert code == 0, result
    assert result["packet"]["success"]
    save_progress(forge, capsys, planning)


def test_escaped_comment_opener_keeps_tracked_contract(forge, workspace, capsys):
    _, planning = workspace
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + "\n\\<!-- [decision](../decisions.md) -->\n")
    decision = planning / "decisions.md"
    decision.write_text("# Decision\n\nPreserve Unicode exactly.\n")
    save_progress(forge, capsys, planning)
    _, result = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert "Preserve Unicode exactly." in result["packet"]["content"]
    assert result["resume"]["evidence_current"]
    decision.write_text("# Decision\n\nReject non-ASCII input.\n")
    _, result = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert not result["resume"]["evidence_current"]
    assert result["resume"]["changed_inputs"]


@pytest.mark.parametrize("saved_progress", [False, True])
def test_pending_postflight_overrides_verified_stage_at_every_entry(forge, workspace, capsys, saved_progress):
    root, planning = workspace
    if saved_progress:
        save_progress(forge, capsys, planning, "verified")
    state = planning / "implementation/zagrosi_implement_state.json"
    state.write_text(json.dumps({"completed_sections": {}, "pending_sections": {
        SECTION: {"failed_postflight": {"success": False, "blocking_gates": ["implementation-drift"]}},
    }}))
    commands = [
        ["status", "--path", str(planning)],
        ["next-section", "--planning-dir", str(planning)],
        ["implement-setup", "--sections-dir", str(planning / "sections"),
         "--target-dir", str(root), "--flight", "off"],
    ]
    for command in commands:
        code, result = invoke(forge, capsys, *command)
        assert code == 0, result
        assert result["next_action"] == f"resolve pending verification and retry recording {SECTION} with --flight strict"
        assert result["resume"]["verification_pending"] is True
        assert result["resume"]["evidence_current"] is False
        assert result["resume"]["blocking_gates"] == ["implementation-drift"]
        if "commands" in result:
            command = result["commands"]["record"]
            assert command[command.index("--flight") + 1] == "strict"


def test_final_record_returns_verification_without_repeating_tests(forge, workspace, capsys):
    root, planning = workspace
    code, result = invoke(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                          "--target-dir", str(root), "--section", SECTION, "--review-status", "pass",
                          "--verification-outcome", "passed", "--verification-source", "attestation", "--verification", "pytest tests/test_labels.py", *MANUAL_WAIVER, "--flight", "off")
    assert code == 0, result
    assert result["recorded"]
    assert result["next_section"] is None
    assert result["test_command"] == "uv run pytest tests/test_labels.py"
    assert "--run-tests" not in result["commands"]["postflight"]
    assert "record" not in result["commands"]


def record(forge, capsys, root, planning, *extra):
    return invoke(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                  "--target-dir", str(root), "--section", SECTION, "--review-status", "pass",
                  "--verification-outcome", "passed", "--verification-source", "attestation",
                  "--verification", "pytest tests/test_labels.py", *MANUAL_WAIVER, "--flight", "off", *extra)


@pytest.mark.parametrize("models", [(), ("--model", " claude-opus-5-5 "), ("--review-model", "host default"),
                                    ("--model", "claude-opus-5-5", "--review-model", "host default")])
def test_records_name_the_models_that_ran(forge, workspace, capsys, models):
    root, planning = workspace
    code, result = record(forge, capsys, root, planning, *models)
    assert code == 0, result
    saved = json.loads((planning / "implementation/zagrosi_implement_state.json").read_text())["completed_sections"][SECTION]
    # Records without the flags keep their old shape; saved names are trimmed.
    assert {key: saved[key] for key in ("model", "review_model") if key in saved} == {
        flag[2:].replace("-", "_"): value.strip() for flag, value in zip(models[::2], models[1::2])}


@pytest.mark.parametrize("flag", ["--model", "--review-model"])
@pytest.mark.parametrize("value", ["<model>", "{model}", "{{model}}", "${MODEL}", "%MODEL%", " "])
def test_unfilled_models_are_refused_before_recording(forge, workspace, capsys, flag, value):
    root, planning = workspace
    code, result = record(forge, capsys, root, planning, flag, value)
    assert code == 1 and result["error_code"] == "invalid-model", result
    assert flag in result["error"] and "the ID the host reports, else the model passed, else host default" in result["error"]
    state = json.loads((planning / "implementation/zagrosi_implement_state.json").read_text())
    assert state["completed_sections"] == {}


def test_records_name_each_model_when_several_ran(forge, workspace, capsys):
    root, planning = workspace
    code, result = record(forge, capsys, root, planning, "--model", "claude-sonnet-5-5", "--model", "<model>")
    assert code == 1 and result["error_code"] == "invalid-model", result
    code, result = record(forge, capsys, root, planning, "--model", "claude-sonnet-5-5", "--model", " claude-opus-5-5",
                          "--review-model", "claude-opus-5-5")
    assert code == 0, result
    saved = json.loads((planning / "implementation/zagrosi_implement_state.json").read_text())["completed_sections"][SECTION]
    assert (saved["model"], saved["review_model"]) == ("claude-sonnet-5-5, claude-opus-5-5", "claude-opus-5-5")


def test_model_refusals_come_first_and_name_every_flag(forge, tmp_path, capsys, monkeypatch):
    planning = make_plan(tmp_path / ".planning")
    code, result = record(forge, capsys, tmp_path, planning, "--model", "<model>", "--review-model", "<review-model>")
    assert code == 1 and result["error_code"] == "invalid-model", result
    assert "--model" in result["error"] and "--review-model" in result["error"]
    assert not (planning / "implementation").exists()  # refused before the state lock
    # Detached records keep their pinned format, so they refuse even a filled model on a host that runs them.
    simulate_detached_host(monkeypatch, forge, "posix")
    code, result = invoke(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                          "--implementation-root", str(tmp_path / "missing"), "--section", SECTION,
                          "--model", "claude-opus-5-5")
    assert code == 1 and result["error_code"] == "model-not-recorded", result


def test_plan_setup_saves_the_planner_model_for_a_new_plan(forge, tmp_path, capsys):
    (tmp_path / "spec.md").write_text("Keep existing invoice amounts correct.\n")
    setup = ("plan-setup", "--file", str(tmp_path / "spec.md"), "--target-dir", str(tmp_path), "--depth", "lean",
             "--flight", "off")
    config = tmp_path / "zagrosi_plan_config.json"
    for refused, error in ((("--model", "{model}"), "invalid-model"),
                           (("--model", "claude-opus-5-5", "--state-first"), "model-not-recorded")):
        code, result = invoke(forge, capsys, *setup, *refused)
        assert code == 1 and result["error_code"] == error, result
        assert sorted(path.name for path in tmp_path.iterdir()) == ["spec.md"]  # nothing written
    code, result = invoke(forge, capsys, *setup, "--model", "claude-opus-5-5")
    assert code == 0, result
    saved = config.read_bytes()
    assert json.loads(saved)["model"] == "claude-opus-5-5"
    # A resumed plan keeps its config byte for byte: receipts digest it.
    code, result = invoke(forge, capsys, *setup, "--model", "claude-sonnet-5-5")
    assert code == 0, result
    assert config.read_bytes() == saved


def test_plan_setup_without_a_model_keeps_the_config_shape(forge, tmp_path, capsys):
    (tmp_path / "spec.md").write_text("Keep existing invoice amounts correct.\n")
    code, result = invoke(forge, capsys, "plan-setup", "--file", str(tmp_path / "spec.md"), "--target-dir",
                          str(tmp_path), "--depth", "lean", "--flight", "off")
    assert code == 0, result
    assert "model" not in json.loads((tmp_path / "zagrosi_plan_config.json").read_text())


@pytest.mark.parametrize("flight", ["off", "auto"])
def test_plan_setup_returns_valid_next_command_arguments(forge, tmp_path, capsys, flight):
    (tmp_path / "spec.md").write_text("Keep existing invoice amounts correct.\n")
    code, result = invoke(forge, capsys, "plan-setup", "--file", str(tmp_path / "spec.md"),
                          "--target-dir", str(tmp_path), "--depth", "deep", "--flight", flight)
    assert code == 0, result
    parser = forge.cli.build_parser()
    verify = parser.parse_args(result["commands"]["verify_plan"][2:])
    implement = parser.parse_args(result["commands"]["implement_after_pass"][2:])
    assert verify.phase == "plan" and verify.depth == "deep"
    assert implement.sections_dir == str(tmp_path / "sections")
    assert implement.target_dir == str(tmp_path)


def test_returned_plan_gate_enforces_strict_admission(forge, tmp_path, capsys):
    from test_planning_contract import contract_plan
    planning = contract_plan(tmp_path / "plan", "standard")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace("existing tests/test_labels.py", "callers"))
    code, setup = invoke(forge, capsys, "plan-setup", "--file", str(planning / "spec.md"),
                         "--target-dir", str(tmp_path), "--depth", "standard", "--flight", "off")
    assert code == 0, setup
    code, result = invoke(forge, capsys, *setup["commands"]["verify_plan"][2:])
    assert code == 1, result
    assert not result["success"]


def test_oversized_entry_returns_executable_complete_context_recovery(forge, workspace, capsys):
    import subprocess

    root, planning = workspace
    section = planning / "sections" / f"{SECTION}.md"
    contract = "\n## Additional contract\n\n" + "Preserve behavior. " * 1200 + "COMPLETE-CONTRACT-END\n"
    (planning / "external-contract.md").write_text(contract)
    section.write_text(section.read_text() + "\n[Detailed contract](../external-contract.md)\n")
    code, result = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert code == 1 and not result["success"]
    assert "content" not in result["packet"]
    recovery = result["commands"]["retry_context"]
    assert recovery[-2:] == ["--max-words", str(result["packet"]["required_words"])]
    completed = subprocess.run(recovery, cwd=root, capture_output=True, text=True, timeout=30)
    assert completed.returncode == 0, completed.stderr + completed.stdout
    recovered = json.loads(completed.stdout)
    assert recovered["packet"]["success"] and contract.strip() in recovered["packet"]["content"]
    assert recovered["packet"]["word_count"] <= recovered["packet"]["max_words"]
    assert "record" in recovered["commands"]


def test_broken_link_does_not_offer_a_retry_that_repeats_the_same_failure(forge, workspace, capsys):
    _, planning = workspace
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + "\n[Missing](../absent.md)\n")
    code, result = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert code == 1
    assert "retry_context" not in result.get("commands", {})
    assert "absent.md" in result["next_action"]
