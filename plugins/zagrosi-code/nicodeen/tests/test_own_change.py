"""Which change in Git's history is a section's own, and which belongs to another section or to nobody."""

from __future__ import annotations

from pathlib import Path
import shutil
import sys

import pytest

from attestation_support import commit, forge, git
from carried_support import (RECORDS, SECOND, SOURCES, add, build, built, call, capture, check, checkout, follow,
                             forget_start, make_independent, own, record, says, set_up, shared_repo, submit, to_prove,
                             unit_repo, write)
from test_compact_plan import SECTION


@pytest.mark.parametrize("committed", [True, False])
def test_of_the_work_of_two_sections_a_begun_one_changed_what_the_other_did_not_record(tmp_path, committed):
    runtime = forge()
    repo = shared_repo(tmp_path, "src/api.py")
    add(repo, "start", to="src/api.py")
    commit(repo, "a file to change")
    set_up(runtime, repo)
    built(runtime, repo, SECTION, "one")
    start = git(repo, "rev-parse", "HEAD")
    add(repo, "two", to="src/api.py")
    if committed:
        commit(repo, "the first, and the second as far as it is")
    assert capture(runtime, repo, SECOND, says("one", "two"), "--before")["before"] == {"commit": start, "changed": ["src/api.py"]}
    refused = capture(runtime, repo, SECOND, says("one"), "--before", ok=False)["error"]
    assert f"passes without any source in the files {SECOND} changed, so it tests other code" in refused


def keep_records_out(repo: Path) -> None:
    """The plan's records are in no commit."""
    (repo / ".git/info/exclude").write_text(f"{RECORDS}/\n")


def test_a_change_committed_before_its_failing_run_is_found(tmp_path):
    runtime = forge()
    repo = shared_repo(tmp_path)
    set_up(runtime, repo)
    build(runtime, repo, SECTION)
    (repo / SOURCES[SECTION]).write_text("# formatted since it was recorded\n")
    commit(repo, "build the first")
    (repo / SOURCES[SECTION]).write_text("def sign_in(): pass\n")
    commit(repo, "build the second")
    (repo / SOURCES[SECTION]).write_text("def sign_in(): return\n")
    assert "somewhere else" in capture(runtime, repo, SECOND, check("source.py"), "--before", ok=False)["error"]
    argv = [sys.executable, "-c", f"import sys; sys.exit('def' not in open('{SOURCES[SECTION]}').read())"]
    result = capture(runtime, repo, SECOND, argv, "--before")
    assert (result["outcome"], result["undone"]) == ("passed", ["not committed yet"]), "the last edit alone breaks nothing"
    assert "name an older commit with --before <commit>" in result["next_action"]
    result = capture(runtime, repo, SECOND, argv, "--before", "HEAD^")
    assert result["before"] == {"commit": git(repo, "rev-parse", "HEAD^"), "changed": [SOURCES[SECTION]]}
    assert result["undone"] == [git(repo, "log", "-1", "--format=%h %s"), "not committed yet"] and "next_action" not in result
    assert capture(runtime, repo, SECOND, says("return"), "--before", "HEAD^")["outcome"] == "failed", "the change goes on uncommitted"
    capture(runtime, repo, SECOND, argv)
    submit(runtime, repo, SECOND, "--file", SOURCES[SECTION])


