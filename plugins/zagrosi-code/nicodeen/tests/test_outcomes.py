"""Behavioural checks for advisory reports, independent of the reviewer's judgement."""
import json

import pytest

from attestation_support import commit, forge as load_forge, new_repository, run
from forge_test_helpers import git_out, run_raw
from test_project_commands import BOUND_BY_PERMISSIONS, CHANGES, hide_change, unreadable
from test_review_packet import body, finished, packet


@pytest.fixture(scope="module")
def forge():
    return load_forge()


def save(tmp_path, name, value):
    path = tmp_path / name
    path.write_text(json.dumps(value), encoding="utf-8")
    return str(path)


def test_score_keeps_unknowns_and_reports_denominators(forge, tmp_path):
    changes = [{"id": "a", "reverted": False, "latency_ms": 100, "interventions": 0, "defects": ["retry"]},
               {"id": "b", "reverted": True, "defects": ["retry", "retry"], "reproduce_ms": 23},
               {"id": "c"}]
    file = save(tmp_path, "changes.json", changes)
    code, report = run(forge, "outcomes", "score", "--changes", file)
    assert code == 0, report
    assert report["changes"] == 3
    assert report["reverts"] == {"observed": 2, "count": 1, "rate": 0.5}
    assert report["defects"] == {"observed": 2, "recurring": 1, "affected": 2, "repeat_changes": 2, "repeat_rate": 1}
    assert report["latency_ms"] == {"observed": 1, "median": 100}
    assert report["interventions"] == {"observed": 1, "median": 0}
    assert report["reproduce_ms"] == {"observed": 1, "median": 23}
    assert "retry" not in json.dumps(report)
    for bad in (changes + [changes[0]], [], [{"id": "bad", "reverted": 0}],
                [{"id": "bad", "latency_ms": True}], [{"id": "bad", "interventions": -1}]):
        assert run(forge, "outcomes", "score", "--changes", save(tmp_path, "changes.json", bad))[0] == 1


def test_only_counts_reach_a_real_packet(forge, tmp_path):
    repo = finished(forge, tmp_path)
    file = save(tmp_path, "changes.json", [{"id": "private", "defects": ["never-copy-this"]}])
    code, result = packet(forge, repo, "--outcome-report", file)
    assert code == 0, result
    assert "## Outcomes (non-verifying)" in body(repo)
    assert "Revert rate unknown" in body(repo)
    assert "Latency (ms) median unknown" in body(repo)
    assert "never-copy-this" not in body(repo)
    save(tmp_path, "changes.json", [{"id": "a"}])
    assert packet(forge, repo, "--outcome-report", file)[0] == 0
    assert "Recurring causes unknown" in body(repo)


def test_event_rerun_same_id_other_source_and_bound_work(forge, tmp_path):
    repo = new_repository(tmp_path / "repo")
    head = git_out(repo, "rev-parse", "HEAD")
    event = {"kind": "issue", "key": "123", "revision": head, "body": "do not copy",
             "argv": ["do not run"], "approved": True}
    events = [event, event, event | {"kind": "alert"}, event | {"revision": "f" * 40}]
    path = save(tmp_path, "events.json", events)
    args = ("outcomes", "intake", "--events", path, "--target-dir", str(repo), "--limit", "1")
    code, report = run(forge, *args)
    assert code == 0 and report["deferred"] == 1 and report["stale"] == 1
    assert len(report["drafts"]) == 1 and report["duplicates"] == 1
    assert "do not" not in json.dumps(report) and "approved" not in json.dumps(report)
    draft, = report["drafts"]
    assert draft["revision"] == head and draft["kind"] == "issue"
    seen = save(tmp_path, "handled.json", [draft["fingerprint"]])
    code, report = run(forge, *args, "--handled", seen)
    assert code == 0 and [item["kind"] for item in report["drafts"]] == ["alert"]
    assert report["drafts"][0]["row"] == 3
    assert run(forge, *args, "--limit", "0")[0] == 1
    (repo / "dirty").write_text("not on this build")
    assert run(forge, *args)[0] == 1


def test_preview_links_to_a_discovered_feature_without_sharing(forge, tmp_path):
    repo = new_repository(tmp_path / "repo")
    folder = repo / ".nicodeen"
    folder.mkdir(exist_ok=True)
    (repo / "shop.py").touch()
    save(folder, "features.json", [{"name": "Cart", "entry": "shop.py", "driver": "shop.py", "aliases": []}])
    code, result = run(forge, "outcomes", "preview", "--target-dir", str(repo), "--feature", "Cart",
                       "--decision", "Keep empty rows?", "--request", "Issue 12")
    assert code == 0, result
    assert result["shared"] is False and result["status"] == "unverified"
    assert all(s in result["note"] for s in ("Cart", "shop.py", "Issue 12", "Keep empty rows?"))


def design():
    return {"model": "local", "budget": 300, "baseline": "a" * 64, "candidate": "b" * 64,
            "repeats": 2, "target": ["retry"], "unrelated": ["trivial"], "criterion": "preserves effects"}


