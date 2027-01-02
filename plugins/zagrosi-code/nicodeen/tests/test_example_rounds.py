"""Decide by examples: disagreement search, one capped round, host shapes and answer bindings."""
import hashlib
from itertools import combinations
import json
from pathlib import Path

import pytest

from forge_test_helpers import load_zagrosi_module
from test_compact_plan import invoke, make_plan
from test_project_commands import BOUND_BY_PERMISSIONS, saved_files, unreadable
from test_team_git import git
from test_team_plan_workflows import authoring_plan, inventory
from test_team_workflows import call

INTERPRETATIONS = {"A": "Emails match ignoring case", "B": "Emails match after dropping dots and plus tags",
                   "C": "Emails match byte for byte"}


def candidate(kind, given, a, b, c, when="dedupe runs"):
    return {"kind": kind, "given": given, "when": when, "outcomes": {"A": a, "B": b, "C": c}}


def pool(**updates):
    return {
        "test": {"check": "tests/test_contacts.py::test_{slug}", "argv": ["python", "-m", "pytest", "{check}"]},
        "actor": "contact importer",
        "waive": {"concurrency": "Deduplication is a pure function over one list."},
        "ambiguities": [{
            "id": "AMB-1", "requirement": "REQ-001", "question": "Which contacts count as duplicates?",
            "interpretations": dict(INTERPRETATIONS), "recommended": "A",
            "reason": "The importer already lowercases emails.",
            "candidates": [
                candidate("ordinary", "ann@x.com twice", "one contact", "one contact", "One contact."),
                candidate("ordinary", "A@x.com and a@x.com", "one contact", "one contact", "two contacts"),
                candidate("ordinary", "a.b@x.com and ab@x.com", "two contacts", "one contact", "two contacts"),
                candidate("empty", "no contacts", "no contacts", "no contacts", "no contacts"),
                candidate("boundary", "a single contact", "one contact", "one contact", "one contact"),
                candidate("error", "a contact without an email", "error: missing email", "error: missing email",
                          "error: missing email"),
                candidate("ordinary", "A@x.com, a@x.com and a.@x.com", "two contacts", "one contact", "three contacts"),
                candidate("ordinary", "A+news@x.com and a@x.com", "two contacts", "one contact", "two contacts"),
                candidate("boundary", "254-character emails differing in case", "one contact", "one contact",
                          "two contacts"),
            ],
        }],
        **updates,
    }


def start(forge, capsys, planning, data):
    path = planning.parent / "candidates.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return invoke(forge, capsys, "examples-round", "--planning-dir", str(planning), "--candidates", str(path))


def record(forge, capsys, planning, answers):
    path = planning.parent / "answers.json"
    path.write_text(json.dumps(answers), encoding="utf-8")
    return invoke(forge, capsys, "examples-record", "--planning-dir", str(planning), "--answers", str(path))


def show(forge, capsys, planning):
    return invoke(forge, capsys, "examples-round", "--planning-dir", str(planning), "--show")


def saved_round(planning):
    return json.loads((planning / "examples-round.json").read_text(encoding="utf-8"))


def fold(text):
    return " ".join(text.casefold().split()).rstrip(". ")


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


@pytest.fixture
def planning(tmp_path):
    return make_plan(tmp_path / "plan")


def test_search_separates_every_interpretation_pair(forge, capsys, planning):
    code, payload = start(forge, capsys, planning, pool())
    assert code == 0, payload
    examples = saved_round(planning)["round"]["examples"]
    assert 5 <= len(examples) <= 12 and [item["id"] for item in examples] == [f"EX-0{n}" for n in range(1, 6)]
    for pair in combinations("ABC", 2):
        assert any(fold(item["outcomes"][pair[0]]) != fold(item["outcomes"][pair[1]]) for item in examples), pair
    # One three-way split covers every pair; a separating boundary case beats a non-separating one.
    assert [item["given"] for item in examples] == [
        "A@x.com, a@x.com and a.@x.com", "254-character emails differing in case", "A@x.com and a@x.com",
        "no contacts", "a contact without an email"]
    assert {"empty", "boundary", "error"} <= {item["kind"] for item in examples}
    # Wording alone never counts as disagreement, so the agreeing candidate is never shown.
    assert "ann@x.com twice" not in {item["given"] for item in examples}
    assert all(item["recommended"] == item["outcomes"]["A"] for item in examples)
    assert payload["examples"] == 5


