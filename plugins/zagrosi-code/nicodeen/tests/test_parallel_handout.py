"""What a worker of a parallel build is handed: a worktree that can run the checks, and one page with what its section needs."""

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager, ExitStack
from dataclasses import replace
from datetime import UTC, datetime, timedelta
import json
import os
from pathlib import Path
import re
import shlex
import sys

import pytest

from attestation_support import PLAN, commit, forge as load, git, run
from forge_test_helpers import run_text
from parallel_support import commit_files, desk, Hosts, parallel, Part, plan_repo, planned_project, there, until, write_files
from runtime_support import runtime_scope
from test_project_ledger import AUTH, BILLING

ONE, TWO, THREE = "section-01-one", "section-02-two", "section-03-three"
PARTS = {ONE: Part(("src/one.py", "tests/test_one.py")), TWO: Part(("src/two.py", "tests/test_two.py")),
         THREE: Part(("src/three.py",), after=(ONE,), text="\nOnly the third section knows about zebras.\n")}


@pytest.fixture(scope="module")
def runtime():
    with runtime_scope():
        yield load()


@pytest.fixture
def hosts(tmp_path, monkeypatch):
    return Hosts(tmp_path / "bin", monkeypatch)


def start(runtime, repo: Path, *args: str, code: int = 0) -> dict:
    return parallel(runtime, repo, "start", "--host", "claude", *args, code=code)


def page(repo: Path, section: str) -> str:
    return (desk(repo, section) / PLAN / f"implementation/verification/parallel/{section}-worker.md").read_text(encoding="utf-8")


def ledger(repo: Path) -> dict:
    return json.loads(next((repo / ".git/nicodeen-parallel").glob("*/run.json")).read_text(encoding="utf-8"))


def test_worktree_can_run_the_checks(runtime, hosts, tmp_path):
    """The worktree gets the installs and the local files that the checkout has, and the plan as it is now."""
    installs = Path(hosts.folder) / ("npm.cmd" if os.name == "nt" else "npm")
    installs.write_text("@mkdir node_modules\n@echo %*> node_modules\\ran\n@echo again> package-lock.json\n" if os.name == "nt" else
                        '#!/bin/sh\nmkdir node_modules && echo "$@" > node_modules/ran && echo again > package-lock.json\n')
    installs.chmod(0o755)
    repo = plan_repo(tmp_path, PARTS, files={"web/package-lock.json": "{}", ".worktreeinclude": "*.env\n"}, ignore="node_modules/\n*.env\n.cache/\n")
    write_files(repo, {"web/node_modules/there": "", "local.env": "PORT=1\n", ".cache/big": "big", "notes.txt": "mine"})
    (repo / PLAN / "sections" / f"{TWO}.md").write_text((repo / PLAN / "sections" / f"{TWO}.md").read_text() + "\nNobody committed this line.\n")
    git(repo, "checkout", "-q", "--detach")
    report = start(runtime, repo, "--workers", "2")
    assert [row["section"] for row in report["start"]] == [ONE, TWO] and list(report["not_in"]) == [THREE]
    assert "on no branch" in report["notes"][0] and "notes.txt" in report["notes"][1], report["notes"]
    for number, section in enumerate((ONE, TWO), 1):
        folder = desk(repo, section)
        assert (folder / "web/node_modules/ran").read_text().split()[0] == "ci"
        assert (folder / "local.env").read_text() == "PORT=1\n" and not (folder / ".cache").exists() and not (folder / "notes.txt").exists()
        assert git(folder, "rev-parse", "HEAD", "--abbrev-ref", "HEAD").split() == [git(repo, "rev-parse", "HEAD"), f"nicodeen/feature/{section}"]
        assert not git(folder, "status", "--porcelain", "--", ":/", f":(exclude,top){PLAN}"), "only the plan differs from the commit"
        assert f"You are worker {number}." in page(repo, section) and f"port {4000 + number}" in page(repo, section)
    assert "Nobody committed this line." in page(repo, TWO) and "Nobody committed" not in page(repo, ONE)
    assert "zebras" not in page(repo, ONE) + page(repo, TWO), "a page holds its own section alone"
    folder = desk(repo, ONE)
    write_files(folder, {name: "" for name in PARTS[ONE].owns})
    code, ran = run(runtime, "implement-verify", "--planning-dir", str(folder / PLAN), "--target-dir", str(folder), "--section", ONE, "--", *there(*PARTS[ONE].owns))
    assert (code, ran["outcome"]) == (0, "passed"), ran