def test_ablation_is_paired_and_detects_missing_runs_and_overtriggering(forge, tmp_path):
    config = save(tmp_path, "design.json", design())
    code, schedule = run(forge, "outcomes", "design", "--spec", config)
    assert code == 0 and len(schedule["runs"]) == 8
    rows = [row | {"passed": row["arm"] == "candidate" or row["task"] == "trivial",
                   "loaded": row["digest"], "seconds": 10, "tokens": 40} for row in schedule["runs"]]

    def compare(observed):
        return run(forge, "outcomes", "compare", "--spec", config,
                   "--runs", save(tmp_path, "results.json", observed))

    code, report = compare(rows)
    assert code == 0 and report["target"]["wins"] == 2 and report["status"] == "improved"
    assert report["assigned"] == 8 and report["unrelated"]["ties"] == 2
    idle = [row | {"loaded": []} if row["task"] == "trivial" else row for row in rows]
    assert compare(idle)[1]["status"] == "improved"
    activated = [row | {"loaded": row["digest"]} if row["arm"] == "candidate" else row for row in idle]
    assert compare(activated)[1]["unrelated"]["extra_activations"] == 2
    assert compare(activated)[1]["status"] == "inconclusive"
    assert compare([row | {"passed": False} if row["task"] == "trivial" else row
                    for row in rows])[1]["status"] == "inconclusive"
    mixed = [rows[0] | {"loaded": None}, rows[1] | {"tokens": 301}, *rows[2:-1]]
    partial = compare(mixed)[1]
    assert partial["status"] == "inconclusive" and partial["missing"] == 1
    assert partial["excluded"] == 2 and partial["over_budget"] == 1 and partial["unverified"] == 1
    assert compare(rows[:-1])[1]["status"] == "inconclusive"
    assert compare(rows + [rows[0]])[0] == 1
    assert compare([rows[0] | {"model": "different"}, *rows[1:]])[0] == 1
    assert compare([rows[0] | {"loaded": "c" * 64}, *rows[1:]])[1]["status"] == "inconclusive"
    assert compare([row | {"passed": False} if row["arm"] == "candidate" and row["task"] == "trivial"
                    else row for row in rows])[1]["status"] == "regression"
    pretty = run_raw("outcomes", "compare", "--spec", config, "--runs", str(tmp_path / "results.json"), "--pretty")
    assert pretty.returncode == 1 and "regression" in pretty.stdout and "PASS" not in pretty.stdout
    assert compare([row | {"seconds": 25} if row["arm"] == "candidate" and row["task"] == "trivial"
                    else row for row in rows])[1]["status"] == "inconclusive"
    save(tmp_path, "design.json", design() | {"criterion": "new criterion"})
    assert compare(rows)[0] == 1


def alert_reproduction(forge, tmp_path):
    repo = new_repository(tmp_path / "repo", ignore=".private\n")
    # An operator script staged as driver.py must not shadow the project's own driver.
    (repo / "driver.py").write_text("from source import value\n")
    commit(repo)
    (repo / ".private").touch()
    calls = tmp_path / "calls"
    driver = tmp_path / "check.py"
    driver.write_text(f"""import sys
from pathlib import Path
from driver import value

assert not Path('.git').exists() and not Path('.private').exists()
Path('temporary').touch(exist_ok=False)
with Path({str(calls)!r}).open('a') as log:
    print(sys.argv[1], file=log)
if sys.argv[1] == 'control':
    print('ok')
    sys.exit(0)
assert value == 1
print('missing-order')
sys.exit(1)
""", encoding="utf-8")
    event = {"kind": "alert", "key": "private-id", "revision": git_out(repo, "rev-parse", "HEAD"),
             "body": "secret", "driver": "untrusted.py", "approved": True, "argv": ["untrusted"]}
    path = save(tmp_path, "events.json", [event, event])
    source = ("--events", path, "--target-dir", str(repo))
    code, report = run(forge, "outcomes", "intake", *source)
    assert code == 0 and report["duplicates"] == 1 and not calls.exists()
    draft, = report["drafts"]
    command = ("outcomes", "reproduce", *source, "--fingerprint", draft["fingerprint"], "--driver",
               str(driver), "--expect", "missing-order", "--proposal", "Keep the last item on pagination.")
    return repo, driver, calls, command


def test_reproduce_is_opt_in_disposable_and_idempotent(forge, tmp_path):
    repo, driver, calls, command = alert_reproduction(forge, tmp_path)
    assert run(forge, *command, "--status")[0] == 1
    assert not calls.exists()
    code, result = run(forge, *command)
    assert code == 0, result
    assert result["status"] == "reproduced" and result["attempts"] == 1
    assert result["revision"] == git_out(repo, "rev-parse", "HEAD")
    assert result["draft"]["proposal"] == command[-1] and result["draft"]["shared"] is False
    assert result["draft"]["observed"] == "missing-order"
    assert not (repo / "temporary").exists()
    assert run(forge, *command, "--status")[1]["draft"] == result["draft"]
    assert run(forge, *command)[1]["draft"] == result["draft"]
    assert calls.read_text().splitlines() == ["control", "reported"]
    assert not any(text in json.dumps(result) for text in ("private-id", "secret", "untrusted", str(calls)))
    driver.write_text("raise SystemExit(1)")
    for flag in ((), ("--status",)):
        code, result = run(forge, *command, *flag)
        assert code == 1 and "draft" not in result
    assert calls.read_text().splitlines() == ["control", "reported"]


