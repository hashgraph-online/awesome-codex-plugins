"""Bringing sections together: merged, proved and recorded in the coordinator's checkout, or not at all, and no work is ever lost."""

from __future__ import annotations

import json
import os
from pathlib import Path
import random
import shlex
import shutil
import sys
import uuid

import pytest

from attestation_support import PLAN, commit, forge as load, git, run
from parallel_support import Hosts, Part, RUNNER, in_process, parallel, plan_repo, record, records, there, write_files
from runtime_support import runtime_scope
from test_parallel_claims import Desk, owns, SECTIONS, settle

ONE, TWO = SECTIONS["one"], SECTIONS["two"]


@pytest.fixture(scope="module")
def runtime():
    with runtime_scope():
        yield load()


@pytest.fixture
def built(runtime, tmp_path, monkeypatch):
    """Sections that were handed out, built as they should be and reported."""
    def built(*names: str, after: dict[str, str] | None = None, also: dict[str, str] | None = None, options: tuple[str, ...] = ()) -> list[Desk]:
        Hosts(tmp_path / "bin", monkeypatch)
        in_process(runtime, monkeypatch)
        parts = {SECTIONS[name]: Part(owns(name)) for name in names}
        if len(names) == 1:  # A plan of one section always asks for a review.
            parts[TWO] = Part(owns("two"), after=tuple(parts))
        repo = plan_repo(tmp_path, parts, files={"shared.txt": "first line\n"})
        parallel(runtime, repo, "start", "--host", "claude", "--workers", str(len(names)), "--share", "shared.txt", *options)
        desks = [Desk(runtime, repo, name) for name in names]
        for worker in desks:
            write_files(worker.folder, also or {})
            worker.build()
            assert worker.report("--message", f"feat: add {worker.owns[0]}") == {}
        return desks
    return built


def merge(runtime, repo: Path, *args: str, code: int = 0) -> dict:
    return parallel(runtime, repo, "merge", *args, code=code)


def test_merged_section_is_recorded_here(runtime, built):
    """The record rests on runs in this checkout: the check fails without the change and passes with it."""
    one, two = built("one", "two")
    repo, before = one.repo, git(one.repo, "rev-parse", "HEAD")
    report = merge(runtime, repo)
    assert report["came_in"] == [ONE, TWO] and report["headline"].startswith("2 of 2 sections are in")
    assert set(records(repo)) == {ONE, TWO}
    record = records(repo)[ONE]
    assert record["files_changed"] == [one.owns[0]] and record["test_files"] == [one.owns[1]] and record["review_status"] == "deferred"
    assert record["commit"] == git(repo, "rev-parse", "HEAD~1") and git(repo, "rev-parse", "HEAD~2") == before
    assert git(repo, "log", "-1", "--format=%s|%an", "HEAD~1^2") == f"feat: add {one.owns[0]}|nicodeen tests"
    outcomes = [kept["outcome"] for kept in runtime.red_runs._receipts(repo / PLAN, ONE) if kept["command"] == there(*one.owns)]
    assert outcomes[-2:] == ["failed", "passed"], "both runs were captured in this checkout"
    assert git(repo, "show", "--stat", "--format=", "HEAD~1^2").count("|") == 2, "nothing of the plan is committed"
    assert not (repo.parent / "repo-workers").exists() and not git(repo, "branch", "--list", "nicodeen/*")
    status = parallel(runtime, repo, "status")
    assert [row["now"] for row in status["sections"]] == ["in", "in"] and "full test command" in status["next_action"]


