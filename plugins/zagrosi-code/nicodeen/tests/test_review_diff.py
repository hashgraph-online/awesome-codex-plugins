"""Review a change without enrolling it in a plan or mutating its checkout."""
import json
import os
import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest
from forge_test_helpers import ROOT, STARTS, git_out, install_editable, load_zagrosi_module, run_raw, unproven, write_program
from test_project_commands import BOUND_BY_PERMISSIONS, closed_places, link_to_itself, unreadable
from test_verification_symlinks import symlink


def test_windows_snapshot_paths_on_every_python_version(monkeypatch):
    snapshot = load_zagrosi_module().change_snapshot
    # Exercise the Windows branch without changing the host's pathlib implementation.
    monkeypatch.setattr(snapshot, "os", SimpleNamespace(name="nt"))
    for name in ("labels.py", "src/CONtext.py", "lib/COM10/foo.ts", "my project/café.txt"):
        assert snapshot._path(name).as_posix() == name
    for name in ("NUL.txt", "con/index.ts", "lib/Lpt1.log/a", "src/a:b", "src./a", "src/label ", "src/what?"):
        with pytest.raises(ValueError, match="unsafe Git path"):
            snapshot._path(name)


@pytest.fixture
def project(tmp_path):
    root = tmp_path / "labels"
    shutil.copytree(ROOT / "examples/first-task", root)
    git_out(root, "init", "-q")
    git_out(root, "config", "user.name", "Test")
    git_out(root, "config", "user.email", "test@example.invalid")
    git_out(root, "add", ".")
    git_out(root, "-c", "commit.gpgsign=false", "commit", "-qm", "starter")
    (root / "labels.py").write_text('''def normalize(value):
    try:
        return value.strip()
    except AttributeError:
        raise TypeError("label must be a string")
''')
    return root


def review(root, *args):
    run = run_raw("review-diff", "--target-dir", str(root), *args)
    assert run.returncode == 0, run.stdout + run.stderr
    return json.loads(run.stdout)


def test_existing_diff_has_caller_evidence_and_a_verified_counterexample(project):
    original = git_out(project, "status", "--porcelain")
    result = review(project)
    assert result["gaps"] and result["findings"][0]["path"] == "labels.py" and result["findings"][0]["line"] == 3
    assert any("tests/test_labels.py" in str(row) for row in result["impact"])
    assert result["findings"][0]["confidence"] == "candidate"
    checked = review(project, "--", sys.executable, "-m", "unittest", "discover", "-s", "tests",
                     "-k", "test_non_string_methods_are_not_called")
    assert checked["reproduction"]["before"] == 0 and checked["reproduction"]["after"] == 1
    assert "test_non_string_methods_are_not_called" in checked["reproduction"]["diagnostic"]
    assert git_out(project, "status", "--porcelain") == original
    assert not (project / "__pycache__").exists()


def test_each_side_of_a_check_runs_its_own_code(project, tmp_path, monkeypatch):
    """An editable install and a folder on PATH lead to the project, which holds the changed version alone."""
    (project / "libs/kit").mkdir(parents=True)
    (project / "libs/kit/__init__.py").write_text("total = 1\n")
    write_program(project / "bin", "count", "raise SystemExit(0)\n")
    (project / ".gitignore").write_text(".venv\n")
    git_out(project, "add", ".")
    git_out(project, "-c", "commit.gpgsign=false", "commit", "-qm", "kit")
    python, _ = install_editable(project, "libs/kit")
    (project / "libs/kit/__init__.py").write_text("total = 2\n")
    (project / "bin/count.py").write_text("raise SystemExit(1)\n")
    monkeypatch.setenv("PATH", os.pathsep.join([str(project / "bin"), os.environ["PATH"]]))
    kit = ["-c", "import kit; assert kit.total == 1"]

    def sides(*command):
        found = review(project, "--", *command)["reproduction"]
        return found["before"], found["after"]

    assert sides(python, *kit) == sides(str(project / python), *kit) == sides("count") == (0, 1)
    (project / ".venv").rename(tmp_path / ".venv")  # Out there, only its Python can tell what is installed.
    assert sides(sys.executable, "-c", STARTS, str(tmp_path / python), *kit) == (0, 1)
    unseen = f"import sys; sys.path.insert(0, {str(tmp_path)!r} + '/labels' '/libs'); import kit"  # No word leads there before it runs.
    refused = json.loads(run_raw("review-diff", "--target-dir", str(project), "--", sys.executable, "-c", unseen).stdout)
    assert f"Python used {project.resolve() / 'libs/kit/__init__.py'}, the project's own" in refused["error"]
    kept = [sys.executable, "-c", "import sys; open(sys.argv[1]).close()", str(project / "orders.db")]
    assert review(project, "--", *kept)["reproduction"]["before"]  # Neither side has it.
    (project / ".gitignore").write_text(".venv\norders.db\n")
    (project / "orders.db").touch()
    assert f"Git ignores orders.db, so each copy used the project's own. {unproven('before', 'after')}" in review(project, "--", *kept)["gaps"]


