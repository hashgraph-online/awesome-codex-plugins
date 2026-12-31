"""Acceptance tests for the lesson store, selection, and final implement postflight."""

import json
import re
import sys

import pytest

from forge_test_helpers import MANUAL_WAIVER, ROOT, declare_test_command, load_zagrosi_module
from test_compact_plan import SECTION, make_plan


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


@pytest.fixture
def cli(forge, capsys):
    def invoke(*args):
        code = forge.entrypoint.main([str(arg) for arg in args])
        return code, json.loads(capsys.readouterr().out)

    return invoke


def write(target, relative, text):
    path = target / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))
    return path


def lesson(title, *metadata, applies="a delivery changes", retires="delivery is automated"):
    return "\n".join((f"## {title}", *metadata, f"applies_when: {applies}", f"retire_when: {retires}", ""))


def entries(label, count):
    return "".join(lesson(f"{label} {number}") for number in range(1, count + 1))


def pad_to_bytes(text, size):
    """Extend the last retirement condition to an exact UTF-8 file size."""
    remaining = size - len(text.encode("utf-8"))
    assert remaining >= 0
    return text.removesuffix("\n") + "é" * (remaining // 2) + "x" * (remaining % 2) + "\n"


# nicodeen-req: REQ-001
@pytest.mark.parametrize("state", [".nicodeen", ".forge"])
def test_file_limits_are_inclusive_and_independent(forge, tmp_path, state):
    root = write(tmp_path, f"{state}/lessons.md", pad_to_bytes(entries("Catalogue", 30), 12_000))
    jobs = write(tmp_path, f"{state}/lessons/jobs.md", pad_to_bytes(entries("Delivery", 30), 12_000))
    short_text = entries("Facturation", 2)
    billing = write(tmp_path, f"{state}/lessons/billing.md", short_text)
    write(tmp_path, f"{state}/lessons/nested/other.md", lesson("Nested file"))
    write(tmp_path, f"{state}/lessons/other.py", lesson("Wrong extension"))
    write(tmp_path, f"{state}/other.md", lesson("Outside the lessons folder"))

    report = forge.lessons.check(tmp_path)
    short_bytes = len(short_text.encode("utf-8"))
    assert report["success"] is True and report["problems"] == []
    assert (report["entries"], report["bytes"]) == (62, 24_000 + short_bytes)
    actual = [(tmp_path / item["path"], item["entries"], item["bytes"]) for item in report["files"]]
    assert sorted(actual) == sorted([(root, 30, 12_000), (jobs, 30, 12_000), (billing, 2, short_bytes)])


# nicodeen-req: REQ-001
@pytest.mark.parametrize("relative", ["lessons.md", "lessons/jobs.md"])
@pytest.mark.parametrize(("count", "size"), [(31, None), (1, 12_001)], ids=["entry-limit", "byte-limit"])
def test_one_file_over_its_limit_is_reported(forge, tmp_path, relative, count, size):
    text = entries("Delivery", count)
    if size is not None:
        text = pad_to_bytes(text, size)
    write(tmp_path, f".nicodeen/{relative}", text)

    report = forge.lessons.check(tmp_path)
    assert report is not None, relative
    assert report["success"] is False
    assert report["problems"]
    assert (report["entries"], report["bytes"]) == (count, len(text.encode("utf-8")))


# nicodeen-req: REQ-001
def test_folder_entry_problem_starts_with_its_source_path(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", lesson("Label deliveries"))
    jobs = write(tmp_path, ".nicodeen/lessons/jobs.md", "## Retry once\napplies_when: a job is rescheduled\n")

    report = forge.lessons.check(tmp_path)
    assert report["success"] is False
    jobs_path = next(item["path"] for item in report["files"] if tmp_path / item["path"] == jobs)
    assert any(problem.startswith(jobs_path) for problem in report["problems"])


# nicodeen-req: REQ-001
@pytest.mark.parametrize("first", ["lessons.md", "lessons/dispatch.md"])
def test_two_files_cannot_declare_the_same_id(forge, tmp_path, first):
    write(tmp_path, f".nicodeen/{first}", lesson("First policy", "id: approval", "level: MUST"))
    other = ".nicodeen/lessons/jobs.md"
    write(tmp_path, other, lesson("Second policy", "id: approval", "level: SHOULD"))

    report = forge.lessons.check(tmp_path)
    assert report is not None
    assert report["success"] is False and report["problems"]

    write(tmp_path, other, lesson("Second policy", "id: review", "level: SHOULD"))
    corrected = forge.lessons.check(tmp_path)
    assert corrected["success"] is True and corrected["problems"] == []


# nicodeen-req: REQ-001
@pytest.mark.parametrize(("state", "catalogue"), [
    (".nicodeen", "lessons.md"), (".forge", "lessons.md"), (".nicodeen", "lessons/catalogue.md"),
])
def test_rule_loader_preserves_the_file_of_each_rule(forge, tmp_path, state, catalogue):
    index = write(tmp_path, f"{state}/{catalogue}", lesson("Check totals", "id: totals", "level: MUST"))
    jobs = write(tmp_path, f"{state}/lessons/jobs.md", lesson("Retry once", "id: retry", "level: SHOULD"))
    billing = write(tmp_path, f"{state}/lessons/billing.md", lesson("Bind receipts", "id: bind", "level: MUST"))
    ignored = lesson("Ignore sample", "id: sample", "level: MUST")
    write(tmp_path, f"{state}/lessons/examples/sample.md", ignored)
    write(tmp_path, f"{state}/lessons/sample.txt", ignored)

    rules, warnings = forge.rule_sources.load(tmp_path)
    assert warnings == []
    actual = [(rule["id"], tmp_path / rule["source"]) for rule in rules]
    assert sorted(actual) == sorted([("totals", index), ("retry", jobs), ("bind", billing)])


# nicodeen-req: REQ-004
@pytest.mark.parametrize("state", [".nicodeen", ".forge"])
def test_single_file_keeps_the_original_report_shape(forge, tmp_path, state):
    text = lesson("Verify café labels")
    write(tmp_path, f"{state}/lessons.md", text)

    report = forge.lessons.check(tmp_path)
    assert report["success"] is True and report["problems"] == []
    assert (report["entries"], report["bytes"]) == (1, len(text.encode("utf-8")))
    assert "files" not in report


def select(cli, target, *args):
    code, report = cli("lessons", "select", "--target-dir", target, *args)
    assert code == 0, report
    assert report["success"] is True
    assert report["status"] in {"all", "selected", "none"}
    assert {"touched", "omitted", "warnings"} <= report.keys()
    assert {"files", "lessons"} <= report["store"].keys()
    for item in report["lessons"]:
        assert {"title", "source", "line", "text", "match"} <= item.keys()
    assert report["budget"] == 12_000
    assert report["used"] == sum(len(item["text"].encode("utf-8")) for item in report["lessons"])
    assert report["used"] <= report["budget"]
    return report


# nicodeen-req: REQ-002
@pytest.mark.parametrize(("state", "catalogue", "args"), [
    (".nicodeen", "lessons.md", ()),
    (".forge", "lessons.md", ()),
    (".nicodeen", "lessons/catalogue.md", ("--words", "inventory is counted")),
])
def test_select_returns_every_fitting_lesson_with_its_text_and_location(cli, tmp_path, state, catalogue, args):
    labels = lesson("Café labels", applies="café ink changes", retires="the printer calibrates itself")
    stock = lesson("Check stock", applies="inventory is counted", retires="the new counter ships")
    jobs_text = lesson("Queue work", "id: queue", "level: SHOULD",
                       applies="workers start", retires="the queue drains automatically")
    index = write(tmp_path, f"{state}/{catalogue}", "# Lessons\n\n" + labels + "\n" + stock)
    jobs = write(tmp_path, f"{state}/lessons/jobs.md", jobs_text)
    write(tmp_path, f"{state}/lessons/archive/sample.md", lesson("Archived sample"))
    write(tmp_path, f"{state}/lessons/sample.txt", lesson("Text sample"))

    report = select(cli, tmp_path, *args)
    assert report["status"] == "all"
    assert (report["store"]["files"], report["store"]["lessons"]) == (2, 3)
    assert report["touched"] == [] and not report["omitted"] and report["warnings"] == []
    expected = {
        "Café labels": (index, 3, "café ink changes", "the printer calibrates itself"),
        "Check stock": (index, 7, "inventory is counted", "the new counter ships"),
        "Queue work": (jobs, 1, "workers start", "the queue drains automatically"),
    }
    assert sorted(item["title"] for item in report["lessons"]) == sorted(expected)
    for item in report["lessons"]:
        source, line, applies, retires = expected[item["title"]]
        assert (tmp_path / item["source"], item["line"]) == (source, line)
        assert applies in item["text"] and retires in item["text"]
        for other, (_, _, other_condition, _) in expected.items():
            if other != item["title"]:
                assert other_condition not in item["text"]


# nicodeen-req: REQ-002
def test_both_touched_paths_rank_ahead_of_a_word_match(cli, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", lesson("Handbook terminology", "id: manual", "level: SHOULD",
                                                 "paths: docs/**"))
    write(tmp_path, ".nicodeen/lessons/jobs.md", lesson("Queue retries", "id: retry", "level: SHOULD",
                                                       "paths: jobs/**"))
    write(tmp_path, ".nicodeen/lessons/billing.md", lesson("Invoice totals", "id: total", "level: SHOULD",
                                                          "paths: billing/**"))
    retry = write(tmp_path, "jobs/retry.py", "")
    invoice = write(tmp_path, "billing/invoice.py", "")

    report = select(cli, tmp_path, "--touched", "jobs/retry.py", "--touched", "billing/invoice.py",
                    "--words", "Handbook terminology")
    assert report["status"] == "all"
    assert {tmp_path / path for path in report["touched"]} == {retry, invoice}
    titles = [item["title"] for item in report["lessons"]]
    assert set(titles[:2]) == {"Queue retries", "Invoice totals"}
    assert titles[2:] == ["Handbook terminology"]


# nicodeen-req: REQ-002
def test_over_budget_selection_counts_utf8_and_keeps_the_path_match(cli, tmp_path):
    word_condition = "the ledger needs reconciliation " + "à" * 3_200
    job_condition = "the worker retries " + "é" * 3_200
    write(tmp_path, ".nicodeen/lessons.md", lesson("Ledger reconciliation", applies=word_condition))
    write(tmp_path, ".nicodeen/lessons/jobs.md", lesson("Retry worker", "id: worker", "level: SHOULD",
                                                       "paths: jobs/**", applies=job_condition))
    write(tmp_path, "jobs/worker.py", "")

    report = select(cli, tmp_path, "--words", "ledger reconciliation", "--touched", "jobs/worker.py")
    assert report["status"] == "selected"
    assert (report["store"]["files"], report["store"]["lessons"]) == (2, 2)
    assert [item["title"] for item in report["lessons"]] == ["Retry worker"]
    assert job_condition in report["lessons"][0]["text"]
    assert report["omitted"]


# nicodeen-req: REQ-002
def test_selection_includes_both_texts_at_exactly_the_byte_budget(cli, tmp_path):
    files = [(".nicodeen/lessons.md", lesson("Count stock")), (".nicodeen/lessons/jobs.md", lesson("Label jobs"))]
    for path, text in files:
        write(tmp_path, path, text)
    initial = select(cli, tmp_path)
    assert initial["status"] == "all" and len(initial["lessons"]) == 2

    # Measure the returned text so either convention for the final newline works.
    available = 12_000 - initial["used"]
    for (path, text), extra in zip(files, (available // 2, available - available // 2)):
        write(tmp_path, path, pad_to_bytes(text, len(text.encode("utf-8")) + extra))

    full = select(cli, tmp_path)
    assert (full["status"], full["used"]) == ("all", 12_000)
    assert sorted(item["title"] for item in full["lessons"]) == ["Count stock", "Label jobs"]
    assert not full["omitted"]


# nicodeen-req: REQ-002
def test_words_alone_select_the_matching_lesson_when_only_one_fits(cli, tmp_path):
    for path, title in [("lessons.md", "Cobalt manifests"), ("lessons/jobs.md", "Saffron receipts")]:
        write(tmp_path, f".nicodeen/{path}", lesson(title, applies=title + " " + "é" * 3_200))

    for query in ("Cobalt manifests", "Saffron receipts"):
        report = select(cli, tmp_path, "--words", query)
        assert report["status"] == "selected" and report["touched"] == []
        assert [item["title"] for item in report["lessons"]] == [query]


# nicodeen-req: REQ-002
def test_superseded_and_incomplete_lessons_never_reach_the_selection(cli, tmp_path):
    old = lesson("Retired queue check", "id: former", "level: SHOULD", "paths: jobs/**", "superseded_by: current")
    write(tmp_path, ".nicodeen/lessons.md", old)
    current = lesson("Current queue check", "id: current", "level: SHOULD", "paths: jobs/**")
    missing_retirement = "## Missing retirement\nid: incomplete\npaths: jobs/**\napplies_when: the queue grows\n"
    write(tmp_path, ".nicodeen/lessons/jobs.md", current + missing_retirement)
    write(tmp_path, ".nicodeen/lessons/incomplete.md",
          "## Missing trigger\nretire_when: workers stop\n" + lesson("Undefined level", "id: invalid", "level:"))
    write(tmp_path, "jobs/retry.py", "")

    report = select(cli, tmp_path, "--touched", "jobs/retry.py", "--words", "Retired queue check")
    assert [item["title"] for item in report["lessons"]] == ["Current queue check"]


# nicodeen-req: REQ-002
def test_empty_store_selects_none(cli, tmp_path):
    report = select(cli, tmp_path)
    assert report["status"] == "none"
    assert (report["store"]["files"], report["store"]["lessons"]) == (0, 0)
    assert report["lessons"] == [] and report["used"] == 0 and not report["omitted"]


# nicodeen-req: REQ-002
@pytest.mark.parametrize("form", ["relative", "absolute"])
def test_an_outside_touched_path_fails_even_after_an_inside_one(cli, tmp_path, form):
    target = tmp_path / "project"
    write(target, ".nicodeen/lessons.md", lesson("Check delivery"))
    write(target, "inside.py", "")
    outside = write(tmp_path, "project-other/outside.py", "")
    path = "../project-other/outside.py" if form == "relative" else outside

    code, report = cli("lessons", "select", "--target-dir", target, "--touched", "inside.py", "--touched", path)
    assert code == 1
    assert report["error_code"] == "rules-path-outside"


@pytest.fixture
def captured_project(cli, tmp_path):
    target = tmp_path / "repo"
    planning = make_plan(tmp_path / "plan")
    write(target, "src/labels.py", "def normalize(label):\n    return label.strip()\n")
    write(target, "tests/test_labels.py",
          "import unittest\n\nfrom src.labels import normalize\n\n\n"
          "class LabelTest(unittest.TestCase):\n"
          "    def test_edges(self):\n        self.assertEqual(normalize(' A  B '), 'A  B')\n")
    suite = (sys.executable, "-m", "unittest", "discover", "-s", "tests")
    declare_test_command(planning, *suite)
    sections = planning / "sections"
    for args in (
        ("implement-setup", "--sections-dir", sections, "--target-dir", target, "--flight", "off"),
        ("implement-record-section", "--sections-dir", sections, "--target-dir", target, "--section", SECTION,
         "--review-status", "pass", "--flight", "off", "--verification-source", "attestation",
         "--verification-outcome", "passed", "--verification", "Label edges checked", *MANUAL_WAIVER),
    ):
        code, result = cli(*args)
        assert code == 0, result
    code, receipt = cli("implement-verify", "--planning-dir", planning, "--target-dir", target, "--", *suite)
    assert code == 0 and receipt["outcome"] == "passed", receipt
    return target, planning


def postflight(cli, target, planning):
    return cli("postflight", "--phase", "implement", "--planning-dir", planning, "--sections-dir", planning / "sections",
               "--target-dir", target, "--depth", "lean", "--flight", "strict")


# nicodeen-req: REQ-003
def test_adding_a_markdown_lesson_after_capture_passes_the_lessons_gate(cli, captured_project):
    target, planning = captured_project
    write(target, ".nicodeen/lessons/jobs.md", lesson("Queue retries"))

    code, report = postflight(cli, target, planning)
    assert code == 0 and report["success"] is True, report.get("blocking_gates")
    assert "lessons" in {gate["name"] for gate in report["gates"]}


# nicodeen-req: REQ-003
def test_adding_python_beside_lessons_after_capture_blocks_integration(cli, captured_project):
    target, planning = captured_project
    write(target, ".nicodeen/lessons/jobs.py", "RETRY_LIMIT = 4\n")

    code, report = postflight(cli, target, planning)
    assert code == 1 and report["success"] is False
    assert "integration-verification" in report["blocking_gates"]


# nicodeen-req: REQ-005
def test_lessons_guide_documents_the_selection_command():
    guide = (ROOT / "docs/lessons.md").read_text(encoding="utf-8")
    visible = re.sub(r"<!--.*?-->", "", guide, flags=re.DOTALL)
    assert re.search(r"(?<![\w-])lessons\s+select(?![\w-])", visible)
# nicodeen-sealed: nicodeen-canary-22e8e045fe4bfbc5dd9c015cc7618fa9
