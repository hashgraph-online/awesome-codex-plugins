"""Follow a request of somebody who is not signed in through what a route of FastAPI depends on.

A name such as `get_current_user` promises a check. Where its scheme is told to raise no error, only what it does with a sign-in that is not there says whether it keeps that promise."""

from __future__ import annotations

import ast
import functools
import re
import warnings
from collections.abc import Iterator, Mapping
from dataclasses import replace

from .caller_checks import CHECK, CHECK_TEXT, MAYBE, Door, Followed
from .project_code import Sources
from .python_requests import ANY, ASKS, EMPTY, GUEST, NOBODY, PERHAPS, REFUSAL, SOME, Found, Run, constant
from .python_syntax import DEPENDS, FUNCTIONS, keyword, last, needed, parameters, written
from .scanned_code import short_code

SCHEMES = frozenset({"HTTPBearer", "HTTPBasic", "HTTPDigest", "APIKeyQuery", "APIKeyHeader", "APIKeyCookie", "OAuth2", "OAuth2PasswordBearer", "OAuth2AuthorizationCodeBearer", "OpenIdConnect"})
HELPS = re.compile(r"(?i)db\b|database|session|setting|config|service|repo|store|manager|dao|crud|use_?case|limit|telemetry|client|cache|logg|form|param|pagin|query|strategy|engine")  # What a dependency is called that asks nobody,
ANYBODY = re.compile(r"(?i)optional|maybe|anonymous|guest|or_?none|or_?null")  # and one that takes everybody.
# What becomes something else once it was made: `bearer.auto_error = True`, `app.dependency_overrides[get_current_user] = real`.
CHANGED = re.compile(r"(?:\b(\w+)\.auto_error|\bdependency_overrides\[\s*(?:\w+\.)*(\w+)\s*\])\s*=(?!=)|\bsetattr\(\s*(?:\w+\.)*(\w+)\s*,\s*[\"']auto_error\b")
NEEDS = re.compile(r"\b(?:Request|HTTPConnection|WebSocket|Header|Cookie|Depends|Security|request|headers|cookies)\b")


def _depending(node: ast.AST | None) -> Iterator[ast.Call]:
    """The calls `Depends(…)` and `Security(…)` in this code."""
    return (one for one in ast.walk(node) if isinstance(one, ast.Call) and last(one.func) in DEPENDS) if node else iter(())


def _statements(tree: ast.Module) -> Iterator[ast.AST]:
    """Everything in a file but its expressions, which are most of it."""
    left: list[ast.AST] = [tree]
    for node in left:
        yield node
        left += (one for field in ("body", "handlers", "orelse", "finalbody", "cases") if isinstance(held := getattr(node, field, None), list) for one in held)


def _method(node: ast.ClassDef, name: str) -> ast.stmt | None:
    return next((one for one in node.body if isinstance(one, FUNCTIONS) and one.name == name), None)


def _given_back(what: ast.stmt | None, call: ast.Call) -> tuple[ast.stmt | None, dict[str, str]]:
    """The function that a call of the project's own gives FastAPI, `Depends(allow("admin"))`, with what is known of the values around it."""
    if isinstance(what, ast.ClassDef):
        return _method(what, "__call__"), {}
    if not isinstance(what, FUNCTIONS) or not isinstance(what.body[-1], ast.Return):
        return None, {}
    given = dict(zip((one.arg for one, _ in parameters(what)), call.args))
    known = {one.arg: constant(given.get(one.arg) or keyword(call, one.arg) or default) for one, default in parameters(what)}
    return next((one for one in what.body if isinstance(one, FUNCTIONS) and one.name == last(what.body[-1].value)), None), known


