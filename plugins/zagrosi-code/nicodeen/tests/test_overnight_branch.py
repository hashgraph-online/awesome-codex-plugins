"""The branch of a run: what sessions committed there by themselves, other projects of the checkout, and a user who goes elsewhere."""
from __future__ import annotations

from datetime import datetime, timedelta
import os
from pathlib import Path
import shlex
import shutil
import subprocess
import time

import pytest

from attestation_support import commit, git, run
from forge_test_helpers import declare_test_command
from test_answers import answer
from test_compact_plan import make_plan
from test_overnight_report import report, text
from test_overnight_run import AUTH, BILLING, REPORTS, Killed, Night, commit_later, killed_after, unowned, with_old_times
from test_overnight_tree import SECOND, helper, refuse, two_sections, write
from test_overnight_units import blocks
from test_project_ledger import CHECK, SECTION, capture, record, section_record
from test_questions import ask


@pytest.fixture
def night(tmp_path, monkeypatch):
    return Night(tmp_path, monkeypatch)


def second_project(night) -> Path:
    other = night.root / "second"
    shutil.copytree(night.project, other)
    commit(night.root, "A second project")
    return other


def refused(night, project: Path, branch: str = "night") -> str:
    """Why a start for this project does not even ask the user."""
    with pytest.raises(ValueError) as found:
        night.runtime.overnight_start._check(night.root, project, night.folder, {**night.asked, "project": project.name, "branch": branch})
    return str(found.value)


def half(night, name: str = "half.py", **how):
    def session():
        write(night.root / name, "def half(:\n    THIS IS BROKEN\n")
        return how
    return session


def wip(night, name: str = "src/half.py", then: str | None = "src/rest.py"):
    """A session that commits half of something itself, and leaves the rest."""
    def session():
        write(night.root / name, "def half(:\n    THIS IS BROKEN\n")
        commit(night.root, "wip: half of the sign-in")
        if then:
            write(night.root / then, "REST = True\n")
    return session


def named(night) -> list[tuple]:
    """What the page names as committed though nothing proves it: by unit, each commit's title and files."""
    return [(row["unit"], [(git(night.root, "log", "-1", "--format=%s", one["commit"]).strip(), one["files"]) for one in row["commits"]])
            for row in report(night)["unproven_commits"]]


def revert(night) -> None:
    git(night.root, "revert", "--no-edit", git(night.root, "log", "--format=%H", "--grep=^wip").strip())


def do(night, command: str, folder: str = ".") -> None:
    subprocess.run(shlex.split(command), cwd=night.root / folder, check=True, capture_output=True)


def test_what_a_stuck_session_committed_by_itself_is_named_until_someone_takes_it_back(night, capsys):
    start = git(night.root, "rev-parse", "HEAD")[:12]
    back, half = f"git restore --source={start} --staged --worktree -- :/src/half.py", "src/half.py"

    def billing():
        assert (f"{AUTH} is not done, and this branch has work on it that nothing proves: {made()} ({half}). Where that breaks a check of "
                f"yours, take it back, commit that by itself, and say so in your last message: {back}\n" in night.prompts[-1])
        return night.build(BILLING, REPORTS)()

    def made() -> str:
        return git(night.root, "log", "--format=%H", "--grep=^wip").strip()[:10]

    night.go(wip(night), billing)
    assert night.aside[AUTH][0]["files"] == ["src/rest.py"]
    row, = report(night)["unproven_commits"]
    assert row["unit"] == AUTH and row["take_back"] == back and row["look"] == f"git diff {start} -- :/{half}"
    assert f"hears of it\n  {AUTH}: {made()} ({half}). To take it back, and then commit: {back}\n" in text(night, capsys)
    assert answer(f"{AUTH}-stuck", "a", path=night.project)[0] == 0
    commit(night.root, "Answer")

    def takes_it_back():
        assert (f"committed work on this unit that nothing proves yet: {made()} ({half}). Go on from it, or take it back: {back}\n"
                in night.prompts[-1])
        do(night, back)
        commit(night.root, "Taken back")

    night.go(takes_it_back)
    assert named(night) == [] and not (night.root / half).exists()


@pytest.mark.parametrize("how", ["its own file", "the same file later", "the same file at once"])
def test_what_is_taken_back_leaves_what_a_section_was_recorded_with(night, how):
    two_sections(night)
    name = "src/tokens.py" if how == "its own file" else "src/auth.py"

    def one_and_a_half():
        night.prove()
        if how == "the same file later":
            commit(night.root, "feat: section 1, proven")
        with (night.root / name).open("a", encoding="utf-8") as file:
            file.write("def tokens(:\n    HALF\n")
        commit(night.root, "wip: section 2")
        blocks(night, section=SECOND)()

    night.go(one_and_a_half, night.build(BILLING, REPORTS))
    assert named(night) == [(AUTH, [("wip: section 2", [name])])]
    row, = report(night)["unproven_commits"]
    if how == "the same file at once":  # No commit has only the proven part, so nobody takes it back with one command.
        assert row["take_back"] is None and row["look"].endswith(f"-- :/{name}") and f"To see it: {row['look']}\n" in night.prompts[-1]
        return
    do(night, row["take_back"])
    commit(night.root, "Taken back")
    assert named(night) == [] and (night.root / "src/auth.py").read_text(encoding="utf-8") == "def sign_in():\n    return True\n"
    assert night.runtime.overnight_units.standing(night.project, AUTH).recorded == [SECTION] and report(night)["units"][0]["recorded"] == 1


@pytest.mark.parametrize("then", ["left", "deleted", "committed"])
def test_a_commit_that_a_check_passed_with_is_not_named_for_what_came_after_it(night, then):
    """No record names the helper that the proven code needs, and a command that took it back would break that."""
    two_sections(night)
    util, whole = night.root / "src/util.py", "def trim(name):\n    return name.strip()\n"

    def proves_one_and_goes_on():
        write(util, whole)
        night.prove(auth="from src.util import trim\n")
        commit(night.root, "feat: section 1, proven")
        util.unlink() if then == "deleted" else write(util, "def trim(name, HALF\n")
        if then == "committed":
            commit(night.root, "wip: section 2")
        blocks(night, section=SECOND)()

    night.go(proves_one_and_goes_on, night.build(BILLING, REPORTS))
    if then == "committed":
        assert named(night) == [(AUTH, [("wip: section 2", ["src/util.py"])])]
        do(night, report(night)["unproven_commits"][0]["take_back"])
        commit(night.root, "Taken back")
    else:
        assert "nothing proves" not in night.prompts[-1]
    assert named(night) == [] and util.read_text(encoding="utf-8") == whole


