"""What shows, on the merged result, that a section works, and what is left in the checkout when it does not."""

from __future__ import annotations

from collections.abc import Callable, Mapping
import json
from pathlib import Path
import shlex
import subprocess
import sys
import time

import pytest

from attestation_support import PLAN, commit, forge as load, git, new_repository
from parallel_support import Hosts, Part, in_process, parallel, plan_repo, records, there, write_files
from runtime_support import runtime_scope
from test_parallel_claims import Desk, owns, SECTIONS, settle
from test_parallel_merge import die_at, Killed, POINTS

ONE, TWO = SECTIONS["one"], SECTIONS["two"]


@pytest.fixture(scope="module")
def runtime():
    with runtime_scope():
        yield load()


@pytest.fixture
def desks(runtime, tmp_path, monkeypatch):
    """Two sections in the hands of somebody, in a project with a runner of its own."""
    def desks(runner: str = "", options: tuple[str, ...] = (), files: Mapping[str, str] = {}, one: tuple[str, ...] = owns("one"), check=there,
              prepare: Callable[[Path], None] = lambda repo: None) -> tuple[Desk, Desk]:
        Hosts(tmp_path / "bin", monkeypatch)
        in_process(runtime, monkeypatch)
        parts = {ONE: Part(one), TWO: Part(owns("two"))}
        repo = plan_repo(tmp_path, parts, files={"shared.md": "", **({"check.py": runner} if runner else {}), **files}, ignore="__pycache__\nmade/\n", check=check)
        prepare(repo)
        parallel(runtime, repo, "start", "--host", "claude", "--workers", "2", "--share", "shared.md", *options)
        first, second = Desk(runtime, repo, "one"), Desk(runtime, repo, "two")
        first.owns = one
        return first, second
    return desks


def merge(runtime, repo: Path, *args: str, code: int = 0) -> dict:
    return parallel(runtime, repo, "merge", *args, code=code)


# Fails while a file is missing, and with the check of section one also while shared.md lacks its line.
TOGETHER = """import pathlib, sys
missing = [name for name in sys.argv[1:] if not pathlib.Path(name).is_file()]
if "src/one.py" in sys.argv and pathlib.Path("shared.md").read_text() and "one" not in pathlib.Path("shared.md").read_text().split():
    missing.append("what one wrote in shared.md")
print("missing:", *missing) if missing else print(len(sys.argv) - 1, "passed")
sys.exit(bool(missing))
"""


def clash(runtime, desks, *given, **files: tuple[str, str, str]) -> tuple[Desk, Desk]:
    """Two sections that changed the same files, one of them in, and both sides of each clash in the folder of the other."""
    both = {f"shared/{name}.txt": texts for name, texts in files.items()}
    one, two = desks(*given, options=("--share", "shared/"), files={name: before for name, (before, _, _) in both.items()})
    for number, worker in enumerate((one, two), 1):
        worker.build()
        write_files(worker.folder, {name: texts[number] for name, texts in both.items()})
        worker.verify()
        if found := worker.report():
            settle(runtime, worker, *found)
    assert "it clashes with what came in" in merge(runtime, one.repo, code=1)["not_in"][TWO]
    parallel(runtime, one.repo, "resume", "--section", "two")
    return one, two


def test_what_a_settled_clash_lost_is_named(runtime, desks):
    """Its own side alone, both versions of one line, or a line back that the other had taken out: before its merge is committed, and after that."""
    _, two = clash(runtime, desks, names=("a\nb\nc\n", "b\nc\none\n", "a\nb\nc\ntwo\n"), version=("version = 1\n", "version = 2\n", "version = 3\n"), fine=("", "one\n", "two\n"))
    write_files(two.folder, {"shared/names.txt": "a\nb\nc\ntwo\n", "shared/version.txt": "version = 2\nversion = 3\n", "shared/fine.txt": "two\none\n"})
    names = ("shared/names.txt is not what both sides of a merge wanted: it has lines again that what came in had taken out: `a`; "
             "it lost 1 line of what came in: `one`")
    for own_commit in (False, True):
        if own_commit:
            git(two.folder, "add", "shared")
            git(two.folder, "commit", "-qm", "settle it")
        two.verify()
        found = two.report()
        assert found.pop("lost:shared/version.txt").endswith("wanted: has both versions of a line that each side changed: lines 2 and 1: `version = 3`")
        assert found == {"lost:shared/names.txt": names}, found
    write_files(two.folder, {"shared/names.txt": "b\nc\none\ntwo\n", "shared/version.txt": "version = 3\n"})
    two.verify()
    assert two.report() == {"lost:shared/version.txt": "shared/version.txt is not what both sides of a merge wanted: it lost 1 line of what came in: `version = 2`"}, (
        "only one of them can stay, and somebody has to say so")


