"""The integrity scan and the rules check read a branch's own change, without what merges of the default branch brought in."""

from __future__ import annotations

from contextlib import suppress
from pathlib import Path
import re
import shutil
import subprocess

import pytest

from attestation_support import init_quiet_git, read_only_git
from forge_test_helpers import MANUAL_WAIVER, load_zagrosi_module
from test_compact_plan import SECTION, make_plan
from test_integrity import git, invoke, scan, setup
from test_pr_conflicts import git_version
from test_project_commands import BOUND_BY_PERMISSIONS
from test_rules import check, lesson, verdict


@pytest.fixture(scope="module")
def forge():
    return load_zagrosi_module()


def suite(*names, skipped=()):
    """A test file with a test for each name, those in `skipped` with a marker that names them."""
    return "import pytest\n" + "".join(f"\n\n{f'@pytest.mark.skip(reason={name!r})' * (name in skipped)}\ndef test_{name}():\n"
                                       f"    assert {name}() == 1\n" for name in names)


def shared(*skipped):
    return suite("first", "second", "third", "last", skipped=skipped)


def bare(*skipped):
    return re.sub(r"\(reason='\w+'\)", "", shared(*skipped))


def limits(*lines):
    return "module.exports = {\n  coverageThreshold: {\n    global: {\n" + "".join(f"      {line},\n" for line in lines) + "    },\n  },\n};\n"


OURS, THEIRS = suite("ours", skipped=["ours"]), suite("theirs", "more", skipped=["theirs"])


class Project:
    """A clone with a plan, its branch `work`, and the clone of somebody else who works on main."""

    def __init__(self, forge, capsys, folder):
        self.forge, self.capsys, self.folder = forge, capsys, folder
        self.here, self.other, self.planning = folder / "here", folder / "other", folder / "plan"

    def begin(self):
        make_plan(self.planning)
        for path, kind in ((self.folder / "remote", ["--bare"]), (self.here, []), (self.other, [])):
            path.mkdir()
            init_quiet_git(path, *kind, "-b", "main")
            if not kind:  # As each clone sees it, so that a copy of the three keeps to its own.
                self.git("remote", "add", "origin", "../remote", at=path)
        self.commit({"tests/test_shared.py": shared(), "tests/test_ours.py": suite("ours"), "src/app.py": "value = 1\n",
                     "tests/test_theirs.py": suite("theirs", "more")})
        self.git("push", "-q", "-u", "origin", "main")
        self.git("pull", "-q", "origin", "main", at=self.other)
        self.git("switch", "-q", "-c", "work")

    def git(self, *args, at=None):
        return git(at or self.here, *args).stdout.decode().strip()

    def write(self, files, at=None):
        for name, text in files.items():
            path = (at or self.here) / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.unlink(missing_ok=True) if text is None else path.write_text(text)

    def commit(self, files, at=None):
        self.write(files, at)
        self.git("add", "-A", at=at)
        self.git("commit", "-q", "-m", f"change of {(at or self.here).name}", at=at)  # Else two of one second could be one.
        return self.git("rev-parse", "HEAD", at=at)

    def lands(self, files):
        """Somebody else's pull request lands in main."""
        commit = self.commit(files, self.other)
        self.git("push", "-q", "origin", "main", at=self.other)
        self.git("fetch", "-q", "--all")
        return commit

    def land(self, branch, how="--squash"):
        """A branch of this clone lands in main as it stands."""
        self.git("push", "-q", "origin", branch)
        self.git("fetch", "-q", "origin", at=self.other)
        self.git("merge", "-q", how, f"origin/{branch}", *(["-m", "landed"] if how == "--no-ff" else []), at=self.other)
        if how == "--squash":
            self.git("commit", "-q", "-m", "landed", at=self.other)
        self.git("push", "-q", "origin", "main", at=self.other)
        self.git("fetch", "-q", "--all")

    def merge(self, branch="origin/main", *how):
        self.git("merge", "-q", "--no-ff", "--no-edit", branch, *how)
        return self.git("rev-parse", "HEAD")

    def settle(self, files, *how):
        """Merge main by hand, so that these files are as given here."""
        with suppress(subprocess.CalledProcessError):  # It stops where both sides changed something.
            self.git("merge", "-q", "--no-ff", "--no-commit", "origin/main", *how)
        return self.commit(files)

    def record(self, commit):
        """Record the plan's section with a commit, as one that was checked elsewhere."""
        code, payload = invoke(self.forge, self.capsys, "implement-record-section", "--sections-dir", str(self.planning / "sections"),
                               "--target-dir", str(self.here), "--section", SECTION, "--commit", commit, "--review-status", "pass",
                               "--flight", "off", "--verification-source", "attestation", "--verification-outcome", "passed",
                               "--verification", "Checked elsewhere", *MANUAL_WAIVER)
        assert code == 0, payload

    def setup(self):
        return setup(self.forge, self.capsys, self.planning, self.here)

    def rules(self):
        """What the rules check reads at Finish."""
        code, payload = invoke(self.forge, self.capsys, "rules", "select", "--target-dir", str(self.here),
                               "--planning-dir", str(self.planning), "--stage", "finish")
        assert code == 0, payload
        return payload

    def scan(self, *args):
        return scan(self.forge, self.capsys, self.planning, self.here, *args)[1]

    def flagged(self, *args):
        """The kind of each flag and the test that its line names."""
        return sorted(" ".join([flag["kind"], *re.findall(r"(?<=')\w+(?=')|\w+(?=\(\))", flag["text"])])
                      for flag in self.scan(*args)["flags"])


@pytest.fixture(scope="module")
def begun(tmp_path_factory):
    folder = tmp_path_factory.mktemp("begun")
    Project(None, None, folder).begin()
    return folder


@pytest.fixture
def project(forge, capsys, tmp_path, begun):
    if git_version(begun / "here") < [2, 43]:
        pytest.skip("Git before 2.43 cannot merge again as this needs, and then the scan leaves nothing out.")
    shutil.copytree(begun, tmp_path, dirs_exist_ok=True)
    return Project(forge, capsys, tmp_path)


@pytest.mark.parametrize("start", ["main", "branch", "uncommitted"])
def test_what_a_merge_of_main_brought_in_is_not_flagged(project, start):
    if start == "branch":  # Setup's commit is one that main never had.
        project.commit({"tests/test_before.py": suite("before", skipped=["before"])})
    if start == "uncommitted":
        project.write({"tests/test_shared.py": shared("first")})
    config = project.setup()
    assert ("base_tree" in config) == (start == "uncommitted")
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_theirs.py": THEIRS, "tests/test_shared.py": suite("first", "second", "third")})
    project.merge()
    report = project.scan()
    assert report["success"] and report["flags"] == [] and report["base"] == config["base_commit"], report
    assert project.forge.integrity.postflight_report(project.planning, project.here)["success"]
    project.write({"tests/test_ours.py": OURS})
    assert project.flagged() == ["test-skip ours"]


def test_the_scan_says_what_it_left_out(project):
    project.setup()
    project.git("switch", "-q", "-c", "side")
    project.commit({"src/side.py": "side = 1\n"})
    project.git("switch", "-q", "work")
    project.commit({"src/app.py": "value = 2\n"})
    assert "note" not in project.scan()
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    project.merge("side")  # No merge of main, so the count leaves it out.
    newest = project.lands({"tests/test_shared.py": shared("last").replace("assert first()", "first()").replace("assert third()", "third()")})
    project.merge()
    assert project.scan()["note"] == f"Left out what 2 merges of origin/main brought in, up to {newest[:12]}: 3 flags."


@pytest.mark.parametrize("landed", [False, True], ids=["open", "landed"])
@pytest.mark.parametrize(("kind", "ours", "theirs"), [
    ("test-skip", shared("first"), shared("first", "last")),
    ("assertion-removed", shared().replace("assert first() == 1", "first()"),
     shared().replace("assert first() == 1", "first()").replace("assert last() == 1", "last()"))])
def test_a_flag_the_branch_caused_stays_where_main_changed_the_same_file(project, kind, ours, theirs, landed):
    project.setup()
    project.commit({"tests/test_shared.py": ours})
    if landed:
        project.land("work")
        project.lands({"tests/test_shared.py": theirs})
    else:
        project.lands({"tests/test_shared.py": theirs.replace(ours.partition("def test_second")[0], shared().partition("def test_second")[0])})
    project.merge()
    assert project.flagged() == [f"{kind} first"]


def test_taking_back_what_main_put_right_is_flagged(project):
    project.lands({"tests/test_shared.py": shared("second")})
    project.merge()
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_shared.py": shared(), "tests/test_theirs.py": THEIRS})
    project.merge()
    assert project.flagged() == []
    project.commit({"tests/test_shared.py": shared("second")})
    assert project.flagged() == ["test-skip second"]
    assert project.scan()["note"].endswith(": 1 flag.")


@pytest.mark.parametrize(("older", "edited"), [([], False), (["third"], False), ([], True), (["third"], True)],
                         ids=["new", "older too", "edited before", "edited before, older too"])