def test_indistinguishable_interpretations_are_refused(forge, capsys, planning):
    data = pool()
    for item in data["ambiguities"][0]["candidates"]:
        item["outcomes"]["B"] = item["outcomes"]["A"]
    code, payload = start(forge, capsys, planning, data)
    assert code == 1 and payload["error_code"] == "indistinguishable-interpretations", payload
    assert "A and B" in payload["error"] and "case, spacing or a final period" in payload["error"]
    assert not (planning / "examples-round.json").exists()


def ambiguity(number):
    return {"id": f"AMB-{number}", "requirement": "REQ-001", "question": f"Question {number}?",
            "interpretations": {"A": "First", "B": "Second"}, "recommended": "A", "reason": "Simplest.",
            "candidates": [{"kind": "ordinary", "given": f"state {number}", "when": "it runs",
                            "outcomes": {"A": "yes", "B": "no"}}]}


EDGES = [candidate(kind, kind, "same", "same", "same") for kind in ("empty", "boundary", "error")]


def crowded(count):
    """One splitting example per ambiguity plus three edge cases: count + 3 examples."""
    data = pool(ambiguities=[ambiguity(number) for number in range(1, count + 1)])
    data["ambiguities"][0]["candidates"] += [{**item, "outcomes": {"A": "same", "B": "same"}} for item in EDGES]
    return data


def test_too_few_examples_counts_in_the_singular(forge, capsys, planning):
    waived = {kind: "Covered elsewhere." for kind in forge.example_rounds.EDGE_KINDS}
    code, payload = start(forge, capsys, planning, pool(ambiguities=[ambiguity(1)], waive=waived))
    assert code == 1 and payload["error_code"] == "too-few-examples", payload
    assert payload["error"].startswith("The candidates yield 1 example; a round needs 5."), payload


def test_round_is_capped_and_single(forge, capsys, planning):
    code, payload = start(forge, capsys, planning, crowded(10))
    assert code == 1 and payload["error_code"] == "round-over-cap" and "needs 13 examples" in payload["error"], payload

    sparse = pool()
    sparse["ambiguities"][0]["candidates"] = [sparse["ambiguities"][0]["candidates"][6], *EDGES]
    code, payload = start(forge, capsys, planning, sparse)
    assert code == 1 and payload["error_code"] == "too-few-examples", payload

    code, payload = start(forge, capsys, planning, pool(waive={}))
    assert code == 1 and payload["error_code"] == "missing-edge-case" and "concurrency" in payload["error"]
    assert not (planning / "examples-round.json").exists()

    code, payload = start(forge, capsys, planning, crowded(9))
    assert code == 0 and payload["examples"] == 12 and len(payload["pages"]) == 3, payload
    examples = saved_round(planning)["round"]["examples"]
    assert [item["ambiguity"] for item in examples] == ["AMB-1"] * 4 + [f"AMB-{number}" for number in range(2, 10)]
    saved = (planning / "examples-round.json").read_bytes()
    code, payload = start(forge, capsys, planning, pool())
    assert code == 1 and payload["error_code"] == "examples-round-exists" and "--show" in payload["error"], payload
    assert (planning / "examples-round.json").read_bytes() == saved


def test_cap_drops_picks_that_later_examples_cover(forge, capsys, planning):
    """A three-way split picked first is redundant once two edge cases separate every pair."""
    first = {**pool()["ambiguities"][0], "candidates": [
        candidate("ordinary", "three addresses", "one contact", "two contacts", "three contacts"),
        candidate("empty", "an empty email", "error: empty email", "skipped", "skipped"),
        candidate("boundary", "a 254-character email", "kept", "kept", "rejected"),
        candidate("error", "a broken file", "error: unreadable", "error: unreadable", "error: unreadable"),
        candidate("concurrency", "two imports at once", "one import waits", "one import waits", "one import waits")]}
    data = pool(waive={}, ambiguities=[first, *(ambiguity(number) for number in range(2, 10))])
    code, payload = start(forge, capsys, planning, data)
    assert code == 0 and payload["examples"] == 12, payload
    shown = [item["given"] for item in saved_round(planning)["round"]["examples"]]
    assert "three addresses" not in shown and shown[:2] == ["an empty email", "a 254-character email"]


