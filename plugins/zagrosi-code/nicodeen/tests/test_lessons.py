"""The learning loop's `.nicodeen/lessons.md` (Forge-era: `.forge/lessons.md`): its check and the final
postflight's `lessons` gate."""

from __future__ import annotations

import json

import pytest

from forge_test_helpers import MANUAL_WAIVER, load_zagrosi_module
from test_compact_plan import SECTION, make_plan

ENTRY = ("## Retry jobs must be idempotent\n"
         "applies_when: changing jobs/ or the retry queue\n"
         "retire_when: the queue deduplicates deliveries itself\n")


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


def write(target, content, state=".nicodeen"):
    path = target / state / "lessons.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode())


def entries(count, size=0):
    """`count` valid entries padded to `size` bytes in total."""
    text = "".join(ENTRY.replace("idempotent", f"idempotent {number}") for number in range(count))
    return text + "x" * (size - len(text.encode())) if size else text


def test_check_accepts_valid_lessons_and_reports_each_problem(forge, tmp_path):
    assert forge.lessons.check(tmp_path) is None
    write(tmp_path, "# Lessons\n\nRead the matching entries before planning.\n\n" + ENTRY + "### Notes\nKept with it.\n")
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["entries"] == 1 and report["problems"] == []

    write(tmp_path, ENTRY + "## Pin the clock in tests\napplies_when:   \n")
    assert forge.lessons.check(tmp_path)["problems"] == [
        "Lesson 'Pin the clock in tests' lacks applies_when.", "Lesson 'Pin the clock in tests' lacks retire_when."]

    write(tmp_path, b"## Bad bytes\napplies_when: \xff\nretire_when: never\n")
    assert forge.lessons.check(tmp_path)["problems"] == [".nicodeen/lessons.md is not UTF-8 text."]


def test_check_caps_entries_and_bytes(forge, tmp_path):
    write(tmp_path, entries(30, 12_000))
    assert forge.lessons.check(tmp_path)["success"]

    write(tmp_path, entries(31))
    assert forge.lessons.check(tmp_path)["problems"] == [
        ".nicodeen/lessons.md has 31 entries; the cap is 30. Retire or merge entries."]

    write(tmp_path, entries(1, 12_001))
    assert forge.lessons.check(tmp_path)["problems"] == [
        ".nicodeen/lessons.md has 12001 bytes; the cap is 12000. Retire or merge entries."]


def test_check_ignores_byte_order_marks_and_crlf(forge, tmp_path):
    # A byte order mark or the CRLF line endings a Windows checkout writes change nothing.
    write(tmp_path, b"\xef\xbb\xbf" + ENTRY.encode())
    assert forge.lessons.check(tmp_path) == {"path": ".nicodeen/lessons.md", "entries": 1, "bytes": len(ENTRY),
                                             "problems": [], "success": True}
    write(tmp_path, entries(30, 12_000).replace("\n", "\r\n"))
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["bytes"] == 12_000, report


@pytest.mark.parametrize("link", [".nicodeen/lessons.md", ".nicodeen"])
def test_check_refuses_a_lessons_file_reached_through_a_link(forge, tmp_path, link):
    # A link, as the file or as the folder holding it, could read outside the target.
    outside, target = tmp_path / "outside", tmp_path / "target"
    outside.mkdir()
    (outside / "lessons.md").write_text(ENTRY)
    (target / link).parent.mkdir(parents=True)
    try:
        (target / link).symlink_to(outside / "lessons.md" if link.endswith(".md") else outside)
    except OSError as error:
        pytest.skip(f"symlinks unavailable: {error}")
    assert forge.lessons.check(target) == {"path": ".nicodeen/lessons.md", "entries": 0, "bytes": 0,
                                           "problems": [".nicodeen/lessons.md is reached through a symbolic link."],
                                           "success": False}


def test_forge_era_lessons_file_is_checked_where_it_is(forge, tmp_path):
    write(tmp_path, ENTRY, ".forge")
    assert forge.lessons.check(tmp_path) == {"path": ".forge/lessons.md", "entries": 1, "bytes": len(ENTRY),
                                             "problems": [], "success": True}
    # Plan research reads one file, so a second would hide its entries.
    write(tmp_path, ENTRY)
    assert forge.lessons.check(tmp_path)["problems"] == [
        ".forge/lessons.md and .nicodeen/lessons.md both exist; merge them into .nicodeen/lessons.md."]