def test_taking_back_what_main_put_right_is_flagged_beside_an_equal_skip(project, older, edited):
    takes = "def test_second():", "def test_second(tmp_path):"
    ours = bare("second", "last", *older).replace(*takes)
    project.lands({"tests/test_shared.py": bare("second")})
    project.merge()
    if older or edited:
        project.commit({"tests/test_shared.py": bare("second", *older).replace(takes[0], takes[edited])})
    project.setup()
    project.commit({"tests/test_shared.py": ours})
    project.lands({"tests/test_shared.py": shared()})
    project.settle({"tests/test_shared.py": ours})
    assert [ours.splitlines()[flag["line"]] for flag in project.scan()["flags"]] == ["def test_second(tmp_path):", "def test_last():"]


MINE, LATE = "\n\ndef test_mine():\n    assert mine() == 1\n", "\n\n@pytest.mark.skip(reason='late')\ndef test_late():\n    assert late() == 1\n"
FIRM = shared().replace("second() == 1", "second() == 2")
TAKES_A_FOLDER = ("def test_first():", "def test_first(tmp_path):")
BARE = "\n\n@pytest.mark.skip\ndef test_{0}():\n    assert {0}() == 1\n"


@pytest.mark.parametrize(("ours", "theirs", "merged", "flags"), [
    (shared().replace("second() == 1", "second()"), FIRM, "ours", ["assertion-loosened second"]),
    (shared().replace("second() == 1", "second()"), FIRM, "theirs", []),
    (FIRM, shared().replace("second() == 1", "second()"), "theirs", []),
    (shared() + MINE, shared() + LATE, shared() + MINE + LATE, []),
    (shared() + MINE, shared() + LATE + MINE.replace("mine", "later"), "ours", ["assertion-removed later"]),
    (FIRM, None, "theirs", [])],
    ids=["ours loosened", "ours loosened, theirs kept", "theirs loosened", "both kept", "theirs dropped", "theirs deleted"])
def test_a_clash_is_judged_by_what_the_merge_made_of_mains_side(project, ours, theirs, merged, flags):
    project.setup()
    project.commit({"tests/test_shared.py": ours})
    project.lands({"tests/test_shared.py": theirs, "tests/test_theirs.py": THEIRS})
    project.settle({"tests/test_shared.py": {"ours": ours, "theirs": theirs}.get(merged, merged)})
    assert project.flagged() == flags


def test_what_a_clash_dropped_of_main_is_flagged_beside_what_landed(project):
    project.setup()
    project.commit({"tests/test_shared.py": shared("first")})
    project.land("work")
    project.commit({"tests/test_shared.py": shared("first") + MINE})
    project.lands({"tests/test_shared.py": shared("first") + LATE + MINE.replace("mine", "later")})
    project.settle({"tests/test_shared.py": shared("first") + MINE})
    assert project.flagged() == ["assertion-removed later", "test-skip first"]


@pytest.mark.parametrize(("before", "theirs", "merged"), [
    (FIRM, shared().replace("second() == 1", "second()"), shared().replace("second() == 1", "second()")),
    *((text, shared().replace("def test_second():", "def test_second(tmp_path):"), text.replace("def test_second():", "def test_second(tmp_path):"))
      for text in (shared("second"), shared().replace("second() == 1", "second()"), shared().replace("    assert second() == 1", "    second()")))],
    ids=["theirs loosened", "skip kept", "loosened line kept", "lost line kept"])
@pytest.mark.parametrize("committed", [True, False], ids=["committed", "uncommitted"])
def test_a_clash_with_work_from_before_the_setup_is_no_new_flag(project, before, theirs, merged, committed):
    project.write({"tests/test_shared.py": before})
    if committed:
        project.commit({})
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_shared.py": theirs})
    project.settle({"tests/test_shared.py": merged})
    assert project.flagged() == []


def lost(project, *names):
    """The id of the one flag for the lines that the shared tests lost."""
    lines = "".join(f"-    assert {name}() == 1\n" for name in names)
    [flag] = project.forge.integrity.scan_diff("diff --git a/tests/test_shared.py b/tests/test_shared.py\n--- a/tests/test_shared.py\n"
                                               f"+++ b/tests/test_shared.py\n@@ -1,{len(names) + 1} +1,1 @@\n import pytest\n{lines}")
    return flag["id"]


@pytest.mark.parametrize("nearby", [False, True], ids=["elsewhere", "where it was"])
def test_a_line_lost_before_the_setup_hides_no_equal_one_of_main_that_a_clash_dropped(project, nearby):
    before = shared().replace("assert second() == 1", "second()")
    project.commit({"tests/test_shared.py": before})
    project.setup()
    project.commit({"tests/test_shared.py": before + MINE})
    theirs = shared().replace("def test_second():", "def test_second(tmp_path):") if nearby else shared()
    project.lands({"tests/test_shared.py": theirs + "\n\ndef test_again():\n    assert again() == 1\n    assert second() == 1\n"})
    project.settle({"tests/test_shared.py": before + MINE})
    assert [flag["id"] for flag in project.scan()["flags"]] == [lost(project, "second")]  # Of two that are gone, one went before.


def test_taking_back_what_main_put_right_is_flagged_beside_an_equal_skip_that_clashed_too(project):
    ours = shared("second", "third").replace("(reason='second')", "").replace("(reason='third')", "").replace("def test_second():", "def test_second(tmp_path):")
    project.lands({"tests/test_shared.py": bare("second")})
    project.merge()
    project.commit({"tests/test_shared.py": ours})
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_shared.py": shared().replace("def test_third():", "def test_third(tmp_path):")})
    settled = "import os\n" + ours.replace("def test_third():", "def test_third(tmp_path):")
    project.settle({"tests/test_shared.py": settled})
    assert [settled.splitlines()[flag["line"]] for flag in project.scan()["flags"]] == ["def test_second(tmp_path):"]


def test_a_check_that_main_added_is_flagged_when_it_goes_beside_an_equal_one_lost_before_the_setup(project):
    lost_before = shared().replace("assert second() == 1", "second()").replace("def test_last():", "def test_last(tmp_path):")
    project.commit({"tests/test_shared.py": lost_before})
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_shared.py": shared().replace("def test_last():", "def test_last():\n    assert second() == 1")})
    project.settle({"tests/test_shared.py": lost_before})
    assert [flag["id"] for flag in project.scan()["flags"]] == [lost(project, "second")]


@pytest.mark.parametrize("how", ["--squash", "--no-ff"])
@pytest.mark.parametrize("edits", ["committed", "uncommitted"])
def test_a_check_that_main_added_is_flagged_when_it_goes_beside_an_equal_one_lost_before_the_setup_that_landed(project, edits, how):
    lost_before = {"tests/test_shared.py": shared().replace("assert second() == 1", "second()").replace("def test_last():", "def test_last(tmp_path):")}
    (project.commit if edits == "committed" else project.write)(lost_before)
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.land("work", how)
    project.lands({name: text.replace("def test_last(tmp_path):", "def test_last(tmp_path):\n    assert second() == 1") for name, text in lost_before.items()})
    project.settle(lost_before)
    project.commit({**lost_before, "src/app.py": "value = 3\n"})
    assert [flag["id"] for flag in project.scan()["flags"]] == [lost(project, "second")]


def test_a_check_that_main_added_is_flagged_when_it_goes_beside_equal_ones_of_before_and_since_the_setup_that_landed(project):
    again = "\n\ndef test_again():\n    assert second() == 1\n"
    project.lands({"tests/test_shared.py": shared() + again})
    project.merge()
    ours = shared().replace("assert second() == 1", "second()").replace("def test_last():", "def test_last(tmp_path):")
    project.commit({"tests/test_shared.py": ours + again})
    project.setup()
    ours += again.replace("assert ", "")
    project.commit({"tests/test_shared.py": ours})
    project.land("work")
    project.lands({"tests/test_shared.py": ours.replace("def test_last(tmp_path):", "def test_last(tmp_path):\n    assert second() == 1")})
    project.settle({"tests/test_shared.py": ours})
    project.commit({"tests/test_shared.py": ours, "src/app.py": "value = 3\n"})
    assert [flag["id"] for flag in project.scan()["flags"]] == [lost(project, "second", "second")]


def test_a_check_that_main_added_is_flagged_when_it_goes_beside_an_equal_one_that_came_back(project):
    lost_before = shared().replace("assert second() == 1", "second()").replace("def test_last():", "def test_last(tmp_path):")
    project.commit({"tests/test_shared.py": lost_before})
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    added, clash = ("def test_last():", "def test_last():\n    assert second() == 1"), ("def test_second():", "def test_second(tmp_path):")
    project.lands({"tests/test_shared.py": shared().replace(*added).replace(*clash)})
    project.settle({"tests/test_shared.py": shared().replace("def test_last():", "def test_last(tmp_path):").replace(*clash)})
    assert [flag["id"] for flag in project.scan()["flags"]] == [lost(project, "second")]


