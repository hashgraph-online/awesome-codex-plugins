"""Re-anchor gaps 0.8.14 left: the Finish review reads each pair, statements check re-anchor times, a base reads with
its own attributes in a fixed number of Git processes, and a missing superseded receipt is named. Then those 0.8.16
left: a base's checkout takes time by its files under a cap, a re-anchor names a restore that keeps all work, moved
files and files Git hides from a commit included, an amended event carries its step's time, Finish lists a
hand-edited change once, and the Stop hook reads a hand-edited section."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
import itertools
import json
import os
import re
import shlex
import subprocess

import pytest

from attestation_support import PLAN, STATEMENT, commit, finish, finished_repository, git, run
from test_compact_plan import ROOT, SECTION, forge
from test_compatibility_reanchor import (EDITED, FINDING, add_check, commit_at, declare, declared, history_repository,
                                         reanchor, repository, strip_events)
from test_compatibility_workflows import setup, verify, workspace, write_checks
from test_contract_amendments import REASON, amend, edit_contract, saved_pair, started
from test_hooks import project, run_hook
import test_reanchor_disclosure as disclosure

LATER = "Review: a second pass narrowed what normalize may change."


def test_finish_review_lists_changes_only_the_pair_keeps(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    edit_contract(planning)
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    add_check(planning, target)
    assert reanchor(forge, capsys, planning)[0] == 0
    [entry] = saved_pair(forge, planning)["reanchors"]
    [step] = entry["amendments"]
    review = forge.actions.whole_change_review(planning)
    assert [item["finding"] for item in review["amendments"]] == [REASON]  # Each saved change once.
    assert [item["finding"] for item in review["reanchors"]] == [FINDING]
    # Progress restored from an older copy lost both events; the pair still keeps each change, its finding and time.
    strip_events(planning, "amended")
    strip_events(planning, "reanchored")
    review = forge.actions.whole_change_review(planning)
    assert review.get("amendments") == [{"section": SECTION, "finding": REASON, "timestamp": step["amended_at"]}]
    assert review.get("reanchors") == [{"section": SECTION, "finding": FINDING, "timestamp": entry["reanchored_at"]}]
    # A pair status refuses lists nothing here; status names it.
    forge.compatibility.receipt_path(planning, SECTION).write_text("{")
    review = forge.actions.whole_change_review(planning)
    assert "amendments" not in review and "reanchors" not in review, review


def test_finish_review_lists_each_lost_amendment_once(forge, tmp_path, capsys):
    planning, _ = started(forge, capsys, tmp_path)
    edit_contract(planning)
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    edit_contract(planning, "After review, modify `normalize", "After a second review, modify `normalize")
    assert amend(forge, capsys, planning, "--reason", LATER)[0] == 0
    first, second = saved_pair(forge, planning)["amendments"]
    kept = [{"section": SECTION, "finding": REASON, "timestamp": first["amended_at"]},
            {"section": SECTION, "finding": LATER, "timestamp": second["amended_at"]}]
    path = planning / "implementation/nicodeen-progress.json"
    saved = json.loads(path.read_text())
    # Progress kept the later amendment's event but lost the earlier one's: each is listed once.
    events = [event for event in saved["events"] if (event["stage"], event.get("reason")) != ("amended", REASON)]
    path.write_text(json.dumps({**saved, "events": events}))
    review = forge.actions.whole_change_review(planning)
    assert sorted(item["finding"] for item in review["amendments"]) == sorted([REASON, LATER]), review
    assert kept[0] in review["amendments"]
    # Progress lost the events of the pair's own amendments, and a hand edit added one that names no step.
    hand = {"timestamp": second["amended_at"], "section": SECTION, "stage": "amended", "command": None,
            "result": None, "notes": None, "reason": "A hand edit", "compatibility": {}}
    events = [event for event in saved["events"] if event["stage"] != "amended"]
    path.write_text(json.dumps({**saved, "events": [*events, hand]}))
    review = forge.actions.whole_change_review(planning)
    assert review["amendments"] == [{**kept[1], "finding": "A hand edit"}, *kept], review


def test_hand_edited_event_fields_are_never_keys(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    add_check(planning, target)
    assert reanchor(forge, capsys, planning)[0] == 0
    [entry] = saved_pair(forge, planning)["reanchors"]
    path = planning / "implementation/nicodeen-progress.json"
    saved = json.loads(path.read_text())
    [event] = [event for event in saved["events"] if event["stage"] == "reanchored"]
    event["compatibility"]["superseded"] = [entry["superseded"]]
    event["notes"] = ["A hand edit"]
    saved["events"].append({**event, "section": [SECTION], "compatibility": {"superseded": {}}})
    path.write_text(json.dumps(saved))
    review = forge.actions.whole_change_review(planning)
    assert {"section": SECTION, "finding": FINDING, "timestamp": entry["reanchored_at"]} in review["reanchors"]
    # Neither edited event names the pair's re-anchor, so an amendment run saves its event again.
    code, payload = amend(forge, capsys, planning)
    assert code == 0 and "saved it again" in payload["note"], payload
    # A hand edit can copy that saved note onto an event without a stage; Finish still lists the change once.
    saved = json.loads(path.read_text())
    [again] = [event for event in saved["events"] if forge.pair_chain.saved_again(event)]
    saved["events"].insert(0, {"section": SECTION, "notes": again["notes"]})
    path.write_text(json.dumps(saved))
    row = {"section": SECTION, "finding": FINDING, "timestamp": entry["reanchored_at"]}
    assert forge.actions.whole_change_review(planning)["reanchors"].count(row) == 1


def test_v2_reanchor_times_are_calendar_checked(forge, tmp_path):
    repo = finished_repository(forge, tmp_path / "repo")
    code, built = run(forge, "attest-build", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))
    assert code == 0, built
    statement = json.loads((repo / STATEMENT).read_text())
    item = {"reason": FINDING, "reanchored_at": "2026-02-28T00:00:00+00:00", "base": None, "source_added": [],
            "source_dropped": [], "checks_added": [], "checks_dropped": [], "other_changes": []}
    statement["predicate"]["sections"][SECTION]["reanchors"] = [item]
    assert forge.attestation.statement_errors(statement) == []
    item["reanchored_at"] = "2026-02-30T00:00:00+00:00"  # The pattern admits it; the calendar does not.
    [error] = forge.attestation.statement_errors(statement)
    assert error.startswith(f"invalid-time: /sections/{SECTION}/reanchors/0/reanchored_at: "), error
    # v1 leaves section fields open, so whatever a v1 statement keeps there stays unread.
    statement["predicateType"] = forge.attestation.PREDICATE_V1
    for crafted in ([{}], "soon", [{"reanchored_at": 7}]):
        statement["predicate"]["sections"][SECTION]["reanchors"] = crafted
        assert forge.attestation.statement_errors(statement) == [], crafted


def test_a_missing_superseded_receipt_is_named(forge, tmp_path):
    repo = disclosure.repository(tmp_path)
    commit(repo, "compatibility")
    disclosure.activate(forge, repo)
    disclosure.declare(repo, ["tests/callers.py", "tests/more_callers.py"])
    disclosure.reanchor(forge, repo, disclosure.FINDING)
    disclosure.recapture(forge, repo)
    disclosure.record(forge, repo)
    finish(forge, repo)
    commit(repo, "implementation")
    folder = repo / PLAN / "implementation/verification"
    [entry] = json.loads((folder / f"{SECTION}-compatibility.json").read_text())["reanchors"]
    (folder / f"history/{SECTION}-compatibility/{entry['superseded']}.json").unlink()
    commit(repo, "history lost a superseded receipt")
    named = "the receipt that re-anchor 1 superseded is missing from "
    with pytest.raises(forge.attestation_records.EvidenceError, match=re.escape(named) + ".*" + entry["superseded"]):
        forge.attestation_records.collect(repo / PLAN, repo)
    for command in ("attest-build", "review-packet"):
        code, result = run(forge, command, "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))
        assert code == 1 and named in result["error"], (command, result)


def test_base_reads_attributes_from_the_base(forge, tmp_path, capsys):
    planning, target = workspace(tmp_path)
    write_checks(target)
    # Bytes, not text: Windows would write CRLF endings, which an eol=crlf checkout leaves as they are.
    (target / "src/labels.py").write_bytes(b"def normalize(value):\n    return value\n")
    (target / "src/extra.py").write_bytes(b"def extra(value):\n    return value\n")
    repository(target)
    base = commit_at(target, "2000-01-01T00:00:00+00:00", "base")
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    protected = forge.mutable_inputs.regular_tree_observations(target, ["src/extra.py"])[0]
    # After activation the work tree asks for CRLF endings, which neither the base nor activation's files have.
    (target / ".gitattributes").write_text("*.py text eol=crlf\n")
    declare(planning, {**declared(planning), "source_paths": ["src/labels.py", "src/extra.py"]})
    code, payload = reanchor(forge, capsys, planning, "--base", base)
    assert code == 0, payload
    assert saved_pair(forge, planning)["origin"]["source"]["src/extra.py"] == protected["src/extra.py"]


def test_base_reading_leaves_the_repository_alone(forge, tmp_path, capsys):
    planning, target = workspace(tmp_path)
    write_checks(target)
    base = history_repository(target)["base"]
    git(target, "config", "core.splitIndex", "true")
    git(target, "update-index", "--split-index")
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    shared = sorted(path.name for path in (target / ".git").glob("sharedindex.*"))
    declare(planning, {**declared(planning), "source_paths": ["src/labels.py", "src/extra.py"]})
    code, payload = reanchor(forge, capsys, planning, "--base", base)
    assert code == 0, payload
    # The temporary index never splits, so no shared index file is left in the repository.
    assert shared and sorted(path.name for path in (target / ".git").glob("sharedindex.*")) == shared


def test_an_old_git_is_named(forge, tmp_path, capsys, monkeypatch):
    planning, target = workspace(tmp_path)
    write_checks(target)
    base = history_repository(target)["base"]
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    original, asked = declared(planning), []
    real = subprocess.run

    def old_git(args, *rest, **kwargs):
        if isinstance(args, list) and (option := next((arg for arg in args if arg.startswith("--attr-source=")), None)):
            asked.append(args)
            # Git before 2.41 names an option it does not know, prints its usage and exits 129.
            return subprocess.CompletedProcess(args, 129, b"", f"unknown option: {option}\nusage: git\n".encode())
        return real(args, *rest, **kwargs)

    with monkeypatch.context() as patched:
        patched.setattr(subprocess, "run", old_git)
        declare(planning, {**original, "source_paths": ["src/labels.py", "src/extra.py"]})
        code, payload = reanchor(forge, capsys, planning, "--base", base)
        assert (code, payload.get("error_code")) == (1, "reanchor-refused"), payload
        assert payload["error"] == ("--base needs Git 2.41 or later, whose --attr-source reads attributes from the base "
                                    "commit; this Git does not know the option."), payload
        # Only --base reads attributes from a commit, so a re-anchor that keeps its source paths never needs it.
        declare(planning, original)
        add_check(planning, target)
        code, payload = reanchor(forge, capsys, planning)
    assert code == 0, payload
    assert len(asked) == 1, asked


def test_git_names_the_command_and_takes_the_callers_variables(forge, tmp_path):
    repository(tmp_path)
    with pytest.raises(forge.attestation_records.EvidenceError, match="^git rev-parse failed: "):
        forge.attestation._git(tmp_path, "-c", "core.splitIndex=false", "rev-parse", "--verify", "HEAD")
    # The caller's variables reach Git, even one _run_git sets itself.
    variables = {"GIT_TERMINAL_PROMPT": "0", "GIT_CONFIG_COUNT": "1", "GIT_CONFIG_KEY_0": "nicodeen.probe",
                 "GIT_CONFIG_VALUE_0": "seen"}
    assert forge.attestation._git(tmp_path, "config", "--get", "nicodeen.probe", environment=variables) == b"seen\n"


def test_base_reading_starts_a_fixed_number_of_git_processes(forge, tmp_path, capsys, monkeypatch):
    planning, target = workspace(tmp_path)
    write_checks(target)
    parts = target / "src/parts"
    parts.mkdir()
    for number in range(40):
        (parts / f"part_{number}.py").write_text(f"PART = {number}\n")
    repository(target)
    base = commit_at(target, "2000-01-01T00:00:00+00:00", "base")
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    origin = saved_pair(forge, planning)["origin"]
    folder = forge.mutable_inputs.regular_tree_observations(target, ["src"])[0]
    declare(planning, {**declared(planning), "source_paths": ["src"]})
    started_git, real = [], subprocess.run

    def counted(args, *rest, **kwargs):
        if isinstance(args, list) and args[:1] == ["git"]:
            started_git.append(args)
        return real(args, *rest, **kwargs)

    with monkeypatch.context() as patched:
        patched.setattr(subprocess, "run", counted)
        code, payload = reanchor(forge, capsys, planning, "--base", base)
    assert code == 0, payload
    assert saved_pair(forge, planning)["origin"] == {"source": folder, "captured_at": origin["captured_at"]}
    assert not [args for args in started_git if "cat-file" in args and "--filters" in args], started_git
    assert len(started_git) < 40, started_git  # Not one process per file under src.


def test_base_checkout_time_grows_with_its_files_under_a_cap(forge, tmp_path, capsys, monkeypatch):
    planning, target = workspace(tmp_path)
    write_checks(target)
    (target / "src/extra.py").write_text("def extra(value):\n    return value\n")
    parts = target / "src/parts"
    parts.mkdir()
    for number in range(40):
        (parts / f"part_{number}.py").write_text(f"PART = {number}\n")
    repository(target)
    base = commit_at(target, "2000-01-01T00:00:00+00:00", "base")
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    path = forge.compatibility.receipt_path(planning, SECTION)
    before, original, real, timeouts = path.read_bytes(), declared(planning), subprocess.run, []

    def stuck(args, *rest, **kwargs):  # A smudge filter that never finishes.
        if isinstance(args, list) and "checkout-index" in args:
            timeouts.append(kwargs["timeout"])
            raise subprocess.TimeoutExpired(args, kwargs["timeout"])
        return real(args, *rest, **kwargs)

    # Two files get a minute each, and a stuck filter is refused once their time is up; nothing is re-anchored.
    declare(planning, {**original, "source_paths": ["src/labels.py", "src/extra.py"]})
    with monkeypatch.context() as patched:
        patched.setattr(subprocess, "run", stuck)
        code, payload = reanchor(forge, capsys, planning, "--base", base)
    assert (code, payload.get("error_code")) == (1, "reanchor-refused"), payload
    assert "timed out after 120 seconds" in payload["error"] and path.read_bytes() == before, payload
    timeouts.clear()
    others = []

    def timed(args, *rest, **kwargs):
        if isinstance(args, list) and "--no-replace-objects" in args:  # Every Git call attestation._run_git starts.
            (timeouts if "checkout-index" in args else others).append(kwargs["timeout"])
        return real(args, *rest, **kwargs)

    # Forty-two files would get 42 minutes; the cap gives them ten, far below what poll accepts. Every other Git call
    # keeps its minute.
    declare(planning, {**original, "source_paths": ["src"]})
    with monkeypatch.context() as patched:
        patched.setattr(subprocess, "run", timed)
        code, payload = reanchor(forge, capsys, planning, "--base", base)
    assert code == 0, payload
    assert timeouts == [600] and others and set(others) == {60}, (timeouts, others)


def test_reanchor_names_a_restore_that_keeps_the_work(forge, tmp_path, capsys):
    planning, target = workspace(tmp_path)
    write_checks(target)
    base = history_repository(target)["base"]
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    # The section's work: an edit, a file added under the folder review then declares, and attributes asking for CRLF
    # endings, which neither the base nor activation's files have.
    (target / "src/labels.py").write_text(EDITED)
    (target / "src/added.py").write_text("ADDED = True\n")
    (target / ".gitattributes").write_text("*.py text eol=crlf\n")
    declare(planning, {**declared(planning), "source_paths": ["src"]})
    code, payload = reanchor(forge, capsys, planning, "--base", base)
    assert code == 0, payload
    action, at = payload["next_action"], in_target(forge, planning)
    restore = f"{at} --attr-source={base} checkout --no-overlay {base} -- src"
    back, save = f"{at} checkout --no-overlay HEAD -- src", f"{at} add -A --sparse"
    # Only a WIP commit saves it, which the reset undoes, so nothing a commit should leave out stays in history.
    assert action.startswith("a WIP commit saves the work, so if commits are not yours to make, ask the user first; "
                             f"commit every uncommitted change, new files included, with {save} and a WIP commit, "
                             f"never a bare git stash; if hooks refuse the commit, undo the save with {at} reset and "
                             "ask the user; "), action
    assert "even if the baseline is refused" in action and "sparse-checkout" not in action, action
    undo = f"{at} reset HEAD~1"
    assert f"if you made a WIP commit, undo it with {undo}, which keeps every change, and never push it" in action
    assert restore in action and back in action and action.index(restore) < action.index(back) < action.index(undo)
    assert f"{restore}, which needs Git 2.41 or later, reads that commit's attributes" in action, action
    # Following it keeps work that is not the section's too, such as someone's edit under the declared folder: the
    # base's attributes and the removed file give the origin back, and every change returns in checkout form.
    other = "def extra(value):\n    return value  # Someone else's edit.\n"
    (target / "src/extra.py").write_text(other)
    git(target, *shlex.split(save)[1:])
    git(target, "commit", "-q", "-m", "WIP")
    git(target, *shlex.split(restore)[1:])
    assert not (target / "src/added.py").exists()
    code, payload = verify(forge, capsys, planning, target, "baseline")
    assert code == 0, payload
    git(target, *shlex.split(back)[1:])
    work = {name: text.replace("\n", "\r\n").encode()
            for name, text in (("added.py", "ADDED = True\n"), ("extra.py", other), ("labels.py", EDITED))}
    assert {name: (target / "src" / name).read_bytes() for name in work} == work
    # Undoing the WIP commit leaves HEAD where the work started and every change in the work tree.
    git(target, *shlex.split(undo)[1:])
    assert git(target, "rev-parse", "HEAD") == base
    assert {name: (target / "src" / name).read_bytes() for name in work} == work
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0
    # Without --base, no commit is proven, so the restore names the commit activation started from.
    add_check(planning, target)
    code, payload = reanchor(forge, capsys, planning, reason="Review: export callers also run more_callers.py.")
    assert code == 0, payload
    assert (f"from the commit activation started from with {at} --attr-source=<commit> checkout --no-overlay "
            "<commit> -- src") in payload["next_action"], payload
    reference = " ".join((ROOT / "skills/implement/references/compatibility.md").read_text(encoding="utf-8").split())
    for phrase in ("commit every uncommitted change", "`git add -A --sparse`", "never a bare `git stash`",
                   "ask the user first", "undo the save with `git reset`", "`git reset HEAD~1`", "never push it",
                   "assume-unchanged or skip-worktree", "set them again after the reset", "files HEAD lacks",
                   "`git sparse-checkout reapply`", "delete those the checkout wrote",
                   "`git --literal-pathspecs --attr-source=<base> checkout --no-overlay <base> -- <paths>`",
                   "each move destination the section has created", "Ignored files stay",
                   "`git --literal-pathspecs checkout --no-overlay HEAD -- <paths>`", "needs Git 2.41 or later too",
                   "On Windows", "host timeout"):
        assert phrase in reference, phrase


def test_reanchor_names_files_git_hides_from_the_save(forge, tmp_path, capsys):
    planning, target = workspace(tmp_path)
    write_checks(target)
    base = history_repository(target)["base"]
    # src/extra.py, under the declared folder, is marked skip-worktree and left out of the work tree, as a sparse
    # checkout leaves a file, and a later commit changes it, as a merge would.
    git(target, "update-index", "--skip-worktree", "src/extra.py")
    (target / "src/extra.py").rename(tmp_path / "extra.py")
    declare(planning, {**declared(planning), "source_paths": ["src"]})
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    changed = commit_left_out(target, tmp_path, "src/extra.py")
    # Git trusts the index for a file marked assume-unchanged, so git add -A misses an edit to it, and a restore
    # overwrites it.
    git(target, "update-index", "--assume-unchanged", "src/labels.py")
    (target / "src/labels.py").write_text(EDITED)
    add_check(planning, target)
    code, payload = reanchor(forge, capsys, planning)
    assert code == 0, payload
    action, at = payload["next_action"], in_target(forge, planning)
    clear, mark = (f"{at} update-index --{flag}assume-unchanged -- src/labels.py" for flag in ("no-", ""))
    out = f"{at} update-index --skip-worktree -- src/extra.py"
    # The file left out holds no change, and clearing its mark would commit it as deleted; a checkout of the commit
    # activation started from writes it, though, as that commit holds another version.
    assert (f"ask the user first; Git hides changes to src/labels.py from a commit, so clear its mark with {clear}; "
            "commit every uncommitted change") in action, action
    assert f"undo the save with {at} reset, set the marks again with {mark} and ask the user; " in action, action
    assert ("lacks; a checkout writes src/extra.py, which Git marks skip-worktree and the work tree lacks, wherever "
            f"its commit holds another version, so set its mark again with {out} and delete it if the restore wrote "
            "it; capture --stage baseline") in action, action
    assert (f"never push it; set the mark on src/extra.py again with {out} and delete it if the checkout wrote it; set "
            f"the marks again with {mark}; then capture --stage candidate") in action, action
    # Following it keeps the edit, leaves the other file out, and both marks hold again.
    git(target, *shlex.split(clear)[1:])
    git(target, *shlex.split(f"{at} add -A --sparse")[1:])
    git(target, "commit", "-q", "-m", "WIP")
    git(target, *shlex.split(f"{at} --attr-source={base} checkout --no-overlay {base} -- src")[1:])
    assert (target / "src/extra.py").exists()
    leave_out(target, out, "src/extra.py")
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    git(target, *shlex.split(f"{at} checkout --no-overlay HEAD -- src")[1:])
    git(target, *shlex.split(f"{at} reset HEAD~1")[1:])
    leave_out(target, out, "src/extra.py")
    git(target, *shlex.split(mark)[1:])
    assert (target / "src/labels.py").read_text() == EDITED and not (target / "src/extra.py").exists()
    assert git(target, "ls-files", "-v", "src") == "S src/extra.py\nh src/labels.py"
    assert git(target, "rev-parse", "HEAD") == changed
    assert git(target, "status", "--porcelain", "--untracked-files=no") == ""
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0


def test_a_refused_save_sets_the_marks_again(forge, tmp_path, capsys):
    planning, target = hidden_edit(forge, tmp_path, capsys)
    action, at = reanchor(forge, capsys, planning)[1]["next_action"], in_target(forge, planning)
    clear, mark = (f"{at} update-index --{flag}assume-unchanged -- src/labels.py" for flag in ("no-", ""))
    assert f"if hooks refuse the commit, undo the save with {at} reset, set the marks again with {mark} and" in action
    # A hook refuses the WIP commit once the save cleared the mark and staged the edit; undoing it leaves the edit
    # unstaged and hidden again, as it was, so no later commit takes it.
    hook = target / ".git/hooks/commit-msg"
    hook.write_text("#!/bin/sh\nexit 1\n")
    hook.chmod(0o755)
    git(target, *shlex.split(clear)[1:])
    git(target, *shlex.split(f"{at} add -A --sparse")[1:])
    assert subprocess.run(["git", "commit", "-q", "-m", "WIP"], cwd=target, capture_output=True, check=False).returncode
    git(target, *shlex.split(f"{at} reset")[1:])
    git(target, *shlex.split(mark)[1:])
    assert git(target, "ls-files", "-v", "src/labels.py") == "h src/labels.py"
    assert git(target, "status", "--porcelain", "--untracked-files=no") == ""
    assert (target / "src/labels.py").read_text() == EDITED


def test_reanchor_marks_again_only_files_head_holds(forge, tmp_path, capsys):
    planning, target = hidden_edit(forge, tmp_path, capsys, new=["src/new.py"])
    action, at = reanchor(forge, capsys, planning)[1]["next_action"], in_target(forge, planning)
    # The reset takes a file HEAD lacks out of the index, where no mark holds, so naming it would fail the call.
    clear = f"{at} update-index --no-assume-unchanged -- src/labels.py src/new.py"
    mark = f"{at} update-index --assume-unchanged -- src/labels.py"
    assert f"so clear their marks with {clear};" in action and f"set the marks again with {mark}; then" in action
    follow(forge, capsys, planning, target, at, clear, mark)
    assert git(target, "ls-files", "-v", "src") == "H src/extra.py\nh src/labels.py"
    assert (target / "src/new.py").read_text() == "NEW = 2\n" and (target / "src/labels.py").read_text() == EDITED


@pytest.mark.skipif(os.name != "posix", reason="Only POSIX file names hold a backslash")
def test_reanchor_names_hidden_files_as_git_spells_them(forge, tmp_path, capsys):
    planning, target = hidden_edit(forge, tmp_path, capsys, committed=["src/a\\b.py"])
    action, at = reanchor(forge, capsys, planning)[1]["next_action"], in_target(forge, planning)
    names = shlex.join(["src/a\\b.py", "src/labels.py"])
    clear, mark = (f"{at} update-index --{flag}assume-unchanged -- {names}" for flag in ("no-", ""))
    assert f"so clear their marks with {clear};" in action and f"set the marks again with {mark}; then" in action
    follow(forge, capsys, planning, target, at, clear, mark)
    listed = git(target, "ls-files", "-v", "-z", "src").rstrip("\0").split("\0")
    assert listed == ["h src/a\\b.py", "H src/extra.py", "h src/labels.py"]
    assert (target / "src/a\\b.py").read_text() == "NEW = 2\n" and (target / "src/labels.py").read_text() == EDITED


def test_reanchor_names_how_to_find_hidden_files_git_cannot_list(forge, tmp_path, capsys, monkeypatch):
    planning = hidden_edit(forge, tmp_path, capsys)[0]

    def unreadable(_listing: bytes):
        raise ValueError("index file corrupt")

    monkeypatch.setattr(forge.diffs, "hidden_entries", unreadable, raising=False)
    action, at = reanchor(forge, capsys, planning)[1]["next_action"], in_target(forge, planning)
    # The restore would overwrite an edit Git hides, so next_action names how to find them rather than none.
    assert ("ask the user first; Git could not say which files under the paths it hides from a commit (index file "
            f"corrupt), so list them with {at} ls-files -v -- src") in action, action


@pytest.mark.parametrize("work", ["changed", "edited"])
def test_reanchor_restores_a_sparse_checkout(forge, tmp_path, capsys, work):
    planning, target = workspace(tmp_path)
    write_checks(target)
    base = history_repository(target)["base"]
    git(target, "sparse-checkout", "set", "--no-cone", "/*", "!/src/extra.py")
    declare(planning, {**declared(planning), "source_paths": ["src"]})
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    head = base
    if work == "changed":
        # A commit changes the file the sparse checkout leaves out, as a merge would, so a checkout of the commit
        # activation started from writes it.
        head = commit_left_out(target, tmp_path, "src/extra.py")
    else:
        # Work on it brings it back to the work tree, where Git no longer marks it, and only git add --sparse saves it.
        (target / "src/extra.py").write_text("def extra(value):\n    return value  # Edited.\n")
    (target / "src/labels.py").write_text(EDITED)
    add_check(planning, target)
    code, payload = reanchor(forge, capsys, planning)
    assert code == 0, payload
    action, at = payload["next_action"], in_target(forge, planning)
    reapply = f"{at} sparse-checkout reapply"
    assert (f"lacks; run {reapply}, as a checkout writes files the sparse checkout leaves out wherever its commit "
            "holds another version; capture --stage baseline") in action, action
    assert f"never push it; run {reapply} again; then capture --stage candidate" in action, action
    git(target, *shlex.split(f"{at} add -A --sparse")[1:])
    git(target, "commit", "-q", "-m", "WIP")
    git(target, *shlex.split(f"{at} --attr-source={base} checkout --no-overlay {base} -- src")[1:])
    git(target, *shlex.split(reapply)[1:])
    assert not (target / "src/extra.py").exists()
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    git(target, *shlex.split(f"{at} checkout --no-overlay HEAD -- src")[1:])
    git(target, *shlex.split(f"{at} reset HEAD~1")[1:])
    git(target, *shlex.split(reapply)[1:])
    assert git(target, "rev-parse", "HEAD") == head and (target / "src/labels.py").read_text() == EDITED
    if work == "changed":
        assert git(target, "ls-files", "-v", "src") == "S src/extra.py\nH src/labels.py"
        assert not (target / "src/extra.py").exists()
    else:
        assert (target / "src/extra.py").read_text() == "def extra(value):\n    return value  # Edited.\n"
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0


def hidden_edit(forge, tmp_path, capsys, new=(), committed=()):
    """A started section whose work is an edit Git hides: to src/labels.py, marked assume-unchanged, as is each file of
    `new`, staged after activation, and of `committed`, committed before it. Review then declares one more check."""
    planning, target = workspace(tmp_path)
    write_checks(target)
    history_repository(target)
    for name in committed:
        (target / name).write_text("NEW = 1\n")
    if committed:
        commit_at(target, "2000-01-06T00:00:00+00:00", "more source")
    declare(planning, {**declared(planning), "source_paths": ["src"]})
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    for name in new:
        (target / name).write_text("NEW = 1\n")
        git(target, "add", "--", name)
    for name in (*new, *committed):
        (target / name).write_text("NEW = 2\n")
    git(target, "update-index", "--assume-unchanged", "--", "src/labels.py", *new, *committed)
    (target / "src/labels.py").write_text(EDITED)
    add_check(planning, target)
    return planning, target


def follow(forge, capsys, planning, target, at, clear, mark):
    """Saves the work as next_action says, restores the commit activation started from for the baseline, brings the
    work back, undoes the save and sets the marks again, then captures the candidate."""
    head = git(target, "rev-parse", "HEAD")
    git(target, *shlex.split(clear)[1:])
    git(target, *shlex.split(f"{at} add -A --sparse")[1:])
    git(target, "commit", "-q", "-m", "WIP")
    git(target, *shlex.split(f"{at} --attr-source={head} checkout --no-overlay {head} -- src")[1:])
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    git(target, *shlex.split(f"{at} checkout --no-overlay HEAD -- src")[1:])
    git(target, *shlex.split(f"{at} reset HEAD~1")[1:])
    git(target, *shlex.split(mark)[1:])
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0


def commit_left_out(target, tmp_path, path: str) -> str:
    """Commits another version of `path`, which the work tree lacks, keeping it out and marked, as a merge does."""
    version = tmp_path / "left-out.py"
    version.write_text("def extra(value):\n    return value.strip()\n")
    blob = git(target, "hash-object", "-w", str(version))
    git(target, "update-index", "--cacheinfo", f"100644,{blob},{path}")
    git(target, "update-index", "--skip-worktree", "--", path)
    git(target, "commit", "-q", "-m", "a merged change to a file left out")
    return git(target, "rev-parse", "HEAD")


def leave_out(target, command: str, path: str) -> None:
    """Sets a left-out file's mark again and deletes it if a checkout wrote it, as next_action says."""
    git(target, *shlex.split(command)[1:])
    (target / path).unlink(missing_ok=True)


