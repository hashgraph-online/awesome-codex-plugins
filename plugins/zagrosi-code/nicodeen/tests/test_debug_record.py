"""The debug record: a captured reproduction, falsifiable hypotheses, append-only evidence and fix gates."""
from __future__ import annotations

import json
from pathlib import Path
import shlex
import sys

import pytest

from forge_test_helpers import ROOT, declare_test_command
from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan
from test_project_commands import link_to_itself
from test_state_first import PLAN, write_workspace

# The reproduction fails until a fix creates `fixed` in the target.
FAIL = [sys.executable, "-c", "import pathlib, sys; print('total 0'); sys.exit(0 if pathlib.Path('fixed').exists() else 3)"]
PASS = [sys.executable, "-c", "pass"]
MISSING = ["forge-no-such-command"]
UNRUNNABLE = [sys.executable, "-c", "raise SystemExit(127)"]
# Fails on its first run only; the count sits in the plan's bookkeeping, outside the observed tree.
FLAKY = [sys.executable, "-c", ("import pathlib, sys; p = pathlib.Path('.planning/implementation/runs'); "
                                 "p.parent.mkdir(parents=True, exist_ok=True); n = len(p.read_text()) if p.exists() else 0; "
                                 "p.write_text('x' * (n + 1)); sys.exit(0 if n else 3)")]
# A regression check that fails until a fix creates `checked`.
CHECK = [sys.executable, "-c", "import pathlib, sys; sys.exit(0 if pathlib.Path('checked').exists() else 5)"]
# The reproduction, writing its log into the tree on every run.
LOGS = [sys.executable, "-c", ("import pathlib, sys; pathlib.Path('cart.log').write_text('total 0'); "
                                "sys.exit(0 if pathlib.Path('fixed').exists() else 3)")]
# Passes once a rebuilt bundle lies in ignored output, where no tree is observed.
BUILT = [sys.executable, "-c", "import pathlib, sys; sys.exit(0 if pathlib.Path('node_modules/built').exists() else 7)"]


class Debug:
    """Runs `debug-record` in process against one planning directory inside a scratch target."""

    def __init__(self, target: Path, capsys: pytest.CaptureFixture[str]) -> None:
        self.forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
        self.target = target
        self.planning = target / ".planning"
        self.record = self.planning / "implementation" / "debug.json"
        self.capsys = capsys

    def run(self, *command: str) -> tuple[int, dict]:
        code = self.forge.entrypoint.main(list(command))
        return code, json.loads(self.capsys.readouterr().out)

    def __call__(self, *args: str, argv: list[str] | None = None) -> tuple[int, dict]:
        command = ["debug-record", "--planning-dir", str(self.planning), "--target-dir", str(self.target), *args]
        return self.run(*command, *(["--", *argv] if argv else []))

    def status(self) -> dict:
        code, result = self.run("status", "--path", str(self.planning))
        assert code == 0 and result["success"], result
        return result


@pytest.fixture
def debug(tmp_path, capsys) -> Debug:
    return Debug(tmp_path, capsys)


def ok(debug: Debug, *args: str, argv: list[str] | None = None) -> dict:
    code, result = debug(*args, argv=argv)
    assert code == 0 and result["success"], result
    return result


def refused(debug: Debug, *args: str, argv: list[str] | None = None) -> str:
    before = debug.record.read_bytes() if debug.record.exists() else None
    code, result = debug(*args, argv=argv)
    assert code == 1 and not result["success"], result
    assert (debug.record.read_bytes() if debug.record.exists() else None) == before, "a refusal writes nothing"
    return result["error"]


def rehash(debug: Debug, index: int, change) -> None:
    """Change one saved entry and chain the digests again, as an edit that knows the hash would."""
    saved = json.loads(debug.record.read_text())
    entries = saved["entries"]
    change(entries[index])
    previous = entries[index - 1]["digest"] if index else None
    for entry in entries[index:]:
        entry["previous"] = previous
        entry["digest"] = previous = debug.forge.mutable_inputs.digest(
            {key: item for key, item in entry.items() if key != "digest"})
    debug.record.write_text(json.dumps({**saved, "entries": entries, "head": previous}))


def unobservable(debug: Debug, monkeypatch: pytest.MonkeyPatch, *calls: int) -> None:
    """Make observing the tree fail, as a link that leaves the target does: on these calls, counted from 1, else on
    every call."""
    observe, made = debug.forge.state_first.observe_tree, []

    def observed(*args, **kwargs):
        made.append(args)
        if not calls or len(made) in calls:
            raise ValueError("a link left the target")
        return observe(*args, **kwargs)

    monkeypatch.setattr(debug.forge.state_first, "observe_tree", observed)


def investigated(debug, reproduction: list[str] = FAIL) -> None:
    ok(debug, "--symptom", "Checkout total is 0 with a coupon", argv=reproduction)
    ok(debug, "--hypothesis", "The coupon applies twice", "--falsifier", "One coupon line still totals 0")
    ok(debug, "--evidence", "Discount logged once per line", "--about", "H1", "--verdict", "supports")


def distinguish(debug):
    probe = [sys.executable, "-c", "print('one coupon across two cart lines')"]
    return ok(debug, "--evidence", "Coupon logged only once", "--about", "H1", "--verdict", "refutes", argv=probe)


def stale_bundle(debug) -> Path:
    """A case whose check is its reproduction, after a fix failed on it; returns where the rebuilt bundle goes."""
    make_plan(debug.planning)
    ok(debug, "--symptom", "The bundle is stale", argv=BUILT)
    ok(debug, "--hypothesis", "The bundle is never rebuilt", "--falsifier", "A rebuilt bundle is stale too")
    ok(debug, "--evidence", "The build step skips the bundle", "--about", "H1", "--verdict", "supports")
    ok(debug, "--cause", "The build skips the bundle", "--cites", "E1")
    (debug.target / "build.txt").write_text("rebuild the bundle")
    assert ok(debug, "--fix", "Rebuild in the script", "--req", "REQ-001", argv=BUILT)["entry"]["outcome"] == "failed"
    return debug.target / "node_modules" / "built"


def test_symptom_needs_a_captured_failing_reproduction(debug):
    assert "fails" in refused(debug, "--symptom", "Checkout total is 0 with a coupon", argv=PASS)
    assert "Could not start" in refused(debug, "--symptom", "Checkout total is 0 with a coupon", argv=MISSING)
    code, result = debug("--allowance-seconds", "60", "--symptom", "Checkout total is 0 with a coupon", argv=MISSING)
    assert code == 1 and "Could not start" in result["error"] and result["allowance"]["limit_seconds"] == 60
    assert not debug.record.exists()
    assert "command" in refused(debug, "--symptom", "Checkout total is 0 with a coupon")
    result = ok(debug, "--symptom", "Checkout total is 0 with a coupon", argv=FAIL)
    entry = result["entry"]
    assert entry["id"] == "S1" and entry["run"]["exit_code"] == 3 and entry["run"]["outcome"] == "failed"
    assert "total 0" in entry["run"]["stdout_tail"]
    assert result["debug"]["state"] == "investigating" and "hypothes" in result["debug"]["next_action"]
    assert result["record_path"] == str(debug.record)


def test_hypotheses_need_falsifiers_and_follow_evidence(debug):
    ok(debug, "--symptom", "Checkout total is 0 with a coupon", argv=FAIL)
    assert "--falsifier" in refused(debug, "--hypothesis", "The coupon applies twice")
    ok(debug, "--hypothesis", "The coupon applies twice", "--falsifier", "One coupon line still totals 0")
    ok(debug, "--hypothesis", "Rounding drops cents", "--falsifier", "Totals without fractions also fail")
    ok(debug, "--hypothesis", "Stale price cache", "--falsifier", "A cold cache still totals 0", "--rank", "1")
    view = ok(debug, "--evidence", "Logged prices at the cart boundary", argv=PASS)["debug"]
    assert view["evidence"][0]["run"] == {"command": PASS, "target": str(debug.target.resolve()), "exit_code": 0,
                                          "outcome": "passed"}
    assert [(item["id"], item["rank"]) for item in view["hypotheses"]] == [("H1", 1), ("H3", 1), ("H2", 2)]
    assert "H1" in view["next_action"]
    assert "--about" in refused(debug, "--evidence", "Saw it", "--verdict", "refutes")
    assert "--verdict" in refused(debug, "--evidence", "Saw it", "--about", "H1")
    assert "H9" in refused(debug, "--evidence", "Saw it", "--about", "H9", "--verdict", "refutes")
    assert "--hypothesis" in refused(debug, "--evidence", "Saw it", "--falsifier", "Anything")
    ok(debug, "--evidence", "One coupon line totals 0 too", "--about", "H1", "--verdict", "refutes")
    ok(debug, "--evidence", "Warm cache returns the old price", "--about", "H3", "--verdict", "supports")
    ok(debug, "--evidence", "Rebuilt cache, still old price", "--about", "H3", "--verdict", "refutes")
    view = ok(debug, "--evidence", "Fractions round correctly elsewhere", "--about", "H2", "--verdict", "supports")["debug"]
    assert {item["id"]: item["status"] for item in view["hypotheses"]} == {"H1": "refuted", "H2": "supported", "H3": "refuted"}
    assert "--cause" in view["next_action"]


def test_record_is_append_only_and_its_symptom_immutable(debug):
    assert "corrected --symptom" in ok(debug, "--symptom", "Checkout fails", argv=FAIL)["debug"]["next_action"]
    investigated(debug)
    assert "--route user" in refused(debug, "--symptom", "A different symptom", argv=FAIL)
    saved = json.loads(debug.record.read_text())
    entries = saved["entries"]
    assert [entry["id"] for entry in entries] == ["S1", "S2", "H1", "E1"] and saved["head"] == entries[-1]["digest"]
    for tampered, error in (([dict(entries[0], text="Checkout total is wrong"), *entries[1:]], "entry S1 changed"),
                            ([*entries[:2], entries[3]], "before E1"), (entries[:-1], "latest")):
        debug.record.write_text(json.dumps({**saved, "entries": tampered}))
        assert error in refused(debug, "--hypothesis", "Tax added twice", "--falsifier", "Tax-free carts fail too")


def test_only_the_user_redefines_an_investigated_symptom(debug):
    investigated(debug)
    ok(debug, "--escalation", "A stronger model reviewed the record", "--route", "model")
    assert "--route user" in refused(debug, "--symptom", "Coupons fail only for guests", argv=FAIL)
    view = ok(debug, "--escalation", "The user narrowed the bug to guest carts", "--route", "user")["debug"]
    assert view["state"] == "awaiting_user" and "--symptom" in view["next_action"]
    view = ok(debug, "--symptom", "Coupons fail only for guests", argv=FAIL)["debug"]
    assert view["cases"] == 2 and view["symptom"]["id"] == "S2" and view["hypotheses"] == []


