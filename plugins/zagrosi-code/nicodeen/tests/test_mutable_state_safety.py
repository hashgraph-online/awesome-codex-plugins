"""Saved mutable evidence is validated before mutation and bound to its target."""

import ast
import errno
import inspect
import json
import os
from pathlib import Path
import stat
import subprocess
import sys

import pytest

from attestation_support import PLAN, finish, git, new_repository, record_section, run
from forge_test_helpers import MANUAL_WAIVER, ROOT, run_cmd, run_raw, without_user_excludes
from runtime_support import load_runtime
from test_compact_plan import SECTION, make_plan
from test_compatibility_reanchor import add_check, reanchor, strip_events
from test_contract_amendments import started
from test_verification_symlinks import symlink


def setup_args(planning, target=None):
    args = ["implement-setup", "--sections-dir", str(planning / "sections"), "--flight", "off"]
    return [*args, "--target-dir", str(target)] if target is not None else args


def record_args(planning, target=None, section=SECTION):
    args = ["implement-record-section", "--sections-dir", str(planning / "sections"),
            "--section", section, "--review-status", "pass", "--verification-source", "attestation",
            "--verification-outcome", "passed", "--verification", "Targeted label checks passed", *MANUAL_WAIVER,
            "--flight", "off"]
    return [*args, "--target-dir", str(target)] if target is not None else args


@pytest.fixture
def workspace(tmp_path):
    planning = make_plan(tmp_path / "plan")
    target = tmp_path / "target"
    target.mkdir()
    implementation = planning / "implementation"
    implementation.mkdir()
    (implementation / "zagrosi_implement_config.json").write_text(json.dumps({"target_dir": str(target)}))
    (implementation / "zagrosi_implement_state.json").write_text('{"completed_sections":{}}\n')
    (implementation / "forge-progress.json").write_text('{"events":[]}\n')
    return planning, target


def assert_rejected_without_mutation(planning, command):
    paths = [planning / "implementation" / name for name in (
        "zagrosi_implement_config.json", "zagrosi_implement_state.json", "forge-progress.json",
    )]
    before = {path: path.read_bytes() for path in paths}
    result = run_raw(*command)
    assert result.returncode != 0, result.stdout
    assert "Traceback" not in result.stdout + result.stderr
    payload = json.loads(result.stdout)
    assert payload["success"] is False
    assert {path: path.read_bytes() for path in paths} == before


@pytest.mark.parametrize("saved", [
    "null", "[]", '{"completed_sections":["preserve this evidence"]}',
    '{"completed_sections":{},"pending_sections":null}',
    '{"completed_sections":{},"pending_sections":[]}', '{"completed_sections":',
])
@pytest.mark.parametrize("command", ["setup", "record", "next", "status", "postflight"])
def test_malformed_state_is_rejected_before_any_saved_file_changes(workspace, command, saved):
    planning, target = workspace
    (planning / "implementation/zagrosi_implement_state.json").write_text(saved)
    commands = {
        "setup": setup_args(planning, target),
        "record": record_args(planning, target),
        "next": ["next-section", "--planning-dir", str(planning)],
        "status": ["status", "--path", str(planning)],
        "postflight": ["postflight", "--phase", "implement", "--planning-dir", str(planning), "--strict"],
    }
    assert_rejected_without_mutation(planning, commands[command])


