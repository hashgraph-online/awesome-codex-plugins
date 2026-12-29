"""Exercise path-scoped selection through nicodeen's public command."""

import json
import socket
import subprocess

import pytest

from forge_test_helpers import load_zagrosi_module
from sealed_rule_support import cli, git, make_git, make_plan, setup_run, write
from test_compact_plan import SECTION


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


def lesson(rule_id, title, level=None, paths=None):
    fields = [f"## {title}", f"id: {rule_id}"]
    if level:
        fields.append(f"level: {level}")
    if paths:
        fields.append(f"paths: {paths}")
    fields.extend(("applies_when: reviewing changes", "retire_when: superseded"))
    return "\n".join(fields) + "\n\n"


def put_lessons(target, *entries):
    write(target, ".nicodeen/lessons.md", "".join(entries))


def select(forge, capsys, *args):
    code, report = cli(forge, capsys, "rules", "select", *args)
    assert code == 0, report
    assert report["success"] is True
    return report


def ids(rows):
    return [row["id"] for row in rows]


# nicodeen-req: REQ-004
def test_binding_scope_depth_level_source_and_line_rank(forge, capsys, tmp_path):
    put_lessons(
        tmp_path,
        lesson("ADVICE", "Review inputs", paths="src/jobs/**"),
        lesson("SHOULD", "Check boundaries", "SHOULD", "src/jobs/**"),
        lesson("SHOULD-NOT", "Keep limits", "SHOULD NOT", "src/jobs/**"),
        lesson("BROAD", "Handle errors", "MUST NOT", "src/**"),
        lesson("Z-FIRST", "Keep receipts", "MUST", "src/jobs/**"),
        lesson("A-SECOND", "Store receipts", "MUST", "src/jobs/**"),
        lesson("DEEP-NOT", "Reject drift", "MUST NOT", "src/**, src/jobs/**"),
        lesson("QUEUE", "Queue policy", "MUST"),
    )
    for name, rule_id in [("z", "FILE-Z"), ("a", "FILE-A")]:
        write(
            tmp_path, f".actual/rules/{name}.md",
            "---\nmetadata:\n  scope:\n    paths: [src/jobs/**]\n---\n"
            f"### Rules\n- **{rule_id}** MUST: Preserve receipts.\n",
        )
    write(tmp_path, "docs/adr/0010-queue-policy.md", "# Queue policy\n\n## Decision\nUse a bounded queue.\n")
    report = select(forge, capsys, "--target-dir", str(tmp_path), "--limit", "50",
                    "--words", "queue policy", "--touched", "src/jobs/send.py")

    assert report["status"] == "selected"
    assert report["warnings"] == report["omitted"] == []
    rows = report["rules"]
    assert ids(rows) == [
        "DEEP-NOT", "Z-FIRST", "A-SECOND", "FILE-A", "FILE-Z", "BROAD",
        "QUEUE", "ADR-0010", "SHOULD-NOT", "SHOULD", "ADVICE",
    ]
    assert [row["level"] for row in rows] == [
        "MUST NOT", "MUST", "MUST", "MUST", "MUST", "MUST NOT",
        "MUST", "MUST", "SHOULD NOT", "SHOULD", None,
    ]
    assert [row["verdict_required"] for row in rows] == [True] * 8 + [False] * 3
    assert rows[0]["source"] == ".nicodeen/lessons.md"
    assert rows[1]["line"] < rows[2]["line"]
    assert rows[0]["match"] == {
        "by": "path", "pattern": "src/jobs/**", "file": "src/jobs/send.py", "depth": 2,
    }
    assert rows[5]["match"]["depth"] == 1
    for row in rows:
        assert isinstance(row["line"], int) and row["line"] > 0
        assert isinstance(row["text"], str) and row["text"].strip()


# nicodeen-req: REQ-004
def test_first_matching_file_is_sorted_and_exclusions_override_includes(forge, capsys, tmp_path):
    put_lessons(tmp_path, lesson("PAYMENT", "Payment policy", "MUST",
                                 "src/**, src/jobs/**, !src/archive/**"))
    report = select(forge, capsys, "--target-dir", str(tmp_path),
                    "--touched", "src/jobs/send.py", "--touched", "src/archive/old.py",
                    "--touched", "src/core/run.py")
    assert ids(report["rules"]) == ["PAYMENT"]
    assert report["rules"][0]["match"] == {
        "by": "path", "file": "src/core/run.py", "pattern": "src/**", "depth": 1,
    }
    excluded = select(forge, capsys, "--target-dir", str(tmp_path),
                      "--words", "payment policy", "--touched", "src/archive/old.py")
    assert excluded["status"] == "none"
    assert excluded["reason"]
    assert excluded["rules"] == excluded["omitted"] == []


