"""Real branch combinations, including changes that only fail together."""
import os
import sys

import pytest
import test_delivery
from forge_test_helpers import STARTS, install_editable, unproven, write_program
from test_delivery import git
from test_project_commands import BOUND_BY_PERMISSIONS, closed_places

stack = test_delivery.stack

BASE = ("--base-ref", "refs/heads/main")
PAIR = (*BASE, "--pr", "1", "--pr", "4")
CHECK = ("--", sys.executable, "consumer.py")


def save(repo, file, content):
    (repo / file).write_text(content)
    git(repo, "add", file)
    git(repo, "commit", "-m", file)
    return git(repo, "rev-parse", "HEAD")


def test_two_green_branches_fail_together_without_touching_real_work(stack):
    repo, call, *_ = stack
    git(repo, "checkout", "main")
    save(repo, "api.py", "row = {'old': 1, 'new': 2}\n")
    base = save(repo, "consumer.py", "from api import row\nassert row['new'] == 2\n")
    git(repo, "checkout", "-B", "parent", base)
    head1 = save(repo, "api.py", "row = {'new': 2}\n")
    git(repo, "checkout", "-B", "stable", base)
    head4 = save(repo, "consumer.py", "from api import row\nassert row['old'] == 1\n")
    (repo / "api.py").write_text("uncommitted")
    git(repo, "add", "api.py")
    (repo / "api.py").write_text("local edits")
    (repo / "private").write_text("leave me")

    def state():
        return (git(repo, "show-ref"), git(repo, "worktree", "list"), git(repo, "status", "--porcelain"),
                git(repo, "diff"), git(repo, "diff", "--cached"), (repo / "private").read_bytes())

    before = state()
    for pr in ("1", "4"):
        assert call("rehearse", *BASE, "--pr", pr, *CHECK)["status"] == "passed"
    failed = call("rehearse", *PAIR, *CHECK, ok=False)
    assert failed["status"] == "failed"
    assert "KeyError" in failed["check"]["stderr"]
    assert failed["basis"]["base_sha"] == base
    assert [head["head_sha"] for head in failed["basis"]["heads"]] == [head1, head4]
    assert failed["tree_sha"]
    assert state() == before
    saved = call("rehearsal-status", *PAIR, ok=False)
    assert saved["status"] == "failed" and saved["tree_sha"] == failed["tree_sha"]
    assert "KeyError" not in (repo / ".git/forge-delivery.json").read_text()
    assert call("status")["prs"]["1"]["verification"]["status"] == "untested"


def test_rehearsal_status_checks_order_base_and_head(stack):
    repo, call, base, parent, child, _ = stack
    result = call("rehearse", *PAIR, "--", sys.executable, "-c", "print('ok')")
    assert result["status"] == "passed"
    assert call("rehearsal-status", *PAIR)["status"] == "passed"
    reverse = call("rehearsal-status", *BASE, "--pr", "4", "--pr", "1", ok=False)
    assert reverse["status"] == "untested"
    git(repo, "branch", "-f", "parent", child)
    moved = call("rehearsal-status", *PAIR, ok=False)
    assert moved["status"] == "stale" and moved["basis"]["heads"][0]["head_sha"] == parent
    assert moved["current"]["heads"][0]["head_sha"] == child
    git(repo, "branch", "-f", "parent", parent)
    git(repo, "branch", "-f", "main", child)
    assert call("rehearsal-status", *PAIR, ok=False)["status"] == "stale"
    git(repo, "branch", "-f", "main", base)
    git(repo, "branch", "-D", "parent")
    assert call("rehearsal-status", *PAIR, ok=False)["status"] == "stale"
    assert call("rehearse", *PAIR, *CHECK, ok=False)["error"]


def test_conflict_never_executes_check_or_changes_source_refs(stack, tmp_path):
    repo, call, *_ = stack
    for name in ("stable", "parent"):
        git(repo, "checkout", name)
        save(repo, "config", name)
    marker = tmp_path / "ran"
    before = git(repo, "show-ref")
    result = call("rehearse", *PAIR, "--", sys.executable, "-c",
                  "import pathlib, sys; pathlib.Path(sys.argv[1]).touch()", str(marker), ok=False)
    assert result["status"] == "conflict" and result["conflicts"] == ["config"]
    assert not marker.exists()
    assert git(repo, "show-ref") == before


