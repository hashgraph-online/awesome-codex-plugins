"""Exercise histories through real child processes, including the optional model boundary."""
import json
import os
import shutil
import subprocess
import sys

import pytest

from forge_test_helpers import ROOT, git_out, installing, load_zagrosi_module, run_raw
from test_project_commands import BOUND_BY_PERMISSIONS, unreadable


CHART = {
    "property": "single_delivery",
    "initial": "Ready",
    "states": {
        "Ready": {"send": ["Sent", "delivered"], "fail": ["Ready", "retry"]},
        "Sent": {"send": ["Sent", "duplicate"]},
    },
}
DRIVER = """import json, sys
from pathlib import Path
from delivery import deliver

def observe(history):
    sent = False
    for action in history:
        sent, outcome = deliver(sent, action)
        yield outcome

request = json.load(sys.stdin)
Path("ran").touch(exist_ok=False)
print(json.dumps([list(observe(history)) for history in request["histories"]]))
"""
DELIVERY = """def deliver(sent, action):
    if sent:
        return True, "duplicate"
    if action == "fail":
        return False, "retry"
    return True, "delivered"
"""
DRIVE = ("--", sys.executable, "driver.py")
EXPLORE = ("explore", "--spec", "chart.json", "--depth", "3", "--seed", "17")


def run(repo, *parts):
    command = run_raw("properties", parts[0], "--target-dir", str(repo), *parts[1:])
    assert command.stdout, command.stderr[-400:]
    result = json.loads(command.stdout)
    assert result["success"] is (command.returncode == 0), result
    assert not (repo / "ran").exists()
    return result


def write_app(repo):
    (repo / "chart.json").write_text(json.dumps(CHART))
    (repo / "driver.py").write_text(DRIVER)
    (repo / "delivery.py").write_text(DELIVERY)


def commit(repo):
    git_out(repo, "add", ".")
    git_out(repo, "-c", "user.name=Test", "-c", "user.email=test@example.invalid",
            "-c", "commit.gpgsign=false", "commit", "-qm", "test")


@pytest.fixture
def app(tmp_path):
    repo = tmp_path / "app"
    repo.mkdir()
    git_out(repo, "init", "-q")
    write_app(repo)
    commit(repo)
    return repo


def save(repo, result):
    path = repo.parent / "receipt.json"
    path.write_text(json.dumps(result))
    return "--report", str(path)


def test_all_legal_histories_and_budget_cutoff(app):
    result = run(app, *EXPLORE, "--budget", "9", *DRIVE)
    assert result["success"] and result["status"] == "passed"
    assert result["histories"] == 2 + 3 + 4 and result["actions"] == 2 + 6 + 12
    assert result["seed"] == 17 and result["head"] == git_out(app, "rev-parse", "HEAD")
    assert "Ready --> Sent: send / delivered" in result["diagram"]
    assert run(app, "status", *save(app, result))["status"] == "passed"
    limited = run(app, *EXPLORE, "--budget", "8", *DRIVE)
    assert limited["histories"] == 8 and limited["status"] == "incomplete" and not limited["success"]


@BOUND_BY_PERMISSIONS
def test_a_report_stays_unchecked_beside_a_folder_git_cannot_open(app):
    """A new input there would make the report stale."""
    report = save(app, run(app, *EXPLORE, *DRIVE))
    (app / "extra").mkdir()
    (app / "extra/new.py").write_text("v = 1\n")
    with unreadable(app / "extra"):
        result = run(app, "status", *report)
    assert result["status"] == "error" and "Permission denied: 'extra'" in result["error"], result


def test_shortest_reproduced_trace_cannot_be_replayed_on_another_input(app):
    code = app / "delivery.py"
    code.write_text(DELIVERY.replace('"duplicate"', '"delivered"'))
    result = run(app, *EXPLORE, *DRIVE)
    assert not result["success"] and result["status"] == "counterexample"
    assert result["trace"] == {"history": ["send", "send"], "expected": ["delivered", "duplicate"],
                               "observed": ["delivered", "delivered"]}
    report = save(app, result)
    assert run(app, "replay", *report, *DRIVE)["status"] == "counterexample"
    assert run(app, "replay", *report, *DRIVE, "extra")["status"] == "error"
    code.write_text(DELIVERY)
    assert run(app, "status", *report)["status"] == "stale"
    assert run(app, "replay", *report, *DRIVE)["status"] == "stale"