@pytest.mark.parametrize("saved", ["[]", '{"events":null}', '{"events":{}}', '{"events":'])
def test_malformed_progress_is_rejected_without_losing_saved_events(workspace, saved):
    planning, _ = workspace
    (planning / "implementation/forge-progress.json").write_text(saved)
    assert_rejected_without_mutation(planning, [
        "implement-progress", "--planning-dir", str(planning), "--section", SECTION, "--stage", "green",
    ])


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
def test_retargeting_reopens_bound_completion_without_deleting_evidence(tmp_path, depth):
    planning = make_plan(tmp_path / "plan", depth)
    original, replacement = tmp_path / "original", tmp_path / "replacement"
    original.mkdir()
    replacement.mkdir()
    run_cmd(*setup_args(planning, original))
    run_cmd(*record_args(planning))
    state = planning / "implementation/zagrosi_implement_state.json"
    before = state.read_bytes()

    result = run_cmd(*setup_args(planning, replacement))

    assert result["target_dir"] == str(replacement)
    assert result["completed_sections"] == []
    assert result["remaining_sections"] == [SECTION]
    assert result["next_section"] == SECTION
    assert state.read_bytes() == before
    assert run_cmd("next-section", "--planning-dir", str(planning))["next_section"] == SECTION


def test_setup_without_override_retains_saved_target_from_another_working_directory(workspace, tmp_path):
    planning, target = workspace
    run_cmd(*record_args(planning))
    unrelated = tmp_path / "unrelated"
    unrelated.mkdir()

    result = run_cmd(*setup_args(planning), cwd=unrelated)

    assert result["target_dir"] == str(target)
    assert result["completed_sections"] == [SECTION]
    assert result["remaining_sections"] == []


def add_dependent_section(planning):
    second = "section-02-export"
    index = planning / "sections/index.md"
    marker, body = index.read_text().split("END_FORGE_META -->\n", 1)
    section = planning / "sections" / f"{SECTION}.md"
    (planning / "codex-plan.md").write_text(marker + "END_FORGE_META -->\n" + section.read_text())
    index.write_text(body.replace("END_MANIFEST", second + "\nEND_MANIFEST")
                     + f"\n{second} depends on {SECTION}\n")
    (section.parent / f"{second}.md").write_text(section.read_text().replace(SECTION, second).replace("labels.py", "exports.py"))
    return second


def test_explicit_record_target_cannot_borrow_another_targets_predecessor(workspace, tmp_path):
    planning, target = workspace
    second = add_dependent_section(planning)
    run_cmd(*record_args(planning, target))
    other = tmp_path / "other"
    other.mkdir()
    state = planning / "implementation/zagrosi_implement_state.json"
    before = state.read_bytes()

    result = run_raw(*record_args(planning, other, second))

    assert result.returncode != 0, result.stdout
    assert json.loads(result.stdout)["incomplete_predecessors"] == [SECTION]
    assert state.read_bytes() == before


@pytest.mark.parametrize("depth", ["lean", "standard", "deep"])
@pytest.mark.parametrize("same_cwd,saved_target", [(False, False), (True, False), (False, True)])
def test_parallel_readiness_uses_effective_target(tmp_path, depth, same_cwd, saved_target):
    planning = make_plan(tmp_path / "plan", depth)
    second = add_dependent_section(planning)
    original, other = tmp_path / "original", tmp_path / "other"
    original.mkdir()
    other.mkdir()
    run_cmd(*record_args(planning, original))
    config = planning / "implementation/zagrosi_implement_config.json"
    assert not config.exists()
    if saved_target:
        config.write_text(json.dumps({"target_dir": str(original)}))
    files = {path: path.read_bytes() for path in planning.rglob("*") if path.is_file()}

    result = run_cmd("parallel-plan", "--planning-dir", str(planning), cwd=original if same_cwd else other)

    retained = same_cwd or saved_target
    assert result["completed_sections"] == ([SECTION] if retained else [])
    assert result["layers"] == ([[second]] if retained else [[SECTION], [second]])
    assert {path: path.read_bytes() for path in planning.rglob("*") if path.is_file()} == files


def test_valid_legacy_state_remains_readable_and_preserved(workspace):
    planning, target = workspace
    state = planning / "implementation/zagrosi_implement_state.json"
    legacy = {"completed_sections": {SECTION: {
        "review_status": "pass", "verification": ["Checked existing labels"],
        "verification_result": {"version": 1, "source": "inspection", "outcome": "passed",
                                "evidence": ["Checked existing labels"]},
    }}, "historical_note": "Preserve optional legacy metadata"}
    state.write_text(json.dumps(legacy) + "\n")
    before = state.read_bytes()

    result = run_cmd(*setup_args(planning, target))

    assert result["completed_sections"] == [SECTION]
    assert state.read_bytes() == before


