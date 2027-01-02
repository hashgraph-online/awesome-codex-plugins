"""`implement-verify --before` runs a carried section's check in a copy whose source is as it was before the section."""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import pytest

from attestation_support import commit, forge, git, new_repository
from carried_support import (PRESERVED, RECORDS, SECOND, SOURCES, add, build, built, call, capture, check, checkout,
                             declared_pair, follow, forget_start, own, pair_repo, prove, says, set_up, shared_repo,
                             started, submit, to_prove, unit_repo, write)
from test_compact_plan import SECTION


def test_nothing_here_is_touched_and_only_source_goes_back(tmp_path):
    """The check runs in copies, where tests stay as they are and what Git ignores comes along."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    (repo / "src").mkdir()
    for name in ("local.ini", "test_auth.py"):
        (repo / "src" / name).write_text("before = 1\n")
    commit(repo, "before")
    set_up(runtime, repo)
    argv = [sys.executable, "-c", f"""import os, sys
if os.environ.get("REPORT"):
    names = ("src/test_auth.py", "src/cases.py", "src/local.ini", "build/lib", ".env", "nested/other/.git/HEAD", "nested/task/file")
    report = {{name: open(name).read() for name in names if os.path.exists(name)}}
    open(os.environ["REPORT"], "a").write(repr([os.path.exists("{SOURCES[SECTION]}"), report]) + "\\n")
sys.exit(not os.path.isfile("{SOURCES[SECTION]}"))"""]
    capture(runtime, repo, SECTION, argv, ok=False)
    write(repo, SECTION)
    git(repo, "rm", "-q", "--cached", "src/local.ini")
    (repo / ".gitignore").write_text("local.ini\nbuild/\n.env\nnested/\n")
    (repo / "src/test_auth.py").write_text("after = 1\n")
    (repo / "src/cases.py").write_text("cases = 1\n")
    capture(runtime, repo, SECTION, argv)
    submit(runtime, repo, SECTION, "--file", "src", "--test-file", "src/cases.py")
    build(runtime, repo, SECOND)
    commit(repo, "build")
    here = checkout(repo, "clone")
    entry = to_prove(runtime, here, SECTION)
    mine = {"src/local.ini": "mine = 1\n", "build/lib": "built\n", ".env": "KEY=1\n", "notes.txt": "unfinished\n",
            SOURCES[SECOND]: "edited = 1\n", "nested/other/.git/HEAD": "a repository\n",
            "nested/task/.git": "gitdir: elsewhere\n", "nested/task/file": "a worktree\n"}
    for name, text in mine.items():
        (here / name).parent.mkdir(parents=True, exist_ok=True)
        (here / name).write_text(text)
    git(here, "add", SOURCES[SECOND])
    report = tmp_path / "report"

    def tree() -> dict[str, bytes]:
        return {str(path.relative_to(here)): path.read_bytes() for path in here.rglob("*")
                if path.is_file() and RECORDS not in path.as_posix()}

    before = tree()
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("REPORT", str(report))
        result = follow(runtime, entry["commands"]["verify_before"])
        first = Path(result["receipt_path"]).read_bytes()
        patch.setattr(runtime.project_copy, "IGNORED_COPY_BYTES", 3)
        follow(runtime, entry["commands"]["verify_before"])
    assert tree() == before
    assert first in [path.read_bytes() for path in (here / RECORDS / "verification/history" / SECTION).iterdir()]
    assert result["before"]["changed"] == [SOURCES[SECTION], "src/local.ini", SOURCES[SECOND]]
    tests, large, settings = ({"src/test_auth.py": "after = 1\n", "src/cases.py": "cases = 1\n"}, {"build/lib": "built\n"},
                              {".env": "KEY=1\n"})
    now, old = {"src/local.ini": "mine = 1\n"}, {"src/local.ini": "before = 1\n"}
    assert report.read_text().splitlines() == [repr(line) for line in (
        [False, tests | old | large | settings], [True, tests | now | large | settings],
        [False, tests | old | settings], [True, tests | settings])], "the last two over the budget for what Git ignores"


def test_a_copy_runs_the_installed_tools_on_its_own_source(tmp_path, monkeypatch):
    """Full paths lead into the copy, but for the virtual environment, which no copy holds."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION)
    (repo / ".gitignore").write_text(".venv/\nnode_modules/\n")
    commit(repo, "ignore tools")
    set_up(runtime, repo)
    build(runtime, repo, SECTION)
    commit(repo, "build")
    here = checkout(repo, "clone")
    (here / ".venv/bin").mkdir(parents=True)
    (here / ".venv/tool.py").write_text("""import os, sys
if "GIT_DIR" in os.environ or not os.environ.get("SERVICE_TOKEN"):
    sys.exit("another repository, or no service")
print("source" if os.path.exists(sys.argv[1]) else "no source", os.path.exists(os.environ["ENTRY"]))
open(sys.argv[2], "w").close()
sys.exit(not os.path.exists(sys.argv[1]))
""")
    program = sys.executable
    if sys.platform != "win32":
        program = ".venv/bin/python"
        (here / program).symlink_to(sys.executable)
    monkeypatch.setenv("SERVICE_TOKEN", "local")
    monkeypatch.setenv("GIT_DIR", str(here / ".git"))
    monkeypatch.setenv("ENTRY", str(here / SOURCES[SECTION]))
    argv = [program, str(here / ".venv/tool.py"), str(here / SOURCES[SECTION]), str(here / "report.txt")]
    result = capture(runtime, here, SECTION, argv, "--before")
    assert (result["outcome"], result["stdout_tail"].strip()) == ("failed", "no source False")
    assert json.loads(Path(result["receipt_path"]).read_text())["command"] == argv
    assert not (here / "report.txt").exists(), "a new file goes into the copy too"


