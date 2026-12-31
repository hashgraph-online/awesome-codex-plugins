"""Which files of a repository one of them names: by a path, by a pattern with variables in it, or because a program finds them by itself where it runs.

A name can mean several files. The one in its place counts, or else all whose path ends alike, since an image or a job often has them somewhere else.
"""

from __future__ import annotations

import contextlib
import functools
import os
import posixpath
import re
import string
from collections import defaultdict
from collections.abc import Callable, Iterable, Iterator, Sequence

from ..changes import provenance as _provenance
from . import beside_manifests as _beside
from . import named_registries as _registries
from . import one_file as _file
from . import one_project as _one
from . import package_files as _files
from . import package_locks as _locks

PATH = re.compile(r"(?:\$\w+(?=/))?(/?[\w.-]+(?:/[\w.-]+)*)")  # Without the variable that it may begin with.
MIXED = re.compile(r"(?<![\w./${}*-])[\w./-]*(?:\$\{?\w+\}?|\*)[\w./${}*-]*")  # One with a variable or a sign for any name in it, such as `docker/$NAME/Dockerfile` and `mk/*.mk`.
BELOW = re.compile(r"(?<![\w./${}*-])/?[\w.-][\w./-]*\*[\w./${}*-]*")  # One that begins with the name of a folder, where nothing behind the `*` is a path of its own.
PRINTS = re.compile(r"\.(?:sh|bash|zsh|ps1|cmd|bat|[cm]?[jt]s|py|rb)$|(?:^|/)(?:bin|ci|scripts?|tools)/[^/.]+$")  # Scripts whose output others may read,
SHOWS = re.compile(r"(?:\b(?:cat|cut|grep|head|sed|sort|tail|tr)\b|<)[^\n;|&)]*")  # and where one reads a file whatever that is called.
UNREAD = re.compile(r"(?i)\.(?:mdx?|rst|adoc|html?|svg|lock|po|snap)$|(?:^|/)(?:licen[cs]e|changelog)[^/]*$")  # Texts for people, and what tools wrote.
LONGEST, LARGEST = 300, 4 * 1024 * 1024  # How many signs a path may have, and how large a file is that somebody writes.
SIGNS, ITEM = f"{string.ascii_letters}{string.digits}_./${{}}*-", re.compile(r"""[ \t]*-[ \t]+["']?""")  # What a path is made of, and what stands before one in a list.
MERE = re.compile(r"""^[ \t]*(?:-[ \t]+)*(?:["']?[\w.-]+["']?:[ \t]+)?$|\[[^\]]*$""")  # Before a path that is all of a value in YAML, or in a list on one line.
# Files that a program finds by itself in the folder where it runs, each with words that say so.
FOUND = [(re.compile(file), set(words.split())) for file, words in (
    (r"(?:[dD]ocker|[cC]ontainer)file", "docker podman buildah buildx build kaniko context target"), (r"(?:GNU)?[mM]akefile", "make gmake MAKE"), (r"[jJ]ustfile", "just"), (r"[tT]askfile(?:\.dist)?\.ya?ml", "task"), (r"tox\.ini", "tox"),
    (r"(?:docker-)?compose(?:\.[\w-]+)?\.ya?ml", "compose"), (r"docker-bake(?:\.override)?\.(?:hcl|json)", "bake"), (r"package\.json", "npm pnpm yarn bun"))]
ACTION, USES = re.compile(r"(?:^|/)action\.ya?ml$|(?:^|/)\.github/workflows/"), re.compile(r"""\buses:[ \t]*["']?[.$]/([^\s"'@#]*)""")  # Neither an action nor a workflow is run in another way.
STARTS, CONTAINED = re.compile(r"[ \t]*(?:ENTRYPOINT|CMD)\b"), re.compile(r"\benvironment\b|\benv_file\b|[ \t](?:-e|--env(?:-file)?)[ \t=]")  # What an image runs in the end, and words that give a container variables for that.
PLACES = (*_registries.FILES, "ci/*", "*/ci/*", "tools/*", "*/tools/*", "*.githooks/*", "*.hcl", "*Vagrantfile", "*vercel.json")


