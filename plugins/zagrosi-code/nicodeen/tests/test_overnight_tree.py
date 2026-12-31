"""What a run leaves on its branch: only proven work is committed, and the rest is set aside so that it can come back."""
from __future__ import annotations

from datetime import datetime, timedelta
import json
import os
from pathlib import Path
import shlex
import shutil
import time

import pytest

from attestation_support import commit, forge, git, run
from test_answers import answer
from test_overnight_run import AUTH, BILLING, REPORTS, Night, nothing
from test_overnight_units import blocks
from test_project_ledger import SECTION, plan_auth, record
from test_questions import ask

SECOND = "section-02-tokens"


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


@pytest.fixture
def night(tmp_path, monkeypatch):
    return Night(tmp_path, monkeypatch)


def two_sections(night, owns: str = "src/auth.py"):
    """A plan of two sections for the first unit, the first of which owns this path."""
    night.unit = plan_auth(night.root, night.project, SECOND)
    first = night.unit / "sections" / f"{SECTION}.md"
    first.write_text(first.read_text(encoding="utf-8").replace("src/auth.py\n", f"{owns}\n", 1), encoding="utf-8")
    code, said = run(night.runtime, "implement-setup", "--sections-dir", str(night.unit / "sections"), "--target-dir", str(night.root),
                     "--flight", "off")
    assert code == 0, said
    commit(night.root, "Set up")


def test_code_in_the_projects_own_folder_is_no_record_of_it(night):
    """A package of a larger repository has its brief, its units and its code in one place."""
    write(night.root / ".gitignore", "*.lock\n*.db\n")
    commit(night.root, "Ignore")
    write(night.project / "orders.db", "three years of orders\n")

    def stuck():
        write(night.project / "src/half.py", "def half(:\n    THIS IS BROKEN\n")
        (night.project / "orders.db").unlink()

    night.go(stuck, night.build(BILLING, REPORTS))
    assert night.aside[AUTH][0]["files"] == ["project/src/half.py"] and not git(night.root, "status", "--porcelain")
    lost, = night.runtime.overnight_report.report(night.root, night.project)["not_in_git"]
    assert lost["path"] == "project/orders.db" and Path(lost["copy"]).read_text(encoding="utf-8") == "three years of orders\n"


@pytest.mark.parametrize("seen", [True, False])
def test_what_only_an_open_section_plans_is_not_proven_by_the_check_of_another(night, seen):
    """Two agents build two sections side by side, or a session writes the tests of both first. The runner can look too late to know
    what stood at that check."""
    two_sections(night)
    second = night.unit / "sections" / f"{SECOND}.md"
    second.write_text(second.read_text(encoding="utf-8").replace("src/auth.py", "src/tokens.py").replace(
        "tests/test_auth.py", "tests/test_tokens.py"), encoding="utf-8")
    commit(night.root, "The second section has files of its own")

    def side_by_side():
        write(night.root / "tests/test_tokens.py", "def test_tokens():\n    assert False\n")
        write(night.root / "src/tokens.py", "def tokens(:\n    HALF DONE\n")
        write(night.root / "src/util.py", "UTIL = True\n")  # Whose it is, no plan says.
        if seen:
            night.prove()
        else:
            record(night.runtime, night.root, night.unit)
            time.sleep(.05)
            write(night.root / "src/tokens.py", "def tokens(:\n    MORE OF IT\n")
        blocks(night, section=SECOND)()

    night.go(side_by_side, night.build(BILLING, REPORTS))
    assert night.aside[AUTH][0]["files"] == ["src/tokens.py", "tests/test_tokens.py"]
    assert [[*row["files"]] for row in night.state()["unproven"]] == ([] if seen else [["src/util.py"]])
    assert {"src/auth.py", "src/util.py"} <= {*git(night.root, "ls-files").splitlines()} and not git(night.root, "status", "--porcelain")


def test_a_proven_file_that_another_section_broke_is_no_longer_proven(night):
    two_sections(night)

    def proves_one_and_breaks_it_with_the_other():
        night.prove()
        commit(night.root, "feat: section 1, proven")
        write(night.root / "src/auth.py", "def sign_in(:\n    HALF DONE\n")
        blocks(night, section=SECOND)()

    night.go(proves_one_and_breaks_it_with_the_other, night.build(BILLING, REPORTS))
    assert "HALF DONE" not in git(night.root, "show", "HEAD:src/auth.py")
    assert night.aside[AUTH][0]["files"] == ["src/auth.py"]