def test_setup_expands_explicit_home_directory(workspace, tmp_path, monkeypatch):
    planning, target = workspace
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))

    result = run_cmd(*setup_args(planning, "~/target"))

    assert result["target_dir"] == str(target)


def test_status_and_next_section_use_same_target_without_saved_config(workspace, tmp_path):
    planning, target = workspace
    (planning / "implementation/zagrosi_implement_config.json").unlink()
    run_cmd(*record_args(planning, target))
    state = planning / "implementation/zagrosi_implement_state.json"
    before = state.read_bytes()
    other = tmp_path / "other"
    other.mkdir()

    status = run_cmd("status", "--path", str(planning), cwd=other)
    next_section = run_cmd("next-section", "--planning-dir", str(planning), cwd=other)

    assert status["next_section"] == next_section["next_section"] == SECTION
    assert status["remaining_sections"] == [SECTION]
    assert "integration_verification" not in status
    assert state.read_bytes() == before


# Each lock a plan takes, by the file it guards, relative to the plan's implementation folder.
PLAN_LOCKED = (".mutable-state", "nicodeen-progress.json", "forge-progress.json", "debug.json",
               "code_review/integrity.json", "code_review/exhibits.json", "code_review/rules.json",
               "code_review/a-review.findings.json", "code_review/round-2/b-review.findings.json")
# Every lock the runtime takes, by module and function, with the plan locks it can take. A new lock fails
# test_every_plan_lock_is_listed until it is classified here and, when a plan takes it, in policy.PLAN_LOCKS, with a
# command in plan_run_locks that takes it.
LOCK_SITES = {
    ("adopted.py", "locked"): set(),  # One for each adopted area, in a folder that Git ignores, outside any plan.
    ("debugging.py", "debug_record"): {"debug.json.lock"},
    ("delivery.py", "edit_ledger"): set(),
    ("event_intake.py", "_reproduce"): set(),  # Per fingerprint under the common Git directory, outside any plan.
    ("exhibits.py", "record"): {"code_review/exhibits.json.lock"},
    **{("finish_check.py", name): set() for name in ("_note", "_present", "_put")},  # In undo's store, as below.
    ("installation.py", "install_codex"): set(),
    ("implement_setup.py", "with_plan_locked"): {".mutable-state.lock"},
    ("integrity.py", "integrity_scan"): {"code_review/integrity.json.lock"},
    ("issue_shelf.py", "change"): set(),  # What was read of a repository's issues, under the common Git directory or in .nicodeen.
    ("lessons.py", "add"): set(),  # In the folder of the briefs, which Git ignores.
    ("plugin_cache.py", "materialize_plugin_cache"): set(),
    ("parallel_ledger.py", "edit"): set(),  # In the Git folder of the repository, outside any plan.
    ("reanchor.py", "_reanchor"): {"nicodeen-progress.json.lock", "forge-progress.json.lock"},
    ("reanchor.py", "_restore"): {"nicodeen-progress.json.lock", "forge-progress.json.lock"},
    ("review_findings.py", "_state_lock"): {".mutable-state.lock", "code_review/**/*.findings.json.lock"},
    ("rules.py", "check_command"): {"code_review/rules.json.lock"},
    ("progress.py", "_save_amendment"): {"nicodeen-progress.json.lock", "forge-progress.json.lock"},
    ("progress.py", "implement_progress"): {"nicodeen-progress.json.lock", "forge-progress.json.lock"},
    ("session_links.py", "_add"): set(),
    # A run's own, and the one of an answer: both in its folder under the Git directory.
    **{site: set() for site in (("overnight_run.py", "close"), ("overnight_run.py", "go"), ("unattended.py", "alone"),
                                ("unattended.py", "running"))},
    **{site: set() for site in (("undo_restore.py", "restore"), ("undo_restore.py", "show"), ("undo_save.py", "current"),
                                ("undo_save.py", "save"), ("undo_store.py", "open_store"))},  # Its store, outside any plan.
    ("verification.py", "verification_lock"): {".mutable-state.lock"},
    ("workflow_checks.py", "_run_checks"): set(),  # In Git's own folder, beside undo's store.
}


