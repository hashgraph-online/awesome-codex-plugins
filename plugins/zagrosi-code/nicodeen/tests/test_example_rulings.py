"""Plan admission needs every example ruling bound: a journey, a clarification and a decision row."""
import json
import sys

import pytest

from forge_test_helpers import ROOT, seed_red
from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan
from test_example_rounds import DECISION_HEADER, FULL, ambiguity, pool, reseal
from test_project_commands import loop
from test_verification_receipts import invoke, record_args, verify_args

TEST = {"check": "test_{slug}", "argv": [sys.executable, "-c", "import sys; print(sys.argv[1])", "{check}"]}
REJECTED = {**FULL, **{key: {"verdict": "reject"} for key in ("EX-01", "EX-02", "EX-03")}}
CHOSEN = {**FULL, "EX-01": "three contacts", "EX-02": {"verdict": "choose", "choice": "C"},
          "EX-03": {"verdict": "choose", "choice": "C"}}


@pytest.fixture
def workspace(tmp_path):
    target = tmp_path / "repo"
    target.mkdir()
    return load_runtime(ROOT / "scripts/zagrosi_skills.py"), make_plan(tmp_path / "plan"), target


def examples(workspace, capsys, command, flag, data):
    path = workspace[1].parent / f"{command}.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return invoke(workspace, capsys, command, "--planning-dir", str(workspace[1]), flag, str(path))


def findings(workspace, capsys):
    code, payload = invoke(workspace, capsys, "traceability", "--planning-dir", str(workspace[1]), "--strict")
    return code, [(item["code"], item["message"]) for item in payload["findings"]]


def codes(found):
    return sorted(code for code, _ in found)


def message(found, code):
    (text,) = [text for name, text in found if name == code]
    return text


def postflight(workspace, capsys):
    return invoke(workspace, capsys, "postflight", "--phase", "plan", "--planning-dir", str(workspace[1]), "--strict")


def answered(workspace, capsys, answers=FULL, data=None):
    assert examples(workspace, capsys, "examples-round", "--candidates", data or pool(test=TEST))[0] == 0
    code, recorded = examples(workspace, capsys, "examples-record", "--answers", answers)
    assert code == 0, recorded
    return recorded


def paste(workspace, clarification, decisions, journeys):
    """Replace the section's example bindings, as the agent does after each record."""
    section = workspace[1] / "sections" / f"{SECTION}.md"
    base = section.read_text(encoding="utf-8").split("\n## Examples\n", 1)[0]
    rows = "".join(f"{row}\n" for row in decisions)
    section.write_text(f"{base}\n## Examples\n{clarification}\n\n{DECISION_HEADER}{rows}\n"
                       f"## Acceptance journeys\n\n```json\n{json.dumps(journeys, indent=1)}\n```\n", encoding="utf-8")


def bind(recorded, **changes):
    parts = {"clarification": recorded["clarifications"]["REQ-001"], "decisions": recorded["decisions"],
             "journeys": recorded["journeys"]}
    return {**parts, **changes}


def test_postflight_flags_unruled_ambiguity(workspace, capsys):
    assert findings(workspace, capsys) == (0, [])
    assert examples(workspace, capsys, "examples-round", "--candidates", pool(test=TEST))[0] == 0
    code, found = findings(workspace, capsys)
    assert code == 1 and codes(found) == ["examples-unanswered"], found
    code, recorded = examples(workspace, capsys, "examples-record", "--answers", REJECTED)
    assert code == 0 and recorded["unruled"] == {"AMB-1": ["EX-01", "EX-02", "EX-03"]}, recorded
    assert recorded["journeys"] == recorded["decisions"] == [] and recorded["clarifications"] == {}
    code, found = findings(workspace, capsys)
    assert code == 1 and codes(found) == ["ambiguity-unruled"], found
    assert message(found, "ambiguity-unruled").startswith("REQ-001 AMB-1 is unruled: EX-01, EX-02, EX-03")
    code, payload = postflight(workspace, capsys)
    assert code == 1 and "traceability" in payload["blocking_gates"], payload

    # The user's own result for the distinguishing input rules it, even when no interpretation fits.
    edited = {**REJECTED, "EX-01": {"verdict": "edit", "expected": "two contacts, merged"},
              "EX-02": {"verdict": "approve"}, "EX-03": {"verdict": "approve"}}
    code, recorded = examples(workspace, capsys, "examples-record", "--answers", edited)
    assert code == 0 and recorded["rulings"]["AMB-1"] == {
        "requirement": "REQ-001", "ruled": True, "survivors": [], "rejected": {"A": "EX-01", "B": "EX-01", "C": "EX-01"}}
    assert "follows the user's own results" in recorded["clarifications"]["REQ-001"]
    assert "ambiguity-unruled" not in codes(findings(workspace, capsys)[1])


