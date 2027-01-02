"""Proof-weighted review map: line status, ranges, hotspots and rendered forms."""

from datetime import datetime
import hashlib
import json
import os
from pathlib import Path
import re
import shlex
import sys
import tracemalloc

import pytest

from forge_test_helpers import ROOT, broken_links, declare_test_command
from runtime_support import load_runtime
from test_compact_plan import make_plan
from test_project_commands import BOUND_BY_PERMISSIONS
from test_proof_inputs import git, write


@pytest.fixture(scope="module")
def forge():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


BILLING = [
    "def refund(amount, limit):",
    '    """Refund up to the limit.',
    "",
    '    Docstring continues."""',
    "    if amount < limit:",
    "        return amount",
    "    # clamp to the limit",
    "    total = compute(",
    "        amount,",
    "        limit,",
    "    )",
    "    return limit",
    "",
    "def helper():",
    "    return 1",
]
TEXTS = {
    "src/billing.py": BILLING,
    "src/plain.py": ["x = 1", "y = 2"],
    "src/nocov.py": ["a = 1"],
    "tests/test_billing.py": ["def test_limit():", "    assert True"],
    "README.md": ["New docs."],
    "uv.lock": ["version = 1"],
    "src/comment_only.py": ["# note", ""],
}
COVERAGE = {
    "src/billing.py": {"executed": {1, 5, 6, 8, 14}, "missing": {12, 15},
                       "contexts": {8: {"tests/test_billing.py::test_total"}}},
    "src/plain.py": {"executed": {1}, "missing": {2}, "contexts": {}},
}


def change(path, added, kind="added", removed=0, binary=False):
    return {"path": path, "kind": kind, "old_path": None, "added": list(added), "removed": removed, "binary": binary}


CHANGES = [
    change("src/billing.py", range(1, 16)),
    change("src/plain.py", [1, 2]),
    change("src/nocov.py", [1]),
    change("tests/test_billing.py", [1, 2]),
    change("README.md", [1]),
    change("uv.lock", [1]),
    change("logo.png", [], kind="modified", binary=True),
    change("src/old.py", [], kind="deleted", removed=5),
    change("src/comment_only.py", [1, 2], kind="modified", removed=1),
]


def mutant(mutant_id, line, original, mutated, outcome, suite=None, killed_by=(), path="src/billing.py"):
    return {"id": mutant_id, "path": path, "line": line, "end_line": line, "operator": "fixture",
            "original": original, "mutated": mutated, "description": None, "status": outcome, "outcome": outcome,
            "suite": suite, "killed_by": list(killed_by)}


DIGEST = "c" * 64
MUTATIONS = {
    "tool": "fixture", "paths": {"src/billing.py"}, "snapshot_digest": DIGEST,
    "mutants": [
        mutant("M1", 5, "    if amount < limit:", "    if amount <= limit:", "detected", "normal",
               ["tests/test_billing.py::test_limit"]),
        mutant("M2", 6, "        return amount", "        return None", "undetected"),
        mutant("M3", 15, "    return 1", "    return 0", "detected", "sealed", ["acceptance/test_helper.py::test_one"]),
        mutant("M5", 12, "    return limit", "    return 0", "ignored"),
    ],
}


def build(forge, changes=CHANGES, texts=TEXTS, coverage=COVERAGE, mutations=MUTATIONS, source="integration",
          current_digest=DIGEST):
    return forge.review_map.build("a" * 40, changes, texts.get, coverage, mutations, coverage_source=source,
                                  current_digest=current_digest)


def ranges(result, path):
    entry = next(item for item in result["files"] if item["path"] == path)
    return [(item["start"], item["end"], item["status"], item["lines"]) for item in entry["ranges"]]


def test_classifies_proven_weak_unproven(forge):
    result = build(forge)
    assert ranges(result, "src/billing.py") == [
        (1, 5, "proven", 2),      # docstring lines 2-4 are not code; M1 is detected at 5
        (6, 6, "weak", 1),        # M2 survives
        (8, 11, "proven", 4),     # continuation lines inherit line 8; the file was mutated, nothing to mutate here
        (12, 12, "unproven", 1),  # missed; M5 errored, so it does not count
        (14, 15, "proven", 2),    # line 15 was missed by coverage, but the sealed suite killed M3 there
    ]
    assert ranges(result, "src/plain.py") == [(1, 1, "weak", 1), (2, 2, "unproven", 1)]
    assert ranges(result, "src/nocov.py") == [(1, 1, "unproven", 1)]
    billing = next(item for item in result["files"] if item["path"] == "src/billing.py")
    weak, unproven = billing["ranges"][1], billing["ranges"][3]
    assert [survivor["id"] for survivor in weak["survivors"]] == ["M2"]
    assert "surviv" in weak["reason"] and "no green test" in unproven["reason"]
    assert billing["ranges"][0]["tests"] == ["tests/test_billing.py::test_limit"]
    assert billing["ranges"][2]["tests"] == ["tests/test_billing.py::test_total"]
    assert billing["ranges"][4]["tests"] == ["acceptance/test_helper.py::test_one"]
    plain = next(item for item in result["files"] if item["path"] == "src/plain.py")
    assert "never mutation-tested" in plain["ranges"][0]["reason"]
    nocov = next(item for item in result["files"] if item["path"] == "src/nocov.py")
    assert "missing from coverage" in nocov["ranges"][0]["reason"]
    assert result["summary"] == {"score": 61, "proven": 8, "weak": 2, "unproven": 3, "measured": 13,
                                 "survivors": 1}
    assert result["mutation"] == {"source": None, "loaded": True, "tool": "fixture", "detected": 2, "survived": 1,
                                  "stale": 0, "ignored": 1, "matched_files": 1}


def test_unscored_files_keep_their_reason(forge):
    # A symlink or an undecodable file reads as None; Git never called it binary.
    changes = [*CHANGES, change("src/link.py", [1], kind="typechange", removed=3), change("src/latin1.py", [1, 2])]
    unscored = {item["path"]: item["kind"] for item in build(forge, changes=changes)["unscored"]}
    assert unscored == {"tests/test_billing.py": "tests", "README.md": "prose", "uv.lock": "generated",
                        "logo.png": "binary", "src/old.py": "deleted", "src/comment_only.py": "comments",
                        "src/link.py": "non-text", "src/latin1.py": "non-text"}


def test_stale_snapshot_drops_every_mutant(forge):
    stale = {**MUTATIONS, "snapshot_digest": "b" * 64}
    result = build(forge, mutations=stale)
    assert result["mutation"]["stale"] == 4 and result["mutation"]["detected"] == 0
    statuses = {item[2] for item in ranges(result, "src/billing.py")}
    assert statuses == {"weak", "unproven"}  # covered lines cannot be proven without current mutation evidence
    assert build(forge)["summary"]["proven"] == 8