def test_a_clash_that_is_settled_wrongly_does_not_come_in(runtime, desks):
    """The one that came second drops the other's line, and somebody takes that as meant. The other's check runs again, although its work has been in
    that folder for a while."""
    one, two = desks(TOGETHER, files={"shared.md": "0\n"})
    for worker in (one, two):
        worker.build()
        write_files(worker.folder, {"shared.md": f"{worker.section.rpartition('-')[2]}\n"})
        worker.verify()
        assert worker.report("--file", "shared.md") == {}
    assert "it clashes with what came in" in merge(runtime, one.repo, code=1)["not_in"][TWO]
    parallel(runtime, one.repo, "resume", "--section", "two")
    write_files(two.folder, {"shared.md": "two\n"})
    two.verify()
    assert list(two.report()) == ["lost:shared.md"]
    settle(runtime, two, "lost:shared.md")
    report = merge(runtime, one.repo, code=1)
    assert "what one wrote in shared.md" in report["not_in"][TWO] and set(records(one.repo)) == {ONE}
    assert runtime.parallel_ledger.find(one.repo / PLAN, one.repo).workers[TWO].trouble["kind"] == "breaks", "it broke that itself, so its tries count"
    write_files(two.folder, {"shared.md": "one\ntwo\n"})
    parallel(runtime, one.repo, "resume", "--section", "two")
    two.verify()
    assert two.report() == {} and merge(runtime, one.repo)["came_in"] == [TWO]


def test_what_does_not_go_into_the_workers_folder_is_not_said_to_be_there(runtime, desks, monkeypatch):
    """Else its worker would be held to a base that it never got, and blamed for what came in."""
    one, two = desks(TOGETHER)
    for worker in (one, two):
        worker.build()
    write_files(two.folder, {"shared.md": "two\n"})
    two.verify()
    assert one.report() == two.report("--file", "shared.md") == {}
    worktree, real = runtime.parallel_worktree, runtime.parallel_worktree.run
    base = lambda: runtime.parallel_ledger.find(one.repo / PLAN, one.repo).workers[TWO].base  # noqa: E731
    before = base()
    with monkeypatch.context() as patch:
        patch.setattr(worktree, "run", lambda folder, words, **more: (1, "error: the disk is full") if folder == two.folder and words[3:4] == ["merge"]
                      else real(folder, words, **more))
        report = merge(runtime, one.repo, code=1)
    assert report["came_in"] == [ONE] and "fails, which came in since" in report["not_in"][TWO], report["not_in"]
    assert f"does not go into {two.folder}: error: the disk is full" in report["not_in"][TWO] and base() == before
    decide, = parallel(runtime, one.repo, "status")["decide"]
    assert decide["section"] == TWO and "try again" in decide["ways"]
    report = merge(runtime, one.repo, code=1)
    assert report["not_in"][TWO].endswith("What came in since it started is in its folder now.") and base() == git(one.repo, "rev-parse", "HEAD")


def test_who_breaks_with_what_came_in_gets_that_although_its_merge_stays(runtime, desks, monkeypatch):
    """The user went on from the merge, so nicodeen cannot take it back. Its agent still has to see what fails."""
    one, two = desks(TOGETHER)
    for worker in (one, two):
        worker.build()
    write_files(two.folder, {"shared.md": "two\n"})
    two.verify()
    assert one.report() == two.report("--file", "shared.md") == {}
    real = runtime.parallel_merge._Merge.prove

    def prove(step) -> None:
        if step.worker.section == TWO:
            write_files(one.repo, {"mine.txt": "mine\n"})
            commit(one.repo, "something of the user")
        real(step)
    with monkeypatch.context() as patch:
        patch.setattr(runtime.parallel_merge._Merge, "prove", prove)
        said = merge(runtime, one.repo, code=1)["not_in"][TWO]
    assert "What came in since it started is in its folder now." in said and said.endswith("where other commits follow it"), said
    assert (two.folder / one.owns[0]).is_file() and (one.repo / "mine.txt").is_file()


# What a merge finds in the checkout, and what it leaves there

def killed(runtime, monkeypatch, repo: Path, point: str) -> None:
    """End the command that brings section one in at this point."""
    module, name, after, when = POINTS[point]
    with monkeypatch.context() as patch:
        die_at(patch, getattr(runtime, module), name, after=after, when=when or (lambda *args, **more: True))
        with pytest.raises(Killed):
            merge(runtime, repo, "--section", "one")


def test_a_merge_that_nothing_proved_is_taken_back_before_the_next_one(runtime, desks, monkeypatch):
    """Else a section would be proved on top of code that nobody saw working."""
    one, two = desks()
    for worker in (one, two):
        worker.build()
        assert worker.report() == {}
    before = git(one.repo, "rev-parse", "HEAD")
    killed(runtime, monkeypatch, one.repo, "before the record")
    assert git(one.repo, "rev-parse", "HEAD~1") == before
    assert merge(runtime, one.repo, "--section", "two")["came_in"] == [TWO]
    assert git(one.repo, "rev-parse", "HEAD~1") == before and not (one.repo / one.owns[0]).exists() and set(records(one.repo)) == {TWO}
    assert merge(runtime, one.repo)["came_in"] == [ONE]


