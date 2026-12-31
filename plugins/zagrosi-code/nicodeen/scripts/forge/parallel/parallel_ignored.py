"""What Git ignores in a checkout: the settings that a worktree gets, and what a cleaning or a merge would lose without a word."""

from __future__ import annotations

from collections.abc import Collection, Iterator
import filecmp
from itertools import starmap
import os
from pathlib import Path, PurePosixPath
import re

from ..changes import integrity as _integrity
from ..changes import leftover_files as _leftover_files
from ..changes import provenance as _provenance
from ..core import tool_files as _tool_files
from ..team.team_git import _REPOSITORY_ENV

# What test runners, compilers and other tools leave beside sources, and the folders that only they fill. A folder of another name, such as `results/`, can
# be somebody's own.
BUILT = re.compile(
    r"\.(?:d|gcda|gcno|sqlite3?-(?:journal|shm|wal)|tsbuildinfo)$"
    r"|(?:^|/)(?:\.coverage(?:\.[^/]*)?|\.[^/]*(?:cache|_status)|cover(?:age)?\.(?:json|lcov|out|xml)|lcov\.info|junit[^/]*\.xml|\.claude/settings\.local\.json)$"
    r"|(?:^|/)(?:(?:[^/]*[._-])?(?:build(?:[._-][^/]*)?|cache|logs?|out|output|te?mp(?:/[^/]+)?)|[^/]+[._-](?:info|modules|reports?|results?)|TestResults"
    r"|bin|cover(?:age)?|cypress/[^/]+|deps|DerivedData|dist|htmlcov|obj|Pods|target|vendor"
    r"|\.(?:angular|astro|aws-sam|bloop|bsp|bundle|clangd|coverage|cxx|dart_tool|devenv|direnv|docusaurus|eggs|expo|firebase|gradle|hypothesis|idea|ipynb_checkpoints|kotlin|metals|netlify|next|nox"
    r"|nuxt|nx|phpunit[^/]*|playwright[^/]*|pnpm-store|serverless|stack-work|svelte-kit|swiftpm|terraform|tox|turbo|vagrant|vercel|vite[^/]*|vs|webpack|wrangler|yarn))/$",
    re.IGNORECASE)
COMPILED = re.compile(r"\.(?:a|class|dll|dylib|exe|lib|o|obj|pdb|so)$|(?:^|/)bin/[^/]+$", re.IGNORECASE)  # Unless it is a text, as a drawn `.obj` is.
PROGRAMS = (b"\x7fELF", b"MZ", b"\xca\xfe\xba\xbe", b"\xcf\xfa\xed\xfe", b"\0asm")  # How the files begin that compilers make, whatever their name.
INCLUDE = ".worktreeinclude"  # The ignored files that every new worktree gets, in the words of a .gitignore. Claude Code reads it too.


def listed(root: Path, *words: str) -> list[str]:
    """The files that Git does not know and that it is told to ignore, by its own rules or by others."""
    return [name for name in (_provenance.git(root, "ls-files", "-z", "--others", "--ignored", *words) or "").split("\0") if name]


def among(folder: Path, names: Collection[str]) -> list[str]:
    """Those of these names that Git ignores. One that it takes no question about, such as one outside the checkout or behind a link, is none of
    them, and keeps nothing from the others."""
    asked, env = [*names], {key: value for key, value in os.environ.items() if key not in _REPOSITORY_ENV}
    ran = _integrity._git(folder, "check-ignore", "-z", "--stdin", env=env, stdin=b"".join(os.fsencode(name) + b"\0" for name in asked))
    if ran.returncode in {0, 1}:
        return [os.fsdecode(name) for name in ran.stdout.split(b"\0") if name]
    half = len(asked) // 2
    return [*among(folder, asked[:half]), *among(folder, asked[half:])] if half else []


def data(place: Path) -> bytes:
    """How a file begins that is no text, else nothing."""
    try:
        with place.open("rb") as file:
            return begin if b"\0" in (begin := file.read(8192)) else b""
    except OSError:
        return b""