@pytest.mark.parametrize("first", ["committed", "not there"])
@pytest.mark.parametrize("last", ["whole", "half"])
def test_no_command_takes_away_what_a_check_passed_with_though_no_commit_of_the_session_has_that(night, first, last):
    """What it had committed of that file before the check needs no word any more: the check ran on it, too."""
    two_sections(night)
    util = night.root / "src/util.py"

    def proves_one_and_goes_on():
        if first == "committed":
            wip(night, "src/util.py", then=None)()
        write(util, "def trim(name):\n    return name.strip()\n")
        night.prove(auth="from src.util import trim\n")
        if last == "half":
            write(util, "def trim(name, HALF\n")
            commit(night.root, "wip: section 2")
        blocks(night, section=SECOND)()

    night.go(proves_one_and_goes_on, night.build(BILLING, REPORTS))
    assert named(night) == ([(AUTH, [("wip: section 2", ["src/util.py"])])] if last == "half" else [])
    assert [row["take_back"] for row in report(night)["unproven_commits"]] == [None] * len(named(night))
    assert git(night.root, "status", "--porcelain") == ""


@pytest.mark.parametrize("folder", ["web", "project"])
def test_work_is_taken_back_from_whatever_folder_the_shell_is_in(night, folder):
    """A path that counted from there would name a file of the user's, and throw their own change to it away."""
    names = ["src/half.py", "src/__init__.py", "src/[id].py", "-half.py", "_half.py", "~half's.py", "hälf 1.py",
             *([":half.py", "*.py"] if os.name != "nt" else [])]  # Windows has no file of such a name.
    mine = {path: f"MINE = {number}\n" for number, path in enumerate([night.root / "mine.py", *(night.root / folder / name for name in names)])}

    def session():
        for name in names:
            write(night.root / name, "HALF = True\n")
        commit(night.root, "wip: many names")

    for path in mine:
        write(path, "MINE = True\n")
    commit(night.root, "Mine")
    night.go(session, night.build(BILLING, REPORTS))
    for path, changed in mine.items():
        write(path, changed)
    row, = report(night)["unproven_commits"]
    do(night, row["look"], folder)
    do(night, row["take_back"], folder)
    assert [name for name in names if (night.root / name).exists()] == []
    assert {path: path.read_text(encoding="utf-8") for path in mine} == mine


@pytest.mark.parametrize("was, became", [("bin/shop", "bin/shop/main.py"), ("bin/shop/main.py", "bin/shop")])
def test_a_folder_in_a_files_place_is_taken_back_and_a_file_in_a_folders(night, was, became):
    write(night.root / was, "WHOLE = True\n")
    commit(night.root, "Before")

    def session():
        git(night.root, "rm", "-q", was)
        write(night.root / became, "HALF = True\n")
        commit(night.root, "wip: half of a move")

    night.go(session, night.build(BILLING, REPORTS))
    before = git(night.root, "rev-parse", ":/^Before")
    row, = report(night)["unproven_commits"]
    do(night, row["take_back"])
    assert git(night.root, "diff", before, "--", "bin") == "" and (night.root / was).read_text(encoding="utf-8") == "WHOLE = True\n"


def left(night) -> dict:
    """What the page would say of the commit called `wip`, as work on the first unit."""
    wip, commits = git(night.root, "rev-parse", ":/^wip").strip(), night.runtime.overnight_commits
    rows = [{"project": "project", "unit": AUTH, "doubt": False, **made} for made in commits.made(night.root, f"{wip}~1") if made["commit"] == wip]
    return commits.unproven(night.root, rows, night.project)["project", AUTH]


@pytest.mark.parametrize("whose", ["committed", "ignored"])
@pytest.mark.parametrize("was, became, theirs", [("tools", "tools/half.js", "tools/reports.js"), ("tools", None, "tools/reports.js"),
                                                 ("tools/half.js", None, "tools"), ("tools/half.js", None, "tools/half.js")])
def test_no_command_takes_back_work_where_someone_else_has_a_file_now(night, was, became, theirs, whose):
    """Git would delete that one, or write over it, without a word."""
    write(night.root / was, "WHOLE = True\n")
    commit(night.root, "Before")
    git(night.root, "rm", "-q", was)
    if became:
        write(night.root / became, "HALF = (\n")
    commit(night.root, "wip: half of a move")
    assert left(night)["take_back"]
    write(night.root / theirs, "MINE = True\n")
    if whose == "committed":
        commit(night.root, "feat: another unit")
    else:
        write(night.root / ".git/info/exclude", f"{theirs}\n")
    found = left(night)
    assert found["take_back"] is None and f":/{was}" in found["look"]
    do(night, found["look"])


def test_no_command_takes_back_work_where_a_link_of_the_users_stands(night, tmp_path):
    write(night.root / "data", "WHOLE = True\n")
    commit(night.root, "Before")
    git(night.root, "rm", "-q", "data")
    write(night.root / "data/half.py", "HALF = (\n")
    commit(night.root, "wip: half of a move")
    write(night.root / ".git/info/exclude", "data/big\n")
    try:
        (night.root / "data/big").symlink_to(tmp_path, target_is_directory=True)
    except OSError:
        pytest.skip("This Windows account can make no links")
    assert left(night)["take_back"] is None


@pytest.mark.parametrize("was, became", [("src/button.py", "src/Button.py"), ("src/Button.py", "src/button.py")])
def test_a_rename_by_letter_case_has_a_command_only_where_the_disk_tells_both_apart(night, was, became):
    write(night.root / was, "WHOLE = True\n")
    commit(night.root, "Before")
    git(night.root, "mv", was, became)
    commit(night.root, "wip: other letters")
    back = left(night)["take_back"]
    if (night.root / was).exists():
        assert back is None
    else:
        do(night, back)
        assert (night.root / was).exists() and not (night.root / became).exists()


def test_a_file_that_git_knows_by_two_names_is_taken_back_by_no_command(night):
    """Git tells `Ä.md` from `ä.md` also where the disk takes both for one file."""
    was, became = night.root / "docs/Ärger.md", night.root / "docs/ärger.md"
    write(was, "# Trouble\n")
    commit(night.root, "Before")
    was.rename(became)
    commit(night.root, "wip: small letters")
    back = left(night)["take_back"]
    if was.exists():
        assert back is None
    else:
        do(night, back)
        assert was.exists() and not became.exists()