def test_unruled_ambiguity_withholds_only_its_own_bindings(workspace, capsys):
    data = pool(test=TEST)
    data["ambiguities"].append(ambiguity(2))
    answers = {f"EX-0{number}": {"verdict": "approve"} for number in range(1, 5)}
    recorded = answered(workspace, capsys, {**answers, "EX-05": {"verdict": "reject"}}, data)
    assert recorded["unruled"] == {"AMB-2": ["EX-05"]}
    assert [row["id"] for row in recorded["journeys"]] == ["ex-01", "ex-02", "ex-03", "ex-04"]
    paste(workspace, **bind(recorded))
    code, found = findings(workspace, capsys)
    assert code == 1 and codes(found) == ["ambiguity-unruled"] and "AMB-2" in found[0][1], found

    code, recorded = examples(workspace, capsys, "examples-record", "--answers",
                              {**answers, "EX-05": {"verdict": "edit", "expected": "maybe"}})
    assert code == 0 and recorded["unruled"] == {}, recorded
    assert recorded["clarifications"]["REQ-001"].endswith(
        "(EX-01, EX-02, EX-03, EX-04); AMB-2 follows the user's own results, not a listed interpretation (EX-05).")
    paste(workspace, **bind(recorded))
    code, payload = postflight(workspace, capsys)
    assert code == 0, payload


def test_bound_examples_run_as_acceptance_journeys(workspace, capsys):
    recorded = answered(workspace, capsys)
    paste(workspace, **bind(recorded))
    code, payload = postflight(workspace, capsys)
    assert code == 0, payload
    receipts = []
    for row in recorded["journeys"]:
        args = verify_args(workspace, "--section", SECTION, "--journey", row["id"], "--", *row["argv"])
        seed_red(workspace[1], SECTION, row["argv"])
        code, captured = invoke(workspace, capsys, *args)
        assert code == 0, captured
        receipts.append(captured["receipt_path"])
    code, done = invoke(workspace, capsys, *record_args(workspace, "--verification-receipt", receipts[0]))
    assert code == 0, done
    assert set(done["record"]["journeys"]) == {"ex-01", "ex-02", "ex-03", "ex-04", "ex-05"}


def changed_expected(recorded):
    rows = [dict(row) for row in recorded["journeys"]]
    rows[0]["expected"] = "three contacts"
    return rows


def tamper_round(planning):
    path = planning / "examples-round.json"
    path.write_text(path.read_text(encoding="utf-8").replace("no contacts", "an empty list"), encoding="utf-8")


def tamper_answers(planning):
    path = planning / "examples-round.json"
    saved = json.loads(path.read_text(encoding="utf-8"))
    saved["answers"]["EX-02"] = {"verdict": "maybe"}
    path.write_text(json.dumps(saved), encoding="utf-8")


@pytest.mark.parametrize("finding, change, tamper", [
    ("example-decision-gap", lambda recorded: bind(recorded, decisions=recorded["decisions"][1:]), None),
    ("example-decision-gap", lambda recorded: bind(recorded, decisions=[
        recorded["decisions"][0].split(" | costly", 1)[0] + " |", *recorded["decisions"][1:]]), None),
    ("example-test-gap", lambda recorded: bind(recorded, journeys=changed_expected(recorded)), None),
    ("example-clarification-gap", lambda recorded: bind(recorded, clarification="Examples were reviewed."), None),
    ("invalid-examples-round", bind, tamper_round),
    ("invalid-examples-round", bind, tamper_answers),
    ("invalid-examples-round", bind,
     lambda planning: reseal(planning / "examples-round.json", lambda round_: round_["examples"][0].pop("outcomes"))),
    ("invalid-examples-round", bind, lambda planning: loop(planning / "examples-round.json")),
])
def test_missing_bindings_block_admission(workspace, capsys, finding, change, tamper):
    recorded = answered(workspace, capsys)
    paste(workspace, **change(recorded))
    if tamper:
        tamper(workspace[1])
    code, found = findings(workspace, capsys)
    assert code == 1 and codes(found) == [finding], found