def test_stale_or_ignored_evidence_never_proves_a_line(forge):
    """Only current mutation evidence proves a line; dropped mutants and unbound results leave covered lines weak."""
    texts = {"src/app.py": ["def f(x):", "    return x + 2", "    total = x"]}
    coverage = {"src/app.py": {"executed": {1, 2, 3}, "missing": set(), "contexts": {}}}

    def mapped(item, digest=DIGEST):
        results = {"tool": None, "paths": {"src/app.py"}, "snapshot_digest": digest, "mutants": [item]}
        return build(forge, changes=[change("src/app.py", [2, 3])], texts=texts, coverage=coverage, mutations=results)

    edited = mutant("M1", 2, "    return x + 1", "    return x - 1", "undetected", path="src/app.py")
    assert ranges(mapped(edited), "src/app.py") == [(2, 3, "weak", 2)]  # stale text: the file changed after the run
    errored = mapped(mutant("M1", 2, "    return x + 2", "    return x - 2", "ignored", path="src/app.py"))
    assert ranges(errored, "src/app.py") == [(2, 2, "weak", 1), (3, 3, "proven", 1)]
    assert "stale, errored or skipped" in errored["files"][0]["ranges"][0]["reason"]
    killed = mutant("M1", 2, "    return x + 2", "    return x - 2", "detected", path="src/app.py")
    assert ranges(mapped(killed), "src/app.py") == [(2, 3, "proven", 2)]
    # Without a snapshot, nothing shows line 3 existed when the tool ran: no "nothing to mutate" credit.
    assert ranges(mapped(killed, digest=None), "src/app.py") == [(2, 2, "proven", 1), (3, 3, "weak", 1)]


def test_multi_line_mutant_shows_execution_only_at_its_first_line(forge):
    texts = {"src/app.py": ["def f(x):", "    if x:", "        return 1", "    raise Boom()"]}
    coverage = {"src/app.py": {"executed": {1, 2, 3}, "missing": {4}, "contexts": {}}}
    block = {**mutant("M1", 2, "\n".join(texts["src/app.py"][1:4]), "    pass", "detected", path="src/app.py",
                      killed_by=["t"]), "end_line": 4}
    result = build(forge, changes=[change("src/app.py", [2, 3, 4])], texts=texts, coverage=coverage,
                   mutations={"tool": None, "paths": None, "snapshot_digest": None, "mutants": [block]})
    assert ranges(result, "src/app.py") == [(2, 3, "proven", 2), (4, 4, "unproven", 1)]
    assert [item["tests"] for item in result["files"][0]["ranges"]] == [["t"], []]  # no test ran line 4


def test_comment_detection_follows_block_comments(forge):
    texts = {
        "src/wallet.rs": ["/**", " * Debit the wallet.", " */", "fn debit(balance: &mut i64, amount: i64) {",
                          "    *balance -= amount;", "}"],
        "db/report.sql": ["SELECT", "  *", "FROM orders; -- every row"],
    }
    coverage = {"src/wallet.rs": {"executed": {4, 5}, "missing": set(), "contexts": {}}}
    result = build(forge, changes=[change(path, range(1, len(lines) + 1)) for path, lines in texts.items()],
                   texts=texts, coverage=coverage, mutations=None)
    assert ranges(result, "src/wallet.rs") == [(4, 6, "weak", 3)]
    assert ranges(result, "db/report.sql") == [(1, 3, "unproven", 3)]


def test_files_without_changed_code_keep_an_accurate_kind(forge):
    texts = {"src/auth.py": ["x = 1"], "src/renamed.py": ["x = 1"], "src/pkg/__init__.py": [], "bin/run.py": ["x = 1"],
             ".github/workflows/ci.yml": ["    if: github.ref == 'main' || inputs.force"],
             "pyproject.toml": ['version = "1"'], "templates/page.html": ["<p>{{ total }}</p>"]}
    changes = [change("src/auth.py", [], kind="modified", removed=3), change("src/renamed.py", [], kind="renamed"),
               change("src/pkg/__init__.py", []), change("bin/run.py", [], kind="modified"),
               change(".github/workflows/ci.yml", [1]), change("pyproject.toml", [1]),
               change("templates/page.html", [1])]
    coverage = {"templates/page.html": {"executed": {1}, "missing": set(), "contexts": {}}}
    result = build(forge, changes=changes, texts=texts, coverage=coverage, mutations=None)
    assert {item["path"]: item["kind"] for item in result["unscored"]} == {
        "src/auth.py": "removals", "src/renamed.py": "renamed", "src/pkg/__init__.py": "empty",
        "bin/run.py": "mode", ".github/workflows/ci.yml": "unmeasured", "pyproject.toml": "unmeasured"}
    assert ranges(result, "templates/page.html") == [(1, 1, "weak", 1)]  # a report instruments it
    assert [spot["path"] for spot in result["hotspots"]] == ["templates/page.html"]


def test_coverage_that_matches_no_changed_file_is_flagged(forge):
    result = build(forge, coverage={"elsewhere/app.py": {"executed": {1}, "missing": set(), "contexts": {}}})
    assert result["coverage"]["matched_files"] == 0
    assert "No changed code file appears in the coverage reports" in forge.review_map.render_markdown(result)
    assert build(forge)["coverage"]["matched_files"] == 2
    assert "appears in the coverage reports" not in forge.review_map.render_markdown(build(forge))


def test_crlf_line_endings_do_not_make_mutants_stale(forge):
    texts = {"src/app.py": ["value = compute(a)\r"]}
    result = build(forge, changes=[change("src/app.py", [1])], texts=texts,
                   coverage={"src/app.py": {"executed": {1}, "missing": set(), "contexts": {}}},
                   mutations={"tool": None, "paths": None, "snapshot_digest": None,
                              "mutants": [mutant("M1", 1, "value = compute(a)", "value = None", "detected",
                                                 path="src/app.py")]})
    assert ranges(result, "src/app.py") == [(1, 1, "proven", 1)]