def test_cap_searches_selections_the_greedy_passes_over(forge, capsys, planning):
    """A fitting round can need a pick the greedy passes over.

    The greedy takes the three-way split, then edge cases that all separate the same pairs: 13. The
    boundary case that separates A and B instead makes the split redundant, so 12 examples fit.
    """
    first = {**pool()["ambiguities"][0], "candidates": [
        candidate("ordinary", "three addresses", "one contact", "two contacts", "three contacts"),
        candidate("empty", "an empty email", "skipped", "skipped", "error: empty email"),
        candidate("boundary", "a 254-character email", "kept", "kept", "rejected"),
        candidate("error", "a broken file", "error: unreadable", "error: unreadable", "skipped"),
        candidate("concurrency", "two imports at once", "one import waits", "one import waits", "both run"),
        candidate("boundary", "a 255-character email", "rejected", "kept", "kept")]}
    data = pool(waive={}, ambiguities=[first, *(ambiguity(number) for number in range(2, 10))])
    code, payload = start(forge, capsys, planning, data)
    assert code == 0 and payload["examples"] == 12, payload
    shown = [item["given"] for item in saved_round(planning)["round"]["examples"]]
    assert shown == ["an empty email", "a broken file", "two imports at once", "a 255-character email",
                     *(f"state {number}" for number in range(2, 10))]


def only_one(data):
    item = data["ambiguities"][0]
    item["interpretations"] = {"A": INTERPRETATIONS["A"]}
    for row in item["candidates"]:
        row["outcomes"] = {"A": row["outcomes"]["A"]}


def four(data):
    item = data["ambiguities"][0]
    item["interpretations"]["D"] = "Emails match by domain"
    for row in item["candidates"]:
        row["outcomes"]["D"] = "one contact"


@pytest.mark.parametrize("change", [
    only_one, four,
    lambda data: data["ambiguities"][0].update(requirement="REQ-404"),
    lambda data: data["ambiguities"][0].update(recommended="Z"),
    lambda data: data["ambiguities"][0].update(reason=""),
    lambda data: data["ambiguities"][0].update(id="AMB-01"),
    lambda data: data["ambiguities"][0]["candidates"][1].update(given="a | b"),
    lambda data: data["ambiguities"][0]["candidates"][1].update(when="dedupe\nruns"),
    lambda data: data["ambiguities"][0]["candidates"][1].update(given="A@x.com\u2028a@x.com"),
    lambda data: data["ambiguities"][0]["candidates"][1].update(given="A@x.com <!-- and a@x.com"),
    lambda data: data["ambiguities"][0]["candidates"][1]["outcomes"].update(C="Other"),
    lambda data: data["ambiguities"][0]["candidates"][1]["outcomes"].update(C="None of these."),
    lambda data: data["ambiguities"][0]["candidates"][1]["outcomes"].update(C="two contacts (Recommended)"),
    lambda data: data["ambiguities"][0]["candidates"][6]["outcomes"].update(C="TBD"),
    lambda data: data["ambiguities"][0]["candidates"][1]["outcomes"].update(C="two contacts " + "x" * 70),
    lambda data: data["ambiguities"][0]["candidates"][1].update(kind="weird"),
    lambda data: data["ambiguities"][0]["candidates"][1]["outcomes"].pop("C"),
    lambda data: data["test"].update(check="tests/test_contacts.py::test_examples"),
    lambda data: data["test"].update(argv=["python", "-m", "pytest", "tests/{check}"]),
    lambda data: data.update(waive={"latency": "Not an edge kind."}),
    lambda data: data.update(extra=True),
])
def test_invalid_candidates_are_refused(forge, capsys, planning, change):
    data = pool()
    change(data)
    code, payload = start(forge, capsys, planning, data)
    assert code == 1 and payload["error_code"] == "invalid-candidates", payload
    assert not (planning / "examples-round.json").exists()


def reseal(path, change):
    """Edit a saved round and recompute its digest, as a careless repair would."""
    saved = json.loads(path.read_text(encoding="utf-8"))
    change(saved["round"])
    canonical = json.dumps(saved["round"], sort_keys=True, separators=(",", ":"))
    saved["digest"] = hashlib.sha256(canonical.encode()).hexdigest()
    path.write_text(json.dumps(saved), encoding="utf-8")


