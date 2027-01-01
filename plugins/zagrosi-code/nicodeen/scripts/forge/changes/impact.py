"""Which files import what a change touched: an advisory index built from the given source snapshot alone."""
from __future__ import annotations

import ast
import posixpath
import re
import sys
from collections import defaultdict, deque
from collections.abc import Collection, Iterable
from dataclasses import dataclass
from itertools import chain

from ..core import models, recognize_tests
from ..core.wording import some
from ..team import team_state
from . import module_names
from .python_paths import Modules
from .script_paths import TS_SUFFIXES, Scripts


@dataclass(frozen=True)
class Link:
    path: str
    line: int
    name: str
    local: str
    kind: str = "import"
    exports: tuple[str, ...] = ()
    uncertain: bool = False
    module: str = ""  # What the import calls it, unless that leads to no file here but to an installed package.


# How Python loads a module by a text, or by the beginning of one that goes on with a value, or by neither.
_LOADED = re.compile(r"""(?<!def )\b(?:(?:import_module|importorskip|run_module|__import__)\(\s*(?:[fF]?(?P<quote>['"])(?P<module>[\w.]*)(?P<whole>(?P=quote)(?!\s*[+%]))?)?"""
                     r"|(?:run_path|spec_from_file_location|SourceFileLoader)\()")
_LOADERS = ("import_module", "importorskip", "__import__", "run_module", "run_path", "spec_from_file_location", "SourceFileLoader")


