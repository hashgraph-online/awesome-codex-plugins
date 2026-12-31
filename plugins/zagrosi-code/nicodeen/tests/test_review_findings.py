"""Review findings cite a location and evidence; unsupported ones stay out of the fix loop unless a check confirms
them."""

import contextlib
import json
from pathlib import Path
import re
import shlex
import shutil
import sys

import pytest

from attestation_support import PLAN, check, commit, forge as load_forge, new_repository, run
from forge_test_helpers import ROOT
from test_compact_plan import SECTION
from test_project_commands import BOUND_BY_PERMISSIONS, link_to_itself, unreadable

APP = [
    "def refund(amount, limit):",
    "    if amount < limit:",
    "        return amount",
    "    total = compute(amount, limit)",
    "    return limit",
    "",
    "def compute(amount, limit):",
    "    return min(amount, limit)",
]
LIMITS = "- Reviewed: src/app.py and its callers.\n- Limits: none.\n"
DEEP = "[" * 100000 + "]" * 100000  # JSON nested too deep: Python 3.11 to 3.13 raise RecursionError reading it


@pytest.fixture(scope="module")
def forge():
    return load_forge()


@pytest.fixture
def repo(tmp_path):
    repo = new_repository(tmp_path / "repo")
    (repo / "src").mkdir()
    (repo / "src/app.py").write_text("\n".join(APP) + "\n", encoding="utf-8")
    commit(repo, "app")
    return repo


def review(repo: Path, text: str, name: str = "whole-change-review.md") -> Path:
    folder = repo / PLAN / "implementation/code_review"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / name).write_text(text, encoding="utf-8")
    return folder / name


def findings(forge, repo: Path, report: Path) -> tuple[int, dict]:
    return run(forge, "review-findings", "check", "--report", str(report), "--planning-dir", str(repo / PLAN),
               "--target-dir", str(repo))


def confirm(forge, repo: Path, report: Path, finding: str, *argv: str, timeout: str = "60",
            expected: str = "expected 5, got 4") -> tuple[int, dict]:
    return run(forge, "review-findings", "confirm", "--report", str(report), "--planning-dir", str(repo / PLAN),
               "--target-dir", str(repo), "--finding", finding, "--timeout", timeout,
               "--expect-failure", expected, "--", *argv)


def record(report: Path) -> dict:
    return json.loads(report.with_name(f"{report.stem}.findings.json").read_text(encoding="utf-8"))


def exits(code: int) -> tuple[str, ...]:
    return sys.executable, "-c", f"print('expected 5, got 4'); raise SystemExit({code})"


def unsupported(result: dict) -> list[tuple[str, list[str]]]:
    return [(item["id"], item["reasons"]) for item in result["unsupported"]]


def test_check_supports_quotes_on_or_near_the_cited_lines(forge, repo):
    report = review(repo, (
        "## Findings\n\n"
        "1. `high` `src/app.py:2`: refunds at the limit return the limit, not the amount.\n"
        "   - Quote: `if amount < limit:`\n"
        "   - Evidence: the comparison excludes equality.\n"
        "2. **Medium** `src/app.py:2-3`: the computed total is dropped.\n"
        "   - Quote: `` total = compute(amount, limit) ``\n"
        "3. `low` `src/app.py:7-8`: compute ignores negative amounts.\n"
        "   - Quote:\n"
        "     ```python\n"
        "     def compute(amount, limit):\n"
        "         return min(amount, limit)\n"
        "     ```\n"
        "   - Evidence:\n"
        "     ```text\n"
        "1. `high` `src/app.py:1`: a numbered line inside a fence is no finding.\n"
        "     ```\n\n" + LIMITS))
    code, result = findings(forge, repo, report)
    assert code == 0, result
    assert result["fix_loop"] == ["F1", "F2", "F3"] and result["supported"] == ["F1", "F2", "F3"]
    saved = record(report)
    assert saved["kind"] == "nicodeen-review-findings"
    assert saved["report"] == "implementation/code_review/whole-change-review.md"
    first, second, third = saved["findings"]
    assert first["severity"] == "high" and first["location"] == {"path": "src/app.py", "start": 2, "end": 2}
    assert first["quotes"] == [{"text": "if amount < limit:", "found_at": 2}] and first["reasons"] == []
    assert second["severity"] == "medium" and second["quotes"][0]["found_at"] == 4  # drifted line numbers
    assert third["quotes"] == [{"text": "def compute(amount, limit):\n    return min(amount, limit)", "found_at": 7}]
    assert [item["status"] for item in saved["findings"]] == ["supported"] * 3
    assert first["summary"] == "refunds at the limit return the limit, not the amount."


def test_check_reads_locations_in_any_path_and_skips_placeholder_bullets(forge, repo):
    for name in ("app/(auth)/page.tsx", "routes/[slug]/+page.svelte"):
        (repo / name).parent.mkdir(parents=True)
        (repo / name).write_text("export const limit = amount;\n", encoding="utf-8")
    report = review(repo, (
        "1. `high` `app/(auth)/page.tsx:1`: brackets and parentheses stay in the path.\n"
        "   - Quote: `export const limit = amount;`\n   - Receipt: none\n   - Receipt: none (the quote suffices)\n"
        "2. `low` `routes/[slug]/+page.svelte:1`: so do square brackets.\n"
        "   - Quote: `export const limit = amount;`\n   - Receipt: n/a\n   - Receipt: N/A: no saved run\n"
        "3. `high` The comparison drops equality at src/app.py:2.\n   - Quote: `if amount < limit:`\n"
        "4. `high` `src/app.py:2`: two quotes, one real.\n   - Quote: `if amount < limit:`\n"
        "   - Quote: `if amount <= limit:`\n"
        "5. `high` `src/app.py:2`: a real quote and a run that is not a receipt.\n   - Quote: `if amount < limit:`\n"
        "   - Receipt: `src/app.py`\n"
        "6. `high` `src/app.py:9`: one past the last line.\n   - Quote: `if amount < limit:`\n"
        "7. `high` `src/app.py:5`: seven characters.\n   - Quote: `return l`\n"
        "8. `high` `src/app.py:5`: eight characters.\n   - Quote: `return li`\n"
        "9. `high` `src/app.py:2`: reasons keep their fixed order.\n   - Quote: `if amount <= limit:`\n"
        "   - Quote: `return`\n"
        "10. `high` `src/app.py:2`: prose that starts with a placeholder word is a quote.\n"
        "   - Quote: none of the callers check if amount < limit:\n" + LIMITS))
    code, result = findings(forge, repo, report)
    assert code == 0, result
    assert result["fix_loop"] == ["F1", "F2", "F3", "F8"], result
    assert unsupported(result) == [("F4", ["quote-not-found"]), ("F5", ["invalid-receipt"]),
                                   ("F6", ["line-out-of-range"]), ("F7", ["quote-too-short"]),
                                   ("F9", ["quote-too-short", "quote-not-found"]), ("F10", ["quote-not-found"])]
    saved = record(report)["findings"]
    assert saved[0]["location"]["path"] == "app/(auth)/page.tsx" and saved[0]["receipts"] == []
    assert saved[2]["location"] == {"path": "src/app.py", "start": 2, "end": 2}


