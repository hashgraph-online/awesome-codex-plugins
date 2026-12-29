"""What an install command gets from other files than its own: a variable that one of them sets, the words of a call, and what it reads there.

A value is named where it surely gets to the command: one line sets it, and the file with the command takes that one in or is run by it. On all other
ways, the files that name each other are only a sign that it may, so the report says which command to look at beside which changed file.
What gets to a command without any file that says so, such as from the settings of a CI service, is not known here.
"""

from __future__ import annotations

import functools
import posixpath
import re
from collections import defaultdict, deque
from collections.abc import Iterable, Iterator
from typing import NamedTuple

from ..core import wording as _wording
from . import beside_manifests as _beside
from . import command_lines as _lines
from . import named_files as _names
from . import named_registries as _registries
from . import one_file as _file
from . import one_project as _one
from . import package_files as _files

JOINED, WORDS = _lines.JOINED, _beside.WORDS
ROUNDS = 4  # How often to look for files that take in those that were found last.
COMPOSE = re.compile(r"(?:^|/)(?:docker-)?compose(?:\.[\w-]+)?\.ya?ml$")
SERVICES = re.compile(r"(?m)^services:[ \t]*\n(?:[ \t]*\n)*[ \t]+[\w-]+:")  # The same under another name.
# Where a script takes in another file, up to the name of that. A dot does so only where a command begins: `jq . a.json` and `docker build . -f a` say something else.
INSIDE = re.compile(r"""(\b(?:export|eval|env)[ \t]+["']?)?(?:\$\(|`)[^()`]*$""")  # A file that a command reads whose output is a value. Behind these words, it is a list of variables.
ASKED = re.compile(r"(?i)dependenc|packagemanager|\brequires\b(?!-)")  # What a manifest asks for by these names is looked up anyway.
JUST, COMMON = re.compile(r"\bjust\b"), {"", "dir", "file", "id", "key", "name", "path", "tag", "type", "url", "value", "version"}  # Parts of names that say nothing about what they are for.
PROGRAM = re.compile(r"(?:^|[|;&(`])[ \t]*[\w./-]+(?=[ \t])")  # What a command runs, whose name is no key.


_Line = tuple[int, frozenset[str], frozenset[str]]  # Its number, the keys above it, and those in it.


class _Origin(NamedTuple):
    """Something new that a command may go by: the changed file, the place in it, and for a variable its name and the values that it has now, or had where no line sets it any more."""

    file: str
    place: str
    name: str = ""
    values: frozenset[str] = frozenset()
    gone: bool = False
    removed_source: str = ""  # The removed override. The script that stopped sourcing it is still the changed file.


class _Taken(NamedTuple):
    """How a file goes on with the values of another one: from which line on, with which of them if not with all, whether it surely has them, and by which word a program puts them out, maybe under other names."""

    line: int
    names: set[str] | None = None
    sure: bool = False
    printed: str = ""


class _Call(NamedTuple):
    """What a file says to another one that it runs or takes in: the variable there, which can stand for all words of a call, and the text for it, with its line."""

    other: str
    name: str
    text: str
    line: int