def test_fixes_need_a_cause_and_stop_after_three_failures(debug):
    make_plan(debug.planning)
    investigated(debug)
    assert "--cause" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)
    assert "E9" in refused(debug, "--cause", "The coupon applies per line", "--cites", "E9")
    assert "H1" in refused(debug, "--cause", "The coupon applies per line", "--cites", "H1")
    assert "--cites" in refused(debug, "--cause", "The coupon applies per line")
    assert "--applies-when" in refused(debug, "--lesson", "Test coupons per line")
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    assert "either" in refused(debug, "--fix", "Apply the coupon once")
    assert "either" in refused(debug, "--fix", "Apply the coupon once", "--failed", argv=FAIL)
    # Each attempt changes the tree; the reproduction still fails.
    attempt = debug.target / "attempt.txt"
    attempt.write_text("once per cart")
    view = ok(debug, "--fix", "Apply the coupon once per cart", "--req", "REQ-001", argv=FAIL)["debug"]
    assert view["state"] == "fixing" and view["failed_fixes"] == 1 and "1 of 3" in view["next_action"]
    # A failed attempt is the latest red run, so retrying it unchanged proves nothing.
    assert "Nothing changed since F1" in refused(debug, "--fix", "Apply the coupon once per cart", "--req", "REQ-001",
                                                 argv=FAIL)
    view = ok(debug, "--fix", "Move the coupon to the total; broke tax tests", "--failed")["debug"]
    assert "shared premise" in view["next_action"] and "--evidence" in view["next_action"]
    distinguish(debug)
    attempt.write_text("after tax")
    view = ok(debug, "--fix", "Apply the coupon after tax", "--req", "REQ-001", argv=FAIL)["debug"]
    assert view["state"] == "escalate" and "--escalation" in view["next_action"]
    # Refused before its check runs, so a blocked fix never spends a capture.
    marker = [sys.executable, "-c", "open('ran', 'w').close()"]
    assert "escalat" in refused(debug, "--fix", "Clamp the total at zero", "--req", "REQ-001", argv=marker)
    assert not (debug.target / "ran").exists()
    assert "--route" in refused(debug, "--escalation", "Ask a stronger model")
    view = ok(debug, "--escalation", "A fresh model reviewed the record", "--route", "model")["debug"]
    assert view["state"] == "fixing" and view["failed_fixes"] == 0
    # A passing check is not enough while the case's own reproduction still fails.
    ok(debug, "--evidence", "The regression check fails before the fix", argv=CHECK)
    (debug.target / "checked").touch()
    assert "reproduction after the fix" in refused(debug, "--fix", "Clamp the total at zero", "--req", "REQ-001", argv=CHECK)
    ok(debug, "--evidence", "The reproduction still fails", argv=FAIL)
    fix = ok(debug, "--fix", "Clamp the total at zero", "--req", "REQ-001", argv=CHECK)["entry"]
    assert fix["outcome"] == "failed" and fix["run"]["outcome"] == "passed" and fix["reproduction"] == "E4"
    assert debug.status()["debug"]["probe_required"]  # The reproduction also failed before the handoff.
    distinguish(debug)
    (debug.target / "fixed").touch()
    ok(debug, "--evidence", "The reproduction passes after deduplication", argv=FAIL)
    view = ok(debug, "--fix", "Deduplicate coupon lines at the source", "--req", "REQ-001", argv=CHECK)["debug"]
    assert view["state"] == "resolved" and view["fixes"][-1]["reproduction"] == "E6"
    assert "resolved" in refused(debug, "--hypothesis", "Tax added twice", "--falsifier", "Tax-free carts fail too")
    assert "resolved" in refused(debug, "--evidence", "Late observation")
    assert "--lesson" in view["next_action"]
    view = ok(debug, "--lesson", "Test discounts with repeated lines", "--applies-when", "Changing cart discounts")["debug"]
    assert view["lessons"] == [{"id": "L1", "text": "Test discounts with repeated lines",
                                "applies_when": "Changing cart discounts"}]
    # A fix that later breaks a wider check reopens the case and counts toward escalation.
    view = ok(debug, "--fix", "Deduplication broke the tax suite", "--failed")["debug"]
    assert view["state"] == "fixing" and view["failed_fixes"] == 2
    # The reopened case needs a check seen failing since the last passing fix, such as the broken suite.
    assert "failing first" in refused(debug, "--fix", "Deduplicate before tax", "--req", "REQ-001", argv=FAIL)
    tax = [sys.executable, "-c", "import pathlib, sys; sys.exit(0 if pathlib.Path('taxed').exists() else 6)"]
    ok(debug, "--evidence", "The tax suite fails", argv=tax)
    (debug.target / "taxed").touch()
    assert "reproduction after the fix" in refused(debug, "--fix", "Deduplicate before tax", "--req", "REQ-001", argv=tax)
    ok(debug, "--evidence", "The reproduction still passes", argv=FAIL)
    assert ok(debug, "--fix", "Deduplicate before tax", "--req", "REQ-001", argv=tax)["debug"]["state"] == "resolved"
    view = ok(debug, "--symptom", "Refund total is negative", argv=[sys.executable, "-c", "raise SystemExit(4)"])["debug"]
    assert view["cases"] == 2 and view["symptom"]["id"] == "S2" and view["hypotheses"] == [] and view["cause"] is None


def test_lessons_need_a_cause_and_flags_their_kind(debug):
    assert "symptom first" in refused(debug, "--hypothesis", "Tax twice", "--falsifier", "Tax-free fails")
    assert not debug.record.exists()
    ok(debug, "--symptom", "Checkout total is 0 with a coupon", argv=FAIL)
    assert "--cause" in refused(debug, "--lesson", "Test coupons", "--applies-when", "Changing carts")
    assert "--escalation" in refused(debug, "--hypothesis", "Tax twice", "--falsifier", "Tax-free fails", "--route", "user")
    assert "--hypothesis" in refused(debug, "--evidence", "Saw it", "--rank", "0")
    assert "blank" in refused(debug, "--hypothesis", "  ", "--falsifier", "Tax-free fails")


def test_rules_are_checked_again_under_the_lock(debug, monkeypatch):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    ok(debug, "--fix", "First attempt", "--failed")
    ok(debug, "--fix", "Second attempt", "--failed")
    distinguish(debug)
    capture = debug.forge.debugging._capture

    def racing(*args):
        # Another session records the third failure while this check runs.
        monkeypatch.setattr(debug.forge.debugging, "_capture", capture)
        ok(debug, "--fix", "Third attempt from another session", "--failed")
        return capture(*args)

    monkeypatch.setattr(debug.forge.debugging, "_capture", racing)
    (debug.target / "attempt.txt").write_text("fourth")
    code, result = debug("--fix", "Fourth attempt", "--req", "REQ-001", argv=FAIL)
    assert code == 1 and "escalat" in result["error"]
    assert sum(entry["kind"] == "fix" for entry in json.loads(debug.record.read_text())["entries"]) == 3


def test_an_entry_never_lands_in_a_case_opened_during_its_capture(debug, monkeypatch):
    investigated(debug)
    ok(debug, "--escalation", "The user is narrowing the bug", "--route", "user")
    capture = debug.forge.debugging._capture

    def racing(*args):
        # Another session redefines the bug while this observation runs.
        monkeypatch.setattr(debug.forge.debugging, "_capture", capture)
        ok(debug, "--symptom", "Coupons fail only for guests", argv=FAIL)
        return capture(*args)

    monkeypatch.setattr(debug.forge.debugging, "_capture", racing)
    code, result = debug("--evidence", "Member carts total correctly", argv=PASS)
    assert code == 1 and "changed the case" in result["error"]
    assert json.loads(debug.record.read_text())["entries"][-1]["id"] == "S2"


def test_runs_keep_their_target_and_a_fix_never_reruns_a_saved_command(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    elsewhere = debug.target / "elsewhere"
    elsewhere.mkdir()
    (elsewhere / "fixed").touch()
    # The reproduction failed here; passing in another directory proves nothing.
    before = debug.record.read_bytes()
    code, result = debug.run("debug-record", "--planning-dir", str(debug.planning), "--target-dir", str(elsewhere),
                             "--fix", "Apply the coupon once", "--req", "REQ-001", "--", *FAIL)
    assert code == 1 and "failing first" in result["error"] and debug.record.read_bytes() == before
    ok(debug, "--evidence", "The regression check fails", argv=CHECK)
    (debug.target / "checked").touch()
    assert "reproduction after the fix" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)
    ok(debug, "--target-dir", str(elsewhere), "--evidence", "The reproduction passes elsewhere", argv=FAIL)
    assert "reproduction after the fix" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)
    (debug.target / "fixed").touch()
    view = ok(debug, "--evidence", "The reproduction passes", argv=FAIL)["debug"]
    assert view["evidence"][-1]["run"] == {"command": FAIL, "target": str(debug.target.resolve()),
                                           "exit_code": 0, "outcome": "passed"}
    fix = ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)["entry"]
    assert fix["outcome"] == "passed" and fix["run"]["command"] == CHECK and fix["reproduction"] == "E4"


def test_a_fix_runs_only_the_commands_its_caller_wrote(debug):
    counted = [sys.executable, "-c", ("import pathlib, sys; pathlib.Path('runs.log').open('a').write('x'); "
                                      "sys.exit(0 if pathlib.Path('fixed').exists() else 3)")]
    make_plan(debug.planning)
    ok(debug, "--symptom", "Checkout total is 0 with a coupon", argv=counted)
    ok(debug, "--hypothesis", "The coupon applies twice", "--falsifier", "One coupon line still totals 0")
    ok(debug, "--evidence", "Discount logged once per line", "--about", "H1", "--verdict", "supports")
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    ok(debug, "--evidence", "The regression check fails", argv=CHECK)
    (debug.target / "checked").touch()
    (debug.target / "fixed").touch()
    ok(debug, "--evidence", "The reproduction passes", argv=counted)
    assert ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)["entry"]["outcome"] == "passed"
    assert (debug.target / "runs.log").read_text() == "xx"


def test_a_fix_stands_on_runs_of_the_tree_it_checks(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    ok(debug, "--evidence", "The regression check fails", argv=CHECK)
    # A reproduction captured before the fix shows nothing about it.
    ok(debug, "--evidence", "The reproduction still fails", argv=FAIL)
    (debug.target / "checked").touch()
    assert "reproduction after the fix" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)
    # Nor does one captured before the tree changed again.
    (debug.target / "fixed").touch()
    ok(debug, "--evidence", "The reproduction passes", argv=FAIL)
    (debug.target / "fixed").write_text("second attempt")
    assert "reproduction after the fix" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)
    ok(debug, "--evidence", "The reproduction passes again", argv=FAIL)
    fix = ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)["entry"]
    assert fix["outcome"] == "passed" and fix["reproduction"] == "E5"
    assert debug.status()["debug"]["failed_fixes"] == 0