@pytest.fixture
def target(tmp_path):
    path = tmp_path / "repo"
    (path / "src").mkdir(parents=True)
    (path / "tests").mkdir()
    (path / "src/labels.py").write_text("def normalize(value):\n    return value.strip()\n")
    (path / "tests/test_labels.py").write_text("def test_trim_edges():\n    assert True\n")
    return path


def invoke(forge, capsys, *args):
    code = forge.entrypoint.main(list(args))
    return code, json.loads(capsys.readouterr().out)


def postflight(forge, capsys, planning, target):
    return invoke(forge, capsys, "postflight", "--phase", "implement", "--planning-dir", str(planning),
                  "--sections-dir", str(planning / "sections"), "--target-dir", str(target), "--depth", "lean",
                  "--flight", "strict")


def finish(forge, capsys, planning, target):
    sections = str(planning / "sections")
    for args in (("implement-setup", "--sections-dir", sections, "--target-dir", str(target), "--flight", "off"),
                 ("implement-record-section", "--sections-dir", sections, "--target-dir", str(target), "--section",
                  SECTION, "--review-status", "pass", "--flight", "off", "--verification-source", "attestation",
                  "--verification-outcome", "passed", "--verification", "Targeted checks passed", *MANUAL_WAIVER),
                 ("implement-verify", "--planning-dir", str(planning), "--target-dir", str(target), "--source",
                  "attestation", "--outcome", "passed", "--evidence", "Full suite passed")):
        code, payload = invoke(forge, capsys, *args)
        assert code == 0, payload
    return postflight(forge, capsys, planning, target)


def gate_names(payload):
    return [gate["name"] for gate in payload["gates"]]


def test_final_postflight_gates_lessons_only_when_the_file_exists(forge, capsys, tmp_path, target):
    planning = make_plan(tmp_path / "plan")
    code, payload = finish(forge, capsys, planning, target)
    assert code == 0 and "lessons" not in gate_names(payload), payload["blocking_gates"]

    # Receipts ignore the lessons file, so writing it after the integration capture keeps that receipt current.
    write(target, ENTRY)
    code, payload = postflight(forge, capsys, planning, target)
    assert code == 0 and "lessons" in gate_names(payload), payload["blocking_gates"]

    write(target, ENTRY.replace("retire_when", "retire"))
    code, payload = postflight(forge, capsys, planning, target)
    assert code == 1 and payload["blocking_gates"] == ["lessons"], payload["blocking_gates"]
    gate = next(gate for gate in payload["gates"] if gate["name"] == "lessons")
    assert gate["required"] and gate["payload"]["problems"] == ["Lesson 'Retry jobs must be idempotent' lacks retire_when."]

    # Any other new file still stales the receipt.
    write(target, ENTRY)
    (target / "src/extra.py").write_text("VALUE = 1\n")
    code, payload = postflight(forge, capsys, planning, target)
    assert code == 1 and payload["blocking_gates"] == ["integration-verification"], payload["blocking_gates"]


def test_receipts_ignore_only_the_lessons_file(forge, capsys, tmp_path, target):
    planning = make_plan(tmp_path / "plan")
    code, payload = finish(forge, capsys, planning, target)
    assert code == 0, payload["blocking_gates"]
    (target / ".nicodeen").mkdir()
    (target / ".nicodeen/notes.md").write_text("Kept beside the lessons file.\n")
    code, payload = postflight(forge, capsys, planning, target)
    assert code == 1 and payload["blocking_gates"] == ["integration-verification"], payload["blocking_gates"]


def test_receipts_ignore_a_forge_era_lessons_file(forge, capsys, tmp_path, target):
    planning = make_plan(tmp_path / "plan")
    code, payload = finish(forge, capsys, planning, target)
    assert code == 0, payload["blocking_gates"]
    write(target, ENTRY, ".forge")
    code, payload = postflight(forge, capsys, planning, target)
    assert code == 0 and "lessons" in gate_names(payload), payload["blocking_gates"]