@pytest.mark.parametrize("command", [["-m", "pytest", "--import-mode=prepend"], ["-m", "pytest", "--import-mode=importlib"], ["-m", "unittest", "discover", "-s", "tests"]],
                         ids=["prepend", "importlib", "unittest"])
def test_a_check_that_runs_no_changed_python_file_is_a_gap(project, tmp_path, monkeypatch, command):
    """Whichever way tests load the files that they find, it is seen, also where an editable install has loaded `importlib.util` by then."""
    git_out(project, "-c", "commit.gpgsign=false", "commit", "-qam", "labels")
    (project / "tests/test_labels.py").write_text((project / "tests/test_labels.py").read_text() + "\n")
    python, _ = install_editable(project, "kit", finder="kit", environment=tmp_path / "env")
    monkeypatch.setenv("PYTHONPATH", str(Path(pytest.__file__).parents[1]))
    assert unproven("before", "after") in review(project, "--", python, "-c", "import labels")["gaps"]
    assert not [gap for gap in review(project, "--", python, *command)["gaps"] if "was seen to load" in gap]


@pytest.mark.parametrize("added", [True, False], ids=["added", "edited"])
def test_a_test_may_replace_what_reads_files_while_it_imports_a_changed_module(project, added):
    git_out(project, "checkout", "-q", "labels.py")
    (project / "settings.py").write_text("def load(path):\n    with open(path) as text:\n        return text.read()\n")
    (project / "sizes.py").write_text("import os\n\n\ndef size(path):\n    return os.stat(path).st_size\n")
    (project / "tests/test_settings.py").write_text('''from unittest.mock import mock_open, patch


@patch("builtins.open", new_callable=mock_open, read_data="blue")
def test_load(opened):
    from settings import load
    assert load("shop.txt") == "blue"
    opened.assert_called_once_with("shop.txt")


@patch("os.stat")
def test_size(stat):
    from sizes import size
    assert size("shop.txt") is stat.return_value.st_size
    stat.assert_called_once_with("shop.txt")
''')
    if not added:
        git_out(project, "add", ".")
        git_out(project, "-c", "commit.gpgsign=false", "commit", "-qm", "settings")
        for name in ("settings.py", "sizes.py"):
            (project / name).write_text((project / name).read_text() + "\n\nedited = True\n")
    report = review(project, "--", sys.executable, "-m", "pytest", "-q", "-k", "not whitespace", "tests")
    assert (report["reproduction"]["before"], report["reproduction"]["after"]) == (0, 0), report["reproduction"]
    assert not [gap for gap in report["gaps"] if "was seen to load" in gap]


def test_a_command_runs_on_copies_that_hold_a_link_to_a_source_and_one_that_is_no_utf_8(project):
    """Who uses the change can't be read from them, which is said, but both copies are whole."""
    symlink(project / "also.py", "labels.py", directory=False)
    (project / "old.py").write_bytes("# Prüft\n".encode("latin-1"))
    git_out(project, "add", "also.py", "old.py")
    git_out(project, "-c", "commit.gpgsign=false", "commit", "-qm", "old")
    report = review(project, "--", sys.executable, "-c", "open('old.py', 'rb').close(); assert 'except' not in open('also.py').read()")
    assert (report["reproduction"]["before"], report["reproduction"]["after"]) == (0, 1), report["reproduction"]
    impact = json.loads(run_raw("impact", "--target-dir", str(project), "--file", "labels.py", "--symbol", "normalize").stdout)
    assert {"Skipped link also.py.", "old.py is not UTF-8."} <= {*report["gaps"]} and "old.py is not UTF-8." in impact["gaps"]


@BOUND_BY_PERMISSIONS
def test_a_place_that_is_closed_to_this_user_stops_no_review(project, monkeypatch, tmp_path_factory):
    with closed_places(monkeypatch, project, tmp_path_factory.mktemp("closed")):
        found = review(project, "--", sys.executable, "-c", "pass")["reproduction"]
    assert (found["before"], found["after"]) == (0, 0), found


def test_pr_review_uses_remote_head_without_creating_local_refs(project, tmp_path):
    remote = tmp_path / "team.git"
    git_out(tmp_path, "init", "--bare", str(remote))
    git_out(project, "remote", "add", "origin", str(remote))
    git_out(project, "push", "origin", "HEAD:refs/heads/main")
    git_out(project, "-c", "commit.gpgsign=false", "commit", "-am", "change")
    git_out(project, "push", "origin", "HEAD:refs/pull/7/head")
    before = git_out(project, "show-ref")
    (project / "labels.py").write_text("local changes")
    result = review(project, "--base", "main", "--pr", "7")
    assert result["head"] == git_out(project, "rev-parse", "HEAD")
    assert result["findings"][0]["path"] == "labels.py"
    assert git_out(project, "show-ref") == before
    assert (project / "labels.py").read_text() == "local changes"


def test_impact_reads_reexports_and_flags_untracked_consumer(project):
    (project / "api.py").write_text("from labels import normalize as clean\n")
    (project / "caller.py").write_text("from api import clean\nclean('test')\n")
    result = run_raw("impact", "--target-dir", str(project), "--file", "labels.py", "--symbol", "normalize")
    assert result.returncode == 0, result.stderr
    assert "caller.py" in {row["path"] for row in json.loads(result.stdout)["callers"]}


