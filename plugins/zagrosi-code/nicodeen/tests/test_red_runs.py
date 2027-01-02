"""A section's green reruns a captured red on a changed tree, or its record carries a waiver."""

import json
import shlex
import sys
from datetime import datetime, timedelta

import pytest

from forge_test_helpers import CAPTURE_FIRST, DETACHED_POSIX_ONLY, ROOT
from runtime_support import load_runtime
from test_compact_plan import SECTION
from test_project_commands import BOUND_BY_PERMISSIONS, cut_short, empty, save_as_utf_16, unreadable
from test_verification_receipts import passing_plan

# The check's verdict is the exit code written in verdict.txt, so a test sets red and green by editing the tree.
CHECK = [sys.executable, "check.py"]
OTHER = [sys.executable, "check.py", "--other"]
STATE = "implementation/zagrosi_implement_state.json"


@pytest.fixture
def ws(tmp_path):
    forge = load_runtime(ROOT / "scripts/zagrosi_skills.py")
    planning = passing_plan(tmp_path / "plan")
    target = tmp_path / "repo"
    target.mkdir()
    (target / "check.py").write_text("import pathlib, sys\nsys.exit(int(pathlib.Path('verdict.txt').read_text()))\n")
    (target / "verdict.txt").write_text("1")
    return forge, planning, target


def call(ws, capsys, *args):
    code = ws[0].entrypoint.main([str(arg) for arg in args])
    return code, json.loads(capsys.readouterr().out)


def verify(ws, capsys, argv=CHECK):
    _, planning, target = ws
    return call(ws, capsys, "implement-verify", "--planning-dir", planning, "--target-dir", target, "--section", SECTION,
                "--", *argv)


def record(ws, capsys, *extra, receipt=True):
    """Record with the current receipt, the receipt at another path, or a manual result when receipt is False."""
    _, planning, target = ws
    if receipt is True:
        receipt = planning / "implementation/verification" / f"{SECTION}.json"
    evidence = (["--verification-receipt", receipt] if receipt else
                ["--verification-source", "attestation", "--verification-outcome", "passed", "--verification", "Checked by hand"])
    return call(ws, capsys, "implement-record-section", "--sections-dir", planning / "sections", "--target-dir", target,
                "--section", SECTION, "--review-status", "pass", "--flight", "off", *evidence, *extra)


def verdict(ws, value):
    (ws[2] / "verdict.txt").write_text(str(value))


def red_then_green(ws, capsys, argv=CHECK):
    assert verify(ws, capsys, argv)[1]["outcome"] == "failed"
    verdict(ws, 0)
    code, result = verify(ws, capsys, argv)
    assert code == 0, result


def completed(ws):
    return ws[0].state.completed_sections(ws[1])


def hashes(ws, monkeypatch):
    """The calls that hash the source tree from now on."""
    snapshot, calls = ws[0].mutable_inputs.verification_snapshot, []
    monkeypatch.setattr(ws[0].mutable_inputs, "verification_snapshot",
                        lambda *args, **kwargs: calls.append(args) or snapshot(*args, **kwargs))
    return calls


def test_green_rerunning_a_red_on_a_changed_tree_records_it(ws, capsys):
    red = verify(ws, capsys)[1]
    receipt = json.loads((ws[1] / "implementation/verification" / f"{SECTION}.json").read_text())
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys)
    assert code == 0, result
    assert result["record"]["red_run"] == {"command": CHECK, "exit_code": 1, "finished_at": receipt["finished_at"],
                                           "source_digest": receipt["snapshot"]["source_digest"]}
    assert red["outcome"] == "failed" and "red_waiver" not in result["record"]
    assert SECTION in completed(ws)


def test_green_without_a_red_is_refused_with_the_way_to_pass(ws, capsys):
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys)
    assert code == 1 and result["error_code"] == "missing-red-run"
    assert "implement-verify" in result["error"] and "--red-waiver" in result["error"]
    assert "checkout --no-overlay '<commit>' -- '<source file>'" in result["error"]  # For a change already committed.
    assert SECTION not in completed(ws)


