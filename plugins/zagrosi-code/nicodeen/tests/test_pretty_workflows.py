"""Readable workflow output must retain the decisions available in JSON."""

from __future__ import annotations

from contextlib import redirect_stdout
import io
import json
import os
from pathlib import Path
import shlex
import sys

import pytest

from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan
from test_compatibility_workflows import workspace, write_checks


@pytest.fixture
def forge():
    return load_runtime(Path(__file__).resolve().parents[1] / "scripts/zagrosi_skills.py")


def invoke(forge, capsys, *args):
    code = forge.entrypoint.main(list(args))
    return code, capsys.readouterr().out


def redirected(forge, encoding, *args):
    with io.TextIOWrapper(io.BytesIO(), encoding=encoding, write_through=True) as stream:
        with redirect_stdout(stream):
            code = forge.entrypoint.main(list(args))
        return code, stream.buffer.getvalue().decode(encoding)


@pytest.mark.parametrize("encoding, arrow", [("utf-8", "→"), ("cp1252", "->"), ("ascii", "->")])
def test_redirected_pretty_preserves_results_and_exit_codes(forge, monkeypatch, encoding, arrow):
    review = {"success": True, "base": "before", "head": "after", "file_count": 1, "files": [{"path": "café/東京.py", "why": "code", "patch": ""}], "findings": [], "impact": [],
              "reproduction": None, "gaps": []}
    monkeypatch.setattr(forge.review_diff, "_review", lambda args: review)
    code, text = redirected(forge, encoding, "review-diff", "--pretty")
    assert code == 0 and f"before {arrow} after" in text
    assert ("東京" if encoding == "utf-8" else r"\u6771\u4eac") in text
    if encoding != "ascii":
        assert "café" in text
    code, raw = redirected(forge, encoding, "review-diff")
    assert code == 0 and json.loads(raw) == review

    comparison = {
        "status": "regression", "equivalent": True, "base": "before", "head": "after",
        "counters": {"queries": {"before": 2, "after": 102, "limit": 2, "status": "regression"}},
        "timing": {"before_ms": 20, "after_ms": 25, "status": "observed"},
    }
    monkeypatch.setattr(forge.performance, "_compare", lambda args: comparison)
    code, text = redirected(forge, encoding, "performance", "--base", "HEAD", "--pretty")
    assert code == 1 and f"queries: 2 {arrow} 102" in text and "regression" in text


def test_redirected_inbox_preserves_recipient_and_message(forge, monkeypatch):
    request = {"id": "1", "state": "requested", "commit": "abc", "author": "Alex",
               "accepted_by": None, "recipient": "Sam", "text": "Check café.py", "result": None}
    monkeypatch.setattr(forge.team_commands, "_dispatch", lambda args: {"success": True, "inbox": [request]})
    code, text = redirected(forge, "cp1252", "team", "inbox", "--session", "s", "--generation", "g", "--pretty")
    assert code == 0 and "Alex -> Sam: Check café.py" in text


@pytest.mark.parametrize("command,flag,exit_code", [
    ("status", "--path", 0), ("next-section", "--planning-dir", 1),
])
def test_blocked_admission_is_actionable_in_readable_cli(forge, tmp_path, capsys, command, flag, exit_code):
    planning = make_plan(tmp_path / "plan with spaces")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace("Verdict: pass", "Verdict: blocked"))
    arguments = [command, flag, str(planning)]
    code, raw = invoke(forge, capsys, *arguments)
    payload = json.loads(raw)
    assert code == exit_code
    assert payload["admission"]["success"] is False

    pretty_code, pretty = invoke(forge, capsys, *arguments, "--pretty")
    assert pretty_code == code
    assert "Admission: BLOCKED" in pretty
    assert "compact-review-incomplete" in pretty
    assert "blocked findings must be resolved" in pretty
    assert str(section.resolve()) in pretty
    assert pretty.count("compact-review-incomplete") == 1
    if payload.get("next_action"):
        assert payload["next_action"] in pretty


