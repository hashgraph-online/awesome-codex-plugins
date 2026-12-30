"""The copy that `test-gaps` runs the tests in, put back before each run: a file that one run leaves behind must not decide how the next one ends."""

from __future__ import annotations

from collections.abc import Callable
import os
from pathlib import Path
import re
import shutil
import stat
import time
from typing import NamedTuple, TypeVar
import unicodedata

from ..core import policy as _policy
from ..core import storage as _storage
from ..plan import evidence as _evidence
from . import mutation_stryker as _mutation_stryker
from . import project_copy as _project_copy
from .sealed import SealError

LIMITS = ("The copy leaves out .env files, virtual environments, caches and folders named build or dist, and packages in node_modules are linked. "
          "Variables named like secrets are dropped; --keep-env NAME passes one through.")
MOST_FILES, MOST_BYTES = 20_000, 1 << 30  # Of a folder without Git, where nothing tells which files belong to the project.
# Where compilers and package managers keep their work, beside the file that names the project. They compare it with the sources
# themselves, and without it every run would build everything again.
BUILT = {re.compile(name): folders for name, folders in {
    r"Cargo\.toml": ("target/debug", "target/release", "Cargo.lock"), r"pom\.xml": ("target/classes", "target/test-classes", "target/maven-status"),
    r"(?:build|settings)\.gradle(?:\.kts)?": (".gradle", "build/classes", "build/kotlin"), r"build\.sbt": ("target", "project/target", "project/project"),
    r".+\.(?:cs|fs|vb)proj": ("obj",), r"Package\.swift": (".build", "Package.resolved"),
    r"pubspec\.yaml": (".dart_tool", "pubspec.lock")}.items()}
KEPT = re.compile(r"(?:.*/)?(?:CMakeFiles|CMakeCache\.txt|\.ninja_(?:deps|log))|tmp/jest\w*")  # The same for CMake, Ninja and Jest.
Done = TypeVar("Done")


class Seen(NamedTuple):
    """What tells one state of a file, a folder or a link from another."""
    kind: int
    rights: int = 0
    size: int = 0
    changed: int = 0
    leads_to: str = ""


def _seen(path: str | os.PathLike[str], info: os.stat_result) -> Seen:
    if stat.S_ISLNK(info.st_mode) or getattr(info, "st_reparse_tag", 0) == _storage.JUNCTION:
        return Seen(stat.S_IFLNK, leads_to=os.readlink(path))
    rights = stat.S_IMODE(info.st_mode) if os.name == "posix" else 0
    return Seen(stat.S_IFMT(info.st_mode), rights, *((info.st_size, info.st_mtime_ns) if stat.S_ISREG(info.st_mode) else ()))


def _plain(name: str) -> str:
    return unicodedata.normalize("NFC", name).casefold()


def _remove(path: Path) -> None:
    """Delete what a run left, read-only or not. Of a link, only the link goes."""
    try:
        path.unlink() if _storage.linked(path) or not path.is_dir() else shutil.rmtree(path)
    except PermissionError:
        waiting = [path]
        while waiting:
            if not _storage.linked(one := waiting.pop()):
                one.chmod(0o700)
                waiting += one.iterdir() if one.is_dir() else ()
        path.unlink() if not path.is_dir() else shutil.rmtree(path)


def _insist(clear: Callable[[], Done]) -> Done:
    """Clear something away although a process that the tests left behind may still be writing there."""
    for wait in (.1, .5):
        try:
            return clear()
        except OSError:
            time.sleep(wait)
    return clear()


def copy_folder(target: Path, copy: Path) -> list[str]:
    """Copy a folder that Git doesn't keep, without .env files or what is installed and built there; return what was left out."""
    names, size, notes = [], 0, []
    for folder, folders, files in _storage.walk(target):
        base = Path(folder).relative_to(target)
        folders[:] = [name for name in folders if name not in _policy.STATE_DIRS and not _project_copy.is_left_out(name, None) and not _evidence.evidence_path_ignored(base / name)]
        links = [name for name in folders if _storage.linked(Path(folder, name))]
        folders[:] = [name for name in folders if name not in links]
        for name in map(base.joinpath, [*links, *files]):
            if _project_copy.is_env_file(name.as_posix()):
                notes.append(f"Left out of the copy: {name.as_posix()}")
            elif not _project_copy.is_left_out(name.as_posix(), None):
                names.append(name)
                size += os.lstat(target / name).st_size
        if len(names) > MOST_FILES or size > MOST_BYTES:
            raise ValueError(f"{target} holds more than {MOST_FILES} files or {MOST_BYTES >> 20} MiB, and without Git nothing tells which of them the "
                             "tests need. Name a smaller folder with --target-dir, or run git init there.")
    copy.mkdir(parents=True)
    for name in names:
        source, copied = target / name, copy / name
        copied.parent.mkdir(parents=True, exist_ok=True)
        try:
            if _storage.linked(source):
                copied.symlink_to(os.readlink(source), target_is_directory=source.is_dir())
            elif source.is_file():
                shutil.copy2(source, copied)
        except OSError as exc:
            notes.append(f"Left out of the copy: {name.as_posix()}: {exc}")
    return notes


def link_packages(target: Path, copy: Path) -> None:
    """Give each package of the copy what is installed for it."""
    places = [copy]
    for folder, folders, files in os.walk(copy):
        folders[:] = sorted(name for name in folders if name != "node_modules")
        places += [Path(folder)] if "package.json" in files else []
    _mutation_stryker.link_packages(target, copy, [{"package": str(place.relative_to(copy))} for place in places])


