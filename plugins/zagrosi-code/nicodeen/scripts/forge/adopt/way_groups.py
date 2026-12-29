"""Name a command that belongs to another with that one in front, as a person types them: `user delete`.

argparse and commander hand a command to the next call, click and Typer hang functions and apps on each other, Go's cobra adds
one command to another, urfave/cli lists them inside each other, and Rake has namespaces. A command whose place none of this
shows keeps its own name alone."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import PurePosixPath
import re

from ..security import go_names as _go_names
from ..security import python_routes as _python_routes
from ..security import route_files as _route_files
from ..security import scanned_code as _scanned_code
from .way import Project, Way, called, first_name, kebab
from . import way_routers as _routers

ARGUED = re.compile(r"\bdef\s+\w+\s*\((?P<takes>[^)]*)\)|(?<![\w.])(?:(?:self\.)?(?P<held>\w+)\s*(?::[^=\n]{1,80})?=\s*)?(?:\w+\.)*(?P<on>\w+)\.add_(?P<what>parser|subparsers)\s*(?P<open>\()")
SCRIPTED = re.compile(r"\b(?:commander|yargs|cac|sade|caporal|gluegun|vorpal)\b")
PROGRAM = re.compile(rf"{SCRIPTED.pattern}|\bnew\s+(?:\w+\.)?Command\b|\bcreateCommand\(")
CALLED_ON = re.compile(r"(?:program|prog|cli|yargs)$", re.IGNORECASE)
COMMANDED = re.compile(r"\.\s*command\s*(?P<open>\()|\b(?:new\s+(?:\w+\.)?Command|createCommand)\s*(?P<new>\()|\.\s*addCommand\s*(?P<add>\()")
HELD = re.compile(r"(?:(?:\b(?:const|let|var)\s+|(?<![\w$.]))(?P<name>[\w$]+)\s*(?::[^=\n]{1,80})?=|\bexport\s+default|\bmodule\.exports\s*=)\s*(?:await\s+)?$")

CLICK = re.compile(r"\b(?:click|typer|flask|asyncclick|cloup)\b", re.IGNORECASE)
GROUPED = re.compile(r"^[ \t]*@(?:\w+\.)*group\b", re.MULTILINE)
APP = re.compile(r"^[ \t]*(?P<own>\w+)\s*(?::[^=\n]{1,80})?=\s*(?:\w+\.)*(?P<maker>Typer|AppGroup)(?P<open>\()", re.MULTILINE)
ADDS = re.compile(r"(?<![\w.])(?P<on>(?:\w+\.)*\w+)\.(?:add_typer|add_command)(?P<open>\()")

LAZY = re.compile(r"\bcls\s*=\s*[\w.]*Lazy|\blazy_\w+\s*=")

GO_COMMAND = re.compile(r"(?<![\w.])(?:(?P<held>\w+(?:\.\w+)*)\s*(?::?=|\*?(?:cobra|cli)\.Command\s*=)\s*)?(?:&?\b(?:cobra\.Command|cli\.(?:Command|App))|(?P<list>\[\]\*?cli\.Command))\s*(?P<open>\{)")
GO_ADDS = re.compile(r"(?<![\w.])(?P<on>\w+(?:\.\w+)*)\.AddCommand(?P<open>\()")
GO_FUNCTION = re.compile(r"^func\s+(?:\([^)\n]*\)\s*)?(?P<name>\w+)\s*\(", re.MULTILINE)
GO_NAME = re.compile(r"\s*(?:(?P<package>\w+)\.)?(?P<name>\w+)")

RAKE = re.compile(r"(?:^|(?<=[{;]))[ \t]*(?P<what>namespace|(?:multi)?task)\b[ \t]*\(?[ \t]*(?::?[\"'](?P<text>[^\"'\n]+)[\"']|:(?P<sign>\w+)|(?P<pair>\w+):(?!:)|(?P<held>\w[\w.]*)(?=[ \t]*(?:do\b|=>|,|\)|\{|$)))", re.MULTILINE)


def argued(project: Project) -> Iterator[Way]:
    """The commands of Python's argparse."""
    for name, text in project.sources.code.items():
        if not name.endswith(".py") or ".add_parser(" not in text:
            continue
        code = project.sources.read(name)
        above: dict[str, str] = {}  # The command that a name holds, or those below it.
        for match in ARGUED.finditer(code.bare):
            if match["takes"] is not None:  # What a function is given is none of what the names stood for before.
                for given in re.findall(r"\w+", match["takes"]):
                    above.pop(given, None)
                continue
            own = above.get(match["on"], "")
            if match["what"] == "parser":
                said = first_name(code, match.start("open"))
                own = f"{own} {said}".strip() if said else ""
                if said:
                    yield Way("command", f"command {own}", name, code.line(match.start("open")), code.block(match.start("on")))
            if match["held"]:
                above[match["held"]] = own