def test_a_proven_folder_covers_its_files_whichever_unit_waits(night):
    two_sections(night, owns="src")

    def proves_one_and_blocks_the_other():
        night.prove()
        write(night.root / "tests/test_tokens.py", "def test_tokens():\n    assert False\n")
        blocks(night, section=SECOND)()

    night.go(proves_one_and_blocks_the_other, night.build(BILLING, REPORTS))
    assert "src/auth.py" in git(night.root, "ls-files") and "tests/test_tokens.py" not in git(night.root, "ls-files")


def test_files_brought_back_leave_what_was_built_there_since(night):
    write(night.root / "routes.py", "ROUTES = []\n")
    commit(night.root, "Routes")

    def stuck():
        write(night.root / "routes.py", "ROUTES = ['sign-in, half done']\n")
        write(night.root / "half.py", "HALF = True\n")

    def reports():
        write(night.root / "routes.py", "ROUTES = ['reports, proven']\n")
        return night.build(REPORTS)()

    _, rounds = night.go(stuck, reports)
    answer(rounds[0]["parked"], "a", path=night.project)
    commit(night.root, "Answer")

    def told():
        note, = (line for line in night.prompts[-1].splitlines() if "routes.py changed here since" in line)
        shown = run(night.runtime, *helper(note.partition("To see it: ")[2]))[1]
        assert "sign-in, half done" in str(shown)
        back, = (line for line in night.prompts[-1].splitlines() if "Bring it back" in line)
        assert run(night.runtime, *helper(back.partition("from it: ")[2]))[0] == 0
        assert (night.root / "half.py").exists() and "reports, proven" in (night.root / "routes.py").read_text(encoding="utf-8")
        return night.build(AUTH)()

    night.go(told, night.build(BILLING))


@pytest.mark.parametrize("refuses", [False, True])
def test_what_a_session_committed_though_only_the_user_may_is_put_back_there_too(night, refuses):
    brief, config = night.project / "requirements.md", night.root / ".nicodeen/config.json"
    before = brief.read_bytes()

    def oversteps():
        write(brief, "REQ-001: Anything goes.\n")
        write(config, '{"decisions": {"money": "decide"}}')
        commit(night.root, "chore: say what goes")
        write(night.root / "half.py", "HALF = True\n")
        if refuses:
            refuse(night, "exit 1")

    night.go(oversteps, night.build(BILLING, REPORTS))
    assert brief.read_bytes() == before and not config.exists() and night.aside[AUTH][0]["files"] == ["half.py"]
    if refuses:
        assert night.state()["git_refused"]
    else:
        assert ".nicodeen/config.json" not in git(night.root, "ls-files")
        assert "Anything goes" not in git(night.root, "show", "HEAD:project/requirements.md")
        assert "chore: put back what only the user changes" in night.log() and night.state()["git_refused"] is None


def test_work_to_take_over_by_hand_is_told_until_its_unit_is_done(night):
    def stuck():
        write(night.root / "routes.py", "ROUTES = ['sign-in, half done']\n")

    def reports():
        write(night.root / "routes.py", "ROUTES = ['reports, proven']\n")
        return night.build(REPORTS)()

    def looks(**how):
        assert "routes.py changed here since, so take over by hand" in night.prompts[-1]
        return how

    _, rounds = night.go(stuck, reports)
    answer(rounds[0]["parked"], "a", path=night.project)
    commit(night.root, "Answer")
    night.go(lambda: looks(how="limit", resets_at=night.now + 60), lambda: looks(**night.build(AUTH)()), night.build(BILLING))
    assert night.aside == {}


def test_of_a_file_that_was_set_aside_twice_the_last_comes_back(night):
    def half(text, *more):
        def session():
            for name in ("half.py", *more):
                write(night.root / name, text)
        return session

    for sessions in ((half("HALF = 1\n", "first.py"), night.build(BILLING, REPORTS)), (half("HALF = 2\n"),)):
        _, rounds = night.go(*sessions)
        answer(rounds[0]["parked"], "a", path=night.project)
        commit(night.root, "Answer")

    def told():
        for note in [line for line in night.prompts[-1].splitlines() if "Bring it back" in line]:
            assert run(night.runtime, *helper(note.partition("from it: ")[2]))[0] == 0
        assert (night.root / "half.py").read_text(encoding="utf-8") == "HALF = 2\n" and (night.root / "first.py").exists()
        shown, = (line for line in night.prompts[-1].splitlines() if "half.py changed here since" in line)
        assert "HALF = 1" in str(run(night.runtime, *helper(shown.partition("To see it: ")[2]))[1])
        return night.build(AUTH)()

    night.go(told)