def test_reproduction_stops_after_two_attempts_even_when_driver_changes(forge, tmp_path):
    repo, driver, calls, command = alert_reproduction(forge, tmp_path)
    good = driver.read_text(encoding="utf-8")
    driver.write_text(good.replace("print('ok')", "print('private diagnostics')"), encoding="utf-8")
    code, failed = run(forge, *command)
    assert code == 1 and failed["status"] == "control_failed" and failed["remaining"] == 1
    assert "draft" not in failed and "private diagnostics" not in json.dumps(failed)
    driver.write_text(good.replace("missing-order", "unrelated failure"), encoding="utf-8")
    code, failed = run(forge, *command)
    assert code == 1 and failed["status"] == "unconfirmed" and failed["remaining"] == 0
    driver.write_text(good, encoding="utf-8")
    code, stopped = run(forge, *command)
    assert code == 1 and stopped["status"] == "stopped" and "draft" not in stopped
    assert "driver_sha256" not in stopped  # No observation of the replacement driver.
    assert calls.read_text().splitlines() == ["control", "control", "reported"]


def test_reproduction_requires_the_same_clean_build_and_intact_receipt(forge, tmp_path):
    repo, driver, calls, command = alert_reproduction(forge, tmp_path)
    dirty = repo / "untracked"
    dirty.touch()
    assert run(forge, *command)[0] == 1
    dirty.unlink()
    assert run(forge, *command, "--timeout", "0")[0] == 1
    assert run(forge, *command, "--timeout", "3600")[0] == 1
    assert not calls.exists()
    code, report = run(forge, *command)
    assert code == 0, report
    receipt = repo / ".git" / "nicodeen-reproductions" / (report["fingerprint"] + ".json")
    assert receipt.with_suffix(".json.lock").is_file()
    original = receipt.read_bytes()
    assert all(term not in original for term in (b"private-id", b"secret", b"untrusted", b"from driver"))
    receipt.write_text("{}", encoding="utf-8")
    assert run(forge, *command, "--status")[0] == 1
    assert run(forge, *command)[0] == 1
    receipt.write_bytes(original)
    assert run(forge, *command, "--status")[0] == 0
    commit(repo)
    for flag in ((), ("--status",)):
        code, report = run(forge, *command, *flag)
        assert code == 1 and "draft" not in report
    assert calls.read_text().splitlines() == ["control", "reported"]


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("change", CHANGES)
def test_reproduction_refuses_a_folder_git_cannot_open(forge, tmp_path, change):
    """The build it would name as clean holds a change there."""
    repo, _, calls, command = alert_reproduction(forge, tmp_path)
    closed = hide_change(repo, change)
    with unreadable(closed):
        code, report = run(forge, *command)
    assert code == 1 and f"Permission denied: '{closed.resolve()}'" in report["error"], report
    assert not calls.exists()


def test_reproduction_refuses_drift_between_cases_and_counts_interrupted_attempt(forge, tmp_path):
    repo, driver, calls, command = alert_reproduction(forge, tmp_path)
    good = driver.read_text(encoding="utf-8")
    dirty = repo / "changed"
    driver.write_text(good.replace("print('ok')", f"Path({str(dirty)!r}).touch()\n    print('ok')"),
                      encoding="utf-8")
    code, report = run(forge, *command)
    assert code == 1 and "draft" not in report
    assert calls.read_text().splitlines() == ["control"]
    dirty.unlink()
    assert run(forge, *command, "--status")[1]["status"] == "interrupted"
    driver.write_text(good, encoding="utf-8")
    code, report = run(forge, *command)
    assert code == 0 and report["attempts"] == 2 and report["remaining"] == 0
    save(tmp_path, "events.json", [])
    assert run(forge, *command, "--status")[0] == 1
    assert run(forge, *command)[0] == 1
    assert calls.read_text().splitlines() == ["control", "control", "reported"]


def test_reproduction_rejects_setup_errors_and_timeout(forge, tmp_path):
    repo, driver, calls, command = alert_reproduction(forge, tmp_path)
    good = driver.read_text(encoding="utf-8")
    driver.write_text(good.replace("sys.exit(1)", "raise RuntimeError('private diagnostics')"), encoding="utf-8")
    code, report = run(forge, *command)
    assert code == 1 and report["status"] == "unconfirmed"
    assert "draft" not in report and "private diagnostics" not in json.dumps(report)
    driver.write_text("import time\ntime.sleep(60)\n", encoding="utf-8")
    code, report = run(forge, *command, "--timeout", "1")
    assert code == 1 and report["status"] == "timed_out" and report["remaining"] == 0
    assert "draft" not in report