@pytest.mark.parametrize("theirs, waiver, code, reason", [
    (1, [], "missing-red-run", "does not count: it was captured in another plan folder"),
    (0, ["--red-waiver", "refactor", "Same labels, new parser"], "invalid-red-waiver", "needs coverage"),
], ids=["failing run", "passing baseline"])
@pytest.mark.parametrize("named", [True, False], ids=["their folder", "no folder"])
def test_a_receipt_copied_from_another_checkout_proves_nothing(ws, capsys, tmp_path, theirs, waiver, code, reason, named):
    """A run counts only in the plan folder that captured it."""
    peer = (ws[0], passing_plan(tmp_path / "peer"), ws[2])
    verdict(ws, theirs)
    (ws[2] / "notes.txt").write_text("before the change\n")
    assert verify(peer, capsys)[1]["outcome"] == ("failed" if theirs else "passed")
    receipt = json.loads(current_receipt(peer).read_text())
    if not named:
        del receipt["snapshot"]["planning_dir"]
    copied = ws[1] / "implementation/verification/history" / SECTION / "copied.json"
    copied.parent.mkdir(parents=True)
    copied.write_text(json.dumps(receipt))
    verdict(ws, 0)
    (ws[2] / "notes.txt").write_text("after it\n")
    assert verify(ws, capsys)[0] == 0
    status, result = record(ws, capsys, *waiver)
    assert status == 1 and result["error_code"] == code and reason in result["error"], result


def test_a_red_counts_whatever_letter_case_named_its_plan_folder(ws, capsys):
    """macOS keeps the letter case a command was given."""
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    red = json.loads(current_receipt(ws).read_text())
    red["snapshot"]["planning_dir"] = red["snapshot"]["planning_dir"].swapcase()
    current_receipt(ws).write_text(json.dumps(red))
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    assert record(ws, capsys)[0] == 0


def test_the_refusal_sets_source_aside_but_never_a_test(ws, capsys):
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    error = record(ws, capsys, "--file", "src/a b.py", "--file", "tests/test_a.py", "--test-file", "tests/test_a.py")[1]["error"]
    assert f"git -C {shlex.quote(str(ws[2]))} --literal-pathspecs checkout --no-overlay '<commit>' -- 'src/a b.py'," in error


def test_a_copied_failing_run_leaves_the_entry_asking_for_one(ws, capsys, tmp_path):
    peer = (ws[0], passing_plan(tmp_path / "peer"), ws[2])
    assert verify(peer, capsys)[1]["outcome"] == "failed"
    current_receipt(ws).parent.mkdir(parents=True)
    current_receipt(ws).write_bytes(current_receipt(peer).read_bytes())
    assert entry(ws, capsys)["next_action"] == f"implement {SECTION}: {CAPTURE_FIRST}"


def test_green_of_another_check_names_the_red_to_rerun(ws, capsys):
    assert verify(ws, capsys, OTHER)[1]["outcome"] == "failed"
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys)
    assert code == 1 and result["error_code"] == "missing-red-run"
    assert shlex.join(OTHER) in result["error"]


def test_a_red_after_the_cited_green_does_not_count(ws, capsys):
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    verdict(ws, 1)
    assert verify(ws, capsys)[1]["outcome"] == "failed"  # Archives the green.
    verdict(ws, 0)
    [green] = (ws[1] / "implementation/verification/history" / SECTION).glob("*.json")
    code, result = record(ws, capsys, receipt=green)
    assert code == 1 and result["error_code"] == "missing-red-run", result


@pytest.mark.parametrize("exit_code", [125, 126, 127, 130])
def test_exits_without_a_verdict_are_no_red_run(ws, capsys, exit_code):
    verdict(ws, exit_code)
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys)
    assert code == 1 and result["error_code"] == "missing-red-run"
    assert f"exit {exit_code}" in result["error"]


@pytest.mark.parametrize("field,problem", [("command", "the receipt is incomplete"),
                                           ("started_at", "the receipt is incomplete"),
                                           ("finished_at", "the receipt is incomplete"),
                                           ("version", "only a captured run can fail first")])
def test_a_failing_receipt_missing_a_field_is_no_red_run(ws, capsys, field, problem):
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    red = json.loads((ws[1] / "implementation/verification" / f"{SECTION}.json").read_text())
    assert ws[0].red_runs.red_problem(red) is None
    del red[field]
    assert ws[0].red_runs.red_problem(red) == problem


def test_a_failing_run_that_rewrites_its_inputs_is_no_red(ws, capsys):
    (ws[2] / "check.py").write_text("import pathlib, sys\npathlib.Path('generated.txt').write_text('x')\n"
                                    "sys.exit(int(pathlib.Path('verdict.txt').read_text()))\n")
    code, red = verify(ws, capsys)
    assert code == 1 and red["outcome"] == "failed" and red["changed_components"] == ["source"]
    assert red["error"].startswith("Inputs changed while the check ran (source)")
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys)
    assert code == 1 and result["error_code"] == "missing-red-run" and "Inputs changed while" in result["error"]