def test_failed_set_up_leaves_nothing(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, PARTS)
    broken = f'"{sys.executable}" -c "raise SystemExit(\'no network\')"'
    report = start(runtime, repo, "--workers", "2", "--setup", broken, code=1)
    assert set(report["not_in"]) >= {ONE, TWO} and "no network" in report["not_in"][ONE] and not report["start"]
    assert not (repo.parent / "repo-workers").exists() and not ledger(repo)["workers"]
    assert git(repo, "branch", "--format=%(refname:short)").split() == [git(repo, "branch", "--show-current")]
    assert len(git(repo, "worktree", "list").splitlines()) == 1
    assert len(start(runtime, repo, "--setup", f'"{sys.executable}" --version')["start"]) == 2


class Killed(BaseException):
    """The coordinator's process ends here."""


@pytest.mark.parametrize("how", (OSError("no space left"), Killed()))
def test_a_worktree_that_is_half_made_goes(runtime, hosts, tmp_path, monkeypatch, how):
    """What fails is taken back at once, and what a killed command leaves by the next one."""
    repo = plan_repo(tmp_path, PARTS)
    with monkeypatch.context() as patch:
        def fail(*args):
            if isinstance(how, Killed):  # Git holds one that it is still making.
                (repo / ".git/worktrees" / ONE / "locked").write_text("initializing\n")
            raise how
        patch.setattr(runtime.parallel_worktree, "give_plan", fail)
        if isinstance(how, Killed):
            with pytest.raises(Killed):
                start(runtime, repo, "--workers", "1")
            assert desk(repo, ONE).is_dir() and parallel(runtime, repo, "status")["sections"][0]["now"] == "being set up"
        else:
            assert start(runtime, repo, "--workers", "1", code=1)["not_in"][ONE] == "no space left"
            assert not (repo.parent / "repo-workers").exists() and not ledger(repo)["workers"]
            assert not git(repo, "branch", "--list", "nicodeen/*")
    report = start(runtime, repo, "--workers", "1")
    assert report["start"][0]["worktree"] == str(desk(repo, ONE)) and len(git(repo, "worktree", "list").splitlines()) == 2
    assert git(repo, "branch", "--list", "nicodeen/*", "--format=%(refname:short)") == f"nicodeen/feature/{ONE}"


def test_a_worktree_that_lacks_something_is_not_handed_out(runtime, hosts, tmp_path):
    """A check that passed for this plan before is tried in the first worktree."""
    repo = plan_repo(tmp_path, PARTS, ignore="settings.local\n")
    write_files(repo, {"settings.local": "x"})
    run(runtime, "implement-verify", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo), "--section", ONE, "--", *there("settings.local"))
    report = start(runtime, repo, "--workers", "1", code=1)
    assert "the worktree lacks something" in report["not_in"][ONE] and "settings.local" in report["not_in"][ONE]


def test_start_lines_fit_each_host(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, {name: Part(part.owns) for name, part in PARTS.items()})
    gemini = hosts.folder / ("gemini.cmd" if os.name == "nt" else "gemini")
    gemini.write_text("")
    gemini.chmod(0o755)
    report = parallel(runtime, repo, "start", "--workers", "3", "--host", "claude", "--host", "codex", "--host", "gemini")
    lines = {row["section"]: row["terminal"] for row in report["start"]}
    for section, host in ((ONE, "claude"), (TWO, "codex -C"), (THREE, "gemini -i")):
        row = next(row for row in report["start"] if row["section"] == section)
        file = desk(repo, section) / PLAN / f"implementation/verification/parallel/{section}-worker.md"
        assert row["agent"] == f"Read {file} and do exactly what it says." and row["worktree"] == str(desk(repo, section))
        assert host in lines[section] and str(desk(repo, section)) in lines[section] and str(file) in lines[section]
    text = run_text("parallel", "status", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo), "--pretty")
    assert text.splitlines()[0] == "0 of 3 sections are in, 3 handed out."
    assert f"  {ONE}: not started, nothing shows that anybody works on it [claude]" in text.splitlines()


