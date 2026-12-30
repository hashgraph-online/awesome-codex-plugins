from __future__ import annotations

import contextlib
import itertools
import json
from pathlib import Path
import shutil

import pytest

from attestation_support import commit, forge, git, read_only_git, run
from test_changed_requirements import edit, planned, replan, specified, written
from test_compact_plan import SECTION, make_plan
from test_project_commands import BOUND_BY_PERMISSIONS
from test_project_ledger import AUTH, BILLING, SECOND, build_auth, ledger, plan_auth, project_repo, record, tree
from test_questions import ask

CUSTOMER, SHOP = "The customer pays return shipping.", "The shop pays return shipping."
LOG = ("\n## Decisions\n\n| ID | REQ | Decision | Reversibility | Decided by | Rationale |\n| --- | --- | --- | --- | --- | --- |\n"
       "| DEC-007 | REQ-002 | Amounts are floats | reversible | default | Quick |\n")


def answer(name: str, *words: str, path: Path | None = None) -> tuple[int, dict]:
    return run(forge(), "question", "answer", name, *words, *(["--path", str(path)] if path else []))


def question(project: Path, name: str = "return-shipping") -> dict:
    return json.loads((project / f".zagrosi-project/questions/{name}.json").read_text(encoding="utf-8"))


def lines(path: Path, name: str = "return-shipping") -> list[str]:
    return [line for line in path.read_text(encoding="utf-8").splitlines() if f"({name}, answered " in line]


@pytest.fixture
def shop(tmp_path):
    """A project whose wording is saved, with a question about billing on which the agent went on."""
    repo, project = specified(forge(), tmp_path)
    assert ask(project / BILLING, "return-shipping", "interface", "--requirement", "REQ-002")[1]["question"]["state"] == "assumed"
    return repo, project


def test_the_recommendation_confirmed_changes_nothing_that_was_planned(shop):
    _, project = shop
    planned(project, BILLING)
    spec = (project / BILLING / "spec.md").read_bytes()
    code, said = answer("return-shipping", "a", path=project)
    assert code == 0 and said["again"] == [] and said["next_action"] == "go on building: nothing built has to change"
    brief = (project / "requirements.md").read_text(encoding="utf-8")
    assert brief.startswith("# Requirements\n\nREQ-001: Sign users in.\nREQ-002: Bill signed-in users.\n\n## Answers\n\n"
                            f"- REQ-002: {CUSTOMER} (return-shipping, answered ")
    assert (project / BILLING / "spec.md").read_bytes() == spec
    assert "change" not in ledger(forge(), project)[1]["REQ-002"]
    assert question(project)["state"] == "answered" and question(project)["answer"]["text"] == CUSTOMER


