"""What merges without a clash and breaks all the same: one side took away or changed what the other side's new lines count on.

Git compares lines, not names, so nobody hears of it before a build or a test does. Each lead says where to look; it proves nothing.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
import functools
from itertools import chain
from pathlib import PurePosixPath
import posixpath
import re
from typing import Any

from ..changes import changed_file as _changed_file
from ..changes import copied_code as _copied_code
from ..changes import integrity as _integrity
from ..changes import whose_files as _whose_files
from ..core import redaction as _redaction
from . import merge_loss as _loss
from .merge_case import Case, Git

SAID = {"gone": "uses {name}, which {by} removed or renamed", "changed": "calls {name}, whose parameters {by} changed",
        "moved": "imports {name}, which {by} removed or moved", "number": "has the number {name}, like a file from {by}",
        "after": "follows migration {name}, like a file from {by}"}
WIDTH = 240  # Characters shown of a line.
REACH = 40  # Lines that one call or one list of parameters may take.
WORD = re.compile(r"[A-Za-z_$][\w$]+")
# What stands before or behind a name that code uses, behind one that it calls, and behind one that it defines with parameters.
BEFORE = re.compile(r"(?:[(.:<\[{=!&|@,+*/%?-]\s*|\b(?:new|extends|implements|raise|throw|import|return|await)\s+)$")
BEHIND = re.compile(r"\s*(?:[(<\[>]|[=!]=|::|\.\w|\s[-+*/%|&]\s)")
CALLED = re.compile(r"(?:\.new)?\(")
TAKING = re.compile(r"(?:<[^()\n]*>)?\s*(?::[^=()\n]*)?(?:=\s*(?:async\s+)?(?:function\*?\s*\w*\s*)?(?:<[^()\n]*>\s*)?)?\(")
CLASS = re.compile(r"\s*(?:\w+\s+)*class\b")
MAKERS = frozenset({"__init__", "constructor", "initialize"})  # They take what a call of their class hands over.
# How a line brings in names of its own: with a value or a type; several at once; a loop, a block, an alias or a short function; alone in a list.
BOUND = re.compile(r"([\w$]+)\s*\??(?::(?!:)|=(?![=~]))|([\w$, ]+)\s=\s|[\[{(]([\w$,:\s]+)[\]})]\s*=(?!=)|\bfor\s+([\w$, ()]+?)\s+(?:in|of)\b"
                   r"|\|([\w$, ()]+)\||\bas\s+([\w$]+)|\(([\w$, ]*)\)\s*(?:=>|->)|\b(?:let|var|const|val)\s+([\w$]+)|^\s*([\w$]+(?:\s+as\s+[\w$]+)?),?\s*$")
IMPORTED = re.compile(r"['\"]([\w@./-]+)['\"]|^\s*(?:from|import)\s+([\w.]+)(?:\s+import\s+\(?(.+))?")
NESTED = re.compile(r"\([^()\[\]{}]*\)|\[[^()\[\]{}]*\]|\{[^()\[\]{}]*\}|<[^<>()=]*>")
NUMBERED = re.compile(r"[Vv](\d+)__|(?!(?:19|20)\d\d\D)(\d{2,})[_-]")  # Never the year of a dated file.
FOLLOWS = re.compile(r"down_revision\b[^=]*=\s*['\"](\w+)['\"]")  # Alembic's files name the one before them.
IMPORTING = (".js", ".py")  # Families of languages where a name from another file needs an import.
RUBYS = frozenset(("Array Class Comparable Dir Enumerable Exception File Float Hash IO Integer Kernel Module NilClass Numeric Object Proc Process Range Regexp "
                   "Set StandardError String Struct Symbol Thread Time").split())  # A file that opens one of Ruby's own classes doesn't define it.
TYPED = frozenset({".java", ".cs", ".c", ".h", ".cc", ".cpp", ".cxx", ".hpp", ".m", ".mm", ".dart", ".groovy", ".php"})  # `int rows`, not `rows: int`.
At = tuple[str, int, str]  # A file, a line in it and its text.


def _parts(text: str) -> list[str]:
    """What stands between commas, with anything in brackets of its own cut down to `_`."""
    while (flat := NESTED.sub("_", text)) != text:
        text = flat
    return [part.strip() for part in text.split(",") if part.strip()]


def _given(inside: str) -> tuple[int, set[str]] | None:
    """How many values a call hands over by place, and the names of the others; None when it spreads out a list."""
    parts = _parts(inside)
    names = {match[1] for part in parts if (match := re.match(r"([\w$]+)\s*(?::(?!:)|=(?![=>~]))", part))}
    return None if any(part.startswith("*") or "..." in part for part in parts) else (len(parts) - len(names), names)


@dataclass(frozen=True)
class Takes:
    """The parameters of a definition: those given by place, each with its type if it says one; those given only by name; and whether it takes
    any more of either. The last value of each says whether a caller may leave it out."""
    placed: list[tuple[str, str, bool]]
    named: dict[str, bool]
    more: bool
    others: bool

    @classmethod
    def read(cls, suffix: str, inside: str) -> Takes:
        placed: list[tuple[str, str, bool]] = []
        named: dict[str, bool] = {}
        more = others = late = False
        for part in _parts(inside):
            if part.startswith("**"):
                others = True
            elif re.match(r"\*|(?:vararg|params)\s", part) or "..." in part:
                late, more = True, more or len(part) > 1
            elif not part.startswith("&") and part not in ("/", "void"):
                before, value, _ = part.partition("=")
                name, colon, kind = (piece.strip() for piece in before.partition(":"))
                if suffix in TYPED and not colon:
                    kind, _, name = name.rpartition(" ")
                words = re.findall(r"[\w$]+", name) or ["_"]
                word = words[-1 if colon and suffix != ".swift" else 0].lstrip("$")
                if word in ("self", "cls", "this"):
                    continue
                if late or suffix == ".rb" and colon:
                    named[word] = bool(value or suffix == ".rb" and kind)
                else:
                    placed.append((word, kind, bool(value) or name.endswith("?")))
        return cls(placed, named, more, others)

    def suits(self, count: int, keys: set[str]) -> bool:
        """Whether a call may hand over this many values by place and these by name."""
        names = {name for name, *_ in self.placed} | self.named.keys()
        return ((count <= len(self.placed) or self.more) and (keys <= names or self.others)
                and all(free or name in keys for name, _, free in self.placed[count:]) and all(free or name in keys for name, free in self.named.items()))

    def breaks(self, new: Takes, count: int, keys: set[str]) -> bool:
        """Whether a call that suits these parameters fails with new ones, or hands a value to another one."""
        were, are = ({name for name, *_ in takes.placed} for takes in (self, new))
        return self.suits(count, keys) and (not new.suits(count, keys) or any(
            name != now and (now in were or name in are or kind != other) for (name, kind, _), (now, other, _) in zip(self.placed[:count], new.placed)))


class Code:
    """A version of one file, and the names in it."""

    def __init__(self, path: str, lines: list[str]):
        self.path, self.lines, self.suffix = path, lines, PurePosixPath(path).suffix.lower()
        self.family = _changed_file.family(self.suffix)

    @functools.cached_property
    def bare(self) -> list[str]:
        """The lines without what stands in strings and comments."""
        return _changed_file.lex_lines(self.lines, self.suffix)[0]

    @functools.cached_property
    def imports(self) -> list[tuple[str, set[str]]]:
        """Each import on one line, with the words in it."""
        text = re.sub(r"[({][^(){}]*[)}]", lambda group: group[0].replace("\n", " "), "\n".join(self.lines))
        return [(line.strip(), {*WORD.findall(line)}) for line in text.split("\n") if _brings(line)]

    @functools.cached_property
    def defines(self) -> dict[str, list[int]]:
        """The lines that define each name; under `Class()` those that say what makes one."""
        found: dict[str, list[int]] = defaultdict(list)
        owner = ""
        for number, text in enumerate(self.lines, 1):
            if name := _loss.defined(text)[0]:
                owner = name if CLASS.match(text) else owner
                found[f"{owner}()" if name in MAKERS else name].append(number)
        return dict(found)

    @functools.cached_property
    def bound(self) -> set[str]:
        """The names that the file brings in itself, in whatever way."""
        found = set(self.defines)
        for number, (text, bare) in enumerate(zip(self.lines, self.bare), 1):
            if len(text) > _loss.LONG:
                continue
            found.update(WORD.findall(bare if _brings(text) else " ".join(part for match in BOUND.findall(bare) for part in match)))
            if (name := _loss.defined(text)[0]) and (inside := self.inside(number, name, TAKING)):
                takes = Takes.read(self.suffix, inside[0])
                found.update([*(name for name, *_ in takes.placed), *takes.named, *re.findall(r"[*.&{,]\s*([\w$]+)", inside[0])])
        return found

    def inside(self, number: int, name: str, behind: re.Pattern[str]) -> tuple[str, int] | None:
        """What stands in the brackets behind a name, which may go over several lines, and the last of these."""
        for word in WORD.finditer(self.bare[number - 1]):
            if word[0] == name and (opens := behind.match(self.bare[number - 1], word.end())):
                text, depth = "\n".join(self.bare[number - 1:number - 1 + REACH]), 1
                for index in range(opens.end(), len(text)):
                    depth += (text[index] in "([{") - (text[index] in ")]}")
                    if not depth:
                        return text[opens.end():index], number + text.count("\n", 0, index)
        return None

    def takes(self, name: str) -> tuple[At, Takes | None]:
        """A definition on one line, and its parameters if it has any and the file has no other of that name."""
        number, *others = self.defines[name]
        makers = self.defines.get(f"{name}()") or ([] if self.family == ".py" and CLASS.match(self.lines[number - 1]) else [number])  # Python's `class A(Base)`.
        inside = self.inside(makers[0], _loss.defined(self.lines[makers[0] - 1])[0], TAKING) if len(makers) == 1 and not others else None
        if not inside:
            return (self.path, number, self.lines[number - 1]), None
        return (self.path, makers[0], " ".join(line.strip() for line in self.lines[makers[0] - 1:inside[1]])), Takes.read(self.suffix, inside[0])

    def refers(self, number: int, name: str, alone: bool = False) -> bool:
        """Whether a line uses a name, and not only a word that looks like it; `alone` leaves out `other.name`."""
        text = self.bare[number - 1]
        return any(word[0] == name and not (alone and text[:word.start()].endswith((".", "::"))) and
                   bool(BEHIND.match(text, word.end()) or BEFORE.search(text[:word.start()])) for word in WORD.finditer(text))


def _brings(text: str) -> bool:
    """Whether a line imports something."""
    return bool(_copied_code.IMPORT.match(text.strip())) or "require(" in text


def _telling(text: str) -> bool:
    """Whether a definition's name can stand for itself. A method `run` or a variable `domain` in a block could be anybody's."""
    name, value = _loss.defined(text)
    return not text[:1].isspace() or not value and bool(re.search(r"[^_]_|[a-z][A-Z]", name))


def _imports(path: str, text: str) -> set[str]:
    """The files that an import may mean, without their endings: from the top (`/src/util`) where it says so, else the end of a path."""
    found = set()
    for quoted, dotted, parts in IMPORTED.findall(text):
        name = quoted or dotted
        if not quoted:
            dots = len(name) - len(name.lstrip("."))
            name = ("./" + "../" * (dots - 1) if dots else "") + name.lstrip(".").replace(".", "/")
        name = posixpath.normpath(posixpath.join("/", posixpath.dirname(path), name)) if name.startswith(".") else name.lstrip("@~/")
        found.add(re.sub(r"\.(?:[cm]?[jt]sx?|py|rb|css|scss)$", "", name))
        found |= {f"{name.rstrip('/')}/{part}" for part in re.findall(r"(\w+)(?:\s+as\s+\w+)?", parts)}  # `from shop import cart` may mean a file.
    return found - {""}


@functools.lru_cache(maxsize=1 << 16)
def _stem(path: str) -> str:
    """What an import calls a file, from the top: without its ending, and a folder instead of its index."""
    return "/" + re.sub(r"/(?:index|__init__)$", "", posixpath.splitext(path)[0])


def _meant(name: str, path: str, calling: str) -> bool:
    """Whether an import's name leads to a file."""
    stem = _stem(path)
    if name.startswith("/"):
        return stem == name
    folder = posixpath.dirname(stem)
    # `import json` means the library, and not any file of that name.
    near = "/" in name or f"/{calling}".startswith(folder.rstrip("/") + "/") or posixpath.basename(folder) in ("src", "lib", "app")
    return near and stem.endswith("/" + name)