def test_a_plan_at_the_root_whose_code_has_a_folder(runtime, tmp_path, monkeypatch):
    """The plan lies among everything else, a page has brackets in its path, and the lock file is above the folder that the plan builds in."""
    Hosts(tmp_path / "bin", monkeypatch)
    in_process(runtime, monkeypatch)
    files = ("src/one.py", "[id]/page.tsx", "tests/test_page.py")
    repo = plan_repo(tmp_path, {ONE: Part(files), TWO: Part(owns("two"), after=(ONE,))}, files={"app/check.py": RUNNER, "package-lock.json": "{}\n"}, ignore="installed\n")
    for path in (repo / PLAN).iterdir():
        path.rename(repo / path.name)
    commit(repo, "the plan at the root")
    where = ("--planning-dir", str(repo), "--target-dir", str(repo / "app"))
    code, report = run(runtime, "parallel", "start", *where, "--host", "claude", "--workers", "1", "--setup", shlex.join([sys.executable, "-c", "open('installed', 'a').write('x')"]))
    assert code == 0, report
    folder = Path(report["start"][0]["worktree"])
    for made in ({files[2]: ""}, {files[0]: "", files[1]: "", "../package-lock.json": '{"more": 1}\n'}):  # The test first, and it fails.
        write_files(folder / "app", made)
        run(runtime, "implement-verify", "--planning-dir", str(folder), "--target-dir", str(folder / "app"), "--section", ONE, "--", *there(*files))
    said = run(runtime, "parallel", "report", "--planning-dir", str(folder), "--status", "done", "--summary", "It shows a page.",
               *(word for name in (*files, "../package-lock.json") for word in ("--file", name)))[1]
    assert [row["id"] for row in said["open"]] == ["outside:../package-lock.json"], said
    code, said = run(runtime, "parallel", "check", *where, "--section", "one", "--accept", "outside:../package-lock.json", "--reason", "The page needs that package.")
    assert code == 0, said
    code, said = run(runtime, "parallel", "merge", *where)
    assert (code, said["came_in"]) == (0, [ONE]), said
    assert (repo / "package-lock.json").read_text() == '{"more": 1}\n' and (repo / "app/[id]/page.tsx").is_file() and not folder.exists()
    assert (repo / "installed").read_text() == "x", "the new package is installed here too"
    assert git(repo, "status", "--porcelain", "--untracked-files=no").split() == [] and git(repo, "show", "--stat", "--format=", "HEAD~0^2").count("|") == 4
    state = json.loads((repo / "implementation/zagrosi_implement_state.json").read_text())["completed_sections"][ONE]
    assert state["files_changed"] == ["[id]/page.tsx", "src/one.py"] and state["test_files"] == ["tests/test_page.py"]


def test_failed_check_backs_the_merge_out(runtime, built):
    """Two sections that pass alone and fail together: the second one goes back, with the first one's work in its folder."""
    one, two = built("one", "two")
    repo = one.repo
    (two.folder / "check.py").write_text((two.folder / "check.py").read_text().replace("missing = [", "missing = ['src/one.py'] if pathlib.Path('src/one.py').is_file() else [", 1))
    two.verify()
    two.report("--file", "check.py")
    parallel(runtime, repo, "check", "--section", "two", code=1)
    parallel(runtime, repo, "check", "--section", "two", "--accept", "outside:check.py", "--reason", "The runner needs it for this.")
    merge(runtime, repo, "--section", "one")
    came = git(repo, "rev-parse", "HEAD")
    report = merge(runtime, repo, "--section", "two", code=1)
    assert "with what came in since it started" in report["not_in"][TWO] and "missing: src/one.py" in report["not_in"][TWO]
    assert git(repo, "rev-parse", "HEAD") == came and not git(repo, "status", "--porcelain", "--untracked-files=no") and set(records(repo)) == {ONE}
    assert (two.folder / "src/one.py").is_file() and git(two.folder, "merge-base", "HEAD", came) == came
    ways = report["decide"][0]["ways"]
    assert "parallel resume" in ways["send it back"], "an agent that somebody started by hand is sent back by hand"
    git(two.folder, "checkout", came, "--", "check.py")
    parallel(runtime, repo, "resume", "--section", "two")
    assert "Still open" in (two.folder / PLAN / f"implementation/verification/parallel/{TWO}-worker.md").read_text()
    two.verify()
    assert two.report() == {}
    assert merge(runtime, repo)["came_in"] == [TWO] and set(records(repo)) == {ONE, TWO}


def test_both_sides_of_a_clash_go_to_the_worker(runtime, built):
    one, two = built("one", "two")
    repo = one.repo
    for worker in (one, two):
        write_files(worker.folder, {"shared.txt": f"first line of {worker.section}\n"})
        worker.verify()
        assert worker.report("--file", "shared.txt") == {}
    ahead = parallel(runtime, repo, "status", "--ahead")["ahead"]
    assert ahead == [{"section": TWO, "others": [ONE], "paths": ["shared.txt"]}]
    report = merge(runtime, repo, code=1)
    assert report["came_in"] == [ONE] and f"it clashes with what came in since it started ({ONE})" in report["not_in"][TWO]
    assert f"first line of {ONE}" in report["not_in"][TWO] and f"first line of {TWO}" in report["not_in"][TWO], "it says what each side wanted"
    assert not git(repo, "status", "--porcelain", "--untracked-files=no") and not (repo / ".git/MERGE_HEAD").exists()
    assert "<<<<<<<" in (two.folder / "shared.txt").read_text()
    parallel(runtime, repo, "resume", "--section", "two")
    two.verify()
    assert set(two.report()) == {"conflict:shared.txt"}
    write_files(two.folder, {"shared.txt": f"first line of {ONE} and {TWO}\n"})
    two.verify()
    assert two.report() == {}
    assert merge(runtime, repo)["came_in"] == [TWO] and (repo / "shared.txt").read_text() == f"first line of {ONE} and {TWO}\n"


