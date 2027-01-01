"""Finish review persistence and final implement postflight, through the CLI."""

import json
import signal
import subprocess

import pytest
from forge_test_helpers import load_zagrosi_module
from test_compact_plan import SECTION

from sealed_rule_support import capture_run, cli, make_git, make_plan, postflight, setup_run, write


SOURCE = ".nicodeen/lessons.md"
RECORD = "implementation/code_review/rules.json"
CONFIG = "implementation/zagrosi_implement_config.json"
RULE = "ledger-format"
OTHER = "audit-export"
QUOTE = "publish a balanced ledger"


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


def lesson(rule_id, level, paths):
    return (f"## Policy for {rule_id}\nid: {rule_id}\nlevel: {level}\npaths: {paths}\n"
            "applies_when: changing the named paths\nretire_when: the export is retired\n\n")


def project_files(tmp_path):
    target = tmp_path / "repo"
    write(target, "src/labels.py", "# publish the old report\n")
    write(target, "tests/test_labels.py", "def test_trim_edges():\n    assert True\n")
    return target


@pytest.fixture
def run(forge, capsys, tmp_path):
    target = project_files(tmp_path)
    write(target, SOURCE, lesson(RULE, "MUST", "src/**") + lesson(OTHER, "MUST NOT", "audit/**"))
    make_git(target)
    plan = make_plan(target)
    setup_run(forge, capsys, target, plan)
    write(target, "src/labels.py", f"# {QUOTE}\n")
    return target, plan


def check_finish(forge, capsys, run, verdicts, *args):
    target, plan = run
    verdict_file = write(target.parent, "review-verdicts.json", json.dumps({"verdicts": verdicts}))
    return cli(forge, capsys, "rules", "check", "--stage", "finish", "--planning-dir", plan,
               "--target-dir", target, "--verdicts", verdict_file, *args)


def followed():
    return {"id": RULE, "verdict": "followed", "evidence": QUOTE}


def final_gate(forge, capsys, run, expected_code):
    target, plan = run
    capture_run(forge, capsys, target, plan)
    code, report = postflight(forge, capsys, target, plan)
    assert code == expected_code, report["blocking_gates"]
    assert report["blocking_gates"] == (["rules"] if expected_code else [])
    gates = [gate for gate in report["gates"] if gate["name"] == "rules"]
    assert len(gates) == 1
    gate = gates[0]
    assert gate["required"] is True
    assert gate["success"] is (expected_code == 0)
    return gate["payload"]


# nicodeen-req: REQ-005
def test_finish_records_review_inputs_and_all_governing_ids(forge, capsys, run):
    _, plan = run
    words = "ledger migration"
    code, review = check_finish(forge, capsys, run, [followed()], "--words", words, "--limit", "3")
    assert (code, review["status"]) == (0, "conforming")
    record = json.loads((plan / RECORD).read_text(encoding="utf-8"))
    assert {"version", "stage", "base", "words", "limit", "verdicts", "known", "checked_at"} <= record.keys()
    assert (record["version"], record["stage"], record["limit"]) == (1, "finish", 3)
    assert record["words"] == words
    assert record["verdicts"] == [followed()]
    assert set(record["known"]) == {RULE, OTHER}
    assert record["base"] and record["checked_at"]

    target, _ = run
    capture_run(forge, capsys, target, plan)
    code, report = postflight(forge, capsys, target, plan)
    assert code == 0, report["blocking_gates"]
    names = [gate["name"] for gate in report["gates"]]
    assert names.index("lessons") < names.index("rules")
    gate = report["gates"][names.index("rules")]
    assert gate["required"] and gate["success"]
    assert gate["payload"]["state"] == review["summary"]


# nicodeen-req: REQ-005
def test_first_setup_pins_rules_gate_and_resume_preserves_legacy_absence(forge, capsys, run):
    target, plan = run
    config = json.loads((plan / CONFIG).read_text(encoding="utf-8"))
    assert config.pop("rules_gate") == 1
    write(plan, CONFIG, json.dumps(config))
    setup_run(forge, capsys, target, plan)
    assert "rules_gate" not in json.loads((plan / CONFIG).read_text(encoding="utf-8"))
    assert final_gate(forge, capsys, run, 0)["state"].startswith("pre-gate:")


