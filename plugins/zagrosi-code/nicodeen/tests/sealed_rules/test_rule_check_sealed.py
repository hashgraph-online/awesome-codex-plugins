import json

import pytest
from forge_test_helpers import load_zagrosi_module

from sealed_rule_support import cli, make_git, make_plan, setup_run, write


SOURCE = ".nicodeen/lessons.md"
FILE = "src/ledger.py"
RULE = "ledger-total"
SECTIONS = ("plan", "finish")
RESULT_KEYS = {"id", "level", "source", "verdict", "evidence", "ruling", "ok", "problem"}


@pytest.fixture
def forge():
    return load_zagrosi_module()


@pytest.fixture
def project(tmp_path):
    target = tmp_path / "warehouse"
    write(target, FILE, "# the current shelf count is authoritative\n")
    return target, make_plan(target, scopes=(FILE,))


def lessons(target, *entries):
    text = "".join(
        f"## Observe {rule_id}\nid: {rule_id}\nlevel: {level}\npaths: {scope}\n"
        "applies_when: changing the scoped files\nretire_when: the policy changes\n\n"
        for rule_id, level, scope in entries
    )
    write(target, SOURCE, text)


def verdict(rule_id, kind, evidence, **options):
    return {"id": rule_id, "verdict": kind, "evidence": evidence, **options}


def check(forge, capsys, project, stage, items, *options):
    target, plan = project
    path = write(target.parent, "verdicts.json", json.dumps({"verdicts": items}))
    return cli(forge, capsys, "rules", "check", "--planning-dir", str(plan), "--stage", stage,
               "--target-dir", str(target), "--verdicts", str(path), *options)


def section(plan):
    (path,) = (plan / "sections").glob("section-*.md")
    return path


def append(path, text):
    with path.open("a", encoding="utf-8") as stream:
        stream.write("\n" + text + "\n")


def result_ids(items):
    return {item["id"] if isinstance(item, dict) else item for item in items}


# nicodeen-req: REQ-005
@pytest.mark.parametrize("stage", SECTIONS)
@pytest.mark.parametrize("advisory", [False, True])
def test_absence_of_binding_rules_has_its_own_status(forge, capsys, project, stage, advisory):
    target, _ = project
    if advisory:
        lessons(target, ("ledger-style", "SHOULD", "src/**"))
    code, report = check(forge, capsys, project, stage, [])

    assert (code, report["success"], report["stage"], report["status"]) == (0, True, stage, "no_rules")
    assert report["summary"] == ("no MUST rules apply; 1 advisory" if advisory else "no rules apply")
    assert report["advisory"] == (["ledger-style"] if advisory else [])
    assert report["results"] == report["unchecked"] == report["ignored"] == report["problems"] == []
    assert isinstance(report["warnings"], list)


# nicodeen-req: REQ-005
@pytest.mark.parametrize("stage", SECTIONS)
def test_every_binding_rule_needs_a_verdict(forge, capsys, project, stage):
    target, _ = project
    lessons(target, (RULE, "MUST", "src/**"), ("no-overdraft", "MUST NOT", "src/**"),
            ("ledger-style", "SHOULD NOT", "src/**"), ("parcel-tax", "MUST", "shipping/**"))
    reason = "This shipment carries only empty crates."
    items = [verdict("no-overdraft", "not_applicable", reason),
             verdict("parcel-tax", "not_applicable", "No parcel tax is due.")]
    code, report = check(forge, capsys, project, stage, items)

    assert (code, report["success"], report["status"]) == (1, False, "not_checked")
    assert report["advisory"] == ["ledger-style"]
    assert result_ids(report["ignored"]) == {"parcel-tax"}
    results = {item["id"]: item for item in report["results"]}
    assert len(report["results"]) == len(results) == 2
    assert results.keys() == {RULE, "no-overdraft"}
    assert all(RESULT_KEYS <= item.keys() for item in results.values())
    assert (results[RULE]["verdict"], results[RULE]["level"], results[RULE]["source"]) == (None, "MUST", SOURCE)
    assert (results["no-overdraft"]["verdict"], results["no-overdraft"]["level"],
            results["no-overdraft"]["ok"], results["no-overdraft"]["evidence"]) == (
                "not_applicable", "MUST NOT", True, reason)


# nicodeen-req: REQ-005
@pytest.mark.parametrize("stage", SECTIONS)
def test_checked_rule_cannot_hide_binding_rule_past_the_cap(forge, capsys, project, stage):
    target, _ = project
    lessons(target, (RULE, "MUST", "src/**"), ("no-overdraft", "MUST NOT", "src/**"))
    code, report = check(forge, capsys, project, stage,
                         [verdict("no-overdraft", "not_applicable", "There is no credit facility.")],
                         "--limit", "1")
    assert (code, report["success"], report["status"]) == (1, False, "not_checked")
    assert result_ids(report["unchecked"]) == {RULE}
    assert [(r["id"], r["ok"]) for r in report["results"]] == [("no-overdraft", True)]


