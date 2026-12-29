"""Check removed operations at every depth without weakening aggregate gates."""

from __future__ import annotations

import argparse
import importlib
import json
import os
import subprocess
import sys
import threading
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest
from forge_test_helpers import SCRIPT, load_zagrosi_module, run_script_raw, simulate_detached_host, write_lean_plan_fixture
from runtime_support import load_entrypoint, loaded_modules, module_name
from test_runtime_performance import requires_interval_timer


def test_normal_workflow_imports_leave_detached_engine_unloaded():
    package = load_entrypoint(SCRIPT).load_runtime()
    build = {"implement_setup", "implement_verify", "progress", "record_section", "scheduling", "context"}
    for name in sorted(build):
        importlib.import_module(module_name(package, name))
    loaded = loaded_modules(package)
    assert loaded.issuperset(build) and not loaded.intersection({
        "detached_setup", "detached_record", "detached_context", "detached_authority",
        "detached_state", "detached_progress", "handoff", "handoff_host", "recovery",
        "transaction_io", "transaction_state", "secure_io", "pinners",
    })


def cli_commands(parser: argparse.ArgumentParser) -> dict[tuple[str, ...], argparse.ArgumentParser]:
    """Leaf commands by argv prefix, each parser once despite aliases; every subcommand level is required."""
    commands: dict[tuple[str, ...], argparse.ArgumentParser] = {}
    pending: list[tuple[tuple[str, ...], argparse.ArgumentParser]] = [((), parser)]
    while pending:
        path, command = pending.pop()
        children = [action for action in command._actions if isinstance(action, argparse._SubParsersAction)]
        if not children:
            commands[path] = command
        for action in children:
            assert action.required, command.prog
            unique: dict[int, tuple[tuple[str, ...], argparse.ArgumentParser]] = {}
            for name, child in action.choices.items():
                unique.setdefault(id(child), ((*path, name), child))
            pending.extend(unique.values())
    return commands


def test_every_cli_command_resolves_its_lazy_handler():
    forge = load_zagrosi_module()
    cli, handlers = forge.cli, set()
    for command in cli_commands(cli.build_parser()).values():
        handler = command.get_default("handler")
        assert isinstance(handler, tuple) and len(handler) == 2, command.prog
        module = importlib.import_module(f".{handler[0]}", cli.__package__)
        assert callable(getattr(module, handler[1])), command.prog
        handlers.add(handler)
    # Those that link a session or save a state for undo know their commands by these names alone.
    assert forge.session_links.LINKING | forge.undo_marks.BUILDS <= handlers


def detached_argv(path: tuple[str, ...], command: argparse.ArgumentParser, root: Path) -> list[str]:
    """The smallest valid argv that selects detached mode for one command."""
    argv = list(path)
    for action in command._actions:
        if action.required and action.option_strings and action.dest != "implementation_root":
            value = sorted(action.choices)[0] if action.choices else str(root.parent / action.dest)
            argv += [action.option_strings[0], value]
    return [*argv, "--implementation-root", str(root)]


@pytest.fixture
def non_posix_forge(monkeypatch):
    """A fresh runtime on a simulated non-POSIX host where, as on Windows, importing fcntl fails."""
    forge = load_zagrosi_module()
    monkeypatch.setitem(sys.modules, "fcntl", None)
    simulate_detached_host(monkeypatch, forge, "nt")
    return forge