def test_a_repair_comes_in_after_a_merge_that_others_follow(runtime, desks, monkeypatch):
    """The merge stays where it is, as the user went on from there. The record holds all of the section, and shows it failing without any of it."""
    one, _ = desks(TOGETHER, files={"shared.md": "one\nb\nc\nd\n"})
    one.build()
    assert one.report() == {}
    killed(runtime, monkeypatch, one.repo, "after the merge")
    write_files(one.repo, {"shared.md": "mine\nb\nc\nd\n"})
    commit(one.repo, "something of the user")
    report = merge(runtime, one.repo, "--section", "one", code=1)
    assert "what one wrote in shared.md" in report["not_in"][ONE] and "where other commits follow it" in report["not_in"][ONE] and not records(one.repo)
    parallel(runtime, one.repo, "resume", "--section", "one")
    one.write(**{"shared.md": "one\nb\nc\nd\none\n", one.owns[0]: "value = 2\n"})
    one.verify()
    assert one.report("--file", "shared.md") == {}
    assert merge(runtime, one.repo, "--section", "one")["came_in"] == [ONE]
    assert records(one.repo)[ONE]["files_changed"] == ["shared.md", one.owns[0]] and records(one.repo)[ONE]["test_files"] == [one.owns[1]]
    assert (one.repo / one.owns[0]).read_text() == "value = 2\n" and (one.repo / "shared.md").read_text() == "mine\nb\nc\nd\none\n"


def test_a_command_that_is_interrupted_leaves_no_merge_that_nothing_proved(runtime, desks, monkeypatch):
    """Ctrl+C is an answer of its own. It says where the build stands, and that has to be so."""
    one, _ = desks()
    one.build()
    assert one.report() == {}
    before = git(one.repo, "rev-parse", "HEAD")

    def interrupted(*args) -> None:
        raise KeyboardInterrupt
    with monkeypatch.context() as patch:
        patch.setattr(runtime.parallel_merge._Merge, "prove", interrupted)
        report = parallel(runtime, one.repo, "run", "--host", "claude")
    assert (report["state"], report["came_in"]) == ("works", []) and git(one.repo, "rev-parse", "HEAD") == before
    assert merge(runtime, one.repo, "--section", "one")["came_in"] == [ONE]


def test_what_somebody_saves_while_a_check_runs_is_kept(runtime, desks, monkeypatch):
    """The check that has to fail runs with the old file in place. Whoever opens that then, and saves it, has to get their words back."""
    one, _ = desks("import pathlib, sys\nsys.exit('two' not in pathlib.Path('source.py').read_text() and 'missing: two')\n", one=("source.py", "tests/test_one.py"),
                   files={".gitattributes": "source.py filter=talks\n"})
    git(one.repo, "config", "filter.talks.clean", "echo this is no digest >&2; cat")
    one.make("tests/test_one.py")
    one.verify()
    one.make("source.py", text="two = 2\n")
    one.verify()
    assert one.report() == {}
    red = runtime.red_runs.current_red

    def saved(*args):
        if (one.repo / "source.py").read_text() == "value = 1\n" and (one.repo / one.owns[1]).exists():  # The section's test, without its source.
            (one.repo / "source.py").write_text("value = 1\nmine = 3\n")
        return red(*args)
    with monkeypatch.context() as patch:
        patch.setattr(runtime.red_runs, "current_red", saved)
        report = merge(runtime, one.repo, "--section", "one")
    assert report["came_in"] == [ONE] and (one.repo / "source.py").read_text() == "two = 2\n"
    note, = [note for note in report["notes"] if note.startswith("source.py changed in ")]
    assert subprocess.run(shlex.split(note.partition("is kept: ")[2]), capture_output=True, text=True, check=True).stdout == "value = 1\nmine = 3\n"


def test_a_file_that_git_ignores_here_is_not_written_over(runtime, desks):
    """Git would do that without a word, and remove it if the merge is taken back."""
    one, _ = desks(options=("--share", ".gitignore"))
    write_files(one.repo, {"made/settings.json": "mine"})
    one.write(**{".gitignore": "__pycache__\nmade/other/\n", "made/settings.json": "theirs"})
    one.build()
    assert set(one.report()) == {"outside:made/settings.json"}
    settle(runtime, one, "outside:made/settings.json")
    report = merge(runtime, one.repo, "--section", "one", code=1)
    assert "a merge would write over what is there without a word" in report["not_in"][ONE] and (one.repo / "made/settings.json").read_text() == "mine"
    assert "try again" in report["decide"][0]["ways"]
    (one.repo / "made/settings.json").unlink()
    assert merge(runtime, one.repo, "--section", "one")["came_in"] == [ONE] and (one.repo / "made/settings.json").read_text() == "theirs"


def test_a_submodule_comes_along(runtime, desks, tmp_path, monkeypatch):
    """A merge leaves the folder of one as it was. The checks here have to see what the section has, also a commit that nobody pushed."""
    monkeypatch.setenv("GIT_ALLOW_PROTOCOL", "file")

    def add(folder: Path, text: str, message: str) -> None:
        git(folder, "config", "user.name", "nicodeen tests")
        git(folder, "config", "user.email", "nicodeen@example.test")
        write_files(folder, {"a.txt": text})
        commit(folder, message)

    def prepare(repo: Path) -> None:
        git(tmp_path, "init", "-q", "library")
        add(tmp_path / "library", "1\n", "one")
        git(repo, "submodule", "add", "-q", str(tmp_path / "library"), "vendor/lib")
        commit(repo, "a library")
    one, two = desks(options=("--share", "vendor/lib"), prepare=prepare)
    here, there_ = one.repo / "vendor/lib/a.txt", one.folder / "vendor/lib"
    write_files(there_, {"a.txt": "2\n"})
    for worker in (one, two):
        worker.build()
    assert set(one.report()) == {"hidden:vendor/lib"} and two.report() == {}, "no commit has it"
    add(there_, "2\n", "two")
    one.verify()
    assert one.report() == {}
    with monkeypatch.context() as patch:
        patch.setattr(runtime.parallel_merge._Merge, "prove", lambda step: step.passes("--", sys.executable, "-c", "raise SystemExit(open('vendor/lib/a.txt').read())"))
        report = merge(runtime, one.repo, "--section", "one", code=1)
    assert report["not_in"][ONE].rstrip().endswith("2") and here.read_text() == "1\n", "its check saw what the section has"
    parallel(runtime, one.repo, "resume", "--section", "one")
    one.verify()
    assert one.report() == {}
    assert merge(runtime, one.repo)["came_in"] == [ONE, TWO] and here.read_text() == "2\n"
    assert not git(one.repo, "status", "--porcelain", "--untracked-files=no")


