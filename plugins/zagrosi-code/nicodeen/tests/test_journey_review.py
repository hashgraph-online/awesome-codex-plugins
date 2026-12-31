"""Checked journey observations and product direction in reviewer handoffs."""
import json
import sys

import pytest

from forge_test_helpers import seed_red
from test_acceptance_journeys import capture, case, declare
from test_verification_receipts import SECTION, invoke, record_args, verify_args, workspace


def packet(workspace, capsys):
    code, result = invoke(workspace, capsys, *verify_args(workspace, "--", sys.executable, "-c", "pass"))
    assert code == 0, result
    code, result = invoke(workspace, capsys, "review-packet", "--planning-dir", str(workspace[1]),
                          "--target-dir", str(workspace[2]))
    assert code == 0, result
    return (workspace[1] / "implementation/code_review/review-packet.md").read_text(encoding="utf-8")


def test_packet_joins_journey_results_with_replay_and_failure_cause(workspace, capsys):
    driver = workspace[2] / "driver.py"
    driver.write_text('''import sys
print("private incidental log")
if sys.argv[1] == "test_return":
    print('NICODEEN_OBSERVATION {"journey":"return","observed":"Invoice was returned once"}')
else:
    print('NICODEEN_OBSERVATION {"journey":"reopen","observed":"Invoice remained locked","cause":"product"}')
    raise SystemExit(1)
''')
    cases = [case(name, action=f"Click {name}", expected=f"Can {name} the invoice",
                  argv=[sys.executable, "driver.py", f"test_{name}"]) for name in ("return", "reopen")]
    declare(workspace, cases)
    for code, row in enumerate(cases):
        assert capture(workspace, capsys, row)[0] == code
    text = packet(workspace, capsys)
    assert "private incidental log" not in text
    for row, observed in zip(cases, ("Invoice was returned once", "Invoice remained locked")):
        assert all(row[field] in text for field in ("actor", "starting_state", "action", "expected"))
        assert observed in text and "driver.py " + row["check"] in text
    assert "failed" in text and "product" in text
    driver.write_text("pass\n")
    refreshed = packet(workspace, capsys)
    assert "stale" in refreshed and "Invoice remained locked" not in refreshed


@pytest.mark.parametrize("shared", [False, True])
def test_packet_carries_product_direction_from_the_plan(workspace, capsys, shared):
    path = workspace[1] / "sections" / f"{SECTION}.md"
    if shared:
        index = path.with_name("index.md")
        marker, rest = index.read_text().split("END_FORGE_META -->\n", 1)
        shared_plan = workspace[1] / "codex-plan.md"
        shared_plan.write_text(marker + "END_FORGE_META -->\n" + path.read_text())
        index.write_text(rest.replace("END_MANIFEST", "section-02-other\nEND_MANIFEST"))
        path.with_name("section-02-other.md").write_text(path.read_text() + "\n## Product direction\nDecision: local\n")
        path = shared_plan
    with path.open("a", encoding="utf-8") as out:
        out.write("""
## Product direction
Decision: Keep independent approval
User impact: Submitters wait for a second approver
Exclusions: Bulk approval
Retirements: The old quick action
""")
    text = packet(workspace, capsys)
    assert "Decision: `local`" not in text
    for detail in ("Keep independent approval", "Submitters wait for a second approver", "Bulk approval",
                   "The old quick action"):
        assert detail in text


def test_packet_falls_back_safely_for_old_checks_and_private_arguments(workspace, capsys):
    row = case("return", action="Return\n## unexpected heading", expected="token=abcdefghijk",
               argv=[sys.executable, "-c", "print('hidden private text')", "test_return", "--token", "sensitive-value"])
    declare(workspace, [row])
    seed_red(workspace[1], SECTION, row["argv"])
    code, saved = capture(workspace, capsys, row)
    assert code == 0, saved
    assert invoke(workspace, capsys, *record_args(workspace, "--verification-receipt", saved["receipt_path"]))[0] == 0
    text = packet(workspace, capsys)
    assert "exited 0" in text and "no observation" in text and "test_return" in text and "Acceptance journeys:" in text
    for label in ("Decision", "User impact", "Exclusions", "Retirements"):
        assert label + ": unknown" in text
    for leak in ("\n## unexpected", "abcdefghijk", "sensitive-value", "hidden private text"):
        assert leak not in text
    (workspace[2] / "unrelated.txt").write_text("Changed since recording.\n")
    stale = packet(workspace, capsys)
    assert "stale" in stale and "Acceptance journeys:" not in stale


def test_packet_does_not_infer_a_decision_from_examples_or_conflicting_notes(workspace, capsys):
    path = workspace[1] / "sections" / f"{SECTION}.md"
    with path.open("a", encoding="utf-8") as out:
        out.write("""
## Product direction
Decision: Keep everything
Decision: Remove everything
<!-- Retirements: the entire app -->
```text
User impact: unexpected example
```
Exclusions: ![x](https://example.test)
""")
    text = packet(workspace, capsys)
    assert "Decision: unknown" in text and "User impact: unknown" in text and "Retirements: unknown" in text
    assert "`![x](https://example.test)`" in text and "Remove everything" not in text