@pytest.mark.parametrize("change", [
    lambda round_: round_["examples"][0].pop("outcomes"),
    lambda round_: round_["examples"][1].update(id="EX-01"),
])
def test_saved_round_needs_its_shape(forge, capsys, planning, change):
    """A recomputed digest proves nothing about the shape: a malformed round is refused, never trusted."""
    assert start(forge, capsys, planning, pool())[0] == 0
    reseal(planning / "examples-round.json", change)
    for code, payload in (show(forge, capsys, planning), record(forge, capsys, planning, FULL)):
        assert code == 1 and payload["error_code"] == "invalid-examples-round", payload


def test_round_renders_for_both_hosts(forge, capsys, planning):
    code, payload = start(forge, capsys, planning, pool())
    assert code == 0, payload
    questions = [question for page in payload["pages"] for question in page["questions"]]
    assert all(len(page["questions"]) <= 4 for page in payload["pages"]) and len(payload["pages"]) == 2
    assert [question["header"] for question in questions] == [f"EX-0{n}" for n in range(1, 6)]
    examples = {item["id"]: item for item in saved_round(planning)["round"]["examples"]}
    for question in questions:
        assert set(question) == {"question", "header", "options", "multiSelect"} and not question["multiSelect"]
        assert question["question"].endswith("?") and len(question["header"]) <= 12
        labels = [option["label"] for option in question["options"]]
        assert 2 <= len(labels) <= 4 and len(set(labels)) == len(labels)
        assert all(set(option) == {"label", "description"} for option in question["options"])
        example = examples[question["header"]]
        assert labels[0] == f"{example['recommended']} (Recommended)"
        assert payload["answer_map"][question["header"]][labels[0]] == {"verdict": "approve"}
        assert set(payload["answer_map"][question["header"]]) == set(labels)
    three_way = payload["answer_map"]["EX-01"]
    assert three_way["one contact"] == {"verdict": "choose", "choice": "B"}
    assert three_way["three contacts"] == {"verdict": "choose", "choice": "C"}
    assert three_way["None of these"] == {"verdict": "reject"}
    assert payload["answer_map"]["EX-04"] == {"no contacts (Recommended)": {"verdict": "approve"},
                                              "Not this": {"verdict": "reject"}}

    checklist = payload["content"]
    assert checklist.count("\n- [x] EX-") == 5
    assert "- [x] EX-01" in checklist and "→ two contacts" in checklist and "C: three contacts" in checklist
    assert "AMB-1" in checklist and "REQ-001" in checklist
    assert "\n\nWhy recommended: The importer already lowercases emails.\n\n" in checklist


def test_show_repeats_the_saved_round(forge, capsys, planning):
    code, payload = show(forge, capsys, planning)
    assert code == 1 and payload["error_code"] == "no-examples-round", payload
    code, first = start(forge, capsys, planning, pool())
    assert code == 0, first
    saved = (planning / "examples-round.json").read_bytes()
    code, again = show(forge, capsys, planning)
    assert code == 0 and again == first, again
    assert (planning / "examples-round.json").read_bytes() == saved


ANSWERS = {
    "EX-01": {"verdict": "approve", "quote": "Case never matters for email."},
    "EX-02": {"verdict": "edit", "expected": "one contact, unchanged", "choice": "A"},
    "EX-03": {"verdict": "approve"},
    "EX-04": {"verdict": "edit", "expected": "an empty contact list"},
}
FULL = {**ANSWERS, "EX-05": {"verdict": "approve"}}


def answered(forge, capsys, planning):
    code, payload = start(forge, capsys, planning, pool())
    assert code == 0, payload
    return record(forge, capsys, planning, {**ANSWERS, "EX-05": "error: missing email (Recommended)"})


def test_choices_and_matching_edits_keep_their_interpretation(forge, capsys, planning):
    assert start(forge, capsys, planning, pool())[0] == 0
    answers = {**FULL, "EX-01": "three contacts", "EX-02": {"verdict": "choose", "choice": "C"},
               "EX-03": {"verdict": "edit", "expected": "Two contacts."}, "EX-04": {"verdict": "approve"}}
    code, payload = record(forge, capsys, planning, answers)
    assert code == 0, payload
    assert payload["rulings"]["AMB-1"] == {"requirement": "REQ-001", "ruled": True, "survivors": ["C"],
                                           "rejected": {"A": "EX-01", "B": "EX-01"}}
    assert [row["expected"] for row in payload["journeys"]][:3] == ["three contacts", "two contacts", "Two contacts."]
    assert "AMB-1 means interpretation C: Emails match byte for byte" in payload["clarifications"]["REQ-001"]
    assert [row.split(" | ")[2] for row in payload["decisions"]] == [
        "Reject AMB-1 interpretation A: Emails match ignoring case",
        "Reject AMB-1 interpretation B: Emails match after dropping dots and plus tags"]