# Sections that write to one file

LONG, OTHER = ("".join(f"{word} {number}\n" for number in range(20)) for word in ("line", "word"))
CLASHES: dict[str, tuple[dict[str, str | None], ...]] = {
    # The files at first, what each section makes of them, and what the second one makes of both. None takes one away.
    "taken away, and changed": ({"a.md": LONG}, {"a.md": None}, {"a.md": f"{LONG}two\n"}, {"a.md": None, "b.md": "two\n"}),
    "changed, and taken away": ({"a.md": LONG}, {"a.md": f"{LONG}one\n"}, {"a.md": None}, {"a.md": "one\n"}),
    "two new names": ({"a.md": LONG}, {"a.md": None, "one.md": LONG}, {"a.md": None, "two.md": LONG}, {"one.md": LONG, "two.md": None}),
    "a folder that moved": ({"old/a.md": LONG}, {"old/a.md": None, "new/a.md": LONG}, {"old/two.md": "two\n"}, {"new/two.md": "two\n"}),
    "a folder that went two ways": (
        {"old/a.md": LONG, "old/b.md": OTHER}, {"old/a.md": None, "old/b.md": None, "one/a.md": LONG, "other/b.md": OTHER}, {"old/two.md": "two\n"},
        {"old/two.md": None, "one/two.md": "two\n"}),
    "two folders that became one": (
        {"p/a.md": LONG, "q/b.md": OTHER}, {"p/a.md": None, "q/b.md": None, "r/a.md": LONG, "r/b.md": OTHER}, {"p/two.md": "two\n", "q/two.md": "too\n"},
        {"p/two.md": None, "q/two.md": None, "r/two.md": "two, too\n"}),
    "a merge at which Git itself fails": (
        {"old/x": LONG}, {"old/x": None, "x": LONG}, {"old/x": None, "old/x/y/two.md": "two\n", "old/two.md": "too\n"},
        {"x": f"{LONG}two, too\n", "old/x/y/two.md": None, "old/two.md": None}),
    "a merge that Git gets through once it leaves files behind": (
        {"old/a.md": LONG}, {"old/a.md": None, "new/a.md": LONG, "new/x": "one\n"}, {"old/two.md": "two\n", "old/x/more.md": "more\n"},
        {"old/two.md": None, "old/x/more.md": None, "new/two.md": "two\n", "new/more.md": "more\n"}),
    "a picture where a folder is now": (
        {"x.png": "\0"}, {"x.png": None, "x.png/a.md": "one\n"}, {"x.png": "\0two"}, {"x.png~HEAD": None, "x.png/a.md": "one\n", "x.png/two.png": "\0two"}),
    "no lines": ({"a.bin": "\0"}, {"a.bin": "\0one"}, {"a.bin": "\0two"}, {"a.bin": "\0one, two"}),
    "a file that the project joins in its own way": (
        {".gitattributes": "a.md -merge\n", "a.md": "alpha\n"}, {"a.md": "alpha\none\n"}, {"a.md": "alpha\ntwo\n"}, {"a.md": "alpha\none\ntwo\n"}),
}


def put(folder: Path, files: Mapping[str, str | None]) -> None:
    for name in (name for name, text in files.items() if text is None):
        (path := folder / "shared" / name).unlink()
        if not any(path.parent.iterdir()):
            path.parent.rmdir()
    write_files(folder, {f"shared/{name}": text for name, text in files.items() if text is not None})


def settled(runtime, two: Desk, *settles: Callable[[], None]) -> None:
    """The checkout is as it was before the merge, its agent has both sides in its folder, and what it makes of them comes in."""
    assert not git(two.repo, "status", "--porcelain", "--untracked-files=no") and not (two.repo / ".git/MERGE_HEAD").exists()
    assert git(two.folder, "rev-parse", "MERGE_HEAD") == git(two.repo, "rev-parse", "HEAD")
    parallel(runtime, two.repo, "resume", "--section", "two")
    for settle_it in settles:
        settle_it()
    two.verify()
    if found := two.report():
        settle(runtime, two, *found)
    assert merge(runtime, two.repo)["came_in"] == [TWO]


def both_done(runtime, desks, first: Mapping[str, str | None], *sides: Mapping[str, str | None]) -> tuple[Desk, Desk]:
    """Two sections that are done with the files of one folder, where neither is in yet."""
    one, two = desks(options=("--share", "shared/"), files={f"shared/{name}": text for name, text in first.items()})
    for worker, files in zip((one, two), sides, strict=True):
        worker.build()
        put(worker.folder, files)
        worker.verify()
        if found := worker.report():
            settle(runtime, worker, *found)
    return one, two


