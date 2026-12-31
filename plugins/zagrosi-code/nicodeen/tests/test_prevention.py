"""Learn links a finding to a control. Neither the notes nor imported diagnostics certify a fix."""

import json
from pathlib import Path
import subprocess
import sys

import pytest

from attestation_support import PLAN, check, forge as load_forge, new_repository, run
from forge_test_helpers import ROOT
from test_compact_plan import SECTION
from test_review_findings import confirm, findings, review
from test_review_packet import body, packet, part

CHECK = (sys.executable, "-B", "probe.py")
FAIL = "internal spaces were collapsed"
PASS = "internal spaces and blank input preserved"
CONTROL = ("--section", SECTION, "--expect-pass", PASS)
FIXED = "def normalize(value):\n    return value.strip()\n"
GAP = "Only plain text is covered"
RULE = "private-import"


@pytest.fixture(scope="module")
def forge():
    return load_forge()


def scope(repo):
    return "--planning-dir", str(repo / PLAN), "--target-dir", str(repo)


def status(forge, repo):
    code, result = run(forge, "prevention", "status", *scope(repo))
    assert code == 0, result
    return result


def record(forge, repo, report, *options, finding="F1", method="regression", failure=FAIL, gap=GAP):
    return run(forge, "prevention", "record", *scope(repo), "--report", str(report), "--finding", finding,
               "--area", "labels", "--cause", "normalising all spaces", "--owner", "editor team", "--method",
               method, "--gap", gap, "--expect-failure", failure, *options)


@pytest.fixture
def case(forge, tmp_path):
    repo = new_repository(tmp_path / "repo")
    (repo / "source.py").write_text("def normalize(value):\n    return ' '.join(value.split())\n")
    (repo / "probe.py").write_text(
        "from source import normalize\n"
        "if normalize(' Ada  Lovelace ') != 'Ada  Lovelace':\n"
        f"    raise SystemExit('{FAIL}')\n"
        "if normalize(' ') != '':\n"
        "    raise SystemExit('blank input changed')\n"
        f"print('{PASS}')\n"
    )
    report = review(repo, "1. high source.py:2: spaces in names collapse\n   - Quote: `return ' '.join(value.split())`\n"
                    "2. high source.py:1: labels in search lose spacing too\n   - Quote: `def normalize(value):`\n")
    assert findings(forge, repo, report)[1]["supported"] == ["F1", "F2"]
    return repo, report


def capture(forge, repo, *argv):
    code, result = run(forge, "implement-verify", *scope(repo), "--section", SECTION, "--", *argv)
    assert code == 0, result
    return Path(result["receipt_path"])


def pair(forge, repo, report):
    assert confirm(forge, repo, report, "F1", *CHECK, expected=FAIL)[0] == 0
    (repo / "source.py").write_text(FIXED)
    return capture(forge, repo, *CHECK)


def test_confirmed_regression_and_allowed_case_appear_apart_from_verification(forge, case):
    repo, report = case
    receipt = pair(forge, repo, report)
    check(forge, repo, 0)
    assert status(forge, repo)["incidents"] == []
    assert packet(forge, repo)[0] == 0
    before = body(repo)
    assert "## Prevention" not in before
    code, result = record(forge, repo, report, *CONTROL)
    assert code == 0, result
    incident, = status(forge, repo)["incidents"]
    assert incident["state"] == "paired" and incident["finding"] == "F1"
    assert incident["report"] == report.relative_to(repo / PLAN).as_posix()
    assert incident["section"] == SECTION and incident["receipt"] == receipt.relative_to(repo / PLAN).as_posix()
    assert packet(forge, repo)[0] == 0
    after = body(repo)
    assert part(after, "Machines verified") == part(before, "Machines verified")
    evidence = " ".join(part(after, "Prevention (non-verifying)"))
    for field in ("paired", report.name, "F1", "regression", GAP, FAIL, PASS, SECTION, "editor team"):
        assert field in evidence
    assert "probe.py" not in evidence


