"""Where the two versions of a site come from that `design compare` holds side by side: Git, a folder, an address, or a server started in a copy of each."""
from __future__ import annotations

from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from functools import cached_property
import os
from pathlib import Path, PurePosixPath
import posixpath
import re
import shlex
import shutil
import threading
from urllib.parse import urlsplit

from ..changes import change_range, provenance
from ..core import left_behind
from ..overnight import unattended
from ..pull_requests import rehearsal
from . import design as _design
from . import version_servers
from .site_pages import file_named, git_names, ignored, path_of, shown

INSTALLED = version_servers.INSTALLED
UNBUILT = {".ts", ".tsx", ".jsx", ".vue", ".svelte", ".astro", ".scss", ".sass", ".less"}  # A browser takes none of these as they are.
UNKEPT = "which Git does not keep, so there is no old one to compare with. If it is built, give the command that builds and serves the site with --serve, or a folder with the old build with --before."
UNMADE = "which Git ignores and which is not here. Have a --serve command make it in both versions, or make it here and in a folder with the old version, and name that one with --before."
LISTS = ("--name-only", "--no-renames", "--ignore-submodules=none", "-z")  # A project may tell Git to pass over what changed in a submodule.
POINTER = re.compile(rb"version https://git-lfs\.github\.com/spec/v1\n(?:.*\n)*?oid sha256:([0-9a-f]{64})\n")
Changed = Callable[[], "list[str] | None"]  # The changed files that a look at the new version asked for, or None where nobody can tell.


class OutOfReach(ValueError):
    """A page needs a file that no old version can be had of here. The words go on from the name of the page."""


@dataclass
class Version:
    """One side: a folder to serve pages from, or the address of a server."""
    folder: Path | None = None
    address: str = ""
    within: Path | None = None  # The project it is a part of, which its links may lead to.

    @contextmanager
    def open(self, home: str) -> Iterator[_design._Server | None]:
        """A server for one folder in it, or None where there is a server already."""
        if self.folder is None:
            yield None
        else:
            with _design._served(self.folder / home, self.within) as server:
                yield server