def test_a_fix_needs_a_change_since_its_check_failed(debug):
    make_plan(debug.planning)
    ok(debug, "--symptom", "Checkout total is 0 now and then", argv=FLAKY)
    ok(debug, "--hypothesis", "A race applies the coupon twice", "--falsifier", "Serial checkouts fail too")
    ok(debug, "--evidence", "Two workers log the coupon", "--about", "H1", "--verdict", "supports")
    ok(debug, "--cause", "Workers share the coupon flag", "--cites", "E1")
    # The second run passes by chance; with nothing changed it proves no fix.
    assert "Nothing changed since S1" in refused(debug, "--fix", "Nothing yet", "--req", "REQ-001", argv=FLAKY)
    # Nor does a chance pass captured since: only after a failed fix may a passing check stand in for a change.
    ok(debug, "--evidence", "It passes on a rerun", argv=FLAKY)
    error = refused(debug, "--fix", "Nothing yet", "--req", "REQ-001", argv=FLAKY)
    assert "Nothing changed since S1" in error and "--evidence" not in error


def test_a_command_that_cannot_run_is_no_symptom_and_no_red_run(debug):
    assert "could not run (exit 127)" in refused(debug, "--symptom", "Checkout fails", argv=UNRUNNABLE)
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    ok(debug, "--evidence", "The check cannot start", argv=UNRUNNABLE)
    assert "Could not start" in refused(debug, "--evidence", "The check is missing", argv=MISSING)
    assert "failing first" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=UNRUNNABLE)


def test_a_run_that_leaves_processes_behind_proves_nothing(debug, monkeypatch):
    make_plan(debug.planning)
    capture = debug.forge.verification.run_check

    def leaves_processes(*args, **kwargs):
        return {**capture(*args, **kwargs), "termination_error": "a child process kept running"}

    monkeypatch.setattr(debug.forge.verification, "run_check", leaves_processes)
    assert "did not finish on its own (a child process" in refused(debug, "--symptom", "Checkout fails", argv=FAIL)
    monkeypatch.undo()
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    (debug.target / "fixed").touch()
    monkeypatch.setattr(debug.forge.verification, "run_check", leaves_processes)
    error = refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)
    assert "check did not finish on its own" in error and "symptom" not in error
    assert debug.status()["debug"]["failed_fixes"] == 0


def test_debug_captures_spend_the_verification_allowance(debug):
    make_plan(debug.planning)
    verify = ["implement-verify", "--planning-dir", str(debug.planning), "--target-dir", str(debug.target),
              "--section", SECTION]
    assert debug.run(*verify, "--allowance-seconds", "0", "--", *PASS)[0] == 1
    marker = [sys.executable, "-c", "open('ran', 'w').close(); raise SystemExit(3)"]
    assert "allowance is exhausted" in refused(debug, "--symptom", "Checkout fails", argv=marker)
    assert not (debug.target / "ran").exists()
    assert debug.run(*verify, "--allowance-seconds", "60", "--", *PASS)[0] == 0
    account = debug.planning / "implementation/verification/allowance.json"
    spent = json.loads(account.read_text())["measured_seconds"]
    ok(debug, "--symptom", "Checkout fails", argv=marker)
    after = json.loads(account.read_text())
    assert after["measured_seconds"] > spent and after["pending_seconds"] == 0
    # A capture in another directory, such as a bisect worktree, still spends this plan's allowance.
    elsewhere = debug.target / "elsewhere"
    elsewhere.mkdir()
    ok(debug, "--target-dir", str(elsewhere), "--evidence", "It fails there too", argv=marker)
    assert json.loads(account.read_text())["measured_seconds"] > after["measured_seconds"]


def test_a_capture_cut_short_by_the_allowance_says_so(debug, monkeypatch):
    make_plan(debug.planning)
    account = debug.planning / "implementation/verification/allowance.json"
    account.parent.mkdir(parents=True)
    account.write_text(json.dumps({"version": 1, "planning_dir": str(debug.planning.resolve()),
                                   "target_dir": str(debug.target.resolve()), "limit_seconds": 0.5,
                                   "measured_seconds": 0, "unmeasured_seconds": 0, "pending_seconds": 0}))
    hang = [sys.executable, "-c", "import time; time.sleep(30)"]
    code, result = debug("--symptom", "Checkout hangs", argv=hang)
    assert code == 1 and "--allowance-seconds" in result["error"] and "allowance" in result["error"]
    assert result["allowance"]["effective_timeout_seconds"] == 0.5
    assert "allowance is exhausted" in refused(debug, "--symptom", "Checkout hangs", argv=hang)
    ok(debug, "--allowance-seconds", "60", "--symptom", "Checkout total is 0 with a coupon", argv=FAIL)

    def busy(*args, **kwargs):
        raise TimeoutError("Timed out waiting for state lock: .mutable-state.lock")

    monkeypatch.setattr(debug.forge.storage, "file_lock", busy)
    assert "retry" in refused(debug, "--evidence", "The total is 0", argv=FAIL)


def test_an_allowance_cut_to_one_second_reads_in_the_singular(debug):
    assert debug.forge.debugging._cut_short("reproduction", {"outcome": "timed_out"}, 1.0) == (
        "The reproduction stopped when the plan's verification allowance ran out after 1 second; raise it with "
        "--allowance-seconds, then capture it again.")


def test_a_run_that_never_finishes_is_neither_a_symptom_nor_a_fix(debug):
    make_plan(debug.planning)
    hang = [sys.executable, "-c", "import time; time.sleep(30)"]
    assert "did not finish" in refused(debug, "--timeout", "0.5", "--symptom", "Checkout hangs", argv=hang)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    # A timed-out observation is kept, but it is not a red run of its check.
    assert ok(debug, "--timeout", "0.5", "--evidence", "The check hangs", argv=hang)["entry"]["run"]["outcome"] == "timed_out"
    assert "failing first" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=hang)
    # A check that fails, then hangs after the fix, shows neither a fix nor a failure.
    stalls = [sys.executable, "-c", "import pathlib, sys, time; pathlib.Path('checked').exists() and time.sleep(30); sys.exit(5)"]
    ok(debug, "--evidence", "The regression check fails", argv=stalls)
    (debug.target / "checked").touch()
    (debug.target / "fixed").touch()
    ok(debug, "--evidence", "The reproduction passes", argv=FAIL)
    assert "did not finish" in refused(debug, "--timeout", "0.5", "--fix", "Apply the coupon once", "--req", "REQ-001",
                                       argv=stalls)
    assert debug.status()["debug"]["failed_fixes"] == 0


@pytest.mark.parametrize(("index", "field", "value"), [
    (2, "kind", []), (1, "id", "H²"), (0, "run", {"command": [], "exit_code": 3, "outcome": "failed"}),
    (0, "run", {"command": [1], "exit_code": 3, "outcome": "failed"}),
    (0, "run", {"command": FAIL, "target": 1, "exit_code": 3, "outcome": "failed"}),
    (0, "run", {"command": FAIL, "exit_code": 3, "outcome": ["failed"]}),
    (0, "run", {"command": FAIL, "exit_code": [], "outcome": "failed"}),
    (0, "run", {"command": FAIL, "exit_code": "3", "outcome": "failed"}),
    (0, "run", {"command": FAIL, "exit_code": True, "outcome": "failed"}),
    (0, "run", {"command": FAIL, "exit_code": 3, "outcome": "failed", "unobserved": 1}),
    # A tree after a run implies the tree before it.
    (0, "run", {"command": FAIL, "exit_code": 3, "outcome": "failed", "unobserved_after": "a link left the target"}),
    (0, "run", {"command": FAIL, "exit_code": 3, "outcome": "crashed"}), (2, "req", ["REQ-001"]),
    (2, "spec_delta", "yes"), (2, "seen_passing", 1), (1, "text", [])])
def test_a_rehashed_entry_with_unusable_fields_is_damaged(debug, index, field, value):
    investigated(debug)
    rehash(debug, index, lambda entry: entry.__setitem__(field, value))
    assert debug.status()["debug"]["state"] == "damaged"
    assert "changed outside" in refused(debug, "--hypothesis", "Tax added twice", "--falsifier", "Tax-free carts fail too")
    assert "changed outside" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)


def test_debug_record_is_cataloged_with_parsable_examples(debug):
    row = next(row for row in debug.forge.command_catalog.COMMAND_CATALOG if row["name"] == "debug-record")
    parser = debug.forge.cli.build_parser()
    assert row["summary"] and row["examples"]
    for example in row["examples"]:
        assert parser.parse_args(shlex.split(example)).handler == ("implement.debugging", "debug_record"), example


def test_status_resumes_the_case_and_survives_a_damaged_record(debug):
    code, view = debug.run("status", "--path", str(debug.planning))
    assert code == 1 and "debug" not in view  # Nothing is saved yet.
    investigated(debug)
    view = debug.status()
    assert view["debug"]["state"] == "investigating" and view["debug"]["symptom"]["id"] == "S1"
    assert view["next_action"] == view["debug"]["next_action"]
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    view = debug.status()  # Without a plan, the case leads in every state.
    assert view["debug"]["state"] == "fixing" and view["next_action"] == view["debug"]["next_action"]
    saved = json.loads(debug.record.read_text())
    debug.record.write_text(json.dumps({**saved, "entries": [dict(saved["entries"][0], text="Edited"), *saved["entries"][1:]]}))
    view = debug.status()
    assert view["debug"]["state"] == "damaged" and "S1" in view["debug"]["error"]
    assert view["next_action"] == view["debug"]["next_action"] and str(debug.record) in view["next_action"]


def test_a_record_that_loops_is_not_taken_for_none(debug):
    debug.record.parent.mkdir(parents=True)
    link_to_itself(debug.record)
    for planned in (False, True):
        if planned:
            make_plan(debug.planning)
        code, view = debug.run("status", "--path", str(debug.planning))
        assert code == (0 if planned else 1) and "debug.json" in view.get("debug", view)["error"], view
        assert "debug.json" in refused(debug, "--symptom", "Checkout total is 0 with a coupon", argv=FAIL)
        assert debug.record.is_symlink()


def test_a_failed_fix_names_the_cause_its_target_is_gone(debug):
    debug.target /= "code"
    debug.target.mkdir()
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    debug.target.rmdir()
    link_to_itself(debug.target)
    with pytest.raises(OSError) as system:
        debug.target.stat()
    assert system.value.strerror in refused(debug, "--fix", "Apply the coupon once per cart", "--failed")


def test_a_rehashed_malformed_entry_is_refused_without_a_crash(debug):
    investigated(debug)
    saved = json.loads(debug.record.read_text())
    last = {key: value for key, value in saved["entries"][-1].items() if key not in {"verdict", "digest"}}
    last["digest"] = debug.forge.mutable_inputs.digest(last)
    debug.record.write_text(json.dumps({**saved, "entries": [*saved["entries"][:-1], last], "head": last["digest"]}))
    assert "E1 changed" in refused(debug, "--hypothesis", "Tax added twice", "--falsifier", "Tax-free carts fail too")
    assert debug.status()["debug"]["state"] == "damaged"


