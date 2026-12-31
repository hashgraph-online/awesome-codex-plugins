"""After review changes a design, the contract follows it through a recorded amendment that keeps every check bound."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta
import json
import sys

import pytest

from forge_test_helpers import DETACHED_POSIX_ONLY, simulate_detached_host
from test_compact_plan import SECTION, forge, invoke
from test_compatibility_workflows import record, setup, verify, workspace, write_checks
from test_state_first import cli, ready, write_workspace

REASON = "Review: the isinstance guard rejects str subclasses, so normalize accepts any str."
STEP = ("from", "to", "amended_at")
SECOND = "section-02-export"


def edit_contract(planning, old="Modify `normalize", new="After review, modify `normalize"):
    section = planning / "sections" / f"{SECTION}.md"
    text = section.read_text()
    assert old in text
    section.write_text(text.replace(old, new))


def amend(forge, capsys, planning, *args, section=SECTION):
    return invoke(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", section,
                  "--stage", "amended", *args)


def progress(forge, capsys, planning, stage, *args, section=SECTION):
    return invoke(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", section,
                  "--stage", stage, *args)


def saved_pair(forge, planning):
    return json.loads(forge.compatibility.receipt_path(planning, SECTION).read_text())


def amended_events(planning):
    path = planning / "implementation/nicodeen-progress.json"
    return [event for event in json.loads(path.read_text())["events"] if event["stage"] == "amended"]


def with_dependent(planning, target):
    """Adds SECOND, a copy of SECTION over src/exports.py that depends on it, before anything is activated."""
    index = planning / "sections/index.md"
    metadata, body = index.read_text().split("END_FORGE_META -->\n", 1)
    first = planning / "sections" / f"{SECTION}.md"
    (planning / "codex-plan.md").write_text(metadata + "END_FORGE_META -->\n" + first.read_text())
    index.write_text(body.replace("END_MANIFEST", f"{SECOND}\nEND_MANIFEST") + f"\n{SECOND} depends on {SECTION}\n")
    (planning / "sections" / f"{SECOND}.md").write_text(
        first.read_text().replace("labels.py", "exports.py").replace("tests/callers.py", "tests/export_callers.py"))
    (target / "src/exports.py").write_text("def normalize(value):\n    return value\n")


def verify_second(forge, capsys, planning, target, stage):
    return invoke(forge, capsys, "implement-verify", "--planning-dir", str(planning), "--target-dir", str(target),
                  "--section", SECOND, "--stage", stage, "--", sys.executable, "-B", "tests/export_callers.py")


def held(planning_dir):
    """A capture holds the verification lock, so only refusals that need no lock can answer."""
    raise TimeoutError("Timed out waiting for state lock: .mutable-state.lock")


def started(forge, capsys, root):
    """A required section with a passing baseline and candidate."""
    planning, target = workspace(root)
    assert setup(forge, capsys, planning, target)[0] == 0
    write_checks(target)
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    (target / "src/labels.py").write_text("def normalize(value):\n    return value.strip()\n")
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0
    return planning, target


def test_review_driven_contract_change_is_recorded_and_rechecked(forge, tmp_path, capsys):
    # Replays the first-task run of 2026-12-03: review changed the guard, and the contract could not follow.
    planning, target = started(forge, capsys, tmp_path)
    edit_contract(planning)
    code, payload = verify(forge, capsys, planning, target, "candidate")
    assert code == 1 and f"--section {SECTION} --stage amended --reason '<finding>'" in payload["error"], payload
    code, payload = amend(forge, capsys, planning, "--reason", f" {REASON} ")
    assert code == 0, payload
    event = payload["event"]
    assert (event["stage"], event["reason"]) == ("amended", REASON)
    pair = saved_pair(forge, planning)
    [entry] = pair["amendments"]
    assert entry["finding"] == REASON and entry["from"] == pair["contract_digest"] != entry["to"]
    assert event["compatibility"] == {key: entry[key] for key in STEP}
    assert pair["baseline"]["outcome"] == "passed"
    assert "amended contract" in forge.resume.resume_brief(planning, SECTION, target_dir=target)["next_action"]
    code, payload = record(forge, capsys, planning, target)
    assert code == 1, payload  # The candidate ran against the old contract.
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0
    code, payload = record(forge, capsys, planning, target)
    assert code == 0, payload
    assert SECTION in forge.state.completed_sections(planning, target_dir=target)
    # An amendment can loosen a contract after the code exists, so Finish hands each one to the whole-change review.
    assert forge.actions.whole_change_review(planning)["amendments"] == [
        {"section": SECTION, "finding": REASON, "timestamp": event["timestamp"]}]
    # Copied evidence of a recorded section needs a new candidate and record, not another amendment.
    edit_contract(planning, "After review, modify", "After a second review, modify")
    finding = forge.compatibility.evidence_error(planning, target, SECTION,
                                                 forge.state.load_implementation_state(planning)
                                                 ["completed_sections"][SECTION]["compatibility"])
    assert "changed contract" in finding and "--stage amended" not in finding


def test_each_amendment_follows_the_last(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    edit_contract(planning)
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    edit_contract(planning, "After review, modify", "After a second review, modify")
    code, payload = amend(forge, capsys, planning, "--reason", "Review: empty labels must stay empty.")
    assert code == 0, payload
    edit_contract(planning, "After a second review, modify", "Modify")  # A third review reverts the design.
    code, payload = amend(forge, capsys, planning, "--reason", "Review: the original guard was right after all.")
    assert code == 0, payload
    pair = saved_pair(forge, planning)
    first, second, third = pair["amendments"]
    assert first["to"] == second["from"] != second["to"] == third["from"]
    assert third["to"] == pair["contract_digest"]  # The chain may return to an earlier contract.
    assert [event["compatibility"] for event in amended_events(planning)] == [
        {key: entry[key] for key in STEP} for entry in (first, second, third)]
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0
    assert record(forge, capsys, planning, target)[0] == 0
    assert SECTION in forge.state.completed_sections(planning, target_dir=target)


def test_stopped_amendment_finishes_on_rerun(forge, tmp_path, capsys, monkeypatch):
    planning, target = started(forge, capsys, tmp_path)
    edit_contract(planning)
    path = forge.compatibility.receipt_path(planning, SECTION)
    events = planning / "implementation/nicodeen-progress.json"
    assert progress(forge, capsys, planning, "review")[0] == 0
    saved, before = events.read_bytes(), path.read_bytes()

    def fails(code, error, patch=None, failure=None, reason=REASON):
        def broken(*args, **kwargs):
            raise failure

        with monkeypatch.context() as patched:
            if patch:
                patched.setattr(*patch, broken)
            status, payload = amend(forge, capsys, planning, "--reason", reason)
        assert (status, payload.get("error_code")) == (1, code) and error in payload["error"], payload

    events.write_text("{")  # Unreadable progress fails before any lock, naming the file.
    fails("amendment-refused", "nicodeen-progress.json")
    events.write_bytes(saved)
    fails("amendment-busy", "rerun this command", (forge.storage, "update_json_locked"),
          TimeoutError("Timed out waiting for state lock: progress.lock"))
    fails("amendment-unsaved", "Nothing was recorded", (forge.storage, "update_json_locked"), OSError("disk full"))
    assert (events.read_bytes(), path.read_bytes()) == (saved, before)
    # A run stopped after saving its event leaves the pair on the old contract, so evidence waits for a rerun.
    fails("amendment-unbound", "rerun this command", (forge.compatibility.AmendablePair, "write"), OSError("disk full"))
    [event] = amended_events(planning)
    assert path.read_bytes() == before and event["reason"] == REASON
    code, payload = verify(forge, capsys, planning, target, "candidate")
    assert code == 1 and "--stage amended" in payload["error"], payload
    code, payload = amend(forge, capsys, planning)  # Binding a saved step needs no --reason.
    assert code == 0 and payload["event"] == event and "not recorded" not in payload["note"], payload
    [entry] = saved_pair(forge, planning)["amendments"]
    assert entry["finding"] == REASON and {key: entry[key] for key in STEP} == event["compatibility"]
    assert amended_events(planning) == [event]
    code, payload = amend(forge, capsys, planning, "--reason", REASON)
    assert (code, payload["error_code"]) == (1, "amendment-unneeded") and "last amendment" in payload["error"]
    # A stopped run before a later edit: the next run binds its step, then its own.
    edit_contract(planning, "After review, modify", "After a second review, modify")
    fails("amendment-unbound", "rerun this command", (forge.compatibility.AmendablePair, "write"), OSError("disk full"),
          "Review: empty labels must stay empty.")
    edit_contract(planning, "After a second review, modify", "After a third review, modify")
    saved, before = events.read_bytes(), path.read_bytes()
    code, payload = amend(forge, capsys, planning)  # The newer edit needs its own finding.
    assert (code, payload.get("error_code")) == (1, "amendment-refused") and "--reason" in payload["error"], payload
    assert (events.read_bytes(), path.read_bytes()) == (saved, before)
    code, payload = amend(forge, capsys, planning, "--reason", "Review: tabs count as edges.")
    assert code == 0 and payload["event"]["reason"] == "Review: tabs count as edges.", payload
    assert "stopped run" in payload["note"] and "not recorded" not in payload["note"], payload
    entries = saved_pair(forge, planning)["amendments"]
    assert [(event["reason"], event["compatibility"]) for event in amended_events(planning)] == [
        (entry["finding"], {key: entry[key] for key in STEP}) for entry in entries]
    assert [entry["finding"] for entry in entries] == [
        REASON, "Review: empty labels must stay empty.", "Review: tabs count as edges."]
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0


def test_progress_checks_repeat_under_its_lock(forge, tmp_path, capsys, monkeypatch):
    planning, target = started(forge, capsys, tmp_path)
    edit_contract(planning)
    path = forge.compatibility.receipt_path(planning, SECTION)
    events = planning / "implementation/nicodeen-progress.json"
    assert progress(forge, capsys, planning, "review")[0] == 0
    before, update = path.read_bytes(), forge.storage.update_json_locked

    def outcome_first(*args, **kwargs):  # Another run records an outcome just before this one locks progress.
        update(events, dict, lambda state: state["events"].append(
            {"timestamp": forge.storage.now_iso(), "section": SECTION, "stage": "disputed", "command": None,
             "result": None, "notes": None, "reason": "REQ-001 contradicts the caller contract."}))
        return update(*args, **kwargs)

    with monkeypatch.context() as patched:
        patched.setattr(forge.storage, "update_json_locked", outcome_first)
        code, payload = amend(forge, capsys, planning, "--reason", REASON)
    assert (code, payload.get("error_code")) == (1, "section-unproven") and not amended_events(planning), payload
    assert path.read_bytes() == before  # The refusal came before the pair could bind anything.
    assert progress(forge, capsys, planning, "started")[0] == 0
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0


def test_a_stopped_step_is_bound_before_evidence(forge, tmp_path, capsys, monkeypatch):
    planning, target = started(forge, capsys, tmp_path)
    edit_contract(planning)

    def unwritten(*args, **kwargs):
        raise OSError("disk full")

    with monkeypatch.context() as patched:
        patched.setattr(forge.compatibility.AmendablePair, "write", unwritten)
        code, payload = amend(forge, capsys, planning, "--reason", REASON)
    assert (code, payload.get("error_code")) == (1, "amendment-unbound"), payload
    edit_contract(planning, "After review, modify", "Modify")  # The design returns to the activated contract.
    for code, payload in (verify(forge, capsys, planning, target, "candidate"), record(forge, capsys, planning, target),
                          setup(forge, capsys, planning, target, "--section", SECTION)):
        assert code == 1 and "does not bind" in payload["error"] and "--stage amended" in payload["error"], payload
        assert "<finding>" not in payload["error"], payload
    assert "--stage amended" in forge.resume.resume_brief(planning, SECTION, target_dir=target)["next_action"]
    status = forge.compatibility.status(planning, target, SECTION)
    assert (status["stage"], status["error_code"]) == ("amend", "amendment-unbound") and "does not bind" in status["error"]
    code, payload = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert code == 0 and "--stage amended" in payload["next_action"], payload
    assert payload["commands"]["amend"][-6:] == ["--planning-dir", str(planning), "--section", SECTION, "--stage", "amended"]
    assert forge.agent_view.agent_view(payload)["next_command"].endswith(f"--section {SECTION} --stage amended")
    events = planning / "implementation/nicodeen-progress.json"
    saved = events.read_bytes()
    events.write_text("{")  # Evidence reads progress, so unreadable progress fails naming its file.
    for code, payload in (verify(forge, capsys, planning, target, "candidate"), record(forge, capsys, planning, target),
                          setup(forge, capsys, planning, target, "--section", SECTION)):
        assert code == 1 and "nicodeen-progress.json is not valid JSON" in payload["error"], payload
    assert "not valid JSON" in forge.compatibility.status(planning, target, SECTION)["error"]
    events.write_bytes(saved)
    code, payload = amend(forge, capsys, planning)  # The revert is a change of its own, so it needs a finding.
    assert (code, payload.get("error_code")) == (1, "amendment-refused") and "--reason" in payload["error"], payload
    assert events.read_bytes() == saved
    code, payload = amend(forge, capsys, planning, "--reason", "Review: the guard change was dropped.")
    assert code == 0 and "stopped run" in payload["note"], payload
    pair = saved_pair(forge, planning)
    assert [(entry["finding"], entry["to"]) for entry in pair["amendments"]] == [
        (REASON, pair["amendments"][1]["from"]), ("Review: the guard change was dropped.", pair["contract_digest"])]
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0
    assert record(forge, capsys, planning, target)[0] == 0


def test_progress_and_pair_must_agree(forge, tmp_path, capsys, monkeypatch):
    planning, target = started(forge, capsys, tmp_path)
    assert progress(forge, capsys, planning, "red", "--command", "pytest", "--result", "fails")[0] == 0
    path = forge.compatibility.receipt_path(planning, SECTION)
    events = planning / "implementation/nicodeen-progress.json"
    edit_contract(planning)
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    edit_contract(planning, "After review, modify", "After a second review, modify")
    good = json.loads(events.read_text())
    [index] = [number for number, event in enumerate(good["events"]) if event["stage"] == "amended"]
    step = good["events"][index]["compatibility"]

    def changed(update):
        state = json.loads(json.dumps(good))
        update(state["events"])
        return state

    for state, error in ((changed(lambda items: items[index]["compatibility"].update(to="0" * 64)), "amendment 1"),
                         (changed(lambda items: items.append({**items[index], "compatibility": {**step, "from": "0" * 64}})),
                          "do not continue")):
        events.write_text(json.dumps(state))
        before = [path.read_bytes(), events.read_bytes()]
        for args in (("--reason", "Review: empty labels must stay empty."), ()):
            with monkeypatch.context() as patched:
                patched.setattr(forge.verification, "verification_lock", held)
                code, payload = amend(forge, capsys, planning, *args)
            assert (code, payload.get("error_code")) == (1, "amendment-conflict") and error in payload["error"], payload
            assert [path.read_bytes(), events.read_bytes()] == before
    # An event saved before steps carried amended_at still matches its step on from and to.
    events.write_text(json.dumps(changed(lambda items: items[index].update(
        compatibility={key: step[key] for key in ("from", "to")}))))
    code, payload = amend(forge, capsys, planning, "--reason", "Review: a value < 1 character long stays empty.")
    assert code == 0 and "note" not in payload, payload
    # Progress that lost its amendment events gets them back from the pair, which keeps every finding.
    pair = saved_pair(forge, planning)
    kept = json.loads(events.read_text())
    kept["events"] = [event for event in kept["events"] if event["stage"] != "amended"]
    # Progress recreated after the loss keeps a red run from before and gains a review after it.
    later = datetime.fromisoformat(pair["amendments"][1]["amended_at"]) + timedelta(seconds=1)
    kept["events"].append({"timestamp": later.isoformat(), "section": SECTION, "stage": "review", "command": None,
                           "result": None, "notes": None})
    events.write_text(json.dumps(kept))
    code, payload = amend(forge, capsys, planning, "--reason", "Review: ignored, nothing changed.")
    assert code == 0 and "not recorded" in payload["note"], payload
    for number, entry in enumerate(pair["amendments"], 1):
        assert f'Progress lacked amendment {number} ("{entry["finding"]}", {entry["amended_at"]})' in payload["note"]
    assert saved_pair(forge, planning) == pair
    assert [(event["timestamp"], event["reason"], event["compatibility"]) for event in amended_events(planning)] == [
        (entry["amended_at"], entry["finding"], {key: entry[key] for key in STEP}) for entry in pair["amendments"]]
    stages = [event["stage"] for event in json.loads(events.read_text())["events"] if event["section"] == SECTION]
    assert stages[-4:] == ["red", "amended", "amended", "review"], stages
    assert forge.resume.resume_brief(planning, SECTION, target_dir=target)["stage"] == "review"
    events.write_text(json.dumps(kept))
    edit_contract(planning, "After a second review, modify", "After a third review, modify")
    before = [path.read_bytes(), events.read_bytes()]
    with monkeypatch.context() as patched:  # Restoring lost steps cannot bind a newer change without its finding.
        patched.setattr(forge.verification, "verification_lock", held)
        code, payload = amend(forge, capsys, planning)
    assert (code, payload.get("error_code")) == (1, "amendment-refused") and "--reason" in payload["error"], payload
    assert [path.read_bytes(), events.read_bytes()] == before
    code, payload = amend(forge, capsys, planning, "--reason", "Review: tabs count as edges.")
    assert code == 0 and "Progress lacked amendment 2" in payload["note"] and "not recorded" not in payload["note"], payload
    assert [event["reason"] for event in amended_events(planning)] == [
        REASON, "Review: a value < 1 character long stays empty.", "Review: tabs count as edges."]
    assert len(saved_pair(forge, planning)["amendments"]) == 3


def test_sections_without_a_pair_record_each_change_once(forge, tmp_path, capsys):
    planning, target = workspace(tmp_path, mode="not_required")
    with_dependent(planning, target)
    assert setup(forge, capsys, planning, target)[0] == 0
    edit_contract(planning)  # Before any progress: the first event will see the contract as it stands.
    code, payload = amend(forge, capsys, planning, "--reason", REASON)
    assert (code, payload.get("error_code")) == (1, "amendment-unneeded") and "no progress" in payload["error"], payload
    assert progress(forge, capsys, planning, "started")[0] == 0
    assert progress(forge, capsys, planning, "started", section=SECOND)[0] == 0
    # SECTION's earlier event says nothing about what SECOND's first event saw.
    code, payload = amend(forge, capsys, planning, "--reason", REASON, section=SECOND)
    assert (code, payload.get("error_code")) == (1, "amendment-unneeded"), payload
    assert "first progress event" in payload["error"]
    edit_contract(planning, "After review, modify", "After a second review, modify")
    code, payload = amend(forge, capsys, planning)
    assert (code, payload.get("error_code")) == (1, "amendment-refused") and "--reason" in payload["error"], payload
    code, payload = amend(forge, capsys, planning, "--reason", REASON)
    assert code == 0, payload
    assert payload["event"]["reason"] == REASON and "compatibility" not in payload["event"]
    assert not forge.compatibility.receipt_path(planning, SECTION).exists()
    code, payload = amend(forge, capsys, planning, "--reason", REASON)
    assert (code, payload["error_code"]) == (1, "amendment-unneeded") and "last amendment" in payload["error"]
    edit_contract(planning, "After a second review, modify", "After a third review, modify")
    assert amend(forge, capsys, planning, "--reason", "Review: empty labels must stay empty.")[0] == 0

    # A ruling to amend a disputed section: edit, reopen, then record. The first event saw the old contract.
    fresh, fresh_target = workspace(tmp_path / "fresh", mode="not_required")
    assert setup(forge, capsys, fresh, fresh_target)[0] == 0
    assert progress(forge, capsys, fresh, "started")[0] == 0
    assert progress(forge, capsys, fresh, "disputed", "--reason", "REQ-001 contradicts the caller contract.",
                    "--requirement", "REQ-001")[0] == 0
    edit_contract(fresh)
    assert progress(forge, capsys, fresh, "started")[0] == 0
    code, payload = amend(forge, capsys, fresh, "--reason", REASON)
    assert code == 0, payload


def test_contract_amendment_refusals(forge, tmp_path, capsys, monkeypatch):
    planning, target = started(forge, capsys, tmp_path / "one")
    section = planning / "sections" / f"{SECTION}.md"
    path = forge.compatibility.receipt_path(planning, SECTION)
    events = planning / "implementation/nicodeen-progress.json"

    def refused(code, *args, where=planning, section=SECTION):
        before = [item.read_bytes() if item.exists() else None for item in (path, events)]
        status, payload = amend(forge, capsys, where, *args, section=section)
        assert (status, payload.get("error_code")) == (1, code), payload
        assert [item.read_bytes() if item.exists() else None for item in (path, events)] == before
        return payload["error"]

    original = section.read_text()
    with monkeypatch.context() as patched:
        patched.setattr(forge.verification, "verification_lock", held)
        assert "unchanged since activation" in refused("amendment-unneeded")
        assert "unchanged since activation" in refused("amendment-unneeded", "--reason", REASON)
    for reason in ("TBD", "One line.\nAnother line.", "<finding>", "{review finding}"):
        assert "--reason" in refused("amendment-refused", "--reason", reason)
    refused("outcome-unsupported", "--reason", REASON, "--requirement", "REQ-001")
    assert "unchanged since activation" in refused("amendment-unneeded", "--reason", REASON)
    assert "not a section of this plan" in refused("amendment-refused", "--reason", REASON, section="section-09-unknown")
    section.write_text(original.replace("Public caller expectations", "Another author"))
    assert "declaration" in refused("amendment-refused", "--reason", REASON)
    section.write_text(original.replace("Modify `normalize", "After review, modify `normalize")
                       .replace("Verdict: pass", "Verdict: blocked"))
    assert "admission" in refused("amendment-refused", "--reason", REASON)
    section.write_text(original)
    assert invoke(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
                  "--stage", "disputed", "--reason", "REQ-001 contradicts the caller contract.",
                  "--requirement", "REQ-001")[0] == 0
    edit_contract(planning)
    assert "--stage started" in refused("section-unproven", "--reason", REASON)
    assert progress(forge, capsys, planning, "started")[0] == 0
    lock = forge.verification.verification_lock
    good = path.read_bytes()
    with monkeypatch.context() as patched:
        patched.setattr(forge.verification, "verification_lock", held)
        assert "--reason" in refused("amendment-refused")  # Nothing waits to be bound, so the change needs a finding.
        path.write_text(json.dumps({**json.loads(good), "prior_attempts": "none"}))
        assert "prior_attempts is malformed" in refused("amendment-refused")
    path.write_bytes(good)
    for malformed in ("[]", json.dumps({"version": 1})):
        path.write_text(malformed)
        assert "reset automatically" in refused("amendment-refused", "--reason", REASON)
    path.unlink()  # A started section that lost its pair is told to restore it, not to activate it anew.
    assert "restore the original receipt" in refused("origin-missing", "--reason", REASON)
    path.write_bytes(good)

    @contextmanager
    def removed_meanwhile(planning_dir):  # The pair disappears while this run waits for the lock.
        with lock(planning_dir):
            path.unlink()
            yield

    with monkeypatch.context() as patched:
        patched.setattr(forge.verification, "verification_lock", removed_meanwhile)
        status, payload = amend(forge, capsys, planning, "--reason", REASON)
    assert (status, payload.get("error_code")) == (1, "origin-missing"), payload
    assert "restore the original receipt" in payload["error"] and not amended_events(planning)
    path.write_bytes(good)

    @contextmanager
    def edited_meanwhile(planning_dir):  # Another agent edits the contract while this run waits for the lock.
        with lock(planning_dir):
            section.write_text(section.read_text().replace("After review, modify", "After another review, modify"))
            yield

    with monkeypatch.context() as patched:
        patched.setattr(forge.verification, "verification_lock", edited_meanwhile)
        assert "while this run waited" in refused("amendment-refused", "--reason", REASON)
    edit_contract(planning, "After another review, modify", "After review, modify")
    admission = forge.admission.plan_admission_report

    def edited_during(*args, **kwargs):  # Another agent edits the contract while admission checks it.
        section.write_text(section.read_text().replace("After review, modify", "After another review, modify"))
        return admission(*args, **kwargs)

    with monkeypatch.context() as patched:
        patched.setattr(forge.admission, "plan_admission_report", edited_during)
        assert "while admission checked it" in refused("amendment-refused", "--reason", REASON)
    edit_contract(planning, "After another review, modify", "After review, modify")
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0  # The ruling's amendment, once reopened.

    unstarted, unstarted_target = workspace(tmp_path / "three")  # Activated, with no other saved work.
    assert setup(forge, capsys, unstarted, unstarted_target)[0] == 0
    edit_contract(unstarted)
    lost = forge.compatibility.receipt_path(unstarted, SECTION)

    @contextmanager
    def lost_meanwhile(planning_dir):
        with lock(planning_dir):
            lost.unlink()
            yield

    with monkeypatch.context() as patched:
        patched.setattr(forge.verification, "verification_lock", lost_meanwhile)
        status, payload = amend(forge, capsys, unstarted, "--reason", REASON)
    assert (status, payload.get("error_code")) == (1, "amendment-refused"), payload
    assert f"restore the original receipt at {lost}." in payload["error"] and "Retained work" not in payload["error"]

    fresh, _ = workspace(tmp_path / "two")  # Not activated: activation will bind the edited contract itself.
    edit_contract(fresh)
    status, payload = amend(forge, capsys, fresh, "--reason", REASON)
    assert (status, payload.get("error_code")) == (1, "amendment-unneeded"), payload
    assert f"implement-setup --section {SECTION}" in payload["error"]
    assert not forge.compatibility.receipt_path(fresh, SECTION).exists()

    run = cli(forge, capsys)
    (tmp_path / "state-first").mkdir()
    state_first = ready(run, write_workspace(tmp_path / "state-first"))
    code, payload = run("implement-progress", "--planning-dir", str(state_first), "--section", "section-01-trim",
                        "--stage", "amended", "--reason", REASON)
    assert (code, payload["error_code"]) == (1, "outcome-unsupported"), payload


@pytest.mark.parametrize("host, refusal", [pytest.param("posix", "outcome-unsupported", marks=DETACHED_POSIX_ONLY),
                                           ("nt", "unsupported-detached-platform")])
def test_detached_runs_record_no_amendment(forge, tmp_path, capsys, monkeypatch, host, refusal):
    """A detached run refuses the amendment; without detached support the platform gate answers first."""
    planning, _ = started(forge, capsys, tmp_path)
    saved = [forge.compatibility.receipt_path(planning, SECTION), planning / "implementation/nicodeen-progress.json"]
    before = [path.read_bytes() if path.exists() else None for path in saved]
    simulate_detached_host(monkeypatch, forge, host)
    code, payload = amend(forge, capsys, planning, "--reason", REASON, "--implementation-root", str(tmp_path / "detached"))
    assert (code, payload["error_code"]) == (1, refusal), payload
    assert [path.read_bytes() if path.exists() else None for path in saved] == before
    assert not (tmp_path / "detached").exists()


def test_broken_amendment_chains_fail_closed(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    section = planning / "sections" / f"{SECTION}.md"
    original = section.read_text()
    edit_contract(planning)
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    edited = section.read_text()
    path = forge.compatibility.receipt_path(planning, SECTION)
    good = saved_pair(forge, planning)
    first, other = good["amendments"][0], "0" * 64
    for contract, amendments, error in (
        (original, [], "do not link"),  # An empty chain binds nothing, even at the activation contract.
        (edited, "not a list", "do not link"),
        (edited, [{**first, "from": other}], "do not link"),  # It must start at the activation contract,
        (edited, [first, first], "do not link"),  # follow the step before it,
        (edited, [{**first, "to": first["from"]}, first], "do not link"),  # change the contract,
        (edited, [{**first, "finding": " "}], "do not link"),  # name a finding,
        (edited, [{**first, "finding": "One line.\nAnother line."}], "do not link"),  # on one printable line,
        (edited, [{**first, "finding": "<finding>"}], "do not link"),  # not a placeholder,
        (edited, [{**first, "amended_at": "yesterday"}], "do not link"),  # at a time nicodeen wrote,
        (edited, [{**first, "amended_at": "2026-12-04T03:04:00"}], "do not link"),  # with its offset,
        (edited, [{key: value for key, value in first.items() if key != "amended_at"}], "do not link"),
        (edited, [{**first, "extra": True}], "do not link"),
        (edited, [first, {**first, "from": first["to"], "to": other}], "changed contract"),  # and end at the current one.
    ):
        section.write_text(contract)
        path.write_text(json.dumps({**good, "amendments": amendments}))
        before = path.read_bytes()
        code, payload = verify(forge, capsys, planning, target, "candidate")
        assert code == 1 and error in payload["error"], (amendments, payload)
        assert path.read_bytes() == before
        assert "--stage amended" not in forge.resume.resume_brief(planning, SECTION, target_dir=target)["next_action"]
    section.write_text(edited)
    path.write_text('{"version": 1, "version": 1}')
    brief = forge.resume.resume_brief(planning, SECTION, target_dir=target)
    assert "error" not in brief and brief["next_action"] == forge.resume.NEXT_ACTION["amended"].format(section=SECTION)
    code, payload = verify(forge, capsys, planning, target, "candidate")
    assert code == 1 and str(path) in payload["error"] and "repeats" in payload["error"], payload
    path.write_text(json.dumps(good))
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0


def test_a_dependent_section_records_its_own_amendment(forge, tmp_path, capsys):
    planning, target = workspace(tmp_path)
    with_dependent(planning, target)
    assert setup(forge, capsys, planning, target)[0] == 0
    write_checks(target)
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    (target / "src/labels.py").write_text("def normalize(value):\n    return value.strip()\n")
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0
    assert record(forge, capsys, planning, target)[0] == 0
    code, payload = setup(forge, capsys, planning, target, "--section", SECOND)
    assert code == 0, payload
    (target / "tests/export_callers.py").write_text(
        (target / "tests/callers.py").read_text().replace("from labels import", "from exports import"))
    assert verify_second(forge, capsys, planning, target, "baseline")[0] == 0
    edit_contract(planning)  # The predecessor's section file is part of SECOND's contract too.
    code, payload = verify_second(forge, capsys, planning, target, "candidate")
    assert code == 1 and f"--section {SECOND} --stage amended" in payload["error"], payload
    assert amend(forge, capsys, planning, "--reason", REASON, section=SECOND)[0] == 0
    assert verify_second(forge, capsys, planning, target, "candidate")[0] == 0