def test_impact_never_reads_a_file_of_the_same_name_in_the_working_directory(project, tmp_path):
    link_to_itself(tmp_path / "labels.py")
    result = run_raw("impact", "--target-dir", str(project), "--file", "labels.py", "--symbol", "normalize", cwd=tmp_path)
    assert result.returncode == 0, result.stdout + result.stderr


@BOUND_BY_PERMISSIONS
def test_impact_says_when_team_records_cannot_be_read(project):
    (project / ".nicodeen").mkdir()
    with unreadable(project / ".nicodeen"):
        result = run_raw("impact", "--target-dir", str(project), "--file", "labels.py", "--symbol", "normalize")
    assert result.returncode == 0, result.stdout + result.stderr
    assert "Team reservations are unavailable. Confirm ownership before editing." in json.loads(result.stdout)["gaps"]


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("changed", [True, False])
def test_a_review_names_a_folder_git_cannot_open(project, changed):
    """It may hold more of the change, or all of it."""
    if not changed:
        git_out(project, "checkout", "-q", "--", "labels.py")
    (project / "ex\\tra").mkdir()
    (project / "ex\\tra/new.py").write_text("v = 1\n")
    with unreadable(project / "ex\\tra"):
        result = run_raw("review-diff", "--target-dir", str(project))
    # Python and Git's rules each double a backslash.
    report, gap = json.loads(result.stdout), (
        "Skipped folder: [Errno 13] Permission denied: 'ex\\\\tra'. Make it readable, or have Git ignore the whole folder, "
        "such as with the line /ex\\\\tra/ in .git/info/exclude.")
    assert report["success"] is changed, report
    assert gap in report["gaps"] if changed else f"Comparison incomplete. {gap}" in report["error"], report


@BOUND_BY_PERMISSIONS
def test_a_review_page_never_names_the_account(project, tmp_path):
    """A linked worktree's exclude file lies in the main checkout, which the page would name by its home folder."""
    git_out(project, "worktree", "add", "-q", str(tmp_path / "linked"))
    (tmp_path / "linked/labels.py").write_text("")
    (tmp_path / "linked/extra").mkdir()
    with unreadable(tmp_path / "linked/extra"):
        result = run_raw("review-diff", "--target-dir", str(tmp_path / "linked"), "--pretty", env={**os.environ, "HOME": str(tmp_path)})
    page = result.stdout
    assert "with the line /extra/ in ~/labels/.git/info/exclude." in page and str(tmp_path) not in page, page


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("command", ["review-diff", "impact --file labels.py --symbol normalize"])
def test_a_tracked_source_in_a_closed_folder_stops_the_review(project, command):
    """Left out, it would show as deleted, or its calls as none."""
    (project / "lib").mkdir()
    (project / "lib/x.py").write_text("from labels import normalize\n")
    git_out(project, "add", "lib")
    git_out(project, "-c", "commit.gpgsign=false", "commit", "-qm", "lib")
    with unreadable(project / "lib"):
        result = run_raw(*command.split(), "--target-dir", str(project))
    assert result.returncode == 1 and json.loads(result.stdout)["error"] == (
        f"[Errno 13] Permission denied: '{project / 'lib'}'. Make it readable."), result.stdout


def test_removed_reexports_and_non_code_changes_are_reviewable(project):
    from test_impact import workspace

    for name, text in {**workspace(), "api.py": "from labels import normalize as clean\n",
                       "service.py": "from api import clean\n"}.items():
        path = project / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_text(text)
    git_out(project, "add", ".")
    git_out(project, "-c", "commit.gpgsign=false", "commit", "-qm", "exports")
    (project / "packages/lib/src/index.ts").write_text("export {}")
    (project / "api.py").write_text("")
    (project / "CHANGELOG.md").write_text("Breaking change")
    (project / ".env.local").write_text("PRIVATE=hidden")
    report = review(project)
    paths = {place.rpartition(":")[0] for row in report["impact"] for kind in ("callers", "before") for place in row.get(kind, [])}
    assert {"packages/ui/screen.tsx", "service.py"} <= paths
    assert "+Breaking change" in {file["path"]: file["patch"] for file in report["files"]}["CHANGELOG.md"]
    assert "PRIVATE=hidden" not in str(report)


def test_skipped_gitlink_does_not_hide_changes(project):
    git_out(project, "restore", "labels.py")
    head = git_out(project, "rev-parse", "HEAD")
    git_out(project, "update-index", "--add", "--cacheinfo", f"160000,{head},dependency")
    git_out(project, "-c", "commit.gpgsign=false", "commit", "-qm", "gitlink")
    run = run_raw("review-diff", "--target-dir", str(project), "--base", head, "--head", "HEAD")
    report = json.loads(run.stdout)
    assert (report["files"], report["not_shown"]) == ([], ["1 submodule that changed: dependency (new)"])
    assert "Skipped link or submodule dependency." in report["gaps"]
