"""Find what each file of a project uses: its other files and folders, and packages from outside.

It reads import lines, and names where a language loads by them, as they stand and never runs anything. What it can't
read or can't follow it says in its gaps."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Iterator
import json
import posixpath
from pathlib import PurePosixPath
import re
import sys
from typing import NamedTuple

from ..changes import impact as _impact
from ..core import wording as _wording
from ..security.scanned_code import Code
from ..testing.line_mutants import SCRIPTS

ENVIRONMENT = "environment variables"
JVM = (".java", ".kt", ".kts", ".scala", ".groovy")
MODULE = re.compile(r"(?:/(?:index|mod|__init__))?(?:\.d)?\.[^./]+$")  # What an import leaves out of a file's path.
# Parts of a language itself that open a door to the outside, which a project may want in one place.
TELLING = frozenset({"child_process", "subprocess", "os/exec", "database/sql", "sqlite3", "smtplib", "net/smtp", "std::process", "java.sql"})
NODE = frozenset("assert async_hooks buffer child_process cluster console constants crypto dgram diagnostics_channel dns domain events fs http http2 https inspector module net os path "
                 "perf_hooks process punycode querystring readline repl sqlite stream string_decoder sys test timers tls trace_events tty url util v8 vm wasi worker_threads zlib".split())
READS_ENVIRONMENT = re.compile(r"\bprocess\.env\b|\bimport\.meta\.env\b|\b(?:Deno|Bun)\.env\b|\bos\.(?:environ|getenv)\b|(?<![\w.])(?:environ\b(?=[.\[])|getenv\()|\bos\.(?:Getenv|LookupEnv|Environ)\("
                               r"|\benv::var(?:_os)?\(|(?<![\w:])ENV(?:\[|\.fetch\()|\bSystem\.getenv\(|\bEnvironment\.GetEnvironmentVariable|\$_ENV\b|\$env/(?:static|dynamic)/")
SCRIPT = re.compile(r"(?:\bfrom\s*|\b(?:import|require)\s*\(\s*|\bimport\s*)[\"'](?P<module>[^\"'\n]+)[\"']")
PYTHON = re.compile(r"^[ \t]*(?:from[ \t]+(?P<module>\.*[ \t]*[\w.]*)[ \t]+import[ \t]*(?P<names>\([^)]*\)|(?:[^\n;\\]|\\\r?\n)+)|import[ \t]+(?P<whole>(?:[^\n;\\]|\\\r?\n)+))", re.MULTILINE)
# Django, Celery and their like also load modules by a name in a string, and models by the label of their app.
NAMED = re.compile(r"\b(?:include|\w*(?:get|load|import|resolve)\w*)\(\s*[\"'](?P<module>\w+(?:\.\w+)+)[\"']")
LABELLED = re.compile(r"\b(?:ForeignKey|OneToOneField|ManyToManyField)\(\s*(?:to\s*=\s*)?[\"'](?P<app>\w+)\.\w+[\"']|\bget_model\(\s*[\"'](?P<label>\w+)[\"'.]")
GO = re.compile(r"^import\s+(?:\((?P<many>[^)]*)\)|(?P<one>[^\n(]*))", re.MULTILINE)
RUST = re.compile(r"\buse\s+(?P<tree>[^;]+);|(?<![\w:])(?P<path>(?:\w+::)+(?:\w+|(?=\{)))")
OWN_MODULE = re.compile(r"^\s*(?:pub(?:\([^)]*\))?\s+)?mod\s+(\w+)\s*;", re.MULTILINE)
JAVA = re.compile(r"^[ \t]*import\s+(?:static\s+)?(?P<name>[\w.]+?)(?:\.[*_]|\.\{[^}]*\})?[ \t]*(?:as\s+\w+)?;?[ \t]*$", re.MULTILINE)
SHARP = re.compile(r"^[ \t]*(?:global\s+)?using\s+(?:static\s+)?(?:\w+\s*=\s*)?(?P<name>[\w.]+)\s*;", re.MULTILINE)
PHP = re.compile(r"^[ \t]*use\s+(?:function\s+|const\s+)?\\?(?P<name>\w+(?:\\\w+)*)", re.MULTILINE)
SPACE = re.compile(r"^\s*(?:package|namespace)\s+([\w.\\]+)", re.MULTILINE)
RUBY = re.compile(r"\brequire(?P<near>_relative)?\s*\(?\s*[\"'](?P<module>[^\"'\n]+)[\"']")
CONSTANT = re.compile(r"(?<![\w.@:$])[A-Z]\w*(?:::[A-Z]\w*)*")
AT_RUN_TIME = re.compile(r"\b(?:import_module|__import__|require|import)\(\s*(?=[A-Za-z_$`])(?!`[^`$]*`)")
LONG_NAMES = frozenset({"Illuminate", "Symfony", "Laravel", "League", "Doctrine"})  # Whose parts are packages of their own.


class Use(NamedTuple):
    """Something that a file uses, on the first line that does."""
    file: str
    line: int
    name: str  # A file or folder of the project, or a package.
    outside: bool


Found = Iterator[tuple[int, str | None, bool]]  # Where in the text, what, and whether it is a package.


class Uses:
    """Every use in the code of a project. `code` holds the text of each file by its path, and `manifests` that of
    package.json, go.mod and their like."""

    def __init__(self, code: dict[str, str], manifests: dict[str, str], read: Callable[[str], Code]) -> None:
        self.code, self.manifests, self.read = code, manifests, read
        self.modules: dict[str, str] = {}
        self.ending: dict[str, list[str]] = {}
        for name in code:
            module = MODULE.sub("", name)
            if self.modules.setdefault(module, name) == name:
                self.ending.setdefault(module.rpartition("/")[2], []).append(module)
        self.folders = {parent.as_posix() for name in code for parent in PurePosixPath(name).parents}
        self.declared = self._declared()
        settings = {name: text for name, text in manifests.items() if name.endswith(("package.json", "tsconfig.json", "jsconfig.json"))}
        self.scripts = _impact.Index({re.sub(r"jsconfig\.json$", "tsconfig.json", name): _plain(text) for name, text in settings.items()}, []).scripts
        self.go = sorted(((match[1], posixpath.dirname(name)) for name, text in manifests.items() if name.endswith("go.mod") and (match := re.search(r"^module\s+(\S+)", text, re.MULTILINE))), reverse=True)
        self.crates = {match[1].replace("-", "_"): posixpath.dirname(name) for name, text in manifests.items() if name.endswith("Cargo.toml") and (match := re.search(r"^name\s*=\s*\"([\w-]+)\"", text, re.MULTILINE))}
        self.spaces: dict[str, list[str]] = {}  # The files of each package or namespace.
        self.constants: dict[str, str] = {}
        for name, text in code.items():
            if name.endswith((*JVM, ".cs", ".php")) and (space := SPACE.search(text)):
                self.spaces.setdefault(space[1].replace("\\", "."), []).append(name)
            elif name.endswith(".rb") and (own := re.search(r"(?:^|/)(?:app/\w+(?:/concerns)?|lib)/(.+)\.rb$", name)):
                self.constants.setdefault(own[1].replace("_", ""), name)
        self.found: list[Use] = []
        self.gaps: list[str] = []
        self._collect()

    def _declared(self) -> set[str]:
        """The packages that the project's manifests name."""
        names = set()
        for name, text in self.manifests.items():
            if name.endswith(("package.json", "composer.json")):
                try:
                    held = json.loads(text)
                except ValueError:
                    continue
                names |= {one for field, some in held.items() if isinstance(some, dict) and re.search("ependencies$|^require", field) for one in some} if isinstance(held, dict) else set()
            elif name.endswith("Cargo.toml"):
                part = ""
                for line in text.splitlines():
                    part = line.strip("[ ]") if line.startswith("[") else part
                    if "dependencies" in part and (own := re.match(r"([\w-]+)\s*[.=]", line)):
                        names.add(own[1])
                    elif line.startswith("[") and (own := re.search(r"dependencies\.([\w-]+)$", part)):
                        names.add(own[1])
            elif name.endswith("Gemfile"):
                names.update(re.findall(r"^\s*gem\s+[\"']([\w-]+)", text, re.MULTILINE))
            elif name.endswith((".csproj", "pom.xml", ".gradle", ".gradle.kts")):
                names.update(next(filter(None, found)) for found in re.findall(r"PackageReference\s+Include=\"([\w.]+)|<groupId>\s*([\w.-]+)|[\"']([\w-]+(?:\.[\w-]+)+):[\w.-]+", text))
        return names

    def _collect(self) -> None:
        unread: Counter[str] = Counter()
        loaded = []
        for name in self.code:
            suffix = PurePosixPath(name).suffix.lower()
            reader = READERS.get(suffix)
            if not reader:
                unread[suffix] += suffix in UNREAD
                continue
            code = self.read(name)
            seen = set()
            for at, what, outside in reader(self, name, code):
                if what and what != name and (what, outside) not in seen:
                    seen.add((what, outside))
                    self.found.append(Use(name, code.line(at), what, outside))
            if match := READS_ENVIRONMENT.search(code.text):
                self.found.append(Use(name, code.line(match.start()), ENVIRONMENT, True))
            if match := next((match for match in AT_RUN_TIME.finditer(code.text) if _said(code, match)), None):
                loaded.append(f"{name}:{code.line(match.start())}")
        self.gaps += [f"{_wording.plural(count, f'{suffix} file')}: what they use isn't read" for suffix, count in unread.most_common() if count]
        if loaded:
            self.gaps.append(f"Code loaded by a name that is made at run time: {', '.join(loaded[:3])}{f' and {len(loaded) - 3} more' if len(loaded) > 3 else ''}")

    def exact(self, path: str) -> str | None:
        """The file that an import means by this path, with or without its suffix."""
        path = posixpath.normpath(path)
        return path if path in self.code else self.modules.get(path) or self.modules.get(re.sub(r"\.[cm]?jsx?$", "", path))

    def closest(self, path: str, near: str, root: bool = False) -> str | None:
        """The file whose path ends like this, the one with the most folders in common with `near`. With `root`, what
        stands before that is no package itself, as Python wants it."""
        found = [module for module in self.ending.get(path.rpartition("/")[2], []) if f"/{module}".endswith(f"/{path}")]
        if root:
            found = [module for module in found if module == path or not self.modules.get(module[:-len(path) - 1], "").endswith("/__init__.py")]
        return self.modules[max(found, key=lambda module: (len(posixpath.commonprefix([module, near])), -len(module)))] if found else None


