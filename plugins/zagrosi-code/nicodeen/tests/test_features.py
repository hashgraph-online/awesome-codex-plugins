"""Feature discovery is read-only. Only current journey receipts establish a result."""
import json
import sys

import pytest

from forge_test_helpers import ROOT, git_out, run_script_raw
from test_acceptance_journeys import capture, case, declare
from test_verification_receipts import SECTION, invoke, workspace


LOGIN = {
    "name": "Daily update", "aliases": ["login catch-up", "updater"], "entry": "source.py",
    "plan": "planning", "section": SECTION, "journey": "schedule",
}


def save(target, *features):
    path = target / ".nicodeen" / "features.json"
    path.parent.mkdir(exist_ok=True)
    path.write_text(json.dumps(features), encoding="utf-8")
    return path


@pytest.fixture
def project(workspace):
    runtime, planning, target = workspace
    planning = planning.rename(target / "planning")
    return runtime, planning, target


def features(project, capsys, *args):
    return invoke(project, capsys, "features", *args, "--target-dir", str(project[2]))


def test_lookup_uses_the_declared_check_and_live_receipt(project, capsys):
    row = case("schedule")
    declare(project, [row])
    save(project[2], LOGIN)
    code, result = features(project, capsys, "lookup", "LOGIN catch_up")
    assert code == 0 and result["feature"] == LOGIN
    assert result["journey"]["status"] == "missing"
    assert not (project[1] / "implementation").exists()
    assert capture(project, capsys, row)[0] == 0
    code, result = features(project, capsys, "lookup", "Daily update")
    assert code == 0 and result["journey"]["status"] == "passed"
    assert result["journey"]["argv"] == row["argv"]
    assert result["journey"]["expected"] == row["expected"]
    code, draft = invoke(project, capsys, "outcomes", "preview", "--target-dir", str(project[2]),
                         "--feature", "login catch-up", "--request", "Issue 12", "--decision", "Support manual runs?")
    assert code == 0 and draft["shared"] is False and draft["argv"] == row["argv"]
    assert draft["receipt_digest"] == result["journey"]["receipt_digest"]
    (project[2] / "source.py").write_text("value = 2\n")
    assert features(project, capsys, "lookup", "updater")[1]["journey"]["status"] == "stale"


@pytest.mark.parametrize("field", ["entry", "driver"])
def test_ignored_unowned_file_cannot_support_a_feature_pass(project, capsys, field):
    target = project[2]
    git_out(target, "init", "-q")
    (target / ".gitignore").write_text("local.py\n")
    (target / "local.py").write_text("version = 1\n")
    row = case("schedule")
    declare(project, [row])
    save(target, LOGIN | {field: "local.py"})
    assert capture(project, capsys, row)[0] == 0
    (target / "local.py").write_text("version = 2\n")
    code, result = features(project, capsys, "lookup", "updater")
    assert code == 0 and result["journey"]["status"] == "uncovered"
    assert result["journey"]["uncovered_sources"] == ["local.py"]
    code, draft = invoke(project, capsys, "outcomes", "preview", "--target-dir", str(target),
                         "--feature", "updater", "--request", "Issue 12", "--decision", "Support manual runs?")
    assert code == 0 and draft["status"] == "uncovered"


def test_ignored_linked_map_does_not_block_capture_or_supply_a_pass(project, capsys):
    runtime, planning, target = project
    git_out(target, "init", "-q")
    (target / ".gitignore").write_text(".nicodeen\n")
    row = case("schedule")
    declare(project, [row])
    outside = target.parent / "outside"
    outside.mkdir()
    (outside / "features.json").write_text(json.dumps([LOGIN]))
    linked = target / ".nicodeen"
    try:
        linked.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Creating a directory symlink requires additional privileges")

    assert capture(project, capsys, row)[0] == 0
    assert features(project, capsys, "lookup", "updater")[0] == 1
    with pytest.raises(ValueError, match=r"schedule \(uncovered\)"):
        runtime.journeys.completion(planning, target, SECTION)
    linked.unlink()
    with pytest.raises(ValueError, match=r"schedule \(stale\)"):
        runtime.journeys.completion(planning, target, SECTION)
    assert capture(project, capsys, row)[0] == 0
    assert runtime.journeys.completion(planning, target, SECTION)["schedule"]["status"] == "passed"