class Index:
    """Parse imports once, then follow only the reachable aliases for each symbol. A Python import of an `installed` package leads
    to nothing here."""

    def __init__(self, files: dict[str, str], sessions: list[dict], installed: Collection[str] = ()):
        self.files = files
        self.sessions = sessions
        self.incoming = defaultdict(list)
        self.unresolved = defaultdict(list)
        self.loose = []  # Links that lead to no file here.
        self.beginnings = []  # Links that load whatever a value adds to the beginning of a path, with that beginning.
        self.siblings = defaultdict(list)  # Links that load whatever a value names in a folder, by that folder.
        self.computed = {True: [], False: []}  # Where Python, or else JavaScript, loads what no text there names.
        self.unread = []  # Files whose imports, or settings for imports, could not be read.
        self.members, self.exports = {}, {}
        self.gaps = []
        self.modules = Modules(files, installed)
        self.scripts = Scripts(files, self.unread)
        self.gaps += [f"{path}: cannot resolve project aliases from this configuration." for path in self.unread]
        for path, text in files.items():
            if len(text) > 1_000_000:
                self.gaps.append(f"{path}: source exceeds the static analysis size limit.")
                self.unread.append(path)
            elif path.endswith(".py"):
                self._python(path, text)
            elif path.endswith(TS_SUFFIXES):
                self._typescript(path, text)

    def _link(self, files, link):
        """Keep a link by each file that it may lead to, with whether that is a guess, or among those that lead nowhere."""
        if not files:
            if link.module:
                self.loose.append(link)
            if link.name != "*":
                self.unresolved[(link.path.endswith(".py"), link.name)].append(link)
            return
        for file, guess in files.items():
            self.incoming[file].append((link, guess))

    def _python(self, path, source):
        if (imports := module_names.imports(source)) is None:
            self.gaps.append(f"{path}: invalid or unsupported Python. Inspect its imports manually.")
            self.unread.append(path)
            return
        reached = {}
        for node, top in imports:
            if isinstance(node, ast.ImportFrom):
                self._from(path, node, top)
                continue
            for name in node.names:
                module, local = name.name.replace(".", "/"), name.asname or name.name
                first, inside, rest = module.partition("/")
                standard = first in sys.stdlib_module_names
                if standard and first not in self.modules.names:
                    continue
                files = self.modules.found(path, module)
                if standard and not inside:  # Python takes its own module, unless it runs a file beside the one of the same name.
                    files = dict.fromkeys(files, True)
                if files or not standard:
                    self._link(files, Link(path, name.lineno, "*", local, "namespace", module=module if files else self.modules.outer(module)))
                if posixpath.basename(module) in self.modules.folders:
                    reached[local, module] = name.lineno, 1
                if inside and not name.asname and self.modules.found(path, first) and re.search(
                        rf"(?<![\w.]){first}\s*\.\s*(?!{rest.partition('/')[0]}\b)\w", source):
                    reached[first, first] = name.lineno, 0
        for (local, module), (line, least) in reached.items():  # `import shop` uses shop/orders.py where it says shop.orders.load().
            inner = {tuple(parts[:count]) for member in self._members(path) if member.startswith(local + ".")
                     for parts in [member.removeprefix(local + ".").split(".")] for count in range(least, len(parts))}
            for parts in sorted(inner):
                if files := self.modules.found(path, "/".join((module, *parts))):
                    self._link(files, Link(path, line, "*", ".".join((local, *parts)), "namespace"))
        if any(loader in source for loader in _LOADERS):
            self._loads(path, source)

    def _from(self, path, node, top):
        module = (node.module or "").replace(".", "/")
        first = module.partition("/")[0]
        standard = not node.level and first in sys.stdlib_module_names
        if standard and first not in self.modules.names:
            return
        if node.level:
            module = posixpath.normpath(posixpath.join(posixpath.dirname(path), "../" * (node.level - 1), module))
            module = "" if module == "." else module
        called = posixpath.basename(module)
        file = called in self.modules.stems and called not in self.modules.folders  # What is taken from a file is no module.
        whole = self.modules.exact(module) if node.level else self.modules.found(path, module)
        if standard and module == first:
            whole = dict.fromkeys(whole, True)
        for name in node.names:
            local = name.asname or name.name
            exports = (local,) if top else ()
            submodule = posixpath.join(module, name.name)
            part = self.modules.exact(submodule) if node.level else self.modules.found(path, submodule)
            if standard and not part and not any(re.search(rf"\b{re.escape(name.name)}\b", self.files[held]) for held in whole):
                continue  # Python's own module has it, not the one here of the same name.
            # Where one of the two is here, the other is no import that leads nowhere.
            outer = "" if whole or part else module if node.level else self.modules.outer(module)
            if whole or not part:
                self._link(whole, Link(path, name.lineno, name.name, local, "import", exports, uncertain=name.name == "*", module=module if whole else outer))
            self._link(part, Link(path, name.lineno, "*", local, "namespace", exports, module=submodule if part or outer and not file else ""))

    def _loads(self, path, source):
        """What a Python file loads by a text."""
        for match in _LOADED.finditer(source):
            line = source.count("\n", 0, match.start()) + 1
            called = match["module"] or ""
            named = called.lstrip(".").replace(".", "/")
            dots = len(called) - len(called.lstrip("."))
            folder = posixpath.join(posixpath.dirname(path), "../" * (dots - 1))
            if not named:
                self._any(path, line, folder if dots else None)
                continue
            module = posixpath.normpath(posixpath.join(folder, named)) + "/" * named.endswith("/") if dots else named
            files = self.modules.exact(module) if dots else self.modules.found(path, module)
            link = Link(path, line, "*", "*", "dynamic", uncertain=True, module=module if files else self.modules.outer(module))
            if match["whole"]:
                self._link(files, link)
            else:  # Two slashes stand for the top of the project.
                self.beginnings.append((link, ("//" if dots else "/") + module))

    def _any(self, path, line, folder):
        """Note that a file loads what no text there names: maybe a file of this `folder`, and maybe any other."""
        self.computed[path.endswith(".py")].append(f"{path}:{line}")
        if folder is not None:
            self.siblings[posixpath.normpath(folder).removeprefix(".")].append(Link(path, line, "*", "*", "dynamic", uncertain=True))

    def _typescript(self, path, source):
        aliases = defaultdict(list)
        links, members = [], {}

        def link(module, line, name, local, kind, exports=(), uncertain=False, whole=False):
            module = module.rpartition("!")[2].partition("?")[0]  # The rest is for the bundler.
            files = self.scripts.found(path, module)  # An address is `whole`, so one that leads to no script means another file.
            self._link(files, Link(path, line, name, local, kind, exports, uncertain, module if files else "" if whole else self.scripts.outer(module)))

        def loads(texts):
            """Link to whatever these beginnings of a path lead to."""
            for text in texts or [""]:
                places = self.scripts.below(path, text) if re.search(r"\w", text) else None
                if places is None:
                    self._any(path, line, posixpath.join(posixpath.dirname(path), text) if text else None)
                self.beginnings.extend((Link(path, line, "*", "*", "dynamic", uncertain=True), place) for place in places or ())

        for match, above in module_names.numbered(source, module_names.scan(source)):
            line = 1 + above
            if match["namespace"]:
                members.setdefault(match["namespace"] + "." + match["member"], line)
            elif loaded := match["url"] or match["whole"] and match["dynamic"]:
                link(loaded, line, "*", "*", "dynamic", uncertain=True, whole=bool(match["url"]))
            elif match["load"]:
                if source[match.start() - 1:match.start()] != ".":  # Not a method of that name.
                    loads([match["dynamic"] or ""])
            elif match["listed"]:
                for text in re.findall(module_names.QUOTED, match["listed"]):
                    link(text[1:-1], line, "*", "*", "dynamic", uncertain=True)
            elif match["folder"]:
                loads(module_names.folders(match["folder"], match["globs"] or ""))
            elif match["default"]:
                aliases[match["default"]].append("default")
            elif match["bare"]:
                link(match["bare"], line, "", "", "effect")
            elif match["action"]:
                module = match["module"]
                exporting = match["action"] == "export"
                if not module and not (exporting and "{" in match["items"]):
                    continue
                names = [*module_names.items(match["items"])]
                if module and not names:  # `import {} from './setup'` runs it all the same.
                    link(module, line, "", "", "effect")
                for name, local in names:
                    if not module:
                        aliases[name].append(local)
                    else:
                        links.append((line, module, name, local, exporting))
            elif match[0].startswith(("/**", "///")):
                for found, below in module_names.numbered(match[0], module_names.NOTED.finditer(match[0])):
                    self._link(dict.fromkeys(self.scripts.found(path, found["module"]), True), Link(path, line + below, "*", "*", "dynamic", uncertain=True, module=found["module"]))
            elif match[0].startswith("`"):
                for name, below in module_names.inserted(match[0]):
                    members.setdefault(name, line + below)
        self.exports[path], self.members[path] = aliases, members
        for line, module, name, local, exporting in links:
            namespace = name == "*" and local != "*" and not exporting
            kind = "reexport" if exporting else "namespace" if namespace else "import"
            link(module, line, name, local, kind, (local,) if exporting else tuple(aliases[local]), exporting and name == "*")

    def _members(self, path):
        """The line where a file names each member of what it imported. Few files are asked, so Python ones are read for it here."""
        if path not in self.members:
            self.members[path] = module_names.members(self.files[path])
        return self.members[path]

    def _may_mean(self, link, path):
        """Whether an import that leads to no file here may mean this one."""
        python = path.endswith(".py")
        return link.path.endswith(".py") == python and (self.modules.may_mean(link.module, path) if python
                                                        else self.scripts.may_mean(link.module, path, link.path))

    def _peers(self, path):
        return [{"name": row["name"], "id": row["id"], "stale": row.get("stale", False)}
                for row in self.sessions if team_state.paths_cover(row["paths"], [path])]

    def analyze(self, path: str, symbol: str, *, by_name: bool = True) -> dict:
        """Who uses a name of a module, through re-exports too. An import that leads to no file here counts `by_name` alone, or else
        only when it calls its module by the right name."""
        if path not in self.files or not symbol or not symbol.strip():
            raise ValueError("Supply an existing source path and a nonempty export name.")
        pending = deque([(path, symbol, False)])
        for exported in self.exports.get(path, {}).get(symbol, ()):
            pending.append((path, exported, False))
        seen, callers = set(), {}
        gaps = list(self.gaps)
        while pending:
            source, name, uncertain = pending.popleft()
            if (source, name, uncertain) in seen:
                continue
            seen.add((source, name, uncertain))
            unresolved = [link for link in self.unresolved.get((source.endswith(".py"), name), ())
                          if by_name or link.module and self._may_mean(link, source)]
            incoming = self.incoming.get(source, ())
            for link, ambiguous in chain(incoming, ((link, True) for link in unresolved)):
                if link.path == path or link.name not in (name, "*"):
                    continue
                whole = link.kind == "namespace"
                line = self._members(link.path).get(link.local + "." + name, 0) if whole else link.line
                weak = uncertain or link.uncertain or ambiguous or line < 0
                key = link.path, abs(line), link.local
                if line and (key not in callers or not weak):
                    callers[key] = {"path": link.path, "line": abs(line), "kind": link.kind,
                                    "symbol": link.local if link.local != "*" else name,
                                    "from": source, "confidence": "uncertain" if weak else "static"}
                for alias in link.exports:  # Whoever is handed the whole module may use this name of it or another.
                    pending.append((link.path, name if alias == "*" else alias, weak or whole))
        rows = [callers[key] for key in sorted(callers)]
        for row in rows:
            try:
                row["peers"] = self._peers(row["path"])
            except models.TeamError:
                row["peers"] = []
                gaps.append(f"{row['path']}: cannot compare this path with team reservations.")
        if any(row["confidence"] == "uncertain" for row in rows):
            gaps.append("Check wildcard, dynamic and unresolved imports manually before changing this export.")
        gaps.append("Static imports cannot prove runtime use, reflection, external consumers or test coverage.")
        return {"path": path, "symbol": symbol, "callers": rows, "gaps": gaps,
                "tests": sorted({row["path"] for row in rows if recognize_tests.is_test_path(row["path"])})}

    def importers(self, path: str, offered: Iterable[str]) -> list[dict]:
        """The files that import a module, with the names they take from it, and those that get a name of it, or one `offered`, through
        another module. An import that leads to no file here is uncertain, and counts only when it calls its module by this one's name."""
        loaded = [*self.siblings.get(posixpath.dirname(path), ()), *(link for link, beginning in self.beginnings if beginning in "//" + path)]
        direct = [*self.incoming.get(path, ()), *((link, True) for link in self.loose if self._may_mean(link, path)),
                  *((link, True) for link in loaded if link.path.endswith(".py") == path.endswith(".py"))]
        names, rows = {*offered, *(link.name for link, _ in direct)}, {}
        for link, _ in direct:
            if link.kind == "namespace":
                within = link.local + "."
                names |= {member.removeprefix(within).split(".")[0] for member in self._members(link.path) if member.startswith(within)}
        for name in sorted(names - {"", "*"}):
            for found in self.analyze(path, name, by_name=False)["callers"]:
                row = rows.setdefault(found["path"], {"path": found["path"], "line": found["line"], "uses": [], "confidence": found["confidence"]})
                row["line"] = min(row["line"], found["line"])
                row["uses"] += [name] if name not in row["uses"][-1:] else []  # In order, so no earlier one is the same.
                if found["confidence"] == "static":
                    row["confidence"] = "static"
        for link, unsure in direct:
            row = rows.setdefault(link.path, {"path": link.path, "line": link.line, "uses": [], "confidence": "uncertain"})
            if not unsure:
                row["confidence"] = "static"  # Whatever it takes, it does import this.
        return [rows[name] for name in sorted(rows) if name != path]

    def doubts(self, python: bool) -> list[str]:
        """What may hide a user of a Python file, or else of a JavaScript one, though its imports were read."""
        computed, lost = self.computed[python], dict.fromkeys(
            f"{link.module} ({link.path}:{link.line})" for link in self.loose if not (python or link.path.endswith(".py")))
        return [*([f"These load a module by a name that is computed as they run: {some(computed, 3)}."] if computed else []),
                *([f"These imports lead to no file that was found: {some([*lost], 3)}."] if lost else [])]


def analyze(files: dict[str, str], path: str, symbol: str, sessions: list[dict]) -> dict:
    return Index(files, sessions).analyze(path, symbol)