def test_whoever_settles_a_clash_comes_in_first(runtime, built):
    """A third section with changes to the same file would only clash with that again. Somebody can still bring it in by its name."""
    one, two, three = built("one", "two", "three")
    for worker in (one, two, three):
        worker.write(**{"shared.txt": f"first line {worker.owns[0]}\n"})
        worker.verify()
        assert worker.report("--file", "shared.txt") == {}
    assert merge(runtime, one.repo, "--section", "one")["came_in"] == [ONE]
    assert "it clashes with what came in" in merge(runtime, one.repo, "--section", "two", code=1)["not_in"][TWO]
    held = f"{TWO} settles a clash in shared.txt now, which this one changed too, and comes in first"
    assert merge(runtime, one.repo, code=1)["not_in"][three.section] == held
    parallel(runtime, one.repo, "resume", "--section", "two")
    status = parallel(runtime, one.repo, "status")
    assert [row["now"] for row in status["sections"]] == ["in", "not started", "held back"] and status["sections"][2]["says"] == held
    two.write(**{"shared.txt": "first line src/one.py src/two.py\n"})
    two.verify()
    assert two.report() == {}
    report = merge(runtime, one.repo, code=1)
    assert report["came_in"] == [TWO] and "it clashes with what came in" in report["not_in"][three.section]


def test_a_section_that_somebody_was_told_of_lets_the_others_pass(runtime, built):
    """It may fail here again and again while they wait."""
    one, _ = built("one", "two")
    with runtime.parallel_ledger.edit(runtime.parallel_ledger.find(one.repo / PLAN, one.repo)) as saved:
        saved.asked = {ONE: "something failed here"}
    assert merge(runtime, one.repo)["came_in"] == [TWO, ONE]


def test_changes_in_this_checkout_are_left_alone(runtime, built):
    one, = built("one")
    (one.repo / "source.py").write_text("value = 7\n")
    report = merge(runtime, one.repo, code=1)
    assert "has changes that no commit has" in report["not_in"][ONE] and (one.repo / "source.py").read_text() == "value = 7\n"
    git(one.repo, "checkout", "source.py")
    assert merge(runtime, one.repo)["came_in"] == [ONE]


def test_a_commit_hook_that_formats_is_obeyed(runtime, built):
    one, = built("one")
    hook = one.repo / ".git/hooks/pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\nif ! grep -q formatted src/one.py; then echo '# formatted' >> src/one.py; exit 1; fi\n")
    hook.chmod(0o755)
    assert merge(runtime, one.repo)["came_in"] == [ONE] and "# formatted" in (one.repo / "src/one.py").read_text()


def test_what_a_commit_hook_adds_is_held_against_the_section_too(runtime, built):
    """What comes in is what was looked at. A file that appears with the commit is somebody's to decide."""
    one, = built("one")
    hook = one.repo / ".git/hooks/pre-commit"
    hook.parent.mkdir(exist_ok=True)
    hook.write_text("#!/bin/sh\necho made > made.txt && git add made.txt\n")
    hook.chmod(0o755)
    report = merge(runtime, one.repo, code=1)
    assert "its commit holds more than what was checked" in report["not_in"][ONE] and not records(one.repo) and not (one.repo / "made.txt").exists()
    parallel(runtime, one.repo, "resume", "--section", "one")
    page = runtime.parallel_packet.page(runtime.parallel_ledger.find(one.repo / PLAN, one.repo).workers[ONE])
    assert "it changed made.txt, which its section does not name" in page.read_text(encoding="utf-8")
    one.verify()
    assert set(one.report()) == {"outside:made.txt"}
    settle(runtime, one, "outside:made.txt")
    hook.write_text("#!/bin/sh\necho made anew > made.txt && git add made.txt\n")
    one.make(one.owns[0], text="value = 2\n")
    one.verify()
    assert one.report() == {}
    assert "it changed made.txt" in merge(runtime, one.repo, code=1)["not_in"][ONE], "somebody accepted what stood there before"
    parallel(runtime, one.repo, "resume", "--section", "one")
    one.verify()
    assert set(one.report()) == {"outside:made.txt"}
    settle(runtime, one, "outside:made.txt")
    assert merge(runtime, one.repo)["came_in"] == [ONE] and (one.repo / "made.txt").read_text() == "made anew\n"