def test_the_word_of_whoever_started_an_agent_ends_it(runtime, hosts, tmp_path):
    """Nothing here sees the end of an agent that somebody else started: what they say counts, and a long silence does."""
    repo = plan_repo(tmp_path, PARTS)
    start(runtime, repo, "--workers", "2")
    for section in (ONE, TWO):
        write_files(desk(repo, section), {PARTS[section].owns[0]: "half\n"})
    assert parallel(runtime, repo, "resume", "--section", "one")["notes"] == [f"{ONE} is being built already."]
    assert "is being built. Stop it first" in parallel(runtime, repo, "resume", "--section", "one", "--say", "Do it another way.", code=1)["error"]
    said = parallel(runtime, repo, "stop", "--section", "one")
    assert said["stopped"] == [ONE] and "End it there too" in said["notes"][0]
    decide, = parallel(runtime, repo, "status")["decide"]
    assert (decide["section"], decide["says"]) == (ONE, "it was stopped") and "--launch" in decide["ways"]["start an agent on it"]
    row, = parallel(runtime, repo, "resume", "--section", "one")["start"]
    assert str(desk(repo, ONE)) in row["terminal"] and "You were interrupted" in page(repo, ONE)

    build, long_ago = runtime.parallel_ledger.find(repo / PLAN, repo), datetime.now(UTC) - timedelta(hours=2)
    runtime.parallel_ledger.change(build, TWO, attempts=[replace(build.workers[TWO].attempts[0], started_at=long_ago.isoformat())])
    for path in filter(Path.is_file, desk(repo, TWO).rglob("*")):
        os.utime(path, (long_ago.timestamp() + 60,) * 2)
    decide, = parallel(runtime, repo, "status")["decide"]
    assert (decide["section"], decide["says"]) == (TWO, "nothing shows that anybody works on it")
    said = parallel(runtime, repo, "stop", "--give-up", "--section", "two")
    assert said["not_in"] == {TWO: f"{desk(repo, TWO)} stays, because it has changes that are not committed: src/two.py"}
    assert list(ledger(repo)["workers"]) == [ONE]
    assert [(row["section"], "handed_out_at" in row) for row in start(runtime, repo, "--workers", "3")["start"]] == [(ONE, True), (TWO, False)]


def test_workers_hand_out_nothing(runtime, hosts, tmp_path, monkeypatch):
    repo = plan_repo(tmp_path, PARTS)
    start(runtime, repo, "--workers", "1")
    folder = desk(repo, ONE)
    for action in ("start", "run", "merge", "stop", "clean"):
        code, said = run(runtime, "parallel", action, "--planning-dir", str(folder / PLAN), "--target-dir", str(folder))
        assert code == 1 and f"This worktree is for {ONE} alone" in said["error"], action
    monkeypatch.setenv("NICODEEN_WORKER", "1")
    assert "A worker starts no other workers" in start(runtime, repo, code=1)["error"]


def test_the_coordinator_claims_the_files_on_a_team_board(runtime, hosts, tmp_path):
    """Without a claim nothing is handed out. With one, its workers need none of their own."""
    repo, board = plan_repo(tmp_path, PARTS), ("--target-dir", str(tmp_path / "repo"))
    git(tmp_path, "init", "-q", "--bare", "shared.git")
    git(repo, "remote", "add", "origin", str(tmp_path / "shared.git"))
    git(repo, "push", "-q", "origin", "HEAD")
    assert run(runtime, "team", "init", *board, "--remote", "origin", "--name", "Alex")[0] == 0
    commit(repo, "share a board")
    refused = start(runtime, repo, code=1)
    assert refused["error_code"] == "team-binding-required" and not (repo.parent / "repo-workers").exists()
    code, claim = run(runtime, "team", "start", *board, "--task", "Build the plan", "--host", "codex", "--planning-dir", str(repo / PLAN))
    assert code == 0, claim
    assert [row["section"] for row in start(runtime, repo, "--workers", "2")["start"]] == [ONE, TWO]
    folder = desk(repo, ONE)
    write_files(folder, {name: "" for name in PARTS[ONE].owns})
    code, ran = run(runtime, "implement-verify", "--planning-dir", str(folder / PLAN), "--target-dir", str(folder), "--section", ONE, "--", *there(*PARTS[ONE].owns))
    assert (code, ran["outcome"]) == (0, "passed"), ran


def test_a_section_that_the_team_board_refuses_keeps_nothing_from_the_others(runtime, hosts, tmp_path, monkeypatch):
    repo = plan_repo(tmp_path, PARTS)
    refused = {"success": False, "error_code": "team-task-conflict", "error": "Kim has src/one.py."}
    with monkeypatch.context() as patch:
        patch.setattr(runtime.team_workflow, "guard", lambda planning, target, section: refused if section == ONE else None)
        report = start(runtime, repo, "--workers", "2", code=1)
        assert [row["section"] for row in report["start"]] == [TWO] and report["not_in"][ONE] == "Kim has src/one.py."
        decide, = parallel(runtime, repo, "status")["decide"]
        assert (decide["section"], decide["says"]) == (ONE, "no agent can have it: Kim has src/one.py.")
    assert {row["section"] for row in start(runtime, repo)["start"]} == {ONE, TWO}