def test_resume_retains_changed_inputs_and_pending_verification(forge):
    payload = {
        "success": True, "planning_dir": "/work/plan", "next_section": SECTION,
        "next_action": "resolve pending verification and retry recording",
        "resume": {"stage": "verified", "evidence_current": False,
                   "verification_pending": True, "blocking_gates": ["implementation-drift"],
                   "changed_inputs": ["code:src/labels.py"],
                   "notes": "Preserve the public error message."},
        "commands": {"record": ["python", "/plugin with spaces/forge.py", "implement-record-section",
                                "--section", SECTION, "--flight", "strict"]},
        "packet": {"content": "FULL-CONTEXT-DO-NOT-ECHO" * 500},
    }
    pretty = forge.readable.format_pretty(payload)
    for detail in (payload["next_action"], "implementation-drift", "code:src/labels.py",
                   "Preserve the public error message.", "implement-record-section", "--flight", "strict"):
        assert detail in pretty
    assert "FULL-CONTEXT-DO-NOT-ECHO" not in pretty
    assert "Evidence current: no" in pretty
    assert "Verification pending: yes" in pretty


def test_context_retry_keeps_error_and_complete_command(forge):
    payload = {
        "success": False, "planning_dir": "/work/plan", "next_section": SECTION,
        "next_action": "repair context before implementation",
        "packet": {"success": False, "error": "Complete section requires 3150 words.", "required_words": 3150},
        "commands": {"retry_context": ["python", "/plugin with spaces/forge.py", "next-section",
                                       "--planning-dir", "/work/plan with spaces", "--max-words", "3150"]},
    }
    pretty = forge.readable.format_pretty(payload)
    assert payload["packet"]["error"] in pretty
    assert payload["next_action"] in pretty
    for value in ("next-section", "/plugin with spaces/forge.py", "/work/plan with spaces", "--max-words", "3150"):
        assert value in pretty


def test_saved_record_and_failed_next_entry_stay_distinct(forge):
    payload = {
        "success": True, "recorded": True, "section": SECTION, "next_section": "section-02-consumer",
        "entry": {"success": False, "next_action": "repair next-section context; preceding record is saved",
                  "error": "Cannot read linked contract.",
                  "commands": {"retry_context": ["python", "forge.py", "next-section", "--planning-dir", "/work/plan"]}},
    }
    pretty = forge.readable.format_pretty(payload)
    assert "Recorded: yes" in pretty
    assert "Next entry: BLOCKED" in pretty
    assert payload["entry"]["next_action"] in pretty
    assert payload["entry"]["error"] in pretty
    assert "--planning-dir" in pretty


def test_provider_status_displays_readiness_without_auth_calls(forge, monkeypatch, capsys):
    monkeypatch.setattr(forge.providers.shutil, "which", lambda name: "/native/" + name if name != "claude" else None)

    def forbidden(*args, **kwargs):
        pytest.fail("Listing availability must not call a native CLI.")

    monkeypatch.setattr(forge.providers, "execute", forbidden)
    monkeypatch.setenv("XAI_API_KEY", "local-test-secret")
    monkeypatch.delenv("MISTRAL_API_KEY", raising=False)
    code, pretty = invoke(forge, capsys, "provider-status", "--pretty")
    assert code == 0
    assert "codex" in pretty and "gemini" in pretty and "claude" in pretty
    assert "available" in pretty.lower() and "unavailable" in pretty.lower()
    assert "unchecked" in pretty
    assert "codex login" in pretty and "claude auth login" in pretty
    assert "do not prove model access" in pretty
    assert "grok: XAI_API_KEY set" in pretty
    assert "mistral: MISTRAL_API_KEY unset" in pretty
    assert "local-test-secret" not in pretty


def test_api_review_requires_a_model_in_the_readable_report(forge):
    pretty = forge.readable.format_pretty({
        "schema": "forge-provider-review-v1", "provider": "grok", "transport": "api",
        "success": False, "requested_model": None, "observed_models": [],
    })
    assert "Transport: api" in pretty
    assert "Requested model: required" in pretty


@pytest.mark.parametrize("identity,observed", [
    ("unreported", []), ("mismatch_or_alias", ["reported-exact-model"]),
])
def test_provider_review_preserves_model_identity_and_result_location(forge, identity, observed):
    payload = {
        "schema": "forge-provider-review-v1", "success": identity == "unreported", "provider": "claude",
        "requested_model": "requested-exact-model", "observed_models": observed, "model_identity": identity,
        "output": "/work/reviews/claude review.json", "review": "REVIEW-BODY-DO-NOT-ECHO" * 500,
        "error": "Reported model differs." if observed else None,
    }
    pretty = forge.readable.format_pretty(payload)
    for value in ("claude", "requested-exact-model", identity, payload["output"], *observed):
        assert value in pretty
    if payload["error"]:
        assert payload["error"] in pretty
    assert "REVIEW-BODY-DO-NOT-ECHO" not in pretty