def test_what_a_tool_leaves_does_not_come_in(runtime, built):
    """Nobody told Git to ignore `node_modules/`. It is no work of the section, and it keeps no worktree."""
    one, = built("one", also={"web/node_modules/tool/index.js": "", "node_modules/.cache/x": ""})
    assert merge(runtime, one.repo)["came_in"] == [ONE] and not one.folder.exists()
    assert not git(one.repo, "ls-files", "--", ":(glob)**/node_modules/**")


JOURNEY = """
## Acceptance journeys

```json
[{"id": "count", "requirement": "REQ-001", "actor": "member", "starting_state": "A page", "action": "Count", "expected": "One", "check": "src/one.py", "argv": %s}]
```
"""


def test_a_journey_runs_again_with_what_comes_in_later(runtime, tmp_path, monkeypatch):
    """The second section breaks what a user does with the first one, which its own checks do not show."""
    Hosts(tmp_path / "bin", monkeypatch)
    in_process(runtime, monkeypatch)
    words = [sys.executable, "walk.py", "src/one.py"]
    walk = "import pathlib, sys\nsys.exit(pathlib.Path('src/two.py').is_file() and 'two is in the way')\n"
    repo = plan_repo(tmp_path, {ONE: Part(owns("one"), text=JOURNEY % json.dumps(words)), TWO: Part(owns("two"))}, files={"walk.py": walk})
    parallel(runtime, repo, "start", "--host", "claude", "--workers", "2")
    one, two = (Desk(runtime, repo, name) for name in ("one", "two"))
    one.build()
    one.verify("--journey", "count", check=words)
    one.verify()
    two.build()
    assert one.report() == two.report() == {}
    report = merge(runtime, repo, code=1)
    assert report["came_in"] == [ONE] and f"walk.py src/one.py` of {ONE} fails, which came in since it started" in report["not_in"][TWO]
    assert "two is in the way" in report["not_in"][TWO] and set(records(repo)) == {ONE}


def test_the_same_words_in_another_folder_are_another_check(runtime, built, monkeypatch):
    one, two = built("one", "two")
    merge(runtime, one.repo, "--section", "one")
    build = runtime.parallel_ledger.find(one.repo / PLAN, one.repo)
    build.workers[ONE].target += "/app"  # As a unit of a project that builds in a folder of its own.
    step, ran = runtime.parallel_merge._Merge(build, build.workers[TWO], (), None), []
    step.ran = [there(*one.owns)]
    monkeypatch.setattr(runtime.parallel_worktree, "run", lambda folder, words, **more: ran.append((folder, words)) or (0, ""))
    step._others()
    assert ran == [(one.repo / "app", there(*one.owns))]


def test_usage_that_cannot_be_kept_takes_nothing_back(runtime, tmp_path, monkeypatch, capsys):
    monkeypatch.setattr(runtime.session_links, "_add", lambda *args: (_ for _ in ()).throw(KeyError("plans")))
    repo = plan_repo(tmp_path, {ONE: Part(owns("one"))})
    runtime.parallel_cost.link("claude", str(uuid.uuid4()), repo / PLAN)
    assert "usage link skipped" in capsys.readouterr().err


def test_a_record_from_before_the_plan_changed_counts_for_nothing(runtime, built):
    one, = built("one")
    merge(runtime, one.repo)
    worker = runtime.parallel_ledger.find(one.repo / PLAN, one.repo).workers[ONE]
    recorded = lambda: runtime.parallel_merge._recorded(one.repo / PLAN, worker, one.repo)  # noqa: E731
    assert recorded()
    plan = one.repo / PLAN / "sections" / f"{ONE}.md"
    plan.write_text(plan.read_text() + "\nIt also counts sheep.\n")
    assert not recorded() and ONE in records(one.repo)


class Killed(BaseException):
    """The coordinator's process ends here."""