def test_a_night_judges_a_check_in_a_copy_by_what_it_is_here(tmp_path, monkeypatch):
    """There a full path leads into the copy, and Windows has another name for the program, which nobody approved."""
    runtime = forge()
    here = checkout(started(runtime, tmp_path, SECTION, sections=(SECTION,)), "clone")
    script = here / "exists.py"
    script.write_text("import os, sys\nsys.exit(not all(map(os.path.isfile, sys.argv[1:])))\n")
    to_prove(runtime, here, SECTION)
    argv, folder = ["python" if os.name == "nt" else sys.executable, str(script), SOURCES[SECTION]], tmp_path / "run"
    folder.mkdir()
    (folder / "approved.json").write_text(json.dumps({"decisions": runtime.decision_policy.read(here), "commands": [argv[:2]], "root": str(here)}))
    monkeypatch.setenv("NICODEEN_UNATTENDED", str(folder))
    monkeypatch.chdir(here)
    result = capture(runtime, here, SECTION, argv, "--before")
    assert result["outcome"] == "failed" and result["before"]["changed"] == [SOURCES[SECTION]]
    refused = capture(runtime, here, SECTION, check(SOURCES[SECTION]), "--before", ok=False)
    assert "is not among the commands approved for this run" in refused["error"]


@pytest.mark.skipif(sys.platform == "win32", reason="needs links, which Windows gives only to some users")
def test_an_install_in_a_copy_leaves_the_packages_here(tmp_path):
    """A workspace's own package leads to its source in the copy, and the others to what is installed here."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION)
    (repo / ".gitignore").write_text("node_modules/\n")
    commit(repo, "ignore packages")
    set_up(runtime, repo)
    build(runtime, repo, SECTION)
    commit(repo, "build")
    here = checkout(repo, "clone")
    for name in ("lib/index.js", "@scope/lib/index.js", ".prisma/client/index.js", ".cache/large", ".package-lock.json",
                 ".pnpm/lib@1/node_modules/lib/index.js", ".pnpm/node_modules/lib/index.js"):
        (here / "node_modules" / name).parent.mkdir(parents=True, exist_ok=True)
        (here / "node_modules" / name).write_text(name)
    (here / "node_modules/own").symlink_to("../src", target_is_directory=True)
    (here / "node_modules/@scope/own").symlink_to("../../src", target_is_directory=True)
    (here / "node_modules/loop").symlink_to("loop")

    def tree() -> list[str]:
        return sorted(path.as_posix() for path in (here / "node_modules").rglob("*"))

    before = tree()
    argv = [sys.executable, "-c", """import os, shutil, sys
from pathlib import Path
modules = Path("node_modules")
found = [name for name in ("lib/index.js", "@scope/lib/index.js", ".prisma/client/index.js", ".cache", ".package-lock.json")
         if (modules / name).exists()]
for installed in ("lib@1", "node_modules/lib"):
    (modules / ".pnpm" / installed).unlink()
own = [(modules / name / "auth.py").exists() for name in ("own", "@scope/own")]
(modules / ".prisma/client/index.js").write_text("generated")
linked = (modules / "lib").is_symlink()
for entry in modules.iterdir():
    entry.unlink() if entry.is_symlink() or entry.is_file() else shutil.rmtree(entry)