def test_a_build_by_hand_stays_one(runtime, hosts, tmp_path):
    """Another host gets its words as well, and nothing that a command shows starts agents with nobody watching."""
    repo = plan_repo(tmp_path, PARTS, files={"shared.txt": ""})
    start(runtime, repo, "--workers", "1", "--share", str(repo / "shared.txt"), "--share", "later.txt")
    assert "If yours has to change one, add only the lines it needs, and leave those of others: `shared.txt` (every section may write it); " \
           "`later.txt` (every section may write it)." in page(repo, ONE)
    refused = parallel(runtime, repo, "resume", "--section", "one", "--model", "codex=fast", code=1)
    assert refused["error"] == f"Claude Code goes on with {ONE}. To give it to Codex, add --host codex."
    said = parallel(runtime, repo, "resume", "--section", "one", "--host", "codex")
    assert said["start"][0]["terminal"].startswith("codex -C") and "parallel merge" in said["next_command"]
    said = parallel(runtime, repo, "stop")
    assert "shows how each one goes on" in said["next_action"] and "parallel status" in said["next_command"]
    assert hosts.log(ONE) == [] and "parallel merge" in parallel(runtime, repo, "status")["next_command"]
    assert "parallel merge" in parallel(runtime, repo, "resume", "--section", "one", "--launch")["next_command"]
    assert until(lambda: hosts.log(ONE))[0]["host"] == "codex", "it stays with whom it was given to"
    until(lambda: parallel(runtime, repo, "status")["sections"][0]["now"] == "ended")


def test_the_coordinators_hooks_leave_a_worker_alone(runtime, hosts, tmp_path, monkeypatch):
    """They speak of the whole plan. A worker has its own page, and stops when its section is done."""
    repo = plan_repo(tmp_path, PARTS)
    run(runtime, "implement-setup", "--sections-dir", str(repo / PLAN / "sections"), "--target-dir", str(repo))
    run(runtime, "implement-verify", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo), "--section", TWO, "--", *there("source.py"))
    start(runtime, repo, "--workers", "1")
    for hook, more in (("stop", {}), ("compact", {"source": "compact"})):
        event = {"hook_event_name": runtime.hook_table.HOOKS[hook][0], **more}
        monkeypatch.chdir(repo)
        assert runtime.context_hooks.answer(hook, event, repo / PLAN), hook
        monkeypatch.chdir(desk(repo, ONE) / "planning")
        assert runtime.context_hooks.answer(hook, event, repo / PLAN) is None, hook


def test_a_coordinator_that_forgot_is_told_of_its_agents(runtime, hosts, tmp_path):
    """After a compaction or in a new session, the plan's status leads back to the build, not to a section that an agent holds."""
    repo = plan_repo(tmp_path, PARTS)
    run(runtime, "implement-setup", "--sections-dir", str(repo / PLAN / "sections"), "--target-dir", str(repo))
    before = run(runtime, "status", "--path", str(repo / PLAN))[1]
    start(runtime, repo, "--workers", "1")
    for asked in (("status", "--path", str(repo / PLAN)), ("next-section", "--planning-dir", str(repo / PLAN))):
        code, now = run(runtime, *asked)
        assert code == 0 and (now["with_agents"], now["command_at_work"], now["next_section"]) == ([ONE], False, None), now
        assert now["next_action"] == f"see how the parallel build stands: agents hold {ONE}. Build, commit and record nothing here meanwhile"
        stands = run(runtime, *shlex.split(now["next_command"])[2:])[1]
        assert "parallel merge" in stands["next_command"], "its agents were started by hand, so no headless ones join them"
    brief = runtime.context_hooks.answer("compact", {"hook_event_name": "SessionStart", "source": "compact"}, repo / PLAN)["hookSpecificOutput"]["additionalContext"]
    assert "- Section: none active\n- Next action: see how the parallel build stands" in brief
    assert runtime.context_hooks.answer("scope", {"hook_event_name": "UserPromptSubmit"}, repo / PLAN) is None, "no section is the coordinator's own"
    stop = runtime.context_hooks.answer("stop", {"hook_event_name": "Stop"}, repo / PLAN)
    assert stop["decision"] == "block" and "is not finished. If its agents are at work and nothing waits for you, end again. Else see how" in stop["reason"]
    build = runtime.parallel_ledger.find(repo / PLAN, repo)
    with (build.folder / "coordinator.lock").open("r+b") as handle, runtime.storage.exclusive_lock(handle.fileno(), 5, TimeoutError):
        assert runtime.context_hooks.answer("stop", {"hook_event_name": "Stop"}, repo / PLAN) is None, "the command that builds ends by itself"
    folder = desk(repo, ONE)
    theirs = run(runtime, "status", "--path", str(folder / PLAN))[1]
    assert theirs["next_action"] == f"build {ONE} and nothing else in this worktree, as {folder / PLAN / f'implementation/verification/parallel/{ONE}-worker.md'} says"
    book, = (repo / ".git/nicodeen-parallel").glob("*/run.json")
    saved = book.read_text(encoding="utf-8")
    book.write_text("{", encoding="utf-8")
    said = run(runtime, "status", "--path", str(repo / PLAN))[1]["next_action"]
    assert f"restore {book}, the ledger of this plan's parallel build, which is damaged" in said and "git worktree list names each one's folder" in said
    book.write_text(saved, encoding="utf-8")
    other = book.parent.with_name("other-00000000") / "run.json"
    other.parent.mkdir()
    other.write_text("{", encoding="utf-8")
    assert run(runtime, "status", "--path", str(repo / PLAN))[1]["with_agents"] == [ONE], "another build's damage is not this one's"
    other.unlink()
    git(repo, "worktree", "remove", "--force", str(folder))
    assert run(runtime, "status", "--path", str(repo / PLAN))[1]["next_action"] == before["next_action"], "it was given up"