def die_at(monkeypatch, module, name: str, *, after: bool, when=lambda *args: True) -> None:
    """End the command before or right after it calls a function, once."""
    real, done = getattr(module, name), []

    def dying(*args, **more):
        if done or not when(*args):
            return real(*args, **more)
        done.append(True)
        if after:
            real(*args, **more)
        raise Killed
    monkeypatch.setattr(module, name, dying)


POINTS = {
    "before the work is committed": ("parallel_worktree", "collect", False, None),
    "after the work is committed": ("parallel_worktree", "collect", True, None),
    "before the merge": ("parallel_worktree", "run", False, lambda folder, words, **more: words[3:4] == ["merge"]),
    "after the merge": ("parallel_worktree", "run", True, lambda folder, words, **more: words[3:4] == ["merge"]),
    "while its source is put back": ("parallel_worktree", "git", True, lambda folder, *words, **more: words[0] == "checkout"),
    "after the failing run": ("red_runs", "current_red", True, None),
    "before the record": ("parallel_packet", "helper", False, lambda *words, **more: words[0] == "implement-record-section"),
    "after the record": ("parallel_packet", "helper", True, lambda *words, **more: words[0] == "implement-record-section"),
    "before its worktree goes": ("parallel_worktree", "remove", False, None),
}


@pytest.mark.parametrize("point", POINTS)
def test_an_interrupted_merge_goes_on(runtime, built, monkeypatch, point):
    module, name, after, when = POINTS[point]
    one, = built("one")
    with monkeypatch.context() as patch:
        die_at(patch, getattr(runtime, module), name, after=after, when=when or (lambda *args, **more: True))
        if name == "current_red":  # What puts the source back in the end does not run in a process that is gone.
            patch.setattr(runtime.parallel_merge.time, "sleep", lambda seconds: (_ for _ in ()).throw(Killed()))
        with pytest.raises(Killed):
            merge(runtime, one.repo)
    merge(runtime, one.repo)
    parallel(runtime, one.repo, "clean")
    assert set(records(one.repo)) == {ONE} and [row["now"] for row in parallel(runtime, one.repo, "status")["sections"]] == ["in", "can start"]
    assert git(one.repo, "log", "--format=%s", "--first-parent").splitlines()[:2] == ["Merge branch 'nicodeen/feature/section-01-one'", "plan several sections"]
    assert not git(one.repo, "status", "--porcelain", "--untracked-files=no") and not one.folder.exists()
    assert not list((one.repo.parent / "repo-workers").rglob("*")) and not git(one.repo, "branch", "--list", "nicodeen/*")
    assert runtime.parallel_ledger.find(one.repo / PLAN, one.repo).workers[ONE].proved == [there(*one.owns)], "later sections run its check again"


def test_a_section_that_is_given_up_takes_its_unproven_merge_along(runtime, built, monkeypatch):
    """No check ran on it in this branch. The work itself stays in the worktree."""
    module, name, after, when = POINTS["after the merge"]
    one, = built("one")
    before = git(one.repo, "rev-parse", "HEAD")
    with monkeypatch.context() as patch:
        die_at(patch, getattr(runtime, module), name, after=after, when=when)
        with pytest.raises(Killed):
            merge(runtime, one.repo)
    assert git(one.repo, "rev-parse", "HEAD~1") == before
    said = parallel(runtime, one.repo, "stop", "--give-up", "--section", "one")
    assert said["not_in"] == {ONE: f"{one.folder} stays, because it has commits that are not merged"}
    assert git(one.repo, "rev-parse", "HEAD") == before and not (one.repo / one.owns[0]).exists() and (one.folder / one.owns[0]).is_file()
    assert run(runtime, "parallel", "status", "--planning-dir", str(one.repo / PLAN), "--target-dir", str(one.repo))[1]["headline"].startswith("0 of 2 sections are in, 2 not")
    left = parallel(runtime, one.repo, "clean")["not_in"][str(one.folder)]
    assert "was given up" in left and shlex.split(left.rpartition(": ")[2])[-4:] == ["worktree", "remove", "--force", one.folder.as_posix()]


