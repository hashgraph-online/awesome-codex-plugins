"""What one way into a program is, and the sources of the program that every finder reads."""

from __future__ import annotations

from collections import defaultdict
import fnmatch
import functools
import json
from pathlib import Path, PurePosixPath
import re
import tomllib
from typing import Any, NamedTuple

from ..core import wording as _wording
from ..project import rule_globs as _rule_globs
from ..security import constants as _constants
from ..security import held_members as _held_members
from ..security import project_code as _project_code
from ..security import scanned_code as _scanned_code
from ..security import security_doors as _doors
from ..testing import line_mutants as _line_mutants

ASIDE = re.compile(r"(?:^|/)(?:docs?|examples?|samples?|demos?|sandbox|fixtures?|benchmarks?|playgrounds?|[\w-]+-snippets?|\.storybook)/|^snippets?/", re.IGNORECASE)
MANIFESTS = re.compile(r"(?:^|/)(?:package\.json|pyproject\.toml|setup\.(?:py|cfg)|requirements[\w.-]*\.txt|Pipfile|go\.mod|Cargo\.toml|Gemfile|composer\.json|pom\.xml|build\.gradle(?:\.kts)?|[\w.-]+\.csproj|mix\.exs)$")


VENDORED = re.compile(r"(?:^|/)(?:third_party|node_modules)/|^vendor/|/vendor/[\w-]+\.[\w.-]+/")  # Other people's code. A shop may have a folder `vendor` of its own.


class Way(NamedTuple):
    """One way in: its kind, what the project calls it, where it stands, the code behind it as far as it was found, where that is when it stands elsewhere,
    what a route names besides its address, `requireUser, addItem`, and whether that address may lack its beginning."""
    kind: str
    name: str
    file: str
    line: int
    text: str = ""
    behind: str = ""
    leads: str = ""
    unsure: bool = False

    @property
    def label(self) -> str:
        """Its name without the file that tells it from others of that name."""
        return self.name.removesuffix(f" in {self.file}")

    @property
    def own(self) -> str:
        """What follows the kind or the method: an address, or a name of the project's own, without the number of a second one."""
        return re.sub(r" \(\d+\)$", "", self.label.partition(" ")[2])

    def as_dict(self) -> dict[str, Any]:
        return {"kind": self.kind, "name": self.name, "file": self.file, "line": self.line, **({"behind": self.behind} if self.behind else {}), **({"unsure": True} if self.unsure else {})}


def reach(token: str, way: Way) -> tuple[bool, int] | None:
    """How closely part of a boundary covers a way in, or None where it does not. A glob is for the way's name when it holds
    a space, for its address when it begins with a slash, and otherwise for its file or the one with its code, which says less."""
    token = token.strip().strip("`")
    if " " in token:  # `page /[slug]` is no glob, and `command db` covers `command db reset`.
        return (True, len(token)) if token == way.label or fnmatch.fnmatchcase(way.label, token) or way.kind == "command" and way.label.startswith(f"{token} ") else None
    if token.startswith("/"):
        wanted, own = token.strip("/"), way.own.strip("/")
        covers = own == wanted.removesuffix("**").rstrip("/") or wanted and _rule_globs.glob_match(wanted, own)
        return (True, len(token)) if way.own.startswith("/") and covers else None
    return (False, len(token)) if any(_rule_globs.glob_match(token.rstrip("/"), file) for file in (way.file, way.behind.partition(":")[0]) if file) else None


def owns(token: str, way: Way) -> bool:
    return reach(token, way) is not None


def shares(way: Way) -> bool:
    """Whether the other methods of its address belong to the area that has it. One that takes whatever is left, `/*`, says nothing."""
    return way.own == "/" or way.own.startswith("/") and bool(way.own.strip("/*"))


