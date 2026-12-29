from __future__ import annotations

import json
from pathlib import Path

import pytest

from attestation_support import forge, run
from test_changed_requirements import edit, specified
from test_compact_plan import SECTION, make_plan
from test_policy import config
from test_project_ledger import AUTH, BILLING, SECOND, UNITS, approve, build_auth, ledger, plan_auth, project_repo, tree
from test_state_first import PLAN

SHIPPING, REPORTS = "03-shipping", "04-reports"
FOUR = (*UNITS, (SHIPPING, "REQ-003", BILLING, "src/shipping.py"), (REPORTS, "REQ-004", "none", "src/reports.py"))
SOURCE = "# Requirements\n\nREQ-001: Sign in.\nREQ-002: Bill.\nREQ-003: Ship.\nREQ-004: Report.\n"
PAYS = ("--question", "Who pays return shipping?", "--option", "The customer pays return shipping. :: No label service is needed.",
        "--option", "The shop pays return shipping. :: It needs a carrier account.")
ONE, TWO, FOURTH = (("--requirement", name) for name in ("REQ-001", "REQ-002", "REQ-004"))


def ask(path: Path, name: str = "return-shipping", topic: str = "money", *more: str, question=PAYS, repo: Path | None = None):
    return run(forge(), "question", "ask", name, "--path", str(path), "--target-dir", str(repo or path), "--topic", topic, *question, *more)


def answered(root: Path, name: str = "return-shipping") -> None:
    path = root / f".zagrosi-project/questions/{name}.json"
    question = json.loads(path.read_text(encoding="utf-8"))
    path.write_text(json.dumps({**question, "state": "answered", "answer": {"text": "The shop pays."}}), encoding="utf-8")


def four_units(tmp_path: Path) -> tuple[Path, Path]:
    return project_repo(tmp_path, FOUR, SOURCE)