@pytest.mark.parametrize("after", (False, True))
def test_an_interrupted_clash_is_put_in_front_of_the_worker(runtime, built, monkeypatch, after):
    one, two = built("one", "two")
    for worker in (one, two):
        write_files(worker.folder, {"shared.txt": f"first line of {worker.section}\n"})
        worker.verify()
        worker.report("--file", "shared.txt")
    merge(runtime, one.repo, "--section", "one")
    with monkeypatch.context() as patch:
        folder = two.folder.resolve()
        die_at(patch, runtime.parallel_worktree, "run", after=after, when=lambda place, words, **more: Path(place).resolve() == folder and words[3:4] == ["merge"])
        with pytest.raises(Killed):
            merge(runtime, one.repo, "--section", "two")
    assert (two.folder / PLAN / "sections").is_dir()
    report = merge(runtime, one.repo, code=1)
    assert "it clashes with what came in" in report["not_in"][TWO] and (two.folder / PLAN / f"implementation/verification/{TWO}.json").is_file()
    assert "<<<<<<<" in (two.folder / "shared.txt").read_text() and not list(two.folder.parent.glob("*.plan"))


def test_what_somebody_merged_or_recorded_by_hand_counts(runtime, built):
    one, two = built("one", "two")
    repo = one.repo
    git(one.folder, "add", "--", *one.owns)
    git(one.folder, "commit", "-q", "-m", "by hand")
    git(repo, "merge", "-q", "--no-ff", "-m", "mine", "nicodeen/feature/section-01-one")
    commit(repo, "something on top")
    assert merge(runtime, repo, "--section", "one")["came_in"] == [ONE]
    assert records(repo)[ONE]["commit"] == git(repo, "rev-parse", "HEAD~1") and git(repo, "log", "-1", "--format=%s") == "something on top"
    record(runtime, repo, TWO, *two.owns)
    commit(repo, "by hand")
    report = merge(runtime, repo)
    assert [row["now"] for row in parallel(runtime, repo, "status")["sections"]] == ["in", "in"], report
    assert "has commits that are not merged" in str(parallel(runtime, repo, "clean")["not_in"]) or "not committed" in str(parallel(runtime, repo, "clean")["not_in"])
    assert two.folder.is_dir(), "its worker's own work is nowhere else"


def test_a_review_is_asked_for_where_the_plan_does(runtime, built, monkeypatch):
    one, = built("one")
    monkeypatch.setattr(runtime.state, "review_deferrable", lambda planning: False)
    report = merge(runtime, one.repo, code=1)
    ways = report["decide"][0]["ways"]
    assert "comes in with a review" in report["not_in"][ONE] and "diff" in ways["read it"] and "--review-status pass" in ways["bring it in"]
    monkeypatch.undo()
    assert merge(runtime, one.repo, "--section", "one", "--review-status", "pass", "--review-model", "test-model")["came_in"] == [ONE]
    assert records(one.repo)[ONE]["review_status"] == "pass"


# Cleaning up

def test_clean_never_drops_work(runtime, tmp_path):
    """Random histories of one worktree. The files whose words are nowhere else are known, and none of them is ever gone."""
    worktree, seed = runtime.parallel_worktree, 20261223
    root = plan_repo(tmp_path, {ONE: Part(owns("one"))}, ignore="*.log\n")
    git(root, "config", "advice.detachedHead", "false")
    for number in range(24):
        chance = random.Random(seed + number)
        folder, branch = tmp_path / "work" / str(number), f"work/{number}"
        git(root, "worktree", "add", "-q", "-b", branch, str(folder))
        written: set[str] = set()
        for step in range(chance.randint(1, 7)):
            action = chance.choice(("write", "write", "commit", "commit", "merge", "stash", "detach", "plan", "stage"))
            if action in {"write", "stage"}:
                text = f"{number}-{step}\n"
                written.add(text)
                write_files(folder, {f"file{chance.randint(0, 2)}.txt": text})
                if action == "stage":
                    git(folder, "add", "-A", "--", ":/", f":(exclude,top){PLAN}")
            elif action == "commit" and git(folder, "status", "--porcelain", "--", ":/", f":(exclude,top){PLAN}"):
                git(folder, "add", "-A", "--", ":/", f":(exclude,top){PLAN}")
                git(folder, "commit", "-q", "-m", f"{number}-{step}")
            elif action == "merge":
                git(root, "merge", "-q", "--no-ff", "-X", "theirs", "-m", f"merge {number}-{step}", git(folder, "rev-parse", "HEAD"))
            elif action == "detach":
                git(folder, "checkout", "-q", "--detach")
            elif action == "plan":
                write_files(folder, {f"{PLAN}/implementation/verification/x.json": "{}"})
        here = {path.read_text() for path in folder.glob("file*.txt")}
        kept = {text for text in written if text in here or git(root, "log", "--all", f"-S{text.strip()}", "--format=%H", "--", "file0.txt", "file1.txt", "file2.txt")
                or git(folder, "log", "HEAD", f"-S{text.strip()}", "--format=%H", "--", ".")}
        why = worktree.remove(root, folder, branch, [PLAN])
        assert bool(why) is folder.exists(), (number, why)
        left = {path.read_text() for path in folder.glob("file*.txt")} if folder.exists() else set()
        for text in kept:
            found = text in left or git(root, "log", "--all", f"-S{text.strip()}", "--format=%H", "--", "file0.txt", "file1.txt", "file2.txt") or (
                folder.exists() and git(folder, "log", "HEAD", f"-S{text.strip()}", "--format=%H", "--", "."))
            assert found, (number, text, why)
        if not why:
            assert here <= {path.read_text() for path in root.glob("file*.txt")} | {git(root, "log", "--all", f"-S{text.strip()}", "--format=%h", "--") and text for text in here}