@pytest.mark.parametrize("records", ["with the code", "of independent sections", "before the code", "at the end", "in one commit", "never"])
def test_what_an_earlier_section_built_never_goes_back(tmp_path, records):
    """Else a check would fail for want of that and stand for a section that changed nothing."""
    runtime = forge()
    repo = shared_repo(tmp_path, waits=records != "of independent sections")
    if records == "never":
        keep_records_out(repo)
    start = git(repo, "rev-parse", "HEAD")
    set_up(runtime, repo)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), ok=False)
    write(repo, SECTION)
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION, "--file", "src")
    if records == "before the code":
        git(repo, "add", "project")
        git(repo, "commit", "-q", "-m", "the plan alone")
    if records != "in one commit":
        git(repo, "add", *(["src"] if records == "at the end" else ["-A"]))
        git(repo, "commit", "-q", "-m", "build the first")
    first = git(repo, "rev-parse", "HEAD")
    refused = capture(runtime, repo, SECOND, check(SOURCES[SECTION]), "--before", ok=False)
    assert "changed nothing yet" in refused["error"]
    refused = capture(runtime, repo, SECOND, check(SOURCES[SECTION]), "--before", start, ok=False)
    assert f"What {SECTION} built in the files of {SECOND} came after {start}" in refused["error"]
    argv = [sys.executable, "-c", f"import sys; sys.exit('def' not in open('{SOURCES[SECTION]}').read())"]
    capture(runtime, repo, SECOND, argv, ok=False)
    (repo / SOURCES[SECTION]).write_text("def sign_in(): pass\n")
    capture(runtime, repo, SECOND, argv)
    submit(runtime, repo, SECOND, "--file", "src")
    if records in ("in one commit", "at the end"):
        (repo / SOURCES[SECTION]).write_text("def sign_in(): return  # polished\n")
    commit(repo, "build the second")
    here = checkout(repo, "clone")
    if records == "never":
        shutil.copytree(repo / RECORDS, here / RECORDS)
    follow(runtime, to_prove(runtime, here, SECTION)["commands"]["verify_before"])
    capture(runtime, here, SECTION, check(SOURCES[SECTION]))
    submit(runtime, here, SECTION)
    commit(here, "prove the first, whose file is as the second left it")
    before = follow(runtime, call(runtime, here, "next-section")["commands"]["verify_before"])["before"]
    assert before == {"commit": first, "changed": [SOURCES[SECTION]]}
    assert capture(runtime, here, SECOND, argv, "--before", start)["before"]["commit"] == start, "as asked for"


@pytest.mark.parametrize("history", ["after another's edit", "in two commits", "formatted, its record apart", "formatted, its record in no commit",
                                     "recorded by its folder", "recorded by its folder alone, before the code", "in two parts, one not committed"])
@pytest.mark.parametrize("waits", [True, False])
def test_work_of_another_section_is_never_taken_for_its_own(tmp_path, history, waits):
    """The second section changed nothing yet, whatever became of the first one's work in their file."""
    runtime = forge()
    repo = shared_repo(tmp_path, waits=waits)
    add(repo, "start")
    commit(repo, "a file to change")
    if history == "formatted, its record in no commit":
        keep_records_out(repo)
    set_up(runtime, repo)
    if history == "after another's edit":
        add(repo, "edited")
        commit(repo, "an edit of someone else")
    if history in ("in two commits", "in two parts, one not committed"):
        add(repo, "part")
        commit(repo, "a part of the first")
    if history == "recorded by its folder alone, before the code":
        own(repo, SECTION, "src")
        commit(repo, "the first owns a folder")
        capture(runtime, repo, SECTION, says("one"), ok=False)
        add(repo, "one")
        capture(runtime, repo, SECTION, says("one"))
        record(runtime, repo, SECTION, "--file", "src")
        git(repo, "add", "project")
        git(repo, "commit", "-q", "-m", "the records")
    else:
        built(runtime, repo, SECTION, "one", *(("--file", "src") if history == "recorded by its folder" else ()))
    if history.startswith("formatted"):
        add(repo, "formatted")
        git(repo, "add", "src")
        git(repo, "commit", "-q", "-m", "as a commit hook left it")
    if history not in ("formatted, its record in no commit", "in two parts, one not committed"):
        commit(repo, "the first with its record")
    refused = capture(runtime, repo, SECOND, says("one"), "--before", ok=False)["error"]
    if not waits and history in ("after another's edit", "in two commits", "in two parts, one not committed"):
        # What came first may be the change of the second.
        assert f"The check fails with {SECOND}'s change alone too" in refused
        return
    assert "changed nothing yet" in refused
    if history == "in two commits":
        refused = capture(runtime, repo, SECOND, says("one"), "--before", "HEAD~2", ok=False)["error"]
        assert f"What {SECTION} built in the files of {SECOND} came after HEAD~2" in refused