def called(code: _scanned_code.Code, start: int, end: int) -> str:
    """The name that this part of a call gives, up to its first blank: a text, the one that the file gives a constant, or `${…}` where the program
    puts it together. Of commander's `install|i` it is the first. "" for what is no name, such as `*` or `$0`."""
    held = code.text[start:end].strip()
    if re.match(r"(?:async|function|func|lambda)\b|\{", held) or "=>" in code.bare[start:end]:
        return ""  # What it does or takes, as in `editor.command(({ tr }) => …)`.
    if re.fullmatch(r"[a-zA-Z]{0,2}([\"'`])_*\1", code.bare[start:end].strip()):
        word = re.match(r"\s*((?:\$?\{[^{}]*\}|[^\s{}|])*)", re.sub(r"^[a-zA-Z]{0,2}(\"{3}|'{3}|[\"'`])([\s\S]*)\1$", r"\2", held))[1]
        return word if "{" in word or re.match(r"[^<\[$*-]*\w", word) else ""
    return by_constant(code, held, start).partition(" ")[0] if re.fullmatch(r"[\w$.:]+", held) else f"${{{' '.join(held.split())[:60]}}}" if held else ""


def by_constant(code: _scanned_code.Code, held: str, at: int) -> str:
    """The text that a file proves this name to have at this place, or `${NAME}`."""
    text = _held_members.text_of(code, held, at)
    return f"${{{held}}}" if text is None else text


def name_part(code: _scanned_code.Code, opening: int, skip: int = 0, keys: tuple[str, ...] = ("name",)) -> tuple[int, int] | None:
    """Where a call names what it makes: behind Python's `name=`, or else first, unless that is another such word."""
    spans = code.parts(opening)[skip:]
    words = [re.compile(r"(\w+)\s*=(?![=>])\s*").match(code.bare, *span) for span in spans]
    if word := next((word for word in words if word and word[1] in keys), None):
        return word.end(), spans[words.index(word)][1]
    return spans[0] if spans and not words[0] else None


def first_name(code: _scanned_code.Code, opening: int, skip: int = 0) -> str:
    """The name that a call, a list or an object of yargs gives."""
    if not (place := name_part(code, opening, skip)):
        return ""
    start, end = place
    if code.bare[start] == "{":
        start, end = code.entries(start).get("command", (start, start))
    return first_name(code, start) if code.bare[start:end][:1] == "[" else called(code, start, end)


def kebab(name: str) -> str:
    return re.sub(r"(?<=[a-z\d])(?=[A-Z])", "-", name).replace("_", "-").lower()


some = functools.partial(_wording.some, most=3)  # The places that a gap names.
HOLDS = re.compile(r"\$\{([\w$.:]+)\}")
CLASSED = (".java", ".kt", ".scala", ".cs", ".php", ".rb", ".swift", ".dart", ".groovy")
HOLDER = re.compile(r"\b(?:class|object|enum|interface|struct|record|module|trait)\s+([A-Z]\w*)")