@dataclass
class Versions:
    """Both sides, and what can be said of the files between them."""
    before: Version
    now: Version
    named: str  # What the new version is compared with.
    changed: set[str] | None = None  # Files that Git finds changed, by their path from the new version's folder.
    unseen: set[str] = field(default_factory=set)  # The same where a server shows them, so that nobody knows on which page.
    missing: dict[str, str] = field(default_factory=dict)  # Files whose old version is out of reach, and why.
    submodules: dict[str, str] = field(default_factory=dict)  # Those that changed, as `_submodules` gives them, by their path from the same folder.
    notes: list[str] = field(default_factory=list)
    guessed: str = ""  # Why nobody can tell where the branch began, so that its own commits were left out.
    left: version_servers.LeftOut | None = None  # What copies of a project went without.
    unkept: bool = False  # Whether the folder holds what a page may load and Git ignores, so that nobody knows whether it changed.
    site: str = ""  # The project and its branch.
    restless: set[str] = field(default_factory=set)  # Files that changed while they were looked at.
    absent: set[str] = field(default_factory=set)  # Files that a page asked for and neither version has.
    loaded: set[str] = field(default_factory=set)  # Changed files that a page asked for, by the names that Git has for them.
    packed: bool = False  # Whether a page asked for a file of an installed package.

    @contextmanager
    def open(self, home: str = "") -> Iterator[tuple[str, str, Changed, Callable[[], None]]]:
        """The addresses of both for one look at the site in `home`, and what to ask once the new one has loaded and once the old one has."""
        def reached() -> None:
            for path in [*before.seen] if before else []:  # The new page may have dropped it.
                self._reached(path.relative_to(self.before.folder).as_posix())

        with self.before.open(home) as before, self.now.open(home) as now:
            yield (before.address if before else self.before.address, now.address if now else self.now.address,
                   lambda: self._differing(now.seen) if before and now else None, reached)
            for server in filter(None, (before, now)):
                self.restless |= server.changed

    def path_of(self, address: str) -> str:
        """What follows the address of a version in that of a page, so that the page can be opened in both."""
        for site in (side.address for side in (self.now, self.before) if side.address):
            if address == site or address.startswith((f"{site}/", f"{site}?", f"{site}#")):
                return path_of(address[len(site):])
        return path_of(address)

    def _differing(self, asked: Iterable[Path]) -> list[str]:
        """The changed files among those a page asked for."""
        found = []
        for path in list(asked):
            name = path.relative_to(self.now.folder).as_posix()
            if path.suffix.lower() in UNBUILT:
                raise OutOfReach(f"loads {name}, which no browser can run before it is built, so this site needs its server. {version_servers.advice(self.now.folder)}")
            home, was = self._reached(name), self.before.folder / name
            if not path.exists() and not was.exists():
                if self.changed is not None and path.suffix.lower() in (".css", ".js", ".mjs") and ignored(self.now.folder, [name]):
                    raise OutOfReach(f"loads {name}, {UNMADE}")
                self.absent.add(name)
            if self.changed is None or home and (was.exists() or not ignored(self.now.folder / home, [posixpath.relpath(name, home)])):
                changed = set() if version_servers.alike(was, path) else {name}
            else:
                changed = self.changed & self._names(path, name) or self._unlisted(path, was, name)
            if changed:
                found.append(name)
                self.loaded |= changed
        return sorted(found)

    def edited(self, name: str | None) -> bool:
        """Whether the file of a page is another one than before, as far as it is a file."""
        if not name or not self.now.folder or not self.before.folder:
            return False
        return not version_servers.alike(self.before.folder / name, self.now.folder / name) if self.changed is None else name in self.changed

    def _reached(self, name: str) -> str:
        """The submodule that a file lies in, if that one changed. A file whose old version is out of reach ends the look at a page that loads it."""
        home = next((home for home in map(str, PurePosixPath(name).parents) if home in self.submodules), "")
        if why := self.missing.get(name) or self.submodules.get(home):
            self.loaded.add(name)
            raise OutOfReach(f"loads {name}, whose old version is out of reach: {why}")
        return home

    def met(self, addresses: Iterable[str]) -> None:
        """Make sure that a server had the old version of all that a page asked it for. It may give a file another folder, or a name with a number in it."""
        for name in self.missing:
            file = PurePosixPath(name)
            if any(map(re.compile(rf"(?:^|/){re.escape(file.stem)}(?:[.-][\w-]{{6,}})?{re.escape(file.suffix)}(?![\w.-])").search, addresses)):
                self._reached(name)

    def _unlisted(self, path: Path, was: Path, name: str) -> set[str]:
        """The name of a file that Git lists as no change of this repository, if it changed all the same. What Git doesn't keep comes from the new version, if it is installed and not built."""
        folder = self.now.folder
        other = next((home.relative_to(folder).as_posix() for home in path.parents if home != folder and home.is_relative_to(folder) and (home / ".git").exists()), "")
        if path.is_file() and not was.exists():
            installed = not INSTALLED.isdisjoint(PurePosixPath(name).parts)
            if f"{other}/" in self.changed or (not other or other in self.submodules) and not installed:
                raise OutOfReach(f"loads {name}, {UNKEPT}")
            self.packed |= installed
            was.parent.mkdir(parents=True, exist_ok=True)
            half = was.with_name(f"{was.name}.{threading.get_ident()}")  # Another look may be reading it.
            shutil.copy2(path, half)
            os.replace(half, was)
        return set()

    def _names(self, path: Path, name: str) -> set[str]:
        """A file's name in this folder, and the one that Git knows it by, where a link leads to it or the disk takes large and small letters for the same."""
        found = {name}
        with suppress(ValueError):  # The link leads to another drive.
            found.add(Path(os.path.relpath(os.path.realpath(path), os.path.realpath(self.now.folder))).as_posix())
        for one in self._spelled.get(name.casefold(), ()):
            with suppress(OSError):
                found |= {one} if path.samefile(self.now.folder / one) else set()
        return found

    @cached_property
    def _spelled(self) -> dict[str, list[str]]:
        found: dict[str, list[str]] = {}
        for name in self.changed or ():
            found.setdefault(name.casefold(), []).append(name)
        return found


def elsewhere(version: str | None, root: Path) -> bool:
    """Whether it is a folder or an address, and not one of Git's versions. A branch goes before a folder of the same name, which can be written `./main`."""
    return bool(version and (_design.ADDRESS.match(version) or (folder := file_named(version)) and folder.is_dir() and provenance.commit_id(root, version) is None))


def _side(value: str) -> Version:
    """A folder or an address, as a person names it."""
    if _design.ADDRESS.match(value):
        site = urlsplit(value)
        return Version(address=f"{site.scheme}://{site.netloc}{site.path.rstrip('/')}")
    folder = file_named(value)
    if not folder or not folder.is_dir():
        raise ValueError(f"{shown(value)} is no folder and no address. To look at another branch, check it out beside this one with `git worktree add`, and name its folder.")
    return Version(folder=folder)


