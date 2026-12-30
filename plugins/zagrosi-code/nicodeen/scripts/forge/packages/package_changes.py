"""Which packages a change brings into a project: new ones, other versions of old ones, and those that came along with them.

Each lockfile is compared with itself as the base has it, never with the others: a version that another project of the repository has
long had is news for the one that takes it now.
"""

from __future__ import annotations

import functools
import posixpath
import re
from collections import defaultdict
from collections.abc import Callable, Collection, Iterator
from typing import NamedTuple

from ..core import wording as _wording
from . import beside_manifests as _beside
from . import locked_requests as _locked
from . import named_registries as _registries
from . import npm_manifests as _npm
from . import one_project as _one
from . import package_files as _files
from . import package_locks as _locks
from . import package_rows as _rows
from . import package_settings as _settings
from . import package_sources as _sources
from . import package_suppliers as _suppliers
from . import passed_values as _passed
from . import version_ranges as _ranges

LIMITS = {"constraints", "constraint-dependencies"}  # They only say which versions others may take.
# A marker that means Windows alone: a list that was compiled on another system rightly leaves such a request out.
WINDOWS = re.compile(r"""\b(?:sys_platform\s*==\s*["']win32|os_name\s*==\s*["']nt|platform_system\s*==\s*["']Windows)["']""")
ANEW = "so every package that is installed anew can be another one than before"
Name = tuple[str, str]  # Ecosystem and name.


class Change(NamedTuple):
    """What a change brought in; `open` says where it may have brought in more than that, so that nobody can call the whole of it fine."""

    questions: list[_rows.Question]
    gaps: list[str]
    open: list[str]
    apart: frozenset[Name] = frozenset()  # Packages of which no lockfile ever holds what they bring along.


class _Held(NamedTuple):
    """What the lockfiles that one goes on from hold, each row with the tool of its lockfile: by name and version, and by name and address where no registry stands behind it."""

    versions: dict[Name, dict[str, list[tuple[_rows.Held, str]]]]
    addresses: dict[Name, dict[tuple[str, str], list[_rows.Held]]]
    rows: list[tuple[_rows.Held, str]]


def _sign(row: _rows.Wanted) -> tuple[str, ...]:
    """What makes a request the same as one in the base, whatever list it stands in."""
    return (*row[:3], row.alias, row.local, row.mark, row.index, *((row.kind, row.only) if row.kind in _rows.PINS else ()))


