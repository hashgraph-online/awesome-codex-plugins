"""Read bounded Git snapshots without checking out refs or applying project filters."""
from __future__ import annotations

import hashlib
import io
import ntpath
import os
import re
import stat
from collections.abc import Callable, Collection
from dataclasses import dataclass, field, replace
from functools import cache
from pathlib import Path, PureWindowsPath
from typing import NamedTuple

from ..core import child_process
from ..core.git_files import blob_hash, blob_id
from ..core.wording import some
from ..testing import project_copy, python_in_copy
from . import script_paths
from .diffs import _decoded
from .git_listing import look_up_entry, named_from
from .integrity import CODE_SUFFIXES
from .provenance import git, git_bytes

MAX_BYTES = 128 * 1024 * 1024
MAX_FILES = 50000
MAX_TEXT = 1 << 20
# Files that hold no text, by their names, so that a folder of pictures costs nothing to look past.
BINARY = re.compile(r"\.(?:7z|a|avif?|bin|bmp|bz2|class|dat|db|dll|dylib|eot|exe|flac|gif|gz|heic|ico|jar|jpe?g|lib|m4[av]|mkv|mov|mp[34]|o|obj|ogg|"
                    r"onnx|otf|parquet|pdf|png|psd|pyc|safetensors|so|sqlite3?|tar|tgz|tiff?|ttf|war|wasm|wav|web[mp]|whl|woff2?|xz|zip|zst)$", re.IGNORECASE)
CHANGING = "Unmerged or changing file. Resolve it and retry."
SOURCE_SUFFIXES = {".py", ".ts", ".tsx", ".js", ".jsx", ".mts", ".cts", ".mjs", ".cjs"}
# What imports Python, or else JavaScript, and is no source here: by its name, or by what its first line starts, as in bin/www.
UNREAD = {True: (".ipynb", ".pyi", ".pyw", ".pyx", ".smk", ".wsgi", "/SConscript", "/SConstruct", "/Snakefile", "/wscript"),
          False: (".astro", ".htm", ".html", ".mdx", ".svelte", ".vue")}
PLAIN = re.compile(r"(?:^|/)[^/.]+(?:\.f?cgi)?$")  # Only its first line says what it is.
MOST_OPENED = 5000  # Of those: some projects hold tens of thousands as data. The rest may import anything.
STARTS = {True: re.compile(rb"#!.*(?:python|pypy|\buv\b)"), False: re.compile(rb"#!.*\b(?:bun|deno|node|tsx|zx)")}
WORKTREE = "worktree"  # What a snapshot of the files on disk has in place of a commit.
MOST_STEPS = 1000  # Through the folders and links that one link names; more are a loop.
CONVERTED = re.compile(r"i/(?:lf|none)?\s+w/(?:crlf|mixed)\b")  # What `ls-files --eol` says of a file with CRLF on disk, unless its commits hold it as well.


def _reserved_windows_path(name: str) -> bool:
    if hasattr(ntpath, "isreserved"):
        return ntpath.isreserved(name)
    # Python 3.11 and 3.12 only check the last component for device names.
    return any(
        part.endswith((" ", ".")) or PureWindowsPath(part).is_reserved()
        or any(char in ':*?"<>|' or ord(char) < 32 for char in part)
        for part in name.split("/")
    )


def _path(name: str) -> Path:
    # A Git tree may have been authored on a different OS.
    path = Path(name)
    if (not name or "\\" in name or PureWindowsPath(name).drive or path.is_absolute()
            or any(part in ("", ".", "..") or part.lower() == ".git" for part in name.split("/"))
            or os.name == "nt" and _reserved_windows_path(name)):
        raise ValueError(f"Cannot copy an unsafe Git path: {name}")
    return path


def is_source(path):
    return path.suffix in SOURCE_SUFFIXES or path.suffix == ".json" and bool(script_paths.SETTINGS.search(path.name))


def unread(root: Path, names: Collection[str]) -> dict[bool, list[str]]:
    """The files on disk that import Python, or else JavaScript, and are not read for it."""
    plain = sorted(filter(PLAIN.search, names), key=lambda name: (name.count("/"), name))  # Scripts lie higher up than data.
    firsts, closed = {}, set()
    for name in plain[:MOST_OPENED]:
        try:
            if stat.S_ISREG(os.lstat(root / name).st_mode):  # Not a link, which can lead to a pipe that never answers.
                with open(root / name, "rb") as stream:
                    firsts[name] = stream.readline(200)
        except PermissionError:
            closed.add(name)  # It may import either, as may the rest.
        except OSError:  # Gone, or a submodule.
            continue
    known = {python: sorted(name for name in names if f"/{name}".endswith(kinds) or name in closed or STARTS[python].match(firsts.get(name, b"")))
             for python, kinds in UNREAD.items()}
    return {python: list(dict.fromkeys([*found, *sorted(plain[MOST_OPENED:])])) for python, found in known.items()}