def test_a_question_is_saved_with_its_options_and_what_it_holds_back(tmp_path):
    _, project = four_units(tmp_path)
    code, said = ask(project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    assert code == 0 and said["level"] == "wait" and "go on with everything else: 02-billing waits" in said["next_action"]
    saved = json.loads((project / ".zagrosi-project/questions/return-shipping.json").read_text(encoding="utf-8"))
    assert (saved["state"], saved["blocks"], saved["requirements"]) == ("open", [BILLING], ["REQ-002"])
    assert saved["options"][1] == {"answer": "The shop pays return shipping.", "changes": "It needs a carrier account."}


def test_the_policy_decides_whether_a_question_is_asked_or_waits(tmp_path):
    repo, project = four_units(tmp_path)
    code, said = ask(project / BILLING, "file-names", "naming")
    assert code == 0 and not said["asked"] and "decide it yourself" in said["next_action"]
    code, said = ask(project / BILLING, "return-shipping", "interface", "--requirement", "REQ-002")
    assert code == 0 and said["question"]["state"] == "assumed" and "go on with “The customer pays return shipping.”" in said["next_action"]
    assert not (project / ".zagrosi-project/questions/file-names.json").exists()
    config(repo, {"naming": "wait"})
    assert ask(project / BILLING, "file-names", "naming", *TWO, repo=repo)[1]["question"]["state"] == "open"


@pytest.mark.parametrize("given, said", [
    (("Return", "money"), "a few lowercase words joined by hyphens"), (("ok", "colour"), "the topics here are naming"),
    (("ok", "money"), "Name the --requirement it settles, one of REQ-001, REQ-002"), (("dec-007", "money"), "a few lowercase words"),
    (("ok", "money", "--requirement", "REQ-009"), "has no such requirement"),
    (("ok", "money", *ONE, "--blocks", "09-none"), "--blocks 09-none: there is no such unit"),
    (("ok", "money", *ONE, "--blocks", f"{AUTH}/section-09-none"), "there is no such unit or UNIT/section"),
    (("ok", "money", "--option", " :: nothing"), "each a whole statement")])
def test_a_question_that_could_not_hold_back_what_it_means_is_refused(tmp_path, given, said):
    _, project = four_units(tmp_path)
    code, payload = ask(project, *given)
    assert code == 1 and said in payload["error"]
    assert not (project / ".zagrosi-project/questions").exists()


def test_asking_again_only_adds_to_a_question_and_never_lifts_one(tmp_path):
    _, project = four_units(tmp_path)
    ask(project / BILLING, "return-shipping", "money", *TWO)
    third = ("--question", "Who pays return shipping?", "--option", "Nobody ships anything back.")
    again = ask(project, "return-shipping", "money", *FOURTH, question=third)[1]["question"]
    assert again["blocks"] == [BILLING, REPORTS] and again["requirements"] == ["REQ-002", "REQ-004"]
    assert [option["answer"].split()[0] for option in again["options"]] == ["The", "The", "Nobody"], "letters the user read still stand"
    for topic in ("naming", "interface"):  # Which the policy leaves to the agent, or lets it assume.
        code, payload = ask(project, "return-shipping", topic)
        assert code == 1 and "another topic does not change that" in payload["error"]
    code, payload = ask(project, question=("--question", "Something else?"))
    assert code == 1 and "Another question has the name return-shipping" in payload["error"]
    answered(project)
    code, payload = ask(project)
    assert code == 0 and payload["answer"] == "The shop pays." and not payload["asked"]


def test_an_option_given_twice_is_one_and_an_answer_given_meanwhile_stays(tmp_path, monkeypatch):
    runtime = forge()
    _, project = four_units(tmp_path)
    twice = ("--question", "Which format?", "--option", "PDF.", "--option", "PDF. :: Again.", "--option", "Text.")
    said = ask(project, "format", "money", *TWO, question=twice)[1]["question"]
    assert [option["answer"] for option in said["options"]] == ["PDF.", "Text."]

    def meanwhile(*given):
        answered(project, "format")
        return held(*given)

    held = runtime.question_commands._held
    monkeypatch.setattr(runtime.question_commands, "_held", meanwhile)
    code, said = run(runtime, "question", "ask", "format", "--path", str(project), "--topic", "money", *twice)
    assert code == 1 and "changed format just now" in said["error"]
    assert runtime.questions.load(project)["format"]["state"] == "answered"


def test_two_questions_about_one_section_both_hold_it_back():
    holding = forge().questions.holding
    held = {"price": {"01-a/one"}, "tax": {"01-a/one"}, "size": {"01-a/two"}, "other": {"02-b"}}
    assert holding(held, "01-a", {"one": (), "two": ()}) == ["price", "size", "tax"]
    assert holding(held, "01-a", {"one": (), "three": ("one",)}) == ["price", "tax"]
    assert holding(held, "01-a", {"one": (), "three": ()}) == []


def test_everything_a_question_settles_waits_for_it(tmp_path):
    _, project = four_units(tmp_path)
    assert ask(project / BILLING, "one", "money", *ONE)[1]["question"]["blocks"] == [BILLING, AUTH]
    assert ask(project, "two", "money", *ONE, *TWO, "--blocks", REPORTS)[1]["question"]["blocks"] == [REPORTS, AUTH, BILLING]
    code, payload = ask(project, "three", "interface", *ONE, question=("--question", "How?"))
    assert code == 1 and "give it as the first --option" in payload["error"]


def test_a_question_follows_what_it_holds_back(tmp_path):
    """A section renamed or a requirement given to another unit after the question was asked lifts nothing."""
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    unit = plan_auth(repo, project, SECOND)
    ask(unit, "return-shipping", "money", *ONE, "--blocks", SECTION)
    assert runtime.questions.holds(project) == {"return-shipping": {f"{AUTH}/{SECTION}"}}
    (unit / "sections" / f"{SECTION}.md").rename(unit / "sections/section-01-renamed.md")
    assert runtime.questions.holds(project) == {"return-shipping": {AUTH}}
    saved = project / ".zagrosi-project/brief.json"
    kept = json.loads(saved.read_text(encoding="utf-8"))
    kept["requirements"]["REQ-001"]["unit"] = BILLING
    saved.write_text(json.dumps(kept), encoding="utf-8")
    assert runtime.questions.holds(project) == {"return-shipping": {AUTH, BILLING}}


def test_a_folder_the_project_does_not_list_keeps_its_own_questions(tmp_path):
    runtime = forge()
    _, project = four_units(tmp_path)
    (project / "notes").mkdir()
    assert runtime.questions.place(project / BILLING).unit == BILLING
    assert runtime.questions.place(project / "notes") == runtime.questions.Place(project / "notes")


def test_only_the_named_section_and_what_depends_on_it_wait(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project, SECOND)
    code, said = ask(unit, "return-shipping", "money", *ONE, "--blocks", SECTION)
    assert code == 0 and said["question"]["blocks"] == [f"{AUTH}/{SECTION}"]
    _, ready = run(runtime, "next-section", "--planning-dir", str(unit), "--target-dir", str(repo))
    assert ready["next_action"].startswith(f"stop: {SECTION} waits: the user has yet to answer `return-shipping`")
    code, refused = run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", SECTION, "--stage", "started")
    assert code == 1 and "is waiting: the user has yet to answer" in refused["error"]
    # Naming the later section alone leaves the first one to be built.
    ask(unit, "return-shipping", "money", "--blocks", SECOND)
    _, ready = run(runtime, "next-section", "--planning-dir", str(unit), "--target-dir", str(repo))
    assert ready["next_section"] == SECTION and not ready["next_action"].startswith("stop")
    answered(project)
    assert not runtime.questions.waiting(unit, [SECTION, SECOND])


def test_a_plan_on_its_own_keeps_its_questions_too(tmp_path):
    unit = tmp_path / "plan"
    make_plan(unit)
    own = ("--requirement", forge().markdown.requirement_ids((unit / "spec.md").read_text(encoding="utf-8"))[0])
    code, said = ask(unit / "sections", "return-shipping", "money", *own, "--blocks", SECTION)
    assert code == 0 and said["question"]["blocks"] == [SECTION]
    assert (unit / ".zagrosi-project/questions/return-shipping.json").is_file()
    assert list(forge().questions.waiting(unit, [SECTION])) == [SECTION] and not forge().questions.waiting(unit, [SECOND])
    assert ask(unit, "all-of-it", "money", *own)[1]["question"]["blocks"] == ["."], "without --blocks, all of it waits"
    assert list(forge().questions.waiting(unit, [SECTION, SECOND])) == [SECTION, SECOND]


def test_the_ledger_goes_on_with_the_units_no_question_holds_back(tmp_path):
    runtime = forge()
    repo, project = four_units(tmp_path)
    build_auth(runtime, repo, project)
    status = ledger(runtime, project)[0]
    assert BILLING in status["next_action"]
    ask(project / BILLING, "return-shipping", "money", *TWO)
    status = ledger(runtime, project)[0]
    waits = {unit["unit"]: unit.get("waits_for") for unit in status["ledger"]["units"]}
    assert waits == {AUTH: None, BILLING: ["return-shipping"], SHIPPING: None, REPORTS: None}
    assert REPORTS in status["next_action"] and SHIPPING not in status["next_action"]  # Shipping needs billing.
    ask(project, "chart-colours", "legal", *FOURTH)
    waits = "ask the user: every unit left waits for the answer to chart-colours, return-shipping"
    assert ledger(runtime, project)[0]["next_action"] == waits


def test_what_depends_on_a_unit_goes_on_once_some_of_it_is_built():
    rows = [{"unit": "01-a", "state": "building", "depends_on": [], "waits_for": ["q"], "begun": True},
            {"unit": "02-b", "state": "unplanned", "depends_on": ["01-a"]},
            {"unit": "03-c", "state": "unplanned", "depends_on": ["02-b"]}, {"unit": "04-d", "state": "done", "depends_on": []}]
    workable = forge().ledger.workable
    assert [row["unit"] for row in workable(rows)] == ["02-b", "03-c"]
    assert workable([{**rows[0], "begun": False}, *rows[1:]]) == [], "a plan alone gives nothing to build on"


def test_a_unit_that_waits_for_the_user_never_comes_next(tmp_path, monkeypatch):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    build_auth(runtime, repo, project)
    (repo / "src/auth.py").write_text("changed = True\n", encoding="utf-8")
    monkeypatch.setenv("NICODEEN_TEST_EXIT", "1")
    approve(runtime, project)
    assert "failed with the Debug skill" in ledger(runtime, project)[0]["next_action"]
    ask(project, "auth-stuck", "money", *ONE)
    assert ledger(runtime, project)[0]["next_action"].startswith(f"plan unit {BILLING}")
    edit(project / "requirements.md", "Sign users in.", "Sign users in with a passkey.")
    found, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "changed" and found["next_action"].startswith(f"plan unit {BILLING}")


def test_a_question_needs_a_plan_or_a_project_that_waits_for_it(tmp_path):
    repo, _ = project_repo(tmp_path)
    code, said = ask(repo, "return-shipping", "money")
    assert code == 1 and "holds no project and no plan: name the folder of one with --path" in said["error"]
    assert not (repo / ".zagrosi-project").exists() and run(forge(), "question", "list", "--path", str(repo))[0] == 1


def test_a_list_of_units_that_nobody_can_read_holds_nothing_back_before_a_question(tmp_path):
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    (project / "project-manifest.md").write_bytes("# Café\n".encode("cp1252"))
    assert forge().questions.waiting(unit, [SECTION]) == {} and forge().questions.stopping(unit) is None


def test_a_question_nobody_can_read_holds_back_everything(tmp_path):
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    ask(unit, "return-shipping", "money", *ONE)
    path = project / ".zagrosi-project/questions/return-shipping.json"
    whole = json.loads(path.read_text(encoding="utf-8"))
    for broken in ("{", "[]", '{"name": "other", "state": "answered"}', json.dumps({**whole, "blocks": None}),
                   json.dumps({**whole, "state": "assumed", "options": []})):
        path.write_text(broken, encoding="utf-8")
        assert "return-shipping.json" in forge().questions.waiting(unit, [SECTION])[SECTION]["reason"]
        assert "return-shipping.json" in forge().questions.stopping(unit)
        assert run(forge(), "question", "list", "--path", str(project))[0] == 1
        found = ledger(forge(), project)[0]
        assert found["next_action"].startswith("repair the project question: ") and "next_command" not in found


@pytest.mark.parametrize("direct", [True, False])
def test_a_plan_without_section_files_waits_as_a_whole(tmp_path, direct):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = project / AUTH
    if direct:
        code, said = run(runtime, "direct", "--stage", "start", "--planning-dir", str(unit), "--target-dir", str(repo),
                         "--request", "Trim the labels.")
        assert code == 0, said
    else:
        (unit / "plan.md").write_text(PLAN, encoding="utf-8")
        assert run(runtime, "plan-setup", "--file", str(unit / "spec.md"), "--target-dir", str(repo), "--state-first")[0] == 0
    ask(unit, "return-shipping", "money", *ONE)
    waits = "the user has yet to answer `return-shipping`: Who pays return shipping?"
    assert f"stop: {waits}" in run(runtime, "status", "--path", str(unit))[1]["next_action"]
    code, refused = (run(runtime, "direct", "--stage", "baseline", "--planning-dir", str(unit), "--", "true") if direct else
                     run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", "section-01-trim", "--stage", "started"))
    assert code == 1 and waits in str(refused), refused
    answered(project)
    assert "stop:" not in run(runtime, "status", "--path", str(unit))[1]["next_action"]


def test_a_section_that_ended_blocked_goes_on_by_the_users_ruling(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = plan_auth(repo, project)
    run(runtime, "implement-setup", "--sections-dir", str(unit / "sections"), "--target-dir", str(repo))
    code, said = run(runtime, "implement-progress", "--planning-dir", str(unit), "--section", SECTION, "--stage", "blocked",
                     "--reason", "Three equal whole shares of 10 do not exist.", "--requirement", "REQ-001")
    assert code == 0, said
    assert "ask the user to rule on" in ledger(runtime, project)[0]["next_action"]
    name, = runtime.overnight_units.rulings(project, AUTH)
    assert ledger(runtime, project)[0]["next_action"] == f"ask the user: every unit left waits for the answer to {name}"
    answered(project, name)
    assert ledger(runtime, project)[0]["next_action"] == (
        f"reopen {AUTH}'s {SECTION} with implement-progress --stage started, and go on by the user's ruling: “The shop pays.”")


def test_a_question_makes_no_recorded_evidence_stale(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    build_auth(runtime, repo, project)
    before = ledger(runtime, project)[1]["REQ-001"]
    kept = tree(repo)
    ask(project / BILLING, "return-shipping", "money", *TWO)
    assert [Path(name).as_posix() for name in tree(repo) if name not in kept] == ["project/.zagrosi-project/questions/return-shipping.json"]
    assert ledger(runtime, project)[1]["REQ-001"] == before and before["state"] == "verified"


def test_a_question_reads_as_something_to_answer(tmp_path, capsys):
    runtime = forge()
    _, project = four_units(tmp_path)
    ask(project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    ask(project / REPORTS, "report-format", "interface", "--requirement", "REQ-004", question=(
        "--question", "Which format?", "--option", "Reports are CSV files."))
    questions = runtime.questions.load(project)
    assert runtime.question_commands.shown(questions["return-shipping"]) == [
        "return-shipping (money, REQ-002; holds back 02-billing)", "  Who pays return shipping?",
        "    a  The customer pays return shipping. (recommended) No label service is needed.",
        "    b  The shop pays return shipping. It needs a carrier account."]
    assert runtime.question_commands.shown(questions["report-format"])[2] == "    a  Reports are CSV files. (assumed for now)"
    code, listed = run(runtime, "question", "list", "--path", str(project / BILLING))
    assert code == 0 and [question["name"] for question in listed["questions"]] == ["report-format", "return-shipping"]
    answered(project)
    capsys.readouterr()
    assert runtime.cli.main(["--pretty", "question", "list", "--all", "--path", str(project)]) == 0
    assert ("Answered: 1\n\nreturn-shipping (money, REQ-002)\n  Who pays return shipping?\n    Your answer: The shop pays.\n"
            in capsys.readouterr().out)
