"""Look for lost versions of a file wherever this computer may still hold them.

Those places are undo's saved states, Git's stashes, reflogs and unreachable objects, the records Claude Code and Codex
keep of their sessions, and editors' local history. It reads those, and copies what it finds into a new folder; the
project stays as it is.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import tempfile
import time
from collections import Counter
from collections.abc import Callable, Iterable, Iterator
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from fnmatch import fnmatchcase
from functools import cached_property, partial
from pathlib import Path, PurePosixPath
from typing import Any, NamedTuple
from urllib.parse import unquote, urlsplit

from ..core import git_files as _git_files
from ..core import output as _output
from ..core import storage as _storage
from ..core import wording as _wording
from ..install import hosts as _hosts
from . import undo_pick as _undo_pick
from . import undo_plan as _undo_plan
from . import undo_save as _undo_save
from . import undo_store as _undo_store

COMMITS, UNNAMED = 400, 40
SIZE = 20 * 1024 * 1024
LAST = datetime(9999, 1, 1, tzinfo=timezone.utc).timestamp()
EDITORS = ("Code", "Code - Insiders", "VSCodium", "Cursor", "Windsurf")
ADDED = re.compile(r"^\*\*\* Add File: (.+)\n((?:\+.*\n?)*)", re.M)
UNREAD = (OSError, ValueError, TypeError, AttributeError, LookupError, ArithmeticError)  # Records other programs write may have any shape.


class Seen(NamedTuple):
    """A file's content at one time, or Git's name for it where a repository holds it."""
    name: str
    at: float
    source: str
    content: bytes | str


@dataclass
class Search:
    root: Path  # The project, from whose top files are named; it may be gone.
    wanted: list[tuple[str, str]]  # Each file as read from the folder asked for, and else from the top.
    since: float
    limit: int
    like: str  # A name in the hash of the project's Git.
    skipped: list[str] = field(default_factory=list)  # What could not be read in the place at hand.
    notes: list[str] = field(default_factory=list)
    gits: list[Callable[..., bytes]] = field(default_factory=list)  # The repositories that hold what was seen.
    old: int = 0  # Session records from before `since`,
    large: int = 0  # and versions past the size limit.

    def name(self, raw: str, base: str | os.PathLike[str] | None = None) -> str | None:
        """The path from the project's top, when it is one of those looked for."""
        name = _undo_pick.inside(self.root, raw, base or self.root)
        return name if name and self.wants(name) else None

    def wants(self, name: str) -> bool:
        return any(_matches(name, want) for want in self.readings)

    @cached_property
    def readings(self) -> set[str]:
        return {want for pair in self.wanted for want in pair}

    @cached_property
    def words(self) -> list[bytes]:
        """What a record's line holds when it names a wanted file, in small letters."""
        words = [PurePosixPath(want).name for want in self.readings]
        plain = all(word.isascii() and not re.search(r"[*?\[]", word) for word in words)
        return [json.dumps(word)[1:-1].lower().encode("ascii") for word in words] if plain else [b""]

    def mentioned(self, line: bytes) -> bool:
        """Whether a record's line can name a wanted file, told without parsing it."""
        line = line.lower()
        return any(word in line for word in self.words)

    @cached_property
    def lost(self) -> dict[str, list[str]]:
        """The objects of each kind that nothing in the repository leads to."""
        found: dict[str, list[str]] = {}
        with self.reading("lost commits"):
            for line in _undo_store.run_git(self.root, "fsck", "--no-progress", "--connectivity-only", "--no-reflogs").splitlines():
                if line.startswith(b"dangling "):
                    _, kind, name = line.decode("ascii").split()
                    found.setdefault(kind, []).append(name)
        return found

    @contextmanager
    def reading(self, what: object) -> Iterator[None]:
        """Go on past a record that cannot be read, and note it."""
        try:
            yield
        except UNREAD as exc:
            self.skipped.append(f"{what}: {exc}")


def _matches(name: str, want: str) -> bool:
    name, want = _undo_store.fold_name(name), _undo_store.fold_name(want)
    last = name.rpartition("/")[2]
    return want in (".", name, last) or name.startswith(f"{want}/") or fnmatchcase(name, want) or fnmatchcase(last, want)


# Where to look. Each place yields what it saw; one that cannot be read is reported, and the others still count.