def helper(command: str) -> list[str]:
    words = shlex.split(command)
    return words[words.index("undo"):]


def test_files_set_aside_outlast_the_states_that_a_long_night_saves(night, monkeypatch):
    monkeypatch.setattr(night.runtime.undo_save, "KEEP", 3)

    def half():
        write(night.root / "half.py", "HALF = 'three hours of work'\n")

    def busy():
        for number in range(5):
            write(night.root / "work.py", f"N = {number}\n")
            night.runtime.undo_save.save(night.root, "command", f"rm {number}")
        (night.root / "work.py").unlink()
        return night.build(BILLING, REPORTS)()

    night.go(half, busy)
    states = run(night.runtime, "undo", "list", "--target-dir", str(night.root))[1]["states"]
    assert [state["label"] for state in states if state["kind"] == "aside"] == [f"what {AUTH} left unfinished"] and len(states) == 4
    store = night.runtime.undo_save.open_store(night.root)
    saved = night.runtime.undo_save.read_states(store)
    for state in saved["states"]:  # The user was away for a month.
        state["at"] = (datetime.fromisoformat(state["at"]) - timedelta(days=30)).isoformat()
    store.log.write_text(json.dumps(saved), encoding="utf-8")
    night.runtime.undo_save.save(night.root, "saved", "back again")
    back = night.runtime.overnight_tree.bring_back(night.root, night.aside[AUTH][0])
    assert run(night.runtime, *helper(back["command"]))[0] == 0 and (night.root / "half.py").exists()


@pytest.mark.parametrize("name", ["sample.bin", "Cafe\u0301 menu.bin"])  # Finder spells an accent apart, and Git on a Mac does not.
def test_what_undo_cannot_keep_stays_where_it_is(night, name):
    def stuck():
        (night.root / name).write_bytes(b"x" * (night.runtime.undo_scan.FILE_LIMIT + 1))

    night.go(stuck, night.build(BILLING, REPORTS))
    assert night.aside == {} and (night.root / name).exists()


def test_what_undo_dropped_since_is_no_longer_offered(night):
    def half():
        write(night.root / "half.py", "HALF = True\n")

    night.go(half, night.build(BILLING, REPORTS))
    store = night.runtime.undo_save.open_store(night.root)
    saved = night.runtime.undo_save.read_states(store)
    for state in saved["states"]:
        state["at"] = (datetime.fromisoformat(state["at"]) - timedelta(days=100)).isoformat()
    store.log.write_text(json.dumps(saved), encoding="utf-8")
    night.runtime.undo_save.save(night.root, "saved", "a hundred days later")
    report = night.runtime.overnight_report
    page = "\n".join(report._text(report.report(night.root, night.project)))
    assert f"half.py of {AUTH}, which `undo` no longer has" in page and "undo restore" not in page


@pytest.mark.parametrize("does", ["leaves", "stages"])
@pytest.mark.parametrize("built", [True, False])
def test_another_repository_in_the_checkout_stays_out_of_the_commits(night, does, built):
    def scaffolds():
        write(night.root / "app/main.py", "DONE = True\n")
        git(night.root / "app", "init", "-q")
        if does == "stages":
            for option in ("user.name", "user.email"):
                git(night.root / "app", "config", option, git(night.root, "config", option))
            commit(night.root / "app", "The scaffold's own")
            git(night.root, "add", "-A")
        return night.build(AUTH)() if built else None

    end, _ = night.go(scaffolds, night.build(BILLING, REPORTS))
    assert end.how == ("complete" if built else "waiting") and night.state()["git_refused"] is None and night.aside == {}
    assert git(night.root, "status", "--porcelain") == "?? app/" and f"src/{BILLING}.py" in git(night.root, "ls-files")
    assert (night.root / "app/main.py").exists()