print(len(found), linked, *own)
sys.exit(not all(own))"""]
    result = capture(runtime, here, SECTION, argv, "--before")
    assert (result["outcome"], result["stdout_tail"].strip()) == ("failed", "4 True False False")
    assert tree() == before and (here / "node_modules/.prisma/client/index.js").read_text() == ".prisma/client/index.js"


def test_a_check_that_runs_no_test_in_a_copy_is_told_so(tmp_path):
    """And not that something is missing there, or read somewhere else."""
    runtime = forge()
    here = checkout(pair_repo(runtime, tmp_path, recorded=True), "clone")
    set_up(runtime, here, "--section", SECTION)
    argv = [sys.executable, "-c", "print('collected 0 items\\n\\n=== no tests ran in 0.01s ===')"]
    for stage in ((), ("--stage", "baseline")):
        refused = capture(runtime, here, SECTION, argv, *stage, "--before", ok=False)
        assert refused["error"].startswith("The check ran no tests, so it shows nothing."), refused


def test_a_check_that_reads_its_source_somewhere_else_shows_nothing(tmp_path, monkeypatch):
    """As from an installed package: a pass in the copy says nothing of the source there."""
    runtime = forge()
    repo = pair_repo(runtime, tmp_path, recorded=True)
    installed = tmp_path / "installed"
    installed.mkdir()
    shutil.copy2(repo / "source.py", installed)
    here = checkout(repo, "clone")
    entry = set_up(runtime, here, "--section", SECTION)
    monkeypatch.setenv("PYTHONSAFEPATH", "1")
    argv = [sys.executable, "-c", f"import sys; sys.path[:] = [{str(installed)!r}, *sys.path]; import source; assert source.value"]
    refused = capture(runtime, here, SECTION, argv, "--stage", "baseline", "--before", ok=False)
    assert "they read them somewhere else" in refused["error"]
    follow(runtime, entry["commands"]["verify_baseline"])


@pytest.mark.parametrize("shared", [True, False])
@pytest.mark.parametrize("since", ["as it was recorded", "polished"])
def test_source_goes_back_to_right_before_its_section(tmp_path, since, shared):
    """What earlier sections built stays, so that only the change of this one can make its check fail. A file that both
    changed says too little by its first change."""
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION)
    (repo / "src/test_more.py").write_text("more = 1\n")
    commit(repo, "a test beside the source")
    capture(runtime, repo, SECOND, check(SOURCES[SECOND]), ok=False)
    write(repo, SECOND)
    both = [SOURCES[SECTION], "src"] if shared else []
    for name in both[:1]:
        (repo / name).write_text("# both\n")
    capture(runtime, repo, SECOND, check(SOURCES[SECOND]))
    submit(runtime, repo, SECOND, *(word for name in both for word in ("--file", name)))
    if since == "polished":
        (repo / SOURCES[SECOND]).write_text("# polished since\n")
    commit(repo, "build the second")
    here = checkout(repo, "clone")
    prove(runtime, here, SECTION)
    entry = to_prove(runtime, here, SECOND)
    assert follow(runtime, entry["commands"]["verify_before"])["before"] == {
        "commit": git(repo, "rev-parse", "HEAD^"), "changed": [*both[:1], SOURCES[SECOND]]}


def test_work_in_no_commit_yet_is_proven_in_a_copy_of_the_folder(tmp_path):
    runtime = forge()
    repo = shared_repo(tmp_path)
    add(repo, "start")
    commit(repo, "a file to change")
    set_up(runtime, repo)
    built(runtime, repo, SECTION, "one")
    built(runtime, repo, SECOND, "two")
    here = tmp_path / "copy"
    shutil.copytree(repo, here, symlinks=True)
    for section in (SECTION, SECOND):
        result = follow(runtime, to_prove(runtime, here, section)["commands"]["verify_before"])
        assert (result["outcome"], result["before"]["commit"]) == ("failed", git(repo, "rev-parse", "HEAD"))
        assert "undone" not in result, "its record tells what it changed"
        follow(runtime, call(runtime, here, "next-section")["commands"]["verify_section"])
        submit(runtime, here, section)


def commit_signed(repo: Path, message: str) -> None:
    """A commit with what looks like a signature."""
    commit(repo, message)
    signed = git(repo, "cat-file", "commit", "HEAD").replace(
        "\n\n", "\ngpgsig -----BEGIN PGP SIGNATURE-----\n \n -----END PGP SIGNATURE-----\n\n", 1)
    made = subprocess.run(["git", "hash-object", "-t", "commit", "-w", "--stdin"], cwd=repo, input=f"{signed}\n".encode(),
                          capture_output=True, check=True)
    git(repo, "update-ref", "HEAD", made.stdout.decode().strip())


def test_signatures_and_a_sparse_checkout_do_not_matter(tmp_path):
    runtime = forge()
    repo = shared_repo(tmp_path)
    add(repo, "start")
    add(repo, "guide", to="docs/guide.md")
    commit(repo, "a file to change")
    set_up(runtime, repo)
    built(runtime, repo, SECTION, "one")
    commit_signed(repo, "the first")
    add(repo, "two")
    commit_signed(repo, "the second, not recorded yet")
    git(repo, "config", "gpg.program", "git")
    git(repo, "config", "log.showSignature", "true")
    assert len(git(repo, "log", "-1", "--format=%H").splitlines()) > 1, "the setting shows here"
    git(repo, "sparse-checkout", "set", "src", "project")
    add(repo, "new", to="docs/new.md")
    result = capture(runtime, repo, SECOND, says("one", "two"), "--before")
    assert result["before"] == {"commit": git(repo, "rev-parse", "HEAD^"), "changed": [SOURCES[SECTION]]}
    assert [line.partition(" ")[2] for line in result["undone"]] == ["the second, not recorded yet"]


@pytest.mark.parametrize("ok", [True, False])
def test_a_copy_that_a_check_installed_is_named(tmp_path, monkeypatch, ok):
    """An active environment then leads to a folder that is gone. One that uv is to make stays in the copy."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION)
    set_up(runtime, repo)
    write(repo, SECTION)
    environment = tmp_path / "environment"
    for name in ("VIRTUAL_ENV", "UV_PROJECT_ENVIRONMENT"):
        monkeypatch.setenv(name, str(environment))
    argv = [sys.executable, "-c", """import os, pathlib, sys
place = pathlib.Path(os.environ["VIRTUAL_ENV"], "lib/python3/site-packages/demo-1.dist-info")
place.mkdir(parents=True, exist_ok=True)
(place / "direct_url.json").write_text(pathlib.Path.cwd().as_uri())
sys.exit("UV_PROJECT_ENVIRONMENT" in os.environ or not os.path.exists(sys.argv[1]))""", SOURCES[SECTION] if ok else "missing"]
    warning, = capture(runtime, repo, SECTION, argv, "--before", ok=ok)["warnings"]
    assert f"installed a copy, which is gone now, into {environment}" in warning