class Project:
    """The sources with what every finder asks of them: the manifests, and any file's text without its comments."""

    def __init__(self, root: Path) -> None:
        self.sources = _project_code.Sources(root)
        self.names = [name for name in self.sources.names if not VENDORED.search(name)]
        self.told = {name: self.sources.text(name) for name in self.names if MANIFESTS.search(name)}
        self.manifests = {name: text for name, text in self.told.items() if not ASIDE.search(name)}
        self.packages = "\n".join(self.manifests.values())
        self.doors = _doors.doors(self.sources)
        self.gaps: list[str] = []  # What a finder could not read.
        self.own: set[str] = set()  # The folders called `docs`, `samples` and so on which the program has for itself.

    def aside(self, place: str) -> re.Match[str] | None:
        """The folder of a file that only shows the product, as those in `docs` and `examples` do."""
        found = ASIDE.search(place)
        return None if found and any(place.startswith(folder) for folder in self.own) else found

    def text(self, name: str) -> str:
        if name in self.sources.code:
            return self.sources.read(name).text
        return _line_mutants.code(self.sources.text(name), PurePosixPath(name).suffix.lower(), strings=True)

    def known(self, path: str, file: str, at: int) -> str:
        """An address that a file gives at some place, with the texts of the names in it, such as `API` and `settings.api`, that the code proves."""
        told = HOLDS.sub(lambda match: match[0] if (text := self._text(match[1], file, at)) is None else text, path)
        return re.sub(r"^/{2,}" if told == path else r"(?<!:)/{2,}", "/", told)

    def named(self, way: Way) -> Way:
        """This way in with the texts that other files give the names in its own: `queue ${QUEUES.MAILS}`."""
        if way.kind in ("route", "page") or not HOLDS.search(way.name):
            return way
        at, end = self.sources.read(way.file).start(way.line), " " if way.kind == "command" else "\n"  # `add <file>` also says what the command takes.
        return way._replace(name=HOLDS.sub(lambda match: (self._text(match[1], way.file, at) or "").partition(end)[0] or match[0], way.name))

    def _text(self, name: str, file: str, at: int) -> str | None:
        """The text of a name in this file, or in the one that it is taken from."""
        code, (head, *rest) = self.sources.read(file), re.split(r"\.|::", name)
        text = _held_members.text_of(code, name, at)
        if text is not None or _constants.bound(code, head) or rest and _constants.changed(code, re.escape(".".join((head, *rest[:-1]))), rest[-1]):
            return text
        module, own = self.sources.modules.imports(file).get(head, ("", "")) if not file.endswith(".go") else ("", "")
        if file.endswith(".go"):  # The files of a package share their names.
            packed = head in self.sources.go.imports(file)
            folder = self.sources.go.package(head, file) if packed else PurePosixPath(file).parent.as_posix()
            places = [(other, rest if packed else [head, *rest]) for other in self.sources.go.folders.get(folder or "", ()) if other != file]
        elif module:
            other, given = self.origin(file, head) if own else (self.sources.modules.file(module, file), "")
            inside = self.sources.modules.file(f"{module}/{own}", file) if own not in ("", "default") else None  # `from app import config`
            places = [(inside, rest), (other, rest if given in ("", "default") else [given, *rest])]
        else:
            places = [(other, [head, *rest]) for other in self._classes.get(head, ()) if rest]
        found = {text for other, names in places if other and other != file and names and (text := _held_members.handed_out(self.sources.read(other), ".".join(names))) is not None
                 and not self.sources.scripts.set_elsewhere(other, names[-1])}
        return found.pop() if len(found) == 1 else None

    @functools.cached_property
    def _classes(self) -> dict[str, list[str]]:
        """The files that hold a class or another holder of constants, by its name, in the languages whose imports are not followed."""
        found = defaultdict(list)
        for name, text in self.sources.code.items():
            if name.endswith(CLASSED):
                for own in {match[1] for match in HOLDER.finditer(text)}:
                    found[own].append(name)
        return {own: names for own, names in found.items() if len(names) == 1}

    def above(self, name: str) -> str:
        """What the package.json files in a file's folder and above it hold, or all manifests where none stands there."""
        folders = {parent.as_posix() for parent in PurePosixPath(name).parents}
        held = [text for manifest, text in self.told.items() if manifest.endswith("package.json") and PurePosixPath(manifest).parent.as_posix() in folders]
        return "\n".join(held) or self.packages

    def origin(self, file: str, name: str) -> tuple[str, str]:
        """The file in which a name that this one uses is given its value, and what it is called there."""
        return self.sources.scripts.origin(file, name)

    def table(self, name: str) -> dict[str, Any]:
        """What a manifest in TOML or JSON holds, or nothing where it can't be read."""
        try:
            held = tomllib.loads(self.manifests[name]) if name.endswith(".toml") else json.loads(self.manifests[name])
        except ValueError:
            return {}
        return held if isinstance(held, dict) else {}