def test_a_merge_that_is_left_to_a_person_is_seen_ahead(runtime, desks):
    """Git would call it settled and lose one side's work, and nothing helps."""
    ours, theirs = ("".join(f"{word if number == 3 else 'line'} {number}\n" for number in range(20)) for word in ("ours", "theirs"))
    one, _ = both_done(runtime, desks, {"old": LONG}, {"old": None, "new": ours}, {"old": theirs, "new": ""})
    assert [(clash["section"], clash["paths"]) for clash in parallel(runtime, one.repo, "status", "--ahead")["ahead"]] == [(TWO, ["shared/new", "shared/old"])]
    assert "Git can't be trusted with that merge" in merge(runtime, one.repo, code=1)["not_in"][TWO]


@pytest.mark.parametrize("kind", CLASHES)
def test_whatever_git_does_not_settle_goes_to_the_agent_that_comes_second(runtime, desks, kind):
    *files, both = CLASHES[kind]
    one, two = both_done(runtime, desks, *files)
    clash_, = parallel(runtime, one.repo, "status", "--ahead")["ahead"]
    says = merge(runtime, one.repo, code=1)["not_in"][TWO]
    assert clash_["section"] == TWO and "it clashes with what came in since it started" in says and all(name in says for name in clash_["paths"]), says
    parallel(runtime, two.repo, "resume", "--section", "two")
    two.verify()
    nothing_done = two.report()
    assert nothing_done and all(name.startswith("lost:") for name in nothing_done) and all(path in str(nothing_done) for path in clash_["paths"]), nothing_done
    settled(runtime, two, lambda: put(two.folder, both))
    assert {name: (one.repo / "shared" / name).read_text() if (one.repo / "shared" / name).exists() else None for name in both} == both


@pytest.mark.parametrize(("first", "then"), (({"tools/run": "old\n"}, {"tools/run/main.txt": "new\n"}), ({"tools/run/main.txt": "old\n"}, {"tools/run": "new\n"})),
                         ids=("a file becomes a folder", "a folder becomes a file"))
def test_a_name_that_is_something_else_now_comes_in(runtime, desks, first, then):
    """Its check runs once without the change, for which the one goes and the other comes back."""
    _, two = desks(files=first)
    two.build()
    for name in first:
        (two.folder / name).unlink()
    if (two.folder / "tools/run").is_dir():
        (two.folder / "tools/run").rmdir()
    write_files(two.folder, then)
    two.verify()
    settle(runtime, two, *two.report(*(word for name in then for word in ("--file", name))))
    assert merge(runtime, two.repo, "--section", "two")["came_in"] == [TWO]
    assert {name: (two.repo / name).read_text() for name in then} == then and not git(two.repo, "status", "--porcelain", "--untracked-files=no")


def lists(runtime, desks, one_adds: str, two_adds: str, runner: str = "") -> tuple[Desk, Desk]:
    """Two sections that each add a line to shared.md, the first one in."""
    one, two = desks(runner, files={"shared.md": "- alpha\n"})
    for worker, word in ((one, one_adds), (two, two_adds)):
        worker.build()
        worker.write(**{"shared.md": f"- alpha\n- {word}\n"})
        worker.verify()
        assert worker.report() == {}
    assert merge(runtime, one.repo, "--section", "one")["came_in"] == [ONE]
    return one, two


def hook(repo: Path, name: str, does: str) -> Path:
    path = repo / ".git/hooks" / name
    path.parent.mkdir(exist_ok=True)
    path.write_text(f"#!/bin/sh\n{does}\n")
    path.chmod(0o755)
    return path


def test_what_a_hook_writes_into_a_merge_that_it_refuses_is_taken_back_and_kept(runtime, desks, tmp_path):
    """Into a file of the merge, into one that no section touched, and where the section took one away."""
    writes = {"shared.md": "- alpha\n- sorted\n", "docs/list.txt": "one, two\n", "legacy.txt": "made anew\n"}
    first = {"shared.md": "- alpha\n", "docs/list.txt": "one\n", "legacy.txt": "old\n"}
    _, two = desks(files=first)
    two.build()
    two.write(**{"shared.md": "- alpha\n- two\n"})
    (two.folder / "legacy.txt").unlink()
    two.verify()
    settle(runtime, two, *two.report("--file", "legacy.txt"))
    write_files(tmp_path, {"sorts.py": f"import pathlib, sys\nfor name, words in {writes!r}.items():\n    pathlib.Path(name).write_text(words)\nsys.exit('not sorted')\n"})
    refuses = hook(two.repo, "pre-merge-commit", f'exec "{Path(sys.executable).as_posix()}" "{(tmp_path / "sorts.py").as_posix()}"')
    report = merge(runtime, two.repo, "--section", "two", code=1)
    assert "Git does not merge it into" in report["not_in"][TWO] and "not sorted" in report["not_in"][TWO]
    assert {name: (two.repo / name).read_text() for name in first} == first and not (two.repo / ".git/MERGE_HEAD").exists()
    kept = {note.partition(" changed in ")[0]: shlex.split(note.partition("is kept: ")[2]) for note in report.get("notes", [])}
    assert {name: subprocess.run(command, capture_output=True, text=True, check=True).stdout for name, command in kept.items()} == writes
    refuses.unlink()
    assert merge(runtime, two.repo, "--section", "two")["came_in"] == [TWO] and not (two.repo / "legacy.txt").exists(), "its agent has nothing to run again"


