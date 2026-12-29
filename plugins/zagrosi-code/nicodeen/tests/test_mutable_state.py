"""Mutable completion stays current and survives concurrent writers."""

import errno
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import threading

import pytest

from forge_test_helpers import MANUAL_WAIVER, ROOT, git_out, hold_lock_for, run_cmd
from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan
from test_project_commands import BOUND_BY_PERMISSIONS, unreadable


@pytest.fixture
def forge():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


def record(planning, section=SECTION, *args):
    return run_cmd("implement-record-section", "--sections-dir", str(planning / "sections"),
                   "--section", section, "--review-status", "pass", "--verification-outcome", "passed", "--verification-source", "attestation", "--verification", "pytest -q", *MANUAL_WAIVER,
                   "--flight", "off", *args)


@pytest.mark.parametrize("review", [
    "Verdict: pass / blocked\nReviewed: output and errors.\n",
    "Verdict: pass\nReviewed: output and errors.\nBLOCKED: lost data.\n",
    "No blocking findings.\n```text\nunclosed example\n",
])
def test_legacy_completion_uses_shared_review_contract(forge, tmp_path, review):
    planning = make_plan(tmp_path / "plan")
    path = planning / "implementation/code_review" / f"{SECTION}-review.md"
    path.parent.mkdir(parents=True)
    path.write_text(review + "Verification: `pytest -q` passed.\n")
    findings = forge.state.completion_evidence_findings(planning, SECTION, {})
    assert "missing-review-status" in {finding.code for finding in findings}


def test_changed_contract_reopens_completion(forge, tmp_path):
    planning = make_plan(tmp_path / "plan")
    record(planning)
    assert forge.state.completed_sections(planning) == {SECTION}
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text().replace("value.strip()", "value.strip().lower()"))
    assert forge.state.completed_sections(planning) == set()
    findings, _ = forge.state.implementation_state_analysis(planning)
    assert "stale-completion-contract" in {finding.code for finding in findings}


def test_unrelated_requirements_do_not_invalidate_completion(forge, tmp_path):
    from test_resume_guidance import documented_detached_plan

    planning = documented_detached_plan(tmp_path / "plan", "lean")
    spec = planning / "spec.md"
    spec.write_text(spec.read_text() + "\nREQ-002: Unrelated export.\n")
    plan = planning / "codex-plan.md"
    plan.write_text(plan.read_text() + "\nREQ-002: Unrelated export, verified by `test_export`.\n")
    index = planning / "sections/index.md"
    second = "section-02-export"
    index.write_text(index.read_text().replace("END_MANIFEST", second + "\nEND_MANIFEST"))
    section = planning / "sections" / f"{SECTION}.md"
    (section.parent / f"{second}.md").write_text(section.read_text().replace(SECTION, second).replace("REQ-001", "REQ-002").replace("labels", "exports").replace("test_trim_edges", "test_export"))
    record(planning)
    spec.write_text(spec.read_text().replace("Unrelated export", "Unrelated pagination"))
    assert forge.state.completed_sections(planning) == {SECTION}


def test_relevant_requirement_edit_invalidates_completion(forge, tmp_path):
    planning = make_plan(tmp_path / "plan")
    record(planning)
    spec = planning / "spec.md"
    spec.write_text(spec.read_text().replace("preserve internal whitespace and case", "lowercase the result"))
    assert forge.state.completed_sections(planning) == set()


def test_linked_decision_edit_invalidates_completion(forge, tmp_path):
    planning = make_plan(tmp_path / "plan")
    decision = planning / "normalization-policy.md"
    decision.write_text("# Normalization\n\nPreserve Unicode.\n")
    section = planning / "sections" / f"{SECTION}.md"
    section.write_text(section.read_text() + "\nFollow [policy](../normalization-policy.md#normalization).\n")
    record(planning)
    decision.write_text(decision.read_text().replace("Preserve Unicode", "Strip non-ASCII characters"))
    assert forge.state.completed_sections(planning) == set()