@pytest.mark.parametrize("history", ["recorded with later work", "proven here first", "proven here first, in no commit", "committed together"])
def test_a_begun_change_is_found_beside_recorded_work(tmp_path, history):
    runtime = forge()
    repo = shared_repo(tmp_path)
    add(repo, "start")
    commit(repo, "a file to change")
    if history == "proven here first, in no commit":
        keep_records_out(repo)
    set_up(runtime, repo)
    capture(runtime, repo, SECTION, says("one"), ok=False)
    add(repo, "one")
    if history == "recorded with later work":
        commit(repo, "the first")
    capture(runtime, repo, SECTION, says("one"))
    submit(runtime, repo, SECTION)
    if history.startswith("proven here first"):
        commit(repo, "the first with its record")
    add(repo, "two")
    commit(repo, "the second, not recorded yet")
    here = checkout(repo, "clone")
    if history == "proven here first, in no commit":
        shutil.copytree(repo / RECORDS, here / RECORDS)
    if history.startswith("proven here first"):
        set_up(runtime, here)
        capture(runtime, here, SECTION, says("one"), "--before")
        capture(runtime, here, SECTION, says("one"))
        submit(runtime, here, SECTION)
    if history == "proven here first":
        commit(here, "a second record, of the file as it is now")
    # No one but the agent can tell them apart there.
    named = ("HEAD^",) if history in ("committed together", "proven here first, in no commit") else ()
    if named:
        assert "changed nothing yet" in capture(runtime, here, SECOND, says("one", "two"), "--before", ok=False)["error"]
    result = capture(runtime, here, SECOND, says("one", "two"), "--before", *named)
    assert (result["outcome"], result["before"]["commit"]) == ("failed", git(repo, "rev-parse", "HEAD^"))
    assert result["undone"] == [git(repo, "log", "-1", "--format=%h %s")]