@contextmanager
def versions(root: Path, before: str | None, after: str | None, serve: str | None) -> Iterator[Versions]:
    """The two versions of the site in `root`. Without other words they are its files as this branch found them and as they are now."""
    now = _side(after) if after else Version(folder=root)
    if elsewhere(before, root):
        if serve:
            raise ValueError("--serve starts both versions from Git. Leave it out when --before names a folder or an address.")
        yield Versions(_side(before), now, shown(before))
        return
    if after:
        raise ValueError("--after goes with a --before that names a folder or an address: Git's versions are compared with the files as they are here.")
    try:
        repo = provenance.repo_root(root)
    except ValueError:
        raise ValueError(f"{root} is in no Git repository, so say with --before where the old version is: a folder or an address.") from None
    if serve:
        unattended.check_line(serve.replace("{port}", "1"), repo)  # As a shell reads it, with a number there.
    start, head = change_range.start_of(repo, before), provenance.commit_id(repo, "HEAD")
    inside = root.resolve().relative_to(repo).as_posix()
    known = f"where this branch left {start.ref}" if start.ref else "the last commit" if start.commit == head else before
    named = ", ".join(filter(None, (start.commit[:9], known if known != start.commit[:len(known or "")] else "")))
    places = ["."] if serve or inside == "." else [inside, *_linked(repo, inside)]
    changed = {posixpath.relpath(name, inside) for name in (
        *git_names(repo, "diff", *LISTS, start.commit, "--", *places), *git_names(repo, "ls-files", "--others", "--exclude-standard", "-z", "--", *places))}
    notes, guessed = [start.note] if start.note else [], start.note if head and start.note and not start.tip else ""
    if before and Path(before).is_dir():
        notes.append(f"There is a folder named {before} here too. Write ./{before} for that one.")
    with rehearsal.scratch(repo, dict(os.environ), within=version_servers.beside(repo) if serve else None) as (checkout, setup), left_behind.Watch() as watch:
        watch.over(str(checkout.parent))
        try:
            rehearsal._git(checkout, setup, "read-tree", start.commit)
            if there := [place for place in places if git_names(checkout, "ls-files", "-z", "--", place)]:
                rehearsal._git(checkout, setup, "checkout", "--quiet", "--", *there)
        except ValueError:
            if provenance.git(repo, "config", "--get-regexp", r"^remote\..*\.promisor$", check=False):
                raise ValueError(f"This clone was made without what older files hold, and {named} needs that. Check it out beside this one with `git worktree add`, which fetches it, "
                                 "and name its folder with --before.") from None
            raise
        (checkout / inside).mkdir(parents=True, exist_ok=True)
        missing = _pictures(repo, checkout, inside, changed)
        submodules = _submodules(repo, checkout, places, inside, changed, missing)
        inner = {posixpath.relpath(name, inside): why for name, why in submodules.items()}
        if not serve:
            yield Versions(Version(folder=checkout / inside, within=checkout), Version(folder=root, within=repo), named, changed, missing=missing, submodules=inner, notes=notes, guessed=guessed,
                           unkept=inside != "." and _unkept(repo, inside), site=_called(repo))
            return
        with version_servers.both(repo, checkout, inside, serve, watch, {name for name, why in submodules.items() if not why}) as (addresses, told, left):
            yield Versions(*(Version(address=address) for address in addresses), named, unseen=changed, missing=missing, submodules=inner, notes=[*notes, *told], guessed=guessed, left=left, site=_called(repo))