@pytest.mark.parametrize("how, aside", [
    ("marked", []), ("deleted", ["src/helpers/util.py"]), ("written over", ["src/helpers/util.py"]),
    ("moved", ["src/helpers/util.py", "src/names.py"]), ("moved with its folder", ["src/helpers/util.py", "src/tools/util.py"]),
    ("moved by Git", ["src/basket.py", "src/cart.py"]), ("a folder instead", ["src/helpers/util.py", "src/helpers/util.py/main.py"]),
    ("copied in", ["lib/util.py"]), ("a new one beside", ["tests/test_tokens.py"]), ("ignored by now", [".gitignore"])])
def test_what_stood_at_the_last_check_stays_and_nothing_else(night, how, aside):
    """The check ran on all of it, whether or not the record names each file. `mv`, `cp -p` and `rsync -a` give what comes later old
    times, and a program that keeps files in step gives new ones to what nobody changed."""
    old, cart, other = night.root / "tests/test_old.py", night.root / "src/cart.py", night.root.parent / "other"
    write(old, "def test_old():\n    assert False\n")
    write(cart, "CART = []\n")
    two_sections(night)
    helper, whole = night.root / "src/helpers/util.py", "def trim(name):\n    return name.strip()\n"
    with_old_times(other / "util.py", "def trim(name):\n    return name.lstrip()\n")

    def proves_one_and_blocks_the_other():
        write(helper, whole)
        old.unlink()
        night.prove(auth="from src.helpers.util import trim\n")
        if how == "marked":
            helper.chmod(0o600)
        elif how == "written over":
            shutil.copy2(other / "util.py", helper)
        elif how == "moved with its folder":
            helper.parent.rename(night.root / "src/tools")
        elif how == "moved by Git":
            git(night.root, "mv", "src/cart.py", "src/basket.py")
        elif how == "copied in":
            shutil.copytree(other, night.root / "lib")
        elif how == "a new one beside":
            write(night.root / "tests/test_tokens.py", "def test_tokens():\n    assert False\n")
        elif how == "ignored by now":
            write(night.root / ".gitignore", "helpers/\n")
        else:
            helper.rename(night.root / "src/names.py")
            if how != "moved":
                (night.root / "src/names.py").unlink()
            if how == "a folder instead":
                write(helper / "main.py", "HALF = (\n")
        blocks(night, section=SECOND)()

    night.go(proves_one_and_blocks_the_other, night.build(BILLING, REPORTS))
    assert [name for one in night.aside.get(AUTH, ()) for name in one["files"]] == aside
    assert named(night) == [] and git(night.root, "status", "--porcelain") == ""
    assert {name for name in git(night.root, "ls-files", "src", "tests", "lib").splitlines() if "02-" not in name and "03-" not in name} == {
        "src/auth.py", "src/cart.py", "src/helpers/util.py", "tests/test_auth.py"}
    assert helper.read_text(encoding="utf-8") == whole and cart.read_text(encoding="utf-8") == "CART = []\n"


@pytest.mark.parametrize("became", ["a file", "a link"])
def test_a_checked_folder_that_became_something_else_comes_back_that_way_by_one_command(night, became):
    two_sections(night)
    lib = night.root / "src/lib"

    def proves_one_and_goes_on():
        for name in ("util.py", "more.py"):
            write(lib / name, "def trim(name):\n    return name.strip()\n")
        night.prove(auth="from src.lib.util import trim\n")
        shutil.rmtree(lib)
        if became == "a file":
            write(lib, "HALF = (\n")
        else:
            try:
                lib.symlink_to("auth.py")
            except OSError:
                pytest.skip("This Windows account can make no links")
        blocks(night, section=SECOND)()

    night.go(proves_one_and_goes_on, night.build(BILLING, REPORTS))
    assert (lib / "util.py").exists() and (lib / "more.py").exists() and named(night) == []
    row, = report(night)["set_aside"]
    assert row["files"] == ["src/lib", "src/lib/more.py", "src/lib/util.py"] and row["changed_since"] == []
    assert run(night.runtime, *helper(row["bring_back"]))[0] == 0
    assert lib.is_file() and lib.is_symlink() == (became == "a link") and report(night)["set_aside"] == []


class AnHourBack(datetime):
    @classmethod
    def now(cls, tz=None):
        return datetime.now(tz) - timedelta(hours=1)


def test_a_clock_that_was_set_back_between_two_checks_costs_no_proven_work(night):
    two_sections(night)

    def proves_one_twice_and_blocks_the_other():
        write(night.root / "src/util.py", "def trim(name):\n    return name.strip()\n")
        night.prove(auth="from src.util import trim\n")
        with night.patch.context() as clock:
            for module in (night.runtime.storage, night.runtime.verification):
                clock.setattr(module, "datetime", AnHourBack)
            night.prove(auth="from src.util import trim\n\nTRIM = trim\n")
            blocks(night, section=SECOND)()

    night.go(proves_one_twice_and_blocks_the_other, night.build(BILLING, REPORTS))
    assert {"src/auth.py", "src/util.py"} <= {*git(night.root, "ls-files").splitlines()} and night.aside == {}
    assert named(night) == [(AUTH, [(f"chore: keep what {AUTH} left unfinished", ["src/util.py"])])], "Nobody can tell by such a clock."


@pytest.mark.parametrize("how", ["nothing since", "left", "committed", "refused", "thrown away"])
def test_where_nobody_can_tell_what_a_check_ran_on_the_rest_is_committed_and_named(night, how):
    """The runner looks every two seconds, and one that was cut off looks much later. What it finds may be half of the next section.
    And what it noted is gone once somebody has Git throw away all that no commit needs."""
    two_sections(night)

    def proves_one_and_goes_right_on():
        write(night.root / "src/util.py", "def trim(name):\n    return name.strip()\n")
        if how == "thrown away":
            night.prove(auth="from src.util import trim\n")
            git(night.root, "prune", "--expire=now")
        else:
            record(night.runtime, night.root, night.unit, auth="from src.util import trim\n")
        time.sleep(.05)
        if how != "nothing since":
            write(night.root / "src/tokens.py", "def tokens(:\n    HALF\n")
        if how == "committed":
            commit(night.root, "wip: section 2")
        blocks(night, section=SECOND)()

    if how == "refused":
        refuse(night, "if git diff --cached --name-only | grep -q '^src/tokens'; then exit 1; fi")
    night.go(proves_one_and_goes_right_on, night.build(BILLING, REPORTS))
    both = ["src/tokens.py", "src/util.py"]
    title = "wip: section 2" if how == "committed" else f"chore: keep what {AUTH} left unfinished"
    assert named(night) == ([(AUTH, [(title, both)])] if how in ("left", "committed", "thrown away") else [])
    # No command takes that back, since the proven file needs one of the two.
    assert [row["take_back"] for row in report(night)["unproven_commits"]] == [None] * len(named(night))
    assert "git restore --source" not in night.prompts[-1]
    assert [one["files"] for one in night.aside.get(AUTH, ())] == ([both] if how == "refused" else [])
    assert (night.root / "src/util.py").exists() == (how != "refused") and git(night.root, "status", "--porcelain") == ""