def _means(code: Code, number: int, name: str, path: str, method: bool, files: dict[str, list[str]]) -> bool | None:
    """Whether a line that uses a name means the one that a file defines. The word before its dot says so (`run_counts.read`, `RunCounts::read`),
    or an import; None when nothing does."""
    def plain(word: str) -> str:
        return re.sub(r"[\W_]", "", word).lower()

    text, file = code.bare[number - 1], PurePosixPath(path)
    before = re.findall(rf"([\w$]+)\s*(?:\??\.|::|->)\s*{re.escape(name)}(?![\w$])", text)
    if code.path == path and {*before} <= {"self", "cls", "this", "super"}:
        return True
    lines = [line for line, words in code.imports if not words.isdisjoint(before or [name])]
    leads = {found for line in lines for found in _imports(code.path, line)}
    if any(_meant(found, path, code.path) for found in leads):
        return True
    if any(_meant(found, other, code.path) for found in leads for other in files.get(posixpath.basename(found), ())):
        return None  # That file may hand it on.
    module = file.parent.name if file.suffix == ".go" or file.stem in ("index", "__init__", "mod") else file.name.split(".")[0]
    if plain(module) in map(plain, before) and (lines or code.family not in IMPORTING):
        return True
    if lines or not method and code.family in IMPORTING and (code.imports or code.family == ".py"):  # A script in a page may use another one's names.
        return False  # It comes from a library, or it is a name of the file's own.
    if before and not method or name in code.bound and not code.inside(number, name, CALLED):
        return False
    return None


