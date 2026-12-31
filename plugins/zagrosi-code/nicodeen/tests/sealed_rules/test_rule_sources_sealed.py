import os

import pytest

from forge_test_helpers import load_zagrosi_module
from sealed_rule_support import finish_run, make_plan, postflight, write


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


def lesson(title, fields=()):
    return "\n".join(
        [
            f"## {title}",
            *fields,
            "applies_when: changing shipment dispatch",
            "retire_when: dispatch is retired",
            "",
        ]
    )


def source_snapshot(paths):
    return {path: (path.read_bytes(), path.stat().st_mtime_ns) for path in paths}


def rule_file(header, items):
    prefix = f"---\n{header}\n---\n" if header else ""
    return prefix + "# Dispatch policy\n\n### Rules\n" + items + "\n"


# nicodeen-req: REQ-002
@pytest.mark.parametrize("state_dir", [".nicodeen", ".forge"])
def test_old_new_advisory_and_superseded_lessons(forge, tmp_path, state_dir):
    entries = (
        lesson("Batch dispatch")
        + lesson("Tag shipments", ["id: tag.shipments_2"])
        + lesson(
            "Queue parcels",
            ["id: Dispatch-4", "level: muSt nOt", "paths: jobs/**, !jobs/legacy/**"],
        )
        + lesson("Former policy", ["id: old", "superseded_by: Dispatch-4"])
    )
    relative = f"{state_dir}/lessons.md"
    write(tmp_path, relative, entries)
    assert forge.lessons.check(tmp_path) == {
        "path": relative,
        "entries": 4,
        "bytes": len(entries.encode()),
        "problems": [],
        "success": True,
    }
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert not warnings
    by_title = {rule["title"]: rule for rule in rules}
    assert set(by_title) == {"Batch dispatch", "Tag shipments", "Queue parcels"}
    assert by_title["Batch dispatch"]["level"] is None
    assert by_title["Tag shipments"]["id"] == "tag.shipments_2"
    assert by_title["Tag shipments"]["level"] is None
    binding = by_title["Queue parcels"]
    assert (binding["id"], binding["level"], binding["source"]) == (
        "Dispatch-4", "MUST NOT", relative,
    )
    assert binding["paths"] == ["jobs/**", "!jobs/legacy/**"]


# nicodeen-req: REQ-002
@pytest.mark.parametrize("separator", ["", "Background on shipment manifests."])
def test_field_after_header_warns_and_leaves_lesson_advisory(forge, tmp_path, separator):
    contents = lesson("Check manifests", ["id: manifest", separator, "level: MUST"])
    write(tmp_path, ".nicodeen/lessons.md", contents)
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["problems"] == []
    assert report["warnings"]
    rules, _ = forge.rule_sources.load(tmp_path)
    assert [(rule["id"], rule["level"]) for rule in rules] == [("manifest", None)]


BAD_FIELDS = [
    ("id", ["id:"]),
    ("level", ["id: first", "level:"]),
    ("paths", ["id: first", "paths:"]),
    ("superseded_by", ["id: first", "superseded_by:"]),
    ("id", ["id: first", "id: second"]),
    ("level", ["id: first", "level: MUST", "level: SHOULD"]),
    ("paths", ["id: first", "paths: jobs/**", "paths: api/**"]),
    ("superseded_by", ["id: first", "superseded_by: other", "superseded_by: last"]),
    ("id", ["id: _leading"]),
    ("id", ["id: invalid/slash"]),
    ("id", ["id: " + "x" * 65]),
    ("level", ["id: first", "level: OPTIONAL"]),
    ("level", ["level: MUST"]),
    *[("paths", ["id: first", f"paths: jobs/**, {bad}"]) for bad in (
        "/outside", "C:/outside", "~/outside", r"jobs\queue", "jobs//queue",
        "jobs/./queue", "jobs/../queue", "!",
    )],
]