@pytest.mark.parametrize("how, title", [
    ("a file in its folder's place", f"chore: keep what {AUTH} left unfinished"), ("gone", f"chore: keep what {AUTH} left unfinished"),
    ("as it was", f"chore: keep what {AUTH} left unfinished"), ("the session commits that", "Take it back"), ("the next night", "Take it back")])
def test_what_a_check_may_have_needed_is_named_where_a_commit_took_it_back(night, how, title):
    """Nobody saw in time what that check ran on, and no record names the file: so the proven code can be broken without it."""
    two_sections(night)
    name = "src/util.py" if how == "as it was" else "src/deep/x.py"
    if how == "as it was":
        write(night.root / name, "BEFORE = True\n")
        commit(night.root, "A file of before")

    def takes_back():
        if how == "as it was":
            write(night.root / name, "BEFORE = True\n")
        else:
            (night.root / name).unlink()
            (night.root / name).parent.rmdir()
        if how == "a file in its folder's place":
            write(night.root / "src/deep", "a file\n")
        if title == "Take it back":
            commit(night.root, title)

    def commits_and_proves():
        write(night.root / name, "NEEDED = True\n")
        write(night.root / "src/early.py", "EARLY = True\n")
        commit(night.root, "wip")
        record(night.runtime, night.root, night.unit)
        time.sleep(.05)
        write(night.root / "src/more.py", "MORE = True\n")
        if how != "the next night":
            takes_back()
        blocks(night, section=SECOND)()

    _, rounds = night.go(commits_and_proves, night.build(BILLING, REPORTS))
    if how == "the next night":
        assert answer(rounds[0]["asked"][0], "Use a test key.", path=night.project)[0] == 0
        commit(night.root, "Answer")
        night.go(takes_back)
    assert name in dict(dict(named(night))[AUTH])[title]
    row, = report(night)["unproven_commits"]
    shown = subprocess.run(shlex.split(row["look"]), cwd=night.root, check=True, capture_output=True, text=True).stdout
    assert all(f"{word} = True" in shown for word in ("NEEDED", "EARLY", "MORE"))
    # Once somebody puts it back, nothing is missing, and it is work that nothing proves again.
    if (night.root / "src/deep").is_file():
        (night.root / "src/deep").unlink()
    write(night.root / name, "NEEDED = True\n")
    commit(night.root, "Put it back")
    left = dict(dict(named(night))[AUTH])
    assert name in left["wip"] and name not in left.get(title, ())


@pytest.mark.parametrize("before", [None, "BEFORE = True\n"])
def test_what_the_user_takes_back_needs_no_word_though_a_check_may_have_needed_it(night, before):
    two_sections(night)
    if before:
        write(night.root / "src/util.py", before)
        commit(night.root, "A file of before")

    def commits_and_proves():
        write(night.root / "src/util.py", "NEEDED = True\n")
        commit(night.root, "wip")
        record(night.runtime, night.root, night.unit)
        time.sleep(.05)
        write(night.root / "src/more.py", "MORE = True\n")
        blocks(night, section=SECOND)()

    night.go(commits_and_proves, night.build(BILLING, REPORTS))
    kept = f"chore: keep what {AUTH} left unfinished"
    assert named(night) == [(AUTH, [("wip", ["src/util.py"]), (kept, ["src/more.py"])])]
    if before:
        write(night.root / "src/util.py", before)
    else:
        (night.root / "src/util.py").unlink()
    commit(night.root, "Mine: without it")
    assert named(night) == [(AUTH, [(kept, ["src/more.py"])])]


@pytest.mark.parametrize("then", ["nothing", "another unit changed it", "Git threw away what the runner noted"])
def test_a_checked_file_that_a_session_went_on_in_comes_back_by_the_command_with_the_rest(night, then):
    """The run itself puts that file back as it was checked, which is no change of anybody's since. Where nobody can tell, it may be one."""
    two_sections(night)
    auth, more = night.root / "src/auth.py", "SIGN_IN = True\n\n\ndef expired(session):\n    HALF DONE\n"

    def proves_one_and_goes_on_in_its_file():
        night.prove()
        write(auth, more)
        write(night.root / "src/half.py", "HALF = (\n")
        blocks(night, section=SECOND)()

    def goes_on():
        assert auth.read_text(encoding="utf-8") == "def sign_in():\n    return True\n" and git(night.root, "status", "--porcelain") == ""
        if then == "another unit changed it":
            write(auth, "def sign_in():\n    return 'billed'\n")
        return night.build(BILLING, REPORTS)()

    night.go(proves_one_and_goes_on_in_its_file, goes_on)
    if then.startswith("Git"):
        git(night.root, "prune", "--expire=now")
    row, = report(night)["set_aside"]
    assert row["files"] == ["src/auth.py", "src/half.py"] and row["changed_since"] == ([] if then == "nothing" else ["src/auth.py"])
    assert run(night.runtime, *helper(row["bring_back"]))[0] == 0
    assert (night.root / "src/half.py").exists() and (auth.read_text(encoding="utf-8") == more) == (then == "nothing")


def test_what_the_user_threw_away_after_a_crash_stays_away(night):
    two_sections(night)

    def proves_one_and_begins_more():
        write(night.root / "src/util.py", "def trim(name):\n    return name.strip()\n")
        night.prove(auth="from src.util import trim\n")
        write(night.root / "src/half.py", "HALF = (\n")

    def gets_nowhere():
        assert git(night.root, "status", "--porcelain") == ""
        write(night.root / "src/other.py", "OTHER = (\n")

    killed_after(night, proves_one_and_begins_more)
    git(night.root, "reset", "-q", "--hard")
    git(night.root, "clean", "-fdq")
    night.go(gets_nowhere, night.build(BILLING, REPORTS))
    assert [one["files"] for one in night.aside[AUTH]] == [["src/other.py"]] and named(night) == []
    assert not {"src/auth.py", "src/util.py"} & {*git(night.root, "ls-files").splitlines()}