def test_batch_only_discrepancy_and_bad_outputs_cannot_be_product_evidence(app):
    driver = app / "driver.py"
    driver.write_text(DRIVER.replace("yield outcome", 'yield outcome if len(request["histories"]) == 1 else "wrong"'))
    assert run(app, *EXPLORE, *DRIVE)["status"] == "inconclusive"
    for source in ("raise SystemExit(4)", "print('[]')", "print('not JSON')", "print('a' * 2000000)"):
        driver.write_text(source)
        result = run(app, *EXPLORE, *DRIVE)
        assert not result["success"] and result["status"] == "error"
    driver.write_text("import time\ntime.sleep(5)")
    assert run(app, *EXPLORE, "--timeout", "0.1", *DRIVE)["status"] == "error"


def test_no_execution_from_spec_or_receipt_and_invalid_bounds_fail_closed(app, tmp_path):
    sentry = tmp_path / "sentry"
    argv = [sys.executable, "-c", f"from pathlib import Path; Path({str(sentry)!r}).touch()"]
    report = run(app, *EXPLORE, *DRIVE)
    assert run(app, "status", *save(app, {**report, "argv": argv}))["status"] == "error"
    assert run(app, *EXPLORE)["status"] == "error"
    for option, value in (("--budget", "0"), ("--depth", "100"), ("--timeout", "nan")):
        assert run(app, *EXPLORE, option, value, "--", *argv)["status"] == "error"
    for changes in ({"argv": argv}, {"initial": "undefined"}, {"states": {"Ready": {"go": ["Missing", "ok"]}}}):
        (app / "chart.json").write_text(json.dumps({**CHART, **changes}))
        assert run(app, *EXPLORE, "--", *argv)["status"] == "error"
    assert not sentry.exists()


def test_a_driver_that_installs_the_copy_is_refused(app, tmp_path, monkeypatch):
    result = run(app, *EXPLORE, "--", *installing(tmp_path / "env", monkeypatch))
    assert f"installed a copy, which is gone now, into {tmp_path / 'env'}" in result["error"], result


def test_report_directory_and_link_loop_are_errors(app, tmp_path):
    assert run(app, "status", "--report", str(tmp_path))["status"] == "error"
    if os.name == "posix":
        loop = tmp_path / "loop"
        loop.symlink_to(loop)
        assert run(app, "status", "--report", str(loop / "report"))["status"] == "error"


def test_model_check_needs_scope_and_code_mapping_and_does_not_establish_a_regression(app):
    scope = {"owner": "Delivery", "tool": "project_checker", "model": "model.py", "code": "delivery.py",
             "mapping": "Ready and Sent correspond to sent=False and sent=True.",
             "bounds": "One message", "assumptions": "Serial", "exclusions": "Transport failures"}
    chart = app / "chart.json"
    chart.write_text(json.dumps({**CHART, "formal": scope}))
    checker = app / "model.py"
    formal = ("formal", "--spec", "chart.json", "--", sys.executable, "model.py")
    result = {"tool": scope["tool"], "version": "1.2", "property": CHART["property"], "result": "checked"}
    checker.write_text(f"import json\nprint(json.dumps({result!r}))")
    checked = run(app, *formal)
    assert checked["status"] == "model_checked" and checked["success"]
    assert checked["formal"] == scope and checked["tool_version"] == "1.2"
    report = save(app, checked)
    (app / "delivery.py").write_text(DELIVERY + "# changed\n")
    assert run(app, "status", *report)["status"] == "stale"
    (app / "delivery.py").write_text(DELIVERY)
    for changes in ({"tool": "another"}, {"property": "other"}, {"result": "success"}, {"version": ""}):
        checker.write_text(f"import json\nprint(json.dumps({{**{result!r}, **{changes!r}}}))")
        assert run(app, *formal)["status"] == "error"
    result.update(result="counterexample", history=["send", "send"], observed=["delivered", "delivered"])
    checker.write_text(f"import json\nprint(json.dumps({result!r}))")
    assert run(app, "status", *report)["status"] == "stale"
    finding = run(app, *formal)
    assert finding["status"] == "model_counterexample" and not finding["success"]
    assert run(app, "replay", *save(app, finding), *DRIVE)["status"] == "not_reproduced"
    (app / "delivery.py").write_text(DELIVERY.replace('"duplicate"', '"delivered"'))
    replay = run(app, "replay", *save(app, run(app, *formal)), *DRIVE)
    assert not replay["success"] and replay["status"] == "counterexample"
    for change in ({"owner": ""}, {"bounds": None}, {"code": "../missing.py"}):
        chart.write_text(json.dumps({**CHART, "formal": {**scope, **change}}))
        assert run(app, *formal)["status"] == "error"