def test_status_trims_a_reproduction_saved_whole(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    (debug.target / "fixed").touch()
    ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)
    rehash(debug, 4, lambda entry: entry.__setitem__("reproduction", {**entry["run"], "stdout_tail": "total 0"}))
    reproduction = debug.status()["debug"]["fixes"][-1]["reproduction"]
    assert reproduction["outcome"] == "passed" and "stdout_tail" not in reproduction


def test_status_reads_the_case_from_its_record_path(debug):
    investigated(debug)
    for path in (debug.record, debug.record.parent):
        code, view = debug.run("status", "--path", str(path))
        assert code == 0 and view["debug"]["state"] == "investigating", path
        assert view["next_action"] == view["debug"]["next_action"]
    make_plan(debug.planning)
    debug.record.unlink()
    assert debug.run("status", "--path", str(debug.record))[1]["planning_dir"] == str(debug.planning.resolve())
    named = make_plan(debug.target / "implementation")
    for path in (named, named / "spec.md"):
        assert debug.run("status", "--path", str(path))[1]["planning_dir"] == str(named.resolve()), path


def test_readable_output_shows_the_case(debug):
    def pretty(*command: str) -> str:
        assert debug.forge.entrypoint.main(["--pretty", *command]) == 0
        return debug.capsys.readouterr().out

    text = pretty("debug-record", "--planning-dir", str(debug.planning), "--target-dir", str(debug.target),
                  "--symptom", "Checkout total is 0 with a coupon", "--", *FAIL)
    assert "Next entry" not in text and str(debug.record) in text and "Recorded: S1" in text
    assert "Debug case: S1 (investigating): Checkout total is 0 with a coupon" in text and "Debug next: check the run" in text
    # Without a plan the case leads, so its next action is printed once.
    text = pretty("status", "--path", str(debug.planning))
    assert "Debug case: S1 (investigating)" in text and "Debug next" not in text
    make_plan(debug.planning)
    ok(debug, "--hypothesis", "The coupon applies twice", "--falsifier", "One coupon line still totals 0")
    ok(debug, "--evidence", "Discount logged once per line", "--about", "H1", "--verdict", "supports")
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    # With a plan, the plan leads while the case is fixing, but the case stays visible.
    text = pretty("status", "--path", str(debug.planning))
    assert "Debug case: S1 (fixing)" in text and "Debug next: capture a regression check" in text
    assert "Run: failed, exit 5" in pretty("debug-record", "--planning-dir", str(debug.planning), "--target-dir",
                                            str(debug.target), "--evidence", "The regression check fails", "--", *CHECK)
    (debug.target / "fixed").touch()
    assert "Recorded: F1 (passed)" in pretty("debug-record", "--planning-dir", str(debug.planning), "--target-dir",
                                             str(debug.target), "--fix", "Apply the coupon once", "--req", "REQ-001",
                                             "--", *FAIL)
    # A damaged record shows its error in the case block, not again as a generic gate error.
    debug.record.write_text("{")
    text = pretty("status", "--path", str(debug.record))
    assert f"Debug record: {debug.status()['debug']['error']}" in text and "gate-error" not in text
    # A state-first progress entry is not a next-section entry.
    assert "Next entry" not in debug.forge.readable.format_pretty(
        {"success": True, "section": "section-01", "stage": "done", "entry": {"state": "done"}})


def test_a_plan_leads_unless_the_case_needs_attention(debug):
    make_plan(debug.planning)
    plan_action = debug.status()["next_action"]
    investigated(debug)
    view = debug.status()
    assert view["next_action"] == view["debug"]["next_action"] != plan_action
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    assert debug.status()["next_action"] == plan_action
    for attempt in ("First", "Second"):
        ok(debug, "--fix", f"{attempt} attempt", "--failed")
    view = debug.status()
    assert view["next_action"] == view["debug"]["next_action"] and view["debug"]["probe_required"]
    distinguish(debug)
    ok(debug, "--fix", "Third attempt", "--failed")
    view = debug.status()
    assert view["debug"]["state"] == "escalate" and view["next_action"] == view["debug"]["next_action"]
    ok(debug, "--escalation", "Asked the user, who dropped the bug", "--route", "user")
    view = debug.status()
    assert view["debug"]["state"] == "awaiting_user" and view["next_action"] == plan_action
    debug.record.write_text("{")
    view = debug.status()
    assert view["debug"]["state"] == "damaged" and view["next_action"] == view["debug"]["next_action"]


def test_state_first_status_shows_the_case(debug):
    write_workspace(debug.target)
    (debug.planning / "plan.md").write_text(PLAN)
    code, result = debug.run("plan-setup", "--file", str(debug.planning / "spec.md"), "--target-dir",
                             str(debug.target), "--state-first")
    assert code == 0, result
    investigated(debug)
    view = debug.status()
    assert view["debug"]["state"] == "investigating" and view["next_action"] == view["debug"]["next_action"]


def test_debug_entries_keep_receipts_current(debug):
    make_plan(debug.planning)
    declare_test_command(debug.planning, *PASS)
    receipts = []
    for scope in (["--section", SECTION], []):
        code, result = debug.run("implement-verify", "--planning-dir", str(debug.planning), "--target-dir",
                                 str(debug.target), *scope, "--", *PASS)
        assert code == 0 and result["success"], result
        receipts.append(json.loads(Path(result["receipt_path"]).read_text()))
    investigated(debug)
    assert debug.forge.verification.receipt_error(receipts[0], debug.planning, debug.target, SECTION) is None
    assert debug.forge.verification.integration_report(debug.planning, debug.target)["success"]


def traced(debug: Debug) -> tuple[dict, dict[str, str]]:
    result = debug.run("traceability", "--planning-dir", str(debug.planning))[1]
    return result["coverage"], {finding["code"]: finding["severity"] for finding in result["findings"]}


def test_a_fix_restores_a_requirement_through_a_check_seen_red(debug):
    investigated(debug)
    assert "--req" in ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")["debug"]["next_action"]
    assert "--req" in refused(debug, "--fix", "Apply the coupon once", argv=FAIL)
    # Without a plan there is no requirement to restore yet.
    assert "REQ-001 is not a requirement" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)
    make_plan(debug.planning)
    spec = debug.planning / "spec.md"
    assert f"REQ-009 is not a requirement of {spec}" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-009",
                                                                argv=FAIL)
    assert f"Spec deltas, the last section of {spec}" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", "--spec-delta",
                                               argv=FAIL)
    assert "requirement ID" in refused(debug, "--fix", "Apply the coupon once", "--req", "coupon", argv=FAIL)
    assert "--req" in refused(debug, "--fix", "Apply the coupon once", "--spec-delta", "--failed")
    assert "--fix" in refused(debug, "--evidence", "Saw it", "--req", "REQ-001")
    # A check never captured failing proves nothing, so it is refused before it runs.
    marker = [sys.executable, "-c", "open('ran', 'w').close()"]
    assert "failing first" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=marker)
    assert not (debug.target / "ran").exists()
    (debug.target / "fixed").touch()
    fix = ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)["entry"]
    assert fix["req"] == "REQ-001" and fix["outcome"] == "passed" and "spec_delta" not in fix


def test_runs_saved_before_runs_kept_their_directory_still_count(debug):
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    make_plan(debug.planning)
    rehash(debug, 0, lambda entry: entry["run"].pop("target"))
    ok(debug, "--evidence", "The regression check fails", argv=CHECK)
    (debug.target / "checked").touch()
    (debug.target / "fixed").touch()
    ok(debug, "--evidence", "The reproduction passes", argv=FAIL)
    fix = ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)["entry"]
    assert fix["outcome"] == "passed" and fix["reproduction"] == "E3"


def test_a_direct_record_takes_fixes_without_req(debug):
    debug.planning.mkdir()
    (debug.planning / "status.json").write_text(json.dumps({"version": 1, "mode": "direct"}))
    investigated(debug)
    view = ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")["debug"]
    # The record keeps no requirements, so its next step names none.
    assert "--fix" in view["next_action"] and "--req" not in view["next_action"]
    assert "--req" not in debug.forge.debugging.view(debug.planning)["next_action"]  # What status shows.
    (debug.target / "fixed").touch()
    assert "without --req" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)
    assert ok(debug, "--fix", "Apply the coupon once", argv=FAIL)["entry"]["outcome"] == "passed"


def test_a_state_first_fix_names_a_requirement_of_its_plan(debug):
    write_workspace(debug.target)
    spec, plan = debug.planning / "spec.md", debug.planning / "plan.md"
    spec.write_text("# Labels\n\nTrim label edges.\n")
    plan.write_text(PLAN)
    code, result = debug.run("plan-setup", "--file", str(spec), "--target-dir", str(debug.target), "--state-first")
    assert code == 0, result
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    (debug.target / "fixed").touch()
    assert f"requirement of {plan}" in refused(debug, "--fix", "Apply the coupon once", argv=FAIL)
    assert f"REQ-002 is not a requirement of {plan}" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-002",
                                                                argv=FAIL)
    assert ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)["entry"]["outcome"] == "passed"


def test_traceability_links_fixes_to_their_requirements(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    ok(debug, "--fix", "First attempt broke totals", "--req", "REQ-001", "--failed")
    (debug.target / "fixed").touch()
    ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)
    coverage, codes = traced(debug)
    assert coverage["REQ-001"]["fixes"] == [
        {"fix": "F1", "case": "S1", "outcome": "failed", "spec_delta": False, "held": False},
        {"fix": "F2", "case": "S1", "outcome": "passed", "spec_delta": False, "held": True}]
    assert not codes.keys() & {"debug-fix-unknown-requirement", "missing-spec-delta", "debug-record-damaged"}
    assert "- REQ-001: F1 failed for S1; F2 passed for S1\n" in debug.forge.traceability.traceability_matrix_content(debug.planning)
    spec = debug.planning / "spec.md"
    spec.write_text(spec.read_text().replace("REQ-001", "REQ-002"))
    assert traced(debug)[1]["debug-fix-unknown-requirement"] == "low"
    debug.record.write_text("{")
    assert "debug-record-damaged" in traced(debug)[1]