def test_bounded_readable_diagnostics_retain_full_report(forge, tmp_path):
    findings = [{"severity": "high", "code": f"failure-{number:02d}",
                 "message": f"Repair contract {number}."} for number in range(20)]
    report = tmp_path / "full report.json"
    report.write_text(json.dumps({"findings": findings}))
    payload = {"success": False, "next_section": None, "next_action": "repair the listed contracts",
               "diagnostics": findings, "full_report": str(report)}
    pretty = forge.readable.format_pretty(payload)
    assert "failure-00" in pretty
    assert "more finding(s)" in pretty
    assert "failure-19" not in pretty
    assert str(report) in pretty
    assert json.loads(report.read_text())["findings"] == findings


def test_recovery_catalog_and_help_expose_parseable_examples(forge, capsys):
    names = {"next-section", "implement-progress", "context-brief", "implementation-packet", "parallel-plan"}
    code, raw = invoke(forge, capsys, "commands", "--verbose")
    assert code == 0
    catalog = {row["name"]: row for row in json.loads(raw)["commands"]}
    assert names <= catalog.keys()
    parser = forge.cli.build_parser()
    help_text = " ".join(parser.format_help().split())
    for name in sorted(names):
        row = catalog[name]
        assert row["summary"] in help_text
        assert row["examples"], name
        for example in row["examples"]:
            argv = shlex.split(example)
            assert argv[0] == name
            assert parser.parse_args(argv).func


def test_verbose_readable_catalog_adds_examples_only_when_requested(forge, capsys):
    code, compact = invoke(forge, capsys, "commands", "--phase", "implement", "--pretty")
    assert code == 0
    assert "zagrosi_skills.py" not in compact
    code, verbose = invoke(forge, capsys, "commands", "--phase", "implement", "--verbose", "--pretty")
    assert code == 0
    assert f"Examples start with: {forge.command_args.INTERPRETER} " in verbose
    assert "\n      next-section --planning-dir" in verbose and "\n      implement-progress --planning-dir" in verbose


def test_provider_recovery_keeps_reason_and_safe_cleanup_diagnostic(forge):
    payload = {"schema": "forge-provider-review-v1", "success": False, "provider": "codex",
               "failure_kind": "timeout", "recovery": "Use a smaller packet or a longer deadline.",
               "termination_error": "process group termination unconfirmed"}
    pretty = forge.readable.format_pretty(payload)
    assert "Failure: timeout" in pretty
    assert payload["recovery"] in pretty
    assert payload["termination_error"] in pretty


def test_provider_preflight_keeps_uncertainty_visible(forge):
    payload = {"success": True, "providers": [{"provider": "claude", "available": True,
               "authentication": "unchecked", "cli": {"status": "unknown", "version": "2.1.285",
               "reason": "Help does not validate arguments."}}]}
    pretty = forge.readable.format_pretty(payload)
    assert "CLI: unknown (2.1.285)" in pretty
    assert "Help does not validate arguments." in pretty
    assert "authentication: unchecked" in pretty


INTERPRETER = "python" if os.name == "nt" else "python3"


def agent_run(forge, capsys, *args):
    code, raw = invoke(forge, capsys, *args)
    return code, json.loads(raw)


def setup_args(*extra):
    return ("implement-setup", "--sections-dir", "planning/sections", "--target-dir", "target", "--flight", "off", *extra)


