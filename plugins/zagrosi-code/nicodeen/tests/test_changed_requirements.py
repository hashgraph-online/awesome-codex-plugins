"""The project brief's wording: what project postflight saves, what a change in the brief asks for, and what settles it."""

from __future__ import annotations

import copy
import itertools
import json
from pathlib import Path
import shutil

import pytest

from attestation_support import forge, run
from forge_test_helpers import ROOT
from test_compact_plan import SECTION, make_plan
from test_project_ledger import AUTH, BILLING, SOURCE, build_auth, ledger, project_repo, tree

PASSKEY = "REQ-001: Sign users in with a passkey, never a password."
SPEED = "\nEvery page loads within two seconds.\n"


def postflight(runtime, repo: Path, project: Path, *flight: str) -> tuple[int, dict]:
    return run(runtime, "postflight", "--phase", "project", "--planning-dir", str(project), "--target-dir", str(repo),
               "--depth", "lean", *(flight or ["--strict"]))


def ready(project: Path) -> None:
    """Complete the sample manifest and specs, so that strict project postflight passes."""
    manifest = project / "project-manifest.md"
    manifest.write_text(manifest.read_text() + f"\nExecution order: {AUTH}, then {BILLING}. Parallel groups: none. "
                        "Cross-cutting: one shared session store.\n")
    for unit in (AUTH, BILLING):
        spec = project / unit / "spec.md"
        spec.write_text(spec.read_text() + "\nAcceptance criteria: its tests pass. In scope: the behavior above; out of "
                        "scope: the rest. Testing: pytest. Risks: none known; rollback by revert.\n")


def specified(runtime, tmp_path: Path, source: str = SOURCE) -> tuple[Path, Path]:
    """A project whose postflight passed, so its brief's wording is saved."""
    repo, project = project_repo(tmp_path, source=source)
    ready(project)
    code, payload = postflight(runtime, repo, project)
    assert code == 0, codes(payload)
    return repo, project


def record(project: Path) -> Path:
    return project / ".zagrosi-project/brief.json"