def _said(code: Code, match: re.Match[str]) -> bool:
    """Whether a match in the text begins outside a string."""
    return code.bare[match.start()] == code.text[match.start()]


def _plain(text: str) -> str:
    """JSON without the comments and the last commas that a tsconfig may have."""
    text = re.sub(r"\"(?:\\.|[^\"\\\n])*\"|/\*[\s\S]*?\*/|//[^\n]*", lambda match: match[0] if match[0].startswith('"') else "", text)
    return re.sub(r",(?=\s*[}\]])", "", text)


def _script(uses: Uses, name: str, code: Code) -> Found:
    folder = posixpath.dirname(name)
    for match in SCRIPT.finditer(code.text):
        if not _said(code, match):
            continue
        module = match["module"].partition("?")[0]
        package = "/".join(module.split("/")[:2 if module.startswith("@") else 1])
        found = next(filter(None, map(uses.exact, uses.scripts._bases(folder, module))), None)
        if found or module.startswith("."):
            yield match.start(), found, False
        elif package in uses.scripts.packages and package not in ("", "."):  # Another part of the same repository.
            yield match.start(), uses.scripts.packages[package][0][0] or None, False
        elif package.startswith("$") and package != "$lib":  # SvelteKit's own.
            yield match.start(), None, True
        elif (bare := re.sub(r"^(?:@/|~/|#/?|\$lib/|/)", "", module)) != module or "/" in module and package not in uses.declared:
            found = uses.closest(MODULE.sub("", bare) if bare.endswith((".js", ".ts", ".vue", ".svelte")) else bare, name)
            yield match.start(), found or (None if bare != module else package), not found
        elif package.removeprefix("node:") in NODE:
            yield match.start(), package.removeprefix("node:") if package.removeprefix("node:") in TELLING else None, True
        elif not re.search(r"[:$]", module):
            yield match.start(), package, True