def test_only_matching_counterexample_and_later_same_check_can_be_paired(forge, case):
    repo, report = case
    assert record(forge, repo, report, *CONTROL)[0] == 1  # a quote alone
    assert confirm(forge, repo, report, "F1", sys.executable, "-c", "pass")[0] == 1
    assert record(forge, repo, report, *CONTROL)[1]["error_code"] == "survived"
    code, result = confirm(forge, repo, report, "F1", sys.executable, "-c", "import no_such_module_here")
    assert code == 1 and result["status"] == "supported"
    check(forge, repo, 0)
    assert packet(forge, repo)[0] == 0
    assert "0 confirmed" in body(repo)
    assert record(forge, repo, report, *CONTROL)[1]["error_code"] == "disputed"
    assert confirm(forge, repo, report, "F1", *CHECK, expected=FAIL)[0] == 0
    (repo / "source.py").write_text(FIXED)
    capture(forge, repo, sys.executable, "-c", f"print('{PASS}')")
    assert record(forge, repo, report, *CONTROL)[1]["error_code"] == "disputed"
    capture(forge, repo, *CHECK)
    assert record(forge, repo, report, "--section", SECTION, "--expect-pass", "unseen control")[0] == 1
    assert record(forge, repo, report, "--section", "../integration", "--expect-pass", PASS)[0] == 1
    assert status(forge, repo)["incidents"] == []


def test_distinct_current_controls_in_one_section_keep_both_links(forge, case):
    repo, report = case
    second = (*CHECK, "search")
    assert confirm(forge, repo, report, "F2", *second, expected=FAIL)[0] == 0
    receipt = pair(forge, repo, report)
    first = record(forge, repo, report, *CONTROL)[1]["incident"]
    capture(forge, repo, *second)
    assert record(forge, repo, report, *CONTROL, finding="F2")[0] == 0

    results = status(forge, repo)
    assert [item["state"] for item in results["incidents"]] == ["paired", "paired"]
    assert results["recurring"][0]["count"] == 2
    archive = receipt.parent / "history" / SECTION / f"{first['receipt_sha256']}.json"
    assert repo / PLAN / results["incidents"][0]["receipt"] == archive
    check(forge, repo, 0)
    code, result = packet(forge, repo)
    assert code == 0, result
    assert archive.name in " ".join(part(body(repo), "Prevention (non-verifying)"))

    (repo / "source.py").write_text(FIXED + "# changed\n")
    assert [item["state"] for item in status(forge, repo)["incidents"]] == ["stale", "stale"]
    (repo / "source.py").write_text(FIXED)
    archive.write_bytes(archive.read_bytes() + b" ")
    assert [item["state"] for item in status(forge, repo)["incidents"]] == ["stale", "paired"]
    assert status(forge, repo)["recurring"] == []


def test_archived_pass_cannot_outlive_a_later_failure_of_that_command(forge, case, monkeypatch):
    repo, report = case
    probe = repo / "probe.py"
    probe.write_text("import os\nif os.getenv('BREAK_LABELS'):\n    raise SystemExit('broken')\n" + probe.read_text())
    pair(forge, repo, report)
    assert record(forge, repo, report, *CONTROL)[0] == 0
    monkeypatch.setenv("BREAK_LABELS", "yes")
    code, result = run(forge, "implement-verify", *scope(repo), "--section", SECTION, "--", *CHECK)
    assert code == 1 and result["outcome"] == "failed"
    assert status(forge, repo)["incidents"][0]["state"] == "stale"
    capture(forge, repo, sys.executable, "-c", "pass")
    assert status(forge, repo)["incidents"][0]["state"] == "stale"


def test_reruns_withdraw_confirmation_and_cannot_rebind_evidence(forge, case):
    repo, report = case
    pair(forge, repo, report)
    assert record(forge, repo, report, *CONTROL)[0] == 0
    capture(forge, repo, *CHECK)
    item, = status(forge, repo)["incidents"]
    assert item["state"] == "stale" and "receipt" in item["reason"]
    assert record(forge, repo, report, *CONTROL)[0] == 0
    assert confirm(forge, repo, report, "F1", *CHECK, expected=FAIL)[0] == 1
    item, = status(forge, repo)["incidents"]
    assert item["state"] == "stale" and "confirmation" in item["reason"]


def test_stale_source_and_changed_report_are_explained(forge, case):
    repo, report = case
    pair(forge, repo, report)
    assert record(forge, repo, report, *CONTROL)[0] == 0
    (repo / "source.py").write_text(FIXED + "# changed\n")
    item, = status(forge, repo)["incidents"]
    assert item["state"] == "stale" and "source" in item["reason"]
    assert record(forge, repo, report, *CONTROL)[0] == 1
    report.write_text("No findings.\n")
    item, = status(forge, repo)["incidents"]
    assert item["state"] == "stale" and "report" in item["reason"].lower()