@pytest.mark.skipif(sys.platform == "win32", reason="needs links, which Windows gives only to some users")
def test_links_and_folders_go_back_and_come_along(tmp_path):
    """A link that Git ignores comes into a copy, and what is a folder or a link to one now was something else before."""
    runtime = forge()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "set.csv").write_text("1\n")
    repo = unit_repo(tmp_path, SECTION)
    own(repo, SECTION, "bin/tool/main", "src/current")
    for name in ("bin/tool", "src/one/value", "src/two/value"):
        add(repo, name, to=name)
    (repo / "src/current").symlink_to("one", target_is_directory=True)
    (repo / "config").symlink_to("../outside")
    (repo / ".gitignore").write_text("data\nloop\n")
    commit(repo, "a tool and a link")
    set_up(runtime, repo)
    for name, leads in (("data", outside), ("loop", "loop")):
        (repo / name).symlink_to(leads)
    (repo / "bin/tool").unlink()
    add(repo, "bin/tool", to="bin/tool/main")
    (repo / "src/current").unlink()
    (repo / "src/current").symlink_to("two", target_is_directory=True)
    argv = [sys.executable, "-c", """import os, sys
print(os.path.isdir("bin/tool"), os.readlink("src/current"), os.path.exists("data/set.csv"), os.path.exists("config/set.csv"))
sys.exit(os.readlink("src/current") != "two")"""]
    result = capture(runtime, repo, SECTION, argv, "--before")
    assert result["stdout_tail"].split() == ["False", "one", "True", "True"]
    assert result["before"]["changed"] == ["bin/tool", "bin/tool/main", "src/current"]