@pytest.fixture(scope="module")
def runtime():
    return load_runtime(ROOT / "scripts/zagrosi_skills.py")


def lock(runtime, path):
    with runtime.storage.file_lock(path):
        pass


def git_repository(path):
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q"], cwd=path, check=True)
    without_user_excludes(path)
    return path


def staged(repo):
    subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
    return subprocess.run(["git", "diff", "--cached", "--name-only"], cwd=repo, check=True, capture_output=True,
                          text=True).stdout.split()


def ignore_rules(repo, paths):
    """The ignore rule Git ignores each path by, without its leading slash, or None: Git matches it, so `**/` spans
    zero folders or more."""
    names = {path.relative_to(repo).as_posix(): path for path in paths}
    result = subprocess.run(["git", "check-ignore", "--verbose", "--non-matching", "-z", "--stdin"], cwd=repo,
                            input="\0".join(names), capture_output=True, text=True, check=False)
    assert result.returncode in (0, 1), result.stderr  # 1: no path is ignored
    fields = result.stdout.split("\0")  # source, line, rule and path for each path, a rule left empty when none applies
    return {names[fields[at + 3]]: fields[at + 2].removeprefix("/") or None for at in range(0, len(fields) - 1, 4)}


def lock_sites(module):
    """(module, innermost function) for each file_lock or update_json_locked call in a runtime module."""
    sites = set()

    def visit(node, function):
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.Call) and getattr(child.func, "attr", getattr(child.func, "id", None)) in {
                    "file_lock", "update_json_locked"}:
                sites.add((module.name, function))
            visit(child, child.name if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)) else function)

    visit(ast.parse(module.read_text(encoding="utf-8")), None)
    return sites