# nicodeen-req: REQ-002
@pytest.mark.parametrize(("field", "fields"), BAD_FIELDS)
def test_lesson_problems_identify_the_entry_and_malformed_field(forge, tmp_path, field, fields):
    write(tmp_path, ".nicodeen/lessons.md", lesson("Inspect parcels", fields))
    report = forge.lessons.check(tmp_path)
    assert report["success"] is False
    assert any(
        problem.startswith("Lesson 'Inspect parcels'") and field in problem
        for problem in report["problems"]
    ), report


# nicodeen-req: REQ-002
def test_distinct_entries_cannot_share_an_id(forge, tmp_path):
    contents = lesson("Parcel retries", ["id: shared"]) + lesson("Queue depth", ["id: shared"])
    write(tmp_path, ".nicodeen/lessons.md", contents)
    report = forge.lessons.check(tmp_path)
    assert report["success"] is False
    assert any(
        problem.startswith(("Lesson 'Parcel retries'", "Lesson 'Queue depth'")) and "id" in problem
        for problem in report["problems"]
    ), report


# nicodeen-req: REQ-002
def test_independent_field_defects_each_get_a_problem(forge, tmp_path):
    identifier = "a" * 64
    path = write(tmp_path, ".nicodeen/lessons.md", lesson("Label totes", [f"id: {identifier}", "level: MUST"]))
    assert forge.lessons.check(tmp_path)["problems"] == []
    path.write_text(lesson("Label totes", [f"id: {identifier}", "level: UNKNOWN",
                    "paths: totes/../labels", "superseded_by:"]), encoding="utf-8")
    report = forge.lessons.check(tmp_path)
    assert not report["success"]
    assert len(report["problems"]) == 3
    for field in ("level", "paths", "superseded_by"):
        assert any(problem.startswith("Lesson 'Label totes'") and field in problem for problem in report["problems"])


# nicodeen-req: REQ-002
def test_optional_fields_count_against_the_existing_caps(forge, tmp_path):
    valid = "".join(lesson(f"Parcel {n}", [f"id: manifest-{n}", "level: SHOULD"]) for n in range(30))
    at_limit = valid.ljust(12_000, "x")
    path = write(tmp_path, ".nicodeen/lessons.md", at_limit)
    assert forge.lessons.check(tmp_path)["success"]
    path.write_bytes((at_limit + "x").encode())
    over_bytes = forge.lessons.check(tmp_path)
    assert over_bytes["success"] is False and over_bytes["bytes"] == 12_001
    path.write_bytes((valid + lesson("Extra parcel", ["id: manifest-extra"])).encode())
    over_count = forge.lessons.check(tmp_path)
    assert over_count["success"] is False and over_count["entries"] == 31


# nicodeen-req: REQ-002
def test_final_lessons_gate_rejects_each_malformed_field_in_isolation(forge, capsys, tmp_path):
    target = tmp_path / "repo"
    write(target, "src/labels.py", "def normalize(value):\n    return value.strip()\n")
    write(target, "tests/test_labels.py", "def test_trim_edges():\n    assert ' A '.strip() == 'A'\n")
    plan = make_plan(target)
    code, run = finish_run(forge, capsys, target, plan)
    assert code == 0, run
    for field, fields in [
        ("id", ["id: invalid/id"]),
        ("level", ["id: dispatch", "level: SOMETIMES"]),
        ("paths", ["id: dispatch", "paths: jobs/../manifests"]),
        ("superseded_by", ["id: dispatch", "superseded_by:"]),
    ]:
        write(target, ".nicodeen/lessons.md", lesson("Inspect parcels", fields))
        code, report = postflight(forge, capsys, target, plan)
        assert code == 1 and "lessons" in report["blocking_gates"], (field, report)
        gate = next(item for item in report["gates"] if item["name"] == "lessons")
        assert gate["required"]
        assert any(
            problem.startswith("Lesson 'Inspect parcels'") and field in problem
            for problem in gate["payload"]["problems"]
        ), (field, gate)