def test_code_written_anew_under_another_name_is_no_failure_before(tmp_path):
    """Nothing tells where it was, but on the whole source of then the check passes."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION)
    add(repo, *["ready = 1"] * 40, to="src/older.py")
    commit(repo, "the source to replace")
    set_up(runtime, repo)
    (repo / "src/older.py").unlink()
    add(repo, *["ready = True  # written anew"] * 9)
    assert capture(runtime, repo, SECTION, says("ready"), "--before")["outcome"] == "passed"


def test_only_the_change_of_a_section_goes_back(tmp_path):
    """What an earlier section removed stays removed, and a file that moved since is in one place."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    (repo / "old.py").write_text("old = 1\n")
    commit(repo, "to remove")
    set_up(runtime, repo)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(repo, SECTION)
    git(repo, "rm", "-q", "old.py")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION)
    commit(repo, "build the first")
    gone = [sys.executable, "-c", "import os, sys; sys.exit(os.path.exists('old.py'))"]
    assert "changed nothing yet" in capture(runtime, repo, SECOND, gone, "--before", ok=False)["error"]
    (repo / SOURCES[SECOND]).write_text("value = 1\n" * 9)
    commit(repo, "the source to polish")
    one = [sys.executable, "-c", "import glob, sys; sys.exit(sum('value' in open(name).read() for name in glob.glob('src/*.py')) != 1)"]
    capture(runtime, repo, SECOND, one)
    (repo / SOURCES[SECOND]).write_text("value = 1\n" * 9 + "polished = 1\n")
    (repo / "notes.txt").write_text("polished\n")
    capture(runtime, repo, SECOND, one)
    submit(runtime, repo, SECOND, "--file", "notes.txt", "--red-waiver", "refactor", "Only polishes")
    commit(repo, "build the second")
    git(repo, "mv", SOURCES[SECOND], "src/moved.py")
    commit(repo, "move it, in no section")
    here = checkout(repo, "clone")
    prove(runtime, here, SECTION)
    result = follow(runtime, to_prove(runtime, here, SECOND)["commands"]["verify_before"])
    assert (result["outcome"], result["before"]["commit"]) == ("passed", git(repo, "rev-parse", "HEAD~2"))


@pytest.mark.parametrize("since", ["built on it", "needed by its check"])
def test_a_check_that_passed_before_is_tried_on_either_source(tmp_path, since):
    """What was built on a change since breaks without it, so all goes back with it. What a check needs since is there only
    where the change goes back alone."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND, section_1="\n" + declared_pair())
    (repo / "helper.py").write_text("ready = True\n")
    (repo / "callers.py").write_text("import helper, source\nassert source.value and helper.ready\n")
    for name in (".env", "test_helper.py"):
        (repo / name).write_text("before = 1\n")
    commit(repo, "callers")
    set_up(runtime, repo)
    capture(runtime, repo, SECTION, PRESERVED, "--stage", "baseline")
    capture(runtime, repo, SECTION, PRESERVED)
    (repo / "source.py").write_text("value = 2\n")
    capture(runtime, repo, SECTION, PRESERVED, "--stage", "candidate")
    capture(runtime, repo, SECTION, PRESERVED)
    submit(runtime, repo, SECTION, "--file", "source.py", "--red-waiver", "refactor", "Keeps what callers see")
    commit(repo, "build the first")
    build(runtime, repo, SECOND)
    if since == "built on it":
        (repo / "helper.py").write_text("import source\nready = source.value == 2\n")
    else:
        (repo / "helper.py").write_text("from settings import ready\n")
        (repo / "settings.py").write_text("ready = True\n")
        (repo / "callers.py").write_text("import helper, settings, source\nassert source.value and helper.ready\n")
    for name in (".env", "test_helper.py"):
        (repo / name).write_text("since = 1\n")
    commit(repo, "more, in no section")
    here = checkout(repo, "clone")
    entry = to_prove(runtime, here, SECTION)
    follow(runtime, entry["commands"]["verify_baseline"])
    result = follow(runtime, entry["commands"]["verify_before"])
    assert result["outcome"] == "passed" and not {".env", "test_helper.py"} & set(result["before"]["changed"])
    installed = tmp_path / "installed"
    installed.mkdir()
    shutil.copy2(repo / "source.py", installed)
    argv = [sys.executable, "-B", "-c", f"import sys; sys.path.insert(0, {str(installed)!r}); import source, helper; assert source.value"]
    if since == "built on it":
        refused = capture(runtime, here, SECTION, argv, "--before", ok=False)
        assert "in a copy it reads them somewhere else" in refused["error"], "whatever else went back"


@pytest.mark.parametrize("removed", [True, False])
def test_a_failure_before_is_found_where_a_later_section_took_the_code(tmp_path, removed):
    """The check passes with the section's own file as it was, since its code is in another one now. The whole source then
    has to go back, which a submodule removed since prevents."""
    runtime, local = forge(), ("-c", "protocol.file.allow=always")
    library = new_repository(tmp_path / "library")
    commit(library)
    repo = unit_repo(tmp_path, SECTION, SECOND)
    git(repo, *local, "submodule", "add", "-q", str(library), "vendor")
    commit(repo, "a library")
    set_up(runtime, repo)
    argv = [sys.executable, "-c", "import glob, sys; sys.exit(not any('sign_in' in open(name).read() for name in glob.glob('src/*.py')))"]
    capture(runtime, repo, SECTION, argv, ok=False)
    write(repo, SECTION)
    (repo / SOURCES[SECTION]).write_text("def sign_in(): pass\n")
    capture(runtime, repo, SECTION, argv)
    submit(runtime, repo, SECTION)
    commit(repo, "build the first")
    build(runtime, repo, SECOND)
    (repo / SOURCES[SECTION]).write_text("# it is in the session now\n")
    (repo / SOURCES[SECOND]).write_text("def sign_in(): pass\n")
    if removed:
        git(repo, "rm", "-q", "vendor")
    commit(repo, "build the second")
    here = checkout(repo, "clone")
    git(here, *local, "submodule", "update", "--init", "-q")
    result = follow(runtime, to_prove(runtime, here, SECTION)["commands"]["verify_before"], ok=not removed)
    if removed:
        assert f"gives no failure of its own without {SECTION}'s change" in result["error"]
    else:
        assert result["before"] == {"commit": git(repo, "rev-parse", "HEAD~2"), "changed": [SOURCES[SECTION], SOURCES[SECOND]]}


@pytest.mark.parametrize("ways", ["in one file", "in files of their own"])
def test_a_check_of_what_a_later_section_built_shows_nothing_of_an_earlier_one(tmp_path, ways):
    """It fails without the earlier change too, as the later one goes back with it. With the earlier change alone it has to
    pass, unless it is the check that the section was recorded with, which failed before that change once."""
    runtime = forge()
    repo = shared_repo(tmp_path)
    source = SOURCES[SECTION] if ways == "in one file" else SOURCES[SECOND]
    set_up(runtime, repo)
    says = {name: [sys.executable, "-c", f"""import glob, os, sys