def entry(ws, capsys):
    code, payload = call(ws, capsys, "next-section", "--planning-dir", ws[1], "--target-dir", ws[2], "--full-output")
    assert code == 0, payload
    return payload


def test_section_entry_reruns_the_current_red_and_offers_the_waiver(ws, capsys):
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    payload = entry(ws, capsys)
    assert payload["commands"]["verify_section"][-len(CHECK):] == CHECK
    assert "--red-waiver" in payload["record_options"]
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    assert entry(ws, capsys)["commands"]["verify_section"][-2:] == ["<command>", "<argument>"]


def test_agent_entries_say_to_capture_the_check_failing_first(ws, capsys, monkeypatch):
    monkeypatch.setenv("CLAUDECODE", "1")

    def action():
        code, payload = call(ws, capsys, "next-section", "--planning-dir", ws[1], "--target-dir", ws[2])
        assert code == 0 and "record_options" not in payload, payload  # The compact view agents get.
        return payload["next_action"]

    assert action() == f"implement {SECTION}: {CAPTURE_FIRST}"
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    assert action() == f"implement {SECTION} until its captured red check passes"
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0  # The green archives its red, which recording still pairs.
    assert action() == f"review {SECTION}, then record it: its green reruns its captured red run"
    assert record(ws, capsys)[0] == 0
    assert ws[0].state.load_implementation_state(ws[1])["completed_sections"][SECTION]["red_run"]["command"] == CHECK


def test_a_started_section_says_to_capture_its_check_failing_first(ws, capsys):
    code, result = call(ws, capsys, "implement-progress", "--planning-dir", ws[1], "--section", SECTION,
                        "--stage", "started")
    assert code == 0, result
    code, payload = call(ws, capsys, "next-section", "--planning-dir", ws[1], "--full-output")
    assert code == 0, payload
    assert payload["next_action"] == f"implement {SECTION}: {CAPTURE_FIRST}"


def test_a_started_section_reads_its_green_against_the_given_target(ws, capsys):
    """Saved progress leads to the same pairing as a fresh entry: the green is checked against --target-dir."""
    code, result = call(ws, capsys, "implement-progress", "--planning-dir", ws[1], "--section", SECTION,
                        "--stage", "started")
    assert code == 0, result
    red_then_green(ws, capsys)
    assert entry(ws, capsys)["next_action"] == f"review {SECTION}, then record it: its green reruns its captured red run"


def test_only_the_scope_hook_leaves_the_source_tree_unhashed(ws, capsys, monkeypatch):
    """The scope line shows no next action, so that hook skips the green's freshness check, which status and the
    compact brief keep."""
    red_then_green(ws, capsys)
    implementation = ws[1] / "implementation"
    (implementation / "zagrosi_implement_config.json").write_text(json.dumps({"target_dir": str(ws[2])}))
    (implementation / "zagrosi_implement_state.json").write_text(json.dumps({"completed_sections": {}}))
    calls = hashes(ws, monkeypatch)
    answer = ws[0].context_hooks.answer("scope", {"hook_event_name": "UserPromptSubmit"}, ws[1])
    assert answer["hookSpecificOutput"]["additionalContext"].startswith(f"nicodeen scope: {SECTION} owns"), answer
    assert calls == []
    assert ws[0].status.status_payload(str(ws[1]))["next_action"] == (
        f"review {SECTION}, then record it: its green reruns its captured red run")
    assert calls
    (ws[2] / "check.py").write_text((ws[2] / "check.py").read_text() + "# reviewed\n")
    answer = ws[0].context_hooks.answer("compact", {"hook_event_name": "SessionStart", "source": "compact"}, ws[1])
    assert f"- Next action: rerun {SECTION}'s passing check" in answer["hookSpecificOutput"]["additionalContext"], answer


def test_a_green_without_its_start_time_pairs_with_no_red(ws, capsys):
    red_then_green(ws, capsys)
    assert ws[0].red_runs.green_pairing(ws[1], SECTION, ws[2]) == "paired"
    path = ws[1] / "implementation/verification" / f"{SECTION}.json"
    green = json.loads(path.read_text())
    del green["started_at"]
    path.write_text(json.dumps(green))
    assert ws[0].red_runs.green_pairing(ws[1], SECTION, ws[2]) is None