@contextmanager
def at_work(runtime, monkeypatch, lock: Path) -> Generator[None]:
    """Another command holds this lock, and nobody waits for it long. It is the process that holds one, so that nothing is left to clear after
    a command that was killed."""
    with monkeypatch.context() as patch, lock.open("a+b") as handle, runtime.storage.exclusive_lock(handle.fileno(), 5, TimeoutError):
        patch.setattr(runtime.parallel_ledger, "PATIENCE", 0)
        patch.setattr(runtime.parallel_ledger, "LONGEST", 0)
        yield


def test_one_command_changes_a_build_at_a_time(runtime, hosts, tmp_path, monkeypatch, capsys):
    repo = plan_repo(tmp_path, PARTS)
    start(runtime, repo, "--workers", "1")
    build = runtime.parallel_ledger.find(repo / PLAN, repo)
    with at_work(runtime, monkeypatch, build.folder / "coordinator.lock"):
        assert "Another command is still at work on feature, such as a merge" in parallel(runtime, repo, "merge", code=1)["error"]
        assert "waiting for another command that is at work on this build" in capsys.readouterr().err
        assert parallel(runtime, repo, "status")["next_action"].startswith("another command changes it now")
    again = start(runtime, repo, "--workers", "1")
    assert [row["section"] for row in again["start"]] == [ONE] and again["not_in"][TWO] == "no worker is free for it", "its agent may have just begun"
    text = run_text("parallel", "start", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo), "--pretty")
    assert re.search(rf"{ONE}, in .+\. It was handed out at \d\d:\d\d, so start an agent on it only if nobody did:", text)
    assert [row["section"] for row in start(runtime, repo, "--workers", "2")["start"]] == [ONE, TWO]


def test_one_command_builds_and_the_others_get_their_turns(runtime, hosts, tmp_path):
    repo, ledger = plan_repo(tmp_path, PARTS), runtime.parallel_ledger
    start(runtime, repo, "--workers", "1")
    build = ledger.find(repo / PLAN, repo)
    with ExitStack() as holds, ExitStack() as others:
        assert ledger.take(build, holds) and not ledger.take(build, others)
        said = parallel(runtime, repo, "status")["next_action"]
        assert said.startswith("the command that began at ") and f"(process {os.getpid()}) builds it, and goes on with whatever is settled meanwhile" in said
        assert parallel(runtime, repo, "resume", "--section", "one")["start"][0]["section"] == ONE
    assert not ledger.builder(build)


def test_one_checkout_takes_one_build(runtime, hosts, tmp_path, monkeypatch):
    repo = plan_repo(tmp_path, PARTS)
    with at_work(runtime, monkeypatch, repo / ".git/nicodeen-coordinator.lock"):
        assert "Another command is still at work on feature" in start(runtime, repo, code=1)["error"], "also before it hands anything out"
    start(runtime, repo, "--workers", "1")
    other = repo / "planning/other"
    (repo / PLAN).rename(other)
    commit(repo, "move the plan")
    code, said = run(runtime, "parallel", "start", "--planning-dir", str(other), "--target-dir", str(repo), "--host", "claude")
    assert code == 1 and "is being built with several agents in this checkout too" in said["error"]


def test_a_build_stays_on_its_branch(runtime, hosts, tmp_path):
    """Nothing is merged where it does not belong. A branch under a new name is the same one, and giving up works anywhere."""
    repo = plan_repo(tmp_path, PARTS)
    start(runtime, repo, "--workers", "1")
    branch = git(repo, "branch", "--show-current")
    git(repo, "switch", "-q", "-c", "other")
    for action in ("merge", "start"):
        said = parallel(runtime, repo, action, code=1)["error"]
        assert said == f"feature is being built into the branch {branch}, and this checkout is on other: go back with git switch {branch}."
    git(repo, "branch", "-q", "-m", branch, "renamed")
    assert [row["section"] for row in start(runtime, repo, "--workers", "2")["start"]] == [ONE, TWO]
    git(repo, "commit", "-q", "--amend", "-m", "another history")
    assert f"{ONE}, {TWO} builds on commits that other does not have" in parallel(runtime, repo, "merge", code=1)["error"]
    assert parallel(runtime, repo, "stop", "--give-up")["success"] and not ledger(repo)["workers"]