def scripted(project: Project) -> Iterator[Way]:
    """The commands of commander and of the libraries like it."""
    ways: list[tuple[str, Way]] = []
    held: dict[tuple[str, str], int] = {}  # Which of these a name in a file stands for.
    above: dict[int, int] = {}  # The command that each belongs to.
    added: list[tuple[str, str, int | None, str]] = []
    roots: set[int] = set()  # The program itself, which a person types in front of everything.
    for name, text in project.sources.code.items():
        if PurePosixPath(name).suffix.lower() not in _route_files.JS or not COMMANDED.search(text) or not (SCRIPTED.search(text) or SCRIPTED.search(project.packages)):
            continue
        code = project.sources.read(name)
        nested = "commander" in (SCRIPTED.findall(text) or SCRIPTED.findall(project.packages))  # With the others, a chain goes on beside the command.
        opened: dict[int, int] = {}
        around: list[tuple[int, int]] = []
        for match in COMMANDED.finditer(code.bare):
            opening = next(match.start(group) for group in ("open", "new", "add") if match[group])
            on, start, chain = code.before(opening) if not match["new"] else ("", match.start(), [])
            last = next((opened[one] for one in chain if one in opened), None) if nested else None
            last = held.get((name, on)) if last is None else last
            if match["add"]:
                for first, end in code.parts(opening):
                    added.append((name, on, last, code.text[first:end]))
                continue
            if not (said := first_name(code, opening)) or said.startswith("$") and not (PROGRAM.search(text) or CALLED_ON.match(on)):  # A menu's `props.command(item)`.
                continue
            while around and around[-1][0] < opening:
                around.pop()
            number = opened[opening] = len(ways)
            ways.append((said, Way("command", "", name, code.line(opening), code.block(match.start()))))
            if (parent := last if last is not None else around[-1][1] if around else None) is not None:
                above[number] = parent
            around.append((code.end(opening), number))
            if nested and (given := HELD.search(code.bare, max(0, start - 200), start)):
                held[name, given["name"] or "default"] = number
                if match["new"] and given["name"] and re.search(rf"\b{re.escape(given['name'])}\.parse(?:Async)?\(", code.bare):
                    roots.add(number)
    for file, on, parent, text in added:
        child = re.match(r"(?:new\s+)?([\w$]+)", text)
        number = held.get(project.origin(file, child[1])) if child else None
        parent = held.get(project.origin(file, on)) if parent is None else parent
        if number is not None and parent is not None and number != parent:
            above.setdefault(number, parent)
    alone = {parent for parent in above.values() if parent in roots and ".action(" not in ways[parent][1].text}  # What it does stands in its commands.
    yield from (way for number, way in enumerate(_named(ways, {number: parent for number, parent in above.items() if parent not in roots})) if number not in alone)


def _named(ways: list[tuple[str, Way]], above: dict[int, int]) -> Iterator[Way]:
    """These commands, each with those it belongs to in front."""
    for number, (own, way) in enumerate(ways):
        words, seen, one = [own], {number}, number
        while (one := above.get(one, -1)) not in seen and one >= 0:
            seen.add(one)
            words.insert(0, ways[one][0])
        yield way._replace(name=f"command {' '.join(words)}")