class _Flow(_names.Files):
    """The ways on which a value may get from the files that changed to the commands of others."""

    def __init__(self, now: _one.Project, before: _one.Project, touched: Iterable[str]) -> None:
        super().__init__(now, before, touched)
        self.takes, self.upstream, self.below, self.calls, self.passes, self.setters, self.reached, self.data, self.differing, self.stands, self.told_by, self.reads, self.new, self.onward = map(functools.cache, (
            self._takes, self._upstream, self._below, self._calls, self._passes, self._setters, self._reached, self._data, self._differing, self._stands, self._told_by, self._reads, self._new, self._onward))

    @functools.cached_property
    def past(self) -> _Flow:
        """The same the other way round, with the ways as they were before."""
        past, moved = _Flow(self.before, self.now, self.touched), self.touched | self.before.changed
        past.past, past.file = self, functools.cache(lambda name: past.read(name) if name in moved else self.file(name))
        past.differing = lambda name: self.differing(name)[::-1]
        return past

    def fresh(self, name: str) -> list[_Line]:
        """The lines of a changed file that are new."""
        return self.differing(name)[0]

    def _differing(self, name: str) -> tuple[list[_Line], ...]:
        """The lines of a changed file that are new, and those that are gone."""
        known = dict[tuple[int, str], int]()  # A number for each line with those that it stands below. Its neighbours and the space before it say nothing.
        code = _names.program(name) and not _file.DATA.search(name)  # Nobody asks for the keys in it.

        def lines(file: _file.File) -> Iterator[tuple[int, _Line]]:
            above = [(-1, frozenset[str](), 0)]
            for at, line in enumerate(file.variables.lines):
                deep, own = len(line) - len(line.lstrip()) + line.lstrip().startswith("- "), frozenset(() if code else file.keys.get(at, ()))
                while above[-1][0] >= deep:
                    above.pop()
                _, keys, place = above[-1]
                place = known.setdefault((place, " ".join(line.split()).strip(" ,")), len(known) + 1)
                yield place, (file.variables.numbers[at], keys, own)
                above.append((deep, keys | own, place))

        now, old = ([*lines(file)] for file in self.data(name))
        return tuple([row for place, row in rows if place not in others] for rows, others in ((now, dict(old)), (old, dict(now))))

    def _data(self, name: str) -> tuple[_file.File, _file.File]:
        """A file as it is and as it was, a `package.json` with all that it says."""
        scripts = posixpath.basename(name) == "package.json"
        return (self.read(name, data=True), self.read(name, True, True)) if scripts else (self.file(name), self.old(name))

    def origin(self, name: str) -> _Origin:
        """A changed file, with the first line that is new in it."""
        return _Origin(name, f"{name}:{fresh[0][0]}" if (fresh := self.fresh(name)) else name)

    def _reads(self, text: str, here: str) -> frozenset[str]:
        """The changed files that some words name where all is about files, and the scripts that name one."""
        return frozenset(self.find(text, here, read=True).keys() & {*self.touched, *self.scripts})

    def _new(self, text: str, name: str) -> list[str]:
        """The files that changed and from which some words of a file read something new, also by a script that they run."""
        file, here = self.file(name), posixpath.dirname(name)
        said = self.meant(text, name)  # A variable can stand for the file,
        said += (body for word in set(re.findall(r"[\w-]+", text)) if (body := file.variables.functions.get(word)))  # and so can a function,
        written = "\n".join({line for token in _names.PATH.findall(text) if (line := self.paths(name).get(token))})  # or the line that writes what is read.
        named = self.shown(written, here).union(*(self.reads(part, here) for part in said))
        found = {other for other in named & self.touched if self._differs(other, text)}
        for script in named.intersection(self.scripts):
            code = self.file(script).text
            found |= {other for other in self.shown(code, posixpath.dirname(script)) & self.touched if self._differs(other, code)}
        return sorted(other for other in found - {name} if not _files.lockfile(other))

    def meant(self, text: str, name: str) -> list[str]:
        """Some words of a file, and what its variables in them stand for."""
        file = self.file(name)
        return [text, *(row for used in set(file.variables.used(text)) for _, row in file.rows(used))]

    def lists(self, name: str) -> Iterator[tuple[str, _beside.Install, int]]:
        """The lists that changed and that a command of a file installs, each with that. Those that are read with the manifests say themselves what is new."""
        for one in self.file(name).commands.installs:
            for text, line in one.lists:
                named = frozenset[str]().union(*(self.reads(part, posixpath.dirname(name)) for part in self.meant(text, name)))
                yield from ((other, one, line) for other in sorted(named & self.touched - {name}) if not _files.lockfile(other) and self._differs(other, text))

    def _differs(self, name: str, text: str) -> bool:
        """Whether a file says something new to some words that read it. Where they name keys of a data file, as in `jq .tools.ruff`, only what stands below those counts."""
        (fresh, removed), asks = self.differing(name), _files.manifest(name)
        if not (fresh or removed) or asks and ASKED.search(text):
            return False
        if not (known := self.told_by(name)):
            return bool(fresh) and not asks
        said = PROGRAM.sub(" ", re.sub(rf"[\w./-]*{re.escape(posixpath.basename(name))}", " ", text))
        paths = {keys for path in re.findall(r"[\w-]+(?:\.[\w-]+)*", re.sub(r"""[]["']+""", ".", said)) if (keys := frozenset(path.replace("-", "_").split(".")) & known)}
        if not paths:
            return bool(fresh) and not asks
        return any(keys <= row for keys in paths for row in min((self.stands(name)[key] for key in keys), key=len))

    def _told_by(self, name: str) -> set[str]:
        """The keys of a file with values, as it is and as it was."""
        return {key for file in self.data(name) for key in file.variables.setting} if _file.DATA.search(name) or not _names.program(name) else set()

    def _stands(self, name: str) -> dict[str, list[frozenset[str]]]:
        """Index both sides by key. Removing a key can activate the reader's default."""
        found = defaultdict(list)
        for side in self.differing(name):
            for _, above, own in side:
                for key in above | own:
                    found[key].append(above | own)
        return found

    def _takes(self, name: str) -> dict[str, _Taken]:
        """The files with whose values another one goes on."""
        file, found = self.file(name), dict[str, _Taken]()
        for other, places in self.named(name).items():
            for start, _ in places or [(0, 0)]:
                begins = file.begin(start)
                before = file.text[max(begins, start - _file.NEAR):start]
                inside, line = INSIDE.search(before), file.line(start)
                writes = inside or _file.WRITES.search(before + file.text[start:start + _file.NEAR].partition("\n")[0])
                printed = (writes[1] if inside else writes[0]) or "" if writes else ""
                if (sure := _file.TAKES.search(before) is not None) or printed:
                    found[other] = _Taken(line, None, sure, "" if sure else printed)
                elif _names.program(other):
                    if handed := self.file(other).handed:
                        found.setdefault(other, _Taken(line, handed))
                elif not inside and (_file.SHARES.search(before) or file.line(begins) in file.below("include", "includes", "env_file") if _file.DATA.search(other) else not _file.COPIES.match(file.text, begins)):
                    found.setdefault(other, _Taken(line))
        near = posixpath.join(posixpath.dirname(name), ".env")
        if near in self.touched and (COMPOSE.search(name) or "dotenv" in file.text or SERVICES.search(file.text)):
            found.setdefault(near, _Taken(0))
        return found

    def _below(self, name: str) -> list[str]:
        """The files with commands that go by the values of another one: those that it runs, and those that it takes in."""
        return [other for other in self.named(name) if _names.runs(other) or _names.holds(other) and other in self.takes(name)]

    @functools.cached_property
    def readers(self) -> dict[str, list[str]]:
        """For each file that has something new, and for each that takes one in, those that take it in themselves."""
        found, new, holding = defaultdict(list), {*self.touched, *self.reading}, [*self.near, *self.naming(self.reading)]
        seen = set(new)
        if beside := {posixpath.dirname(name) for name in new if posixpath.basename(name) == ".env"}:  # Which many find without its name.
            holding += [file for places in self.known.values() for parts in places if (file := "/".join(parts)) not in self.near and posixpath.dirname(file) in beside]
        for _ in range(ROUNDS):
            last, new = new, set()
            for name in dict.fromkeys(holding):
                for other in self.takes(name).keys() & last:
                    found[other].append(name)
                    new |= {name} - seen
            seen |= new
            holding = self.naming(new)
        return found

    def _reached(self, *names: str) -> list[str]:
        """Some files, and those with commands to which a value can get from them."""
        found = dict.fromkeys(names)
        waiting = list(found)
        while waiting:
            name = waiting.pop()
            new = [other for other in (*self.readers.get(name, ()), *self.below(name)) if other not in found]
            found |= dict.fromkeys(new)
            waiting += new
        return list(found)

    @functools.cached_property
    def reading(self) -> dict[str, dict[str, list[str]]]:
        """For each file, the variables that it sets by what it reads, each with those of the changed files that this comes from."""
        found = defaultdict[str, dict[str, list[str]]](dict)
        for name in self.near:
            file = self.file(name)
            for variable in dict.fromkeys((*file.variables.setting, *file.loops)):
                if new := list(dict.fromkeys(other for text in file.sources(variable) for other in self.new(text, name))):
                    found[name][variable] = new
        return found

    @functools.cached_property
    def beside(self) -> dict[str, list[str]]:
        """The files that name a changed one with values which is neither a program nor read already, each with those."""
        return {name: others for name in self.near if (others := [
            other for other in self.named(name) if other in self.touched and not (_names.program(other) or _files.manifest(other)) and self.fresh(other)])}

    def _upstream(self, name: str, code: bool = False) -> list[str]:
        """A file, and all that it takes in, also by way of others; `code` keeps to those whose functions it can call."""
        found = [name]
        for one in found:
            found += (other for other, taken in self.takes(one).items() if other not in found and (taken.sure or not code))
        return found

    def _calls(self, name: str) -> list[_Call]:
        """What a file says to those that it runs: the words behind a script or a function, and in YAML the values beside an action or a template."""
        file, found = self.file(name), list[_Call]()
        for other, places in self.named(name).items():
            if other.lower().endswith("justfile"):
                places = [match.span() for match in JUST.finditer(file.text)]
            elif _file.IMAGE.search(other) or _file.MADE.search(other):
                continue
            if file.commands.yaml and (_names.ACTION.search(other) or other in self.takes(name)) and (given := self.file(other).commands.given):
                lines = {at for start, _ in places for at in file.step(file.at(start))}
                found += (_Call(other, key, text, number) for key in given for at in file.variables.setting.get(key, ()) if at in lines for number, text in file.row(key, at))
            elif _names.runs(other) and not _names.ACTION.search(other):
                named = {key for start, _ in places for key in file.keys.get(file.at(start), ())}  # A variable can stand for the script.
                places = places + [match.span() for key in named for match in re.finditer(rf"\$\{{?{re.escape(key)}\b", file.text)]
                said = dict[int, slice]()  # By its end, what stands behind the last place in a command, as in `docker run -v ./setup.sh:/setup.sh image /setup.sh ruff`, or once a whole line in which `xargs` stands before it.
                for _, start in sorted(places):
                    begins, stop = file.begin(start), file.stop(start)
                    if not _file.COPIES.match(file.text, begins):
                        said |= {-begins: slice(begins, stop)} if "xargs" in file.text[begins:start] else {stop: slice(start, stop)}
                        found += (_Call(other, WORDS, text, number) for number, text in file.behind(file.line(start)))
                found += (_Call(other, WORDS, " ".join(file.text[part].replace(JOINED, " ").split()).strip("\"' "), file.line(part.start)) for part in said.values())
        if theirs := {function: other for other in self.upstream(name, code=True)[1:] for function in self.file(other).commands.functions}:
            for number, line in zip(file.variables.numbers, file.variables.lines):
                found += (_Call(theirs[word], f"{WORDS}{word}", " ".join(line.split()), number) for word in theirs.keys() & set(re.findall(r"[\w-]+", line)))
        return found

    def _passes(self, name: str) -> dict[str, set[tuple[str, str]]]:
        """The variables in what a file says to others, each with those and with what it is called there."""
        found = defaultdict(set)
        for call in self.calls(name):
            for used in self.file(name).variables.used(call.text):
                found[used].add((call.other, call.name))
        return found

    def asked(self, call: _Call, name: str) -> Iterator[str]:
        """The files that changed and that a call names or reads, as in `./setup.sh tools.txt` and `./setup.sh $(cat VERSION)`."""
        if read := "\n".join((*map("".join, _file.READS.findall(call.text)), *(token for token in _names.PATH.findall(call.text) if "." in token and not _names.runs(token)))):
            yield from self.new(read, name)

    @functools.cached_property
    def around(self) -> list[str]:
        """The files with something new for others, and those to whose commands it may get."""
        return self.reached(*sorted({*self.reading, *self.beside, *(name for name in self.near if any(any(self.asked(call, name)) for call in self.calls(name))),
                                     *(name for name in self.touched if name in self.readers or self.takes(name) or self.below(name) or self.past.takes(name))}))

    @functools.cached_property
    def needed(self) -> set[str]:
        """The variables by which the commands of these files install, and those by which any of these files sets one of them."""
        files, said, found = [self.file(name) for name in self.around], defaultdict(set), set[str]()
        for name in self.around:
            for used, calls in self.passes(name).items():
                for _, key in calls:
                    said[key].add(used)
        waiting = [name for file in files for name in file.by]
        while waiting:
            if (name := waiting.pop()) not in found and not _beside.GIVEN.fullmatch(name):
                found.add(name)
                waiting += said.get(name, ())
                waiting += (used for file in files if name in file.variables.setting for used in file.uses(name))
        return found

    @functools.cached_property
    def unknown(self) -> set[str]:
        """The needed variables to which none of these files gives a value. What a program prints, its text does not say."""
        files = {other for name in self.around for other in self.upstream(name) if not _registries.PROGRAM.search(other)}
        return {name for name in self.needed if not name.startswith(WORDS) and not any(name in self.file(other).loops or self.file(other).rows(name) for other in files)}

    def _setters(self, name: str) -> dict[str, set[str]]:
        """By variable, those that a file sets by it. What a script calls the words of a call may be any variable that no file sets."""
        file, found = self.file(name), defaultdict(set, {call: set(names) for call, names in self.file(name).commands.parameters.items()})
        for variable in self.needed & file.variables.setting.keys():
            for used in file.uses(variable):
                found[used].add(variable)
        found[WORDS] |= self.unknown & file.by.keys()
        return found

    def _removed_sources(self, name: str) -> Iterator[tuple[str, str, bool, _Origin]]:
        """An unchanged assignment can take effect again when a script stops sourcing an override."""
        for other in sorted(self.past.takes(name).keys() - self.takes(name).keys()):
            for variable in sorted(self.needed):
                if not self.past.keeps(name, other, variable):
                    continue
                previous = frozenset(text for source in self.past.upstream(other) for _, text in self.past.file(source).rows(variable))
                if previous:
                    yield name, variable, True, _Origin(name, name, variable, previous, gone=True, removed_source=other)

    def news(self) -> Iterator[tuple[str, str, bool, _Origin]]:
        """The variables that have something new, each with the file in which it does, and whether that also counts for those that take that file in."""
        for name in self.around:
            file, old, touched = self.file(name), self.old(name), name in self.touched
            known = defaultdict(set)
            if touched:
                # Each caller has its own baseline even when the installer is shared.
                for call in self.past.calls(name):
                    known[call.other, call.name].add(call.text)
                yield from self._removed_sources(name)
            for variable in sorted(self.needed) if touched else ():
                rows, before = file.rows(variable), {text for _, text in old.rows(variable)}
                if fresh := [row for row in rows if row[1] not in before]:
                    yield name, variable, True, _Origin(name, file.place(fresh[0][0]), variable, frozenset(text for _, text in fresh))
                elif before and not rows:
                    yield name, variable, True, _Origin(name, name, variable, frozenset(before), True)
                elif file.last(variable) - old.last(variable):  # Without the last line, one above it counts again.
                    yield name, variable, True, _Origin(name, name, variable)
            for variable, others in self.reading.get(name, {}).items():
                yield from ((name, variable, True, self.origin(other)) for other in others)
            saying = {(call.other, call.name) for call in self.calls(name) if call.text}
            for call in self.calls(name):
                to = call.other, call.name
                if touched and call.text not in known[to] and (call.text or known[to] and to not in saying):  # Where no word follows, somebody may only speak of the script.
                    yield *to, False, _Origin(name, file.place(call.line))
                yield from ((*to, False, self.origin(other)) for other in self.asked(call, name))
            for other in self.beside.get(name, ()):
                printed = self.takes(name).get(other, _Taken(0)).printed
                yield from ((name, variable, True, self.origin(other)) for variable in sorted(self.unknown) if printed or self.alike(other, variable))
                if printed and _file.DATA.search(other) and "output" not in printed.lower():  # In the environment, a program may also give another value to one that has some already.
                    yield from ((name, variable, True, self.origin(other)) for variable in sorted(self.needed - self.unknown) if self.keeps(name, other, variable))
            for other, places in self.named(name).items() if touched else ():  # What it takes in or runs only now goes on with all values.
                if other not in self.past.named(name):
                    place, taken = file.place(file.line(places[0][0])) if places else name, other in self.takes(name)
                    for variable in sorted(self.needed):
                        if values := frozenset(text for one in self.upstream(other if taken else name) for _, text in self.file(one).rows(variable)):
                            if taken:
                                yield name, variable, True, _Origin(other, place, variable, values)
                            elif other in self.below(name) and self.gets(name, other, variable):
                                yield other, variable, False, _Origin(name, place, variable, values)

    def alike(self, name: str, variable: str) -> bool:
        """Whether a changed file has something new for a part of the name of a variable, such as `ruff` or `ruff.version` for `RUFF_VERSION`, that a program may put out under that name."""
        parts = {variable.lower(), *variable.lower().split("_")} - COMMON
        return any(key.lower() in parts for _, above, own in self.fresh(name) for key in ({key for key in own if key.lower() not in COMMON} or above))

    def keeps(self, name: str, other: str, variable: str) -> bool:
        """Whether the value of a variable that a file takes in from another one may count there: not if the first that it says behind that is one of its own."""
        file, taken = self.file(name), self.takes(name)[other]
        return (self.file(other).shares(variable) if taken.names is None else variable in taken.names) and not (file.own(variable) and taken.line < file.variables.numbers[file.words[variable]])

    def gets(self, name: str, other: str, variable: str) -> bool:
        """Whether the value of a variable in one file may be the one in another that it runs or takes in."""
        file = self.file(other)
        if _file.IMAGE.search(other) and "{{" not in file.commands.wrote.get(variable, ""):  # Whoever fills in a template gives that.
            return variable in file.arguments and any(more or variable in names for names, more in (self.file(name).building, self.past.file(name).building))
        return self.file(name).shares(variable) and variable not in file.commands.given and (not file.own(variable) or _file.MADE.search(other) is not None and variable in self.file(name).making)

    def told(self) -> Iterator[tuple[_Origin, str, _beside.Install, int]]:
        """The commands that may go by something new in another file, each with that."""
        for name in self.near:
            for one, line, text in self.file(name).reads():
                yield from ((self.origin(other), name, one, line) for other in self.new(text, name))
            yield from ((self.origin(other), name, one, line) for other, one, line in self.lists(name))
        waiting, seen = deque(self.news()), set()
        while waiting:
            if (node := waiting.popleft()) in seen:
                continue
            seen.add(node)
            name, variable, up, origin = node
            # Compare positions in the original script, before removing the directive shifted the lines.
            start = self.past.takes(name)[origin.removed_source].line if origin.removed_source and name == origin.file else 0
            # A removed source can expose an unchanged local assignment that beside_manifests cannot see.
            if (name != origin.file or origin.removed_source) and variable in self.file(name).by and not self.moved(origin, name):
                for one, line in self.file(name).by[variable]:
                    if start:
                        previous = [at for command, at in self.old(name).by.get(variable, ()) if command.said[0] == one.said[0]]
                        if previous and max(previous) < start:
                            continue
                    yield origin, name, one, line
            for way in self.onward(name, variable, up):
                if start and way[0] != name:
                    calls = [call.line for call in self.past.calls(name) if call.other == way[0]]
                    if calls and max(calls) < start:
                        continue
                waiting.append((*way, origin))

    def _onward(self, name: str, variable: str, up: bool) -> list[tuple[str, str, bool]]:
        """Where the value of a variable goes from a file: to those that this one sets by it, and to other files, each with what it is called there and whether it also counts for those that take that one in."""
        found = [*((name, other, up) for other in sorted(self.setters(name).get(variable, ()))), *((other, key, False) for other, key in sorted(self.passes(name).get(variable, ())))]
        if not variable.startswith(WORDS):
            found += ((other, variable, True) for other in (self.readers.get(name, ()) if up else ()) if self.keeps(other, name, variable))
            found += ((other, variable, False) for other in self.below(name) if self.gets(name, other, variable))
        return found

    def moved(self, origin: _Origin, name: str) -> bool:
        """Whether a file got the same values before from any other one, or still gets from another one what this one no longer says. Where there is a further value, nobody knows which of them counted."""
        flow = self if origin.gone else self.past
        former = origin.removed_source or origin.file
        return bool(origin.values) and origin.values == {text for other in flow.around if name in flow.reached(other) for one in flow.upstream(other)
                                                         if one != former or not origin.gone for _, text in flow.file(one).rows(origin.name)}

    def sure(self, origin: _Origin, name: str, line: int, one: _beside.Install) -> bool:
        """Whether a command surely goes by a new value: it names the variable, one line sets that, and the file of the command takes that one in or is run by it, and has no other value from anywhere."""
        file, changed, taken = self.file(name), self.file(origin.file), self.takes(name).get(origin.file)
        return (bool(origin.name) and (one, line) in file.by.get(origin.name, ()) and (number := changed.plain(origin.name)) > 0 and origin.place == changed.place(number)
                and (taken.sure and taken.line < line if taken else changed.commands.yaml and name in self.below(origin.file))
                and not any(self.file(other).rows(origin.name) for other in self.upstream(name) if other != origin.file))