def test_agent_view_keeps_next_command_and_drops_echoes(forge, tmp_path, capsys, monkeypatch):
    target = workspace(tmp_path)[1]
    monkeypatch.chdir(tmp_path)
    code, raw = invoke(forge, capsys, *setup_args())
    full = json.loads(raw)
    assert code == 0 and full["commands"]["record"][:2] == [INTERPRETER, str(forge.package.CLI_PATH)]
    monkeypatch.setenv("CLAUDECODE", "1")
    assert invoke(forge, capsys, *setup_args("--full-output")) == (code, raw)

    view_code, view = agent_run(forge, capsys, *setup_args())
    prefix = f'{INTERPRETER} "{forge.package.CLI_PATH}" '
    assert view_code == 0 and view["next_command"].startswith(prefix)
    assert view["next_command"][len(prefix):].replace("'", "").split() == [
        "implement-verify", "--planning-dir", "planning", "--target-dir", "target", "--section", SECTION,
        "--stage", "baseline", "--", "<command>", "<argument>"]
    assert view["packet"] == {"content": full["packet"]["content"]}
    assert view["next_action"] == full["next_action"]
    assert not {"commands", "config_path", "git", "ready_sections", "record_options", "section_progress",
                "sections_dir", "state_path", "target_dir"} & set(view)

    write_checks(target)
    checks = ["--", sys.executable, "-B", str(target / "tests/callers.py")]
    assert invoke(forge, capsys, "implement-verify", "--planning-dir", "planning", "--target-dir", "target",
                  "--section", SECTION, "--stage", "baseline", *checks)[0] == 0
    code, candidate = agent_run(forge, capsys, "next-section", "--planning-dir", "planning")
    assert code == 0 and candidate["next_command"].endswith(" --stage candidate " + shlex.join(checks))


def test_agent_view_sends_each_packet_once(forge, tmp_path, capsys, monkeypatch):
    write_checks(workspace(tmp_path)[1])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("CODEX_THREAD_ID", "agent-thread")
    assert agent_run(forge, capsys, *setup_args())[1]["packet"]["content"]
    code, activated = agent_run(forge, capsys, *setup_args("--section", SECTION))
    assert code == 0 and activated["next_command"] and activated["packet"] == forge.agent_view.PACKET_SENT
    # A fresh session may start with next-section before any progress exists.
    code, fresh = agent_run(forge, capsys, "next-section", "--planning-dir", "planning")
    assert code == 0 and fresh["next_command"] and fresh["packet"]["content"]

    code, progress = agent_run(forge, capsys, "implement-progress", "--planning-dir", "planning", "--section", SECTION,
                               "--stage", "red", "--command", "pytest", "--result", "1 failed")
    assert code == 0 and progress == {"success": True, "event_count": 1, "planning_dir": "planning"}
    code, resumed = agent_run(forge, capsys, "next-section", "--planning-dir", "planning")
    assert code == 0 and resumed["resume"]["stage"] == "red" and resumed["packet"]["content"]
    code, reactivated = agent_run(forge, capsys, *setup_args("--section", SECTION))
    assert code == 0 and reactivated["resume"]["stage"] == "red" and reactivated["packet"]["content"]
    code, typo = agent_run(forge, capsys, "implement-progress", "--planning-dir", "planning", "--section", "section-1",
                           "--stage", "red", "--command", "pytest", "--result", "1 failed")
    assert code == 0 and typo["event"]["snapshot_error"]


def test_agent_view_dedupes_files_and_omits_passed_gates(forge, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    plan = str(tmp_path / "plan" / "codex-plan.md")
    passed = {"name": "lint-plan", "success": True, "score": 100}
    failed = {"name": "traceability", "success": False, "payload": {"findings": [{"code": "orphan-sections"}]}}
    view = forge.agent_view.agent_view({
        "success": True, "files_found": {"research": plan, "spec": str(tmp_path / "spec.md"), "plan": plan},
        "preflight": {"success": True, "phase": "plan", "gates": [passed], "blocking_gates": []},
        "admission": {"success": False, "stage": "admission", "gates": [passed, failed], "blocking_gates": ["traceability"]},
        "gates": [passed, failed], "warnings": [], "scaffold": {"created": [], "unfinished": False},
        "ready_sections": [SECTION], "test_command": str(tmp_path / "run_tests.sh"),
        "whole_change_review": {"start": {"commit": None}, "state": "due", "notes": []},
    })
    assert view == {
        "success": True, "files_found": {"research+plan": "plan/codex-plan.md", "spec": "spec.md"},
        "admission": {"success": False, "gates": [failed], "blocking_gates": ["traceability"]}, "gates": [failed],
        "test_command": str(tmp_path / "run_tests.sh"),
        "whole_change_review": {"start": {"commit": None}, "state": "due", "notes": []},
    }
    # With several ready sections, the earlier entry may have sent another section's packet.
    packet = {"success": True, "section": SECTION, "content": "brief"}
    parallel = {"success": True, "ready_sections": [SECTION, "section-02-other"], "packet": packet}
    assert forge.agent_view.agent_view(parallel, repeat_packet=True)["packet"] == {"content": "brief"}