def test_a_check_that_main_added_is_flagged_when_it_goes_beside_equal_ones_lost_before_and_since_the_setup(project):
    again = "\n\ndef test_again():\n    assert second() == 1\n"
    project.lands({"tests/test_shared.py": shared() + again})
    project.merge()
    ours = shared().replace("assert second() == 1", "second()").replace("def test_last():", "def test_last(tmp_path):")
    project.commit({"tests/test_shared.py": ours + again})
    project.setup()
    project.commit({"tests/test_shared.py": ours + again.replace("assert ", "")})
    added, clash = ("def test_last():", "def test_last():\n    assert second() == 1"), ("def test_second():", "def test_second(tmp_path):")
    project.lands({"tests/test_shared.py": shared().replace(*added).replace(*clash) + again})
    project.settle({"tests/test_shared.py": ours.replace(*clash) + again.replace("assert ", "")})
    assert [flag["id"] for flag in project.scan()["flags"]] == [lost(project, "second", "second")]


def test_what_was_so_before_the_setup_is_not_new_where_main_shares_no_commit(project):
    project.git("switch", "-q", "--orphan", "alone")
    project.commit({"tests/test_shared.py": shared("second")})
    project.setup()
    project.commit({"tests/test_new.py": suite("new", skipped=["new"])})
    project.settle({"tests/test_shared.py": shared("second")}, "--allow-unrelated-histories")
    assert project.flagged() == ["test-skip new"]
    assert project.scan()["note"].startswith("Left out what 1 merge of origin/main brought in, up to ")


def test_taking_back_what_main_put_right_is_flagged_also_once_an_equal_skip_from_before_the_setup_went(project):
    ours = shared("second", "third").replace("(reason='second')", "").replace("(reason='third')", "").replace("def test_second():", "def test_second(tmp_path):")
    project.lands({"tests/test_shared.py": bare("second")})
    project.merge()
    project.commit({"tests/test_shared.py": ours})
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_shared.py": shared().replace("def test_third():", "def test_third(tmp_path):")})
    settled = ours.replace("@pytest.mark.skip\ndef test_third():", "def test_third(tmp_path):")
    project.settle({"tests/test_shared.py": settled})
    assert [settled.splitlines()[flag["line"]] for flag in project.scan()["flags"]] == ["def test_second(tmp_path):"]


def test_a_line_lost_before_the_setup_is_no_new_one_beside_an_equal_one_that_went_since(project):
    takes, tests = ("def test_ready():", "def test_ready(tmp_path):", 1), suite("ready", "total", "ready")
    project.lands({"tests/test_shared.py": tests})
    project.merge()
    project.commit({"tests/test_shared.py": tests.replace("assert ready", "ready", 1)})
    project.setup()
    project.commit({"tests/test_shared.py": tests.replace("assert ", "")})
    project.lands({"tests/test_shared.py": tests.replace(*takes)})
    project.settle({"tests/test_shared.py": tests.replace("assert ", "").replace(*takes)})
    assert [flag["id"] for flag in project.scan()["flags"]] == [lost(project, "total", "ready")]


def test_what_main_added_where_the_branch_had_edited_before_the_setup_is_flagged_when_it_goes(project):
    before = shared().replace("def test_second():", "def test_second(tmp_path):")
    project.commit({"tests/test_shared.py": before})
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_shared.py": shared().replace("def test_second():", "def test_second():\n    assert ready()")})
    project.settle({"tests/test_shared.py": before})
    assert project.flagged() == ["assertion-removed ready"]


def test_a_skip_from_before_the_setup_hides_no_equal_one_that_landed(project):
    def taking_a_folder(text):
        return re.sub(r"def test_(second|last)\(\)", r"def test_\1(tmp_path)", text)

    project.commit({"tests/test_shared.py": bare("second")})
    project.setup()
    project.commit({"tests/test_shared.py": bare("second", "last")})
    project.lands({"tests/test_shared.py": bare("last")})
    project.lands({"tests/test_shared.py": taking_a_folder(bare("last"))})
    merged = taking_a_folder(bare("second", "last"))
    project.settle({"tests/test_shared.py": merged})
    assert [merged.splitlines()[flag["line"]] for flag in project.scan()["flags"]] == ["def test_last(tmp_path):"]


@pytest.mark.parametrize("way", ["--squash", "--no-ff", "in a merge", "built elsewhere"])
def test_work_that_landed_in_main_still_counts(project, way):
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_theirs.py": THEIRS})
    if way == "in a merge":
        project.settle({"tests/test_ours.py": OURS})
    else:
        project.merge()
    if way == "built elsewhere":  # By a teammate, who landed it.
        project.record(project.lands({"tests/test_ours.py": OURS}))
    else:
        if way != "in a merge":
            project.commit({"tests/test_ours.py": OURS})
        project.land("work", "--squash" if way == "--squash" else "--no-ff")
        assert project.flagged() == ["test-skip ours"]
    project.commit({"src/more.py": "more = 1\n"})
    project.lands({"tests/test_shared.py": shared("last")})
    project.merge()
    assert project.flagged() == ["test-skip ours"]
    assert project.scan()["note"].endswith(": 2 flags.")


@pytest.mark.parametrize("lands", ["with the rest", "by itself", "before its merge"])
@pytest.mark.parametrize(("root", "updated"), [("setup", False), ("work", False), ("work", True)], ids=["from the setup", "from the work", "with newer main"])
def test_what_an_agent_of_the_plan_built_apart_still_counts_once_it_landed(project, root, updated, lands):
    project.setup()
    project.git("branch", "apart")
    project.commit({"src/app.py": "value = 2\n"})
    project.git("switch", "-q", *(["-C"] if root == "work" else []), "apart")
    project.commit({"tests/test_ours.py": OURS})
    project.lands({"tests/test_theirs.py": THEIRS})
    if updated:
        project.merge()
    project.git("switch", "-q", "work")
    if lands == "before its merge":
        project.land("apart")
    project.merge("apart")
    if lands == "with the rest":
        project.land("work")
    elif lands == "by itself":
        project.land("apart", "--no-ff")
    project.lands({"tests/test_shared.py": shared("last")})
    project.merge()
    assert project.flagged() == ["test-skip ours"]
    assert project.scan()["note"].endswith(": 2 flags.")


@pytest.mark.parametrize("merges", [0, 2], ids=["only through main", "twice"])
def test_what_an_agent_built_on_the_branchs_work_counts_however_it_came(project, merges):
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.git("branch", "apart")
    if not merges:  # Main has what the agent began on.
        project.land("work", "--no-ff")
    for files in ({"src/apart.py": "apart = 1\n"}, {"tests/test_ours.py": OURS}):
        project.git("switch", "-q", "apart")
        project.commit(files)
        project.git("switch", "-q", "work")
        if merges:
            project.merge("apart")
    project.land(*(["work"] if merges else ["apart", "--no-ff"]))
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    assert project.flagged() == ["test-skip ours"]


def test_agents_branches_that_were_merged_at_once_count_once_they_landed(project):
    project.setup()
    project.lands({"src/theirs.py": "value = 1\n"})
    project.git("switch", "-q", "-c", "side", "origin/main")
    project.commit({"src/side.py": "side = 1\n"})
    for name in ("new", "more"):
        project.git("switch", "-q", "-c", name, "main")
        project.commit({f"tests/test_{name}.py": suite(name, skipped=[name])})
    project.git("switch", "-q", "work")
    project.commit({"src/app.py": "value = 2\n"})
    project.merge("side", "new", "more")
    project.land("work")
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    assert project.flagged() == ["test-skip more", "test-skip new"]


def test_a_branch_that_was_merged_into_work_on_main_itself_keeps_its_flags(project):
    project.git("switch", "-q", "main")
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.git("push", "-q", "origin", "main")
    project.git("switch", "-q", "-c", "apart")
    project.commit({"tests/test_ours.py": OURS})
    project.git("switch", "-q", "main")
    project.merge("apart")
    project.git("push", "-q", "origin", "main")
    project.git("pull", "-q", "origin", "main", at=project.other)
    project.commit({"src/app.py": "value = 3\n"})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    assert project.flagged() == ["test-skip ours"]
    assert project.scan()["note"].endswith(": 1 flag.")


@pytest.mark.parametrize(("name", "before", "after"), [
    ("tests/test_shared.py", shared(), shared().replace("assert first() == 1", "first()")),
    ("jest.config.js", limits("branches: 90", "functions: 90"), limits("functions: 90"))], ids=["assertion", "limit"])
def test_what_went_counts_once_though_main_moved_its_line(project, name, before, after):
    project.lands({name: before, "src/theirs.py": "value = 1\n"})
    project.merge()
    project.setup()
    project.commit({name: after})
    project.lands({name: f"\n\n{before}"})
    project.merge()
    assert len(project.scan()["flags"]) == 1
    assert project.scan()["note"].endswith(": 0 flags.")


