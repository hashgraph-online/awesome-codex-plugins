"""The rows that the package modules hand each other: what a project asks for, what its lockfiles hold, what is to be judged.

A row never keeps an address, because an address may carry a password: it keeps the host that supplied a package, or a word that
says why no registry did.
"""

from __future__ import annotations

import hashlib
import re
from typing import NamedTuple
from urllib.parse import unquote, urlsplit

NPM_NAME = re.compile(r"(?:@[A-Za-z0-9~_-][A-Za-z0-9~._-]*/)?[A-Za-z0-9~_-][A-Za-z0-9~._-]*")
PYTHON_NAME = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9._-]*[A-Za-z0-9])?")
LONGEST_NAME = 214  # npm's own limit; no name on PyPI comes near it.
PUBLIC = {"npm": {"registry.npmjs.org", "registry.yarnpkg.com"}, "pypi": {"pypi.org", "pypi.python.org", "files.pythonhosted.org"}}
# Open to everyone, so a name that comes from here is no secret; but these are not npm or PyPI, which cannot answer for it.
ANYBODY = {"test.pypi.org", "pypi.anaconda.org"}  # Those where anybody may put a package of any name.
OPEN = {"download.pytorch.org", "download-r2.pytorch.org", "pypi.nvidia.com", "data.pyg.org", "npm.jsr.io", *ANYBODY}
TABLES = {"overrides", "resolutions", "pnpm.overrides"}  # Where a package.json may keep them. Each of npm, yarn, pnpm and bun reads its own.
NESTED = {f"nested {table}" for table in TABLES}  # Those for the dependencies of one package, which say nothing about what the project itself asks for.
REPLACING = {*TABLES, "override-dependencies"}  # What stands in for whatever range a package is asked for with.
PINS = {*REPLACING, *NESTED, "constraint-dependencies", "constraints"}  # What a project forces upon packages, whoever asks for them.
ARCHIVE = re.compile(r"\.(?:tgz|tar(?:\.\w+)?|tbz2?|zip|whl|egg)(?:[#?].*)?$", re.IGNORECASE)


class Wanted(NamedTuple):
    """One package that a file of the project asks for."""

    ecosystem: str  # `npm` or `pypi`
    name: str  # As the registry knows it, not the name it is installed under.
    range: str
    grammar: str  # How `version_ranges` reads the range.
    file: str
    kind: str  # `dependencies`, `devDependencies`, `peerDependencies`, `overrides`, `dependency-groups.test`, ...
    alias: str = ""  # The name it is installed under, where that is another one.
    marker: str = ""  # When it is installed, in Python's words.
    index: str = ""  # The registry that this entry names itself.
    local: str = ""  # Why no registry supplies it: workspace, file, archive, git, url, ...
    optional: bool = False
    catalog: str = ""  # The file whose list of versions the entry points to with `catalog:`.
    listed: str = ""  # The name of that list, where it has one.
    only: str = ""  # For an override: the ranges that it replaces, where not all.
    spec: str = ""  # What the file says, where that is more than the range: `npm:react@^18`.
    mark: str = ""  # Of its address, where it has one.
    extra: str = ""  # The extra of Poetry's that brings an optional package in.
    extras: tuple[str, ...] = ()  # Those of the package itself that are asked for: `standard` in `uvicorn[standard]`.


class Held(NamedTuple):
    """One package that a lockfile holds."""

    ecosystem: str
    name: str
    version: str
    file: str
    origin: str = ""  # The host that supplied it; empty where the lockfile does not say.
    local: str = ""
    mark: str = ""  # Of its address, where no registry supplies it.
    sums: tuple[str, ...] = ()  # The checksums of its archives, each behind the name of its algorithm.
    place: str = ""  # A sign of where a registry that is not public stands at its host, which may have those of many owners.
    hosts: tuple[str, ...] = ()  # Where the files of a private index for Python lie.
    bundled: bool = False  # Another package brings this copy inside its own archive.


class Question(NamedTuple):
    """One package to judge: the version that a lockfile chose, or else the range that an install would choose from."""

    ecosystem: str
    name: str
    range: str = ""
    grammar: str = ""
    version: str = ""
    before: tuple[str, ...] = ()  # The versions that the project had until now.
    direct: bool = True  # False for a package that came along with another one.
    local: str = ""
    file: str = ""
    note: str = ""  # What changed about it, where that is not its version.
    again: bool = False  # The project had this very version, and the lockfile lists more files of it than before.


