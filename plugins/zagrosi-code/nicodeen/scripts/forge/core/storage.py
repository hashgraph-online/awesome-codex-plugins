"""Read and write files safely: atomic writes, JSON records, file locks, links, closed folders and a plan's state folder."""

from __future__ import annotations

from datetime import datetime, timezone
from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any, TypeVar
import json
import errno
import fnmatch
import os
import re
import stat
import subprocess
import sys
import tempfile
import time

from .. import CLI_PATH
from . import models as _models
from . import policy as _policy
from . import session as _session

_Got = TypeVar("_Got")
JUNCTION = 0xA0000003  # IO_REPARSE_TAG_MOUNT_POINT; the stat module names it only on Windows.


def linked(path: str | os.PathLike[str]) -> bool:
    """A symbolic link, or a Windows junction; either would send a write outside the named tree."""
    try:
        info = os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        return False
    return stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0) == JUNCTION


def read_no_follow(path: str, limit: int) -> bytes:
    """A regular file's bytes, refusing a link at the file or its folder; a FIFO never blocks the read."""
    for part in (path, os.path.dirname(path)):
        if linked(part):
            raise ValueError(f"{part} is a symbolic link or junction")
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
    descriptor = os.open(path, flags)
    with os.fdopen(descriptor, "rb") as handle:
        if not stat.S_ISREG(os.fstat(handle.fileno()).st_mode):
            raise ValueError(f"{path} is not a regular file")
        data = handle.read(limit + 1)
    if len(data) > limit:
        raise ValueError(f"{path} is larger than {limit} bytes")
    return data


IGNORE_ALL = b"*\n"
IGNORES_ALL = (b"*", IGNORE_ALL, b"*\r\n")  # Git reads each as one `*` line.


def ignored_folder(state: str, name: str) -> str:
    """`state/name`, made when missing, holding a `.gitignore` of `*` so Git never lists it; a link or a non-folder at
    either level, or a `.gitignore` that is a link, not a file of its own or holds anything but that line, is
    refused."""
    folder = os.path.join(state, name)
    for part in (state, folder):
        if linked(part):
            raise ValueError(f"{part} is a symbolic link or junction")
        try:
            os.mkdir(part)
        except FileExistsError:
            pass
        if linked(part) or not os.path.isdir(part):
            raise ValueError(f"{part} is not a folder")
    ignore = os.path.join(folder, ".gitignore")
    if not os.path.lexists(ignore):  # Renamed into place whole, so another run never reads it empty, and readable
        write_bytes(Path(ignore), IGNORE_ALL, new_mode=0o644)  # by all, so Git run as another user still reads it.
    if linked(ignore):
        raise ValueError(f"{ignore} is a symbolic link or junction")
    for _ in range(100):
        info = os.lstat(ignore)
        if info.st_nlink:  # None is left while another run, begun at the same time, puts its own in place of this one.
            break
        time.sleep(0.01)
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1:
        raise ValueError(f"{ignore} is not a regular file or has another hard link")
    longest = max(map(len, IGNORES_ALL))
    if info.st_size > longest or _once_free(Path(ignore), lambda: read_no_follow(ignore, longest)) not in IGNORES_ALL:
        raise ValueError(f"{ignore} does not hold just the line *; delete it to have it written again")
    return folder


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _read_utf_8(path: Path) -> str:
    try:
        return _once_free(path, lambda: path.read_text(encoding="utf-8"))
    except UnicodeDecodeError as exc:
        exc.reason += f" in {path}"  # Its message names no file.
        raise


def read_text(path: Path) -> str:
    context = _session._CLI_CONTEXT.get()
    if context is None or context["texts"] is None:
        return _read_utf_8(path)
    path = path.absolute()
    _session.observe_path(path)
    signature = file_signature(path)
    cached = context["texts"].get(path)
    if cached is None or cached[0] != signature:
        cached = (signature, _read_utf_8(path))
        context["texts"][path] = cached
    return cached[1]


