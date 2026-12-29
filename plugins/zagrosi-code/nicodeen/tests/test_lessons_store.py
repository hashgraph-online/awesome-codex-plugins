"""The lessons store: `.nicodeen/lessons.md` (Forge-era `.forge/lessons.md`) and the `*.md` files directly in the
state folder's `lessons/` folder. Each file keeps its caps while the store grows, and receipts, exhibits and the rules
check's change skip exactly the store's files."""

from __future__ import annotations

import json
import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import pytest

import test_lessons as lesson_tests
import test_rules as rule_tests
import test_usertest_exhibits as exhibit_tests
from attestation_support import git, new_repository
from forge_test_helpers import ROOT, load_zagrosi_module, run_raw
from test_compact_plan import make_plan

ENTRY = lesson_tests.ENTRY
# Root reads past any file mode, and Windows has no POSIX modes.
PERMISSIONS = "file modes bind only a POSIX user other than root"
NEXT = ("Move whole entries from each file over a cap into another .md file directly in {folder}/, such as one named "
        "for the area their paths cover, and retire entries whose retire_when holds; the store has no total cap.")


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


write = rule_tests.write


def entry(title, fields="", when="changing the retry queue"):
    return f"## {title}\n{fields}applies_when: {when}\nretire_when: the queue deduplicates deliveries itself\n"


def area_files(root, count=10, per_file=30, state=".nicodeen"):
    """`count` folder files of `per_file` distinct lessons each, by name; their paths."""
    names = [f"{state}/lessons/area-{number:02d}.md" for number in range(count)]
    for number, name in enumerate(names):
        write(root, name, "".join(entry(f"Area {number} lesson {index}") for index in range(per_file)))
    return names


@pytest.fixture
def target(tmp_path):
    path = tmp_path / "repo"
    write(path, "src/labels.py", "def normalize(value):\n    return value.strip()\n")
    write(path, "tests/test_labels.py", "def test_trim_edges():\n    assert True\n")
    return path


# The store ----------------------------------------------------------------------------------------------------------

def test_a_store_keeps_hundreds_of_lessons_in_capped_files(forge, tmp_path):
    names = area_files(tmp_path)
    sizes = [len((tmp_path / name).read_bytes()) for name in names]
    assert forge.lessons.check(tmp_path) == {
        "path": ".nicodeen/lessons", "entries": 300, "bytes": sum(sizes),
        "files": [{"path": name, "entries": 30, "bytes": size} for name, size in zip(names, sizes)],
        "problems": [], "success": True}
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert warnings == [] and [rule["source"] for rule in rules] == [name for name in names for _ in range(30)]

    write(tmp_path, ".nicodeen/lessons.md", entry("Pin the clock in tests"))
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["path"] == ".nicodeen/lessons.md" and report["entries"] == 301, report
    assert [item["path"] for item in report["files"]] == [".nicodeen/lessons.md", *names]
    rules, _ = forge.rule_sources.load(tmp_path)
    assert len(rules) == 301 and rules[0]["source"] == ".nicodeen/lessons.md" and rules[1]["source"] == names[0]