@pytest.mark.parametrize("line", [
    "SERVICE UNAVAILABLE driver error product failure",
    'NICODEEN_OBSERVATION {"journey":"other","observed":"wrong case","cause":"driver"}',
    'NICODEEN_OBSERVATION {"journey":"return","observed":" ","cause":"product"}',
    'NICODEEN_OBSERVATION {"journey":"return","observed":"unknown","cause":"driver"}',
    'NICODEEN_OBSERVATION {"journey":"return","observed":"duplicate","cause":"product","cause":"driver"}',
    'NICODEEN_OBSERVATION {"journey":"return","observed":"unsupported","cause":"passed"}',
    'NICODEEN_OBSERVATION {"journey":"return","observed":"control\\ncode","cause":"driver"}',
    'NICODEEN_OBSERVATION {"journey":"return","observed":"injected","status":"passed","cause":"driver"}',
    "NICODEEN_OBSERVATION " + json.dumps({"journey": "return", "observed": "x" * 161, "cause": "driver"}),
    "NICODEEN_OBSERVATION " + json.dumps({"journey": "return", "observed": "token=abcdefghijk", "cause": "driver"}),
    ('NICODEEN_OBSERVATION {"journey":"return","observed":"duplicate","cause":"driver"}\n' * 2),
    ("x" * 2100 + '\nNICODEEN_OBSERVATION {"journey":"return","observed":"truncated","cause":"driver"}'),
])
def test_failure_triage_ignores_unsupported_output(workspace, capsys, line):
    (workspace[2] / "driver.py").write_text(f"print({line!r})\nraise SystemExit(3)\n")
    row = case("return", argv=[sys.executable, "driver.py", "test_return"])
    declare(workspace, [row])
    assert capture(workspace, capsys, row)[0] == 1
    code, result = invoke(workspace, capsys, "journey-status", "--section", SECTION,
                          "--planning-dir", str(workspace[1]), "--target-dir", str(workspace[2]))
    journey, = result["journeys"]
    assert code == 0 and journey["status"] == "failed" and journey["cause"] == "unknown"
    assert "observed" not in journey and journey["exit_code"] == 3


@pytest.mark.parametrize("field", ["entry", "driver"])
def test_packet_withholds_a_mapped_result_when_its_ignored_input_changes(workspace, capsys, field):
    from forge_test_helpers import git_out
    from test_features import LOGIN, features, save

    runtime, planning, target = workspace
    workspace = runtime, planning.rename(target / "planning"), target
    git_out(target, "init", "-q")
    (target / ".gitignore").write_text("local.py\n")
    ignored = target / "local.py"
    ignored.write_text('print(\'NICODEEN_OBSERVATION {"journey":"schedule","observed":"Version one delivered"}\')\n')
    row = case("schedule", argv=[sys.executable, "local.py", "test_schedule"])
    other = case("return")
    declare(workspace, [row, other])
    save(target, LOGIN | {field: "local.py"}, LOGIN | {"name": "Auto-update", "aliases": []},
         LOGIN | {"name": "Unrelated", "plan": "other", "entry": "gone.py"})
    for item in (row, other):
        seed_red(workspace[1], SECTION, item["argv"])
    code, receipt = capture(workspace, capsys, row)
    assert code == 0 and capture(workspace, capsys, other)[0] == 0
    ignored.write_text("raise SystemExit(1)\n")
    for removed in (False, True):
        if removed:
            ignored.unlink()
        else:
            assert features(workspace, capsys, "lookup", "Daily update")[1]["journey"]["status"] == "uncovered"
        # A second feature pointing at the same case cannot drop its other required inputs.
        code, alias = features(workspace, capsys, "lookup", "Auto-update")
        assert code == 0 and alias["journey"]["status"] == "uncovered"
        assert "Version one delivered" not in json.dumps(alias)
        code, state = invoke(workspace, capsys, "journey-status", "--section", SECTION,
                             "--planning-dir", str(workspace[1]), "--target-dir", str(target))
        assert code == 0 and [item["status"] for item in state["journeys"]] == ["uncovered", "passed"]
        assert "Version one delivered" not in json.dumps(state)
        args = record_args(workspace, "--verification-receipt", receipt["receipt_path"])
        code, blocked = invoke(workspace, capsys, *args)
        assert code == 1 and "schedule (uncovered)" in json.dumps(blocked), blocked
        text = packet(workspace, capsys)
        assert "Version one delivered" not in text
        assert "schedule` (REQ-001, uncovered)" in text
        assert "return` (REQ-001, passed, exited 0)" in text