def test_a_submodule_stays_as_a_session_left_it(night, tmp_path):
    lib = tmp_path / "lib"
    write(lib / "lib.py", "LIB = True\n")
    git(lib, "init", "-q")
    for option in ("user.name", "user.email"):
        git(lib, "config", option, git(night.root, "config", option))
    commit(lib, "Library")
    git(night.root, "-c", "protocol.file.allow=always", "submodule", "add", "-q", lib.as_posix(), "vendor/lib")
    commit(night.root, "Submodule")

    def half():
        write(night.root / "vendor/lib/lib.py", "LIB = 'half done'\n")
        write(night.root / "half.py", "HALF = True\n")

    night.go(half, night.build(BILLING, REPORTS))
    assert "half done" in (night.root / "vendor/lib/lib.py").read_text(encoding="utf-8")
    assert night.aside[AUTH][0]["files"] == ["half.py"] and "unfinished changes" not in night.prompts[1]


def refuse(night, script: str) -> Path:
    """Have Git refuse commits as this hook says."""
    hook = night.root / ".git/hooks/pre-commit"
    write(hook, f"#!/bin/sh\n{script}\n")
    hook.chmod(0o755)
    return hook


def test_a_built_unit_that_git_refuses_stays_when_the_next_one_gets_stuck(night):
    hook = refuse(night, f"if git diff --cached --name-only | grep -q '^src/{AUTH}.py'; then echo 'lint: a comma' >&2; exit 1; fi")

    def half():
        write(night.root / "half.py", "HALF = True\n")

    end, _ = night.go(night.build(AUTH), half, night.build(REPORTS))
    assert end.how == "waiting" and "lint: a comma" in night.state()["git_refused"] and "lint: a comma" in night.prompts[1]
    assert (night.root / f"src/{AUTH}.py").exists() and night.aside[BILLING][0]["files"] == ["half.py"]
    assert git(night.root, "status", "--porcelain").split() == ["A", f"src/{AUTH}.py"], "What it does not mind is committed."
    assert answer(f"{BILLING}-stuck", "a", path=night.project)[0] == 0
    hook.unlink()
    night.go(night.build(BILLING))
    assert f"src/{AUTH}.py" in git(night.root, "ls-tree", "-r", "--name-only", "HEAD") and night.state()["git_refused"] is None
    assert not git(night.root, "status", "--porcelain")


def test_what_a_session_moved_and_removed_with_git_is_committed(night):
    write(night.root / "src/old_name.py", "OLD = True\n" * 20)
    write(night.root / "src/dead.py", "DEAD = True\n")
    commit(night.root, "Before")

    def moves():
        git(night.root, "mv", "src/old_name.py", "src/new_name.py")
        git(night.root, "rm", "-q", "src/dead.py")
        return night.build(AUTH)()

    night.go(moves, night.build(BILLING, REPORTS))
    assert night.state()["git_refused"] is None and not git(night.root, "status", "--porcelain")
    assert not {"src/old_name.py", "src/dead.py"} & {*git(night.root, "ls-files").splitlines()}


def test_what_a_session_takes_out_of_git_stays_out_and_stays_there(night):
    for name in ("settings.env", "dist/app.js"):
        write(night.root / name, "made here\n")
    commit(night.root, "What nobody should have committed")

    def untracks():
        git(night.root, "rm", "-r", "-q", "--cached", "settings.env", "dist")
        write(night.root / ".gitignore", "*.lock\n*.env\ndist/\n")
        return night.build(AUTH)()

    night.go(untracks, night.build(BILLING, REPORTS))
    assert night.state()["git_refused"] is None and not git(night.root, "status", "--porcelain")
    assert not {"settings.env", "dist/app.js"} & {*git(night.root, "ls-files").splitlines()}
    assert (night.root / "settings.env").exists() and (night.root / "dist/app.js").exists()