def test_gate_reads_only_plan_records(workspace, capsys):
    recorded = answered(workspace, capsys)
    clarification = recorded["clarifications"]["REQ-001"]
    paste(workspace, **bind(recorded, clarification="Examples were reviewed."))
    # A generated report or a loose note may repeat the line; only the spec, plan and sections own requirements.
    (workspace[1] / "traceability.md").write_text(
        f"- high: example-clarification-gap - Add under REQ-001: {clarification}\n", encoding="utf-8")
    (workspace[1] / "notes.md").write_text(f"{clarification}\n", encoding="utf-8")
    (workspace[1] / "sections" / "notes.md").write_text(f"{clarification}\n", encoding="utf-8")
    code, found = findings(workspace, capsys)
    assert code == 1 and codes(found) == ["example-clarification-gap"], found


def test_decision_rows_bind_by_requirement_and_decision(workspace, capsys):
    recorded = answered(workspace, capsys)
    unrelated = ["| DEC-009 | REQ-001 | Adopt AMB-1 interpretation A | costly | user | EX-01 answer: approved |",
                 "| DEC-010 | REQ-001 | Note AMB-1 interpretation B | reversible | agent | Kept for history. |"]
    paste(workspace, **bind(recorded, decisions=[*unrelated, *recorded["decisions"][1:]]))
    code, found = findings(workspace, capsys)
    assert code == 1 and codes(found) == ["example-decision-gap"], found
    assert "AMB-1 interpretation B" in found[0][1]
    code, again = examples(workspace, capsys, "examples-record", "--answers", FULL)
    assert code == 0 and [row.split(" | ")[0] for row in again["decisions"]] == ["| DEC-011", "| DEC-003", "| DEC-004"]


def test_changed_answers_flag_stale_bindings(workspace, capsys):
    first = answered(workspace, capsys)
    paste(workspace, **bind(first))
    code, recorded = examples(workspace, capsys, "examples-record", "--answers", CHOSEN)
    assert code == 0 and recorded["rulings"]["AMB-1"]["survivors"] == ["C"], recorded
    code, found = findings(workspace, capsys)
    assert code == 1 and codes(found) == [
        "example-clarification-gap", "example-clarification-stale", "example-decision-gap", "example-decision-stale",
        "example-test-gap", "example-test-gap", "example-test-gap"], found
    assert "AMB-1 means interpretation A" in message(found, "example-clarification-stale")
    assert "DEC-003" in message(found, "example-decision-stale")
    assert "AMB-1 interpretation C" in message(found, "example-decision-stale")

    # Adding the new bindings beside the old ones still leaves the contradicted ones flagged.
    added = [row for row in recorded["decisions"] if row not in first["decisions"]]
    paste(workspace, **bind(recorded, clarification=f"{first['clarifications']['REQ-001']}\n"
                                                    f"{recorded['clarifications']['REQ-001']}",
                            decisions=[*first["decisions"], *added]))
    code, found = findings(workspace, capsys)
    assert code == 1 and codes(found) == ["example-clarification-stale", "example-decision-stale"], found
    paste(workspace, **bind(recorded))
    code, payload = postflight(workspace, capsys)
    assert code == 0, payload


def test_bindings_outside_the_round_are_left_alone(workspace, capsys):
    """Direct questions may rule other ambiguities; the gate judges only this round's own IDs."""
    recorded = answered(workspace, capsys)
    last = recorded["journeys"][-1]
    extra = {**last, "id": "ex-06", "check": "test_ex_06", "argv": [*last["argv"][:-1], "test_ex_06"]}
    other = "| DEC-007 | REQ-001 | Reject AMB-3 interpretation B: Imports run weekly | costly | user | Q2 answer: daily |"
    claims = (f"{recorded['clarifications']['REQ-001']}\n\n"
              "REQ-001 clarified by examples: AMB-3 means interpretation A: Imports run daily (EX-09).")
    paste(workspace, **bind(recorded, clarification=claims, decisions=[*recorded["decisions"], other],
                            journeys=[*recorded["journeys"], extra]))
    assert findings(workspace, capsys) == (0, [])


def test_examples_number_past_existing_journeys(workspace, capsys):
    """The plan's own ex-01 journey keeps its ID; the round's examples and their journeys number past it."""
    existing = {"id": "ex-01", "requirement": "REQ-001", "actor": "label editor", "starting_state": "a padded label",
                "action": "normalize it", "expected": "edges are stripped", "check": "test_trim_edges",
                "argv": [*TEST["argv"][:-1], "test_trim_edges"]}
    paste(workspace, "", [], [existing])
    recorded = answered(workspace, capsys, {f"EX-{int(key[3:]) + 1:02d}": answer for key, answer in FULL.items()})
    assert [row["id"] for row in recorded["journeys"]] == ["ex-02", "ex-03", "ex-04", "ex-05", "ex-06"]
    paste(workspace, **bind(recorded, journeys=[existing, *recorded["journeys"]]))
    assert findings(workspace, capsys) == (0, [])
