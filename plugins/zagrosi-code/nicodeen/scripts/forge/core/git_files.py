"""Ask Git about a project's files and commits: its answer as it is, as checked text, or as file names and modes."""

from __future__ import annotations

import hashlib
import os
import subprocess
from pathlib import Path

from . import answer_time

GIT_TIMEOUT_SECONDS = 120  # A very large project on a cold disk or a busy computer needs well over ten to be listed.
# Where a project's default branch may stand: at the remote, then here.
UPSTREAM = ("refs/remotes/origin/HEAD", "refs/remotes/origin/main", "refs/remotes/origin/master")
DEFAULT_REFS = (*UPSTREAM, "refs/heads/main", "refs/heads/master")


def checkout(folder: Path) -> Path | None:
    """The root of the Git checkout that holds a folder, or None outside Git."""
    return next((root for root in (folder, *folder.parents) if os.path.lexists(root / ".git")), None)


def git_result(target: Path, *args: str, data: bytes | None = None) -> subprocess.CompletedProcess[bytes]:
    return subprocess.run(["git", *args], cwd=target, input=data, capture_output=True,
                          timeout=answer_time.left(GIT_TIMEOUT_SECONDS), check=False)


def _answer(result: subprocess.CompletedProcess[bytes], command: str) -> bytes:
    if result.returncode != 0:
        raise ValueError(f"git {command} failed: {result.stderr.decode(errors='replace').strip()}")
    return result.stdout


def git_text(target: Path, *args: str, data: bytes | None = None) -> str:
    """What Git answers as text, or a ValueError with what it says is wrong."""
    return _answer(git_result(target, *args, data=data), args[0]).decode().strip()


def git_output(target: Path, *args: str) -> bytes:
    """What Git answers in bytes, or a ValueError with what it says is wrong. Paths are taken as written, never as patterns."""
    return _answer(git_result(target, "--literal-pathspecs", *args), args[0])


def git_names(target: Path, *args: str) -> list[str]:
    """The file names of an answer that `-z` ends with a zero byte each."""
    return [os.fsdecode(name) for name in git_output(target, *args).split(b"\0") if name]


def tree_modes(listing: bytes) -> dict[str, str]:
    """Each file a `git ls-tree -r -z` listing names, with its Git mode."""
    modes = {}
    for entry in listing.split(b"\0"):
        if entry:
            meta, _, name = entry.partition(b"\t")
            modes[os.fsdecode(name)] = meta.split(b" ", 1)[0].decode()
    return modes


def blob_hash(size: int, like: str):
    """The hash of Git's name for `size` bytes of content before any of them, of the kind that made the name `like`."""
    return hashlib.new("sha1" if len(like) == 40 else "sha256", b"blob %d\0" % size, usedforsecurity=False)


def blob_id(data: bytes, like: str) -> str:
    """Git's name for content, in the hash that made the name `like`."""
    named = blob_hash(len(data), like)
    named.update(data)
    return named.hexdigest()


def first_ref(target: Path, refs) -> str | None:
    """The first of refs that names a commit."""
    return next((ref for ref in refs if git_result(target, "rev-parse", "--verify", "-q", f"{ref}^{{commit}}").returncode == 0),
                None)