def test_ignored_driver_covered_by_section_ownership_still_tracks_edits(project, capsys):
    target = project[2]
    git_out(target, "init", "-q")
    (target / ".gitignore").write_text("tests/\n")
    driver = target / "tests/test_labels.py"
    driver.parent.mkdir()
    driver.write_text("version = 1\n")
    row = case("schedule")
    declare(project, [row])
    save(target, LOGIN | {"driver": "tests/test_labels.py"})
    assert capture(project, capsys, row)[0] == 0
    assert features(project, capsys, "lookup", "updater")[1]["journey"]["status"] == "passed"
    driver.write_text("version = 2\n")
    assert features(project, capsys, "lookup", "updater")[1]["journey"]["status"] == "stale"


def test_lookup_never_executes_the_declared_command_or_substitutes_a_passing_case(project, capsys):
    marker = project[2].parent / "check-ran"
    command = [sys.executable, "-c", "from pathlib import Path; Path('../check-ran').touch(); raise SystemExit(9)",
               "test_schedule"]
    row = case("schedule", argv=command)
    other = case("different")
    declare(project, [row, other])
    save(project[2], LOGIN)
    assert capture(project, capsys, other)[0] == 0
    assert features(project, capsys, "lookup", "updater")[1]["journey"]["status"] == "missing"
    assert not marker.exists()
    assert capture(project, capsys, row)[0] == 1 and marker.exists()
    code, result = features(project, capsys, "lookup", "updater")
    assert code == 0 and result["journey"]["status"] == "failed"
    assert result == project[0].features.lookup(project[2], "updater")
    receipt = project[0].journeys.receipt_path(project[1], SECTION, "schedule")
    receipt.write_text("{}", encoding="utf-8")
    assert features(project, capsys, "lookup", "updater")[1]["journey"]["status"] == "invalid"


def test_shared_alias_lists_even_a_stale_choice_without_selecting_a_check(project, capsys):
    declare(project, [case("schedule")])
    save(project[2], LOGIN, {"name": "Replay", "aliases": ["Updater"], "entry": "removed.py"})
    code, result = features(project, capsys, "lookup", "updater")
    assert code == 1 and result["status"] == "ambiguous"
    assert result["choices"] == ["Daily update", "Replay"] and "journey" not in result
    code, result = features(project, capsys, "lookup", "daily")
    assert code == 1 and result["status"] == "unknown" and "journey" not in result
    assert features(project, capsys, "lookup", "Daily update")[0] == 0
    code, check = features(project, capsys, "check")
    assert code == 1 and "removed.py" in str(check["errors"])
    assert check["ambiguous"] == {"updater": ["Daily update", "Replay"]}


def test_discover_ui_route_before_planning_without_starting_the_driver(project, capsys):
    target = project[2]
    row = {"name": "Queue", "entry": "source.py", "route": "/orders/open", "driver": "driver.py",
           "prerequisites": "Seed two orders", "controls": "Show open", "readiness": "Count visible",
           "cleanup": "Discard the session"}
    marker = target / "driver-ran"
    (target / "driver.py").write_text(f"from pathlib import Path; Path({str(marker)!r}).touch()", encoding="utf-8")
    save(target, row)
    code, check = features(project, capsys, "check")
    assert code == 0 and check["status"] == "valid"
    code, result = features(project, capsys, "lookup", "/orders/open")
    assert code == 0 and result["feature"] == row and "journey" not in result
    assert features(project, capsys, "lookup", "/orders-open")[0] == 1
    assert features(project, capsys, "lookup", "/ORDERS/open")[0] == 1
    assert not marker.exists()


@pytest.mark.parametrize("update", [
    {"entry": "removed.py"}, {"driver": "gone.py"}, {"plan": "old"},
    {"section": "section-02-invalid"}, {"journey": "gone"},
    {"plan": "../planning"}, {"entry": r"C:\users\profile"}, {"entry": "/tmp/source.py"},
    {"entry": "../repo/source.py"}, {"driver": "folder/../source.py"},
])
def test_stale_or_unsafe_reference_withholds_the_check(project, capsys, update):
    declare(project, [case("schedule")])
    save(project[2], LOGIN | update)
    for command in [("lookup", "login catch-up"), ("check",)]:
        code, result = features(project, capsys, *command)
        assert code == 1 and not result["success"]
        assert "argv" not in json.dumps(result)


@pytest.mark.parametrize("invalid", [
    {"aliases": "updater"}, {"aliases": [" "]}, {"name": "!!!"}, {"route": "//example.org"},
    {"argv": ["python", "source.py"]}, {"status": "passed"}, {"plan": False}, {"controls": []},
])
def test_malformed_or_executable_fields_are_refused(project, capsys, invalid):
    declare(project, [case("schedule")])
    save(project[2], LOGIN | invalid)
    code, result = features(project, capsys, "lookup", "Daily update")
    assert code == 1 and result["status"] == "invalid" and "journey" not in result


