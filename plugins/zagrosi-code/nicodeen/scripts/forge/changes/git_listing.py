"""What Git passes over without failing, so that a command never answers for fewer files than there are.

A listing of untracked files leaves out a folder closed to this user with only a warning, and `git status`, `git diff`
and `git add` leave out what it tracks there too.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator, Mapping
from contextlib import suppress
import errno
import os
from pathlib import Path
import re
import subprocess

from ..core import storage
from ..team.team_git import _REPOSITORY_ENV

# `unopened` reads Git's warnings in English. Only `ls-files` runs in this locale: the filters other commands run, such
# as a clean filter that sorts, may depend on the user's.
C_LOCALE = {"LC_ALL": "C"}
TIMEOUT_SECONDS = 120
# Git names a folder it could not open from the top of the work tree, '.' for the top and any other with a closing
# slash, and then the system's reason.
_WARNING = b"warning: could not open directory '"
_UNOPENED = re.compile(rb"^" + re.escape(_WARNING) + rb"(.+)': (.+?)\r?$", re.MULTILINE)
# The end of such a warning on a line of its own: the name holds a line break, which Git writes as is.
_REST = re.compile(rb"^(?!" + re.escape(_WARNING) + rb").*/': ", re.MULTILINE)
_REMOVED = {b"No such file or directory", b"Not a directory"}


def shown(name: bytes) -> str:
    """Git's bytes as text to show, whatever their encoding."""
    return name.decode("utf-8", "backslashreplace")


def _ignore_line(name: bytes) -> str:
    """A .gitignore line for exactly the folder Git names `name` from the top of its work tree: anchored by the leading
    slash, glob characters escaped, and each byte that does not decode matched by '?', which matches one byte."""
    escaped = re.sub(r"[][\\*?]", r"\\\g<0>", name.decode("utf-8", "surrogateescape"))
    return "/" + re.sub(r"[\udc80-\udcff]", "?", escaped)


def unlisted(exc: OSError, remedy: str) -> OSError:
    """The system's reason a folder cannot be listed, followed by what lets nicodeen read the tree."""
    where = "" if exc.filename is None else f": {os.fspath(exc.filename)!r}"
    return OSError(exc.errno, f"{exc.strerror}{where}. {remedy}")


def unlisted_by_git(exc: OSError, said: bytes | None) -> OSError:
    """Why a folder of a tree Git did not list cannot be listed, with what Git `said`. Git that refused a repository,
    such as one another user owns or a worktree's that is gone, may list the tree once that is settled. Where no
    repository holds the tree, Git has nothing more to say."""
    refusal = next(iter(shown(said or b"").strip().splitlines()), "")
    if refusal.startswith("fatal: not a git repository (or any "):
        refusal = ""
    return unlisted(exc, "Make it readable: nicodeen reads every folder of a target that Git does not list."
                         + (f" Git did not list it: {refusal}" if refusal else ""))


def named_from(top: Path, error: Exception) -> str:
    """The error, with what it names below `top` named from there and the home folder, whose name is the account's, as
    `~`: for a report others read, or of a checkout that is gone by then."""
    said = str(error)
    for folder, short in ((top, ""), (os.path.realpath(top), ""), (os.path.expanduser("~"), f"~{os.sep}")):
        path = f"{folder}{os.sep}"
        spelled = "|".join(map(re.escape, (path, path.replace("\\", "\\\\"))))  # As Python quotes it, on Windows.
        said = re.sub(rf"(?<=['\" ])(?:{spelled})", lambda _, short=short: short, said)
    return said


def look_up_entry(path: Path) -> os.stat_result | None:
    """What entry `path` is, or None where nothing is. It raises why the system cannot tell, as below a folder closed to
    this user, which it names and Python 3.14 and later take for a missing file. The entry is not followed, so a link Git
    tracks binds as a link, even one that loops. A name the system cannot hold, as Windows refuses a line break with
    EINVAL, holds nothing."""
    try:
        return os.lstat(path)
    except (FileNotFoundError, NotADirectoryError):
        pass  # The work tree lost it since Git listed it.
    except PermissionError as exc:
        closed = next(filter(os.path.lexists, path.parents), path)  # The nearest folder that shows, not what it holds.
        raise unlisted(PermissionError(exc.errno, exc.strerror, closed), "Make it readable.") from exc
    except OSError as exc:
        if exc.errno != errno.EINVAL:
            raise
    return None


def _own(env: Mapping[str, str]) -> dict[str, str]:
    """`env` without what names a repository, so that Git reads the one that holds the folder it runs in."""
    return {key: value for key, value in env.items() if key not in _REPOSITORY_ENV}