def test_a_changed_requirement_carries_its_spec_delta(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "REQ-001 itself asked for the wrong edge rule", "--cites", "E1")
    (debug.target / "fixed").touch()
    assert "Spec deltas" in refused(debug, "--fix", "Strip edges once", "--req", "REQ-001", "--spec-delta", argv=FAIL)
    spec = debug.planning / "spec.md"
    original = spec.read_text()
    spec.write_text(original + "\n## Spec deltas\n\n- REQ-001 changed: strip edges once per label. Debug S1.\n")
    assert ok(debug, "--fix", "Strip edges once", "--req", "REQ-001", "--spec-delta", argv=FAIL)["entry"]["spec_delta"] is True
    coverage, codes = traced(debug)
    assert coverage["REQ-001"]["spec_delta"] is True and "missing-spec-delta" not in codes
    assert "F1 passed for S1; spec delta" in debug.forge.traceability.traceability_matrix_content(debug.planning)
    spec.write_text(original)
    assert traced(debug)[1]["missing-spec-delta"] == "high"
    findings = debug.run("traceability", "--planning-dir", str(debug.planning))[1]["findings"]
    assert any(item["code"] == "missing-spec-delta" and "bullet" in item["message"] for item in findings)
    spec.write_text(original + "\n## Spec deltas\n\n- REQ-001 changed: strip edges once per label. Debug S1.\n")
    debug.record.write_text("{")
    coverage, codes = traced(debug)
    assert "debug-record-damaged" in codes and coverage["REQ-001"]["spec_delta"] is True


def test_only_a_passing_fix_needs_its_spec_delta(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "REQ-001 itself asked for the wrong edge rule", "--cites", "E1")
    spec = debug.planning / "spec.md"
    original = spec.read_text()
    spec.write_text(original + "\n## Spec deltas\n\n- REQ-001 changed: strip edges once per label. Debug S1.\n")
    (debug.target / "attempt.txt").write_text("strip per label")
    assert ok(debug, "--fix", "Strip edges per label", "--req", "REQ-001", "--spec-delta", argv=FAIL)["entry"]["outcome"] == "failed"
    # The abandoned correction leaves the spec; the fix that holds changed no requirement.
    spec.write_text(original)
    (debug.target / "fixed").touch()
    ok(debug, "--fix", "Strip edges at the source", "--req", "REQ-001", argv=FAIL)
    coverage, codes = traced(debug)
    assert "missing-spec-delta" not in codes and "spec_delta" not in coverage["REQ-001"]


DELTA = "\n## Spec deltas\n\n- REQ-001 changed: strip edges once per label. Debug S1.\n"


@pytest.mark.parametrize(("delta", "edit", "error"), [
    ((), lambda spec: "REQ-002: Keep label case.\n", "REQ-001 is not a requirement"),
    (("--spec-delta",), lambda spec: spec.removesuffix(DELTA), "Spec deltas")])
def test_a_fix_is_checked_against_the_plan_it_is_saved_on(debug, monkeypatch, delta, edit, error):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "REQ-001 itself asked for the wrong edge rule", "--cites", "E1")
    spec = debug.planning / "spec.md"
    spec.write_text(spec.read_text() + DELTA)
    (debug.target / "fixed").touch()
    capture = debug.forge.debugging._capture

    def editing(*args):
        # The check itself, or another session, edits the plan while the check runs.
        spec.write_text(edit(spec.read_text()))
        return capture(*args)

    monkeypatch.setattr(debug.forge.debugging, "_capture", editing)
    assert error in refused(debug, "--fix", "Strip edges once", "--req", "REQ-001", *delta, argv=FAIL)


def test_a_superseded_spec_delta_fix_needs_no_delta(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "REQ-001 itself asked for the wrong edge rule", "--cites", "E1")
    spec = debug.planning / "spec.md"
    original = spec.read_text()
    spec.write_text(original + "\n## Spec deltas\n\n- REQ-001 changed: strip edges once per label. Debug S1.\n")
    (debug.target / "fixed").touch()
    assert ok(debug, "--fix", "Strip edges once", "--req", "REQ-001", "--spec-delta", argv=FAIL)["entry"]["outcome"] == "passed"
    # A wider check broke, so the correction is abandoned, its delta removed and the bug fixed another way.
    ok(debug, "--fix", "Stripping once broke wider checks", "--failed")
    spec.write_text(original)
    (debug.target / "fixed").unlink()
    ok(debug, "--evidence", "The reproduction fails again", argv=FAIL)
    (debug.target / "fixed").write_text("at the source")
    ok(debug, "--fix", "Strip edges at the source", "--req", "REQ-001", argv=FAIL)
    assert "missing-spec-delta" not in traced(debug)[1]


def test_spec_deltas_name_the_requirement_each_line_changes(debug):
    make_plan(debug.planning)
    (debug.planning / "spec.md").write_text(
        "REQ-001: Strip edges.\nREQ-002: Keep case.\n\n## Spec deltas\n\n- REQ-002 changed: keep case, unlike REQ-001.\n")
    rows = "".join(f"### {req}\nSource: spec.md#L1-L6\nBehavior: {req} holds\nExpected: {req} holds\n"
                   "Command: uv run pytest tests/test_labels.py\n" for req in ("REQ-001", "REQ-002"))
    (debug.planning / "sections" / f"{SECTION}.md").write_text(f"# {SECTION}\n\n## Contract\n{rows}")
    assert debug.forge.planning_contract.requirements(debug.planning) == (["REQ-001", "REQ-002"], [])
    assert debug.forge.planning_contract.spec_delta_requirements(debug.planning) == {"REQ-002"}


def test_a_contract_links_an_added_requirement_into_spec_deltas(debug):
    make_plan(debug.planning)
    (debug.planning / "spec.md").write_text(
        "Labels keep their internal spacing.\n\n## Spec deltas\n\n- Added: labels lose edge whitespace. Debug S1.\n")

    def contract(added: str) -> None:
        rows = "".join(f"### {req}\nSource: spec.md#{lines}\nBehavior: {text}\nExpected: {text}\n"
                       "Command: uv run pytest tests/test_labels.py\n"
                       for req, lines, text in (("REQ-001", "L1", "internal spacing stays"),
                                                ("REQ-002", added, "edges are stripped")))
        (debug.planning / "sections" / f"{SECTION}.md").write_text(f"# {SECTION}\n\n## Contract\n{rows}")

    investigated(debug)
    ok(debug, "--cause", "The spec never asked for edge stripping", "--cites", "E1")
    (debug.target / "fixed").touch()
    # The delta heading is part of the brief, so a contract that leaves it out is invalid and admits no fix.
    contract("L5")
    assert "cover the visible brief" in refused(debug, "--fix", "Strip label edges", "--req", "REQ-002", "--spec-delta",
                                                argv=FAIL)
    contract("L3-L5")
    assert debug.forge.planning_contract.requirements(debug.planning) == (["REQ-001", "REQ-002"], [])
    assert debug.forge.planning_contract.spec_delta_requirements(debug.planning) == {"REQ-002"}
    fix = ok(debug, "--fix", "Strip label edges", "--req", "REQ-002", "--spec-delta", argv=FAIL)["entry"]
    assert fix["spec_delta"] is True and fix["outcome"] == "passed"


@pytest.mark.parametrize(("spec", "changed"), [
    # A fenced example of the block is not the block.
    ("REQ-001: Strip edges.\n\n```markdown\n## Spec deltas\n- REQ-002 added: an example.\n```\n\nREQ-002: Keep case.\n", set()),
    # Nor does it hide the real block below it, or a fenced comment end the real block early.
    (("REQ-001: Strip edges.\n\n```markdown\n## Spec deltas\n```\n\n## Spec deltas\n\n```sh\n# rerun\n```\n"
      "- REQ-001 changed: strip once.\n"), {"REQ-001"}),
    # The block stays last, so a top-level section after it voids it, while a fenced or deeper heading does not.
    ("REQ-001: Strip edges.\n\n## Spec deltas\n\n- REQ-001 changed: strip once.\n\n## Notes\nLater.\n", set()),
    ("REQ-001: Strip edges.\n\n## Spec deltas\n\n- REQ-001 changed: strip once.\n\n# Appendix\n", set()),
    (("REQ-001: Strip edges.\n\n## Spec deltas\n\n- REQ-001 changed: strip once.\n\n### Why\n\n"
      "```markdown\n## Example\n```\n"), {"REQ-001"}),
    # A repeated heading leaves its last block as the section; a block above it is not.
    (("REQ-001: Strip edges.\nREQ-002: Keep case.\n\n## Spec deltas\n\n- REQ-001 changed: strip once.\n\n"
      "## Spec deltas\n\n- REQ-002 added: keep case. Debug S2.\n"), {"REQ-002"})])
def test_spec_deltas_are_the_last_unfenced_section(debug, spec, changed):
    make_plan(debug.planning)
    (debug.planning / "spec.md").write_text(spec)
    assert debug.forge.planning_contract.spec_delta_requirements(debug.planning) == changed


def test_plan_edits_are_no_change_to_the_code(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "REQ-001 itself asked for the wrong edge rule", "--cites", "E1")
    spec = debug.planning / "spec.md"
    spec.write_text(spec.read_text() + DELTA)
    # A spec delta changes no code, so the fix still needs a change at the source.
    assert "Nothing changed since S1" in refused(debug, "--fix", "Strip edges once", "--req", "REQ-001", "--spec-delta",
                                                 argv=FAIL)
    ok(debug, "--evidence", "The regression check fails", argv=CHECK)
    (debug.target / "checked").touch()
    (debug.target / "fixed").touch()
    ok(debug, "--evidence", "The reproduction passes", argv=FAIL)
    # Nor does a plan edit after the reproduction leave it on another tree.
    spec.write_text(spec.read_text() + "- REQ-001 changed: tabs count as edges too. Debug S1.\n")
    fix = ok(debug, "--fix", "Strip edges once", "--req", "REQ-001", "--spec-delta", argv=CHECK)["entry"]
    assert fix["outcome"] == "passed" and fix["reproduction"] == "E3"


def test_a_plan_kept_in_its_target_still_sees_code_changes(tmp_path, capsys):
    debug = Debug(tmp_path, capsys)
    debug.planning, debug.record = tmp_path, tmp_path / "implementation" / "debug.json"
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    # Its spec and sections stay the plan's own, so editing them changes no code.
    (tmp_path / "spec.md").write_text((tmp_path / "spec.md").read_text() + DELTA)
    section = tmp_path / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + "Tabs count as edges too.\n")
    assert "Nothing changed since S1" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)
    # Only the plan's section files are its own: other code under sections/, such as a theme's, is code.
    (tmp_path / "sections" / "cart.liquid").write_text("{{ cart.total }}\n")
    assert ok(debug, "--fix", "Render the total", "--req", "REQ-001", argv=FAIL)["entry"]["outcome"] == "failed"
    (debug.target / "fixed").touch()
    assert ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)["entry"]["outcome"] == "passed"


def test_a_plan_that_cannot_be_read_leaves_runs_without_a_tree(debug, monkeypatch):
    make_plan(debug.planning)

    def unreadable(planning):
        raise ValueError("plan.md is not UTF-8")

    # Without the plan's own files, its edits could not be told from code.
    monkeypatch.setattr(debug.forge.artifacts, "requirement_source_spec", unreadable)
    run = ok(debug, "--symptom", "Checkout total is 0 with a coupon", argv=FAIL)["entry"]["run"]
    assert "tree" not in run and run["unobserved"] == "the plan could not be read: plan.md is not UTF-8"