def test_a_green_reads_stale_once_its_tree_changes(ws, capsys):
    red_then_green(ws, capsys)
    assert ws[0].red_runs.green_pairing(ws[1], SECTION, ws[2]) == "paired"
    (ws[2] / "check.py").write_text((ws[2] / "check.py").read_text() + "# reviewed\n")
    assert ws[0].red_runs.green_pairing(ws[1], SECTION, ws[2]) == "stale"


def test_a_journey_red_is_rerun_as_that_journey(ws, capsys):
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    path = ws[1] / "implementation/verification" / f"{SECTION}.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "journey": "return"}))
    assert entry(ws, capsys)["commands"]["verify_section"][-len(CHECK) - 3:] == ["--journey", "return", "--", *CHECK]
    verdict(ws, 0)
    assert verify(ws, capsys, OTHER)[0] == 0
    code, result = record(ws, capsys)
    assert code == 1 and result["error_code"] == "missing-red-run", result
    assert f"--section {SECTION} --journey return -- {shlex.join(CHECK)}," in result["error"], result


@pytest.mark.parametrize("receipt", [pytest.param("[" * 100_000, id="too-deep"), "{", "[]", "null", "directory",
                                     "exit 127"])
def test_entries_without_a_readable_red_keep_placeholders(ws, capsys, receipt):
    path = ws[1] / "implementation/verification" / f"{SECTION}.json"
    if receipt == "exit 127":
        verdict(ws, 127)
        assert verify(ws, capsys)[1]["outcome"] == "failed"
    else:
        path.parent.mkdir(parents=True)
        path.mkdir() if receipt == "directory" else path.write_text(receipt)
    commands = ws[0].actions.implementation_commands(ws[1], SECTION, target_dir=ws[2])["commands"]
    assert commands["verify_section"][-3:] == ["--", "<command>", "<argument>"]


def test_manual_green_pairs_with_a_red_on_another_tree_only(ws, capsys):
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    code, result = record(ws, capsys, receipt=False)  # A manual green was checked on the current tree.
    assert code == 1 and result["error_code"] == "unchanged-since-red", result
    verdict(ws, 0)
    code, result = record(ws, capsys, receipt=False)
    assert code == 0, result
    assert result["record"]["red_run"]["command"] == CHECK


def current_receipt(ws):
    return ws[1] / "implementation/verification" / f"{SECTION}.json"


def inspect(ws, capsys):
    """Save an inspection as the section's receipt; manual results keep whole seconds."""
    code, result = call(ws, capsys, "implement-verify", "--planning-dir", ws[1], "--target-dir", ws[2], "--section",
                        SECTION, "--source", "inspection", "--outcome", "passed", "--evidence", "Read the change")
    assert code == 0, result


def archived(ws, source):
    """The one archived receipt with this source."""
    [path] = [path for path in (ws[1] / "implementation/verification/history" / SECTION).glob("*.json")
              if json.loads(path.read_text())["source"] == source]
    return path


def retime(path, **times):
    path.write_text(json.dumps({**json.loads(path.read_text()), **{key: time.isoformat() for key, time in times.items()}}))


def later_failure(ws, capsys, tree):
    """Capture the check failing after the inspection, on another tree or the inspected one, then restore that tree.
    The inspection moves back 5 s and the captured runs that ended by its second 10 s, so the failure ends seconds
    after the inspection yet before the recording."""
    if tree == "another":
        (ws[2] / "notes.txt").write_text("edited\n")
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    (ws[2] / "notes.txt").write_text("inspected\n")
    inspection = archived(ws, "inspection")
    second = datetime.fromisoformat(json.loads(inspection.read_text())["completed_at"])
    for path in (ws[1] / "implementation/verification/history" / SECTION).glob("*.json"):
        data = json.loads(path.read_text())
        if data["source"] == "captured" and datetime.fromisoformat(data["finished_at"]).replace(microsecond=0) <= second:
            retime(path, **{key: datetime.fromisoformat(data[key]) - timedelta(seconds=10)
                            for key in ("started_at", "finished_at")})
    retime(inspection, completed_at=second - timedelta(seconds=5))


@pytest.mark.parametrize("tree", ["another", "inspected"])
def test_an_archived_inspection_pairs_with_the_red_before_it(ws, capsys, tmp_path, tree):
    """A failure captured after the inspection neither stands as its red run nor blocks it as unchanged."""
    outside = tmp_path / "outside.txt"  # The check fails on the inspected tree too.
    outside.write_text("1")
    (ws[2] / "check.py").write_text(f"import pathlib, sys\nsys.exit(int(pathlib.Path({str(outside)!r}).read_text()))\n")
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    (ws[2] / "notes.txt").write_text("inspected\n")
    inspect(ws, capsys)
    later_failure(ws, capsys, tree)
    code, result = record(ws, capsys, receipt=archived(ws, "inspection"))
    assert code == 0, result
    assert result["record"]["red_run"]["finished_at"] == json.loads(archived(ws, "captured").read_text())["finished_at"]