@pytest.mark.parametrize("formats", (False, True))
def test_a_commit_makes_no_old_run_new(runtime, desks, formats):
    """Git's list of files changes with the commit of a section that took one away. What ran just before it stands, unless a hook changed a file in
    it. A check that ran earlier, and that its agent names only after its merge was refused, does not."""
    one, _ = desks(files={"legacy.txt": "old\n"})
    early = there("tests/test_one.py", "notes.txt")
    one.make(one.owns[1])
    write_files(one.folder, {"notes.txt": "for a while\n"})
    one.verify(check=early)
    for name in ("notes.txt", "legacy.txt"):
        (one.folder / name).unlink()
    one.build()
    settle(runtime, one, *one.report("--file", "legacy.txt"))
    if formats:
        hook(one.repo, "pre-commit", "if ! grep -q formatted src/one.py; then echo '# formatted' >> src/one.py; exit 1; fi")
    refuses = hook(one.repo, "pre-merge-commit", "exit 1")
    assert "Git does not merge it into" in merge(runtime, one.repo, "--section", "one", code=1)["not_in"][ONE]
    refuses.unlink()
    found = one.report("--file", "legacy.txt", "--test", shlex.join(early))
    assert [name for name in found if name.startswith("stale:")] == [
        f"stale:{runtime.wording.pretty_command(check)}" for check in ([there(*one.owns)] if formats else []) + [early]]


def test_another_reason_after_a_merge_that_was_refused_is_somebodys_to_judge(runtime, desks):
    one, _ = desks(files={"legacy.txt": "old\n"})
    one.make()
    (one.folder / "legacy.txt").unlink()
    one.verify()
    says = ("--file", "legacy.txt", "--red-waiver", "config")
    settle(runtime, one, *one.report(*says, "Settings only, which no test can miss."))
    refuses = hook(one.repo, "pre-merge-commit", "exit 1")
    merge(runtime, one.repo, "--section", "one", code=1)
    refuses.unlink()
    assert "waived:config" in one.report(*says, "Another reason, which nobody has looked at yet.")


def test_a_merge_that_a_full_disk_stopped_is_taken_back_by_the_next_command(runtime, desks, monkeypatch):
    one, two = lists(runtime, desks, "one", "two")

    def full(*args) -> None:
        raise OSError(28, "No space left on device")
    with monkeypatch.context() as patch:
        patch.setattr(runtime.parallel_merge._Merge, "undo", full)
        assert "No space left on device" in merge(runtime, one.repo, code=1)["not_in"][TWO]
    assert (one.repo / ".git/MERGE_HEAD").exists()
    assert "it clashes with what came in" in merge(runtime, one.repo, code=1)["not_in"][TWO]
    settled(runtime, two, lambda: two.write(**{"shared.md": "- alpha\n- one\n- two\n"}))


def test_who_settled_a_clash_shows_in_the_checkout(runtime, tmp_path):
    steps, env, repo = runtime.parallel_merge, runtime.parallel_worktree.environment(), new_repository(tmp_path / "repo")
    for branch, files in {"base": {"shared.md": "- alpha\n", "other.md": "one\n"}, "beside": {"new.txt": "new\n"}, "theirs": {"shared.md": "- alpha\n- two\n"},
                          "ours": {"shared.md": "- alpha\n- one\n"}}.items():
        git(repo, "checkout", "-q", "-b", branch, *([] if branch == "base" else ["base"]))
        write_files(repo, files)
        commit(repo, branch)
    git(repo, "checkout", "-q", "--detach")

    def begun(*words: str, **files: str) -> bool:
        """After a merge that stopped, and what somebody did then."""
        git(repo, "reset", "-q", "--hard", "ours")
        assert subprocess.run(["git", "merge", "--no-ff", "theirs"], cwd=repo, env=env, capture_output=True).returncode == 1
        time.sleep(0.02)
        write_files(repo, {f"{name}.md": text for name, text in files.items()})
        if words:
            git(repo, *words)
        return steps._begun(repo, runtime.parallel_worktree.changed(repo, untracked=False))
    both = "- alpha\n- one\n- two\n"
    assert not begun() and begun(shared=both) and begun("add", "shared.md") and begun("rm", "-qf", "shared.md")
    assert begun(other="two\n"), "and they began with another file"
    begun("commit", "-qam", "settled", shared=both)
    assert runtime.merge_trial.by_hand(repo, "HEAD")
    git(repo, "merge", "-q", "--no-ff", "--no-edit", "beside")
    assert not runtime.merge_trial.by_hand(repo, "HEAD")
    write_files(repo, {"new.txt": "repaired\n"})
    git(repo, "commit", "-qa", "--amend", "--no-edit")
    assert runtime.merge_trial.by_hand(repo, "HEAD")


def settles(runtime, monkeypatch, repo: Path, text: str, at: str = "undo") -> None:
    """The command ends while Git has a clash in the checkout, and somebody settles it there."""
    with monkeypatch.context() as patch:
        die_at(patch, runtime.parallel_merge._Merge, at, after=False)
        with pytest.raises(Killed):
            merge(runtime, repo)
    time.sleep(0.02)
    write_files(repo, {"shared.md": text})