def _ask(folder: Path, env: Mapping[str, str], *args: str) -> tuple[bytes, bytes]:
    """What Git answers about a folder it could not open, and its warnings: nothing where it takes too long."""
    try:
        result = subprocess.run(["git", *args], cwd=folder, env=env, capture_output=True, timeout=10, check=False)
    except (OSError, subprocess.SubprocessError):
        return b"", b""
    return result.stdout, result.stderr


def linked(folder: Path, name: Path) -> bool:
    """Whether a link stands below `folder` where Git tracks the folder `name` or one above it. Git follows none: it
    takes the files it tracks there for deleted."""
    return any(os.path.islink(folder / part) for part in (name, *name.parents) if part.name)


def unseen(folder: Path, names: Iterable[bytes]) -> dict[bytes, OSError]:
    """Why the system cannot look up what Git tracks below `folder` under `names`, by the folder that holds each name:
    one tells for all beside it."""
    found, seen = {}, {}
    for name in names:
        seen.setdefault(os.path.dirname(name), name)
    for parent, name in seen.items():
        try:
            look_up_entry(folder / os.fsdecode(name))
        except OSError as exc:
            if not linked(folder, Path(os.fsdecode(parent))):
                found[parent] = exc
    return found


def _cause(top: Path, within: bytes, name: bytes, reason: bytes, env: Mapping[str, str],
           ignores: Path) -> OSError | None:
    """Why Git could not open the folder it names `name`, for a listing of the folder `within` the work tree at `top`.
    The file `ignores` is the one to add the folder to."""
    said = f"Git could not open {shown(name)} in the work tree at {top}: {shown(reason)}."
    named = b"" if name == b"." else name
    folder = top / os.fsdecode(named)
    if reason in _REMOVED and not os.path.isdir(folder):
        return None
    try:
        storage.listed(folder)
    except PermissionError as exc:
        # Ignored, a folder still holds the files Git tracks there.
        if named == within or _ask(top, env, "--literal-pathspecs", "ls-files", "-z", "--cached", "--",
                                   os.fsdecode(name))[0]:
            return unlisted(exc, "Make it readable.")
        # A rule that takes the folder back, such as `!*/`, outranks the exclude file.
        if _ask(top, env, "check-ignore", "--no-index", "-v", "--", f"./{os.fsdecode(name.rstrip(b'/'))}")[0]:
            ignores = top / ".gitignore"
        # Git never opens a folder it ignores whole; one whose files alone it ignores it must, as a later rule may take
        # some back.
        return unlisted(exc, f"Make it readable, or have Git ignore the whole folder, such as with the line "
                             f"{_ignore_line(name)} in {ignores}.")
    except OSError:  # Such as a name whose control characters Git wrote as '?'.
        return OSError(said)
    # Made again since Git found none, a folder holds files its listing left out; that Git names another, such as one
    # of control characters by the name of one that opens, says nothing of it.
    return OSError(f"{said} It opens now: run again." if reason in _REMOVED else said)


def _told(warnings: bytes) -> list[tuple[bytes, bytes]] | None:
    """Each folder that Git says it could not open, with the system's reason; None when it cuts a long warning, its reason
    first, or a name holds a line break."""
    named = _UNOPENED.findall(warnings)
    return None if warnings.count(_WARNING) > len(named) or _REST.search(warnings) else named


def closed(warnings: bytes) -> list[str]:
    """The folders Git could not open, as it names them from the top of the work tree; not one that is gone by then."""
    if (named := _told(warnings)) is None:
        raise OSError(f"Git could not open a folder: {shown(warnings).strip()!r}")
    return [os.fsdecode(name) for name, reason in named if reason not in _REMOVED]


def unopened(folder: Path, warnings: bytes | None, env: Mapping[str, str] | None = None, *,
             shared: bool = False) -> Iterator[OSError]:
    """Why Git could not open each folder below `folder` whose untracked files its listing left out, by the `warnings`
    it gave in the C locale. A folder removed while Git listed the tree took its files with it. To leave a folder out,
    each suggests this repository's own exclude file, as an edit of the tree would itself be a change; with `shared`,
    the `.gitignore` that every checkout gets."""
    warnings, env = warnings or b"", os.environ if env is None else env
    named = _told(warnings)
    if named is None:
        said = shown(warnings).strip()  # Escaped, so such a name starts no line of its own, as in a brief.
        yield OSError(f"Git could not open a folder in the work tree holding {folder}: {said!r}")
        return
    if not named:
        return
    located = _ask(folder, env, "rev-parse", "--show-toplevel", "--show-prefix", "--git-path",
                   "info/exclude")[0].splitlines()
    for name, reason in named:
        if len(located) != 3:
            yield OSError(f"Git could not open {shown(name)} in the work tree holding {folder}: {shown(reason)}.")
            continue
        top, within = Path(os.fsdecode(located[0])), located[1]
        ignores = top / ".gitignore" if shared else Path(os.path.normpath(folder / os.fsdecode(located[2])))
        if error := _cause(top, within, name, reason, env, ignores):
            yield error


