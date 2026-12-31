"""Path-scoped rules: lesson rule fields, the ADR and `.actual/rules` sources read beside them, `rules select`,
`rules check` and the final postflight's `rules` gate."""

from __future__ import annotations

import codecs
import json
import os
import socket
import subprocess
import time

import pytest

from forge_test_helpers import MANUAL_WAIVER, load_zagrosi_module
from test_compact_plan import SECTION, make_plan
from test_project_commands import BOUND_BY_PERMISSIONS, link_to_itself, unreadable

TITLE = "Retry jobs must be idempotent"
WHEN = ("applies_when: changing jobs/ or the retry queue\n"
        "retire_when: the queue deduplicates deliveries itself\n")
PLAIN = "## Pin the clock in tests\napplies_when: a test reads the time\nretire_when: the suite freezes time\n"
RULE = f"## {TITLE}\nid: retry-idempotent\nlevel: must not\npaths: jobs/**, !jobs/legacy/**\n{WHEN}"
NYGARD = ("# 1. Record architecture decisions\n\nDate: 2026-01-02\n\n## Status\n\nAccepted\n\n## Context\n\n"
          "We need records.\n\n## Decision\n\nWe will keep decision records.\n\n## Consequences\n\nNone.\n")
MADR2 = ("# Use PostgreSQL for persistence\n\n* Status: accepted\n* Deciders: the team\n\n"
         "## Context and Problem Statement\n\nWhich database?\n\n## Decision Outcome\n\n"
         "Chosen option: \"PostgreSQL\", because it is proven.\n")
MADR3 = "---\nstatus: STATUS\ndate: 2026-01-03\n---\n# Queue jobs through the outbox\n\n## Decision Outcome\n\nOutbox.\n"
RULE_FILE = ("---\nmetadata:\n  scope:\n    root: services/billing  # the service\n    paths:\n      - 'src/**'\n"
             "      - '!src/legacy/**'\n  actual:\n    status: active\n---\n# Billing\n\n### Rules\n\n"
             "- **R-BIL-001** MUST: Charge through the ledger\n  service only.\n"
             "- **R-BIL-002** should not: Log card numbers.\n- a stray note\n\n### Notes\n\n"
             "- **R-BIL-003** MUST: Not a rule outside the Rules list.\n")


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


def write(root, relative, content):
    path = root / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content if isinstance(content, bytes) else content.encode())
    return path


def summary(rules):
    return [(rule["id"], rule["level"], rule["source"], rule["line"], rule["root"], rule["paths"]) for rule in rules]


# Lesson fields ------------------------------------------------------------------------------------------------------