@pytest.mark.parametrize("reason, finding", [
    ("quote-not-found", "1. `high` `src/app.py:2`: hallucinated.\n   - Quote: `if amount <= limit:`\n"),
    ("quote-too-short", "1. `high` `src/app.py:3`: too vague.\n   - Quote: `return`\n"),
    ("no-evidence", "1. `high` `src/app.py:2`: trust me.\n   - Evidence: the comparison.\n"),
    ("no-location", "1. `high` refunds are wrong.\n   - Quote: `if amount < limit:`\n"),
    ("outside-target", "1. `high` `../outside.py:1`: outside.\n   - Quote: `if amount < limit:`\n"),
    ("outside-target", "1. `high` `src/link.py:2`: linked.\n   - Quote: `if amount < limit:`\n"),
    ("missing-file", "1. `high` `src/gone.py:1`: gone.\n   - Quote: `if amount < limit:`\n"),
    ("missing-file", "1. `high` `src/loop.py:1`: loops.\n   - Quote: `if amount < limit:`\n"),
    ("not-text", "1. `high` `src/blob.bin:1`: binary.\n   - Quote: `if amount < limit:`\n"),
    ("line-out-of-range", "1. `high` `src/app.py:999`: past the end.\n   - Quote: `if amount < limit:`\n"),
    ("line-out-of-range", "1. `high` `src/app.py:4-2`: backwards.\n   - Quote: `if amount < limit:`\n"),
    ("invalid-receipt", "1. `high` `src/app.py:2`: cites code as a run.\n   - Receipt: `src/app.py`\n"),
    ("invalid-receipt", "1. `high` `src/app.py:2`: cites a loop.\n   - Receipt: `src/loop.py`\n"),
    ("plan-file", (f"1. `high` `{PLAN}/implementation/code_review/whole-change-review.md:1`: cites itself.\n"
                   "   - Quote: `cites itself.`\n")),
])
def test_check_marks_findings_without_matching_evidence_unsupported(forge, repo, reason, finding):
    (repo.parent / "outside.py").write_text("\n".join(APP) + "\n", encoding="utf-8")
    if "src/link.py" in finding:
        try:
            (repo / "src/link.py").symlink_to(repo.parent / "outside.py")
        except OSError as exc:  # Windows without the right to create links
            pytest.skip(f"Host cannot create this link: {exc}")
    if "src/loop.py" in finding:
        link_to_itself(repo / "src/loop.py")
    (repo / "src/blob.bin").write_bytes(b"\x00\x01if amount < limit:\n")
    report = review(repo, finding + LIMITS)
    code, result = findings(forge, repo, report)
    assert code == 0, result
    assert result["fix_loop"] == [] and unsupported(result) == [("F1", [reason])]
    assert result["next_action"].startswith("Rule each unsupported finding disputed as unsupported")
    shown = forge.readable.format_pretty(result)  # --pretty names each unsupported finding and the next action
    assert f"Unsupported F1: {reason}: " in shown and "Next action: Rule each unsupported" in shown
    assert record(report)["findings"][0]["status"] == "unsupported"


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("evidence, closed", [
    ("Quote: `if amount < limit:`", "src/app.py"), ("Quote: `if amount < limit:`", "src"),
    (f"Receipt: `{PLAN}/implementation/verification/run.json`", f"{PLAN}/implementation/verification/run.json"),
])
def test_check_stops_at_a_cited_file_it_cannot_read(forge, repo, evidence, closed):
    report = review(repo, f"1. `high` `src/app.py:2`: hidden.\n   - {evidence}\n" + LIMITS)
    (repo / PLAN / "implementation/verification").mkdir()
    (repo / PLAN / "implementation/verification/run.json").write_text("{}")
    with unreadable(repo / closed):
        code, result = findings(forge, repo, report)
    assert code == 1 and f"Permission denied: '{repo / closed}" in result["error"], result
    assert not report.with_suffix(".findings.json").exists()


def test_check_accepts_captured_receipts_only(forge, repo):
    check(forge, repo, 1, "--section", SECTION)
    folder = f"{PLAN}/implementation/verification"
    receipt = f"{folder}/{SECTION}.json"
    run_record = {"version": 1, "source": "captured", "outcome": "failed", "command": ["x"], "exit_code": 1}
    (repo / "fake.json").write_text(json.dumps(run_record), encoding="utf-8")
    (repo / folder / "manual.json").write_text(json.dumps({**run_record, "source": "attestation"}), encoding="utf-8")
    (repo / folder / "allowance.json").write_text(json.dumps({"version": 1, "limit_seconds": 60}), encoding="utf-8")
    (repo / folder / "deep.json").write_text(DEEP, encoding="utf-8")
    report = review(repo, (
        f"1. `high` `src/app.py:2`: the suite fails here.\n   - Receipt: `{receipt}`\n"
        "2. `high` `src/app.py:2`: a receipt outside the plan's verification folder.\n   - Receipt: `fake.json`\n"
        f"3. `high` `src/app.py:2`: manual evidence in the folder.\n   - Receipt: `{folder}/manual.json`\n"
        f"4. `high` `src/app.py:2`: a record that is no run.\n   - Receipt: `{folder}/allowance.json`\n"
        f"5. `high` `src/app.py:2`: a receipt nested too deep.\n   - Receipt: `{folder}/deep.json`\n"
        + LIMITS))
    result = findings(forge, repo, report)[1]
    assert result["fix_loop"] == ["F1"]
    assert unsupported(result) == [("F2", ["invalid-receipt"]), ("F3", ["invalid-receipt"]),
                                   ("F4", ["invalid-receipt"]), ("F5", ["invalid-receipt"])]
    assert record(report)["findings"][0]["receipts"] == [receipt]