def _shown(file: _file.File, one: _beside.Install) -> str:
    """A command as it stands in its file, up to where the brackets in it close."""
    begins, ends = one.said.span()
    said, rest = file.text[begins:ends], file.text[ends:ends + _file.NEAR].partition("\n")[0]
    while said.count("(") > said.count(")") and ")" in rest:
        more, _, rest = rest.partition(")")
        said += more + ")"
    wrote = file.commands.wrote
    return _wording.brief(re.sub(r"\$\{(\w+)(\}?)", lambda match: match[0] if match[1] not in wrote else wrote[match[1]] if match[2] else f"${{{wrote[match[1]].strip('$')}", said), 100)


def news(now: _one.Project, before: _one.Project, files: Iterable[str], only: str = "") -> Iterator[str]:
    """What a change gives to the install commands of files that it left alone, where one of both files lies in the project; `only` keeps to one ecosystem."""
    here = now.root.resolve().relative_to(now.rest[0].root).as_posix()
    outside = {file for file in before.rest[0].changed if not (here == "." or file.startswith(f"{here}/"))}
    flow = _Flow(now.rest[0], before.rest[0], (file for file in {*(posixpath.normpath(posixpath.join(here, file)) for file in files), *outside}
                               if not _names.UNREAD.search(file) and not _files.lockfile(file) and not {*_files.FIXTURES, "node_modules"} & set(file.split("/"))))
    said = defaultdict[tuple[str, str], tuple[set[str], dict[str, None]]](lambda: (set(), {}))  # By variable, or by file where none is sure, the changed places and those of the commands.
    commands = dict[str, tuple[_file.File, _beside.Install]]()
    for origin, name, one, line in flow.told():
        if only in ("", one.ecosystem) and (here == "." or f"{here}/" in (origin.file[:len(here) + 1], name[:len(here) + 1])):
            begins, place = (posixpath.relpath(place, here) for place in (origin.place, flow.file(name).place(line)))
            commands.setdefault(place, (flow.file(name), one))
            origins, places = said[(begins, origin.name) if flow.sure(origin, name, line, one) else (origin.file, "")]
            origins.add(begins)
            places[place] = None
    shown = functools.cache(lambda place: _shown(*commands[place]))
    for (_, name), (origins, places) in sorted(said.items(), key=lambda item: not item[0][1]):
        begins, ends = (f"changes {name}, by which", "") if name else ("changed, and", " by what may come from there")
        yield f"{min(origins, key=lambda place: (len(place), place))} {begins} {_wording.some(list(places), 3)} {'installs' if len(places) == 1 else 'install'}{ends} (`{shown(next(iter(places)))}`)"