def test_packet_uses_validated_summary_and_rechecks_drift(tmp_path):
    from test_review_packet import body, finished, packet

    forge = load_zagrosi_module()
    repo = finished(forge, tmp_path, extra=write_app)
    result = run(repo, *EXPLORE, *DRIVE)
    path = save(repo, result)[1]
    code, detail = packet(forge, repo, "--property-report", path)
    assert code == 0, detail
    assert "## Property checks (non-verifying)" in body(repo) and "9 histories" in body(repo)
    assert packet(forge, repo, "--property-report", path)[0] == 0
    assert "9 histories" in body(repo)
    (repo / "delivery.py").write_text(DELIVERY + "# drift\n")
    assert "stale" in forge.properties.packet(repo.parent / "receipt.json", repo)


def test_bundled_scheduler_and_project_checker(tmp_path):
    repo = tmp_path / "scheduler"
    repo.mkdir()
    git_out(repo, "init", "-q")
    shutil.copytree(ROOT / "examples/properties", repo / "examples/properties")
    shutil.copytree(ROOT / "scripts/forge/stable_update", repo / "scripts/forge/stable_update",
                    ignore=shutil.ignore_patterns("__pycache__"))
    commit(repo)
    spec = ("--spec", "examples/properties/schedule.json")
    check = run(repo, "formal", *spec, "--", sys.executable, "examples/properties/checker.py")
    assert check["status"] == "model_checked"
    model = repo / "examples/properties/checker.py"
    model.write_text(model.read_text().replace("if last == today:", "if last and last[-2:] == today[-2:]:"))
    candidate = run(repo, "formal", *spec, "--", sys.executable, "examples/properties/checker.py")
    assert candidate["status"] == "model_counterexample"
    assert candidate["trace"]["history"] == ["due", "next_month"]
    if os.name == "posix":  # The scheduler uses fcntl on its supported hosts.
        explore = ("explore", *spec, "--depth", "2", "--budget", "40", "--seed", "7",
                   "--", sys.executable, "examples/properties/driver.py")
        assert run(repo, *explore)["status"] == "passed"
        replay = ("replay", *save(repo, candidate), "--", sys.executable, "examples/properties/driver.py")
        assert run(repo, *replay)["status"] == "not_reproduced"
        source = repo / "scripts/forge/stable_update/update.py"
        clean = source.read_text()
        writes = [line for line in clean.splitlines() if line.lstrip().startswith("update_json(state,")]
        assert len(writes) == 1, writes
        write = writes[0]
        source.write_text(clean.replace(write, write + "\n" + write))
        duplicate = run(repo, *explore)
        assert duplicate["status"] == "counterexample", duplicate
        assert duplicate["trace"]["observed"] == ["wrong_writes"]
        source.write_text(clean)
        original = 'previous.get("last_success_date") == now.date().isoformat()'
        bug = 'previous.get("last_success_date", "")[-2:] == now.strftime("%d")'
        source.write_text(source.read_text().replace(original, bug))
        observed = run(repo, *explore)
        assert observed["trace"] == candidate["trace"] and observed["status"] == "counterexample"
        assert run(repo, *replay)["status"] == "stale"