def refuse_unopened(folder: Path, warnings: bytes | None, env: Mapping[str, str] | None = None, *,
                    shared: bool = False) -> None:
    """Raise the first cause `unopened` finds."""
    for error in unopened(folder, warnings, env, shared=shared):
        raise error


def _read(folder: Path, env: Mapping[str, str] | None, *, others: bool = True, shared: bool = False) -> list[bytes]:
    """The files below `folder` that Git neither tracks nor ignores, by their names there; none without `others`. Raises
    OSError for a folder Git cannot open to list them and for a file it tracks but cannot look up, submodules included,
    and ValueError when Git cannot list. Without `env`, Git reads the repository that holds `folder`, whatever the
    inherited variables name."""
    own = _own(os.environ if env is None else env)
    env = {**(own if env is None else env), **C_LOCALE}
    try:
        result = subprocess.run(["git", "--no-optional-locks", "ls-files", "-z", "-t", "--stage", "--cached",
                                 *(["--others", "--exclude-standard"] if others else [])], cwd=folder, env=env,
                                capture_output=True, timeout=TIMEOUT_SECONDS, check=False)
    except (OSError, subprocess.SubprocessError) as exc:
        raise ValueError(f"Git is unavailable: {exc}") from exc
    if result.returncode:
        raise ValueError(shown(result.stderr or b"").strip() or "git ls-files failed.")
    refuse_unopened(folder, result.stderr, env, shared=shared)
    names, tracked, submodules = [], [], set()
    for entry in filter(None, result.stdout.split(b"\0")):
        tag, _, rest = entry.partition(b" ")
        if tag == b"?":
            names.append(rest)
            continue
        header, _, name = rest.partition(b"\t")
        tracked.append(name)
        if header.startswith(b"160000 "):
            submodules.add(name)
    for error in unseen(folder, tracked).values():
        raise error
    for name in submodules:
        submodule = folder / os.fsdecode(name)
        if linked(folder, Path(os.fsdecode(name))):
            continue
        look_up_entry(submodule / ".git")
        if os.path.lexists(submodule / ".git"):
            # As Git reads it: whoever owns it, the repository that holds it vouches for it. One it cannot read either
            # fails the caller's own status or diff, which names it, or counts as not checked out.
            with suppress(ValueError):
                _read(submodule, {**own, "GIT_DIR": ".git"}, others=others, shared=shared)
    return names


def untracked(folder: Path, env: Mapping[str, str] | None = None) -> list[bytes]:
    """The files below `folder` that Git neither tracks nor ignores, by their names there. Once this returns, `git diff`
    and `git add` pass over nothing there: `_read` says what it raises."""
    return _read(folder, env)


def refuse_unseen(folder: Path, env: Mapping[str, str] | None = None, *, others: bool = True,
                  shared: bool = False) -> None:
    """Raise, as `_read` says, for what `git status` would pass over below `folder`, or without `others`, as for
    `--untracked-files=no`, for the files Git tracks alone."""
    _read(folder, env, others=others, shared=shared)


def passed_over(folder: Path, target: Path) -> bool:
    """Whether Git's listings of `target` never open `folder`: a submodule, or one it ignores whole and tracks nothing
    in. Of a target it ignores whole itself, that says nothing."""
    own = _own(os.environ)
    if entries := _ask(folder.parent, own, "--literal-pathspecs", "ls-files", "-z", "--stage", "--", folder.name)[0]:
        return entries.startswith(b"160000 ")

    def ignored(place: Path, name: str) -> bool:  # Without the index: its files would match a name that is a pattern.
        return bool(_ask(place, own, "check-ignore", "--no-index", "--", name)[0])

    # A leading `*` matches the top of a work tree, too, which Git never ignores.
    return ignored(folder.parent, f"./{folder.name}") and not (
        _ask(target, own, "rev-parse", "--show-prefix")[0].strip() and ignored(target, "."))


def advised(error: OSError) -> OSError:
    """Why a walk could not list a folder, with the advice of `unopened` where Git would list its files. Elsewhere, as
    outside Git or in a submodule, no ignore line helps."""
    folder, env = Path(error.filename), {**_own(os.environ), **C_LOCALE}
    _, warnings = _ask(folder.parent, env, "--literal-pathspecs", "ls-files", "-z", "--others", "--exclude-standard",
                       "--", folder.name)
    return next(unopened(folder.parent, warnings, env), None) or unlisted(error, "Make it readable.")