def test_unconfigured_map_and_invalid_json_are_distinct(project, capsys):
    target = project[2]
    assert features(project, capsys, "lookup", "daily")[1]["status"] == "unconfigured"
    assert not (target / ".nicodeen").exists()
    save(target, LOGIN, LOGIN | {"name": "DAILY-update"})
    assert features(project, capsys, "check")[1]["status"] == "invalid"
    path = save(target, {"name": "Label", "entry": "source.py", "journey": "unscoped"})
    assert features(project, capsys, "check")[1]["status"] == "invalid"
    for text in ('[{"name":"one","name":"two","entry":"source.py"}]', "[" * 5000, "[]"):
        path.write_text(text)
        code, result = features(project, capsys, "check")
        assert code == 1 and result["status"] == "invalid"


def test_unreadable_map_reports_unavailable(project, capsys, monkeypatch):
    def denied(*args):
        raise PermissionError("Access denied")

    save(project[2], LOGIN)
    monkeypatch.setattr(project[0].storage, "read_no_follow", denied)
    code, result = features(project, capsys, "check")
    assert code == 1 and result["status"] == "unavailable" and "Access denied" in result["error"]


@pytest.mark.parametrize("name", [".nicodeen/features.json", "source.py", "planning/sections/index.md",
                                  f"planning/sections/{SECTION}.md"])
def test_linked_files_are_refused_even_if_the_target_is_valid(project, capsys, name):
    target = project[2]
    declare(project, [case("schedule")])
    save(target, LOGIN)
    file = target / name
    moved = file.rename(target.parent / "outside")
    try:
        file.symlink_to(moved)
    except OSError:
        pytest.skip("Creating a symbolic link requires permission on Windows")
    assert features(project, capsys, "lookup", "daily update")[0] == 1
    file.unlink()
    file.symlink_to(file)
    assert features(project, capsys, "check")[0] == 1


def test_example_runs_both_checks_from_a_disposable_copy(tmp_path):
    example = ROOT / "examples/feature-map"
    result = run_script_raw(example / "driver.py", "demo", str(ROOT / "scripts/zagrosi_skills.py"), cwd=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr
    assert json.loads(result.stdout) == {
        "journeys": ["missing", "passed", "stale"], "performance": "passed", "shortened": "mismatch",
    }


@pytest.mark.parametrize(("cause", "observation"), [
    ("infrastructure", "The sandbox returned HTTP 503 before login"),
    ("driver", "The runner cannot open a second tab"),
    ("product", "The update ran twice after login"),
    ("unknown", "Login completed but no result appeared"),
])
def test_journey_triage_is_evidenced_and_never_turns_a_failure_green(project, capsys, cause, observation):
    message = {"journey": "schedule", "observed": observation, "cause": cause}
    script = project[2] / "driver.py"
    script.write_text(f"print('NICODEEN_OBSERVATION ' + {json.dumps(message)!r})\nraise SystemExit(1)\n")
    row = case("schedule", argv=[sys.executable, "driver.py", "test_schedule"])
    declare(project, [row])
    save(project[2], LOGIN | {"driver": script.name})
    code, failed = capture(project, capsys, row)
    assert code == 1 and failed["outcome"] == "failed"
    result = features(project, capsys, "lookup", "updater")[1]
    journey = result["journey"]
    assert journey["status"] == "failed" and journey["cause"] == cause
    assert journey["observed"] == observation and journey["receipt_digest"]
    text = "\n".join(project[0].features._text(result))
    assert cause in text and observation in text
    with pytest.raises(ValueError, match="schedule .*failed"):
        project[0].journeys.completion(project[1], project[2], SECTION)
    script.write_text("pass\n")
    stale = features(project, capsys, "lookup", "updater")[1]["journey"]
    assert stale["status"] == "stale" and "cause" not in stale and "observed" not in stale


def test_shop_driver_reports_the_observed_result(tmp_path):
    example = ROOT / "examples/feature-map"
    result = run_script_raw(example / "driver.py", "open-orders", cwd=tmp_path)
    assert result.returncode == 0, result.stderr
    marker = "NICODEEN_OBSERVATION "
    assert result.stdout.startswith(marker)
    assert json.loads(result.stdout[len(marker):]) == {
        "journey": "open-orders", "observed": "50 open orders, even IDs in ascending order",
    }