@pytest.mark.parametrize("done", ("written", "committed", "committed, with an old Git"))
def test_a_clash_that_somebody_settles_in_the_checkout_stays_theirs(runtime, desks, monkeypatch, done):
    """They do what `git status` asks for. A Git before 2.38 cannot say who made a merge."""
    one, _ = lists(runtime, desks, "one", "two")
    settles(runtime, monkeypatch, one.repo, "- alpha\n- one and two, put with care\n")
    if done.endswith("old Git"):
        run = runtime.parallel_worktree.run
        monkeypatch.setattr(runtime.parallel_worktree, "run", lambda folder, words, **more: (
            129, "usage: git merge-tree <base-tree> <branch1> <branch2>") if "--write-tree" in words else run(folder, words, **more))
    if done == "written":
        assert "a merge is in progress" in merge(runtime, one.repo, code=1)["not_in"][TWO]
        assert (one.repo / "shared.md").read_text() == "- alpha\n- one and two, put with care\n"
    git(one.repo, "commit", "-qa", "--no-edit")
    theirs = git(one.repo, "rev-parse", "HEAD")
    assert merge(runtime, one.repo)["came_in"] == [TWO] and records(one.repo)[TWO]["commit"] == theirs


@pytest.mark.parametrize("refuses", (False, True))
def test_a_merge_that_somebody_repairs_in_the_checkout_stays_theirs(runtime, desks, monkeypatch, refuses):
    """There was no clash. The command ended before anything showed that the merge works, or while a hook refused it."""
    _, two = desks(files={"shared.md": "- alpha\n"})
    two.build()
    two.write(**{"shared.md": "- alpha\n- two\n"})
    two.verify()
    assert two.report() == {}
    if refuses:
        hook(two.repo, "pre-merge-commit", "exit 1")
    settles(runtime, monkeypatch, two.repo, "- alpha\n- two, repaired\n", at="undo" if refuses else "prove")
    git(two.repo, "commit", "-qa", "--no-edit", *([] if refuses else ["--amend"]))
    theirs = git(two.repo, "rev-parse", "HEAD")
    assert merge(runtime, two.repo, "--section", "two")["came_in"] == [TWO] and records(two.repo)[TWO]["commit"] == theirs
    assert git(two.repo, "show", "HEAD:shared.md") == "- alpha\n- two, repaired"


def test_a_clash_that_somebody_settles_wrongly_is_told_to_the_agent(runtime, desks, monkeypatch):
    """A check fails on what they made of it in the checkout. That stays, and the agent gets both sides in its folder."""
    one, two = lists(runtime, desks, "one is 1", "two is 1", TOGETHER)
    settles(runtime, monkeypatch, one.repo, "- alpha\n- two is 1\n")
    git(one.repo, "commit", "-qa", "--no-edit")
    theirs = git(one.repo, "rev-parse", "HEAD")
    said = merge(runtime, one.repo, code=1)["not_in"][TWO]
    assert "what one wrote in shared.md" in said and "it clashes with what came in since it started" in said, said
    assert git(one.repo, "rev-parse", "HEAD") == theirs and "<<<<<<<" in (two.folder / "shared.md").read_text()


def test_what_git_learned_from_an_earlier_merge_settles_no_clash(runtime, desks):
    """Somebody tried it by hand. With rerere, Git would put their lines in and leave no clash behind, and nobody would commit that."""
    one, two = lists(runtime, desks, "one", "two")
    for name in ("rerere.enabled", "rerere.autoupdate"):
        git(one.repo, "config", name, "true")
    git(two.folder, "add", "--", "shared.md")
    git(two.folder, "commit", "-qm", "two")
    assert subprocess.run(["git", "merge", git(two.folder, "rev-parse", "HEAD")], cwd=one.repo, capture_output=True).returncode == 1
    write_files(one.repo, {"shared.md": "- alpha\n- by hand\n"})
    git(one.repo, "commit", "-qa", "--no-edit")
    git(one.repo, "reset", "-q", "--hard", "HEAD^")
    assert "it clashes with what came in" in merge(runtime, one.repo, code=1)["not_in"][TWO]
    settled(runtime, two, lambda: two.write(**{"shared.md": "- alpha\n- one\n- two\n"}))


def test_what_a_section_takes_out_of_its_own_file_is_named_where_others_write_it(runtime, desks):
    """Both sections name it, and somebody let them write it side by side."""
    one, _ = desks(files={"shared.md": "first\n"}, one=("src/one.py", "tests/test_one.py", "shared.md"))
    one.build()
    one.write(**{"shared.md": "one\n"})
    one.verify()
    assert one.report() == {"took:shared.md": "it took 1 line out of shared.md, which other sections write too: `first`"}


# Counts the tests that it finds in the files it is given, as `cargo test` does, and fails when one of them asks for what is not there.
INLINE = """import pathlib, re, sys
tests = [found for path in sorted(pathlib.Path(sys.argv[1]).rglob("*")) if path.is_file() for found in re.findall(r"assert (\\w+)", path.read_text())]
there = "".join(path.read_text() for path in pathlib.Path().rglob("*") if path.is_file() and path.suffix in {".rs", ".py"} and path.name != "check.py")
missing = [name for name in tests if f"fn {name}" not in there]
print("failed:", *missing) if missing else print(len(tests), "passed")
sys.exit(bool(missing))
"""