@pytest.mark.parametrize("built", [True, False])
def test_a_link_can_take_the_place_of_a_folder(night, built):
    write(night.root / "src/shared/util.py", "UTIL = True\n")
    commit(night.root, "Before")
    try:
        (night.root / "trial").symlink_to("src", target_is_directory=True)
    except OSError:
        pytest.skip("this account may make no links")
    (night.root / "trial").unlink()

    def moves():
        (night.root / "packages").mkdir()
        shutil.move(night.root / "src/shared", night.root / "packages/shared")
        (night.root / "src/shared").symlink_to(os.path.join("..", "packages", "shared"), target_is_directory=True)
        return night.build(AUTH)() if built else None

    night.go(moves, night.build(BILLING, REPORTS))
    assert night.state()["git_refused"] is None and not git(night.root, "status", "--porcelain")
    assert (night.root / "src/shared").is_symlink() == built and (night.root / "src/shared/util.py").read_text(encoding="utf-8") == "UTIL = True\n"
    if not built:
        back = night.runtime.overnight_tree.bring_back(night.root, night.aside[AUTH][0])
        assert run(night.runtime, *helper(back["command"]))[0] == 0
        assert (night.root / "src/shared").is_symlink() and (night.root / "packages/shared/util.py").exists()


def test_a_hook_that_formats_what_it_is_given_gets_it_twice(night):
    refuse(night, f"file=src/{AUTH}.py\nif git diff --cached --name-only | grep -q $file && ! grep -q formatted $file; then\n"
                  "echo '# formatted' >> $file; echo 'files were modified by this hook' >&2; exit 1; fi")
    night.go(night.build(AUTH), night.build(BILLING, REPORTS))
    assert night.state()["git_refused"] is None and "# formatted" in git(night.root, "show", f"HEAD:src/{AUTH}.py")


@pytest.mark.parametrize("built", [True, False])
def test_what_git_ignored_before_the_run_is_never_the_runs(night, built):
    """A session that writes a new .gitignore brings the user's own files to light."""
    write(night.root / ".gitignore", "*.lock\n.env\nlocal/\n")
    commit(night.root, "Ignore")
    write(night.root / ".env", "MODE=mine\n")
    write(night.root / "local/shop.db", "the only copy\n")

    def forgets():
        write(night.root / ".gitignore", "*.lock\n")
        write(night.root / "half.py", "HALF = True\n")
        return night.build(AUTH)() if built else None

    end, _ = night.go(forgets, night.build(BILLING, REPORTS))
    assert end.how == ("complete" if built else "waiting") and (night.root / "local/shop.db").exists() and (night.root / ".env").exists()
    assert not {".env", "local/shop.db"} & {*git(night.root, "ls-files").splitlines()}
    assert [name for asides in night.aside.values() for aside in asides for name in aside["files"]] == (
        [] if built else [".gitignore", "half.py"])
    report = night.runtime.overnight_report
    page = report.report(night.root, night.project)
    assert page["not_ignored"] == ({".env": False, "local/shop.db": False} if built else {}) and page["uncommitted"] == []
    assert ("Ignored by Git before the run and not now" in "\n".join(report._text(page))) == built
    if built:
        git(night.root, "add", ".env")
        git(night.root, "commit", "-q", "-m", "chore: what a session can do by itself")
        assert "  .env: a session committed it\n" in "\n".join(report._text(report.report(night.root, night.project)))


def test_a_section_that_is_only_begun_is_not_committed_with_the_proven_one(night):
    two_sections(night)

    def proves_one_and_begins_the_other():
        night.prove()
        write(night.root / "tests/test_tokens.py", "def test_tokens():\n    assert False\n")
        code, said = run(night.runtime, "implement-progress", "--planning-dir", str(night.unit), "--section", SECOND, "--stage", "started")
        assert code == 0, said

    def billing():
        assert (night.root / "src/auth.py").exists() and not (night.root / "tests/test_tokens.py").exists()
        return night.build(BILLING, REPORTS)()

    night.go(proves_one_and_begins_the_other, lambda: None, billing)
    assert "tests/test_tokens.py" not in git(night.root, "log", "--format=", "--name-only") and "src/auth.py" in git(night.root, "ls-files")
    assert night.aside[AUTH][0]["files"] == ["tests/test_tokens.py"]


def test_what_a_proven_section_was_checked_with_stays_though_its_record_does_not_name_it(night):
    two_sections(night)

    def proves_one_and_blocks_the_other():
        write(night.root / "src/util.py", "def trim(name):\n    return name.strip()\n")
        write(night.root / "package.json", '{"dependencies": {"zod": "4.0.0"}}\n')
        night.prove(auth="from src.util import trim\n")
        blocks(night, section=SECOND)()

    def billing():
        assert (night.root / "src/util.py").exists() and (night.root / "package.json").exists()
        return night.build(BILLING, REPORTS)()

    night.go(proves_one_and_blocks_the_other, billing)
    assert {"package.json", "src/auth.py", "src/util.py"} <= {*git(night.root, "ls-files").splitlines()} and night.aside == {}