def test_explicit_external_spec_can_link_its_own_contract(forge, tmp_path):
    planning = make_plan(tmp_path / "plan")
    source = tmp_path / "requirements.md"
    source.write_text("# Requirements\n\nREQ-001: Preserve case. See [details](#details).\n\n## Details\n\nPreserve Unicode.\n")
    index = planning / "sections/index.md"
    index.write_text(index.read_text().replace('"source": "spec.md"', '"source": "../requirements.md"'))
    record(planning)
    assert forge.state.completed_sections(planning) == {SECTION}
    source.write_text(source.read_text().replace("Preserve Unicode", "Reject Unicode"))
    assert forge.state.completed_sections(planning) == set()


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="POSIX named pipes")
def test_code_observation_rejects_fifo_without_opening_a_stream(forge, tmp_path):
    planning = make_plan(tmp_path / "plan")
    source = tmp_path / "src/labels.py"
    source.parent.mkdir()
    os.mkfifo(source)
    with pytest.raises(ValueError, match="not a regular file"):
        forge.state.contract_snapshot(planning, SECTION, target_dir=tmp_path)


def test_changed_predecessor_contract_blocks_completed_successor(forge, tmp_path):
    planning = make_plan(tmp_path / "plan")
    second = "section-02-export"
    index = planning / "sections/index.md"
    metadata, body = index.read_text().split("END_FORGE_META -->\n", 1)
    section = planning / "sections" / f"{SECTION}.md"
    (planning / "codex-plan.md").write_text(metadata + "END_FORGE_META -->\n" + section.read_text())
    index.write_text(body.replace("END_MANIFEST", second + "\nEND_MANIFEST") + f"\n{second} depends on {SECTION}\n")
    (planning / "sections" / f"{second}.md").write_text(section.read_text().replace("labels.py", "exports.py"))
    record(planning)
    record(planning, second)
    assert forge.state.completed_sections(planning) == {SECTION, second}
    section.write_text(section.read_text().replace("value.strip()", "value.strip().lower()"))
    assert forge.state.completed_sections(planning) == set()
    record(planning)
    assert forge.state.completed_sections(planning) == {SECTION}


def test_code_observations_change_without_revoking_completed_contract(forge, tmp_path):
    planning = make_plan(tmp_path / "plan")
    source = tmp_path / "src/labels.py"
    source.parent.mkdir()
    source.write_text("def normalize(value): return value.strip()\n")
    record(planning, SECTION, "--target-dir", str(tmp_path))
    saved = forge.state.load_implementation_state(planning)["completed_sections"][SECTION]["input_snapshot"]
    source.write_text("def normalize(value): return value.strip().lower()\n")
    current = forge.state.contract_snapshot(planning, SECTION, target_dir=tmp_path)
    assert current["contract"] == saved["contract"]
    assert current["code"] != saved["code"]
    assert forge.state.completed_sections(planning) == {SECTION}
    assert forge.state.implementation_recording_status(planning)["changed_code_sections"] == [SECTION]


def test_legacy_records_explicitly_remain_unbound(forge, tmp_path):
    planning = make_plan(tmp_path / "plan")
    state = {"completed_sections": {SECTION: {"review_status": "pass", "verification": ["pytest -q"]}}}
    assert forge.state.completed_sections(planning, state) == set()
    assert forge.state.implementation_recording_status(planning, state)["verification_sources"] == {SECTION: "legacy_unknown"}


