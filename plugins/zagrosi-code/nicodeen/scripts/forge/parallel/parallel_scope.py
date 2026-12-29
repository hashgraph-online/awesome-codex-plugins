"""Which files are whose: those that hold a plan, which no worker's commit takes along, and those that a section owns."""

from __future__ import annotations

from collections.abc import Iterable, Iterator
import os
from pathlib import Path
import re
from typing import NamedTuple

from ..changes import provenance as _provenance
from ..checks import mutable_inputs as _mutable_inputs
from ..core import markdown as _markdown
from ..core import policy as _policy
from ..core import storage as _storage
from ..plan import ownership as _ownership
from ..plan import sections as _sections
from ..project import architecture as _architecture
from ..project import projects as _projects

MANIFEST = "project-manifest.md"
# What planning leaves beside the records that nicodeen's checks know.
DOCUMENTS = (".prompts", "sections/.prompts", "reviews/.prompts", "assumption-ledger.md", "differential-probes.json", _architecture.RECORD, MANIFEST)
ITEM = re.compile(r"(\s*)(?:[-*+]|\d+[.)])\s+(?:\[[ xX]\]\s+)?(\S.*)")
LINK = re.compile(r"\[`?([^\]`]+)`?\]\([^)\s]*\)")
NAME = re.compile(rf"`([^`]+)`|(?<![^\s(]){_policy.FILE_PATH_RE.pattern}")  # A marked name, or a word that is a file's name without a mark.
WORD = re.compile(r"[\w'’-]+")
# Before a name these words say that the section only looks at the file, or that it is another's.
NOT_OWN = frozenset("call calls depends don't except import imports keep keeps leave leaves needs never not planning read read-only reads reference references see "
                    "unchanged untouched use uses using without".split())
ABOUT = frozenset("after before by for from like no of via".split())  # And these, that the name before it has to do with it: `tests/test_a.py for src/a.py`.
BETWEEN = frozenset("a also and file files its new own plus spec specs test tests the their to with".split())  # Two names that are both the section's own.
LEAD = 4  # Words before the first name of an item, at most: `New handler:`. More of them make a sentence about it.
# What stands before a name without a mark, and between two of them.
LABEL = re.compile(r"[*_(]*((?:[\w'-]+ ){0,3}[\w'-]+)[)*_]*:[*_]*\s+")
VERB = re.compile(r"(?:add|change|create|delete|edit|extend|modify|move|new|remove|rename|replace|rewrite|tests?|update)\s+", re.IGNORECASE)
PLAIN = re.compile(r"\S+(?:(?:\s+(?:&|\+|->|→|and|to)|(?<=[,;]))\s+\S+)*")
ASIDE = re.compile(r"\s+\([^)]*\)")
NOTE = re.compile(r"(?:\s+(?:#|//|\(|<?-+>?\s|[–—←→])|[:;,]\s).*$")  # What a line of a plain block says after its name, which may hold spaces.
PATTERN = re.compile(r"[*?{}]|^/|(?:^|/)\.\.(?:/|$)|//")  # In a name that no single file or folder of a checkout has.


class Owned(NamedTuple):
    """The files and folders that a section's text says it owns."""
    files: list[str]
    unclear: list[str]  # What it names there that is no name of one, such as `src/*/api.py`.
    unsaid: list[str]  # The files that an item there speaks of without a word on whose they are.


def _is_name(target: Path, name: str) -> bool:
    """Whether a word names a file, and is no plain word, command or address."""
    return bool(name) and bool(re.search(r"^\S*\w\.\w+$", name) or "/" in name.partition(" ")[0].removeprefix("/")[:-1] and not name.startswith("/")
                or re.fullmatch(r"[^\s/]\S*/", name) or os.path.lexists(target / name))


def _words(text: str) -> list[str]:
    """The words of a text in small letters, without the names of files among them."""
    return [word.lower() for word in WORD.findall(re.sub(r"\S*[/.]\w\S*", " ", text))]


def _named(target: Path, text: str) -> tuple[list[str], list[str]]:
    """The files of a list item: those that it gives as its section's own, and those that it says nothing about."""
    own = _plain(target, ASIDE.sub("", text.partition("`")[0]))
    unsaid: list[str] = []
    now: list[str] | None = own
    at, first = 0, not own
    for found in NAME.finditer(text):
        name = found[1] or found[0].strip("`")
        if not _is_name(target, name):
            continue
        words = _words(text[at:found.start()])
        joined = all(word in BETWEEN or word == "in" and before[:4] in {"test", "spec"} for before, word in zip(["", *words], words, strict=False))
        if first or not joined:  # Else it belongs to the name before it.
            about = not ABOUT.isdisjoint(words)
            now = None if not NOT_OWN.isdisjoint(words) or about and not first else own if first and not about and len(words) <= LEAD else unsaid
        at, first = found.end(), False
        if now is not None:
            now.append(name)
    return own, unsaid