def test_a_session_whose_sandbox_closes_gits_folder_reads_what_is_set_aside(tmp_path, monkeypatch):
    night = Night(tmp_path, monkeypatch, host="codex", commands=None, session_usd=None)
    write(night.root / "old.py", "OLD = True\n")
    commit(night.root, "Before")

    def half():
        write(night.root / "src/half.py", "HALF = True\n")
        (night.root / "old.py").unlink()

    _, rounds = night.go(half, night.build(BILLING, REPORTS))
    assert answer(rounds[0]["parked"], "a", path=night.project)[0] == 0
    commit(night.root, "Answer")

    def goes_on():
        note, = (line for line in night.prompts[-1].splitlines() if "is set aside in" in line)
        place = Path(note.partition("is set aside in ")[2].partition(", each file")[0])
        assert (place / "src/half.py").read_text(encoding="utf-8") == "HALF = True\n"
        assert note.endswith("It had deleted old.py.") and "undo" not in note
        return night.build(AUTH)()

    night.go(nothing(how="stopped"))  # Two sessions can be told of it.
    night.go(goes_on)
    assert night.aside == {} and not (night.folder / "aside" / "0").exists()


def test_a_brief_that_git_spells_its_own_way_is_still_the_projects(night):
    name = "Wu\u0308nsche.md"  # As Finder gives it.
    (night.root / "docs").mkdir()
    (night.project / "requirements.md").rename(night.root / "docs" / name)
    manifest = night.project / "project-manifest.md"
    manifest.write_text(manifest.read_text(encoding="utf-8").replace('"source": "requirements.md"', f'"source": "../docs/{name}"'),
                        encoding="utf-8")
    assert ask(night.project / REPORTS, "return-shipping", "money", "--requirement", "REQ-003")[0] == 0
    commit(night.root, "The brief stands elsewhere")

    def half():
        write(night.root / "half.py", "HALF = True\n")
        assert answer("return-shipping", "b", path=night.project)[0] == 0

    night.go(half, night.build(BILLING, REPORTS))
    assert night.aside[AUTH][0]["files"] == ["half.py"]
    assert "The shop pays" in (night.root / "docs" / name).read_text(encoding="utf-8") and not git(night.root, "status", "--porcelain")


def test_a_session_on_one_unit_leaves_the_list_of_all_alone(night):
    manifest = night.project / "project-manifest.md"
    before = manifest.read_text(encoding="utf-8")

    def drops():
        write(manifest, "\n".join(line for line in before.splitlines() if REPORTS not in line) + "\n")
        return night.build(AUTH, BILLING)()

    end, rounds = night.go(drops, night.build(REPORTS))
    assert end.how == "complete" and manifest.read_text(encoding="utf-8") == before
    assert rounds[0]["put_back"][0].startswith("project-manifest.md changed: ")


@pytest.mark.parametrize("before, after", [
    ({}, "staged-and-gone"), ({}, "staged-and-a-file-by-now"), ({}, "staged-and-a-folder-by-now"),
    ({"tool": "#!/bin/sh\n"}, "file-to-folder"),
    ({"src/button.py": "OLD = True\n"}, "other-case"), ({"tool": "#!/bin/sh\n"}, "made-runnable"),
    # Finder writes an accent apart from its letter, and Git tells that name with both together.
    ({"Speisen fu\u0308r alle/mittag.json": "{}\n"}, "Speisen fu\u0308r alle/abend.json"),
    ({"Speisen f\u00fcr alle/mittag.json": "{}\n"}, "Speisen f\u00fcr alle/abend.json")])