def test_justified_deferrals_count_one_incident_once_and_name_recurring_debt(forge, case):
    repo, report = case
    for finding in ("F1", "F2"):
        assert confirm(forge, repo, report, finding, *CHECK, expected=FAIL)[0] == 0
    assert record(forge, repo, report, method="deferred", gap="TBD")[0] == 1
    for _ in range(2):
        assert record(forge, repo, report, method="deferred", gap="Waiting for text migration")[0] == 0
    assert status(forge, repo)["recurring"] == []
    assert record(forge, repo, report, method="judgement", finding="F2")[0] == 0
    result = status(forge, repo)
    assert sorted(item["state"] for item in result["incidents"]) == ["deferred", "judgement"]
    group, = result["recurring"]
    assert (group["cause"], group["area"], group["count"]) == ("normalising all spaces", "labels", 2)
    assert group["owners"] == ["editor team"] and len(group["findings"]) == 2


def test_malformed_notes_never_supply_evidence(forge, case):
    repo, report = case
    pair(forge, repo, report)
    code, result = record(forge, repo, report, *CONTROL)
    assert code == 0, result
    path = Path(result["record_path"])
    for invalid in ('{"version":1,"incidents":[{}]}', "[" * 10000 + "]" * 10000):
        path.write_text(invalid)
        assert run(forge, "prevention", "status", *scope(repo))[0] == 1
        assert record(forge, repo, report, *CONTROL)[0] == 1
        assert path.read_text() == invalid


def ratchet(forge, baseline, current):
    return run(forge, "prevention", "ratchet", "--baseline", str(baseline), "--current", str(current))


def test_project_import_rule_allows_internal_imports_but_no_debt_swap(forge, tmp_path):
    root = tmp_path / "app"
    for name in ("billing", "ui"):
        (root / name).mkdir(parents=True)
    internal, old, new = root / "billing/api.py", root / "ui/old.py", root / "ui/new.py"
    illegal = "from billing.private import charge\n"
    allowed = "from billing.api import charge\n"
    internal.write_text(illegal)
    old.write_text(illegal)
    new.write_text(allowed)

    def scan(name):
        path = tmp_path / name
        path.write_bytes(subprocess.check_output([sys.executable, str(ROOT / "examples/prevention/imports.py"),
                                                  str(root)]))
        return path

    baseline = scan("baseline.json")
    assert [row["path"] for row in json.loads(baseline.read_bytes())["diagnostics"]] == ["ui/old.py"]
    old.write_text("\n" + illegal)
    assert ratchet(forge, baseline, scan("moved.json"))[0] == 0
    old.write_text("def other_caller():\n    " + illegal)
    assert ratchet(forge, baseline, scan("changed-owner.json"))[0] == 1
    old.write_text(allowed)
    new.write_text(illegal)
    code, result = ratchet(forge, baseline, scan("swapped.json"))
    assert code == 1 and result["success"] is False
    added, = result["new"]
    assert (added["rule"], added["path"], added["line"]) == (RULE, "ui/new.py", 1)
    assert added["why"] and "billing.api" in added["use"]
    assert [item["path"] for item in result["resolved"]] == ["ui/old.py"]
    new.write_text(allowed)
    fixed = scan("fixed.json")
    assert json.loads(fixed.read_bytes())["diagnostics"] == []
    assert ratchet(forge, baseline, fixed)[1]["new"] == []


def test_ratchet_rejects_extra_occurrences_and_incomplete_or_mismatched_checks(forge, tmp_path):
    row = {"rule": RULE, "path": "ui/view.py", "line": 2, "anchor": "view -> billing.private",
           "why": "Internal API changes", "use": "Import billing.api"}
    base, current = tmp_path / "base.json", tmp_path / "current.json"
    report = {"check": "imports.v1", "complete": True, "diagnostics": [row]}
    base.write_text(json.dumps(report))
    current.write_text(json.dumps(dict(report, diagnostics=[row, dict(row, line=3)])))
    assert len(ratchet(forge, base, current)[1]["new"]) == 1
    for invalid in (dict(report, complete=False), dict(report, check="unrelated"), dict(report, diagnostics=[{}]),
                    dict(report, diagnostics=[dict(row, path="C:/outside.py")]), []):
        current.write_text(json.dumps(invalid))
        assert ratchet(forge, base, current)[0] == 1