def test_a_red_ending_in_the_second_an_inspection_records_precedes_it(ws, capsys):
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    verdict(ws, 0)
    inspect(ws, capsys)
    second = datetime.fromisoformat(json.loads(current_receipt(ws).read_text())["completed_at"])
    retime(archived(ws, "captured"), started_at=second + timedelta(seconds=0.2), finished_at=second + timedelta(seconds=0.7))
    code, result = record(ws, capsys)
    assert code == 0, result
    assert result["record"]["red_run"]["finished_at"] == (second + timedelta(seconds=0.7)).isoformat()


def test_an_inspection_with_only_a_later_failure_has_no_red_run(ws, capsys):
    (ws[2] / "notes.txt").write_text("inspected\n")
    verdict(ws, 0)
    inspect(ws, capsys)
    verdict(ws, 1)
    later_failure(ws, capsys, "inspected")
    verdict(ws, 0)
    code, result = record(ws, capsys, receipt=archived(ws, "inspection"))
    assert code == 1 and result["error_code"] == "missing-red-run", result


def test_a_typed_manual_green_pairs_with_the_red_before_its_record(ws, capsys):
    """A red timed after the recording, as a clock stepping back leaves it, never stands as the record's red run, nor
    blocks the green as unchanged when it failed on the green's own tree."""
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    red = json.loads(current_receipt(ws).read_text())
    (ws[2] / "notes.txt").write_text("edited\n")
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    failure = json.loads(current_receipt(ws).read_text())
    retime(current_receipt(ws), **{key: datetime.fromisoformat(failure[key]) + timedelta(seconds=60)
                                   for key in ("started_at", "finished_at")})
    code, result = record(ws, capsys, receipt=False)  # Typed on the tree the later red failed on.
    assert code == 0, result
    assert result["record"]["red_run"]["finished_at"] == red["finished_at"]


def test_a_check_passing_on_its_red_tree_is_refused_even_with_a_waiver(ws, capsys, tmp_path, monkeypatch):
    outside = tmp_path / "outside.txt"
    outside.write_text("1")
    (ws[2] / "check.py").write_text(f"import pathlib, sys\nsys.exit(int(pathlib.Path({str(outside)!r}).read_text()))\n")
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    outside.write_text("0")
    assert verify(ws, capsys)[0] == 0
    # The entry agents get asks for what lifts it, never the waiver recording refuses.
    with monkeypatch.context() as agent:
        agent.setenv("CLAUDECODE", "1")
        code, payload = call(ws, capsys, "next-section", "--planning-dir", ws[1], "--target-dir", ws[2])
    assert code == 0 and payload["next_action"] == (
        f"make {SECTION}'s change, or make its check independent of outside state, then rerun it: its check failed "
        "on this same source tree, and no --red-waiver excuses that"), payload
    for extra in ([], ["--red-waiver", "config", "Settings only"]):
        code, result = record(ws, capsys, *extra)
        assert code == 1 and result["error_code"] == "unchanged-since-red", result
        assert "--red-waiver" in result["error"] and f"{SECTION} -- {shlex.join(CHECK)} and" in result["error"]
        assert "Only a changed source tree lifts this" in result["error"], result
    (ws[2] / "notes.txt").write_text("changed\n")
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys)
    assert code == 0 and result["record"]["red_run"]["exit_code"] == 1


@pytest.mark.parametrize("closed", [False, pytest.param(True, marks=BOUND_BY_PERMISSIONS)])
def test_recording_stops_at_an_archived_receipt_it_cannot_read(ws, capsys, tmp_path, closed):
    """It may be the red run on this same tree, which no waiver excuses."""
    outside = tmp_path / "outside.txt"
    outside.write_text("1")
    (ws[2] / "check.py").write_text(f"import pathlib, sys\nsys.exit(int(pathlib.Path({str(outside)!r}).read_text()))\n")
    assert verify(ws, capsys)[1]["outcome"] == "failed"
    outside.write_text("0")
    assert verify(ws, capsys)[0] == 0
    red = archived(ws, "captured")
    if not closed:
        red.write_text(red.read_text()[:-2])
    with unreadable(*[red.parent] * closed):
        code, result = record(ws, capsys, "--red-waiver", "config", "Settings only")
        commands = ws[0].actions.implementation_commands(ws[1], SECTION, target_dir=ws[2])["commands"]
    assert code == 1 and str(red.parent if closed else red) in result["error"].replace("\\\\", "\\"), result
    assert commands["verify_section"][-3:] == ["--", "<command>", "<argument>"]  # Guidance goes on without it.