def _passed_on(name: str, code: Code) -> bool:
    """Whether a file that doesn't define a name still hands it on: an import, an export, an alias or a reader for an attribute."""
    word = re.escape(name)
    return any(name in words for _, words in code.imports) or any(re.match(
        rf"{word}\s*[:=]|\s*attr_\w+\b.*:{word}\b|.*\bexport\b.*\b{word}\b|(?:from\b.*\bimport|export)\s*\*", line) for line in code.lines)


def _numbers(change: _integrity.FileChange) -> Iterator[tuple[str, str]]:
    """The number in a migration's name, and the migration that it says it follows."""
    if match := NUMBERED.match(PurePosixPath(change.path).name):
        yield "number", match[1] or match[2]
    for match in (FOLLOWS.match(text) for hunk in change.hunks for _, text in hunk.added):
        if match:
            yield "after", match[1]


@dataclass(frozen=True)
class Lead:
    """A place that counts on what one side took away or changed."""
    kind: str
    name: str
    was: At
    used: list[At]
    now: str = ""


class Look:
    """What one side took away or changed, against the other side's new lines."""

    def __init__(self, git: Git, case: Case, side: int, changes: list[_loss.Changes], result: _loss.Changes | None, tree: str | None,
                 files: dict[str, list[str]], others: _whose_files.Others):
        self.git, self.tree, self.result, self.files, self.others, self.mine = git, tree, result, files, others, changes[side]
        self.start, self.commit = case.start, case.sides[side][1]
        self.stands = functools.lru_cache(lambda path: self.using.get(path) or Code(path, git.lines(path, tree)))  # A file in the result.
        # The other side's lines as they stand now, and not what somebody has put right.
        self.brought = changes[1 - side] if result is None else result
        own = set() if result is None else {text for change in self.mine.values() for hunk in change.hunks for _, text in hunk.added}
        self.using = self.codes(case.sides[1 - side][1] if result is None else tree, [change.path for change in self.brought.values() if change.status != "D"])
        self.written = [(change.path, number, text) for change in self.brought.values() if change.path in self.using for hunk in change.hunks
                        for number, text in hunk.added if len(text) < _loss.LONG and text not in own and number <= len(self.using[change.path].lines)]
        self.uses: dict[str, list[At]] = defaultdict(list)
        for path, number, text in self.written:
            for word in {*WORD.findall(self.using[path].bare[number - 1])} - {_loss.defined(text)[0]}:
                self.uses[word].append((path, number, text))

    def kept(self, path: str) -> bool:
        """Whether people of this project look after the file, which nobody does to a migration."""
        return path not in self.others and not _whose_files.MIGRATIONS.search(path)

    def codes(self, commit: str | None, paths: Iterable[str]) -> dict[str, Code]:
        """The files among these whose names can be told."""
        told = [path for path in paths if PurePosixPath(path).suffix.lower() in _integrity.CODE_SUFFIXES and self.kept(path)]
        return {path: Code(path, lines) for path, lines in self.git.read(commit, told).items()}

    @functools.cached_property
    def were(self) -> dict[str, Code]:
        """The files that this side changed, as they stood before."""
        return self.codes(self.start, [start for start, change in self.mine.items() if change.status != "A"])

    def defining(self, names: set[str]) -> dict[str, set[str]]:
        """The files that define each of these names now."""
        found: dict[str, set[str]] = defaultdict(set)
        within = [] if self.tree is None else [self.tree or "--cached"]
        told = self.git.run("grep", "-I", "-w", "-F", "--null", "-f", "-", *within, "--", stdin="\n".join(names).encode()) if names else None
        for row in told.stdout.decode("utf-8", "replace").split("\n") if told else ():
            path, _, text = row.partition("\0")
            found[_loss.defined(text)[0]].add(path.removeprefix(f"{self.tree}:"))
        return found

    def names(self) -> Iterator[Lead]:
        """The imports, functions, variables and parameters that this side took out of a file while the other side's new lines there use them."""
        found, written = [], {path for path, *_ in self.written}
        both = {start: (change.path, self.mine[start]) for start, change in self.brought.items() if change.path in written and start in self.were}
        ends = {start: mine.path if self.result is None and mine.status == "R" else path for start, (path, mine) in both.items()}
        together = self.codes(self.tree, ends.values())  # One process for all: a branch may bring thousands of files.
        for start, (path, mine) in both.items():
            bare = self.were[start].bare  # What stands in a comment or in a text of several lines brings in no name.
            took = [((start, number, text), Code(start, [bare[number - 1]]).bound & self.uses.keys()) for hunk in mine.hunks for number, text in hunk.removed]
            now = together.get(ends[start]) or Code(path, [])
            for name in sorted({name for _, bound in took for name in bound} - now.bound):
                if used := [use for use in self.uses[name] if use[0] == path and self.using[path].refers(use[1], name, alone=True)]:
                    found.append(Lead("gone", name, next(at for at, bound in took if name in bound), used))
        elsewhere = self.defining({lead.name for lead in found})
        yield from (lead for lead in found if self.using[lead.used[0][0]].family in IMPORTING or not elsewhere[lead.name])

    def definitions(self) -> Iterator[Lead]:
        """The definitions that are gone or take other parameters, wherever the other side uses them."""
        new = self.codes(self.commit, [self.mine[start].path for start in self.were if self.mine[start].status != "D"])
        suspects = []
        for start, was in self.were.items():
            still = new.get(self.mine[start].path) or Code(self.mine[start].path, [])
            suspects += [(name, was, still if self.result is None else self.stands(still.path)) for name in sorted(was.defines.keys() & self.uses.keys())
                         if len(name) > 2 and not (was.suffix == ".rb" and name in RUBYS)
                         and (name not in still.defines or was.takes(name)[1] != still.takes(name)[1])]
        elsewhere = self.defining({name for name, *_ in suspects})
        for name, was, still in suspects:
            at, before = was.takes(name)
            head, others = was.lines[was.defines[name][0] - 1], elsewhere[name] - {still.path}
            certain = bool(others) or not _telling(head)  # Then only a use that says so means this one.
            used = [use for use in self.uses[name] if (code := self.using[use[0]]).family == was.family and code.refers(use[1], name)
                    and ((means := _means(code, use[1], name, was.path, head[:1].isspace(), self.files)) or means is None and not certain)]
            if name not in still.defines:
                if others and was.family not in IMPORTING:  # Its own file finds it where it stands now.
                    used = [use for use in used if use[0] != still.path]
                if used and not _passed_on(name, still):
                    yield Lead("gone", name, at, used)
            elif before and (after := still.takes(name))[1]:
                calls = [use for use in used if (inside := self.using[use[0]].inside(use[1], name, CALLED)) and (given := _given(inside[0]))
                         and before.breaks(after[1], *given)]
                if calls:
                    yield Lead("changed", name, at, calls, after[0][2])

    def files_gone(self) -> Iterator[Lead]:
        """The files that this side deleted or moved, and that the other side's new lines import."""
        imports = [(at, name) for at in self.written if _brings(at[2]) for name in _imports(at[0], at[2])]
        for path, change in self.mine.items():
            if change.status in ("D", "R") and self.kept(path):
                if used := [at for at, name in imports if _meant(name, path, at[0]) and not any(
                        _meant(name, file, at[0]) for file in self.files.get(posixpath.basename(name), ()))]:
                    yield Lead("moved", path, (path, 1, path), used, change.path if change.status == "R" else "")