@pytest.mark.parametrize("change", ["drop driver", "remove map"])
def test_ignored_map_cannot_revive_an_uncovered_pass(workspace, capsys, change):
    from forge_test_helpers import git_out
    from test_features import LOGIN, features, save

    runtime, planning, target = workspace
    workspace = runtime, planning.rename(target / "planning"), target
    git_out(target, "init", "-q")
    (target / ".gitignore").write_text("local.py\n.nicodeen/features.json\n")
    driver = target / "local.py"
    driver.write_text('print(\'NICODEEN_OBSERVATION {"journey":"schedule","observed":"Delivered once"}\')\n')
    row = case("schedule", argv=[sys.executable, "local.py", "test_schedule"])
    declare(workspace, [row])
    mapping = save(target, LOGIN | {"driver": "local.py"})
    seed_red(workspace[1], SECTION, row["argv"])
    assert capture(workspace, capsys, row)[0] == 0
    assert features(workspace, capsys, "lookup", "updater")[1]["journey"]["status"] == "uncovered"

    driver.write_text("raise SystemExit(1)\n")
    if change == "drop driver":
        save(target, LOGIN)
        assert features(workspace, capsys, "lookup", "updater")[1]["journey"]["status"] == "stale"
    else:
        mapping.unlink()
    text = packet(workspace, capsys)
    assert "schedule` (REQ-001, stale)" in text and "Delivered once" not in text
    with pytest.raises(ValueError, match=r"schedule \(stale\)"):
        runtime.journeys.completion(workspace[1], target, SECTION)
    assert capture(workspace, capsys, row)[0] == 1
    assert "schedule` (REQ-001, failed" in packet(workspace, capsys)


@pytest.mark.parametrize(("outcome", "exit_code"), [("failed", 0), ("failed", None), ("timed_out", 3)])
def test_damaged_result_cannot_explain_a_failure(workspace, capsys, outcome, exit_code):
    row = case("return")
    declare(workspace, [row])
    assert capture(workspace, capsys, row)[0] == 0
    path = workspace[0].journeys.receipt_path(workspace[1], SECTION, row["id"])
    receipt = json.loads(path.read_text())
    path.write_text(json.dumps({**receipt, "outcome": outcome, "exit_code": exit_code}))
    text = packet(workspace, capsys)
    assert "return` (REQ-001, invalid)" in text and "Reported cause:" not in text


def test_missing_launcher_remains_a_failed_check_without_product_evidence(workspace, capsys):
    row = case("return", argv=["not-a-real-nicodeen-command", "test_return"])
    declare(workspace, [row])
    assert capture(workspace, capsys, row)[0] == 1
    text = packet(workspace, capsys)
    assert "return` (REQ-001, failed, exited 127)" in text and "Reported cause: unknown" in text


def test_confirming_a_finding_respects_the_journey_replay_boundary(workspace, capsys):
    _, planning, target = workspace
    row = case("return", argv=[sys.executable, "-c",
                               "print('fixture-only detail'); raise SystemExit('expected 5, got 4')", "test_return"])
    declare(workspace, [row])
    assert capture(workspace, capsys, row)[0] == 1
    report = planning / "implementation/code_review/review.md"
    report.parent.mkdir(exist_ok=True)
    report.write_text("1. high source.py:1: wrong item count\n")
    args = ("--report", str(report), "--planning-dir", str(planning), "--target-dir", str(target))
    assert invoke(workspace, capsys, "review-findings", "check", *args)[0] == 0
    code, result = invoke(workspace, capsys, "review-findings", "confirm", *args, "--finding", "F1",
                          "--expect-failure", "expected 5, got 4", "--", *row["argv"])
    assert code == 0 and result["status"] == "confirmed", result
    text = packet(workspace, capsys)
    line = next(line for line in text.splitlines() if line.startswith("- Finding F1 "))
    assert "fixture-only detail" not in text
    assert "confirmed by" in line and "sections/" + SECTION + ".md" in line and "expected 5, got 4" in line


@pytest.mark.parametrize("prefix", [["sh", "-lc"], ["cmd", "/C"], ["pwsh", "-Command"]])
def test_unknown_option_values_stay_in_the_journey_declaration(workspace, capsys, prefix):
    selector = "internal_task"
    declare(workspace, [case("return", check=selector, argv=[*prefix, selector])])
    text = packet(workspace, capsys)
    assert selector not in text and "sections/" + SECTION + ".md" in text


@pytest.mark.parametrize("selector", ["print('internal fixture details')", "sensitive_program"])
def test_replay_never_uses_an_inline_program_as_a_public_selector(workspace, capsys, selector):
    row = case("return", check=selector, argv=[sys.executable, "-c", selector])
    declare(workspace, [row])
    capture(workspace, capsys, row)
    text = packet(workspace, capsys)
    assert selector not in text and "sections/" + SECTION + ".md" in text