@pytest.mark.parametrize("damage", ("{", '{"version": 1, "workers": {}}', '{"version": 99}'))
def test_a_damaged_ledger_is_named(runtime, hosts, tmp_path, damage):
    repo = plan_repo(tmp_path, {ONE: PARTS[ONE]})
    start(runtime, repo)
    path = next((repo / ".git/nicodeen-parallel").glob("*/run.json"))
    path.write_text(damage)
    code, said = run(runtime, "parallel", "status", "--planning-dir", str(repo / PLAN), "--target-dir", str(repo))
    assert code == 1 and str(path) in said["error"]


def test_changes_that_no_commit_has_stop_the_hand_out(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, PARTS)
    (repo / "source.py").write_text("value = 2\n")
    report = start(runtime, repo, code=1)
    assert "no commit has your changes to source.py" in report["not_in"][ONE] and not (repo.parent / "repo-workers").exists()
    commit(repo)
    assert start(runtime, repo)["start"]


def test_a_worktree_that_somebody_removed_is_made_again(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, PARTS)
    start(runtime, repo, "--workers", "1")
    git(repo, "worktree", "remove", "--force", str(desk(repo, ONE)))
    report = start(runtime, repo, "--workers", "1")
    assert [row["section"] for row in report["start"]] == [ONE] and (desk(repo, ONE) / "check.py").is_file()


def test_plan_and_code_in_places_of_their_own(runtime, hosts, tmp_path, monkeypatch):
    """A plan outside the repository, code in a folder of it, and worktrees inside the checkout."""
    repo = plan_repo(tmp_path, PARTS)
    (repo / "app").mkdir()
    git(repo, "mv", "check.py", "source.py", "app/")
    away = tmp_path / "plans/feature"
    away.parent.mkdir()
    (repo / PLAN).rename(away)
    commit(repo, "move both")
    where = ("--planning-dir", away.as_posix(), "--target-dir", (repo / "app").as_posix())
    shown = run(runtime, "parallel", "status", *where)[1]["next_command"]
    code, report = run(runtime, "parallel", "start", *where, "--host", "claude", "--worktrees", "tmp/work", "--workers", "1")
    folder = repo / "tmp/work/feature" / ONE
    assert code == 0 and report["start"][0]["worktree"] == str(folder)
    for line in (shown, report["next_command"]):  # Wherever somebody runs them.
        assert shlex.split(line)[4:8] == list(where), line
    assert not git(repo, "status", "--porcelain"), "Git does not list the worktrees"
    copy = folder / ".nicodeen/plans/feature"
    assert (copy / f"implementation/verification/parallel/{ONE}-worker.md").is_file()
    assert "with_agents" not in run(runtime, "status", "--path", str(away))[1], "nothing in the plan names the repository"
    monkeypatch.chdir(repo / "app")
    assert run(runtime, "status", "--path", str(away))[1]["with_agents"] == [ONE], "and whoever asks is in it"
    write_files(folder / "app", {name: "" for name in PARTS[ONE].owns})
    code, ran = run(runtime, "implement-verify", "--planning-dir", str(copy), "--target-dir", str(folder / "app"), "--section", ONE, "--", *there(*PARTS[ONE].owns))
    assert (code, ran["outcome"]) == (0, "passed"), ran


def test_a_plan_that_lies_among_code(runtime, hosts, tmp_path):
    """The plan of `docs/spec.md` is in `docs/`, beside what a section owns there and what its user keeps to itself."""
    repo = plan_repo(tmp_path, {ONE: Part(("docs/usage.md", "tests/test_one.py"), text="\nSee [the terms](../terms.md).\n"), TWO: PARTS[TWO]},
                     files={"docs/usage.md": "# Usage\n", "docs/site/index.html": "<p>\n"}, ignore="*.env\n")
    for path in (repo / PLAN).iterdir():
        path.rename(repo / "docs" / path.name)
    git(repo, "rm", "-rq", "--cached", "planning")
    git(repo, "commit", "-q", "-m", "no plan in here")
    write_files(repo, {"docs/terms.md": "# Terms\n", "docs/secret.env": "KEY=1\n", "docs/draft.md": "mine\n"})
    where = ("--planning-dir", str(repo / "docs"), "--target-dir", str(repo))
    code, report = run(runtime, "parallel", "start", *where, "--host", "claude", "--workers", "2")
    assert code == 0 and [row["section"] for row in report["start"]] == [ONE, TWO], report
    assert any("No commit has docs/draft.md, so" in note for note in report["notes"])
    folder = repo.parent / "repo-workers/docs" / ONE
    assert {path.name for path in (folder / "docs").iterdir()} >= {"codex-plan.md", "sections", "terms.md", "usage.md", "site"}
    assert not (folder / "docs/secret.env").exists() and not (folder / "docs/draft.md").exists()
    write_files(folder, {"docs/usage.md": "# Usage\n\nMore.\n", "docs/new.md": "", "tests/test_one.py": ""})
    said = run(runtime, "parallel", "report", "--planning-dir", str(folder / "docs"), "--status", "done", "--summary", "It says more.", "--file", "docs/usage.md")[1]
    assert [row["id"] for row in said["open"] if not row["id"].startswith("not-run:")] == ["outside:docs/new.md"], said["open"]