# nicodeen-req: REQ-005
@pytest.mark.parametrize("origin", ["section", "index"])
def test_plan_quote_can_be_a_substring_with_collapsed_whitespace_and_writes_nothing(
        forge, capsys, project, origin):
    target, plan = project
    lessons(target, (RULE, "MUST", "src/**"))
    path = section(plan) if origin == "section" else plan / "sections/index.md"
    append(path, "Count the amber    crates\t twice before dispatch.")
    before = {p.relative_to(plan): p.read_bytes() for p in plan.rglob("*") if p.is_file()}

    code, report = check(forge, capsys, project, "plan", [verdict(RULE, "followed", "amber\tcrates  twice")])

    assert (code, report["success"], report["status"]) == (0, True, "conforming")
    assert report["problems"] == []
    assert [(r["id"], r["verdict"], r["ok"]) for r in report["results"]] == [(RULE, "followed", True)]
    assert {p.relative_to(plan): p.read_bytes() for p in plan.rglob("*") if p.is_file()} == before


# nicodeen-req: REQ-005
@pytest.mark.parametrize(("stage", "kind", "evidence", "status"), [
    ("plan", "followed", "silver cranes", "blocked"),
    ("plan", "followed", "amber crates", "blocked"),
    ("plan", "followed", "outside the plan", "blocked"),
    ("plan", "followed", "current shelf count", "blocked"),
    ("plan", "followed", "1234567", "blocked"),
    ("plan", "followed", "12345678", "conforming"),
    ("finish", "followed", "current shelf count", "conforming"),
    ("finish", "followed", "silver cranes", "blocked"),
    ("finish", "followed", "12345678", "blocked"),
    ("plan", "not_applicable", "reason?", "blocked"),
    ("finish", "not_applicable", "reason?", "blocked"),
    ("plan", "not_applicable", "no stock", "conforming"),
    ("finish", "not_applicable", "no stock", "conforming"),
])
def test_quotes_and_reasons_have_different_evidence_requirements(forge, capsys, project, stage, kind, evidence, status):
    target, plan = project
    lessons(target, (RULE, "MUST", "src/**"))
    append(section(plan), "An amber\ncrates policy allows 12345678.")
    append(plan / "spec.md", "This policy is outside the plan sections.")
    code, report = check(forge, capsys, project, stage, [verdict(RULE, kind, evidence)])
    ok = status == "conforming"
    assert (code, report["success"], report["status"]) == (0 if ok else 1, ok, status)
    (result,) = report["results"]
    assert (result["id"], result["verdict"], result["ok"]) == (RULE, kind, ok)
    if not ok:
        assert result["problem"] and report["problems"]


# nicodeen-req: REQ-005
@pytest.mark.parametrize(("evidence", "status"), [
    ("record the original shelf count", "conforming"),
    ("record the revised shelf count", "conforming"),
    ("record the unchanged bin count", "blocked"),
    ("invented transfer count", "blocked"),
    ("shelf count include new crates", "blocked"),
])
def test_finish_uses_changed_lines_from_the_setup_baseline(forge, capsys, tmp_path, evidence, status):
    target = tmp_path / "warehouse"
    write(target, FILE, "# record the original shelf count\n# record the unchanged bin count\n")
    lessons(target, (RULE, "MUST", "src/**"))
    make_git(target)
    plan = make_plan(target, scopes=(FILE,))
    setup_run(forge, capsys, target, plan)
    write(target, FILE, '"""record the revised shelf count\ninclude new crates"""\n# record the unchanged bin count\n')
    code, report = check(forge, capsys, (target, plan), "finish", [verdict(RULE, "followed", evidence)])
    ok = status == "conforming"
    assert (code, report["success"], report["status"]) == (0 if ok else 1, ok, status)
    assert [(r["id"], r["ok"]) for r in report["results"]] == [(RULE, ok)]


