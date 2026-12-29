"""Whether a package that a lockfile holds comes from somebody else than before, or as another archive under a version that was there before."""

from __future__ import annotations

import posixpath
from collections import defaultdict
from collections.abc import Iterable, Iterator

from . import one_project as _one
from . import package_files as _files
from . import package_rows as _rows
from . import package_settings as _settings

USUAL = "the usual registry"  # The public one, or the one that stands for it here, which most lockfiles don't name.
Line = tuple[str, str, str, str]  # Of a settings file: ecosystem, key, host, and a sign of the place there.


def named(project: _one.Project, files: Iterable[str]) -> Iterator[tuple[str, Line]]:
    """The registries that some files of a project name, each with its file. An index with a name of its own is told once."""
    for file in files:
        lines = _settings.of_file(project, file)
        general = {(line.host, line.place) for line in lines if not line.key.startswith(_settings.NAMED)}
        for line in lines:
            if line.key not in (_settings.ALL, _settings.ELSEWHERE) and not (line.key.startswith(_settings.NAMED) and (line.host, line.place) in general):
                yield file, (line.ecosystem, line.key, line.host, line.place)


def others(row: _rows.Held, had: Iterable[_rows.Held]) -> bool:
    """Whether a row names a checksum that none of the earlier ones has, although they name some of the same kind."""
    known = defaultdict(set)
    for text in (text for old in had for text in old.sums):
        known[_rows.algorithm(text)].add(text)
    return any(known[kind] and text not in known[kind] for text in row.sums for kind in [_rows.algorithm(text)])


class Suppliers:
    """Who supplied what the lockfiles of the base hold. The settings that the base has say which registry is meant where a lockfile names none."""

    def __init__(self, now: _one.Project, before: _one.Project) -> None:
        self.now, self.before = now, before
        self._lines: list[tuple[str, Line]] | None = None
        self._near: dict[str, list[Line]] = {}  # By the folder of a lockfile, those lines that an install there may read.
        self._homes: dict[bool, set[str]] = {}

    @property
    def lines(self) -> list[tuple[str, Line]]:
        """What all files of the base say about registries."""
        if self._lines is None:
            self._lines = list(named(self.before, sorted({*self.before.files.names, *self.before.requirements})))
        return self._lines

    def installs(self, now: bool, folder: str) -> bool:
        """Whether the project asked for packages in a folder or below it, now or before."""
        if now not in self._homes:
            files = (self.now if now else self.before).files.names
            self._homes[now] = {place for file in files if _files.manifest(file) for place in _one.above(posixpath.dirname(file))}
        return folder in self._homes[now]

    def _read_by(self, row: _rows.Held) -> list[Line]:
        """The lines about the registries of a row that an install by its lockfile reads: those beside it and above."""
        folder = posixpath.dirname(row.file)
        if folder not in self._near:
            places = set(_one.above(folder))
            self._near[folder] = [line for file, line in self.lines if posixpath.dirname(file) in places]
        return [line for line in self._near[folder] if line[0] == row.ecosystem]

    def _silent(self, row: _rows.Held) -> bool:
        """Whether nothing says who supplied a row: a requirements file never does, and a bundled copy lies inside the archive of another package."""
        return row.bundled or row.file in self.before.requirements or row.file in self.now.requirements

    def _usual(self, row: _rows.Held, tool: str) -> bool:
        """Whether a row comes from where the base's settings say that such a name comes from."""
        scope = row.name.partition("/")[0] if row.name.startswith("@") else ""
        lines = self._read_by(row)
        key = scope if any(line[1] == scope for line in lines) else _settings.DEFAULT
        instead = {host for _, other, host, _ in lines if other == key} - _rows.PUBLIC[row.ecosystem]
        if row.origin in _rows.PUBLIC[row.ecosystem]:  # npm takes its public address for whatever registry the project names in the place of that one.
            return not instead or tool == "npm" and key == _settings.DEFAULT
        return not row.origin or row.origin in instead or any(line[1:3] == (_settings.MIRROR, row.origin) for line in lines)

    def _same(self, one: tuple[_rows.Held, str], other: tuple[_rows.Held, str]) -> bool:
        here, there = ((("public", "") if row.origin in _rows.PUBLIC[row.ecosystem] else (row.origin, row.place)) for row, _ in (one, other))
        return here == there or not (here[1] and there[1]) and self._usual(*one) and self._usual(*other)

    def news(self, row: _rows.Held, tool: str, had: list[tuple[_rows.Held, str]], beside: list[tuple[_rows.Held, str]]) -> str:
        """Who supplies a package now and did not before, in words. `had` are its rows in the base, each with the tool of its lockfile, and `beside` are those of all packages there."""
        if not had or self._silent(row):
            return ""
        told = [(old, by) for old, by in had if not self._silent(old)]
        shown = row.origin or USUAL
        if not told:
            known = {host for _, (ecosystem, _, host, _) in self.lines if ecosystem == row.ecosystem}
            return "" if self._usual(row, tool) or row.origin in known else f"{shown} supplies it now, and no file named that registry before"
        if not any(self._same((row, tool), old) for old in told):
            before = sorted({old.origin or USUAL for old, _ in told})
            if row.origin and row.origin in before:
                return f"{shown} supplies it from another address now than before"
            return f"{f'{shown} supplies it now' if row.origin else 'its lockfile does not say who supplies it now'}, and {' and '.join(before)} did before"
        lay = {host for old, _ in beside if (old.origin, old.place) == (row.origin, row.place) for host in old.hosts}
        if lay and (elsewhere := sorted(set(row.hosts) - lay)):
            return f"its files come from {' and '.join(elsewhere)} now, and those of {shown} lay at {' and '.join(sorted(lay))} before"
        return ""