def test_empty_and_no_coverage(forge):
    empty = build(forge, changes=[])
    assert empty["summary"] == {"score": None, "proven": 0, "weak": 0, "unproven": 0, "measured": 0, "survivors": 0}
    assert empty["files"] == [] and empty["hotspots"] == []
    assert "No changed code lines" in forge.review_map.render_markdown(empty)
    prose_only = build(forge, changes=[change("README.md", [1])])
    assert prose_only["summary"]["measured"] == 0
    blind = build(forge, coverage=None, mutations=None, source="none")
    assert blind["summary"]["proven"] == blind["summary"]["weak"] == 0
    assert blind["summary"]["unproven"] == blind["summary"]["measured"] == 13
    assert all("no coverage source" in item["reason"] for entry in blind["files"] for item in entry["ranges"])
    assert "No coverage source" in forge.review_map.render_markdown(blind)


def ranked(forge, changes, texts):
    coverage = {path: {"executed": set(), "missing": set(range(1, len(lines) + 1)), "contexts": {}}
                for path, lines in texts.items()}
    return build(forge, changes=changes, texts=texts, coverage=coverage, mutations=None)["hotspots"]


def test_hotspot_ranking(forge):
    texts = {
        "src/payments/refund.py": ["if refund_amount > 0 and ok:", "    pay(refund_amount)"],
        "src/plain.py": [f"v{i} = {i}" for i in range(5)],
        "migrations/0002_approval.sql": ["ALTER TABLE users ADD COLUMN approved INTEGER;"],
        "src/worker.py": ["holder = threading.Lock()"],
        "src/session/AuthToken.py": ["value = 1"],
        "src/author.py": ["authority = author"],
    }
    hotspots = ranked(forge, [change(path, range(1, len(lines) + 1)) for path, lines in texts.items()], texts)
    summary = [(item["path"], item["score"], item["tags"]) for item in hotspots]
    assert summary == [
        ("src/payments/refund.py", 18.0, ["money"]),   # 2 lines x (1 + if/and) x (1 + 2 x money)
        ("src/plain.py", 5.0, []),
        ("migrations/0002_approval.sql", 3.0, ["migrations"]),
        ("src/session/AuthToken.py", 3.0, ["auth"]),
        ("src/worker.py", 3.0, ["concurrency"]),
        ("src/author.py", 1.0, []),
    ]
    assert hotspots[0]["complexity"] == 3 and hotspots[0]["status"] == "unproven"


def test_weak_ranks_below_equal_unproven(forge):
    texts = {"a.py": ["x = 1", "y = 2"], "b.py": ["z = 3"]}
    coverage = {"a.py": {"executed": {1, 2}, "missing": set(), "contexts": {}},
                "b.py": {"executed": set(), "missing": {1}, "contexts": {}}}
    hotspots = build(forge, changes=[change("a.py", [1, 2]), change("b.py", [1])], texts=texts,
                     coverage=coverage, mutations=None)["hotspots"]
    assert [(item["path"], item["status"], item["score"]) for item in hotspots] == [
        ("b.py", "unproven", 1.0), ("a.py", "weak", 1.0)]


@pytest.mark.parametrize(("path", "line", "tags"), [
    ("src/oauth_client.py", "x = 1", ["auth"]),
    ("src/views.py", "check_password(user, raw)", ["auth"]),
    ("src/billing/invoice.py", "x = 1", ["money"]),
    ("db/migrate/20261203_add.rb", "x = 1", ["migrations"]),
    ("src/jobs.py", "with self._mutex:", ["concurrency"]),
    ("src/pay_lock.py", "x = 1", ["concurrency", "money"]),
    ("src/authors.py", "authoritative = authorship", []),
    ("src/metadata.py", "tokenizer = 1", []),
    ("src/views.py", "def signIn(user):", ["auth"]),
    ("src/views.py", "log_in(user)", ["auth"]),
    ("src/fmt.py", "cryptic = 1", []),
    ("src/evidence_ledger.py", "x = 1", []),
    ("src/report.py", "rows = ledger.read(path)", []),
    ("src/ledger.py", "balance += amount", ["money"]),
])
def test_sensitive_tags_use_whole_tokens(forge, path, line, tags):
    assert forge.review_map.sensitive_tags(path, [line]) == tags


def test_decisions_count_in_any_case(forge):
    spot = ranked(forge, [change("db/query.sql", [1])], {"db/query.sql": ["SELECT CASE WHEN a AND b THEN 1 END"]})[0]
    assert spot["complexity"] == 4  # CASE, WHEN and AND


def test_markdown_json_and_snippet(forge):
    result = build(forge)
    assert json.loads(json.dumps(result)) == result
    text = forge.review_map.render_markdown(result)
    assert "**Proof score: 61%**" in text and "8 proven · 2 weak · 3 unproven of 13 changed code lines" in text
    assert "## Look here first" in text and "### `src/billing.py`" in text
    assert "| 1-5 | proven |" in text and "| 6 | weak |" in text and "| 12 | unproven |" in text
    assert "`tests/test_billing.py::test_limit`" in text
    assert "```diff\n--- src/billing.py:6\n+++ mutant M2\n-        return amount\n+        return None\n```" in text
    assert "## Not scored" in text
    for path in ("tests/test_billing.py", "README.md", "uv.lock", "logo.png", "src/old.py"):
        assert f"`{path}`" in text.split("## Not scored", 1)[1]
    snippet = forge.review_map.pr_snippet(result)
    assert len(snippet.splitlines()) <= 10
    assert "61% proven" in snippet and "1 surviving mutant" in snippet and "`src/billing.py:12`" in snippet


def test_readme_tells_a_saved_real_run(forge):
    """The README tells, and docs7/verification.mdx quotes, a real standard-depth run on examples/first-task (nicodeen
    0.8.3, 2026-12-03), never an invented one: its saved PR summary, which its saved map still renders, the sealed test
    count its saved sealed-run receipt shows, the starter's own test count and the time its launcher measured. That
    the one-line version passes those 25 as well was tried afterwards, hence "would"."""
    saved = ROOT / "tests/fixtures/readme_first_task"
    section = (ROOT / "README.md").read_text(encoding="utf-8").split("\n## How it works\n", 1)[1].split("\n## ", 1)[0]
    told, words = " ".join(section.split()), {4: "Four", 10: "ten"}
    snippet = (saved / "review-map-pr.md").read_text(encoding="utf-8").splitlines()
    review_map = json.loads((saved / "review-map.json").read_text(encoding="utf-8"))
    assert snippet == forge.review_map.pr_snippet(review_map).splitlines()
    quoted = snippet[0].replace("**", "").removesuffix(" Coverage: captured.")
    guide = (ROOT / "docs7/verification.mdx").read_text(encoding="utf-8").splitlines()
    assert [line for line in guide if line.startswith("Proof map:")] == [quoted]
    assert quoted.endswith("0 weak · 0 unproven of 2 changed code lines · 0 surviving mutants.")
    assert "a second changed line. Mistakes planted in either fail a test." in told
    sealed = json.loads((saved / "sealed.json").read_text(encoding="utf-8"))
    ran = re.search(r"^Ran (\d+) tests in ", sealed["stderr_tail"], re.M)
    assert sealed["outcome"] == "passed" and ran and f"It writes {ran.group(1)} more," in told
    tests = (ROOT / "examples/first-task/tests/test_labels.py").read_text(encoding="utf-8")
    starter = len(re.findall(r"^    def test_", tests, re.M))
    assert f"{words[starter]} tests existed." in told
    assert f"One line of code would pass all {starter + int(ran.group(1))}." in told
    launched = json.loads((saved / "launcher-result.json").read_text(encoding="utf-8"))
    assert launched["returncode"] == 0 and f"{words[round(launched['seconds'] / 60)]} minutes," in told