@pytest.mark.parametrize("landed", [False, True], ids=["open", "landed"])
def test_a_flag_of_the_branch_makes_no_line_of_main_its_own(project, landed):
    project.setup()
    project.commit({"tests/test_shared.py": shared("first")})
    if landed:
        project.land("work")
    theirs = shared("first").replace(*TAKES_A_FOLDER) if landed else shared()
    project.commit({"tests/test_shared.py": shared("first") + MINE})
    project.lands({"tests/test_shared.py": theirs + LATE})
    project.settle({"tests/test_shared.py": (theirs if landed else shared("first")) + MINE + LATE})
    assert project.flagged() == ["test-skip first"]


def test_what_an_agent_took_back_itself_is_not_the_branchs(project):
    project.setup()
    project.git("switch", "-q", "-c", "apart")
    project.commit({"tests/test_ours.py": OURS})
    project.commit({"tests/test_ours.py": suite("ours")})
    project.git("switch", "-q", "work")
    project.commit({"src/app.py": "value = 2\n"})
    project.merge("apart")
    project.lands({"tests/test_ours.py": OURS})
    project.merge()
    assert project.flagged() == []


@pytest.mark.parametrize("how", ["--squash", "--no-ff"])
def test_what_the_branch_did_while_it_merged_others_still_counts_once_it_landed(project, how):
    project.git("branch", "side")
    project.commit({"src/app.py": "value = 2\n"})
    project.setup()
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    project.git("switch", "-q", "side")
    project.commit({"tests/test_shared.py": shared("last")})
    project.git("switch", "-q", "work")
    project.git("merge", "-q", "--no-ff", "--no-commit", "side")
    project.commit({"tests/test_ours.py": OURS})
    assert project.flagged() == ["test-skip last", "test-skip ours"]
    project.land("work", how)
    project.lands({"src/theirs.py": "value = 1\n"})
    project.merge()
    assert project.flagged() == ["test-skip last"] * (how == "--no-ff") + ["test-skip ours"]  # One merge brought both.


@pytest.mark.parametrize("recorded", ["apart", "origin/main"], ids=["at its update from main", "at its merge into main"])
def test_a_section_that_a_teammate_recorded_at_a_merge_counts_without_main(project, recorded):
    project.setup()
    project.git("switch", "-q", "-c", "apart")
    project.commit({"tests/test_ours.py": OURS})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    project.git("switch", "-q", "work")
    project.land("apart", "--no-ff")
    project.record(project.git("rev-parse", recorded))
    project.commit({"src/app.py": "value = 2\n"})
    project.merge()
    assert project.flagged() == ["test-skip ours"]


def test_a_plan_that_goes_on_from_main_keeps_the_flags_of_what_landed(project):
    project.commit({"docs/plan.md": "# Plan\n"})
    project.setup()
    project.commit({"tests/test_ours.py": OURS})
    project.land("work", "--no-ff")
    project.git("switch", "-q", "-c", "next", "origin/main")
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    assert project.flagged() == ["test-skip ours"]


@pytest.mark.parametrize(("name", "ours", "later", "flags"), [
    ("shared", shared("first"), shared("first").replace(*TAKES_A_FOLDER), ["test-skip first"]),
    ("shared", shared() + LATE, shared() + LATE + MINE, ["test-skip late"]),
    ("new", suite("new", skipped=["new"]), suite("new", "more", skipped=["new"]), ["test-skip new"]),
    ("shared", shared("first"), None, [])], ids=["beside it", "after it", "in a new file", "deleted"])
@pytest.mark.parametrize("builder", ["here", "elsewhere"])
def test_work_that_landed_still_counts_where_main_built_on_it(project, builder, name, ours, later, flags):
    path = f"tests/test_{name}.py"
    project.setup()
    if builder == "elsewhere":
        project.record(project.lands({path: ours}))
    else:
        project.commit({path: ours})
        project.land("work")
    project.commit({"tests/test_ours.py": suite("ours") + MINE})
    project.lands({path: later, "tests/test_ours.py": suite("ours") + LATE.replace("late", "other"), "tests/test_theirs.py": THEIRS})
    project.settle({path: later, "tests/test_ours.py": suite("ours") + MINE + LATE.replace("late", "other")})  # Only this clash is new to main.
    assert project.flagged() == flags


@pytest.mark.parametrize(("ours", "flag"), [
    (shared("first"), "test-skip first"),
    (shared().replace("    assert first() == 1\n", "    first()\n"), "assertion-removed first")])
def test_work_that_landed_over_newer_main_still_counts_where_main_built_on_it(project, ours, flag):
    firm = "third() == 1", "third() == 3"
    later = ours.replace(*firm).replace(*TAKES_A_FOLDER)
    project.setup()
    project.commit({"tests/test_shared.py": ours})
    project.lands({"tests/test_shared.py": shared().replace(*firm)})
    project.land("work")  # Main never had this file as the branch left it.
    project.lands({"tests/test_shared.py": later})
    project.settle({"tests/test_shared.py": later})
    assert project.flagged() == [flag]


def apart(text):
    """Each test of a file in a file of its own."""
    head, *tests = text.split("\n\n\n")
    return {f"tests/test_{re.search(r'def test_(.*)[(]', test)[1]}.py": f"{head}\n\n\n{test.rstrip()}\n" for test in tests}


SKIPPED, LOOSE, LOST = shared("first"), shared().replace("first() == 1", "first()"), shared().replace("assert first() == 1", "first()")
OTHERS, EDITED = suite("second", "third", "last"), BARE.format("first").replace("skip", "skip(reason='first')").replace(*TAKES_A_FOLDER)


@pytest.mark.parametrize(("ours", "later", "flag"), [
    (SKIPPED, {"tests/test_shared.py": SKIPPED.replace("reason='first'", "'first'")}, "test-skip first"),
    (SKIPPED, {"tests/test_shared.py": None, "tests/test_moved.py": SKIPPED.replace(*TAKES_A_FOLDER)}, "test-skip first"),
    (SKIPPED, {"tests/test_shared.py": None, "tests/test_moved.py": SKIPPED.replace("reason='first'", "'first'")}, "test-skip first"),
    (SKIPPED, {"tests/test_shared.py": None, **apart(SKIPPED)}, "test-skip first"),
    (SKIPPED, {"tests/test_shared.py": None, **apart(SKIPPED.replace(*TAKES_A_FOLDER))}, "test-skip first"),
    (SKIPPED, {"tests/test_shared.py": OTHERS + EDITED}, "test-skip first"),
    (SKIPPED, {"tests/test_shared.py": OTHERS, "tests/test_ours.py": suite("ours") + EDITED}, "test-skip first"),
    (SKIPPED, {"tests/test_shared.py": OTHERS, "tests/test_ours.py": suite("ours") + EDITED.replace("reason='first'", "'first'")}, "test-skip first"),
    (LOOSE, {"tests/test_shared.py": LOOSE.replace("assert first()", "assert first(), 'first'")}, "assertion-loosened first first"),
    (LOOSE, {"tests/test_shared.py": None, "tests/test_moved.py": LOOSE.replace("assert first()", "assert first(), 'first'")}, "assertion-loosened first first"),
    (LOOSE, {"tests/test_shared.py": suite("second", "third", "last"), "tests/test_moved.py": suite("first").replace("first() == 1", "first()")},
     "assertion-removed first"),
    (LOOSE, {"tests/test_shared.py": None, **apart(LOOSE)}, "test-deleted"),
    (LOST, {"tests/test_shared.py": LOST.replace("    first()", "    first()  # Needs no answer.")}, "assertion-removed first"),
    (LOST, {"tests/test_shared.py": None, **apart(LOST)}, "test-deleted")],
    ids=["skip reworded", "skip in a moved file", "skip reworded in a moved file", "skip moved", "skip moved and its test changed", "skip moved down",
         "skip moved to an old file", "skip moved to an old file and reworded", "loosened and reworded", "loosened and reworded in a moved file", "loosened and moved", "loosened and split",
         "lost beside a comment", "lost and split"])
def test_a_flag_that_landed_stays_where_main_changed_more_than_the_lines_around_it(project, ours, later, flag):
    project.setup()
    project.commit({"tests/test_shared.py": ours})
    project.land("work")
    project.lands({"tests/test_theirs.py": THEIRS, **later})
    project.settle(later)
    assert project.flagged() == [flag]
    assert project.scan()["note"].endswith(": 1 flag.")


@pytest.mark.parametrize(("suffix", "test", "skip", "below"), [
    ("py", "@pytest.mark.parametrize('n', [1])\ndef test_first(n):\n    assert first() == n\n", "@pytest.mark.skip\n", "@pytest.mark.parametrize('n', [1"),
    ("py", "def test_first():\n    value = first()\n    assert value == 1\n", "    pytest.skip('first')\n", "    assert value == 1"),
    ("go", "func TestFirst(t *testing.T) {\n\tvalue := first()\n\tcheck(t, value, 1)\n}\n", '\tt.Skip("first")\n', "\tcheck(t, value, 1"),
    ("js", "function first(x) {\n  return x;\n}\n", "// eslint-disable-next-line complexity\n", "function first(x")],
    ids=["above another marker", "called in its test", "called in a Go test", "above a function"])