def test_a_folder_that_went_two_ways_is_a_conflict_too(stack):
    """Git stops for it, and leaves no file unmerged."""
    repo, call, *_ = stack
    git(repo, "checkout", "main")
    for folder in ("old", "one", "other"):
        (repo / folder).mkdir()
    for name in ("a", "b"):
        base = save(repo, f"old/{name}", "".join(f"{name} {number}\n" for number in range(20)))
    git(repo, "checkout", "-B", "stable", base)
    save(repo, "old/new", "new\n")
    git(repo, "checkout", "-B", "parent", base)
    git(repo, "mv", "old/a", "one/a")
    git(repo, "mv", "old/b", "other/b")
    git(repo, "commit", "-m", "moved")
    result = call("rehearse", *PAIR, *CHECK, ok=False)
    assert result["status"] == "conflict" and result["conflicts"] == ["old"]


def test_explicit_bounded_command_and_ref_changes_during_check(stack):
    repo, call, _, _, child, _ = stack
    assert call("rehearse", *PAIR, ok=False)["error"]
    assert call("rehearse", *PAIR, "--pr", "1", *CHECK, ok=False)["error"]
    timeout = call("rehearse", *PAIR, "--timeout", "0.1", "--", sys.executable, "-c",
                   "import time; time.sleep(10)", ok=False)
    assert timeout["status"] == "timed_out"
    # The folder in two pieces, since a path into the project would lead into the checkout.
    move = "import subprocess, sys; subprocess.run(['git', '-C', '/'.join(sys.argv[1:3]), 'branch', '-f', 'parent', sys.argv[3]], check=True)"
    changed = call("rehearse", *PAIR, "--", sys.executable, "-c", move, str(repo.parent), repo.name, child, ok=False)
    assert changed["status"] == "stale" and changed["outcome"] == "passed"


def test_changed_checkout_and_already_landed_pr_cannot_pass(stack):
    from test_delivery import observe

    repo, call, _, head, *_ = stack
    changed = call("rehearse", *PAIR, "--", sys.executable, "-c",
                   "from pathlib import Path; Path('base').write_text('changed')", ok=False)
    assert changed["status"] == "failed" and changed["check"]["snapshot_error"]
    assert (repo / "base").read_text() == "base"
    git(repo, "branch", "-f", "main", head)
    observe(call, "1", "merge", "merged", head, "--head-sha", head)
    assert "landed" in call("rehearse", *PAIR, *CHECK, ok=False)["error"]


@BOUND_BY_PERMISSIONS
@pytest.mark.parametrize("closed, status", [("src", "failed"), ("build", "passed")])
def test_a_check_that_closes_the_folder_it_changed_cannot_pass(stack, closed, status):
    """Git's status passes over the tracked file there. A check may leave files Git does not track, closed or not."""
    repo, call, *_ = stack
    git(repo, "checkout", "main")
    (repo / "src").mkdir()
    save(repo, "src/app.py", "v = 1\n")
    checked = call("rehearse", *PAIR, "--", sys.executable, "-c",
                   f"import os; os.makedirs({closed!r}, exist_ok=True); "
                   f"open('{closed}/app.py', 'w').close(); os.chmod({closed!r}, 0)", ok=status == "passed")
    assert checked["status"] == status and checked["check"]["returncode"] == 0, checked
    if status == "failed":
        assert checked["check"]["snapshot_error"].endswith("[Errno 13] Permission denied: 'src'. Make it readable.")


def test_rehearsal_imports_only_the_merged_source(stack, monkeypatch):
    repo, call, *_ = stack
    git(repo, "checkout", "parent")
    (repo / "src").mkdir()
    save(repo, "src/shop.py", "release = 'merged'")
    (repo / "src/shop.py").write_text("release = 'uncommitted'")
    monkeypatch.setenv("PYTHONPATH", str(repo / "src"))
    monkeypatch.setenv("PWD", str(repo))
    probe = ("import os, pathlib, shop; assert pathlib.Path(os.environ['PWD']).samefile('.'); "
             "assert shop.release == 'merged'")
    assert call("rehearse", *PAIR, "--", sys.executable, "-c", probe)["success"]


@BOUND_BY_PERMISSIONS
def test_a_place_that_is_closed_to_this_user_stops_no_rehearsal(stack, monkeypatch, tmp_path_factory):
    repo, call, *_ = stack
    with closed_places(monkeypatch, repo, tmp_path_factory.mktemp("closed")):
        assert call("rehearse", *PAIR, "--", sys.executable, "-c", "pass")["success"]


def test_a_submodule_that_git_cannot_read_stops_no_rehearsal(stack):
    """It holds none of the project's own files, which are compared with the merged ones."""
    repo, call, *_ = stack
    git(repo, "checkout", "parent")
    (repo / "vendor").mkdir()
    (repo / "vendor/.git").write_text("gitdir: ../gone\n")
    git(repo, "update-index", "--add", "--cacheinfo", f"160000,{git(repo, 'rev-parse', 'HEAD')},vendor")
    assert call("rehearse", *PAIR, "--", sys.executable, "-c", "pass")["success"]