# nicodeen-req: REQ-003
def test_adr_layouts_resolve_status_precedence_and_cite_governing_decisions(forge, tmp_path):
    documents = {
        "docs/adr/0007-parcels.md": (
            "# 7. Parcel labels\n\n## Status\n\nAccepted\n\n## Decision\n\nPrint each label.\n"
            + "a" * 520 + "DO_NOT_EXCERPT\n"
        ),
        "doc/adr/0010-delivery.md": (
            "# Delivery window\n\n* Status: active\n\n## Decision Outcome\n\nUse local hours.\n"
        ),
        "docs/decisions/route-cache.md": (
            "---\nstatus: approved\n---\n# Route cache\n\n- Status: rejected\n\n"
            "## Decision Outcome\n\nCache by postcode.\n"
        ),
        "docs/adr/0080-depots.md": (
            "# Depot queues\n\n- **Status:** adopted\n\n## Status\n\nwithdrawn\n\n"
            "## Decision\n\nIsolate each depot.\n"
        ),
        "docs/decisions/0012-manifest.md": "# Manifest stamps\n\nStamp each manifest.\n",
        "doc/adr/0040-retired.md": "# Retired labels\n\n## Status\n\nAccepted, superseded by ADR-0080\n",
        "doc/adr/0041-draft.md": "---\nstatus: draft\n---\n# Draft labels\n\nStatus: accepted\n",
        "docs/decisions/experimental.md": "# Experimental queues\n\nStatus: experimenting\n",
    }
    paths = [write(tmp_path, name, body) for name, body in documents.items()]
    for path in paths:
        os.utime(path, (1_600_000_000, 1_600_000_000))
    before = source_snapshot(paths)
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert source_snapshot(paths) == before
    expected = {
        "ADR-0007": ("Parcel labels", "docs/adr/0007-parcels.md", "Print each label."),
        "ADR-0010": ("Delivery window", "doc/adr/0010-delivery.md", "Use local hours."),
        "ADR-route-cache": ("Route cache", "docs/decisions/route-cache.md", "Cache by postcode."),
        "ADR-0080": ("Depot queues", "docs/adr/0080-depots.md", "Isolate each depot."),
        "ADR-0012": ("Manifest stamps", "docs/decisions/0012-manifest.md", "Stamp each manifest."),
    }
    assert {rule["id"] for rule in rules} == set(expected)
    for rule in rules:
        title, source, excerpt = expected[rule["id"]]
        assert (rule["level"], rule["title"], rule["source"]) == ("MUST", title, source)
        assert title in rule["text"] and excerpt in rule["text"]
        assert "DO_NOT_EXCERPT" not in rule["text"]
        assert not rule["paths"]
    assert any("experimental.md" in str(warning) for warning in warnings)


# nicodeen-req: REQ-003
def test_only_top_level_decisions_and_top_level_rule_files_govern(forge, tmp_path):
    for name in [
        "docs/adr/README.md", "doc/adr/index.md", "docs/decisions/adr-template-copy.md",
        "docs/adr/archive/0001-indexing.md", "decisions/0002-bins.md",
    ]:
        write(tmp_path, name, "# Parcel indexing\n\n## Decision\n\nTrack returns.\n")
    write(tmp_path, ".actual/rules/archive/old.md", rule_file("", "- **ARCHIVE** MUST: Track parcels."))
    rules, _ = forge.rule_sources.load(tmp_path)
    assert rules == []