def test_another_answer_names_what_has_to_be_built_again(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    build_auth(runtime, repo, project)
    ask(project / AUTH, "sign-in-method", "interface", "--requirement", "REQ-001", question=(
        "--question", "How do people sign in?", "--option", "People sign in with a link.", "--option", "People sign in with a passkey."))
    code, said = answer("sign-in-method", "B", path=project)
    assert code == 0 and said["again"] == [f"{AUTH}/{SECTION}"], said
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "changed" and payload["next_action"] == replan(AUTH, "REQ-001")
    assert lines(project / AUTH / "spec.md", "sign-in-method") == lines(project / "requirements.md", "sign-in-method")
    assert "change" not in rows["REQ-002"] and rows["REQ-002"]["state"] == "unplanned"


@pytest.mark.parametrize("letter, text", [("a", CUSTOMER), ("b", SHOP)])
def test_a_unit_not_planned_yet_is_told_and_owes_nothing(shop, letter, text):
    _, project = shop
    assert answer("return-shipping", letter, path=project)[1]["again"] == []
    assert lines(project / BILLING / "spec.md") == lines(project / "requirements.md") and text in lines(project / "requirements.md")[0]
    assert "change" not in ledger(forge(), project)[1]["REQ-002"]


def test_a_changed_mind_replaces_the_answer(shop):
    _, project = shop
    planned(project, BILLING)
    answer("return-shipping", "b", path=project)
    assert ledger(forge(), project)[1]["REQ-002"]["change"]["respecified"]
    before = tree(project)
    assert answer("return-shipping", "b", path=project)[1]["next_action"] == "nothing: that was your answer already"
    assert tree(project) == before
    code, _ = answer("return-shipping", "Each", "side", "pays", "half.", path=project)
    assert code == 0 and [line.split(" (return")[0] for line in lines(project / "requirements.md")] == [
        "- REQ-002: Who pays return shipping? Each side pays half."]
    assert lines(project / BILLING / "spec.md") == lines(project / "requirements.md")
    # Back to what the plan was written for: nothing is owed any more.
    answer("return-shipping", "a", path=project)
    assert question(project)["answer"]["text"] == CUSTOMER and len(lines(project / "requirements.md")) == 1


def test_a_requirement_the_user_reworded_too_stays_open_for_its_spec(shop):
    _, project = shop
    edit(project / "requirements.md", "Bill signed-in users.", "Bill signed-in users monthly.")
    code, _ = answer("return-shipping", "b", path=project)
    row = ledger(forge(), project)[1]["REQ-002"]
    assert code == 0 and row["state"] == "changed" and "respecified" not in row["change"] and "monthly" in row["change"]["now"]


def test_a_decision_made_for_the_user_is_taken_back(shop):
    _, project = shop
    planned(project, BILLING)
    plan = project / BILLING / "sections" / f"{SECTION}.md"
    plan.write_text(plan.read_text() + LOG)
    code, said = answer("DEC-007", "Amounts", "are", "whole", "cents.", path=project)
    assert code == 0 and said["answered"] == f"{BILLING}-dec-007", said
    assert lines(project / BILLING / "spec.md", f"{BILLING}-dec-007")[0].startswith(
        f"- REQ-002: On “Amounts are floats”: Amounts are whole cents. ({BILLING}-dec-007, answered ")
    assert ledger(forge(), project)[1]["REQ-002"]["change"]["respecified"]
    assert question(project, f"{BILLING}-dec-007")["question"] == "DEC-007: Amounts are floats"
    code, said = answer("DEC-008", "No", "way.", path=project)
    assert code == 1 and "has a DEC-008" in said["error"]


def test_a_decision_can_be_kept_and_one_about_no_requirement_asks_for_it(shop):
    _, project = shop
    planned(project, BILLING)
    plan = project / BILLING / "sections" / f"{SECTION}.md"
    plan.write_text(plan.read_text() + LOG + LOG.splitlines()[-1].replace("DEC-007 | REQ-002", "DEC-008 | -") + "\n")
    spec = (project / BILLING / "spec.md").read_bytes()
    code, said = answer("dec-007", "a", path=project)
    assert code == 0 and said["again"] == [] and (project / BILLING / "spec.md").read_bytes() == spec
    code, said = answer("DEC-008", "Whole", "cents.", path=project)
    assert code == 1 and "Add --requirement with the one it is about: REQ-002." in said["error"], said
    code, said = run(forge(), "question", "answer", "DEC-008", "Whole cents.", "--path", str(project), "--requirement", "REQ-002")
    assert code == 0 and lines(project / "requirements.md", f"{BILLING}-dec-008")


def test_every_common_style_of_brief_takes_an_answer_and_nothing_else_changes():
    runtime = forge()
    brief, answers = runtime.brief, runtime.answers
    groups = {"Now": {"REQ-001": ("Sign in", {"Done when": ["It lasts a day"], "In scope": ["Passkeys", "Links"]}),
                      "REQ-002": ("Bill users", {"Done when": ["It is monthly"]})}, "Later": {"REQ-003": ("Export orders", {})}}
    ids, line = ["REQ-001", "REQ-002", "REQ-003"], f"- REQ-002: {SHOP} (return-shipping, answered 2026-12-24)"
    styles = itertools.product(
        ("## {}", "# {}", "**{}**", "{}:"), ("### {id}: {says}", "# {id}: {says}", "### {says} ({id})", "**{id}: {says}**", "{id}: {says}.",
                                             "- {id}: {says}.", "- **{says} ({id}):** yes."), ("{}:", "**{}**"), ("\n\n", "\n"))
    for style in styles:
        text = written(groups, *style)
        after = answers._under_heading(text, line)
        for again in (after, answers._under_heading(after, line.replace(SHOP, CUSTOMER))):
            changed, loose = brief.differences(*(brief.wordings(brief.passages(item), ids) for item in (text, again)))
            assert (set(changed), loose) == ({"REQ-002"}, {}), (style, again)
        blocks = runtime.context.context_blocks
        told = answers._in_spec(text, line, ["REQ-002"])
        assert [block[1:] for block in blocks(told) if block[1] != line] == [block[1:] for block in blocks(text)], (style, told)
        named = {block[1]: set(block[2]) for block in blocks(told)}[line]
        assert named == {"REQ-002"} or style[1].startswith(("**", "{id}", "- ")) and "REQ-002" in named, (style, told)


def test_the_answer_stands_beside_what_the_spec_asks_for_and_not_what_it_leaves_out(shop):
    _, project = shop
    spec = project / BILLING / "spec.md"
    spec.write_text("# Billing\n\n## Requirements\n\nREQ-002: Bill users.\n\n## Out of scope\n\nREQ-002 covers no refunds.\n")
    answer("return-shipping", "b", path=project)
    assert spec.read_text().index(SHOP) < spec.read_text().index("## Out of scope")


def test_an_answer_that_would_be_swallowed_is_refused_and_leaves_everything(shop):
    _, project = shop
    brief = project / "requirements.md"
    brief.write_text(brief.read_text() + "\n```\nREQ-009 example\n")
    before = tree(project)
    code, said = answer("return-shipping", "b", path=project)
    line = f"Add this line where it belongs, then answer again: - REQ-002: {SHOP} (return-shipping, answered "
    assert code == 1 and line in said["error"]
    assert tree(project) == before
    brief.write_text(brief.read_text() + f"```\n\n{said['error'].partition('answer again: ')[2]}\n")
    assert answer("return-shipping", "b", path=project)[0] == 0 and len(lines(brief)) == 1


@pytest.mark.parametrize("module, name", [("brief", "settle"), ("questions", "save")])
def test_what_cannot_be_settled_leaves_the_files_as_they_were(shop, monkeypatch, module, name):
    _, project = shop
    before = tree(project)

    def refuse(*_):
        raise ValueError("no")
    runtime = forge()
    monkeypatch.setattr(getattr(runtime, module), name, refuse)
    code, said = run(runtime, "question", "answer", "return-shipping", "b", "--path", str(project))
    assert code == 1 and said["error"] == "no" and tree(project) == before


@pytest.mark.parametrize("last", ["requirements.md", "spec.md", "brief.json"])
def test_an_answer_cut_off_half_way_is_finished_by_giving_it_again(shop, monkeypatch, last):
    """What it had written already is no change of the user's own, which their spec would have to follow."""
    _, project = shop
    planned(project, BILLING)
    runtime = forge()
    write = runtime.storage._atomic_write

    @contextlib.contextmanager
    def dies(path, *mode, **how):
        with write(path, *mode, **how) as handle:
            yield handle
        if path.name == last:
            raise SystemExit

    monkeypatch.setattr(runtime.storage, "_atomic_write", dies)
    # A process that is gone undoes nothing.
    monkeypatch.setattr(runtime.answers, "_all_or_nothing", lambda paths: contextlib.nullcontext())
    with pytest.raises(SystemExit):
        run(runtime, "question", "answer", "return-shipping", "b", "--path", str(project))
    assert question(project)["state"] == "assumed" and lines(project / "requirements.md")
    code, said = answer("return-shipping", "b", path=project)
    assert code == 0 and question(project)["state"] == "answered", said
    assert len(lines(project / "requirements.md")) == len(lines(project / BILLING / "spec.md")) == 1
    assert ledger(forge(), project)[1]["REQ-002"]["change"]["respecified"], "only its plan has to follow now"


def test_an_answer_during_a_run_waits_for_its_session_to_end(shop):
    _, project = shop
    runtime = forge()
    before = tree(project)
    folder = runtime.unattended.folder(project)
    with runtime.storage.file_lock(folder / "run"):
        code, said = answer("return-shipping", "b", path=project)
    assert code == 0 and "takes it in after its current session" in said["next_action"]
    assert tree(project) == before
    kept = json.loads(next((folder / "answers").glob("return-shipping-*.json")).read_text(encoding="utf-8"))
    assert kept["text"] == SHOP and kept["question"]["name"] == "return-shipping"


@pytest.mark.parametrize("letter", ["a", "b"])
def test_a_run_cut_off_right_after_it_took_an_answer_in_changes_nothing_the_second_time(shop, letter):
    """An assumption that the user confirmed would pass for another answer then, and what is proven for unproven."""
    _, project = shop
    planned(project, BILLING)
    runtime = forge()
    folder = runtime.unattended.folder(project)
    with runtime.storage.file_lock(folder / "run"):
        answer("return-shipping", letter, path=project)
    told = json.loads(next((folder / "answers").glob("*.json")).read_text(encoding="utf-8"))
    runtime.answers.take_in(told)
    after = tree(project)
    assert question(project)["state"] == "answered" and len(lines(project / BILLING / "spec.md")) == (letter == "b")
    assert runtime.answers.take_in(told) == [] and tree(project) == after


@pytest.mark.parametrize("words, text", [
    (("B",), SHOP), (("option", "b", "please"), SHOP), (("the shop pays RETURN shipping",), SHOP), (("yes",), CUSTOMER),
    (("A", "refund", "for", "all."), "A refund for all."), (("24",), "24")])
def test_a_letter_or_a_few_words_say_it(shop, words, text):
    _, project = shop
    assert answer("return-shipping", *words, path=project)[1].get("answer") == text


CHOICE = {"name": "return-shipping", "state": "open", "options": [
    {"answer": CUSTOMER, "changes": "Nothing else changes."}, {"answer": SHOP, "changes": "The checkout says so."}]}
FREE = {"name": "return-shipping", "state": "open", "options": []}
ASSUMED = {**CHOICE, "state": "assumed"}
RETRY = {"name": "billing-stuck", "state": "open", "options": [{"answer": "Try again.", "changes": ""}]}


@pytest.mark.parametrize("option, wordings", [
    (SHOP, ["b.", "(b)", "b)", "'b'", "“B”", "*b*", "**b**", "»b«", "„b“", "«b»", "ｂ", "b!", "b 👍", "answer: b", 'Option "b"', "my answer is b",
            "it’s b", "I choose b", "I'd like b, please", "no, b", "yes, b", "b is better", "the b one", "b - the shop", "b (the shop pays)",
            "B. The shop pays return shipping", "b  The shop pays return shipping. The checkout says so."]),
    (CUSTOMER, ["a", "a is fine", "sure, a works for me", "a: the customer pays return shipping", "recommended", "as you recommend",
                "go with your recommendation", "as suggested", "your suggestion", "a (recommended)", "a. Recommended.", "a, as you recommend",
                "a (assumed for now)", "a. The customer pays return shipping. (recommended)",
                "a  The customer pays return shipping. (recommended) Nothing else changes.",
                "The customer pays return shipping. (assumed for now)"])])
def test_an_option_is_known_in_whatever_words(option, wordings):
    read = forge().answer_words.chosen
    assert {said: read(CHOICE, [said]) for said in wordings} == dict.fromkeys(wordings, option)


@pytest.mark.parametrize("question, said", [
    *((question, said) for question in (CHOICE, ASSUMED, RETRY) for said in ("no", "the second one", "none of them", "c", "2", "1.", "б")),
    *((CHOICE, said) for said in ("yes", "ok go ahead", "a or b", "a,b", "a/b", "ab", "b?", "both", "same as before")),
    *((question, said) for question in (CHOICE, ASSUMED) for said in (
        "no b", "not b", "I don't want b", "anything but b", "b 👎", "❌ b", "a no", "a after two years", "hmm, b", "not sure, b",
        "b (recommended)", "a, not recommended",
        "what does b cost?", "not recommended", "not the recommended one", "against your recommendation")),
    *((question, said) for question in (CHOICE, ASSUMED, RETRY, FREE) for said in (
        "I don’t know", "whatever", "you decide", "it's up to you", "later", "skip it", "??", "why?", "Let me think about it.",
        "I'll check", "not sure yet", "what do you think is best?", "I trust you")), (FREE, "as you recommend")])
def test_what_settles_nothing_leaves_the_question_open(question, said):
    with pytest.raises(ValueError, match="your own words"):
        forge().answer_words.chosen(question, [said])


@pytest.mark.parametrize("said, option", [
    ("b, but only for members", SHOP), ("b but only for members", SHOP), ("like b, but cheaper", SHOP), ("maybe b", SHOP),
    ("yes, but only for members", CUSTOMER), ("your recommendation, but only for members", CUSTOMER),
    ("only for members, else b", SHOP), ("a, but only for members", CUSTOMER), ("as recommended, but only for members", CUSTOMER),
    ("a. Only for members.", CUSTOMER), ("a… only for members", CUSTOMER), ("b. Only for members.", SHOP), ("a. The shop pays", CUSTOMER)])
def test_words_that_lean_on_an_option_have_to_say_it(said, option):
    with pytest.raises(ValueError, match=f"all of it in your own words, such as “{option.rstrip('.')}, …”"):
        forge().answer_words.chosen(CHOICE, [said])


def test_yes_is_the_only_answer_there_is_or_the_one_the_build_went_on_with():
    read = forge().answer_words.chosen
    assert [read(question, ["Yes,", "please."]) for question in (ASSUMED, RETRY, FREE)] == [CUSTOMER, "Try again.", "Yes, please."]


@pytest.mark.parametrize("said", [
    "I pay.", "I'm the payer.", "I'd like a refund for members.", "7 days.", "a/b testing decides", "No refunds if the item is used.",
    "A refund for all.", "A b2b customer pays, others don't.", "It asks “Is anything missing?”", "A year, as recommended by our lawyer.",
    "The shop pays return shipping, but only for members."])
def test_other_words_stay_as_they_were_said(said):
    assert forge().answer_words.chosen(CHOICE, said.split()) == said


@pytest.mark.parametrize("words, said", [
    (("As", "in", "REQ-009."), "has no REQ-009"), (("Yes. (x, answered 2026-01-01)",), "without the note that ends an answer")])
def test_an_answer_that_says_nothing_is_refused(shop, words, said):
    _, project = shop
    code, payload = answer("return-shipping", *words, path=project)
    assert code == 1 and said in payload["error"]


@pytest.mark.parametrize("topic", ["money", "interface"])
def test_an_answer_for_one_section_leaves_the_proof_of_the_others(tmp_path, topic):
    """The section it is about is told in its own file, whether it waited or went on with a guess; a line in the spec would be
    news to what was built without it."""
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    unit = plan_auth(repo, project, SECOND)
    record(runtime, repo, unit)
    spec, state = (unit / "spec.md").read_bytes(), ledger(runtime, project)[1]["REQ-001"]["state"]
    asked = ask(unit, "return-shipping", topic, "--requirement", "REQ-001", "--blocks", SECOND)[1]["question"]
    assert runtime.answers.would_build_again(project, AUTH, asked) == []
    code, said = answer("return-shipping", "b", path=project)
    assert code == 0 and said["again"] == [], said
    section = unit / "sections" / f"{SECOND}.md"
    assert (unit / "spec.md").read_bytes() == spec and lines(section)[0].startswith(f"- {SHOP} (return-shipping, ")
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == state and "change" not in ledger(runtime, project)[1]["REQ-001"]
    assert not runtime.questions.waiting(unit, [SECTION, SECOND])
    answer("return-shipping", "a", path=project)  # A changed mind stands where the first answer did.
    assert (unit / "spec.md").read_bytes() == spec and CUSTOMER in lines(section)[0] and len(lines(section)) == 1


def test_a_plan_without_a_spec_notes_the_answer(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    plan = repo / "planning/labels"
    assert run(runtime, "direct", "--stage", "start", "--planning-dir", str(plan), "--target-dir", str(repo),
               "--request", "Trim the labels.")[0] == 0
    ask(plan, repo=repo)
    code, said = answer("return-shipping", "b", path=plan)
    assert code == 0 and said["again"] == [], said
    assert SHOP in str(run(runtime, "status", "--path", str(plan))[1]["notes"])
    ask(plan, "label-case", "interface", repo=repo)  # Which it went on without: all of it may rest on that.
    assert answer("label-case", "b", path=plan)[1]["again"] == ["labels"]


def test_an_answer_about_a_unit_that_got_stuck_goes_to_its_next_session(shop):
    _, project = shop
    name = forge().overnight_units.park(project, BILLING, "`pytest` failed the same way twice.", "session 1")
    before = tree(project)
    code, said = answer(name, "a", path=project)
    assert code == 0 and said["next_action"] == f"go on with {BILLING} by that answer"
    assert set(tree(project)) == set(before) and lines(project / "requirements.md", name) == []


def test_the_answer_already_given_drops_another_that_a_run_has_not_taken_in(shop):
    _, project = shop
    runtime = forge()
    answer("return-shipping", "a", path=project)
    folder = runtime.unattended.folder(project)
    with runtime.storage.file_lock(folder / "run"):
        answer("return-shipping", "b", path=project)
        assert list((folder / "answers").glob("*.json"))
        assert answer("return-shipping", "a", path=project)[1]["next_action"] == "nothing: that was your answer already"
    assert not list((folder / "answers").glob("*.json")) and question(project)["answer"]["text"] == CUSTOMER


@BOUND_BY_PERMISSIONS
def test_a_sandbox_that_closes_gits_folder_takes_an_answer_unless_a_run_is_not_over(shop):
    repo, project = shop
    commit(repo, "Ask")
    with read_only_git(repo):
        assert answer("return-shipping", "b", path=project)[0] == 0
    assert question(project)["answer"]["text"] == SHOP and "answer" not in git(repo, "ls-files", "--others", "--exclude-standard")
    folder = forge().unattended.folder(project)
    folder.mkdir(parents=True)
    (folder / "run.json").write_text('{"version": 1, "ended": null, "rounds": []}', encoding="utf-8")
    with read_only_git(repo):
        code, said = answer("return-shipping", "a", path=project)
    assert code == 1 and "The run here is not over" in said["error"] and question(project)["answer"]["text"] == SHOP


def test_the_branch_that_has_the_question_is_named(shop):
    repo, project = shop
    commit(repo, "Ask")
    here = git(repo, "branch", "--show-current")
    git(repo, "switch", "-q", "-c", "overnight/project")
    (repo / "built.py").write_text("BUILT = True\n", encoding="utf-8")
    commit(repo, "Built")
    git(repo, "switch", "-q", here)
    folder = forge().unattended.folder(repo)
    folder.mkdir(parents=True)
    (folder / "run.json").write_text(json.dumps({"version": 1, "ended": {}, "from": None, "rounds": [], "asked": {
        "branch": "overnight/project", "project": "project"}}), encoding="utf-8")
    assert answer("sizes", "a", path=project)[1]["error"].endswith(
        "Those here: return-shipping. The last run here built project on overnight/project: `git switch overnight/project`, then answer again.")


def test_a_run_in_another_checkout_is_named(shop):
    repo, project = shop
    runtime = forge()
    commit(repo, "Ask")
    other = repo.parent / "night"
    git(repo, "worktree", "add", "-q", "-b", "night", str(other))
    with runtime.storage.file_lock(runtime.unattended.folder(other) / "run"):
        code, said = run(runtime, "question", "answer", "return-shipping", "b", "--requirement", "REQ-001", "--path", str(project))
    there = (other / project.relative_to(repo)).resolve().as_posix()
    assert code == 0 and [there in line.replace("\\", "/") and line.count("return-shipping b --requirement REQ-001")
                          for line in said["also"]] == [1], said


def test_the_question_finds_its_project(shop, monkeypatch):
    repo, _ = shop
    monkeypatch.chdir(repo)
    code, said = answer("return-shiping", "a")
    assert code == 1 and "Those here: return-shipping" in said["error"]
    assert answer("return-shipping", "a")[0] == 0
    (repo / "other").mkdir()
    (repo / "other/project-manifest.md").write_text("# Other\n")
    code, said = answer("next-one", "a")
    assert code == 1 and "2 projects in" in said["error"] and "other" in said["error"]
    git(repo, "add", "other")
    shutil.rmtree(repo / "other")
    assert "There is no question next-one" in answer("next-one", "a")[1]["error"], "The index still names what is gone from the disk."
    code, said = answer("return-shipping", "a", path=repo / "projct")
    assert code == 1 and "there is no such folder" in said["error"]


def test_a_project_that_git_ignores_is_found(shop, monkeypatch):
    repo, project = shop
    (repo / ".gitignore").write_text(f"/{project.name}/\n", encoding="utf-8")
    git(repo, "rm", "-r", "-q", "--cached", str(project))
    monkeypatch.chdir(repo)
    assert answer("return-shipping", "a")[0] == 0 and question(project)["state"] == "answered"


def test_a_requirement_named_later_gets_the_answer_too(shop):
    _, project = shop
    answer("return-shipping", "b", path=project)
    code, said = run(forge(), "question", "answer", "return-shipping", "b", "--path", str(project), "--requirement", "REQ-001")
    assert code == 0 and question(project)["requirements"] == ["REQ-002", "REQ-001"], said
    assert SHOP in (project / AUTH / "spec.md").read_text(encoding="utf-8") and len(lines(project / "requirements.md")) == 1


def test_a_plan_on_its_own_takes_the_answer_into_its_spec(tmp_path):
    unit = tmp_path / "plan"
    make_plan(unit)
    ids = forge().markdown.requirement_ids((unit / "spec.md").read_text())
    ask(unit, "return-shipping", "interface", "--requirement", ids[0])
    spec = (unit / "spec.md").read_bytes()
    assert answer("return-shipping", "a", path=unit)[0] == 0 and (unit / "spec.md").read_bytes() == spec
    assert answer("return-shipping", "b", path=unit)[0] == 0 and SHOP in lines(unit / "spec.md")[0]


def test_line_endings_stay(shop):
    _, project = shop
    brief = project / "requirements.md"
    was = brief.read_bytes()
    brief.write_bytes(was.replace(b"\n", b"\r\n"))
    assert answer("return-shipping", "b", path=project)[0] == 0
    assert brief.read_bytes().count(b"\n") == brief.read_bytes().count(b"\r\n") > 6
    brief.write_bytes(mixed := was.replace(b"\n", b"\r\n", 1))
    assert answer("return-shipping", "a", path=project)[0] == 0 and brief.read_bytes().startswith(mixed)