def _places(word: str, text: str) -> Iterator[tuple[int, int]]:
    """Where paths that end with a name stand in a text, without those in an address, which are none of this repository."""
    end = 0
    while (at := text.find(word, end)) >= 0:
        begin, end = at, at + len(word)
        while 0 < begin > at - LONGEST and (text[begin - 1].isalnum() or text[begin - 1] in "_./-"):
            begin -= 1
        if text[at - 1:at] in ("", "/") or begin == at:
            if not text.startswith("//", begin) and not re.match(r"[\w-]|[./]\w", text[end:end + 2]):
                yield begin, end


def holds(name: str) -> bool:
    """Whether a file may hold commands that are read here, or hands values on, as a bake file does. The code of a notebook gets nothing from other files."""
    return name.endswith(".hcl") or _files.commands(name) and _beside.may(name) and not name.endswith(".ipynb")


@functools.cache
def runs(name: str) -> bool:
    """Whether a file is there to be run, so that whoever only names it takes nothing in from it."""
    return ACTION.search(name) is not None or not name.endswith(".mk") and (re.search(_files.RUNS, name) is not None or any(file.fullmatch(posixpath.basename(name)) for file, _ in FOUND))


def program(name: str) -> bool:
    """Whether a file is a script or other code, whose variables are its own."""
    return runs(name) or _registries.PROGRAM.search(name) is not None


def _picks(text: str, start: int, end: int) -> bool:
    """Whether a path with `**` in it only says which files a program looks at: in quotes, or as a value in YAML. A shell fills in one that stands by itself, and others may take in what it means."""
    line = text[max(text.rfind("\n", 0, start) + 1, start - _file.NEAR):start]
    before = line.rstrip(SIGNS)
    if "**" not in line[len(before):] + text[start:end] or _file.TAKES.search(before) or _file.SHARES.search(before) or ITEM.fullmatch(before) and "include:" in text:
        return False
    return before[-1:].strip() not in ("", "<") or MERE.search(before) is not None


def _shape(part: str) -> str:
    """The pattern for a name with a `*` in it. It looks for what stands between two of them only once, since a name can have many."""
    first, *rest = map(re.escape, re.split(r"\*+", part))
    return first + "".join(f"(?>.*?{one})" for one in rest[:-1]) + "".join(f".*{one}" for one in rest[-1:])


def _fits(tests: Sequence[Callable[[str], object] | None], names: list[str]) -> bool:
    """Whether a path ends like a pattern, both from the last name on. For `**`, which has no test, there can be any number of folders."""
    places = {0}
    for test in tests:
        places = {at + 1 for at in places if at < len(names) and test(names[at])} if test else {*range(min(places), len(names) + 1)}
        if not places:
            return False
    return True


