"""A changed Compatibility declaration re-anchors its pair from the original source, never from changed code."""
from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess

from attestation_support import git
from test_compact_plan import ROOT, SECTION, forge, invoke
from test_compatibility_workflows import record, setup, verify, workspace, write_checks
from test_contract_amendments import (REASON, amend, amended_events, edit_contract, held, progress, saved_pair,
                                      started)
from test_state_first import cli, ready, write_workspace

FINDING = "Review: callers also import src/extra.py, so its behavior must stay protected."
EDITED = "def normalize(value):\n    return value.strip()\n"


FENCE = "## Compatibility\n```json\n"


def declared(planning) -> dict:
    text = (planning / "sections" / f"{SECTION}.md").read_text()
    return json.loads(text.partition(FENCE)[2].partition("\n```\n")[0])


def declare(planning, declaration: dict):
    """Replace the section's Compatibility declaration."""
    path = planning / "sections" / f"{SECTION}.md"
    head, _, rest = path.read_text().partition(FENCE)
    path.write_text(head + FENCE + json.dumps(declaration) + "\n```\n" + rest.partition("\n```\n")[2])


def add_check(planning, target, name="tests/more_callers.py"):
    """Declares one more caller check, which reads the label module the way callers.py does."""
    (target / name).write_text((target / "tests/callers.py").read_text())
    current = declared(planning)
    declare(planning, {**current, "check_paths": [*current["check_paths"], name]})


def reanchor(forge, capsys, planning, *args, reason=FINDING, section=SECTION):
    return invoke(forge, capsys, "implement-reanchor", "--planning-dir", str(planning), "--section", section,
                  "--reason", reason, *args)


def history(planning):
    return planning / "implementation/verification/history" / f"{SECTION}-compatibility"


def archive(planning, raw: bytes):
    return history(planning) / f"{hashlib.sha256(raw).hexdigest()}.json"


def repository(target):
    git(target, "init", "-q")
    for key, value in (("user.email", "nicodeen@example.test"), ("user.name", "nicodeen tests"),
                       ("commit.gpgsign", "false"), ("core.autocrlf", "false"), ("maintenance.auto", "false"),
                       ("gc.auto", "0")):
        git(target, "config", key, value)