def test_what_the_run_itself_put_back_right_before_a_crash_is_not_the_users(night):
    two_sections(night)
    auth, word = night.root / "src/auth.py", night.folder / "rounds/0001/out.jsonl"

    def proves_one_and_goes_on_in_its_file():
        night.prove()
        write(auth, "HALF = (\n")
        blocks(night, section=SECOND)()
        time.sleep(.05)
        word.touch()  # The last that the session said, before the run puts anything back.
        time.sleep(.05)

    def dies(*_, **__):
        raise Killed

    with night.patch.context() as patch:
        patch.setattr(night.runtime.overnight_tree, "commit", dies)
        with pytest.raises(Killed):
            night.go(proves_one_and_goes_on_in_its_file)

    def yours() -> list[str]:
        dirty = night.runtime.overnight_tree.dirty(night.root, night.project)
        assert "src/auth.py" in dirty
        return night.runtime.overnight_state.of_the_user(night.root, night.folder, night.state(), dirty)

    assert yours() == []
    write(auth, "MINE = True\n")
    assert yours() == ["src/auth.py"]


@pytest.mark.parametrize("done", [0, 1, 2])
def test_nothing_that_a_crash_left_halfway_back_is_the_users(night, done):
    """The run was putting files back when the power went off, some of them, which changes their folder for the others, too."""
    write(night.root / "src/old.py", "OLD = True\n")
    two_sections(night)
    auth, util, clear, calls = night.root / "src/auth.py", night.root / "src/util.py", night.runtime.overnight_tree.clear, []

    def proves_one_and_goes_on():
        write(util, "def trim(name):\n    return name.strip()\n")
        night.prove(auth="from src.util import trim\n")
        write(auth, "HALF = (\n")
        write(night.root / "src/old.py", "HALF = (\n")
        write(night.root / "src/half.py", "HALF = (\n")
        blocks(night, section=SECOND)()
        time.sleep(.05)
        (night.folder / "rounds/0001/out.jsonl").touch()
        time.sleep(.05)

    def dies(*args):
        if len(calls) < done:
            clear(*args)
        calls.append(args)
        if len(calls) > done or done == 2 == len(calls):
            raise Killed

    with night.patch.context() as patch:
        patch.setattr(night.runtime.overnight_tree, "clear", dies)
        with pytest.raises(Killed):
            night.go(proves_one_and_goes_on)
    assert auth.read_text(encoding="utf-8") == ("from src.util import trim\n" if done == 2 else "HALF = (\n")
    assert report(night)["yours"] == []
    write(util, "MINE = True\n")
    assert report(night)["yours"] == ["src/util.py"]


def test_a_checked_file_is_committed_before_an_answer_sends_the_run_to_another_unit(night):
    reports, labels = make_plan(night.project / REPORTS), night.root / "src/labels.py"
    for path in (reports / "spec.md", *(reports / "sections").iterdir()):
        path.write_text(path.read_text(encoding="utf-8").replace("REQ-001", "REQ-003"), encoding="utf-8")
    declare_test_command(reports, *CHECK)
    ask(night.project / AUTH, "session-length", "security", "--requirement", "REQ-001")
    commit(night.root, "A plan for one unit, and a question about another")

    def proves_one_and_goes_on_in_its_file():
        capture(night.runtime, night.root, reports, 1, "--section", SECTION)
        write(labels, "LABELS = []\n")
        write(night.root / "tests/test_labels.py", "def test_labels():\n    assert True\n")
        green = capture(night.runtime, night.root, reports, 0, "--section", SECTION)
        section_record(night.runtime, night.root, reports, green["receipt_path"])
        night.runner.note_check()
        write(labels, "LABELS = [HALF\n")
        assert answer("session-length", "a", path=night.project)[0] == 0
        return {"how": "budget"}

    def breaks_it_and_gets_stuck():
        assert labels.read_text(encoding="utf-8") == "LABELS = []\n" and git(night.root, "show", "HEAD:src/labels.py") == "LABELS = []"
        write(labels, "BROKEN(\n")

    def goes_on():
        assert labels.read_text(encoding="utf-8") == "LABELS = []\n" and git(night.root, "status", "--porcelain") == ""

    _, rounds = night.go(proves_one_and_goes_on_in_its_file, breaks_it_and_gets_stuck, goes_on)
    assert [entry["unit"] for entry in rounds] == [REPORTS, AUTH, REPORTS]
    assert {unit: [one["files"] for one in left] for unit, left in night.aside.items()} == dict.fromkeys((AUTH, REPORTS), [["src/labels.py"]])


def test_what_a_session_changes_after_its_last_check_waits_for_the_next_one(night):
    two_sections(night)

    def proves_one_and_changes_more():
        write(night.root / "src/util.py", "UTIL = True\n")
        night.prove()
        write(night.root / "src/late.py", "LATE = (\n")

    def goes_on():
        assert "left unfinished changes here" in night.prompts[-1] and git(night.root, "status", "--porcelain") == "?? src/late.py"
        return {"how": "stopped"}

    night.go(proves_one_and_changes_more, goes_on)
    assert "src/util.py" in git(night.root, "ls-files") and report(night)["uncommitted"] == ["src/late.py"]


@pytest.mark.parametrize("committed", [True, False])
def test_a_link_that_leads_to_itself_ends_no_night(night, committed):
    lib = night.root / "lib"
    write(lib / "a.py", "A = 1\n")
    commit(night.root, "Before")

    def session():
        shutil.rmtree(lib)
        try:
            lib.symlink_to("lib")
        except OSError:
            pytest.skip("This Windows account can make no links")
        if committed:
            commit(night.root, "wip: a link in the wrong place")

    assert night.go(session, night.build(BILLING, REPORTS))[0].how == "waiting"
    if committed:
        do(night, report(night)["unproven_commits"][0]["take_back"])
    else:
        assert "lib" in night.aside[AUTH][0]["files"] and git(night.root, "status", "--porcelain") == ""
    assert (lib / "a.py").read_text(encoding="utf-8") == "A = 1\n"