if "nicodeen-before-" in os.getcwd() and len(os.listdir("../..")) > 1:
    sys.exit("more than one copy")
sys.exit({name!r} not in "".join(open(source).read() for source in glob.glob("src/*.py")))"""]
            for name in ("sign_in", "sign_out", "sign")}
    capture(runtime, repo, SECTION, says["sign_in"], ok=False)
    (repo / "src").mkdir()
    (repo / SOURCES[SECTION]).write_text("def sign_in(): pass\n")
    capture(runtime, repo, SECTION, says["sign_in"])
    submit(runtime, repo, SECTION)
    commit(repo, "build the first")
    capture(runtime, repo, SECOND, says["sign_out"], ok=False)
    (repo / SOURCES[SECTION]).write_text("def sign_in(): pass\n" + ("def sign_out(): pass\n" if source == SOURCES[SECTION] else ""))
    if source != SOURCES[SECTION]:
        (repo / source).write_text("def sign_out(): pass\n")
    capture(runtime, repo, SECOND, says["sign_out"])
    submit(runtime, repo, SECOND, "--file", source)
    if ways == "in one file":
        refused = capture(runtime, repo, SECTION, says["sign_out"], "--before", ok=False)["error"]
        assert f"fails with {SECTION}'s change alone too" in refused, "nor before the later one is committed"
    commit(repo, "build the second")
    here = checkout(repo, "clone")
    before = to_prove(runtime, here, SECTION)["commands"]["verify_before"]
    refused = capture(runtime, here, SECTION, says["sign_out"], "--before", ok=False)["error"]
    assert f"fails with {SECTION}'s change alone too, on the source of {git(repo, 'rev-parse', 'HEAD^')[:12]}" in refused
    assert capture(runtime, here, SECTION, says["sign"], "--before")["before"]["changed"][0] == SOURCES[SECTION]
    follow(runtime, before)


def test_a_failure_for_want_of_other_work_is_not_taken_for_one_before(tmp_path):
    """Until a record tells that a section's check failed before its change, only that change goes back."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION)
    set_up(runtime, repo)
    write(repo, SECTION)
    commit(repo, "a change that the check does not notice")
    (repo / "other.py").write_text("other = 1\n")
    commit(repo, "what it does notice")
    assert capture(runtime, repo, SECTION, check("other.py"), "--before")["outcome"] == "passed"
    capture(runtime, repo, SECTION, check("other.py"))
    assert submit(runtime, repo, SECTION, ok=False)["error_code"] == "missing-red-run"