def test_a_store_of_lessons_md_alone_keeps_todays_report(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", ENTRY)
    (tmp_path / ".nicodeen/lessons").mkdir()  # an empty folder adds no file
    assert forge.lessons.check(tmp_path) == {"path": ".nicodeen/lessons.md", "entries": 1, "bytes": len(ENTRY),
                                             "problems": [], "success": True}
    data = (ROOT / ".nicodeen/lessons.md").read_bytes()
    own = write(tmp_path / "own", ".nicodeen/lessons.md", data)
    report = forge.lessons.check(own.parent.parent)
    assert report["success"] and "files" not in report and report["path"] == ".nicodeen/lessons.md", report
    headings = sum(line.startswith("## ") for line in data.decode().splitlines())
    assert (report["entries"], report["bytes"]) == (headings, len(data.replace(b"\r\n", b"\n"))), report


@pytest.mark.parametrize("name", [".nicodeen/lessons.md", ".nicodeen/lessons/jobs.md", ".forge/lessons/jobs.md"])
def test_each_file_keeps_its_caps_and_a_full_one_says_where_entries_go(forge, tmp_path, name):
    folder = f"{name.split('/')[0]}/lessons"
    write(tmp_path, name, "".join(entry(f"Retry lesson {index}") for index in range(31)))
    report = forge.lessons.check(tmp_path)
    assert report["problems"] == [f"{name} has 31 entries; the cap is 30. Retire or merge entries."], report
    assert report["next_action"] == NEXT.format(folder=folder)
    # A full file still governs while its entries move.
    assert len(forge.lessons.rules(tmp_path)[0]) == 31

    text = entry("Retry lesson")
    write(tmp_path, name, text + "x" * (12_001 - len(text)))
    report = forge.lessons.check(tmp_path)
    assert report["problems"] == [f"{name} has 12001 bytes; the cap is 12000. Retire or merge entries."], report
    assert report["next_action"] == NEXT.format(folder=folder)

    write(tmp_path, name, "".join(entry(f"Retry lesson {index}") for index in range(30)))
    assert "next_action" not in forge.lessons.check(tmp_path)


def test_ids_stay_unique_across_the_store(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", entry("Retry jobs once", "id: retry-once\n"))
    write(tmp_path, ".nicodeen/lessons/jobs.md", entry("Retry jobs twice", "id: retry-once\n"))
    assert forge.lessons.check(tmp_path)["problems"] == [
        ".nicodeen/lessons/jobs.md: Lesson 'Retry jobs twice' repeats the id 'retry-once' of lesson 'Retry jobs once' "
        "in .nicodeen/lessons.md."]
    rules, warnings = forge.lessons.rules(tmp_path)
    assert [rule["title"] for rule in rules] == ["Retry jobs once"]
    assert warnings == [".nicodeen/lessons/jobs.md: lesson 'Retry jobs twice' is skipped until the lessons gate's "
                        "problems with it are fixed."]
    # Between folder files, the file read first by name keeps the id.
    (tmp_path / ".nicodeen/lessons.md").unlink()
    write(tmp_path, ".nicodeen/lessons/a-jobs.md", entry("Retry jobs once", "id: retry-once\n"))
    assert forge.lessons.check(tmp_path)["problems"] == [
        ".nicodeen/lessons/jobs.md: Lesson 'Retry jobs twice' repeats the id 'retry-once' of lesson 'Retry jobs once' "
        "in .nicodeen/lessons/a-jobs.md."]


def test_problems_and_warnings_about_a_folder_entry_name_its_file(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", "## Pin the clock\napplies_when: a test reads the time\n")
    write(tmp_path, ".nicodeen/lessons/jobs.md", "## Keep jobs small\nLevel: must\napplies_when: adding a job\n")
    report = forge.lessons.check(tmp_path)
    assert report["problems"] == ["Lesson 'Pin the clock' lacks retire_when.",
                                  ".nicodeen/lessons/jobs.md: Lesson 'Keep jobs small' lacks retire_when."], report
    warning = (".nicodeen/lessons/jobs.md: Lesson 'Keep jobs small' has Level: on line 2, which does not count; "
               "write level: in lowercase at the start of the line.")
    assert report["warnings"] == [warning] and forge.lessons.rules(tmp_path)[1] == [warning]


def test_a_subfolder_warns_that_its_lessons_are_not_read(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons/jobs.md", ENTRY)
    write(tmp_path, ".nicodeen/lessons/old/jobs.md", ENTRY)
    write(tmp_path, ".nicodeen/lessons/notes.txt", "Not a lesson.\n")
    warning = (".nicodeen/lessons/old is a folder inside .nicodeen/lessons, so its files are never read; move each "
               "lesson that should load directly into .nicodeen/lessons.")
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["entries"] == 1 and report["warnings"] == [warning], report
    # Only the lessons gate warns; rules read the folder's own file and repeat nothing.
    rules, warnings = forge.lessons.rules(tmp_path)
    assert [rule["source"] for rule in rules] == [".nicodeen/lessons/jobs.md"] and warnings == []


@pytest.mark.parametrize("root", [False, True])
def test_a_lessons_folder_holding_only_subfolders_still_warns(forge, capsys, tmp_path, root):
    if root:
        write(tmp_path, ".nicodeen/lessons.md", ENTRY)
    write(tmp_path, ".nicodeen/lessons/jobs/retries.md", ENTRY)
    write(tmp_path, ".nicodeen/lessons/notes.txt", "Not a lesson.\n")
    warning = (".nicodeen/lessons/jobs is a folder inside .nicodeen/lessons, so its files are never read; move each "
               "lesson that should load directly into .nicodeen/lessons.")
    report = forge.lessons.check(tmp_path)
    assert report == {"path": ".nicodeen/lessons.md" if root else ".nicodeen/lessons", "entries": int(root),
                      "bytes": len(ENTRY) if root else 0, "problems": [], "success": True,
                      "warnings": [warning]}, report
    # Only the lessons gate warns: rules and lessons select read what the store keeps and repeat nothing.
    assert forge.lessons.rules(tmp_path)[1] == []
    code, payload = select_lessons(forge, capsys, tmp_path)
    assert code == 0 and len(payload["lessons"]) == int(root) and payload["warnings"] == [], payload


@pytest.mark.parametrize("link", [".nicodeen/lessons", ".nicodeen/lessons/linked.md"])
def test_a_linked_folder_or_file_is_a_problem(forge, tmp_path, link):
    outside, target = tmp_path / "outside", tmp_path / "target"
    write(outside, "linked.md", ENTRY)
    write(target, ".nicodeen/lessons/jobs.md" if link.endswith(".md") else ".nicodeen/notes.md", ENTRY)
    try:
        (target / link).symlink_to(outside / "linked.md" if link.endswith(".md") else outside)
    except OSError as error:
        pytest.skip(f"symlinks unavailable: {error}")
    report = forge.lessons.check(target)
    assert not report["success"] and report["problems"] == [f"{link} is reached through a symbolic link."], report
    rules, warnings = forge.lessons.rules(target)
    assert warnings == [f"{link} is skipped: {link} is reached through a symbolic link."]
    assert [rule["source"] for rule in rules] == ([".nicodeen/lessons/jobs.md"] if link.endswith(".md") else [])


def test_a_lessons_folder_holding_only_a_link_to_a_folder_reports_the_link(forge, tmp_path):
    outside, target = tmp_path / "outside", tmp_path / "target"
    write(outside, "linked.md", ENTRY)
    (target / ".nicodeen/lessons").mkdir(parents=True)
    try:
        (target / ".nicodeen/lessons/old.md").symlink_to(outside, target_is_directory=True)
    except OSError as error:
        pytest.skip(f"symlinks unavailable: {error}")
    # The link keeps the folder in the store, so reading reports it rather than finding no lessons at all.
    report = forge.lessons.check(target)
    assert report is not None and not report["success"] and report["problems"] == [
        ".nicodeen/lessons/old.md is reached through a symbolic link."], report

def test_the_store_reads_exactly_the_files_receipts_skip(forge, tmp_path):
    folder = ".nicodeen/lessons"
    for name in ("a.md", "B.MD", "c.py", "old/d.md"):
        write(tmp_path, f"{folder}/{name}", entry(f"Lesson in {name}"))
    found = [f"{folder}/{name}" for name in ("B.MD", "a.md", "c.py", "old/d.md")]
    try:
        (tmp_path / folder / "e.md").symlink_to(tmp_path / folder / "a.md")
        found.append(f"{folder}/e.md")
    except OSError:  # symlinks unavailable: the other names still show the rule
        pass
    report = forge.lessons.check(tmp_path)
    assert [item["path"] for item in report["files"]] == [path for path in found if forge.lessons.is_lesson_path(path)]
    assert {rule["source"] for rule in forge.lessons.rules(tmp_path)[0]} == {f"{folder}/B.MD", f"{folder}/a.md"}


def test_an_unusable_folder_file_skips_only_itself(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons/bad.md", b"## Bad bytes\n\xff\n")
    write(tmp_path, ".nicodeen/lessons/jobs.md", ENTRY)
    report = forge.lessons.check(tmp_path)
    assert report["entries"] == 1 and report["problems"] == [".nicodeen/lessons/bad.md is not UTF-8 text."], report
    rules, warnings = forge.lessons.rules(tmp_path)
    assert [rule["source"] for rule in rules] == [".nicodeen/lessons/jobs.md"]
    assert warnings == [".nicodeen/lessons/bad.md is skipped: .nicodeen/lessons/bad.md is not UTF-8 text."]


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="named pipes need POSIX")
def test_a_pipe_named_like_a_lesson_is_never_read(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons/jobs.md", ENTRY)
    os.mkfifo(tmp_path / ".nicodeen/lessons/pipe.md")
    report = forge.lessons.check(tmp_path)
    assert report["entries"] == 1 and report["problems"] == [".nicodeen/lessons/pipe.md is not a regular file."]


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason=PERMISSIONS)
def test_folders_out_of_reach_are_problems_never_crashes(forge, tmp_path):
    locked = write(tmp_path, "outside/locked/dir/a.md", ENTRY).parent.parent
    linked, beside, closed, hidden = (tmp_path / name for name in ("linked", "beside", "closed", "hidden"))
    write(linked, ".nicodeen/lessons.md", ENTRY)
    write(beside, ".nicodeen/lessons/jobs.md", ENTRY)
    write(closed, ".nicodeen/lessons/jobs.md", ENTRY)
    write(hidden, ".nicodeen/lessons.md", ENTRY)
    try:
        (linked / ".nicodeen/lessons").symlink_to(locked / "dir")
        (beside / ".nicodeen/lessons/shared").symlink_to(locked / "dir")
    except OSError as error:
        pytest.skip(f"symlinks unavailable: {error}")
    locked.chmod(0)
    (closed / ".nicodeen/lessons").chmod(0)
    (hidden / ".nicodeen").chmod(0)
    try:
        report = forge.lessons.check(linked)
        assert report["entries"] == 1, report
        assert report["problems"] == [".nicodeen/lessons is reached through a symbolic link."]
        # A link that is not a lesson is never followed, so the folder's lessons still count.
        assert forge.lessons.check(beside) == {"path": ".nicodeen/lessons", "entries": 1, "bytes": len(ENTRY),
                                               "files": [{"path": ".nicodeen/lessons/jobs.md", "entries": 1,
                                                          "bytes": len(ENTRY)}], "problems": [], "success": True}
        report = forge.lessons.check(closed)
        assert report["problems"] == [".nicodeen/lessons cannot be read: Permission denied."], report
        assert forge.lessons.rules(closed) == ([], [".nicodeen/lessons is skipped: .nicodeen/lessons cannot be read: "
                                                    "Permission denied."])
        # A state folder that cannot be searched hides whether it keeps lessons, so it is a problem on every Python
        # version, never a store that seems absent.
        assert forge.lessons.check(hidden)["problems"] == [
            ".nicodeen/lessons cannot be read: Permission denied.",
            ".nicodeen/lessons.md cannot be read: Permission denied."]
    finally:
        locked.chmod(0o755)
        (closed / ".nicodeen/lessons").chmod(0o755)
        (hidden / ".nicodeen").chmod(0o755)


def test_rules_never_read_a_file_too_large_to_use(forge, tmp_path, monkeypatch):
    write(tmp_path, ".nicodeen/lessons.md", ENTRY + "x" * 256 * 1024)
    write(tmp_path, ".nicodeen/lessons/jobs.md", entry("Retry jobs once"))
    read, read_bytes = [], Path.read_bytes
    monkeypatch.setattr(Path, "read_bytes", lambda path: read.append(path.name) or read_bytes(path))
    rules, warnings = forge.lessons.rules(tmp_path)
    assert [rule["source"] for rule in rules] == [".nicodeen/lessons/jobs.md"] and read == ["jobs.md"]
    assert warnings == [".nicodeen/lessons.md is skipped: it is over 256 KiB."]
    # The lessons gate still reads it whole, to count what it holds.
    assert forge.lessons.check(tmp_path)["entries"] == 2


def test_lessons_in_both_state_folders_are_one_problem(forge, tmp_path):
    write(tmp_path, ".forge/lessons/jobs.md", ENTRY)
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["path"] == ".forge/lessons", report
    assert [item["path"] for item in report["files"]] == [".forge/lessons/jobs.md"]

    write(tmp_path, ".nicodeen/lessons.md", ENTRY)
    problem = ".forge/lessons and .nicodeen/lessons.md both exist; move the lessons in .forge into .nicodeen."
    assert forge.lessons.check(tmp_path) == {"path": ".nicodeen/lessons.md", "entries": 0, "bytes": 0,
                                             "problems": [problem], "success": False}
    assert forge.lessons.rules(tmp_path) == ([], [f".nicodeen/lessons.md is skipped: {problem}"])


# nicodeen-req: REQ-004
@pytest.mark.parametrize("left", ["", ".gitkeep", "archive/old.md", "notes.txt", "._old.md"])
def test_a_lessons_folder_holding_no_lesson_keeps_nothing(forge, capsys, tmp_path, left):
    write(tmp_path, ".nicodeen/lessons.md", rule_tests.lesson("Keep sources pure", "pure", "src/**"))
    (tmp_path / ".forge/lessons").mkdir(parents=True)
    if left:
        write(tmp_path / ".forge/lessons", left, ENTRY)
    # A folder emptied by moving its lessons into .nicodeen hides nothing, so the binding lesson still binds, and a
    # subfolder left there says where its lessons belong.
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["path"] == ".nicodeen/lessons.md", report
    assert report.get("warnings", []) == ([
        ".forge/lessons/archive is a folder inside .forge/lessons, so its files are never read; move each lesson that "
        "should load directly into .nicodeen/lessons."] if left == "archive/old.md" else []), report
    code, payload = rule_tests.select(forge, capsys, tmp_path, "--touched", "src/app.py")
    assert code == 0 and rule_tests.ids(payload) == ["pure"] and payload["warnings"] == [], payload


@pytest.mark.parametrize("state", [".nicodeen", ".forge"])
def test_a_file_named_lessons_is_no_lessons_folder(forge, tmp_path, state):
    write(tmp_path, ".nicodeen/lessons.md", ENTRY)
    write(tmp_path, f"{state}/lessons", "Not a folder.\n")
    assert forge.lessons.check(tmp_path) == {"path": ".nicodeen/lessons.md", "entries": 1, "bytes": len(ENTRY),
                                             "problems": [], "success": True}

def test_dot_named_files_beside_lessons_are_not_lessons(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons/jobs.md", ENTRY)
    # A copy's metadata, such as a macOS AppleDouble file, is binary and never a lesson.
    (tmp_path / ".nicodeen/lessons/._jobs.md").write_bytes(b"\x00\x05\x16\x07" + bytes(80))
    assert forge.lessons.check(tmp_path) == {"path": ".nicodeen/lessons", "entries": 1, "bytes": len(ENTRY),
                                             "files": [{"path": ".nicodeen/lessons/jobs.md", "entries": 1,
                                                        "bytes": len(ENTRY)}], "problems": [], "success": True}


@pytest.mark.parametrize(("relative", "stored"), [
    (".nicodeen/lessons.md", True), (".forge/lessons.md", True), (".nicodeen/lessons/jobs.md", True),
    (".forge/lessons/Jobs.MD", True), (".nicodeen/lessons/jobs.py", False), (".nicodeen/lessons/old/jobs.md", False),
    (".nicodeen/notes.md", False), ("lessons/jobs.md", False), ("src/.nicodeen/lessons/jobs.md", False),
    (".nicodeen/lessons/._jobs.md", False), (".forge/lessons/.#jobs.md", False)])
def test_store_paths_are_exactly_its_files(forge, relative, stored):
    assert forge.lessons.is_lesson_path(relative) is stored


# What skips the store -----------------------------------------------------------------------------------------------

def test_receipts_skip_folder_lessons(forge, capsys, tmp_path, target):
    planning = make_plan(tmp_path / "plan")
    code, payload = lesson_tests.finish(forge, capsys, planning, target)
    assert code == 0 and "lessons" not in lesson_tests.gate_names(payload), payload["blocking_gates"]
    # Learn may add a folder lesson after the integration capture; the lessons gate then checks it.
    write(target, ".nicodeen/lessons/jobs.md", ENTRY)
    code, payload = lesson_tests.postflight(forge, capsys, planning, target)
    assert code == 0 and "lessons" in lesson_tests.gate_names(payload), payload["blocking_gates"]


@pytest.mark.parametrize("stray", [".nicodeen/lessons/jobs.py", ".nicodeen/lessons/old/jobs.md",
                                   ".nicodeen/lessons/._jobs.md"])
def test_other_files_in_the_lessons_folder_still_stale_receipts(forge, capsys, tmp_path, target, stray):
    planning = make_plan(tmp_path / "plan")
    assert lesson_tests.finish(forge, capsys, planning, target)[0] == 0
    write(target, stray, ENTRY)
    code, payload = lesson_tests.postflight(forge, capsys, planning, target)
    assert code == 1 and payload["blocking_gates"] == ["integration-verification"], payload["blocking_gates"]


def test_exhibits_skip_exactly_the_store(forge, tmp_path):
    repo, evidence = new_repository(tmp_path / "repo"), tmp_path / "evidence"
    write(evidence, "home.png", exhibit_tests.PNG)
    write(repo, ".nicodeen/lessons/jobs.md", ENTRY)
    code, result = exhibit_tests.exhibit(forge, repo, evidence, "home.png", "REQ-001")
    assert code == 0 and result["exhibit"]["dirty"] is False, result
    write(repo, ".nicodeen/lessons/jobs.py", "VALUE = 1\n")
    code, result = exhibit_tests.exhibit(forge, repo, evidence, "home.png", "REQ-001")
    assert code == 0 and result["exhibit"]["dirty"] is True, result


def test_the_rules_change_leaves_out_exactly_the_store(forge, capsys, tmp_path):
    target, planning = rule_tests.labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    rule_tests.setup(forge, capsys, planning, target)
    for name in (".nicodeen/lessons.md", ".nicodeen/lessons/jobs.md", ".nicodeen/lessons/jobs.py",
                 ".nicodeen/lessons/old/jobs.md"):
        write(target, name, rule_tests.PLAIN)
    code, payload = rule_tests.select(forge, capsys, target, "--planning-dir", str(planning), "--stage", "finish")
    assert code == 0 and payload["touched"] == [".nicodeen/lessons/jobs.py", ".nicodeen/lessons/old/jobs.md"], payload


def test_rules_select_ranks_folder_lessons_as_lessons(forge, capsys, tmp_path):
    write(tmp_path, ".actual/rules/plain.md", "### Rules\n- **R-ALL-001** MUST: Keep labels pure.\n")
    write(tmp_path, ".nicodeen/lessons/labels.md", rule_tests.lesson("Labels log nothing", "labels-quiet", "**"))
    code, payload = rule_tests.select(forge, capsys, tmp_path, "--touched", "src/labels.py")
    assert code == 0 and rule_tests.ids(payload) == ["labels-quiet", "R-ALL-001"], payload


def test_rules_select_keeps_lessons_that_need_no_verdict_within_the_budget(forge, capsys, tmp_path):
    large_store(tmp_path)
    write(tmp_path, ".nicodeen/lessons/rules.md", rule_tests.lesson("Area 4 must", "area4-must", "area04/**"))
    write(tmp_path, ".actual/rules/areas.md", "### Rules\n- **R-AREA-001** SHOULD: Keep areas apart.\n")
    touched = ("--touched", "area03/a.py", "--touched", "area04/a.py")
    code, complete = rule_tests.select(forge, capsys, tmp_path, *touched, "--limit", "all")
    rows = complete["rules"]
    must = len(rows[0]["text"].encode())
    fit = (12_000 - must) // 360
    # The MUST lesson ranks first, the area lessons fill what is left of the budget, and rule files always stay.
    assert [row["id"] or row["source"] for row in rows] == ["area4-must", *[".nicodeen/lessons/area-03.md"] * 30,
                                                            *[".nicodeen/lessons/area-04.md"] * (fit - 30),
                                                            "R-AREA-001"], rows
    assert must + 360 * fit <= 12_000 < must + 360 * (fit + 1)
    assert complete["warnings"][-1] == (f"{60 - fit} more lessons that need no verdict match here but are left out "
                                        "past the 12,000-byte lessons budget.")
    code, limited = rule_tests.select(forge, capsys, tmp_path, *touched)
    assert limited["rules"] == rows[:8] and limited["omitted"] == rows[8:]


def test_rules_select_never_leaves_out_a_must_lesson(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", rule_tests.lesson("Huge must", "huge-must", "src/**") + "x" * 13_000 + "\n"
          + entry("Labels stay pure", "paths: src/**\n"))
    code, payload = rule_tests.select(forge, capsys, tmp_path, "--touched", "src/labels.py")
    assert code == 0 and rule_tests.ids(payload) == ["huge-must"], payload
    size = len(payload["rules"][0]["text"].encode())
    assert payload["warnings"] == [
        "1 more lesson that needs no verdict matches here but is left out past the 12,000-byte lessons budget.",
        f"The MUST or MUST NOT lesson that matches here holds {size:,} bytes, past the 12,000-byte lessons budget; "
        "it is listed, as it needs a verdict. Shorten it to keep reviews within the budget."]


def test_rules_select_says_when_every_lesson_that_matches_is_too_large(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", sized("Huge note", "src/**", 13_000))
    code, payload = rule_tests.select(forge, capsys, tmp_path, "--touched", "src/labels.py")
    assert code == 0 and payload["status"] == "none" and payload["rules"] == payload["omitted"] == [], payload
    assert payload["reason"] == "the lessons that match are left out past the 12,000-byte lessons budget"
    assert payload["warnings"] == [".nicodeen/lessons.md: the lesson on line 1 is left out: its 13,000 bytes exceed "
                                   "the 12,000-byte lessons budget; split it into smaller lessons."]


def test_a_binding_folder_lesson_written_after_the_check_waits_for_the_next_run(forge, capsys, tmp_path):
    target, planning = rule_tests.labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", rule_tests.RULES)
    rule_tests.setup(forge, capsys, planning, target)
    rule_tests.finish(forge, capsys, planning, target)
    verdicts = [rule_tests.verdict("labels-pure", "followed", "return value.strip()"),
                rule_tests.verdict("no-sleep", "not_applicable", "No test in this change waits.")]
    assert rule_tests.check(forge, capsys, planning, target, "finish", verdicts)[0] == 0
    write(target, ".nicodeen/lessons/labels.md", rule_tests.lesson("Labels log nothing", "labels-quiet", "src/**"))
    code, payload = rule_tests.postflight(forge, capsys, planning, target)
    assert code == 0 and rule_tests.rules_gate(payload)[1]["payload"]["state"] == "conforming: 2 MUST rules checked"
    assert "labels-quiet written after the check waits for the next run" in payload["warnings"], payload["warnings"]


# lessons select -----------------------------------------------------------------------------------------------------

def select_lessons(forge, capsys, target, *args):
    return lesson_tests.invoke(forge, capsys, "lessons", "select", "--target-dir", str(target), *args)


def sized(title, paths, size=360, fields=""):
    """A lesson scoped to `paths`, after any rule `fields` lines, whose text, as `lessons select` loads it, takes
    `size` bytes."""
    head = (f"{title}\n{fields}paths: {paths}\napplies_when: changing {paths}\n"
            "retire_when: the code under it is removed\n")
    return f"## {head}{'x' * (size - len(head))}\n"


def large_store(root):
    """300 lessons of 360 bytes in ten folder files of 30, each file scoped to its own area."""
    for number in range(10):
        write(root, f".nicodeen/lessons/area-{number:02d}.md",
              "".join(sized(f"Area {number} lesson {index}", f"area{number:02d}/**") for index in range(30)))
    # A scoped lesson in lessons.md loads only through its paths, never as a project-wide lesson.
    write(root, ".nicodeen/lessons.md", entry("Pin the clock in tests", when="a test reads the time")
          + entry("Keep commits small", when="committing work") + entry("Scoped wide lesson", "paths: area09/**\n"))
    write(root, ".nicodeen/lessons/jobs.md", entry("Retry jobs once", "paths: area03/jobs/**\n")
          + entry("Retry jobs twice", "superseded_by: retry-once\npaths: area03/**\n")
          + entry("Retry jobs thrice", "id: thrice\nlevel: maybe\npaths: area03/**\n"))


def loaded(payload):
    return [(lesson["title"], lesson["match"]["by"]) for lesson in payload["lessons"]]


def test_a_large_store_loads_the_lessons_for_the_touched_files_first_within_the_budget(forge, capsys, tmp_path):
    large_store(tmp_path)
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "area03/jobs/retry.py")
    assert code == 0 and payload["status"] == "selected" and payload["budget"] == 12_000, payload["status"]
    assert payload["store"] == {"files": 12, "lessons": 304} and payload["touched"] == ["area03/jobs/retry.py"]
    # The deepest pattern ranks first, then the area's lessons in file order, then the project-wide lessons.
    assert loaded(payload) == [("Retry jobs once", "path"),
                               *((f"Area 3 lesson {index}", "path") for index in range(30)),
                               ("Pin the clock in tests", "root"), ("Keep commits small", "root")]
    assert payload["lessons"][0]["match"] == {"by": "path", "pattern": "area03/jobs/**", "file": "area03/jobs/retry.py",
                                              "depth": 2}
    assert payload["used"] == sum(len(lesson["text"].encode()) for lesson in payload["lessons"]) <= 12_000
    assert payload["omitted"] == 0 and "next_action" not in payload
    assert payload["warnings"] == [".nicodeen/lessons/jobs.md: lesson 'Retry jobs thrice' is skipped until the "
                                   "lessons gate's problems with it are fixed."]


def test_lessons_that_do_not_fit_are_counted_with_a_next_action(forge, capsys, tmp_path):
    large_store(tmp_path)
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "area03/a.py", "--touched", "area04/a.py")
    assert code == 0 and payload["status"] == "selected" and payload["used"] <= 12_000, payload["status"]
    titles = [title for title, _ in loaded(payload)]
    assert titles[:30] == [f"Area 3 lesson {index}" for index in range(30)] and "Area 4 lesson 0" in titles
    omitted = 60 + 2 - len(titles)
    assert omitted > 1 and payload["omitted"] == omitted
    assert payload["next_action"] == (f"{omitted} lessons that apply here did not fit the 12,000-byte budget; work "
                                      "from the lessons returned and select once per start: a later start whose "
                                      "touched files and words match fewer lessons can load them.")


def test_a_lesson_too_large_for_what_is_left_is_passed_over_for_smaller_ones(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons/a.md", "".join(sized(f"Area lesson {index}", "area/**") for index in range(30)))
    write(tmp_path, ".nicodeen/lessons/b.md", sized("Large area lesson", "area/**", 1_500)
          + "".join(sized(f"Late area lesson {index}", "area/**") for index in range(3)))
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "area/a.py")
    assert code == 0 and payload["status"] == "selected" and payload["used"] == 33 * 360, payload["status"]
    assert "Large area lesson" not in [title for title, _ in loaded(payload)] and len(payload["lessons"]) == 33
    assert payload["omitted"] == 1
    assert payload["next_action"] == ("1 lesson that applies here did not fit the 12,000-byte budget; work from the "
                                      "lessons returned and select once per start: a later start whose touched files "
                                      "and words match fewer lessons can load it.")


def test_a_store_under_the_budget_loads_whole_with_its_matches_first(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", entry("Keep commits small", when="committing work")
          + entry("Old commits", "superseded_by: commits\n") + entry("Bad level", "id: bad\nlevel: maybe\n")
          + entry("Pin the queue", "paths: queue/**\n"))
    write(tmp_path, ".nicodeen/lessons/jobs.md", entry("Retry jobs once", "paths: jobs/**\n"))
    write(tmp_path, ".nicodeen/lessons/testing.md", entry("Clock skew breaks tokens", when="a test reads the time")
          + entry("Freeze the suite", when="a test reads the clock or the time"))
    code, payload = select_lessons(forge, capsys, tmp_path, "--words", "clock token")
    assert code == 0 and payload["status"] == "all" and payload["omitted"] == 0, payload
    assert loaded(payload) == [("Clock skew breaks tokens", "words"), ("Keep commits small", "root"),
                               ("Pin the queue", "store"), ("Retry jobs once", "store"), ("Freeze the suite", "store")]
    assert payload["lessons"][0]["match"] == {"by": "words", "words": ["clock", "token"]}
    assert payload["store"] == {"files": 3, "lessons": 5}
    assert payload["used"] == sum(len(lesson["text"].encode()) for lesson in payload["lessons"])
    # A lesson's applies_when counts as its words.
    code, payload = select_lessons(forge, capsys, tmp_path, "--words", "clock", "--words", "time")
    assert [title for title, by in loaded(payload) if by == "words"] == ["Clock skew breaks tokens",
                                                                         "Freeze the suite"]


def test_a_lesson_lacking_its_conditions_governs_but_never_loads(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", entry("Keep commits small", when="committing work")
          + "## Pin the clock\nid: clock\nlevel: SHOULD\napplies_when: a test reads the time\n")
    write(tmp_path, ".nicodeen/lessons/jobs.md", "## Retry jobs once\npaths: jobs/**\nretire_when: never\n")
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "jobs/a.py", "--words", "clock")
    assert code == 0 and loaded(payload) == [("Keep commits small", "root")], payload
    assert payload["store"] == {"files": 2, "lessons": 1}
    assert payload["warnings"] == [".nicodeen/lessons.md: lesson 'Pin the clock' never loads: it lacks retire_when.",
                                   ".nicodeen/lessons/jobs.md: lesson 'Retry jobs once' never loads: it lacks "
                                   "applies_when."]
    write(tmp_path, ".nicodeen/lessons/jobs.md", "## Retry jobs once\npaths: jobs/**\n")
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "jobs/a.py")
    assert payload["warnings"][-1] == (".nicodeen/lessons/jobs.md: lesson 'Retry jobs once' never loads: it lacks "
                                       "applies_when and retire_when.")
    # As rules they govern as before, so a store of lessons.md alone keeps its rules exactly.
    assert [rule["title"] for rule in forge.lessons.rules(tmp_path)[0]] == ["Keep commits small", "Pin the clock",
                                                                           "Retry jobs once"]


def test_the_budget_counts_utf8_bytes(forge, capsys, tmp_path):
    # An arrow takes three bytes, so these lessons hold fewer than 12,000 characters but more than 12,000 bytes.
    write(tmp_path, ".nicodeen/lessons/area.md", "".join(
        f"## Arrow lesson {index}\npaths: area/**\napplies_when: changing area/\nretire_when: area/ is gone\n"
        f"{'→' * 1_500}\n" for index in range(3)))
    texts = [lesson["text"] for lesson in forge.lessons.loadable(tmp_path)[0]]
    assert sum(map(len, texts)) < 12_000 < sum(len(text.encode()) for text in texts)
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "area/a.py")
    assert code == 0 and payload["status"] == "selected" and payload["omitted"] == 1, payload["status"]
    assert payload["used"] == sum(len(text.encode()) for text in texts[:2]) <= 12_000


def test_lessons_that_fill_the_budget_to_the_byte_all_load(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons/area.md", "".join(sized(f"Area lesson {index}", "area/**", 400)
                                                         for index in range(30)))
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "area/a.py")
    assert (payload["status"], payload["used"], len(payload["lessons"])) == ("all", 12_000, 30)
    # With one more lesson elsewhere, the area's lessons still fill the budget to the byte.
    write(tmp_path, ".nicodeen/lessons/other.md", sized("Other lesson", "other/**", 400))
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "area/a.py")
    assert (payload["status"], payload["used"], len(payload["lessons"]), payload["omitted"]) == (
        "selected", 12_000, 30, 0)


# nicodeen-req: REQ-002
def test_binding_lessons_load_before_advisory_ones_wherever_they_come_from(forge, capsys, tmp_path):
    notes = "".join(entry(f"Project note {index}", when="changing anything") + "x" * 300 + "\n" for index in range(10))
    write(tmp_path, ".nicodeen/lessons.md", notes + entry("Never commit secrets", "id: secrets\nlevel: MUST NOT\n",
                                                          when="committing work")
          + entry("Pin versions", "id: pins\nlevel: SHOULD\n", when="adding a dependency"))
    write(tmp_path, ".nicodeen/lessons/src.md",
          "".join(sized(f"Source lesson {index}", "src/**") for index in range(30)))
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "src/app.py")
    assert code == 0 and payload["status"] == "selected" and payload["used"] <= 12_000, payload["status"]
    # A MUST or MUST NOT lesson that applies across the project never gives way to advisory lessons, even those
    # whose paths match; the advisory project-wide lessons then fill what is left in file order.
    titles = loaded(payload)
    notes = [title for title, by in titles if title.startswith("Project note")]
    assert titles == [("Never commit secrets", "root"), *((f"Source lesson {index}", "path") for index in range(30)),
                      *((title, "root") for title in notes), ("Pin versions", "root")]
    assert notes == [f"Project note {index}" for index in range(len(notes))] and len(notes) < 10
    assert payload["omitted"] == 10 - len(notes) and "MUST" not in payload["next_action"]


# nicodeen-req: REQ-002
def test_binding_lessons_that_do_not_fit_are_counted_apart(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", "".join(entry(f"Project note {index}", when="changing anything")
                                                    + "x" * 300 + "\n" for index in range(2)))
    for part in range(2):
        write(tmp_path, f".nicodeen/lessons/src-{part}.md",
              "".join(sized(f"Source rule {part}-{index}", "src/**", fields=f"id: src-{part}-{index}\nlevel: MUST\n")
                      for index in range(20)))
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "src/app.py")
    assert code == 0 and payload["status"] == "selected" and payload["used"] == 33 * 360, payload["status"]
    assert [by for _, by in loaded(payload)] == ["path"] * 33 and payload["omitted"] == 9
    assert payload["next_action"] == ("9 lessons that apply here (7 MUST or MUST NOT) did not fit the 12,000-byte "
                                      "budget; work from the lessons returned and select once per start: a later start "
                                      "whose touched files and words match fewer lessons can load them.")
    # The rules check needs a verdict for each of them, so rules select lists all 40 and says they pass the budget.
    code, rules = rule_tests.select(forge, capsys, tmp_path, "--touched", "src/app.py", "--limit", "all")
    assert code == 0 and len(rules["rules"]) == 40 and rules["warnings"] == [
        "The 40 MUST or MUST NOT lessons that match here hold 14,400 bytes, past the 12,000-byte lessons budget; all "
        "are listed, as each needs a verdict. Merge, shorten or retire some, or narrow their paths, to keep reviews "
        "within the budget."], rules["warnings"]


def test_a_lesson_larger_than_the_budget_never_loads_and_says_so(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", entry("Keep commits small", when="committing work")
          + sized("Huge lesson", "huge/**", 13_000))
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "huge/a.py")
    assert code == 0 and loaded(payload) == [("Keep commits small", "root")], payload["lessons"]
    assert payload["status"] == "selected" and payload["omitted"] == 0 and "next_action" not in payload
    assert payload["warnings"] == [".nicodeen/lessons.md: lesson 'Huge lesson' never loads: its 13,000 bytes exceed "
                                   "the 12,000-byte budget; split it into smaller lessons."]


def test_a_lesson_of_exactly_the_budget_loads_without_a_warning(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", sized("Full lesson", "full/**", 12_000))
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "full/a.py")
    assert code == 0 and [lesson["title"] for lesson in payload["lessons"]] == ["Full lesson"], payload["lessons"]
    assert payload["used"] == 12_000 and payload["omitted"] == 0 and payload["warnings"] == [], payload
    code, rules = rule_tests.select(forge, capsys, tmp_path, "--touched", "full/a.py")
    assert code == 0 and [(rule["source"], rule["line"]) for rule in rules["rules"]] == [
        (".nicodeen/lessons.md", 1)], rules
    assert rules["warnings"] == [], rules

def test_lessons_select_explains_its_options(forge, capsys):
    with pytest.raises(SystemExit):
        forge.entrypoint.main(["lessons", "select", "--help"])
    usage = " ".join(capsys.readouterr().out.split())
    for option in ("Print, as JSON, the lessons that apply to the touched files and words, MUST and MUST NOT ones "
                   "first, within 12,000 bytes of lesson text.",
                   "--target-dir TARGET_DIR The project folder that keeps the lessons; the current folder by default.",
                   "--touched TOUCHED A touched path; repeatable.", "--words WORDS Text whose words"):
        assert option in usage, usage
    with pytest.raises(SystemExit):
        forge.entrypoint.main(["rules", "select", "--help"])
    usage = " ".join(capsys.readouterr().out.split())
    for option in ("Print, as JSON, the rules, ADRs and lessons that cover the touched files and words",
                   "--planning-dir PLANNING_DIR The plan's folder", "--stage {plan,finish} plan adds the files",
                   "--target-dir TARGET_DIR The project folder; the plan's target, else the current folder"):
        assert option in usage, usage


def test_pretty_output_shows_each_lesson_loaded(forge, capsys, tmp_path):
    large_store(tmp_path)
    touched = ("--touched", "area03/a.py", "--touched", "area04/a.py")
    _, payload = select_lessons(forge, capsys, tmp_path, *touched)
    code = forge.entrypoint.main(["--pretty", "lessons", "select", "--target-dir", str(tmp_path), *touched])
    text = capsys.readouterr().out
    assert code == 0 and "Planning dir" not in text, text
    assert text.startswith(f"Lessons: {len(payload['lessons'])} of 304 loaded (selected), {payload['used']:,} of "
                           "12,000 bytes\n\n.nicodeen/lessons/area-03.md:1 (path)\nArea 3 lesson 0\n"
                           "paths: area03/**\n"), text
    assert text.endswith(f"\nNext: {payload['next_action']}\n"), text


def test_pretty_output_never_prints_a_control_character(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", entry("Color the log", when="printing \x1b[31mred\x1b[0m text")
          + "\tIndent with tabs.\n")
    code = forge.entrypoint.main(["--pretty", "lessons", "select", "--target-dir", str(tmp_path)])
    text = capsys.readouterr().out
    assert code == 0 and "\x1b" not in text and "\n        Indent with tabs.\n" in text, text
    assert f"\n{repr('applies_when: printing ' + chr(27) + '[31mred' + chr(27) + '[0m text')}\n" in text, text


def test_a_field_name_written_another_way_warns_on_its_line(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons/jobs.md",
          "## Add jitter\nid: retry-jitter\nlevle: MUST\npath: jobs/retry/**\napplies-when: changing retry delays\n"
          "retire_whn: never\n\n## Keep jobs small\nLevel: must\npaths: jobs/**\napplies_when: adding a job\n"
          "retire_when: the queue caps jobs itself\n\nNote: prose like this stays prose.\n")
    prefix = ".nicodeen/lessons/jobs.md: Lesson"
    meant = "which does not count; if it means {}:, write that in lowercase at the start of the line."
    assert forge.lessons.check(tmp_path)["warnings"] == [
        f"{prefix} 'Add jitter' has levle: on line 3, " + meant.format("level"),
        f"{prefix} 'Add jitter' has path: on line 4, " + meant.format("paths"),
        f"{prefix} 'Add jitter' has applies-when: on line 5, " + meant.format("applies_when"),
        f"{prefix} 'Add jitter' has retire_whn: on line 6, " + meant.format("retire_when"),
        f"{prefix} 'Keep jobs small' has Level: on line 9, which does not count; write level: in lowercase at the "
        "start of the line."]
    # Misnamed lines never count, and the fields after one still read as opening lines.
    rules, _ = forge.lessons.rules(tmp_path)
    assert [(rule["title"], rule["level"], rule["paths"]) for rule in rules] == [("Add jitter", None, []),
                                                                                 ("Keep jobs small", None, ["jobs/**"])]


def test_binding_lessons_rank_first_as_rules_select_ranks_them(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", entry("Retry jobs safely", "id: retry-safe\nlevel: MUST\n",
                                                  when="retrying jobs")
          + entry("Retry jobs with backoff", when="retrying jobs"))
    write(tmp_path, ".nicodeen/lessons/jobs.md", entry("Retry jobs once", "paths: jobs/**\n"))
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "jobs/a.py", "--words", "retry jobs")
    assert loaded(payload) == [("Retry jobs safely", "words"), ("Retry jobs once", "path"),
                               ("Retry jobs with backoff", "words")], payload


def test_the_current_folder_is_the_default_target_and_touched_folders_match(forge, capsys, tmp_path, monkeypatch):
    large_store(tmp_path)
    (tmp_path / "area03").mkdir()
    monkeypatch.chdir(tmp_path)
    code, payload = lesson_tests.invoke(forge, capsys, "lessons", "select", "--touched", "area03")
    assert code == 0 and payload["touched"] == ["area03"] and payload["status"] == "selected", payload["status"]
    assert loaded(payload)[:31] == [("Retry jobs once", "path"),
                                    *((f"Area 3 lesson {index}", "path") for index in range(30))]
    assert payload["warnings"][-1].startswith("Rules match files, so these folders select each rule"), payload


def test_a_target_whose_link_loops_is_refused(forge, capsys, tmp_path):
    loop = tmp_path / "loop"
    try:
        loop.symlink_to(loop)
    except OSError as error:
        pytest.skip(f"symlinks unavailable: {error}")
    code, payload = select_lessons(forge, capsys, loop)
    assert code == 1 and payload["error_code"] == "rules-bad-arguments", payload
    # With a plan, the target given is still the one at fault, not the plan's config.
    code, payload = rule_tests.select(forge, capsys, loop, "--planning-dir", str(make_plan(tmp_path / "plan")),
                                      "--stage", "plan")
    assert code == 1 and payload["error_code"] == "rules-bad-arguments", payload


@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason=PERMISSIONS)
def test_a_target_that_cannot_be_checked_is_refused(forge, capsys, tmp_path):
    locked = write(tmp_path, "locked/repo/.nicodeen/lessons.md", ENTRY).parents[2]
    target = locked.resolve() / "repo"
    locked.chmod(0)
    try:
        # Before Python 3.14 checking the folder raises; the target is refused as later versions refuse it.
        for command in (("lessons", "select"), ("rules", "select")):
            code, payload = lesson_tests.invoke(forge, capsys, *command, "--target-dir", str(target))
            assert code == 1 and payload == {"success": False, "error_code": "rules-bad-arguments",
                                             "error": f"The target {target} is not a folder."}, payload
    finally:
        locked.chmod(0o755)

@pytest.mark.skipif(not hasattr(os, "geteuid") or os.geteuid() == 0, reason=PERMISSIONS)
def test_a_touched_path_in_a_folder_out_of_reach_still_selects(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons/locked.md", entry("Locked lesson", "paths: locked/**\n"))
    (tmp_path / "locked").mkdir()
    (tmp_path / "locked").chmod(0)
    try:
        code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "locked/x.py")
    finally:
        (tmp_path / "locked").chmod(0o755)
    assert code == 0 and loaded(payload) == [("Locked lesson", "path")], payload


def test_without_lessons_nothing_loads_and_outside_paths_are_refused(forge, capsys, tmp_path):
    code, payload = select_lessons(forge, capsys, tmp_path, "--touched", "src/labels.py")
    assert code == 0 and payload == {"success": True, "status": "none", "budget": 12_000, "used": 0,
                                     "store": {"files": 0, "lessons": 0}, "touched": ["src/labels.py"],
                                     "lessons": [], "omitted": 0, "warnings": []}
    code, payload = select_lessons(forge, capsys, tmp_path / "inner", "--touched", "src/labels.py")
    assert code == 1 and payload["error_code"] == "rules-bad-arguments", payload
    (tmp_path / "inner").mkdir()
    code, payload = select_lessons(forge, capsys, tmp_path / "inner", "--touched", "../labels.py")
    assert code == 1 and payload["success"] is False and payload["error_code"] == "rules-path-outside", payload


# Adding one ---------------------------------------------------------------------------------------------------------

def add(root, title="Store times in UTC", *args, code=0, applies="writing a date", retire="the database stores zones"):
    """Run `lessons add` and return its report."""
    run = run_raw("lessons", "add", "--target-dir", str(root), "--title", title, "--applies-when", applies, "--retire-when", retire, *args)
    assert run.returncode == code, run.stdout + run.stderr
    return json.loads(run.stdout)


def test_an_added_lesson_is_loaded_for_the_work_it_names(forge, tmp_path):
    report = add(tmp_path, "Store  times in\nUTC", "--text", "Servers sit in three zones. Use `datetime.now(UTC)`.")
    assert (report["path"], report["line"]) == (".nicodeen/lessons.md", 1) and report["near"] == []
    assert (tmp_path / report["path"]).read_text(encoding="utf-8") == (
        "## Store times in UTC\napplies_when: writing a date\nretire_when: the database stores zones\n\n"
        "Servers sit in three zones. Use `datetime.now(UTC)`.\n")
    second = add(tmp_path, "Round prices half to even", "--file", "money", "--level", "MUST", "--id", "round-prices", "--paths", "src/money/**, !src/money/old/**")
    assert second["path"] == ".nicodeen/lessons/money.md" and forge.lessons.check(tmp_path)["problems"] == []
    chosen = json.loads(run_raw("lessons", "select", "--target-dir", str(tmp_path), "--touched", "src/money/total.py").stdout)
    assert "Round prices half to even" in json.dumps(chosen)


@pytest.mark.parametrize("state", [".nicodeen", ".forge"])
def test_lessons_added_at_the_same_time_all_stay(forge, tmp_path, monkeypatch, state):
    """Each waits for the one before it, by a lock that Git never lists."""
    def one(number):
        return forge.lessons.add(tmp_path, f"Keep metric {number}", applies_when="reporting", retire_when="nobody reads it")["path"]

    git(tmp_path, "init", "-q")
    write(tmp_path, f"{state}/lessons.md", entry("Retry queues twice"))
    with ThreadPoolExecutor(8) as pool:
        assert set(pool.map(one, range(8))) == {f"{state}/lessons.md"} and forge.lessons.check(tmp_path)["entries"] == 9
    assert git(tmp_path, "status", "--porcelain", "-uall") == f"?? {state}/lessons.md"
    lock = forge.storage.file_lock
    monkeypatch.setattr(forge.storage, "file_lock", lambda path: lock(path, 0.1))
    with lock(tmp_path / state / "briefs/lessons"), pytest.raises(TimeoutError, match="Timed out waiting for state lock: .*lessons.lock"):
        one(8)


@pytest.mark.parametrize("title, args, why", [
    ("Store all times in UTC", (), "The lessons already say this; edit that entry instead: .nicodeen/lessons.md:1 Store times in UTC"),
    ("Use one date library", ("--level", "MUST"), "id"), ("Use one date library", ("--file", "../notes"), "cannot name a lessons file"),
    ("Use one date library", ("--text", "Why\n\n## Another\n"), "must read as one entry"), ("Use one date library", ("--text", "x" * 13_000), "full"),
    ("Always store your times in UTC", (), "edit that entry instead"), ("Use one date library", ("--text", "Such as:\n\n```python\nnow(UTC)"), "left open"),
    ("Use one date library", ("--text", "<!-- Not yet"), "left open"), ("", (), "Give the lesson a title"), ("  ... ", (), "Give the lesson a title"),
    ("Use one date library", ("--text", "The key is " + "sk_" + "live_" + "a1B2" * 6), "looks like it holds a secret"),
    ("Use one\x1b[2J date library", (), "control characters")])
def test_a_lesson_that_would_not_load_or_is_said_already_is_refused(tmp_path, title, args, why):
    path = tmp_path / add(tmp_path)["path"]
    before = path.read_bytes()
    assert why in add(tmp_path, title, *args, code=1)["error"]
    assert path.read_bytes() == before and [item.name for item in path.parent.iterdir() if item.is_file()] == ["lessons.md"]


@pytest.mark.parametrize("title", ["Store prices in cents", "Never store times in UTC", "Store times in UTF", "Store times in UTC as text"])
def test_a_lesson_close_to_another_is_added_and_names_it(tmp_path, title):
    add(tmp_path)
    assert add(tmp_path, title)["near"] == [".nicodeen/lessons.md:1 Store times in UTC"]


def test_an_added_lesson_leaves_the_rest_of_the_file_as_it_is(forge, tmp_path):
    kept = b"\xef\xbb\xbf" + entry("Retry queues twice").replace("\n", "\r\n").encode()
    path = tmp_path / ".nicodeen/lessons.md"
    path.parent.mkdir()
    path.write_bytes(kept)
    add(tmp_path, "Store times in UTC", "--text", "One.\nTwo.")
    after = path.read_bytes()
    assert after == kept.rstrip() + ("\r\n\r\n## Store times in UTC\r\napplies_when: writing a date\r\nretire_when: the database stores zones\r\n\r\nOne.\r\nTwo.\r\n").encode()
    assert forge.lessons.check(tmp_path)["entries"] == 2


def test_a_lesson_joins_the_store_a_project_has(tmp_path):
    write(tmp_path, ".forge/lessons.md", entry("Retry queues twice"))
    report = add(tmp_path)
    assert report["path"] == ".forge/lessons.md" and report["line"] == 5