def test_setup_errors_remain_disputed_even_if_they_echo_the_expected_line(forge, case):
    repo, report = case
    command = (sys.executable, "-c", f"print('{FAIL}'); raise ImportError('missing dependency')")
    assert confirm(forge, repo, report, "F1", *command, expected=FAIL)[0] == 1
    assert record(forge, repo, report, method="deferred")[1]["error_code"] == "disputed"
    assert status(forge, repo)["incidents"] == []


def test_missing_earlier_and_manual_controls_do_not_support_a_pair(forge, case):
    repo, report = case
    source = repo / "source.py"
    broken = source.read_text()
    source.write_text(FIXED)
    receipt = capture(forge, repo, *CHECK)
    source.write_text(broken)
    assert confirm(forge, repo, report, "F1", *CHECK, expected=FAIL)[0] == 0
    source.write_text(FIXED)
    assert record(forge, repo, report, *CONTROL)[1]["error_code"] == "disputed"
    receipt.unlink()
    assert record(forge, repo, report, *CONTROL)[1]["error_code"] == "missing-control"
    code, result = run(forge, "implement-verify", *scope(repo), "--section", SECTION, "--source", "inspection",
                       "--outcome", "passed", "--evidence", PASS)
    assert code == 0, result
    assert record(forge, repo, report, *CONTROL)[1]["error_code"] == "missing-control"


def test_same_correction_reported_twice_counts_once_and_stale_receipt_is_visible(forge, case):
    repo, report = case
    second = review(repo, report.read_text(), "other-review.md")
    assert findings(forge, repo, second)[0] == 0
    assert confirm(forge, repo, second, "F1", *CHECK, expected=FAIL)[0] == 0
    receipt = pair(forge, repo, report)
    for reviewer in (second, report):
        assert record(forge, repo, reviewer, *CONTROL)[0] == 0
    assert len(status(forge, repo)["incidents"]) == 1
    receipt.unlink()
    check(forge, repo, 0)
    assert packet(forge, repo)[0] == 0
    lines = " ".join(part(body(repo), "Prevention (non-verifying)"))
    assert "stale" in lines and "implement-verify" in lines and PASS not in lines


def test_diagnostics_reject_conflicting_keys_instead_of_hiding_rows(forge, tmp_path):
    base = tmp_path / "base.json"
    base.write_text('{"check":"api.v1","complete":true,"diagnostics":[]}')
    current = tmp_path / "current.json"
    current.write_text('{"check":"api.v1","complete":true,"diagnostics":[{}],"diagnostics":[]}')
    assert ratchet(forge, base, current)[0] == 1


def test_pretty_reports_show_the_next_action(forge, case, capsys):
    repo, report = case
    pair(forge, repo, report)
    assert record(forge, repo, report, *CONTROL)[0] == 0
    assert forge.entrypoint.main(["prevention", "status", *scope(repo), "--pretty"]) == 0
    summary = capsys.readouterr().out
    assert "paired" in summary and "F1" in summary and "editor team" in summary
    base, current = repo / "before.json", repo / "after.json"
    row = {"rule": RULE, "path": "ui/view.py", "line": 2, "anchor": "view -> billing.private",
           "why": "Internal API changes", "use": "Import billing.api"}
    base.write_text(json.dumps({"check": "api.v1", "complete": True, "diagnostics": []}))
    current.write_text(json.dumps({"check": "api.v1", "complete": True, "diagnostics": [row]}))
    assert forge.entrypoint.main(["prevention", "ratchet", "--baseline", str(base),
                                  "--current", str(current), "--pretty"]) == 1
    diagnostic = capsys.readouterr().out
    assert all(text in diagnostic for text in ("ui/view.py:2", row["why"], row["use"]))


def other_checkout(repo, tmp_path):
    other = new_repository(tmp_path / "other")
    for name in ("probe.py", "source.py"):
        (other / name).write_bytes((repo / name).read_bytes())
    return other


def test_confirm_requires_a_check_in_the_requested_checkout(forge, case, tmp_path):
    repo, report = case
    other = other_checkout(repo, tmp_path)
    report.write_text("1. high source.py:2: spaces in names collapse\n")
    (repo / "source.py").write_text(FIXED)
    assert findings(forge, repo, report)[1]["fix_loop"] == []
    code, result = run(forge, "review-findings", "confirm", "--report", str(report),
                       "--planning-dir", str(repo / PLAN), "--target-dir", str(other),
                       "--finding", "F1", "--expect-failure", FAIL, "--", *CHECK)
    assert code == 1 and result["error_code"] == "unchecked-report", result
    assert "exit_code" not in result  # refused before running the command