def test_a_merge_passes_whose_test_replaces_open_while_it_imports_a_changed_module(stack):
    repo, call, base, *_ = stack
    git(repo, "checkout", "-B", "parent", base)
    save(repo, "settings.py", "def load(path):\n    with open(path) as text:\n        return text.read()\n")
    save(repo, "test_settings.py", '''from unittest.mock import mock_open, patch


@patch("builtins.open", new_callable=mock_open, read_data="blue")
def test_load(opened):
    from settings import load
    assert load("shop.txt") == "blue"
    opened.assert_called_once_with("shop.txt")
''')
    git(repo, "checkout", "main")
    result = call("rehearse", *PAIR, "--", sys.executable, "-m", "pytest", "-q", "test_settings.py")
    assert result["status"] == "passed" and "note" not in result, result


@pytest.mark.skipif(os.name == "nt", reason="needs env")
def test_a_check_that_shows_no_proof_of_the_merged_code_is_told(stack):
    """Where the project has other files of Python than the merge."""
    repo, call, *_ = stack

    def doubted(*start, code="pass"):
        return call("rehearse", *PAIR, "--", *start, sys.executable, "-c", code).get("note") == unproven("checkout")

    assert not doubted("env", "-i")  # Neither has any.
    git(repo, "checkout", "parent")
    (repo / "lib").mkdir()
    (repo / "lib/prüf.py").touch()
    assert doubted("env", "-i") and not doubted()  # Not added yet, so the merge lacks it.
    git(repo, "add", "lib")
    git(repo, "commit", "-m", "check")
    assert not doubted("env", "-i")
    (repo / "lib/prüf.py").write_text("v = 1\n")
    assert doubted("env", "-i") and doubted() and not doubted(code="import sys; sys.path.append('lib'); import prüf")
    git(repo, "checkout", "--force", "main")  # Which lacks it.
    assert doubted("env", "-i")
    git(repo, "checkout", "--orphan", "fresh", "parent")
    assert doubted("env", "-i")


def test_a_rehearsal_runs_the_merged_code_wherever_the_command_finds_it(stack, monkeypatch, tmp_path_factory):
    """PATH, the command and an editable install lead to the project, whose own version is another."""
    repo, call, *_ = stack
    git(repo, "checkout", "parent")
    write_program(repo / "bin", "check", "raise SystemExit(0)\n")
    (repo / "libs/kit").mkdir(parents=True)
    (repo / "libs/kit/__init__.py").write_text("release = 'merged'\n")
    (repo / ".gitignore").write_text(".venv\nbuild\n")
    git(repo, "add", ".gitignore", "bin", "libs")
    git(repo, "commit", "-m", "check")
    (repo / "bin/check.py").write_text("raise SystemExit('uncommitted')\n")
    (repo / "libs/kit/__init__.py").write_text("release = 'uncommitted'\n")
    python, _ = install_editable(repo, "libs/kit")
    monkeypatch.setenv("PATH", os.pathsep.join([str(repo / "bin"), os.environ["PATH"]]))
    kit, elsewhere = ["-c", "import kit; assert kit.release == 'merged'"], tmp_path_factory.mktemp("elsewhere")

    def merged(*command):
        result = call("rehearse", *PAIR, "--", *command)
        return result["success"] and "note" not in result

    assert merged("check") and merged(sys.executable, str(repo / "bin/check.py")) and merged(str(repo / python), *kit)
    (repo / ".venv").rename(elsewhere / ".venv")  # Out there, only its Python can tell what is installed.
    assert merged(sys.executable, "-c", STARTS, str(elsewhere / python), *kit)
    unseen = f"import sys; sys.path.insert(0, {str(repo.parent)!r} + '/{repo.name}' '/libs'); import kit"  # No word leads there before it runs.
    assert "the project's own" in call("rehearse", *PAIR, "--", sys.executable, "-c", unseen, ok=False)["error"]

    write_program(repo / "build", "check", "raise SystemExit(0)\n")  # Built from the project's own version.
    named = [str(repo / "build/check.cmd" if os.name == "nt" else repo / "build/check")]
    assert "Git ignores build/check" in call("rehearse", *PAIR, "--", *named, ok=False)["error"]
    assert call("rehearse", *PAIR, "--", sys.executable, str(repo / "build/check.py"))["note"] == (
        f"Git ignores build/check.py, so each copy used the project's own. {unproven('checkout')}")