def test_a_moved_file_goes_back_to_its_old_place(tmp_path):
    """Else the check of a refactor would fail on the source before it."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION)
    (repo / "src").mkdir()
    (repo / "src/old.py").write_text("value = 1\n" * 60)
    commit(repo, "the source to move")
    set_up(runtime, repo)
    argv = [sys.executable, "-c", "import glob, sys; sys.exit(not any('value' in open(name).read() for name in glob.glob('src/*.py')))"]
    (repo / "src/old.py").rename(repo / SOURCES[SECTION])  # Git sees that one is gone, not where it went.
    result = capture(runtime, repo, SECTION, argv, "--before")
    assert (result["outcome"], result["before"]["changed"]) == ("passed", [SOURCES[SECTION], "src/old.py"])
    git(repo, "add", "-A")
    capture(runtime, repo, SECTION, argv)
    submit(runtime, repo, SECTION, "--red-waiver", "refactor", "Only moves the file")
    commit(repo, "move it")
    here = checkout(repo, "clone")
    result = follow(runtime, to_prove(runtime, here, SECTION)["commands"]["verify_before"])
    assert (result["outcome"], result["before"]["changed"]) == ("passed", [SOURCES[SECTION], "src/old.py"])
    (repo / "src/new.py").write_text("newer = 1\n" * 60)
    commit(repo, "more to move")
    (repo / "src/new.py").replace(repo / SOURCES[SECTION])  # Over another file, and without telling Git.
    result = capture(runtime, repo, SECTION, [*argv[:2], argv[2].replace("value", "newer")], "--before", "HEAD")
    assert (result["outcome"], result["before"]["changed"]) == ("passed", [SOURCES[SECTION], "src/new.py"])


@pytest.mark.parametrize("kept", [True, False])
def test_a_submodule_does_not_go_back(tmp_path, kept):
    """A copy cannot hold another commit of it: one that moved on stays as it is, and a removed one is left to the agent."""
    runtime, local = forge(), ("-c", "protocol.file.allow=always")
    library = new_repository(tmp_path / "library")
    commit(library)
    repo = unit_repo(tmp_path, SECTION)
    git(repo, *local, "submodule", "add", "-q", str(library), "vendor")
    commit(repo, "a library")
    set_up(runtime, repo)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(repo, SECTION)
    if kept:
        commit(library, "a newer library")
        git(repo / "vendor", *local, "pull", "-q")
    else:
        git(repo, "rm", "-q", "vendor")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION, "--file", "vendor")
    commit(repo, "build")
    here = checkout(repo, "clone")
    git(here, *local, "submodule", "update", "--init", "-q")
    result = follow(runtime, to_prove(runtime, here, SECTION)["commands"]["verify_before"], ok=kept)
    if kept:
        assert result["before"]["changed"] == [SOURCES[SECTION]]
    else:
        assert "A copy cannot hold the earlier source (Submodule left out of the base copy: vendor)" in result["error"]


@pytest.mark.skipif(sys.platform == "win32" or os.geteuid() == 0, reason="needs POSIX permissions that bind the caller")
def test_what_a_copy_cannot_hold_stops_no_other_check(tmp_path, monkeypatch):
    """As a folder where a database keeps its files, a large one, or the one that holds the copies. A check that needs one is told."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION)
    (repo / ".gitignore").write_text("data/\nlarge/\nlarge.bin\nscratch/\nsecret.key\n.venv/\n")
    (repo / ".env").write_text("KEY=1\n")
    commit(repo, "ignore local files")
    set_up(runtime, repo)
    build(runtime, repo, SECTION)
    commit(repo, "build")
    here = checkout(repo, "clone")
    before = to_prove(runtime, here, SECTION)["commands"]["verify_before"]
    for name, size in (("large", 2 << 20), ("scratch", 1)):
        (here / name).mkdir()
        (here / name / "file").write_bytes(b" " * size)
    shutil.copy2(here / "large/file", here / "large.bin")
    (here / ".env").unlink()
    (here / "secret.key").touch(mode=0)
    (here / "data").mkdir(mode=0)
    monkeypatch.setattr(runtime.project_copy, "IGNORED_COPY_BYTES", 1 << 20)
    monkeypatch.setattr(tempfile, "tempdir", str(here / "scratch"))
    try:
        assert follow(runtime, before)["before"]["changed"] == [SOURCES[SECTION]], "local settings are not the section's"
        refused = capture(runtime, here, SECTION, check(SOURCES[SECTION], "scratch/file"), "--before", ok=False)
    finally:
        (here / "data").chmod(0o700)
    assert re.search(r"cannot be read: large\.bin, secret\.key: .*, data/, large/, scratch/\. If the check needs one", refused["error"])
    monkeypatch.undo()
    (here / ".venv").mkdir()
    argv = [sys.executable, "-c", "import os, sys; sys.exit(0 if os.path.isdir('.venv') else 127)"]
    assert "A copy holds no .git, cache or virtual environment" in capture(runtime, here, SECTION, argv, "--before", ok=False)["error"]
    assert [path.name for path in (here / "scratch").iterdir()] == ["file"]