@pytest.mark.parametrize(("name", "holds", "made"), (
    ("web/build/", "", True), ("cmake-build-debug/", "", True), ("shop.egg-info/", "", True), ("test-results/", "", True), ("TestResults/", "", True), (".cache/", "", True),
    (".next/", "", True), ("tmp/screenshots/", "", True), (".eslintcache", "[]", True), (".coverage.host.123.abc", "a", True), ("coverage.xml", "<a/>", True),
    ("src/one.o", "\0", True), ("bin/shop", "\0", True), ("shop", "\x7fELF\0", True), ("env/", "pyvenv.cfg", True), ("env/", "shop.yml", False),
    ("assets/cube.obj", "v 0 0 0\n", False), ("results/", "", False), (".notes/", "", False), ("seed.db", "\0", False), ("notes/", "", False),
    ("catalogs/", "", False), ("rebuild/", "", False), ("build/notes.txt", "a", False)))
def test_what_tools_leave_is_known(runtime, tmp_path, name, holds, made):
    """By its name, unless what it holds says something else."""
    write_files(tmp_path, {name + (holds or "a.txt") if name.endswith("/") else name: holds})
    assert runtime.parallel_ignored.made(tmp_path, name) is made


def test_another_version_of_an_ignored_file_keeps_its_worktree(runtime, tmp_path, monkeypatch):
    """The checkout has an older one by that name. One that is new there as well is what the checks write in every checkout."""
    Hosts(tmp_path / "bin", monkeypatch)
    in_process(runtime, monkeypatch)
    repo = plan_repo(tmp_path, {ONE: Part((*owns("one"), "fixtures")), TWO: Part(owns("two"))}, ignore="*.db\n.env.local\n",
                     check=lambda *owned: there(*(name for name in owned if name != "fixtures")))
    write_files(repo, {"fixtures/seed.db": "three customers", ".env.local": "PORT=1", "counts.db": "1"})
    parallel(runtime, repo, "start", "--host", "claude", "--workers", "1")
    one = Desk(runtime, repo, "one")
    one.owns = owns("one")
    write_files(one.folder, {"fixtures/seed.db": "forty customers", ".env.local": "PORT=1\nMAIL=shop", "counts.db": "2", "fixtures/a.txt": "a"})
    write_files(repo, {"counts.db": "3"})
    one.build()
    assert set(one.report("--file", "fixtures")) == {"hidden:fixtures/seed.db"}
    parallel(runtime, repo, "check", "--section", "one", "--accept", "hidden:fixtures/seed.db", "--reason", "Everybody has their own.")
    report = merge(runtime, repo, "--section", "one")
    assert report["came_in"] == [ONE] and any("Git ignores fixtures/seed.db, .env.local, which this checkout lacks or has in another version" in note
                                              for note in report["notes"]), report["notes"]
    assert (one.folder / "fixtures/seed.db").read_text() == "forty customers"
    write_files(repo, {name: (one.folder / name).read_text() for name in (".env.local", "fixtures/seed.db")})
    assert parallel(runtime, repo, "clean")["removed"] == [ONE]