def test_lesson_rule_fields_keep_todays_report(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", PLAIN + RULE)
    assert forge.lessons.check(tmp_path) == {"path": ".nicodeen/lessons.md", "entries": 2,
                                             "bytes": len((PLAIN + RULE).encode()), "problems": [], "success": True}
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert warnings == []
    assert summary(rules) == [(None, None, ".nicodeen/lessons.md", 1, None, []),
                              ("retry-idempotent", "MUST NOT", ".nicodeen/lessons.md", 4, "",
                               ["jobs/**", "!jobs/legacy/**"])]
    assert rules[1]["title"] == TITLE


@pytest.mark.parametrize(("fields", "named"), [
    ("id: a\nid: b\n", "id"), ("id:\n", "id"), ("id: -bad\n", "id"), (f"id: {'x' * 65}\n", "id"),
    ("id: x\nlevel: may\n", "level"), ("level: must\n", "level"), ("id: x\nlevel:\n", "level"),
    ("id: x\npaths: /abs/**\n", "paths"), ("id: x\npaths: C:/repo/**\n", "paths"), ("id: x\npaths: ~/repo\n", "paths"),
    ("id: x\npaths: src\\jobs\n", "paths"), ("id: x\npaths: src//jobs\n", "paths"),
    ("id: x\npaths: src/../jobs\n", "paths"), ("id: x\npaths: ./src\n", "paths"), ("id: x\npaths: src, !\n", "paths"),
    ("superseded_by:\n", "superseded_by"),
])
def test_each_malformed_field_is_one_problem_and_skips_the_rule(forge, tmp_path, fields, named):
    write(tmp_path, ".nicodeen/lessons.md", f"## {TITLE}\n{fields}{WHEN}")
    report = forge.lessons.check(tmp_path)
    assert not report["success"] and len(report["problems"]) == 1, report
    assert report["problems"][0].startswith(f"Lesson '{TITLE}' ") and named in report["problems"][0], report
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert rules == [] and len(warnings) == 1 and ".nicodeen/lessons.md" in warnings[0], warnings


def test_shared_ids_fail_and_late_fields_only_warn(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", RULE + RULE.replace(TITLE, "Retry once"))
    assert forge.lessons.check(tmp_path)["problems"] == [
        "Lesson 'Retry once' repeats the id 'retry-idempotent' of lesson 'Retry jobs must be idempotent'."]

    write(tmp_path, ".nicodeen/lessons.md", PLAIN + "\nlevel: must\n")
    report = forge.lessons.check(tmp_path)
    assert report["success"] and len(report["warnings"]) == 1 and "level" in report["warnings"][0], report
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert summary(rules) == [(None, None, ".nicodeen/lessons.md", 1, None, [])] and warnings == report["warnings"]


def test_rule_fields_written_another_way_only_warn(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", f"## {TITLE}\nID: retry\n  level: must\n{WHEN}")
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["warnings"] == [
        f"Lesson '{TITLE}' has ID: on line 2, which does not count; write id: in lowercase at the start of the line.",
        f"Lesson '{TITLE}' has level: on line 3, which does not count; write level: in lowercase at the start of the "
        "line."]
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert summary(rules) == [(None, None, ".nicodeen/lessons.md", 1, None, [])] and warnings == report["warnings"]


def test_ids_of_64_characters_are_accepted(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", f"## {TITLE}\nid: {'x' * 64}\nlevel: Should\n{WHEN}")
    assert forge.lessons.check(tmp_path)["success"]
    assert summary(forge.rule_sources.load(tmp_path)[0]) == [("x" * 64, "SHOULD", ".nicodeen/lessons.md", 1, None, [])]


@pytest.mark.parametrize(("content", "warning"), [
    (RULE.encode() + b"\xff\n", ".nicodeen/lessons.md is skipped: .nicodeen/lessons.md is not UTF-8 text."),
    ((RULE + "x" * (256 * 1024)).encode(), ".nicodeen/lessons.md is skipped: it is over 256 KiB."),
])
def test_unusable_lessons_files_are_skipped_with_a_warning(forge, tmp_path, content, warning):
    write(tmp_path, ".nicodeen/lessons.md", content)
    assert not forge.lessons.check(tmp_path)["success"]
    assert forge.rule_sources.load(tmp_path) == ([], [warning])


def test_a_lessons_file_that_cannot_be_read_is_one_problem(forge, tmp_path, monkeypatch):
    path = write(tmp_path, ".nicodeen/lessons.md", PLAIN)
    read_bytes = type(path).read_bytes

    def refuse(self):
        if self == path:
            raise PermissionError(13, "Permission denied")
        return read_bytes(self)

    monkeypatch.setattr(type(path), "read_bytes", refuse)
    report = forge.lessons.check(tmp_path)
    assert not report["success"] and report["problems"] == [".nicodeen/lessons.md cannot be read: Permission denied."]


def test_superseded_lessons_stop_governing(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", RULE.replace("id: ", "superseded_by: ADR-0009\nid: ") + PLAIN)
    assert forge.lessons.check(tmp_path)["success"]
    assert summary(forge.rule_sources.load(tmp_path)[0]) == [(None, None, ".nicodeen/lessons.md", 8, None, [])]


def test_fenced_examples_in_lessons_are_neither_entries_nor_fields(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md",
          "## Keep handlers pure\nid: pure-handlers\nlevel: MUST\npaths: src/**\napplies_when: changing src/\n"
          "retire_when: handlers leave src/\n\nAn entry in this file reads:\n\n````markdown\n## Retry jobs\n"
          "id: retry-jobs\nlevel: MUST NOT\npaths: jobs/**\napplies_when: changing jobs/\nretire_when: never\n"
          "```\n````\n\nIts fields open the entry:\n\n~~~\nlevel: SHOULD\n~~~\n")
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["entries"] == 1 and "warnings" not in report, report
    rules, warnings = forge.lessons.rules(tmp_path)
    assert summary(rules) == [("pure-handlers", "MUST", ".nicodeen/lessons.md", 1, "", ["src/**"])], warnings
    assert warnings == []


def test_fields_only_inside_a_fence_leave_a_lesson_lacking_them(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md",
          "## Pin the clock\n\n```\napplies_when: a test reads the time\nretire_when: the suite freezes time\n```\n")
    assert forge.lessons.check(tmp_path)["problems"] == ["Lesson 'Pin the clock' lacks applies_when.",
                                                          "Lesson 'Pin the clock' lacks retire_when."]


def test_a_fence_that_never_closes_in_lessons_warns(forge, tmp_path):
    # Markdown renders an unclosed fence to the end of the file, so the entries after it stop counting, and say so.
    write(tmp_path, ".nicodeen/lessons.md", PLAIN + "\n```text\nAn example.\n\n" + RULE)
    warning = ".nicodeen/lessons.md line 5 opens a fence that never closes, so nothing after it counts."
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["entries"] == 1 and report["warnings"] == [warning], report
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert summary(rules) == [(None, None, ".nicodeen/lessons.md", 1, None, [])] and warnings == [warning]


@pytest.mark.parametrize(("pattern", "matches", "misses"), [
    ("src/**", ["src/a.py", "src/jobs/b.py"], ["src", "lib/src/a.py"]),
    ("**/test_*.py", ["test_a.py", "a/b/test_c.py"], ["a/test_c.txt", "a/Test_c.py"]),
    ("src/*.py", ["src/a.py"], ["src/jobs/a.py"]),
    ("jobs", ["jobs", "jobs/a/b.py"], ["jobsx", "a/jobs"]),
    ("a/**/b", ["a/b", "a/x/y/b"], ["a/b/c"]),
    ("src/?.py", ["src/a.py"], ["src/ab.py", "src//.py"]),
    ("**", ["a", "a/b"], []),
    ("src/**/*.py", ["src/a.py", "src/x/y/a.py"], ["src/a.txt", "lib/a.py"]),
    ("a/[x]/*", ["a/[x]/b"], ["a/x/b"]),
])
def test_globs_stay_within_segments_and_literals_cover_subtrees(forge, pattern, matches, misses):
    assert [forge.rule_globs.glob_match(pattern, path) for path in [*matches, *misses]] == (
        [True] * len(matches) + [False] * len(misses))


def test_globs_never_backtrack_exponentially(forge):
    # Anyone who can edit a rule source writes these patterns, so a hostile one must still answer at once.
    start = time.monotonic()
    assert not forge.rule_globs.glob_match("a/" + "*" * 30 + "z", "a/" + "b" * 40)
    assert not forge.rule_globs.glob_match("*a" * 30 + "b", "a" * 60)
    assert not forge.rule_globs.glob_match("**/*/" * 12 + "z", "/".join(["d"] * 40))
    # A rule file may hold 256 KiB, so whether an exclude covers a folder is settled once per pattern, not once per
    # way its segments line up.
    assert not forge.rule_globs.glob_reaches("**/" * 60_000 + "x", "src", folder=True, every=True)
    assert time.monotonic() - start < 2


# ADRs and rule files ------------------------------------------------------------------------------------------------

def test_adr_layouts_govern_only_when_accepted_active_or_without_status(forge, tmp_path):
    write(tmp_path, "docs/adr/0001-record-architecture-decisions.md", NYGARD)
    write(tmp_path, "docs/adr/0002-old.md", NYGARD.replace("Accepted", "Superseded by [3](0003-new.md)"))
    write(tmp_path, "docs/adr/0003-review.md", NYGARD.replace("Accepted", "Under review"))
    write(tmp_path, "docs/adr/0004-no-status.md", "# 4. Pin tool versions\n\nWe pin them.\n")
    write(tmp_path, "docs/adr/README.md", "# Decisions\n")
    write(tmp_path, "docs/adr/index.md", "# Index\n")
    write(tmp_path, "docs/adr/adr-template.md", "# Title\n")
    write(tmp_path, "docs/adr/nested/0009-deeper.md", NYGARD)
    write(tmp_path, "doc/adr/0005-outbox.md", MADR3.replace("STATUS", "accepted"))
    write(tmp_path, "doc/adr/0006-draft.md", MADR3.replace("STATUS", "proposed"))
    write(tmp_path, "docs/decisions/0007-use-postgresql.md", MADR2)
    write(tmp_path, "docs/decisions/use-ruff.md", MADR2.replace("accepted", "Approved"))
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert summary(rules) == [("ADR-0001", "MUST", "docs/adr/0001-record-architecture-decisions.md", 1, None, []),
                              ("ADR-0004", "MUST", "docs/adr/0004-no-status.md", 1, None, []),
                              ("ADR-0005", "MUST", "doc/adr/0005-outbox.md", 5, None, []),
                              ("ADR-0007", "MUST", "docs/decisions/0007-use-postgresql.md", 1, None, []),
                              ("ADR-use-ruff", "MUST", "docs/decisions/use-ruff.md", 1, None, [])]
    assert warnings == ["docs/adr/0003-review.md has status 'Under review', neither accepted nor active; "
                        "it does not govern."]
    assert [rule["title"] for rule in rules[:2]] == ["Record architecture decisions", "Pin tool versions"]
    assert rules[0]["text"] == "Record architecture decisions: We will keep decision records."
    assert rules[3]["text"] == 'Use PostgreSQL for persistence: Chosen option: "PostgreSQL", because it is proven.'


def test_adr_text_is_capped_near_500_characters(forge, tmp_path):
    write(tmp_path, "docs/adr/0001-long.md", NYGARD.replace("We will keep decision records.", "alpha " * 200))
    write(tmp_path, "docs/adr/0002-one-word.md", NYGARD.replace("We will keep decision records.", "w" * 600))
    rules = forge.rule_sources.load(tmp_path)[0]
    # Cut at the last space within 500 characters, dropping the word it splits; a text without one is cut at 500.
    assert [rule["text"].removeprefix("Record architecture decisions: ") for rule in rules] == [
        " ".join(["alpha"] * 83) + "…", "w" * 500 + "…"]
    assert rules[0]["source"] == "docs/adr/0001-long.md"


@pytest.mark.parametrize("extra", [0, 1])
@pytest.mark.parametrize(("relative", "head", "key", "value"), [
    ("docs/adr/0001-ledger.md", "# Keep one ledger\n\n## Decision\n\nBalance every entry.\n\n## Consequences\n\n",
     "text", "Keep one ledger: Balance every entry."),
    (".nicodeen/lessons.md", RULE + "\n", "id", "retry-idempotent"),
], ids=["adr", "lessons"])
def test_sources_of_at_most_256_kib_are_read(forge, tmp_path, relative, head, key, value, extra):
    data = head.encode()
    write(tmp_path, relative, data + b"x" * (forge.rule_sources.MAX_BYTES - len(data) + extra))
    rules, warnings = forge.rule_sources.load(tmp_path)
    if extra:
        assert (rules, warnings) == ([], [f"{relative} is skipped: it is over 256 KiB."])
    else:
        assert [rule[key] for rule in rules] == [value] and warnings == []


def test_adr_statuses_naming_both_kinds_warn_and_the_first_status_found_counts(forge, tmp_path):
    write(tmp_path, "docs/adr/0001-mixed.md", NYGARD.replace("Accepted", "Proposed, then Accepted"))
    write(tmp_path, "docs/adr/0002-front.md", MADR3.replace("status: STATUS", "Status: superseded"))
    write(tmp_path, "docs/adr/0003-bold.md", MADR2.replace("* Status: accepted", "**Status:** Accepted"))
    write(tmp_path, "docs/adr/0004-header-first.md", "---\nstatus: rejected\n---\n# X\n\nStatus: accepted\n")
    write(tmp_path, "docs/adr/0005-line-first.md", "# Y\n\nStatus: deprecated\n\n## Status\n\nAccepted\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["ADR-0003"]
    assert warnings == ["docs/adr/0001-mixed.md has status 'Proposed, then Accepted', which names a retired state "
                        "beside an accepted one; it does not govern."]


def test_status_lines_count_only_before_the_first_section_heading(forge, tmp_path):
    write(tmp_path, "docs/adr/0001-queue.md", "# 1. Queue jobs\n\n## Context\n\nStatus: the cron runner is deprecated.\n"
          "\n## Decision\n\nQueue every job.\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["ADR-0001"] and warnings == [], (summary(rules), warnings)


def test_superseded_adrs_never_govern_through_the_link_to_their_successor(forge, tmp_path):
    # adr-tools spells it "Superceded" and links the successor, whose title may name a governing state.
    write(tmp_path, "doc/adr/0002-run-replication.md", NYGARD.replace(
        "Accepted", "Superceded by [3. Run active-active replication](0003-run-active-active-replication.md)"))
    write(tmp_path, "doc/adr/0004-queue.md", MADR3.replace(
        "STATUS", "superseded by [ADR-0005 Adopted outbox](0005-adopted-outbox.md)"))
    write(tmp_path, "doc/adr/0006-backups.md", NYGARD.replace(
        "Accepted", "Accepted, amended by [7. Drop old backups](0007-drop-old-backups.md)"))
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["ADR-0006"] and warnings == [], (summary(rules), warnings)


def test_link_only_statuses_state_themselves_in_the_link_text(forge, tmp_path):
    # A status that is only a link or a badge names its state in the link's text, never in its address.
    write(tmp_path, "docs/adr/0001-pages.md", NYGARD.replace("Accepted", "[Accepted](https://example.com/superseded)"))
    write(tmp_path, "docs/adr/0002-badge.md", NYGARD.replace(
        "Accepted", "![Accepted](https://img.shields.io/badge/status-accepted-green)"))
    write(tmp_path, "docs/adr/0003-old.md", NYGARD.replace("Accepted", "[Superseded](0004-new.md)"))
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["ADR-0001", "ADR-0002"] and warnings == [], (summary(rules), warnings)


def test_adrs_without_a_title_or_decision_use_the_file_name_and_body(forge, tmp_path):
    write(tmp_path, "docs/adr/0008-cache-tokens.md", "Status: accepted\n\nCache tokens for an hour.\n")
    [rule], _ = forge.rule_sources.load(tmp_path)
    assert (rule["title"], rule["line"]) == ("cache tokens", 1)
    assert rule["text"] == "cache tokens: Status: accepted Cache tokens for an hour."


def test_adr_ids_from_names_keep_their_first_60_characters(forge, tmp_path):
    stem = "keep-every-service-on-the-shared-postgresql-cluster-for-ledgers"
    write(tmp_path, f"docs/decisions/{stem}.md", MADR2)
    [rule], _ = forge.rule_sources.load(tmp_path)
    assert len(stem) > 61 and rule["id"] == f"ADR-{stem[:60]}", rule["id"]


def test_adrs_sharing_a_number_take_their_names_as_ids(forge, tmp_path):
    for name in ("0002-only.md", "20240115-use-postgres.md", "20240115-use-redis.md", "2024-02-01-pin tools é.md",
                 "2024-03-09-use-ruff.md"):
        write(tmp_path, f"docs/adr/{name}", MADR2)
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["ADR-0002", "ADR-2024-02-01-pin-tools", "ADR-2024-03-09-use-ruff",
                                              "ADR-20240115-use-postgres", "ADR-20240115-use-redis"]
    assert warnings == [] and all(forge.rule_sources.ID.fullmatch(rule["id"]) for rule in rules)


def test_byte_order_marks_and_crlf_endings_read_alike(forge, tmp_path):
    for root, encode in ((tmp_path / "lf", str.encode),
                         (tmp_path / "crlf", lambda text: codecs.BOM_UTF8 + text.replace("\n", "\r\n").encode())):
        write(root, "docs/adr/0001-x.md", encode(NYGARD))
        write(root, ".actual/rules/b.md", encode(RULE_FILE))
    assert forge.rule_sources.load(tmp_path / "crlf") == forge.rule_sources.load(tmp_path / "lf")


def test_rule_files_keep_ids_levels_root_and_paths(forge, tmp_path):
    write(tmp_path, ".actual/rules/billing.md", RULE_FILE)
    write(tmp_path, ".actual/rules/draft.md", RULE_FILE.replace("status: active", "status: draft"))
    write(tmp_path, ".actual/rules/plain.md", "### Rules\n- **R-ALL-001** MUST NOT: Commit secrets.\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert summary(rules) == [("R-BIL-001", "MUST", ".actual/rules/billing.md", 15, "services/billing",
                               ["src/**", "!src/legacy/**"]),
                              ("R-BIL-002", "SHOULD NOT", ".actual/rules/billing.md", 17, "services/billing",
                               ["src/**", "!src/legacy/**"]),
                              ("R-ALL-001", "MUST NOT", ".actual/rules/plain.md", 2, "", [])]
    assert rules[0]["text"] == "Charge through the ledger service only."
    assert warnings == [".actual/rules/billing.md line 18 is not a `- **ID** LEVEL: statement` rule; it is skipped."]


def test_rule_file_headers_keep_quoted_hashes_and_start_comments_only_after_a_space(forge, tmp_path):
    write(tmp_path, ".actual/rules/notes.md",
          "---\nmetadata:\n  scope:\n    root: services/billing #the service\n"
          "    paths: ['src/**', 'notes/ #draft/**', docs/c#2/**]  # three paths\n---\n"
          "### Rules\n- **R-NOTE-001** MUST: Keep notes.\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert summary(rules) == [("R-NOTE-001", "MUST", ".actual/rules/notes.md", 8, "services/billing",
                               ["src/**", "notes/ #draft/**", "docs/c#2/**"])] and warnings == [], (rules, warnings)


def test_rule_file_headers_keep_escaped_quotes_inside_quoted_values(forge, tmp_path):
    parsed = forge.rule_header.parse_yaml('description: "Use \\"foo\\" # note"  # a comment\n'
                                           "summary: 'it''s # here'\n"
                                           'tags: ["a \\", b", \'c\'\'d, e\', "f\\\\"]\n'
                                           'escaped: "a\\\\" # c\n'
                                           "plain: plain # c\n")
    assert parsed == {"description": 'Use "foo" # note', "summary": "it's # here", "tags": ['a ", b', "c'd, e", "f\\"],
                      "escaped": "a\\", "plain": "plain"}
    # An escaped quote never ends a value early, so an unrelated description keeps the rules beside it.
    write(tmp_path, ".actual/rules/quoted.md", '---\ndescription: "Use \\"foo\\" # note"\nmetadata:\n  scope:\n'
          "    paths: ['src/**']\n---\n### Rules\n- **R-QUO-001** MUST: Keep it.\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["R-QUO-001"] and warnings == [], (rules, warnings)


def test_rule_file_headers_read_empty_values_and_mappings_in_lists(forge, tmp_path):
    header = ("---\nmetadata:\n  owners:\n    -\n      name: Ada\n    -\n  reviewed:\n  actual:\n"
              "    status: STATUS\n---\n### Rules\n- **R-ID-001** MUST: Keep the rule.\n")
    write(tmp_path, ".actual/rules/new.md", header.replace("STATUS", "active").replace("ID", "NEW"))
    write(tmp_path, ".actual/rules/old.md", header.replace("STATUS", "superseded").replace("ID", "OLD"))
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert summary(rules) == [("R-NEW-001", "MUST", ".actual/rules/new.md", 12, "", [])] and warnings == [], (
        rules, warnings)


def test_rule_file_headers_read_nulls_empty_lists_blank_lines_and_the_root_folder(forge, tmp_path):
    write(tmp_path, ".actual/rules/root.md", "---\n# Rules for the whole repository\nmetadata:\n\n  scope:\n"
          "    root: .\n    paths: []\n  actual:\n    status: ~\n---\n"
          "### Rules\n- **R-ROOT-001** MUST: Keep the root clean.\n")
    write(tmp_path, ".actual/rules/empty.md", "---\n---\n### Rules\n- **R-EMPTY-001** MUST: Keep an empty header.\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert summary(rules) == [("R-EMPTY-001", "MUST", ".actual/rules/empty.md", 4, "", []),
                              ("R-ROOT-001", "MUST", ".actual/rules/root.md", 12, "", [])] and warnings == [], (
        rules, warnings)


def test_rule_file_headers_nest_up_to_32_levels(forge, tmp_path):
    def nested(levels):
        keys = "".join(f"{'  ' * (depth + 1)}k{depth}:\n" for depth in range(levels))
        return f"---\nmetadata:\n{keys}---\n### Rules\n- **R-DEEP-001** MUST: Keep the rule.\n"
    write(tmp_path, ".actual/rules/deep.md", nested(32))
    assert [rule["id"] for rule in forge.rule_sources.load(tmp_path)[0]] == ["R-DEEP-001"]
    write(tmp_path, ".actual/rules/deep.md", nested(33))
    assert forge.rule_sources.load(tmp_path) == (
        [], [".actual/rules/deep.md is skipped: it nests deeper than 32 levels."])


@pytest.mark.parametrize("example", [
    "````markdown\n```markdown\n### Rules\n- **R-EX-001** MUST: Follow the example.\n```\n````\n",
    "~~~text\n```\n### Rules\n- **R-EX-001** MUST: Follow the example.\n~~~\n",
    "```text\n``` not a closing fence\n### Rules\n- **R-EX-001** MUST: Follow the example.\n```\n",
], ids=["longer-fence", "other-character", "text-after-the-marker"])
def test_fenced_examples_in_rule_files_never_govern(forge, tmp_path, example):
    # A fence closes only at its own character, at least as long, with nothing after it.
    write(tmp_path, ".actual/rules/guide.md",
          f"# Guide\n\n{example}\n### Rules\n\n- **R-REAL-001** MUST: Keep the real rule.\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [(rule["id"], rule["text"]) for rule in rules] == [("R-REAL-001", "Keep the real rule.")], rules
    assert warnings == []


def test_fenced_examples_never_set_an_adr_status_or_decision(forge, tmp_path):
    example = "````markdown\n```markdown\n## Status\n\nSuperseded\n\n## Decision\n\nCopy this example.\n```\n````\n"
    write(tmp_path, "docs/adr/0007-use-the-outbox.md",
          f"# 7. Use the outbox\n\n## Context\n\nA record reads:\n\n{example}\n## Status\n\nAccepted\n\n"
          "## Decision\n\nWrite events through the outbox.\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert summary(rules) == [("ADR-0007", "MUST", "docs/adr/0007-use-the-outbox.md", 1, None, [])], warnings
    assert rules[0]["text"] == "Use the outbox: Write events through the outbox." and warnings == []


def test_html_comments_never_count_in_any_source(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md",
          PLAIN + "Keep it pinned. <!-- since the flaky run -->\n<!--\n" + RULE + "-->\n")
    write(tmp_path, ".actual/rules/guide.md", "### Rules\n\n- **R-REAL-001** MUST: Keep the real rule. <!-- why -->\n"
          "<!--\n- **R-OLD-001** MUST: A retired rule.\n-->\n")
    write(tmp_path, "docs/adr/0007-use-the-outbox.md",
          "# 7. Use the outbox\n\n<!--\nStatus: Superseded\n-->\nStatus: Accepted\n\n## Decision\n\nUse it.\n")
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["entries"] == 1 and "warnings" not in report, report
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [(rule["id"], rule["text"]) for rule in rules] == [
        (None, "Pin the clock in tests\napplies_when: a test reads the time\nretire_when: the suite freezes time\n"
               "Keep it pinned."),
        ("R-REAL-001", "Keep the real rule."), ("ADR-0007", "Use the outbox: Use it.")], rules
    assert warnings == []


def test_indented_code_never_counts_in_any_source(forge, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md",
          PLAIN + "\nAn entry opens with:\n\n    id: retry-jobs\n    level: MUST NOT\n")
    write(tmp_path, ".actual/rules/guide.md", "### Rules\n\n- **R-REAL-001** MUST: Keep the real rule.\n\n"
          "An example file reads:\n\n    ### Rules\n    - **R-EX-001** MUST: Follow the example.\n")
    write(tmp_path, "docs/adr/0007-use-the-outbox.md",
          "# 7. Use the outbox\n\nA retired record reads:\n\n    Status: Superseded\n\nStatus: Accepted\n")
    report = forge.lessons.check(tmp_path)
    assert report["success"] and "warnings" not in report, report
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == [None, "R-REAL-001", "ADR-0007"] and warnings == [], (rules, warnings)


def test_headings_indented_up_to_three_spaces_count_in_every_source(forge, tmp_path):
    # As CommonMark reads them: up to three spaces may precede a heading's `#`s, and four make indented code.
    write(tmp_path, ".nicodeen/lessons.md", PLAIN + "\n  " + RULE)
    write(tmp_path, ".actual/rules/guide.md", "   ### Rules\n\n- **R-IND-001** MUST: Keep indented headings.\n"
          "###\n- **R-IND-002** MUST: Not a rule under an empty heading.\n")
    write(tmp_path, "docs/adr/0001-queue.md", "# 1. Queue jobs\n\n  ## Status\n\nSuperseded\n")
    write(tmp_path, "docs/adr/0002-cache.md", " # 2. Adopt C#\n\n    ## Status\n\nSuperseded\n")
    report = forge.lessons.check(tmp_path)
    assert report["success"] and report["entries"] == 2 and "warnings" not in report, report
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert summary(rules) == [(None, None, ".nicodeen/lessons.md", 1, None, []),
                              ("retry-idempotent", "MUST NOT", ".nicodeen/lessons.md", 5, "",
                               ["jobs/**", "!jobs/legacy/**"]),
                              ("R-IND-001", "MUST", ".actual/rules/guide.md", 3, "", []),
                              ("ADR-0002", "MUST", "docs/adr/0002-cache.md", 1, None, [])], (rules, warnings)
    assert (rules[1]["title"], rules[-1]["title"], warnings) == (TITLE, "Adopt C#", [])


@pytest.mark.parametrize(("indent", "logged"), [("   ", ["DEC-001"]), ("    ", ["DEC-001", "DEC-002"])])
def test_a_heading_ends_a_decision_log_only_within_three_spaces(forge, tmp_path, indent, logged):
    table = ("| ID | REQ | Decision | Reversibility | Decided by | Rationale |\n|---|---|---|---|---|---|\n"
             '| DEC-001 | REQ-001 | Keep labels pure | costly | user | The user said "keep them pure". |\n'
             f"{indent}## Next\n"
             '| DEC-002 | REQ-001 | Trim once | costly | user | The user said "trim once". |\n')
    assert list(forge.decisions.logged_rows([(tmp_path / "decisions.md", table)])) == logged


def test_text_after_a_comment_opening_a_block_is_no_field(forge, tmp_path):
    # After a blank line, a comment opening a line starts a raw HTML block, so the rest of the line is no field;
    # after a paragraph line, only the comment is hidden and the rest still warns.
    write(tmp_path, ".nicodeen/lessons.md", PLAIN + "\n<!-- draft --> level: MUST NOT\n")
    report = forge.lessons.check(tmp_path)
    assert report["success"] and "warnings" not in report, report
    write(tmp_path, ".nicodeen/lessons.md", PLAIN + "<!-- draft --> level: MUST NOT\n")
    warning = ("Lesson 'Pin the clock in tests' has level: on line 4, which does not count; write level: in lowercase "
               "at the start of the line.")
    assert forge.lessons.check(tmp_path)["warnings"] == [warning]


def test_comment_and_code_span_openers_in_indented_code_are_text(forge, tmp_path):
    opener = "An example opens a comment:\n\n    <!--\n\n"
    write(tmp_path, ".nicodeen/lessons.md", PLAIN + "\n" + opener + RULE)
    write(tmp_path, ".actual/rules/guide.md", opener + "### Rules\n\n- **R-REAL-001** MUST: Keep the real rule.\n")
    # A backtick in code opens no code span, so the comment after it still hides the retired rule.
    write(tmp_path, ".actual/rules/span.md", "### Rules\n\n    `\n\n<!--\n- **R-OLD-001** MUST: A retired rule.\n-->\n"
          "- **R-LAST-001** MUST: Use `x` only.\n")
    write(tmp_path, "docs/adr/0007-use-the-outbox.md", f"# 7. Use the outbox\n\n{opener}Status: Superseded\n")
    report = forge.lessons.check(tmp_path)
    assert report["entries"] == 2 and "warnings" not in report, report
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == [None, "retry-idempotent", "R-REAL-001", "R-LAST-001"], rules
    assert warnings == []
    # Indented code may also open the page, with no blank line before it.
    for text in (opener + "REQ-001\n", "    <!--\n\nREQ-001\n"):
        assert forge.markdown_layout.visible_markdown(text) == text, text


@pytest.mark.parametrize(("example", "ids", "warnings"), [
    ("```html\n<!--\n```\n", ["R-REAL-001"], []),
    ("- **R-SPAN-001** MUST: Open a comment with `<!--` only in templates.\n", ["R-SPAN-001", "R-REAL-001"], []),
    ("<!--\n- **R-OLD-001** MUST: A retired rule.\n\n-->\n", ["R-REAL-001"], []),
    ("<!-- R-REAL-001 is hidden too\n", [],
     [".actual/rules/guide.md line 3 opens a comment that never closes, so nothing after it counts."]),
], ids=["fence", "code-span", "multi-line-comment", "unclosed-comment"])
def test_comment_openers_count_only_outside_fences_and_code_spans(forge, tmp_path, example, ids, warnings):
    write(tmp_path, ".actual/rules/guide.md", f"### Rules\n\n{example}- **R-REAL-001** MUST: Keep the real rule.\n")
    rules, found = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ids and found == warnings, (rules, found)


@pytest.mark.parametrize("example", [
    "-   Example:\n\n    ~~~html\n    <!--\n    ~~~\n",
    "1.  Example:\n    ```html\n    <!--\n    ```\n",
    "- ~~~html\n  <!--\n  ~~~\n",
    "- Nested:\n\n  -   Example:\n\n      ~~~html\n      <!--\n      ~~~\n",
    "-   Example:\n\n    ~~~html\n    <!--\n",
    "> ~~~html\n> <!--\n> ~~~\n",
    "> > ~~~html\n> > <!--\n> > ~~~\n",
    ">     <!--\n",
], ids=["own-line", "ordered-without-a-blank", "on-the-marker-line", "nested", "ended-by-the-item", "quoted",
        "nested-quotes", "indented-code-opening-a-quote"])
def test_code_in_list_items_and_block_quotes_hides_no_rules(forge, tmp_path, example):
    write(tmp_path, ".actual/rules/guide.md", f"{example}\n### Rules\n\n- **R-REAL-001** MUST: Keep the real rule.\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["R-REAL-001"] and warnings == [], (rules, warnings)


RULES_SECTION = "### Rules\n- **R-ALL-001** MUST: Keep it.\n"
BREAKS = {
    "codex-repro": ("* * *\n\n    <!--\n\n" + RULES_SECTION, ["R-ALL-001"]),
    "spaced-dashes": ("- - -\n\n    <!--\n\n" + RULES_SECTION, ["R-ALL-001"]),
    "underscores": ("___\n    <!--\n\n" + RULES_SECTION, ["R-ALL-001"]),
    "break-after-a-paragraph": ("Text\n* * *\n    <!--\n\n" + RULES_SECTION, ["R-ALL-001"]),
    "break-in-a-list-item": ("- Item\n\n  * * *\n      <!--\n\n" + RULES_SECTION, ["R-ALL-001"]),
    "real-list-unchanged": ("-   Item\n\n        <!--\n\n" + RULES_SECTION, ["R-ALL-001"]),
    "setext-underline": ("Title\n---\n    <!--\n\n" + RULES_SECTION, ["R-ALL-001"]),
    "setext-equals": ("Title\n===\n    <!--\n\n" + RULES_SECTION, ["R-ALL-001"]),
    "one-dash-underlines-text": ("Title\n-\n    <!--\n\n" + RULES_SECTION, ["R-ALL-001"]),
    "atx-heading": ("## Notes\n    <!--\n\n" + RULES_SECTION, ["R-ALL-001"]),
    "break-between-rules": (RULES_SECTION + "* * *\n- **R-ALL-002** MUST: Keep this too.\n",
                            ["R-ALL-001", "R-ALL-002"]),
}


@pytest.mark.parametrize("text, expected", BREAKS.values(), ids=BREAKS.keys())
def test_thematic_breaks_and_headings_open_no_list_and_end_the_text_above(forge, tmp_path, text, expected):
    # A thematic break is no list item, and a setext underline comes before both, so code after either stays code.
    write(tmp_path, ".actual/rules/guide.md", text)
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert ([rule["id"] for rule in rules], warnings) == (expected, []), (rules, warnings)


@pytest.mark.parametrize("example", [
    "-   Example:\n\n    <!--\n",
    "> ~~~html\n> example\n<!--\n",
], ids=["at-a-list-items-content", "after-a-quote-ends-its-fence"])
def test_comments_these_containers_leave_outside_code_still_warn(forge, tmp_path, example):
    # Four spaces under "-   " reach the item's text, not indented code; a line without ">" ends the quote and the
    # fence in it.
    write(tmp_path, ".actual/rules/guide.md", f"{example}\n### Rules\n\n- **R-REAL-001** MUST: Keep the real rule.\n")
    assert forge.rule_sources.load(tmp_path) == (
        [], [".actual/rules/guide.md line 3 opens a comment that never closes, so nothing after it counts."])


SKIPPED_ITEM = ".actual/rules/guide.md line 4 is not a `- **ID** LEVEL: statement` rule; it is skipped."


@pytest.mark.parametrize(("items", "rules", "warnings"), [
    ("  - **R-ONE-001** MUST: Indented two spaces.\n   * **R-TWO-001** SHOULD: Indented three.\n",
     [("R-ONE-001", "Indented two spaces."), ("R-TWO-001", "Indented three.")], []),
    ("- **R-ONE-001** MUST: Charge through the ledger.\n  - Except refunds.\n  - **R-TWO-001** MUST NOT: Log cards.\n",
     [("R-ONE-001", "Charge through the ledger. - Except refunds."), ("R-TWO-001", "Log cards.")], []),
    (" - **R-ONE-001** MUST: One.\n - Not a rule.\n", [("R-ONE-001", "One.")], [SKIPPED_ITEM]),
    ("- **R-ONE-001** MUST: One.\n\n  - A detail.\n", [("R-ONE-001", "One.")], []),
    ("- **R-ONE-001** MUST: One.\n\nA note.\n\n  - **R-TWO-001** MUST: Two.\n",
     [("R-ONE-001", "One."), ("R-TWO-001", "Two.")], []),
    ("    - **R-ONE-001** MUST: Four spaces make code.\n", [], []),
    ("- **R-ONE-001** MUST: One.\n1. **R-TWO-001** MUST: Numbered.\n", [("R-ONE-001", "One.")], [SKIPPED_ITEM]),
    ("A note.\n    - continues the note.\n", [], []),
], ids=["indented", "nested", "indented-sibling-that-is-not-a-rule", "nested-after-a-blank", "after-a-paragraph",
        "four-spaces-make-code", "numbered-item", "four-columns-in-continue-a-paragraph"])
def test_rule_items_may_be_indented_or_nested(forge, tmp_path, items, rules, warnings):
    write(tmp_path, ".actual/rules/guide.md", f"### Rules\n\n{items}")
    found, notes = forge.rule_sources.load(tmp_path)
    assert [(rule["id"], rule["text"]) for rule in found] == rules and notes == warnings, (found, notes)


def test_tabs_expand_to_stops_four_columns_apart(forge, tmp_path):
    # After "-" and a tab an item's text starts at column 4, so a line indented eight columns is code; after "-"
    # and four spaces it starts at column 5, and the same line continues the item.
    entry = PLAIN + "\n-GAPFreeze the clock first.\n\n        level: MUST\n"
    write(tmp_path, ".nicodeen/lessons.md", entry.replace("GAP", "\t"))
    assert "warnings" not in forge.lessons.check(tmp_path)
    write(tmp_path, ".nicodeen/lessons.md", entry.replace("GAP", "    "))
    assert forge.lessons.check(tmp_path)["warnings"] == [
        "Lesson 'Pin the clock in tests' has level: on line 7, which does not count; write level: in lowercase at "
        "the start of the line."]


def test_commented_rules_sections_never_count_and_warnings_keep_their_lines(forge, tmp_path):
    write(tmp_path, ".actual/rules/old.md", "# Old\n\n<!--\n### Rules\n\n- **R-OLD-001** MUST: A retired rule.\n-->\n")
    write(tmp_path, ".actual/rules/guide.md", "<!--\nA note\nover three lines\n-->\n### Rules\n\n- not a rule\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert rules == [] and warnings == [
        ".actual/rules/guide.md line 7 is not a `- **ID** LEVEL: statement` rule; it is skipped."]


@pytest.mark.parametrize("before", ["", "Kept. <!-- closed --> "], ids=["alone", "after-a-closed-comment"])
def test_a_comment_that_never_closes_warns(forge, tmp_path, before):
    write(tmp_path, ".nicodeen/lessons.md", PLAIN + f"\n{before}<!-- An old note.\n\n" + RULE)
    warning = ".nicodeen/lessons.md line 5 opens a comment that never closes, so nothing after it counts."
    assert forge.lessons.check(tmp_path)["warnings"] == [warning]
    assert forge.rule_sources.load(tmp_path)[1] == [warning]


def test_only_markdown_files_directly_in_rule_folders_are_read(forge, tmp_path):
    write(tmp_path, "docs/adr/0002-notes.txt", "# 2. Notes\n\nStatus: Accepted\n")
    write(tmp_path, "docs/adr/0005-archive.md/0001-old.md", "# 1. Old\n\nStatus: Accepted\n")
    write(tmp_path, ".actual/rules/notes.txt", "### Rules\n- **R-TXT-001** MUST: Not read.\n")
    write(tmp_path, "docs/adr/0006-shout.MD", "# 6. Shout\n\nStatus: Accepted\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["ADR-0006"] and warnings == [], (rules, warnings)


def test_only_template_file_names_are_left_out_of_adr_folders(forge, tmp_path):
    for name in ("docs/adr/template.md", "docs/adr/0000-adr-template.md", "docs/adr/0001-template.md",
                 "docs/decisions/adr_template-bare-minimal.md", "docs/decisions/decision-template.md"):
        write(tmp_path, name, "# Title\n")
    # Template placeholders never govern, and a header they keep from parsing is no reason to warn.
    write(tmp_path, "docs/decisions/adr-template.md",
          '---\nstatus: "{proposed | accepted | superseded by ADR-1}"\n---\n')
    write(tmp_path, "docs/decisions/adr-template-minimal.md", "---\nstatus: accepted\ndate: {YYYY-MM-DD}\n---\n")
    write(tmp_path, "docs/adr/0003-use-template-engine.md", "# 3. Use a template engine\n\nWe render with one.\n")
    write(tmp_path, "docs/adr/0004-templates-for-mail.md", "# 4. Templates for mail\n\nMail uses them.\n")
    # A record named like a template is still left out, but its own status says it may be one, so it warns.
    write(tmp_path, "docs/adr/0009-adr-template-engine.md", "# 9. Pick a template engine\n\nStatus: Accepted\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["ADR-0003", "ADR-0004"], rules
    assert warnings == ["docs/adr/0009-adr-template-engine.md is named as a template, so it is skipped, though its "
                        "status 'Accepted' would let it govern; rename it if it is a record."]


def test_a_fence_that_never_closes_in_a_governing_source_warns(forge, tmp_path):
    write(tmp_path, ".actual/rules/guide.md",
          "### Rules\n\n- **R-REAL-001** MUST: Keep the real rule.\n\n```text\n- **R-LOST-001** MUST: Hidden.\n")
    write(tmp_path, "docs/adr/0007-use-the-outbox.md", "# 7. Use the outbox\n\n```text\n## Status\n\nSuperseded\n")
    # A fence after the status of an ADR that does not govern hides nothing that counts.
    write(tmp_path, "docs/adr/0008-retired.md", "# 8. Retired\n\nStatus: Superseded\n\n```text\nAn example.\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["R-REAL-001", "ADR-0007"], rules
    assert warnings == [
        ".actual/rules/guide.md line 5 opens a fence that never closes, so nothing after it counts.",
        "docs/adr/0007-use-the-outbox.md line 3 opens a fence that never closes, so nothing after it counts."]


@pytest.mark.parametrize(("relative", "content", "reason"), [
    (".actual/rules/bytes.md", b"### Rules\n- **R-1** MUST: \xff\n", "is not UTF-8 text"),
    (".actual/rules/big.md", "### Rules\n" + "x" * (256 * 1024), "is over 256 KiB"),
    (".actual/rules/flow.md", "---\nmetadata: {scope: x}\n---\n", "header subset"),
    (".actual/rules/root.md", "---\nmetadata:\n  scope:\n    root: ../outside\n---\n", "metadata.scope.root"),
    (".actual/rules/slash.md", "---\nmetadata:\n  scope:\n    root: /\n---\n### Rules\n"
     "- **R-1** MUST: Keep changes scoped.\n", "metadata.scope.root"),
    (".actual/rules/paths.md", "---\nmetadata:\n  scope:\n    paths: [/abs]\n---\n", "is absolute"),
    ("docs/adr/0001-open.md", "---\nstatus: accepted\n# never closed\n", "never closes"),
    (".actual/rules/tab.md", "---\nmetadata:\n\tscope: x\n---\n", "with a tab"),
    (".actual/rules/twice.md", "---\nmetadata: 1\nmetadata: 2\n---\n", "repeats the key metadata"),
    (".actual/rules/indent.md", "---\nmetadata:\n    scope:\n  actual:\n---\n", "inconsistent indentation"),
    (".actual/rules/list.md", "---\nmetadata:\n  - scope: x\n---\n", "puts a mapping in a list"),
    (".actual/rules/quote.md", "---\nmetadata: 'open\n---\n", "unterminated quoted value"),
    # A lone quote ends the value early, whether it follows the opening quote or comes before the closing one.
    (".actual/rules/quote-start.md", "---\nmetadata: ''b'\n---\n", "unterminated quoted value"),
    (".actual/rules/quote-end.md", "---\nmetadata: 'a''\n---\n", "unterminated quoted value"),
    (".actual/rules/nest.md", "---\nmetadata: [a, [b]]\n---\n", "nests a flow collection"),
    (".actual/rules/deep.md", "---\nmetadata:\n" + "".join(f"{'  ' * (depth + 1)}k{depth}:\n" for depth in range(40))
     + "---\n", "nests deeper than 32 levels"),
    (".actual/rules/escape.md", '---\nmetadata: "a\\q"\n---\n', "double-quoted value the header subset does not read"),
    (".actual/rules/open-list.md", "---\nmetadata: [a, b\n---\n", "unterminated flow list"),
    (".actual/rules/open-item.md", "---\nmetadata: [a, 'b]\n---\n", "unterminated quoted value"),
    (".actual/rules/gap.md", "---\nmetadata: [a, , b]\n---\n", "empty flow list item"),
    (".actual/rules/bare.md", "---\nmetadata\n---\n", "a line the header subset does not read: metadata"),
    (".actual/rules/text.md", "---\nmetadata: x\n---\n", "a header without a metadata mapping"),
    (".actual/rules/scope.md", "---\nmetadata:\n  scope: x\n---\n", "metadata.scope or metadata.actual that is not"),
    (".actual/rules/root-list.md", "---\nmetadata:\n  scope:\n    root: [a]\n---\n", "root that is not text"),
    (".actual/rules/path-map.md", "---\nmetadata:\n  scope:\n    paths:\n      a: b\n---\n", "not a list of globs"),
    ("docs/adr/0001-list.md", "---\n- a\n---\n# 1. List\n", "a YAML header that is not a mapping"),
    ("docs/adr/--.md", "# Keep it\n", "a file name without ASCII letters or digits to make its id"),
])
def test_unreadable_sources_are_skipped_with_a_warning(forge, tmp_path, relative, content, reason):
    write(tmp_path, relative, content)
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert rules == [] and len(warnings) == 1 and warnings[0].startswith(f"{relative} is skipped: it ") and \
        reason in warnings[0], warnings


def test_an_empty_quoted_header_value_reads_as_empty_text(forge, tmp_path):
    write(tmp_path, ".actual/rules/empty.md", "---\nmetadata:\n  scope:\n    root: ''\n    paths: ['src/**']\n---\n"
          "# Empty\n\n### Rules\n\n- **R-EMP-001** MUST: Keep it.\n")
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert warnings == [] and [(rule["id"], rule["root"], rule["paths"]) for rule in rules] == [
        ("R-EMP-001", "", ["src/**"])], (rules, warnings)


@pytest.mark.parametrize("link", [".actual/rules/linked.md", ".actual/rules", "docs/adr"])
def test_linked_sources_are_skipped(forge, tmp_path, link):
    outside, target = tmp_path / "outside", tmp_path / "target"
    write(outside, "linked.md", "### Rules\n- **R-1** MUST: Stay inside.\n")
    write(outside, "0001-x.md", "# X\n")
    (target / link).parent.mkdir(parents=True)
    try:
        (target / link).symlink_to(outside / "linked.md" if link.endswith(".md") else outside)
    except OSError as error:
        pytest.skip(f"symlinks unavailable: {error}")
    rules, warnings = forge.rule_sources.load(target)
    assert rules == [] and warnings and all("is skipped: it is reached through a symbolic link." in item
                                            for item in warnings), warnings
    assert forge.rule_sources.scan(target)[1:] == (warnings, warnings)  # none of it was read


def test_repeated_ids_keep_the_read_only_source(forge, tmp_path):
    # Agents write lessons, so a lesson never hides a rule from a file nicodeen only reads.
    write(tmp_path, ".nicodeen/lessons.md", RULE.replace("retry-idempotent", "R-1")
          + "## Postgres notes\nid: ADR-0007\napplies_when: tuning queries\nretire_when: never\n")
    write(tmp_path, ".actual/rules/a.md", "### Rules\n- **R-1** MUST: Second.\n")
    write(tmp_path, ".actual/rules/b.md", "### Rules\n- **R-1** MUST: Third.\n")
    write(tmp_path, "docs/decisions/0007-use-postgresql.md", MADR2)
    assert forge.lessons.check(tmp_path)["success"]
    rules, warnings = forge.rule_sources.load(tmp_path)
    assert summary(rules) == [("R-1", "MUST", ".actual/rules/a.md", 2, "", []),
                              ("ADR-0007", "MUST", "docs/decisions/0007-use-postgresql.md", 1, None, [])]
    assert warnings == [".actual/rules/b.md line 2 repeats the id R-1 of .actual/rules/a.md; it is skipped.",
                        ".nicodeen/lessons.md line 1 repeats the id R-1 of .actual/rules/a.md; it is skipped.",
                        ".nicodeen/lessons.md line 7 repeats the id ADR-0007 of docs/decisions/0007-use-postgresql.md; "
                        "it is skipped."]


def test_long_lines_never_stall_reading(forge, tmp_path):
    spaces = " " * 100_000
    write(tmp_path, "docs/adr/0001-long.md", f"# a{spaces}b\n\nStatus: accepted{spaces}x\n")
    write(tmp_path, ".nicodeen/lessons.md", f"{PLAIN}note: a{spaces}b\n")
    start = time.monotonic()
    forge.lessons.check(tmp_path)
    rules, _ = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == [None, "ADR-0001"] and time.monotonic() - start < 5


def test_unclosed_links_in_a_status_never_stall_reading(forge, tmp_path):
    # Anyone who can edit an ADR writes its status, so unclosed brackets and link targets must still read at once.
    write(tmp_path, "docs/adr/0001-brackets.md", NYGARD.replace("Accepted", "Accepted " + "[" * 200_000))
    write(tmp_path, "docs/adr/0002-targets.md", NYGARD.replace("Accepted", "Accepted " + "[a](" * 50_000))
    start = time.monotonic()
    rules, _ = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["ADR-0001", "ADR-0002"] and time.monotonic() - start < 2


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs POSIX permissions and a non-root user")
@pytest.mark.parametrize("name, skipped", [("docs/adr", ["docs/adr"]), ("docs", ["docs/adr", "docs/decisions"])])
def test_unlistable_folders_are_skipped_with_a_warning(forge, tmp_path, name, skipped):
    write(tmp_path, "docs/adr/0001-x.md", NYGARD)
    write(tmp_path, ".actual/rules/a.md", "### Rules\n- **R-1** MUST: Keep.\n")
    with unreadable(tmp_path / name):
        rules, warnings = forge.rule_sources.load(tmp_path)
    assert [rule["id"] for rule in rules] == ["R-1"]
    assert warnings == [f"{folder} is skipped: it cannot be read: Permission denied." for folder in skipped]


def test_reading_sources_changes_no_byte_or_time(forge, tmp_path):
    paths = [write(tmp_path, ".nicodeen/lessons.md", PLAIN + RULE), write(tmp_path, ".actual/rules/b.md", RULE_FILE),
             write(tmp_path, "docs/adr/0001-x.md", NYGARD)]
    before = [(path.read_bytes(), path.stat().st_mtime_ns) for path in paths]
    forge.rule_sources.load(tmp_path)
    assert [(path.read_bytes(), path.stat().st_mtime_ns) for path in paths] == before


# Selection ----------------------------------------------------------------------------------------------------------

def invoke(forge, capsys, *args):
    code = forge.entrypoint.main(list(args))
    return code, json.loads(capsys.readouterr().out)


def select(forge, capsys, target, *args):
    return invoke(forge, capsys, "rules", "select", "--target-dir", str(target), *args)


def lesson(title, identifier, paths, level="must"):
    return f"## {title}\nid: {identifier}\nlevel: {level}\npaths: {paths}\n{WHEN}"


def ids(payload, key="rules"):
    return [rule["id"] for rule in payload[key]]


def test_pretty_rules_select_lists_each_rule(forge, capsys, tmp_path):
    """Readable output shows each selected rule with why it matched and its text, and why none matched otherwise."""
    write(tmp_path, ".nicodeen/lessons.md", lesson("Wide", "wide", "src/**") + lesson("Jobs", "jobs", "src/jobs/**"))
    write(tmp_path, "docs/adr/0001-use-postgresql.md", MADR2)

    def pretty(*args):
        code = forge.entrypoint.main(["--pretty", "rules", "select", "--target-dir", str(tmp_path), *args])
        return code, capsys.readouterr().out

    code, out = pretty("--touched", "src/jobs/a.py", "--words", "PostgreSQL persistence", "--limit", "2")
    assert code == 0 and "Status: PASS" in out and "Touched: src/jobs/a.py" in out, out
    assert "MUST jobs (.nicodeen/lessons.md:7) by path src/jobs/** on src/jobs/a.py: Jobs" in out, out
    assert "MUST wide (.nicodeen/lessons.md:1) by path src/** on src/jobs/a.py: Wide" in out, out
    assert "Omitted: 1; --limit all lists every match." in out and "postgresql" not in out.split("Omitted")[0], out
    code, out = pretty("--words", "PostgreSQL persistence")
    assert code == 0 and "by title words persistence, postgresql: Use PostgreSQL for persistence" in out, out
    code, out = pretty("--touched", "docs/readme.md")
    assert code == 0 and "Rules: none, as no rule matches the touched files or words" in out, out


def test_deeper_paths_rank_first_and_roots_and_excludes_are_hard_limits(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", lesson("Wide", "wide", "src/**") + lesson("Jobs", "jobs", "src/jobs/**")
          + lesson("Keep legacy", "not-legacy", "src/**, !src/jobs/legacy/**"))
    write(tmp_path, ".actual/rules/billing.md", RULE_FILE)
    code, payload = select(forge, capsys, tmp_path, "--touched", "src/jobs/a.py")
    assert code == 0 and payload["status"] == "selected" and ids(payload) == ["jobs", "wide", "not-legacy"], payload
    assert payload["rules"][0]["match"] == {"by": "path", "pattern": "src/jobs/**", "file": "src/jobs/a.py", "depth": 2}
    assert payload["rules"][0]["verdict_required"] and payload["touched"] == ["src/jobs/a.py"]

    assert ids(select(forge, capsys, tmp_path, "--touched", "src/jobs/legacy/b.py")[1]) == ["jobs", "wide"]
    code, payload = select(forge, capsys, tmp_path, "--touched", "services/billing/src/pay.py", "--touched", "src/x.md")
    assert code == 0 and ids(payload) == ["R-BIL-001", "wide", "not-legacy", "R-BIL-002"], payload
    assert payload["rules"][0]["match"]["depth"] == 3 and not payload["rules"][-1]["verdict_required"]
    code, payload = select(forge, capsys, tmp_path, "--touched", "services/billing/src/legacy/old.py",
                           "--touched", "services/other/src/pay.py")
    assert code == 0 and payload["status"] == "none" and payload["rules"] == [] and payload["reason"], payload


def test_unscoped_rules_match_two_title_words_without_stopwords(forge, capsys, tmp_path):
    write(tmp_path, "docs/adr/0001-use-postgresql.md", MADR2)
    for args, selected in ((("--words", "use for the"), False), (("--words", "postgresql"), False),
                           (("--words", "persistence"), False), (("--words", "sql persistence"), False),
                           (("--words", "PostgreSQL persistence"), True), (("--words", "postgres persistence"), True),
                           (("--touched", "db/postgresql/persistence.py"), True)):
        code, payload = select(forge, capsys, tmp_path, *args)
        assert code == 0 and ids(payload) == (["ADR-0001"] if selected else []), (args, payload)
    assert payload["rules"][0]["match"] == {"by": "title", "words": ["persistence", "postgresql"]}


def test_title_words_are_whole_runs_keep_short_plurals_and_may_be_single(forge, capsys, tmp_path):
    write(tmp_path, "docs/adr/0002-graphql.md", "# GraphQL\n\n## Decision\n\nServe one schema.\n")
    write(tmp_path, "docs/adr/0003-actions.md", "# Migrate to GitHub Actions\n\n## Decision\n\nMove CI.\n")
    write(tmp_path, ".nicodeen/lessons.md", "## Pin TLS versions\nid: pin-tls\nlevel: must\n" + WHEN
          + "## Jobs shall retry\nid: jobs-retry\nlevel: must\n" + WHEN)
    for text, expected in (("GraphQL", ["ADR-0002"]), ("graphql", ["ADR-0002"]), ("query", []),
                           ("github actions", ["ADR-0003"]), ("tls version", ["pin-tls"]), ("tl version", []),
                           ("shall retry", []), ("job retry", ["jobs-retry"])):
        code, payload = select(forge, capsys, tmp_path, "--words", text)
        assert code == 0 and ids(payload) == expected, (text, payload)
    assert forge.rule_matching.words("TLS logs class userProfile") == {"tls", "log", "class", "userprofile", "user", "profile"}
    assert forge.rule_matching.words("userProfile", parts=False) == {"userprofile"}


def test_title_words_of_five_letters_or_more_match_the_words_they_begin(forge, capsys, tmp_path):
    write(tmp_path, "docs/adr/0001-index.md", "# Index pages\n\n## Decision\n\nRebuild them nightly.\n")
    write(tmp_path, "docs/adr/0002-indexing.md", "# Indexing jobs\n\n## Decision\n\nRun them hourly.\n")
    write(tmp_path, "docs/adr/0003-sort.md", "# Sort pages\n\n## Decision\n\nSort them by date.\n")
    for text, expected in (("indexing pages", ["ADR-0001"]), ("index jobs", ["ADR-0002"]), ("sorting pages", [])):
        code, payload = select(forge, capsys, tmp_path, "--words", text)
        assert code == 0 and ids(payload) == expected, (text, payload)


def test_rank_puts_binding_rules_first_then_paths_levels_and_sources(forge, capsys, tmp_path):
    write(tmp_path, ".nicodeen/lessons.md", lesson("Keep payments atomic", "must", "src/**")
          + lesson("Never block payments", "must-not", "src/**", "must not")
          + lesson("Prefer small payments", "should", "src/**", "should")
          + lesson("Avoid payment retries", "should-not", "src/**", "should not")
          + "## Ledger entries balance\nid: ledger\nlevel: must\n" + WHEN
          + "## Advise on payments\nid: advice\npaths: src/**\n" + WHEN)
    write(tmp_path, ".actual/rules/pay.md", "---\nmetadata:\n  scope:\n    paths: src/**\n  actual:\n    status: active\n"
          "---\n# Payments\n\n### Rules\n\n- **R-PAY-001** MUST: Charge once.\n")
    write(tmp_path, "docs/adr/0001-ledger.md", "# Ledger entries balance\n\n## Decision\n\nBalance them.\n")
    code, payload = select(forge, capsys, tmp_path, "--touched", "src/pay.py", "--words", "ledger entries")
    assert code == 0 and ids(payload) == ["must-not", "must", "R-PAY-001", "ledger", "ADR-0001", "should-not", "should",
                                          "advice"], payload
    assert [rule["verdict_required"] for rule in payload["rules"]] == [True] * 5 + [False] * 3


def test_the_cap_moves_the_rest_to_omitted_and_runs_offline_identically(forge, capsys, tmp_path, monkeypatch):
    write(tmp_path, ".nicodeen/lessons.md", "".join(lesson(f"Rule {n}", f"r{n}", "src/**") for n in range(9)))

    def offline(*args, **kwargs):
        raise OSError("network disabled in this test")

    monkeypatch.setattr(socket, "socket", offline)
    first = select(forge, capsys, tmp_path, "--touched", "src/a.py", "--limit", "2")
    assert first == select(forge, capsys, tmp_path, "--touched", "src/a.py", "--limit", "2")
    assert ids(first[1]) == ["r0", "r1"] and ids(first[1], "omitted") == [f"r{n}" for n in range(2, 9)]


@pytest.mark.parametrize(("args", "error"), [
    (("--touched", "../outside.py"), "rules-path-outside"), (("--touched", "src/../.."), "rules-path-outside"),
    (("--limit", "0"), "rules-bad-limit"), (("--limit", "51"), "rules-bad-limit"), (("--limit", "two"), "rules-bad-limit"),
    (("--limit", "All"), "rules-bad-limit"),
    (("--stage", "plan"), "rules-bad-arguments"),
])
def test_select_refusals(forge, capsys, tmp_path, args, error):
    code, payload = select(forge, capsys, tmp_path, *args)
    assert code == 1 and not payload["success"] and payload["error_code"] == error, payload


def test_rules_requires_an_action(forge, capsys):
    with pytest.raises(SystemExit) as raised:
        forge.entrypoint.main(["rules"])
    assert raised.value.code == 2 and "the following arguments are required: rules_action" in capsys.readouterr().err


def test_check_requires_a_verdicts_file(forge, capsys, tmp_path):
    with pytest.raises(SystemExit) as raised:
        forge.entrypoint.main(["rules", "check", "--planning-dir", str(tmp_path), "--target-dir", str(tmp_path),
                               "--stage", "finish"])
    assert raised.value.code == 2 and "the following arguments are required: --verdicts" in capsys.readouterr().err


def test_select_refuses_a_plan_without_a_section_index(forge, capsys, tmp_path):
    (tmp_path / "plan").mkdir()
    code, payload = select(forge, capsys, tmp_path, "--planning-dir", str(tmp_path / "plan"), "--stage", "plan")
    assert code == 1 and payload["error_code"] == "rules-no-plan", payload


def test_select_refuses_a_missing_target_or_an_unreadable_plan_config(forge, capsys, tmp_path):
    code, payload = select(forge, capsys, tmp_path / "missing")
    assert code == 1 and payload["error_code"] == "rules-bad-arguments", payload
    planning = make_plan(tmp_path / "plan")
    write(planning, "implementation/zagrosi_implement_config.json", json.dumps({"target_dir": 5}))
    code, payload = invoke(forge, capsys, "rules", "select", "--planning-dir", str(planning), "--stage", "plan")
    assert code == 1 and payload["error_code"] == "rules-bad-config", payload


def test_touched_paths_resolve_inside_the_target_and_folders_warn(forge, capsys, tmp_path):
    target = labels_target(tmp_path / "repo", repository=False)
    write(target, ".nicodeen/lessons.md", lesson("Labels", "labels", "src/**"))
    code, payload = select(forge, capsys, target, "--touched", str(target / "src/labels.py"))
    assert code == 0 and payload["touched"] == ["src/labels.py"] and ids(payload) == ["labels"], payload
    assert payload["warnings"] == []
    code, payload = select(forge, capsys, target, "--touched", "src")
    assert code == 0 and ids(payload) == ["labels"] and payload["warnings"] == [
        "Rules match files, so these folders select each rule whose paths could match a file under them, unless an "
        "exclude covers the whole folder: src; name the files under them with --touched."], payload
    for value in (".", str(tmp_path / "elsewhere.py")):
        code, payload = select(forge, capsys, target, "--touched", value)
        assert code == 1 and payload["error_code"] == "rules-path-outside", (value, payload)


@pytest.mark.parametrize(("pattern", "folder", "some", "every"), [
    ("src/**", "src/jobs", True, True), ("src/*", "src/jobs", False, False),
    ("src/jobs/**", "src/jobs", True, True), ("src/jobs/*.py", "src/jobs", True, False),
    ("src/*.py", "src", True, False), ("**", "src/jobs", True, True), ("**/*.py", "src/jobs", True, False),
    ("src/**/test_*.py", "src/jobs", True, False), ("src", "src/jobs", True, True),
    ("src/jobs", "src/jobs", True, True), ("src/jobs/retry.py", "src/jobs", True, False),
    ("src/jobs/x", "src", True, False), ("src/*/**", "src", True, False), ("src/*/**", "src/jobs", True, True),
    ("lib/**", "src/jobs", False, False), ("*.py", "src", False, False),
    ("src/[ab]/**", "src/[ab]", True, True), ("src/[ab]/**", "src/a", False, False),
    ("src/**/*", "src", True, True), ("src/**/*", "src/jobs", True, True), ("**/*", "src/jobs", True, True),
    ("src/**/**", "src", True, True), ("src/**/***", "src", True, True), ("src/**/*/**", "src", True, False),
    ("src/**/*/*", "src", True, False), ("src/*/*", "src", True, False), ("src/*/*", "src/jobs", True, False),
    ("src/*", "src", True, False),
    ("src/**/?*", "src", True, True), ("src/**/??*", "src", True, False), ("src/**/?", "src", True, False),
    ("src/**/*.py", "src", True, False), ("src/**", "src", True, True), ("src/**/**/*", "src", True, True),
    ("**/*", "src", True, True), ("src/**/[!.]*", "src", True, False), ("src/**/[!.]*", "src/[!.]x", True, False),
    ("**/*/*", "src", True, False),  # covers src only by lining up two ways, which no single way shows
])
def test_a_folder_is_reached_by_globs_that_can_match_a_path_under_it(forge, pattern, folder, some, every):
    reaches = forge.rule_globs.glob_reaches
    assert (reaches(pattern, folder, folder=True, every=False), reaches(pattern, folder, folder=True, every=True)) == (
        some, every)
    # Every file under the folder matches a pattern that reaches all of them, and none matches one that reaches none.
    under = [forge.rule_globs.glob_match(pattern, f"{folder}/{rest}") for rest in ("a", ".b.py", "x/y", "x/y/z.txt")]
    assert (not every or all(under)) and (some or not any(under))
    # A file keeps exact matching, whichever kind of pattern asks.
    exact = forge.rule_globs.glob_match(pattern, folder)
    assert (reaches(pattern, folder, folder=False, every=False) is exact
            and reaches(pattern, folder, folder=False, every=True) is exact)


def test_touched_folders_select_rules_that_could_match_a_file_under_them(forge, capsys, tmp_path):
    for folder in ("src/jobs", "services/other"):
        (tmp_path / folder).mkdir(parents=True)
    write(tmp_path, ".nicodeen/lessons.md", lesson("Wide", "wide", "src/**", "should") + lesson("Jobs", "jobs", "src/jobs/**")
          + lesson("Not jobs", "not-jobs", "src/**, !src/jobs/**") + lesson("Python", "python", "src/jobs/*.py")
          + lesson("Not top", "not-top", "src/**, !src/*") + lesson("Top", "top", "src/*")
          + lesson("Not top python", "not-top-python", "src/**, !src/*.py")
          + lesson("Not src files", "not-src-files", "src/**, tests/**, !src/**/*"))
    write(tmp_path, ".actual/rules/billing.md", RULE_FILE)
    code, payload = select(forge, capsys, tmp_path, "--touched", "src/jobs")
    assert code == 0 and ids(payload) == ["jobs", "python", "not-top", "not-top-python", "wide"], payload
    assert payload["rules"][0]["match"] == {"by": "path", "pattern": "src/jobs/**", "file": "src/jobs", "depth": 2}
    code, payload = select(forge, capsys, tmp_path, "--touched", "src")
    assert code == 0 and ids(payload) == [
        "jobs", "python", "not-jobs", "not-top", "top", "not-top-python", "wide"], payload
    # A folder holding a rule's root holds the files the rule covers; a folder beside the root holds none of them.
    assert ids(select(forge, capsys, tmp_path, "--touched", "services")[1]) == ["R-BIL-001", "R-BIL-002"]
    assert ids(select(forge, capsys, tmp_path, "--touched", "services/other")[1]) == []
    # An exclude ending in `**/*` matches every file under src, as one ending in `**` does, so only tests select it.
    (tmp_path / "tests").mkdir()
    assert ids(select(forge, capsys, tmp_path, "--touched", "tests")[1]) == ["not-src-files"]
    # A file is never a folder, even one named like it.
    write(tmp_path, "lib/jobs", "not a folder\n")
    write(tmp_path, ".nicodeen/lessons.md", lesson("Lib jobs", "lib-jobs", "lib/jobs/**"))
    assert ids(select(forge, capsys, tmp_path, "--touched", "lib/jobs")[1]) == []


WHOLE_FOLDER = ["src/**", "src/**/*", "src/**/**/*", "**/*", "src/**/?*"]


@pytest.mark.parametrize("entry", ["touched", "plan", "finish"])
@pytest.mark.parametrize("form", [*WHOLE_FOLDER, "src/*", "src/*/**", "src/**/*.py", "src/**/[!.]*"])
def test_a_folder_exclude_drops_a_rule_only_when_it_matches_every_file_under_the_folder(forge, capsys, tmp_path, form,
                                                                                        entry):
    # Each segment matches as fnmatch does with `[` taken literally, so `**/*` and `**/?*` match every file under a
    # folder as `**` does; any other exclude leaves a file under it uncovered and the folder selects the rule. An
    # include reaches the folder in every form. A touched folder, a plan-owned one and Finish's fallback agree.
    target, planning = labels_target(tmp_path / "repo", repository=False), make_plan(tmp_path / "plan")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace("```text\nsrc/labels.py\n", "```text\nsrc\n", 1))
    write(target, ".nicodeen/lessons.md", lesson("Excluded", "excluded", f"src/**, !{form}")
          + lesson("Included", "included", form))
    args = ("--touched", "src") if entry == "touched" else ("--planning-dir", str(planning), "--stage", entry)
    code, payload = select(forge, capsys, target, *args)
    expected = ["included"] if form in WHOLE_FOLDER else ["excluded", "included"]
    assert code == 0 and "src" in payload["touched"] and sorted(ids(payload)) == expected, payload
    assert (forge.rule_scope.FALLBACK in payload["warnings"]) is (entry == "finish"), payload


def test_a_dirs_only_exclude_is_refused_rather_than_read_as_covering_a_folder(forge, capsys, tmp_path):
    (tmp_path / "src").mkdir()
    write(tmp_path, ".nicodeen/lessons.md", lesson("Dirs only", "dirs-only", "src/**, !src/**/"))
    code, payload = select(forge, capsys, tmp_path, "--touched", "src")
    assert code == 0 and ids(payload) == [] and payload["warnings"][0] == (
        ".nicodeen/lessons.md: lesson 'Dirs only' is skipped until the lessons gate's problems with it are fixed."), payload
    assert not forge.lessons.check(tmp_path)["success"]


def test_touched_paths_never_leave_the_target_through_a_linked_folder(forge, capsys, tmp_path):
    target = labels_target(tmp_path / "repo", repository=False)
    write(tmp_path, "outside/secret.md", "# Secret\n")
    write(target, ".nicodeen/lessons.md", lesson("Everything", "everything", "**"))
    try:
        (target / "linked").symlink_to(tmp_path / "outside", target_is_directory=True)
        (target / "src/alias.py").symlink_to(target / "src/labels.py")
        (target / "loop").symlink_to(target / "loop")
        (tmp_path / "alias").symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("This system cannot create symbolic links.")
    code, payload = select(forge, capsys, target, "--touched", "loop/x.md")
    assert code == 1 and payload["error_code"] == "rules-path-outside", payload
    # Python 3.13 and later leave a looping link unresolved where earlier versions raise; both refuse it.
    code, payload = invoke(forge, capsys, "rules", "check", "--planning-dir", str(make_plan(tmp_path / "plan")),
                           "--target-dir", str(target), "--stage", "plan", "--verdicts", str(target / "loop/v.json"))
    assert code == 1 and payload["error_code"] == "rules-bad-verdicts", payload
    for value in ("linked/secret.md", str(target / "linked/secret.md")):
        code, payload = select(forge, capsys, target, "--touched", value)
        assert code == 1 and payload["error_code"] == "rules-path-outside", (value, payload)
        assert payload["error"] == f"{value} leads outside the target {target.resolve()} through a link.", payload
    # A linked file is still a path of its own: only the folders it lies in decide where it is.
    code, payload = select(forge, capsys, target, "--touched", "src/alias.py")
    assert code == 0 and payload["touched"] == ["src/alias.py"] and ids(payload) == ["everything"], payload
    # An absolute path through a link to the target itself names a file inside it.
    code, payload = select(forge, capsys, target, "--touched", str(tmp_path / "alias/src/labels.py"))
    assert code == 0 and payload["touched"] == ["src/labels.py"] and ids(payload) == ["everything"], payload


@pytest.mark.parametrize("indent", ["", "   "])
def test_plan_selection_reads_section_titles_beside_owned_files(forge, capsys, tmp_path, indent):
    target, planning = labels_target(tmp_path / "repo", repository=False), make_plan(tmp_path / "plan")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace(f"# {SECTION}\n", f"{indent}# {SECTION}: Ledger rounding\n", 1))
    write(target, ".nicodeen/lessons.md", "## Ledger rounding stays exact\nid: rounding\nlevel: must\n" + WHEN)
    code, payload = select(forge, capsys, target, "--planning-dir", str(planning), "--stage", "plan")
    assert code == 0 and ids(payload) == ["rounding"], payload
    assert payload["rules"][0]["match"] == {"by": "title", "words": ["ledger", "rounding"]}


def test_section_titles_skip_commented_and_fenced_headings(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo", repository=False), make_plan(tmp_path / "plan")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text("<!--\n# Ledger rounding draft\n-->\n```bash\n# Ledger rounding helper\n```\n\n"
                       + section.read_text())
    write(target, ".nicodeen/lessons.md", "## Ledger rounding stays exact\nid: rounding\nlevel: must\n" + WHEN)
    code, payload = select(forge, capsys, target, "--planning-dir", str(planning), "--stage", "plan")
    assert code == 0 and ids(payload) == [], payload


def git(path, *args):
    return subprocess.run(["git", "-C", str(path), "-c", "user.name=nicodeen", "-c", "user.email=n@example.invalid",
                           "-c", "commit.gpgsign=false", *args], check=True, capture_output=True, timeout=30)


def labels_target(path, repository=True):
    write(path, "src/labels.py", "def normalize(value):\n    return value.strip()\n")
    write(path, "tests/test_labels.py", "def test_trim_edges():\n    assert True\n")
    if repository:
        git(path, "init", "-q")
        git(path, "add", "-A")
        git(path, "commit", "-qm", "initial")
    return path


def setup(forge, capsys, planning, target):
    code, payload = invoke(forge, capsys, "implement-setup", "--sections-dir", str(planning / "sections"),
                           "--target-dir", str(target), "--flight", "off")
    assert code == 0, payload


def test_finish_selection_reads_the_change_or_falls_back_to_owned_files(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    setup(forge, capsys, planning, target)
    (target / "src/labels.py").rename(target / "src/names.py")
    write(target, "docs/new.md", "# New\n")
    (target / "vendor/tool").mkdir(parents=True)
    git(target / "vendor/tool", "init", "-q")  # a nested repository Git lists as a folder
    write(target, ".nicodeen/lessons.md", PLAIN)
    code, payload = select(forge, capsys, target, "--planning-dir", str(planning), "--stage", "finish")
    assert code == 0 and payload["touched"] == ["docs/new.md", "src/labels.py", "src/names.py"], payload
    assert payload["warnings"] == []

    plain, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plain-plan")
    code, payload = select(forge, capsys, plain, "--planning-dir", str(planning), "--stage", "finish")
    assert code == 0 and payload["touched"] == ["src/labels.py", "tests/test_labels.py"], payload
    assert payload["warnings"] == [forge.rule_scope.FALLBACK]
    code, payload = select(forge, capsys, plain, "--planning-dir", str(planning), "--stage", "plan")
    assert code == 0 and payload["touched"] == ["src/labels.py", "tests/test_labels.py"] and payload["warnings"] == []


@pytest.mark.parametrize("submodule_format", [None, "diff", "log"])
def test_finish_change_leaves_out_nested_repository_commits(forge, capsys, tmp_path, submodule_format):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    if submodule_format:  # a user setting that prints a nested repository's own files or log in its place
        git(target, "config", "diff.submodule", submodule_format)
    labels_target(target / "vendor/tool")
    git(target, "add", "vendor/tool")  # the outer repository records only the nested one's commit
    git(target, "commit", "-qm", "vendor")
    setup(forge, capsys, planning, target)
    write(target, "vendor/tool/src/labels.py", "def normalize(value):\n    return value\n")
    git(target / "vendor/tool", "commit", "-qam", "bump")
    write(target, "src/labels.py", "def normalize(value):\n    return value.lower()\n")
    write(target, ".nicodeen/lessons.md", lesson("Labels stay pure", "labels-pure", "src/**"))
    code, payload = select(forge, capsys, target, "--planning-dir", str(planning), "--stage", "finish")
    assert code == 0 and payload["touched"] == ["src/labels.py"] and payload["warnings"] == [], payload
    head = git(target / "vendor/tool", "rev-parse", "HEAD").stdout.decode().strip()
    code, payload = check(forge, capsys, planning, target, "finish",
                          [verdict("labels-pure", "followed", f"Subproject commit {head}")])
    assert code == 1 and payload["status"] == "blocked", payload


def test_finish_selection_names_why_it_falls_back_and_passes_integrity_refusals(forge, capsys, tmp_path):
    plain, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    record = write(planning, "implementation/code_review/integrity.json",
                   json.dumps({"version": 1, "base": "a" * 40, "justifications": {}}))
    code, payload = select(forge, capsys, plain, "--planning-dir", str(planning), "--stage", "finish")
    assert code == 0 and payload["touched"] == ["src/labels.py", "tests/test_labels.py"], payload
    (warning,) = payload["warnings"]
    assert warning.startswith(f"{forge.rule_scope.FALLBACK} ") and "needs a Git work tree" in warning, warning
    record.write_text("{")
    code, payload = select(forge, capsys, plain, "--planning-dir", str(planning), "--stage", "finish")
    assert code == 1 and payload["error_code"] == "integrity-invalid-record", payload


def test_finish_change_leaves_out_files_already_untracked_before_setup(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    write(target, "notes/todo.md", "# Written before the work\n")
    setup(forge, capsys, planning, target)
    config = json.loads((planning / "implementation/zagrosi_implement_config.json").read_text())
    assert config[forge.integrity.CHANGE_TREE] and "base_tree" not in config, config
    write(target, "docs/new.md", "# New\n")
    code, payload = select(forge, capsys, target, "--planning-dir", str(planning), "--stage", "finish")
    assert code == 0 and payload["touched"] == ["docs/new.md"], payload
    setup(forge, capsys, planning, target)  # a resumed setup keeps the saved snapshot
    resumed = json.loads((planning / "implementation/zagrosi_implement_config.json").read_text())
    assert resumed[forge.integrity.CHANGE_TREE] == config[forge.integrity.CHANGE_TREE]


def test_setup_snapshot_leaves_out_untracked_files_over_the_source_cap(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    write(target, "notes/todo.md", "# Written before the work\n")
    write(target, "data/big.bin", b"\0" * (forge.rule_sources.MAX_BYTES + 1))
    setup(forge, capsys, planning, target)
    config = json.loads((planning / "implementation/zagrosi_implement_config.json").read_text())
    listed = git(target, "ls-tree", "-r", "--name-only", config[forge.integrity.CHANGE_TREE]).stdout.decode().split("\n")
    assert "notes/todo.md" in listed and "data/big.bin" not in listed, listed
    # Read by its path only, it counts as added, like one the work wrote.
    code, payload = select(forge, capsys, target, "--planning-dir", str(planning), "--stage", "finish")
    assert code == 0 and payload["touched"] == ["data/big.bin"], payload


def test_setup_snapshot_keeps_untracked_files_named_in_another_encoding(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    write(target, "notes/todo.md", "# Written before the work\n")
    try:  # Linux takes any bytes in a name; macOS refuses ones that are not UTF-8, and Windows cannot decode them.
        write(target, os.fsdecode(b"notes/caf\xe9.md"), "# Written before the work\n")
    except (OSError, UnicodeError) as error:
        pytest.skip(f"This filesystem refuses names that are not UTF-8: {error}")
    setup(forge, capsys, planning, target)
    config = json.loads((planning / "implementation/zagrosi_implement_config.json").read_text())
    listed = git(target, "ls-tree", "-r", "-z", "--name-only", config[forge.integrity.CHANGE_TREE]).stdout.split(b"\0")
    assert b"notes/caf\xe9.md" in listed, listed
    code, payload = select(forge, capsys, target, "--planning-dir", str(planning), "--stage", "finish")
    assert code == 0 and payload["touched"] == [], payload


def test_finish_change_reads_files_over_the_source_cap_as_paths_only(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", lesson("Data stays sorted", "sorted-data", "data/**"))
    git(target, "add", "-A")
    git(target, "commit", "-qm", "rules")
    setup(forge, capsys, planning, target)
    rows = "".join(f"row {index:07d}\n" for index in range(forge.rule_sources.MAX_BYTES // 12 + 1))
    write(target, "data/big.csv", rows)
    write(target, "data/small.csv", "row 0000001\n")
    code, payload = select(forge, capsys, target, "--planning-dir", str(planning), "--stage", "finish")
    assert code == 0 and payload["touched"] == ["data/big.csv", "data/small.csv"], payload
    code, payload = check(forge, capsys, planning, target, "finish", [verdict("sorted-data", "followed", "row 0000002")])
    assert code == 1 and payload["problems"] == [
        "sorted-data: the quote is not within one line of an added or removed line of the change"], payload
    code, payload = check(forge, capsys, planning, target, "finish", [verdict("sorted-data", "followed", "row 0000001")])
    assert code == 0 and payload["status"] == "conforming", payload


# Verdicts -----------------------------------------------------------------------------------------------------------

PLAN_LINE = "to return `value.strip()`"
RULES = (lesson("Labels stay pure", "labels-pure", "src/**") + lesson("Tests never sleep", "no-sleep", "tests/**", "must not")
         + "## Prefer small helpers\napplies_when: always\nretire_when: never\n")
RULING = ("\n| ID | REQ | Decision | Reversibility | Decided by | Rationale |\n|---|---|---|---|---|---|\n"
          "| DEC-002 | REQ-001 | Supersede labels-pure for this section | costly | DECIDER | RATIONALE |\n")


def check(forge, capsys, planning, target, stage, verdicts, *args):
    path = planning.parent / f"verdicts-{stage}.json"
    path.write_text(json.dumps({"verdicts": verdicts}))
    return invoke(forge, capsys, "rules", "check", "--planning-dir", str(planning), "--target-dir", str(target),
                  "--stage", stage, "--verdicts", str(path), *args)


def verdict(identifier, kind, evidence, **extra):
    return {"id": identifier, "verdict": kind, "evidence": evidence, **extra}


def test_plan_check_reaches_each_status(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo", repository=False), make_plan(tmp_path / "plan")
    code, payload = check(forge, capsys, planning, target, "plan", [])
    assert code == 0 and payload["status"] == "no_rules" and payload["summary"] == "no rules apply", payload

    write(target, ".nicodeen/lessons.md", RULES)
    code, payload = check(forge, capsys, planning, target, "plan", [])
    assert code == 1 and payload["status"] == "not_checked" and payload["advisory"] == [], payload
    assert [item["problem"] for item in payload["results"]] == ["no verdict", "no verdict"]
    followed = verdict("labels-pure", "followed", PLAN_LINE)
    unrelated = verdict("no-sleep", "not_applicable", "The plan adds no test that waits.")
    code, payload = check(forge, capsys, planning, target, "plan", [followed, unrelated])
    assert code == 0 and payload["status"] == "conforming", payload
    assert payload["summary"] == "conforming: 2 MUST rules checked" and payload["problems"] == []
    assert not (planning / "implementation/code_review/rules.json").exists()

    for wrong in (verdict("labels-pure", "followed", "return value.lower()"), verdict("labels-pure", "followed", "strip"),
                  verdict("labels-pure", "not_applicable", "n/a"), verdict("labels-pure", "conflicting", PLAN_LINE)):
        code, payload = check(forge, capsys, planning, target, "plan", [wrong, unrelated])
        assert code == 1 and payload["status"] == "blocked" and payload["problems"][0].startswith("labels-pure: "), wrong

    section = planning / "sections" / f"{SECTION}.md"
    original = section.read_text()
    ruled = verdict("labels-pure", "requires_decision", "The user chose to supersede it.", ruling="DEC-002")
    for decider, rationale, status in (("default", 'They said "supersede labels-pure".', "blocked"),
                                       ("user", "They agreed to supersede labels-pure.", "blocked"),
                                       ("user", 'They said "go ahead".', "blocked"),
                                       ("user", 'The user said "supersede labels-pure here".', "ruled")):
        section.write_text(original + RULING.replace("DECIDER", decider).replace("RATIONALE", rationale)
                           .replace("Supersede labels-pure for this section", "Supersede the rule"))
        code, payload = check(forge, capsys, planning, target, "plan", [ruled, unrelated])
        assert payload["status"] == status and code == (0 if status == "ruled" else 1), (decider, rationale, payload)
    assert payload["summary"].startswith("ruled: 2 MUST rules checked")


def test_check_refuses_malformed_verdicts_and_unknown_rules(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    for verdicts, error in (([verdict("labels-pure", "maybe", "x")], "rules-bad-verdicts"),
                            ([{"id": "labels-pure", "verdict": "followed"}], "rules-bad-verdicts"),
                            ([verdict("labels-pure", "followed", "x", extra="y")], "rules-bad-verdicts"),
                            ([verdict("labels-pure", "followed", "x")] * 2, "rules-bad-verdicts"),
                            ([verdict("missing", "followed", "x")], "rules-unknown-rule")):
        code, payload = check(forge, capsys, planning, target, "plan", verdicts)
        assert code == 1 and payload["error_code"] == error, (verdicts, payload)
    (tmp_path / "plan/verdicts-plan.json").write_text('{"verdicts": [], "more": 1}')
    code, payload = invoke(forge, capsys, "rules", "check", "--planning-dir", str(planning), "--target-dir", str(target),
                           "--stage", "plan", "--verdicts", str(tmp_path / "plan/verdicts-plan.json"))
    assert code == 1 and payload["error_code"] == "rules-bad-verdicts"


def test_finish_check_quotes_the_change_and_writes_the_record(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    git(target, "add", "-A")
    git(target, "commit", "-qm", "rules")
    setup(forge, capsys, planning, target)
    write(target, "src/labels.py", "def normalize(value):\n    return value.strip()  # trims both edges\n")
    followed = verdict("labels-pure", "followed", "return value.strip()  # trims both edges")
    code, payload = check(forge, capsys, planning, target, "finish", [followed])
    assert code == 0 and payload["status"] == "conforming" and payload["summary"] == "conforming: 1 MUST rule checked"
    record = json.loads((planning / "implementation/code_review/rules.json").read_text())
    assert record["version"] == 1 and record["stage"] == "finish" and record["verdicts"] == [followed]
    assert record["known"] == ["labels-pure", "no-sleep"] and record["limit"] == 8 and record["words"] == ""
    assert record["base"] == git(target, "rev-parse", "HEAD").stdout.decode().strip() and record["checked_at"]
    collapsed = verdict("labels-pure", "followed", "return value.strip() # trims both edges")
    assert check(forge, capsys, planning, target, "finish", [collapsed])[1]["status"] == "conforming"

    unchanged = verdict("labels-pure", "followed", "def normalize(value):")
    code, payload = check(forge, capsys, planning, target, "finish", [unchanged])
    assert code == 1 and payload["status"] == "blocked", payload


def tree(path):
    return sorted(item.relative_to(path).as_posix() for item in path.rglob("*"))


def test_plan_quotes_are_visible_single_lines_never_the_rule_and_plan_checks_write_nothing(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + "\nLesson labels-pure: Labels stay pure.\n"
                       "<!-- normalize keeps every label pure -->\n")
    unrelated = verdict("no-sleep", "not_applicable", "The plan adds no test that waits.")
    before = tree(planning)
    for evidence, problem in (("Labels stay pure", "repeats the rule's own words"),
                              ("Lesson labels-pure: Labels stay pure.", "repeats the rule's own words"),
                              ("normalize keeps every label pure", "not within one line of the plan"),
                              ("Implementation contract Modify", "not within one line of the plan")):
        code, payload = check(forge, capsys, planning, target, "plan",
                              [verdict("labels-pure", "followed", evidence), unrelated])
        assert code == 1 and payload["status"] == "blocked" and problem in payload["problems"][0], (evidence, payload)
    padded = verdict("labels-pure", "followed", f' " {PLAN_LINE} " ')
    code, payload = check(forge, capsys, planning, target, "plan", [padded, unrelated])
    assert code == 0 and payload["status"] == "conforming", payload
    assert tree(planning) == before


def test_check_reads_verdicts_strictly_and_never_from_the_change(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo", repository=False), make_plan(tmp_path / "repo/docs/plan")
    write(target, ".nicodeen/lessons.md", RULES)
    good = {"verdicts": [verdict("labels-pure", "followed", PLAN_LINE),
                         verdict("no-sleep", "not_applicable", "The plan adds no test that waits.")]}

    def run(path):
        return invoke(forge, capsys, "rules", "check", "--planning-dir", str(planning), "--target-dir", str(target),
                      "--stage", "plan", "--verdicts", str(path))

    code, payload = run(write(target, "verdicts.json", json.dumps(good)))
    assert code == 1 and payload["error_code"] == "rules-bad-verdicts" and "inside the target" in payload["error"]
    assert run(write(planning, "verdicts.json", json.dumps(good)))[1]["status"] == "conforming"
    item = json.dumps(good["verdicts"][0])
    for content in ('{"verdicts": [], "verdicts": []}', '{"verdicts": [' + item[:-1] + ', "verdict": "conflicting"}]}',
                    '{"verdicts": ' + "[" * 5000 + "]" * 5000 + "}", "{", b"\xff\xfe{}",
                    '{"verdicts": [{"id": "labels-pure", "verdict": "followed", "evidence": 5}]}',
                    " " * (forge.rule_verdicts.MAX_VERDICT_BYTES + 1)):
        code, payload = run(write(tmp_path, "bad.json", content))
        assert code == 1 and payload["error_code"] == "rules-bad-verdicts", (content[:40], payload)
    if hasattr(os, "mkfifo"):  # a pipe would block a reader forever
        os.mkfifo(tmp_path / "pipe.json")
        code, payload = run(tmp_path / "pipe.json")
        assert code == 1 and payload["error_code"] == "rules-bad-verdicts", payload


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("planned", [False, True])
def test_select_reads_no_other_folder_than_a_target_it_cannot_look_up(forge, capsys, tmp_path, planned):
    plan = ("--planning-dir", str(make_plan(tmp_path / "plan")), "--stage", "plan") if planned else ()
    (tmp_path / "closed/inner").mkdir(parents=True)
    (tmp_path / "project").mkdir()
    (tmp_path / "link").symlink_to(tmp_path / "closed/inner")
    target = tmp_path / "link/../project"
    with unreadable(tmp_path / "closed"):
        code, payload = select(forge, capsys, target, *plan)
    assert code == 1 and payload == {"success": False, "error_code": "rules-bad-arguments",
                                     "error": f"The target {target} is not a folder."}, payload


def test_check_names_a_record_folder_that_loops(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    (planning / "implementation").mkdir()
    link_to_itself(planning / "implementation/code_review")
    code, payload = invoke(forge, capsys, "rules", "check", "--planning-dir", str(planning), "--target-dir", str(target),
                           "--stage", "finish", "--verdicts", str(write(tmp_path, "v.json", json.dumps({"verdicts": []}))))
    assert code == 1 and payload["error_code"] == "planning-unreadable" and "code_review" in payload["error"], payload


def test_check_never_reads_verdicts_from_the_record_it_writes(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    record = write(planning, forge.rule_verdicts.RECORD, json.dumps({"verdicts": []}))
    code, payload = invoke(forge, capsys, "rules", "check", "--planning-dir", str(planning), "--target-dir",
                           str(target), "--stage", "finish", "--verdicts", str(record))
    assert code == 1 and payload["error_code"] == "rules-bad-verdicts", payload
    assert payload["error"] == (f"{record} is the record the check writes; save the verdicts as "
                                f"{forge.rule_verdicts.VERDICTS_PATH.name} beside it."), payload
    assert json.loads(record.read_text()) == {"verdicts": []}
    good = write(planning, forge.rule_verdicts.VERDICTS_PATH, json.dumps({"verdicts": []}))
    code, payload = invoke(forge, capsys, "rules", "check", "--planning-dir", str(planning), "--target-dir",
                           str(target), "--stage", "finish", "--verdicts", str(good))
    assert code == 1 and payload["status"] == "not_checked" and json.loads(record.read_text())["verdicts"] == []


def test_root_plans_keep_verdicts_and_plan_files_out_of_the_change(forge, capsys, tmp_path):
    target = labels_target(make_plan(tmp_path / "repo"))
    write(target, ".nicodeen/lessons.md", RULES)
    setup(forge, capsys, target, target)
    write(target, "src/labels.py", "def normalize(value):\n    return value.lower()\n")
    quote = verdict("labels-pure", "followed", "strip only the edge spaces here")

    def run(path):
        write(path.parent, path.name, json.dumps({"verdicts": [quote]}, indent=1))
        return invoke(forge, capsys, "rules", "check", "--planning-dir", str(target), "--target-dir", str(target),
                      "--stage", "finish", "--verdicts", str(path))

    code, payload = run(target / "verdicts.json")
    assert code == 1 and payload["error_code"] == "rules-bad-verdicts" and "inside the target" in payload["error"]
    (target / "verdicts.json").unlink()
    # The plan's own files are no code, so a line added to its brief is no evidence either.
    with (target / "spec.md").open("a") as spec:
        spec.write("Labels strip only the edge spaces here.\n")
    code, payload = run(target / forge.rule_verdicts.VERDICTS_PATH)
    assert code == 1 and payload["problems"] == [
        "labels-pure: the quote is not within one line of an added or removed line of the change"], payload
    code, payload = select(forge, capsys, target, "--planning-dir", str(target), "--stage", "finish")
    assert code == 0 and payload["touched"] == ["src/labels.py"], payload


def test_renames_across_the_plan_edge_count_the_side_outside_it(forge, capsys, tmp_path):
    # Git pairs a file moved into or out of a plan kept inside the target; the side outside the plan is the change.
    target = labels_target(tmp_path / "repo")
    planning = make_plan(target / "plan")
    write(planning, "notes.md", "# Notes\n\nKeep the guide short.\n")
    write(target, "docs/guide.md", "# Guide\n\nRead the labels module first.\n")
    git(target, "add", "-A")
    git(target, "commit", "-qm", "plan and guide")
    write(target, ".nicodeen/lessons.md", lesson("Docs stay short", "docs-short", "docs/**"))
    setup(forge, capsys, planning, target)
    git(target, "mv", "plan/notes.md", "docs/notes.md")
    git(target, "mv", "docs/guide.md", "plan/guide.md")
    code, payload = select(forge, capsys, target, "--planning-dir", str(planning), "--stage", "finish")
    assert code == 0 and payload["touched"] == ["docs/guide.md", "docs/notes.md"], payload
    assert [rule["id"] for rule in payload["rules"]] == ["docs-short"], payload


def test_check_orders_statuses_caps_rules_and_holds_rulings_to_the_decision_log_check(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", "## Advise on labels\nid: advice\npaths: src/**\n" + WHEN)
    code, payload = check(forge, capsys, planning, target, "plan", [])
    assert code == 0 and payload["summary"] == "no MUST rules apply; 1 advisory" and payload["advisory"] == ["advice"]

    write(target, ".nicodeen/lessons.md", RULES)
    section = planning / "sections" / f"{SECTION}.md"
    base = section.read_text()
    table = "\n| ID | REQ | Decision | Reversibility | Decided by | Rationale |\n|---|---|---|---|---|---|\n"
    row = '| DEC-002 | REQ-001 | Supersede labels-pure | costly | user | The user said "supersede labels-pure here". |\n'
    section.write_text(base + table + row)
    ruled = verdict("labels-pure", "requires_decision", "The user chose to supersede it.", ruling="DEC-002")
    unrelated = verdict("no-sleep", "not_applicable", "The plan adds no test that waits.")
    code, payload = check(forge, capsys, planning, target, "plan", [verdict("labels-pure", "followed", "value.lower()!")])
    assert code == 1 and payload["status"] == "blocked", payload  # a failing verdict outranks a missing one
    code, payload = check(forge, capsys, planning, target, "plan", [ruled])
    assert code == 1 and payload["summary"] == "not checked: no verdict for no-sleep (1 of 2 MUST rules)", payload
    code, payload = check(forge, capsys, planning, target, "plan", [ruled, unrelated], "--limit", "1")
    assert code == 1 and payload["summary"] == "not checked: labels-pure past --limit 1 (1 of 2 MUST rules)", payload
    assert payload["unchecked"] == ["labels-pure"] and payload["ignored"] == ["labels-pure"]
    assert payload["warnings"] == ["labels-pure is not among the rules checked here, so its requires_decision verdict "
                                   "is ignored."]
    for rows, problem in ((row.replace("costly", "maybe"), "Reversibility must be"),
                          (row + row.replace("Supersede", "Keep"), "names two different decisions")):
        section.write_text(base + table + rows)
        code, payload = check(forge, capsys, planning, target, "plan", [ruled, unrelated])
        assert code == 1 and payload["status"] == "blocked" and problem in payload["problems"][0], payload


def test_decision_rows_without_a_decision_id_are_not_logged(forge, tmp_path):
    table = ("| ID | REQ | Decision | Reversibility | Decided by | Rationale |\n|---|---|---|---|---|---|\n"
             '| TBD | REQ-001 | Pending | costly | user | The user said "later". |\n'
             '| DEC-001 | REQ-001 | Keep labels pure | costly | user | The user said "keep them pure". |\n')
    assert list(forge.decisions.logged_rows([(tmp_path / "decisions.md", table)])) == ["DEC-001"]


@pytest.mark.parametrize("cell, text", [
    (" `default` ", "default"), ("**user**", "user"), ("**`a`**", "a"), ("throws `TypeError`", "throws `TypeError`"),
    ("`a` or `b`", "`a` or `b`"), ("_Use_ `x`", "Use_ `x`"), ("``DEC-001``", "DEC-001"), ("`` a`b ``", "a`b"), ("", "")])
def test_a_cell_loses_the_marks_around_it_and_keeps_those_of_a_name(forge, cell, text):
    assert forge.decisions.clean(cell) == text


def test_rulings_link_any_requirement_when_the_plan_declares_none(forge, tmp_path):
    assert forge.validation.decision_requirement_ids(tmp_path) is None


def test_finish_check_without_git_quotes_the_touched_files_and_records_every_status(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    unrelated = verdict("no-sleep", "not_applicable", "No test in this change waits.")
    followed = verdict("labels-pure", "followed", "return value.strip()")
    code, payload = check(forge, capsys, planning, target, "finish", [followed, unrelated])
    assert code == 0 and payload["status"] == "conforming" and payload["warnings"] == [forge.rule_scope.FALLBACK], payload
    code, payload = check(forge, capsys, planning, target, "finish",
                          [verdict("labels-pure", "followed", "return value.upper()"), unrelated])
    assert code == 1 and payload["problems"] == ["labels-pure: the quote is not within one line of the touched files"], payload
    code, payload = check(forge, capsys, planning, target, "finish", [unrelated])
    record = json.loads((planning / "implementation/code_review/rules.json").read_text())
    assert code == 1 and payload["status"] == "not_checked" and record["verdicts"] == [unrelated], payload
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + RULING.replace("DECIDER", "user")
                       .replace("RATIONALE", 'The user said "supersede labels-pure here".'))
    ruled = verdict("labels-pure", "requires_decision", "The user chose to supersede it.", ruling="DEC-002")
    code, payload = check(forge, capsys, planning, target, "finish", [ruled, unrelated])
    assert code == 0 and payload["status"] == "ruled", payload


def test_finish_rulings_come_from_the_rulings_log_and_link_declared_requirements(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    unrelated = verdict("no-sleep", "not_applicable", "No test in this change waits.")
    ruled = verdict("labels-pure", "requires_decision", "The user chose to supersede it.", ruling="DEC-002")
    row = RULING.replace("DECIDER", "user").replace("RATIONALE", 'The user said "supersede labels-pure here".')
    log = write(planning, forge.rule_verdicts.RULINGS_LOG, row)
    code, payload = check(forge, capsys, planning, target, "finish", [ruled, unrelated])
    assert code == 0 and payload["status"] == "ruled", payload
    # A ruling's row links a requirement the plan declares, as the plan's own decision logs must.
    log.write_text(row.replace("REQ-001", "REQ-404"))
    code, payload = check(forge, capsys, planning, target, "finish", [ruled, unrelated])
    assert code == 1 and payload["problems"] == ["labels-pure: names ruling DEC-002, which the decision-log check "
                                                 "rejects: DEC-002 links unknown requirements: REQ-404."], payload
    log.unlink()
    code, payload = check(forge, capsys, planning, target, "finish", [ruled, unrelated])
    assert code == 1 and payload["problems"] == [
        "labels-pure: names ruling DEC-002, which neither the plan's decision logs nor "
        f"{forge.rule_verdicts.RULINGS_LOG.name} holds"], payload
    log.mkdir()
    code, payload = check(forge, capsys, planning, target, "finish", [ruled, unrelated])
    assert code == 1 and payload["error_code"] == "rules-bad-rulings", payload


# The final gate -----------------------------------------------------------------------------------------------------

def finish(forge, capsys, planning, target):
    code, payload = invoke(forge, capsys, "implement-record-section", "--sections-dir", str(planning / "sections"),
                           "--target-dir", str(target), "--section", SECTION, "--review-status", "pass", "--flight",
                           "off", "--verification-source", "attestation", "--verification-outcome", "passed",
                           "--verification", "Targeted checks passed", *MANUAL_WAIVER)
    assert code == 0, payload
    return verified_postflight(forge, capsys, planning, target)


def verified_postflight(forge, capsys, planning, target):
    """The final postflight after a full-suite receipt for the tree as it now reads."""
    code, payload = invoke(forge, capsys, "implement-verify", "--planning-dir", str(planning), "--target-dir",
                           str(target), "--source", "attestation", "--outcome", "passed", "--evidence",
                           "Full suite passed")
    assert code == 0, payload
    return postflight(forge, capsys, planning, target)


def postflight(forge, capsys, planning, target):
    return invoke(forge, capsys, "postflight", "--phase", "implement", "--planning-dir", str(planning),
                  "--sections-dir", str(planning / "sections"), "--target-dir", str(target), "--depth", "lean",
                  "--flight", "strict")


def rules_gate(payload):
    names = [gate["name"] for gate in payload["gates"]]
    return names, next(gate for gate in payload["gates"] if gate["name"] == "rules")


def test_gate_reads_no_change_without_binding_rules(forge, capsys, tmp_path, monkeypatch):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    setup(forge, capsys, planning, target)
    write(target, "src/labels.py", "def normalize(value):\n    return value.strip().lower()\n")
    _, gate = rules_gate(finish(forge, capsys, planning, target)[1])
    assert gate["required"] and gate["payload"]["state"] == "no rules apply", gate

    # The whole postflight starts as many child processes with the rules gate as without it.
    gate_report, run, children = forge.rule_gate.gate_report, subprocess.run, []

    def counted(*args, **kwargs):
        children.append(args)
        return run(*args, **kwargs)

    monkeypatch.setattr(subprocess, "run", counted)
    counts = []
    for report in (gate_report, lambda *args: {"success": True, "state": "no rules apply"}):
        monkeypatch.setattr(forge.rule_gate, "gate_report", report)
        children.clear()
        postflight(forge, capsys, planning, target)
        counts.append(len(children))
    assert counts[0] == counts[1] > 0, counts

    def no_child(*args, **kwargs):
        raise AssertionError("the rules gate ran a child process")

    monkeypatch.setattr(subprocess, "run", no_child)
    assert gate_report(planning, target) == {"success": True, "state": "no rules apply", "warnings": []}
    write(target, ".nicodeen/lessons.md", PLAIN)  # advisory lessons need no verdict either
    assert gate_report(planning, target) == {"success": True, "state": "no rules apply", "warnings": []}


def test_gate_enforces_the_recorded_verdicts(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    setup(forge, capsys, planning, target)
    code, payload = finish(forge, capsys, planning, target)
    names, gate = rules_gate(payload)
    assert code == 1 and payload["blocking_gates"] == ["rules"] and names.index("rules") == names.index("lessons") + 1
    assert gate["payload"]["state"] == "not checked: no verdict for no-sleep, labels-pure (2 of 2 MUST rules)"
    assert gate["payload"]["next_action"] == "Record verdicts with rules check --stage finish."

    followed = verdict("labels-pure", "followed", "return value.strip()")
    unrelated = verdict("no-sleep", "not_applicable", "No test in this change waits.")
    assert check(forge, capsys, planning, target, "finish", [followed, unrelated])[0] == 0
    code, payload = postflight(forge, capsys, planning, target)
    assert code == 0 and rules_gate(payload)[1]["payload"]["state"] == "conforming: 2 MUST rules checked"

    # Learn's new lesson waits for the next run; the old ones still hold. A new rule file governs at once.
    write(target, ".nicodeen/lessons.md", RULES + lesson("Labels log nothing", "labels-quiet", "src/**"))
    code, payload = postflight(forge, capsys, planning, target)
    waits = "labels-quiet written after the check waits for the next run"
    unread = ("The change cannot be read without a recorded base and a Git work tree, so rules are selected for the "
              "plan's owned files.")
    assert code == 0 and rules_gate(payload)[1]["payload"]["state"] == "conforming: 2 MUST rules checked"
    assert payload["warnings"] == [waits, unread]
    write(target, ".actual/rules/plain.md", "### Rules\n- **R-ALL-001** MUST NOT: Commit secrets.\n")
    code, payload = postflight(forge, capsys, planning, target)
    gate = rules_gate(payload)[1]["payload"]
    assert code == 1 and gate["state"] == "not checked: no verdict for R-ALL-001 (1 of 3 MUST rules)"
    assert gate["next_action"] == "Fix each problem or record new verdicts, then run rules check --stage finish again."
    assert gate["warnings"] == [waits, unread] and payload["warnings"] == [waits, unread]
    (target / ".actual/rules/plain.md").unlink()

    write(target, "src/labels.py", "def normalize(value):\n    return value.lower()\n")
    code, payload = postflight(forge, capsys, planning, target)
    assert code == 1 and rules_gate(payload)[1]["payload"]["status"] == "blocked", payload["blocking_gates"]
    assert rules_gate(payload)[1]["payload"]["next_action"] == "Fix each problem or record new verdicts, then run rules check --stage finish again."


def test_limit_all_lets_the_gate_check_more_must_rules_than_the_largest_cap(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    count = forge.rule_limits.MAX_LIMIT + 1
    names = [f"R-LBL-{index:03d}" for index in range(1, count + 1)]
    write(target, ".actual/rules/labels.md", "### Rules\n" + "".join(f"- **{name}** MUST: Keep rule {name}.\n"
                                                                   for name in names))
    verdicts = [verdict(name, "not_applicable", "Labels hold no such state.") for name in names]
    setup(forge, capsys, planning, target)
    code, payload = check(forge, capsys, planning, target, "finish", verdicts, "--limit", str(forge.rule_limits.MAX_LIMIT))
    assert code == 1 and payload["unchecked"] == names[-1:], payload  # the largest cap leaves one rule unchecked
    code, payload = select(forge, capsys, target, "--touched", "src/labels.py", "--limit", "all")
    assert code == 0 and ids(payload) == names and payload["omitted"] == [], payload
    code, payload = check(forge, capsys, planning, target, "finish", verdicts, "--limit", "all")
    record = json.loads((planning / "implementation/code_review/rules.json").read_text())
    assert code == 0 and payload["summary"] == f"conforming: {count} MUST rules checked", payload
    assert record["limit"] is None
    code, payload = finish(forge, capsys, planning, target)
    assert code == 0 and rules_gate(payload)[1]["payload"]["state"] == f"conforming: {count} MUST rules checked"


def test_finish_quotes_skip_touched_folders_and_unreadable_files(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    write(target, "src/blob.md", b"\xff\xfe")
    verdicts = [verdict("labels-pure", "followed", "return value.strip()"),
                verdict("no-sleep", "not_applicable", "No test in this change waits.")]
    code, payload = check(forge, capsys, planning, target, "finish", verdicts, "--touched", "src",
                          "--touched", "src/blob.md", "--touched", "src/labels.py")
    assert code == 0 and payload["status"] == "conforming", payload


def test_a_setup_snapshot_that_is_not_an_object_id_is_refused(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    setup(forge, capsys, planning, target)
    config_path = planning / "implementation/zagrosi_implement_config.json"
    key = forge.integrity.CHANGE_TREE
    config_path.write_text(json.dumps({**json.loads(config_path.read_text()), key: "not-a-tree"}))
    code, payload = check(forge, capsys, planning, target, "finish", [])
    assert code == 1 and payload["error_code"] == "integrity-invalid-config", payload
    assert payload["error"] == f"The implementation config's {key} is not an object id.", payload


def test_a_rules_record_that_cannot_be_written_is_an_error(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    write(planning, "implementation/code_review", "A file stands where the folder belongs.\n")
    verdicts = [verdict("labels-pure", "followed", "return value.strip()"),
                verdict("no-sleep", "not_applicable", "No test in this change waits.")]
    code, payload = check(forge, capsys, planning, target, "finish", verdicts)
    assert code == 1 and payload["error_code"] == "rules-write-failed", payload
    assert payload["error"].startswith("The rules record cannot be written: "), payload


def test_gate_warns_pre_gate_runs_and_refuses_a_bad_record(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    setup(forge, capsys, planning, target)
    config_path = planning / "implementation/zagrosi_implement_config.json"
    config = json.loads(config_path.read_text())
    assert config[forge.rule_gate.CONFIG_KEY] == 1
    setup(forge, capsys, planning, target)
    assert json.loads(config_path.read_text())[forge.rule_gate.CONFIG_KEY] == 1
    del config[forge.rule_gate.CONFIG_KEY]
    config_path.write_text(json.dumps(config))
    setup(forge, capsys, planning, target)  # a resumed setup keeps the saved config's value
    assert forge.rule_gate.CONFIG_KEY not in json.loads(config_path.read_text())
    code, payload = finish(forge, capsys, planning, target)
    pre = "pre-gate: 2 MUST rules not checked; this run started before the rules gate"
    assert code == 0 and rules_gate(payload)[1]["payload"]["state"] == pre and pre in payload["warnings"], payload

    write(planning, "implementation/code_review/rules.json", '{"version": 2}')
    code, payload = postflight(forge, capsys, planning, target)
    assert code == 1 and rules_gate(payload)[1]["payload"]["error_code"] == "rules-bad-record"
    good = {"version": 1, "stage": "finish", "base": None, "words": "", "limit": 8, "touched": [], "verdicts": [],
            "known": ["labels-pure", "no-sleep"], "quoted": {}, "checked_at": "2026-12-04T00:00:00+00:00"}
    for bad in ({**good, "version": True}, {**good, "quoted": {"labels-pure": "sideways"}}, {**good, "touched": [1]},
                {**good, "quoted": {"labels-pure": []}}, {**good, "seen": 1}, {**good, "verdicts": {}},
                {**good, "limit": 0}, {**good, "limit": forge.rule_limits.MAX_LIMIT + 1}, {**good, "version": 2},
                {**good, "stage": "plan"}, {**good, "words": 1}, {**good, "limit": "all"},
                {**good, "limit": True}, {**good, "quoted": []}, {**good, "known": [1]}):
        write(planning, "implementation/code_review/rules.json", json.dumps(bad))
        assert forge.rule_gate.gate_report(planning, target)["error_code"] == "rules-bad-record", bad
    for bad in ('{"version": 1, "version": 1}', "[" * 100_000):
        write(planning, "implementation/code_review/rules.json", bad)
        assert forge.rule_gate.gate_report(planning, target)["error_code"] == "rules-bad-record", bad[:30]
    for limit in (1, forge.rule_limits.MAX_LIMIT, None):  # each end of the range `rules check --limit` takes, and all
        write(planning, "implementation/code_review/rules.json", json.dumps({**good, "limit": limit}))
        report = forge.rule_gate.gate_report(planning, target)
        assert "error_code" not in report and report["state"].startswith("not checked: "), (limit, report)
    write(planning, "implementation/code_review/rules.json", json.dumps(good))
    assert forge.rule_gate.gate_report(planning, target)["state"] == (
        "not checked: no verdict for no-sleep, labels-pure (2 of 2 MUST rules)")
    record = write(planning, "implementation/code_review/rules.json",
                   json.dumps({**good, "words": "x" * (4 * forge.rule_verdicts.MAX_VERDICT_BYTES)}))
    assert forge.rule_gate.gate_report(planning, target)["error_code"] == "rules-bad-record"
    if hasattr(os, "mkfifo"):  # a pipe would block a reader forever
        record.unlink()
        os.mkfifo(record)
        assert forge.rule_gate.gate_report(planning, target)["error_code"] == "rules-bad-record"


def test_gate_reports_rulings_and_refuses_verdicts_given_against_another_base(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    setup(forge, capsys, planning, target)
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + RULING.replace("DECIDER", "user")
                       .replace("RATIONALE", 'The user said "supersede labels-pure here".'))
    ruled = verdict("labels-pure", "requires_decision", "The user chose to supersede it.", ruling="DEC-002")
    unrelated = verdict("no-sleep", "not_applicable", "No test in this change waits.")
    assert check(forge, capsys, planning, target, "finish", [ruled, unrelated])[0] == 0
    code, payload = finish(forge, capsys, planning, target)
    assert code == 0 and rules_gate(payload)[1]["payload"]["state"] == (
        "ruled: 2 MUST rules checked, 1 by user ruling (labels-pure)"), payload["blocking_gates"]

    path = planning / "implementation/code_review/rules.json"
    path.write_text(json.dumps({**json.loads(path.read_text()), "base": "0" * 40}))
    report = forge.rule_gate.gate_report(planning, target)
    assert report["state"] == "not checked: no verdict for no-sleep, labels-pure (2 of 2 MUST rules)"
    assert report["next_action"] == ("The check read the change from another base: run rules check --stage finish "
                                     "again.")


def test_gate_names_a_blocking_verdict_whose_rule_stopped_binding_without_a_ruling(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    setup(forge, capsys, planning, target)
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + RULING.replace("DECIDER", "user")
                       .replace("RATIONALE", 'The user said "supersede labels-pure here".'))
    ruled = verdict("labels-pure", "requires_decision", "The user chose to supersede it.", ruling="DEC-002")
    conflict = verdict("no-sleep", "conflicting", "The new retry test waits one second.")
    code, payload = check(forge, capsys, planning, target, "finish", [ruled, conflict])
    assert code == 1 and payload["status"] == "blocked", payload
    # Learn retires the rule the change conflicts with, though the user never ruled on it.
    dropped = "no-sleep no longer binds, so its conflicting verdict is dropped without the user's ruling."
    write(target, ".nicodeen/lessons.md", RULES.replace("id: no-sleep", "superseded_by: nothing\nid: no-sleep"))
    report = forge.rule_gate.gate_report(planning, target)
    assert report["state"] == "ruled: 1 MUST rule checked, 1 by user ruling (labels-pure)", report
    assert dropped in report["warnings"], report
    # With no MUST rule left the gate reads no change, yet still names the dropped conflict.
    write(target, ".nicodeen/lessons.md", RULES.replace("\nid: ", "\nsuperseded_by: nothing\nid: "))
    assert forge.rule_gate.gate_report(planning, target) == {"success": True, "state": "no rules apply",
                                                         "warnings": [dropped]}


def test_gate_holds_each_quote_to_the_side_the_check_found_it_on(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    setup(forge, capsys, planning, target)
    write(target, "src/labels.py", "def normalize(value):\n    return value.lower()\n")
    write(target, "src/trim.py", "def trim(value):\n    return value.strip()  # edges only\n")
    followed = verdict("labels-pure", "followed", "return value.strip()")
    code, payload = check(forge, capsys, planning, target, "finish", [followed])
    record = json.loads((planning / "implementation/code_review/rules.json").read_text())
    assert code == 0 and record["quoted"] == {"labels-pure": "added"}, payload
    assert forge.rule_gate.gate_report(planning, target)["state"] == "conforming: 1 MUST rule checked"

    # The quote now lies only on the line the change removes from src/labels.py.
    (target / "src/trim.py").unlink()
    report = forge.rule_gate.gate_report(planning, target)
    assert report["status"] == "blocked" and report["problems"] == [
        "labels-pure: the quote no longer lies within an added line of the change, where the check found it"]


def test_check_takes_touched_paths_and_the_gate_replays_them(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "repo"), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES + lesson("Notes stay short", "short-notes", "notes/**"))
    git(target, "add", "-A")
    git(target, "commit", "-qm", "rules")
    setup(forge, capsys, planning, target)
    write(target, "src/labels.py", "def normalize(value):\n    return value.strip()  # trims both edges\n")
    followed = verdict("labels-pure", "followed", "return value.strip()  # trims both edges")
    notes = verdict("short-notes", "not_applicable", "The change writes no notes at all.")
    code, payload = check(forge, capsys, planning, target, "finish", [followed, notes], "--touched", "notes/plan.md")
    assert code == 0 and payload["summary"] == "conforming: 2 MUST rules checked", payload
    assert json.loads((planning / forge.rule_verdicts.RECORD).read_text())["touched"] == ["notes/plan.md"]
    assert forge.rule_gate.gate_report(planning, target)["state"] == "conforming: 2 MUST rules checked"


def test_postflight_blocks_on_unread_rule_sources_and_reports_what_the_gates_skipped(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".actual/rules/broken.md", b"\xff\xfe not text")
    write(target, ".nicodeen/lessons.md", PLAIN.replace("applies_when", "Level: must\napplies_when"))
    write(target, "docs/adr/0001-pin.md", "# 1. Pin the clock\n\nStatus: Implemented\n")
    setup(forge, capsys, planning, target)
    code, payload = finish(forge, capsys, planning, target)
    _, gate = rules_gate(payload)
    broken = ".actual/rules/broken.md is skipped: it is not UTF-8 text."
    assert code == 1 and payload["blocking_gates"] == ["rules"], payload
    assert gate["payload"]["state"] == "blocked: 1 rule source warning may hide rules", gate
    assert gate["payload"]["next_action"] == forge.rule_gate.UNREAD_HINT and gate["payload"]["unread"] == [broken]
    lessons_warnings = forge.lessons.check(target)["warnings"]
    rules_warnings = forge.rule_gate.gate_report(planning, target)["warnings"]
    status = "docs/adr/0001-pin.md has status 'Implemented', neither accepted nor active; it does not govern."
    assert lessons_warnings and rules_warnings == [*lessons_warnings, broken, status], rules_warnings
    assert payload["warnings"] == list(dict.fromkeys([*lessons_warnings, *rules_warnings])), payload

    # A lesson's warning and a status that does not govern drop nothing a source's layout counts.
    (target / ".actual/rules/broken.md").unlink()
    code, payload = verified_postflight(forge, capsys, planning, target)
    assert code == 0 and rules_gate(payload)[1]["payload"] == {"state": forge.rule_verdicts.NO_RULES}, payload
    assert payload["warnings"] == [*lessons_warnings, status], payload


UNREAD = {
    "unreadable-rule-file": ({".actual/rules/broken.md": b"\xff\xfe not text"},
                             ".actual/rules/broken.md is skipped: it is not UTF-8 text."),
    "rule-file-without-metadata": ({".actual/rules/guide.md": "---\nmetadata: [1]\n---\n### Rules\n"},
                                   ".actual/rules/guide.md is skipped: it has a header without a metadata mapping."),
    "unclosed-comment": ({".actual/rules/guide.md": "### Rules\n<!-- draft\n- **R-ALL-001** MUST: Keep it.\n"},
                         (".actual/rules/guide.md line 2 opens a comment that never closes, so nothing after it "
                          "counts.")),
    "item-that-is-no-rule": ({".actual/rules/guide.md": "### Rules\n1. **R-ALL-001** MUST: Keep it.\n"},
                             ".actual/rules/guide.md line 2 is not a `- **ID** LEVEL: statement` rule; it is skipped."),
    "quoted-item": ({".actual/rules/guide.md": "### Rules\n> - **R-ALL-001** MUST: Keep it.\n"},
                    ".actual/rules/guide.md line 2 is a list item in a block quote, so it is no rule; it is skipped."),
    "repeated-id": ({".actual/rules/a.md": "### Rules\n- **R-ALL-001** SHOULD: Keep it.\n",
                     ".actual/rules/b.md": "### Rules\n- **R-ALL-001** SHOULD: Keep it too.\n"},
                    ".actual/rules/b.md line 2 repeats the id R-ALL-001 of .actual/rules/a.md; it is skipped."),
    "adr-with-an-unclosed-header": ({"docs/adr/0001-pin.md": "---\nstatus: accepted\n# Pin\n"},
                                    "docs/adr/0001-pin.md is skipped: it opens a YAML header it never closes."),
}


@pytest.mark.parametrize("files, warning", UNREAD.values(), ids=UNREAD.keys())
def test_gate_fails_closed_on_rule_source_text_it_did_not_read(forge, capsys, tmp_path, files, warning):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    for relative, content in files.items():
        write(target, relative, content)
    setup(forge, capsys, planning, target)
    assert forge.rule_sources.scan(target)[1:] == ([warning], [warning])
    assert forge.rule_gate.gate_report(planning, target) == {
        "success": False, "state": "blocked: 1 rule source warning may hide rules",
        "next_action": forge.rule_gate.UNREAD_HINT, "unread": [warning], "warnings": [warning]}

    # A run set up before the rules gate keeps passing with the warning.
    config_path = planning / "implementation/zagrosi_implement_config.json"
    config = json.loads(config_path.read_text())
    del config[forge.rule_gate.CONFIG_KEY]
    config_path.write_text(json.dumps(config))
    assert forge.rule_gate.gate_report(planning, target) == {"success": True, "state": forge.rule_verdicts.NO_RULES,
                                                         "warnings": [warning]}
    write(target, ".nicodeen/lessons.md", RULES)
    pre = "pre-gate: 2 MUST rules not checked; this run started before the rules gate"
    report = forge.rule_gate.gate_report(planning, target)
    assert (report["success"], report["state"], "unread" in report) == (True, pre, False), report
    assert warning in report["warnings"] and pre in report["warnings"], report


def test_unread_text_blocks_the_gate_beside_what_the_check_found(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    write(target, ".nicodeen/lessons.md", RULES)
    setup(forge, capsys, planning, target)
    followed = verdict("labels-pure", "followed", "return value.strip()")
    unrelated = verdict("no-sleep", "not_applicable", "No test in this change waits.")
    assert check(forge, capsys, planning, target, "finish", [followed, unrelated])[0] == 0
    quoted = ".actual/rules/guide.md line 2 is a list item in a block quote, so it is no rule; it is skipped."
    unread = "blocked: 1 rule source warning may hide rules"
    write(target, ".actual/rules/guide.md", "### Rules\n> - **R-ALL-001** MUST: Keep it.\n"
                                            "- **R-ALL-002** MUST: Keep this too.\n")
    code, payload = finish(forge, capsys, planning, target)
    gate = rules_gate(payload)[1]["payload"]
    assert code == 1 and gate["state"] == "not checked: no verdict for R-ALL-002 (1 of 3 MUST rules)", gate
    redo = "Fix each problem or record new verdicts, then run rules check --stage finish again."
    assert gate["next_action"] == f"{redo} {forge.rule_gate.UNREAD_HINT}" and gate["unread"] == [quoted], gate
    write(target, ".actual/rules/guide.md", "### Rules\n> - **R-ALL-001** MUST: Keep it.\n")
    code, payload = verified_postflight(forge, capsys, planning, target)
    gate = rules_gate(payload)[1]["payload"]
    assert code == 1 and gate["state"] == f"{unread}; conforming: 2 MUST rules checked", gate
    assert gate["next_action"] == forge.rule_gate.UNREAD_HINT and gate["unread"] == [quoted], gate
    (target / ".actual/rules/guide.md").unlink()
    code, payload = verified_postflight(forge, capsys, planning, target)
    assert code == 0 and rules_gate(payload)[1]["payload"] == {"state": "conforming: 2 MUST rules checked"}

    # A governing ADR's fence that never closes hides the rest of it; a retired ADR's hides nothing that counts.
    write(target, "docs/adr/0002-old.md", "# 2. Old\n\nStatus: Superseded\n\n```\nx\n")
    assert verified_postflight(forge, capsys, planning, target)[0] == 0
    write(target, "docs/adr/0001-pin.md", "# 1. Pin\n\nStatus: Accepted\n\n```\nx\n")
    fence = "docs/adr/0001-pin.md line 5 opens a fence that never closes, so nothing after it counts."
    report = forge.rule_gate.gate_report(planning, target)
    assert (report["success"], report["state"], report["next_action"], report["unread"]) == (
        False, f"{unread}; conforming: 2 MUST rules checked", forge.rule_gate.UNREAD_HINT, [fence]), report


def test_warnings_on_text_the_sources_read_or_a_lesson_never_block_the_gate(forge, capsys, tmp_path):
    target, planning = labels_target(tmp_path / "plain", repository=False), make_plan(tmp_path / "plan")
    # No lessons file written before rule fields may start failing the rules gate, so a lesson's warnings only warn.
    write(target, ".nicodeen/lessons.md", PLAIN.replace("applies_when", "Paths: src/**\napplies_when") + "<!-- x\n")
    write(target, "docs/adr/template.md", "# Title\n\nStatus: Accepted\n")
    write(target, "docs/adr/0001-pin.md", "# 1. Pin\n\nStatus: Accepted, then superseded\n")
    write(target, ".actual/rules/old.md", "---\nmetadata:\n  actual:\n    status: in review\n---\n### Rules\n"
                                          "<!-- x\n")
    setup(forge, capsys, planning, target)
    warnings = [".nicodeen/lessons.md line 5 opens a comment that never closes, so nothing after it counts.",
                ("Lesson 'Pin the clock in tests' has Paths: on line 2, which does not count; write paths: in "
                 "lowercase at the start of the line."),
                ".actual/rules/old.md has status 'in review', neither accepted nor active; it does not govern.",
                ("docs/adr/template.md is named as a template, so it is skipped, though its status 'Accepted' would "
                 "let it govern; rename it if it is a record."),
                ("docs/adr/0001-pin.md has status 'Accepted, then superseded', which names a retired state beside an "
                 "accepted one; it does not govern.")]
    assert forge.rule_sources.scan(target)[1:] == (warnings, [])
    assert forge.rule_gate.gate_report(planning, target) == {"success": True, "state": forge.rule_verdicts.NO_RULES,
                                                         "warnings": warnings}