def in_target(forge, planning) -> str:
    """How a re-anchor's restore starts Git: in the target, with pathspecs read literally."""
    return f"git -C {shlex.quote(str(forge.mutable_inputs.target_directory(planning)))} --literal-pathspecs"


def test_reanchor_restore_takes_in_moved_files(forge, tmp_path, capsys):
    planning, target = workspace(tmp_path)
    write_checks(target)
    old, new = target / "src/old.py", target / "src/new.py"
    old.write_text("OLD = 1\n")
    repository(target)
    base = commit_at(target, "2000-01-01T00:00:00+00:00", "base")
    declare(planning, {**declared(planning), "source_paths": ["src/labels.py", "src/old.py"],
                       "source_moves": {"src/old.py": "src/new.py"}})
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    # Before the move, its destination is no path Git knows, which would stop the whole checkout, so none is named.
    add_check(planning, target, "tests/early_callers.py")
    code, payload = reanchor(forge, capsys, planning, reason="Review: early callers also run.")
    assert code == 0, payload
    at = in_target(forge, planning)
    assert f"{at} checkout --no-overlay HEAD -- src/labels.py src/old.py, even" in payload["next_action"], payload
    old.rename(new)  # The section's declared move; review then declares one more check.
    add_check(planning, target)
    code, payload = reanchor(forge, capsys, planning)
    assert code == 0, payload
    # The restore and the return name the move's destination too, which no declared source path covers.
    paths = "src/labels.py src/old.py src/new.py"
    restore = f"{at} --attr-source=<commit> checkout --no-overlay <commit> -- {paths}"
    back = f"{at} checkout --no-overlay HEAD -- {paths}"
    assert restore in payload["next_action"] and back in payload["next_action"], payload
    git(target, "add", "-A")
    git(target, "commit", "-q", "-m", "WIP")
    git(target, *shlex.split(restore.replace("<commit>", base))[1:])
    assert old.read_text() == "OLD = 1\n" and not new.exists()
    code, payload = verify(forge, capsys, planning, target, "baseline")
    assert code == 0, payload
    git(target, *shlex.split(back)[1:])
    assert new.read_text() == "OLD = 1\n" and not old.exists()
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0