# nicodeen-req: REQ-004
@pytest.mark.parametrize(("path", "expected"), [
    ("services/billing/api/v1/events2.json", ["EVENT", "ROOT"]),
    ("services/billing/api/events2.json", ["ROOT"]),
    ("services/billing/api/v1/latest/events2.json", ["ROOT"]),
    ("services/billing/api/v1/events23.json", ["ROOT"]),
    ("services/billing/api/legacy/events2.json", ["ROOT"]),
    ("services/billing/Reports/annual/total.csv", ["EVENT", "ROOT"]),
    ("services/billing/reports/total.csv", ["ROOT"]),
    ("services/billing-tools/api/v1/events2.json", []),
    ("api/v1/events2.json", []),
])
def test_rule_file_root_segment_globs_and_literal_subtree(forge, capsys, tmp_path, path, expected):
    header = "---\nmetadata:\n  scope:\n    root: services/billing\n"
    write(tmp_path, ".actual/rules/events.md", header +
          "    paths:\n      - api/*/events?.json\n      - Reports\n      - '!api/legacy/**'\n"
          "---\n### Rules\n- **EVENT** MUST: Validate invoice events.\n")
    write(tmp_path, ".actual/rules/root.md", header +
          "---\n### Rules\n- **ROOT** MUST: Store invoice receipts.\n")
    report = select(forge, capsys, "--target-dir", str(tmp_path), "--touched", path,
                    "--words", "validate invoice events store receipts")
    assert ids(report["rules"]) == expected
    if expected:
        assert report["rules"][-1]["match"]["depth"] == 2
    if "EVENT" in expected:
        assert report["rules"][0]["match"]["depth"] == 3


# nicodeen-req: REQ-004
@pytest.mark.parametrize(("path", "expected"), [
    ("docs/guide.md", ["GUIDE"]),
    ("docs/archive/v1/guide.md", ["GUIDE"]),
    ("docs/archive/v1/readme.md", []),
])
def test_recursive_glob_matches_zero_or_more_complete_segments(forge, capsys, tmp_path, path, expected):
    put_lessons(tmp_path, lesson("GUIDE", "Review documentation", "MUST", "docs/**/guide.md"))
    report = select(forge, capsys, "--target-dir", str(tmp_path), "--touched", path)
    assert ids(report["rules"]) == expected


# nicodeen-req: REQ-004
def test_unscoped_title_matches_words_from_paths_and_context(forge, capsys, tmp_path):
    put_lessons(
        tmp_path,
        lesson("THREE", "Always check Orange Crates Inventory", "MUST"),
        lesson("TWO", "Orange crates", "MUST"),
        lesson("ONE", "Use crates", "MUST"),
        lesson("PARTIAL", "Crates from Belgium", "MUST"),
        lesson("STOPS", "Use the record for this", "MUST"),
    )
    report = select(forge, capsys, "--target-dir", str(tmp_path), "--touched", "ui/orangeCrate.ts",
                    "--words", "INVENTORY use the record for this")
    assert ids(report["rules"]) == ["THREE", "TWO", "ONE"]
    for row, words in zip(report["rules"], [
        {"orange", "crate", "inventory"}, {"orange", "crate"}, {"crate"},
    ]):
        assert row["match"]["by"] == "title"
        assert set(row["match"]["words"]) == words


# nicodeen-req: REQ-004
def test_long_word_prefix_matches_while_short_word_prefix_does_not(forge, capsys, tmp_path):
    put_lessons(tmp_path, lesson("LONG", "Invoice", "MUST"), lesson("SHORT", "Bill", "MUST"))
    report = select(forge, capsys, "--target-dir", str(tmp_path),
                    "--touched", "invoiced/billing.py")
    assert ids(report["rules"]) == ["LONG"]