def commit_at(target, when: str, message: str, *, tree: str | None = None, committed: str | None = None,
              stage: bool = True) -> str:
    """A commit authored at `when` and committed then too, or at `committed`, as amending or rebasing leaves one: of
    the whole work tree, of the index as it stands, or, given a tree, a commit outside any branch."""
    env = {**os.environ, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": committed or when}
    if tree is None:
        if stage:
            git(target, "add", "-A")
        args = ["commit", "-q", "-m", message]
    else:
        args = ["commit-tree", tree, "-m", message]
    result = subprocess.run(["git", *args], cwd=target, env=env, capture_output=True, text=True)
    assert result.returncode == 0, result.stderr
    return result.stdout.strip() if tree is not None else git(target, "rev-parse", "HEAD")


def link_at(target, when: str, name: str, link: str) -> str:
    """A commit holding `name` as a link to `link`, made through the index alone, as a host without links can."""
    blob = subprocess.run(["git", "hash-object", "-w", "--stdin"], cwd=target, input=link, capture_output=True,
                          text=True, check=True).stdout.strip()
    git(target, "update-index", "--add", "--cacheinfo", f"120000,{blob},{name}")
    return commit_at(target, when, f"{name} as a link", stage=False)


def strip_events(planning, stage: str):
    """Progress that lost every event of one stage, as an older copy restored over it would."""
    path = planning / "implementation/nicodeen-progress.json"
    saved = json.loads(path.read_text())
    saved["events"] = [event for event in saved["events"] if event["stage"] != stage]
    path.write_text(json.dumps(saved))


def snapshot(*paths):
    return [path.read_bytes() if path.is_file() else None for path in paths]


def test_declaration_change_carries_the_origin_verbatim(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    path = forge.compatibility.receipt_path(planning, SECTION)
    before = path.read_bytes()
    old = json.loads(before)
    add_check(planning, target)
    # Every command that meets the changed declaration names the re-anchor.
    for code, payload in (verify(forge, capsys, planning, target, "candidate"),
                          setup(forge, capsys, planning, target, "--section", SECTION)):
        assert (code, payload.get("error_code")) == (1, "declaration-changed"), payload
        assert f"implement-reanchor --section {SECTION}" in payload["error"]
    status = forge.compatibility.status(planning, target, SECTION)
    assert (status["stage"], status["error_code"]) == ("reanchor", "declaration-changed"), status
    commands = forge.actions.implementation_commands(planning, SECTION, target_dir=target)
    assert commands["commands"]["reanchor"][-4:] == ["--section", SECTION, "--reason", "<finding>"]
    assert "implement-reanchor" in commands["next_action"]
    code, payload = invoke(forge, capsys, "next-section", "--planning-dir", str(planning))
    assert code == 0 and "implement-reanchor" in forge.agent_view.agent_view(payload)["next_command"], payload
    code, payload = reanchor(forge, capsys, planning)
    assert code == 0, payload
    pair = saved_pair(forge, planning)
    assert pair["origin"] == old["origin"] and pair["declaration"]["check_paths"][-1] == "tests/more_callers.py"
    assert pair["contract_digest"] == forge.compatibility.contract_digest(planning, SECTION)
    assert not {"baseline", "candidate", "amendments"} & set(pair)
    assert pair["prior_attempts"] == [*old["prior_attempts"], {"stage": "baseline", "result": old["baseline"]},
                                      {"stage": "candidate", "result": old["candidate"]}]
    [entry] = pair["reanchors"]
    assert entry == {"reason": FINDING, "reanchored_at": entry["reanchored_at"],
                     "superseded": hashlib.sha256(before).hexdigest(), "amendments": [],
                     "declaration": old["declaration"], "base": None}
    assert archive(planning, before).read_bytes() == before
    event = payload["event"]
    assert (event["stage"], event["reason"], event["timestamp"]) == ("reanchored", FINDING, entry["reanchored_at"])
    status = forge.compatibility.status(planning, target, SECTION)
    assert status["reanchors"] == [{"reason": FINDING, "reanchored_at": entry["reanchored_at"], "base": None,
                                    "source_added": [], "source_dropped": [],
                                    "checks_added": ["tests/more_callers.py"], "checks_dropped": [],
                                    "other_changes": []}]
    assert "re-anchored" in forge.resume.resume_brief(planning, SECTION, target_dir=target)["next_action"]
    # A re-anchor never closes work: the section needs a fresh baseline on its original source, then a candidate.
    assert status["stage"] == "blocked" and "Original source must be restored" in status["error"], status
    assert record(forge, capsys, planning, target)[0] == 1
    labels = target / "src/labels.py"
    labels.write_text("def normalize(value):\n    return value\n")
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    labels.write_text(EDITED)
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0
    code, payload = record(forge, capsys, planning, target)
    assert code == 0, payload
    saved = forge.state.load_implementation_state(planning)["completed_sections"][SECTION]["compatibility"]
    assert saved["reanchors"] == [entry]  # The section record keeps the re-anchor with its evidence.


def history_repository(target) -> dict[str, str]:
    """A repository whose history reaches the original source through commits no base may be: one without
    src/extra.py, one holding it as a link, one with another extra.py and one with other labels."""
    labels, extra = target / "src/labels.py", target / "src/extra.py"
    original = labels.read_text()
    repository(target)
    commits = {"bare": commit_at(target, "2000-01-01T00:00:00+00:00", "no extra.py yet")}
    commits["linked"] = link_at(target, "2000-01-02T00:00:00+00:00", "src/extra.py", "labels.py")
    git(target, "rm", "-q", "--cached", "src/extra.py")  # A host without links keeps a link's type on add.
    extra.write_text("def extra(value):\n    return value.upper()\n")
    commits["other_extra"] = commit_at(target, "2000-01-03T00:00:00+00:00", "another extra.py")
    extra.write_text("def extra(value):\n    return value\n")
    labels.write_text("def normalize(value):\n    return value.lower()\n")
    commits["other_labels"] = commit_at(target, "2000-01-04T00:00:00+00:00", "other labels")
    labels.write_text(original)
    commits["base"] = commit_at(target, "2000-01-05T00:00:00+00:00", "base")
    return commits


def test_added_source_path_needs_a_proven_base(forge, tmp_path, capsys):
    planning, target = workspace(tmp_path)
    write_checks(target)
    commits = history_repository(target)
    base = commits["base"]
    stray = commit_at(target, "2000-01-06T00:00:00+00:00", "outside the branch", tree=f"{base}^{{tree}}")
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    origin = saved_pair(forge, planning)["origin"]
    protected = forge.mutable_inputs.regular_tree_observations(target, ["src/extra.py"])[0]
    labels, extra = target / "src/labels.py", target / "src/extra.py"
    tomorrow = (datetime.now(timezone.utc) + timedelta(days=1)).isoformat()
    # Git dates commits to the second, so a commit dated in the second activation recorded may follow it.
    dated = {**os.environ, "GIT_AUTHOR_DATE": origin["captured_at"], "GIT_COMMITTER_DATE": origin["captured_at"]}
    subprocess.run(["git", "commit", "-q", "--allow-empty", "-m", "same second"], cwd=target, env=dated, check=True)
    same_second = git(target, "rev-parse", "HEAD")
    extra.write_text("def extra(value):\n    return value.strip()\n")
    # Amending folds edits made since activation into a commit that keeps its old author date.
    folded = commit_at(target, "2000-01-05T12:00:00+00:00", "folded edits", committed=tomorrow)
    labels.write_text(EDITED)
    edits = commit_at(target, tomorrow, "section edits")
    path = forge.compatibility.receipt_path(planning, SECTION)
    before = path.read_bytes()

    def refused(phrase, *args):
        code, payload = reanchor(forge, capsys, planning, *args)
        assert (code, payload.get("error_code")) == (1, "reanchor-refused"), payload
        assert phrase in payload["error"], payload
        assert path.read_bytes() == before and not history(planning).exists()

    # Widening a path keeps no source path, yet the base must still reproduce every hash the origin recorded.
    declare(planning, {**declared(planning), "source_paths": ["src"]})
    refused("does not reproduce the origin recorded for src/labels.py", "--base", commits["other_labels"])
    declare(planning, {**declared(planning), "source_paths": ["src/labels.py", "src/extra.py"]})
    refused("--base <commit>")  # A new source path has no origin until a commit proves one.
    refused("not before activation", "--base", edits)  # It may hold the section's own edits.
    refused("not before activation", "--base", folded)
    refused("not before activation", "--base", same_second)
    refused("does not reproduce", "--base", commits["other_labels"])  # It is not the source activation saw.
    refused("holds no src/extra.py", "--base", commits["bare"])
    refused("src/extra.py as links or submodules", "--base", commits["linked"])
    refused("neither HEAD nor an ancestor", "--base", stray)
    refused("names no commit", "--base", "0" * 40)
    # A replacement object cannot stand in for the base: Git reads the commit itself, as a clean clone would.
    git(target, "replace", commits["bare"], base)
    refused("holds no src/extra.py", "--base", commits["bare"])
    git(target, "replace", "-d", commits["bare"])
    # Git's own failure is reported as it is, not as a name that resolves to no commit.
    (target / ".git").rename(target / ".git-kept")
    (target / ".git").write_text("gitdir: ../missing.git\n")
    refused("git rev-parse failed: fatal:", "--base", base)
    (target / ".git").unlink()
    (target / ".git-kept").rename(target / ".git")
    code, payload = reanchor(forge, capsys, planning, "--base", base)
    assert code == 0, payload
    pair = saved_pair(forge, planning)
    assert pair["origin"] == {"source": {**origin["source"], **protected}, "captured_at": origin["captured_at"]}
    assert pair["reanchors"][0]["base"] == base
    status = forge.compatibility.status(planning, target, SECTION)
    assert status["reanchors"][0]["source_added"] == ["src/extra.py"] and status["reanchors"][0]["base"] == base
    # The fresh baseline needs the original source: the base's, for the new path as for the old.
    code, payload = verify(forge, capsys, planning, target, "baseline")
    assert code == 1 and "unchanged original source" in payload["error"], payload
    git(target, "checkout", base, "--", "src")
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    git(target, "checkout", edits, "--", "src")
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0
    # A dropped path leaves the origin, yet its recorded hash still binds any base that adds it back.
    declare(planning, {**declared(planning), "source_paths": ["src/labels.py"]})
    code, payload = reanchor(forge, capsys, planning, reason="Review: export callers never reach extra.py.")
    assert code == 0, payload
    assert saved_pair(forge, planning)["origin"] == origin
    assert payload["reanchor"]["base"] is None
    declare(planning, {**declared(planning), "source_paths": ["src/labels.py", "src/extra.py"]})
    code, payload = reanchor(forge, capsys, planning, "--base", commits["other_extra"])
    assert (code, payload.get("error_code")) == (1, "reanchor-refused"), payload
    assert "does not reproduce the origin recorded for src/extra.py" in payload["error"], payload
    code, payload = reanchor(forge, capsys, planning, "--base", base, reason="Review: they do reach extra.py.")
    assert code == 0, payload
    assert saved_pair(forge, planning)["origin"]["source"] == {**origin["source"], **protected}


def test_a_source_folder_is_proven_from_the_base(forge, tmp_path, capsys):
    planning, target = workspace(tmp_path)
    write_checks(target)
    base = history_repository(target)["base"]
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    origin = saved_pair(forge, planning)["origin"]
    folder = forge.mutable_inputs.regular_tree_observations(target, ["src"])[0]
    (target / "src/extra.py").write_text("def extra(value):\n    return value.strip()\n")
    (target / "src/labels.py").write_text(EDITED)
    # Widening to the folder hashes it as the base holds it, never as the work tree now does.
    declare(planning, {**declared(planning), "source_paths": ["src"]})
    code, payload = reanchor(forge, capsys, planning, "--base", base)
    assert code == 0, payload
    assert saved_pair(forge, planning)["origin"] == {"source": folder, "captured_at": origin["captured_at"]}
    git(target, "checkout", base, "--", "src")
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    # Narrowing back to the file declares a path the live origin lacks; the base proves it again, as recorded.
    declare(planning, {**declared(planning), "source_paths": ["src/labels.py"]})
    code, payload = reanchor(forge, capsys, planning, "--base", base, reason="Review: callers reach labels.py only.")
    assert code == 0, payload
    assert saved_pair(forge, planning)["origin"] == origin


def test_base_reads_files_as_a_checkout_does(forge, tmp_path, capsys):
    # The target is a folder inside its repository, and Git checks the new path out executable, with CRLF endings.
    planning, target = workspace(tmp_path)
    write_checks(target)
    repository(tmp_path)
    (target / ".gitattributes").write_text("src/tool.py text eol=crlf\n")
    tool = target / "src/tool.py"
    tool.write_bytes(b"print('tool')\n")
    git(tmp_path, "add", "-A")
    git(tmp_path, "update-index", "--chmod=+x", "target/src/tool.py")
    base = commit_at(tmp_path, "2000-01-01T00:00:00+00:00", "base", stage=False)
    tool.unlink()
    git(tmp_path, "checkout", "--", "target/src/tool.py")
    assert tool.read_bytes() == b"print('tool')\r\n"
    assert setup(forge, capsys, planning, target)[0] == 0
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    declare(planning, {**declared(planning), "source_paths": ["src/labels.py", "src/tool.py"]})
    code, payload = reanchor(forge, capsys, planning, "--base", base, "--target-dir", str(target))
    assert code == 0, payload
    checked_out = forge.mutable_inputs.regular_tree_observations(target, ["src/tool.py"])[0]
    assert saved_pair(forge, planning)["origin"]["source"]["src/tool.py"] == checked_out["src/tool.py"]
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0  # The work tree is the original source.


def test_reanchor_refusals_change_nothing(forge, tmp_path, capsys, monkeypatch):
    planning, target = started(forge, capsys, tmp_path / "one")
    path = forge.compatibility.receipt_path(planning, SECTION)
    events = planning / "implementation/nicodeen-progress.json"

    def refused(code, *args, where=planning, reason=FINDING, section=SECTION):
        before = snapshot(path, events)
        status, payload = reanchor(forge, capsys, where, *args, reason=reason, section=section)
        assert (status, payload.get("error_code")) == (1, code), payload
        assert snapshot(path, events) == before and not history(planning).exists()
        return payload["error"]

    assert "rerun without --base" in refused("reanchor-refused", "--base", "HEAD")
    with monkeypatch.context() as patched:
        patched.setattr(forge.verification, "verification_lock", held)
        assert f"--section {SECTION} --stage amended" in refused("reanchor-unneeded")
        edit_contract(planning)  # A contract-only change is an amendment, not a re-anchor.
        assert "--stage amended" in refused("reanchor-unneeded")
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    for reason in ("TBD", "<finding>", "One line.\nAnother line."):
        assert "--reason" in refused("reanchor-refused", reason=reason)
    assert "not a section of this plan" in refused("reanchor-refused", section="section-09-unknown")
    add_check(planning, target)
    assert "adds none" in refused("reanchor-refused", "--base", "HEAD")
    with monkeypatch.context() as patched:
        patched.setattr(forge.verification, "verification_lock", held)
        assert "rerun" in refused("reanchor-busy")
        # Progress that disagrees with the pair is refused before the run waits for the lock.
        good = events.read_bytes()
        saved = json.loads(good)
        [step] = [event for event in saved["events"] if event["stage"] == "amended"]
        step["compatibility"]["to"] = "0" * 64
        events.write_text(json.dumps(saved))
        assert "amendment 1" in refused("amendment-conflict")
        events.write_bytes(good)
    changed = declared(planning)

    @contextmanager
    def raced(planning_dir):  # The declaration changes again while the run waits for the lock.
        declare(planning, {**changed, "check_paths": [*changed["check_paths"], "tests/third_callers.py"]})
        yield

    with monkeypatch.context() as patched:
        patched.setattr(forge.verification, "verification_lock", raced)
        assert "changed while this run waited" in refused("reanchor-refused")
    declare(planning, {"version": 1, "mode": "not_required", "reason": "Documentation-only: nothing to preserve."})
    assert "required" in refused("reanchor-refused")
    code, payload = amend(forge, capsys, planning, "--reason", REASON)  # Nor does an amendment name a re-anchor.
    assert (code, payload.get("error_code")) == (1, "amendment-refused"), payload
    assert "restore the declaration" in payload["error"] and "reanchor" not in payload["error"], payload
    declare(planning, changed)
    assert invoke(forge, capsys, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
                  "--stage", "disputed", "--reason", "REQ-001 contradicts the caller contract.",
                  "--requirement", "REQ-001")[0] == 0
    assert "--stage started" in refused("section-unproven")
    assert progress(forge, capsys, planning, "started")[0] == 0
    good = path.read_bytes()
    path.write_text(json.dumps({**json.loads(good), "prior_attempts": "none"}))
    assert "prior_attempts is malformed" in refused("reanchor-refused")
    path.unlink()  # A started section that lost its pair is told to restore it, not to re-anchor anew.
    assert "restore the original receipt" in refused("origin-missing")
    path.write_bytes(good)

    fresh, fresh_target = workspace(tmp_path / "two")
    write_checks(fresh_target)
    add_check(fresh, fresh_target)
    code, payload = reanchor(forge, capsys, fresh, "--target-dir", str(fresh_target))
    assert (code, payload.get("error_code")) == (1, "section-not-activated"), payload
    assert not forge.compatibility.receipt_path(fresh, SECTION).exists()

    run = cli(forge, capsys)
    (tmp_path / "state-first").mkdir()
    state_first = ready(run, write_workspace(tmp_path / "state-first"))
    code, payload = run("implement-reanchor", "--planning-dir", str(state_first), "--section", "section-01-trim",
                        "--reason", FINDING)
    assert (code, payload["error_code"]) == (1, "state-first-plan"), payload


def test_superseded_receipts_stay_in_history(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    path = forge.compatibility.receipt_path(planning, SECTION)
    events = planning / "implementation/nicodeen-progress.json"
    first = path.read_bytes()
    add_check(planning, target)
    assert reanchor(forge, capsys, planning)[0] == 0
    second = path.read_bytes()
    add_check(planning, target, "tests/third_callers.py")
    assert reanchor(forge, capsys, planning, reason="Review: the export callers need their own check.")[0] == 0
    pair = saved_pair(forge, planning)
    assert [entry["superseded"] for entry in pair["reanchors"]] == [hashlib.sha256(raw).hexdigest()
                                                                    for raw in (first, second)]
    assert [entry["amendments"] for entry in pair["reanchors"]] == [[], []]
    assert all(archive(planning, raw).read_bytes() == raw for raw in (first, second))
    assert len(pair["prior_attempts"]) == len(json.loads(first)["prior_attempts"]) + 2
    # An amendment run saves lost re-anchor events again, even for a section that has no amendment to show.
    strip_events(planning, "reanchored")
    code, payload = amend(forge, capsys, planning)
    assert code == 0 and "event" not in payload and payload["note"].count("the re-anchor of") == 2, payload
    assert [item["reason"] for item in payload["restored"]] == [entry["reason"] for entry in pair["reanchors"]]
    assert not amended_events(planning)
    # A live pair whose superseded receipt left history, or changed there, is refused.
    kept = archive(planning, first)
    for damage in (kept.unlink, lambda: kept.write_bytes(first + b"\n")):
        damage()
        status = forge.compatibility.status(planning, target, SECTION)
        assert status["stage"] == "blocked" and "history" in status["error"], status
        code, payload = verify(forge, capsys, planning, target, "baseline")
        assert code == 1 and "history" in payload["error"], payload
        kept.unlink(missing_ok=True)
    kept.write_bytes(first)
    assert forge.compatibility.status(planning, target, SECTION)["stage"] == "blocked"  # Original source next.
    # A receipt in history that disagrees with the origin the pair carries, or holds no pair, is refused too.
    current = path.read_bytes()
    forged = json.loads(first)
    forged["origin"]["captured_at"] = "2000-01-01T00:00:00+00:00"
    for raw in (json.dumps(forged).encode(), json.dumps({**json.loads(first), "amendments": None}).encode(), b"[]"):
        archive(planning, raw).write_bytes(raw)
        pair = json.loads(current)
        pair["reanchors"][0]["superseded"] = hashlib.sha256(raw).hexdigest()
        path.write_text(json.dumps(pair))
        status = forge.compatibility.status(planning, target, SECTION)
        assert status["stage"] == "blocked" and "does not hold" in status["error"], status
        code, payload = verify(forge, capsys, planning, target, "baseline")
        assert code == 1 and "does not hold" in payload["error"], payload
        archive(planning, raw).unlink()
    path.write_bytes(current)
    # That history is retained work: without its receipt and progress, the section cannot start over.
    path.unlink()
    events.unlink()
    code, payload = invoke(forge, capsys, "implement-setup", "--sections-dir", str(planning / "sections"),
                           "--target-dir", str(target), "--section", SECTION, "--flight", "off")
    assert code == 1 and "restore the original receipt" in json.dumps(payload), payload
    assert not path.exists()


def test_amendments_restart_after_a_reanchor(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    edit_contract(planning)
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    add_check(planning, target)
    code, payload = amend(forge, capsys, planning, "--reason", "Review: one more caller needs a check.")
    assert code == 1 and f"implement-reanchor --section {SECTION}" in payload["error"], payload
    code, payload = reanchor(forge, capsys, planning)
    assert code == 0, payload
    pair = saved_pair(forge, planning)
    [entry] = pair["reanchors"]
    # The entry keeps the amendment it superseded, as the superseded receipt bound it; the pair's own chain restarts.
    assert entry["amendments"] == json.loads((history(planning) / f"{entry['superseded']}.json").read_text())[
        "amendments"] and len(entry["amendments"]) == 1 and "amendments" not in pair
    edit_contract(planning, "After review, modify", "After a second review, modify")
    second = "Review: empty labels must stay empty."
    code, payload = amend(forge, capsys, planning, "--reason", second)
    assert code == 0, payload
    pair = saved_pair(forge, planning)
    [step] = pair["amendments"]
    assert step["from"] == pair["contract_digest"] and step["finding"] == second
    assert payload["event"]["compatibility"] == {key: step[key] for key in ("from", "to", "amended_at")}
    brief = forge.resume.resume_brief(planning, SECTION, target_dir=target)
    assert brief["next_action"] != forge.compatibility.UNBOUND_ACTION.format(section=SECTION)
    review = forge.actions.whole_change_review(planning)
    assert [item["finding"] for item in review["amendments"]] == [REASON, second]
    assert review["reanchors"] == [{"section": SECTION, "finding": FINDING, "timestamp": entry["reanchored_at"]}]
    # Progress that lost the re-anchor's event gets it back from the pair, where it happened, on the next amendment
    # run, which needs no change of its own for that, or re-anchor run.
    strip_events(planning, "reanchored")
    code, payload = amend(forge, capsys, planning)
    assert code == 0 and f'the re-anchor of {entry["reanchored_at"]} ("{FINDING}")' in payload["note"], payload
    assert forge.actions.whole_change_review(planning)["reanchors"] == review["reanchors"]
    strip_events(planning, "reanchored")
    code, payload = reanchor(forge, capsys, planning, reason="Review: unused, nothing changed.")
    assert code == 0 and "saved it again" in payload["note"], payload
    events = planning / "implementation/nicodeen-progress.json"
    restored = [event for event in json.loads(events.read_text())["events"] if event["stage"] == "reanchored"]
    assert [(event["timestamp"], event["reason"]) for event in restored] == [(entry["reanchored_at"], FINDING)]
    assert forge.actions.whole_change_review(planning)["reanchors"] == review["reanchors"]
    (target / "src/labels.py").write_text("def normalize(value):\n    return value\n")
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    (target / "src/labels.py").write_text(EDITED)
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0
    assert record(forge, capsys, planning, target)[0] == 0
    assert SECTION in forge.state.completed_sections(planning, target_dir=target)


def test_amendments_survive_lost_progress_across_reanchors(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    path = forge.compatibility.receipt_path(planning, SECTION)
    edit_contract(planning)
    assert amend(forge, capsys, planning, "--reason", REASON)[0] == 0
    [first] = saved_pair(forge, planning)["amendments"]
    # Progress lost the amendment before the re-anchor: the re-anchor saves it again and keeps it in its entry.
    strip_events(planning, "amended")
    add_check(planning, target)
    code, payload = reanchor(forge, capsys, planning)
    assert code == 0 and f'Progress lacked amendment 1 ("{REASON}"' in payload["note"], payload
    assert [event["stage"] for event in payload["restored"]] == ["amended"]
    assert saved_pair(forge, planning)["reanchors"][0]["amendments"] == [first]
    assert [(event["reason"], event["timestamp"]) for event in amended_events(planning)] == [
        (REASON, first["amended_at"])]
    second = "Review: empty labels must stay empty."
    edit_contract(planning, "After review, modify", "After a second review, modify")
    assert amend(forge, capsys, planning, "--reason", second)[0] == 0
    # Progress lost every amendment, superseded ones included: the pair keeps them all, so a rerun saves them again.
    strip_events(planning, "amended")
    code, payload = reanchor(forge, capsys, planning)
    assert code == 0 and payload["note"].count("saved it again") == 2, payload
    assert [event["reason"] for event in amended_events(planning)] == [REASON, second]
    code, payload = amend(forge, capsys, planning)
    assert (code, payload.get("error_code")) == (1, "amendment-unneeded"), payload
    assert len(amended_events(planning)) == 2
    # A pair restored from an older copy leaves a step unbound; the next re-anchor binds it into its entry.
    older = path.read_bytes()
    third = "Review: whitespace-only labels become empty."
    edit_contract(planning, "After a second review, modify", "After a third review, modify")
    assert amend(forge, capsys, planning, "--reason", third)[0] == 0
    [own, unbound] = saved_pair(forge, planning)["amendments"]
    path.write_bytes(older)
    add_check(planning, target, "tests/third_callers.py")
    code, payload = reanchor(forge, capsys, planning, reason="Review: the export callers need their own check.")
    assert code == 0 and "a stopped run saved" in payload["note"], payload
    assert payload["reanchor"]["amendments"] == [own, unbound]
    review = forge.actions.whole_change_review(planning)
    assert [item["finding"] for item in review["amendments"]] == [REASON, second, third]


def test_a_recorded_section_is_recorded_again_after_a_reanchor(forge, tmp_path, capsys):
    planning, target = started(forge, capsys, tmp_path)
    assert record(forge, capsys, planning, target)[0] == 0
    add_check(planning, target)
    assert reanchor(forge, capsys, planning)[0] == 0
    copied = forge.state.load_implementation_state(planning)["completed_sections"][SECTION]["compatibility"]
    error = forge.compatibility.evidence_error(planning, target, SECTION, copied)
    assert "re-anchored after it was recorded" in error and "implement-reanchor" not in error, error
    labels = target / "src/labels.py"
    labels.write_text("def normalize(value):\n    return value\n")
    assert verify(forge, capsys, planning, target, "baseline")[0] == 0
    labels.write_text(EDITED)
    assert verify(forge, capsys, planning, target, "candidate")[0] == 0
    assert record(forge, capsys, planning, target)[0] == 0
    copied = forge.state.load_implementation_state(planning)["completed_sections"][SECTION]["compatibility"]
    assert copied["reanchors"] == saved_pair(forge, planning)["reanchors"]
    assert forge.compatibility.evidence_error(planning, target, SECTION, copied) is None


def test_a_reanchor_stopped_before_its_pair_reruns(forge, tmp_path, capsys, monkeypatch):
    planning, target = started(forge, capsys, tmp_path)
    path = forge.compatibility.receipt_path(planning, SECTION)
    before = path.read_bytes()
    events = snapshot(planning / "implementation/nicodeen-progress.json")
    add_check(planning, target)
    write_json = forge.storage.write_json

    def stopped(destination, value, *args, **kwargs):
        if Path(destination).resolve() == path.resolve():
            raise OSError("disk full")
        return write_json(destination, value, *args, **kwargs)

    with monkeypatch.context() as patched:
        patched.setattr(forge.storage, "write_json", stopped)
        code, payload = reanchor(forge, capsys, planning)
    assert (code, payload.get("error_code")) == (1, "reanchor-unsaved"), payload
    # The archive came first; the pair and progress are as they were, so the rerun re-anchors from them.
    assert path.read_bytes() == before and archive(planning, before).read_bytes() == before
    assert snapshot(planning / "implementation/nicodeen-progress.json") == events
    assert reanchor(forge, capsys, planning)[0] == 0
    assert [item.name for item in history(planning).iterdir()] == [archive(planning, before).name]


def test_compatibility_reference_documents_reanchor():
    reference = ROOT / "skills/implement/references/compatibility.md"
    text = " ".join(reference.read_text(encoding="utf-8").split())
    # The paragraph that says origin never refreshes names the one supported way to change what a pair protects.
    assert ("Origin does not refresh automatically: when review changes the Compatibility declaration, "
            "[re-anchor](#re-anchor-after-review) the pair, which never hashes changed code.") in text
    assert "\n## Re-anchor after review\n" in reference.read_text(encoding="utf-8")
    for phrase in ("implement-reanchor --planning-dir", "`--base <commit>`", "never from the working tree",
                   "authored and committed before the origin's", "dropped paths included", "`amendment-conflict`",
                   "`verification/history/{section}-compatibility/`", "`prior_attempts`", "`--stage baseline`",
                   "a re-anchor closes no work", "`declaration-changed`", "`reanchor`",
                   "`whole_change_review.reanchors`"):
        assert phrase in text, phrase
    # Every refusal the command gives is documented under its own code.
    codes = set(re.findall(r'"(reanchor-[a-z]+)"', (ROOT / "scripts/forge/checks/reanchor.py").read_text(encoding="utf-8")))
    assert codes == {"reanchor-busy", "reanchor-refused", "reanchor-unneeded", "reanchor-unsaved"}
    assert all(f"`{code}`" in text for code in codes), codes
    finish = " ".join((ROOT / "skills/implement/references/finish-review.md").read_text(encoding="utf-8").split())
    assert "each compatibility re-anchor `whole_change_review.reanchors` lists with its finding" in finish