class Workspace:
    """The copy and the tests' own temporary folder beside it, as they are before the first run."""

    def __init__(self, copy: Path, target: Path) -> None:
        self.copy, self.target, self.folder = copy, target, copy.parent
        self.built: set[str] = set()
        self.first = self._listed()[0]
        self.built = {f"{name.rpartition('/')[0]}/{made}" for name in self.first for file, every in BUILT.items() if file.fullmatch(name.rpartition("/")[2])
                      for made in every}.difference(self.first)
        self.keys: dict[str, str] = {}  # What the list calls each file that was read.
        self.altered: set[str] = set()
        self.sources: dict[str, tuple[int, int]] = {}  # The project's own files, from which most are put back.
        self.held: dict[str, bytes] = {}  # The others, such as an .env file that is copied as Git holds it.
        for name, seen in self.first.items():
            if seen.kind == stat.S_IFREG:
                path = target / name.removeprefix(f"{copy.name}/")
                info = path.stat() if path.is_file() else None
                if info and info.st_size == seen.size and abs(info.st_mtime_ns - seen.changed) < 2_000_000_000:  # Some disks round the time.
                    self.sources[name] = (info.st_size, info.st_mtime_ns)
                else:
                    self.held[name] = (self.folder / name).read_bytes()

    def read(self, name: str) -> bytes | None:
        """A file of the copy, which is kept in mind to put it back, or None where the copy has none."""
        key, plain = f"{self.copy.name}/{name}", _plain(f"{self.copy.name}/{name}")
        if key not in self.first:  # A disk may find it by other letters: Cart.py for cart.py, or an é made of two characters.
            key = next((one for one in self.first if _plain(one) == plain and _storage.same_file(self.folder / one, self.folder / key)), "")
        if not key or self.first[key].kind != stat.S_IFREG:
            return None
        self.keys[name] = key
        return self.held.setdefault(key, (self.folder / key).read_bytes())

    def _listed(self) -> tuple[dict[str, Seen], set[str]]:
        """What stands in the folder, each entry after the one that holds it, and which of them hold a compiler's work, which isn't listed."""
        found: dict[str, Seen] = {}
        above: set[str] = set()
        waiting = [""]
        while waiting:
            place = waiting.pop()
            folder = self.folder / place
            try:
                entries = list(os.scandir(folder))
            except PermissionError:
                folder.chmod(0o700)
                entries = list(os.scandir(folder))
            for entry in entries:
                name = f"{place}{entry.name}"
                if name in self.built or KEPT.fullmatch(name):
                    above.update(name[:match.start()] for match in re.finditer("/", name))
                    continue
                found[name] = _seen(entry.path, entry.stat(follow_symlinks=False))
                if found[name].kind == stat.S_IFDIR:
                    waiting.append(f"{name}/")
        return found, above

    def write(self, name: str, data: bytes) -> None:
        """Change a file that was read, until everything is put back."""
        self.altered.add(self.keys[name])
        self._write(self.keys[name], data)

    def _write(self, name: str, data: bytes) -> None:
        """Compilers go by the time a file changed, so each write counts as a change, also the one that puts it back."""
        path = self.folder / name
        if os.path.lexists(path):
            _remove(path)  # Not written over: a run may have made it another name of a file outside.
        path.write_bytes(data)
        path.chmod(self.first[name].rights or 0o644)
        self.first[name] = _seen(path, path.lstat())

    def restore(self) -> bool:
        """Delete what is new, and put back what is changed or gone. Returns whether a compiler has kept its work."""
        try:
            return _insist(self._restore)
        except OSError as exc:
            raise SealError("copy-not-restored", "What a run of the tests left in the copy can't be cleared away, so the next run would prove nothing. "
                            f"Something that the tests started may still be running and writing there: {exc}") from exc

    def _restore(self) -> bool:
        found, above = self._listed()
        gone: set[str] = set()
        for name, seen in found.items():
            before = self.first.get(name)
            if name.rpartition("/")[0] in gone:
                gone.add(name)
            elif before is None and name in above:
                continue
            elif before is None or before.kind != seen.kind:
                _remove(self.folder / name)
                gone.add(name)
            elif before.rights != seen.rights and seen.kind == stat.S_IFDIR:
                (self.folder / name).chmod(before.rights)
        for name, before in list(self.first.items()):
            path, seen = self.folder / name, None if name in gone else found.get(name)
            if seen == before and name not in self.altered:
                continue
            if before.kind == stat.S_IFREG:
                self._write(name, self._content(name))
            elif before.kind == stat.S_IFLNK:
                if seen:
                    _remove(path)
                path.symlink_to(before.leads_to, target_is_directory=(path.parent / before.leads_to).is_dir())
            elif not seen:
                path.mkdir()
                path.chmod(before.rights or 0o755)
        self.altered.clear()
        return self.copy.name in above

    def _content(self, name: str) -> bytes:
        if name in self.held:
            return self.held[name]
        source = self.target / name.removeprefix(f"{self.copy.name}/")
        info = source.stat() if source.is_file() else None
        if not info or (info.st_size, info.st_mtime_ns) != self.sources[name]:
            raise SealError("changed-meanwhile", f"{source.relative_to(self.target).as_posix()} changed in your project while the tests ran, so the copy can't be put back. Run it again.")
        return source.read_bytes()