def test_detached_commands_refuse_non_posix_hosts_before_loading_fcntl(tmp_path, capsys, non_posix_forge):
    forge = non_posix_forge
    detached = {
        path: command for path, command in cli_commands(forge.cli.build_parser()).items()
        if any("--implementation-root" in action.option_strings for action in command._actions)
    }
    assert {path[0] for path in detached} >= {"implement-setup", "implement-record-section", "implement-evidence-handoff"}
    contract = forge.detached_contract
    for path, command in sorted(detached.items()):
        exit_code = forge.cli.main(detached_argv(path, command, tmp_path / "-".join(path) / "root"))
        output = capsys.readouterr().out
        result = json.loads(output)
        if path == ("implement-evidence-handoff",):
            assert exit_code == contract.HANDOFF_CLOSED_ERROR_CODES["HANDOFF_PLATFORM_UNAVAILABLE"]
            assert result == {
                "schema": contract.HANDOFF_ERROR_SCHEMA, "purpose": contract.HANDOFF_ERROR_PURPOSE, "section": "S26",
                "status": "failed", "closed_error_code": "HANDOFF_PLATFORM_UNAVAILABLE",
            }
            assert output.encode() == forge.handoff_wire.canonical_json_bytes(result)
        else:
            assert exit_code == 1, path
            assert result["error_code"] == "unsupported-detached-platform", path
            assert result["mode"] == "detached-frozen" and "POSIX" in result["error"], path
    assert not any(tmp_path.iterdir())


def test_detached_status_refuses_non_posix_hosts(tmp_path, capsys, non_posix_forge):
    config = tmp_path / "zagrosi_implement_config.json"
    config.write_text("{}")
    assert non_posix_forge.cli.main(["status", "--path", str(tmp_path)]) == 1
    assert json.loads(capsys.readouterr().out)["error_code"] == "unsupported-detached-platform"
    assert list(tmp_path.iterdir()) == [config]


@pytest.mark.skipif(os.name == "posix", reason="Runs the real entrypoint where detached execution is unavailable")
def test_entrypoint_refuses_detached_commands_on_this_host(tmp_path):
    config = tmp_path / "zagrosi_implement_config.json"
    config.write_text("{}")
    setup = run_script_raw(SCRIPT, "implement-setup", "--sections-dir", str(tmp_path / "sections"),
                           "--implementation-root", str(tmp_path / "root"))
    status = run_script_raw(SCRIPT, "status", "--path", str(tmp_path))
    for refused in (setup, status):
        assert refused.returncode == 1, refused.stderr
        assert json.loads(refused.stdout)["error_code"] == "unsupported-detached-platform"
    handoff = run_script_raw(SCRIPT, "implement-evidence-handoff", "--implementation-root", str(tmp_path / "root"),
                             "--section", "S26")
    assert json.loads(handoff.stdout)["closed_error_code"] == "HANDOFF_PLATFORM_UNAVAILABLE", handoff.stderr
    assert handoff.returncode != 0 and "Traceback" not in setup.stderr + status.stderr + handoff.stderr
    assert list(tmp_path.iterdir()) == [config]