def _python(uses: Uses, name: str, code: Code) -> Found:
    folder = posixpath.dirname(name)

    def place(path: str, near: bool) -> str | None:
        return uses.exact(posixpath.join(folder, path)) if near else uses.closest(path, name, root=True)

    for match in PYTHON.finditer(code.bare):
        dotted, names = match["module"], match["names"]
        if dotted is None:
            wanted = [(module, "") for one in match["whole"].split(",") if (module := one.split()[0] if one.split() else "")]
        else:
            wanted = [("".join(dotted.split()), own) for one in names.strip("() \t\r\n").split(",") if (own := one.split()[0] if one.split() else "")]
        for module, own in wanted:
            up = len(module) - len(module.lstrip("."))
            path = "/".join([*[".."] * (up - 1), *filter(None, module.strip(".").split("."))])
            top = module.partition(".")[0]
            if not up and top in sys.stdlib_module_names:
                yield match.start(), top if top in TELLING else None, True
                continue
            found = own != "*" and own and place(f"{path}/{own}".lstrip("/"), bool(up)) or place(path or ".", bool(up))
            while not found and not up and "/" in path:  # `import shop.cart.add` may name a function's module or a folder.
                path = path.rpartition("/")[0]
                found = place(path, False)
            if not found and not up:  # A script finds the files beside it.
                found = place(path, True) or place(top, True)
            yield match.start(), found or (None if up else top), not found
    for pattern in (NAMED, LABELLED):
        for match in pattern.finditer(code.text):
            if _said(code, match):
                path = match["module"].replace(".", "/") if pattern is NAMED else f"{match['app'] or match['label']}/models"
                yield match.start(), uses.closest(path, name) or pattern is NAMED and uses.closest(path.rpartition("/")[0], name) or None, False