def test_check_reads_a_saved_provider_review(forge, repo):
    text = "1. `high` `src/app.py:2`: equality.\n   - Quote: `if amount < limit:`\n" + LIMITS
    report = review(repo, json.dumps({"success": True, "model": "m", "review": text}), "codex-review.json")
    code, result = findings(forge, repo, report)
    assert code == 0 and result["fix_loop"] == ["F1"], result
    assert record(report)["report"] == "implementation/code_review/codex-review.json"


@pytest.mark.parametrize("text, name, error", [
    ("Looks good to me overall.\n", "whole-change-review.md", "unparsed-report"),
    ("### High\n- `src/app.py:2`: equality.\n### Low\nNo findings.\n", "whole-change-review.md", "unparsed-report"),
    ("1. `high` `src/app.py:2`: x.\n   - Quote:\n     ```\n     if amount < limit:\n", "whole-change-review.md",
     "unparsed-report"),
    ("1. `high` `src/app.py:2`: x.\n", "../notes.md", "report-outside-records"),
    (None, "missing.md", "missing-report"),
    ("{}", "whole-change-review.findings.json", "invalid-report"),
    (json.dumps({"success": False, "review": "1. `high` `src/app.py:2`: x.\n   - Quote: `if amount < limit:`\n"}),
     "codex-review.json", "invalid-report"),
    ("link", "linked.md", "report-outside-records"),  # resolved, it leaves the folder
    pytest.param(DEEP, "codex-review.json", "unparsed-report", id="deep-json"),  # never 200 KB in a test ID
])
def test_check_refuses_reports_it_cannot_read_as_findings(forge, repo, text, name, error):
    folder = repo / PLAN / "implementation/code_review"
    folder.mkdir(parents=True, exist_ok=True)
    report = folder / name
    if text == "link":
        (repo.parent / "review.md").write_text("1. `high` `src/app.py:2`: x.\n   - Quote: `if amount < limit:`\n",
                                               encoding="utf-8")
        try:
            report.symlink_to(repo.parent / "review.md")
        except OSError as exc:
            pytest.skip(f"Host cannot create this link: {exc}")
    elif text is not None:
        report.write_text(text, encoding="utf-8")
    code, result = findings(forge, repo, report)
    assert code == 1 and result["error_code"] == error, result
    assert not [path for path in folder.glob("*.findings.json") if path != report]


def test_check_reads_a_report_saved_with_a_byte_order_mark(forge, repo):
    text = ("1. `high` `src/app.py:2`: equality.\n   - Quote: `if amount < limit:`\n"
            "2. `low` `src/app.py:5`: the limit.\n   - Quote: `return limit`\n" + LIMITS)
    report = review(repo, "")
    report.write_bytes(b"\xef\xbb\xbf" + text.encode())
    assert findings(forge, repo, report)[1]["fix_loop"] == ["F1", "F2"]


def test_no_findings_and_items_after_the_summary_are_not_findings(forge, repo):
    report = review(repo, "No findings.\n\n- Reviewed:\n1. `high` `src/app.py:2`: read whole.\n- Limits: none.\n")
    code, result = findings(forge, repo, report)
    assert code == 0 and result["findings"] == 0 and result["fix_loop"] == [], result
    assert result["unread_items"].startswith("Not read as findings: 1 item numbered after Reviewed or Limits"), result
    assert result["unread_items"] in forge.readable.format_pretty(result)
    assert record(report)["findings"] == []


@pytest.mark.parametrize("text", [
    ("- Reviewed: src/app.py.\n  - Callers: none.\n- Limits: none.\n\n1. `high` `src/app.py:2`: equality.\n"
     "   - Quote: `if amount < limit:`\n"),
    "**Limits:** packet only.\n\n1. `high` `src/app.py:2`: equality.\n   - Quote: `if amount < limit:`\n" + LIMITS,
])
def test_a_summary_before_the_findings_is_skipped(forge, repo, text):
    code, result = findings(forge, repo, review(repo, text))
    assert code == 0 and result["fix_loop"] == ["F1"] and "unread_items" not in result, result
    report = review(repo, "- Limits: packet only.\n  - No coverage.\n\nNo findings.\n")
    code, result = findings(forge, repo, report)
    assert code == 0 and result["findings"] == 0, result


EQUALITY = "1. `high` `src/app.py:2`: equality.\n   - Quote: `if amount < limit:`\n"
UNTAGGED = "1. src/app.py has no test.\n\n"  # numbered, citing no line: a finding only outside a label's list


@pytest.mark.parametrize("text, count, fix_loop", [
    ("Reviewed:\n- src/app.py\n\nNo findings.\n", 0, []),
    ("Reviewed:\n- src/app.py:1-4\n\nNo findings.\n", 0, []),  # a bullet, like an item, needs a severity tag
    ("Reviewed:\n1. src/app.py\n   - and its callers\n\n" + EQUALITY, 1, ["F1"]),
    ("**Limits:**\n1. no coverage\n2. packet only\n\n" + EQUALITY, 1, ["F1"]),
    ("**Limits:**\n\n1. no coverage\n2. packet only\n\n" + EQUALITY, 1, ["F1"]),  # the list may follow a blank line
    ("- Reviewed:\n" + EQUALITY, 1, ["F1"]),  # a finding is never the label's list
    ("Reviewed:\n- src/app.py\n  \n" + UNTAGGED + EQUALITY, 2, ["F2"]),  # a line of spaces ends the list
    ("Reviewed:\n- src/app.py\n## Findings\n" + UNTAGGED + EQUALITY, 2, ["F2"]),  # so does any other line
    ("Reviewed:\n- src/app.py\n```text\nlog\n```\n" + UNTAGGED + EQUALITY, 2, ["F2"]),  # or a fence
    ("- Reviewed:\n  - src/app.py\n" + UNTAGGED + EQUALITY, 2, ["F2"]),  # the label's own lines start no list
    ("Limits: packet only.\n" + UNTAGGED + EQUALITY, 2, ["F2"]),  # nor does a label with text
])
def test_a_leading_label_takes_the_list_under_it(forge, repo, text, count, fix_loop):
    code, result = findings(forge, repo, review(repo, text))
    assert code == 0 and result["findings"] == count, result
    assert result["fix_loop"] == fix_loop and "unread_items" not in result, result