@pytest.mark.parametrize("damage", [cut_short, empty, save_as_utf_16, lambda path: path.write_text("[]")],
                         ids=["cut-short", "empty", "utf-16", "list"])
def test_a_receipt_damaged_before_a_rerun_archived_it_proves_nothing(ws, capsys, damage):
    """The archive keeps it under the hash of the bytes it held then, so no repair can restore it: recording goes on
    as it would without it."""
    red_then_green(ws, capsys)
    damage(current_receipt(ws))
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys)
    assert code == 0 and result["record"]["red_run"]["exit_code"] == 1, result


def test_docs_waiver_covers_prose_files_only(ws, capsys):
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys, "--red-waiver", "docs", "README wording only", "--file", "README.md",
                          "--file", "docs/guide.rst")
    assert code == 0, result
    assert result["record"]["red_waiver"] == {"kind": "docs", "reason": "README wording only"}
    code, result = record(ws, capsys, "--red-waiver", "docs", "Mostly docs", "--file", "README.md", "--file", "check.py")
    assert code == 1 and result["error_code"] == "invalid-red-waiver" and "check.py" in result["error"]
    assert result["error"].startswith("Cannot record --red-waiver: ")
    code, result = record(ws, capsys, "--red-waiver", "docs", "No files named")
    assert code == 1 and result["error_code"] == "invalid-red-waiver" and "--red-waiver" in result["error"]
    code, result = record(ws, capsys, "--red-waiver", "docs", "Wording only", "--file", "tests/README.md")
    assert code == 1 and "an inspection green and --red-waiver manual" in result["error"], result


# Names with backslashes, such as repo\requirements.txt, pin that either separator splits folders; every name here is
# relative on each platform, so the waiver rule alone decides it.
@pytest.mark.parametrize("path,prose", [("README", True), ("docs/README", True), ("requirements.txt", False),
                                        ("requirements-dev.txt", False), ("requirements/base.txt", False),
                                        ("constraints.txt", False), ("CMakeLists.txt", False), ("notes.txt", True),
                                        ("dev-requirements.txt", False), ("test-requirements.txt", False),
                                        ("requirements/dev/base.txt", False), ("src\\CMakeLists.txt", False),
                                        ("repo\\requirements.txt", False), ("docs\\notes.txt", True),
                                        ("docs\\README", True), ("requirements.d/base.txt", False),
                                        ("requirements-dev/base.txt", False), ("meson_options.txt", False),
                                        ("runtime.txt", False), ("tests/golden/out.txt", False),
                                        ("tests\\golden\\out.txt", False), ("docs/spec.md", True),
                                        ("specs/overview.md", True), ("docs/test-plan.md", True),
                                        ("testdata/golden.txt", False), ("web/__snapshots__/page.txt", False),
                                        ("Fixtures/expected.txt", False), ("test-docs/guide.md", False),
                                        ("src/MyLib.Tests/Parser.verified.txt", False), ("spec/support/out.txt", False),
                                        ("test-data/out.txt", False), ("src/testFixtures/resources/x.txt", False),
                                        ("test/out.txt", False), ("test_data/x.txt", False), ("__fixtures__/a.txt", False),
                                        ("__tests__/a.md", False), ("__mocks__/api.md", False),
                                        ("unittests/notes.txt", False), ("pkg/testing/golden.txt", False),
                                        ("latest/notes.md", True), ("contest/rules.md", True), ("api-spec/README.md", True),
                                        ("docs/specs/overview.md", True), ("gcc/testsuite/data/out.txt", False),
                                        ("testcases/out.txt", False), ("cypress/e2e/out.txt", False),
                                        ("integrationtests/out.txt", False), ("goldens/out.txt", False),
                                        ("docs/topics/testing/overview.txt", False), ("attestations/notes.md", True),
                                        ("e2e-guide/README.md", True), ("unittest/notes.txt", False),
                                        ("integrationtest/out.txt", False), ("smoketest/out.txt", False),
                                        ("docs/latest/guide.md", True)])
