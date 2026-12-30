"""Who supplies a package name: a public registry, which may be asked about it, or a private one, whose names stay here.

Asking a registry tells it the name. So a setting that names a private registry always counts, and one that names a public registry
only where the install that asks for the name surely goes by it. A settings file that cannot be read could say anything, so names
that hang on it count as private. A lockfile proves who supplied a package so far, though not who supplies the next one.
"""

from __future__ import annotations

import posixpath
from collections import defaultdict
from collections.abc import Iterable
from typing import NamedTuple

from . import named_registries as _registries
from . import one_project as _one
from . import package_names as _names
from . import package_projects as _projects
from . import package_rows as _rows
from . import settings_places as _places
from .package_settings import DEFAULT, EXTRA, LOST, MIRROR, NAMED, UNREAD, Setting

WHAT = {"npm": "the npm packages", "pypi": "the Python packages"}
ANY = {"npm": frozenset({"npm", "pnpm", "yarn 1", "bun"}), "pypi": frozenset({"pip", "uv"})}  # Who may run an install where nothing says it.
ADDRESSED = {"git": "Git", "file": "a folder", "url": "a plain address", "archive": "an archive", "another registry": "a registry that its entry names"}
Name = tuple[str, str]  # Ecosystem and name.


class Source(NamedTuple):
    """Who supplies a name: `public` may be asked about, `private` never, and `unsure` only when the user calls it public."""

    word: str
    reason: str
    also: str = ""  # Another index that may have what the public registry lacks.