# nicodeen-req: REQ-004
def test_cap_partitions_the_full_ranked_rows_and_defaults_to_eight(forge, capsys, tmp_path):
    ordered = ["SOUTH", "WEST", "EAST", "NORTH", "SEVEN", "FIVE", "NINE", "TWO", "FOUR"]
    put_lessons(tmp_path, *(lesson(rule_id, f"Policy {rule_id}", "MUST", "app/**")
                            for rule_id in ordered))
    args = ("--target-dir", str(tmp_path), "--touched", "app/main.py")
    complete = select(forge, capsys, *args, "--limit", "50")
    assert ids(complete["rules"]) == ordered
    assert complete["omitted"] == []
    for limit, flags in [(1, ("--limit", "1")), (2, ("--limit", "2")), (8, ())]:
        limited = select(forge, capsys, *args, *flags)
        assert limited["rules"] == complete["rules"][:limit]
        assert limited["omitted"] == complete["rules"][limit:]


# nicodeen-req: REQ-004
def test_default_working_directory_selection_prints_identical_offline_json(forge, capsys, tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    put_lessons(tmp_path, lesson("SCAN", "Verify changes", "MUST", "src/**"))
    attempts = []

    class DisabledSocket(socket.socket):
        def __init__(self, *args, **kwargs):
            attempts.append("socket")
            raise AssertionError("Selection attempted to open a socket")

    def disabled_process(*args, **kwargs):
        attempts.append("process")
        raise AssertionError("Explicit path selection attempted to start a child process")

    monkeypatch.setattr(socket, "socket", DisabledSocket)
    monkeypatch.setattr(subprocess, "Popen", disabled_process)
    output = []
    for _ in range(2):
        code = forge.entrypoint.main(["rules", "select", "--touched", "src/main.py"])
        stdout = capsys.readouterr().out
        assert code == 0, stdout
        output.append(stdout)
    assert attempts == []
    assert output[0] == output[1]
    assert ids(json.loads(output[0])["rules"]) == ["SCAN"]


# nicodeen-req: REQ-004
@pytest.mark.parametrize(("mode", "error"), [
    ("below", "rules-bad-limit"),
    ("above", "rules-bad-limit"),
    ("relative-escape", "rules-path-outside"),
    ("absolute-escape", "rules-path-outside"),
    ("missing-index", "rules-no-plan"),
])
def test_refusals_return_structured_errors(forge, capsys, tmp_path, mode, error):
    target = tmp_path / "repository"
    target.mkdir()
    options = {
        "below": ["--touched", "app.py", "--limit", "0"],
        "above": ["--touched", "app.py", "--limit", "51"],
        "relative-escape": ["--touched", "../outside.py"],
        "absolute-escape": ["--touched", str(tmp_path / "outside.py")],
        "missing-index": ["--planning-dir", str(tmp_path), "--stage", "plan"],
    }
    code, report = cli(forge, capsys, "rules", "select", "--target-dir", str(target), *options[mode])
    assert code == 1, report
    assert report["success"] is False
    assert report["error_code"] == error


# nicodeen-req: REQ-004
def test_plan_selects_owned_paths_and_section_title_using_saved_target(forge, capsys, tmp_path, monkeypatch):
    target = tmp_path / "target"
    put_lessons(target,
                lesson("SOURCE", "Validate amounts", "MUST", "src/**"),
                lesson("DOCS", "Explain policies", "MUST", "docs/**"),
                lesson("UNOWNED", "Document receipts", "MUST", "other/**"),
                lesson("TITLE", "Warehouse processing", "MUST"))
    owned = ("src/main.py", "docs/guide.md")
    planning = make_plan(target, scopes=owned, title="Warehouse processing")
    setup_run(forge, capsys, target, planning)
    monkeypatch.chdir(tmp_path)
    report = select(forge, capsys, "--planning-dir", str(planning), "--stage", "plan")
    assert set(report["touched"]) == set(owned)
    assert ids(report["rules"]) == ["SOURCE", "DOCS", "TITLE"]
    assert set(report["rules"][-1]["match"]["words"]) == {"warehouse", "processing"}


# nicodeen-req: REQ-004
def test_plan_reads_owned_files_and_titles_from_each_indexed_section(forge, capsys, tmp_path):
    target = tmp_path / "repository"
    put_lessons(target, lesson("FIRST", "Normalize numbers", "MUST", "first/**"),
                lesson("SECOND", "Process amounts", "MUST", "second/**"),
                lesson("TITLE", "Receipt approval", "MUST"))
    planning = make_plan(target, scopes=("first/items.py",), title="Item storage")
    index = planning / "sections/index.md"
    marker, manifest = index.read_text(encoding="utf-8").split("END_FORGE_META -->\n", 1)
    first_section = (planning / "sections" / f"{SECTION}.md").read_text(encoding="utf-8")
    write(planning, "codex-plan.md", marker.replace('"lean"', '"deep"') + "END_FORGE_META -->\n" + first_section)
    write(planning, "sections/index.md",
          manifest.replace("END_MANIFEST", "section-02-receipts\nEND_MANIFEST", 1))
    write(planning, "sections/section-02-receipts.md", first_section
          .replace(f"# {SECTION} Item storage", "# section-02-receipts Receipt approval", 1)
          .replace("first/items.py", "second/charges.py", 1))
    report = select(forge, capsys, "--target-dir", str(target), "--planning-dir", str(planning), "--stage", "plan")
    assert set(report["touched"]) == {"first/items.py", "second/charges.py"}
    assert ids(report["rules"]) == ["FIRST", "SECOND", "TITLE"]


# nicodeen-req: REQ-004
@pytest.mark.parametrize("git_without_setup", [False, True], ids=["no-git", "no-base"])
def test_finish_without_base_falls_back_to_owned_files_with_warning(forge, capsys, tmp_path, git_without_setup):
    target = tmp_path / "repository"
    put_lessons(target, lesson("OWNED", "Apply policy", "MUST", "current/**"),
                lesson("OTHER", "Collect receipts", "MUST", "other/**"))
    if git_without_setup:
        make_git(target)
    planning = make_plan(target, scopes=("current/step.py",))
    write(target, "other/unused.py", "untouched = True\n")
    report = select(forge, capsys, "--planning-dir", str(planning), "--target-dir", str(target),
                    "--stage", "finish")
    assert report["touched"] == ["current/step.py"]
    assert ids(report["rules"]) == ["OWNED"]
    assert report["warnings"]


# nicodeen-req: REQ-004
def test_finish_uses_pinned_base_rename_endpoints_and_untracked_documents(forge, capsys, tmp_path):
    target = tmp_path / "repository"
    put_lessons(target,
                lesson("OLD", "Keep old records", "MUST", "prior/**"),
                lesson("NEW", "Handle new records", "MUST", "final/**"),
                lesson("DOCS", "Explain changes", "MUST", "docs/**"),
                lesson("DURING", "Review intermediate changes", "MUST", "committed/**"),
                lesson("IGNORED", "Ignore scratch", "MUST", "ignored/**"),
                lesson("PLAN", "Review ownership", "MUST", "owned/**"))
    write(target, ".gitignore", "ignored/\n")
    write(target, "prior/charge.txt", "old contents to be renamed\n")
    make_git(target)
    planning = make_plan(target, scopes=("owned/unused.py",))
    setup_run(forge, capsys, target, planning)
    write(target, "committed/slice.txt", "committed after setup\n")
    git(target, "add", "committed/slice.txt")
    git(target, "commit", "-qm", "First slice")
    (target / "final").mkdir()
    git(target, "mv", "prior/charge.txt", "final/charge.txt")
    write(target, "docs/new.md", "# New guide\n")
    write(target, "ignored/private.md", "scratch\n")
    report = select(forge, capsys, "--planning-dir", str(planning), "--target-dir", str(target),
                    "--stage", "finish")
    paths = set(report["touched"])
    assert {"prior/charge.txt", "final/charge.txt", "docs/new.md", "committed/slice.txt"} <= paths
    assert paths.isdisjoint({"owned/unused.py", "ignored/private.md"})
    assert ids(report["rules"]) == ["OLD", "NEW", "DOCS", "DURING"]


# nicodeen-req: REQ-004
def test_finish_measures_work_after_setup_when_the_starting_tree_is_dirty(forge, capsys, tmp_path):
    target = tmp_path / "repository"
    put_lessons(target, lesson("BEFORE", "Review original inputs", "MUST", "before/**"),
                lesson("AFTER", "Review current inputs", "MUST", "after/**"))
    write(target, "before/base.py", "value = 1\n")
    write(target, "after/work.py", "value = 1\n")
    make_git(target)
    write(target, "before/base.py", "value = 2\n")
    planning = make_plan(target, scopes=("before/base.py", "after/work.py"))
    setup_run(forge, capsys, target, planning)
    write(target, "after/work.py", "value = 3\n")
    report = select(forge, capsys, "--planning-dir", str(planning), "--target-dir", str(target),
                    "--stage", "finish")
    assert "after/work.py" in report["touched"]
    assert "before/base.py" not in report["touched"]
    assert ids(report["rules"]) == ["AFTER"]
# nicodeen-sealed: nicodeen-canary-11def36640e37d49554705c2f7f484b9