def test_a_marker_that_landed_stays_where_main_moved_its_lines_and_changed_the_one_below(project, suffix, test, skip, below):
    old, new = f"tests/old_test.{suffix}", f"tests/new_test.{suffix}"
    others = test.replace("irst", "econd")
    project.lands({old: test + "\n\n" + others, new: others.replace("econd", "ast")})
    project.merge()
    project.setup()
    project.commit({old: test.replace(below, skip + below) + "\n\n" + others})
    project.land("work")
    later = {old: others, new: others.replace("econd", "ast") + "\n\n" + test.replace(below, skip + below + ", 2")}
    project.lands(later)
    project.settle(later)
    assert [(flag["kind"], flag["path"], flag["text"]) for flag in project.scan()["flags"]] == [("suppression" if suffix == "js" else "test-skip", new, skip.strip())]


def test_a_skip_that_the_branch_moved_before_it_landed_stays_where_main_changed_its_test(project):
    project.setup()
    project.commit({"tests/test_shared.py": SKIPPED})
    project.lands({"src/theirs.py": "value = 1\n"})
    project.merge()
    project.commit({"tests/test_shared.py": OTHERS, "tests/test_ours.py": suite("ours", "first", skipped=["first"])})
    project.land("work")
    later = {"tests/test_ours.py": suite("ours", "first", skipped=["first"]).replace(*TAKES_A_FOLDER)}
    project.lands(later)
    project.settle(later)
    assert project.flagged() == ["test-skip first"]


def test_a_test_that_the_branch_moved_is_not_lost_where_main_changed_it(project):
    project.setup()
    project.commit({"tests/test_shared.py": suite("first", "second", "third"), "tests/test_moved.py": suite("last")})
    project.land("work")
    later = {"tests/test_moved.py": suite("last").replace("def test_last():", "def test_last(tmp_path):"), "tests/test_theirs.py": THEIRS}
    project.lands(later)
    project.settle(later)
    assert project.flagged() == []


def test_a_line_of_main_that_won_over_the_same_kind_of_line_may_be_the_branchs(project):
    theirs = shared("first").replace("reason='first'", "reason='theirs'")
    project.setup()
    project.commit({"tests/test_shared.py": shared("first")})
    project.lands({"tests/test_shared.py": theirs})
    project.settle({"tests/test_shared.py": theirs + MINE})
    project.land("work")
    project.lands({"src/theirs.py": "value = 1\n"})
    project.merge()
    assert project.flagged() == ["test-skip theirs"]


def test_work_that_landed_from_a_merge_still_counts_where_main_built_on_it(project):
    firm = "third() == 1", "third() == 3"
    project.setup()
    project.commit({"tests/test_shared.py": shared("first")})
    project.lands({"tests/test_shared.py": shared().replace(*firm)})
    project.merge()
    project.land("work")
    later = shared("first").replace(*firm).replace(*TAKES_A_FOLDER)
    project.lands({"tests/test_shared.py": later})
    project.settle({"tests/test_shared.py": later})
    assert project.flagged() == ["test-skip first"]


def test_work_that_landed_is_taken_back_from_its_last_step_on(project):
    def with_first(line):
        return shared().replace("assert first() == 1", line)

    project.setup()
    project.commit({"tests/test_shared.py": with_first("first()")})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    project.commit({"tests/test_shared.py": with_first("assert first()")})
    project.land("work")
    project.lands({"src/theirs.py": "value = 1\n"})
    project.merge()
    assert project.flagged() == ["assertion-loosened first"]


@pytest.mark.parametrize("mover", ["main", "branch"])
def test_work_that_landed_still_counts_after_its_file_moved(project, mover):
    project.setup()
    project.commit({"tests/test_ours.py": OURS, "tests/test_shared.py": shared().replace("    assert first() == 1\n", "    first()\n"),
                    "tests/test_new.py": suite("new", skipped=["new"])})
    project.land("work")
    if mover == "main":
        project.git("pull", "-q", "origin", "main", at=project.other)
    project.lands({"tests/test_theirs.py": THEIRS, "tests/test_gone.py": suite("gone")})
    project.merge()
    where = project.other if mover == "main" else project.here
    for name in ("ours", "shared", "new"):
        project.git("mv", f"tests/test_{name}.py", f"tests/test_moved_{name}.py", at=where)
    if mover == "main":
        project.lands({"src/theirs.py": "value = 1\n"})
        project.settle({"tests/test_new.py": None})
    else:
        project.commit({"src/app.py": "value = 3\n"})
    assert project.flagged() == ["assertion-removed first", "test-skip new", "test-skip ours"]
    assert {flag["path"] for flag in project.scan()["flags"]} == {f"tests/test_moved_{name}.py" for name in ("new", "ours", "shared")}


def test_a_plan_that_lands_in_parts_keeps_the_flags_of_each(project):
    project.setup()
    project.commit({"tests/test_ours.py": OURS})
    project.land("work")
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    project.commit({"tests/test_shared.py": shared("second")})
    project.land("work")
    project.lands({"tests/test_theirs.py": suite("theirs", "more", skipped=["theirs", "more"])})
    project.merge()
    project.commit({"tests/test_new.py": suite("new", skipped=["new"])})
    assert project.flagged() == ["test-skip new", "test-skip ours", "test-skip second"]


@pytest.mark.parametrize("way", ["as it was", "with newer main", "begun with the plan", "begun on newer main"])
def test_another_pull_request_merged_here_counts_until_it_lands(project, way):
    project.git("branch", "side")
    project.commit({"src/app.py": "value = 2\n"})
    project.setup()
    if way == "begun with the plan":
        project.git("branch", "-f", "side")
    project.commit({"tests/test_ours.py": OURS})
    project.lands({"tests/test_shared.py": shared("last")})
    if way == "begun on newer main":
        project.git("branch", "-f", "side", "origin/main")
    elif way != "begun with the plan":  # Else main comes along with the other.
        project.merge()
    project.git("switch", "-q", "side")
    project.commit({"tests/test_theirs.py": THEIRS})
    if way in ("with newer main", "begun with the plan"):
        project.merge()
    project.git("switch", "-q", "work")
    project.merge("side")
    assert project.flagged() == ["test-skip ours", "test-skip theirs"]
    project.land("side")
    project.merge()
    assert project.flagged() == ["test-skip ours"]


def test_two_default_branches_merged_at_once_are_both_left_out(project):
    shutil.copytree(project.folder / "remote", project.folder / "fork")
    project.git("remote", "add", "upstream", "../fork")
    project.setup()
    project.commit({"tests/test_ours.py": OURS})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.git("switch", "-q", "main")
    project.commit({"tests/test_shared.py": shared("last")})
    project.git("push", "-q", "upstream", "main")
    project.git("switch", "-q", "work")
    project.merge("origin/main", "upstream/main")
    assert project.flagged() == ["test-skip ours"]


def test_main_is_left_out_whole_where_its_lines_cross(project):
    """A merge commit in main joins what the branch has from main already and a branch that it merged itself."""
    project.git("branch", "side")
    project.commit({"src/app.py": "value = 2\n"})
    project.setup()
    project.git("switch", "-q", "side")
    project.commit({"tests/test_new.py": suite("new", skipped=["new"])})
    project.git("switch", "-q", "work")
    project.commit({"tests/test_ours.py": OURS})
    newest = project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    project.merge("side")
    project.land("side", "--no-ff")
    assert project.flagged() == ["test-skip ours"]
    assert project.scan()["note"] == f"Left out what 1 merge of origin/main brought in, up to {newest[:12]}: 2 flags."


def test_the_same_line_twice_in_a_file_needs_a_reason_each(project):
    project.setup()
    project.commit({"tests/test_shared.py": bare("last")})
    [flag] = project.scan()["flags"]
    project.scan("--justify", flag["id"], "Waits for the next release.")
    project.land("work")
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    assert project.scan()["unjustified"] == []
    project.commit({"tests/test_shared.py": bare("second", "last")})
    report = project.scan()
    assert len({flag["line"] for flag in report["flags"]}) == 2 and len(report["unjustified"]) == 1, report
    project.land("work")
    later = bare("second", "last").replace("def test_second():", "def test_second(tmp_path):")
    project.lands({"tests/test_shared.py": later})
    project.settle({"tests/test_shared.py": later})
    assert [(flag["line"], flag["id"]) for flag in project.scan()["flags"]] == [(flag["line"], flag["id"]) for flag in report["flags"]]


def test_each_lost_assertion_of_a_file_counts_whenever_it_went(project):
    def without(*names, text=None):
        for name in names:
            text = (text or shared()).replace(f"assert {name}() == 1", f"{name}()")
        return text

    project.setup()
    project.commit({"tests/test_shared.py": without("first")})
    project.write({"tests/test_shared.py": without("first", "last")})
    [both] = project.scan()["flags"]
    project.git("restore", ".")
    project.land("work")
    later = without("first").replace(*TAKES_A_FOLDER)
    project.lands({"tests/test_shared.py": later})
    project.settle({"tests/test_shared.py": later})
    for theirs in ({"src/theirs.py": "value = 1\n"}, {"tests/test_shared.py": without("third", text=later)}):
        project.lands(theirs)
        project.merge()
        project.write({"tests/test_shared.py": without("last", text=(project.here / "tests/test_shared.py").read_text())})
        [flag] = project.scan()["flags"]
        assert (flag["id"], flag["line"], flag["text"]) == (both["id"], both["line"], both["text"])
        project.git("restore", ".")