class _Comparison:
    def __init__(self, now: _one.Project, before: _one.Project, only: str) -> None:
        self.now, self.before, self.only = now, before, only
        self.direct = {(row.ecosystem, row.name) for row in (*now.wanted, *now.running)}
        self.here = {lock.file for lock in (*now.locks, *now.unused)}
        self.older: dict[str, _Held] = {}  # By lockfile.
        self.suppliers = _suppliers.Suppliers(now, before)
        self.placed = {(*row[:2], row.local, row.mark, row.index) for row in before.wanted if row.local or row.index}
        self.ties: dict[tuple[str, ...], set[str]] = defaultdict(set)  # By file and package, the indexes that the base tied it to, an empty name for none.
        for row in before.wanted:
            self.ties[row.file, *row[:2]].add(row.index)
        self.found: dict[tuple[object, ...], _rows.Question] = {}
        self.alone: dict[str, set[str]] = defaultdict(set)  # By what is missing, the packages of which nobody can tell what they bring along.
        self.apart: set[Name] = set()
        self.named: bytes | None = None  # The files that name an archive to install.
        self.touched = sorted(before.changed | set(filter(self.changed, now.files.names)) | now.files.loose)  # The files that are new or changed.

    def changed(self, file: str) -> bool:
        """Whether a file is another one than in the base. One under an unusual name is known there only by what was read."""
        return file in self.before.changed or file not in self.before.files.names and file not in self.before.unread

    def _was(self, lock: _rows.Lock) -> _Held:
        """What the base holds in the same lockfile, or for a new one in those that are gone now or lay beside it."""
        if lock.file not in self.older:
            known = [old for old in (*self.before.locks, *self.before.unused) if old.ecosystem == lock.ecosystem]
            same = [old for old in known if old.file == lock.file] or [
                old for old in known if old.file not in self.here or posixpath.dirname(old.file) == posixpath.dirname(lock.file)]
            held = self.older[lock.file] = _Held(defaultdict(lambda: defaultdict(list)), defaultdict(lambda: defaultdict(list)), [])
            for row, tool in ((row, old.tool) for old in same for row in old.held):
                if row.local:
                    held.addresses[row.ecosystem, row.name][row.local, row.mark].append(row)
                else:
                    held.versions[row.ecosystem, row.name][row.version].append((row, tool))
                    held.rows.append((row, tool))
        return self.older[lock.file]

    def add(self, question: _rows.Question, lock: _rows.Lock | None, had: Collection[str] = ()) -> None:
        """Have a package judged. `had` are the versions that it replaces, where not all that its lockfile held."""
        if not self.only or question.ecosystem == self.only:
            name = question.ecosystem, question.name
            asked_for = (row for row in (*self.before.wanted, *self.before.running) if row[:2] == name and row.file == question.file)
            held = had or (self._was(lock).versions.get(name, ()) if lock else {pin for row in asked_for if (pin := _one.pinned(row))})
            until_now = tuple(reversed(_ranges.newest_first(question.ecosystem, held)))
            asked = question._replace(before=until_now, direct=name in self.direct)
            self.found.setdefault((*name, question.version or question.range, until_now, question.note, question.again), asked)

    def news(self, lock: _rows.Lock, row: _rows.Held) -> _rows.Question | None:
        """What is to be judged about a package that a lockfile holds: its version, or in words what else is new about it; None where nothing is."""
        name, was = (row.ecosystem, row.name), self._was(lock)
        asked = _rows.Question(*name, version=row.version, local=row.local, file=row.file)
        if row.local:
            known = was.addresses.get(name, {})
            here = known.get((row.local, row.mark), [])
            if here:
                return asked._replace(note="its content is another one than before, at the same address") if _suppliers.others(row, here) else None
            return asked._replace(note="it comes from another address than before") if known else asked
        versions = was.versions.get(name, {})
        same = versions.get(row.version, [])
        if note := self.suppliers.news(row, lock.tool, same or [old for rows in versions.values() for old in rows], was.rows):
            return asked._replace(note=note)
        if not same:
            return asked
        if not _suppliers.others(row, [old for old, _ in same]):
            return None
        # npm never takes a second archive for a version. PyPI takes more files for one, even years later.
        return asked._replace(again=True) if row.ecosystem == "pypi" else asked._replace(note=f"its lockfile expects another archive of {row.version} than before")

    def holds(self) -> None:
        """What the lockfiles hold now and did not before."""
        for lock in (*self.now.locks, *self.now.unused):
            for row in lock.held if lock.file not in self.now.hidden else ():
                if row.local in ("workspace", "file") or (asked := self.news(lock, row)) is None:
                    continue
                self.add(asked, lock)
                if not lock.whole and lock.installs and not asked.note and not asked.again:
                    self.alone[f"{lock.file} lists only what somebody wrote into it"].add(row.name)

    def _taken_over(self, lock: _rows.Lock, row: _rows.Wanted) -> bool:
        """Whether a lockfile followed a new address or a new index: what it holds of the package is then new as well."""
        held = [other for other in lock.held if other.name == row.name and bool(other.local) >= bool(row.local)]
        known = (*row[:2], row.local, row.mark, row.index) in self.placed
        return any(known or self.news(lock, other) is not None for other in held if other.local != "workspace")

    def follows(self, answers: _locked.Answers, row: _rows.Wanted) -> bool:
        """Whether a lockfile that Git keeps says already what an install takes for a row, or the row brings nothing in at all."""
        project, lock = answers.project, answers.project.lock_of(row)
        answer = answers.of(row)
        if row.kind == "peerDependencies" and answer == _locked.LACKS and (row.optional or lock is not None and not lock.peers):
            return True  # It is up to the project to add its peers there.
        if lock is None or lock.file in project.hidden:
            return False
        if row.local:
            held = [other for other in lock.held if other.name == (row.alias or row.name)]
            return not held if row.kind in _rows.PINS else project is self.before and any(other.local for other in held) or self._taken_over(lock, row)
        if row.kind in _rows.PINS:
            return answer == _locked.FOLLOWS
        if answer == _locked.LACKS:  # Compiled for one system, a requirements file leaves out what others need.
            return WINDOWS.search(row.marker) is not None and "or" not in row.marker.split() and lock.tool == "pip" and lock.whole and lock.file != row.file
        tied = project is self.before or row.index in self.ties.get((row.file, *row[:2]), {""})
        return lock.installs and answer == _locked.FOLLOWS and (tied or self._taken_over(lock, row))

    def asks(self) -> None:
        """What the manifests ask for now and did not before, or what a lockfile no longer answers, as far as none follows it."""
        now, then = _locked.Answers(self.now), _locked.Answers(self.before)
        asked = defaultdict(list)
        there = {*self.now.files.names, *self.now.requirements}
        for row in filter(self.before.needed, self.before.wanted):
            asked[row[:2]].append(row)
        for row in self.now.wanted:
            if row.local in ("workspace", "file") or not self.now.needed(row):
                continue
            alike = _one.UNLOCKED.fullmatch(row.kind)  # Whatever builds one project brings the same along for the next one.
            known = [other for other in asked.get(row[:2], ()) if other.file == row.file or other.file not in there or alike and _one.UNLOCKED.fullmatch(other.kind)]
            if self.follows(now, row):  # Judged with what the lockfile holds, or it brings nothing in.
                self.extras(row, known)
                self.picked(row, known)
                continue
            old = [other for other in known if _sign(other) == _sign(row) and set(row.extras) <= set(other.extras)]
            if old and not any(self.follows(then, other) for other in old):
                continue  # The base left it as open.
            self.ask(row, bool(old))

    def picked(self, row: _rows.Wanted, known: list[_rows.Wanted]) -> None:
        """Count a package as moved that the project asks for itself, although its lockfile held the new version for others already."""
        lock, held = self.now.lock_of(row), self.now.installed(row)
        if lock and held and row.kind not in _rows.PINS and held.version in self._was(lock).versions.get(row[:2], ()):
            had = {old.version for other in known if other.kind not in _rows.PINS and other.alias == row.alias and (old := self.before.installed(other))}
            if had and held.version not in had:
                self.add(_rows.Question(*row[:2], version=held.version, file=held.file), lock, had)

    def managers(self) -> None:
        """What is fetched to run the package manager itself, where no file of the base asked for it."""
        had = {row[:3] + (row.mark,) for row in self.before.running}
        for row in self.now.running:
            lock, version = self.now.lock_in("npm", posixpath.dirname(row.file)), _one.pinned(row)
            locked = self.now.versions(lock, row.name) if lock else {}  # Newer versions of pnpm note themselves there.
            if row[:3] + (row.mark,) not in had and not any(_ranges.allows("npm", row.range, held) for held in locked):
                self.add(_rows.Question(*row[:2], "" if version else row.range, "npm", version, local=row.local, file=row.file), None)

    def extras(self, row: _rows.Wanted, known: list[_rows.Wanted]) -> None:
        """Name the extras that a request has now and did not have before, unless its lockfile was written again: what they bring in stands there then."""
        lock, new = self.now.lock_of(row), sorted(set(row.extras).difference(*(other.extras for other in known)))
        if new and lock and (known if not lock.whole else not self.changed(lock.file)) and self.only in ("", row.ecosystem):
            self.alone[f"{lock.file} does not hold what {row.file} asks for" if lock.whole else f"{lock.file} lists only what somebody wrote into it"].add(f"{row.name}[{','.join(new)}]")

    def ask(self, row: _rows.Wanted, again: bool) -> None:
        """Have judged what a request brings that no lockfile follows; `again` is one that the base had too, so the one version that it names may be there already."""
        lock, held = self.now.lock_of(row), self.now.installed(row)
        hidden = lock is not None and lock.file in self.now.hidden
        limited = lock is not None and not lock.installs and row.kind not in _rows.PINS
        if not (again and lock and _one.pinned(row) in self._was(lock).versions.get(row[:2], ())):
            self.add(_rows.Question(row.ecosystem, row.name, row.range, row.grammar, held.version if held and (hidden or limited) else "", local=row.local, file=row.file), lock)
        if row.local or row.kind in {*LIMITS, *_rows.NESTED, _npm.CONFIG} or self.only not in ("", row.ecosystem):
            return
        if _one.UNLOCKED.fullmatch(row.kind):
            self.apart.add((row.ecosystem, row.name))
            return
        why = ("no lockfile holds it" if lock is None else f"Git ignores {lock.file}" if hidden else f"{lock.file} only says which versions others may take" if limited
               else f"{lock.file} pins no version of it" if lock.whole and lock.file == row.file else f"{lock.file} does not hold what {row.file} asks for" if lock.whole
               else f"{lock.file} lists only what somebody wrote into it")
        self.alone[why].add(row.name)

    def registries(self) -> Iterator[str]:
        """The registries that the project's files name now and did not before, and those that they no longer name."""
        # By folder, so that a line which moved into another file there is no news.
        was, now = ({(posixpath.dirname(file), *line): file for file, line in _suppliers.named(project, sorted(filter(self.changed, {*project.files.names, *project.requirements})))}
                    for project in (self.before, self.now))
        hosts = [{line[:4] for line in lines} for lines in (was, now)]
        for lines, others in ((now, was), (was, now)):
            for line, file in lines.items():
                folder, ecosystem, key, host, _ = line
                if self.only not in ("", ecosystem) or line in others or host in _rows.PUBLIC[ecosystem] | _rows.OPEN - _rows.ANYBODY or key == _settings.LOST and lines is was:
                    continue
                if key == _settings.LOST:
                    yield f"{file} could not be read, and it may name another registry now"
                    continue
                moved = line[:4] in hosts[lines is was]
                if lines is was and (moved or not self.suppliers.installs(True, folder)):
                    continue  # Told already, or nothing is installed there any more.
                if lines is now and not self.suppliers.installs(False, folder) and any(line[1:] == known for _, known in self.suppliers.lines):
                    continue  # A folder that is new or has another name, with a registry that the project has long had.
                one = key.removeprefix(_settings.NAMED) if key.startswith(_settings.NAMED) else ""
                role = f"the index {one}" if one else f"a source of {f'{key} packages' if key.startswith('@') else 'packages'}"
                yield (f"{file} {'names' if lines is now else 'no longer names'} {'another address at ' * moved}{_sources.shown(host)} as {role}{' now' * (lines is now)}, "
                       f"{'so what is taken from it can be another one than before' if one else ANEW}")

    def commands(self) -> Iterator[str]:
        """The registries that the commands, images and workflows of the repository name now and that none of them named before."""
        top = self.now.rest[0].root
        touched = {(self.now.root.resolve() / file).relative_to(top).as_posix(): file for file in self.touched}
        if new := {row[:3]: row for row in _registries.read(self.now) if row.file in touched and row.host not in _rows.OPEN - _rows.ANYBODY and self.only in ("", row.ecosystem)}:
            for key in sorted(new.keys() - {row[:3] for row in _registries.read(self.before)}):
                yield f"{touched[new[key].file]} names {_sources.shown(key[2])} as a source of {f'{key[1]} packages' if len(key[1]) > 1 else 'packages'} now, {ANEW}"

    def unseen(self) -> Iterator[str]:
        """The files that changed and that nobody read, or not all of them."""
        def ours(file: str) -> bool:
            return self.only in ("", _files.manifest(file) or _files.lockfile(file) or "npm")

        yield from (why for file, why in self.now.unread.items() if self.changed(file) and ours(file))
        for file, gaps in self.now.odd.items():  # One in a folder that is new, or has another name now, may be the copy of an old one.
            alike = [file] if file in self.before.files.names else [old for old in self.before.odd if posixpath.basename(old) == posixpath.basename(file)]
            known = frozenset().union(*(signs for old in alike for signs in self.before.odd.get(old, {}).values()))
            yield from (text for text, signs in gaps.items() if signs - known and ours(file))
        if aside := [file for file in self.now.aside if self.changed(file) and ours(file)]:
            yield f"{_wording.plural(len(aside), 'file')} in folders for tests or examples changed and {'was' if len(aside) == 1 else 'were'} not read: {_wording.some(aside, 4)}"
        yield from self._gone(ours)
        yield from self._beside([file for file in self.touched if _beside.may(file) and file not in self.now.aside])
        yield from _passed.news(self.now, self.before, {*self.touched, *self.now.files.fresh} - self.now.requirements.keys(), self.only)
        if copies := [file for file in self.touched if "node_modules" in file.split("/")[:-1] and self.only != "pypi"]:
            folders = sorted({file[:file.index("node_modules/") + 12] for file in copies})
            yield f"{_wording.plural(len(copies), 'file')} that Git tracks in {_wording.some(folders, 3)} changed, and nobody looked at that code"
        here = set(self.now.files.names)
        if own := [file for file in self.touched if _files.OF_YARN.search(file) and file in here and self.only != "pypi"]:
            yield f"yarn runs {_wording.some(own, 3)} from this project at each command, and nobody looked at that code"
        if archives := [file for file in self.touched if _rows.ARCHIVE.search(file) and self.only in ("", _files.archive(file) or self.only) and self._taken(file)]:
            yield (f"{_wording.plural(len(archives), 'archive')} from which packages are installed changed, and nobody looked inside: {_wording.some(archives, 3)}"
                   + (". `yarn install --check-cache` compares those in yarn's cache with the registry" if any(file.endswith(".zip") for file in archives) else ""))
        if self.only:
            return
        if others := [f"{file} ({tool})" for file in self.now.files.names if (tool := _files.other(file)) and self.changed(file)]:
            yield f"only packages from npm and PyPI are looked up, and these files changed too: {_wording.some(others, 6)}"
        yield from (f"{folder} is a repository of its own and stands at another commit now, which was not read" for folder in self.now.files.nested
                    if folder in self.before.changed or folder not in self.before.files.nested)

    def _beside(self, files: list[str]) -> Iterator[str]:
        """The places that may install something by themselves which none of these files did in the base."""
        names = {row.name for row in (*self.now.wanted, *self.now.held) if row.ecosystem == "npm"}
        programs = functools.cache(lambda: _beside.programs(self.now))
        lists = {posixpath.basename(file) for file in self.now.requirements}
        brings = functools.partial(_beside.brings, ours=lambda word: word in names or posixpath.basename(word) in lists or word in programs())
        found = {file: {sign: place for sign, place in brings(self.now, file).items() if not self.only or sign[0] in ("", self.only)} for file in files}
        new = {sign for signs in found.values() for sign in signs}
        self.before.ahead.update(files)
        for file in sorted(files, key=lambda file: not found[file]):
            if new:
                new -= brings(self.before, file).keys()
        if places := [f"{file}{place}" for file, signs in found.items() for place in dict.fromkeys(place for sign, place in signs.items() if sign in new)]:
            yield f"{_wording.some(places, 4)} may install other packages now, which are not read here"

    def _taken(self, file: str) -> bool:
        """Whether an install takes this archive: a wheel, one in yarn's cache, or one that a manifest or a lockfile names. Others keep files in such archives too, such as Helm."""
        if not _files.there(self.now.root / file):
            return False
        if self.named is None:
            files = {row.file for row in (*self.now.wanted, *self.now.held) if row.local == "archive"}
            self.named = b"\n".join(self.now.data(name, _locks.LARGEST) for name in sorted(files))
        return bool(_files.archive(file)) and not file.endswith(".tgz") or posixpath.basename(file).encode() in self.named

    def _gone(self, ours: Callable[[str], bool]) -> Iterator[str]:
        """Lockfiles that are gone while a manifest that they answered for is still there and has no other one."""
        homes = {(kind, posixpath.dirname(file)) for file in self.now.files.names if file not in self.now.aside and (kind := _files.manifest(file))}
        for file in self.before.files.names:
            kind = _files.lockfile(file)
            if not kind or file in self.now.files.names or file in self.before.aside or not ours(file):
                continue
            for ecosystem, folder in homes:
                answered = self.before.lock_in(kind, folder)
                if ecosystem == kind and self.now.lock_in(kind, folder) is None and (answered.file == file if answered else folder == posixpath.dirname(file)):
                    yield f"{file} is gone, so nothing says which versions an install takes"
                    break

    def run(self) -> Change:
        self.holds()
        self.asks()
        self.managers()
        alone = [f"what {_wording.some(sorted(names), 6)} {'brings' if len(names) == 1 else 'bring'} along was not checked, because {why}" for why, names in self.alone.items()]
        still = [*self.registries(), *self.commands(), *alone, *self.unseen()]
        gaps = [f"{file} is ignored by Git, so only the packages that the manifests name were compared" for file in self.now.hidden]
        gaps += [f"{why.replace('was not read', 'could not be read as it was before', 1)}. All that takes its place counts as new"
                 for file, why in self.before.unread.items() if file not in self.now.unread and _files.lockfile(file)]
        odd = {text for texts in self.now.odd.values() for text in texts}  # `unseen` has said which of those are new.
        gaps += [gap for gap in self.now.gaps if gap not in self.before.gaps and gap not in odd]
        rows = sorted(self.found.values(), key=lambda row: (not row.direct, row.ecosystem, row.name, row.version))
        return Change(rows, [gap for gap in dict.fromkeys(gaps) if gap not in still], list(dict.fromkeys(still)), frozenset(self.apart))


def compare(now: _one.Project, before: _one.Project, only: str = "") -> Change:
    """What the project holds or asks for now and did not before, and what could not be compared; `only` keeps to one ecosystem."""
    return _Comparison(now, before, only).run()