@pytest.mark.parametrize("recorded", ["other files, proven in a copy", "their folder", "the file as it was"])
def test_a_section_that_changed_none_of_the_files_does_not_matter(tmp_path, recorded):
    """Even where nothing in Git tells when it was done."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    keep_records_out(repo)
    own(repo, SECTION, *{"their folder": ["src"], "the file as it was": [SOURCES[SECTION], SOURCES[SECOND]]}.get(recorded, [SOURCES[SECTION]]))
    add(repo, "start", to=SOURCES[SECOND])
    commit(repo, "a file to change")
    set_up(runtime, repo)
    if recorded == "other files, proven in a copy":
        add(repo, "one")
        commit(repo, "the first")
        capture(runtime, repo, SECTION, says("one"), "--before")
        capture(runtime, repo, SECTION, says("one"))
        submit(runtime, repo, SECTION)
    else:
        built(runtime, repo, SECTION, "one")
        commit(repo, "the first")
    add(repo, "two", to=SOURCES[SECOND])
    commit(repo, "the second, not recorded yet")
    before = capture(runtime, repo, SECOND, says("one", "two"), "--before")["before"]
    assert before == {"commit": git(repo, "rev-parse", "HEAD^"), "changed": [SOURCES[SECOND]]}


def test_a_record_made_again_after_later_work_does_not_hide_that(tmp_path, monkeypatch):
    """The history holds only that record of the first section, with its files as the second left them. Records are dated to
    the second, here to the same one."""
    runtime = forge()
    monkeypatch.setattr(runtime.storage, "now_iso", lambda: "2026-01-01T00:00:00+00:00")
    repo = shared_repo(tmp_path, "notes.txt")
    add(repo, "start", to="notes.txt")
    commit(repo, "a file to change")
    set_up(runtime, repo)
    capture(runtime, repo, SECTION, says("one"), ok=False)
    add(repo, "one")
    add(repo, "one", to="notes.txt")
    capture(runtime, repo, SECTION, says("one"))
    submit(runtime, repo, SECTION, "--file", "notes.txt")
    git(repo, "add", "src", "notes.txt")
    git(repo, "commit", "-q", "-m", "the first")
    capture(runtime, repo, SECOND, says("two"), ok=False)
    add(repo, "two")
    git(repo, "add", "src")
    git(repo, "commit", "-q", "-m", "the second")
    add(repo, "two", to="notes.txt")
    capture(runtime, repo, SECOND, says("two"))
    submit(runtime, repo, SECOND, "--file", "notes.txt")
    capture(runtime, repo, SECTION, says("one"))
    submit(runtime, repo, SECTION, "--file", "notes.txt")
    commit(repo, "its notes, and the records")
    result = capture(runtime, checkout(repo, "clone"), SECOND, says("two"), "--before")
    assert (result["outcome"], result["before"]["commit"]) == ("failed", git(repo, "rev-parse", "HEAD~2"))


@pytest.mark.parametrize("notes", ["new", "older"])
def test_an_edit_still_open_does_not_hide_a_committed_change(tmp_path, notes):
    runtime = forge()
    repo = shared_repo(tmp_path, "notes.txt")
    if notes == "older":
        add(repo, "start", to="notes.txt")
        commit(repo, "a file to change")
    set_up(runtime, repo)
    built(runtime, repo, SECTION, "one")
    commit(repo, "the first")
    add(repo, "two")
    commit(repo, "the second, not recorded yet")
    (repo / "notes.txt").write_text("an open edit\n")
    result = capture(runtime, repo, SECOND, says("one", "two"), "--before")
    assert result["before"] == {"commit": git(repo, "rev-parse", "HEAD^"), "changed": ["notes.txt", SOURCES[SECTION]]}


@pytest.mark.parametrize("history", ["over two commits", "formatted after another's edit", "over two commits after another's edit",
                                     "its test extended since", "changed since by a hook"])
def test_a_refactor_is_proven_wherever_its_change_is(tmp_path, history):
    runtime = forge()
    repo = shared_repo(tmp_path)
    add(repo, "start")
    (repo / "test_start.py").write_text("start\n")
    commit(repo, "a file to change")
    if history == "changed since by a hook":
        keep_records_out(repo)
    set_up(runtime, repo)
    argv = [sys.executable, "-B", "-c", "import sys; text = open('src/auth.py').read(); sys.exit(not all(line.strip() in text for line in open('test_start.py')))"]
    waiver = ("--red-waiver", "refactor", "Keeps what it does")
    if history.endswith("after another's edit"):
        add(repo, "edited")
        (repo / "test_start.py").write_text("start\nedited\n")
        commit(repo, "an edit of someone else")
    start = git(repo, "rev-parse", "HEAD")
    capture(runtime, repo, SECTION, argv)
    add(repo, "tidied")
    if history.startswith("over two commits"):
        commit(repo, "the code")
        (repo / "notes.txt").write_text("tidied\n")
    capture(runtime, repo, SECTION, argv)
    submit(runtime, repo, SECTION, "--file", "notes.txt", *waiver)
    if history == "formatted after another's edit":
        add(repo, "formatted")
    commit(repo, "the first with its record")
    if history == "its test extended since":
        built(runtime, repo, SECOND, "two")
        (repo / "test_start.py").write_text("start\ntwo\n")
        commit(repo, "the second, tested in the same file")
    if history == "changed since by a hook":
        built(runtime, repo, SECOND, "two")
        add(repo, "formatted")
        commit(repo, "the second, as no record has it")
    here = checkout(repo, "clone")
    if history == "changed since by a hook":
        shutil.copytree(repo / RECORDS, here / RECORDS)
    result = capture(runtime, here, SECTION, argv, "--before")
    assert (result["outcome"], result["before"]["commit"]) == ("passed", start)


def test_a_refactor_that_no_commit_holds_as_recorded_is_proven(tmp_path):
    """A commit hook formatted it, and no commit has its record."""
    runtime = forge()
    repo = shared_repo(tmp_path)
    keep_records_out(repo)
    set_up(runtime, repo)
    built(runtime, repo, SECTION, "one")
    commit(repo, "the first")
    capture(runtime, repo, SECOND, says("one"))
    add(repo, "tidied")
    capture(runtime, repo, SECOND, says("one"))
    submit(runtime, repo, SECOND, "--red-waiver", "refactor", "Keeps what it does")
    add(repo, "formatted")
    commit(repo, "the second")
    here = checkout(repo, "clone")
    shutil.copytree(repo / RECORDS, here / RECORDS)
    result = capture(runtime, here, SECOND, says("one"), "--before")
    assert (result["outcome"], result["before"]["commit"]) == ("passed", git(repo, "rev-parse", "HEAD^"))


@pytest.mark.parametrize("name", ["openapi/spec.yaml", "packages/test-utils/index.js", "e2e/data.py"])
@pytest.mark.parametrize("option", ["--file", "--test-file"])
def test_a_section_that_changed_only_what_looks_like_tests_is_proven(tmp_path, name, option):
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION)
    own(repo, SECTION, SOURCES[SECTION], name)
    commit(repo, "own it")
    set_up(runtime, repo)
    argv = says("one", folder=Path(name).parts[0])
    capture(runtime, repo, SECTION, argv, ok=False)
    add(repo, "one", to=name)
    capture(runtime, repo, SECTION, argv)
    record(runtime, repo, SECTION, option, name)
    commit(repo, "build")
    result = follow(runtime, to_prove(runtime, checkout(repo, "clone"), SECTION)["commands"]["verify_before"])
    assert (result["outcome"], result["before"]["changed"]) == ("failed", [name])


def test_a_test_named_as_source_stays_with_its_check(tmp_path):
    """The change extended it, so as it was before it would pass."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION)
    test = "tests/test_auth.py"
    add(repo, "start")
    add(repo, "start", to=test)
    commit(repo, "a file and its test")
    set_up(runtime, repo)
    argv = [sys.executable, "-B", "-c", f"import sys; sys.exit(open({SOURCES[SECTION]!r}).read() != open({test!r}).read())"]
    add(repo, "one", to=test)
    capture(runtime, repo, SECTION, argv, ok=False)
    add(repo, "one")
    capture(runtime, repo, SECTION, argv)
    submit(runtime, repo, SECTION, "--file", test)
    commit(repo, "build")
    result = follow(runtime, to_prove(runtime, checkout(repo, "clone"), SECTION)["commands"]["verify_before"])
    assert (result["outcome"], result["before"]["changed"]) == ("failed", [SOURCES[SECTION]])