# nicodeen-req: REQ-005
def test_pinned_rules_gate_adds_no_child_process_to_source_free_postflight(forge, capsys, tmp_path, monkeypatch):
    def measured_postflight(folder, *, legacy=False):
        target = project_files(folder)
        plan = make_plan(target)
        setup_run(forge, capsys, target, plan)
        if legacy:
            config = json.loads((plan / CONFIG).read_text(encoding="utf-8"))
            assert config.pop("rules_gate") == 1
            write(plan, CONFIG, json.dumps(config))
            setup_run(forge, capsys, target, plan)
        capture_run(forge, capsys, target, plan)

        calls = []
        launch = subprocess.Popen

        def observe(*args, **kwargs):
            calls.append(args[0] if args else kwargs.get("args"))
            return launch(*args, **kwargs)

        with monkeypatch.context() as patch:
            patch.setattr(subprocess, "Popen", observe)
            code, report = postflight(forge, capsys, target, plan)
        assert code == 0, report["blocking_gates"]
        return {gate["name"]: gate for gate in report["gates"]}, calls

    legacy_gates, legacy_calls = measured_postflight(tmp_path / "legacy", legacy=True)
    gates, pinned_calls = measured_postflight(tmp_path / "pinned")
    assert {"lint-plan", "lint-plan-artifacts", "lint-sections", "traceability",
            "lint-implementation-readiness", "lint-implementation-state", "integration-verification"} <= gates.keys()
    assert "lessons" not in gates
    assert gates["rules"]["required"] and gates["rules"]["success"]
    assert gates["rules"]["payload"]["state"] == "no rules apply"
    assert len(pinned_calls) <= len(legacy_calls), (pinned_calls, legacy_calls)
    if hasattr(signal, "setitimer"):
        assert len(pinned_calls) <= 2, pinned_calls
    assert (
        "rules_gate" not in json.loads((tmp_path / "legacy" / "planning" / CONFIG).read_text(encoding="utf-8"))
        and legacy_gates["rules"]["payload"]["state"] == "no rules apply"
    )


# nicodeen-req: REQ-005
def test_pinned_run_with_binding_rule_and_no_record_blocks(forge, capsys, run):
    _, plan = run
    assert not (plan / RECORD).exists()
    state = final_gate(forge, capsys, run, 1)["state"]
    code, review = check_finish(forge, capsys, run, [])
    assert (code, review["status"]) == (1, "not_checked")
    assert state == review["summary"]


# nicodeen-req: REQ-005
@pytest.mark.parametrize("level", ["MUST", "SHOULD"])
def test_pinned_run_without_a_matching_binding_rule_needs_no_record(forge, capsys, run, level):
    target, plan = run
    path = "audit/**" if level == "MUST" else "src/**"
    write(target, SOURCE, lesson("export-format", level, path))
    assert not (plan / RECORD).exists()
    assert final_gate(forge, capsys, run, 0)["state"] == "no rules apply"


# nicodeen-req: REQ-005
@pytest.mark.parametrize(("verdicts", "status"), [
    ([], "not_checked"),
    ([{"id": RULE, "verdict": "conflicting", "evidence": "The export needs a different ledger."}], "blocked"),
])
def test_unsuccessful_review_blocks_final_postflight(forge, capsys, run, verdicts, status):
    code, review = check_finish(forge, capsys, run, verdicts)
    assert (code, review["status"]) == (1, status)
    assert final_gate(forge, capsys, run, 1)["state"] == review["summary"]


# nicodeen-req: REQ-005
def test_a_repeat_finish_check_replaces_the_saved_review(forge, capsys, run):
    _, plan = run
    reviews = [
        ([followed()], 0, "conforming"),
        ([{"id": RULE, "verdict": "requires_decision", "evidence": "Exception requested."}], 1, "blocked"),
        ([{"id": RULE, "verdict": "not_applicable", "evidence": "The old ledger has been retired."}], 0, "conforming"),
    ]
    for items, expected_code, status in reviews:
        code, review = check_finish(forge, capsys, run, items)
        assert (code, review["status"]) == (expected_code, status)
        record = json.loads((plan / RECORD).read_text(encoding="utf-8"))
        assert record["verdicts"] == items
        gate = final_gate(forge, capsys, run, expected_code)
        assert gate["state"] == review["summary"]