@pytest.mark.parametrize("who", ["the project", "a unit"])
def test_code_of_a_session_on_the_projects_records_is_named_though_git_takes_it_later(night, who):
    unowned(night)
    hook = refuse(night, "if git diff --cached --name-only | grep -q '^src/extra'; then echo 'lint: a comma' >&2; exit 1; fi")
    manifest = night.project / "project-manifest.md"

    def session():
        write(night.root / "src/extra.py", "EXTRA = True\n")
        if who == "a unit":
            write(manifest, manifest.read_text(encoding="utf-8").replace("| REQ-003 |", "| REQ-003, REQ-004 |"))
            night.runtime.brief.keep(night.project, night.runtime.projects.read_manifest(night.project, []))
        return {"how": "budget"}

    def next_one():
        hook.unlink()
        return {**night.build(AUTH)(), "how": "stopped"} if who == "a unit" else None

    night.go(session, next_one)
    title = f"chore: keep what the session on {AUTH if who == 'a unit' else who} left uncommitted"
    assert named(night) == [(None, [(title, ["src/extra.py"])])]


def test_what_the_user_commits_once_the_run_is_over_is_theirs(night):
    unowned(night)
    hook = refuse(night, "if git diff --cached --name-only | grep -q '^src/extra'; then exit 1; fi")
    night.go(lambda: write(night.root / "src/extra.py", "EXTRA = True\n"))
    assert [*night.state()["owed"]["files"]] == ["src/extra.py"]
    hook.unlink()
    commit(night.root, "I take it as it is")
    assert named(night) == []


@pytest.mark.parametrize("cut", ["in a session", "between two"])
def test_what_the_user_commits_after_a_crash_is_theirs_though_git_had_refused_that_file(night, cut):
    unowned(night)
    hook = refuse(night, "if git diff --cached --name-only | grep -q '^src/extra'; then exit 1; fi")

    def session():
        write(night.root / "src/extra.py", "EXTRA = (\n")
        return {"how": "budget"} if cut == "in a session" else {"how": "limit", "resets_at": night.now + 3600}

    def dies(_):
        raise Killed

    if cut == "in a session":
        killed_after(night, session, lambda: None)
    else:
        with night.patch.context() as patch:
            patch.setattr(night.runtime.overnight_run.time, "sleep", dies)
            with pytest.raises(Killed):
                night.go(session)
    assert [*night.state()["owed"]["files"]] == ["src/extra.py"]
    hook.unlink()
    write(night.root / "src/extra.py", "MINE = True\n")
    commit_later(night, "My own version")
    assert named(night) == []
    night.go(lambda: None)
    assert named(night) == [] and "nothing proves" not in "".join(night.prompts)


@pytest.mark.parametrize("then", ["amended", "left for another branch"])
def test_the_page_comes_whatever_became_of_the_branch(night, then, capsys):
    unowned(night)
    refuse(night, "if git diff --cached --name-only | grep -q '^src/extra'; then exit 1; fi")

    def session():
        write(night.root / "src/extra.py", "EXTRA = (\n")
        return {"how": "budget"}

    killed_after(night, session, lambda: None)
    (night.root / ".git/hooks/pre-commit").unlink()
    if then == "amended":
        git(night.root, "add", "--all")
        git(night.root, "commit", "-q", "--amend", "-m", "Mine now")
        git(night.root, "reflog", "expire", "--expire=now", "--all")
        git(night.root, "gc", "-q", "--prune=now")
    else:
        git(night.root, "switch", "-q", "-c", "other", "HEAD~1")
        commit(night.root, "Mine, on a branch of my own")
    assert named(night) == [] and text(night, capsys)


def test_a_run_begins_though_the_commit_that_a_check_ran_on_is_gone(night):
    """The user gave the commits of the night before other titles, and Git threw the old ones away: only what they had is still there."""
    two_sections(night)

    def session():
        night.prove()
        commit(night.root, "feat: sign in")
        green = capture(night.runtime, night.root, night.unit, 0, "--section", SECTION)
        section_record(night.runtime, night.root, night.unit, green["receipt_path"])
        night.runner.note_check()
        wip(night)()
        night.now += 9 * 3600

    assert night.go(session)[0].how == "deadline"
    ran_on = night.state()["stood"]["at"]
    before = git(night.root, "rev-parse", f"{ran_on}~1").strip()
    for one in git(night.root, "log", "--reverse", "--format=%H", f"{before}..HEAD").split():
        before = git(night.root, "commit-tree", f"{one}^{{tree}}", "-p", before, "-m", "Reworded").strip()
    git(night.root, "reset", "-q", "--soft", before)
    git(night.root, "reflog", "expire", "--expire=now", "--all")
    git(night.root, "gc", "-q", "--prune=now")
    assert night.runtime.provenance.commit_id(night.root, ran_on) is None
    assert night.runtime.overnight_tree.kept(night.root, night.state()["stood"]["tree"])
    end, _ = night.go(lambda: None, night.build(BILLING, REPORTS))
    assert end.how == "waiting", end


@pytest.mark.parametrize("who", ["the project", "a unit"])
def test_what_the_run_itself_commits_right_before_a_crash_is_named(night, who):
    two_sections(night) if who == "a unit" else unowned(night)
    tree, keep = night.runtime.overnight_tree, night.runtime.overnight_tree.commit

    def session():
        if who == "a unit":
            record(night.runtime, night.root, night.unit)
            time.sleep(.05)
        write(night.root / "src/half.py", "HALF = (\n")
        if who == "a unit":
            blocks(night, section=SECOND)()

    def dies(root, message, *args, **how):
        keep(root, message, *args, **how)
        if message.startswith("chore: keep what"):
            raise Killed

    with night.patch.context() as patch:
        patch.setattr(tree, "commit", dies)
        patch.setenv("GIT_COMMITTER_DATE", f"{int(time.time()) + 60} +0000")  # Long after the session's last word, as on a slow computer.
        with pytest.raises(Killed):
            night.go(session)
    found = [(AUTH if who == "a unit" else None, [["src/half.py"]])]
    assert [(unit, [files for _, files in commits]) for unit, commits in named(night)] == found, "The page needs no start for that."
    night.go(*[night.build(BILLING, REPORTS)] * (who == "a unit"))
    assert [(unit, [files for _, files in commits]) for unit, commits in named(night)] == found


@pytest.mark.parametrize("how", ["committed", "left", "cut off"])
def test_what_a_session_on_the_projects_own_records_does_to_code_is_named(night, capsys, how):
    unowned(night)

    def session():
        write(night.root / "src/extra.py", "EXTRA = True\n")
        if how == "committed":
            commit(night.root, "feat: more than was asked")
        return {"how": "budget"} if how == "cut off" else None

    assert night.go(session, *[lambda: None] * (how == "cut off"))[0].how == "yours"
    title = "feat: more than was asked" if how == "committed" else "chore: keep what the session on the project left uncommitted"
    assert named(night) == [(None, [(title, ["src/extra.py"])])] and "\n  A session on the project itself: " in text(night, capsys)
    row, = night.state()["unproven"]
    said, = night.runtime.overnight_commits.notes(night.root, [row], night.project, BILLING, commits=True)
    assert said.startswith("A session on the records of a project left work on this branch that nothing proves: ")
    do(night, report(night)["unproven_commits"][0]["take_back"])
    commit(night.root, "Taken back")
    assert named(night) == []