def _states(search: Search) -> Iterator[Seen]:
    """Each content the saved states hold, as the newest and the oldest of the states that share it have it. Those of a
    worktree that is gone count too, as nobody can ask for them there."""
    if not search.root.is_dir() or (store := _undo_store.find_store(search.root)) is None:
        return
    search.gits.append(store.git)
    for log in sorted(store.folder.glob("states-*.json"), key=lambda log: log != store.log):
        with search.reading(log):
            saved, own = _undo_save.load_states(log), log == store.log
            if not own and _undo_store.still_there(log, saved["root"]):
                continue
            tree, last, held = "", (0.0, ""), {}
            for state in reversed(saved["states"]):
                with search.reading(f"saved state {state['id']}"):
                    # Each state from the one after it, as listing a whole project for each would take long.
                    entries = ({name: change.then for name, change in _undo_plan.tree_changes(store, tree, state["tree"]).items()} if tree
                               else _undo_plan.tree_entries(store, state["tree"]))
                    this = _seconds(state["at"]), f"saved state {state['id']}{'' if own else ' of ' + saved['root']}"
                    for name, entry in entries.items():
                        shown = name if own else _undo_pick.inside(search.root, name, saved["root"]) or name
                        if search.wants(shown):
                            if shown in held:
                                yield Seen(shown, *last, held.pop(shown))
                            if entry:
                                held[shown] = entry.blob
                                yield Seen(shown, *this, entry.blob)
                    tree, last = state["tree"], this
            for name, blob in held.items():
                yield Seen(name, *last, blob)


def _git(search: Search) -> Iterator[Seen]:
    """What any commit holds that the branches, reflogs, stashes or lost commits still lead to."""
    if not search.root.is_dir() or _undo_store.ask_git(search.root, "rev-parse", "--git-dir") is None:
        return
    git = partial(_undo_store.run_git, search.root)
    search.gits.append(git)
    raw = git("log", "--reflog", "--all", "--stdin", *([f"--max-count={COMMITS + 1}"] if search.limit else []), "--diff-merges=first-parent",
              "--diff-filter=d", "--no-renames", "--raw", "--no-abbrev", "-z", "--relative", "--format=%x01%H %ct", "--",
              *sorted({f":(icase){part}" for want in search.readings for part in _specs(want)}),
              data="".join(f"{commit}\n" for commit in search.lost.get("commit", [])).encode("ascii"))
    commits = raw.split(b"\x01")[1:]
    if search.limit and len(commits) > COMMITS:
        search.notes.append(f"Of the commits with these files, only the newest {COMMITS} were read; --limit 0 reads all.")
        commits.pop()
    for record in commits:
        head, *rows = record.split(b"\0")
        commit, at = head.decode("ascii").split()
        for said, name in zip(rows[::2], map(os.fsdecode, rows[1::2])):
            if name and search.wants(name):
                _, mode, _, blob, _ = said.decode("ascii").split()
                if mode != "160000":
                    yield Seen(name, float(at), f"Git commit {commit[:10]}", blob)


def _specs(want: str) -> list[str]:
    """What Git finds a wanted file by. It takes brackets for a pattern, though some frameworks have them in names, and on Windows
    a backslash before one for a folder."""
    if want == ".":
        return ["."]
    return [want] if "/" in want else [want, f"*/{want}", "*/" + want.replace("[", "[[]")]


def _claude(search: Search) -> Iterator[Seen]:
    """What Claude Code wrote, edited or read whole, and the copies it made before its edits."""
    config, copied = _hosts.claude_config_dir(), set()
    slug = re.sub(r"[^A-Za-z0-9]", "-", str(search.root))
    for folder in sorted((config / "projects").glob("*")):
        if not (folder.name.startswith(slug) or slug.startswith(folder.name)):
            continue
        for path in _recent(folder.rglob("*.jsonl"), search):
            for row in _rows(path, search):
                with search.reading(path):
                    yield from _claude_row(row, search)
                    for seen, copy in _claude_copies(row, search, config / "file-history", path.stem):
                        if copy not in copied:
                            copied.add(copy)
                            yield seen._replace(content=copy.read_bytes())