def test_runs_stay_with_the_finding_they_confirmed(forge, repo):
    """Checking an unchanged report again keeps its runs, even when a newer parser numbers its findings otherwise."""
    report = review(repo, EQUALITY + "2. `high` `src/app.py:5`: the limit.\n   - Quote: `return limit`\n" + LIMITS)
    assert findings(forge, repo, report)[0] == 0
    assert confirm(forge, repo, report, "F2", *exits(3))[0] == 0
    saved = record(report)
    first, second = saved["findings"]
    first["id"], second["id"] = "F2", "F1"  # as an earlier parser might have numbered the same report
    saved["findings"] = [second, first]
    report.with_name(f"{report.stem}.findings.json").write_text(
        json.dumps(forge.review_findings._summarize(saved)), encoding="utf-8")
    code, result = findings(forge, repo, report)
    assert code == 0 and result["confirmed"] == ["F2"] and result["fix_loop"] == ["F1", "F2"], result


LONG = "the check shows nothing about the code it names, " * 7  # past the 300 characters a record keeps


@pytest.mark.parametrize("tails", [("one", "two"), ("one", "one")], ids=["cut-alike", "identical"])
@pytest.mark.parametrize("ran", ["F1", "F2"])
def test_findings_alike_in_summary_and_place_keep_their_own_runs(forge, repo, tails, ran):
    """Two findings saved with one summary and place, as a record cuts summaries to 300 characters, keep their own
    runs when the unchanged report is checked again: one finding's run never confirms the other."""
    report = review(repo, "".join(f"{number}. `high` `src/app.py:2`: {LONG}{tail}.\n"
                                  for number, tail in enumerate(tails, start=1)) + LIMITS)
    assert findings(forge, repo, report)[1]["fix_loop"] == []  # no evidence, so both unsupported
    first, second = record(report)["findings"]
    assert (first["summary"], first["location"]) == (second["summary"], second["location"])
    assert confirm(forge, repo, report, ran, *exits(1))[0] == 0
    code, result = findings(forge, repo, report)
    assert code == 0 and result["confirmed"] == [ran] and result["fix_loop"] == [ran], result


def test_runs_of_findings_alike_stay_behind_when_their_count_changes(forge, repo):
    """Had an earlier parser read another finding alike in summary and place, which run was whose is unknown: none
    of them is carried over."""
    report = review(repo, f"1. `high` `src/app.py:2`: {LONG}.\n2. `high` `src/app.py:2`: {LONG}.\n" + LIMITS)
    findings(forge, repo, report)
    assert confirm(forge, repo, report, "F1", *exits(1))[0] == 0
    saved = record(report)
    saved["findings"].append({**saved["findings"][0], "id": "F3"})  # as an earlier parser might have read three
    report.with_name(f"{report.stem}.findings.json").write_text(
        json.dumps(forge.review_findings._summarize(saved)), encoding="utf-8")
    code, result = findings(forge, repo, report)
    assert code == 0 and result["confirmed"] == [] and result["fix_loop"] == [], result


def test_a_tagged_bullet_ends_a_leading_label_list_unread(forge, repo):
    """A bullet citing a location with a severity tag ends a leading label's list, as a numbered finding does, but like
    any bullet finding it is never read as one."""
    report = review(repo, "Reviewed:\n- src/app.py\n- `high` `src/app.py:2`: equality.\n\n" + EQUALITY)
    code, result = findings(forge, repo, report)
    assert code == 0 and result["fix_loop"] == ["F1"] and result["unread_items"].startswith("Not read as findings: "
                                                                                           "1 item "), result


def test_bullet_findings_and_headings_end_the_finding_above(forge, repo):
    (repo / "src/other.py").write_text("value = compute(5)\n", encoding="utf-8")
    report = review(repo, (
        "1. `high` `src/app.py:2`: equality.\n   - Quote: `if amount < limit:`\n"
        "- `low` `src/other.py:1`: a finding in another format.\n   - Quote: `value = compute(5)`\n"
        "- **Medium**: src/other.py:1 tagged as a field.\n   - Quote: `value = compute(5)`\n"
        "2. `high` `src/app.py:5`: the limit.\n   - Quote: `return limit`\n"
        "- Evidence: `src/app.py:4` computes it.\n   - Quote: `return limit`\n"
        "## Notes\n   - Quote: `value = compute(5)`\n" + LIMITS))
    code, result = findings(forge, repo, report)
    assert code == 0 and result["fix_loop"] == ["F1", "F2"], result
    assert result["unread_items"].startswith("Not read as findings: 2 items "), result
    assert [item["quotes"] for item in record(report)["findings"]] == [
        [{"text": "if amount < limit:", "found_at": 2}],
        [{"text": "return limit", "found_at": 5}, {"text": "return limit", "found_at": 5}]]


def test_a_heading_indented_up_to_three_spaces_ends_the_finding_above(forge):
    found, _, _ = forge.review_findings.parse("1. `high` `src/app.py:2`: equality.\n   - Quote: `if amount < limit:`\n"
                                              "  ## Notes\n   - Quote: `value = compute(5)`\n")
    assert [item.quotes for item in found] == [["if amount < limit:"]]


def test_quotes_copied_from_a_diff_match_without_added_markers(forge, repo):
    report = review(repo, (
        "1. `high` `src/app.py:2`: equality.\n   - Quote:\n     ```diff\n     +    if amount < limit:\n"
        "     +        return amount\n     ```\n"
        "2. `high` `src/app.py:2`: a removed line is no quote.\n   - Quote: `-    if amount <= limit:`\n"
        "3. `src/app.py:4`: memory use stays high after the loop.\n   - Quote: `+    total = compute(amount, limit)`\n"
        + LIMITS))
    code, result = findings(forge, repo, report)
    assert code == 0 and result["fix_loop"] == ["F1", "F3"] and unsupported(result) == [("F2", ["quote-not-found"])]
    first, _, third = record(report)["findings"]
    assert first["quotes"][0]["found_at"] == 2 and third["quotes"][0]["found_at"] == 4
    assert third["severity"] is None  # a word in the prose is no severity tag