def made(top: Path, name: str) -> bool:
    """Whether a tool made what Git ignores under a name, which ends with a slash where it is a folder."""
    if _tool_files.is_tool_file(name) or BUILT.search(name) or _leftover_files.JUNK.search(name) or (top / name / "pyvenv.cfg").is_file():
        return True
    begin = b"" if name.endswith("/") else data(top / name)
    return begin.startswith(PROGRAMS) or bool(begin and COMPILED.search(name))


def by_hand(top: Path, places: Collection[str]) -> list[str]:
    """What Git ignores in some places of a checkout, as Git takes them, and no tool is known to make: a `seed.db` among the fixtures, or a folder of notes,
    which goes by its name."""
    listed = _provenance.git(top, "status", "--porcelain=v1", "-z", "--ignored=matching", "--untracked-files=all", "--no-renames", "--", *places) if places else ""
    return [entry[3:] for entry in (listed or "").split("\0") if entry.startswith("!! ") and not made(top, entry[3:])]


def written(place: Path) -> float:
    """When a file got its words or its place, whatever date it bears. Never, if it is not there."""
    try:
        return max((about := place.lstat()).st_mtime, about.st_ctime)
    except OSError:
        return 0.0


def _pairs(here: Path, there: Path) -> Iterator[tuple[Path, Path]]:
    """Each file or link of one place, or the one that it is, after where another place would have it."""
    inside = there.is_dir() and not there.is_symlink()
    for place in (path for path in there.rglob("*") if path.is_symlink() or not path.is_dir()) if inside else [there]:
        yield here / place.relative_to(there), place


def _same(one: Path, other: Path) -> bool:
    if one.is_symlink() and other.is_symlink() and os.readlink(one) == os.readlink(other):
        return True
    return one.is_file() and other.is_file() and filecmp.cmp(one, other, shallow=False)


def is_only(here: Path, there: Path) -> bool:
    """Whether one place lacks a file of another, or has it in another version."""
    return not all(starmap(_same, _pairs(here, there)))


def is_work(here: Path, there: Path, since: float, known: Collection[Path]) -> bool:
    """Whether a worktree holds a file that this checkout lacks, beside those known already, or a newer version of one. A file that changed here as well
    since a moment is what the checks write in every checkout."""
    return any(place not in known and (not os.path.lexists(other) or written(place) > since >= written(other) and not _same(other, place))
               for other, place in _pairs(here, there))


def included(root: Path) -> list[str]:
    """The ignored files that the project wants in every worktree."""
    return among(root, listed(root, f"--exclude-from={root / INCLUDE}")) if (root / INCLUDE).is_file() else []


def settings_changed(root: Path, folder: Path, since: float) -> list[str]:
    """The ignored files that a worktree was given and that somebody changed there since, such as a `.env.test` that got one more line. Data, such as
    the database that the checks fill, is none of them."""
    return [name for name in included(root) if not _tool_files.in_tool_folder(name) and (folder / name).is_file() and written(folder / name) > since
            and not data(folder / name) and is_only(root / name, folder / name)]


def _there(folder: Path, name: str) -> str:
    """What lies where a file is to come: a file or a link in place of one of its folders, or something of its name. Or nothing."""
    above = next((str(place) for place in reversed(PurePosixPath(name).parents[:-1]) if (folder / place).is_symlink() or (folder / place).is_file()), "")
    return above or (name if os.path.lexists(folder / name) else "")


def in_the_way(folder: Path, commit: str) -> list[str]:
    """The files of a checkout that a merge of a commit would write over or remove without a word, because Git ignores them there."""
    def names(*words: str) -> set[str]:
        return {name for name in (_provenance.git(folder, "diff", "--name-only", "--no-renames", "-z", *words) or "").split("\0") if name}

    new = names("--diff-filter=d", f"HEAD...{commit}") & names("--diff-filter=A", "HEAD", commit)
    places = sorted({place for name in new if (place := _there(folder, name))})
    return listed(folder, "--exclude-standard", "--", *(f":(literal,top){place}" for place in places)) if places else []