def test_every_change_can_be_set_aside(night, before, after):
    for name, text in before.items():
        write(night.root / name, text)
    commit(night.root, "Before")
    if after == "other-case" and not (night.root / "SRC").exists():
        pytest.skip("this disk tells upper and lower case apart")
    if after == "made-runnable" and os.name == "nt":
        pytest.skip("Windows tells by the name what can be run")
    tree, same, noted = night.runtime.overnight_tree, night.runtime.undo_store.fold_name, {}  # Git can know a file by two spellings.

    def stuck():
        if after == "staged-and-gone":
            write(night.root / "src/new/trial.py", "X = 1\n")
            git(night.root, "add", "src/new/trial.py")
            shutil.rmtree(night.root / "src")
        elif after == "staged-and-a-file-by-now":
            write(night.root / "tools/run.py", "X = 1\n")
            git(night.root, "add", "tools/run.py")
            shutil.rmtree(night.root / "tools")
            write(night.root / "tools", "one file instead\n")
        elif after == "staged-and-a-folder-by-now":
            write(night.root / "tool", "X = 1\n")
            git(night.root, "add", "tool")
            (night.root / "tool").unlink()
            write(night.root / "tool/main.py", "X = 1\n")
        elif after == "file-to-folder":
            (night.root / "tool").unlink()
            write(night.root / "tool/main.py", "X = 1\n")
        elif after == "made-runnable":
            (night.root / "tool").chmod(0o755)
        elif after == "other-case":
            git(night.root, "mv", "src/button.py", "src/Button.py")
            write(night.root / "src/Button.py", "NEW = True\n")
        else:
            write(night.root / after, '{"half": true}\n')
        noted.update({same(name): facts for name, facts in tree.contents(
            night.root, tree.noted(night.root, tree.dirty(night.root, night.project)), ["."]).items()})

    end, _ = night.go(stuck, night.build(BILLING, REPORTS))
    assert end.how == "waiting" and git(night.root, "status", "--porcelain") == ""
    assert {name: git(night.root, "show", f"HEAD:{name}") + "\n" for name in before} == before
    assert all((night.root / name).is_file() for name in before)
    assert os.name == "nt" or not os.access(night.root / "tool", os.X_OK), "Windows can run any file."
    aside, = night.aside[AUTH]
    store, state = tree.held(night.root, aside)
    kept = {same(name): f"{entry.mode} {entry.blob}" for name, entry in night.runtime.undo_plan.tree_entries(store, state["tree"]).items()}
    assert not {name for name, _ in noted.items() ^ kept.items() if not name.startswith("project/")}, "The runner notes what undo keeps."
    command = tree.bring_back(night.root, aside)["command"]
    assert (command is None) == (after == "staged-and-gone"), "Nothing was there to come back."
    if command:
        assert run(night.runtime, *helper(command))[0] == 0
        name, text = {"staged-and-a-file-by-now": ("tools", "one file instead\n"), "file-to-folder": ("tool/main.py", "X = 1\n"),
                      "staged-and-a-folder-by-now": ("tool/main.py", "X = 1\n"),
                      "other-case": ("src/Button.py", "NEW = True\n"), "made-runnable": ("tool", "#!/bin/sh\n")}.get(
                          after, (after, '{"half": true}\n'))
        assert (night.root / name).read_text(encoding="utf-8") == text
        assert os.name == "nt" or os.access(night.root / name, os.X_OK) == (after == "made-runnable")
        assert not tree.bring_back(night.root, aside)["files"]


@pytest.mark.parametrize("was, half, ignored", [("tool", "tool/main.py", "tool/orders.db"), ("data/seed.py", "src/main.py", "data"),
                                                ("Tool", "src/main.py", "tool/orders.db")])
def test_what_git_ignores_stays_in_the_place_of_a_file_or_a_folder(night, was, half, ignored):
    """Only the page can say then that what was there is gone."""
    if was == "Tool" and not (night.root / ".GIT").exists():
        pytest.skip("This disk has room for both `Tool` and `tool`")
    write(night.root / was, "#!/bin/sh\n")
    commit(night.root, "Before")
    write(night.root / ".git/info/exclude", f"{ignored}\n")

    def stuck():
        git(night.root, "rm", "-q", was)
        write(night.root / half, "X = 1\n")
        write(night.root / ignored, "the only copy")

    assert night.go(stuck, night.build(BILLING, REPORTS))[0].how == "waiting"
    assert (night.root / ignored).read_text(encoding="utf-8") == "the only copy" and not (night.root / half).exists()
    row, = run(night.runtime, "overnight", "report", "--path", str(night.project))[1]["unproven_commits"]
    assert [one["files"] for one in row["commits"]] == [[was]] and row["take_back"] is None and not git(night.root, "status", "--porcelain")