def test_docs_waiver_reads_prose_by_name(ws, capsys, path, prose):
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys, "--red-waiver", "docs", "Wording only", "--file", path)
    assert (code, result.get("error_code")) == ((0, None) if prose else (1, "invalid-red-waiver")), result


def test_docs_waiver_folders_count_from_the_checkout(ws, capsys):
    """The folder pytest names after this test would hold test data inside the checkout, yet above it prose stays
    prose: the waiver reads names from the checkout, and recording refuses an absolute one."""
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    assert not ws[0].red_runs._docs(f"{ws[2].parent.name}/docs/spec.md")
    code, result = record(ws, capsys, "--red-waiver", "docs", "Wording only", "--file", ws[2] / "docs" / "spec.md")
    assert code == 1 and "must stay within the target directory" in result["error"], result
    code, result = record(ws, capsys, "--red-waiver", "docs", "Wording only", "--file", "docs/spec.md")
    assert code == 0, result


def test_a_green_that_inputs_outran_says_to_rerun_it(ws, capsys, monkeypatch):
    """A review fix after the green stales it, so guidance reruns the check before review and record."""
    red_then_green(ws, capsys)
    (ws[2] / "check.py").write_text((ws[2] / "check.py").read_text() + "# reviewed\n")
    monkeypatch.setenv("CLAUDECODE", "1")
    code, payload = call(ws, capsys, "next-section", "--planning-dir", ws[1], "--target-dir", ws[2])
    assert code == 0 and payload["next_action"] == (
        f"rerun {SECTION}'s passing check on the current source and contract, then review and record it"), payload


def test_a_stale_green_without_a_red_says_to_capture_the_red_first(ws, capsys, monkeypatch):
    """Rerunning a green that no red run precedes cannot make it recordable, so guidance asks for the red first."""
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    (ws[2] / "check.py").write_text((ws[2] / "check.py").read_text() + "# reviewed\n")
    monkeypatch.setenv("CLAUDECODE", "1")
    code, payload = call(ws, capsys, "next-section", "--planning-dir", ws[1], "--target-dir", ws[2])
    assert code == 0 and payload["next_action"] == (
        f"implement {SECTION}: {CAPTURE_FIRST}"), payload


@pytest.mark.parametrize("waiver", [("refactor", "Rename only"), ("manual", "Checked by hand"), ("config", "TBD"),
                                    ("config", "  "), ("config", "N/A."), ("config", "(none)"), ("config", "-"),
                                    ("config", "\u2014"), ("config", "TBD\u2026"), ("config", "N/A \u2014"),
                                    ("config", "\u2014 none \u2014"), ("other", "Some reason")])
def test_waivers_that_cannot_stand_are_refused(ws, capsys, waiver):
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys, "--red-waiver", *waiver)
    assert code == 1 and result["error_code"] == "invalid-red-waiver", result
    assert result["error"].startswith("Cannot record --red-waiver: "), result
    assert SECTION not in completed(ws)


def record_refactor_with_a_baseline(ws, capsys):
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    (ws[2] / "check.py").write_text((ws[2] / "check.py").read_text() + "# restructured\n")
    assert verify(ws, capsys)[0] == 0
    return record(ws, capsys, "--red-waiver", "refactor", "Same behavior, new structure")


def test_refactor_waiver_with_a_baseline_names_it(ws, capsys):
    code, result = record_refactor_with_a_baseline(ws, capsys)
    assert code == 0, result
    assert result["record"]["red_waiver"] == {"kind": "refactor", "reason": "Same behavior, new structure",
                                              "coverage": "baseline"}


def test_refactor_waiver_with_declared_probes_names_the_differential_check(ws, capsys, monkeypatch):
    (ws[1] / "differential-probes.json").write_text("{}")  # Its validation is the differential check's own test.
    monkeypatch.setattr(ws[0].differential, "load_probes", lambda planning: ({}, "0" * 64))
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    code, result = record(ws, capsys, "--red-waiver", "refactor", "Same behavior, new structure")
    assert code == 0, result
    assert result["record"]["red_waiver"]["coverage"] == "differential"


def test_a_failing_run_before_the_change_is_no_refactor_baseline(ws, capsys):
    red_then_green(ws, capsys)
    code, result = record(ws, capsys, "--red-waiver", "refactor", "Same behavior, new structure")
    assert code == 1 and result["error_code"] == "invalid-red-waiver" and "needs coverage" in result["error"], result