# nicodeen-req: REQ-003
@pytest.mark.parametrize("layout", ["nygard", "madr2", "madr3", "rule-file"])
def test_each_layout_filters_active_missing_and_inactive_statuses(forge, tmp_path, layout):
    governing = [None, "accepted", "active", "approved", "adopted"]
    inactive = [
        "superseded", "deprecated", "rejected", "withdrawn", "obsolete", "abandoned",
        "retired", "proposed", "draft", "experiment", "accepted but retired",
    ]
    expected = set()
    unknown_status_file = None
    for number, status in enumerate(governing + inactive, 1):
        stem = f"{number:04d}"
        if layout == "rule-file":
            identifier = f"R-{stem}"
            header = f"metadata:\n  actual:\n    status: {status}" if status else ""
            body = rule_file(header, f"- **{identifier}** MUST: Scan packages.")
            path = f".actual/rules/{stem}-packages.md"
        else:
            identifier = f"ADR-{stem}"
            heading = "# Package scans\n\n"
            if layout == "nygard":
                body = heading + (f"## Status\n\n{status}\n\n" if status else "")
            elif layout == "madr2":
                body = heading + (f"* Status: {status}\n\n" if status else "")
            else:
                body = (f"---\nstatus: {status}\n---\n" if status else "") + heading
            body += "## Decision\n\nScan packages.\n"
            path = f"docs/adr/{stem}-packages.md"
        write(tmp_path, path, body)
        if status in governing:
            expected.add(identifier)
        if status == "experiment":
            unknown_status_file = path.split("/")[-1]
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert sorted(rule["id"] for rule in rules) == sorted(expected)
    assert any(unknown_status_file in str(warning) for warning in warnings)


# nicodeen-req: REQ-003
def test_rule_file_headers_sections_and_source_order_are_preserved(forge, tmp_path):
    header = (
        "metadata:\n  scope:\n    root: 'services/dispatch' # repository-relative\n"
        "    paths:\n      - \"queue/**\"\n      - '!queue/legacy/**'\n  actual:\n    status: accepted"
    )
    items = (
        "- **TRACE-1** MUST NOT: Discard tracking codes.\n"
        "- **TRACE-2** SHOULD NOT: Poll disabled scanners.\n"
        "### Background\n- **OUTSIDE** MUST: Ignore this example."
    )
    relative = ".actual/rules/dispatch.md"
    flow = (
        "metadata:\n  scope:\n    paths: ['manifests/**', '!manifests/old/**']\n"
        "  actual:\n    status: approved"
    )
    paths = [
        write(tmp_path, relative, rule_file(header, items)),
        write(tmp_path, ".actual/rules/manifests.md", rule_file(flow, "- **STAMP** SHOULD: Stamp parcels.")),
        write(tmp_path, ".actual/rules/global.md", rule_file("", "- **SCAN** MUST: Scan each return.")),
        write(tmp_path, ".actual/rules/inactive.md", rule_file(
            "metadata:\n  actual:\n    status: deprecated", "- **OLD** MUST: Use the old scanner.",
        )),
        write(tmp_path, ".nicodeen/lessons.md", lesson("Count totes", ["id: count-totes"])),
        write(tmp_path, "docs/adr/0001-totes.md", "# Tote counts\n\n## Status\n\nactive\n"),
    ]
    for path in paths:
        os.utime(path, (1_600_000_000, 1_600_000_000))
    before = source_snapshot(paths)
    rules, _ = forge.rule_sources.load(tmp_path)
    assert source_snapshot(paths) == before
    ids = [rule["id"] for rule in rules]
    assert ids[0] == "count-totes" and ids[-1] == "ADR-0001"
    assert sorted(ids[1:-1]) == ["SCAN", "STAMP", "TRACE-1", "TRACE-2"]
    by_id = {rule["id"]: rule for rule in rules}
    for identifier, level, statement in [
        ("TRACE-1", "MUST NOT", "Discard tracking codes."),
        ("TRACE-2", "SHOULD NOT", "Poll disabled scanners."),
    ]:
        rule = by_id[identifier]
        assert (rule["level"], rule["source"], rule["root"]) == (level, relative, "services/dispatch")
        assert rule["paths"] == ["queue/**", "!queue/legacy/**"]
        assert statement in rule["text"]
        assert {"id", "level", "title", "text", "source", "line", "root", "paths"} <= rule.keys()
    assert by_id["STAMP"]["paths"] == ["manifests/**", "!manifests/old/**"]


