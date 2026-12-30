"""What a project uses of a package: the names it imports, the commands it calls, the settings it keeps. Release notes are read against that.

The files are searched as text and never run. What is asked of an object that the package made is not found, and the report says so.
"""

from __future__ import annotations

import ast
import json
import os
import posixpath
import re
from collections import defaultdict
from collections.abc import Iterable, Iterator, Sequence
from pathlib import Path
from typing import Any

from ..changes import module_names as _module_names
from ..changes import provenance as _provenance
from ..core import storage as _storage
from ..core import wording as _wording
from ..plan import evidence as _evidence
from ..testing import line_mutants as _line_mutants
from . import installed_copies as _copies
from . import package_files as _files
from . import package_locks as _locks
from . import package_rows as _rows

LARGEST = 1024 * 1024
SCRIPTS = (".js", ".jsx", ".mjs", ".cjs", ".ts", ".tsx", ".mts", ".cts", ".vue", ".svelte", ".astro", ".mdx")
STYLES = (".css", ".scss", ".sass", ".less", ".pcss", ".postcss")
LOOK_BACK, LOOK_ON = 2_000, 500  # Characters before a module's name, which is where the names that are taken from it stand, and those after a `then(`.
MODULES, NAMES, FILES, LINES = 30, 40, 6, 12
CALLED = re.compile(r"(?:\b(?:const|let|var)\s+(?P<taken>\{[^{}]*\}|[\w$]+)\s*=\s*(?:await\s+)?)?\b(?P<call>require|import|mock|doMock|requireActual|importActual|resolve)\s*\($")
THEN = re.compile(r"\s*\)\s*\.\s*then\s*\(\s*(?:async\s+)?\(?\s*(\{[^{}]*\}|[\w$]+)")
COMMAND_FILES = re.compile(rf"{_files.RUNS}|(?:^|/)(?:noxfile\.py|\.pre-commit-config\.yaml|lefthook\.ya?ml|\.gitlab-ci\.yml)$|^\.github/(?:workflows|actions)/.+\.ya?ml$")
SETTINGS = re.compile(r"(?:^|/)(?:[^/]*config[^/]*|\.[^/]+rc(?:\.[a-z]+)?)$")
PYTHON_SETTINGS = re.compile(r"(?:^|/)[^/]*(?:settings|config)[^/]*(?:/.*)?\.py$")  # Where frameworks are told by name what to load.
OBJECTS = "calls on what the package made are not listed, such as `client.query()` on a client of it: search for those that the notes name"
# Where the name to import is another one than the package's, and no virtual environment says so.
OTHER_NAMES = {
    "attrs": ("attr", "attrs"), "beautifulsoup4": ("bs4",), "discord-py": ("discord",), "django-cors-headers": ("corsheaders",), "django-debug-toolbar": ("debug_toolbar",),
    "django-environ": ("environ",), "django-filter": ("django_filters",), "djangorestframework": ("rest_framework",), "faiss-cpu": ("faiss",), "gitpython": ("git",), "grpcio": ("grpc",),
    "mysql-connector-python": ("mysql.connector",), "mysqlclient": ("MySQLdb",), "opencv-python": ("cv2",), "opencv-python-headless": ("cv2",), "pillow": ("PIL",),
    "protobuf": ("google.protobuf",), "psycopg2-binary": ("psycopg2",), "pycryptodome": ("Crypto",), "pyjwt": ("jwt",), "pymupdf": ("fitz", "pymupdf"), "pyopenssl": ("OpenSSL",),
    "pyserial": ("serial",), "python-dateutil": ("dateutil",), "python-dotenv": ("dotenv",), "python-jose": ("jose",), "python-magic": ("magic",),
    "python-multipart": ("multipart", "python_multipart"), "python-slugify": ("slugify",), "pyyaml": ("yaml",), "ruamel-yaml": ("ruamel.yaml",), "scikit-image": ("skimage",),
    "scikit-learn": ("sklearn",), "setuptools": ("setuptools", "pkg_resources"), "websocket-client": ("websocket",)}