def _go(uses: Uses, name: str, code: Code) -> Found:
    for block in GO.finditer(code.text):
        for quoted in re.finditer(r"\"([^\"\n]+)\"", block[0]):
            path, at = quoted[1], block.start() + quoted.start()
            for module, folder in uses.go:
                if path == module or path.startswith(f"{module}/"):
                    yield at, posixpath.join(folder, path[len(module):].strip("/")) or None, False
                    break
            else:
                parts = [part for part in path.split("/") if not re.fullmatch(r"v\d+", part)]
                yield at, path if path in TELLING else "/".join(parts[:3 if parts[0] in ("github.com", "gitlab.com", "bitbucket.org", "golang.org") else 2]) if "." in parts[0] else None, True


def _spread(tree: str) -> Iterator[str]:
    """Each path of a `use` that names several in braces."""
    head, opened, rest = tree.partition("{")
    if not opened:
        yield re.split(r"\s+as\s+", tree.strip())[0].strip()
        return
    depth = start = 0
    inside = rest[:rest.rfind("}")] + ","
    for at, mark in enumerate(inside):
        depth += {"{": 1, "}": -1}.get(mark, 0)
        if mark == "," and not depth:
            if part := inside[start:at].strip():
                yield from _spread(head.strip() + part)
            start = at + 1


def _rust(uses: Uses, name: str, code: Code) -> Found:
    root = next((folder for parent in PurePosixPath(name).parents if (folder := parent.as_posix()) in {folder or "." for folder in uses.crates.values()}), ".")
    source, own = posixpath.normpath(f"{root}/src"), MODULE.sub("", name)
    own = posixpath.dirname(own) if own in (f"{source}/lib", f"{source}/main") else own
    below, packages = set(OWN_MODULE.findall(code.bare)), {one.replace("-", "_"): one for one in uses.declared}

    def place(base: str, parts: list[str]) -> str | None:
        return next((found for count in range(len(parts), 0, -1) if (found := uses.exact("/".join([base, *parts[:count]])))), None)

    for match in RUST.finditer(code.bare):
        for path in _spread(match["tree"]) if match["tree"] else [match["path"]]:
            parts = [part for part in path.strip(": ").split("::") if part]
            if not parts:
                continue
            if parts[0] in ("crate", "self", "super"):
                base = source if parts[0] == "crate" else own
                while parts and parts[0] in ("crate", "self", "super"):
                    base = posixpath.dirname(base) if parts.pop(0) == "super" else base
                yield match.start(), place(base, parts), False
            elif parts[0] in below:
                yield match.start(), place(own, parts), False
            elif parts[0] in uses.crates:
                base = posixpath.normpath(f"{uses.crates[parts[0]]}/src")
                yield match.start(), place(base, parts[1:]) or uses.exact(f"{base}/lib"), False
            elif "::".join(parts[:2]) in TELLING or parts[0] in packages:
                yield match.start(), packages.get(parts[0]) or "::".join(parts[:2]), True