@pytest.mark.parametrize("depth", ["lean", "fast", "standard", "deep"])
@pytest.mark.parametrize("write_evidence", [False, True])
@requires_interval_timer
def test_preflight_only_launches_requested_writer(tmp_path, monkeypatch, capsys, depth, write_evidence):
    forge = load_zagrosi_module()
    plan = write_lean_plan_fixture(tmp_path / "plan")
    config_path = plan / "zagrosi_plan_config.json"
    config = json.loads(config_path.read_text())
    config["depth_mode"] = depth
    config_path.write_text(json.dumps(config))
    calls, inventories = [], []
    process = subprocess.run

    def tracked(argv, **kwargs):
        if argv[0] == sys.executable:
            calls.append(argv[2:])
        else:
            assert argv[:2] == ["git", "ls-files"]
            assert kwargs["timeout"] == 120
            inventories.append(argv)
        return process(argv, **kwargs)

    monkeypatch.setattr(subprocess, "run", tracked)
    monkeypatch.setattr(forge.child_process, "execute", lambda *_args, **_kwargs: pytest.fail("Preflight started a recursive gate worker"))
    args = ["preflight", "--phase", "plan", "--file", str(plan / "spec.md"), "--target-dir", str(tmp_path), "--depth", depth]
    if write_evidence:
        args.append("--write-evidence")
    assert forge.entrypoint.main(args) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["success"]
    evidence_expected = write_evidence or depth in {"standard", "deep"}
    assert [gate["name"] for gate in payload["gates"]] == ["spec-file", "doctor", *(["codebase-evidence"] if evidence_expected else [])]
    assert len(calls) == int(write_evidence)
    assert len(inventories) == int(evidence_expected and not write_evidence)
    if calls:
        assert calls[0][0] == "codebase-evidence" and "--write" in calls[0]
    assert (plan / "codex-evidence.md").exists() is write_evidence


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
@requires_interval_timer
def test_report_writer_does_not_externalize_remaining_postflight_gates(tmp_path, monkeypatch, capsys, depth):
    forge = load_zagrosi_module()
    plan = write_lean_plan_fixture(tmp_path / "plan")
    config_path = plan / "zagrosi_plan_config.json"
    config = json.loads(config_path.read_text())
    config["depth_mode"] = depth
    config_path.write_text(json.dumps(config))
    args = ["postflight", "--phase", "plan", "--planning-dir", str(plan), "--depth", depth]
    expected_rc = forge.entrypoint.main(args)
    expected = json.loads(capsys.readouterr().out)
    calls = []

    def process(argv, **kwargs):
        calls.append(argv[2:])
        assert kwargs["timeout"] == 120
        return subprocess.CompletedProcess(argv, 0, '{"success":true}', "")

    monkeypatch.setattr(subprocess, "run", process)
    assert forge.entrypoint.main([*args, "--write-report"]) == expected_rc
    actual = json.loads(capsys.readouterr().out)
    assert actual["success"] == expected["success"]
    assert [gate for gate in actual["gates"] if gate["name"] != "report"] == expected["gates"]
    assert len(calls) == 1 and calls[0][0] == "report"
    if depth != "lean":
        assert {"lint-evidence", "lint-artifact-schema", "forge-score"} <= {gate["name"] for gate in actual["gates"]}


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
@pytest.mark.parametrize("profile", ["solo", "enterprise", "incident-response"])
def test_score_command_and_row_share_exact_analysis(tmp_path, capsys, depth, profile):
    forge = load_zagrosi_module()
    plan = write_lean_plan_fixture(tmp_path / "plan")
    forge.entrypoint.main(["forge-score", "--planning-dir", str(plan), "--depth", depth, "--profile", profile])
    payload = json.loads(capsys.readouterr().out)
    row = forge.evaluations.forge_score_row(plan, name="example", depth=depth, profile=profile)
    assert row["forge_score"] == payload["forge_score"]
    assert row["components"] == payload["components"]
    assert row["findings"] == payload["finding_count"]


def test_score_uses_direct_analysis_without_emitting_output(tmp_path, monkeypatch, capsys):
    forge = load_zagrosi_module()
    barrier = threading.Barrier(2)

    def analysis(_path, depth):
        barrier.wait(timeout=2)
        return [forge.quality.finding("low", depth, "analyzed")], {"depth_mode": depth}

    def forbidden(*_args, **_kwargs):
        pytest.fail("Scoring invoked a CLI output handler")

    monkeypatch.setattr(forge.validation, "plan_analysis", analysis)
    monkeypatch.setattr(forge.quality, "emit_payload", forbidden)
    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(lambda depth: forge.scoring.plan_findings_for_score(tmp_path, depth), ["lean", "deep"]))
    assert [findings[0].code for findings, _ in results] == ["lean", "deep"]
    assert capsys.readouterr().out == ""
    assert forge.session._QUALITY_CAPTURE.get() is None


def test_html_report_evidence_and_readiness_are_analyzed_once(tmp_path, monkeypatch, capsys):
    forge = load_zagrosi_module()
    plan = write_lean_plan_fixture(tmp_path / "plan")
    calls = Counter()

    def track(name):
        original = getattr(forge.scoring, name)

        def analysis(*args):
            calls[name] += 1
            return original(*args)

        monkeypatch.setattr(forge.scoring, name, analysis)

    for name in ("evidence_findings_for_score", "readiness_findings_for_score"):
        track(name)
    assert forge.evaluations.html_report(argparse.Namespace(planning_dir=str(plan), depth="lean", profile="solo", output=None)) == 0
    assert json.loads(capsys.readouterr().out)["success"]
    assert set(calls.values()) == {1}