def test_a_reason_for_a_line_lost_twice_holds_after_a_merge(project):
    theirs, ours = suite("ready"), suite("ready", "total", "ready").removeprefix("import pytest\n")
    project.lands({"tests/test_new.py": theirs + ours})
    project.merge()
    project.setup()
    project.commit({"tests/test_new.py": theirs + ours.replace("assert ", "")})
    [before] = project.scan()["flags"]
    project.lands({"tests/test_new.py": theirs.replace("assert ", "") + ours, "tests/test_theirs.py": THEIRS})
    project.merge()
    [after] = project.scan()["flags"]
    assert (after["id"], after["line"]) == (before["id"], before["line"])


def test_a_reason_for_two_lost_lines_holds_where_only_one_clashes_with_main(project):
    block = "\n\n" + "".join(f"LINE_{number} = {number}\n" for number in range(50))
    ours = shared().replace("import pytest\n", "import pytest\n" + block).replace("assert second()", "second()").replace("assert last()", "last()")
    project.setup()
    project.commit({"tests/test_shared.py": ours})
    [before] = project.scan()["flags"]
    project.land("work")
    later = {"tests/test_shared.py": ours.replace("LINE_7 = 7", "LINE_7 = 8").replace("def test_last():", "def test_last(tmp_path):")}
    project.lands(later)
    project.settle(later)
    assert [flag["id"] for flag in project.scan()["flags"]] == [before["id"]]


def test_two_equal_lines_that_went_make_no_third_one_of_main_the_branchs_own(project):
    again = "\n\ndef test_again():\n    assert second() == 1\n\n\ndef test_end():\n    assert end() == 1\n"
    project.lands({"tests/test_shared.py": shared() + again})
    project.merge()
    project.setup()
    ours = (shared() + again).replace("assert second()", "second()")
    project.commit({"tests/test_shared.py": ours.replace("def test_end():", "def test_end(tmp_path):")})
    project.lands({"tests/test_shared.py": (shared() + again).replace("assert end()", "end()")})
    project.settle({"tests/test_shared.py": ours.replace("def test_end():", "def test_end(tmp_path):").replace("assert end()", "end()")})
    assert [flag["id"] for flag in project.scan()["flags"]] == [lost(project, "second", "second")]


@pytest.mark.parametrize("looser", [["functions: 50"], ["branches: 50, functions: 50"]], ids=["one gone, one lower", "both lower on one line"])
def test_each_loosened_limit_counts_where_two_stand_at_one_line(project, looser):
    project.commit({"jest.config.js": limits("branches: 90", "functions: 90")})
    project.setup()
    project.commit({"jest.config.js": limits(*looser)})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    assert project.flagged() == ["threshold-loosened", "threshold-loosened"]
    assert project.scan()["note"].endswith(": 1 flag.")


def test_a_limit_that_main_raised_and_the_branch_lowered_in_two_steps_counts(project):
    project.commit({"jest.config.js": limits("branches: 90")})
    project.setup()
    project.commit({"jest.config.js": limits("branches: 90", "lines: 80")})
    project.lands({"jest.config.js": limits("branches: 95")})
    project.settle({"jest.config.js": limits("branches: 92", "lines: 80")})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    project.commit({"jest.config.js": limits("branches: 94", "lines: 80")})
    assert [flag["text"] for flag in project.scan()["flags"]] == ["branches: 94,"]


def test_an_edit_elsewhere_hides_nothing_that_landed(project):
    ours = shared() + BARE.format("new")
    later = ours.replace("def test_new():", "def test_new(tmp_path):")
    project.setup()
    project.commit({"tests/test_shared.py": ours})
    project.land("work")
    project.lands({"tests/test_shared.py": later})
    project.settle({"tests/test_shared.py": later})
    for files in ({"tests/test_ours.py": suite("ours") + BARE.format("more")}, {"tests/test_shared.py": later + BARE.format("more")}):
        project.write(files)
        assert project.flagged() == ["test-skip", "test-skip"], files
        project.git("restore", ".")


def test_a_skip_that_main_reworded_makes_no_other_of_the_same_clash_the_branchs_own(project):
    head, _, tests = SKIPPED.partition("\n\n\n")
    later = {"tests/test_shared.py": f"{head}{BARE.format('early')}{tests}".replace("reason='first'", "'first'")}  # With no line between the two.
    project.setup()
    project.commit({"tests/test_shared.py": SKIPPED})
    project.land("work")
    project.lands(later)
    project.settle(later)
    assert project.flagged() == ["test-skip first"]


def test_a_skip_that_main_reworded_on_a_test_with_another_name_stays_beside_one_of_the_old_name(project):
    project.setup()
    project.commit({"tests/test_shared.py": SKIPPED})
    project.land("work")
    later = {"tests/test_shared.py": SKIPPED.replace("reason='first'", "'initial'").replace("def test_first", "def test_initial"),
             "tests/test_theirs.py": suite("theirs", "more") + BARE.format("first")}
    project.lands(later)
    project.settle(later)
    assert [flag["path"] for flag in project.scan()["flags"]] == ["tests/test_shared.py", "tests/test_theirs.py"]  # Either may be that skip.


def test_a_lost_line_makes_no_other_of_main_beside_it_the_branchs_own(project):
    both = "\n\ndef test_both():\n    assert one() == 1\n    assert two() == 1\n"
    project.lands({"tests/test_shared.py": shared() + both})
    project.merge()
    project.setup()
    project.commit({"tests/test_shared.py": shared() + both.replace("assert two()", "two()")})
    project.land("work")
    later = {"tests/test_shared.py": shared() + both.replace("assert one()", "one()").replace("    assert two() == 1", "    two() == 1  # Of no use.")}
    project.lands(later)
    project.settle(later)
    assert [flag["id"] for flag in project.scan()["flags"]] == [lost(project, "two")]


def test_a_skip_that_main_took_off_makes_no_other_of_main_the_branchs_own(project):
    """Neither an equal one in its file, nor one that clashes with the branch's work in a new file."""
    project.setup()
    project.commit({"tests/test_shared.py": bare("first"), "tests/test_new.py": suite("new", skipped=["new"])})
    project.land("work")
    head, _, tests = suite("new", skipped=["new"]).partition("\n\n\n")
    later = {"tests/test_shared.py": bare("third"), "tests/test_new.py": f"{head}{BARE.format('early')}\n\n{tests}".replace("reason='new'", "'new'")}
    project.lands(later)
    project.settle(later)
    assert project.flagged() == ["test-skip new"]


def test_a_skipped_test_that_the_branch_renamed_makes_no_other_of_its_file_the_branchs_own(project):
    project.setup()
    project.commit({"tests/test_shared.py": SKIPPED})
    project.lands({"src/theirs.py": "value = 1\n"})
    project.merge()
    ours = SKIPPED.replace("def test_first", "def test_initial")
    project.commit({"tests/test_shared.py": ours + MINE})
    project.lands({"tests/test_shared.py": shared() + LATE})
    project.settle({"tests/test_shared.py": ours + MINE + LATE})
    assert project.flagged() == ["test-skip first"]


def test_what_the_branch_took_back_makes_no_line_of_main_its_own(project):
    project.setup()
    project.commit({"tests/test_shared.py": shared() + BARE.format("new")})
    project.lands({"tests/test_theirs.py": suite("theirs", "more") + BARE.format("late")})
    project.merge()
    project.commit({"tests/test_shared.py": shared()})
    assert project.flagged() == []


def test_a_skip_that_stands_answers_for_no_other_of_the_same_lines(project):
    plain, called = ("\n\ndef test_{}():\n" + line + "    assert ready()\n" for line in ("", "    pytest.skip('slow')\n"))
    project.lands({"tests/test_ours.py": suite("ours") + plain.format("early"), "tests/test_shared.py": shared() + plain.format("late")})
    project.merge()
    project.setup()
    project.commit({"tests/test_ours.py": suite("ours") + called.format("early"), "tests/test_shared.py": shared() + called.format("late")})
    project.land("work")
    later = {"tests/test_ours.py": suite("ours"), "tests/test_theirs.py": suite("theirs", "more") + called.format("early").replace("ready()", "ready(1)")}
    project.lands(later)
    project.settle(later)
    assert [(flag["path"], flag["text"]) for flag in project.scan()["flags"]] == [
        ("tests/test_shared.py", "pytest.skip('slow')"), ("tests/test_theirs.py", "pytest.skip('slow')")]