def test_a_plan_at_the_repository_root_checks_the_code_beside_it(forge, repo):
    shutil.copytree(repo / PLAN, repo, dirs_exist_ok=True)  # the plan's own files at the repository root
    shutil.rmtree(repo / "planning")
    commit(repo, "plan at the root")
    folder = repo / "implementation/code_review"
    folder.mkdir(parents=True, exist_ok=True)
    report = folder / "whole-change-review.md"
    report.write_text("1. `high` `src/app.py:2`: equality.\n   - Quote: `if amount < limit:`\n"
                      "2. `high` `sections/index.md:1`: the plan proves nothing.\n   - Quote: `cites the plan.`\n"
                      + LIMITS, encoding="utf-8")
    args = ("--report", str(report), "--planning-dir", str(repo), "--target-dir", str(repo))
    code, result = run(forge, "review-findings", "check", *args)
    assert code == 0 and result["fix_loop"] == ["F1"] and unsupported(result) == [("F2", ["plan-file"])], result
    code, result = run(forge, "review-findings", "confirm", *args, "--finding", "F1", "--", sys.executable, "-c",
                       "open('src/app.py', 'a').write('# edited\\n'); raise SystemExit(1)")
    assert code == 1 and result["error_code"] == "not-confirmed" and "src/app.py" in result["error"], result