def _claude_row(row: dict[str, Any], search: Search) -> Iterator[Seen]:
    session, at, result = str(row.get("sessionId", ""))[:8], _seconds(row.get("timestamp")), row.get("toolUseResult")
    if not isinstance(result, dict):
        return
    file = result.get("file")
    if isinstance(file, dict) and isinstance(file.get("content"), str) and isinstance(file.get("filePath"), str):
        if file.get("startLine", 1) == 1 and file.get("numLines", 0) >= file.get("totalLines", 0) and (name := search.name(file["filePath"])):
            yield Seen(name, at, f"read in Claude Code session {session}", file["content"].encode())
    elif isinstance(result.get("filePath"), str) and (name := search.name(result["filePath"])):
        before, old, new = (result.get(key) for key in ("originalFile", "oldString", "newString"))
        if isinstance(before, str) and before:
            yield Seen(name, at - 1, f"before an edit in Claude Code session {session}", before.encode())
            if isinstance(old, str) and old and isinstance(new, str):
                after = before.replace(old, new) if result.get("replaceAll") else before.replace(old, new, 1)
                yield Seen(name, at, f"edited in Claude Code session {session}", after.encode())
        if isinstance(result.get("content"), str):
            yield Seen(name, at, f"written in Claude Code session {session}", result["content"].encode())


def _claude_copies(row: dict[str, Any], search: Search, folder: Path, session: str) -> Iterator[tuple[Seen, Path]]:
    """The copies of wanted files that a checkpoint names. Every session numbers its own, so each is of the session itself
    unless that one went on from another."""
    snapshot = row.get("snapshot")
    if not isinstance(snapshot, dict) or not isinstance(snapshot.get("trackedFileBackups"), dict):
        return
    for raw, backup in snapshot["trackedFileBackups"].items():
        copy = backup.get("backupFileName") if isinstance(backup, dict) else None
        if isinstance(copy, str) and re.fullmatch(r"[\w@.-]+", copy):
            above = backup.get("realParentDir")
            name = search.name(Path(raw).name, above) if isinstance(above, str) else search.name(raw, row.get("cwd"))
            if name:
                for path in [own] if (own := folder / session / copy).is_file() else folder.glob(f"*/{copy}"):
                    yield Seen(name, _seconds(backup.get("backupTime")), "Claude Code's checkpoint", b""), path


def _codex(search: Search) -> Iterator[Seen]:
    """Files Codex added or deleted, whose whole content its session records hold."""
    home = Path(os.environ.get("CODEX_HOME") or Path.home() / ".codex")
    for folder in ("sessions", "archived_sessions"):
        for path in _recent((home / folder).rglob("rollout-*.jsonl"), search):
            session, cwd = re.sub(r"^rollout-|\.jsonl$", "", path.name)[:19], None
            for row in _rows(path, search, b'"cwd"'):
                payload = row.get("payload")
                if not isinstance(payload, dict):
                    continue
                if row.get("type") in ("session_meta", "turn_context") and isinstance(payload.get("cwd"), str):
                    cwd = payload["cwd"]
                with search.reading(path):
                    for name, how, text in _codex_changes(payload, search, cwd):
                        yield Seen(name, _seconds(row.get("timestamp")), f"{how} in Codex session {session}", text.encode())


def _codex_changes(payload: dict[str, Any], search: Search, cwd: str | None) -> Iterator[tuple[str, str, str]]:
    changes = payload.get("changes")
    for raw, change in changes.items() if isinstance(changes, dict) else ():
        if isinstance(change, dict) and isinstance(change.get("content"), str) and (name := search.name(raw, cwd)):
            yield name, str(change.get("type", "changed")), change["content"]
    for raw, body in ADDED.findall(payload["input"]) if isinstance(payload.get("input"), str) else ():
        if name := search.name(raw.strip(), cwd):
            yield name, "added", "".join(f"{line[1:]}\n" for line in body.splitlines())