# nicodeen-req: REQ-005
def test_user_ruling_survives_final_recheck(forge, capsys, run):
    _, plan = run
    path = plan / "sections" / f"{SECTION}.md"
    body = path.read_text(encoding="utf-8")
    decision = (
        "| ID | REQ | Decision | Reversibility | Decided by | Rationale |\n"
        "|---|---|---|---|---|---|\n"
        '| DEC-022 | REQ-001 | Accept ledger-format exception | reversible | user | "Use the earlier format." |\n'
    )
    start = body.index("## Decisions\n") + len("## Decisions\n")
    end = body.index("\n## Risks", start)
    path.write_text(body[:start] + decision + body[end:], encoding="utf-8")
    item = {"id": RULE, "verdict": "requires_decision", "evidence": "Historical ledgers use an earlier format.",
            "ruling": "DEC-022"}
    code, review = check_finish(forge, capsys, run, [item])
    assert (code, review["status"]) == (0, "ruled")
    assert final_gate(forge, capsys, run, 0)["state"] == review["summary"]


# nicodeen-req: REQ-005
@pytest.mark.parametrize("change", ["quoted-line-removed", "known-rule-newly-selected"])
def test_gate_checks_saved_verdicts_against_the_current_change(forge, capsys, run, change):
    target, _ = run
    code, review = check_finish(forge, capsys, run, [followed()])
    assert (code, review["status"]) == (0, "conforming")
    if change == "quoted-line-removed":
        write(target, "src/labels.py", "# publish a replacement report\n")
    else:
        write(target, "audit/export.md", "An additional audit export is now in scope.\n")
    gate = final_gate(forge, capsys, run, 1)
    assert gate["state"] != review["summary"]


# nicodeen-req: REQ-005
@pytest.mark.parametrize("change", ["new-rule", "retired-rule"])
def test_learn_can_add_or_supersede_a_lesson_after_review(forge, capsys, run, change):
    target, _ = run
    code, review = check_finish(forge, capsys, run, [followed()])
    assert (code, review["status"]) == (0, "conforming")
    source = target / SOURCE
    body = source.read_text(encoding="utf-8")
    if change == "new-rule":
        source.write_text(body + lesson("new-ledger-rule", "MUST NOT", "src/**"), encoding="utf-8")
    else:
        source.write_text(body.replace(f"id: {RULE}\n", f"id: {RULE}\nsuperseded_by: {OTHER}\n"), encoding="utf-8")
    state = final_gate(forge, capsys, run, 0)["state"]
    if change == "retired-rule":
        assert state == "no rules apply"
    else:
        assert state == review["summary"]


# nicodeen-req: REQ-005
@pytest.mark.parametrize("contents", ["{", "[]", '{"version": 1, "stage": "finish"}'])
def test_malformed_finish_record_fails_closed(forge, capsys, run, contents):
    _, plan = run
    write(plan, RECORD, contents)
    gate = final_gate(forge, capsys, run, 1)
    assert "rules-bad-record" in json.dumps(gate)


# nicodeen-req: REQ-005
def test_gate_reuses_the_review_limit(forge, capsys, run):
    target, _ = run
    write(target, "audit/export.md", "Export the archive too.\n")
    verdicts = [
        followed(), {"id": OTHER, "verdict": "not_applicable", "evidence": "The archive contains no customer data."},
    ]
    code, review = check_finish(forge, capsys, run, verdicts, "--limit", "1")
    assert (code, review["status"]) == (1, "not_checked")
    assert final_gate(forge, capsys, run, 1)["state"] == review["summary"]


# nicodeen-req: REQ-005
def test_gate_reuses_review_words_for_unscoped_rules(forge, capsys, run):
    target, _ = run
    write(target, "docs/adr/0076.md", "# Avocado ripeness\n\n## Decision\nMeasure ripeness for each avocado.\n")
    code, review = check_finish(forge, capsys, run, [followed()], "--words", "avocado ripeness")
    assert (code, review["status"]) == (1, "not_checked")
    assert final_gate(forge, capsys, run, 1)["state"] == review["summary"]
# nicodeen-sealed: nicodeen-canary-11def36640e37d49554705c2f7f484b9