class Clicked:
    """The groups of click and the apps of Typer, by the file and the name that hold them."""

    def __init__(self, project: Project) -> None:
        self.project = project
        self.held: dict[tuple[str, str], tuple[tuple[str, str] | None, str]] = {}  # What each belongs to, and what it is called there.
        self.names: dict[tuple[str, str], str] = {}
        self.lost: list[str] = []  # Where a group is added that only the running program knows.
        adds = []
        for name, text in project.sources.code.items():
            if not name.endswith(".py") or not (CLICK.search(text)) or not (GROUPED.search(text) or APP.search(text) or ADDS.search(text)):
                continue
            code = project.sources.read(name)
            for match, written in ((mark, written) for marks, written in _python_routes.decorated(code) for mark in marks if mark["verb"] == "group"):
                self.lost += [f"{name}:{code.line(written.start('name'))}"] if LAZY.search(code.bare, match.start(), written.start()) else []
                on = match["on"].rstrip(".").rpartition(".")[2]
                own = self.names[name, written["name"]] = match["open"] and first_name(code, match.start("open")) or kebab(written["name"])
                if on and not CLICK.fullmatch(on):
                    self.held[name, written["name"]] = (project.origin(name, on), own)
            for match in APP.finditer(code.bare):
                said = self.names[name, match["own"]] = first_name(code, match.start("open"))
                if said and match["maker"] == "AppGroup":
                    self.held[name, match["own"]] = (None, said)
            adds += [(name, code, match) for match in ADDS.finditer(code.bare)]
        for name, code, match in adds:
            if not (spans := code.parts(match.start("open"))) or not (child := self._key(name, code.text[slice(*spans[0])])):
                continue
            if _routers.given(code, child[1], spans[0][0])[0] in ("bound", "taken", "unclear"):  # `for one in groups: cli.add_command(one)`
                self.lost.append(f"{name}:{code.line(match.start())}")
            own = first_name(code, match.start("open"), 1) or self.names.get(child, "")
            self.held.setdefault(child, (self._key(name, match["on"]), own))

    def _key(self, file: str, word: str) -> tuple[str, str] | None:
        """Where the group or app is made that a file calls `users.app`."""
        if not re.fullmatch(r"(?:\w+\.)*\w+", word):
            return None
        first, _, rest = word.partition(".")
        modules = self.project.sources.modules
        module, own = modules.imports(file).get(first, ("", ""))
        if rest and module and (other := modules.file(f"{module}/{own}".rstrip("/"), file)):
            return self.project.origin(other, rest.rpartition(".")[2])
        return self.project.origin(file, first)

    def front(self, key: tuple[str, str] | None, seen: tuple[tuple[str, str], ...] = ()) -> str:
        """What a person types in front of a command that is hung on this."""
        parent, own = self.held.get(key, (None, "")) if key and key not in seen else (None, "")
        return f"{self.front(parent, (*seen, key))} {own}".strip() if own or parent else ""

    def name(self, file: str, on: str, function: str, own: str) -> str:
        """A command's whole name: with the group whose decorator makes it, or with the one that it is added to elsewhere."""
        if not on or CLICK.fullmatch(on):
            parent, said = self.held.get((file, function), (None, own))
            return f"{self.front(parent)} {said or own}".strip()
        return f"{self.front(self.project.origin(file, on))} {own}".strip()


