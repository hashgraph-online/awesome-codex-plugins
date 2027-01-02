"""End an agent together with what it started, also what has a session of its own or outlives the agent.

Each agent gets a mark in its environment, which whatever it starts inherits. Linux shows the environment of a process, and so does macOS but for its own
programs, such as `/bin/bash`. Windows ends what a living agent started, and nothing that has outlived one."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
import os
from pathlib import Path
import signal
import subprocess
import sys
import time

from ..core import child_process as _child_process

MARK = "NICODEEN_AGENT"
END_SECONDS = 5  # For an agent to save its conversation when it is told to end, and for a server that it left behind.


def _processes(folder: Path = Path("/proc")) -> Iterator[tuple[str, str]]:
    """The number of every process and of the one that started it. Linux has them in files, and its small images have no `ps`."""
    for path in folder.glob("[0-9]*/stat"):
        try:
            yield path.parent.name, path.read_text(encoding="utf-8", errors="replace").rpartition(")")[2].split()[1]
        except (IndexError, OSError):
            pass  # It ended meanwhile.
    if not (folder / "self").exists():
        listed = _child_process.execute(["ps", "-A", "-o", "pid=,ppid="], Path.cwd(), timeout=END_SECONDS, output_limit=8 << 20)["stdout"]
        yield from (pair for line in listed.splitlines() if len(pair := tuple(line.split())) == 2)


def _below(process: int) -> list[int]:
    """Every process that one started, directly or not. Codex gives each command that it runs a session of its own, which a signal to the group misses."""
    under: dict[int, list[int]] = {}
    for child, parent in _processes():
        if child.isdigit() and parent.isdigit():
            under.setdefault(int(parent), []).append(int(child))
    found, left = [], [process]
    while left:
        left += (more := under.get(left.pop(), []))
        found += more
    return found


def _stands(process: str) -> str:
    """The folder that a process works in, or nothing where the system does not say."""
    if sys.platform != "darwin":
        try:
            return os.readlink(f"/proc/{process}/cwd")
        except OSError:
            return ""
    import ctypes  # Only macOS needs it, which has no such files.

    about = ctypes.create_string_buffer(2352)  # Its first 152 bytes say what kind of folder it is, and the 1,024 after them where.
    ctypes.CDLL("/usr/lib/libproc.dylib").proc_pidinfo(int(process), 9, ctypes.c_uint64(), about, len(about))  # 9 stands for PROC_PIDVNODEPATHINFO.
    return os.fsdecode(about.raw[152:1176].partition(b"\0")[0])


def _has(process: str, mark: str) -> bool:
    if sys.platform == "darwin":
        return mark in _child_process.execute(["ps", "-E", "-ww", "-o", "command=", "-p", process], Path.cwd(), timeout=END_SECONDS, output_limit=2 << 20)["stdout"]
    try:
        return mark.encode() in Path(f"/proc/{process}/environ").read_bytes()
    except OSError:
        return False  # It ended meanwhile, or belongs to somebody else.


def _left(mark: str, folder: Path) -> list[int]:
    """What an agent started that still works in its folder, such as a server. What works elsewhere can be a daemon that others use too."""
    real = os.path.realpath(folder)
    return [int(process) for process, _ in _processes() if process.isdigit() and Path(_stands(process)).is_relative_to(real) and _has(process, mark)]


def _tell(processes: Iterable[int], sign: int) -> None:
    for process in processes:
        try:
            os.kill(process, sign)
        except OSError:
            pass  # It ended meanwhile.


def end(process: subprocess.Popen, code: int | None, mark: str, folder: Path) -> int | None:
    """End an agent with everything it started, and let it save its conversation first. One that ended by itself can have left a server behind, which
    would keep its port and write on in a folder that somebody else gets or that goes."""
    below: list[int] = []
    if code is None and os.name != "nt":
        below = _below(process.pid)
        try:
            os.killpg(process.pid, signal.SIGTERM)
            process.wait(END_SECONDS)
        except (OSError, subprocess.TimeoutExpired):
            pass
    _child_process._terminate(process)
    if os.name != "nt":
        _tell(below, signal.SIGKILL)
        for sign in (signal.SIGTERM, signal.SIGKILL):
            until = time.monotonic() + END_SECONDS
            _tell(left := _left(mark, folder), sign)
            while left and time.monotonic() < until:
                time.sleep(0.1)
                left = _left(mark, folder)
    return process.poll()