# nicodeen-req: REQ-005
@pytest.mark.parametrize("stage", SECTIONS)
@pytest.mark.parametrize("kind", ["conflicting", "requires_decision"])
def test_user_ruling_must_resolve_the_named_rule(forge, capsys, project, stage, kind):
    target, plan = project
    lessons(target, (RULE, "MUST NOT", "src/**"))
    decisions = (
        "| ID | REQ | Decision | Reversibility | Decided by | Rationale |\n"
        "|---|---|---|---|---|---|\n"
        '| DEC-041 | REQ-001 | Allow ledger-total | reversible | default | "Allow this migration." |\n'
        "| DEC-042 | REQ-001 | Allow ledger-total | reversible | user | Approval was inferred. |\n"
        '| DEC-043 | REQ-001 | Allow another-rule | reversible | user | "Allow the migration." |\n'
        '| DEC-044 | REQ-001 | Allow ledger-total | reversible | user | "Allow this migration." |\n'
        '| DEC-045 | REQ-001 | Allow the migration | reversible | user | "Exempt ledger-total here." |\n'
    )
    path = section(plan)
    contents = path.read_text(encoding="utf-8")
    heading = "## Decisions\n"
    assert heading in contents
    path.write_text(contents.replace(heading, heading + decisions + "\n", 1), encoding="utf-8")

    for ruling, expected in [(None, "blocked"), ("DEC-040", "blocked"), ("DEC-041", "blocked"),
                             ("DEC-042", "blocked"), ("DEC-043", "blocked"), ("DEC-044", "ruled"),
                             ("DEC-045", "ruled")]:
        item = verdict(RULE, kind, "The migration imports a historical balance.")
        if ruling:
            item["ruling"] = ruling
        code, report = check(forge, capsys, project, stage, [item])
        ok = expected == "ruled"
        assert (code, report["success"], report["status"]) == (0 if ok else 1, ok, expected), ruling
        (result,) = report["results"]
        assert (result["id"], result["verdict"], result["ok"]) == (RULE, kind, ok), ruling
        if ok:
            assert result["ruling"] == ruling


# nicodeen-req: REQ-005
@pytest.mark.parametrize("stage", SECTIONS)
def test_invalid_verdict_takes_precedence_over_a_missing_one(forge, capsys, project, stage):
    target, _ = project
    lessons(target, (RULE, "MUST", "src/**"), ("no-overdraft", "MUST NOT", "src/**"))
    code, report = check(forge, capsys, project, stage, [verdict(RULE, "requires_decision", "Approval pending.")])
    assert (code, report["success"], report["status"]) == (1, False, "blocked")
    assert {entry["id"]: entry["verdict"] for entry in report["results"]} == {
        RULE: "requires_decision", "no-overdraft": None}


VALID = verdict(RULE, "not_applicable", "This aisle is empty.")


# nicodeen-req: REQ-005
@pytest.mark.parametrize(("document", "error"), [
    ([], "rules-bad-verdicts"),
    ({}, "rules-bad-verdicts"),
    ({"verdicts": {}}, "rules-bad-verdicts"),
    ({"verdicts": [], "claimed": True}, "rules-bad-verdicts"),
    ({"verdicts": ["ledger-total"]}, "rules-bad-verdicts"),
    ({"verdicts": [{**VALID, "claim": "confirmed"}]}, "rules-bad-verdicts"),
    ({"verdicts": [{"id": RULE, "verdict": "not_applicable"}]}, "rules-bad-verdicts"),
    ({"verdicts": [{**VALID, "evidence": 13}]}, "rules-bad-verdicts"),
    ({"verdicts": [{**VALID, "ruling": None}]}, "rules-bad-verdicts"),
    ({"verdicts": [{**VALID, "verdict": "approved"}]}, "rules-bad-verdicts"),
    ({"verdicts": [VALID, VALID]}, "rules-bad-verdicts"),
    ({"verdicts": [{**VALID, "id": "missing-rule"}]}, "rules-unknown-rule"),
])
def test_refuses_invalid_verdict_document(forge, capsys, project, document, error):
    target, plan = project
    lessons(target, (RULE, "MUST", "src/**"))
    path = write(target.parent, "invalid.json", json.dumps(document))
    code, report = cli(forge, capsys, "rules", "check", "--stage", "plan", "--planning-dir", str(plan),
                       "--target-dir", str(target), "--verdicts", str(path))
    assert (code, report["success"], report["error_code"]) == (1, False, error)


# nicodeen-req: REQ-005
@pytest.mark.parametrize("format_case", ["invalid-json", "invalid-utf8", "exactly-1-mib", "over-1-mib"])
def test_verdict_file_encoding_and_byte_limit(forge, capsys, project, format_case):
    target, plan = project
    lessons(target, (RULE, "MUST", "src/**"))
    path = target.parent / "review.json"
    data = json.dumps({"verdicts": [VALID]}).encode("utf-8")
    if format_case == "invalid-json":
        data = data[:-1]
    elif format_case == "invalid-utf8":
        data = data.replace(b"aisle", b"ais\xffle")
    else:
        data = data.ljust(1024 * 1024 + int(format_case == "over-1-mib"), b" ")
    path.write_bytes(data)
    code, report = cli(forge, capsys, "rules", "check", "--stage", "finish", "--planning-dir", str(plan),
                       "--target-dir", str(target), "--verdicts", str(path))
    if format_case == "exactly-1-mib":
        assert (code, report["success"], report["status"]) == (0, True, "conforming")
    else:
        assert (code, report["success"], report["error_code"]) == (1, False, "rules-bad-verdicts")
# nicodeen-sealed: nicodeen-canary-11def36640e37d49554705c2f7f484b9
