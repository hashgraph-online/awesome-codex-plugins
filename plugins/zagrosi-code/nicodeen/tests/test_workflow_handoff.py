"""Completion and context recovery suggest only the work still required."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

from forge_test_helpers import ROOT, declare_test_command, seed_red, write_test_command
from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan


def invoke(forge, capsys, *args):
    code = forge.entrypoint.main(list(args))
    return code, json.loads(capsys.readouterr().out)


def complete_plan(forge, capsys, planning: Path, target: Path, depth: str = "lean"):
    """Set up the only section, capture its integration receipt and record it; return setup argv and record."""
    setup = ("implement-setup", "--sections-dir", str(planning / "sections"),
             "--target-dir", str(target), "--depth", depth, "--flight", "off")
    code, payload = invoke(forge, capsys, *setup)
    assert code == 0, payload
    declare_test_command(planning, sys.executable, "-c", "pass")
    seed_red(planning, SECTION, [sys.executable, "-c", "pass"])
    code, receipt = invoke(forge, capsys, "implement-verify", "--planning-dir", str(planning),
                           "--target-dir", str(target), "--section", SECTION, "--integration",
                           "--", sys.executable, "-c", "pass")
    assert code == 0, receipt
    code, recorded = invoke(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                            "--target-dir", str(target), "--section", SECTION, "--review-status", "pass",
                            "--verification-receipt", receipt["receipt_path"], "--flight", "off")
    assert code == 0, recorded
    return setup, recorded


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
def test_completed_handoff_reuses_fresh_receipt(tmp_path, capsys, monkeypatch, depth):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning = make_plan(tmp_path / "plan", depth)
    target = tmp_path / "repo"
    target.mkdir()
    source = target / "source.py"
    source.write_text("value = 1\n")
    setup, recorded = complete_plan(forge, capsys, planning, target, depth)
    assert forge.verification.integration_report(planning, target)["success"]
    monkeypatch.setattr(forge.verification, "run_check", lambda *_a, **_kw: pytest.fail("Handoff repeated tests"))
    results = [recorded]
    commands = [setup, ("next-section", "--planning-dir", str(planning)), ("status", "--path", str(planning))]
    for args in commands:
        code, result = invoke(forge, capsys, *args)
        assert code == 0, result
        results.append(result)
    for result in results:
        assert result["integration_verification"]["success"]
        action = result["next_action"]
        # Nothing is saved yet, so the whole-change review comes before postflight.
        assert result["whole_change_review"]["state"] == "due"
        assert action.index("run the whole-change review") < action.index("postflight")
        assert "verify_integration" not in result["commands"]
        postflight = result["commands"]["postflight"]
        assert "--run-tests" not in postflight
        assert postflight[postflight.index("--target-dir") + 1] == str(target)
    source.write_text("value = 2\n")
    for args in commands:
        code, result = invoke(forge, capsys, *args)
        assert code == 0, result
        assert not result["integration_verification"]["success"]
        assert "verify_integration" in result["commands"]
        action = result["next_action"]
        assert action.index("capture") < action.index("run the whole-change review") < action.index("postflight")


def test_finish_follows_saved_whole_change_review(tmp_path, capsys, monkeypatch):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    actions = forge.actions
    planning = make_plan(tmp_path / "plan")
    target = tmp_path / "repo"
    target.mkdir()
    source = target / "source.py"
    source.write_text("value = 1\n")
    # Keep Git from finding a checkout above a --basetemp inside one.
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    complete_plan(forge, capsys, planning, target)
    # Section records keep deferrals for the whole-change rulings; --notes holds one string, so all of them.
    notes = actions.implementation_commands(planning, SECTION, target_dir=target)["record_options"]["--notes"]
    assert notes.startswith("One string holding every justified review deferral")
    # finish-review.md saves exactly the markers the helper reads.
    guide = " ".join((ROOT / "skills/implement/references/finish-review.md").read_text(encoding="utf-8").split())
    for marker, values in ((actions.WHOLE_CHANGE_FINDINGS, "{findings}"), (actions.WHOLE_CHANGE_RULINGS, "{rulings}")):
        assert f"--stage review --notes '{marker} {{model}}: {values}'" in guide
    # Learn follows the rulings on every path, so each resumed Finish reaches it before postflight.
    for action in actions.FINISH_ACTIONS.values():
        assert "apply Learn from finish-review.md" in action, action
        assert action.index("Learn") < action.index("postflight"), action

    def status():
        code, result = invoke(forge, capsys, "status", "--path", str(planning))
        assert code == 0, result
        return result["whole_change_review"], result["next_action"], result["commands"]

    def save(stage, note):
        code, saved = invoke(forge, capsys, "implement-progress", "--planning-dir", str(planning),
                             "--section", SECTION, "--stage", stage, "--notes", note)
        assert code == 0, saved

    def capture():
        code, receipt = invoke(forge, capsys, "implement-verify", "--planning-dir", str(planning),
                               "--target-dir", str(target), "--", sys.executable, "-c", "pass")
        assert code == 0, receipt

    # A target outside Git saves no start commit.
    assert status()[0] == {"state": "due", "start": None, "notes": []}
    save("review", "section review: no findings")  # only marked review events count
    save("red", f"{actions.WHOLE_CHANGE_RULINGS} m: misfiled")
    assert status()[0]["state"] == "due"
    findings = f"{actions.WHOLE_CHANGE_FINDINGS} m: one confirmed defect"
    save("review", findings)
    review, action, commands = status()
    # A resumed session reads the saved findings from status.
    assert review == {"state": "fixing", "start": None, "notes": [findings]}
    assert "never review the whole change again" in action and "re-review only the fixes" in action
    assert "run the whole-change review" not in action and "whole_change_review.notes" in action
    # A current receipt already covers fixes made before it, so only new fixes need a capture.
    assert "only if that changes files" in action and "verify_integration" not in commands
    source.write_text("value = 2\n")
    review, action, commands = status()
    assert review["state"] == "fixing" and "verify_integration" in commands and "after the fixes" in action
    assert action.index("capture") < action.index("rulings") < action.index("postflight")
    # A session lost after capturing its fixes resumes at the re-review, not another full run.
    capture()
    review, action, commands = status()
    assert review["state"] == "fixing" and "only if that changes files" in action and "verify_integration" not in commands
    rulings = f"{actions.WHOLE_CHANGE_RULINGS} m: 1 fixed"
    save("review", rulings)
    review, action, commands = status()
    assert review["state"] == "done" and review["notes"] == [findings, rulings]
    assert action.startswith("apply Learn") and "whole_change_review.notes" in action and "verify_integration" not in commands
    source.write_text("value = 3\n")
    review, action, commands = status()
    assert review["state"] == "done" and "verify_integration" in commands
    assert "run the whole-change review" not in action and action.index("capture") < action.index("postflight")
    # Rulings older than the receipt still end the review: recaptures never repeat it.
    capture()
    review, action, commands = status()
    assert review["state"] == "done" and action.startswith("apply Learn") and "verify_integration" not in commands
    progress = forge.storage.progress_path(planning / "implementation")
    assert progress.name == "nicodeen-progress.json"
    progress.write_text("{")
    review, action, _ = status()
    assert review["state"] == "unreadable" and review["error"] and review["path"] == str(progress)
    assert action.startswith("repair")


def test_malformed_start_is_never_passed_on(tmp_path):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning = make_plan(tmp_path / "plan")
    path = forge.state.implementation_state_path(planning)
    path.parent.mkdir(parents=True)
    # Agents hand the saved commit to git, where this would act as an option.
    path.write_text(json.dumps({"completed_sections": {}, "start": {"commit": "--output=x", "branch": None, "dirty": []}}))
    review = forge.actions.whole_change_review(planning)
    # Ignored, not sent for repair: the same file holds every section record, and progress still sets the state.
    assert review["state"] == "due" and review["start"] is None and str(path) in review["start_error"]


def test_setup_saves_start_commit_once(tmp_path, capsys):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning = make_plan(tmp_path / "plan")
    target = tmp_path / "repo"
    target.mkdir()

    def git(*args):
        return subprocess.run(["git", "-c", "user.name=Forge", "-c", "user.email=forge@example.invalid",
                               "-c", "commit.gpgsign=false", *args], cwd=target, check=True,
                              capture_output=True, text=True).stdout.strip()

    git("init", "-q")
    (target / "source.py").write_text("value = 1\n")
    git("add", "source.py")
    git("commit", "-qm", "base")
    (target / "notes.txt").write_text("predates the work\n")
    start = {"commit": git("rev-parse", "HEAD"), "branch": git("branch", "--show-current"), "dirty": ["?? notes.txt"]}
    setup, _ = complete_plan(forge, capsys, planning, target)
    assert forge.state.load_implementation_state(planning)["start"] == start
    git("commit", "--allow-empty", "-qm", "later")
    code, payload = invoke(forge, capsys, *setup)
    assert code == 0, payload
    # Finish diffs from the commit implement first saw; setup never rewrites it.
    assert payload["whole_change_review"]["start"] == start


def test_setup_in_repository_without_commits_saves_null_start(tmp_path, capsys):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning = make_plan(tmp_path / "plan")
    target = tmp_path / "repo"
    subprocess.run(["git", "init", "-q", str(target)], check=True, capture_output=True)
    (target / "source.py").write_text("value = 1\n")
    code, payload = invoke(forge, capsys, "implement-setup", "--sections-dir", str(planning / "sections"),
                           "--target-dir", str(target), "--depth", "lean", "--flight", "off")
    assert code == 0, payload
    branch = subprocess.run(["git", "branch", "--show-current"], cwd=target, check=True,
                            capture_output=True, text=True).stdout.strip()
    # finish-review.md diffs a null start from the empty tree.
    assert forge.state.load_implementation_state(planning)["start"] == {"commit": None, "branch": branch,
                                                                        "dirty": ["?? source.py"]}


@pytest.mark.parametrize("receipt", [None, "{", '{"source":"captured","outcome":"failed","exit_code":1}'])
def test_missing_or_invalid_receipt_requests_verification(tmp_path, receipt):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning = make_plan(tmp_path / "plan")
    target = tmp_path / "repo"
    target.mkdir()
    if receipt is not None:
        path = forge.verification.receipt_path(planning)
        path.parent.mkdir(parents=True)
        path.write_text(receipt)
    result = forge.actions.implementation_commands(planning, target_dir=target)
    assert not result["integration_verification"]["success"]
    assert result["commands"]["verify_integration"][-5:] == ["--", "uv", "run", "pytest", "tests/test_labels.py"]


def test_integration_command_names_host_shell_assignments(tmp_path):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning = make_plan(tmp_path / "plan")
    write_test_command(planning, "PYTHONPATH=src python3 -m unittest")
    target = tmp_path / "repo"
    target.mkdir()
    result = forge.actions.implementation_commands(planning, target_dir=target)
    assert result["commands"]["verify_integration"][-4:] == ["--", "python3", "-m", "unittest"]
    assert "Set PYTHONPATH=src in the host shell" in result["integration_inputs"]
    assert "put `env PYTHONPATH=src` before the command" in result["integration_inputs"]
    # Agent hosts' compact view keeps both: the declared argv as next_command and the host-shell inputs.
    view = forge.agent_view.agent_view(result)
    assert view["next_command"].endswith(" -- python3 -m unittest")
    assert view["integration_inputs"] == result["integration_inputs"]


@pytest.mark.parametrize("declared", ['pytest "unterminated', "cd web && npm run test", "PYTHONPATH=src",
                                      r"pytest tests\ unit"])
def test_status_says_why_test_command_cannot_bind(tmp_path, capsys, monkeypatch, declared):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning = make_plan(tmp_path / "plan")
    write_test_command(planning, declared)
    target = tmp_path / "repo"
    target.mkdir()
    code, payload = invoke(forge, capsys, "implement-setup", "--sections-dir", str(planning / "sections"),
                           "--target-dir", str(target), "--depth", "lean", "--flight", "off")
    assert code == 0, payload
    verify = ("implement-verify", "--planning-dir", str(planning), "--target-dir", str(target))
    seed_red(planning, SECTION, [sys.executable, "-c", "pass"])
    code, receipt = invoke(forge, capsys, *verify, "--section", SECTION, "--", sys.executable, "-c", "pass")
    assert code == 0, receipt
    code, recorded = invoke(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                            "--target-dir", str(target), "--section", SECTION, "--review-status", "pass",
                            "--verification-receipt", receipt["receipt_path"], "--flight", "off")
    assert code == 0, recorded
    code, refused = invoke(forge, capsys, *verify, "--", sys.executable, "-c", "pass")
    assert code == 1 and refused["error"].startswith("Declared test_command"), refused
    monkeypatch.setenv("CLAUDECODE", "1")
    code, full = invoke(forge, capsys, "status", "--path", str(planning), "--full-output")
    assert code == 0, full
    assert full["commands"]["verify_integration"][-3:] == ["--", "<command>", "<argument>"]
    assert full["test_command_error"] == refused["error"]
    code, compact = invoke(forge, capsys, "status", "--path", str(planning))
    assert code == 0 and "commands" not in compact, compact
    assert compact["next_command"].endswith(" -- '<command>' '<argument>'")
    assert compact["test_command_error"] == refused["error"]


def test_context_retry_preserves_target_and_profile(tmp_path, capsys):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning = make_plan(tmp_path / "plan")
    target = tmp_path / "repo with spaces"
    target.mkdir()
    result = forge.resume.section_entry(planning, SECTION, target_dir=target, profile="enterprise", max_words=1)
    assert not result["success"]
    argv = result["commands"]["retry_context"]
    args = forge.cli.build_parser().parse_args(argv[2:])
    assert args.target_dir == str(target)
    assert args.profile == "enterprise"
    code, recovered = invoke(forge, capsys, *argv[2:])
    assert code == 0, recovered
    record = recovered["commands"]["record"]
    assert record[record.index("--target-dir") + 1] == str(target)
    assert record[record.index("--profile") + 1] == "enterprise"
    assert recovered["packet"]["success"]