def test_record_turns_rulings_into_journeys(forge, capsys, planning):
    code, payload = answered(forge, capsys, planning)
    assert code == 0, payload
    rows = {row["id"]: row for row in payload["journeys"]}
    assert sorted(rows) == ["ex-01", "ex-02", "ex-03", "ex-04", "ex-05"]
    assert rows["ex-02"] == {
        "id": "ex-02", "requirement": "REQ-001", "actor": "contact importer",
        "starting_state": "254-character emails differing in case", "action": "dedupe runs",
        "expected": "one contact, unchanged", "check": "tests/test_contacts.py::test_ex_02",
        "argv": ["python", "-m", "pytest", "tests/test_contacts.py::test_ex_02"],
    }
    assert rows["ex-01"]["expected"] == "two contacts" and rows["ex-05"]["expected"] == "error: missing email"
    assert rows["ex-04"]["expected"] == "an empty contact list"
    clarification = payload["clarifications"]["REQ-001"]
    assert clarification == ("REQ-001 clarified by examples: AMB-1 means interpretation A: Emails match ignoring case "
                             "(EX-01, EX-02, EX-03, EX-04, EX-05).")
    assert payload["unruled"] == {} and clarification in payload["content"] and '"id": "ex-04"' in payload["content"]
    assert payload["rulings"]["AMB-1"] == {"requirement": "REQ-001", "ruled": True, "survivors": ["A"],
                                           "rejected": {"B": "EX-01", "C": "EX-01"}}
    saved = saved_round(planning)
    assert saved["answers"]["EX-05"] == {"verdict": "approve"}


DECISION_HEADER = "| ID | REQ | Decision | Reversibility | Decided by | Rationale |\n|---|---|---|---|---|---|\n"


def test_rejected_interpretations_become_decision_rows(forge, capsys, planning):
    # Numbers too long to be real decision IDs never set the next one.
    (planning / "notes.md").write_text("DEC-" + "9" * 5000 + "\n", encoding="utf-8")
    code, payload = answered(forge, capsys, planning)
    assert code == 0, payload
    assert payload["decisions"] == [
        ("| DEC-002 | REQ-001 | Reject AMB-1 interpretation B: Emails match after dropping dots and plus tags "
         "| costly | user | EX-01 answer: \"Case never matters for email.\" |"),
        ("| DEC-003 | REQ-001 | Reject AMB-1 interpretation C: Emails match byte for byte "
         "| costly | user | EX-01 answer: \"Case never matters for email.\" |"),
        ("| DEC-004 | REQ-001 | Reject EX-04 result: no contacts (given no contacts, when dedupe runs) "
         "| costly | user | EX-04 answer: edited to \"an empty contact list\" |"),
    ]
    section = planning / "sections" / "section-01-normalize.md"
    section.write_text(section.read_text(encoding="utf-8") + "\n" + DECISION_HEADER + payload["decisions"][1] + "\n",
                       encoding="utf-8")
    code, again = record(forge, capsys, planning, FULL)
    assert code == 0, again
    assert [row.split(" | ")[0] for row in again["decisions"]] == ["| DEC-004", "| DEC-003", "| DEC-005"]


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("saved", [False, True])
def test_a_round_stops_at_a_plan_it_cannot_list(forge, capsys, planning, saved):
    """Numbered without the files there, an example or a decision could take an ID one of them already settled."""
    if saved:
        assert start(forge, capsys, planning, pool())[0] == 0
    (planning / "notes.md").write_text("EX-07 and DEC-07 settled it.\n", encoding="utf-8")
    before = saved_files(planning)
    with unreadable(planning, mode=0o311):  # What it holds opens by name.
        code, payload = record(forge, capsys, planning, FULL) if saved else start(forge, capsys, planning, pool())
    assert code == 1 and f"Permission denied: '{planning}'" in payload["error"], payload
    assert saved_files(planning) == before