@pytest.mark.parametrize("many, merged", [(20, False), (21, False), (21, True)])
def test_a_command_for_part_of_the_work_is_none_to_take_it_back(night, many, merged):
    def session():
        if merged:
            git(night.root, "switch", "-q", "-c", "side")
        for number in range(many):
            write(night.root / f"src/part{number}.py", "HALF = True\n")
        commit(night.root, "wip: many files")
        if merged:
            git(night.root, "switch", "-q", "-")
            git(night.root, "merge", "-q", "--no-ff", "-m", "wip: all of the side", "side")

    night.go(session, night.build(BILLING, REPORTS))
    row, = report(night)["unproven_commits"]
    if many == 20:
        do(night, row["take_back"])
        assert not [*night.root.glob("src/part*")]
    else:
        made = git(night.root, "log", "--first-parent", "--format=%H", "--grep=^wip").strip()[:12]
        look = f"git show -m --first-parent {made}"  # Of a merge, Git shows no file otherwise.
        assert row["take_back"] is None and row["look"] == look and f"To see it: {look}\n" in night.prompts[-1]
        assert git(night.root, *shlex.split(look)[1:]).count("+HALF = True") == many


@pytest.mark.parametrize("who", ["the session", "the user"])
def test_only_who_still_has_work_in_a_file_is_named_for_it(night, who):
    shared = night.root / "src/shared.py"

    def another():
        write(shared, "ONE = 1\nTWO = 2\n")
        commit(night.root, "wip: two")
        if who == "the session":
            git(night.root, "revert", "--no-edit", "HEAD")

    night.go(wip(night, "src/shared.py", then=None), another)
    if who == "the user":
        assert [unit for unit, _ in named(night)] == [AUTH, REPORTS]
        git(night.root, "revert", "--no-edit", git(night.root, "rev-parse", ":/^wip: two").strip())
    assert named(night) == [(AUTH, [("wip: half of the sign-in", ["src/shared.py"])])]


def test_commits_are_named_once_where_the_power_went_off_right_after_they_were_kept(night):
    def session():
        wip(night, then=None)()
        write(night.root / "src/half.py", "def half():\n    STILL BROKEN\n")
        commit(night.root, "wip: more of it")
        write(night.root / "src/rest.py", "REST = True\n")

    def dies(root, names):
        raise Killed

    with night.patch.context() as patch:
        patch.setattr(night.runtime.overnight_tree, "clear", dies)
        with pytest.raises(Killed):
            night.go(session)
    assert len(night.state()["unproven"]) == 2 and "ended_at" not in night.state()["rounds"][0]
    night.go(night.build(BILLING, REPORTS))
    assert [title for title, _ in named(night)[0][1]] == ["wip: half of the sign-in", "wip: more of it"]


@pytest.mark.parametrize("since", ["changed by another unit", "changed and not committed", "taken back and done again"])
def test_nothing_is_taken_back_that_someone_else_did_since(night, since):
    half = night.root / "src/half.py"

    def reports():
        if since == "changed by another unit":
            write(half, "WHOLE = True\n")
            commit(night.root, "fix: whole")
        elif since == "taken back and done again":
            revert(night)
            git(night.root, "revert", "--no-edit", "HEAD")

    night.go(wip(night, then=None), reports)
    if since == "changed and not committed":
        write(half, "MINE = True\n")
    found = {row["unit"]: row["take_back"] for row in report(night)["unproven_commits"]}
    if since == "taken back and done again":
        assert [*found] == [REPORTS] and "Reapply" in named(night)[0][1][0][0] and found[REPORTS]
    else:
        assert found == dict.fromkeys([AUTH, *([REPORTS] if since == "changed by another unit" else [])])


@pytest.mark.parametrize("with_what", ["git revert", "the command"])
def test_a_session_that_takes_work_back_has_done_none_that_nobody_proves(night, with_what):
    def reports():
        if with_what == "git revert":
            revert(night)
        else:
            do(night, report(night)["unproven_commits"][0]["take_back"])
            commit(night.root, "Take the half of the sign-in back")

    night.go(wip(night, then=None), reports)
    assert named(night) == [] and "nothing proves" not in night.question(f"{REPORTS}-stuck")["question"]
    assert not (night.root / "src/half.py").exists()


def test_what_the_user_commits_after_a_crash_is_no_work_of_a_session(night):
    killed_after(night, wip(night, then=None))
    write(night.root / "hotfix.py", "FIXED = True\n")
    commit_later(night, "My own fix")
    night.go(dict, night.build(BILLING, REPORTS))
    assert named(night) == [(AUTH, [("wip: half of the sign-in", ["src/half.py"])])]
    assert "hotfix.py" not in "".join(night.prompts)


def test_a_unit_that_the_user_finished_needs_no_word(night):
    night.go(wip(night), night.build(REPORTS))
    assert named(night) and report(night)["set_aside"]
    night.build(AUTH)()
    commit(night.root, "feat: sign users in")
    assert named(night) == [] and report(night)["set_aside"] == []
    night.go(night.build(BILLING))
    assert "nothing proves" not in night.prompts[-1]


def test_what_another_project_left_on_the_branch_is_named_with_it(night):
    other = second_project(night)
    night.go(wip(night, then=None), night.build(BILLING, REPORTS))
    night.project, night.asked = other, {**night.asked, "project": other.name}
    night.go(night.build(AUTH, BILLING, REPORTS))
    assert f"{AUTH} of project is not done, and this branch has work on it that nothing proves" in night.prompts[-1]
    assert named(night) == [], "The page is about one project."


def test_a_session_that_cannot_commit_takes_nothing_back_by_a_command(night):
    night.go(wip(night, then=None), night.build(BILLING, REPORTS))
    assert answer(f"{AUTH}-stuck", "a", path=night.project)[0] == 0
    commit(night.root, "Answer")
    night.asked["host"] = "codex"
    night.go(night.build(AUTH))
    look = report(night)["unproven_commits"]
    assert "Go on from it, or take back by hand what is wrong. To see it: git diff " in night.prompts[-1] and look == []