def test_failed_atomic_write_preserves_existing_state(forge, tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    path.write_text('{"value":"before"}\n')
    previous = path.read_bytes()
    def fail(*args):
        raise OSError("injected replacement failure")
    monkeypatch.setattr(forge.storage.os, "replace", fail)
    with pytest.raises(OSError, match="replacement failure"):
        forge.storage.write_json(path, {"value": "after"})
    assert path.read_bytes() == previous
    assert list(tmp_path.iterdir()) == [path]


def test_atomic_write_waits_briefly_for_a_reader_to_close_the_file(forge, tmp_path, monkeypatch):
    """Windows refuses to replace a file a reader holds open, as review-findings check may hold a receipt a capture
    is saving; the write waits for the reader to close it, and fails only once the wait runs out."""
    path = tmp_path / "state.json"
    path.write_text('{"value":"before"}\n')
    reader = path.open("rb")
    threading.Timer(0.2, reader.close).start()
    monkeypatch.setattr(forge.storage, "REPLACE_WAIT_SECONDS", 30.0)
    forge.storage.write_json(path, {"value": "after"})  # on Windows, once the reader closes the file
    assert json.loads(path.read_text()) == {"value": "after"}
    calls = []

    def refused(*args):
        calls.append(args)
        raise PermissionError("in use by another process")

    monkeypatch.setattr(forge.storage.os, "replace", refused)
    monkeypatch.setattr(forge.storage, "REPLACE_WAIT_SECONDS", 0.05)
    with pytest.raises(PermissionError, match="in use"):
        forge.storage.write_json(path, {"value": "again"})
    assert len(calls) > 1 and json.loads(path.read_text()) == {"value": "after"}
    assert list(tmp_path.iterdir()) == [path]


def test_a_file_that_windows_shuts_while_it_is_replaced_is_read_a_moment_later(forge, tmp_path, monkeypatch):
    """As when someone asks how far a run is while its runner saves that."""
    path, real, refused = tmp_path / "run.json", Path.read_text, []
    forge.storage.write_json(path, {"round": -1})

    def replacing(self, *args, **options):
        if self == path and len(refused) < 2:
            refused.append(self)
            raise PermissionError(errno.EACCES, "Permission denied", str(self))
        return real(self, *args, **options)

    monkeypatch.setattr(Path, "read_text", replacing)
    monkeypatch.setattr(forge.storage, "REPLACE_WAIT_SECONDS", 30.0)
    assert forge.storage.load_json(path) == {"round": -1} and len(refused) == 2
    monkeypatch.setattr(forge.storage, "REPLACE_WAIT_SECONDS", 0.0)
    refused.clear()
    with pytest.raises(PermissionError):  # Elsewhere it is shut for good.
        forge.storage.load_json(path)


def test_a_state_can_be_read_while_it_is_saved_again_and_again(forge, tmp_path):
    path = tmp_path / "run.json"
    forge.storage.write_json(path, {"round": 0})
    writer = threading.Thread(target=lambda: [forge.storage.write_json(path, {"round": number}) for number in range(1, 200)])
    writer.start()
    rounds = [0]
    while writer.is_alive():
        rounds.append(forge.storage.load_json(path)["round"])
    writer.join()
    assert rounds == sorted(rounds) and forge.storage.load_json(path) == {"round": 199}


def test_lock_is_released_when_owner_process_exits(forge, tmp_path):
    path = tmp_path / "state.json"
    child = subprocess.run([sys.executable, "-c", """
import os, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from runtime_support import load_runtime
forge = load_runtime(Path(sys.argv[2]))
with forge.storage.file_lock(Path(sys.argv[3])):
    os._exit(0)
""", str(ROOT / "tests"), str(ROOT / "scripts/zagrosi_skills.py"), str(path)], capture_output=True, text=True)
    assert child.returncode == 0, child.stderr
    with forge.storage.file_lock(path, timeout_seconds=.1):
        forge.storage.write_json(path, {"released": True})
    assert json.loads(path.read_text()) == {"released": True}


@pytest.mark.parametrize("stuck", [False, True])
def test_lock_outlasts_a_slow_peer_command(forge, tmp_path, monkeypatch, stuck):
    # A peer holds the lock for its whole command, which a slow machine stretches past the old five seconds.
    budget = forge.storage.LOCK_WAIT_SECONDS
    elapsed = hold_lock_for(monkeypatch, forge.storage, budget + 1 if stuck else 7)
    if stuck:
        with (pytest.raises(TimeoutError, match="Timed out waiting for state lock"),
              forge.storage.file_lock(tmp_path / "state.json")):
            pass
        assert elapsed[0] >= budget
        return
    with forge.storage.file_lock(tmp_path / "state.json"):
        assert elapsed[0] >= 7


def test_lock_errors_other_than_contention_are_not_retried(forge, tmp_path):
    descriptor = os.open(tmp_path / "lock", os.O_RDWR | os.O_CREAT)
    os.close(descriptor)
    with (pytest.raises(OSError) as error,
          forge.storage.exclusive_lock(descriptor, 1, lambda: AssertionError("retried as contention"))):
        pass
    assert error.value.errno == errno.EBADF


def test_concurrent_independent_records_preserve_both(tmp_path):
    planning = make_plan(tmp_path / "plan")
    second = "section-02-export"
    index = planning / "sections/index.md"
    metadata, body = index.read_text().split("END_FORGE_META -->\n", 1)
    section = planning / "sections" / f"{SECTION}.md"
    (planning / "codex-plan.md").write_text(metadata + "END_FORGE_META -->\n" + section.read_text())
    index.write_text(body.replace("END_MANIFEST", second + "\nEND_MANIFEST"))
    (planning / "sections" / f"{second}.md").write_text(section.read_text().replace("labels.py", "exports.py"))
    worker = tmp_path / "record.py"
    worker.write_text('''
import sys, time
from pathlib import Path
sys.path.insert(0, sys.argv[1])
from forge_test_helpers import MANUAL_WAIVER
from runtime_support import load_runtime
forge = load_runtime(Path(sys.argv[2]))
load = forge.state.load_implementation_state
def slow_read(path):
    value = load(path)
    time.sleep(.15)
    return value
forge.state.load_implementation_state = slow_read
raise SystemExit(forge.entrypoint.main([
    "implement-record-section", "--sections-dir", sys.argv[3], "--section", sys.argv[4],
    "--review-status", "pass", "--verification-outcome", "passed", "--verification-source", "attestation", "--verification", "pytest -q", *MANUAL_WAIVER, "--flight", "off",
]))
''')
    processes = [subprocess.Popen([sys.executable, str(worker), str(ROOT / "tests"),
                                  str(ROOT / "scripts/zagrosi_skills.py"), str(planning / "sections"), name],
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
                 for name in (SECTION, second)]
    for process in processes:
        stdout, stderr = process.communicate(timeout=60)  # A busy Windows runner took more than ten.
        assert process.returncode == 0, stdout + stderr
    state = json.loads((planning / "implementation/zagrosi_implement_state.json").read_text())
    assert set(state["completed_sections"]) == {SECTION, second}


class _Unscannable(set):
    """A set that refuses iteration, so an answer that scans it fails."""

    def __iter__(self):
        raise AssertionError("covered scanned the set")


def test_covered_looks_up_parents(forge, tmp_path):
    """Each path costs a lookup per parent, not a scan of every root, and the answers stay as before."""
    covered = forge.mutable_inputs.covered
    plan, notes = tmp_path / "plan", tmp_path / "notes.md"
    roots = _Unscannable({plan, notes})
    assert covered(plan, roots) and covered(plan / "sections" / "a.md", roots) and covered(notes, roots)
    assert not covered(tmp_path / "planning" / "a.md", roots)  # Shares the root's name as a prefix only.
    assert not covered(tmp_path, roots) and not covered(notes.with_suffix(".txt"), roots)
    assert not covered(plan, _Unscannable())
    assert covered(tmp_path / ".notes.md.a1b2c3_4", roots)  # Another run is about to put it in the place of the notes.
    assert not any(covered(tmp_path / name, roots) for name in ("notes.md.a1b2c3_4", ".notes.md.bak", ".other.md.a1b2c3_4"))
    relative = _Unscannable({type(plan)("a")})
    assert covered(type(plan)("a/b"), relative) and not covered(type(plan)("b/a"), relative)
    assert not covered(tmp_path / "a" / "b", relative)  # A relative root never covers an absolute path.


def git_warns(forge, monkeypatch, warning: bytes) -> None:
    """Have Git's inventory warn, as it does about a folder it found but could not open."""
    execute = forge.mutable_inputs.subprocess.run

    def inventory(argv, *args, **kwargs):
        result = execute(argv, *args, **kwargs)
        if "ls-files" in argv:
            result.stderr += warning
        return result

    monkeypatch.setattr(forge.mutable_inputs.subprocess, "run", inventory)


@pytest.mark.parametrize("back", [False, True])
def test_git_inventory_passes_over_a_folder_removed_while_it_lists(forge, tmp_path, monkeypatch, back):
    """Gone by then, the folder took its files with it; one that opens now holds what the listing left out, so it says
    to run again."""
    git_out(tmp_path, "init", "-q")
    (tmp_path / "kept.txt").write_text("v1\n", encoding="utf-8")
    if back:
        (tmp_path / "gone").mkdir()
    git_warns(forge, monkeypatch, b"warning: could not open directory 'gone/': No such file or directory\n")
    if back:
        with pytest.raises(OSError, match=r"Git could not open gone/ in the work tree at .*: No such file or "
                                          r"directory\. It opens now: run again\."):
            forge.mutable_inputs.source_paths(tmp_path)
    else:
        assert list(forge.mutable_inputs.source_paths(tmp_path)) == [tmp_path / "kept.txt"]


@pytest.mark.parametrize("late", [False, True])
def test_git_inventory_says_where_git_works_when_it_cannot_place_the_folder(forge, tmp_path, monkeypatch, late):
    """Git names the folder from the top of its work tree, which the target may lie below."""
    git_out(tmp_path, "init", "-q")
    git_warns(forge, monkeypatch, b"warning: could not open directory 'app/pgdata/': Permission denied\n")
    inventory = forge.mutable_inputs.subprocess.run

    def lost(argv, *args, **kwargs):
        if "rev-parse" in argv and late:
            raise subprocess.TimeoutExpired(argv, kwargs["timeout"])
        return subprocess.CompletedProcess(argv, 128, b"", b"") if "rev-parse" in argv else inventory(argv, *args,
                                                                                                        **kwargs)

    monkeypatch.setattr(forge.mutable_inputs.subprocess, "run", lost)
    with pytest.raises(OSError, match=r"^Git could not open app/pgdata/ in the work tree holding .+: Permission "
                                      r"denied\.$"):
        forge.mutable_inputs.source_paths(tmp_path)


def test_git_that_cannot_start_in_a_folder_that_is_there_stops_the_inventory(forge, tmp_path, monkeypatch):
    """Windows answers so for a folder past its path limit too: walked instead, the tree would hold what Git ignores."""
    def refuse(argv, *args, **kwargs):
        raise NotADirectoryError(errno.ENOTDIR, "The directory name is invalid")

    monkeypatch.setattr(forge.mutable_inputs.subprocess, "run", refuse)
    with pytest.raises(NotADirectoryError, match="The directory name is invalid"):
        forge.mutable_inputs.source_paths(tmp_path)


LINE_BREAKS = [BOUND_BY_PERMISSIONS, pytest.mark.skipif(sys.platform == "win32",
                                                        reason="Windows forbids a line break in a name")]


@pytest.mark.parametrize("name, warning, shown", [
    # Git writes a line break in a folder's name as is, so the name and the reason fall on different lines.
    pytest.param("a\nb", None, "could not open directory 'a\\nb/': ", marks=LINE_BREAKS),
    # Such a name may read as a warning of its own, about a folder removed meanwhile.
    pytest.param("a': No such file or directory\nb", None, "a': No such file or directory\\nb/': ", marks=LINE_BREAKS),
    # Git cuts a warning past 4096 bytes, its reason first.
    (None, b"warning: could not open directory '" + b"n" * 4096, "could not open directory 'nnnn"),
])
def test_git_inventory_stops_at_a_warning_it_cannot_read_whole(forge, tmp_path, monkeypatch, name, warning, shown):
    git_out(tmp_path, "init", "-q")
    closed = tmp_path / (name or "unused")
    if warning is None:
        closed.mkdir()
        (closed / "kept.txt").write_text("v1\n", encoding="utf-8")
    else:
        git_warns(forge, monkeypatch, warning)
    with unreadable(*[closed] * (warning is None)), pytest.raises(OSError, match=re.escape(shown)) as error:
        forge.mutable_inputs.source_paths(tmp_path)
    # Shown escaped, such a name starts no line of its own, as in a brief that lists the warning.
    assert "\n" not in str(error.value), error.value


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("said, shown", [
    (b"fatal: detected dubious ownership in repository at '/srv/app'\nTo add an exception for this directory, call:\n",
     "fatal: detected dubious ownership in repository at '/srv/app'"),
    # A linked worktree whose repository is gone, such as one a container mounts alone.
    (b"fatal: not a git repository: /srv/repo/.git/worktrees/app\n", "fatal: not a git repository: /srv/repo/.git/worktrees/app"),
    # No repository holds the target, so Git has nothing to list there.
    (b"fatal: not a git repository (or any of the parent directories): .git\n", None),
    (b"fatal: not a git repository (or any parent up to mount point /srv)\nStopping at filesystem boundary "
     b"(GIT_DISCOVERY_ACROSS_FILESYSTEM not set).\n", None),
], ids=["dubious-ownership", "worktree-gone", "no-repository", "mount-point"])
def test_a_walk_after_git_refused_the_target_says_why_git_did(forge, tmp_path, monkeypatch, said, shown):
    """Such as for a repository another user owns: once Git trusts it, it lists the target and passes over what it
    ignores, so making the folder readable is not the only way on."""
    (tmp_path / "pgdata").mkdir()
    monkeypatch.setattr(forge.mutable_inputs.subprocess, "run",
                        lambda argv, *_, **__: subprocess.CompletedProcess(argv, 128, b"", said))
    with unreadable(tmp_path / "pgdata"), pytest.raises(PermissionError) as error:
        forge.mutable_inputs.source_paths(tmp_path)
    assert str(tmp_path / "pgdata") in str(error.value), error.value
    remedy = "Make it readable: nicodeen reads every folder of a target that Git does not list."
    assert str(error.value).endswith(f"{remedy} Git did not list it: {shown}" if shown else remedy), error.value


@pytest.mark.skipif(os.name == "nt", reason="Windows names folders in Unicode, so Git's names always decode.")
def test_the_suggested_ignore_line_matches_a_name_that_does_not_decode(forge, tmp_path, monkeypatch):
    """Each byte that does not decode becomes '?', which matches one byte, so the line still names that folder."""
    git_out(tmp_path, "init", "-q")
    git_warns(forge, monkeypatch, b"warning: could not open directory 'caf\xe9 [1]/': Permission denied\n")

    def closed(folder):
        raise PermissionError(errno.EACCES, "Permission denied", str(folder))

    monkeypatch.setattr(forge.storage, "listed", closed)
    with pytest.raises(OSError, match=r"such as with the line /caf\? \\\[1\\\]/ in "):
        forge.mutable_inputs.source_paths(tmp_path)


@pytest.mark.parametrize("strict", [False, True])
def test_a_walk_passes_over_a_folder_removed_while_it_walks(forge, tmp_path, strict):
    """It took its files with it; the folder the walk starts from is still one it must list. A strict walk, as of a
    tree to copy, raises for it."""
    for name in ("gone", "kept"):
        (tmp_path / name).mkdir()
    walk = forge.storage.walk(tmp_path, strict=strict)
    next(walk)
    (tmp_path / "gone").rmdir()
    if strict:
        with pytest.raises(FileNotFoundError):
            list(walk)
    else:
        assert [os.path.basename(folder) for folder, _, _ in walk] == ["kept"]
    with pytest.raises(FileNotFoundError):
        list(forge.storage.walk(tmp_path / "missing"))