def test_a_test_in_a_folder_of_tests_stays_with_its_check(tmp_path):
    """Its own name does not say so. Without it, the check would fail for want of itself."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION)
    own(repo, SECTION, SOURCES[SECTION], "e2e/login.py")
    commit(repo, "own it")
    set_up(runtime, repo)
    add(repo, "irrelevant")
    add(repo, "pass", to="e2e/login.py")
    assert capture(runtime, repo, SECTION, [sys.executable, "e2e/login.py"], "--before")["outcome"] == "passed"


def test_a_pass_right_before_the_change_is_the_answer(tmp_path):
    """What fails on an older source may be the work of someone else. The agent sees what went back and may name a commit."""
    runtime = forge()
    repo = shared_repo(tmp_path, waits=False)
    add(repo, "start")
    commit(repo, "a file to change")
    set_up(runtime, repo)
    add(repo, "part")
    commit(repo, "the second begins")
    built(runtime, repo, SECTION, "one")
    commit(repo, "the first")
    add(repo, "two")
    commit(repo, "the second goes on")
    result = capture(runtime, repo, SECOND, says("part"), "--before")
    assert (result["outcome"], [line.partition(" ")[2] for line in result["undone"]]) == ("passed", ["the second goes on"])
    result = capture(runtime, repo, SECOND, says("part"), "--before", "HEAD~3")
    assert (result["outcome"], len(result["undone"])) == ("failed", 3)


@pytest.mark.parametrize("lists", ["its own file", "the teammate's too"])
def test_a_teammates_change_is_captured_beside_a_section_recorded_here(tmp_path, lists):
    """Also where that one names a file of the change, which it did not touch."""
    runtime = forge()
    repo = unit_repo(tmp_path, SECTION, SECOND)
    make_independent(repo)
    commit(repo, "neither waits for the other")
    set_up(runtime, repo)
    write(repo, SECTION)
    commit(repo, "a teammate's change")
    capture(runtime, repo, SECOND, check(SOURCES[SECOND]), ok=False)
    write(repo, SECOND)
    capture(runtime, repo, SECOND, check(SOURCES[SECOND]))
    submit(runtime, repo, SECOND, *(("--file", SOURCES[SECTION]) if lists == "the teammate's too" else ()))
    commit(repo, "build the second")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]), "--before", "HEAD~2")
    capture(runtime, repo, SECTION, check(SOURCES[SECTION]))
    submit(runtime, repo, SECTION)


def test_a_begun_change_is_not_guessed_where_nothing_tells_the_start(tmp_path):
    runtime = forge()
    repo = shared_repo(tmp_path)
    keep_records_out(repo)
    set_up(runtime, repo)
    forget_start(repo)
    add(repo, "two")
    commit(repo, "the second, not recorded yet")
    assert "changed nothing yet" in capture(runtime, repo, SECOND, says("two"), "--before", ok=False)["error"]
    assert capture(runtime, repo, SECOND, says("two"), "--before", "HEAD^")["outcome"] == "failed"


@pytest.mark.parametrize("section", [SECTION, SECOND])
def test_a_shallow_clone_says_how_to_get_its_history(tmp_path, section):
    """Its one commit looks as if it had brought everything."""
    runtime = forge()
    repo = shared_repo(tmp_path)
    set_up(runtime, repo)
    built(runtime, repo, SECTION, "one")
    commit(repo, "the first")
    add(repo, "two")
    commit(repo, "the second, not recorded yet")
    here = tmp_path / "shallow"
    git(tmp_path, "clone", "-q", "-c", "core.autocrlf=false", "-c", "core.longpaths=true", "--depth", "1", repo.as_uri(), str(here))
    argv = says("one") if section == SECTION else says("one", "two")
    assert "run git fetch --unshallow" in capture(runtime, here, section, argv, "--before", ok=False)["error"]
    git(here, "fetch", "-q", "--unshallow")
    assert capture(runtime, here, section, argv, "--before")["outcome"] == "failed"