class Files:
    """The files of a repository after a change and before it, and which of them one names. All have their names from the top of the repository."""

    def __init__(self, now: _one.Project, before: _one.Project, touched: Iterable[str]) -> None:
        self.now, self.before, self.touched = now, before, set(touched)
        before.ahead |= self.touched
        self.file, self.old = functools.cache(self.read), functools.cache(functools.partial(self.read, old=True))
        self.named, self.like, self.paths = map(functools.cache, (self._named, self._like, self._paths))

    def read(self, name: str, old: bool = False, data: bool = False) -> _file.File:
        """A file with its commands, or as data, since those of a `package.json` are only its scripts."""
        if old and name not in self.touched:
            return self.file(name)
        text = ""
        with contextlib.suppress(OSError, ValueError):  # It is not there, or it is too large.
            found = (self.before if old else self.now).data(name, LARGEST)
            try:
                text = _locks.decoded(found)
            except ValueError:
                text = "" if b"\0" in found else found.decode("latin-1")
        return _file.File(f"{name}5" if data else name, text)

    @functools.cached_property
    def known(self) -> dict[str, list[list[str]]]:
        """The files that may hold commands, those that changed, the scripts that name one of those, and the files with values that all these name, by their names without the folders."""
        commit, found = self.now.commit, defaultdict(list)
        listed = _provenance.git_bytes(self.now.root, *(("ls-tree", "-r", "-z", "--name-only", commit) if commit else ("ls-files", "-z")))
        said = {token.rpartition("/")[2] for name in self.touched.union(self.near) if holds(name) for token in PATH.findall(self.file(name).text)}
        names = {name for part in (listed or b"").split(b"\0") if holds(name := os.fsdecode(part)) or posixpath.basename(name) in said and not (program(name) or UNREAD.search(name))}
        for name in sorted(names.union(self.touched, self.scripts)):
            found[posixpath.basename(name)].append(name.split("/"))
        return found

    @functools.cached_property
    def words(self) -> str:
        """The names of these files, each on a line of its own."""
        return "\n".join(self.known)

    @functools.cached_property
    def homes(self) -> tuple[set[str], dict[str, list[tuple[str, set[str]]]]]:
        """By folder, the files in it that a program finds by itself, each with the words for that program, and before them how the paths of such folders end."""
        found = defaultdict(list)
        for name, places in self.known.items():
            if words := next((words for file, words in FOUND if file.fullmatch(name)), None):
                for parts in places:
                    found["/".join(parts[:-1])].append(("/".join(parts), words))
        return {".", "..", *(folder.rpartition("/")[2] for folder in found)}, found

    @functools.cached_property
    def near(self) -> list[str]:
        """The files with commands that name one that changed, or a script that does."""
        return sorted({*self.naming(self.touched), *self.naming(self.scripts)})

    @functools.cached_property
    def scripts(self) -> list[str]:
        """The scripts that name a file that changed, and that may print something from it."""
        return [name for name in self.naming(self.touched, PRINTS.search) if name not in self.touched]

    def naming(self, files: Iterable[str], kind: Callable[[str], object] = holds) -> list[str]:
        """The files of a kind that have the name of one of these in them, or `*.env` for one of those. An action is called by its folder."""
        words = {posixpath.basename(posixpath.dirname(name) if posixpath.basename(name) in ("action.yml", "action.yaml") else name) for name in files} - {""}
        words |= {f"*{ends}" for name in files if (ends := posixpath.splitext(f"a{posixpath.basename(name)}")[1]) and not _registries.PROGRAM.search(name)}
        return sorted(filter(kind, _registries.holding(self.now.root, self.now.commit, sorted(words), *(f":(icase){name}" for name in PLACES)) or ())) if words else []

    def shown(self, code: str, here: str) -> set[str]:
        """The files that some code names, and those that it reads whatever they are called."""
        return self.find(code, here).keys() | self.find("\n".join(SHOWS.findall(code)), here, read=True).keys()

    def _paths(self, name: str) -> dict[str, str]:
        """The paths in a file, each with the first line in which it stands, which may be the one that writes it."""
        found = dict[str, str]()
        for line in self.file(name).text.split("\n"):
            for token in PATH.findall(line):
                if re.search(r"\w[./]|[./]\w", token) and not token.startswith("/dev/"):
                    found.setdefault(token, line)
        return found

    def find(self, text: str, here: str, read: bool = False) -> dict[str, list[tuple[int, int]]]:
        """The files that a text names, each with the places where it does. `here` is the folder of the file that the text is from, and `read` says that it is all about files."""
        words, found = defaultdict(set), defaultdict[str, list[tuple[int, int]]](list)
        tokens = sorted(set(PATH.findall(BELOW.sub("", text) if "*" in text else text)))
        for token in tokens:
            if (word := token.rpartition("/")[2]) in self.known:
                words[word].update(self._meant(token, here, read))
        for token in tokens:  # `/tmp/tools.txt`, where an image has a copy that no other path leads to.
            if token.startswith("/") and (word := token.rpartition("/")[2]) in words and not words[word] and not any(file.fullmatch(word) for file, _ in FOUND):
                words[word].update(map("/".join, self.known[word]))
        for word, files in words.items():
            # Where one path leads to a file, the others of the same name count for it too: an image runs a script from where it was copied to.
            if files and (places := list(_places(word, text))):
                found.update((file, list(places)) for file in sorted(files))
        for match in MIXED.finditer(text):
            for file in self.like(re.sub(r"\$\{\w+\}|\$\w+", "*", match[0])):
                found[file].append(match.span())
        return found if read or "**" not in text else {file: kept for file, places in found.items() if (kept := [place for place in places if not _picks(text, *place)])}

    def _meant(self, token: str, here: str, read: bool) -> list[str]:
        """The files that a path can mean: the one in its place, or else those whose path ends alike."""
        bare = not re.search("[./]", token) and not runs(token)
        if bare and not read:
            return []  # `run` is a word like others, although there may be a `bin/run`, but in `$(cat VERSION)`, any word can be a file.
        word, exact = token.rpartition("/")[2], {posixpath.normpath(posixpath.join(place, token.lstrip("/"))) for place in (here, "")}
        files = ["/".join(file) for file in self.known[word]]
        if bare or any(file in exact for file in files):
            return [file for file in files if file in exact]
        parts = [part for part in re.sub(r"^.*\.\./", "", token).split("/") if part not in ("", ".")]
        if len(parts) == 1 and any(file.fullmatch(word) for file, _ in FOUND) and not _file.IMAGE.search(word):
            return []
        return [file for file, own in zip(files, self.known[word]) if all(a == b for a, b in zip(reversed(own), reversed(parts)))]

    def _like(self, token: str) -> list[str]:
        """The files that a path with variables in it can mean, each of which stands as a `*` there. One that says nothing but the kind of file means none."""
        parts = [part for part in re.sub(r"\*{2,}(?!/)", "**/*", re.sub(r"^.*\.\./", "", token)).split("/") if part not in ("", ".")]
        while parts and not parts[0].strip("*"):
            parts.pop(0)
        if "*" not in "".join(parts) or len(parts) == 1 and not re.search(r"\w\w.*\.|file$", parts[0]):
            return []
        *folders, last = parts
        tests = [None if part == "**" else re.compile(_shape(part)).fullmatch if "*" in part else part.__eq__ for part in reversed(folders)]
        words = re.findall(f"(?m)^{_shape(last)}$", self.words) if "*" in last else [last]
        return ["/".join(own) for word in words for own in self.known.get(word, ()) if _fits(tests, own[-2::-1])]

    def _named(self, name: str) -> dict[str, list[tuple[int, int]]]:
        """The files that one names, each with the places in its text where it does, and those that a program finds by itself where this one runs it."""
        if not (holds(name) or runs(name)):
            return {}  # A list of who looks after which script runs none of them.
        file, here = self.file(name), posixpath.dirname(name)
        found = {other: places for other, places in self.find(file.text, here).items() if not ACTION.search(other)}
        if found and file.aside:
            found = {other: kept for other, places in found.items() if (kept := [place for place in places if file.line(file.begin(place[0])) not in file.aside])}
        for match in USES.finditer(file.text):
            for other in self._action([part for part in posixpath.normpath(match[1]).split("/") if part not in ("", ".")]):
                found.setdefault(other, []).append(match.span(1))
        ends, homes = self.homes
        folders = {posixpath.normpath(posixpath.join(place, token.lstrip("/"))) for token in set(PATH.findall(file.text)) if token.rpartition("/")[2] in ends for place in (here, "")}
        for folder in sorted(({"" if place == "." else place for place in folders} | {here, ""}) & homes.keys()):
            for other, words in homes[folder]:
                if other not in found and words & file.words.keys():
                    found[other] = []
        for image in [other for other in found if _file.IMAGE.search(other)] if CONTAINED.search(file.text) and not _file.IMAGE.search(name) else ():
            starts = self.file(image)
            found |= {other: [] for other, places in self.named(image).items() if other not in found and any(STARTS.match(starts.text, starts.begin(at)) for at, _ in places)}
        found.pop(name, None)
        return found

    def _action(self, parts: list[str]) -> list[str]:
        """The action or the workflow of this repository that a workflow uses, also where that has it in a folder of its own."""
        found = [own for end in ([], ["action.yml"], ["action.yaml"]) if parts + end for own in self.known.get((parts + end)[-1], ()) if own == (parts + end)[-len(own):]]
        return ["/".join(max(found, key=len))] if found else []