class Sources:
    """The settings that bear on a project, and what its own files prove about single names.

    `said` holds the names that the user called public, and is None where they said nothing. It overrules a registry or an index
    that merely stands for all names, never one that this name or its scope is tied to, or that a lockfile took this name from
    while others came from the public registry.
    """

    def __init__(self, project: _projects.Project, settings: list[list[Setting]], said: Iterable[Name] | None = None) -> None:
        self.project, self.settings = project, settings  # Of the environment, of the project, and of everything outside of it.
        self.said = None if said is None else frozenset(said)
        self.own = {(row.ecosystem, row.name) for row in (*project.wanted, *project.held) if row.local == "workspace"} | project.names
        self.tied: dict[Name, str] = {(row.ecosystem, row.name): row.index for row in project.wanted if row.index}
        self.placed: dict[Name, tuple[str, str]] = {}  # Names that come from elsewhere than a registry: from where, and the file that says so.
        self.asked_in: dict[Name, set[str]] = defaultdict(set)  # The folders that an install runs in which asks for a name.
        self.held: dict[Name, tuple[str, str]] = {}
        self.locked: set[Name] = set()  # What some registry supplied.
        self.others: dict[Name, dict[str, str]] = defaultdict(dict)  # By ecosystem and scope, the hosts that supplied packages, and the file that says so.
        self.untold: set[str] = set()  # Ecosystems of which a lockfile holds packages without their supplier.
        for row in project.wanted:
            self.asked_in[row.ecosystem, row.name].add(project.run_in(row.ecosystem, posixpath.dirname(row.file)))
            if row.local in ADDRESSED and row.kind not in _rows.NESTED and not row.only:
                self.placed.setdefault((row.ecosystem, row.name), (ADDRESSED[row.local], row.file))
        for folder, table in project.sources.items():
            for name in table:
                told = _one.told(name, folder, table)
                if told.index:
                    self.tied.setdefault(("pypi", name), told.index)
                elif told.local in ADDRESSED:
                    self.placed.setdefault(("pypi", name), (ADDRESSED[told.local], told.file))
        self._read_locks()
        self.judged: dict[Name, Source] = {}
        self.named: list[_registries.Named] | None = None  # What commands and images of the repository name, which is looked for only when it matters.
        self.lent: Sources | None = None  # For names that only the examples and tests of the project ask for: their own registries decide.
        self.before: Sources | None = None  # What the project said before a change, which may have lost the word that a name is private.

    def _read_locks(self) -> None:
        """What the lockfiles prove, those that lie beside another one included."""
        mirrored = any(setting.key == MIRROR for layer in self.settings for setting in layer)
        for lock in (*self.project.locks, *self.project.unused):
            for held in lock.held:
                name = held.ecosystem, held.name
                self.asked_in[name].add(posixpath.dirname(lock.file))
                if held.local:
                    if held.local in ADDRESSED:
                        self.placed.setdefault(name, (ADDRESSED[held.local], held.file))
                    continue
                self.locked.add(name)
                origin = held.origin or ("pypi.org" if lock.tool == "poetry" else "")  # Poetry names the source of each package that is not from PyPI.
                if not origin or mirrored and origin in _rows.PUBLIC["pypi"] and lock.tool in ("poetry", "pipenv"):
                    self.untold.add(held.ecosystem)
                elif origin not in _rows.OPEN:
                    if name not in self.held or origin in _rows.PUBLIC[held.ecosystem]:  # In public anywhere, a name is no secret.
                        self.held[name] = origin, held.file
                    self.others[held.ecosystem, _scope(held.name)].setdefault(origin, held.file)
        self.mixed = {ecosystem for (ecosystem, _), hosts in self.others.items() if hosts.keys() & _rows.PUBLIC[ecosystem]}  # Else one mirror may supply them all.

    def judge(self, ecosystem: str, name: str) -> Source:
        """Who supplies a name."""
        key = ecosystem, _rows.python_name(name) if ecosystem == "pypi" else name
        if key not in self.judged:
            lent = self.lent if self.lent and key in self.lent.asked_in and key not in self.asked_in else None
            self.judged[key] = self._since(key, lent.judge(*key) if lent else self._judge(*key))
        return self.judged[key]

    def _since(self, key: Name, now: Source) -> Source:
        """What the base said of a name that it knew, or of its scope, where nothing but silence calls it public now: no lockfile, no user, and no list of well-known packages."""
        old = self.before
        if old is None or now.word != "public" or key in (self.said or ()) or self.held.get(key, ("", ""))[0] in _rows.PUBLIC[key[0]] or _names.listed(*key):
            return now
        was = old.judge(*key) if key in old.own or key in old.asked_in or _scope(key[1]) else now
        return was._replace(reason=f"{was.reason}, as the base has it") if was.word != "public" else now

    def installs(self, name: Name) -> set[str]:
        """The folders in which an install asks for a name, or would for one that nobody asks for yet."""
        return self.asked_in.get(name) or {self.project.run_in(name[0], self.project.near)}

    def _goes_by(self, line: Setting, name: Name) -> bool:
        """Whether every install that asks for a name goes by a line: it runs in the folder that the line stands in, with a tool that reads it there."""
        ecosystem = name[0]
        for folder in self.installs(name):
            locks = [lock for lock in (*self.project.locks, *self.project.unused) if lock.ecosystem == ecosystem and posixpath.dirname(lock.file) == folder]
            tools = {"yarn 1" if lock.tool == "yarn" and lock.old else lock.tool for lock in locks} | ({"uv"} if any(lock.tool == "pip" for lock in locks) else set())
            if ecosystem == "npm" and (manager := self.project.managers.get(folder)) and not (manager == "yarn" and "yarn 1" in tools):
                tools.add(manager)
            if line.folder not in (None, folder) or not (tools or ANY[ecosystem]) <= line.tools:
                return False
        return True

    def _decides(self, name: Name, key: str) -> Setting | None:
        """What decides about a kind of names: a line that names a private registry, a file that nobody could read, or a public line that surely counts."""
        for layer in self.settings:
            lines = [line for line in layer if line.ecosystem == name[0]]
            mine = [line for line in lines if line.key == key or key == DEFAULT and line.key == MIRROR]
            private = next((line for line in mine if line.host not in _rows.PUBLIC[name[0]]), None)
            lost = next((line for line in lines if line.key == LOST), None)
            if decides := private or lost or next((line for line in mine if self._goes_by(line, name)), None):
                return decides
        return None

    def _private(self, ecosystem: str, scope: str) -> tuple[str, str] | None:
        """A private registry that a lockfile took packages of a scope from, or those without one."""
        return next(((host, file) for host, file in self.others.get((ecosystem, scope), {}).items() if host not in _rows.PUBLIC[ecosystem]), None)

    def _overruled(self, ecosystem: str) -> bool:
        """Whether the project itself puts a private registry in the place of the public one. npm then means that one wherever a lockfile names registry.npmjs.org."""
        return any(line.ecosystem == ecosystem and line.key == DEFAULT and line.host not in _rows.PUBLIC[ecosystem] for line in self.settings[1])

    def _judge(self, ecosystem: str, name: str) -> Source:
        hosts, scope, key = _rows.PUBLIC[ecosystem], _scope(name), (ecosystem, name)
        listed = _names.listed(ecosystem, name)
        called, proven = self.said is not None and (key in self.said or listed), self.held.get(key)
        public = proven is not None and proven[0] in hosts and (called or not self._overruled(ecosystem))
        if key in self.own and not public and not ((listed or called) and key in self.locked):  # A registry may have supplied an older copy of it, or somebody else's package of that name.
            return Source("private", "it is this project's own package")
        if index := self.tied.get(key):
            return self._indexed(ecosystem, index, called)
        near = self._decides(key, scope) if scope else None
        if near and near.key != LOST:
            return Source("public", "") if near.host in hosts else Source("private", f"{shown(near.host)} supplies {scope} ({near.where})")
        if public:
            return Source("public", "", self._open(ecosystem))
        if key in self.placed and not listed:
            return Source("private", f"{self.placed[key][1]} takes it from {self.placed[key][0]}")
        private = proven if proven and proven[0] not in hosts else self._private(ecosystem, scope) if scope else None
        if called and (listed or not (private and ecosystem in self.mixed)):
            return Source("public", "", self._open(ecosystem))
        if private:
            return Source("private", f"{private[0]} supplied {'it' if private == proven else f'others of {scope}'} ({private[1]})")
        if near:
            return Source("private", f"nobody can tell who supplies {scope}: {near.where} could not be read")
        if not listed and (file := self.project.around().get(key)):
            return Source("private", f"a package of this repository has that name ({file})")
        return self._usual(ecosystem, name)

    def _indexed(self, ecosystem: str, index: str, called: bool) -> Source:
        """A name that the project ties to one index; `called` where the user calls it public."""
        lines = [line for layer in self.settings for line in layer if line.ecosystem == ecosystem and line.key == NAMED + index]
        line = next((line for line in lines if line.host not in _rows.PUBLIC[ecosystem]), next(iter(lines), None))
        host = line.host if line else "pypi.org" if index.lower() == "pypi" else UNREAD
        if host in _rows.PUBLIC[ecosystem] or called and host in _rows.OPEN:
            return Source("public", "", host if host in _rows.OPEN else "")
        return Source("unsure" if host in _rows.OPEN else "private", f"{shown(host)} supplies it (index {index})")

    def _usual(self, ecosystem: str, name: str) -> Source:
        """A name that neither the settings nor the lockfiles say anything special about."""
        hosts, line = _rows.PUBLIC[ecosystem], self._decides((ecosystem, name), DEFAULT)
        if line and line.key == LOST:
            return Source("private", f"nobody can tell who supplies {WHAT[ecosystem]}: {line.where} could not be read")
        if line and line.host not in hosts:
            return Source("private", f"{shown(line.host)} supplies {WHAT[ecosystem]} ({line.where})")
        every = [setting for layer in self.settings for setting in layer if setting.ecosystem == ecosystem]
        found, both = self._private(ecosystem, ""), bool(hosts & self.others[ecosystem, ""].keys())
        if ecosystem == "npm":  # A public line outside the project is only what counts without one.
            stands = both and line and line not in self.settings[2]
            if found and not stands:
                return Source("private", f"{found[0]} supplied others ({found[1]})")
            return Source("public", "") if line and line in self.settings[1] and not _scope(name) else self._beside(ecosystem, name)
        if found and not both and ecosystem not in self.untold and not any(setting.host == found[0] and setting.key != DEFAULT for setting in every):
            return Source("private", f"{found[0]} supplied all others ({found[1]})")
        extra = next((setting for setting in every if setting.key == EXTRA and setting.host not in hosts | _rows.OPEN), None)
        lost = next((setting for setting in every if setting.key == LOST), None)
        if not _names.listed(ecosystem, name) and (found or extra or lost):
            why = (f"{shown(extra.host)} may supply it ({extra.where})" if extra else f"{found[0]} supplied others ({found[1]})" if found
                   else f"another index may supply it: {lost.where} could not be read" if lost else "")
            return Source("unsure", why)
        return self._beside(ecosystem, name)

    def _beside(self, ecosystem: str, name: str) -> Source:
        """A name that would be asked for in public if no command, image or workflow named another registry, which it could come from."""
        if not _names.listed(ecosystem, name):
            if self.named is None:
                self.named = _registries.read(self.project)
            for row in self.named:
                if row.ecosystem == ecosystem and row.host not in _rows.OPEN and (row.scope in ("", _scope(name)) or row.scope == "@" and _scope(name)):
                    return Source("unsure", f"{shown(row.host)} may supply it ({row.file})")
        return Source("public", "", self._open(ecosystem))

    def _open(self, ecosystem: str) -> str:
        """An index beside the public one, which may have names and builds such as `2.1.0+cu121` that the public one lacks."""
        return next((shown(setting.host) for layer in self.settings for setting in layer
                     if setting.ecosystem == ecosystem and setting.key == EXTRA and setting.host not in _rows.PUBLIC[ecosystem]), "")


def _scope(name: str) -> str:
    return name.partition("/")[0] if name.startswith("@") else ""


def shown(host: str) -> str:
    """A host as a report names it."""
    return "a registry whose address cannot be read" if host == UNREAD else host


def read(project: _projects.Project, where: _places.Places | None = None, said: Iterable[Name] | None = None, before: _projects.Project | None = None) -> Sources:
    """The sources of a project's packages, from the environment, the project, the folders above it, the user's own files and the machine's. `before` is the project before a change."""
    where = where or _places.places()
    mine = project.without_lent() if project.lent else project
    found = Sources(mine, _places.layers(mine, where), said)
    if project.lent:
        found.lent = Sources(project, _places.layers(project, where), said)
    if before:
        found.before = read(before, where)
    return found
