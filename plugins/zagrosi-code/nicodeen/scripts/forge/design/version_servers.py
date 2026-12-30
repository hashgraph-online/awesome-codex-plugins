"""Run a project's own server for both versions at once, each in a copy with a port of its own, for sites that no folder of files can show."""
from __future__ import annotations

from collections.abc import Iterable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager, suppress
from dataclasses import dataclass, field
from functools import cached_property
from http.client import HTTPException
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.parse import quote
from urllib.request import urlopen

from ..changes import provenance
from ..core import child_process, left_behind, redaction, storage, wording
from ..pull_requests import rehearsal
from . import browser as _browser
from . import installed_browser, site_pages

START_SECONDS = 180  # For a server that builds the site first.
INSTALLED = {"node_modules", "vendor", "bower_components"}  # Folders of packages, which Git seldom keeps.
CACHES = {".cache", ".vite"}  # Of the packages. Two servers must not share one.
COPIERS = {"darwin": ("/bin/cp", "-cR"), "linux": ("cp", "-a", "--reflink=auto")}  # Where the disk can do that, a copy takes no room until somebody writes in it.
LOCKS = {"package-lock.json", "pnpm-lock.yaml", "yarn.lock", "bun.lock", "bun.lockb", "composer.lock", "Gemfile.lock"}
# What a page could load. Git ignores such a file when it is built, so each version must build its own.
BUILT = re.compile(r"\.(?:css|[cm]?js|map|html?|svg|png|jpe?g|gif|webp|avif|ico|woff2?|wasm|log|tsbuildinfo)$", re.IGNORECASE)
MOST_BYTES = 256 << 20  # Of the files Git ignores that a server gets a copy of.
COLOURS = re.compile(r"\x1b\[[0-9;]*m")
LISTENS = re.compile(r"https?://(?:localhost|127\.0\.0\.1|0\.0\.0\.0|\[::1?\]):(\d+)")


def advice(folder: Path) -> str:
    """How to compare a site that needs a server, with the project's own command where package.json has one."""
    package = next((home / "package.json" for home in (folder, *folder.parents) if (home / "package.json").is_file()), None)
    scripts = {}
    with suppress(OSError, ValueError, AttributeError):
        scripts = json.loads(package.read_text(encoding="utf-8")).get("scripts", {}) if package else {}
    name = next((name for name in ("dev", "start", "serve") if name in scripts), None)
    command = f"--serve \"npm run {name} -- --port {{port}}\"" if name else "--serve with the command that starts it"
    return f"Add {command}, or start both versions yourself and give their addresses with --before and --after."


def beside(repo: Path) -> str | None:
    """A place for the copies on the same disk as the project, where its packages may take no room of their own."""
    for home in (Path(tempfile.gettempdir()), Path("/var/tmp"), Path.home() / ".cache"):
        with suppress(OSError):
            if home.stat().st_dev == repo.stat().st_dev and os.access(home, os.W_OK):
                return str(home)
    return None


@dataclass
class LeftOut:
    """What Git ignores in a project and neither copy has: whole folders, and files that a build makes."""
    repo: Path
    folders: list[str] = field(default_factory=list)
    files: list[str] = field(default_factory=list)
    asked: set[str] = field(default_factory=set)  # Those of its files that a page asked for in vain and can do without.
    _known: dict[str, str | None] = field(default_factory=dict)  # What `unmade` said.

    def __str__(self) -> str:
        """What to add when a server or a page in the copies fails."""
        return f" Neither copy has {wording.some([*self.folders, *self.files], 6)}, which Git ignores." if self.folders or self.files else ""

    def named(self, path: str) -> str | None:
        """Which of these files a page asked for, by its path on the server. A server may give its folder another name there, or none."""
        parts = PurePosixPath(path.lstrip("/")).parts
        return next((name for name in self.files if parts and (f"/{name}".endswith(path) or path.endswith(f"/{name}"))), None) or next((
            f"{folder}{'/'.join(parts[start:])}" for folder in self.folders for start in range(len(parts)) if (self.repo / folder).joinpath(*parts[start:]).is_file()), None)

    def unmade(self, path: str) -> str | None:
        """The same for a file that nobody has made here: where Git would ignore it. The server may take it from any folder of the project."""
        if path not in self._known:
            parts = path.strip("/").split("/")
            names = [*("/".join(parts[start:]) for start in range(max(1, len(parts) - 1))), *("/".join([home, *parts]) for home in self._homes)]
            self._known[path] = site_pages.ignored(self.repo, [name for name in names if self._kept.isdisjoint(map(str, PurePosixPath(name).parents))]) if parts[0] else None
        return self._known[path]

    @cached_property
    def _kept(self) -> set[str]:
        """What Git keeps, down to links and submodules, beyond which it answers nothing."""
        return {*site_pages.kept(self.repo)}

    @cached_property
    def _homes(self) -> list[str]:
        """The folders that Git keeps files in, those near the top first. One that holds nothing but a note to keep it, as for logs, may ignore all else."""
        files = map(PurePosixPath, self._kept)
        return sorted({home.as_posix() for file in files if not file.name.startswith(".") for home in file.parents} - {"."}, key=lambda home: (home.count("/"), home))