@pytest.mark.parametrize("tool", ["tlc", "lean"])
def test_direct_adapters_need_a_named_property_version_and_complete_output(app, tool):
    # Exercise both real subprocess protocols without requiring third-party toolchains.
    if tool == "lean":
        model = "Delivery.lean"
        (app / model).write_text("theorem single_delivery : True := by trivial\n"
                                 '#eval IO.println ("Lean " ++ Lean.versionString)\n#print axioms single_delivery\n')
        args = (model,)
        good = "Lean 4.19.0\n'single_delivery' does not depend on any axioms"
        bad = "Lean 4.19.0\n'single_delivery' depends on axioms: [sorryAx]"
    else:
        model = "Delivery.tla"
        (app / model).write_text("---- MODULE Delivery ----\nsingle_delivery == TRUE\n====\n")
        (app / "Delivery.cfg").write_text("INVARIANT single_delivery\n")
        args = ("tlc2.TLC", "-config", "Delivery.cfg", model)
        good = ("TLC2 Version 2.19 of 08 August 2024\nModel checking completed. No error has been found.\n"
                "5 states generated, 3 distinct states found, 0 states left on queue.")
        bad = good.replace("0 states left", "1 states left")
    formal = {"owner": "Delivery", "tool": tool, "model": model, "code": "delivery.py",
              "mapping": "The model tracks sent.", "bounds": "One delivery", "assumptions": "Serial",
              "exclusions": "Transport errors"}
    chart = app / "chart.json"
    chart.write_text(json.dumps({**CHART, "formal": formal}))
    command = ("formal", "--spec", "chart.json", "--adapter", tool, "--", sys.executable, "stand_in.py", *args)
    stub = app / "stand_in.py"
    stub.write_text(f"print({good!r})")
    result = run(app, *command)
    assert result["status"] == "model_checked" and result["adapter"] == tool
    assert result["success"] and result["tool_version"] == ("4.19.0" if tool == "lean" else "2.19")
    assert run(app, "status", *save(app, result))["status"] == "model_checked"
    for source in ("pass", f"print({bad!r})", f"print({good!r}); raise SystemExit(1)"):
        stub.write_text(source)
        assert run(app, *command)["status"] == "error"
    stub.write_text(f"print({good!r})")
    if tool == "tlc":
        config = app / "Delivery.cfg"
        config.write_text("(*\nINVARIANT single_delivery\n*)\n")
        assert run(app, *command)["status"] == "error"
        config.write_text("INVARIANT single_delivery\n")
    chart.write_text(json.dumps({**CHART, "formal": formal, "property": "other"}))
    assert run(app, *command)["status"] == "error"


def test_recovery_after_stale_evidence_requires_repair_before_another_checkpoint():
    directory = ROOT / "examples/properties"
    chart = json.loads((directory / "resume.json").read_bytes())
    history = ["interrupt", "edit", "resume", "repair", "interrupt", "resume"]
    state = chart["initial"]
    expected = []
    for action in history:
        if action == "repair":
            assert "interrupt" not in chart["states"][state]
        state, label = chart["states"][state][action]
        expected.append(label)
    assert expected == ["saved", "edited", "revalidate", "repaired", "saved", "review"]
    result = subprocess.run([sys.executable, directory / "resume.py"], cwd=ROOT, check=True, timeout=90,
                            input=json.dumps({"histories": [history]}), text=True, capture_output=True)
    assert json.loads(result.stdout) == [expected]


def test_resume_after_interruption_and_drift(tmp_path):
    repo = tmp_path / "resume"
    repo.mkdir()
    git_out(repo, "init", "-q")
    for directory in ("examples/properties", "scripts"):
        shutil.copytree(ROOT / directory, repo / directory, ignore=shutil.ignore_patterns("__pycache__"))
    commit(repo)
    driver = ("--", sys.executable, "examples/properties/resume.py")
    explore = ("explore", "--spec", "examples/properties/resume.json", "--seed", "7", "--depth", "3",
               "--timeout", "90", *driver)
    result = run(repo, *explore)
    assert result["status"] == "passed" and result["histories"] == 6, result
    chart = repo / "examples/properties/resume.json"
    chart.write_text(chart.read_text().replace('"revalidate"', '"review"'))
    failure = run(repo, *explore)
    assert failure["status"] == "counterexample", failure
    assert failure["trace"]["history"] == ["interrupt", "edit", "resume"]
    assert run(repo, "replay", *save(repo, failure), *driver)["status"] == "counterexample"


@pytest.mark.parametrize("tool", ["lean", "tlc"])
def test_scoped_delivery_models(app, tool):
    directory = ROOT / "examples/properties"
    spec = json.loads((directory / f"{tool}.json").read_bytes())
    formal = spec["formal"]
    assert formal["tool"] == tool and formal["code"] == "delivery.py"
    assert (directory / formal["model"]).is_file()
    shutil.copy(directory / "delivery.py", app)
    (app / "chart.json").write_text(json.dumps(spec))
    shutil.copy(directory / formal["model"], app)
    assert run(app, *EXPLORE, *DRIVE)["status"] == "passed"