def test_a_project_beside_its_code(runtime, hosts, tmp_path):
    """The code of `apps/shop/` is in the same folder as its project. It comes from the commit, and what no commit has stays with its user."""
    repo, project = planned_project(tmp_path)
    write_files(project, {"src/app.py": "value = 1\n", ".gitignore": "*.env\n"})
    commit(repo, "code beside the project")
    write_files(project, {"secret.env": "KEY=1\n", "draft.py": "", "01-auth/reviews/notes.md": "Fine.\n"})
    code, report = run(runtime, "parallel", "start", "--project-dir", str(project), "--target-dir", str(repo), "--host", "claude", "--workers", "1")
    folder = Path(report["start"][0]["worktree"]) / "project"
    assert code == 0 and (folder / "project-manifest.md").is_file() and (folder / "01-auth/reviews/notes.md").is_file()
    assert (folder / "src/app.py").is_file() and not (folder / "secret.env").exists() and not (folder / "draft.py").exists()
    assert not [name for name in ledger(repo)["workers"][report["start"][0]["section"]]["leave_out"] if name.startswith("project/src")]


def test_a_number_that_was_taken_since_the_plan_was_written(runtime, hosts, tmp_path):
    repo = plan_repo(tmp_path, {ONE: Part(("migrations/0007_one.sql",)), TWO: Part(("migrations/0008_two.sql",), after=(ONE,))}, files={"migrations/0006_old.sql": ""})
    commit_files(repo, [{"migrations/0007_theirs.sql": ""}])
    report = start(runtime, repo)
    assert f"{ONE} makes migrations/0008_one.sql and not migrations/0007_one.sql, whose number another file has." in report["notes"]
    assert ledger(repo)["workers"][ONE]["owned"] == ["migrations/0008_one.sql"]
    assert "- `migrations/0007_one.sql` in your section is now `migrations/0008_one.sql`: another file has its number." in page(repo, ONE)


def test_installs_leave_the_active_environment_alone(runtime, tmp_path, monkeypatch):
    """Whichever virtual environment is active here, no install writes into it, and a worker's checks run in the worktree's own."""
    worktree = runtime.parallel_worktree
    root, folder, away = tmp_path / "repo", tmp_path / "desk", tmp_path / "venvs/shop"
    for made in (root / ".venv/bin", away / "bin", root / "tools", folder / "tools"):
        made.mkdir(parents=True)
    place = worktree.Desk(3, root, folder)

    def seen(active: Path, **how) -> tuple[str | None, list[str]]:
        monkeypatch.setenv("VIRTUAL_ENV", str(active))
        monkeypatch.setenv("PATH", os.pathsep.join(map(str, (active / "bin", root / "tools", tmp_path / "any"))))
        env = worktree.environment(place, **how)
        return env.get("VIRTUAL_ENV"), env["PATH"].split(os.pathsep)

    rest = [str(folder / "tools"), str(tmp_path / "any")]
    for active in (root / ".venv", away):
        assert seen(active) == (str(active), [str(active / "bin"), *rest]), "the worktree has none: the packages of this one"
        assert seen(active, installs=True) == (None, rest)
        with pytest.raises(worktree.SetUpError, match="cannot run there: .* It does not get to see the environment that is active here"):
            worktree.set_up(place, [worktree.Install(".", ["pip-of-the-environment", "install", "."])], [])
    (folder / ".venv/bin").mkdir(parents=True)
    for active in (root / ".venv", away):
        assert seen(active) == (str(folder / ".venv"), [str(folder / ".venv/bin"), *rest])
        assert seen(active, installs=True) == (None, [str(folder / ".venv/bin"), *rest])


@pytest.mark.parametrize("theirs", ("nicodeen", f"nicodeen/feature/{ONE}/more", f"nicodeen/feature/{ONE}"))
def test_a_branch_of_the_user_is_in_nobodys_way(runtime, hosts, tmp_path, theirs):
    """Git makes no branch below or above the name of another one."""
    repo = plan_repo(tmp_path, {ONE: PARTS[ONE]})
    git(repo, "branch", theirs)
    start(runtime, repo)
    mine = ledger(repo)["workers"][ONE]["branch"]
    assert mine == f"nicodeen-workers/feature/{ONE}" and git(desk(repo, ONE), "branch", "--show-current") == mine
    parallel(runtime, repo, "stop", "--give-up")
    assert not (repo.parent / "repo-workers").exists() and git(repo, "branch", "--list", theirs, "nicodeen-workers/*").split() == [theirs]


