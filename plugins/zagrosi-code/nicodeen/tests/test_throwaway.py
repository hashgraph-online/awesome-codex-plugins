"""A temporary folder that cannot be removed costs nobody the answer that was found in it.

Windows refuses a file both its removal and new rights when a program still has it open that deleted it, as a browser does
with its profile. Python 3.11 and 3.12 raise there even with `ignore_cleanup_errors`, after the work is done."""

from __future__ import annotations

import ast
import ctypes
import os
from pathlib import Path
import shutil
import tempfile
import time

import pytest

from forge_test_helpers import ROOT, load_zagrosi_module

ThrowawayFolder = load_zagrosi_module().throwaway.ThrowawayFolder
# The plain folder raises when it cannot be removed. These want that, or run on their own, without the other modules.
PLAIN = {
    "team_plans.py": ("forge-plan-", "part of a plan, inside .git"),
    "plugin_cache.py": (".tmp-", "part of a plugin, beside the installed one"),
    "stable_update/common.py": ("", "the updater runs on its own"),
    "run_workflow.py": ("nicodeen-kimi-", "the launcher runs on its own"),
}


@pytest.fixture
def held(monkeypatch):
    """The names of files that Windows would refuse to remove and to give new rights."""
    names: set[str] = set()

    def refusing(call):
        def answer(path, *args, **options):
            if not isinstance(path, int) and os.path.basename(path) in names:
                raise PermissionError(13, "Access is denied", path)
            return call(path, *args, **options)
        return answer

    monkeypatch.setattr(os, "unlink", refusing(os.unlink))
    monkeypatch.setattr(os, "chmod", refusing(os.chmod))
    return names


def filled(folder: str) -> list[Path]:
    files = [Path(folder, name) for name in ("a.txt", "deep/b.txt", "deep/c.txt", "z.txt")]
    for file in files:
        file.parent.mkdir(exist_ok=True)
        file.write_text("x", encoding="utf-8")
    return files


def test_a_file_that_is_let_go_a_moment_later_goes(held, monkeypatch, capsys):
    waits: list[float] = []

    def wait(seconds):
        waits.append(seconds)
        if len(waits) == 3:
            held.clear()

    monkeypatch.setattr("time.sleep", wait)
    with ThrowawayFolder(prefix="nicodeen-test-") as folder:
        filled(folder)
        held.add("b.txt")
    assert not os.path.exists(folder) and len(waits) == 3 and capsys.readouterr().err == ""


def test_a_file_that_stays_costs_neither_the_answer_nor_the_rest(held, monkeypatch, capsys):
    waits: list[float] = []
    monkeypatch.setattr("time.sleep", waits.append)

    def work():
        with ThrowawayFolder() as folder:
            filled(folder)
            held.add("b.txt")
            return folder

    folder = work()
    assert [path.name for path in Path(folder).rglob("*") if path.is_file()] == ["b.txt"]
    assert sum(waits) == pytest.approx(2) and capsys.readouterr().err == f"nicodeen: could not remove the temporary folder {folder}; a program may still be using it\n"
    held.clear()
    shutil.rmtree(folder)


def test_what_is_written_while_the_folder_goes_goes_too(monkeypatch, capsys):
    """A compiler's helper may finish a file when the tests have long ended."""
    rmdir, late = os.rmdir, ["one", "two"]
    monkeypatch.setattr("time.sleep", lambda _: None)
    with ThrowawayFolder() as folder:
        def busy(path, *args, **options):
            if late and os.path.basename(path) == os.path.basename(folder):
                Path(folder, late.pop()).touch()
            return rmdir(path, *args, **options)

        filled(folder)
        monkeypatch.setattr(os, "rmdir", busy)
    assert not os.path.exists(folder) and not late and capsys.readouterr().err == ""


def test_an_error_in_the_work_is_the_one_that_is_told(held, monkeypatch):
    monkeypatch.setattr("time.sleep", lambda _: held.clear())
    with pytest.raises(ZeroDivisionError), ThrowawayFolder() as folder:
        filled(folder)
        held.add("b.txt")
        1 / 0
    assert not os.path.exists(folder)


def test_what_is_read_only_goes_too(capsys):
    with ThrowawayFolder() as folder:
        files = filled(folder)
        for path in (*files, files[1].parent):
            path.chmod(0o500)
    assert not os.path.exists(folder) and capsys.readouterr().err == ""


@pytest.mark.parametrize("error", [PermissionError(13, "Access is denied"), RecursionError("maximum recursion depth exceeded")])
def test_the_folder_goes_where_python_gives_up(error, monkeypatch):
    def give_up(folder):
        raise error

    with monkeypatch.context() as patch, ThrowawayFolder() as folder:
        filled(folder)
        patch.setattr(tempfile.TemporaryDirectory, "cleanup", give_up)
    assert not os.path.exists(folder)


@pytest.mark.skipif(os.name != "nt", reason="only Windows keeps a deleted file in its place while a program has it open")
def test_a_file_deleted_while_a_program_has_it_open_goes_with_the_program(monkeypatch, capsys):
    from ctypes import wintypes

    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateFileW.restype = wintypes.HANDLE
    kernel.CreateFileW.argtypes = [wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, wintypes.LPVOID, wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE]
    kernel.SetFileInformationByHandle.argtypes = [wintypes.HANDLE, ctypes.c_int, wintypes.LPVOID, wintypes.DWORD]
    kernel.CloseHandle.argtypes = [wintypes.HANDLE]
    read, delete, share_all, existing, disposition = 0x80000000, 0x10000, 7, 3, 4
    with ThrowawayFolder() as folder:
        file = str(filled(folder)[1])
        program, eraser = (kernel.CreateFileW(file, access, share_all, None, existing, 0, None) for access in (read, delete))
        assert kernel.SetFileInformationByHandle(eraser, disposition, ctypes.byref(ctypes.c_ubyte(1)), 1), ctypes.get_last_error()
        kernel.CloseHandle(eraser)
        for refused in (os.unlink, lambda path: os.chmod(path, 0o700)):
            with pytest.raises(PermissionError):
                refused(file)
        pause, running = time.sleep, [program]

        def wait(seconds):
            while running:
                kernel.CloseHandle(running.pop())
            pause(seconds)

        monkeypatch.setattr("time.sleep", wait)
    assert not os.path.exists(folder) and not running and capsys.readouterr().err == ""


def test_a_plain_temporary_folder_has_a_reason():
    unexplained, explained, quiet = [], set(), []
    for path in sorted((ROOT / "scripts").rglob("*.py")):
        name = path.relative_to(ROOT).as_posix()
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Call) and ast.unparse(node.func).endswith("TemporaryDirectory"):
                known = [file for file, (prefix, _) in PLAIN.items() if name.endswith("/" + file) and prefix in ast.unparse(node)]
                explained.update(known)
                unexplained += [] if known else [f"{name}:{node.lineno}"]
            if isinstance(node, ast.keyword) and node.arg == "ignore_cleanup_errors":
                quiet.append(path.name)
    assert not unexplained, "Use throwaway.ThrowawayFolder, or say in PLAIN why a failed removal has to raise"
    assert explained == PLAIN.keys() and quiet == ["throwaway.py"], "Python's ignore_cleanup_errors tries once, and can raise all the same"