@pytest.mark.parametrize("moved", ["first", "last"])
def test_a_marker_that_main_moved_counts_beside_an_equal_one_whose_line_the_branch_changed(project, moved):
    edited = "last" if moved == "first" else "first"
    ignored = {name: f"// @ts-ignore\nconst {name} = read();\n" for name in ("first", "last")}
    middle = "\nexport const value = 1;\nexport const other = 2;\n\n"
    plain = {name: text.partition("\n")[2] for name, text in ignored.items()}
    project.lands({"src/app.ts": plain["first"] + middle + plain["last"], "src/other.ts": "export const more = 3;\n"})
    project.merge()
    project.setup()
    project.commit({"src/app.ts": ignored["first"] + middle + ignored["last"]})
    project.land("work")
    left = {**ignored, moved: ""}
    later = {"src/app.ts": left["first"] + middle + left["last"], "src/other.ts": "export const more = 3;\n\n" + ignored[moved]}
    project.lands(later)
    project.settle(later)
    left[edited] = left[edited].replace("read()", "read(1)")
    project.commit({"src/app.ts": left["first"] + middle + left["last"]})
    assert [flag["path"] for flag in project.scan()["flags"]] == ["src/app.ts", "src/other.ts"]


def test_a_skipped_test_that_the_branch_moved_and_changed_makes_no_other_of_its_name_its_own(project):
    project.setup()
    project.commit({"tests/test_shared.py": bare("first")})
    project.lands({"src/theirs.py": "value = 1\n"})
    project.merge()
    project.commit({"tests/test_shared.py": None, "tests/test_moved.py": bare("first").replace(*TAKES_A_FOLDER)})
    project.lands({"tests/test_theirs.py": suite("theirs", "more") + BARE.format("first")})
    project.merge()
    assert [flag["path"] for flag in project.scan()["flags"]] == ["tests/test_moved.py"]


def test_a_pull_request_that_was_merged_here_first_is_mains_once_it_landed_there(project):
    project.lands({"docs/theirs.md": "# Theirs\n"})
    project.merge()
    project.setup()
    project.commit({"tests/test_ours.py": OURS})
    project.git("switch", "-q", "-c", "side", at=project.other)
    side = project.commit({"tests/test_theirs.py": THEIRS}, project.other)
    project.git("push", "-q", "origin", "side", at=project.other)
    project.git("fetch", "-q", "--all")
    project.merge("origin/side")
    assert project.flagged() == ["test-skip ours", "test-skip theirs"] and "note" not in project.scan()
    project.git("switch", "-q", "main", at=project.other)
    project.git("merge", "-q", "--no-ff", "--no-edit", "side", at=project.other)
    project.lands({"src/theirs.py": "value = 1\n"})
    assert project.flagged() == ["test-skip ours"]
    assert project.scan()["note"] == f"Left out what 1 merge of origin/main brought in, up to {side[:12]}: 1 flag."


def test_a_line_that_the_branch_moved_makes_no_equal_one_of_main_its_own(project):
    ignored = "import yaml  # type: ignore\n"
    project.setup()
    project.commit({"src/app.py": "value = 1\n" + ignored})
    project.lands({"src/theirs.py": "value = 1\n"})
    project.merge()
    project.commit({"src/app.py": "value = 1\n", "src/loader.py": ignored})
    project.lands({"src/theirs.py": "value = 1\n" + ignored})
    project.merge()
    assert [flag["path"] for flag in project.scan()["flags"]] == ["src/loader.py"]


@pytest.mark.parametrize("kept", ["mine", "theirs"])
def test_a_file_that_both_sides_gave_another_name_is_not_gone(project, kept):
    project.setup()
    for name, where in (("mine", project.here), ("theirs", project.other)):
        project.git("mv", "tests/test_shared.py", f"tests/test_shared_{name}.py", at=where)
    project.commit({"tests/test_ours.py": OURS})
    project.lands({"src/theirs.py": "value = 1\n"})
    project.settle({"tests/test_shared.py": None, "tests/test_shared_mine.py": None, "tests/test_shared_theirs.py": None, f"tests/test_shared_{kept}.py": shared()})
    assert project.flagged() == ["test-skip ours"]


@pytest.mark.parametrize(("recorded", "named"), [("work", str), ("work", str.upper), ("work", lambda commit: commit[:10]), ("apart", str)],
                         ids=["at its merge here", "in upper case", "in short", "at its update from main"])
def test_a_section_recorded_at_a_merge_keeps_its_flags_once_it_landed(project, recorded, named):
    project.git("branch", "apart")  # It leaves main before the setup, so only the record ties it to the plan.
    project.commit({"src/app.py": "value = 2\n"})
    project.setup()
    project.lands({"tests/test_theirs.py": THEIRS})
    project.git("switch", "-q", "apart")
    project.commit({"tests/test_ours.py": OURS})
    project.merge()
    project.git("switch", "-q", "work")
    project.merge("apart")
    commit = project.git("rev-parse", recorded)
    project.record(commit)
    state = project.planning / "implementation/zagrosi_implement_state.json"
    state.write_text(state.read_text().replace(commit, named(commit)))
    project.land("work")
    project.lands({"tests/test_shared.py": shared("last")})
    project.merge()
    assert project.flagged() == ["test-skip ours"]


def test_a_section_that_began_from_nothing_is_read_too(project):
    project.setup()
    project.git("switch", "-q", "--orphan", "apart")
    project.record(project.commit({"tests/test_new.py": suite("new", skipped=["new"])}))
    project.commit({"tests/test_more.py": suite("more", skipped=["more"])})
    project.git("switch", "-q", "work")
    project.merge("apart", "--allow-unrelated-histories")
    project.land("work")
    project.lands({"tests/test_theirs.py": THEIRS, "tests/test_shared.py": LOST})
    project.merge()
    assert project.flagged() == ["test-skip more", "test-skip new"]


def test_a_branch_that_began_from_nothing_is_read_too(project):
    project.setup()
    project.git("switch", "-q", "--orphan", "other")
    project.commit({"tests/test_new.py": suite("new", skipped=["new"])})
    project.merge("work", "--allow-unrelated-histories")
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    assert project.flagged() == ["test-skip new"]


@pytest.mark.parametrize("way", ["rebase", "fast-forward", "push", "merge and push"])
def test_what_cannot_be_told_apart_stays_flagged(project, way):
    """Main's commits on the branch's own line, and what they merged, may be the branch's own."""
    if way.endswith("push"):
        project.git("switch", "-q", "main")
        project.git("branch", "side")
        project.commit({"src/app.py": "value = 2\n"})
    project.setup()
    if way == "push":
        project.commit({"tests/test_theirs.py": THEIRS})
    elif way == "merge and push":
        project.git("switch", "-q", "side")
        project.commit({"tests/test_theirs.py": THEIRS})
        project.git("switch", "-q", "main")
        project.merge("side")
    else:
        if way == "rebase":
            project.commit({"src/app.py": "value = 2\n"})
        project.lands({"tests/test_theirs.py": THEIRS})
        project.git(*(["rebase", "-q"] if way == "rebase" else ["merge", "-q", "--ff-only"]), "origin/main")
    if way.endswith("push"):
        project.git("push", "-q", "origin", "main")
    assert project.flagged() == ["test-skip theirs"] and "note" not in project.scan()


def hang(*args, **given):
    raise subprocess.TimeoutExpired("git", 120)


@pytest.mark.parametrize(("change", "said"), [
    (lambda args: [args[0], "--no-such-option", *args[1:]], "that takes Git 2.43 or later"),
    (lambda args: [*args[:-1], "0" * 40], "merge-tree: 0000000000000000000000000000000000000000 - not something we can merge"),
    (hang, "Command 'git' timed out after 120 seconds")], ids=["an older Git", "a commit that is gone", "a merge that hangs"])
def test_a_merge_that_git_cannot_repeat_is_named(project, monkeypatch, change, said):
    monkeypatch.setenv("LC_ALL", "C")  # Git's own words are compared.
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    ask = project.forge.git_files.git_result
    monkeypatch.setattr(project.forge.git_files, "git_result", lambda target, *args, **given: ask(
        target, *(change(args) if args[0] == "merge-tree" else args), **given))
    note = f"Could not leave out what 1 merge of origin/main brought in, so it counts as new: {said}."
    assert project.flagged() == ["test-skip theirs"] and project.scan()["note"] == note
    assert project.rules()["warnings"] == [note]


def test_a_marker_above_a_long_comment_stops_no_scan(project):
    project.setup()
    project.commit({"src/ours.js": "// @ts-ignore\n" + "// Of old.\n" * 2_000 + "function ours() {}\n"})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    assert [(flag["kind"], flag["path"]) for flag in project.scan()["flags"]] == [("suppression", "src/ours.js")]


def test_a_file_that_goes_while_it_is_read_stops_no_scan(project, monkeypatch):
    project.setup()
    project.commit({"tests/test_ours.py": OURS})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    read = project.forge.integrity.collect_changes

    def goes(*args, **given):
        found = read(*args, **given)
        project.write({"tests/test_ours.py": None})
        return found

    monkeypatch.setattr(project.forge.integrity, "collect_changes", goes)
    assert "test-skip ours" in project.flagged()