def _called(repo: Path) -> str:
    """The project and its branch as people know them. The folder of a worktree often has a name of its own."""
    common = Path((provenance.git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir") or "").strip())
    branch = (provenance.git(repo, "branch", "--show-current", check=False) or "").strip()
    return ", ".join(filter(None, (common.parent.name if common.name == ".git" else repo.name, branch)))


def _unkept(repo: Path, inside: str) -> bool:
    """Whether Git ignores a folder, or what a page may load in it. Its installed packages count for nothing."""
    names = git_names(repo, "ls-files", "--others", "--ignored", "--exclude-standard", "--directory", "-z", "--", inside)
    return any(PurePosixPath(name).name not in INSTALLED if name.endswith("/") else version_servers.BUILT.search(name) for name in names)


def _linked(repo: Path, inside: str) -> list[str]:
    """Where the links that Git keeps in a folder lead, if that is elsewhere in the project."""
    found = set()
    for line in git_names(repo, "ls-files", "--stage", "-z", "--", inside):
        mode, name = line.split(" ", 1)[0], line.split("\t", 1)[1]
        leads = Path(os.path.realpath(repo / name)) if mode == "120000" else repo / inside
        if leads.is_relative_to(repo) and not leads.is_relative_to(repo / inside):
            found.add(leads.relative_to(repo).as_posix())
    return sorted(found)


def _commits(checkout: Path, *places: str) -> dict[str, str]:
    """The submodules that the index of a checkout lists, each with the commit it is at."""
    lines = (line.split("\t", 1) for line in git_names(checkout, "ls-files", "--stage", "-z", "--", *places))
    return {name: entry.split(" ")[1] for entry, name in lines if entry.startswith("160000 ")}


def _typed(repo: Path, command: str, name: str = "") -> str:
    """A Git command for a repository as a person has to type it in the folder they are in, with the `name` of something in it at its end."""
    here = Path.cwd().resolve()
    home = next((folder for folder in (here, *here.parents) if (folder / ".git").exists()), None) == repo.resolve()

    def way(path: Path, start: Path) -> str:
        with suppress(ValueError):
            path = Path(os.path.relpath(path.resolve(), start.resolve()))
        return shlex.quote(path.as_posix())  # As it is, where it lies on another drive.

    return " ".join(["git", *([] if home else ["-C", way(repo, here)]), command, *([way(repo / name, here if home else repo)] if name else [])])


def _submodules(repo: Path, checkout: Path, places: list[str], inside: str, changed: set[str], missing: dict[str, str]) -> dict[str, str]:
    """The submodules that are at another commit now or were edited. The old version gets the files of each from the repository here, or it comes with the reason why they are out of reach.
    What Git LFS keeps elsewhere of them joins the files that are `missing`."""
    found, again = {}, "Check the old version out beside this one, with its submodules, and name its folder, or the address where it runs, with --before."
    for name, commit in _commits(checkout, *places).items():
        if (own := posixpath.relpath(name, inside)) not in changed:
            continue
        way = _typed(repo / name, f"fetch origin {commit}") if (repo / name / ".git").exists() else _typed(repo, "submodule update --init", name) if _commits(repo, name) else ""
        found[name] = f"the commit that {own} was at is not here. {f'Fetch it with `{way}`.' if way else again}"
        with suppress(ValueError), rehearsal.scratch(repo / name, dict(os.environ), within=checkout.parent) as (there, setup):
            rehearsal._git(there, setup, "read-tree", commit)
            rehearsal._git(there, setup, "checkout", "--quiet", "--", ".")
            nested, edited = _commits(there), {*git_names(repo / name, "diff", *LISTS, commit)}
            missing.update((f"{own}/{file}", why) for file, why in _pictures(repo / name, there, ".", edited).items())
            shutil.copytree(there, checkout / name, symlinks=True, ignore=shutil.ignore_patterns(".git"), dirs_exist_ok=True)
            for inner in nested:  # Both versions have those in it as they are now.
                version_servers.lend(repo / name / inner, checkout / name / inner)
            found |= {name: "", **{f"{name}/{inner}": f"{own}/{inner} is a submodule in a submodule. {again}" for inner in nested if inner in edited}}
    return found


def _pictures(repo: Path, checkout: Path, inside: str, changed: set[str]) -> dict[str, str]:
    """Git LFS keeps large files elsewhere, and a checkout without its filter holds notes of where. Put the files there that this computer has, and name the others."""
    lost = {}
    names = git_names(checkout, "ls-files", "-z", "--", ":(top,attr:filter=lfs)")  # Asked for one folder, Git misses the rules that lie above it.
    store = Path((provenance.git(repo, "rev-parse", "--path-format=absolute", "--git-common-dir") or "").strip(), "lfs/objects") if names else repo
    for name in names:
        file, own = checkout / name, posixpath.relpath(name, inside)
        if not file.is_file() or not (note := POINTER.match(file.read_bytes()[:1024])):
            continue
        oid = note[1].decode()
        held = next((path for path in (*([repo / name] if own not in changed else []), store / oid[:2] / oid[2:4] / oid) if path.is_file()), None)
        if held:
            shutil.copy2(held, file)
        else:
            lost[own] = f"Git LFS has it elsewhere. Fetch it with `{_typed(repo, 'lfs fetch --all')}`."
    return lost