def test_a_file_that_only_the_worktree_has_keeps_it(runtime, tmp_path, monkeypatch):
    """A file that Git ignores does not come in, whether its section names it, its worker did, or it was given to the worktree and is another one now.
    It stays where it is, and its worktree too, also where nobody spoke of it. The user's own change of one, and data that the checks fill, are no work of
    a section, and nor is what a tool leaves."""
    Hosts(tmp_path / "bin", monkeypatch)
    in_process(runtime, monkeypatch)
    given = ".env*\nsettings/\n*.db\n"
    own = (*owns("one"), "local.cfg")
    repo = plan_repo(tmp_path, {ONE: Part((*own, "fixtures")), TWO: Part(owns("two"))}, ignore=f"*.cfg\ndrafts/\nnode_modules/\ndist/\n*.log\n{given}",
                     files={".worktreeinclude": given}, check=lambda *owned: there(*(name for name in owned if name != "fixtures")))
    write_files(repo, {".env.test": "PORT=1", ".env": "A=1", "settings/local.json": "{}", "settings/mine.json": "{}", "test.db": "\0", "drafts/b.txt": "b"})
    parallel(runtime, repo, "start", "--host", "claude", "--workers", "2")
    one, two = Desk(runtime, repo, "one"), Desk(runtime, repo, "two")
    one.owns = own
    write_files(repo, {"local.cfg": "mine", "settings/mine.json": "[]"})
    write_files(one.folder, {"local.cfg": "its own", "keys/made.cfg": "made", "keys/other.cfg": "nobody speaks of it", ".env.test": "PORT=1\nMODE=2",
                             "settings/local.json": "[]", "test.db": "\0\0", "fixtures/a.txt": "a", "fixtures/seed.cfg": "half a day of it", "drafts/a.txt": "a", "drafts/named/a.txt": "a",
                             "node_modules/a/index.js": "a", "dist/a.js": "a", "run.log": "a", "src/__pycache__/one.pyc": "a"})
    one.build()
    hidden = {"hidden:.env.test", "hidden:keys/made.cfg", "hidden:local.cfg", "hidden:settings/local.json", "hidden:fixtures/seed.cfg", "hidden:drafts/named"}
    assert set(one.report("--file", "keys/made.cfg", "--file", "fixtures", "--file", "drafts/named")) == hidden
    parallel(runtime, repo, "check", "--section", "one", code=1)
    parallel(runtime, repo, "check", "--section", "one", *(word for name in hidden for word in ("--accept", name)), "--reason", "Everybody has their own.")
    report = merge(runtime, repo, "--section", "one")
    assert report["came_in"] == [ONE] and any("Git ignores .env.test, drafts/named, fixtures/seed.cfg, keys/made.cfg" in note for note in report["notes"]), report["notes"]
    assert (one.folder / "local.cfg").read_text() == "its own" and (repo / "local.cfg").read_text() == "mine"
    write_files(repo, {name: (one.folder / name).read_text() for name in ("local.cfg", "keys/made.cfg", ".env.test", "settings/local.json", "fixtures/seed.cfg", "drafts/named/a.txt")})
    assert parallel(runtime, repo, "clean")["not_in"][ONE].endswith("stays, because Git ignores drafts, keys/other.cfg, which this checkout lacks or has in another version")
    write_files(repo, {name: (one.folder / name).read_text() for name in ("keys/other.cfg", "drafts/a.txt")})
    assert parallel(runtime, repo, "clean")["removed"] == [ONE] and not one.folder.exists(), "this checkout has them just as they are there"
    write_files(two.folder, {"seed.cfg": "half a day of it"})
    assert parallel(runtime, repo, "stop", "--give-up", "--section", "two")["not_in"] == {TWO: f"{two.folder} stays, because Git ignores seed.cfg, which this checkout lacks or has in another version"}


@pytest.mark.skipif(os.name == "nt", reason="A symbolic link needs a privilege on Windows")
def test_the_plan_stands_aside_as_it_is(runtime, tmp_path):
    """Folders, files and links of the plan come back as they were, also after a command that ended in between."""
    folder = tmp_path / "work"
    write_files(folder, {"plan/a/b.md": "words", "single.md": "one"})
    (folder / "plan/link").symlink_to("a/b.md")
    git(tmp_path, "init", "-q", str(folder))
    plan = ["plan", "single.md"]
    with runtime.parallel_worktree.without(folder, plan):
        assert not (folder / "plan").exists() and not (folder / "single.md").exists()
    assert (folder / "plan/link").read_text() == "words" and (folder / "single.md").read_text() == "one"
    aside = tmp_path / "work.plan"
    aside.mkdir()
    shutil.move(folder / "plan", aside / "0")
    write_files(folder, {"plan/half": ""})
    runtime.parallel_worktree.put_back(folder, plan)
    assert (folder / "plan/a/b.md").is_file() and not (folder / "plan/half").exists() and not aside.exists()