def test_block_opening_lines_take_the_next_measured_line(forge):
    """coverage.py never measures else or finally lines: they run when the block they open runs."""
    texts = {"src/app.py": ["if x:", "    return 1", "else:", "    return 2", "total = (", "    1)",
                            "try:", "    go()", "finally:", "    stop()"]}
    coverage = {"src/app.py": {"executed": {1, 4, 10}, "missing": {2, 5, 8}, "contexts": {}}}
    result = build(forge, changes=[change("src/app.py", range(1, 11))], texts=texts, coverage=coverage, mutations=None)
    assert ranges(result, "src/app.py") == [(1, 1, "weak", 1), (2, 2, "unproven", 1), (3, 4, "weak", 2),
                                            (5, 8, "unproven", 4), (9, 10, "weak", 2)]


def test_described_survivors_render_without_a_diff(forge):
    """Tools such as PIT name the edit without its text; the map must not invent a replacement."""
    texts = {"src/app.py": ["if a < b:", "    run()", "done = True"]}
    described = {**mutant("M1", 1, "if a < b:", None, "undetected", path="src/app.py"),
                 "description": "comparison -> <="}
    result = build(forge, changes=[change("src/app.py", [1, 2, 3])], texts=texts,
                   coverage={"src/app.py": {"executed": {1, 3}, "missing": {2}, "contexts": {}}},
                   mutations={"tool": "pit", "paths": set(), "snapshot_digest": DIGEST, "mutants": [described]})
    assert ranges(result, "src/app.py") == [(1, 1, "weak", 1), (2, 2, "unproven", 1), (3, 3, "weak", 1)]
    # Modified files are mutated on changed lines only, so a line without a mutant is not proven.
    assert result["files"][0]["ranges"][2]["reason"] == "executed; no mutant at these lines"
    text = forge.review_map.render_markdown(result)
    assert "Mutant M1 at `src/app.py:1`: comparison -> <=." in text and "```diff" not in text


def test_markdown_fences_survive_backticks_in_mutants(forge):
    texts = {"src/app.py": ["s = '```'"]}
    mutations = {"tool": None, "paths": None, "snapshot_digest": None,
                 "mutants": [mutant("M1", 1, "s = '```'", "s = ''", "undetected", path="src/app.py")]}
    result = build(forge, changes=[change("src/app.py", [1])], texts=texts,
                   coverage={"src/app.py": {"executed": {1}, "missing": set(), "contexts": {}}}, mutations=mutations)
    text = forge.review_map.render_markdown(result)
    assert "````diff\n--- src/app.py:1\n+++ mutant M1\n-s = '```'\n+s = ''\n````" in text


def covered(*paths, executed=(1,), missing=(), contexts=None):
    return {path: {"executed": set(executed), "missing": set(missing), "contexts": contexts or {}} for path in paths}


def results(*mutants, digest=None, paths=None):
    return {"tool": None, "paths": paths, "snapshot_digest": digest, "mutants": list(mutants)}


def test_unproven_ranges_outrank_weak_ones(forge):
    """A long covered range full of decisions still ranks below a line no test runs."""
    texts = {"src/big.py": [f"v{i} = pay(i) if flag and ready else None" for i in range(40)], "src/edge.py": ["x = 1"]}
    coverage = {**covered("src/big.py", executed=range(1, 41)), **covered("src/edge.py", executed=(), missing=(1,))}
    result = build(forge, changes=[change(path, range(1, len(lines) + 1)) for path, lines in texts.items()],
                   texts=texts, coverage=coverage, mutations=None)
    assert [(spot["path"], spot["status"]) for spot in result["hotspots"]] == [("src/edge.py", "unproven"),
                                                                               ("src/big.py", "weak")]
    assert forge.review_map.pr_snippet(result).splitlines()[2] == "1. `src/edge.py:1` unproven"


PAY = [
    "def pay(amount):",
    "    if amount:",
    "        send(amount)",
    "    else:  # default",                 # no statement of its own: takes line 5
    "        hold(amount)",
    "    note = '''",
    "# refunded",                           # inside the string: part of line 6
    "'''",
    "    return note",
    "    return None",                      # dead: coverage.py reports nothing here
    "def tidy():",
    "    global LIMIT",                     # compiles to nothing
    "    LIMIT: int",                       # compiles to nothing
    "    LIMIT = 1",
    'def one(): """Doc."""; return go()',  # coverage.py skips docstring lines, so no report measures it
]


def test_python_lines_take_the_status_of_the_statement_coverage_py_reports(forge):
    coverage = covered("src/pay.py", executed=(1, 2, 3, 6, 9, 11, 14), missing=(5,),
                       contexts={6: {"tests/test_pay.py::test_note"}})
    result = build(forge, changes=[change("src/pay.py", range(1, 16))], texts={"src/pay.py": PAY}, coverage=coverage,
                   mutations=None)
    assert ranges(result, "src/pay.py") == [(1, 3, "weak", 3), (4, 5, "unproven", 2), (6, 9, "weak", 4),
                                            (10, 10, "unproven", 1), (11, 14, "weak", 2), (15, 15, "unproven", 1)]
    inside = build(forge, changes=[change("src/pay.py", [7, 8])], texts={"src/pay.py": PAY}, coverage=coverage,
                   mutations=None)
    assert ranges(inside, "src/pay.py") == [(7, 8, "weak", 2)]
    assert inside["files"][0]["ranges"][0]["tests"] == ["tests/test_pay.py::test_note"]


def test_python_layout_survives_marks_and_deep_nesting(forge):
    texts = {"src/bom.py": ['﻿"""Doc."""', "x = 1"], "src/deep.py": ["x = " + "1 + " * 100_000 + "1"]}
    result = build(forge, changes=[change("src/bom.py", [1, 2]), change("src/deep.py", [1])], texts=texts,
                   coverage={**covered("src/bom.py", executed=(2,)), **covered("src/deep.py")}, mutations=None)
    assert ranges(result, "src/bom.py") == [(2, 2, "weak", 1)]
    assert ranges(result, "src/deep.py") == [(1, 1, "weak", 1)]