class Strangers:
    """The functions of a project, as somebody who is not signed in meets them."""

    def __init__(self, sources: Sources) -> None:
        self.sources = sources
        self.needed = any(name.endswith(".py") and re.search(r"\b(?:Depends|Security)\(", text) for name, text in sources.code.items())
        self._written: dict[str, dict[int, ast.stmt]] = {}
        self._types: dict[str, dict[str, ast.expr]] = {}  # What the names at the top of a file stand for.
        self._known: dict[tuple[object, ...], Found] = {}
        self.unread: list[str] = []  # The files that no parser of this Python can read.

    @functools.cached_property
    def changed(self) -> frozenset[str]:
        """What the project's code changes later, by the last part of its name."""
        texts = (text for name, text in self.sources.code.items() if name.endswith(".py") and ("auto_error" in text or "dependency_overrides" in text))
        return frozenset(name for text in texts for match in CHANGED.finditer(text) for name in match.groups() if name)

    def written(self, file: str) -> dict[int, ast.stmt]:
        """The functions, classes, names and calls that a file writes, by the line on which they begin. None where it is no Python that can be read."""
        if file not in self._written:
            found, types = self._written.setdefault(file, {}), self._types.setdefault(file, {})
            try:
                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    tree = ast.parse(self.sources.own(file))  # With its comments, since a class may hold nothing else than what it is for.
            except (SyntaxError, ValueError, RecursionError, MemoryError):
                self.unread.append(file)
                return found
            for node in _statements(tree):
                if isinstance(node, (*FUNCTIONS, ast.ClassDef, ast.Assign, ast.AnnAssign, ast.Expr)):
                    found.setdefault(node.lineno, node)
            for node in tree.body:  # `Viewer = …`, `Viewer: TypeAlias = …`, `type Viewer = …`
                if isinstance(node, (ast.Assign, ast.AnnAssign)) and node.value or type(node).__name__ == "TypeAlias":
                    types[last(node.targets[0] if isinstance(node, ast.Assign) else node.target if isinstance(node, ast.AnnAssign) else node.name)] = node.value
        return self._written[file]

    def at(self, file: str, line: int, column: int) -> int:
        """Where in the text of a file this is, whose parser counts the bytes of a line."""
        code = self.sources.read(file)
        start = code.start(line)
        return start + len(code.text[start:start + column].encode()[:column].decode(errors="ignore"))

    def span(self, file: str, node: ast.expr | ast.arg) -> tuple[int, int]:
        return self.at(file, node.lineno, node.col_offset), self.at(file, node.end_lineno, node.end_col_offset)

    @functools.cache
    def find(self, file: str, node: ast.AST) -> tuple[ast.stmt | None, str]:
        """What a name, `auth.get_user`, stands for in this project, with its file."""
        word = written(node) if isinstance(node, (ast.Name, ast.Attribute)) else ""
        place = self.sources.place(word, file, self.span(file, node)[0]) if re.fullmatch(r"\w+(?:\.\w+)*", word) else None
        return (self.written(place[0]).get(self.sources.line(*place)), place[0]) if place and place[0].endswith(".py") else (None, file)

    def kinds(self, file: str, node: ast.expr | None, steps: int = 5) -> frozenset[str]:
        """The names of an error that is raised, its own and those of the classes behind it."""
        node = node.func if isinstance(node, ast.Call) else node
        what, near = self.find(file, node) if node else (None, file)
        if isinstance(what, (ast.Assign, ast.AnnAssign)) and steps:  # `raise credentials_exception`
            return self.kinds(near, what.value, steps - 1)
        bases = what.bases if isinstance(what, ast.ClassDef) and steps else []
        return frozenset({last(node)}.union(*(self.kinds(near, base, steps - 1) for base in bases))) if last(node)[:1].isupper() else REFUSAL

    def alias(self, file: str, node: ast.AST) -> tuple[ast.expr | None, str]:
        """What a type of the project's own stands for, `Viewer = Annotated[User, Depends(get_current_user)]`, with its file."""
        modules, words = self.sources.modules, written(node).split(".")
        while words:
            self.written(file)
            if len(words) == 1 and words[0] in self._types[file]:
                return self._types[file][words[0]], file
            module, own = modules.imports(file).get(words[0]) or ("", "")
            inner = modules.file(f"{module}/{own}", file) if own else None  # `from shop import deps`
            there, words = inner or module and modules.file(module, file), words[1:] if inner or not own else [own, *words[1:]]
            if not there or there == file:
                break
            file = there
        return None, file

    def way(self, file: str, one: ast.arg, default: ast.expr | None) -> tuple[str, str, ast.Call | None]:
        """Where a parameter comes from: a file, the type that is named in it, and the call there, `Depends(…)` or `Header(…)`, that says so."""
        file, kind, call, said = self._way(file, one, default)
        if call and last(call.func) in DEPENDS and not needed(call) and said:  # `user: CurrentUser = Depends()`
            call = ast.copy_location(ast.Call(call.func, [said], []), call)
        return file, kind, call

    def _way(self, file: str, one: ast.arg, default: ast.expr | None) -> tuple[str, str, ast.Call | None, ast.expr | None]:
        said = one.annotation
        if isinstance(said, (ast.Name, ast.Attribute)) and not default and isinstance((there := self.alias(file, said))[0], ast.Subscript):
            said, file = there
        if isinstance(said, ast.Subscript) and last(said.value) == "Annotated" and isinstance(said.slice, ast.Tuple):
            call = next((part for part in said.slice.elts[1:] if isinstance(part, ast.Call)), None)
            return file, last(said.slice.elts[0]), call, said.slice.elts[0]
        if isinstance(default, (ast.Name, ast.Attribute)):  # `user=CurrentUser`, where `CurrentUser = Depends(get_current_user)`
            what, near = self.find(file, default)
            if isinstance(what, (ast.Assign, ast.AnnAssign)) and isinstance(what.value, ast.Call) and last(what.value.func) in DEPENDS:
                return near, last(said), what.value, None
        return file, last(said), default if isinstance(default, ast.Call) else None, said

    def dependency(self, file: str, node: ast.AST | None, steps: int) -> Found:
        """What becomes of such a request in what `Depends(…)` is given. Where the code in reach cannot say it, a name does that sounds like a check, `current_active_user`."""
        found, name = self._depended(file, node, steps), last(node.func if isinstance(node, ast.Call) else node)
        if found.ends == "passes" and name in self.changed:  # Its own code does not say any more what it does.
            found = found._replace(ends="unsure")
        if ANYBODY.search(name):
            return found._replace(who=min(found.who, 1)) if found.ends == "asks" else found
        told = found.ends == "asks" and found.who or found.ends == "unsure" and not (found.setting or found.reads)
        made = isinstance(node, ast.Name) and name[:1].isupper()  # `policy: AuthenticationPolicy = Depends()` makes one and asks nobody.
        return found._replace(ends="asks", who=2) if told and not made and CHECK.search(f"Depends({name})") and not HELPS.search(name) else found

    def _depended(self, file: str, node: ast.AST | None, steps: int) -> Found:
        what, near = self.find(file, node.func if isinstance(node, ast.Call) else node) if node else (None, file)
        if isinstance(node, ast.Call):
            name, error = last(node.func), keyword(node, "auto_error")
            if name in SCHEMES and not isinstance(what, ast.ClassDef):
                if error is None or constant(error) == SOME:
                    return Found("stops", who=2)
                return Found("passes" if constant(error) == EMPTY else "unsure", NOBODY, f"{name}(auto_error={written(error)})")
            if constant(keyword(node, "optional")) == SOME and ASKS.search(name):  # fastapi-users
                return Found("passes", NOBODY, f"{name}(optional=True)")
            what, given = _given_back(what, node)
            found = self._followed(near, what, steps, given)
            return found._replace(ends="unsure", setting=f"{name}(auto_error=False)") if found.ends in ("asks", "unsure") and constant(error) == EMPTY else found  # The project's own scheme.
        if not what and MAYBE.search(last(node)):  # `get_optional_user` of a package
            return Found("passes", NOBODY)
        if isinstance(what, (ast.Assign, ast.AnnAssign)) and steps:
            return self.dependency(near, what.value, steps - 1)
        if isinstance(what, ast.ClassDef):  # FastAPI makes one, `Depends(Paging)`.
            what = _method(what, "__init__") or (None if NEEDS.search(self._text(near, what)) else what)
            return Found("passes") if isinstance(what, ast.ClassDef) else self._followed(near, what, steps)
        return self._followed(near, what, steps)

    def _text(self, file: str, node: ast.stmt) -> str:
        return self.sources.read(file).block(self.at(file, node.lineno, node.col_offset))

    def _followed(self, file: str, node: ast.stmt | None, steps: int, around: Mapping[str, str] | None = None) -> Found:
        """What becomes of it in a function that FastAPI calls. What it gives is somebody only where the function is about that."""
        if not isinstance(node, FUNCTIONS):
            return Found()
        text = self._text(file, node)
        about = CHECK.search(text)
        if not NEEDS.search(text) and not about and not any(self.way(file, one, default)[2] for one, default in parameters(node)):
            return Found("passes")  # `get_db`
        found = self.function(file, node, None, steps, around)
        return found if found.value not in (SOME, ANY) else found._replace(value=ANY if not about else GUEST if found.value == SOME else PERHAPS)

    def function(self, file: str, node: ast.FunctionDef | ast.AsyncFunctionDef, given: Mapping[str, str] | None, steps: int, around: Mapping[str, str] | None = None) -> Found:
        """What becomes of it in a function, which FastAPI calls, or another function with what is `given`. It may stand in a function that has these values `around` it."""
        key = file, node.lineno, steps, None if given is None else tuple(sorted(given.items())), tuple(sorted((around or {}).items()))
        if key not in self._known:
            self._known[key] = Run(self, file, steps - 1).through(node, given, around) if steps else Found()
        return self._known[key]

    def listed(self, file: str, node: ast.AST | None) -> Iterator[tuple[str, list[ast.Call], ast.expr | ast.keyword]]:
        """The dependencies that a decorator or a router is given, with their file and with what stands for them there: `dependencies=SIGNED_IN` names a list."""
        for one in ast.walk(node) if node else ():
            if not isinstance(one, ast.keyword) or one.arg != "dependencies":
                continue
            names = [part for part in (one.value.elts if isinstance(one.value, (ast.List, ast.Tuple)) else [one.value]) if isinstance(part, (ast.Name, ast.Attribute))]
            held = [(near, call) for what, near in (self.find(file, name) for name in names) if isinstance(what, (ast.Assign, ast.AnnAssign)) for call in _depending(what.value)]
            for near in dict.fromkeys(near for near, _ in held):
                yield near, [call for there, call in held if there == near], one
        for call in _depending(node):
            yield file, [call], call

    def strictest(self, file: str, calls: list[ast.Call]) -> Found:
        """What becomes of it in the one of these dependencies that asks most."""
        return min((self.dependency(file, needed(call), 5) for call in calls), key=lambda found: ("stops", "asks", "unsure", "passes").index(found.ends))

    def in_front(self, file: str, at: int, text: str) -> str:
        """What a router is given at this place, without the dependencies that let everyone through."""
        for near, calls, shown in self.listed(file, self.written(file).get(self.sources.line(file, at))):
            if self.strictest(near, calls).ends == "passes":
                text = text.replace(self.sources.read(file).text[slice(*self.span(file, shown))], "")
        return text

    def _places(self, file: str, begins: int, *parts: ast.expr | ast.arg | ast.keyword) -> list[tuple[int, int]]:
        """Where these stand in a text that begins at this place in a file."""
        return [(start - begins, end - begins) for start, end in (self.span(file, part) for part in parts)]

    def asked(self, door: Door, own: str, begins: int, at: int, made: int, hung: int) -> Door:
        """The same door with what became of such a request that was followed through it."""
        node = self.written(own).get(self.sources.line(own, at))
        if not isinstance(node, FUNCTIONS):
            return door
        whole, behind = f"{door.text}\n{door.front}", len(door.text) + 1
        router, call = (self.written(door.file).get(self.sources.line(door.file, place)) if place >= 0 else None for place in (made, hung))
        rows = [(file, [call], self._places(own, begins, one, *([default] if default else [])), []) for one, default in parameters(node)
                for file, _, call in [self.way(own, one, default)] if call and last(call.func) in DEPENDS]
        rows += [(file, calls, self._places(own, begins, shown), []) for mark in node.decorator_list for file, calls, shown in self.listed(own, mark)]
        rows += [(file, calls, self._places(door.file, hung, shown), []) for file, calls, shown in self.listed(door.file, call)]
        rows += [(file, calls, [], [self.sources.read(door.file).text[slice(*self.span(door.file, shown))]]) for file, calls, shown in self.listed(door.file, router)]
        opened: list[tuple[int, int]] = []
        doubtful: list[tuple[int, int]] = []
        names: list[str] = []
        turns, unread = "", False  # What turns such a request away, whatever it is called, and whether another one may do so that is not in this project.
        for file, calls, spans, pieces in rows:
            spans += [(start, start + len(piece)) for piece in pieces if piece and (start := whole.find(piece, behind)) >= 0]
            if not any(whole[slice(*span)].strip() for span in spans):  # Only a condition puts it there.
                continue
            found = self.strictest(file, calls)
            if found.ends == "stops" or found.ends == "asks" and found.who or found.ends == "unsure" and not (found.setting or found.reads):
                word = written(needed(calls[0]) or calls[0])
                turns, unread = turns or (word if found.who > (not door.check and found.ends == "asks") else ""), unread or found.ends == "unsure" and not HELPS.search(word)
                continue
            named = [target.func if isinstance(target, ast.Call) else target for target in map(needed, calls)]
            pieces = [self.sources.definition(written(target), file, self.span(file, target)[0]).text for target in named if isinstance(target, (ast.Name, ast.Attribute))]
            spans += [(start, start + len(piece)) for piece in pieces if piece and (start := whole.find(piece, behind)) >= 0]
            if not any(CHECK.search(whole, *span) or CHECK_TEXT.search(whole, *span) for span in spans):
                continue
            (opened if found.ends == "passes" else doubtful).extend(spans)
            word = written(needed(calls[0]) or calls[0])
            names.append(word if not found.setting or word.partition("(")[0].rpartition(".")[2] == found.setting.partition("(")[0] else f"{word} with {found.setting}")
        if not names:
            return replace(door, followed=Followed(asks=short_code(turns))) if turns and not door.check else door
        told = Followed(tuple(opened), tuple(doubtful), short_code(names[0], 90))
        less = replace(door, followed=told)
        run = Run(self, own, 5, door.name)
        found = run.through(node, None)
        silent = less.optional or not less.check  # Its words say nothing: does it turn a stranger away with another one, `user = find_user(token)`?
        if silent and (found.ends == "stops" and found.who or turns):
            return replace(door, followed=told._replace(optional="", asks=short_code(turns or run.at)))
        if not door.check:  # Its name says already that nobody has to sign in, `get_optional_user`.
            return door
        does = self.at(own, node.body[0].lineno, node.body[0].col_offset) - begins, len(door.text)
        if found.ends == "passes" and not (silent and unread):  # What it says itself stops nobody either, `if not user:` behind a dependency that makes up a guest.
            return replace(door, followed=told._replace(open=(*opened, does)))
        if silent:
            return replace(door, followed=told._replace(doubtful=(*opened, *doubtful)))
        return replace(door, followed=told._replace(doubtful=(*doubtful, does))) if found.ends == "unsure" and not turns else less


strangers_of = functools.lru_cache(maxsize=2)(Strangers)


def asked(sources: Sources, door: Door, own: str, begins: int, at: int, made: int, hung: int = -1) -> Door:
    """A door that may have a sign-in which is optional, once that was followed. The file of its `own` function says where that begins and from where on the text of the door
    is its text, and the file of the door where its router is `made` and where a call has `hung` it there, if one did."""
    strangers = strangers_of(sources)
    return strangers.asked(door, own, begins, at, made, hung) if strangers.needed else door