def _twins(changes: list[_loss.Changes], result: _loss.Changes | None) -> Iterator[Lead]:
    """New files of both sides that have one number, or follow the same migration."""
    ours, theirs = ({(PurePosixPath(change.path).parent, *which): change.path for start, change in side.items() if change.status == "A"
                     and (now := change if result is None else result.get(start)) for which in _numbers(now)} for side in changes)
    for at in sorted(ours.keys() & theirs.keys()):
        if ours[at] != theirs[at]:
            yield Lead(at[1], at[2], (ours[at], 1, ours[at]), [(theirs[at], 1, theirs[at])])


def find(git: Git, case: Case, changes: list[_loss.Changes], result: _loss.Changes | None, tree: str | None,
         others: _whose_files.Others) -> list[dict[str, Any]]:
    """The leads, given both sides' changes, what became of these (None before the merge), and the tree that holds the result, "" for the index
    or None for the files on disk."""
    files: dict[str, list[str]] = defaultdict(list)  # By the last part of what an import calls them.
    for path in git.names(*(["ls-tree", "-r", "-z", "--name-only", tree] if tree else ["ls-files", "-z"])):
        files[posixpath.basename(_stem(path))].append(path)
    found: dict[tuple[str, str, str], tuple[int, Lead]] = {}
    for side in (0, 1):
        look = Look(git, case, side, changes, result, tree, files, others)
        for lead in chain(look.names(), look.definitions(), look.files_gone(), _twins(changes, result) if side == 0 else ()):
            found.setdefault((lead.kind, lead.name, lead.used[0][0]), (side, lead))
    return [{"kind": lead.kind, "name": lead.name, "by": case.sides[side][0], "at": f"{lead.was[0]}:{lead.was[1]}", "used_by": case.sides[1 - side][0],
             "used_at": [f"{path}:{number}" for path, number, _ in lead.used[:3]],
             **{key: _redaction.redact(text.strip())[:WIDTH] for key, text in (("used", lead.used[0][2]), ("was", lead.was[2]), ("now", lead.now)) if text}}
            for side, lead in found.values()]