def test_supplied_reports_earn_no_whole_file_credit(forge):
    """A report not tied to the green run may predate the code: only a detected mutant proves a line then."""
    supplied = build(forge, source="supplied")
    assert ranges(supplied, "src/billing.py") == [(1, 1, "weak", 1), (5, 5, "proven", 1), (6, 11, "weak", 5),
                                                  (12, 12, "unproven", 1), (14, 14, "weak", 1), (15, 15, "proven", 1)]
    billing = next(item for item in supplied["files"] if item["path"] == "src/billing.py")
    assert billing["ranges"][4]["reason"] == "executed per a supplied report, which earns no whole-file credit"


def test_names_render_safely(forge):
    """Git allows backticks, pipes and newlines in names; none may break the Markdown or the PR text."""
    path, prose = "src/a`b|c\nd.py", "docs/x\ny.md"
    survivor = mutant("M\n9", 1, "x = 1", "x = 2", "undetected", path=path)
    result = build(forge, changes=[change(path, [1]), change(prose, [1])], texts={path: ["x = 1"], prose: ["a"]},
                   coverage=covered(path, contexts={1: {"t|x\ny"}}), mutations=results(survivor))
    text, snippet = forge.review_map.render_markdown(result), forge.review_map.pr_snippet(result)
    for rendered in (text, snippet):
        assert not any(line.startswith(("d.py", "9", "y.md")) for line in rendered.splitlines()), rendered
    assert "### ``src/a`b|c\\nd.py`` · 1 weak" in text and "| 1 | ``src/a`b\\|c\\nd.py:1`` | weak |" in text
    assert "`t\\|x\\ny`" in text and "+++ mutant M\\n9" in text and "- `docs/x\\ny.md`: prose" in text
    assert "1. ``src/a`b|c\\nd.py:1`` weak" in snippet


def test_a_survivor_spanning_ranges_renders_once(forge):
    block = {**mutant("M1", 1, "a = 1\nb = 2\nc = 3", "pass", "undetected", path="src/app.py"), "end_line": 3}
    result = build(forge, changes=[change("src/app.py", [1, 2, 3])], texts={"src/app.py": ["a = 1", "b = 2", "c = 3"]},
                   coverage=covered("src/app.py", executed=(1, 3), missing=(2,)), mutations=results(block))
    assert ranges(result, "src/app.py") == [(1, 1, "weak", 1), (2, 2, "unproven", 1), (3, 3, "weak", 1)]
    assert forge.review_map.render_markdown(result).count("+++ mutant M1") == 1 and result["summary"]["survivors"] == 1


def test_mutation_counts_cover_changed_lines_only(forge):
    mutants = [mutant("M1", 2, "b = 0", "b = 3", "detected", path="src/app.py"),  # stale, on an unchanged line
               mutant("M2", 2, "b = 2", "b = 3", "ignored", path="src/app.py"),
               mutant("M3", 1, "a = 1", "a = 3", "detected", path="src/app.py")]
    result = build(forge, changes=[change("src/app.py", [1])], texts={"src/app.py": ["a = 1", "b = 2"]},
                   coverage=covered("src/app.py", executed=(1, 2)), mutations=results(*mutants))
    assert {key: result["mutation"][key] for key in ("detected", "survived", "stale", "ignored")} == {
        "detected": 1, "survived": 0, "stale": 0, "ignored": 0}


def test_mutation_results_that_match_no_changed_file_are_flagged(forge):
    elsewhere = build(forge, mutations=results(mutant("M1", 1, "x", "y", "detected", path="lib/other.py")))
    assert elsewhere["mutation"]["matched_files"] == 0
    assert "No changed code file appears in the mutation results" in forge.review_map.render_markdown(elsewhere)
    assert build(forge)["mutation"]["matched_files"] == 1
    assert "mutation results: check" not in forge.review_map.render_markdown(build(forge))


def test_stale_spans_stop_at_the_end_of_the_file(forge):
    """A span claimed far past the end of the file must not cost memory per claimed line."""
    near = mutant("M1", 1, "x = 0", "x = 2", "detected", path="src/app.py")

    def mapped(mutation):
        return build(forge, changes=[change("src/app.py", [1])], texts={"src/app.py": ["x = 1"]},
                     coverage=covered("src/app.py"), mutations=results(mutation))

    mapped(near)  # The first map also imports modules and fills caches, whatever the span.
    tracemalloc.start()
    try:
        result = mapped({**near, "end_line": 300_000})
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert result["mutation"]["stale"] == 1 and ranges(result, "src/app.py") == [(1, 1, "weak", 1)]
    assert peak < 5_000_000


def test_carriage_returns_inside_a_line_still_count(forge):
    killed = mutant("M1", 1, "s = 'north\rsouth'", "s = ''", "detected", path="src/app.py")
    result = build(forge, changes=[change("src/app.py", [1])], texts={"src/app.py": ["s = 'northsouth'"]},
                   coverage=covered("src/app.py"), mutations=results(killed))
    assert result["mutation"]["stale"] == 1 and ranges(result, "src/app.py") == [(1, 1, "weak", 1)]


def test_mutated_files_count_without_a_coverage_report(forge):
    line = "(defn value [x] (inc x))"
    killed = mutant("M1", 1, line, "(defn value [x] (dec x))", "detected", "sealed", ["t"], path="src/value.clj")
    result = build(forge, changes=[change("src/value.clj", [1])], texts={"src/value.clj": [line]}, coverage=None,
                   mutations=results(killed, digest=DIGEST), source="none")
    assert ranges(result, "src/value.clj") == [(1, 1, "proven", 1)] and not result["unscored"]


LCOV ="TN:test_refund\nSF:src/billing.py\nDA:1,1\nDA:2,1\nDA:3,0\nDA:4,1\nend_of_record\n"
# A coverage command that checks its environment and that stale reports are gone, then writes lcov. Its copy in
# .coverage proves coverage.py data files are never read as reports.
COVER = ("import os, pathlib, sys; folder = pathlib.Path(sys.argv[1]); "
         "assert os.environ['NICODEEN_COVERAGE_DIR'] == os.environ['FORGE_COVERAGE_DIR'] == str(folder); "
         "assert os.environ['COVERAGE_FILE'] == str(folder / '.coverage'); "
         "assert not any(folder.iterdir()); (folder / 'lcov.info').write_text(sys.argv[2]); "
         "(folder / '.coverage').write_text(sys.argv[2])")