@pytest.mark.parametrize(("first", "then", "why"), (
    pytest.param({"src/one.rs": "#[test]\nassert trim\n"}, {"src/one.rs": "fn trim\n#[test]\nassert trim\n"}, "Its tests stand in the files of its source", id="in the source"),
    pytest.param({"tests/test_one.py": "assert old\nassert make\n"}, {"tests/test_one.py": "assert old\n"}, "It changes tests alone", id="tests alone"),
))
def test_a_section_whose_check_cannot_fail_here_first(runtime, desks, first, then, why):
    """No state here has its tests without its source. The failing run that its agent recorded does, and the record says so."""
    one, _ = desks(INLINE, files={"src/old.rs": "fn old\n"}, one=tuple(then), check=lambda *owned: [sys.executable, "check.py", owned[0].partition("/")[0]])
    check = [sys.executable, "check.py", next(iter(then)).partition("/")[0]]
    for files in (first, then):
        write_files(one.folder, files)
        one.verify(check=check)
    assert one.report() == {}
    report = merge(runtime, one.repo, "--section", "one")
    record = records(one.repo)[ONE]
    assert report["came_in"] == [ONE] and record["red_waiver"]["kind"] == "config" and record["red_waiver"]["reason"].startswith(why), record
    assert "Its agent recorded the check failing: exit 1, " in record["red_waiver"]["reason"] and "waived:config" in record["notes"]


def test_a_helper_for_tests_is_what_its_section_builds(runtime, desks):
    """Its own test fails without it, although both lie in the folder of the tests."""
    one, _ = desks(one=("tests/helpers.py", "tests/test_helpers.py"))
    one.build()
    assert one.report() == {} and merge(runtime, one.repo, "--section", "one")["came_in"] == [ONE]
    assert "red_run" in records(one.repo)[ONE]


def test_a_check_that_passes_without_the_change_goes_back(runtime, desks):
    """It failed in the worktree for another reason. Data for the test does not count as the change either."""
    one, _ = desks(one=("src/one.py", "tests/data.json", "tests/test_one.py"), check=lambda *owned: there(*(name for name in owned if name != "src/one.py")))
    check = there("tests/data.json", "tests/test_one.py")
    one.make("tests/test_one.py")
    one.verify(check=check)
    one.make(*one.owns)
    one.verify(check=check)
    assert one.report() == {}
    report = merge(runtime, one.repo, "--section", "one", code=1)
    assert "passes even without its change, so it tests nothing of it" in report["not_in"][ONE] and not records(one.repo)


INSTALL = "import pathlib, shutil\npathlib.Path('made').mkdir(exist_ok=True)\nshutil.copy('uv.lock', 'made/packages')\n"
PACKAGES = """import pathlib, sys
missing = [name for name in sys.argv[1:] if not pathlib.Path(name).is_file()]
if "tests/test_two.py" in sys.argv and "src/one.py" not in sys.argv and pathlib.Path("src/one.py").is_file():
    missing.append("two does not go with one")
print("missing:", *missing) if missing else print(len(sys.argv) - 1, "passed")
sys.exit(bool(missing))
"""


def test_packages_go_back_with_their_merge(runtime, desks):
    """What the next merge is checked with are the packages of this checkout's own lock file."""
    one, two = desks(PACKAGES, ("--setup", f'"{Path(sys.executable).as_posix()}" install.py', "--share", "uv.lock"), {"install.py": INSTALL, "uv.lock": "version 1\n"})
    one.build()
    write_files(two.folder, {"uv.lock": "version 2\n"})
    two.build()
    assert one.report() == {} and two.report("--file", "uv.lock") == {}
    report = merge(runtime, one.repo, code=1)
    assert report["came_in"] == [ONE] and "two does not go with one" in report["not_in"][TWO]
    assert (one.repo / "uv.lock").read_text() == (one.repo / "made/packages").read_text() == "version 1\n"


def test_a_checkout_that_makes_no_commit_is_not_the_workers_to_repair(runtime, desks):
    """Git signs each commit with a program that is not there, which no agent can put right in its section."""
    one, _ = desks()
    one.build()
    assert one.report() == {}
    git(one.repo, "config", "commit.gpgsign", "true")
    git(one.repo, "config", "gpg.program", str(one.repo / "no-such-program"))
    report = merge(runtime, one.repo, "--section", "one", code=1)
    assert "Git makes no commit in" in report["not_in"][ONE] and "no-such-program" in report["not_in"][ONE]
    assert "try again" in report["decide"][0]["ways"] and "send it back" not in report["decide"][0]["ways"]
    git(one.repo, "config", "commit.gpgsign", "false")
    assert merge(runtime, one.repo, "--section", "one")["came_in"] == [ONE]


def test_a_reason_from_the_coordinator_goes_into_the_record(runtime, desks):
    one, _ = desks()
    one.make()
    one.verify()
    one.report("--red-waiver", "config", "Settings only, which no test can miss.")
    settle(runtime, one, "waived:config")
    assert merge(runtime, one.repo, "--section", "one")["came_in"] == [ONE]
    record = records(one.repo)[ONE]
    assert record["red_waiver"] == {"kind": "config", "reason": "Settings only, which no test can miss."} and json.dumps(record).count("Somebody looked at it") == 1