def test_a_check_elsewhere_than_the_reproduction_names_both_directories(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    elsewhere = debug.target / "elsewhere"
    elsewhere.mkdir()
    ok(debug, "--target-dir", str(elsewhere), "--evidence", "The regression check fails there", argv=CHECK)
    (elsewhere / "checked").touch()
    (debug.target / "fixed").touch()
    ok(debug, "--evidence", "The reproduction passes", argv=FAIL)
    # No capture of the reproduction can stand on another directory's tree, so the refusal names both.
    error = refused(debug, "--target-dir", str(elsewhere), "--fix", "Apply the coupon once", "--req", "REQ-001",
                    argv=CHECK)
    assert f"runs in {elsewhere.resolve()}" in error and f"runs in {debug.target.resolve()}" in error


def test_a_tree_that_cannot_be_observed_leaves_runs_without_one(tmp_path, capsys):
    debug = Debug(tmp_path / "repo", capsys)
    debug.target.mkdir()
    shared = tmp_path / "shared.txt"
    shared.write_text("shared settings\n")
    try:
        (debug.target / "settings.txt").symlink_to(shared)
    except OSError:
        pytest.skip("File symlinks are unavailable")
    make_plan(debug.planning)
    result = ok(debug, "--symptom", "Checkout total is 0 with a coupon", argv=FAIL)
    run = result["entry"]["run"]
    assert "tree" not in run and "settings.txt" in run["unobserved"]
    assert any("settings.txt" in warning for warning in result["warnings"])
    assert "settings.txt" in debug.status()["debug"]["symptom"]["run"]["unobserved"]
    ok(debug, "--hypothesis", "The coupon applies twice", "--falsifier", "One coupon line still totals 0")
    ok(debug, "--evidence", "Discount logged once per line", "--about", "H1", "--verdict", "supports")
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    assert debug.forge.entrypoint.main(["--pretty", "debug-record", "--planning-dir", str(debug.planning), "--target-dir",
                                        str(debug.target), "--evidence", "Still 0", "--", *FAIL]) == 0
    assert "Warning: The tree was not observed" in debug.capsys.readouterr().out
    # Once the link is gone the fix binds its tree, but the red run it stands on bound none, and it says so.
    (debug.target / "settings.txt").unlink()
    (debug.target / "fixed").touch()
    result = ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)
    assert result["entry"]["outcome"] == "passed" and "tree" in result["entry"]["run"]
    assert any("F1 stands on E2, which bound no tree" in warning for warning in result["warnings"])


def test_a_capture_observes_its_tree_once_before_and_once_after_it_runs(debug, monkeypatch):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    calls: dict[str, int] = {"observe_tree": 0, "capture": 0}

    def counted(module, name: str, key: str) -> None:
        original = getattr(module, name)

        def wrapper(*args, **kwargs):
            calls[key] += 1
            return original(*args, **kwargs)

        monkeypatch.setattr(module, name, wrapper)

    counted(debug.forge.state_first, "observe_tree", "observe_tree")
    counted(debug.forge.verification, "run_check", "capture")
    # The unchanged tree is refused on the observation the check would run on, before the check runs.
    assert "Nothing changed since S1" in refused(debug, "--fix", "Nothing yet", "--req", "REQ-001", argv=FAIL)
    assert calls == {"observe_tree": 1, "capture": 0}
    (debug.target / "fixed").touch()
    ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)
    assert calls == {"observe_tree": 3, "capture": 1}


def test_a_fix_outside_the_observed_tree_needs_its_check_seen_passing(debug, monkeypatch):
    bundle = stale_bundle(debug)
    ok(debug, "--evidence", "The bundle is still stale", argv=BUILT)
    # The rebuilt bundle lies where no tree is observed, so retrying shows no change until the check passes on its own.
    bundle.parent.mkdir()
    bundle.touch()
    error = refused(debug, "--fix", "Rebuild the ignored bundle", "--req", "REQ-001", argv=BUILT)
    assert "Nothing changed since E2" in error and "passing as --evidence" in error
    # A pass on another tree, or on a tree no capture saw, shows nothing about this one.
    (debug.target / "other.txt").write_text("another tree")
    ok(debug, "--evidence", "It passes on another tree", argv=BUILT)
    (debug.target / "other.txt").unlink()
    unobservable(debug, monkeypatch)
    ok(debug, "--evidence", "It passes on a tree no capture saw", argv=BUILT)
    monkeypatch.undo()
    assert "Nothing changed since E2" in refused(debug, "--fix", "Rebuild the ignored bundle", "--req", "REQ-001",
                                                 argv=BUILT)
    ok(debug, "--evidence", "The rebuilt bundle passes", argv=BUILT)
    # Each pass carries one fix: one that fails on it needs a new pass.
    bundle.unlink()
    fix = ok(debug, "--fix", "Rebuild the ignored bundle", "--req", "REQ-001", argv=BUILT)["entry"]
    assert fix["outcome"] == "failed" and fix["seen_passing"] == "E5"
    ok(debug, "--evidence", "Build still targets this bundle", "--about", "H1", "--verdict", "supports",
       argv=[sys.executable, "-c", "from pathlib import Path; print(Path('build.txt').read_text())"])
    assert "Nothing changed since F2" in refused(debug, "--fix", "Rebuild the ignored bundle", "--req", "REQ-001",
                                                 argv=BUILT)
    bundle.touch()
    ok(debug, "--evidence", "The rebuilt bundle passes again", argv=BUILT)
    result = ok(debug, "--fix", "Rebuild the ignored bundle", "--req", "REQ-001", argv=BUILT)
    assert result["entry"]["outcome"] == "passed" and result["entry"]["seen_passing"] == "E7"
    assert any("E7" in warning and "flaky" in warning for warning in result["warnings"])
    assert traced(debug)[0]["REQ-001"]["fixes"][-1]["seen_passing"] == "E7"
    assert "seen passing in E7" in debug.forge.traceability.traceability_matrix_content(debug.planning)


def test_a_pass_stands_in_for_a_change_only_after_a_fix_failed_on_its_tree(debug):
    bundle = stale_bundle(debug)
    (debug.target / "build.txt").write_text("rebuild the bundle twice")
    ok(debug, "--evidence", "The bundle is still stale", argv=BUILT)
    bundle.parent.mkdir()
    bundle.touch()
    ok(debug, "--evidence", "The rebuilt bundle passes", argv=BUILT)
    # F1 failed on another tree, so no fix has failed on this one: the pass may be chance, as a flaky check's can.
    error = refused(debug, "--fix", "Rebuild the ignored bundle", "--req", "REQ-001", argv=BUILT)
    assert "Nothing changed since E2" in error and "--evidence" not in error


def test_a_fix_binds_its_tree_and_stands_on_no_run_without_one(debug, monkeypatch):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    ok(debug, "--evidence", "The regression check fails", argv=CHECK)
    (debug.target / "checked").touch()
    (debug.target / "fixed").touch()
    ok(debug, "--evidence", "The reproduction passes", argv=FAIL)
    (debug.target / "fixed").unlink()
    # The reproduction fails here, but with no tree to tell, E3 from another tree could carry the fix: it never runs.
    unobservable(debug, monkeypatch)
    ran: list = []
    monkeypatch.setattr(debug.forge.verification, "run_check", lambda *args, **kwargs: ran.append(args))
    assert "a link left the target" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)
    assert not ran
    monkeypatch.undo()
    # Nor can a reproduction that bound no tree carry a fix on a tree it may never have run on.
    (debug.target / "fixed").touch()
    unobservable(debug, monkeypatch)
    ok(debug, "--evidence", "The reproduction passes on a tree no capture saw", argv=FAIL)
    monkeypatch.undo()
    (debug.target / "fixed").unlink()
    error = refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)
    assert "Capture the reproduction after the fix" in error


def test_a_fix_on_a_red_run_that_left_no_tree_after_it_warns(debug, monkeypatch):
    make_plan(debug.planning)
    unobservable(debug, monkeypatch, 2)
    investigated(debug, LOGS)
    monkeypatch.undo()
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    # S1's own log is all that changed since it failed, and S1 could not show what it wrote.
    result = ok(debug, "--fix", "Nothing yet", "--req", "REQ-001", argv=LOGS)
    assert any("S1" in warning and "after it ran" in warning for warning in result["warnings"])


def test_a_fix_keeps_the_tree_it_ran_on_when_the_tree_after_it_goes_unobserved(debug, monkeypatch):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    ok(debug, "--evidence", "The regression check fails", argv=CHECK)
    (debug.target / "checked").touch()
    ok(debug, "--evidence", "The reproduction still fails", argv=FAIL)
    (debug.target / "fixed").touch()
    ok(debug, "--evidence", "The reproduction passes", argv=FAIL)
    (debug.target / "fixed").unlink()
    unobservable(debug, monkeypatch, 2)
    result = ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)
    # The fix ran where E3 failed, so it fails with it, not with E4 from another tree.
    fix = result["entry"]
    assert fix["outcome"] == "failed" and fix["reproduction"] == "E3" and "tree" in fix["run"]
    assert fix["run"]["unobserved_after"] == "a link left the target"
    assert any("a link left the target" in warning for warning in result["warnings"])


def test_a_state_first_plan_kept_in_its_target_sees_plan_edits_as_no_change(tmp_path, capsys):
    debug = Debug(tmp_path, capsys)
    debug.planning, debug.record = tmp_path, tmp_path / "implementation" / "debug.json"
    (tmp_path / "spec.md").write_text("# Labels\n\nREQ-001: Trim label edges.\n")
    (tmp_path / "plan.md").write_text(PLAN)
    code, result = debug.run("plan-setup", "--file", str(tmp_path / "spec.md"), "--target-dir", str(tmp_path),
                             "--state-first")
    assert code == 0, result
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    plan = tmp_path / "plan.md"
    plan.write_text(plan.read_text().replace("without changing case", "or tabs without changing case"))
    assert "Nothing changed since S1" in refused(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)
    (debug.target / "fixed").touch()
    assert ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=FAIL)["entry"]["outcome"] == "passed"


def test_a_first_allowance_binds_the_plan_target(debug):
    write_workspace(debug.target)
    (debug.planning / "plan.md").write_text(PLAN)
    code, result = debug.run("plan-setup", "--file", str(debug.planning / "spec.md"), "--target-dir",
                             str(debug.target), "--state-first")
    assert code == 0, result
    # A first capture in a bisect worktree sets the allowance for the plan, not for that worktree.
    elsewhere = debug.target / "elsewhere"
    elsewhere.mkdir()
    ok(debug, "--target-dir", str(elsewhere), "--allowance-seconds", "60", "--symptom", "It fails in the worktree",
       argv=FAIL)
    saved = json.loads((debug.planning / "implementation/verification/allowance.json").read_text())
    assert saved["target_dir"] == str(debug.target.resolve())