def plan_run_locks(runtime, repo, evidence, monkeypatch, capsys):
    """The lock files real plan commands take in `repo`'s plans, by the module and function that takes each."""
    taken, file_lock = {}, runtime.storage.file_lock

    def recorded(path, *args, **kwargs):
        # The first caller outside storage.py, as update_json_locked locks for its caller.
        caller = next(frame for frame in inspect.stack(0)[1:] if Path(frame.filename).name != "storage.py")
        lock_path = Path(path).with_name(f"{Path(path).name}.lock")
        taken.setdefault((Path(caller.filename).name, caller.function), set()).add(lock_path.resolve())
        return file_lock(path, *args, **kwargs)

    monkeypatch.setattr(runtime.storage, "file_lock", recorded)
    planning = repo / PLAN
    record_section(runtime, repo)
    finish(runtime, repo)
    # A review saved straight in code_review/, as most are, and one in a round's folder.
    reviews = (planning / "implementation/code_review/whole-change-review.md",
               planning / "implementation/code_review/round-2/whole-change-review.md")
    reviews[1].parent.mkdir(parents=True)
    # A finding citing a capture that stopped while pending makes the check try the plan's verification lock too.
    stopped = planning / "implementation/verification/stopped.json"
    stopped.write_text(json.dumps({"version": 1, "source": "captured", "outcome": "pending"}), encoding="utf-8")
    for review in reviews:
        review.write_text(f"1. `low` `source.py:1`: the value is fixed.\n   - Receipt: `{PLAN}/implementation/"
                          "verification/stopped.json`\n", encoding="utf-8")
    verdicts = planning / "implementation/code_review/rule-verdicts.json"
    verdicts.write_text(json.dumps({"verdicts": []}), encoding="utf-8")
    plan = ("--planning-dir", str(planning), "--target-dir", str(repo))
    for command in (("integrity-scan", *plan, "--base", git(repo, "rev-parse", "HEAD")),
                    # Finish records the rule verdicts under the rules record's lock.
                    ("rules", "check", *plan, "--stage", "finish", "--verdicts", str(verdicts)),
                    *(("review-findings", "check", "--report", str(review), *plan) for review in reviews),
                    # Confirm locks the record before and after its run; the packet reads each record under its lock.
                    ("review-findings", "confirm", "--report", str(reviews[0]), *plan, "--finding", "F1",
                     "--expect-failure", "unexpected total", "--", sys.executable, "-c",
                     "raise SystemExit('unexpected total')"),
                    ("review-packet", *plan),
                    ("usertest-exhibit", *plan, "--evidence-dir", str(evidence), "--file", "home.png", "--req", "REQ-001"),
                    ("debug-record", *plan, "--symptom", "The check fails", "--", sys.executable, "-c",
                     "raise SystemExit(3)")):
        code, result = run(runtime, *command)
        assert code == 0, result
    # Review then changes the design, and the contract follows it through a recorded amendment.
    contract = planning / "sections" / f"{SECTION}.md"
    contract.write_text(contract.read_text().replace("Modify `normalize", "After review, modify `normalize"))
    code, result = run(runtime, "implement-progress", "--planning-dir", str(planning), "--section", SECTION,
                       "--stage", "amended", "--reason", "Review: normalize must also accept str subclasses.")
    assert code == 0, result
    # Review changes a required section's Compatibility declaration, so its pair is re-anchored; once progress loses
    # that event, a rerun saves it again.
    compatible, target = started(runtime, capsys, repo / "compatible")
    add_check(compatible, target)
    code, result = reanchor(runtime, capsys, compatible)
    assert code == 0, result
    strip_events(compatible, "reanchored")
    code, result = reanchor(runtime, capsys, compatible)
    assert code == 0 and result["restored"], result
    plans = planning.resolve(), compatible.resolve()
    return {site: {path for path in paths if any(path.is_relative_to(plan) for plan in plans)}
            for site, paths in taken.items()}


def test_every_plan_lock_is_listed(runtime, tmp_path, monkeypatch, capsys):
    modules = sorted((ROOT / "scripts/forge").rglob("*.py"))
    sites = set().union(*(lock_sites(module) for module in modules if module.name != "storage.py"))
    assert sites == LOCK_SITES.keys()
    assert {".gitignore", *set().union(*LOCK_SITES.values())} == set(runtime.storage.PLAN_IGNORE_RULES)
    # The paths, not only the sites: a real run takes every plan lock each site lists, no other, and Git ignores each.
    repo = new_repository(tmp_path / "repo")
    without_user_excludes(repo)
    evidence = tmp_path / "evidence"
    evidence.mkdir()
    (evidence / "home.png").write_bytes(b"\x89PNG\r\n\x1a\n" + bytes(range(24)))
    plan = (repo / PLAN).resolve()
    taken = plan_run_locks(runtime, repo, evidence, monkeypatch, capsys)
    # Each lock by the rule Git ignores it by, so a path renamed at one of a site's calls fails even when another call
    # keeps the site covered. Only an older plan takes the Forge-era progress lock.
    rules = ignore_rules(repo.resolve(), set().union(*taken.values()))
    # A findings record's lock straight in code_review/ matches `**/` as one in a round's folder does.
    assert [rules.get(plan / f"implementation/code_review/{folder}whole-change-review.findings.json.lock")
            for folder in ("", "round-2/")] == ["code_review/**/*.findings.json.lock"] * 2, rules
    matched = {site: {rules[path] for path in paths} for site, paths in taken.items()}
    assert all(names <= LOCK_SITES.get(site, set()) for site, names in matched.items()), taken
    assert all(matched.get(site, set()) >= names - {"forge-progress.json.lock"}
               for site, names in LOCK_SITES.items()), matched
    locks = {path.relative_to(repo.resolve()).as_posix() for paths in taken.values() for path in paths}
    assert all((repo / name).is_file() for name in locks)
    assert not locks & set(staged(repo)), sorted(locks & set(staged(repo)))