def not_searched(unread: list[str]) -> list[str]:
    """What to say of files that are not read and may hide a user."""
    return [f"Their imports are not read, so search them: {some(unread, 3)}."] if unread else []


@dataclass
class Snapshot:
    revision: str
    files: dict[str, bytes] = field(default_factory=dict)
    executable: set[str] = field(default_factory=set)
    gaps: list[str] = field(default_factory=list)  # What is left out, so that no copy of it is whole.
    unread: list[str] = field(default_factory=list)  # What `sources` could not read, and a copy holds all the same.
    names: dict[str, str] = field(default_factory=dict)  # Git's for what each file holds, those that `compare` left out too.
    links: dict[str, str] = field(default_factory=dict)  # Where each leads, such as CLAUDE.md to AGENTS.md: always to something in here.
    ends: dict[str, str] = field(default_factory=dict)  # The file or folder that each link ends at, through whichever others it goes.
    listed: set[str] = field(default_factory=set)  # Every file, also one that `only` left out.

    def content(self, name):
        """What Git holds for a name, which for a link is where it leads; None where there is nothing."""
        return self.links[name].encode() if name in self.links else self.files.get(name)

    def differing(self, other):
        """The names whose content or mode is not the same in both, or that are a link in one alone."""
        return {name for side in (self, other) for name in (*side.files, *side.links)
                if self.content(name) != other.content(name)} | (self.executable ^ other.executable) | (self.links.keys() ^ other.links.keys())

    def sources(self):
        self.unread = [f"Skipped link {name}." for name in self.links if is_source(Path(name))]
        result = {}
        for name, data in self.files.items():
            if not is_source(Path(name)):
                continue
            try:
                result[name] = data.decode("utf-8-sig")
            except UnicodeError:
                self.unread.append(f"{name} is not UTF-8.")
        return result

    def digest(self):
        """A name for all the files as they are: by Git's names where `compare` left some out, else by what they hold."""
        digest = hashlib.sha256()
        held = {name: bytes.fromhex(named) for name, named in self.names.items()} or {
            name: hashlib.sha256(data).digest() for name, data in self.files.items()}
        for name, hashed in sorted(held.items()):
            digest.update(name.encode() + b"\0" + bytes([name in self.executable]) + hashed)
        for name, leads in sorted(self.links.items()):
            digest.update(name.encode() + b"\0link" + hashlib.sha256(leads.encode()).digest())
        return digest.hexdigest()

    def materialize(self, folder):
        if self.gaps:
            raise ValueError(f"Cannot execute an incomplete snapshot. {self.gaps[0]}")
        folder.mkdir()
        for name, data in self.files.items():
            path = folder / _path(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as stream:
                stream.write(data)
            if name in self.executable:
                path.chmod(0o755)
        for name, leads in self.links.items():
            path = folder / _path(name)
            path.parent.mkdir(parents=True, exist_ok=True)
            end = path.parent / leads
            try:
                path.symlink_to(Path(leads), target_is_directory=end.is_dir())
            except OSError:
                if os.name != "nt" or not end.is_file():
                    raise
                path.write_bytes(end.read_bytes())  # Windows lets not every user make a link.


@dataclass
class Look:
    """What a reader can use of a project: every file's name, the text of those it can read, and why another has none."""
    names: set[str] = field(default_factory=set)
    texts: dict[str, bytes] = field(default_factory=dict)
    unread: dict[str, str] = field(default_factory=dict)
    gaps: list[str] = field(default_factory=list)


def _rows(root: Path, revision: str | None) -> tuple[str, list[bytes], list[str]]:
    """Git's listing of the files on disk, or of a commit's with mode, kind, object and size, and what it left out."""
    if revision is None:
        unread: list[OSError] = []
        rows = git_bytes(root, "ls-files", "-z", "--cached", "--others", "--exclude-standard", unread=unread)
        return WORKTREE, rows.split(b"\0")[:-1], [f"Skipped folder: {named_from(root, error)}" for error in unread]
    sha = git(root, "rev-parse", "--verify", "--end-of-options", f"{revision}^{{commit}}").strip()
    return sha, git_bytes(root, "ls-tree", "-rlz", sha).split(b"\0")[:-1], []


def blobs_of(root: Path, blobs: dict[str, tuple[bytes, int]]) -> dict[str, bytes]:
    """Each name's bytes, by its object and size."""
    stream = io.BytesIO(git_bytes(root, "cat-file", "--batch", data=b"".join(oid + b"\n" for oid, _ in blobs.values())) if blobs else b"")
    found = {}
    for name, (oid, size) in blobs.items():
        if stream.readline().split() != [oid, b"blob", str(size).encode()]:
            raise ValueError("Git did not return the requested file.")
        found[name] = stream.read(size)
        if stream.read(1) != b"\n":
            raise ValueError("Incomplete Git object.")
    return found


def look(root: Path, revision: str | None = None, *, first: Collection[str] = (), others: bool = True) -> Look:
    """The files on disk or in a commit for a reader who needs no copy of them: `first` comes before the rest, then code, and a file
    that is too large, binary or out of reach keeps its name alone. Nothing one file holds or is called stops it. Without `others`,
    only `first` is read."""
    root = Path(os.path.realpath(root))
    _, rows, gaps = _rows(root, revision)
    result = Look(gaps=gaps)
    wanted: list[tuple[bool, bool, int, str, bytes]] = []
    linked: dict[str, bool] = {}
    for row in rows:
        meta, raw = (b"", row) if revision is None else row.split(b"\t", 1)
        name, oid = _decoded(raw), b""
        if name in result.names or not (others or name in first):
            continue
        if revision is None:
            try:
                info = os.lstat(root / os.fsdecode(raw))
            except (FileNotFoundError, NotADirectoryError):
                continue
            except OSError as exc:
                result.unread[name] = exc.strerror or "closed to this user"
                result.names.add(name)
                continue
            folder = str((root / os.fsdecode(raw)).parent)
            if folder not in linked:
                linked[folder] = os.path.normcase(os.path.realpath(folder)) != os.path.normcase(folder)
            regular, size = stat.S_ISREG(info.st_mode) and not linked[folder], info.st_size
        else:
            mode, _, oid, length = meta.split()
            regular, size = mode in (b"100644", b"100755"), int(length) if length.isdigit() else 0
        result.names.add(name)
        if reason := ("a link or a submodule" if not regular else "not text" if BINARY.search(name) else "over 1 MiB" if size > MAX_TEXT else None):
            result.unread[name] = reason
        else:
            wanted.append((name not in first, Path(name).suffix.lower() not in CODE_SUFFIXES, size, name, oid or raw))
    blobs, total = {}, 0
    for *_, size, name, place in sorted(wanted):
        if (total := total + size) > MAX_BYTES:
            result.unread[name] = f"beyond the first {MAX_BYTES >> 20} MiB of text"
        elif revision is None:
            try:
                with open(root / os.fsdecode(place), "rb") as stream:
                    blobs[name] = stream.read(MAX_TEXT)
            except OSError as exc:
                result.unread[name] = exc.strerror or "closed to this user"
        else:
            blobs[name] = (place, size)
    for name, data in (blobs_of(root, blobs) if revision is not None else blobs).items():
        if b"\0" in data[:8000]:
            result.unread[name] = "not text"
        else:
            result.texts[name] = data
    return result


class _File(NamedTuple):
    size: int
    place: Path | bytes  # On disk, or the object that Git keeps it in.
    code: bool
    link: bool


def _listed(root: Path, revision: str | None, *, only: Callable[[Path], bool] | None = None) -> tuple[Snapshot, dict[str, _File]]:
    """A side with no contents yet, which says what it leaves out, and its files by name, with links unless `only` some are wanted."""
    name, rows, gaps = _rows(root, revision)
    side, files = Snapshot(name, gaps=gaps), {}
    linked = cache(lambda folder: folder.resolve() != folder)  # Asked once for all the files in it.
    for row in rows:
        if revision is not None:
            meta, row = row.split(b"\t", 1)
            mode, kind, oid, length = meta.split()
        try:
            path = _path(name := row.decode())
        except ValueError:
            if not only:
                raise
            if only(Path(name := row.decode(errors="replace"))):
                side.gaps.append(f"Skipped {name}, a name that not every system can have.")
            continue
        if only and not only(path):
            if revision is not None or project_copy.may_be(f"{root}/{name}"):  # Git still lists a file that was deleted and not staged.
                side.listed.add(name)
            continue
        if revision is None:
            file = root / path
            try:
                info = file.lstat()
            except (FileNotFoundError, NotADirectoryError):
                continue
            except PermissionError:
                look_up_entry(file)  # Names the closed folder.
                raise
            link = stat.S_ISLNK(info.st_mode) and not only
            if not (link or stat.S_ISREG(info.st_mode)) or linked(file.parent):
                side.gaps.append(f"Skipped link or special file {name}.")
                continue
            if name in files:
                raise ValueError(CHANGING)
            files[name] = _File(info.st_size, file, is_source(path), link)
            executable = not link and info.st_mode & stat.S_IXUSR
        else:
            link = mode == b"120000" and not only
            if not link and (mode not in (b"100644", b"100755") or kind != b"blob"):
                side.gaps.append(f"Skipped link or submodule {name}.")
                continue
            files[name] = _File(int(length), oid, is_source(path), link)
            executable = mode == b"100755"
        side.listed.add(name)
        if executable:
            side.executable.add(name)
    return side, files


def _contents(root: Path, files: dict[str, _File]) -> dict[str, bytes]:
    """What each file holds, or where a link leads, once it is sure that memory holds them all. One on disk may have changed since
    it was listed, as a log does all the time: it counts as it is now, and is left out if it is gone."""
    if len(files) > MAX_FILES or sum(file.size for file in files.values()) > MAX_BYTES:
        raise ValueError("Snapshot exceeds 128 MiB or 50,000 files. Narrow the repository before comparing.")
    held, stored = {}, {}
    for name, (size, place, _, link) in files.items():
        if isinstance(place, bytes):
            stored[name] = (place, size)
            continue
        try:
            if link:
                held[name] = os.fsencode(os.readlink(place).replace(os.sep, "/"))
                continue
            with open(place, "rb") as stream:
                size = os.fstat(stream.fileno()).st_size
                held[name] = stream.read(size + 1)
        except (FileNotFoundError, NotADirectoryError):
            continue
        if len(held[name]) != size:
            raise ValueError(CHANGING)
    return held | blobs_of(root, stored)


def _named(file: _File, like: str) -> str | None:
    """Git's name for what a file holds, None once it is gone. One on disk is read in parts, as it may be larger than memory."""
    if isinstance(file.place, bytes):
        return file.place.decode()
    try:
        with open(file.place, "rb") as stream:
            size = os.fstat(stream.fileno()).st_size
            named = hashlib.file_digest(stream, lambda: blob_hash(size, like))
            if stream.tell() != size:
                raise ValueError(CHANGING)
    except (FileNotFoundError, NotADirectoryError):
        return None
    return named.hexdigest()


def _keep_links(side: Snapshot, files: dict[str, _File]) -> None:
    """Keep each link that ends at a file or folder of its side, through whichever others it goes; any other is a gap."""
    links = {name: side.files.pop(name).decode(errors="replace") for name in sorted(files) if files[name].link and name in side.files}
    near = {name: leads for name, leads in links.items() if not leads.startswith("/")}
    held = {name for name, file in files.items() if not file.link}
    for name in (*held, *near) if near else ():
        while (name := name.rpartition("/")[0]) and name not in held:
            held.add(name)

    def end(name: str) -> str | None:
        place, ahead = name.split("/")[:-1], near[name].split("/")
        for _ in range(MOST_STEPS):
            if not ahead:
                return "/".join(place)
            part = ahead.pop(0)
            at = "/".join([*place, part])
            if part == ".." and place:
                place.pop()
            elif at in near:
                ahead = near[at].split("/") + ahead
            elif at in held:
                place.append(part)
            elif part not in ("", "."):
                return None
        return None

    for name, leads in links.items():
        if name in near and (place := end(name)) is not None:
            side.links[name], side.ends[name] = leads, place
        else:
            side.gaps.append(f"Skipped link {name}. It leads out of the project or to something that Git does not list.")


def read(root: Path, revision: str | None = None, *, only: Callable[[Path], bool] | None = None) -> Snapshot:
    side, files = _listed(root, revision, only=only)
    side.files = _contents(root, files)
    _keep_links(side, files)
    return side


def compare(root: Path, base: str, head: str | None, *, whole: bool = False) -> tuple[Snapshot, Snapshot]:
    """Both sides of a diff. Unless they are wanted `whole`, they keep only code and what changed, so that a project with
    more pictures and data than memory holds can still be compared."""
    (before, old), (after, new) = _listed(root, base), _listed(root, head)
    programs, links = _index_modes(root, after)
    like = before.revision
    before.names = {name: _named(file, like) for name, file in old.items()}

    def changed(name: str, file: _File) -> bool:
        return (name not in old or file.link or name in links or old[name].link or old[name].size != file.size
                or (name in before.executable) != (name in programs) or _named(file, like) != before.names[name])

    kept = {name: file for name, file in new.items() if whole or file.code or changed(name, file)}
    after.files = _contents(root, kept)
    after.names = {name: before.names[name] for name in new.keys() - kept.keys()} | {
        name: _named(kept[name], like) if head else blob_id(data, like) for name, data in after.files.items()}
    wanted = {name: file for name, file in old.items() if name in kept or name not in new}
    alike = {name for name in wanted if after.names.get(name) == before.names[name]}  # Memory holds these once.
    others = _contents(root, {name: file for name, file in wanted.items() if name not in alike})
    before.files = {name: after.files[name] if name in alike else others[name] for name in wanted}
    _keep_links(before, old)
    _keep_links(after, new)
    return before, after


def _index_modes(root: Path, side: Snapshot) -> tuple[set[str], set[str]]:
    """Read modes the disk cannot represent before discarding files whose contents are unchanged."""
    if side.revision != WORKTREE:
        return side.executable, set()
    lacks = {name for name in ("filemode", "symlinks") if (git(root, "config", "--bool", "--get", f"core.{name}", check=False) or "").strip() == "false"}
    if not lacks:
        return side.executable, set()
    entries = (entry.partition("\t") for entry in git(root, "ls-files", "--stage", "-z").split("\0"))
    modes = {name: told[:6] for told, _, name in entries if name in side.listed}
    programs = {name for name, mode in modes.items() if mode == "100755"} if "filemode" in lacks else side.executable
    links = {name for name, mode in modes.items() if mode == "120000"} if "symlinks" in lacks else set()
    return programs, links


def as_told(root: Path, base: Snapshot, side: Snapshot) -> Snapshot:
    """Apply Git's index modes and line ending settings to a worktree snapshot."""
    if side.revision != WORKTREE:
        return side
    programs, links = _index_modes(root, side)
    if links or programs != side.executable:
        targets = {name: side.files[name].decode(errors="replace") for name in links if name in side.files}
        side = replace(side, executable=programs, links=side.links | targets)
    if endings := {name for name in base.differing(side) if b"\r\n" in side.files.get(name, b"")}:
        converts, files = (git(root, "config", "--get", "core.autocrlf", check=False) or "").strip().lower() in ("true", "input"), dict(side.files)
        for entry in git(root, "ls-files", "--eol", "-z", "--cached", "--others", "--exclude-standard").split("\0"):
            told, _, name = entry.partition("\t")
            attributes = told.partition("attr/")[2].strip()
            if name in endings and CONVERTED.match(told) and (attributes.startswith("text") or converts and not attributes):
                files[name] = files[name].replace(b"\r\n", b"\n")
        side = replace(side, files=files)
    return side


def changed(root: Path, base: Snapshot, head: Snapshot) -> set[str]:
    """The names that differ for Git."""
    return base.differing(as_told(root, base, head))


def probe(folder, argv, timeout, *, project=None, shared=None, changed=(), prompt=None, output_limit=child_process.OUTPUT_LIMIT, cancel_event=None):
    """Run a command in a copy. What leads into the `project`, in the command, in a variable such as PATH or in an environment of Python, leads into
    the copy instead. With `shared`, the places that every copy uses since Git ignores them, a run of the project's own code is refused, and one that
    installs the copy. Whether it loaded one of the `changed` files is for `python_in_copy.doubt` to tell."""
    env, _, _ = project_copy.clean_environment(folder, [], project)
    env = {key: value for key, value in env.items() if not key.startswith("GIT_")}
    env["GIT_CEILING_DIRECTORIES"] = str(folder.parent)
    first = [folder, folder / "src"]
    if project:
        first = [place := python_in_copy.start(project, folder, changed), env["PYTHONPATH"]]
        argv = python_in_copy.keep_first(project_copy.command_in_copy(list(argv), folder, project), place)
    env["PYTHONPATH"] = os.pathsep.join(map(str, first))
    result = child_process.execute(argv, folder, timeout=timeout, env=env, inherit_env=False, prompt=prompt, output_limit=output_limit,
                                   cancel_event=cancel_event)
    if shared is not None:
        project_copy.refuse_installed(folder.parent, project)
        python_in_copy.refuse_own_code(project, place, shared)
    return result