def _editors(search: Search) -> Iterator[Seen]:
    """The copies VS Code and its relatives keep of each file they save."""
    bases = {"darwin": [Path.home() / "Library/Application Support"], "win32": [Path(os.environ.get("APPDATA") or Path.home())]}.get(
        sys.platform, [Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")])
    for editor, path in ((editor, path) for base in bases for editor in EDITORS for path in (base / editor / "User/History").glob("*/entries.json")):
        with search.reading(path):
            listed = _storage.load_json(path)
            url = urlsplit(listed["resource"])
            file = unquote(url.path)
            file = file[1:] if re.match(r"/[A-Za-z]:", file) else file
            if url.scheme != "file" or not (name := search.name(file)):
                continue
            for entry in listed.get("entries") or ():
                copy = path.with_name(Path(str(entry.get("id"))).name)
                if copy.is_file():
                    yield Seen(name, float(entry.get("timestamp", 0)) / 1000, f"{editor} local history", copy.read_bytes())


PLACES = {"undo's saved states": _states, "Git": _git, "Claude Code sessions": _claude, "Codex sessions": _codex, "editor history": _editors}


def _recent(paths: Iterable[Path], search: Search) -> list[Path]:
    dated = []
    for path in paths:
        try:
            dated.append((path.stat().st_mtime, path))
        except OSError:
            continue  # It went away meanwhile.
    recent = [(at, path) for at, path in dated if at >= search.since]
    search.old += len(dated) - len(recent)
    return [path for _, path in sorted(recent, reverse=True)]


def _rows(path: Path, search: Search, always: bytes = b"\0") -> Iterator[dict[str, Any]]:
    with search.reading(path), path.open("rb") as lines:
        for line in lines:
            if always in line or search.mentioned(line):
                try:
                    row = json.loads(line)
                except (ValueError, RecursionError):
                    continue  # A line cut off as its session ended, or nested past reading.
                if isinstance(row, dict):
                    yield row


def _seconds(value: Any) -> float:
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()
    except (AttributeError, ValueError):
        return 0.0


# The command.

@dataclass
class Version:
    """One content of a file, by Git's name for it, with when and where it was last seen, and since when."""
    blob: str
    at: float
    source: str
    since: float


def find(search: Search, out: Path) -> dict[str, Any]:
    """Copy each distinct version into `out`, newest first, beside what the project holds now."""
    seen: dict[str, list[tuple[float, str, str, str]]] = {}
    held: dict[str, bytes] = {}
    looked_in, unread = [], {}
    for place, look in PLACES.items():
        try:
            for name, at, source, content in look(search):
                if len(content) > SIZE:
                    search.large += 1
                    continue
                blob = content if isinstance(content, str) else _git_files.blob_id(content, search.like)
                if isinstance(content, bytes):
                    held.setdefault(blob, content)
                seen.setdefault(name, []).append((at if 0 <= at < LAST else 0.0, blob, source, place))
            looked_in.append(place)
        except UNREAD as exc:
            search.skipped.insert(0, str(exc))
        if search.skipped:
            more = len(search.skipped) - 1
            unread[place] = search.skipped[0] + (f" (+{more} more)" if more else "")
            search.skipped = []
    files = _copies({name: _chosen(seen[name], search) for name in _asked_for(search, seen)}, search, held, out)
    result: dict[str, Any] = {"files": files, "looked_in": looked_in}
    if unread:
        result["not_read"] = unread
    known = {blob for rows in seen.values() for _, blob, _, _ in rows}
    if "Git" in looked_in and search.root.is_dir() and (unnamed := _unnamed(search, out / "unnamed", known)):
        result["unnamed"] = unnamed
    if search.old:
        search.notes.append(f"{_wording.plural(search.old, 'older session record')} not read; --days N reads those of the last N days.")
    if search.large:
        search.notes.append(f"{_wording.plural(search.large, 'version')} over {SIZE // 1024 // 1024} MB not copied.")
    if search.notes:
        result["notes"] = search.notes
    return result


def _asked_for(search: Search, seen: Iterable[str]) -> list[str]:
    """The files found, by name. Those the folder asked for has or had come before others the same words may mean."""
    found: set[str] = set()
    for near, far in search.wanted:
        nearby = [name for name in seen if _matches(name, near)]
        found.update(nearby or (name for name in seen if _matches(name, far)))
    return sorted(found)


def _chosen(seen: list[tuple[float, str, str, str]], search: Search) -> tuple[list[Version], int]:
    """The versions to copy, newest first, and how many are left out. The newest of a day, or of a place, stays however many
    came after it: it is how the file was then, or all that place holds."""
    seen.sort(key=lambda row: row[0], reverse=True)
    versions: dict[str, Version] = {}
    spread: dict[object, str] = {}
    for at, blob, source, place in seen:
        versions.setdefault(blob, Version(blob, at, source, at)).since = at
        spread.setdefault(place, blob)
        if at >= search.since:
            spread.setdefault(datetime.fromtimestamp(at, timezone.utc).astimezone().date(), blob)
    kept = {*list(versions)[:search.limit or None], *spread.values()}
    return [version for blob, version in versions.items() if blob in kept], len(versions) - len(kept)


def _copies(chosen: dict[str, tuple[list[Version], int]], search: Search, held: dict[str, bytes], out: Path) -> list[dict[str, Any]]:
    """Write each version into the folder of its file, and list them."""
    paths: dict[tuple[str, str], Path] = {}
    places: dict[str, list[Path]] = {}
    numbers: Counter[str] = Counter()
    for name, (versions, _) in chosen.items():
        for version in versions:
            numbers[_undo_store.fold_name(name)] += 1  # Many disks take names that differ in letter case for one.
            path = out / name / (f"{numbers[_undo_store.fold_name(name)]:02d}-{datetime.fromtimestamp(version.at, timezone.utc):%Y%m%d-%H%M%S}"
                                 f"{PurePosixPath(name).suffix}")
            paths[name, version.blob] = path
            places.setdefault(version.blob, []).append(path)
    sizes = {}
    for blob, data in _contents(search, places.keys(), held):
        sizes[blob] = len(data)
        for path in places[blob]:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(data)
    files = []
    for name, (versions, more) in chosen.items():
        now = _present(search, name)
        listed = [{"copy": str(paths[name, version.blob]), "at": _iso(version.at), "source": version.source, "bytes": sizes[version.blob],
                   **({"since": _iso(version.since)} if version.since < version.at else {}),
                   **({"same_as_present": True} if version.blob == now else {})}
                  for version in versions if version.blob in sizes]
        if listed:
            files.append({"path": name, "present": (search.root / name).is_file(), "versions": listed, **({"left_out": more} if more else {})})
    return files


def _present(search: Search, name: str) -> str | None:
    """Git's name for a file's present content."""
    path = search.root / name
    try:
        return _git_files.blob_id(path.read_bytes(), search.like) if path.is_file() and path.stat().st_size <= SIZE else None
    except OSError:
        return None


def _iso(at: float) -> str:
    return datetime.fromtimestamp(at, timezone.utc).isoformat(timespec="seconds")


def _contents(search: Search, blobs: Iterable[str], held: dict[str, bytes]) -> Iterator[tuple[str, bytes]]:
    """Each content, from what was read or from the first repository that has it, a few at a time to hold little in memory."""
    missing = {*blobs}
    for blob in missing & held.keys():
        yield blob, held[blob]
    missing -= held.keys()
    for git in search.gits:
        sizes = _undo_store.object_sizes(git, missing)
        waiting = [blob for blob, size in sizes.items() if size <= SIZE]
        search.large += len(sizes) - len(waiting)
        missing -= sizes.keys()
        while waiting:
            some, total = [waiting.pop()], 0
            while waiting and (total := total + sizes[some[-1]]) < SIZE:
                some.append(waiting.pop())
            for blob, data in _read(git, some, sizes):
                if data is None:
                    missing.add(blob)
                else:
                    yield blob, data
    if missing:
        search.notes.append(f"{_wording.plural(len(missing), 'version')} not copied: Git lost the content.")


def _read(git: Callable[..., bytes], blobs: list[str], sizes: dict[str, int]) -> Iterator[tuple[str, bytes | None]]:
    try:
        raw = git("cat-file", "--batch", data="".join(f"{blob}\n" for blob in blobs).encode("ascii"))
    except _undo_store.UndoError:  # Git stops at the first it cannot read.
        for blob in blobs if len(blobs) > 1 else ():
            yield from _read(git, [blob], sizes)
        if len(blobs) == 1:
            yield blobs[0], None
        return
    end = 0
    for blob in blobs:
        start = raw.index(b"\n", end) + 1
        end = start + sizes[blob] + 1
        yield blob, raw[start:end - 1]


def _unnamed(search: Search, folder: Path, known: set[str]) -> dict[str, Any] | None:
    """Content staged once and never committed, which Git keeps without its name: the newest pieces of it that no file found holds."""
    objects = _undo_store.ask_git(search.root, "rev-parse", "--git-path", "objects")
    if not objects:
        return None
    dated = []
    for blob in {*search.lost.get("blob", [])} - known:
        try:
            dated.append(((search.root / objects / blob[:2] / blob[2:]).stat().st_mtime, blob))
        except OSError:
            dated.append((0.0, blob))  # In a pack, which does not tell its time.
    times = {blob: at for at, blob in sorted(dated, reverse=True)[:UNNAMED if search.limit else None]}
    if len(times) < len(dated):
        search.notes.append(f"Of {len(dated)} nameless pieces, only the newest {UNNAMED} were copied; --limit 0 copies all.")
    count = 0
    for blob, data in _contents(search, times, {}):
        folder.mkdir(exist_ok=True)
        when = f"{datetime.fromtimestamp(times[blob], timezone.utc):%Y%m%d-%H%M%S}" if times[blob] else "undated"
        (folder / f"{when}-{blob[:10]}").write_bytes(data)
        count += 1
    return {"folder": str(folder), "count": count, "what": "content staged once and never committed; Git keeps it without a name, so search "
            "these for a line you remember"} if count else None


def run(args: argparse.Namespace) -> int:
    asked = _storage.resolve_path(args.target_dir)
    store, here = _project(asked), asked.is_dir()
    root = store.root if store else asked
    wanted = []
    for raw in args.wanted:
        places = [place for base in (asked, root) if (place := _undo_pick.inside(root, raw, base))]
        if not places:
            return _failed("undo-path-outside", f"{raw} is not inside {root}.")
        wanted.extend([(places[0], places[-1])] if here else ((place, place) for place in places))
    if args.out:
        out = _storage.resolve_path(args.out)
        if out == root or out.exists() and (not out.is_dir() or any(out.iterdir())):
            return _failed("undo-out-not-empty", f"{out} is not a new or empty folder; the copies need one of their own.")
        out.mkdir(parents=True, exist_ok=True)
    else:
        out = Path(tempfile.mkdtemp(prefix="nicodeen-found-"))
    if os.name == "posix":
        out.chmod(0o700)  # A copy may hold secrets, as a lost .env does.
    hashing = store and _undo_store.ask_git(root, "rev-parse", "--show-object-format")
    search = Search(root, wanted, time.time() - args.days * 86400, max(args.limit, 0), "0" * (64 if hashing == "sha256" else 40))
    if not here:
        search.notes.append(f"There is no folder {asked} now.")
    return _output.print_json({"success": True, "out": str(out), **find(search, out)}, text=_text)


def _project(folder: Path) -> _undo_store.Store | None:
    """The project a folder is, or was, part of: the nearest from there up that is in a Git work tree or has saved states."""
    for place in (folder, *folder.parents):
        try:
            if place.is_dir() and ((store := _undo_store.locate_store(place)).in_git or store.log.exists()):
                return store
        except _undo_store.UndoError:  # The home folder. The records of sessions started there may still tell.
            return None
    return None


def _failed(code: str, error: str) -> int:
    return _output.print_json({"success": False, "error_code": code, "error": error}, 1)


def _text(payload: dict[str, Any]) -> list[str]:
    lines = []
    for file in payload["files"]:
        lines.append(f"{file['path']} ({'present' if file['present'] else 'missing'})")
        for version in file["versions"]:
            since = f" (since {_local(version['since'])})" if "since" in version else ""
            lines.append(f"  {_local(version['at'])}{since} · {version['source']} · {_wording.plural(version['bytes'], 'byte')}"
                         f"{' · same as the present file' if version.get('same_as_present') else ''}")
            lines.append(f"    {version['copy']}")
        if more := file.get("left_out"):
            lines.append(f"  {_wording.plural(more, 'more version')} not copied; --limit 0 copies all.")
    if not payload["files"]:
        lines.append("No version was found.")
    if unnamed := payload.get("unnamed"):
        lines.append(f"{_wording.plural(unnamed['count'], 'nameless piece')} in {unnamed['folder']}: {unnamed['what']}.")
    lines.append(f"Looked in {', '.join(payload['looked_in'])}.")
    lines.extend(f"Not read: {place}: {why}" for place, why in payload.get("not_read", {}).items())
    lines.extend(f"Note: {note}" for note in payload.get("notes", []))
    return _wording.printable_lines(lines)


def _local(at: str) -> str:
    return f"{datetime.fromisoformat(at).astimezone():%Y-%m-%d %H:%M:%S}"