def file_signature(path: Path, current=None) -> tuple:
    current = current or path.stat()
    signature = (current.st_dev, current.st_ino, current.st_size, current.st_mtime_ns, current.st_ctime_ns)
    if os.name == "nt" and stat.S_ISREG(current.st_mode):
        # Windows ctime is creation time; restored mtime cannot establish freshness.
        import hashlib
        with _once_free(path, lambda: path.open("rb")) as handle:
            return (*signature, hashlib.file_digest(handle, "sha256").digest())
    return signature


# Windows refuses to replace a file another process has open, as a reader holding no lock may for a moment, and to open
# one that is being replaced. Either is short, so the other waits for it this long.
REPLACE_WAIT_SECONDS = 2.0 if os.name == "nt" else 0.0


def temporary_folder(path: Path) -> str | Path:
    """The folder that holds `path`, for a temporary file that replaces it. `tempfile` takes a `..` out of a folder by its
    text, which after a link leads elsewhere."""
    return os.path.realpath(path.parent) if ".." in path.parts else path.parent


TEMPORARY = re.compile(r"\.(.+)\.[a-z0-9_]{8}")  # As `mkstemp` names it below.


def replaced_by(path: Path) -> Path | None:
    """The file that a temporary file of `_atomic_write` is about to replace, or None for a name it never gives."""
    match = TEMPORARY.fullmatch(path.name) if path.name.startswith(".") else None
    return path.with_name(match[1]) if match else None


@contextmanager
def _atomic_write(path: Path, mode: str, *, new_mode: int | None = None, **options):
    """Publish a file whole. A file that replaces another keeps its mode; a new one gets `new_mode`, else 0600."""
    descriptor, name = tempfile.mkstemp(prefix=f".{path.name}.", dir=temporary_folder(path))
    temporary = Path(name)
    try:
        with os.fdopen(descriptor, mode, **options) as handle:
            yield handle
            handle.flush()
            os.fsync(handle.fileno())
        if path.exists():
            temporary.chmod(path.stat().st_mode & 0o777)
        elif new_mode is not None:
            temporary.chmod(new_mode)
        _once_free(path, lambda: os.replace(temporary, path))
    finally:
        temporary.unlink(missing_ok=True)


def write_json(path: Path, payload: dict[str, Any]) -> None:
    """Publish complete bytes; a failed write leaves the previous state intact."""
    path.parent.mkdir(parents=True, exist_ok=True)
    content = json.dumps(payload, indent=2, sort_keys=True) + "\n"
    with _atomic_write(path, "w", encoding="utf-8") as handle:
        handle.write(content)