@contextmanager
def both(repo: Path, before: Path, inside: str, command: str, watch: left_behind.Watch, submodules: set[str]) -> Iterator[tuple[list[str], list[str], LeftOut]]:
    """The addresses of the command's two servers, one in the old version's checkout and one in another that holds the files as they are now, what a reader
    should know of the copies, and what neither has. Of the `submodules`, the old version has the old files already."""
    installed_browser.confined()
    with rehearsal.scratch(repo, dict(os.environ), within=beside(repo)) as (now, setup):
        watch.over(str(now.parent))
        if provenance.commit_id(repo, "HEAD"):
            rehearsal._git(now, setup, "read-tree", "HEAD")  # A build may ask Git which commit this is.
        notes, left = _copied(repo, now, before, submodules)
        print(f"Starting {wording.printable_text(redaction.redact(command))} in a copy of each version. That may take some minutes.", file=sys.stderr, flush=True)
        with _Server(command, before / inside, before.parent / "before.log", watch) as first, _Server(command, now / inside, now.parent / "now.log", watch) as second:
            yield _addresses(left, first, second), notes, left


def lend(source: Path, target: Path) -> None:
    """Give a copy a repository in this one, without its history and the packages installed in it."""
    if source.is_dir():
        shutil.copytree(source, target, symlinks=True, ignore=shutil.ignore_patterns(".git", *INSTALLED), dirs_exist_ok=True)


def _copied(repo: Path, now: Path, before: Path, submodules: set[str]) -> tuple[list[str], LeftOut]:
    """Copy the files as they are into `now`, and give both copies what a server needs and Git doesn't keep. Gives notes on that, and what was left out."""
    def names(*options: str) -> list[str]:
        return list(dict.fromkeys(site_pages.git_names(repo, "ls-files", *options, "--exclude-standard", "-z")))

    notes, left, budget = [], LeftOut(repo), MOST_BYTES
    for name in names("--cached", "--others"):
        source = repo / name
        if source.name in INSTALLED and storage.linked(source) and source.is_dir():  # A worktree often borrows the packages of the main checkout.
            for copy in (before, now):
                _packages(repo, source, copy / name)
        elif source.is_dir() and not storage.linked(source):
            if name in submodules:  # From here on it is like this repository, down to what its own Git ignores.
                more, deeper = _copied(source, now / name, before / name, set())
                notes += more
                left.folders += [f"{name}/{inner}" for inner in deeper.folders]
                left.files += [f"{name}/{inner}" for inner in deeper.files]
            elif not name.endswith("/"):  # A repository in this one. Git knows its commit, and the files are here only as they are now.
                for copy in (before, now):
                    lend(source, copy / name)
        elif os.path.lexists(source):
            (now / name).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, now / name, follow_symlinks=False)
    for name in names("--others", "--ignored", "--directory"):
        source = repo / name
        if source.is_dir():
            if source.name in INSTALLED:
                for copy in (before, now):
                    _packages(repo, source, copy / name)
            else:
                left.folders.append(name)
        elif BUILT.search(name):
            left.files.append(name)
        elif source.is_file():
            if (budget := budget - source.stat().st_size) < 0:
                notes.append(f"{name} was left out of both copies, as the files Git ignores hold more than {MOST_BYTES >> 20} MB.")
                continue
            for copy in (before, now):
                (copy / name).parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(source, copy / name)
                (copy / name).chmod(0o600)  # It may hold secrets, and goes with the copy.
    return notes + packed(name for name in names("--cached") if PurePosixPath(name).name in LOCKS and not alike(repo / name, before / name)), left


def packed(changed: Iterable[str]) -> list[str]:
    """What to say where a list of packages is among the files that changed, for only those are here that are installed now."""
    lists = sorted(name for name in changed if PurePosixPath(name).name in LOCKS)
    return [f"{', '.join(lists)} changed, and both versions ran with the packages that are installed now."] if lists else []


def alike(one: Path, other: Path) -> bool:
    """Whether two files, or none, say the same."""
    try:
        here, there = one.read_bytes(), other.read_bytes()
    except OSError:  # One of them is not there.
        return one.exists() == other.exists()
    return here == there or here.replace(b"\r\n", b"\n") == there.replace(b"\r\n", b"\n")  # Git on Windows changes how lines end.