@pytest.mark.parametrize("then", ["proven", "undone by hand"])
def test_what_a_session_committed_is_no_longer_named_once_that_changed(night, then):
    two_sections(night)

    def commits_and_gets_stuck():
        write(night.root / "src/auth.py", "HALF = True\n")
        commit(night.root, "wip")

    def goes_on():
        if then == "proven":
            night.prove()
            blocks(night, section=SECOND)()
        else:
            (night.root / "src/auth.py").unlink()
            commit(night.root, "Take it back")

    _, rounds = night.go(commits_and_gets_stuck, night.build(BILLING, REPORTS))
    assert named(night) == [(AUTH, [("wip", ["src/auth.py"])])]
    answer(rounds[0]["parked"], "a", path=night.project)
    commit(night.root, "Answer")
    night.go(goes_on)
    assert named(night) == []


def test_what_a_session_committed_itself_with_a_proven_section_needs_no_word(night):
    two_sections(night)

    def proves_and_commits():
        night.prove()
        commit(night.root, "feat: section 1, proven")
        blocks(night, section=SECOND)()

    night.go(proves_and_commits, night.build(BILLING, REPORTS))
    assert named(night) == [] and "nothing proves" not in "".join(night.prompts)


def test_what_one_project_set_aside_outlasts_a_run_of_another(night):
    other = second_project(night)
    night.go(half(night), night.build(BILLING, REPORTS))
    before = report(night)["set_aside"]
    assert before[0]["files"] == ["half.py"]
    first, night.project = night.project, other
    night.asked["project"] = other.name
    night.go(night.build(AUTH, BILLING, REPORTS))
    assert night.aside == {} and report(night)["set_aside"] == []
    night.project = first
    night.asked["project"] = first.name
    assert report(night)["set_aside"] == before
    assert answer(f"{AUTH}-stuck", "a", path=night.project)[0] == 0
    commit(night.root, "Answer")
    night.go(night.build(AUTH))
    assert before[0]["bring_back"] in night.prompts[-1] and night.aside == {}


def test_a_run_begins_on_no_other_project_while_the_last_one_left_work_open(night):
    other = second_project(night)
    night.go(half(night, how="deadline"))
    assert refused(night, other) == ("The last run left half.py unfinished, for project on night. Go on with that first, or commit or "
                                     "delete it.")
    (night.root / "mine.py").write_text("MINE = True\n", encoding="utf-8")
    assert "Commit your own changes first" in refused(night, other) and "half.py" not in refused(night, other)
    (night.root / "mine.py").unlink()
    night.go(night.build(AUTH), night.build(BILLING, REPORTS))
    assert "half.py" in git(night.root, "ls-files"), "Its own project goes on with it."


def test_unfinished_work_that_stands_on_another_branch_is_gone_on_with_there(night):
    git(night.root, "branch", "main", "HEAD")
    night.go(night.build(AUTH), half(night, how="deadline"))
    git(night.root, "switch", "-q", "main")
    assert refused(night, night.project, "overnight/project") == (
        "The last run left half.py unfinished, for project on night. Go on with that first after `git switch night`, or commit or delete it.")


def test_what_a_run_that_was_cut_off_left_is_gone_on_with_on_its_branch(night):
    """Even where that branch has no commit that this one lacks: elsewhere nobody could tell its files from the user's."""
    git(night.root, "branch", "main", "HEAD")
    killed_after(night, half(night))
    git(night.root, "switch", "-q", "main")
    assert refused(night, night.project, "overnight/project") == (
        "The last run left half.py unfinished, for project on night. Go on with that first after `git switch night`, or commit or delete it.")
    said = report(night)
    assert said["elsewhere"]["command"] == said["next_command"] == "git switch night" and said["run"]["state"] == "cut off"
    (night.root / "half.py").unlink()
    night.patch.setattr(night.runtime.overnight_start, "_account", lambda host: None)
    asked = {**night.asked, "branch": "overnight/project"}
    assert night.runtime.overnight_start._check(night.root, night.project, night.folder, asked) is None


def test_a_branch_that_was_deleted_comes_back_by_the_command_on_the_page(night, capsys):
    git(night.root, "branch", "main", "HEAD")
    night.go(night.build(AUTH), night.build(BILLING, REPORTS))
    built = night.state()["to"]
    git(night.root, "switch", "-q", "main")
    git(night.root, "branch", "-q", "-D", "night")
    back = f"git switch --create night {built[:12]}"
    assert report(night)["elsewhere"] == {"branch": "night", "gone": True, "command": back}
    page = text(night, capsys)
    assert page.startswith("0 of 3 units built.\n") and "\n  01-auth: not started\n" in page
    assert f"\nIts branch night was deleted. This brings it back, with all it built: {back}\n" in page
    subprocess.run(shlex.split(back), cwd=night.root, check=True, capture_output=True)
    assert text(night, capsys).startswith("Everything is built.\n")


def test_a_project_that_only_the_runs_branch_has_is_looked_for_there(night, monkeypatch):
    """The user never committed the brief on their own branch, so only the run did."""
    git(night.root, "switch", "-q", "--orphan", "main")
    write(night.root / "README.md", "Hello\n")
    commit(night.root, "First")
    git(night.root, "switch", "-q", "night")
    ask(night.project / BILLING, "return-shipping", "money", "--requirement", "REQ-002")
    commit(night.root, "Ask")
    night.go(night.build(AUTH), night.build(REPORTS))
    git(night.root, "switch", "-q", "main")
    monkeypatch.chdir(night.root)
    there = "The last run here built project on night: `git switch night`, then "
    for where in ((), ("--path", str(night.project))):
        for command, then in ((("overnight", "report"), "ask again."), (("overnight", "start"), "ask again."),
                              (("question", "answer", "return-shipping", "b"), "answer again.")):
            code, said = run(night.runtime, *command, *where)
            assert code == 1 and there + then in said["error"], (command, where, said)
    git(night.root, "switch", "-q", "night")
    assert run(night.runtime, "question", "answer", "return-shipping", "b")[0] == 0


def test_the_branch_with_the_whole_run_needs_no_other(night):
    """However the user took it over: with a rebase, or squashed beside work of their own."""
    git(night.root, "branch", "main", "HEAD")
    night.go(night.build(AUTH), night.build(BILLING, REPORTS))
    git(night.root, "switch", "-q", "main")
    write(night.root / "mine.py", "MINE = True\n")
    commit(night.root, "Mine")
    git(night.root, "cherry-pick", "main~1..night")
    assert report(night)["elsewhere"] is None and report(night)["complete"]
    git(night.root, "branch", "-q", "-D", "night")
    assert report(night)["elsewhere"] is None