def test_finish_review_lists_a_hand_edited_change_once(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    edit_contract(planning)
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    strip_events(planning, "amended")  # The re-anchor saves it again, at the time the pair keeps.
    add_check(planning, target)
    assert reanchor(forge, capsys, planning)[0] == 0
    [entry] = saved_pair(forge, planning)["reanchors"]
    [step] = entry["amendments"]
    kept = {"amendments": [{"section": SECTION, "finding": REASON, "timestamp": step["amended_at"]}],
            "reanchors": [{"section": SECTION, "finding": FINDING, "timestamp": entry["reanchored_at"]}]}
    assert {field: forge.actions.whole_change_review(planning).get(field) for field in kept} == kept
    path = planning / "implementation/nicodeen-progress.json"
    saved = json.loads(path.read_text())
    edited = [event for event in saved["events"] if event["stage"] in ("amended", "reanchored")]
    assert len(edited) == 2, saved
    # A hand edit left both events naming no step or receipt; the pair's copies equal their rows, so each lists once.
    # (An amended event whose compatibility is an empty object still counts as a step, which later runs refuse as a
    # conflict, so this one loses the field.)
    for event in edited:
        if event["stage"] == "amended":
            del event["compatibility"]
        else:
            event["compatibility"] = {}
    path.write_text(json.dumps(saved))
    review = forge.actions.whole_change_review(planning)
    assert {field: review.get(field) for field in kept} == kept, review
    twice = {field: rows * 2 for field, rows in kept.items()}
    # Saved rows never merge: two alike hand-edited events both list, and each pair copy still drops once.
    path.write_text(json.dumps({**saved, "events": [*saved["events"], *edited]}))
    review = forge.actions.whole_change_review(planning)
    assert {field: review.get(field) for field in kept} == twice, review
    # Runs match a change by the step or receipt an event names, so a later run saves the pair's copies again, keeping
    # the amendment chain in order; each hand-edited event then drops the copy that run saved, so each still lists once.
    path.write_text(json.dumps(saved))
    code, payload = amend(forge, capsys, planning)
    assert code == 0 and payload["note"].count("this run saved it again") == 2, payload
    review = forge.actions.whole_change_review(planning)
    assert {field: review.get(field) for field in kept} == kept, review
    # A run after it finds nothing more to save.
    before = path.read_bytes()
    code, payload = amend(forge, capsys, planning)
    assert (code, payload.get("error_code")) == (1, "amendment-unneeded") and path.read_bytes() == before, payload


def test_finish_review_keeps_a_change_alike_a_named_one(forge, tmp_path, capsys):
    planning, _ = started(forge, capsys, tmp_path)
    edit_contract(planning)
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    edit_contract(planning, "After review, modify `normalize", "After a second review, modify `normalize")
    assert amend(forge, capsys, planning, "--reason", LATER)[0] == 0
    path = planning / "implementation/nicodeen-progress.json"
    saved = json.loads(path.read_text())
    first, second = [event for event in saved["events"] if event["stage"] == "amended"]
    # The pair's second step reads as the first event does, as two changes saved in one second with one finding can;
    # progress lost its event, and the first event still names its own step, so it drops no copy.
    receipt = forge.compatibility.receipt_path(planning, SECTION)
    pair = json.loads(receipt.read_text())
    pair["amendments"][1].update(finding=REASON, amended_at=first["timestamp"])
    receipt.write_text(json.dumps(pair))
    path.write_text(json.dumps({**saved, "events": [event for event in saved["events"] if event is not second]}))
    row = {"section": SECTION, "finding": REASON, "timestamp": first["timestamp"]}
    assert forge.actions.whole_change_review(planning)["amendments"] == [row, row]


def test_finish_review_drops_no_copy_of_another_stage(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    add_check(planning, target)
    assert reanchor(forge, capsys, planning)[0] == 0
    [entry] = saved_pair(forge, planning)["reanchors"]
    strip_events(planning, "reanchored")
    # Progress lost the re-anchor's event, and a hand edit added an amendment that names no step but reads as the
    # re-anchor, by finding and time; an amendment holds no re-anchor, so both list.
    path = planning / "implementation/nicodeen-progress.json"
    saved = json.loads(path.read_text())
    row = {"section": SECTION, "finding": FINDING, "timestamp": entry["reanchored_at"]}
    hand = {"timestamp": row["timestamp"], "section": SECTION, "stage": "amended", "command": None, "result": None,
            "notes": None, "reason": FINDING}
    path.write_text(json.dumps({**saved, "events": [*saved["events"], hand]}))
    review = forge.actions.whole_change_review(planning)
    assert (review.get("amendments"), review.get("reanchors")) == ([row], [row]), review


def test_finish_review_drops_one_copy_for_each_hand_edited_row(forge, tmp_path, capsys):
    planning, _ = started(forge, capsys, tmp_path)
    edit_contract(planning)
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    edit_contract(planning, "After review, modify `normalize", "After a second review, modify `normalize")
    assert amend(forge, capsys, planning, "--reason", LATER)[0] == 0
    # The pair keeps two steps that read alike, as two changes saved in one second with one finding can; progress lost
    # both events, and a hand edit left one event that names no step.
    receipt = forge.compatibility.receipt_path(planning, SECTION)
    pair = json.loads(receipt.read_text())
    first = pair["amendments"][0]
    pair["amendments"][1].update(finding=REASON, amended_at=first["amended_at"])
    receipt.write_text(json.dumps(pair))
    row = {"section": SECTION, "finding": REASON, "timestamp": first["amended_at"]}
    path = planning / "implementation/nicodeen-progress.json"
    saved = json.loads(path.read_text())
    hand = {"timestamp": row["timestamp"], "section": SECTION, "stage": "amended", "command": None, "result": None,
            "notes": None, "reason": REASON, "compatibility": {}}
    path.write_text(json.dumps({**saved, "events": [*(event for event in saved["events"] if event["stage"] != "amended"),
                                                    hand]}))
    # The edited event drops one copy; the other copy is a change of its own.
    assert forge.actions.whole_change_review(planning)["amendments"] == [row, row]


def test_an_amended_event_carries_its_steps_time(forge, tmp_path, capsys, monkeypatch):
    planning, _ = started(forge, capsys, tmp_path)
    edit_contract(planning)
    # Each time read is a second after the one before, as when a run waits for a capture's lock.
    start, ticks = datetime.now(timezone.utc).replace(microsecond=0), itertools.count()
    monkeypatch.setattr(forge.storage, "now_iso", lambda: (start + timedelta(seconds=next(ticks))).isoformat())
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    [step] = saved_pair(forge, planning)["amendments"]
    path = planning / "implementation/nicodeen-progress.json"
    saved = json.loads(path.read_text())
    [event] = [item for item in saved["events"] if item["stage"] == "amended"]
    assert event["timestamp"] == step["amended_at"], (event, step)
    # So a hand edit that leaves the event naming no step still reads as the pair's copy of it: one row.
    event["compatibility"] = {}
    path.write_text(json.dumps(saved))
    assert forge.actions.whole_change_review(planning)["amendments"] == [
        {"section": SECTION, "finding": REASON, "timestamp": step["amended_at"]}]


STEPS = [("a", "b", "2026-01-01T00:00:00+00:00"), ("b", "a", "2026-01-01T00:00:00+00:00"),
         ("a", "b", "2026-01-01T00:00:00+00:00"), ("b", "c", "2026-01-01T00:00:01+00:00")]


def step(source: str, target: str, when: str, finding: str = REASON) -> dict:
    return {"from": source * 64, "to": target * 64, "finding": finding, "amended_at": when}


def amended_event(entry: dict, section: str = SECTION, **compatibility) -> dict:
    return {"timestamp": entry["amended_at"], "section": section, "stage": "amended", "reason": entry["finding"],
            "compatibility": {**{key: entry[key] for key in ("from", "to", "amended_at")}, **compatibility}}


def test_lost_amendments_match_each_step_once(forge):
    superseded = step("0", "a", "2025-12-31T00:00:00+00:00", LATER)
    entry = {"reason": FINDING, "reanchored_at": "2025-12-31T12:00:00+00:00", "superseded": "d" * 64,
             "amendments": [superseded], "declaration": {"source_paths": [], "check_paths": []}, "base": None}
    own = [step(*item) for item in STEPS]
    pair = {"reanchors": [entry], "amendments": own}

    def lost(events):
        return [(item["reason"], item["compatibility"], item["timestamp"])
                for item in forge.pair_chain.lost_amendments(SECTION, events, pair)]

    def kept(*entries):
        return [(item["finding"], {key: item[key] for key in ("from", "to", "amended_at")}, item["amended_at"])
                for item in entries]

    # The superseded step leads the chain; with no events, every step is lost, in chain order.
    assert lost([]) == kept(superseded, *own)
    assert lost([amended_event(item) for item in (superseded, *own)]) == []
    # Each event names one step: the first two alike steps match once each, so the third still shows.
    assert lost([amended_event(item) for item in (superseded, own[0], own[1], own[3])]) == kept(own[2])
    assert lost([amended_event(item) for item in (superseded, own[0], own[0], own[1], own[3])]) == []
    # Events of another section or stage, steps that are not text and events that are not objects name none.
    others = [amended_event(own[3], section="section-02-export"), {**amended_event(own[3]), "stage": "green"},
              amended_event(own[3], amended_at=[own[3]["amended_at"]]), amended_event(own[3], to={}), "amended",
              {**amended_event(own[3]), "compatibility": None}]
    named = [amended_event(item) for item in (superseded, *own[:3])]
    assert lost([*named, *others]) == kept(own[3])


def test_lost_reanchors_match_each_receipt(forge):
    declaration = {"source_paths": [], "check_paths": []}
    entries = [{"reason": FINDING, "reanchored_at": f"2026-01-0{day}T00:00:00+00:00", "superseded": digit * 64,
                "amendments": [], "declaration": declaration, "base": None} for day, digit in ((1, "a"), (2, "b"))]
    pair = {"reanchors": entries}

    def event(superseded, section=SECTION, stage="reanchored"):
        return {"timestamp": "2026-01-03T00:00:00+00:00", "section": section, "stage": stage, "reason": FINDING,
                "compatibility": {"superseded": superseded}}

    def lost(events):
        return [(item["timestamp"], item["reason"], item["compatibility"]["superseded"])
                for item in forge.pair_chain.lost_reanchors(SECTION, events, pair)]

    both = [(entry["reanchored_at"], entry["reason"], entry["superseded"]) for entry in entries]
    assert lost([]) == both
    assert lost([event("a" * 64)]) == both[1:]
    assert lost([event("a" * 64), event("b" * 64)]) == []
    # A receipt named by another section or stage, or as anything but text, is not named.
    assert lost([event("b" * 64, section="section-02-export"), event("b" * 64, stage="amended"), event(["b" * 64]),
                 event({}), {**event("b" * 64), "compatibility": "b" * 64}, "reanchored", event("a" * 64)]) == both[1:]
    # One that names none still names none when it reads as the lost re-anchor's copy, by finding and time: runs save
    # the copy again; only Finish drops it from its list.
    assert lost([event("a" * 64), {**event({}), "timestamp": entries[1]["reanchored_at"]}]) == both[1:]


def test_stop_gate_reads_a_hand_edited_section(forge, project, capsys, monkeypatch):
    _, planning = project
    stop = {"hook_event_name": "Stop", "stop_hook_active": False}
    event = {"timestamp": "2026-12-04T00:00:00+00:00", "section": [SECTION], "stage": "green", "command": "pytest",
             "result": "1 passed", "notes": None}
    path = planning / "implementation/nicodeen-progress.json"
    # A hand edit made the only event's section a list: it names no section, so nothing shows as worked on.
    path.write_text(json.dumps({"events": [event], "created_at": event["timestamp"]}))
    assert run_hook(forge, capsys, monkeypatch, "stop", stop, planning)[:2] == (0, None)
    # Work an event names beside it still blocks.
    path.write_text(json.dumps({"events": [event, {**event, "section": SECTION}], "created_at": event["timestamp"]}))
    code, answer, _ = run_hook(forge, capsys, monkeypatch, "stop", stop, planning)
    assert code == 0 and answer is not None and answer["decision"] == "block", answer
    assert f"unrecorded sections: {SECTION}" in answer["reason"], answer