class Asked(NamedTuple):
    """What a package in a lockfile of npm's kin asks of another one, with the range that its publisher wrote."""

    by: str
    version: str  # Of the package that asks.
    name: str
    range: str
    beside: bool  # Whether the project has to have it: a peer.


class Lock(NamedTuple):
    """One lockfile; `picks` leads from a folder and a name, or a name and a range, to the version chosen there."""

    file: str
    tool: str
    ecosystem: str
    held: list[Held]
    picks: dict[tuple[str, str], str]
    old: bool = False  # Written by yarn 1 or Poetry 1, whose commands are not those of today.
    members: frozenset[str] = frozenset()  # The folders of the projects that it answers for, as far as it names them.
    whole: bool = True  # False for a requirements file that somebody wrote by hand: it says nothing about what comes along.
    installs: bool = True  # False for a file of constraints, which only says which versions others may take.
    odd: tuple[str, ...] = ()  # Entries that nobody can take apart.
    peers: bool = True  # Whether its tool adds the peers that somebody asks for by itself.
    lists: frozenset[str] = frozenset()  # The groups that PDM wrote it for, as far as it says so.
    asks: tuple[Asked, ...] = ()  # As far as the file has the ranges: pnpm keeps those of peers alone, yarn 1 those of all others, and Python's tools have none here.


def valid(ecosystem: str, name: str) -> bool:
    """Whether a registry could know this name. Nothing else ever becomes part of an address."""
    pattern = NPM_NAME if ecosystem == "npm" else PYTHON_NAME
    return len(name) <= LONGEST_NAME and pattern.fullmatch(name) is not None


def python_name(name: str) -> str:
    """The one spelling that PyPI has for `Typing_Extensions` and `typing.extensions`."""
    return re.sub(r"[-_.]+", "-", name).lower()


def mark(address: object) -> str:
    """A sign by which two addresses are told apart, since the address itself may hold a password and is never kept."""
    return hashlib.sha256(re.sub(r"(?<=//)[^/?#\\@]*@", "", address).encode()).hexdigest()[:16] if isinstance(address, str) and address else ""


def place(address: str, path: str | None = None) -> str:
    """A sign of where a registry stands, however its address is spelled: without a password, a usual port or a slash at the end."""
    parts = urlsplit(address)
    host = re.sub(r":(?:80|443)?$", "", parts.netloc.rpartition("@")[2]).lower()
    return mark(f"//{host}{unquote(parts.path) if path is None else path}".rstrip("/"))


def algorithm(checksum: str) -> str:
    """What made a checksum, as it says in front: `sha512-...`, `sha256:...` or `10c0/...`."""
    return re.split("[-:/]", checksum, maxsplit=1)[0]


def supplier(address: object) -> tuple[str, str]:
    """The host behind an address and, where no registry is, the word for what is: ("registry.npmjs.org", "") or ("", "git")."""
    if not isinstance(address, str) or not address:
        return "", ""
    scheme, colon, _ = address.partition(":")
    scheme = scheme.lower()
    if scheme.startswith("git") or scheme == "ssh" or re.match(r"https?://[^#?]+\.git(?:[#?@]|$)", address, re.IGNORECASE):
        return "", "git"
    if scheme in ("http", "https"):
        try:
            host = urlsplit(address).hostname if "\\" not in address else None  # Every tool ends the host there, and Python does not.
        except ValueError:
            host = None
        return (host, "") if host else ("", "url")
    if colon and scheme not in ("file", "link", "portal") and len(scheme) > 1 and "/" not in scheme:  # One letter is a drive of Windows.
        return "", "workspace" if scheme == "workspace" else "url"
    return "", "archive" if ARCHIVE.search(address) else "file"


def respelled(row: Wanted, text: str) -> str:
    """A new range as the file writes such an entry: `npm:react@^19` where it says `npm:react@^18`."""
    if not row.spec.startswith("npm:"):
        return text
    if not row.alias:
        return f"npm:{text}"
    return f"npm:{row.name}@{text}"