def python_modules(name: str, copies: Iterable[tuple[str, Path]] = ()) -> tuple[str, ...]:
    """The names that a Python package is imported by: those that its installed copies have, else the likely ones."""
    for _, place in copies:
        try:
            files = [line.partition(",")[0] for line in _storage.read_no_follow(str(place / "RECORD"), 8 * LARGEST).decode("utf-8", "replace").splitlines()]
        except (OSError, ValueError):
            continue
        folders = {posixpath.dirname(file) for file in files if posixpath.basename(file) in ("__init__.py", "__init__.pyi")}
        tops = {folder.replace("/", ".") for folder in folders if not any(folder.startswith(f"{other}/") for other in folders)}
        tops |= {file.partition(".")[0] for file in files if "/" not in file and file.endswith((".py", ".so", ".pyd"))}
        if found := tuple(sorted(top for top in tops if top and top not in ("test", "tests", "docs", "examples"))):
            return found
    if name.startswith("google-cloud-"):
        return (f"google.cloud.{name[13:].replace('-', '_')}",)
    return OTHER_NAMES.get(name, (name.replace("-", "_"),))


def _members(code: str, local: str) -> Iterator[str]:
    """What is taken from a name that stands for the whole module: `forwardRef` in `React.forwardRef`."""
    if re.fullmatch(r"[\w$]+", local):
        yield from re.findall(rf"(?<![\w$.]){re.escape(local)}\s*\??\.\s*([A-Za-z_$][\w$]*)", code)


def _braces(taken: str) -> list[tuple[str, str]]:
    """The names in `{ one, two: three }`."""
    return [(part.partition(":")[0].strip(), "") for part in taken.strip("{} \n").split(",") if part.strip()]


def _script(code: str, name: str) -> Iterator[tuple[str, str]]:
    """Each module of a package that a script names, with each name taken from it; an empty one where it is only loaded or mentioned."""
    for match in re.finditer(rf"""(["'`])({re.escape(name)}(?:/[^"'`\s]*)?)\1""", code):
        module, before = match[2], code[max(0, match.start() - LOOK_BACK):match.start()].rstrip()
        pairs: list[tuple[str, str]] = []
        if re.search(r"\bfrom$", before):
            words = list(re.finditer(r"\b(?:import|export)\b", before))
            spec = before[words[-1].end():-4].strip() if words else ""
            pairs = list(_module_names.items(re.sub(r"^type\b\s*", "", spec))) if spec else []
        elif call := CALLED.search(before):
            taken = call["taken"] or ""
            if taken:
                pairs = _braces(taken) if taken.startswith("{") else [("*", taken)]
            elif then := THEN.match(code, match.end()):
                pairs = _braces(then[1]) if then[1].startswith("{") else [(part, "") for part in _members(code[then.end():then.end() + LOOK_ON], then[1])]
            elif found := re.match(r"\s*\)\s*\.\s*(\w+)", code[match.end():match.end() + LOOK_ON]):
                pairs = [(found[1], "")]
        elif not re.search(r"\bimport$", before):
            continue  # A mention, which settings are searched for.
        names = {part for taken, local in pairs for part in ([taken] if taken not in ("*", "default") else [*_members(code, local), *(["default"] if taken == "default" else [])])}
        for part in names or {""}:
            yield module, part


def _style(code: str, name: str) -> Iterator[tuple[str, str]]:
    """Each module of a package that a stylesheet takes in."""
    for match in re.finditer(rf"""@(?:import|use|forward|plugin|reference|config|source)\s+(?:url\(\s*)?["']~?({re.escape(name)}(?:/[^"'\s]*)?)["']""", code):
        yield match[1], ""