def test_git_add_all_leaves_out_plan_lock_files(runtime, tmp_path):
    repo, planning = git_repository(tmp_path / "repo"), tmp_path / "repo/plans/fix"
    (planning / "implementation").mkdir(parents=True)
    for name in PLAN_LOCKED:
        lock(runtime, planning / "implementation" / name)
    (planning / "status.json").write_text("{}\n")
    (planning / "implementation/poetry.lock").write_text("a user's file\n")
    (planning / "implementation/code_review/a-review.findings.json").write_text("{}\n")  # a record, not a lock
    (planning / "implementation/code_review/round-2/notes.lock").write_text("a user's file\n")
    assert staged(repo) == ["plans/fix/implementation/code_review/a-review.findings.json",
                            "plans/fix/implementation/code_review/round-2/notes.lock",
                            "plans/fix/implementation/poetry.lock", "plans/fix/status.json"]


@pytest.mark.parametrize("name", ["code_review/integrity.json", "code_review/round-2/b-review.findings.json"])
def test_a_nested_lock_alone_writes_the_implementation_ignore_file(runtime, tmp_path, name):
    repo, implementation = git_repository(tmp_path / "repo"), tmp_path / "repo/plan/implementation"
    lock(runtime, implementation / name)
    assert (implementation / ".gitignore").is_file() and not (implementation / "code_review/.gitignore").exists()
    assert staged(repo) == []


def test_lock_ignore_file_leaves_other_files_alone(runtime, tmp_path):
    fresh = tmp_path / "fresh/implementation"
    lock(runtime, fresh / ".mutable-state")
    written = (fresh / ".gitignore").read_bytes()
    stale = tmp_path / "stale/implementation"
    stale.mkdir(parents=True)
    (stale / ".gitignore").write_bytes(written.splitlines(keepends=True)[0] + b"/.mutable-state.lock\n")
    lock(runtime, stale / "debug.json")
    assert (stale / ".gitignore").read_bytes() == written
    own = tmp_path / "own/implementation"
    own.mkdir(parents=True)
    (own / ".gitignore").write_bytes(b"*.log\n")
    lock(runtime, own / ".mutable-state")
    assert (own / ".gitignore").read_bytes() == b"*.log\n"
    lock(runtime, tmp_path / "codex/config.toml")
    lock(runtime, tmp_path / "other/implementation/notes.json")
    lock(runtime, tmp_path / "loose/code_review/a-review.findings.json")
    assert not (tmp_path / "codex/.gitignore").exists() and not (tmp_path / "other/implementation/.gitignore").exists()
    assert not [*(tmp_path / "loose").rglob(".gitignore")]


@pytest.mark.skipif(os.name == "nt", reason="Windows keeps no POSIX permission bits")
def test_a_new_lock_ignore_file_is_readable_by_git_run_as_another_user(runtime, tmp_path):
    """As over a container's mounted checkout, where Git that cannot read it lists the plan's lock files."""
    implementation = tmp_path / "plan/implementation"
    lock(runtime, implementation / ".mutable-state")
    assert stat.S_IMODE((implementation / ".gitignore").stat().st_mode) == 0o644


def test_lock_ignore_file_keeps_a_linked_one(runtime, tmp_path):
    implementation = tmp_path / "plan/implementation"
    implementation.mkdir(parents=True)
    ignore, elsewhere = implementation / ".gitignore", tmp_path / "elsewhere"
    owned = runtime.storage.PLAN_IGNORE_HEADER + b"/x\n"
    elsewhere.write_bytes(owned)
    for target in (elsewhere, tmp_path / "missing"):
        symlink(ignore, target, directory=False)
        lock(runtime, implementation / ".mutable-state")
        assert ignore.is_symlink(), target
        ignore.unlink()
    assert elsewhere.read_bytes() == owned and not (tmp_path / "missing").exists()


