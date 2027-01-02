"""Clean up what this program leaves behind when it is stopped before it can do so itself: processes it started and folders it worked in."""

from __future__ import annotations

import os
import subprocess
import sys

HIDDEN = getattr(subprocess, "CREATE_NO_WINDOW", 0)  # On Windows, closing the terminal would take the helper along with it.
# Hears of each process and folder on a line of its own. Without the last word, the program that told it has ended, however it ended.
WATCH = """import os, shutil, signal, subprocess, sys, time
said = sys.stdin.buffer.read().decode("utf-8", "surrogateescape").split("\\n")
if said[-1] != "done":
    started = [word for word in said if word.isdigit()]
    def signalled(sign):  # How many of the groups are still there to hear it.
        heard = 0
        for word in started:
            try:
                os.killpg(int(word), sign)
                heard += 1
            except OSError:
                pass
        return heard
    if os.name == "nt":
        for word in started:
            subprocess.run([os.path.join(os.environ.get("SystemRoot", "C:/Windows"), "System32", "taskkill.exe"), "/T", "/F", "/PID", word], capture_output=True)
    elif signalled(signal.SIGTERM):  # A program that is asked can stop what it started outside its group.
        for _ in range(30):
            time.sleep(.1)
            if not signalled(0):
                break
        signalled(signal.SIGKILL)
    folders = [word for word in said if os.path.isabs(word)]
    for _ in range(20):  # Windows lets go of a stopped program's files a moment later.
        for folder in folders:
            shutil.rmtree(folder, ignore_errors=True)
        if not any(map(os.path.exists, folders)):
            break
        time.sleep(.1)"""


class Watch:
    """A small process that outlives this one, and cleans up after it unless it hears that this was done."""

    def __init__(self) -> None:
        self.process = subprocess.Popen([sys.executable, "-I", "-c", WATCH], stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                                        start_new_session=os.name == "posix", creationflags=HIDDEN)

    def over(self, thing: int | str) -> None:
        """Watch over a process that leads a group of its own, by its number, or over a folder, by its full path."""
        self.process.stdin.write(f"{thing}\n".encode("utf-8", "surrogateescape"))
        self.process.stdin.flush()

    def end(self, *, done: bool = True) -> None:
        """Let go, or have it clean up now what may still be there."""
        try:
            self.process.communicate(b"done" if done else b"", timeout=5)
        except (OSError, subprocess.TimeoutExpired):
            self.process.kill()
            self.process.wait(timeout=5)

    def __enter__(self) -> Watch:
        return self

    def __exit__(self, *_: object) -> None:
        self.end()