@pytest.mark.parametrize("recorded", [True, False])
def test_a_squashed_history_still_shows_the_source_before(tmp_path, recorded):
    """The commit the plan started from is gone, so the files as recorded, or the plan's own records, tell. A section without a
    record is found too."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    write(repo, SECTION)
    commit(repo, "the source is older than the plan")
    start = git(repo, "rev-parse", "HEAD")
    set_up(runtime, repo)
    argv = [sys.executable, "-c", f"import sys; sys.exit('sign_in' not in open('{SOURCES[SECTION]}').read())"]
    capture(runtime, repo, SECTION, argv, ok=False)
    (repo / SOURCES[SECTION]).write_text("sign_in = 1\n")
    capture(runtime, repo, SECTION, argv)
    submit(runtime, repo, SECTION)
    forget_start(repo)
    write(repo, SECOND)
    commit(repo, "squash")
    assert capture(runtime, repo, SECOND, check(SOURCES[SECOND]), "--before")["before"]["commit"] == start
    capture(runtime, repo, SECOND, check(SOURCES[SECOND]))
    submit(runtime, repo, SECOND)
    if not recorded:
        (repo / SOURCES[SECTION]).write_text("sign_in = 2\n")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--amend", "-m", "squash")
    entry = to_prove(runtime, checkout(repo, "clone"), SECTION)
    assert follow(runtime, entry["commands"]["verify_before"])["before"]["commit"] == start


def test_a_failure_for_want_of_a_dependency_shows_nothing(tmp_path):
    """As right after a checkout: neither here nor in a copy does it stand for the failure before the change."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    (repo / ".gitignore").write_text("vendor/\n")
    commit(repo, "ignore dependencies")
    set_up(runtime, repo)
    argv = check(SOURCES[SECTION], "vendor/lib")
    capture(runtime, repo, SECTION, argv, ok=False)
    write(repo, SECTION)
    (repo / "vendor").mkdir()
    (repo / "vendor/lib").write_text("lib\n")
    capture(runtime, repo, SECTION, argv)
    submit(runtime, repo, SECTION)
    (repo / SOURCES[SECTION]).write_text("# polished since it was recorded\n")
    build(runtime, repo, SECOND)
    commit(repo, "build")
    here = checkout(repo, "worktree")
    before = to_prove(runtime, here, SECTION)["commands"]["verify_before"]
    capture(runtime, here, SECTION, argv, ok=False)
    refused = follow(runtime, before, ok=False)
    assert "does not pass in a copy of this checkout as it is" in refused["error"] and refused["exit_code"] == 1
    assert "with --before" in call(runtime, here, "status")["next_action"]
    shutil.copytree(repo / "vendor", here / "vendor")
    capture(runtime, here, SECTION, argv)
    assert submit(runtime, here, SECTION, ok=False)["error_code"] == "missing-red-run"
    (here / SOURCES[SECTION]).write_text("# polished\n")
    assert "with --before" in call(runtime, here, "status")["next_action"], "nor once the source changed again"
    other = check("vendor/lib", SOURCES[SECTION])
    capture(runtime, here, SECTION, other, "--before")
    assert call(runtime, here, "next-section")["commands"]["verify_section"][-len(other):] == other
    capture(runtime, here, SECTION, other)
    submit(runtime, here, SECTION)


def test_a_check_that_passes_without_the_change_proves_nothing(tmp_path, monkeypatch):
    runtime = forge()
    repo = started(runtime, tmp_path, SECTION, SECOND)
    here = checkout(repo, "clone")
    to_prove(runtime, here, SECTION)
    refused = capture(runtime, here, SECTION, check("source.py"), "--before", ok=False)
    assert f"gives no failure of its own without {SECTION}'s change" in refused["error"] and refused["outcome"] == "passed"
    assert "nowhere names no commit here" in capture(runtime, here, SECTION, check(SOURCES[SECTION]), "--before", "nowhere",
                                                     ok=False)["error"]
    assert "goes with no option" in capture(runtime, here, SECTION, PRESERVED, "--stage", "candidate", "--before", ok=False)["error"]
    monkeypatch.setenv("EDITED", str(here / "source.py")[::-1])  # A path that nothing leads into the copy.
    edits = [sys.executable, "-c", f"import os, sys; open(os.environ['EDITED'][::-1], 'a').write('#'); "
             f"sys.exit(not os.path.isfile('{SOURCES[SECTION]}'))"]
    assert "changed while the check ran" in capture(runtime, here, SECTION, edits, "--before", ok=False)["error"]
    assert "with --before" in call(runtime, here, "status")["next_action"]