def test_confirm_needs_the_check_to_fail_on_its_own(forge, repo):
    report = review(repo, "1. `high` `src/app.py:2`: equality.\n   - Quote: `if amount <= limit:`\n" + LIMITS)
    assert findings(forge, repo, report)[1]["fix_loop"] == []
    for code in (0, 125, 126, 127, 130):  # a pass, escaped children, a command a shell could not run or that never
        # started, a cancelled run
        status, result = confirm(forge, repo, report, "F1", *exits(code))
        assert status == 1 and result["error_code"] == "not-confirmed" and result["status"] == "unsupported", result
        assert result["fix_loop"] == []
    status, result = confirm(forge, repo, report, "F1", *exits(1))
    assert status == 0 and result["status"] == "confirmed" and result["fix_loop"] == ["F1"], result
    finding = record(report)["findings"][0]
    assert [(run["exit_code"], run["confirmed"]) for run in finding["confirmations"]] == [
        (0, False), (125, False), (126, False), (127, False), (130, False), (1, True)]
    assert finding["reasons"] == ["quote-not-found"]  # the check's reasons stay beside the confirmation
    result = findings(forge, repo, report)[1]  # an unchanged report keeps its confirmations
    assert result["fix_loop"] == ["F1"] and result["confirmed"] == ["F1"], result
    report.write_text(report.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    assert findings(forge, repo, report)[1]["fix_loop"] == []  # a changed report starts over


def test_summaries_keep_the_reviewers_words_without_the_severity_tag(forge, repo):
    report = review(repo, (
        "1. `src/app.py:2` **High**: the  limit  wins.\n   - Quote: `if amount < limit:`\n"
        "2. `src/app.py:5` — `low` – high-water mark kept.\n   - Quote: `return limit`\n" + LIMITS))
    result = findings(forge, repo, report)[1]
    assert result["supported"] == ["F1", "F2"] and "Supported: F1, F2" in forge.readable.format_pretty(result), result
    assert [(item["severity"], item["summary"]) for item in record(report)["findings"]] == [
        ("high", "the  limit  wins."), ("low", "high-water mark kept.")]


def test_the_latest_check_decides_and_shows_its_output(forge, repo):
    report = review(repo, (
        "1. `high` `src/app.py:2`: equality.\n   - Quote: `if amount <= limit:`\n"
        "2. `high` `src/app.py:5`: the limit.\n   - Quote: `return limit`\n" + LIMITS))
    findings(forge, repo, report)
    status, result = confirm(forge, repo, report, "F1", "nicodeen-no-such-command")
    assert status == 1 and result["status"] == "unsupported" and "never started" in result["error"], result
    status, result = confirm(forge, repo, report, "F1", sys.executable, "-c",
                             "print('expected 5, got 4'); raise SystemExit(1)")
    assert status == 0 and result["status"] == "confirmed" and result["fix_loop"] == ["F1", "F2"], result
    assert result["output_tail"] == ["expected 5, got 4"], result
    assert result["next_action"].startswith("Check that the output shows the failure F1 names."), result
    assert "Check output:\n  expected 5, got 4" in forge.readable.format_pretty(result)
    # A later pass withdraws a confirmation.
    for finding, status_after, advice in (("F1", "unsupported", "out of the fix loop"),
                                          ("F2", "supported", "verify it before fixing it")):
        assert confirm(forge, repo, report, finding, *exits(1))[1]["status"] == "confirmed"
        status, result = confirm(forge, repo, report, finding, *exits(0))
        assert status == 1 and result["status"] == status_after and advice in result["next_action"], result
    result = findings(forge, repo, report)[1]  # an unchanged report keeps the runs, and the latest still decides
    assert result["fix_loop"] == ["F2"] and result["confirmed"] == [], result


def test_confirm_rejects_timeouts_and_checks_that_edit_sources(forge, repo):
    report = review(repo, (
        "1. `high` `src/app.py:2`: hangs.\n   - Quote: `if amount <= limit:`\n"
        "2. `high` `src/app.py:2`: edits.\n   - Quote: `if amount <= limit:`\n" + LIMITS))
    findings(forge, repo, report)
    status, result = confirm(forge, repo, report, "F1", sys.executable, "-c", "import time; time.sleep(60)",
                             timeout="0.5")
    assert status == 1 and result["outcome"] == "timed_out" and result["status"] == "unsupported", result
    status, result = confirm(forge, repo, report, "F2", sys.executable, "-c",
                             "open('src/app.py', 'a').write('# edited\\n'); raise SystemExit(1)")
    assert status == 1 and result["error_code"] == "not-confirmed" and "src/app.py" in result["error"], result
    assert result["fix_loop"] == []


def test_confirm_spends_the_verification_allowance_and_its_cut_confirms_nothing(forge, repo):
    report = review(repo, "1. `high` `src/app.py:2`: slow.\n   - Quote: `if amount <= limit:`\n" + LIMITS)
    findings(forge, repo, report)
    status, result = run(forge, "review-findings", "confirm", "--report", str(report), "--planning-dir",
                         str(repo / PLAN), "--target-dir", str(repo), "--finding", "F1", "--allowance-seconds", "1",
                         "--",
                         sys.executable, "-c", "import time; time.sleep(30)")
    assert status == 1 and result["outcome"] == "timed_out" and result["error_code"] == "not-confirmed", result
    assert "allowance" in result["error"] and result["allowance"]["limit_seconds"] == 1, result
    runs = record(report)["findings"][0]["confirmations"]
    status, result = confirm(forge, repo, report, "F1", *exits(1))
    assert status == 1 and "exhausted" in result["error"], result  # the check never ran
    assert record(report)["findings"][0]["confirmations"] == runs


MALFORMED = {  # a saved run whose output tail is not text, a report outside the review folder, markup as data
    "malformed": {"confirmations": [{"command": ["x"], "exit_code": 1, "confirmed": True, "stdout_tail": 5}]},
    "outside": {"report": "../../notes.md"}, "absolute": {"report": "/etc/passwd"},
    "id": {"id": "![x](https://example.test/p.png)"}, "severity": {"severity": "<b>high</b>"},
    "reason": {"reasons": ["[docs](https://example.test)"]},
}


@pytest.mark.parametrize("prepare, finding, argv, error", [
    ("none", "F1", exits(1), "unchecked-report"),
    ("checked", "F9", exits(1), "unknown-finding"),
    ("changed", "F1", exits(1), "changed-report"),
    ("checked", "F1", (), "missing-command"),
    ("checked", "F1", None, "missing-command"),
    ("timeout", "F1", exits(1), "invalid-timeout"),
    *((name, "F1", exits(1), "invalid-record") for name in (*MALFORMED, "unplaced", "deep")),
])
def test_confirm_refuses_without_a_current_record_or_a_command(forge, repo, prepare, finding, argv, error):
    report = review(repo, "1. `high` `src/app.py:2`: x.\n   - Quote: `if amount <= limit:`\n" + LIMITS)
    if prepare != "none":
        findings(forge, repo, report)
    if prepare == "changed":
        report.write_text(report.read_text(encoding="utf-8") + "\n", encoding="utf-8")
    if prepare in MALFORMED or prepare == "unplaced":
        saved = record(report)
        change = MALFORMED.get(prepare, {})
        (saved if "report" in change else saved["findings"][0]).update(change)
        if prepare == "unplaced":  # a finding saved with no place at all, not even none, as a hand edit might
            del saved["findings"][0]["location"]
        report.with_name(f"{report.stem}.findings.json").write_text(json.dumps(saved), encoding="utf-8")
    if prepare == "deep":
        report.with_name(f"{report.stem}.findings.json").write_text(DEEP, encoding="utf-8")
    if argv is None:  # the check given without --, as implement-verify refuses it too
        status, result = run(forge, "review-findings", "confirm", "--report", str(report), "--planning-dir",
                             str(repo / PLAN), "--target-dir", str(repo), "--finding", finding, *exits(1))
    else:
        status, result = confirm(forge, repo, report, finding, *argv, timeout="0" if prepare == "timeout" else "60")
    assert status == 1 and result["error_code"] == error, result


@pytest.fixture
def no_lock_wait(forge, monkeypatch):
    """A held lock refuses at once rather than after the full wait; returns the unpatched lock."""
    lock = forge.storage.file_lock
    monkeypatch.setattr(forge.storage, "file_lock", lambda path, timeout_seconds=0: lock(path, timeout_seconds=0))
    return lock


def test_a_check_never_waits_on_a_running_capture(forge, repo, no_lock_wait):
    report = review(repo, EQUALITY + LIMITS)
    with forge.verification.verification_lock(repo / PLAN):  # as a capture holds it for its whole run
        status, result = findings(forge, repo, report)
    assert status == 0 and result["supported"] == ["F1"], result
    assert record(report)["findings"][0]["status"] == "supported"


PENDING = {"version": 1, "source": "captured", "outcome": "pending"}
COMPLETED = "2026-01-01T00:00:00+00:00"


@pytest.mark.parametrize("name, receipt, locked", [
    (f"{SECTION}.json", PENDING, True),
    (f"{SECTION}.json", PENDING, False),  # its capture stopped: no command holds the plan's lock
    (f"history/{SECTION}/0.json", PENDING, True),  # archived copies never end
    (f"journeys/{SECTION}/history/case-J1/0.json", PENDING, True),
    (f"{SECTION}.json", {**PENDING, "source": "attestation"}, True),  # as manual evidence is first saved
    (f"{SECTION}.json", {**PENDING, "completed_at": COMPLETED}, True),
], ids=["running", "stopped", "archived", "archived-journey", "manual", "completed"])
def test_a_check_never_waits_but_refuses_a_receipt_still_being_captured(forge, repo, monkeypatch, no_lock_wait, name,
                                                                        receipt, locked):
    """A capture writes its receipt as pending until it ends: no verdict yet, so neither supported nor invalid. The
    check tries the plan's lock once, never waiting, as a capture or another plan command may hold it; a pending
    receipt no command can still write is no run, as before."""
    cited = f"{PLAN}/implementation/verification/{name}"
    (repo / cited).parent.mkdir(parents=True, exist_ok=True)
    (repo / cited).write_text(json.dumps(receipt), encoding="utf-8")
    report = review(repo, f"{EQUALITY}   - Receipt: `{cited}`\n" + LIMITS)
    waits, zero_wait = [], forge.storage.file_lock

    def file_lock(path: Path, timeout_seconds: float = forge.storage.LOCK_WAIT_SECONDS):
        waits.append((path.name, timeout_seconds))
        return zero_wait(path)

    with contextlib.ExitStack() as held:
        if locked:
            held.enter_context(forge.verification.verification_lock(repo / PLAN))
        monkeypatch.setattr(forge.storage, "file_lock", file_lock)
        status, result = findings(forge, repo, report)
    probed = name == f"{SECTION}.json" and receipt == PENDING
    assert [wait for lock, wait in waits if lock == ".mutable-state"] == ([0] if probed else []), waits
    if probed and locked:
        assert status == 1 and result["error_code"] == "capture-running" and cited in result["error"], result
        assert "verification lock" in result["error"], result
        assert not report.with_name(f"{report.stem}.findings.json").exists()
    else:
        assert status == 0 and unsupported(result) == [("F1", ["invalid-receipt"])], result


@pytest.mark.parametrize("when", ["check", "confirm", "after the run"])
def test_checks_and_confirms_take_turns_on_the_record_lock(forge, repo, monkeypatch, no_lock_wait, when):
    """Each reads and saves a findings record only under its lock; a refusal after confirm's run still shows it."""
    report = review(repo, EQUALITY + LIMITS)
    findings(forge, repo, report)
    path, capture = report.with_name(f"{report.stem}.findings.json"), forge.verification.run_check
    saved = path.read_bytes()
    with contextlib.ExitStack() as held:
        def hold_the_record(*args):
            held.enter_context(no_lock_wait(path))
            return capture(*args)

        if when == "after the run":
            monkeypatch.setattr(forge.verification, "run_check", hold_the_record)
        else:
            held.enter_context(no_lock_wait(path))
        status, result = (findings(forge, repo, report) if when == "check"
                          else confirm(forge, repo, report, "F1", *exits(1)))
    assert status == 1 and f"{path.name}.lock" in result["error"], result
    assert path.read_bytes() == saved
    assert ("exit_code" in result) == (when == "after the run"), result


def test_checks_and_confirms_take_turns_reading_the_record(forge, repo, monkeypatch, no_lock_wait):
    """Every read of a findings record happens under its lock, so none sees a record another check is saving."""
    report = review(repo, EQUALITY + LIMITS)
    findings(forge, repo, report)
    path, load, reads = report.with_name(f"{report.stem}.findings.json"), forge.review_findings.load_record, []

    def load_record(record: Path) -> dict:
        with pytest.raises(TimeoutError), no_lock_wait(record, timeout_seconds=0):
            pass
        reads.append(record)
        return load(record)

    monkeypatch.setattr(forge.review_findings, "load_record", load_record)
    assert findings(forge, repo, report)[0] == 0
    assert confirm(forge, repo, report, "F1", *exits(1))[0] == 0
    assert reads == [path] * 3  # the record check replaces, and confirm's before and after its run


@pytest.mark.parametrize("link", ["symbolic", "dangling", "hard"])
@pytest.mark.parametrize("command", ["check", "confirm"])
def test_checks_and_confirms_take_turns_only_on_a_safe_record_lock(forge, repo, link, command):
    """A link at the record's lock file could make a check and a confirm lock different files, and taking the lock
    would write through it, outside the plan."""
    report = review(repo, EQUALITY + LIMITS)
    findings(forge, repo, report)
    path = report.with_name(f"{report.stem}.findings.json")
    saved, lock, other = path.read_bytes(), path.with_name(f"{path.name}.lock"), repo.parent / "elsewhere.lock"
    if link != "dangling":
        other.write_bytes(b"")
    lock.unlink(missing_ok=True)
    try:
        lock.hardlink_to(other) if link == "hard" else lock.symlink_to(other)
    except OSError:
        pytest.skip(f"this system cannot make {link} links")
    status, result = (findings(forge, repo, report) if command == "check"
                      else confirm(forge, repo, report, "F1", *exits(1)))
    assert status == 1 and "Unsafe verification path" in result["error"], result
    assert path.read_bytes() == saved
    assert other.read_bytes() == b"" if link != "dangling" else not other.exists()


TWO = EQUALITY + "2. `high` `src/app.py:5`: the limit.\n   - Quote: `return limit`\n" + LIMITS
CHANGED = "1. `high` `src/app.py:4`: compute.\n   - Quote: `total = compute(amount, limit)`\n" + LIMITS
# Two findings alike but for their place, and two alike but for their summary.
TWINS = EQUALITY + "2. `high` `src/app.py:5`: equality.\n   - Quote: `return limit`\n" + LIMITS
NEIGHBOURS = EQUALITY + "2. `high` `src/app.py:2`: the bound.\n   - Quote: `if amount < limit:`\n" + LIMITS
LIMIT = "`high` `src/app.py:5`: the limit.\n   - Quote: `return limit`\n"
ALIKE = EQUALITY + f"2. {LIMIT}3. {LIMIT}" + LIMITS  # two findings alike in summary and place


@pytest.mark.parametrize("text, finding, during, code, saved", [
    (EQUALITY + LIMITS, "F1", "check", 0, [("equality.", [], [1])]),
    (EQUALITY + LIMITS, "F1", CHANGED, 1, [("compute.", [], [])]),
    (EQUALITY + LIMITS, "F1", "No findings.\n" + LIMITS, 1, []),
    (EQUALITY + LIMITS, "F1", "delete", 1, [("equality.", [], [])]),
    (EQUALITY + LIMITS, "F1", "edit", 1, [("equality.", [], [])]),
    (EQUALITY + LIMITS, "F1", "unsupport", 0, [("equality.", ["quote-not-found"], [1])]),
    (TWO, "F2", "renumber", 1, [("the limit.", [], []), ("equality.", [], [])]),
    (TWINS, "F2", "renumber", 1, [("equality.", [], []), ("equality.", [], [])]),
    (NEIGHBOURS, "F2", "renumber", 1, [("the bound.", [], []), ("equality.", [], [])]),
    (ALIKE, "F2", "drop", 1, [("the limit.", [], []), ("the limit.", [], [])]),
], ids=["unchanged", "changed", "emptied", "deleted", "edited", "saved-again", "renumbered", "renumbered-twins",
        "renumbered-neighbours", "renumbered-alike"])
def test_confirm_saves_its_run_only_to_the_report_it_ran_for(forge, repo, monkeypatch, no_lock_wait, text, finding,
                                                              during, code, saved):
    """A check can save the record while confirm's check runs. The run is saved to the record read again, and only
    while it holds the same finding of the unchanged report; otherwise confirm refuses and keeps that record."""
    report = review(repo, text)
    findings(forge, repo, report)
    path, capture = report.with_name(f"{report.stem}.findings.json"), forge.verification.run_check

    def during_the_run(*args):
        if during == "delete":
            report.unlink()
        elif during == "edit":  # no check saved the record again
            report.write_bytes(report.read_bytes() + b"\n")
        elif during in ("unsupport", "renumber", "drop"):  # as a check by another runtime might save it
            kept = record(report)
            first = kept["findings"][0]
            if during == "unsupport":
                first.update(status="unsupported", reasons=["quote-not-found"])
            elif during == "drop":  # its first finding unread, so the second of two alike is now F2
                kept["findings"] = [{**item, "id": f"F{number}"}
                                    for number, item in enumerate(kept["findings"][1:], start=1)]
            else:
                second = kept["findings"][1]
                first["id"], second["id"] = "F2", "F1"
                kept["findings"] = [second, first]
            path.write_text(json.dumps(forge.review_findings._summarize(kept)), encoding="utf-8")
        else:
            if during != "check":
                report.write_text(during, encoding="utf-8")
            assert findings(forge, repo, report)[0] == 0
        return capture(*args)

    monkeypatch.setattr(forge.verification, "run_check", during_the_run)
    status, result = confirm(forge, repo, report, finding, *exits(1))
    assert status == code and (code == 0 or result["error_code"] == "changed-report"), result
    assert result["exit_code"] == 1, result  # the run's result shows even when it is not saved
    assert [(item["summary"], item["reasons"], [run["exit_code"] for run in item["confirmations"]])
            for item in record(report)["findings"]] == saved


def test_reviewer_and_provider_guide_send_findings_through_the_check(forge):
    reviewer = " ".join((ROOT / "agents/reviewer.md").read_text(encoding="utf-8").split())
    assert "- Quote:" in reviewer and "- Receipt:" in reviewer and "unsupported" in reviewer
    for instruction in (reviewer, forge.providers.REVIEW_INSTRUCTION):  # both reviewers quote the file, not a diff
        assert "without diff markers" in instruction and "nearest line that remains" in instruction, instruction
    guide = (ROOT / "skills/nicodeen/references/providers.md").read_text(encoding="utf-8")
    text = " ".join(guide.split())
    assert "fix_loop" in text and "disputed as unsupported" in text and "never fix it unless" in text
    commands = re.findall(r'zagrosi_skills\.py" (review-findings [^\n]+)', guide)
    assert {shlex.split(command)[1] for command in commands} == {"check", "confirm"}
    parser = forge.cli.build_parser()
    for command in commands:
        parser.parse_args(shlex.split(command.replace("{check argv}", "pytest -q")))


def test_guides_dispute_only_reviews_that_cannot_be_read(forge):
    """Every guide disputes a whole review only when check cannot read findings in it; other refusals mean saving it
    where and as the error says."""
    for name in ("skills/implement/references/finish-review.md", "skills/nicodeen/references/providers.md",
                 "docs/review-packet.md"):
        text = " ".join((ROOT / name).read_text(encoding="utf-8").split())
        assert "`unparsed-report`" in text and "provider review that did not succeed" in text, name
        assert "save the review where and as the error says and check it again" in text, name


@pytest.mark.parametrize("argv", [
    (sys.executable, "no-probe-file.py"),
    (sys.executable, "-c", "raise SystemExit(1)"),
    (sys.executable, "-c", "print('something else failed'); raise SystemExit(1)"),
])
def test_unbound_failure_never_promotes_a_finding(forge, repo, argv):
    report = review(repo, "1. High: equality at the limit.\n" + LIMITS)
    assert findings(forge, repo, report)[1]["unsupported"]
    code, result = run(forge, "review-findings", "confirm", "--report", str(report), "--planning-dir",
                       str(repo / PLAN), "--target-dir", str(repo), "--finding", "F1", "--", *argv)
    assert code == 1 and result["error_code"] == "not-confirmed", result
    assert result["fix_loop"] == [] and result["status"] == "unsupported"
    saved = record(report)["findings"][0]
    assert saved["status"] == "unsupported" and not saved["confirmations"][-1]["confirmed"]
    assert findings(forge, repo, report)[1]["fix_loop"] == []


@pytest.mark.parametrize("argv", [
    (sys.executable, "no-probe-file.py"),
    (sys.executable, "-c", "raise SystemExit(1)"),
    (sys.executable, "-c", "raise SystemExit('unexpected 5, got 4')"),
    (sys.executable, "-c", "print('expected 5, got 4'); import no_such_module_here"),
    (sys.executable, "-c", "print('expected 5, got 4'); open('.')"),
    (sys.executable, "-c", "import sys, atexit; print('expected 5, got 4'); "
                           "atexit.register(print, 'x' * 2800, file=sys.stderr); import no_such_module_here"),
    (sys.executable, "-c", "print('expected 5, got 4'); raise SystemExit('usage: check ARG')"),
    (sys.executable, "-c", "print('expected 5, got 4'); raise SystemExit(\"python: can't open file 'miss.py'\")"),
])
def test_expected_diagnostic_must_match_a_complete_product_failure_line(forge, repo, argv):
    report = review(repo, "1. High: equality at the limit.\n" + LIMITS)
    findings(forge, repo, report)
    assert confirm(forge, repo, report, "F1", *exits(1))[1]["fix_loop"] == ["F1"]
    code, result = confirm(forge, repo, report, "F1", *argv)
    assert code == 1 and result["error_code"] == "not-confirmed", result
    assert result["fix_loop"] == [] and result["status"] == "unsupported"
    assert findings(forge, repo, report)[1]["confirmed"] == []


def test_legacy_runs_stay_readable_but_need_a_fresh_diagnostic(forge, repo):
    report = review(repo, "1. High: equality at the limit.\n" + LIMITS)
    findings(forge, repo, report)
    assert confirm(forge, repo, report, "F1", *exits(1))[0] == 0
    saved = record(report)
    previous = saved["findings"][0]["confirmations"][-1]
    assert previous.pop("expect_failure") == "expected 5, got 4"
    path = report.with_name(f"{report.stem}.findings.json")
    path.write_text(json.dumps(saved))
    assert forge.review_findings.load_record(path)["fix_loop"] == []
    assert findings(forge, repo, report)[1]["fix_loop"] == []
    assert record(report)["findings"][0]["confirmations"] == [previous]
    assert confirm(forge, repo, report, "F1", *exits(1))[1]["fix_loop"] == ["F1"]


@pytest.mark.parametrize("value", ["", "   ", "failure", "a diagnostic\non two lines", "x" * 501,
                                    "unexpected spaces ", "[REDACTED]"])
def test_expected_diagnostic_rejects_ambiguous_lines_before_capture(forge, repo, value):
    report = review(repo, "1. High: equality at the limit.\n" + LIMITS)
    findings(forge, repo, report)
    status, result = confirm(forge, repo, report, "F1", *exits(1), expected=value)
    assert status == 1 and result["error_code"] == "invalid-diagnostic"
    assert record(report)["findings"][0]["confirmations"] == []