def test_what_the_worktrees_lack_is_said_at_once(runtime, hosts, tmp_path, capsys):
    repo = plan_repo(tmp_path, {ONE: PARTS[ONE], TWO: PARTS[TWO]}, ignore=".venv/\n.env*\n")
    write_files(repo, {".venv/pyvenv.cfg": "", ".env.test": "PORT=1\n"})
    notes = start(runtime, repo, "--workers", "1", "--apart", "nowhere.txt")["notes"]
    assert "The worktrees do not get .env.test, which Git ignores. If the checks need it, list it in .worktreeinclude." in notes
    assert ("The worktrees do not get .venv, which Git ignores. If the checks need it, name the command that makes it with --setup. A copy would lead back to "
            "this checkout.") in notes
    assert any(note.startswith("No section that is left is known to write nowhere.txt") for note in notes)
    told = capsys.readouterr().err
    assert all(told.index(note) < told.index("handing out") for note in notes if "Claude Code first needs" not in note)


def test_units_of_a_project_are_handed_out_together(runtime, hosts, tmp_path):
    repo, project = planned_project(tmp_path)
    where = ("--project-dir", project.as_posix(), "--target-dir", repo.as_posix())
    code, report = run(runtime, "parallel", "start", *where, "--host", "claude", "--workers", "3")
    assert code == 0 and [row["section"] for row in report["start"]] == [f"{AUTH}/section-01-auth", f"{AUTH}/section-02-auths", "03-search/section-01-search"]
    folder = repo.parent / "repo-workers/project/03-search/section-01-search"
    assert report["start"][2]["worktree"] == str(folder)
    assert (folder / "project/03-search/implementation/verification/parallel/section-01-search-worker.md").is_file()
    code, status = run(runtime, "parallel", "status", *where)
    assert status["other_units"][BILLING] == f"waits for {AUTH}" and " ".join(shlex.split(status["next_command"])[-4:]) == " ".join(where)
    assert run(runtime, "status", "--path", str(project / "03-search"))[1]["with_agents"] == ["03-search/section-01-search"]


def test_units_that_build_in_folders_of_their_own(runtime, hosts, tmp_path):
    """Then no command names one folder for all of them, and each unit goes on where it was set up."""
    repo, project = planned_project(tmp_path)
    for unit, home in ((AUTH, "auth"), ("03-search", "search")):
        write_files(repo, {f"{home}/check.py": (repo / "check.py").read_text()})
        run(runtime, "implement-setup", "--sections-dir", str(project / unit / "sections"), "--target-dir", str(repo / home))
    commit(repo, "a folder for each unit")
    code, report = run(runtime, "parallel", "start", "--project-dir", str(project), "--host", "claude", "--workers", "3")
    assert code == 0 and "--target-dir" not in report["next_command"], report
    homes = {name: Path(worker["target"]).relative_to(worker["worktree"]).as_posix() for name, worker in ledger(repo)["workers"].items()}
    assert homes == {f"{AUTH}/section-01-auth": "auth", f"{AUTH}/section-02-auths": "auth", "03-search/section-01-search": "search"}
    told = run(runtime, "status", "--path", str(project / AUTH))[1]
    assert len(told["with_agents"]) == 2 and "--target-dir" not in told["next_command"]


@pytest.mark.parametrize(("text", "expected"), (
    ("Test command: `pytest tests/test_a.py`.", [["pytest", "tests/test_a.py"]]),
    ("- **Command:** npm test -- cart", [["npm", "test", "--", "cart"]]),
    ("Command: `pytest tests/test_a.py`\nCommand: `pytest tests/test_b.py`", [["pytest", "tests/test_a.py"], ["pytest", "tests/test_b.py"]]),
    ("Run `go test ./cart` and look at `cart.go`.", [["go", "test", "./cart"]]),
    ("Command: eslint .", [["eslint", "."]]),
    ("Command: pytest tests/test_a.py.", [["pytest", "tests/test_a.py"]]),
    ("Command: `pytest 'unfinished`", []),
    ("Nothing is said about checks.", []),
))
def test_the_checks_that_a_section_names(runtime, text, expected):
    assert runtime.parallel_checks.named(text) == expected


@pytest.mark.parametrize(("line", "argv"), (
    ("CI=1 pytest tests/test_a.py", ["env", "CI=1", "pytest", "tests/test_a.py"]),
    (r'"C:\Program Files\node.exe" tests\cart.js', [r"C:\Program Files\node.exe", r"tests\cart.js"]),
    ("cd api && pytest", ["sh", "-c", "cd api && pytest"]),
    ("CI=1", []),
))
def test_a_line_as_a_program_gets_it(runtime, line, argv):
    assert runtime.parallel_checks.words(line) == argv