def make_project(tmp_path, inside=False):
    target = tmp_path / "repo"
    target.mkdir()
    git(target, "init", "-q")
    write(target, "src/billing.py", "def refund(amount):\n    return amount\n")
    git(target, "add", "-A")
    git(target, "commit", "-qm", "base")
    write(target, "src/billing.py", "def refund(amount):\n    if amount < 0:\n        raise ValueError(amount)\n"
                                    "    return amount\n")
    planning = make_plan(target / ".planning" if inside else tmp_path / "plan")
    return planning, target, git(target, "rev-parse", "HEAD").strip()


@pytest.fixture
def project(tmp_path):
    return make_project(tmp_path)


def cli(forge, capsys, *args):
    code = forge.entrypoint.main([str(arg) for arg in args])
    return code, json.loads(capsys.readouterr().out)


def integrate(forge, capsys, project, script="pass", *options):
    planning, target, _ = project
    declare_test_command(planning, sys.executable, "-c", script)
    code, result = cli(forge, capsys, "implement-verify", "--planning-dir", planning, "--target-dir", target,
                       *options, "--", sys.executable, "-c", script)
    assert code == 0, result


def review(forge, capsys, project, *args):
    planning, target, base = project
    return cli(forge, capsys, "review-map", "--planning-dir", planning, "--target-dir", target, "--base", base, *args)


def saved_map(planning):
    return json.loads((planning / "implementation/code_review/review-map.json").read_text())


def test_command_saves_records_and_keeps_receipts_current(forge, capsys, project, tmp_path):
    planning, target, _ = project
    report = tmp_path / "reports/lcov.info"
    integrate(forge, capsys, project, f"import pathlib; report = pathlib.Path({report.as_posix()!r}); "
                                      f"report.parent.mkdir(); report.write_text({LCOV!r})")
    killed = {"id": "M1", "path": "src/billing.py", "line": 2, "operator": "compare", "original": "    if amount < 0:",
              "mutated": "    if amount <= 0:", "status": "killed", "suite": "sealed",
              "killed_by": ["acceptance/test_refund.py::test_negative"]}
    (planning / "implementation/verification/mutation.json").write_text(json.dumps(
        {"version": 1, "kind": "forge-mutation-results", "tool": "fixture", "mutants": [killed]}))
    code, result = review(forge, capsys, project, "--coverage", report)
    assert code == 0, result
    assert result["coverage"] == "integration"
    assert result["summary"] == {"score": 50, "proven": 1, "weak": 0, "unproven": 1, "measured": 2, "survivors": 0}
    folder = planning / "implementation/code_review"
    saved = saved_map(planning)
    assert saved["summary"] == result["summary"] and saved["base"] == project[2]
    assert saved["coverage"]["matched_files"] == 1 and [item["format"] for item in saved["coverage"]["reports"]] == ["lcov"]
    assert saved["coverage"]["reports"][0]["sha256"] == hashlib.sha256(report.read_bytes()).hexdigest()
    assert saved["mutation"]["source"].endswith("mutation.json") and saved["mutation"]["detected"] == 1
    receipt = planning / "implementation/verification/integration.json"
    assert saved["integration"] == {"receipt_sha256": hashlib.sha256(receipt.read_bytes()).hexdigest(),
                                    **{key: json.loads(receipt.read_text())[key]
                                       for key in ("run_id", "started_at", "finished_at")}}
    assert "**Proof score: 50%**" in (folder / "review-map.md").read_text()
    assert len((folder / "review-map-pr.md").read_text().splitlines()) <= 10
    assert forge.verification.integration_report(planning, target)["success"]
    os.utime(report, (0, 0))  # a report from before the capture proves nothing about that run
    assert review(forge, capsys, project, "--coverage", report)[1]["coverage"] == "supplied"
    later = datetime.fromisoformat(saved["integration"]["finished_at"]).timestamp() + 10
    os.utime(report, (later, later))  # nor does one written after it
    assert review(forge, capsys, project, "--coverage", report)[1]["coverage"] == "supplied"


def test_coverage_command_capture(forge, capsys, project):
    planning, target, _ = project
    integrate(forge, capsys, project, "pass", "--allowance-seconds", "600")
    spent = json.loads((planning / "implementation/verification/allowance.json").read_text())["measured_seconds"]
    stale = planning / "implementation/code_review/coverage/old.info"
    stale.parent.mkdir(parents=True)
    stale.write_text(LCOV.replace("DA:3,0", "DA:3,1"))
    code, result = review(forge, capsys, project, "--", sys.executable, "-c", COVER, "{coverage_dir}", LCOV)
    assert code == 0, result
    assert result["coverage"] == "captured" and result["summary"]["unproven"] == 1  # the stale report claimed line 3
    assert result["allowance"]["measured_seconds"] > spent and result["allowance"]["pending_seconds"] == 0
    coverage = saved_map(planning)["coverage"]
    assert coverage["exit_code"] == 0 and coverage["seconds"] >= 0
    assert Path(coverage["command"][3]).parts[-3:] == ("implementation", "code_review", "coverage")
    assert [item["format"] for item in coverage["reports"]] == ["lcov"]
    assert forge.verification.integration_report(planning, target)["success"]
    code, result = review(forge, capsys, project, "--", sys.executable, "-c", "raise SystemExit(1)")
    assert code == 1 and "failed with exit code 1" in result["error"] and result["allowance"]["pending_seconds"] == 0
    code, result = review(forge, capsys, project, "--timeout", "0.5", "--", sys.executable, "-c",
                          "import time; time.sleep(30)")
    assert code == 1 and "timed out after 0.5 seconds" in result["error"], result
    code, result = review(forge, capsys, project, "--timeout", "1", "--", sys.executable, "-c",
                          "import time; time.sleep(30)")
    assert code == 1 and re.search(r"\btimed out after 1 second\b", result["error"]), result
    code, result = review(forge, capsys, project, "--", sys.executable, "-c", "pass")
    assert code == 1 and "wrote no coverage.py JSON, Istanbul JSON or lcov report" in result["error"]
    code, result = review(forge, capsys, project, "--", sys.executable, "-c", "open('stray.py', 'w').write('x = 1')")
    assert code == 1 and "changed source inputs" in result["error"] and "delete or revert" in result["error"]
    (target / "stray.py").unlink()  # removing what the run wrote restores the receipt without another capture
    assert forge.verification.integration_report(planning, target)["success"]