def _spaced(uses: Uses, name: str, dotted: str) -> str | None:
    """The file of the project that declares a class, or the folder of its package."""
    space, _, own = dotted.rpartition(".")
    if there := [file for file in uses.spaces.get(space, []) if PurePosixPath(file).stem == own]:
        return max(there, key=lambda file: len(posixpath.commonprefix([file, name])))
    while dotted:
        if there := uses.spaces.get(dotted):
            return there[0] if len(there) == 1 else posixpath.commonpath([posixpath.dirname(file) for file in there]) or None
        dotted = dotted.rpartition(".")[0]
    return None


def _jvm(uses: Uses, name: str, code: Code) -> Found:
    for match in JAVA.finditer(code.bare):
        dotted = match["name"]
        if found := _spaced(uses, name, dotted):
            yield match.start(), found, False
        elif re.match(r"(?:java|javax|jakarta|kotlin|scala|groovy)\.", dotted):
            yield match.start(), "java.sql" if dotted.startswith("java.sql.") else None, True
        else:
            group = max((one for one in uses.declared if f"{dotted}.".startswith(f"{one}.")), key=len, default="")
            yield match.start(), group or ".".join(dotted.split(".")[:2]), True


def _sharp(uses: Uses, name: str, code: Code) -> Found:
    for match in SHARP.finditer(code.bare):
        found = _spaced(uses, name, match["name"])
        yield match.start(), found or max((one for one in uses.declared if f"{match['name']}.".startswith(f"{one}.")), key=len, default=None), not found


def _php(uses: Uses, name: str, code: Code) -> Found:
    for match in PHP.finditer(code.bare):
        parts = match["name"].split("\\")
        found = _spaced(uses, name, ".".join(parts)) if parts[0] in {space.partition(".")[0] for space in uses.spaces} else None
        yield match.start(), found or "\\".join(parts[:2 if parts[0] in LONG_NAMES else 1]) if found or len(parts) > 1 else None, not found


def _ruby(uses: Uses, name: str, code: Code) -> Found:
    for match in RUBY.finditer(code.text):
        path, top = match["module"].removesuffix(".rb"), match["module"].partition("/")[0]
        found = uses.exact(posixpath.join(posixpath.dirname(name), path)) if match["near"] else uses.closest(f"lib/{path}", name)
        yield match.start(), found or (top if top in uses.declared else None), not found
    around = MODULE.sub("", next((key for key, file in uses.constants.items() if file == name), "")).split("/")[:-1]
    gems = {"".join(part.capitalize() for part in re.split(r"[-_]", one)).lower(): one for one in uses.declared}
    for match in CONSTANT.finditer(code.bare):  # Rails loads a file when its constant is first named.
        parts = [part.lower() for part in match[0].split("::")]
        paths = ["/".join([*around[:deep], *parts[:count]]) for count in range(len(parts), 0, -1) for deep in range(len(around), -1, -1)]
        found = next((uses.constants[path] for path in paths if path in uses.constants), None)
        yield match.start(), found or gems.get(parts[0]), not found


READERS: dict[str, Callable[[Uses, str, Code], Found]] = {
    **dict.fromkeys(SCRIPTS, _script), ".py": _python, ".go": _go, ".rs": _rust, **dict.fromkeys(JVM, _jvm), ".cs": _sharp, ".php": _php, ".rb": _ruby}
UNREAD = frozenset({".swift", ".dart", ".ex", ".exs", ".erl", ".clj", ".fs", ".lua", ".c", ".cc", ".cpp", ".cxx", ".m", ".mm"})