class _Compiled:
    """The commands of Go's cobra and urfave/cli, by the variable or function that holds each."""

    def __init__(self) -> None:
        self.ways: list[tuple[str, Way]] = []
        self.held: dict[tuple[str, str], int] = {}  # By the folder, which is a package, and the name of a variable or function in it.
        self.above: dict[int, int] = {}
        self.run: set[int] = set()  # The program itself, which a person types in front of everything.
        self.links: list[tuple[_GoFile, str, int | None, int, int, int]] = []

    def read(self, file: _GoFile) -> None:
        code, within = file.code, []

        def take(opening: int, start: int, on: str) -> None:
            entries, function = code.entries(opening), file.function(start)
            use = entries.get("Use") or entries.get("Name")
            if not (said := called(code, *use) if use else ""):
                return
            number = len(self.ways)
            self.ways.append((said, Way("command", "", file.name, code.line(opening), code.block(start))))
            within.append((opening, code.end(opening), number))
            if function:
                self.held.setdefault((file.folder, function), number)
            if on:
                self.held[file.folder, f"{function}.{on}".lstrip(".")] = number
            if "cli.App" in code.bare[start:opening] or on and re.search(rf"\b{re.escape(on)}\.(?:Execute\w*|Run)\(", code.bare) or re.match(r"\s*\)\s*\.Run\(", code.bare[code.end(opening) + 1:]):
                self.run.add(number)

        def around(at: int) -> int | None:
            return next((number for start, end, number in reversed(within) if start < at < end), None)

        for match in GO_COMMAND.finditer(code.bare):
            opening, on = match.start("open"), match["held"] or ""
            if not match["list"]:
                take(opening, match.start(), on)
                continue
            parent = around(opening)
            for start, end in code.parts(opening):
                if code.bare[start] == "{":
                    take(start, start, "")
                self.links.append((file, on.rpartition(".")[0], parent, match.start(), start, end))
        for match in GO_ADDS.finditer(code.bare):
            self.links += [(file, match["on"], None, match.start(), start, end) for start, end in code.parts(match.start("open"))]
        self.held |= {(file.name, str(start)): number for start, _, number in within}

    def meant(self, file: _GoFile, function: str, text: str, further: bool = True) -> int | None:
        """The command that a variable, or a call that makes one, stands for."""
        word = GO_NAME.match(text)
        if not word:
            return None
        if word["package"] in file.packages:
            path = f"/{file.packages[word['package']]}/"
            return next((number for (place, own), number in self.held.items() if own == word["name"] and path.endswith(f"/{place}/")), None)
        found = self.held.get((file.folder, f"{function}.{word['name']}"), self.held.get((file.folder, word["name"])))
        given = re.search(rf"\b{word['name']}\s*:?=\s*([\w.]+\()", file.code.bare) if found is None and further else None
        return self.meant(file, function, given[1], False) if given else found

    def named(self) -> Iterator[Way]:
        for file, on, parent, at, start, end in self.links:
            function = file.function(at)
            opening = file.code.bare.find("{", start, end)
            number = self.held.get((file.name, str(opening))) if opening >= 0 else self.meant(file, function, file.code.bare[start:end])
            parent = self.meant(file, function, on) if parent is None and on else parent
            if number is not None and number != parent:
                self.above.setdefault(number, -1 if parent is None else parent)
        tops = {parent for parent in self.above.values() if parent not in self.above}
        roots = tops if len(tops - {-1}) < 2 else tops & self.run or tops
        yield from _named(self.ways, {number: parent for number, parent in self.above.items() if parent not in roots})


class _GoFile:
    """A file of Go: its functions and what it calls the packages that it imports."""

    def __init__(self, name: str, code: _scanned_code.Code) -> None:
        self.name, self.code, self.folder = name, code, PurePosixPath(name).parent.as_posix()
        self.packages = _go_names.go_packages(code.text)
        self._functions = [(match["name"], match.start(), code.end(code.bare.find("{", code.end(match.end() - 1)))) for match in GO_FUNCTION.finditer(code.bare)]

    def function(self, at: int) -> str:
        """The name of the function in which this place lies."""
        return next((own for own, start, end in self._functions if start <= at < end), "")


def compiled(project: Project) -> Iterator[Way]:
    """The commands of Go's cobra and urfave/cli."""
    commands = _Compiled()
    for name, text in project.sources.code.items():
        if name.endswith(".go") and (GO_COMMAND.search(text) or ".AddCommand(" in text):
            commands.read(_GoFile(name, project.sources.read(name)))
    yield from commands.named()


def raked(project: Project) -> Iterator[Way]:
    """Rake's tasks, each behind the namespaces that hold it: `users:purge`."""
    for name in project.names:
        if not name.endswith((".rake", "Rakefile")):
            continue
        code, around, seen = _scanned_code.Code(project.sources.text(name), ".rb"), [], set()
        text = code.text
        for match in RAKE.finditer(text):
            line = re.compile(r"[ \t]*").match(text, text.rfind("\n", 0, match.start("what")) + 1)[0]
            indent, own = len(line.expandtabs()), match["text"] or match["sign"] or match["pair"] or f"${{{match['held']}}}"
            while around and (around[-1][1] < match.start("what") if around[-1][1] else around[-1][0] >= indent):
                around.pop()
            if match["what"] == "namespace":
                brace = re.compile(r"[ \t)]*(\{)").match(code.bare, match.end())
                around.append((indent, brace and code.end(brace.start(1)), own))  # `namespace(:db) { … }` ends with its bracket, any other with its indent.
            elif (called := ":".join([*(one for *_, one in around), own])) not in seen:
                seen.add(called)
                after = re.compile(rf"^(?![ \t]{{{len(line) + 1}}}|[ \t]*$)", re.MULTILINE).search(text, text.find("\n", match.end()) + 1 or len(text))
                yield Way("command", f"command {called}", name, code.line(match.start("what")), text[match.start("what"):after.start() if after else len(text)])