@pytest.mark.parametrize("built", [False, True])
def test_the_page_tells_that_a_proven_file_cannot_come_back(night, built):
    """Git ignores a file in its place. Where a commit had it, that it is gone is named, and else what is there now."""
    two_sections(night)

    def stuck():
        write(night.root / "src/util.py", "def trim(name):\n    return name.strip()\n")
        night.prove(auth="from src.util import trim\n")
        if built:
            commit(night.root, "feat: sign in")
        (night.root / "src/util.py").unlink()
        write(night.root / "src/util.py/main.py", "HALF = (\n")
        write(night.root / "src/util.py/orders.lock", "the only copy")
        write(night.root / "src/half.py", "HALF = (\n")
        blocks(night, section=SECOND)()

    night.go(stuck, night.build(BILLING, REPORTS))
    assert (night.root / "src/util.py/orders.lock").read_text(encoding="utf-8") == "the only copy" and not (night.root / "src/half.py").exists()
    row, = run(night.runtime, "overnight", "report", "--path", str(night.project))[1]["unproven_commits"]
    assert row["commits"][-1]["files"] == ["src/util.py" if built else "src/util.py/main.py"]
    assert git(night.root, "status", "--porcelain") == ""


def test_more_new_files_than_a_note_would_list_are_all_set_aside(night, monkeypatch):
    monkeypatch.setattr(night.runtime.handover, "MANY", 3)

    def many():
        for number in range(5):
            write(night.root / f"made/deep/f{number}.py", "HALF\n")

    night.go(many, night.build(BILLING, REPORTS))
    assert len(night.aside[AUTH][0]["files"]) == 5 and not (night.root / "made").exists()


def test_thousands_of_files_make_neither_a_long_prompt_nor_a_long_page(night):
    def icons(text: str):
        def session():
            for number in range(300):
                write(night.root / f"web/icons/icon-{number:03}.svg", f"<svg id='{text}'/>\n")
        return session

    def told():
        assert len(night.prompts[-1]) < 3 * len(night.prompts[0])
        look, = (line for line in night.prompts[-1].splitlines() if "To see it: " in line)
        assert run(night.runtime, *helper(look.partition("To see it: ")[2]))[1]["success"]
        return night.build(AUTH)()

    _, rounds = night.go(icons("sign-in"), night.build(BILLING, REPORTS))
    aside, = night.aside[AUTH]
    assert len(aside["files"]) == 300 and not (night.root / "web").exists()
    report = night.runtime.overnight_report
    assert max(map(len, report._text(report.report(night.root, night.project)))) < 1000
    back = night.runtime.overnight_tree.bring_back(night.root, aside)
    assert run(night.runtime, *helper(back["command"]))[0] == 0 and len([*(night.root / "web/icons").iterdir()]) == 300
    icons("reports")()
    commit(night.root, "Others")
    assert answer(rounds[0]["parked"], "a", path=night.project)[0] == 0
    commit(night.root, "Answer")
    night.go(told)


@pytest.mark.parametrize("said, title", [
    ("Built it.\n\nCommit: feat: sign people in", "feat: sign people in"), ("**Commit:** feat: sign people in", "feat: sign people in"),
    ("Commit: `feat: sign people in`", "feat: sign people in"), ("- Commit: feat(cart): add x (closes #3)", "feat(cart): add x (closes #3)"),
    ("`Commit: feat: add x`", "feat: add x"), ("**Commit: feat: add x**", "feat: add x"), ("Commit: **feat: add x**", "feat: add x"),
    ('Commit: "feat: add x"', "feat: add x"), ("Commit: feat(api)!: drop `x`", "feat(api)!: drop `x`"),
    ("Commit: feat: add x!\nAnd more.", "feat: add x!"), ("Commit: feat: one\nCommit: fix: two", "fix: two"),
    *((said, f"chore: keep what the session on {AUTH} left uncommitted") for said in (
        "Commit: none", "Commit: a1b2c3d", "Nothing to commit: all of it is there.", "Commit:\nfeat: add x"))])
def test_a_commit_is_called_what_the_session_says_to_the_last_sign(said, title):
    assert forge().overnight_work._message({"said": said, "unit": AUTH}) == title


def test_a_lock_that_git_left_behind_is_named(night, monkeypatch):
    tree = night.runtime.overnight_tree
    monkeypatch.setattr(tree, "WAIT", 0)
    assert tree.locked(night.root) is None
    (night.root / ".git/index.lock").touch()
    assert tree.locked(night.root).samefile(night.root / ".git/index.lock")