def test_manual_waiver_needs_a_manual_green(ws, capsys):
    code, result = record(ws, capsys, "--red-waiver", "manual", "Visual check only", receipt=False)
    assert code == 0, result
    assert result["record"]["red_waiver"] == {"kind": "manual", "reason": "Visual check only"}


def test_a_typed_manual_green_with_no_red_leaves_the_source_tree_unhashed(ws, capsys, monkeypatch):
    """Recording holds the plan's state lock, and only a paired red run needs the tree a typed manual green checked,
    so with none recording never hashes the target."""
    calls = hashes(ws, monkeypatch)
    code, result = record(ws, capsys, "--red-waiver", "manual", "Visual check only", receipt=False)
    assert code == 0 and result["record"]["red_waiver"]["kind"] == "manual", result
    assert calls == []


def edit_record(ws, change):
    path = ws[1] / STATE
    state = json.loads(path.read_text())
    change(state["completed_sections"][SECTION])
    path.write_text(json.dumps(state))


def stored_findings(ws):
    """Completion findings for the section's stored record."""
    saved = json.loads((ws[1] / STATE).read_text())["completed_sections"][SECTION]
    return ws[0].state.completion_evidence_findings(ws[1], SECTION, saved)


def refused(ws, words):
    """Completion refuses the stored record with one finding that says `words`."""
    assert SECTION not in completed(ws)
    assert [(finding.code, words in finding.message) for finding in stored_findings(ws)] == [
        ("invalid-red-evidence", True)]


def record_a_waiver(ws, capsys, *waiver):
    """Record the section's passing check with `--red-waiver` and the given kind, reason and options."""
    verdict(ws, 0)
    assert verify(ws, capsys)[0] == 0
    assert record(ws, capsys, "--red-waiver", *waiver)[0] == 0


@pytest.mark.parametrize("field", ["files_changed", "test_files"])
@pytest.mark.parametrize("files", [[None], 3, "README.md", ["README.md", 4]])
def test_a_stored_docs_waiver_with_malformed_file_lists_is_a_finding(ws, capsys, field, files):
    record_a_waiver(ws, capsys, "docs", "README wording only", "--file", "README.md")
    edit_record(ws, lambda saved: saved.update({field: files}))
    findings = stored_findings(ws)
    assert [finding.code for finding in findings] == ["invalid-red-evidence"], findings
    assert findings[0].message.count("again") == 1, findings  # One way to repair it, said once.
    assert SECTION not in completed(ws)


@pytest.mark.parametrize("field,value", [("command", []), ("exit_code", 127), ("source_digest", "f" * 63),
                                         ("finished_at", "yesterday")])
def test_a_malformed_stored_red_run_is_a_finding(ws, capsys, field, value):
    red_then_green(ws, capsys)
    assert record(ws, capsys)[0] == 0
    edit_record(ws, lambda saved: saved["red_run"].update({field: value}))
    refused(ws, "its red run is malformed")


@pytest.mark.parametrize("coverage", [None, "hope"])
def test_a_stored_refactor_waiver_names_its_coverage(ws, capsys, coverage):
    assert record_refactor_with_a_baseline(ws, capsys)[0] == 0
    edit_record(ws, lambda saved: saved["red_waiver"].update(coverage=coverage))
    refused(ws, "names its coverage, baseline or differential")


def test_a_stored_waiver_holds_only_the_keys_of_its_kind(ws, capsys):
    record_a_waiver(ws, capsys, "config", "Settings only")
    edit_record(ws, lambda saved: saved["red_waiver"].update(coverage="baseline"))  # Only a refactor names coverage.
    refused(ws, "a config waiver holds only kind, reason")


def test_stored_proofs_are_checked_and_records_without_one_predate_the_gate(ws, capsys):
    record_a_waiver(ws, capsys, "config", "Settings only")
    edit_record(ws, lambda saved: saved["red_waiver"].update(kind="bogus"))
    refused(ws, SECTION)
    edit_record(ws, lambda saved: saved.pop("red_waiver"))
    assert SECTION in completed(ws)


@DETACHED_POSIX_ONLY
def test_detached_records_refuse_a_waiver(ws, capsys, tmp_path):
    code, result = call(ws, capsys, "implement-record-section", "--sections-dir", ws[1] / "sections",
                        "--implementation-root", tmp_path / "detached", "--section", SECTION, "--commit", "abc123",
                        "--flight", "off", "--red-waiver", "config", "Settings only")
    assert (code, result["success"], result["error_code"]) == (1, False, "invalid-red-waiver"), result
    assert "--red-waiver" in result["error"]
    assert not (tmp_path / "detached").exists()