def _plain(target: Path, text: str) -> list[str]:
    """The names without marks that a list item starts with. After a label only what has an ending, or is there, is one: `Note: and/or`."""
    label = LABEL.match(text)
    start = PLAIN.match(text[label.end():] if label else VERB.sub("", text, count=1))
    if not start or label and not (NOT_OWN | ABOUT).isdisjoint(_words(label[1])):
        return []
    names = [name.strip("*:;,").removesuffix(".") for name in re.split(r"\s+(?:(?:&|\+|->|→|and|to)\s+)?", start[0])]
    return [name for name in names if _is_name(target, name) and (not label or name.endswith("/") or "." in name.rpartition("/")[2] or os.path.lexists(target / name))]


def _items(lines: Iterable[str]) -> Iterator[str]:
    """Each item of the lists among these lines, and the first cell with a mark of each row of a table: all but what a line above says is not the section's own."""
    text, deep, other, below = "", 0, False, 0  # The item at hand, how far it is indented, and from which indentation on the items are another's.
    for line in [*lines, "."]:
        item = ITEM.match(line)
        if not item and line[:1].isspace() and line.strip() and not _ownership.standalone_owned_path(line):
            text += f" {line.strip()}" if text else ""
            continue
        if text:
            yield text
        text = ""
        if not line.strip():
            continue
        said = LINK.sub(r"`\1`", item[2] if item else line.strip())
        foreign = not NOT_OWN.isdisjoint(_words(said.partition("`")[0]))
        if item:
            deep = len(item[1].expandtabs(4))
            if other and deep >= below:
                continue
            other, below = foreign, deep + 1
            text = said
        elif line.lstrip().startswith("|"):
            text = next((cell.strip() for cell in said.strip("|").split("|") if "`" in cell), "")
        elif path := line[:1].isspace() and _ownership.standalone_owned_path(line):
            text = f"`{path}`"
        else:
            other, below = foreign and (said.endswith(":") or said.startswith("#")), 0


def owned(target: Path, text: str) -> Owned:
    """What a section's text says of its files. A plan's other checks pass over a folder with a slash after it, over a name with a note beside it, and
    over one with anything but letters, digits and dots, such as `app/[id]/page.tsx`. Two sections that own it would meet there without a word."""
    def clean(names: Iterable[str]) -> set[str]:
        return {re.sub(r"(?:/\*{0,2})+$", "", name.removeprefix("./")) for name in names} - {""}

    for body in _ownership._ownership_bodies(text):
        blocks, plain = _markdown.split_markdown_fences_with_closure(body)
        found, unsaid = set(), set()
        for line in (line.strip() for language, lines, closed in blocks if closed and language in {"", "text", "plaintext"} for line in lines):
            words = item[2] if (item := ITEM.match(line)) else line
            names = _named(target, words)[0] if "`" in words else [NOTE.sub("", words).strip("*:;,")]
            found |= clean([path] if (path := _ownership.standalone_owned_path(line)) else [name for name in names if _is_name(target, name)])
        for item in [] if found else _items(plain):
            own, spoken = _named(target, item)
            found |= clean([path] if (path := _ownership.standalone_owned_path(f"- {item}")) else own)
            unsaid |= clean(spoken)
        if found:
            unclear = {name for name in found if PATTERN.search(name)}
            return Owned(sorted(found - unclear), sorted(unclear), sorted(name for name in unsaid - found if not PATTERN.search(name)))
    return Owned(_ownership.extract_section_owned_paths(text), [], [])


def plan_paths(planning: Path, target: Path, root: Path) -> list[str]:
    """The files and folders of a checkout that hold a plan and its project, from the checkout's root.

    A plan that has a folder to itself is everything in there now. One that lies among code, as when its brief was `docs/spec.md`, is only
    what nicodeen keeps there. What a section owns is work, and so is what somebody adds beside a plan later."""
    project = planning.parent
    home = project if (project / MANIFEST).is_file() and project.is_relative_to(root) else planning
    if not home.is_relative_to(root):
        return []
    folders = [home, *(_projects.split_specs(home)[0] if home == project else [])]
    known = {folder: {*_mutable_inputs.plan_files(folder, []), *(folder / name for name in DOCUMENTS), *_storage.entries(folder / "reviews", "*.md")}
             for folder in folders}
    if brief := _projects.requirement_source(home):
        known[home].add(brief)
    records = set().union(*known.values())
    sections = _sections.check_section_progress(planning).get("sections", [])
    work = {target / name for section in sections for name in owned(target, _storage.read_text(planning / "sections" / f"{section}.md")).files}
    tracked = {root / name for name in (_provenance.git(root, "ls-files", "-z", "--", str(home)) or "").split("\0") if name}
    code = {target, *work, *(path for path in tracked if not _mutable_inputs.covered(path, records))}
    found: set[Path] = set()
    for folder in folders:
        if folder != root and not any(path.is_relative_to(folder) for path in code):
            found.update(folder.iterdir())
        elif folder == planning:  # Its sections may link to documents that no commit has.
            links = {name.removeprefix("link:") for section in sections for name in _mutable_inputs.contract_inputs(planning, section)[0] if name.startswith("link:")}
            found |= {planning / name for name in links} - tracked
        found |= {path for path in known[folder] if path.is_relative_to(folder)}
    return sorted(path.relative_to(root).as_posix() for path in found - work if found.isdisjoint(path.parents))