def _python(text: str, tops: tuple[str, ...], settings: bool) -> Iterator[tuple[str, str]]:
    """The same for a Python file, with the dotted names that stand in its strings, as in Django's settings; SyntaxError where it is none."""
    def ours(module: str) -> bool:
        return any(module == top or module.startswith(f"{top}.") for top in tops)

    tree, bound = ast.parse(text.removeprefix("\ufeff")), {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                if ours(alias.name):
                    bound[alias.asname or alias.name] = alias.name
                    yield alias.name, ""
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            for alias in node.names:
                if ours(node.module) or ours(f"{node.module}.{alias.name}"):
                    yield node.module, alias.name
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and ours(node.value) and re.fullmatch(r"\w+(?:\.\w+)*", node.value):
            module, _, name = node.value.rpartition(".")
            if ours(module):
                yield module, name
            elif module or settings:
                yield node.value, ""
    for node in ast.walk(tree) if bound else ():
        if isinstance(node, ast.Attribute) and (module := bound.get(ast.unparse(node.value) if isinstance(node.value, (ast.Name, ast.Attribute)) else "")):
            yield module, node.attr


class _Found:
    """What the files say, gathered by module."""

    def __init__(self) -> None:
        self.names: dict[str, dict[str, set[str]]] = defaultdict(lambda: defaultdict(set))
        self.files: dict[str, set[str]] = defaultdict(set)
        self.commands: list[str] = []
        self.settings: list[str] = []
        self.gaps: list[str] = []

    def take(self, file: str, pairs: Iterable[tuple[str, str]]) -> None:
        for module, name in pairs:
            self.files[module].add(file)
            if name:
                self.names[module][name].add(file)

    def report(self) -> dict[str, Any]:
        modules = sorted(self.files, key=lambda module: (-len(self.files[module]), module))
        rows = []
        for module in modules[:MODULES]:
            counted = sorted(((name, len(files)) for name, files in self.names[module].items()), key=lambda pair: (-pair[1], pair[0]))
            row = {"module": module, "files": len(self.files[module]), "names": dict(counted[:NAMES]), "more_names": max(0, len(counted) - NAMES),
                   "for_example": sorted(self.files[module])[:FILES]}
            rows.append({key: value for key, value in row.items() if value})
        found = {"files": len(set().union(*self.files.values())), "modules": rows, "more_modules": max(0, len(modules) - MODULES), "commands": self.commands[:LINES],
                 "more_commands": max(0, len(self.commands) - LINES), "settings": sorted(set(self.settings))[:LINES], "gaps": self.gaps}
        return {key: value for key, value in found.items() if value or key == "files"}


def _searched(root: Path, gaps: list[str]) -> list[Path]:
    """The files to look through; beside a folder that is closed to this user, only those that Git tracks."""
    try:
        return _evidence.evidence_files(root)
    except OSError as exc:
        closed = str(exc)
    try:
        listed = _provenance.git_bytes(root, "ls-files", "-z", check=False)
    except ValueError:  # Without Git.
        listed = None
    gaps.append(f"{closed}, so {'nothing' if listed is None else 'only what Git tracks'} was searched")
    tracked = [Path(os.fsdecode(name)) for name in (listed or b"").split(b"\0") if name]
    return [path for path in tracked if not _evidence.evidence_path_ignored(path) and _files.there(root / path)]


def uses(root: Path, asked: Sequence[tuple[Sequence[_rows.Wanted], Iterable[str]]]) -> dict[str, Any]:
    """Every use of some packages of one ecosystem in the files of a project. Each comes with what the manifests ask for and with the commands that it brings."""
    ecosystem, found, unread = asked[0][0][0].ecosystem, _Found(), 0
    modules: list[str] = []
    guessed: list[str] = []  # Names to import that no virtual environment told.
    words, titles, names = set(), set(), {rows[0].name for rows, _ in asked}
    installed = _copies.of_python(root, [row.file for rows, _ in asked for row in rows]) if ecosystem == "pypi" else {}
    for rows, commands in asked:
        name, scope = rows[0].name, rows[0].name.rpartition("/")[0]
        mine = [row.alias or name for row in rows] if ecosystem == "npm" else python_modules(name, installed.get(name, []))
        guessed += mine if ecosystem == "pypi" and name not in installed else []
        modules += [module for module in dict.fromkeys(mine) if module not in modules]
        # `node` is no command of `@types/node`: what a package in a scope can be called by, only its list of commands says.
        called_by = {name, *commands} if ecosystem == "npm" else {name, *(module for module in mine if "." not in module)}
        words |= called_by
        titles |= {scope.removeprefix("@"), *commands} if scope else called_by
    called = re.compile(rf"(?:^|[\s;&|(\"'`=/])(?:{'|'.join(map(re.escape, sorted(words)))})(?=$|[\s;&|)\"'`])")
    own = re.compile(rf"(?:^|/)\.?(?:{'|'.join(map(re.escape, sorted(titles)))})(?:rc(?:\.\w+)?|\.config\.\w+|\.(?:toml|ini|json|ya?ml|jsonc))$"
                     + (r"|(?:^|/)tsconfig[^/]*\.json$" if "typescript" in names else ""))
    table = re.compile(rf"(?m)^\[+tool\.[\"']?({'|'.join(re.escape(name.rpartition('/')[2]) for name in sorted(names))})[\"'.\]]")
    for path in _searched(root, found.gaps):
        file, base = path.as_posix(), path.name
        code = file.endswith((*SCRIPTS, *STYLES)) if ecosystem == "npm" else base.endswith(".py")
        plain = base == "package.json" or COMMAND_FILES.search(file) or SETTINGS.search(file) or base == "pyproject.toml"
        if own.search(file) and base != "package.json":
            found.settings.append(file)
        if not code and not plain or _locks.usual(file):
            continue
        try:
            text = _storage.read_no_follow(str(root / path), LARGEST).decode("utf-8")
        except (OSError, ValueError):
            unread += 1
            continue
        if not any(word in text for word in {*modules, *words}):
            continue
        if code:
            try:
                if ecosystem == "npm":
                    bare, read = _line_mutants.code(text, posixpath.splitext(file)[1], strings=True), _style if file.endswith(STYLES) else _script
                    found.take(file, (pair for module in modules for pair in read(bare, module)))
                else:
                    found.take(file, _python(text, tuple(modules), bool(PYTHON_SETTINGS.search(file))))
            except (SyntaxError, ValueError, RecursionError):
                unread += 1
        if base == "package.json":
            found.commands += _run_scripts(file, text, called)
        elif COMMAND_FILES.search(file):
            found.commands += [f"{file}:{number}: {line.strip()[:160]}" for number, line in enumerate(text.splitlines(), 1)
                               if called.search(line) and not re.match(r"\s*(?:#|-?\s*name:)", line)]
        elif SETTINGS.search(file) and any(re.search(rf"""["']{re.escape(module)}(?:/[^"']*)?["']""", text) for module in modules):
            found.settings.append(file)
        elif base == "pyproject.toml":
            found.settings += [f"{file} [tool.{name}]" for name in dict.fromkeys(table.findall(text))]
    if found.files:
        found.gaps.append(OBJECTS)
    if unread:
        found.gaps.append(f"{_wording.plural(unread, 'file')} could not be read")
    if not found.files and guessed:
        found.gaps.append(f"no import of {' or '.join(guessed)} was found; the name to import may be another one than the package's")
    return found.report()


def _run_scripts(file: str, text: str, called: re.Pattern[str]) -> list[str]:
    """The scripts of a package.json that call the package."""
    try:
        data = json.loads(text)
    except ValueError:
        return []
    scripts = data.get("scripts") if isinstance(data, dict) else None
    return [f'{file}: "{key}": "{line[:160]}"' for key, line in scripts.items() if isinstance(line, str) and called.search(line)] if isinstance(scripts, dict) else []