@BOUND_BY_PERMISSIONS
def test_the_map_stops_at_coverage_reports_it_cannot_list(forge, capsys, project):
    """Without the reports in a closed folder, it would call lines that tests ran unproven."""
    integrate(forge, capsys, project)
    code, result = review(forge, capsys, project, "--", sys.executable, "-c", COVER + "; import shutil; "
                          "shutil.copytree(folder, folder / 'worker'); (folder / 'worker').chmod(0)", "{coverage_dir}", LCOV)
    closed = project[0] / "implementation/code_review/coverage/worker"
    closed.chmod(0o755)
    assert code == 1 and f"Permission denied: '{closed}'" in result["error"], result


def test_configured_coverage_command_is_offered_never_run(forge, capsys, project, tmp_path):
    planning, _, _ = project
    ran = tmp_path / "ran"
    configured = [sys.executable, "-c", f"import pathlib; pathlib.Path({str(ran)!r}).touch(); {COVER}",
                  "{coverage_dir}", LCOV]
    index = planning / "sections/index.md"
    index.write_text(index.read_text().replace(
        "END_PROJECT_CONFIG", f"coverage_command: {json.dumps(configured)}\nEND_PROJECT_CONFIG"))
    integrate(forge, capsys, project)
    mutations = tmp_path / "mutation.json"
    mutations.write_text(json.dumps({"version": 1, "kind": "forge-mutation-results", "mutants": []}))
    code, result = review(forge, capsys, project, "--mutations", mutations, "--timeout", "1200")
    assert code == 0 and result["coverage"] == "none" and not ran.exists(), result
    assert "plan text never runs" in result["note"] and saved_map(planning)["coverage"]["source"] == "none"
    suggested = result["next_command"]
    assert suggested[2] == "review-map" and suggested[-len(configured) - 1:] == ["--", *configured]
    assert suggested[suggested.index("--mutations") + 1] == str(mutations)
    assert suggested[suggested.index("--timeout") + 1] == "1200"
    code, result = cli(forge, capsys, *suggested[2:])
    assert code == 0 and result["coverage"] == "captured" and ran.exists(), result
    assert review(forge, capsys, project, "--coverage", planning / "implementation/code_review/coverage/lcov.info")[0] == 0


@pytest.mark.parametrize("link", ["code_review", "code_review/coverage"])
def test_captured_run_never_follows_linked_records(forge, capsys, project, tmp_path, link):
    planning, _, _ = project
    integrate(forge, capsys, project, "pass", "--allowance-seconds", "600")
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "keep.txt").write_text("keep")
    linked = planning / "implementation" / link
    linked.parent.mkdir(parents=True, exist_ok=True)
    try:
        linked.symlink_to(outside, target_is_directory=True)
    except OSError as exc:
        pytest.skip(f"Host cannot create this link: {exc}")
    code, result = review(forge, capsys, project, "--", sys.executable, "-c", COVER, "{coverage_dir}", LCOV)
    assert code == 1 and "Unsafe verification path" in result["error"], result
    assert [path.name for path in outside.iterdir()] == ["keep.txt"]
    assert result["allowance"]["pending_seconds"] == 0


def test_plan_inside_target_stays_out_of_map_and_receipts(forge, capsys, tmp_path):
    project = make_project(tmp_path, inside=True)
    planning, target, _ = project
    folder = planning / "implementation/code_review/coverage"
    integrate(forge, capsys, project, f"import pathlib; folder = pathlib.Path({folder.as_posix()!r}); "
                                      f"folder.mkdir(parents=True); (folder / 'lcov.info').write_text({LCOV!r})")
    code, result = review(forge, capsys, project, "--coverage", folder / "lcov.info")
    assert code == 0 and result["coverage"] == "integration", result
    assert forge.verification.integration_report(planning, target)["success"]
    code, result = review(forge, capsys, project, "--", sys.executable, "-c", COVER, "{coverage_dir}", LCOV)
    assert code == 0 and result["coverage"] == "captured", result
    assert forge.verification.integration_report(planning, target)["success"]
    saved = saved_map(planning)
    assert [entry["path"] for entry in saved["files"]] == ["src/billing.py"] and not saved["unscored"]


def test_command_refusals(forge, capsys, project, tmp_path):
    planning, target, _ = project

    def refused(*args, message, base=None):
        code, result = (cli(forge, capsys, "review-map", "--planning-dir", planning, "--target-dir", target,
                            "--base", base, *args) if base else review(forge, capsys, project, *args))
        assert code == 1 and result["success"] is False and message in result["error"], result

    refused(message="needs a current passing integration receipt: none found; capture integration first")
    declare_test_command(planning, sys.executable, "-c", "raise SystemExit(3)")
    code, _ = cli(forge, capsys, "implement-verify", "--planning-dir", planning, "--target-dir", target,
                  "--", sys.executable, "-c", "raise SystemExit(3)")
    assert code == 1
    refused(message="Verification outcome is failed, not passed")
    integrate(forge, capsys, project)
    refused(base="no-such-ref", message="Unknown base commit")
    refused("--coverage", tmp_path / "lcov.info", "--", "true", message="not both")
    refused("pytest", message="Separate the coverage command with --")
    refused("--", "", message="must be non-empty")
    refused("--allowance-seconds", "60", message="requires a coverage command after --")
    refused("--timeout", "0", "--", "true", message="Coverage timeout must be positive")
    write(target, "src/billing.py", "changed = True\n")
    refused(message="Verification inputs changed")
    index = planning / "sections/index.md"
    index.write_text(index.read_text().replace("END_PROJECT_CONFIG", "coverage_command: pytest --cov\nEND_PROJECT_CONFIG"))
    refused(message="coverage_command must be a JSON array")
    (planning / "status.json").write_text('{"mode": "state-first"}')
    refused(message="state-first")