def write_bytes(path: Path, content: bytes, *, new_mode: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with _atomic_write(path, "wb", new_mode=new_mode) as handle:
        handle.write(content)


def load_json(path: Path) -> dict[str, Any]:
    text = read_text(path)
    try:
        return json.loads(text)
    except (ValueError, RecursionError) as exc:  # Up to Python 3.13, JSON nested too deep raises the second.
        error = exc if isinstance(exc, json.JSONDecodeError) else json.JSONDecodeError(str(exc), text, 0)
    error.args = (f"{path} is not valid JSON ({error})",)  # Its own message names no file.
    raise error


def planning_state_dir(planning_dir: Path) -> Path:
    """DEC-003: the state directory holding this plan's outputs, else an existing one, else `.nicodeen`.

    `team migrate` adds `.nicodeen/team.json` beside a root plan's Forge-era outputs; those outputs keep
    `.forge`, and outputs already in both directories fail closed rather than split further.
    """
    names = _policy.STATE_DIRS
    holding = [name for name in names
               if any(os.path.lexists(planning_dir / name / entry) for entry in _policy.PLAN_OUTPUTS)]
    if len(holding) > 1:
        raise _models.AmbiguousStateError(planning_dir, holding)
    existing = holding or [name for name in names if os.path.lexists(planning_dir / name)]
    return planning_dir / (existing[0] if existing else names[0])


def progress_name(where: Path | str, present) -> str:
    """The run's progress file name; both names present could split its events, so fail closed."""
    found = tuple(name for name in _policy.PROGRESS_FILES if present(name))
    if len(found) > 1:
        raise _models.AmbiguousProgressError(where, found)
    return found[0] if found else _policy.PROGRESS_FILES[0]


def progress_path(directory: Path) -> Path:
    return directory / progress_name(directory, lambda name: os.path.lexists(directory / name))


def expand_home(raw: str | os.PathLike[str]) -> Path:
    """`raw` with its `~` or `~user` replaced. Where no home folder is known, the error is an OSError, which callers
    answer as they do any path the system refuses."""
    try:
        return Path(raw).expanduser()
    except RuntimeError:
        raise OSError(f"No home folder is known for {raw}.") from None


def absolute_path_no_follow(raw: str | os.PathLike[str]) -> Path:
    """`raw` made absolute with its links kept, but a `..` goes where the system says, as in `real_path`: `link/../plan`
    may not be `plan`."""
    path = expand_home(raw).absolute()
    above = next((part for part in (path, *path.parents) if part.name == ".."), None)
    if above is None:
        return Path(os.path.abspath(path))
    folder, real = Path(os.path.abspath(above)), real_path(above)
    return (folder if real == real_path(folder) else real) / path.relative_to(above)


# Commands hold these locks across Git and subprocess work, so a waiter must outlast a peer's whole command. The OS
# releases a lock when its owner exits, so a long wait never outlives a crashed peer.
LOCK_WAIT_SECONDS = 60.0
_LOCK_BUSY = frozenset({errno.EACCES, errno.EAGAIN, errno.EDEADLK})


def _lock_first_byte(descriptor: int, *, release: bool = False) -> None:
    if os.name == "nt":
        import msvcrt
        os.lseek(descriptor, 0, os.SEEK_SET)
        msvcrt.locking(descriptor, msvcrt.LK_UNLCK if release else msvcrt.LK_NBLCK, 1)
    else:
        import fcntl
        fcntl.flock(descriptor, fcntl.LOCK_UN if release else fcntl.LOCK_EX | fcntl.LOCK_NB)


def _retry(action: Callable[[], _Got], timeout_seconds: float, transient: Callable[[OSError], bool]) -> _Got:
    """What action returns, retried with capped backoff while a transient error and the wait last; then the last error."""
    deadline = time.monotonic() + timeout_seconds
    delay = 0.01
    while True:
        try:
            return action()
        except OSError as exc:
            remaining = deadline - time.monotonic()
            if not transient(exc) or remaining <= 0:
                raise
            time.sleep(min(delay, remaining))
            delay = min(delay * 2, 0.1)


def _once_free(path: Path, action: Callable[[], _Got]) -> _Got:
    """What action returns, once no other process reads or replaces the file: see `REPLACE_WAIT_SECONDS`. A folder never opens."""
    return _retry(action, REPLACE_WAIT_SECONDS, lambda exc: isinstance(exc, PermissionError) and not os.path.isdir(path))


@contextmanager
def exclusive_lock(descriptor: int, timeout_seconds: float, busy: Callable[[], Exception]):
    """Hold an OS lock on descriptor, open for writing, retrying with capped backoff; raise busy() once the wait runs
    out. Windows locks the first byte, and other systems flock the whole file.

    Windows refuses a write onto a byte another handle has locked, so an empty lock file gets its first byte only once
    this lock is held; the byte stays for older helpers, which write it before locking when they find the file empty."""
    try:
        _retry(lambda: _lock_first_byte(descriptor), timeout_seconds, lambda exc: exc.errno in _LOCK_BUSY)
    except OSError as exc:
        if exc.errno not in _LOCK_BUSY:
            raise
        raise busy() from exc
    try:
        if os.fstat(descriptor).st_size == 0:
            os.write(descriptor, b"\0")
        yield
    finally:
        _lock_first_byte(descriptor, release=True)


PLAN_IGNORE_HEADER = (f"# Written by {_policy.PRODUCT}: its lock files stay out of commits. Delete this line to keep "
                      "your own rules here.\n").encode()


def owns_plan_ignore(path: Path) -> bool:
    """Whether `path` is the lock ignore file nicodeen keeps: a regular file, not a link, opening with its header.
    Raises OSError when it cannot tell, such as for a file it cannot read."""
    if path.is_symlink() or not path.is_file():
        return False
    with path.open("rb") as handle:
        return handle.read(len(PLAN_IGNORE_HEADER)) == PLAN_IGNORE_HEADER


# What the implementation folder's .gitignore names: itself, the plan's lock files and its findings records' locks.
PLAN_IGNORE_RULES = (".gitignore", *_policy.PLAN_LOCKS, f"code_review/**/*{_policy.FINDINGS_LOCK_SUFFIX}")


def _plan_implementation(lock_path: Path) -> Path | None:
    """The implementation folder of the plan that keeps the lock file `lock_path`, or None for any other lock."""
    for name in _policy.PLAN_LOCKS:
        parts = ("implementation", *name.split("/"))
        if lock_path.parts[-len(parts):] == parts:
            return lock_path.parents[len(parts) - 2]
    if lock_path.name.endswith(_policy.FINDINGS_LOCK_SUFFIX):
        for folder in lock_path.parents:
            if (folder.parent.name, folder.name) == ("implementation", "code_review"):
                return folder.parent
    return None


def _ignore_plan_locks(lock_path: Path) -> None:
    """When `lock_path` is one of a plan's lock files, keep the implementation folder's .gitignore naming exactly
    PLAN_IGNORE_RULES. Anything there that `owns_plan_ignore` does not claim, such as a link or a file without
    nicodeen's header, is the user's and stays as it is. The file only keeps locks out of commits, so failing to read
    or write it warns and the lock still guards its state."""
    implementation = _plan_implementation(lock_path)
    if implementation is None:
        return
    ignore = implementation / ".gitignore"
    body = PLAN_IGNORE_HEADER + "".join(f"/{rule}\n" for rule in PLAN_IGNORE_RULES).encode()
    try:
        if os.path.lexists(ignore) and (not owns_plan_ignore(ignore) or ignore.read_bytes() == body):
            return  # the user's, or nicodeen's and already current
        write_bytes(ignore, body, new_mode=0o644)  # Readable by all, so Git run as another user still reads it.
    except OSError as exc:
        print(f"{_policy.PRODUCT}: lock ignore file skipped: {exc}", file=sys.stderr)


@contextmanager
def file_lock(path: Path, timeout_seconds: float = LOCK_WAIT_SECONDS):
    """Lock a stable sibling inode; the OS releases it when its owner exits."""
    path.parent.mkdir(parents=True, exist_ok=True)
    lock_path = path.with_name(f"{path.name}.lock")
    with lock_path.open("a+b") as handle, exclusive_lock(
            handle.fileno(), timeout_seconds, lambda: TimeoutError(f"Timed out waiting for state lock: {lock_path}")):
        _ignore_plan_locks(lock_path)
        yield


def update_json_locked(path: Path, default_factory, mutator,
                       timeout_seconds: float = LOCK_WAIT_SECONDS) -> dict[str, Any]:
    with file_lock(path, timeout_seconds):
        state = load_json(path) if path.exists() else default_factory()
        mutator(state)
        write_json(path, state)
        return state


def real_path(raw: str | os.PathLike[str]) -> Path:
    """`raw` made absolute, its links followed as far as they lead, whether or not anything there can be read. One the
    system refuses though it can look up where that seems to lead stays as given: `closed/../plan` is not `plan`."""
    path = expand_home(raw).absolute()
    real = Path(os.path.realpath(path))
    return path if _refused(path) and not _refused(real) else real


def resolve_path(raw: str | os.PathLike[str]) -> Path:
    """The `real_path` of `raw`, once the system can look it up. A missing path resolves too."""
    return looked_up(real_path(raw))


def existing_path(raw: str | os.PathLike[str]) -> Path:
    """The `resolve_path` of `raw`, which must exist. `Path.resolve(strict=True)` words a looping link differently from
    one Python version to the next."""
    path = resolve_path(raw)
    path.stat()
    return path


def listed(folder: Path) -> Path:
    """`folder`, once this user may list it: one closed to them still looks up, yet walking it finds nothing."""
    os.scandir(folder).close()
    return folder


def _refused(path: Path) -> bool:
    try:
        looked_up(path)
    except OSError:
        return True
    return False


def looked_up(path: Path) -> Path:
    """`path`, once the system can tell whether anything is there; else its OSError, as for a looping link or below a
    closed folder. `Path.exists` and `Path.is_file` call the first missing, and from Python 3.14 on the second too."""
    for part in (path, *path.parents):  # On Windows a path below a looping link reads as missing; only the link tells.
        try:
            part.stat()
            break
        except FileNotFoundError:
            pass
        except NotADirectoryError:  # Nothing lies below a file, but `file/..` or a link to it leads nowhere.
            if part.name == ".." or os.path.islink(part):
                raise
    return path


def entries(folder: Path, pattern: str = "*") -> list[Path]:
    """What `folder` holds under names `pattern` matches, sorted; nothing where no folder is. `Path.glob` takes a
    folder it cannot list for an empty one; this raises why."""
    try:
        with os.scandir(folder) as listing:
            return sorted(folder / entry.name for entry in listing if fnmatch.fnmatch(entry.name, pattern))
    except FileNotFoundError:
        looked_up(folder)  # On Windows a folder below a looping link reads as missing.
    except NotADirectoryError:
        pass
    return []


def walk(top: Path, *, strict: bool = False,
         closed: Callable[[OSError], None] | None = None) -> Iterator[tuple[str, list[str], list[str]]]:
    """`os.walk` of `top`, raising for a folder it cannot list, which `os.walk` passes over as empty, or giving `closed`
    its error and going on. A folder below `top` that is gone by the time the walk reaches it took its files with it,
    unless `strict`, as for a tree to copy, which must not change while it is read."""
    def refuse(error: OSError) -> None:
        if (strict or not isinstance(error, (FileNotFoundError, NotADirectoryError))
                or error.filename == os.fspath(top)):
            if closed is None:
                raise error
            closed(error)

    return os.walk(top, onerror=refuse)


def has_record(path: Path, *, folder: bool = False) -> bool:
    """Whether a record is saved at `path`, a regular file or, with `folder`, a folder. Anything else there is an error: a
    link may lead nowhere, and opening a pipe can wait forever. One look decides, as another command may make or remove
    the record at any moment."""
    try:
        mode = path.stat().st_mode
    except (FileNotFoundError, NotADirectoryError):
        if os.path.islink(looked_up(path)):
            raise OSError(errno.EINVAL, "A broken link", str(path)) from None
        return False
    if not (stat.S_ISREG(mode) or folder and stat.S_ISDIR(mode)):
        raise OSError(errno.EINVAL, "Not a regular file", str(path))
    return True


def same_file(path: str | os.PathLike[str], other: str | os.PathLike[str]) -> bool:
    """Whether two paths lead to one file, even when they spell it in different letter cases, which macOS keeps as
    given. A path where nothing is leads to none."""
    try:
        return os.path.samefile(path, other)
    except (FileNotFoundError, NotADirectoryError):
        return False


def holds(folder: Path, path: Path) -> bool:
    """Whether `path` is `folder` or lies below it, even when they spell it in different letter cases, which macOS keeps
    as given. Either may be missing."""
    return folder.exists() and any(part.samefile(folder) for part in (path, *path.parents) if part.exists())


def git(args: list[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, encoding="utf-8", errors="surrogateescape")


def git_info(target_dir: Path) -> dict[str, Any]:
    root_result = git(["rev-parse", "--show-toplevel"], target_dir)
    if root_result.returncode != 0:
        return {"available": False, "root": None}

    root = Path(root_result.stdout.strip())
    branch_result = git(["branch", "--show-current"], root)
    branch = branch_result.stdout.strip() if branch_result.returncode == 0 else ""
    head_result = git(["rev-parse", "--verify", "--quiet", "HEAD"], root)
    status_result = git(["status", "--porcelain"], root)
    dirty = [line for line in status_result.stdout.splitlines() if line.strip()] if status_result.returncode == 0 else []
    protected = branch in {"main", "master"} or branch.startswith(("release/", "release-", "hotfix/", "hotfix-"))

    return {
        "available": True,
        "root": str(root),
        "branch": branch or None,
        "head": head_result.stdout.strip() if head_result.returncode == 0 else None,
        "is_protected_branch": protected,
        "working_tree_clean": not dirty,
        "dirty_files": dirty,
    }


def current_plugin_root() -> Path:
    return Path(str(CLI_PATH)).resolve().parents[1]