def test_a_git_that_hangs_is_an_answer_too(project, monkeypatch):
    project.setup()
    project.record(project.commit({"src/app.py": "value = 2\n"}))
    ask, here = project.forge.git_files.git_result, ("--target-dir", str(project.here))
    for stuck in "rev-list", "rev-parse":
        monkeypatch.setattr(project.forge.git_files, "git_result", lambda target, *args, stuck=stuck, **given: (hang if args[0] == stuck else ask)(target, *args, **given))
        assert project.scan()["error_code"] == "integrity-git-failed"
    for command in ("leftovers", *here, "--base", "main"), ("provenance-record", *here, "--planning-dir", str(project.planning), "--base", "main"):
        code, payload = invoke(project.forge, project.capsys, *command)
        assert (code, payload["error"]) == (1, "Command 'git' timed out after 120 seconds")


def test_a_shallow_clone_reads_its_own_change_too(project):
    project.lands({"src/theirs.py": "value = 1\n"})
    project.here = project.folder / "shallow"
    project.here.mkdir()
    init_quiet_git(project.here, "-b", "main")
    project.git("remote", "add", "origin", (project.folder / "remote").as_uri())
    project.git("fetch", "-q", "--depth", "1", "origin", "main")
    project.git("switch", "-q", "-c", "work", "origin/main")
    assert project.git("rev-parse", "--is-shallow-repository") == "true"
    project.setup()
    project.commit({"tests/test_ours.py": OURS})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    assert project.flagged() == ["test-skip ours"]


def test_more_lines_around_each_change_hide_nothing_that_landed(project, monkeypatch):
    """Of what stands close together, one skip that goes would pay for another that comes."""
    later = bare("third").replace("def test_third():", "def test_third(tmp_path):")
    project.commit({"tests/test_shared.py": bare("second")})
    project.setup()
    project.commit({"tests/test_shared.py": bare("third")})
    project.land("work")
    project.lands({"tests/test_shared.py": later})
    project.settle({"tests/test_shared.py": later})
    monkeypatch.setenv("GIT_DIFF_OPTS", "-u10")
    assert project.flagged() == ["test-skip"]


def test_no_setting_of_the_project_decides_and_no_program_of_it_runs(project):
    project.write({".gitattributes": "*.py merge=mine\n"})
    for name, value in (("merge.mine.driver", "touch ran && exit 1"), ("merge.renames", "false"), ("merge.conflictStyle", "diff3")):
        project.git("config", name, value)
    project.git("config", "core.attributesFile", str(project.here / ".gitattributes"))
    project.setup()
    project.commit({"tests/test_shared.py": shared("first")})
    project.lands({"tests/test_shared.py": shared("last"), "tests/test_theirs.py": THEIRS})
    project.settle({"tests/test_shared.py": shared("first", "last")})
    (project.here / "ran").unlink()
    assert project.flagged() == ["test-skip first"]
    assert not (project.here / "ran").exists()


def test_an_attributes_file_of_the_user_decides_nothing(project, monkeypatch):
    project.write({"config/git/attributes": "*.py merge=union\n"}, project.folder)
    project.setup()
    project.commit({"tests/test_shared.py": shared().replace("second() == 1", "second()")})
    project.lands({"tests/test_shared.py": FIRM})
    project.settle({"tests/test_shared.py": FIRM})
    monkeypatch.setenv("XDG_CONFIG_HOME", str(project.folder / "config"))
    assert project.flagged() == []


@BOUND_BY_PERMISSIONS
def test_the_scan_still_writes_nothing_into_gits_folder(project):
    project.write({"tests/test_shared.py": shared("first")})
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    with read_only_git(project.here):
        report = project.scan()
    assert report["flags"] == [] and report["note"].endswith(": 1 flag."), report


def test_a_base_moved_by_hand_needs_a_reason_and_later_merges_are_left_out(project):
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    moved = project.lands({"tests/test_theirs.py": THEIRS})
    project.merge()
    project.record(moved)  # That section's work is in the new base, where somebody else begins.
    assert project.flagged("--base", moved) == ["base-moved"] and "note" not in project.scan()
    project.git("switch", "-q", "-c", "side", moved)
    project.commit({"tests/test_shared.py": shared("last")})
    project.git("switch", "-q", "work")
    project.land("side", "--no-ff")
    project.merge()
    assert project.flagged() == ["base-moved"]
    newest = project.git("rev-parse", "origin/main")
    assert project.scan()["note"] == f"Left out what 1 merge of origin/main brought in, up to {newest[:12]}: 1 flag."


@pytest.mark.parametrize("place", ["upstream/main", "main"])
def test_main_may_stand_at_another_remote_or_only_here(project, place):
    if place == "main":
        project.git("remote", "remove", "origin")
    else:  # A fork, whose own main stays behind.
        shutil.copytree(project.folder / "remote", project.folder / "fork")
        project.git("remote", "rename", "origin", "upstream")
        project.git("remote", "add", "origin", "../fork")
        project.git("fetch", "-q", "origin")
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    if place == "main":
        project.git("switch", "-q", "main")
        project.commit({"tests/test_theirs.py": THEIRS})
        project.git("switch", "-q", "work")
    else:
        project.lands({"tests/test_theirs.py": THEIRS})
    project.merge(place)
    report = project.scan()
    assert report["flags"] == [] and report["note"].startswith(f"Left out what 1 merge of {place} brought in, "), report


def test_what_only_the_main_here_has_counts_while_a_remote_has_one(project):
    project.git("remote", "rename", "origin", "upstream")
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_theirs.py": THEIRS})
    project.git("switch", "-q", "main")
    project.git("merge", "-q", "--ff-only", "upstream/main")
    project.commit({"tests/test_ours.py": OURS})
    project.git("switch", "-q", "work")
    project.merge("main")
    assert project.flagged() == ["test-skip ours"]


def test_the_rules_check_reads_the_branchs_own_files_only(project):
    project.commit({"docs/plan.md": "# Ours\n"})
    project.setup()
    project.commit({"src/app.py": "value = 2\n"})
    project.lands({"tests/test_theirs.py": THEIRS, "docs/theirs.md": "# Theirs\n", "docs/plan.md": "# Theirs\n"})
    project.settle({"docs/plan.md": "# Theirs\n"})
    assert project.rules()["touched"] == ["src/app.py"]
    project.land("work")
    project.lands({"docs/theirs.md": "# Theirs, again\n"})
    project.commit({"src/new.py": "new = 1\n"})
    project.merge()
    assert project.rules()["touched"] == ["src/app.py", "src/new.py"]
    project.git("mv", "src", "lib")
    project.commit({})
    project.land("work")
    project.lands({"lib/theirs.py": "theirs = 1\n"})
    project.merge()
    assert project.rules()["touched"] == ["lib/app.py", "lib/new.py", "src/app.py"]  # What main added there stays where it is.
    project.lands({"lib/app.py": "value = 2  # Theirs\n", "lib/new.py": "new = 1  # Theirs\n"})
    project.merge()
    assert project.rules()["touched"] == ["lib/app.py", "lib/new.py", "src/app.py"]


def test_a_rule_may_be_answered_with_a_line_that_landed_in_a_file_changed_since(project):
    landed, more = "value = 1\nlongest = measured(value)\n", "".join(f"step_{number} = {number}\n" for number in range(9))
    project.write({".nicodeen/lessons.md": lesson("Values are named", "named-values", "src/**")})
    project.setup()
    project.commit({"src/app.py": landed + more})
    project.land("work")
    project.lands({"docs/theirs.md": "# Theirs\n"})
    project.merge()
    project.commit({"src/app.py": landed + more + "last = 1\n"})
    code, payload = check(project.forge, project.capsys, project.planning, project.here, "finish",
                          [verdict("named-values", "followed", "longest = measured(value)")])
    assert code == 0 and payload["status"] == "conforming", payload


def test_a_repository_named_by_the_environment_is_not_asked_what_a_branch_follows(project, monkeypatch):
    newest = project.lands({"src/theirs.py": "value = 1\n"})
    project.merge()
    project.commit({"src/app.py": "value = 2\n"})
    monkeypatch.setenv("GIT_DIR", str(project.folder / "remote"))
    assert project.forge.change_range.start_of(project.here, "main").commit == newest


def test_the_review_packet_says_what_was_left_out(forge):
    scanned = {"flags": [], "unjustified": []}
    data = {"collected": {"plan": {"sections": []}, "sections": {}, "integration": {"kind": "attestation"}}, "current": {}, "map": None,
            "findings": [], "integrity": scanned, "target": Path("/checkout")}
    assert "- Integrity scan: clean." in forge.review_packet._verified(data)
    note = "Left out what 1 merge of origin/main brought in, up to 0123456789ab: 2 flags."
    assert f"- Integrity scan: clean. `{note}`" in forge.review_packet._verified({**data, "integrity": {**scanned, "note": note}})