@pytest.mark.parametrize("claims", [True, False])
def test_lock_ignore_file_is_rewritten_only_when_owns_plan_ignore_claims_it(runtime, tmp_path, monkeypatch, claims):
    implementation = tmp_path / "plan/implementation"
    implementation.mkdir(parents=True)
    ignore = implementation / ".gitignore"
    # A user's file the rule claims, or nicodeen's own out-of-date file it does not: the rule decides either way.
    before = b"*.log\n" if claims else runtime.storage.PLAN_IGNORE_HEADER + b"/x\n"
    ignore.write_bytes(before)
    monkeypatch.setattr(runtime.storage, "owns_plan_ignore", lambda _: claims)
    lock(runtime, implementation / ".mutable-state")
    assert (ignore.read_bytes() != before) is claims


@pytest.mark.parametrize("stale", [False, True])
def test_a_failed_ignore_write_never_stops_a_plan_lock(runtime, tmp_path, monkeypatch, capsys, stale):
    implementation = tmp_path / "plan/implementation"
    implementation.mkdir(parents=True)
    ignore, state = implementation / ".gitignore", implementation / ".mutable-state"
    before = runtime.storage.PLAN_IGNORE_HEADER + b"/x\n" if stale else None
    if before:
        ignore.write_bytes(before)

    def disk_full(path, _content, **_options):
        raise OSError(errno.ENOSPC, "No space left on device", str(path))

    monkeypatch.setattr(runtime.storage, "write_bytes", disk_full)
    with runtime.storage.file_lock(state):
        with pytest.raises(TimeoutError), runtime.storage.file_lock(state, timeout_seconds=0.05):
            pass  # another command waits: the lock is held all the same
    assert capsys.readouterr().err.count("lock ignore file skipped") == 1
    assert (ignore.read_bytes() if ignore.exists() else None) == before


def test_plan_records_hold_only_the_ignore_file_nicodeen_wrote(runtime, tmp_path):
    planning = tmp_path / "plan"
    ignore = planning / "implementation/.gitignore"
    ignore.parent.mkdir(parents=True)
    ignore.write_bytes(b"*.lock\n")  # the user's own, as before this release: still a source input
    assert ignore not in runtime.mutable_inputs.planning_records(planning, [])
    ignore.unlink()
    assert ignore in runtime.mutable_inputs.planning_records(planning, [])  # Another run may be writing it right now.
    lock(runtime, planning / "implementation/.mutable-state")
    assert ignore in runtime.mutable_inputs.planning_records(planning, [])


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs POSIX permissions that bind the caller")
def test_an_unreadable_ignore_file_never_stops_a_plan_lock(runtime, tmp_path, capsys):
    implementation = tmp_path / "plan/implementation"
    implementation.mkdir(parents=True)
    ignore = implementation / ".gitignore"
    ignore.write_bytes(b"*.log\n")
    ignore.chmod(0)
    try:
        lock(runtime, implementation / ".mutable-state")
    finally:
        ignore.chmod(0o644)
    assert "lock ignore file skipped" in capsys.readouterr().err and ignore.read_bytes() == b"*.log\n"


@pytest.mark.skipif(os.name == "nt" or os.geteuid() == 0, reason="needs POSIX permissions that bind the caller")
def test_plan_records_keep_an_unreadable_ignore_file_as_a_source_input(runtime, tmp_path):
    planning = tmp_path / "plan"
    ignore = planning / "implementation/.gitignore"
    lock(runtime, planning / "implementation/.mutable-state")  # nicodeen's own, header and all
    ignore.chmod(0)
    try:
        records = runtime.mutable_inputs.planning_records(planning, [])
    finally:
        ignore.chmod(0o644)
    assert ignore not in records