@pytest.mark.parametrize("answers, message", [
    ({key: value for key, value in FULL.items() if key != "EX-03"}, "EX-03"),
    ({**FULL, "EX-99": {"verdict": "approve"}}, "EX-99"),
    ({**FULL, "EX-05": {"verdict": "choose", "choice": "B"}}, "EX-05"),
    ({**FULL, "EX-03": {"verdict": "choose", "choice": "B"}}, "EX-03"),
    ({**FULL, "EX-05": {"verdict": "edit"}}, "EX-05"),
    ({**FULL, "EX-05": {"verdict": "approve", "expected": "x"}}, "EX-05"),
    ({**FULL, "EX-05": {"verdict": "maybe"}}, "EX-05"),
    ({**FULL, "EX-05": "one contact (Recommended)"}, "EX-05"),
    ({**FULL, "EX-02": {"verdict": "edit", "expected": "two contacts", "choice": "A"}}, "EX-02"),
    ({**FULL, "EX-05": {"verdict": "edit", "expected": "None of these"}}, "EX-05"),
])
def test_record_requires_every_answer(forge, capsys, planning, answers, message):
    assert start(forge, capsys, planning, pool())[0] == 0
    code, payload = record(forge, capsys, planning, answers)
    assert code == 1 and payload["error_code"] == "invalid-answers" and message in payload["error"], payload
    assert saved_round(planning)["answers"] is None


def test_repeated_answers_are_refused(forge, capsys, planning):
    """JSON keeps the last of two equal keys; a second answer must never silently replace the first."""
    assert start(forge, capsys, planning, pool())[0] == 0
    path = planning.parent / "answers.json"
    path.write_text(json.dumps(FULL)[:-1] + ', "EX-01": {"verdict": "reject"}}', encoding="utf-8")
    code, payload = invoke(forge, capsys, "examples-record", "--planning-dir", str(planning), "--answers", str(path))
    assert code == 1 and payload["error_code"] == "invalid-answers" and "'EX-01' appears twice" in payload["error"], payload
    assert saved_round(planning)["answers"] is None


@pytest.mark.parametrize("example", ["EX-01", "EX-04"])
def test_rejected_results_leave_the_ambiguity_open(forge, capsys, planning, example):
    """✗ never binds: the user still owes the right result, whether interpretations disagree (EX-01) or not."""
    assert start(forge, capsys, planning, pool())[0] == 0
    code, payload = record(forge, capsys, planning, {**FULL, example: {"verdict": "reject"}})
    assert code == 0 and payload["unruled"] == {"AMB-1": [example]}, payload
    assert payload["journeys"] == payload["decisions"] == [] and payload["clarifications"] == {}
    assert payload["next"] == [(f"AMB-1 is unruled: ask again for the right result of {example}, record it as an "
                                "edit, then add its bindings.")]


def test_commands_need_a_plan_and_a_round(forge, capsys, planning):
    code, payload = record(forge, capsys, planning, FULL)
    assert code == 1 and payload["error_code"] == "no-examples-round", payload
    code, payload = start(forge, capsys, planning.parent / "missing", pool())
    assert code == 1 and payload["error_code"] == "no-planning-dir", payload


@pytest.fixture
def prepared_plan(tmp_path):
    target = tmp_path / "repo"
    git(tmp_path, "init", str(target))
    git(target, "config", "commit.gpgsign", "false")
    canonical = authoring_plan(target / ".forge/plans/shared")
    git(target, "add", ".")
    git(target, "commit", "-m", "Review shared contract")
    return canonical, target


def test_prepared_team_plans_take_no_round(forge, capsys, prepared_plan):
    canonical, target = prepared_plan
    code, result = call(forge, capsys, "team", "prepare", "--planning-dir", canonical, "--target-dir", target)
    assert code == 0 and result["success"], result
    planning = Path(result["planning_dir"])
    before = inventory(planning)
    # Prepared bundles carry Markdown only, so the round stays with the canonical plan.
    for code, payload in (start(forge, capsys, planning, pool()), record(forge, capsys, planning, FULL),
                          show(forge, capsys, planning)):
        assert code == 1 and payload["error_code"] == "team-plan-readonly", payload
    assert inventory(planning) == before