@pytest.mark.parametrize("configured", [False, True])
def test_a_first_allowance_binds_the_configured_or_case_target(debug, configured):
    make_plan(debug.planning)
    investigated(debug)
    home = debug.target
    if configured:  # As implement-setup saves it.
        home = debug.target / "planned"
        home.mkdir()
        config = debug.planning / "implementation" / "zagrosi_implement_config.json"
        config.write_text(json.dumps({"target_dir": str(home)}))
    elsewhere = debug.target / "elsewhere"
    elsewhere.mkdir()
    ok(debug, "--target-dir", str(elsewhere), "--allowance-seconds", "60", "--evidence", "It fails in the worktree",
       argv=FAIL)
    saved = json.loads((debug.planning / "implementation/verification/allowance.json").read_text())
    assert saved["target_dir"] == str(home.resolve())


def test_a_damaged_plan_status_never_stops_a_capture(debug):
    debug.planning.mkdir()
    (debug.planning / "status.json").write_text('{"version": 1, "mode": "state-first",')
    result = ok(debug, "--allowance-seconds", "60", "--symptom", "Checkout total is 0 with a coupon", argv=FAIL)
    assert result["allowance"]["limit_seconds"] == 60


def test_a_tree_error_without_a_message_still_names_itself(debug, monkeypatch):
    def unobservable(*args, **kwargs):
        raise ValueError()

    monkeypatch.setattr(debug.forge.state_first, "observe_tree", unobservable)
    assert ok(debug, "--symptom", "Checkout total is 0 with a coupon", argv=FAIL)["entry"]["run"]["unobserved"] == "ValueError"


def test_a_spec_beside_the_plan_is_no_change_to_the_code(debug):
    make_plan(debug.planning)
    spec = debug.target / "docs" / "spec.md"
    spec.parent.mkdir()
    (debug.planning / "spec.md").rename(spec)
    index = debug.planning / "sections" / "index.md"
    index.write_text(index.read_text().replace('"source": "spec.md"', '"source": "../docs/spec.md"'))
    investigated(debug)
    ok(debug, "--cause", "REQ-001 itself asked for the wrong edge rule", "--cites", "E1")
    spec.write_text(spec.read_text() + DELTA)
    assert "Nothing changed since S1" in refused(debug, "--fix", "Strip edges once", "--req", "REQ-001", "--spec-delta",
                                                 argv=FAIL)


def test_captures_report_the_allowance_they_spend(debug):
    assert "--allowance-seconds applies to a captured command" in refused(
        debug, "--allowance-seconds", "60", "--hypothesis", "Tax twice", "--falsifier", "Tax-free fails")
    result = ok(debug, "--allowance-seconds", "60", "--symptom", "Checkout total is 0 with a coupon", argv=FAIL)
    assert result["allowance"]["limit_seconds"] == 60 and result["allowance"]["measured_seconds"] > 0
    assert "allowance" not in ok(debug, "--hypothesis", "The coupon applies twice", "--falsifier", "One line totals 0")


def test_evidence_cut_short_by_the_allowance_says_so(debug):
    investigated(debug)
    account = debug.planning / "implementation/verification/allowance.json"
    account.parent.mkdir(parents=True)
    account.write_text(json.dumps({"version": 1, "planning_dir": str(debug.planning.resolve()),
                                   "target_dir": str(debug.target.resolve()), "limit_seconds": 0.5,
                                   "measured_seconds": 0, "unmeasured_seconds": 0, "pending_seconds": 0}))
    hang = [sys.executable, "-c", "import time; time.sleep(30)"]
    result = ok(debug, "--evidence", "The check hangs", argv=hang)
    assert result["entry"]["run"]["outcome"] == "timed_out" and result["allowance"]["effective_timeout_seconds"] == 0.5
    assert any("allowance ran out" in warning and "--allowance-seconds" in warning for warning in result["warnings"])


def test_debug_docs_explain_the_allowance():
    reference = " ".join((ROOT / "skills/debug/references/fix-to-spec.md").read_text(encoding="utf-8").split())
    assert "--allowance-seconds" in reference and "](../../implement/references/verification.md#allowance)" in reference


def test_debug_record_and_traceability_agree_on_state_first_requirements(debug):
    write_workspace(debug.target)
    (debug.planning / "plan.md").write_text(PLAN.replace("- Internal spaces stay.", "- REQ-002: internal spaces stay."))
    code, result = debug.run("plan-setup", "--file", str(debug.planning / "spec.md"), "--target-dir",
                             str(debug.target), "--state-first")
    assert code == 0, result
    investigated(debug)
    ok(debug, "--cause", "Trimming also collapses internal spaces", "--cites", "E1")
    (debug.target / "fixed").touch()
    assert ok(debug, "--fix", "Trim edges only", "--req", "REQ-002", argv=FAIL)["entry"]["outcome"] == "passed"
    coverage, codes = traced(debug)
    assert "debug-fix-unknown-requirement" not in codes and coverage["REQ-002"]["fixes"][0]["fix"] == "F1"
    # plan.md's own requirement is covered, or not, exactly as the brief's is.
    assert {key: value for key, value in coverage["REQ-002"].items() if key != "fixes"} == coverage["REQ-001"]


def test_a_state_first_brief_under_any_name_holds_its_spec_deltas(debug):
    write_workspace(debug.target)
    brief = debug.planning / "request.md"
    (debug.planning / "spec.md").rename(brief)
    (debug.planning / "plan.md").write_text(PLAN)
    code, result = debug.run("plan-setup", "--file", str(brief), "--target-dir", str(debug.target), "--state-first")
    assert code == 0, result
    # A leftover spec artifact never outranks the brief status.json names.
    (debug.planning / "codex-spec.md").write_text("REQ-001: Trim label edges.\n" + DELTA)
    investigated(debug)
    ok(debug, "--cause", "REQ-001 itself asked for the wrong edge rule", "--cites", "E1")
    (debug.target / "fixed").touch()
    assert f"the last section of {brief}" in refused(debug, "--fix", "Strip edges once", "--req", "REQ-001",
                                                     "--spec-delta", argv=FAIL)
    brief.write_text(brief.read_text() + DELTA)
    assert ok(debug, "--fix", "Strip edges once", "--req", "REQ-001", "--spec-delta", argv=FAIL)["entry"]["spec_delta"]
    assert "missing-spec-delta" not in traced(debug)[1]


@pytest.mark.parametrize(("spec", "changed"), [
    # A wrapped line belongs to the bullet above it, so its first ID is a reference.
    ("REQ-001: Strip edges.\nREQ-002: Keep case.\n\n## Spec deltas\n\n- REQ-001 changed: strip edges once, unlike the\n"
     "  REQ-002 rule for case. Debug S1.\n", {"REQ-001"}),
    # A line that starts no bullet changes nothing.
    ("REQ-001: Strip edges.\nREQ-002: Keep case.\n\n## Spec deltas\n\nREQ-002 stays as it is.\n\n"
     "1. REQ-001 changed: strip once. Debug S1.\n", {"REQ-001"}),
    # A nested bullet belongs to the delta above it; the next top-level bullet is a delta again.
    ("REQ-001: Strip edges.\nREQ-002: Keep case.\nREQ-003: Trim tabs.\n\n## Spec deltas\n\n"
     "- REQ-001 changed: strip once. Debug S1.\n  - REQ-002 still holds.\n- REQ-003 added: tabs too. Debug S2.\n",
     {"REQ-001", "REQ-003"}),
    ("REQ-001: Strip edges.\nREQ-002: Keep case.\n\n## Spec deltas\n\n1. REQ-001 changed: strip once.\n"
     "   * REQ-002 still holds.\n", {"REQ-001"}),
    # A paragraph closes the list, so the next bullet starts a delta again; a tab after a marker reaches column 4.
    ("REQ-001: Strip edges.\nREQ-002: Keep case.\n\n## Spec deltas\n\n- REQ-001 changed: strip once.\n\n"
     "Background.\n\n  - REQ-002 added: keep case. Debug S2.\n", {"REQ-001", "REQ-002"}),
    ("REQ-001: Strip edges.\nREQ-002: Keep case.\n\n## Spec deltas\n\n-\tREQ-001 changed: strip once.\n"
     "  - REQ-002 added: keep case. Debug S2.\n", {"REQ-001", "REQ-002"})])
def test_only_a_delta_bullet_names_the_requirement_it_changes(debug, spec, changed):
    make_plan(debug.planning)
    (debug.planning / "spec.md").write_text(spec)
    assert debug.forge.planning_contract.spec_delta_requirements(debug.planning) == changed


def test_a_contract_span_reaches_a_delta_only_through_its_bullet(debug):
    make_plan(debug.planning)
    (debug.planning / "spec.md").write_text("Labels keep their internal spacing.\n\n## Spec deltas\n\n"
                                            "- Added: labels lose edge whitespace. Debug S1.\n\n* * *\n")
    # REQ-001's range runs through the heading and the blank line after it, and REQ-003's through a thematic break,
    # but neither reaches a delta bullet.
    rows = "".join(f"### {req}\nSource: spec.md#{lines}\nBehavior: {text}\nExpected: {text}\n"
                   "Command: uv run pytest tests/test_labels.py\n"
                   for req, lines, text in (("REQ-001", "L1-L4", "internal spacing stays"),
                                            ("REQ-002", "L5", "edges are stripped"),
                                            ("REQ-003", "L6-L7", "nothing else changes")))
    (debug.planning / "sections" / f"{SECTION}.md").write_text(f"# {SECTION}\n\n## Contract\n{rows}")
    assert debug.forge.planning_contract.spec_delta_requirements(debug.planning) == {"REQ-002"}


def test_a_red_run_counts_its_own_writes_as_no_change(debug):
    logs = [sys.executable, "-c", ("import pathlib, sys; pathlib.Path('cart.log').write_text('total 0'); "
                                    "sys.exit(0 if pathlib.Path('fixed').exists() else 3)")]
    make_plan(debug.planning)
    ok(debug, "--symptom", "Checkout total is 0 with a coupon", argv=logs)
    ok(debug, "--hypothesis", "The coupon applies twice", "--falsifier", "One coupon line still totals 0")
    ok(debug, "--evidence", "Discount logged once per line", "--about", "H1", "--verdict", "supports")
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    # The log the reproduction wrote is the tree it left, not a fix.
    assert "Nothing changed since S1" in refused(debug, "--fix", "Nothing yet", "--req", "REQ-001", argv=logs)
    (debug.target / "fixed").touch()
    assert ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=logs)["entry"]["outcome"] == "passed"