def _packages(repo: Path, source: Path, target: Path) -> None:
    """Give a copy the installed packages. A command may patch them, so it gets files of its own. A package that is a link into the project, as in a workspace, leads into the copy."""
    if os.name == "nt" and (source / ".pnpm").is_dir():
        raise ValueError("The packages here are links that pnpm made, which Windows cannot copy. Start both versions yourself and give their addresses with --before and --after.")
    target.mkdir(parents=True, exist_ok=True)
    real, copy, own = source.resolve(), target.parents[len(source.relative_to(repo).parts) - 1], {}
    for entry in (*real.iterdir(), *real.glob("@*/*")):
        leads = Path(os.path.realpath(entry))
        if leads.is_relative_to(repo) and not leads.is_relative_to(real):
            own[entry] = leads.relative_to(repo)
    entries = [str(entry) for entry in real.iterdir() if entry.name not in CACHES and entry not in own]
    copier = COPIERS.get(sys.platform)
    if not copier or any(subprocess.run([*copier, *entries[start:start + 500], str(target)], stdin=subprocess.DEVNULL, capture_output=True).returncode for start in range(0, len(entries), 500)):
        shutil.copytree(real, target, symlinks=True, dirs_exist_ok=True, ignore=lambda folder, names: {name for name in names if name in CACHES or Path(folder, name) in own})
    for entry, inner in own.items():
        place = target / entry.relative_to(real)
        place.unlink(missing_ok=True)
        try:
            place.symlink_to(os.path.relpath(copy / inner, place.parent), target_is_directory=True)
        except OSError:  # Windows lets few people make links.
            shutil.copytree(copy / inner, place, symlinks=True, ignore=shutil.ignore_patterns(*INSTALLED))


class _Server:
    """A command that was started to serve one version, with a port of its own in `{port}` and PORT."""

    def __init__(self, command: str, folder: Path, log: Path, watch: left_behind.Watch):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        self.command, self.log = command, log
        with log.open("wb") as said:
            self.process = subprocess.Popen(command.replace("{port}", str(self.port)), shell=True, cwd=folder, stdin=subprocess.DEVNULL, stdout=said, stderr=subprocess.STDOUT,
                                            env={**os.environ, "PORT": str(self.port), "BROWSER": "none", "NO_COLOR": "1"},
                                            start_new_session=os.name == "posix", creationflags=left_behind.HIDDEN)
        watch.over(self.process.pid)

    def __enter__(self) -> _Server:
        return self

    def __exit__(self, *_: object) -> None:
        child_process.stop(self.process)

    def said(self) -> str:
        return COLOURS.sub("", self.log.read_text(encoding="utf-8", errors="replace"))

    def named(self) -> set[int]:
        """The ports it names itself, as a server does that chooses its own."""
        return {int(port) for port in LISTENS.findall(self.said())}

    def listens(self, shared: set[int]) -> int | None:
        """Its port once something answers there, or else one that it alone names."""
        return next((port for port in (self.port, *sorted(self.named() - shared)) if _answers(port)), None)


def _answers(port: int) -> bool:
    for host in ("127.0.0.1", "::1"):  # Some servers take only one of the two.
        with suppress(OSError), socket.create_connection((host, port), 0.5):
            return True
    return False


def _addresses(left: LeftOut, *servers: _Server) -> list[str]:
    """The address of each server once all of them answer. A port that all of them name is a service they share, such as the one their pages get their data from."""
    deadline, ports = time.monotonic() + START_SECONDS, [None]
    while time.monotonic() < deadline and all(server.process.poll() is None for server in servers):
        shared = set.intersection(*(server.named() for server in servers))
        ports = [server.listens(shared) for server in servers]
        if None not in ports and len({*ports}) == len(ports):
            return [f"http://localhost:{port}" for port in ports]
        time.sleep(0.1)
    ended, silent = [server for server in servers if server.process.poll() is not None], [server for server, port in zip(servers, ports) if port is None]
    server = [*ended, *silent, *servers][0]
    how = f"answered at no port of its own within {START_SECONDS} seconds" if server.process.poll() is None else f"ended with code {server.process.returncode}"
    port = "" if "{port}" in server.command else " Both copies may have asked for the same port: write {port} in the command where its number goes."
    said = "\n".join(wording.printable_lines(redaction.redact(server.said()[-1500:].strip(), cut=True).splitlines()))
    raise _browser.Unreachable(f"The --serve command {how} in a copy of {'the old' if server is servers[0] else 'this'} version.{port}{left} Correct it, or start both versions "
                               f"yourself and give their addresses with --before and --after. It said:\n{said or 'nothing'}")


def warm(addresses: Iterable[str]) -> None:
    """Ask for each page once and wait for it: a server for developers builds it only then, which can take longer than a browser waits."""
    def ask(address: str) -> None:
        with suppress(HTTPException, OSError, ValueError), urlopen(quote(address, safe="%/:=&?~#+!$,;'@()*[]"), timeout=START_SECONDS) as answer:  # The look that follows says what is wrong.
            answer.read()

    pool = ThreadPoolExecutor(4)
    try:
        list(pool.map(ask, addresses))
    finally:
        pool.shutdown(wait=False, cancel_futures=True)  # Whoever stops this program does not wait for a page: its server ends first.