# nicodeen-req: REQ-003
def test_unsafe_files_and_malformed_metadata_each_have_a_source_warning(forge, tmp_path):
    paths = []
    for name, header in {
        "bad-root.md": "metadata:\n  scope:\n    root: ../outside",
        "bad-path.md": "metadata:\n  scope:\n    paths: ['src/**', '/outside']",
        "bad-yaml.md": "metadata:\n  scope:\n    root: |\n      services/dispatch",
    }.items():
        paths.append(write(tmp_path, f".actual/rules/{name}", rule_file(header, "- **R** MUST: Track pallets.")))
    paths.append(write(tmp_path, "doc/adr/0020-invalid.md", ""))
    paths[-1].write_bytes(b"# Invalid UTF-8\n\n## Decision\n\n\xff\n")
    paths.append(write(tmp_path, "docs/adr/0021-large.md", ""))
    paths[-1].write_bytes(b"# Oversized decision\n".ljust(256 * 1024 + 1, b"x"))
    for path in paths:
        os.utime(path, (1_600_000_000, 1_600_000_000))
    before = source_snapshot(paths)
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert rules == []
    assert source_snapshot(paths) == before
    for path in paths:
        assert any(path.name in str(warning) for warning in warnings), (path, warnings)


# nicodeen-req: REQ-003
def test_unparsed_rule_items_and_repeated_ids_warn(forge, tmp_path):
    write(tmp_path, ".actual/rules/broken-items.md", rule_file(
        "", "- missing the rule syntax\n- **PARCEL** WHEN POSSIBLE: Check the label.",
    ))
    write(tmp_path, ".actual/rules/repeated.md", rule_file(
        "", "- **DUP** MUST: Scan parcels.\n- **DUP** MUST: Scan totes.",
    ))
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert all(rule["id"] == "DUP" for rule in rules) and len(rules) <= 1
    assert sum("broken-items.md" in str(warning) for warning in warnings) >= 2
    assert any("repeated.md" in str(warning) for warning in warnings)


# nicodeen-req: REQ-003
@pytest.mark.parametrize(("directory", "link_folder"), [
    ("docs/adr", False), ("docs/adr", True),
    (".actual/rules", False), (".actual/rules", True),
])
def test_file_and_directory_symlinks_are_skipped(forge, tmp_path, directory, link_folder):
    target = tmp_path / "target"
    external = tmp_path / "external"
    name = "0017-scan.md"
    contents = (
        "# Parcel scans\n" if directory == "docs/adr"
        else rule_file("", "- **SCAN** MUST: Track scans.")
    )
    file = write(external, name, contents)
    link = target / directory if link_folder else target / directory / name
    link.parent.mkdir(parents=True)
    try:
        link.symlink_to(external if link_folder else file, target_is_directory=link_folder)
    except OSError as error:
        pytest.skip(f"This filesystem cannot create test symlinks: {error}")
    rules, warnings = forge.rule_sources.load(target)
    assert rules == []
    assert any(link.name in str(warning) for warning in warnings)


# nicodeen-req: REQ-003
def test_unreadable_source_is_skipped_with_a_warning(forge, tmp_path):
    path = write(tmp_path, "docs/adr/0018-inventory.md", "# Inventory parcels\n")
    mode = path.stat().st_mode
    try:
        path.chmod(0)
        try:
            with path.open("rb"):
                pytest.skip("Filesystem permissions allow this process to open a mode-000 file")
        except PermissionError:
            pass
        rules, warnings = forge.rule_sources.load(tmp_path)
        assert rules == []
        assert any(path.name in str(warning) for warning in warnings)
    finally:
        path.chmod(mode)
# nicodeen-sealed: nicodeen-canary-11def36640e37d49554705c2f7f484b9