def test_runs_saved_before_trees_were_kept_still_count(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "The coupon applies once per cart line", "--cites", "E1")
    ok(debug, "--evidence", "The regression check fails", argv=CHECK)

    def treeless(entry: dict) -> None:
        for key in ("tree", "tree_after"):
            entry["run"].pop(key)

    # A red run saved before trees were kept cannot show the tree unchanged, so the next fix runs.
    rehash(debug, 4, treeless)
    ok(debug, "--evidence", "The reproduction still fails", argv=FAIL)
    assert ok(debug, "--fix", "First attempt", "--req", "REQ-001", argv=CHECK)["entry"]["outcome"] == "failed"
    (debug.target / "checked").touch()
    (debug.target / "fixed").touch()
    ok(debug, "--evidence", "The reproduction passes", argv=FAIL)
    # Nor can such a reproduction show which tree it ran on, so it stands on any.
    rehash(debug, 7, treeless)
    (debug.target / "notes.txt").write_text("edited after the reproduction")
    fix = ok(debug, "--fix", "Apply the coupon once", "--req", "REQ-001", argv=CHECK)["entry"]
    assert fix["outcome"] == "passed" and fix["reproduction"] == "E4"


def test_repeated_failed_premise_blocks_a_third_fix_before_capture(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "Coupon is applied per line", "--cites", "E1")
    for attempt in ("deduplicate", "apply to total"):
        (debug.target / "attempt.txt").write_text(attempt)
        ok(debug, "--fix", attempt, "--req", "REQ-001", argv=FAIL)
    (debug.target / "attempt.txt").write_text("round earlier")
    assert "shared premise" in refused(debug, "--fix", "Change rounding", "--req", "REQ-001", argv=FAIL)
    assert distinguish(debug)["debug"]["probe_required"]  # the tree has already changed
    (debug.target / "attempt.txt").write_text("apply to total")
    ok(debug, "--evidence", "Still failing", "--about", "H1", "--verdict", "supports", argv=FAIL)
    ok(debug, "--evidence", "I think logging rules this out", "--about", "H1", "--verdict", "refutes")
    assert "shared premise" in refused(debug, "--fix", "Try something else", "--failed")
    assert not distinguish(debug)["debug"].get("probe_required")
    (debug.target / "attempt.txt").write_text("round earlier")
    view = ok(debug, "--fix", "Change rounding", "--req", "REQ-001", argv=FAIL)["debug"]
    assert view["failed_fixes"] == 3 and view["state"] == "escalate"


def test_refuting_an_alternative_cannot_answer_a_challenge_about_the_supported_cause(debug):
    investigated(debug)
    ok(debug, "--hypothesis", "A stale total is cached", "--falsifier", "Fresh cart still fails")
    ok(debug, "--evidence", "A fresh cart still fails", "--about", "H2", "--verdict", "refutes")
    ok(debug, "--cause", "Coupon applied twice", "--cites", "E1", "--cites", "E2")
    ok(debug, "--fix", "Deduplicate", "--failed")
    ok(debug, "--fix", "Apply once", "--failed")
    probe = [sys.executable, "-c", "print('cache empty')"]
    state = ok(debug, "--evidence", "Cache empty", "--about", "H2", "--verdict", "refutes", argv=probe)["debug"]
    assert state.get("probe_required")
    assert "shared premise" in refused(debug, "--fix", "Try again", "--failed")
    assert not distinguish(debug)["debug"].get("probe_required")


def test_ruling_out_the_previous_cause_does_not_make_it_a_shared_premise(debug):
    investigated(debug)
    ok(debug, "--cause", "Coupon applied twice", "--cites", "E1")
    ok(debug, "--fix", "Deduplicate", "--failed")
    distinguish(debug)  # E2 refutes H1
    ok(debug, "--hypothesis", "Tax rounding drops the amount", "--falsifier", "No tax still fails")
    ok(debug, "--evidence", "Only taxed carts fail", "--about", "H2", "--verdict", "supports")
    ok(debug, "--cause", "Tax rounding", "--cites", "E2", "--cites", "E3")
    view = ok(debug, "--fix", "Round at the end", "--failed")["debug"]
    assert view["failed_fixes"] == 2 and not view.get("probe_required")
    assert ok(debug, "--fix", "Change rounding", "--failed")["debug"]["state"] == "escalate"


def test_a_passing_check_cannot_hide_a_repeated_failure_of_the_reproduction(debug):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "Coupon is applied per line", "--cites", "E1")
    (debug.target / "attempt.txt").write_text("deduplicate")
    ok(debug, "--fix", "Deduplicate", "--req", "REQ-001", argv=FAIL)
    ok(debug, "--evidence", "A separate tax check fails", argv=CHECK)
    (debug.target / "checked").touch()
    ok(debug, "--evidence", "The reproduction is still red", argv=FAIL)
    second = ok(debug, "--fix", "Round after tax", "--req", "REQ-001", argv=CHECK)
    assert second["entry"]["run"]["outcome"] == "passed" and second["entry"]["outcome"] == "failed"
    assert second["debug"].get("probe_required")
    assert "shared premise" in refused(debug, "--fix", "Try again", "--failed")
    assert not distinguish(debug)["debug"].get("probe_required")


@pytest.mark.parametrize("change", ["cause", "check"])
def test_unrelated_attempts_need_no_premise_probe_but_still_count_towards_escalation(debug, change):
    make_plan(debug.planning)
    investigated(debug)
    ok(debug, "--cause", "Coupon is applied per line", "--cites", "E1")
    path = debug.target / "attempt.txt"
    path.write_text("deduplicate")
    ok(debug, "--fix", "Deduplicate", "--req", "REQ-001", argv=FAIL)
    if change == "cause":
        ok(debug, "--evidence", "Tax rounding discards the discounted price")
        ok(debug, "--cause", "Discounted total lost to rounding", "--cites", "E2")
        check = FAIL
    else:
        ok(debug, "--evidence", "A distinct tax check also fails", argv=CHECK)
        check = CHECK
    path.write_text("round after tax")
    if change == "check":
        ok(debug, "--evidence", "The reproduction is still red", argv=FAIL)
    view = ok(debug, "--fix", "Round after tax", "--req", "REQ-001", argv=check)["debug"]
    assert view["failed_fixes"] == 2 and not view.get("probe_required")
    assert "shared premise" not in view["next_action"]
    assert ok(debug, "--fix", "Change rounding", "--failed")["debug"]["state"] == "escalate"


def test_a_new_cause_unrelated_probe_or_setup_error_cannot_clear_the_challenge(debug):
    investigated(debug)
    ok(debug, "--cause", "Coupon is applied per line", "--cites", "E1")
    distinguish(debug)  # earlier evidence is not a response to the two failures
    ok(debug, "--fix", "Attempt one", "--failed")
    ok(debug, "--fix", "Attempt two", "--failed")
    ok(debug, "--hypothesis", "Tax rounding", "--falsifier", "Carts without tax also fail")
    ok(debug, "--cause", "It might be tax", "--cites", "E1")
    for hypothesis, probe in (("H2", [sys.executable, "-c", "print('no tax')"]),
                              ("H1", PASS), ("H1", [sys.executable, "absent.py"]),
                              ("H1", [sys.executable, "-c", "print('x' * 2800); print('1 coupon')"]),
                              ("H1", [sys.executable, "-c", "print('1 coupon'); import no_such_module_here"])):
        result = ok(debug, "--evidence", "Checking the premise", "--about", hypothesis, "--verdict", "supports",
                    argv=probe)
        assert result["debug"]["probe_required"]
    assert "shared premise" in refused(debug, "--fix", "Next attempt", "--failed")
    assert not distinguish(debug)["debug"].get("probe_required")


def test_rewording_a_linked_premise_or_handing_it_off_does_not_replace_the_probe(debug):
    investigated(debug)
    ok(debug, "--cause", "The coupon was applied twice", "--cites", "E1")
    ok(debug, "--fix", "Attempt one", "--failed")
    ok(debug, "--cause", "Duplicate discounts", "--cites", "E1")
    ok(debug, "--fix", "Attempt two", "--failed")
    view = ok(debug, "--escalation", "A stronger model picked up the case", "--route", "model")["debug"]
    assert view["probe_required"] and view["failed_fixes"] == 0
    assert "shared premise" in refused(debug, "--fix", "Third attempt", "--failed")
    distinguish(debug)
    assert ok(debug, "--fix", "Probe informed the next attempt", "--failed")["debug"]["failed_fixes"] == 1


def test_handoffs_reset_strikes_but_preserve_the_first_failed_premise(debug):
    investigated(debug)
    ok(debug, "--cause", "Coupon is applied twice", "--cites", "E1")
    ok(debug, "--fix", "Deduplicate", "--failed")
    ok(debug, "--escalation", "Change investigator", "--route", "model")
    view = ok(debug, "--fix", "Apply once", "--failed")["debug"]
    assert view["failed_fixes"] == 1
    assert "shared premise" in refused(debug, "--fix", "Try again", "--failed")
    distinguish(debug)
    assert ok(debug, "--fix", "New approach", "--failed")["debug"]["failed_fixes"] == 2
    ok(debug, "--escalation", "Check the design", "--route", "design")
    view = ok(debug, "--fix", "Another attempt", "--failed")["debug"]
    assert view["probe_required"]  # the earlier probe is stale for these two failures
    ok(debug, "--escalation", "The user narrowed the issue", "--route", "user")
    assert ok(debug, "--symptom", "Only guest checkout fails", argv=FAIL)["debug"]["cases"] == 2


def test_manual_failure_requires_a_probe_on_the_tree_that_failed(debug):
    investigated(debug)
    ok(debug, "--cause", "Coupon is applied twice", "--cites", "E1")
    ok(debug, "--fix", "Deduplicate", "--failed")
    ok(debug, "--fix", "Apply once", "--failed")
    checkout = debug.target / "checkout.py"
    checkout.write_text("changed_again = True")
    distinguish(debug)
    assert "shared premise" in refused(debug, "--fix", "Try again", "--failed")
    checkout.unlink()
    assert not distinguish(debug)["debug"].get("probe_required")
    checkout.write_text("changed_after_probe = True")
    assert ok(debug, "--fix", "Try again", "--failed")["debug"]["state"] == "escalate"


def test_manual_failures_use_the_reproduction_target_and_keep_legacy_entries_readable(debug, monkeypatch):
    investigated(debug)
    ok(debug, "--cause", "Coupon is applied twice", "--cites", "E1")
    other = debug.target / "other"
    other.mkdir()
    assert "reproduction's target" in refused(debug, "--target-dir", str(other), "--fix", "Wrong tree", "--failed")
    unobservable(debug, monkeypatch)
    assert "Cannot observe the failed tree" in refused(debug, "--fix", "No tree", "--failed")
    monkeypatch.undo()
    expected = debug.forge.debugging._tree(debug.planning, debug.target)["tree"]
    for number in range(2):
        code, result = debug.run("debug-record", "--planning-dir", str(debug.planning),
                                 "--fix", f"Attempt {number}", "--failed")
        assert code == 0 and result["entry"]["failed_tree"] == expected
        assert "run" not in result["entry"]
        rehash(debug, 4 + number, lambda item: item.pop("failed_tree"))  # older manual failure
    assert debug.status()["debug"]["probe_required"]
    assert not distinguish(debug)["debug"].get("probe_required")