def edit(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    assert text.count(old) == 1, text
    path.write_text(text.replace(old, new))


def planned(project: Path, unit: str) -> Path:
    """Give a unit a plan and keep its spec, so that strict project postflight still passes."""
    spec = (project / unit / "spec.md").read_text()
    make_plan(project / unit)
    (project / unit / "spec.md").write_text(spec)
    return project / unit


def codes(payload: dict) -> list[str]:
    """The finding codes that keep a postflight from passing."""
    return [item["code"] for item in payload["diagnostics"]]


def respecify(project: Path, *units: str) -> None:
    """Edit these units' specs, as following a changed brief does."""
    for unit in units:
        with (project / unit / "spec.md").open("a") as spec:
            spec.write("\nIt follows the brief's new wording.\n")


def settle(runtime, project: Path, *codes: str, ruling: str | None = None, touches: tuple[str, ...] = ()) -> tuple[int, dict]:
    how = ["--respecified"] if ruling is None else ["--same-meaning", ruling]
    return run(runtime, "project-settle", "--planning-dir", str(project), *(part for code in codes for part in ("--change", code)),
               *(part for req_id in touches for part in ("--touches", req_id)), *how)


def change(runtime, project: Path, req_id: str) -> dict | None:
    return ledger(runtime, project)[1][req_id].get("change")


def follow(runtime, project: Path, req_id: str, unit: str) -> dict:
    """Settle a requirement's change once its unit's spec follows it."""
    respecify(project, unit)
    status, result = settle(runtime, project, change(runtime, project, req_id)["code"])
    assert status == 0, result
    return result


def replan(unit: str, ids: str) -> str:
    return f"revise {unit}'s plan for the new {ids}, then build what that changes: the plan is from before the change"


def test_postflight_saves_the_briefs_wording(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path, source=SOURCE + SPEED)
    ready(project)
    spec = (project / BILLING / "spec.md").read_text()
    (project / BILLING / "spec.md").write_text("")
    assert postflight(runtime, repo, project)[0] == 1
    assert postflight(runtime, repo, project, "--flight", "advisory")[0] == 0
    assert not record(project).exists(), "a postflight with a failing gate saves nothing, whatever its mode lets pass"

    (project / BILLING / "spec.md").write_text(spec)
    assert run(runtime, "project-create-dirs", "--planning-dir", str(project))[0] == 0 and not record(project).exists()
    assert postflight(runtime, repo, project)[0] == 0
    saved = json.loads(record(project).read_text())
    assert saved["requirements"] == {
        "REQ-001": {"wording": [["", "REQ-001: Sign users in."]], "stated": True, "unit": AUTH},
        "REQ-002": {"wording": [["", "REQ-002: Bill signed-in users."]], "stated": True, "unit": BILLING}}
    assert saved["loose"] == [["", "Requirements"], ["", "Every page loads within two seconds."]] and saved["settled"] == []

    before = tree(repo)
    payload, rows = ledger(runtime, project)
    run(runtime, "lint-project-manifest", "--planning-dir", str(project), "--strict")
    assert postflight(runtime, repo, project)[0] == 0
    assert tree(repo) == before, "status and lint only read, and a second postflight has nothing to add"
    assert {row["state"] for row in rows.values()} == {"unplanned"} and "brief_changes" not in payload["ledger"]


def test_a_changed_requirement_leads_until_its_unit_is_replanned(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    unit = build_auth(runtime, repo, project)
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"
    edit(project / "requirements.md", "REQ-001: Sign users in.", PASSKEY)
    payload, rows = ledger(runtime, project)
    row = rows["REQ-001"]
    code = row["change"]["code"]
    assert row["state"] == "changed" and payload["ledger"]["summary"] == {"changed": 1, "unplanned": 1}
    assert row["change"] == {"code": code, "was": "REQ-001: Sign users in.", "now": PASSKEY, "source": "requirements.md#L3"}
    assert row["affects"] == {"files": ["src/auth.py"], "tests": ["tests/test_auth.py"], "units": [BILLING]}
    step = (f"requirements.md#L3 changed REQ-001: update {AUTH}/spec.md, then settle that with project-settle --change {code} "
            "--respecified. Where the user rules that nothing has to change, give --same-meaning their words in place of "
            "--respecified")
    assert payload["next_action"] == step
    assert payload["next_command"].endswith(f"project-settle --planning-dir {project.as_posix()} --change {code} --respecified")
    assert f"{step}." in [item["message"] for item in postflight(runtime, repo, project)[1]["diagnostics"]]
    lines = runtime.ledger_text.status_text({**payload, "planning_dir": "project"})
    at = lines.index(f"REQ-001 · 01-auth · changed · requirements.md#L3 · {code}")
    assert lines[at + 1:at + 4] == ["  was: REQ-001: Sign users in.", f"  now: {PASSKEY}",
                                    "  affects: src/auth.py, tests/test_auth.py, unit 02-billing"]

    respecify(project, AUTH)
    for _ in range(2):  # The second time changes nothing.
        status, result = settle(runtime, project, code)
        assert status == 0 and result["settled"] == ["REQ-001"] and result["next_action"] == replan(AUTH, "REQ-001")
    assert len(json.loads(record(project).read_text())["settled"]) == 1
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "changed" and rows["REQ-001"]["change"] == {**row["change"], "respecified": True}
    assert f"REQ-001 · 01-auth · changed (respecified) · requirements.md#L3 · {code}" in runtime.ledger_text.status_text(
        {**payload, "planning_dir": "project"})

    edit(project / "requirements.md", "Bill signed-in users.", "Bill signed-in users monthly.")
    assert ledger(runtime, project)[0]["next_action"].startswith("requirements.md#L4 changed REQ-002"), "settling leads rework"
    edit(project / "requirements.md", "Bill signed-in users monthly.", "Bill signed-in users.")

    with (unit / "sections/index.md").open("a") as index:
        index.write("\nREQ-001 keeps its section.\n")
    (unit / "traceability.md").write_text("REQ-001 is traced.\n")
    assert ledger(runtime, project)[0]["next_action"] == replan(AUTH, "REQ-001"), "its section is still the old one"
    edit(unit / "sections" / f"{SECTION}.md", "## Tests first", "Passkeys only.\n\n## Tests first")
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "invalid" and "change" not in rows["REQ-001"]


def test_only_the_users_ruling_keeps_what_was_built(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    build_auth(runtime, repo, project)
    edit(project / "requirements.md", "Sign users in.", "Signs users in.")
    code = change(runtime, project, "REQ-001")["code"]
    for empty in ("", "  ", "TBD"):
        status, result = settle(runtime, project, code, ruling=empty)
        assert status == 1 and "only they can rule" in result["error"]
    def seen() -> list:  # By the unit itself and by a plan elsewhere in the repository.
        return [runtime.mutable_inputs.verification_snapshot(project / AUTH, repo)["source_digest"],
                *(look(plan, repo) for plan in (project / AUTH, repo / "planning/fix", tmp_path / "plan")
                  for look in (runtime.direct.tree, runtime.state_first.observe_tree))]

    before = seen()
    status, result = settle(runtime, project, code, ruling="Only grammar, says the user.")
    assert seen() == before, "settling stales no receipt, nor does it count toward Direct's size"
    assert status == 0 and result["next_action"] == f"plan unit {BILLING}: /nicodeen:plan {BILLING}/spec.md"
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"
    [entry] = json.loads(record(project).read_text())["settled"]
    assert entry.pop("at") and entry == {"code": code, "id": "REQ-001", "was": "REQ-001: Sign users in.",
                                         "now": "REQ-001: Signs users in.", "same_meaning": "Only grammar, says the user."}


def test_a_rework_outlives_later_changes_until_the_plan_or_the_user_settles_it(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    planned(project, AUTH)
    brief, plain = project / "requirements.md", PASSKEY.replace("never", "not")
    edit(brief, "REQ-001: Sign users in.", PASSKEY)
    assert follow(runtime, project, "REQ-001", AUTH)["next_action"] == replan(AUTH, "REQ-001")
    assert postflight(runtime, repo, project)[0] == 0, "what is left is the unit's own work"
    assert ledger(runtime, project)[0]["next_action"] == replan(AUTH, "REQ-001")
    edit(brief, "never a password", "not a password")
    assert "respecified" not in change(runtime, project, "REQ-001")
    assert settle(runtime, project, change(runtime, project, "REQ-001")["code"], ruling="Same thing.")[0] == 0
    owed = change(runtime, project, "REQ-001")
    assert owed["respecified"] is True, "a ruling on the later wording says nothing about the earlier change"
    assert (owed["was"], owed["now"]) == ("REQ-001: Sign users in.", plain)

    folder = project / AUTH / "sections/section-09.md"
    folder.mkdir()  # A plan that cannot be read settles nothing, and status still answers.
    assert ledger(runtime, project)[1]["REQ-001"]["change"]["respecified"] is True
    folder.rmdir()
    assert settle(runtime, project, owed["code"], ruling="It already works that way.")[0] == 0
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "planning"

    edit(brief, plain, PASSKEY)
    respecify(project, AUTH)
    opened = change(runtime, project, "REQ-001")
    assert settle(runtime, project, opened["code"], touches=("REQ-001",))[0] == 0
    assert change(runtime, project, "REQ-001") == {**opened, "respecified": True}, "touching itself adds nothing"
    edit(brief, PASSKEY, plain)
    follow(runtime, project, "REQ-001", AUTH)
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "planning", "taken back before the plan followed it"


def test_a_change_is_settled_by_its_own_code_alone(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path, SOURCE + "\n## Speed\n\nPages load within two seconds.\n\n## Data\n\nStay in the EU.\n")
    brief = project / "requirements.md"
    edit(brief, "Bill signed-in users.", "Bill signed-in users monthly.")
    edit(brief, "within two seconds", "within one second")
    edit(brief, "\n## Data\n\nStay in the EU.\n", "\n## Access\n\nSupport screen readers.\n")
    payload, rows = ledger(runtime, project)
    loose, billed = payload["ledger"]["brief_changes"], rows["REQ-002"]["change"]["code"]
    assert [{key: value for key, value in item.items() if key != "code"} for item in loose] == [
        {"was": "Speed › Pages load within two seconds.", "now": "Speed › Pages load within one second.",
         "source": "requirements.md#L8"},
        {"now": "Access › Support screen readers.", "source": "requirements.md#L12"},
        {"was": "Data › Stay in the EU.", "source": "requirements.md"}]
    respecify(project, AUTH, BILLING)
    before = record(project).read_bytes()
    status, result = postflight(runtime, repo, project)
    assert status == 1 and codes(result) == ["unsettled-change"] * 4, "edited specs alone settle nothing"
    runtime.brief.keep(project, runtime.projects.read_manifest(project, []))
    assert record(project).read_bytes() == before, "nor does a postflight that passed just before the brief changed"

    left = [item["code"] for item in loose]
    for touches, error in (((), "Name each requirement the changed text touches"), (("REQ-009",), "No unit owns REQ-009")):
        status, result = settle(runtime, project, billed, left[0], touches=touches)
        assert status == 1 and result["error"].startswith(error) and record(project).read_bytes() == before
    status, result = settle(runtime, project, left[0], ruling="Fine.", touches=("REQ-001",))
    assert status == 1 and "--touches goes with --respecified" in result["error"]
    assert settle(runtime, project, billed)[0] == 0
    payload, rows = ledger(runtime, project)
    assert rows["REQ-002"]["state"] == "unplanned", "no plan to revise yet"
    assert payload["next_action"] == (
        "requirements.md#L8, requirements.md#L12, requirements.md changed text no requirement covers: ask the user which "
        "requirements it touches, add one to the manifest and a unit's spec for new work, update their specs, then settle "
        f"that with project-settle --change {left[0]} --change {left[1]} --change {left[2]} --respecified and --touches for "
        "each. Where the user rules that nothing has to change, give --same-meaning their words in place of --respecified")
    status, result = settle(runtime, project, left[0], touches=("REQ-001", "REQ-002"))
    assert status == 0 and result["settled"] == ["requirements.md#L8"], "one edit of a spec can answer several changes"
    assert [item["code"] for item in ledger(runtime, project)[0]["ledger"]["brief_changes"]] == left[1:]
    assert settle(runtime, project, *left[1:], ruling="Both hold already.")[0] == 0
    assert postflight(runtime, repo, project)[0] == 0 and "brief_changes" not in ledger(runtime, project)[0]["ledger"]
    assert [entry.get("touches") for entry in json.loads(record(project).read_text())["settled"]] == [
        None, ["REQ-001", "REQ-002"], None, None]


def test_codes_settle_in_any_order(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path, SOURCE + SPEED)
    planned(project, AUTH)
    for old, new in (("two seconds", "one second"), ("one second", "two seconds")):
        edit(project / "requirements.md", old, new)
        respecify(project, AUTH)
        owed = change(runtime, project, "REQ-001")
        [loose] = ledger(runtime, project)[0]["ledger"]["brief_changes"]
        status, result = settle(runtime, project, loose["code"], *([owed["code"]] if owed else []), touches=("REQ-001",))
        assert status == 0, result
    assert owed and change(runtime, project, "REQ-001") is None, "taken back before the plan followed it"


@pytest.mark.parametrize("mode", ["state-first", "direct"])
def test_a_unit_that_proves_only_its_tree_settles_again_after_its_rework(tmp_path, mode):
    runtime = forge()
    repo, project = specified(runtime, tmp_path, SOURCE + SPEED)
    build_auth(runtime, repo, project)
    brief, unit = project / "requirements.md", project / BILLING
    status = {"version": 1, "mode": mode, "target_dir": str(repo), "spec": "spec.md", "review": {}, "reds": [{"at": "0"}],
              "sections": {"section-01-bill": {"state": "done"}}}
    (unit / "plan.md").write_text("# Plan: bill\n")

    def suite() -> None:
        """A final suite that passed on the tree as it is."""
        tree = runtime.mutable_inputs.digest(runtime.state_first.observe_tree(unit, repo))
        status["final"] = {"source": "captured", "outcome": "passed", "tree": tree}
        (unit / "status.json").write_text(json.dumps(status))

    def rework(plan: bool = False) -> None:
        """A new plan, or a new failing check and code that passes it."""
        if plan:
            (unit / "plan.md").write_text("# Plan: bill again\n")
            return
        check = {"at": f"{(repo / 'src/billing.py').exists()}"}
        status["reds"].append(check)
        status["sections"]["section-01-bill"]["red"] = check
        (unit / "status.json").write_text(json.dumps(status))
        with (repo / "src/billing.py").open("a") as code:
            code.write("PAGE = 1\n")

    def reword(old: str, new: str) -> dict:
        """Change text no requirement covers and settle it as touching REQ-002, which leaves the unit to follow."""
        edit(brief, old, new)
        [loose] = ledger(runtime, project)[0]["ledger"]["brief_changes"]
        respecify(project, BILLING)
        assert settle(runtime, project, loose["code"], touches=("REQ-002",))[0] == 0
        owed = change(runtime, project, "REQ-002")
        assert ledger(runtime, project)[0]["next_action"] == (
            f"rework {BILLING} for the new REQ-002, from its plan or a failing check to its final suite, then settle it again "
            f"with project-settle --change {owed['code']} --respecified: its own records do not show each requirement")
        return owed

    suite()
    assert ledger(runtime, project)[0]["next_action"].startswith("project complete")
    owed = reword("within two seconds", "within one second")
    assert (owed["was"], owed["now"]) == ("Every page loads within two seconds.", "Every page loads within one second.")
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "verified"
    status["reds"][:] = [{**red, "proven": True} for red in status["reds"]]
    suite()  # It passes on what was built before, too, as does a check from then.
    code, result = settle(runtime, project, owed["code"])
    assert code == 1 and result["error"].startswith(f"{BILLING} still has the plan and failing checks it had when REQ-002")
    edit(brief, "Bill signed-in users.", "Bill signed-in users monthly.")
    respecify(project, BILLING)
    assert settle(runtime, project, change(runtime, project, "REQ-002")["code"])[0] == 0
    owed = change(runtime, project, "REQ-002")
    assert "two seconds" in owed["was"] and "monthly" in owed["now"], "a second change adds to the first"
    edit(brief, "Bill signed-in users monthly.", "Bill signed-in users.")
    follow(runtime, project, "REQ-002", BILLING)
    rework(plan=mode == "state-first")
    edit(brief, "Bill signed-in users.", "Bills signed-in users.")
    assert settle(runtime, project, change(runtime, project, "REQ-002")["code"], ruling="Grammar.")[0] == 0
    code, result = settle(runtime, project, change(runtime, project, "REQ-002")["code"])
    assert code == 1 and "Files changed after the final suite" in result["error"], "a ruling asks for no second rework"
    suite()
    owed = reword("within one second", "within two seconds")
    assert "within one second" in owed["was"], "once the unit followed it, taking it back is work too"
    rework()
    code, result = settle(runtime, project, owed["code"])
    assert code == 1 and "Files changed after the final suite" in result["error"], result
    suite()
    assert change(runtime, project, "REQ-002"), "only settling it again ends it"
    assert settle(runtime, project, owed["code"])[1]["next_action"].startswith("project complete")
    assert settle(runtime, project, owed["code"])[0] == 1
    assert runtime.state_first.final_error(unit, status, runtime.state_first.observe_tree(unit, repo)) is None, (
        "settling writes nothing the suite ran on")


def test_settling_refuses_what_it_cannot_take(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    edit(project / "requirements.md", "Bill signed-in users.", "Bill signed-in users monthly.")
    old = change(runtime, project, "REQ-002")["code"]
    edit(project / "requirements.md", "users monthly.", "users yearly.")
    edit(project / "requirements.md", "REQ-001: Sign users in.\n", "")
    respecify(project, AUTH, BILLING)
    payload, rows = ledger(runtime, project)
    before = record(project).read_bytes()
    status, result = settle(runtime, project, rows["REQ-002"]["change"]["code"], old)
    assert status == 1 and result["error"].startswith(f"No change has the code {old}. The brief may"), result
    assert result["settled"] == []

    gone = rows["REQ-001"]
    assert gone["state"] == "changed" and gone["change"] == {
        "code": gone["change"]["code"], "was": "REQ-001: Sign users in.", "source": "requirements.md"}
    status, result = settle(runtime, project, gone["change"]["code"])
    assert status == 1 and result["error"].startswith("The brief no longer holds REQ-001: drop it from the manifest")
    assert record(project).read_bytes() == before
    assert payload["next_action"] == (
        "requirements.md no longer holds REQ-001: ask the user whether to drop or restore that. Dropping it takes it out of the "
        f"manifest and {AUTH}, with what was built for it, and needs a new final suite; a unit left without requirements goes "
        "too")
    assert "next_command" not in payload
    with pytest.raises(SystemExit):
        run(runtime, "project-settle", "--planning-dir", str(project), "--change", old)


@pytest.mark.parametrize("mode", ["standard", "state-first"])
def test_a_unit_not_started_is_respecified_at_once_and_replanned_when_its_turn_comes(tmp_path, mode):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    if mode == "standard":
        planned(project, BILLING)
    else:
        (project / BILLING / "plan.md").write_text("# Plan: bill\n")
        (project / BILLING / "status.json").write_text(json.dumps({
            "version": 1, "mode": mode, "spec": "spec.md", "target_dir": str(repo), "sections": {"section-01": {"state": "pending"}}}))
    edit(project / "requirements.md", "Bill signed-in users.", "Bill signed-in users monthly.")
    payload, rows = ledger(runtime, project)
    before = record(project).read_bytes()
    status, result = settle(runtime, project, rows["REQ-002"]["change"]["code"])
    assert status == 1 and result["error"].startswith(f"{BILLING}/spec.md does not say it yet"), "next_command alone is no work"
    assert record(project).read_bytes() == before
    assert (rows["REQ-001"]["state"], rows["REQ-002"]["state"]) == ("unplanned", "changed")
    assert payload["next_action"].startswith(f"requirements.md#L4 changed REQ-002: update {BILLING}/spec.md, ")
    assert follow(runtime, project, "REQ-002", BILLING)["next_action"] == f"plan unit {AUTH}: /nicodeen:plan {AUTH}/spec.md"
    edit(project / "requirements.md", "users monthly.", "users yearly.")
    status, result = settle(runtime, project, change(runtime, project, "REQ-002")["code"])
    assert status == 1 and "does not say it yet" in result["error"], "nor does the edit that answered an earlier change"
    edit(project / "requirements.md", "users yearly.", "users monthly.")
    build_auth(runtime, repo, project)
    step = ledger(runtime, project)[0]["next_action"]
    assert step == replan(BILLING, "REQ-002") if mode == "standard" else step.startswith(f"rework {BILLING} for the new REQ-002")


@pytest.mark.parametrize("mode", ["standard", "direct"])
def test_a_unit_under_a_new_name_still_owes_its_rework(tmp_path, mode):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    if mode == "standard":
        planned(project, BILLING)
    else:
        (project / BILLING / "status.json").write_text(json.dumps({"version": 1, "mode": mode, "reds": []}))
    edit(project / "requirements.md", "Bill signed-in users.", "Bill signed-in users monthly.")
    follow(runtime, project, "REQ-002", BILLING)
    owed = change(runtime, project, "REQ-002")
    (project / BILLING).rename(project / "02-invoices")
    manifest = project / "project-manifest.md"
    manifest.write_text(manifest.read_text().replace(BILLING, "02-invoices"))
    for _ in range(2):  # Before and after postflight took the new name in.
        assert change(runtime, project, "REQ-002") == owed and owed["respecified"]
        assert postflight(runtime, repo, project)[0] == 0
    edit(project / "requirements.md", "users monthly.", "users yearly.")
    (project / "02-invoices").rename(project / "02-bills")
    manifest.write_text(manifest.read_text().replace("02-invoices", "02-bills"))
    status, result = settle(runtime, project, change(runtime, project, "REQ-002")["code"])
    assert status == 1 and result["error"].startswith("02-bills/spec.md does not say it yet")
    rows = {"REQ-001": {"unit": "01-auth"}, "REQ-002": {"unit": "02-billing"}}
    assert runtime.brief._moved(rows, {"REQ-001": "01-all", "REQ-002": "01-all"}) == rows.keys(), "two units made one"


def test_a_requirement_added_later_is_saved_before_its_unit_is_built(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    brief, manifest, spec = project / "requirements.md", project / "project-manifest.md", project / BILLING / "spec.md"
    brief.write_text(brief.read_text() + "REQ-003: Refund within a week.\n")
    manifest.write_text(manifest.read_text().replace("REQ-002", "REQ-002, REQ-003"))
    text = spec.read_text().replace("REQ-002", "REQ-002, REQ-003")
    spec.unlink()
    assert ledger(runtime, project)[0]["next_action"] == (
        f"write {BILLING}/spec.md: project postflight needs it, to take in what the manifest changed about REQ-003")
    spec.write_text(text)
    payload, rows = ledger(runtime, project)
    assert rows["REQ-003"]["state"] == "unplanned" and payload["ledger"]["findings"] == []
    assert payload["next_action"] == ("run project postflight from the repository's root, to take in what the manifest changed "
                                      "about REQ-003: until then no change to it in the brief shows")
    assert payload["next_command"].endswith(f"postflight --phase project --planning-dir {project.as_posix()} --strict")
    assert postflight(runtime, repo, project)[0] == 0
    assert ledger(runtime, project)[0]["next_action"].startswith(f"plan unit {AUTH}")
    edit(brief, "within a week", "within a day")
    assert ledger(runtime, project)[1]["REQ-003"]["state"] == "changed"


@pytest.mark.parametrize("worded", [True, False])
def test_a_requirement_that_joins_a_finished_unit_is_owed(tmp_path, worded):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    unit, manifest = project / AUTH, project / "project-manifest.md"
    (unit / "status.json").write_text('{"mode": "state-first"}')
    if worded:  # Else asked for in the chat alone.
        edit(project / "requirements.md", "users.\n", "users.\nREQ-003: Sign users out.\n")
    edit(manifest, "REQ-001", "REQ-001, REQ-003")
    edit(unit / "spec.md", "REQ-001", "REQ-001, REQ-003")
    status, result = postflight(runtime, repo, project)
    assert status == 1 and "status.json must be a regular file" in result["error"], "a record it cannot read is named"
    (unit / "status.json").write_text(json.dumps({"version": 1, "mode": "direct", "reds": [], "review": {}, "target_dir": str(repo),
                                                  "final": {"source": "captured", "outcome": "passed"}}))
    assert postflight(runtime, repo, project)[0] == 0
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "untracked" and "was" not in rows["REQ-003"]["change"]
    assert rows["REQ-003"]["change"].get("now") == ("REQ-003: Sign users out." if worded else None)
    assert payload["next_action"].startswith(f"rework {AUTH} for the new REQ-003")

    assert settle(runtime, project, rows["REQ-003"]["change"]["code"], ruling="It has that already.")[0] == 0
    for old, new in (("REQ-001, REQ-003", "REQ-001, REQ-003, REQ-002"), ("| REQ-002 |", "| REQ-004 |")):
        edit(manifest, old, new)  # Another unit's requirement moves in.
    edit(unit / "spec.md", "REQ-003", "REQ-003, REQ-002")
    edit(project / BILLING / "spec.md", "REQ-002", "REQ-004")
    assert "about REQ-002, REQ-004: until" in ledger(runtime, project)[0]["next_action"]
    assert postflight(runtime, repo, project)[0] == 0
    assert ledger(runtime, project)[0]["next_action"].startswith(f"rework {AUTH} for the new REQ-002")
    respecify(project, BILLING)
    (project / BILLING / "status.json").write_text((unit / "status.json").read_text())
    for old, new in ((", REQ-002 |", " |"), ("| REQ-004 |", "| REQ-004, REQ-002 |")):
        edit(manifest, old, new)
    assert change(runtime, project, "REQ-002") is None, "what one unit owes is no measure for another"
    assert "about REQ-002: until" in ledger(runtime, project)[0]["next_action"]
    for old, new in (("| REQ-004, REQ-002 |", "| REQ-004 |"), ("REQ-001, REQ-003 |", "REQ-001, REQ-003, REQ-002 |")):
        edit(manifest, old, new)
    assert settle(runtime, project, change(runtime, project, "REQ-002")["code"], ruling="Built before the move.")[0] == 0
    edit(manifest, "REQ-001, REQ-003, REQ-002", "REQ-001, REQ-002")
    if worded:
        edit(project / "requirements.md", "REQ-003: Sign users out.\n", "")
    assert "about REQ-003: until" in ledger(runtime, project)[0]["next_action"], "back again, it would be new work"


def test_formatting_and_order_are_no_change(tmp_path):
    source = ("# Shop\n\n## 2.1 Sales\n\n1. REQ-001: Sign users in.\n2. REQ-002: Bill signed-in users.\n\nPages are fast. They "
              "stay fast.\n\nData stays in the EU.\n\n| Id | Who |\n| --- | --- |\n| REQ-001 | all |\n\n## Notes\n\n**2. Tone**\n\n"
              "__Never__ shout.\n")
    runtime = forge()
    repo, project = specified(runtime, tmp_path, source)
    (project / "requirements.md").write_bytes((  # As text, Windows would write every line's end twice.
        "# Shop\r\n\r\n3.1. Sales\r\n---\r\n\r\n| Id | Who |\r\n|:--|--:|\r\n| `REQ-001` | all |\r\n\r\nPages are fast.\r\n\r\n"
        "They stay fast.\r\n\r\nData stays in the\r\nEU.\r\n\r\n- [x] REQ-002: Bill\r\n  signed-in   users.\r\n"
        "- [ ] REQ-001: **Sign** users in.\r\n\r\n## **Notes**\r\n\r\n**3. Tone**\r\n\r\nNever shout.\r\n").encode())
    payload, rows = ledger(runtime, project)
    assert {row["state"] for row in rows.values()} == {"unplanned"} and "brief_changes" not in payload["ledger"]
    assert postflight(runtime, repo, project)[0] == 0


def test_text_moved_under_something_else_is_changed(tmp_path):
    runtime = forge()
    source = ("# Shop\n\n## Now\n\nREQ-001: Sign users in.\n\n### REQ-002 Export\n\nIn scope:\n\n- CSV\n- PDF\n\nOut of scope:\n\n"
              "- Excel\n\n## Notes\n\nBe quick.\n\nBe kind.\n")
    repo, project = specified(runtime, tmp_path, source)
    brief = project / "requirements.md"
    brief.write_text(source + "\n## Search\n\n### Filters\n\nREQ-003: Filter by price.\n")
    payload, rows = ledger(runtime, project)
    assert "change" not in rows["REQ-001"] and "brief_changes" not in payload["ledger"], "a new requirement and its headings"

    def shown(old: str, new: str) -> tuple[dict, list[tuple]]:
        """What moving or renaming shows: each requirement's old and new text, then the text no requirement covers."""
        brief.write_text(source.replace(old, new))
        assert brief.read_text() != source
        payload, rows = ledger(runtime, project)
        return ({req_id: (row["change"]["was"], row["change"]["now"]) for req_id, row in rows.items() if "change" in row},
                [(item.get("was"), item.get("now")) for item in payload["ledger"].get("brief_changes", [])])

    assert shown("- PDF\n\nOut of scope:\n\n", "\nOut of scope:\n\n- PDF\n") == (
        {"REQ-002": ("REQ-002 › In scope: › PDF", "REQ-002 › Out of scope: › PDF")}, [])
    assert change(runtime, project, "REQ-002")["source"] == "requirements.md#L15", "the line that moved, no other"
    assert shown("REQ-001: Sign", "## Later\n\nREQ-001: Sign")[0].keys() == {"REQ-001", "REQ-002"}
    assert shown("REQ-001: Sign", "**Later**\n\nREQ-001: Sign") == (
        {"REQ-001": ("Now › REQ-001: Sign users in.", "Now › **Later** › REQ-001: Sign users in.")}, [])
    renamed = shown("## Now", "## First")[0]
    assert renamed["REQ-001"] == ("Now › REQ-001: Sign users in.", "First › REQ-001: Sign users in.")
    step = ledger(runtime, project)[0]["next_action"]
    assert renamed.keys() == {"REQ-001", "REQ-002"} and all(change(runtime, project, req_id)["code"] in step for req_id in renamed), (
        "one edit above many requirements asks once")
    assert shown("## Notes", "## Ideas") == ({}, [("Notes › Be quick. Be kind.", "Ideas › Be quick. Be kind.")])
    assert shown("Be quick.", "**No cookies**\n\nBe quick.")[1], "a constraint in bold shows too"
    assert shown("Be quick.\n\nBe kind.\n", "Be kind.\n\nBe quick.\n") == ({}, [])
    headless = "Be quick, always.\n\n" + source.partition("\n\n")[2]
    record(project).unlink()
    brief.write_text(headless)
    assert postflight(runtime, repo, project)[0] == 0
    brief.write_text(headless.removeprefix("Be quick, always.\n\n") + "\n## Data\n\nStay in the EU.\n")
    assert [(item.get("was"), item.get("now")) for item in ledger(runtime, project)[0]["ledger"]["brief_changes"]] == [
        (None, "Data › Stay in the EU."), ("Be quick, always.", None)], "two edits, both shown at once"


@pytest.mark.parametrize(("own", "left"), [
    ("- REQ-001: Sign users in.", "- REQ-002: Bill users (see REQ-001)."),
    ("- **Sign-in (REQ-001):** Users sign in.", "- REQ-002: Bill users.\n\nInvoices follow REQ-001.")])
def test_a_requirement_others_still_name_is_gone_with_its_own_text(tmp_path, own, left):
    runtime = forge()
    repo, project = specified(runtime, tmp_path, f"# Shop\n\n{own}\n{left}\n")
    edit(project / "requirements.md", f"{own}\n", "")
    payload, rows = ledger(runtime, project)
    assert "now" not in rows["REQ-001"]["change"]
    assert payload["next_action"].startswith("requirements.md no longer holds REQ-001: ask the user whether to drop ")


def test_a_changed_spec_sends_its_section_back_to_the_plan(tmp_path):
    runtime = forge()
    repo, project = project_repo(tmp_path)
    unit = build_auth(runtime, repo, project)
    edit(unit / "spec.md", "REQ-001: Strip label edge whitespace", "REQ-001: Never strip whitespace")
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "invalid" and "spec" in rows["REQ-001"]["sections"][0]["changed_contract"]
    assert payload["next_action"] == (f"revise {AUTH}'s plan for its changed spec.md and build again what that touches in "
                                      f"{SECTION}, then record it again")


def test_a_change_shows_even_where_a_section_file_is_gone(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    unit = build_auth(runtime, repo, project)
    edit(project / "requirements.md", "REQ-001: Sign users in.", PASSKEY)
    (unit / "sections" / f"{SECTION}.md").unlink()
    assert ledger(runtime, project)[1]["REQ-001"]["state"] == "changed"


def test_a_unit_that_cannot_be_read_is_repaired_before_its_change_is_settled(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    build_auth(runtime, repo, project)
    (project / BILLING / "status.json").write_text("{")
    edit(project / "requirements.md", "Bill signed-in users.", "Bill signed-in users monthly.")
    payload, rows = ledger(runtime, project)
    assert rows["REQ-002"]["state"] == "changed" and payload["next_action"].startswith(f"repair unit {BILLING}'s records")
    edit(project / "project-manifest.md", "REQ-001", "REQ-001, REQ-003")
    assert ledger(runtime, project)[0]["next_action"] == payload["next_action"], "a postflight could not pass before that"


def test_a_copy_of_the_project_reads_its_own_brief(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    session = project / ".zagrosi-project/session.json"
    session.write_text(json.dumps({"initial_file": str(project / "requirements.md"), "depth_mode": "lean"}))
    copy = shutil.copytree(repo, tmp_path / "worktree") / project.relative_to(repo)
    edit(copy / "requirements.md", "REQ-001: Sign users in.", PASSKEY)
    assert change(runtime, copy, "REQ-001")["now"] == PASSKEY and change(runtime, project, "REQ-001") is None
    (copy / "requirements.md").rename(copy / "brief.md")
    edit(copy / "project-manifest.md", '"requirements.md"', '"brief.md"')
    assert change(runtime, copy, "REQ-001")["now"] == PASSKEY, "nor another copy's once its own has a new name"


def test_a_project_without_saved_wording_makes_no_claim(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    record(project).unlink()
    (project / BILLING / "status.json").write_text('{"version": 1, "mode": "direct", "reds": []}')
    edit(project / "requirements.md", "REQ-001: Sign users in.", PASSKEY)
    payload, rows = ledger(runtime, project)
    assert rows["REQ-001"]["state"] == "unplanned" and payload["ledger"]["findings"] == []
    assert payload["next_action"].startswith(f"plan unit {AUTH}")
    assert settle(runtime, project, "0" * 8)[1]["error"].startswith("No wording of the brief is saved yet")
    assert postflight(runtime, repo, project)[0] == 0
    assert json.loads(record(project).read_text())["requirements"]["REQ-001"]["wording"] == [["", PASSKEY]]
    assert change(runtime, project, "REQ-002") is None, "what a unit was built from before that is not owed"


@pytest.mark.parametrize("damage", [
    "{", '{"version": 1}', '{"source": "a", "requirements": {}, "loose": [{}], "specs": {}, "settled": []}',
    '{"source": "a", "requirements": {"REQ-001": {"wording": [], "stated": true, "rework": {"made": {}}}}, "loose": [], '
    '"specs": {}, "settled": []}', "folder", "link"])
def test_a_damaged_record_is_repaired_before_anything_else(tmp_path, damage):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    record(project).unlink()
    if damage == "folder":
        record(project).mkdir()
    elif damage == "link":
        record(project).symlink_to(project / "nowhere.json")
    else:
        record(project).write_text(damage)
    edit(project / "requirements.md", "REQ-001: Sign users in.", PASSKEY)
    payload, _ = ledger(runtime, project)
    [finding] = payload["ledger"]["findings"]
    assert finding["code"] == "brief-not-compared"
    assert finding["message"].endswith("Delete it only if the user rules that nothing planned or built has to change.")
    assert payload["next_action"].startswith("repair the project manifest: The saved wording of the brief cannot be read")
    assert postflight(runtime, repo, project)[0] == 1, "it never passes over changes it could not see"
    assert settle(runtime, project, "0" * 8)[0] == 1


def test_a_brief_that_is_gone_is_named(tmp_path):
    runtime = forge()
    repo, project = specified(runtime, tmp_path)
    (project / "requirements.md").rename(project / "brief-2.md")
    payload, _ = ledger(runtime, project)
    assert payload["next_action"].startswith("repair the project manifest: The brief requirements.md is gone: restore it")
    assert postflight(runtime, repo, project)[0] == 1


def owned(brief, text: str) -> dict[str, list[str]]:
    """Each passage's text, after what it stands under, by the ids it states or else names, "" for none. What stands
    under those ids' own line loses them here."""
    texts: dict[str, list[str]] = {}
    for passage in brief.passages(text):
        for req_id in sorted(passage.ids | passage.named) or [""]:
            place = passage.under.removeprefix(req_id).removeprefix(" › ") if req_id else passage.under
            texts.setdefault(req_id, []).append(" › ".join(filter(None, (place, passage.text))))
    return texts


BRIEF = """# Shop

Prices include tax.

## Accounts

- REQ-001: Sign users in.

  - Sessions last a day.

  > Kept > 30 days.
- REQ-002: Bill users (see REQ-001).
- [ ] REQ-003: Allow sign-in only for identities that
  REQ-002 linked.
  - REQ-010: Press [x] to offer passkeys.
  - Never by email.

## 2.1 REQ-004 Export

Users export CSV.
REQ-004 also covers credit notes, as REQ-001 does.

```csv
# id,total
```

### Format

UTF-8 only.

## Later

| Level | Id | Rule |
| --- | --- | --- |
| Must | REQ-005 | Refunds take two days, unlike REQ-004 |
| May | REQ-006 | Refunds in cash |

REQ-007: Search.
REQ-008: Sort
results by date.

> **REQ-009**, **REQ-011**: keep > 90% working
> offline.

REQ-007 and REQ-008 share one index.
<!-- REQ-012: later -->

## Style

Be brief.
"""


def test_each_requirement_keeps_its_own_text():
    brief = forge().brief
    shared, offline = "REQ-007 and REQ-008 share one index.", "**REQ-009**, **REQ-011**: keep > 90% working offline."
    assert owned(brief, BRIEF) == {
        "REQ-001": ["Accounts › REQ-001: Sign users in.", "Sessions last a day.", "Kept > 30 days."],
        "REQ-002": ["Accounts › REQ-002: Bill users (see REQ-001)."],
        "REQ-003": ["Accounts › REQ-003: Allow sign-in only for identities that REQ-002 linked.", "Never by email."],
        "REQ-004": ["REQ-004 Export", "Users export CSV. REQ-004 also covers credit notes, as REQ-001 does.",
                    "```csv # id,total ```", "Format › UTF-8 only."],
        "REQ-005": ["Later › | Must | REQ-005 | Refunds take two days, unlike REQ-004 |"],
        "REQ-006": ["Later › | May | REQ-006 | Refunds in cash |"],
        "REQ-007": ["Later › REQ-007: Search.", f"Later › {shared}"],
        "REQ-008": ["Later › REQ-008: Sort results by date.", f"Later › {shared}"],
        "REQ-009": [f"Later › {offline}"],
        "REQ-010": ["REQ-003 › REQ-010: Press [x] to offer passkeys."],
        "REQ-011": [f"Later › {offline}"],
        "": ["Shop", "Prices include tax.", "Later › | Level | Id | Rule |", "Style › Be brief."],
    }
    assert [(passage.first, passage.last) for passage in brief.passages(BRIEF)][:3] == [(1, 1), (3, 3), (7, 7)]


@pytest.mark.parametrize(("text", "texts"), [
    ("## Now\n\nREQ-001: Sign in\n\n## Later\n\nREQ-002: Bill", {
        "REQ-001": ["Now › REQ-001: Sign in"], "REQ-002": ["Later › REQ-002: Bill"]}),
    ("REQ-001 Sign in\nREQ-002 Bill users", {"REQ-001": ["REQ-001 Sign in"], "REQ-002": ["REQ-002 Bill users"]}),
    ("[REQ-001] Sign in\n[REQ-002] Bill", {"REQ-001": ["[REQ-001] Sign in"], "REQ-002": ["[REQ-002] Bill"]}),
    ("REQ-001. Sign in\nREQ-002 (must): bill", {"REQ-001": ["REQ-001. Sign in"], "REQ-002": ["REQ-002 (must): bill"]}),
    ("REQ-001: Allow what\nREQ-002 linked, or (see\nREQ-003) what it did", {
        "REQ-001": ["REQ-001: Allow what REQ-002 linked, or (see REQ-003) what it did"]}),
    ("## REQ-001 Accounts\n\n- Offer passkeys (REQ-002)\n- Never by email", {
        "REQ-001": ["REQ-001 Accounts", "Offer passkeys (REQ-002)", "Never by email"],
        "REQ-002": ["REQ-001 › Offer passkeys (REQ-002)"]}),
    ("REQ-001: Sign in.\n- with a passkey\n- or a link\n\nBe quick.", {
        "REQ-001": ["REQ-001: Sign in.", "with a passkey", "or a link"], "": ["Be quick."]}),
    ("## REQ-001 Export\n\nIn scope:\n\n- CSV\n\nNot now:\n- PDF", {
        "REQ-001": ["REQ-001 Export", "In scope: › CSV", "Not now: › PDF"]}),
    ("> Kinds:\n>\n> - a passkey\n\n- a link", {"": ["Kinds: › a passkey", "a link"]}),
    ("In scope:\nREQ-001: Sign in.\nREQ-002: Bill.\nLater:\nREQ-003: Export.", {
        "REQ-001": ["In scope: › REQ-001: Sign in."], "REQ-002": ["In scope: › REQ-002: Bill."],
        "REQ-003": ["Later: › REQ-003: Export."]}),
    ("**Now**\n\nREQ-001: Sign in\n\n**Later**\n\nThese wait.\n\nREQ-002: Bill", {
        "REQ-001": ["**Now** › REQ-001: Sign in"], "REQ-002": ["**Later** › REQ-002: Bill"], "": ["**Later** › These wait."]}),
    ("In scope\n- CSV\nOut of scope\n- PDF\n\nPay by card.\n- Visa", {
        "": ["In scope › CSV", "Out of scope › PDF", "Pay by card.", "Visa"]}),
    ("- REQ-001: Export\n\n  In scope:\n\n  - CSV\n\n  Out of scope:\n\n  - PDF\n- REQ-002: Bill", {
        "REQ-001": ["REQ-001: Export", "In scope: › CSV", "Out of scope: › PDF"], "REQ-002": ["REQ-002: Bill"]}),
    ("- REQ-001: Sign in\n\n  **Acceptance criteria:**\n\n  - Lasts a day\n\n- REQ-002: Bill", {
        "REQ-001": ["REQ-001: Sign in", "**Acceptance criteria:** › Lasts a day"], "REQ-002": ["REQ-002: Bill"]}),
    ("**REQ-001: Sign in**\n\n**Done when**\n\n- It lasts\n\n**Details**\n\nDaily.\n\n**REQ-002: Bill**\n\n**Details**\n\nPaid.", {
        "REQ-001": ["**REQ-001: Sign in**", "**Done when** › It lasts", "**Details** › Daily."],
        "REQ-002": ["**REQ-002: Bill**", "**Details** › Paid."]}),
    ("REQ-001: Sign in.\n\nDone when:\n\n- It lasts\n\nREQ-002: Bill.\n\nDone when:\n\nIt is paid.\n\nREQ-003: Export.", {
        "REQ-001": ["REQ-001: Sign in.", "Done when: › It lasts"], "REQ-002": ["REQ-002: Bill.", "Done when: › It is paid."],
        "REQ-003": ["REQ-003: Export."]}),
    ("REQ-001: Sign in.\n\nRisks:\n\n- Late\n\n## Phase 2\n\nRisks:\n\n- Early\n\nREQ-002: Bill.\n\nRisks:\n\n- Never", {
        "REQ-001": ["REQ-001: Sign in."], "": ["Risks: › Late", "Phase 2 › Risks: › Early"],
        "REQ-002": ["Phase 2 › REQ-002: Bill.", "Phase 2 › Risks: › Never"]}),
    ("- REQ-001: Sign\nin daily.\n\n  Or weekly.\n\n**Pay on time.**\n\nREQ-002: Bill", {
        "REQ-001": ["REQ-001: Sign in daily.", "Or weekly."], "": ["**Pay on time.**"], "REQ-002": ["REQ-002: Bill"]}),
    ("**Now**\n\n### REQ-001: Sign in\n\nDaily.\n\n**Later**\n\n### REQ-002: Bill", {
        "REQ-001": ["**Now** › REQ-001: Sign in", "Daily."], "REQ-002": ["**Later** › REQ-002: Bill"]}),
    ("- **Sign-in (REQ-001):** Use a passkey.\n- REQ-002: Bill", {
        "REQ-001": ["**Sign-in (REQ-001):** Use a passkey."], "REQ-002": ["REQ-002: Bill"]}),
    ("REQ-001 users sign in\nREQ-002 users pay\nby card", {
        "REQ-001": ["REQ-001 users sign in"], "REQ-002": ["REQ-002 users pay by card"]}),
    ("## REQ-001 Checkout\n\n1. Charge\n2. Reserve\n\n## Goals\n\n1. REQ-002: Bill\n2. Export (REQ-003)", {
        "REQ-001": ["REQ-001 Checkout", "1) Charge", "2) Reserve"], "REQ-002": ["Goals › REQ-002: Bill"],
        "REQ-003": ["Goals › Export (REQ-003)"]}),
    ("Now:\n- REQ-001: Sign\n  in daily\nor weekly.\n- REQ-002: Bill.\nLater:\nThese wait.\n- REQ-003: Export.", {
        "REQ-001": ["Now: › REQ-001: Sign in daily or weekly."], "REQ-002": ["Now: › REQ-002: Bill."],
        "": ["Later: › These wait."], "REQ-003": ["Later: › REQ-003: Export."]}),
    ("**REQ-001: Sign in**\nDaily.\nDone when:\n- It lasts\n**REQ-002: Bill**\nDone when:\n- It is paid", {
        "REQ-001": ["**REQ-001: Sign in**", "Daily.", "Done when: › It lasts"],
        "REQ-002": ["**REQ-002: Bill**", "Done when: › It is paid"]}),
    ("- REQ-001: Sign in\n  ---\n  Daily.", {"REQ-001": ["REQ-001: Sign in", "Daily."]}),
    ("---\nstatus: draft\n---\n\n# Shop\n\nREQ-001: Sign in", {"": ["status: draft", "Shop"], "REQ-001": ["REQ-001: Sign in"]}),
    ("**REQ-001 — Sign in**\n\nUse a passkey.\n\n**REQ-002 — Bill**\n\nMonthly.\n\n**Pay on time.**\n\n# Notes\n\nBe quick.", {
        "REQ-001": ["**REQ-001 — Sign in**", "Use a passkey."],
        "REQ-002": ["**REQ-002 — Bill**", "Monthly.", "**Pay on time.**"], "": ["Notes", "Be quick."]}),
    ("REQ-001:\n\nSign in.\n\nREQ-002:\n\nBill.", {"REQ-001": ["REQ-001:", "Sign in."], "REQ-002": ["REQ-002:", "Bill."]}),
    ("REQ-001 Accounts\n===\n\nSign in.\n\nSales (REQ-002)\n---\n\nBill.\n\nREQ-003 Export\n===\n\nCSV.", {
        "REQ-001": ["REQ-001 Accounts", "Sign in.", "Sales (REQ-002)", "REQ-002 › Bill."],
        "REQ-002": ["REQ-001 › Sales (REQ-002)", "Bill."],
        "REQ-003": ["REQ-003 Export", "CSV."]}),
    ("## 1.0 Release\n\nREQ-001: Sign in\n\n## 2.3 Billing\n\nREQ-002: Bill\n\n### Never by post", {
        "REQ-001": ["1.0 Release › REQ-001: Sign in"], "REQ-002": ["Billing › REQ-002: Bill"], "": ["Billing › Never by post"]}),
    ("## Not by post\n\n- …\n\n## REQ-001", {"": ["Not by post"], "REQ-001": ["REQ-001"]}),
    ("## Billing for REQ-001\n\nMonthly.\n\n- In euros", {
        "REQ-001": ["Billing for REQ-001 › Monthly.", "Billing for REQ-001 › In euros"]}),
    ("- ```json\n  REQ-001\n  ```\n- REQ-002: Bill\n\nREQ-003: Export", {
        "REQ-001": ["```json REQ-001 ```"], "REQ-002": ["REQ-002: Bill"], "REQ-003": ["REQ-003: Export"]}),
    ("- REQ-001: Reply\n  ```json\n  {}\n- REQ-002: Bill", {"REQ-001": ["REQ-001: Reply ```json {}"], "REQ-002": ["REQ-002: Bill"]}),
    ("Level | Id | Rule\n--- | --- | ---\nMust | REQ-001 | As REQ-002\nMay | REQ-002 | In cash", {
        "REQ-001": ["Must | REQ-001 | As REQ-002"], "REQ-002": ["May | REQ-002 | In cash"], "": ["Level | Id | Rule"]}),
    ("-\n  REQ-001: Sign in\n\n  Daily.\n\n1. - REQ-002: Bill\n\n     Monthly.", {
        "REQ-001": ["REQ-001: Sign in"], "REQ-002": ["REQ-002: Bill", "Monthly."], "": ["Daily."]}),
])
def test_common_ways_to_write_a_requirement(text, texts):
    assert owned(forge().brief, text) == texts


def written(groups: dict[str, dict[str, tuple[str, dict[str, list[str]]]]], group: str, requirement: str, part: str, gap: str) -> str:
    """A brief in one style: requirements in groups, each with the lists under its captions."""
    lines, pad = [], "  " if requirement.startswith("- ") else ""
    for name, requirements in groups.items():
        lines.append(group.format(name))
        for req_id, (says, parts) in requirements.items():
            lines.append(requirement.format(id=req_id, says=says))
            for caption, items in parts.items():
                lines.extend([pad + part.format(caption), "\n".join(f"{pad}- {item}" for item in items)])
    return "# Shop\n\n" + gap.join(lines) + "\n"


def test_text_moved_between_a_requirement_and_the_rest_of_the_brief_is_changed():
    brief = forge().brief
    base = "# Shop\n\nShow prices with tax.\n\n{}## REQ-001: Search\n\n{}## REQ-002: Checkout\n\n- REQ-003: Pay\n{}- Be quick.\n"
    limit = "Results load within one second.\n\n"
    before, after = (brief.wordings(brief.passages(text), ["REQ-001", "REQ-002", "REQ-003"]) for text in (
        base.format("", limit, ""), base.format(limit, "", "")))
    for old, new in ((before, after), (after, before)):
        changed, loose = brief.differences(copy.deepcopy(old), copy.deepcopy(new))
        assert changed.keys() == {"REQ-001"} and loose, "what held for one page holds for all, or the other way round"
    pay = "## Now\n\nREQ-001: Pay by card.\n\nNot now:\n\n- PayPal\n{}\nREQ-002: Bill.\n\nNot now:\n\n- Tax\n\n## Later\n\nNot now:\n\n- Cash\n"
    flat = pay.replace("## Now\n\n", "").replace("## Later\n\n", "**Everywhere**\n\n")
    for text in (pay, flat):
        saved, moved = (brief.wordings(brief.passages(item), ["REQ-001", "REQ-002"]) for item in (
            text.format(""), text.format("").replace("- PayPal\n", "- Points\n").replace("- Cash", "- Cash\n- PayPal")))
        assert any(brief.differences(saved, moved)), "from one requirement's list to everyone's"
    nested = brief.wordings(brief.passages(base.format("", limit, "").replace("- Be", "  - Be")), ["REQ-001", "REQ-002", "REQ-003"])
    assert "REQ-003" in brief.differences(copy.deepcopy(before), nested)[0]


def test_every_common_style_shows_what_changed_and_nothing_else():
    brief = forge().brief
    base = {"Now": {"REQ-001": ("Sign in", {"Done when": ["It lasts a day", "It ends at noon"], "In scope": ["Passkeys", "Links"],
                                            "Out of scope": ["Passwords"]}),
                    "REQ-002": ("Bill users", {"Done when": ["It is monthly"]})},
            "Later": {"REQ-003": ("Export orders", {})}}
    ids = ["REQ-001", "REQ-002", "REQ-003"]

    def edited(change) -> dict:
        groups = copy.deepcopy(base)
        return change(groups, groups["Now"]["REQ-001"][1], groups["Now"]["REQ-002"][1]) or groups

    edits = {
        "a rewording": (edited(lambda g, one, two: g["Now"].update({"REQ-002": ("Bill users weekly", two)})), {"REQ-002"}),
        "a criterion reworded": (edited(lambda g, one, two: two["Done when"].__setitem__(0, "It is weekly")), {"REQ-002"}),
        "a criterion moved": (edited(lambda g, one, two: two["Done when"].append(one["Done when"].pop())), {"REQ-001", "REQ-002"}),
        "scope moved": (edited(lambda g, one, two: one["Out of scope"].append(one["In scope"].pop())), {"REQ-001"}),
        "a requirement moved": (edited(lambda g, one, two: g["Later"].update({"REQ-002": g["Now"].pop("REQ-002")})), {"REQ-002"}),
        "a group renamed": (edited(lambda g, one, two: {"Now": g["Now"], "Never": g["Later"]}), {"REQ-003"}),
        "one added": (edited(lambda g, one, two: g["Now"].update({"REQ-009": ("Search", {"Done when": ["It is fast"]})})), set()),
        "one put first": (edited(lambda g, one, two: {**g, "Now": {"REQ-009": ("Search", {"Done when": ["It is fast"]}), **g["Now"]}}), set()),
        "another order": (edited(lambda g, one, two: one["Done when"].reverse() or {**g, "Now": dict(reversed(g["Now"].items()))}), set()),
    }
    styles = itertools.product(
        ("## {}", "**{}**", "{}:"), ("### {id}: {says}", "### {says} ({id})", "**{id}: {says}**", "{id}: {says}.", "- {id}: {says}.",
                                     "- **{says} ({id}):** yes."), ("{}:", "**{}**", "**{}:**"), ("\n\n", "\n"))
    for style in styles:
        saved = brief.wordings(brief.passages(written(base, *style)), ids)
        for name, (groups, shows) in edits.items():
            changed, loose = brief.differences(copy.deepcopy(saved), brief.wordings(brief.passages(written(groups, *style)), ids))
            # Under a plain paragraph, a caption no other requirement of its group has may be about anything.
            anyones = style[1] == "{id}: {says}." and name in {"scope moved", "a requirement moved"}
            assert bool(loose) == anyones and set(changed) == (set() if anyones and name == "scope moved" else shows), (name, style)


def test_a_requirement_only_named_among_anothers_text_follows_that_text(tmp_path):
    runtime = forge()
    source = "# Shop\n\nREQ-001: Sign users in; REQ-002 then bills them.\n"
    repo, project = specified(runtime, tmp_path, source)
    edit(project / "requirements.md", "then bills them", "bills them monthly")
    rows = ledger(runtime, project)[1]
    assert rows["REQ-001"]["state"] == rows["REQ-002"]["state"] == "changed"


def test_an_excerpt_shows_every_change():
    brief = forge().brief
    old = " ".join(f"w{n}" for n in range(200))
    was, now = brief.excerpt([("", "Same."), ("", old)], [("", old.replace("w50 ", "one ").replace("w150 ", "two ")), ("", "Same.")])
    assert was == "… w44 w45 w46 w47 w48 w49 w50 w51 w52 w53 w54 w55 w56 … w144 w145 w146 w147 w148 w149 w150 w151 w152 w153 w154 w155 w156 …"
    assert now == was.replace("w50 ", "one ").replace("w150 ", "two ")
    was, now = brief.excerpt([("", "Sign in.")], [("", old)])
    assert was == "Sign in." and now.endswith("w79 … (120 more words)")
    assert brief.excerpt([("Now", "Sign in."), ("Now", "Daily.")], [("Now", "Sign in.")]) == ("Now › Sign in. Daily.", "Now › Sign in.")
    assert brief.excerpt([("", "Sign in.")], []) == ("Sign in.", None)


def test_the_docs_explain_a_changed_requirement():
    guide = (ROOT / "docs/project-ledger.md").read_text(encoding="utf-8")
    assert "| `changed` |" in guide and "project-settle" in guide and "--touches" in guide
    assert forge().artifacts.PROJECT_BRIEF_FILE in guide
    skill = " ".join((ROOT / "skills/project/SKILL.md").read_text(encoding="utf-8").split())
    assert "changed requirement" in skill and "only if the user rules that the meaning is the same" in skill