def test_confirmation_is_scoped_to_its_checkout_in_the_queue_and_packet(forge, case, tmp_path):
    repo, report = case
    other = other_checkout(repo, tmp_path)
    report.write_text("1. high source.py:2: spaces in names collapse\n")
    (repo / "source.py").write_text(FIXED)
    assert findings(forge, repo, report)[1]["fix_loop"] == []
    check(forge, repo, 0)
    shared = ("--report", str(report), "--planning-dir", str(repo / PLAN), "--target-dir", str(other))
    assert run(forge, "review-findings", "check", *shared)[1]["fix_loop"] == []
    code, result = run(forge, "review-findings", "confirm", *shared,
                       "--finding", "F1", "--expect-failure", FAIL, "--", *CHECK)
    assert code == 0 and result["fix_loop"] == ["F1"], result
    assert packet(forge, repo)[0] == 0
    assert "confirmed by" not in body(repo) and "1 confirmed" not in body(repo)
    result = findings(forge, repo, report)[1]
    assert result["fix_loop"] == result["confirmed"] == []
    assert packet(forge, repo)[0] == 0
    assert "1 unsupported, 0 confirmed" in body(repo)
    assert run(forge, "review-findings", "check", *shared)[1]["confirmed"] == ["F1"]  # run kept in history

    (repo / "source.py").write_bytes((other / "source.py").read_bytes())
    assert findings(forge, repo, report)[1]["fix_loop"] == []
    assert confirm(forge, repo, report, "F1", *CHECK, expected=FAIL)[1]["fix_loop"] == ["F1"]
    assert findings(forge, repo, report)[1]["confirmed"] == ["F1"]


@pytest.mark.parametrize("legacy", [False, True])
def test_confirmation_from_another_checkout_or_unknown_target_cannot_pair(forge, case, tmp_path, legacy):
    repo, report = case
    other = other_checkout(repo, tmp_path)
    shared = ("--report", str(report), "--planning-dir", str(repo / PLAN), "--target-dir", str(other))
    assert run(forge, "review-findings", "check", *shared)[0] == 0
    code, result = run(forge, "review-findings", "confirm", *shared,
                       "--finding", "F1", "--expect-failure", FAIL, "--", *CHECK)
    assert code == 0, result
    if legacy:
        path = report.with_name(f"{report.stem}.findings.json")
        saved = json.loads(path.read_bytes())
        saved["findings"][0]["confirmations"][-1].pop("target_digest", None)
        path.write_text(json.dumps(saved), encoding="utf-8")
    (repo / "source.py").write_text(FIXED)
    capture(forge, repo, *CHECK)
    assert record(forge, repo, report, *CONTROL)[1]["error_code"] == "target-mismatch"
    assert status(forge, repo)["incidents"] == []


def test_a_second_line_from_the_same_capture_cannot_replace_the_predicted_failure(forge, case):
    repo, report = case
    command = (sys.executable, "-c", f"print('another symptom'); raise SystemExit('{FAIL}')")
    assert confirm(forge, repo, report, "F1", *command, expected=FAIL)[0] == 0
    code, result = record(forge, repo, report, method="deferred", failure="another symptom")
    assert code == 1 and result["error_code"] == "disputed"
    assert record(forge, repo, report, method="deferred")[0] == 0


@pytest.mark.parametrize("stream", ["stdout", "stderr"])
def test_truncated_control_cannot_hide_the_original_failure(forge, case, stream):
    repo, report = case
    (repo / "probe.py").write_text(
        "import sys\nfrom source import normalize\n"
        "if normalize(' Ada  Lovelace ') != 'Ada  Lovelace':\n"
        f"    print({FAIL!r}, file=sys.{stream})\n"
        "    if normalize(' ') != '': raise SystemExit(1)\n"
        f"    print('x' * 2400, file=sys.{stream})\n"
        f"print({PASS!r})\n"
    )
    source = repo / "source.py"
    source.write_text("def normalize(value):\n    return value\n")
    assert confirm(forge, repo, report, "F1", *CHECK, expected=FAIL)[0] == 0
    source.write_text("def normalize(value):\n    return ' '.join(value.split())\n")
    receipt = json.loads(capture(forge, repo, *CHECK).read_bytes())
    assert receipt[f"{stream}_truncated"]
    code, result = record(forge, repo, report, *CONTROL)
    assert code == 1 and result["error_code"] == "disputed", result
