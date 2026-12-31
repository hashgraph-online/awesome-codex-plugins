"""Verification follows real repository boundaries and observes their source changes."""

import errno
import json
from pathlib import Path
import os
import subprocess
import sys

import pytest

from forge_test_helpers import declare_test_command, without_user_excludes
from test_compact_plan import SECTION
from test_verification_receipts import invoke, verify_args, workspace
from test_verification_symlinks import symlink, verify


def git(path, *args, input=None):
    return subprocess.run(["git", "-C", str(path), *args], input=input, check=True, capture_output=True, timeout=10)


def ignoring_nothing(target):
    """A repository with no .gitignore, template excludes or user excludes file."""
    git(target, "init", "-q", "--template=")
    without_user_excludes(target)


def another_commit(nested):
    first = git(nested, "rev-parse", "HEAD").stdout.decode().strip()
    git(nested, "-c", "user.name=Forge", "-c", "user.email=forge@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "--allow-empty", "-qm", "same source")
    second = git(nested, "rev-parse", "HEAD").stdout.decode().strip()
    git(nested, "checkout", "-q", first)
    return first, second


@pytest.fixture(params=["submodule", "embedded"])
def repository(workspace, tmp_path, request):
    _, _, target = workspace
    git(target, "init", "-q")
    source = tmp_path / "vendor-source" if request.param == "submodule" else target / "services/vendor"
    source.mkdir(parents=True)
    git(source, "init", "-q")
    (source / ".gitignore").write_text("cache/\n*.local.py\n")
    (source / "module.py").write_text("value = 1\n")
    (source / "removed.py").write_text("value = 2\n")
    git(source, "add", ".")
    git(source, "-c", "user.name=Forge", "-c", "user.email=forge@example.invalid",
        "-c", "commit.gpgsign=false", "commit", "-qm", "fixture")
    if request.param == "submodule":
        git(target, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(source), "services/vendor")
    return workspace, target / "services/vendor"


@pytest.mark.parametrize("change", ["edit", "add", "delete"])
def test_nested_source_changes_invalidate_receipt(repository, capsys, change):
    workspace, nested = repository
    forge, planning, target = workspace
    verify(workspace, capsys)
    assert forge.verification.integration_report(planning, target)["success"]
    if change == "edit":
        (nested / "module.py").write_text("value = 3\n")
    elif change == "add":
        (nested / "new.py").write_text("value = 4\n")
    else:
        (nested / "removed.py").unlink()
    assert not forge.verification.integration_report(planning, target)["success"]


def test_nested_ignore_rules_preserve_receipt(repository, capsys):
    workspace, nested = repository
    forge, planning, target = workspace
    verify(workspace, capsys)
    (nested / "cache").mkdir()
    (nested / "cache/derived.py").write_text("cache = True\n")
    (nested / "private.local.py").write_text("local = True\n")
    assert forge.verification.integration_report(planning, target)["success"]


def test_deleted_tracked_nested_files_remain_observed(repository, capsys):
    workspace, nested = repository
    forge, planning, target = workspace
    deleted = nested / "removed.py"
    deleted.unlink()
    verify(workspace, capsys)
    assert forge.verification.integration_report(planning, target)["success"]
    git(nested, "rm", "removed.py")
    assert not forge.verification.integration_report(planning, target)["success"]


@pytest.mark.parametrize("repository", ["submodule"], indirect=True)
def test_deinitialized_missing_and_restored_submodule_are_distinct(repository, capsys):
    workspace, nested = repository
    forge, planning, target = workspace
    verify(workspace, capsys)
    git(target, "submodule", "deinit", "-f", "--", "services/vendor")
    assert not forge.verification.integration_report(planning, target)["success"]
    verify(workspace, capsys)
    assert forge.verification.integration_report(planning, target)["success"]
    nested.rmdir()
    assert not forge.verification.integration_report(planning, target)["success"]
    verify(workspace, capsys)
    assert forge.verification.integration_report(planning, target)["success"]
    git(target, "-c", "protocol.file.allow=always", "submodule", "update", "--init", "--", "services/vendor")
    assert not forge.verification.integration_report(planning, target)["success"]


@pytest.mark.parametrize("repository", ["submodule"], indirect=True)
def test_deinitialized_submodule_still_binds_ordinary_source(repository, capsys):
    workspace, nested = repository
    forge, planning, target = workspace
    git(target, "submodule", "deinit", "-f", "--", "services/vendor")
    source = nested / "source.py"
    source.write_text("value = 1\n")
    verify(workspace, capsys)
    assert forge.verification.integration_report(planning, target)["success"]
    source.write_text("value = 2\n")
    assert not forge.verification.integration_report(planning, target)["success"]


@pytest.mark.parametrize("repository", ["submodule"], indirect=True)
@pytest.mark.parametrize("state", ["initialized", "deinitialized", "missing"])
def test_staged_gitlink_revision_invalidates_receipt_with_unchanged_worktree(repository, capsys, state):
    workspace, nested = repository
    forge, planning, target = workspace
    first, second = another_commit(nested)
    if state != "initialized":
        git(target, "submodule", "deinit", "-f", "--", "services/vendor")
    if state == "missing":
        nested.rmdir()
    verify(workspace, capsys)
    git(target, "update-index", "--cacheinfo", f"160000,{second},services/vendor")
    if state == "initialized":
        assert git(nested, "rev-parse", "HEAD").stdout.decode().strip() == first
        assert (nested / "module.py").read_text() == "value = 1\n"
    assert not forge.verification.integration_report(planning, target)["success"]


@pytest.mark.parametrize("repository", ["submodule"], indirect=True)
def test_staged_nested_gitlink_revision_invalidates_receipt(repository, capsys, tmp_path):
    workspace, nested = repository
    forge, planning, target = workspace
    git(nested, "-c", "protocol.file.allow=always", "submodule", "add", "-q",
        str(tmp_path / "vendor-source"), "deeper")
    child = nested / "deeper"
    first, second = another_commit(child)
    verify(workspace, capsys)
    git(nested, "update-index", "--cacheinfo", f"160000,{second},deeper")
    assert git(child, "rev-parse", "HEAD").stdout.decode().strip() == first
    assert not forge.verification.integration_report(planning, target)["success"]


@pytest.mark.parametrize("repository,change", [("embedded", "add"), ("submodule", "remove"),
                                             ("submodule", "mode")], indirect=["repository"])
def test_staged_gitlink_type_changes_invalidate_receipt(repository, capsys, change):
    workspace, _ = repository
    forge, planning, target = workspace
    verify(workspace, capsys)
    if change == "add":
        git(target, "add", "services/vendor")
    elif change == "remove":
        git(target, "update-index", "--force-remove", "services/vendor")
    else:
        blob = git(target, "hash-object", "-w", "--stdin", input=b"replacement file\n").stdout.decode().strip()
        git(target, "update-index", "--cacheinfo", f"100644,{blob},services/vendor")
    assert not forge.verification.integration_report(planning, target)["success"]


@pytest.mark.parametrize("repository", ["submodule"], indirect=True)
@pytest.mark.parametrize("change", ["object", "stage", "resolve"])
def test_unmerged_gitlink_stages_remain_bound(repository, capsys, change, monkeypatch):
    workspace, nested = repository
    forge, planning, target = workspace
    first, second = another_commit(nested)

    def stages(entries):
        git(target, "update-index", "--force-remove", "services/vendor")
        data = "".join(f"160000 {revision} {stage}\tservices/vendor\0" for stage, revision in entries)
        git(target, "update-index", "-z", "--index-info", input=data.encode())

    stages([(1, first), (2, first), (3, first)])
    execute = forge.mutable_inputs.subprocess.run
    inventories = []

    def inventory(argv, *args, **kwargs):
        if "ls-files" in argv:
            inventories.append(kwargs["cwd"])
        return execute(argv, *args, **kwargs)

    monkeypatch.setattr(forge.mutable_inputs.subprocess, "run", inventory)
    verify(workspace, capsys)
    # A before/after snapshot needs one inventory per repository, regardless of stages.
    assert inventories.count(target) == inventories.count(nested) == 2
    stages({"object": [(1, first), (2, first), (3, second)],
            "stage": [(1, first), (3, first)], "resolve": [(0, first)]}[change])
    assert not forge.verification.integration_report(planning, target)["success"]


@pytest.mark.parametrize("tracked", [False, True])
@pytest.mark.skipif(os.name == "nt", reason="Windows filenames cannot contain tabs or newlines")
def test_metadata_looking_filenames_remain_source_files(workspace, capsys, tracked):
    forge, planning, target = workspace
    git(target, "init", "-q")
    path = target / ("160000 " + "a" * 40 + " 0\tordinary\nsource.py")
    path.write_text("value = 1\n")
    if tracked:
        git(target, "add", ".")
    verify(workspace, capsys)
    path.write_text("value = 2\n")
    assert not forge.verification.integration_report(planning, target)["success"]


@pytest.mark.parametrize("passing", [True, False])
def test_bytecode_from_a_python_capture_keeps_its_git_receipt(workspace, capsys, monkeypatch, passing):
    forge, planning, target = workspace
    # Python writes __pycache__ beside what it imports unless the environment says otherwise.
    monkeypatch.delenv("PYTHONDONTWRITEBYTECODE", raising=False)
    monkeypatch.delenv("PYTHONPYCACHEPREFIX", raising=False)
    (target / "test_source.py").write_text(
        "import unittest\n\nfrom source import value\n\n\n"
        "class SourceTest(unittest.TestCase):\n    def test_value(self):\n"
        f"        self.assertEqual(value, {1 if passing else 2})\n", encoding="utf-8")
    ignoring_nothing(target)  # So Git lists the bytecode as untracked source.
    argv = [sys.executable, "-m", "unittest"]
    declare_test_command(planning, *argv)
    # A blocked section cites its failing section receipt, which binds the same inputs.
    selector = () if passing else ("--section", SECTION)
    code, result = invoke(workspace, capsys, *verify_args(workspace, *selector, "--", *argv))
    assert sorted(path.name.split(".")[0] for path in (target / "__pycache__").glob("*.pyc")) == ["source", "test_source"]
    if passing:
        assert code == 0 and result["outcome"] == "passed", result
        assert forge.verification.integration_report(planning, target)["success"]
    else:
        assert result["outcome"] == "failed", result
        receipt = json.loads(Path(result["receipt_path"]).read_text(encoding="utf-8"))
        assert forge.verification.failing_receipt_error(receipt, planning, target, SECTION) is None


@pytest.mark.parametrize(("name", "index", "observed"), [
    ("stray.pyc", None, False),
    ("package/__pycache__/module.cpython-312.pyc", None, False),
    (".pytest_cache/v/cache/nodeids", None, False),
    (".mypy_cache/3.12/source.meta.json", None, False),
    (".ruff_cache/0.8.0/1234", None, False),
    ("added.py", None, True),
    ("tracked.pyc", "tracked", True),
    ("package/__pycache__/tracked.cpython-312.pyc", "tracked", True),
    # Index flags hide edits from Git, not from receipts.
    ("package/__pycache__/hidden.cpython-312.pyc", "assume-unchanged", True),
    ("package/__pycache__/hidden.cpython-312.pyc", "skip-worktree", True),
])
def test_git_inventory_skips_only_untracked_caches(workspace, capsys, name, index, observed):
    forge, planning, target = workspace
    ignoring_nothing(target)
    path = target / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if index:
        path.write_bytes(b"\0tracked")
        git(target, "add", "--", name)
        if index != "tracked":
            git(target, "update-index", f"--{index}", "--", name)
    verify(workspace, capsys)
    path.write_bytes(b"\0changed")
    assert forge.verification.integration_report(planning, target)["success"] is not observed


@pytest.mark.parametrize("length", [40, 64])
def test_tagged_inventory_distinguishes_gitlinks_from_metadata_looking_names(workspace, monkeypatch, length):
    forge, _, target = workspace
    (target / ".git").mkdir()
    metadata = "160000 " + "a" * length + " 3"
    unusual = metadata + "\tordinary\nsource.py"
    data = f"? {unusual}\0M {metadata}\tvendor\0".encode()
    monkeypatch.setattr(forge.mutable_inputs.subprocess, "run",
                        lambda argv, **kwargs: subprocess.CompletedProcess(argv, 0, data))
    inventory = forge.mutable_inputs.source_paths(target)
    assert inventory[target / unusual] == []
    assert inventory[target / "vendor"] == [metadata]


def test_tagged_inventory_keeps_a_name_the_system_cannot_hold(workspace, monkeypatch):
    """Windows refuses a name with a line break with EINVAL: nothing is there, as for a file the work tree lost since
    Git listed it, so the inventory keeps the name for the snapshot to bind as missing."""
    forge, _, target = workspace
    (target / ".git").mkdir()
    name = "ordinary\nsource.py"
    monkeypatch.setattr(forge.mutable_inputs.subprocess, "run",
                        lambda argv, **kwargs: subprocess.CompletedProcess(argv, 0, f"? {name}\0".encode()))
    for call in ("stat", "lstat"):
        def refuse(path, *args, real=getattr(os, call), **kwargs):
            if isinstance(path, (str, os.PathLike)) and os.fspath(path).endswith(name):
                error = OSError(errno.EINVAL, "The filename, directory name, or volume label syntax is incorrect")
                error.winerror = 123
                raise error
            return real(path, *args, **kwargs)

        monkeypatch.setattr(os, call, refuse)
    assert forge.mutable_inputs.source_paths(target) == {target / name: []}


def test_nested_directory_links_bind_identity_without_traversing(repository, capsys, tmp_path, monkeypatch):
    workspace, nested = repository
    forge, planning, target = workspace
    external = tmp_path / "external"
    external.mkdir()
    (external / "private.py").write_text("outside = True\n")
    symlink(nested / "external", external)
    symlink(nested / "self", nested)
    execute = forge.mutable_inputs.subprocess.run
    open_file = forge.mutable_inputs.os.open

    def bounded_inventory(argv, *args, **kwargs):
        assert Path(kwargs["cwd"]).resolve().is_relative_to(target)
        return execute(argv, *args, **kwargs)

    def contained_open(path, *args, **kwargs):
        assert not Path(path).resolve().is_relative_to(external)
        return open_file(path, *args, **kwargs)

    monkeypatch.setattr(forge.mutable_inputs.subprocess, "run", bounded_inventory)
    monkeypatch.setattr(forge.mutable_inputs.os, "open", contained_open)
    verify(workspace, capsys)
    (external / "private.py").write_text("outside = False\n")
    assert forge.verification.integration_report(planning, target)["success"]
    (nested / "external").unlink()
    symlink(nested / "external", target)
    assert not forge.verification.integration_report(planning, target)["success"]


@pytest.mark.parametrize("entry", [".", "..", "../outside", "absolute", "linked/nested"])
def test_git_boundaries_cannot_escape_or_recurse_without_progress(workspace, tmp_path, monkeypatch, entry):
    forge, planning, target = workspace
    external = tmp_path / "outside"
    (external / "nested").mkdir(parents=True)
    if entry == "linked/nested":
        symlink(target / "linked", external)
    name = str(external) if entry == "absolute" else entry
    calls = []

    def inventory(argv, *, cwd, **kwargs):
        calls.append(cwd)
        assert len(calls) == 1, "Invalid boundaries must be rejected before traversal"
        return subprocess.CompletedProcess(argv, 0, b"? " + name.encode() + b"\0")

    (target / ".git").mkdir()
    monkeypatch.setattr(forge.mutable_inputs.subprocess, "run", inventory)
    with pytest.raises(ValueError, match="target directory|repository boundary"):
        forge.mutable_inputs.verification_snapshot(planning, target)
    assert calls == [target]


@pytest.mark.parametrize("destination", ["root", "outside"])
def test_resolved_directory_boundaries_cannot_escape_or_recurse_to_root(workspace, tmp_path, monkeypatch, destination):
    forge, planning, target = workspace
    boundary = target / "boundary"
    boundary.mkdir()
    (target / ".git").mkdir()
    resolved = target if destination == "root" else tmp_path
    resolve = Path.resolve
    calls = []

    def inventory(argv, *, cwd, **kwargs):
        calls.append(cwd)
        assert len(calls) == 1, "Resolved boundaries must be checked before recursion"
        return subprocess.CompletedProcess(argv, 0, b"? boundary\0")

    monkeypatch.setattr(Path, "resolve", lambda path, *args, **kwargs:
                        resolved if path == boundary else resolve(path, *args, **kwargs))
    monkeypatch.setattr(forge.mutable_inputs.subprocess, "run", inventory)
    with pytest.raises(ValueError, match="repository boundary"):
        forge.mutable_inputs.verification_snapshot(planning, target)
    assert calls == [target]