def test_attestation_summary_binds_current_map(forge, capsys, project):
    planning, target, base = project
    assert forge.review_map.attestation_summary(planning, target) is None
    integrate(forge, capsys, project)
    assert review(forge, capsys, project)[0] == 0
    path = planning / "implementation/code_review/review-map.json"
    raw = path.read_bytes()
    assert forge.review_map.attestation_summary(planning, target) == {
        "version": 1, "kind": "forge-review-map-summary", "sha256": hashlib.sha256(raw).hexdigest(),
        "base": base, "source_digest": json.loads(raw)["source_digest"], "score": 0,
        "lines": {"proven": 0, "weak": 0, "unproven": 2, "measured": 2}, "mutants": {"detected": 0, "survived": 0},
        "coverage": "none",
        "hotspots": [{"path": "src/billing.py", "start": 2, "end": 3, "status": "unproven", "tags": ["money"]}]}
    for change_summary in ({"score": 99}, {"score": 100, "proven": 2, "unproven": 0}):  # the ranges disagree
        tampered = json.loads(raw)
        tampered["summary"].update(change_summary)
        path.write_text(json.dumps(tampered))
        with pytest.raises(ValueError, match="Malformed review map"):
            forge.review_map.attestation_summary(planning, target)
    tampered = json.loads(raw)
    tampered["source_digest"] = "0" * 64  # another source snapshot than the receipt verified
    path.write_text(json.dumps(tampered))
    assert forge.review_map.attestation_summary(planning, target) is None
    path.write_bytes(raw)
    integrate(forge, capsys, project)  # a newer capture of the same sources is another receipt
    assert forge.review_map.attestation_summary(planning, target) is None
    assert review(forge, capsys, project)[0] == 0 and forge.review_map.attestation_summary(planning, target)
    write(target, "src/billing.py", "def refund(amount):\n    return abs(amount)\n")
    assert forge.review_map.attestation_summary(planning, target) is None
    path.write_text("{}")
    with pytest.raises(ValueError, match="Malformed review map"):
        forge.review_map.attestation_summary(planning, target)


def test_reports_count_as_integration_only_when_the_capture_names_them(forge, capsys, project, tmp_path,
                                                                     monkeypatch):
    """Another job may write a report while the suite runs; only one the capture command named is its output."""
    report = tmp_path / "reports/lcov.info"
    monkeypatch.setenv("FORGE_TEST_REPORT", str(report))
    integrate(forge, capsys, project, "import os, pathlib; report = pathlib.Path(os.environ['FORGE_TEST_REPORT']); "
                                      f"report.parent.mkdir(); report.write_text({LCOV!r})")
    code, result = review(forge, capsys, project, "--coverage", report)
    assert code == 0 and result["coverage"] == "supplied", result


def test_capture_commands_may_spell_report_paths_with_backslashes(forge, capsys, project, tmp_path, monkeypatch):
    """Windows commands spell paths with backslashes; the report is still their own."""
    report = tmp_path / "reports/lcov.info"
    monkeypatch.setenv("FORGE_TEST_REPORT", str(report))
    spelled = report.as_posix().replace("/", "\\")
    integrate(forge, capsys, project, f"named = r'{spelled}'; import os, pathlib; "
                                      "report = pathlib.Path(os.environ['FORGE_TEST_REPORT']); "
                                      f"report.parent.mkdir(); report.write_text({LCOV!r})")
    code, result = review(forge, capsys, project, "--coverage", report)
    assert code == 0 and result["coverage"] == "integration", result


def test_attestation_drops_a_map_whose_mutation_results_changed(forge, capsys, project):
    planning, target, _ = project
    integrate(forge, capsys, project)
    mutations = planning / "implementation/verification/mutation.json"
    mutations.write_text(json.dumps({"version": 1, "kind": "forge-mutation-results", "mutants": []}))
    assert review(forge, capsys, project)[0] == 0
    assert saved_map(planning)["mutation"]["sha256"] == hashlib.sha256(mutations.read_bytes()).hexdigest()
    assert forge.review_map.attestation_summary(planning, target)
    mutations.write_text(json.dumps({"version": 1, "kind": "forge-mutation-results", "tool": "rerun", "mutants": []}))
    assert forge.review_map.attestation_summary(planning, target) is None


def test_sources_changed_while_building_fail_the_map(forge, capsys, project, monkeypatch):
    planning, target, _ = project
    integrate(forge, capsys, project)
    original = forge.review_map.build

    def racing(*args, **kwargs):
        result = original(*args, **kwargs)
        write(target, "src/billing.py", "changed = True\n")  # an editor saves while the map is built
        return result

    monkeypatch.setattr(forge.review_map, "build", racing)
    code, result = review(forge, capsys, project)
    assert code == 1 and "changed while the map was built" in result["error"], result
    assert not (planning / "implementation/code_review/review-map.json").exists()


def test_a_failed_save_leaves_no_older_map_to_attest(forge, capsys, project, monkeypatch):
    planning, target, _ = project
    integrate(forge, capsys, project)
    assert review(forge, capsys, project)[0] == 0
    write_json = forge.review_map.storage.write_json

    def failing(path, payload):
        if Path(path).name == "review-map.json":
            raise OSError("disk full")
        write_json(path, payload)

    monkeypatch.setattr(forge.review_map.storage, "write_json", failing)
    code, result = review(forge, capsys, project)
    assert code == 1 and "disk full" in result["error"], result
    assert not (planning / "implementation/code_review/review-map.json").exists()
    assert forge.review_map.attestation_summary(planning, target) is None


def test_summaries_keep_the_top_three_hotspots(forge, capsys, project):
    planning, target, _ = project
    for name in "abcd":
        write(target, f"src/{name}.py", "def go(flag):\n    return flag\n")
    integrate(forge, capsys, project)
    code, result = review(forge, capsys, project)
    saved = saved_map(planning)
    assert code == 0 and len(saved["hotspots"]) == 5
    expected = [{key: spot[key] for key in ("path", "start", "end", "status", "tags")} for spot in saved["hotspots"][:3]]
    assert result["hotspots"] == saved["hotspots"][:3]
    assert forge.review_map.attestation_summary(planning, target)["hotspots"] == expected


def test_review_map_docs_link_and_parse(forge):
    """The Finish step follows the rulings, links resolve, and every documented command parses."""
    docs = ROOT / "skills/implement/references"
    finish = (docs / "finish-review.md").read_text()
    assert finish.index("\n## Rulings\n") < finish.index("\n## Review map\n") and "[review map](review-map.md)" in finish
    for doc in (docs / "review-map.md", docs / "finish-review.md", ROOT / "skills/plan/references/section-format.md"):
        assert broken_links(doc) == [], doc.name
    parser = forge.cli.build_parser()
    text = (docs / "review-map.md").read_text()
    declared = re.search(r"^\s*test_command: (.+)$", text, re.M).group(1)
    environment, argv = forge.verification.declared_command(declared)  # binds, as an integration capture must
    assert [word.split("=")[0] for word in environment] == ["COVERAGE_FILE"] and argv[:3] == ["python", "-m", "pytest"]
    blocks = re.findall(r"```bash\n(.*?)\n\s*```", text, re.S)
    assert len(blocks) == 2
    for block in blocks:
        argv = shlex.split(block.replace("{test command}", "pytest"))
        start = next(index for index, arg in enumerate(argv) if arg.endswith("scripts/zagrosi_skills.py"))
        args = parser.parse_args(argv[start + 1:])
        assert args.planning_dir == "{planning_dir}" and args.target_dir == "{target_dir}", block
