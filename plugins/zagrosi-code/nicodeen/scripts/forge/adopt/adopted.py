"""The areas of an adopted codebase: which there are, what each covers, and their rows in the project's manifest.

They stand in the same `project-manifest.md` as units that were planned. A row's next command, `nicodeen:adopt`, tells
them apart."""

from __future__ import annotations

from collections import Counter
from collections.abc import Callable, Collection
import contextlib
import functools
import hashlib
import os
from pathlib import Path, PurePath
import re
from typing import Any, NamedTuple

from ..changes import provenance as _provenance
from ..core import markdown as _markdown
from ..core import markdown_layout as _markdown_layout
from ..core import plan_blocks as _plan_blocks
from ..core import policy as _policy
from ..core import storage as _storage
from ..plan import decisions as _decisions
from ..plan import evidence as _evidence
from ..project import brief as _brief
from ..project import projects as _projects
from ..project import rule_sources as _rule_sources
from ..security import scanned_code as _scanned_code
from . import code_places as _places
from . import observed as _observed
from .observed import Area, State
from .way import Way, reach

MANIFEST = "project-manifest.md"
DEFAULT = "docs/product"
GUARD = "OBSERVED-"
BEGIN = "begin with adopt survey, then adopt area NAME --covers GLOB."
OLDER = 30  # Commits of a file that are looked through for the code as it was recorded.
HUNK = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@", re.MULTILINE)
GONE = "gone"  # What became of cited lines of which none is left.


class Product(NamedTuple):
    """An adopted codebase: its folder of records, the areas that are listed and those that wait."""
    folder: Path
    target: Path
    areas: dict[str, Area]
    waiting: dict[str, list[str]]  # Areas without a list yet, with their boundaries.
    brief: str  # The name of the file with the sentences.
    said: dict[str, str]  # The sentence for each requirement.
    planned: set[str]  # Requirements that a planned unit owns.
    listed: dict[str, set[str]]  # Those that the manifest's row of each area names.
    lost: list[str]  # Folders with the list of an area that no row of the manifest names as one.
    doubled: list[str]  # Requirements that the brief states more than once.

    @property
    def boundaries(self) -> dict[str, list[str]]:
        return {name: area.boundary for name, area in self.areas.items()} | self.waiting


class Kept(NamedTuple):
    """The commit the code stands at, and the files that are there now as Git keeps them in it."""
    commit: str | None
    files: frozenset[str] = frozenset()

    def of(self, cited: list[str]) -> str | None:
        """The commit that holds these places as they are now."""
        return self.commit if {_places.split(one)[0] for one in cited} <= self.files else None


class _Past(_places.Files):
    """The project's files as they stand in a commit."""

    def __init__(self, root: Path, commit: str) -> None:
        super().__init__(root)
        self.commit = commit

    def written(self, name: str) -> str:
        if (raw := _provenance.git_bytes(self.root, "show", f"{self.commit}:./{name}", check=False)) is None:
            raise _places.Gone(f"{name} is not there.")
        return _scanned_code.decoded(raw)


class History:
    """What Git tells of code that has changed since it was recorded."""

    def __init__(self, target: Path) -> None:
        self.target = target
        self._past: dict[str, _Past] = {}

    def last(self, saved: dict[str, dict[str, Any]], recorded: str | None) -> str | None:
        """The newest commit that holds all of these places as they were saved. The one that was `recorded` may be older,
        or be gone since a branch was squashed."""
        files = sorted({_places.split(cited)[0] for cited in saved})
        listed = (_provenance.git(self.target, "log", "--format=%H", f"--max-count={OLDER}", "--", *files, check=False) or "").split()
        for commit in dict.fromkeys([*listed, *([recorded] if recorded else [])]):
            past = self._past.setdefault(commit, _Past(self.target, commit))
            if all(_places.compare(past, cited, held).state in ("same", "moved") for cited, held in saved.items()):
                return commit
        return None

    def follow(self, state: State, saved: dict[str, Any], cited: list[str]) -> tuple[str | None, dict[str, str]]:
        """The commit that holds changed code as it was recorded, and what an entry has to cite for those of its lines that
        have other numbers now, as some came or went in them or above them."""
        commit = self.last({one: saved["code"][one] for one in state.changed}, saved.get("commit"))
        return commit, {one: now for one in state.changed if commit and one in cited and (now := self._now(one, saved["code"][one], commit))}

    def _now(self, cited: str, saved: dict[str, Any], commit: str) -> str | None:
        """The citation of the lines that these ones became since a commit, `GONE` where none is left, None where they have the same numbers."""
        file, name = _places.split(cited)
        if not (lines := _places.LINES.fullmatch(name)):
            return None
        named, was = (int(lines[1]), int(lines[2] or lines[1])), _places.compare(self._past[commit], cited, saved)
        changes = _provenance.git(self.target, "diff", "--unified=0", "--inter-hunk-context=0", "--text", "--no-ext-diff", "--no-textconv", "--no-color", "--no-renames", commit, "--", file, check=False) or ""
        first, last = _shifted(changes, *((was.place.first, was.place.last) if was.state == "moved" and was.place else named))
        if first > last:
            return GONE
        return None if (first, last) == named else f"{file}#L{first}" + (f"-L{last}" if last > first else "")


def _shifted(changes: str, first: int, last: int) -> tuple[int, int]:
    """The numbers that two lines have after the changes of a diff without context. One that was changed itself is counted
    from its end of the lines that stand there now."""
    begin, end = first, last
    for hunk in HUNK.finditer(changes):
        before, gone, after, come = (1 if one is None else int(one) for one in hunk.groups())
        stop = before + gone - 1 if gone else before
        if first > stop:
            begin += come - gone
        elif gone and first >= before:
            begin = after + min(first - before, come - 1) if come else after + 1
        if last > stop:
            end += come - gone
        elif gone and last >= before:
            end = after + come - 1 - min(stop - last, come - 1) if come else after
    return begin, end


def strayed(history: History | None, state: State | None, moved: list[str], saved: dict[str, Any] | None, cited: list[str]) -> list[str]:
    """Which of the lines that an entry cites are not the ones it was recorded for, each with where those stand now."""
    if not history or not saved or not state or state.rerun or not state.changed:
        return moved
    return [*moved, *(f"{one} is {now if now == GONE else f'now {now}'}" for one, now in history.follow(state, saved, cited)[1].items())]


def sentences(planning_dir: Path) -> dict[str, str]:
    """What the brief says of each requirement it states."""
    return _said(_storage.read_text(source)) if (source := _projects.requirement_source(planning_dir)) else {}


@functools.lru_cache(maxsize=4)
def _said(brief: str) -> dict[str, str]:  # A project's ledger asks for each of its areas.
    found = _brief.passages(brief)
    said: dict[str, list[str]] = {own: [] for passage in found for own in sorted(passage.ids)}
    for passage in found:
        for own in (passage.ids | passage.named) & said.keys():
            said[own].append(" ".join(passage.text.split()))
    return {own: " ".join(texts) for own, texts in said.items()}


def _doubled(brief: str) -> list[str]:
    """Requirements that two lines of the brief state, as two branches leave them that word the same one."""
    opened = [_brief.LABEL.match(_brief.MARKS.sub("", passage.text)) for passage in _brief.passages(brief) if passage.text[:1] != "|"]
    return [own for own, count in Counter(own for found in opened if found for own in _markdown.requirement_ids(found[1])).items() if count > 1]


def commit(target: Path) -> str | None:
    """The commit the code stands at, where Git keeps it."""
    try:
        return _provenance.commit_id(target, "HEAD")
    except ValueError:  # Git is missing.
        return None


def kept(target: Path) -> Kept:
    if not (at := commit(target)):
        return Kept(None)
    tracked, changed = (set((_provenance.git(target, *command, "--", ".", check=False) or "").split("\0")) for command in (("ls-files", "-z"), ("diff", "--relative", "--name-only", "-z", "HEAD")))
    return Kept(at, frozenset(tracked - changed))


def in_git(target: Path) -> bool:
    try:
        return bool(_provenance.repo_root(target))
    except ValueError:
        return False


def rows(folder: Path) -> list[dict[str, str]]:
    return _projects.project_manifest_rows(_storage.read_text(folder / MANIFEST)) or []


def split_name(row: dict[str, str]) -> str:
    return next(iter(_projects.SPLIT_TOKEN_RE.findall(row["split"])), "")


def manifests(target: Path) -> list[Path]:
    """Every folder in the project that holds a manifest which Git does not ignore."""
    return [target / name.parent for name in _evidence.evidence_files(target) if name.name == MANIFEST]


def folders(target: Path) -> list[Path]:
    """Every folder in the project whose manifest names areas to adopt, or that holds the record of one."""
    found = {target / name.parent.parent for name in _evidence.evidence_files(target) if name.name == _observed.RECORD}
    for folder in manifests(target):
        with contextlib.suppress(ValueError):  # Any file can have this name; whoever reads the list is told of it.
            found |= {folder} if any(map(_projects.adopts, rows(folder))) else set()
    return sorted(found)


def lost(folder: Path, known: Collection[str]) -> list[str]:
    """The folders beside the manifest with the list of an area that is none of the `known` ones."""
    return [path.name for path in _storage.entries(folder) if path.name not in known and path.is_dir() and _projects.SPLIT_TOKEN_RE.fullmatch(path.name)
            and _storage.has_record(path / "spec.md") and _observed.is_observed(_storage.read_text(path / "spec.md"))]


def misnumbered(folder: Path) -> list[str]:
    """What is wrong with the manifest's list of areas and units. Two branches that each add one give both the same number."""
    splits, errors = _plan_blocks.parse_numbered_manifest(_storage.read_text(folder / MANIFEST), "SPLIT_MANIFEST", _policy.SPLIT_RE)
    twice = next((split for at, split in enumerate(splits) if split[:2] in {other[:2] for other in splits[:at]}), None)
    if not twice:
        return [f"{MANIFEST}: {error}." for error in errors]
    free = f"{len(splits):02d}{twice[2:]}"
    return [f"{MANIFEST} has the number of {twice} twice: make it {free}, its folder and everywhere in that file, move its line and its row to the end, then run adopt record --area {free}."]


def astray(name: str) -> str:
    """What to do about one of those."""
    return f"{name} holds a list of what the code does, and no row of {MANIFEST} has it as an area. adopt area {name[3:]} puts it back."


def code_of(folder: Path, target: Path) -> Path:
    """Where the code of a list stands: a package may have its own, which is also read from the top of its repository."""
    for record in sorted(folder.glob(f"*/{_observed.RECORD}")):
        with contextlib.suppress(ValueError):  # The check says what is wrong with it.
            saved = _observed.load(record.parent)
            own = _observed.target_of(record.parent, saved)
            cited = {_places.split(one)[0] for held in saved["requirements"].values() for one in held["code"]}
            here, there = (sum((root / file).is_file() for file in cited) for root in (target, own))
            return own if there and there >= here else target
    return target


def find_folder(target: Path, given: str | None) -> Path:
    """The folder that holds the list: the one given, or the only one whose manifest names areas to adopt."""
    if given:
        folder = _storage.existing_path(given)
        if not _storage.has_record(folder / MANIFEST):
            raise ValueError(f"{folder} holds no {MANIFEST}: {BEGIN}")
        return folder
    found = folders(target)
    if len(found) == 1:
        return found[0]
    raise ValueError(f"Name one with --planning-dir: {', '.join(map(str, found))}." if found else f"This codebase has no adopted area yet: {BEGIN}")


def read(target: Path, given: str | None) -> Product:
    folder = find_folder(target, given)
    if not _storage.has_record(folder / MANIFEST):
        raise ValueError(f"{folder} holds the list of an area, but no {MANIFEST}: restore it from Git.")
    areas, waiting, planned, listed = {}, {}, set(), {}
    for row in rows(folder):
        name, spec, ids = split_name(row), folder / split_name(row) / "spec.md", set(_markdown.requirement_ids(row["requirements"]))
        if not name or not _projects.adopts(row):
            planned |= ids
        elif _storage.has_record(spec) and _observed.is_observed(_storage.read_text(spec)):
            areas[name], listed[name] = _observed.read(spec.parent), ids
        else:
            waiting[name] = _observed.spans(row["boundary"])
    source = _projects.requirement_source(folder)
    return Product(folder, code_of(folder, target), areas, waiting, source.name if source else "requirements.md", sentences(folder), planned, listed,
                   lost(folder, areas), _doubled(_storage.read_text(source)) if source else [])


def owner(way: Way, boundaries: dict[str, list[str]]) -> str | None:
    """The area whose boundary covers a way in most closely."""
    covering = [(close, name) for name, tokens in boundaries.items() for token in tokens if (close := reach(token, way))]
    return max(covering)[1] if covering else None


def area(product: Product, name: str | None, asked: list[str], odd: bool = False) -> Area:
    """The area of this name or, without one, the one that has every requirement asked for, or every `odd` row as well."""
    homes = {own: [split for split, area in product.areas.items() if own in area.behaviors or odd and any(own == row.id for row in area.odd)] for own in asked}
    if not name and asked:
        if unknown := [own for own, held in homes.items() if not held]:
            raise ValueError(f"No area has an entry for {', '.join(unknown)}.")
        name = next((split for split in product.areas if all(split in held for held in homes.values())), None)
        if not name:
            raise ValueError(f"One run takes one area, and these stand in several: {', '.join(f'{own} in {held[0]}' for own, held in homes.items())}.")
    if name in product.lost:
        raise ValueError(astray(name))
    if name not in product.areas:
        raise ValueError(f"{f'{name} is no adopted area. Name' if name else 'Name'} one with --area: {', '.join(product.areas) or 'there is none yet'}.")
    if unknown := [own for own, held in homes.items() if name not in held]:
        raise ValueError(f"{name} has no entry for {', '.join(unknown)}.")
    return product.areas[name]


def locked(target: Path, name: str) -> contextlib.AbstractContextManager[None]:
    """Hold a file that several agents may write at once: the manifest, or the record of one area."""
    return _storage.file_lock(Path(_storage.ignored_folder(str(target / ".nicodeen"), "adopt")) / name)


def rule_id(kind: str, *names: str) -> str:
    """An ID for a rule, short enough to be one."""
    slug = re.sub(r"[^a-z0-9]+", "-", "-".join(names).lower()).strip("-")
    return kind + (slug if len(slug) < 50 else f"{slug[:42].rstrip('-')}-{hashlib.sha256(slug.encode()).hexdigest()[:6]}")


def shown(path: Path, target: Path) -> str:
    """How a file or folder is named from the code's folder, above which it may stand."""
    return PurePath(os.path.relpath(path, target)).as_posix()


def guard_id(folder: Path, target: Path, name: str) -> str:
    """The ID of the rule that guards an area. Another folder than docs/product can hold an area of the same name."""
    place = shown(folder, target)
    return rule_id(GUARD, *(() if place == DEFAULT else (place,)), name)


def rule_file(target: Path, own: str) -> Path:
    """Where the rule with this ID stands, unless someone keeps another one in a file of that name."""
    path = target / _rule_sources.OWN_RULE_FOLDER / f"{own.lower()}.md"
    if path.exists() and f"**{own}** " not in _storage.read_text(path):
        raise ValueError(f"{path.relative_to(target).as_posix()} holds another rule than {own}, which would overwrite it: give that file another name.")
    return path


def write_rule(target: Path, own: str, paths: list[str], title: str, note: str, rule: str) -> Path:
    """Write a file with one rule that later plans, builds and reviews of these paths are held to."""
    path = rule_file(target, own)
    quoted = "\n".join("      - '" + one.replace("'", "''") + "'" for one in paths)
    text = f"---\nmetadata:\n  scope:\n    paths:\n{quoted}\n  actual:\n    status: active\n---\n# {title}\n\n{note}\n\n### Rules\n\n{rule}\n"
    if not path.exists() or path.read_text(encoding="utf-8") != text:
        _storage.write_bytes(path, text.encode(), new_mode=0o644)
    return path


def _edit(folder: Path, target: Path, change: Callable[[list[str], list[str], slice], None]) -> None:
    """Change the manifest's table: its lines, the names of its columns, and which lines are its rows."""
    with locked(target, "manifest"):
        text = (folder / MANIFEST).read_bytes().decode("utf-8")  # Its line ends stay as they are.
        lines = text.split("\n")
        for header, _, span in _decisions.tables(_markdown_layout.markdown_visible_lines(text)[0]):
            names = _decisions.header_names(header)
            if all(own & set(names) for own in _projects.MANIFEST_COLUMNS.values()):
                change(lines, names, slice(span.start + 2, span.stop))
                break
        else:
            raise ValueError(f"{folder / MANIFEST} has no table of Split, REQ, Depends on, Owns/boundary and Next command.")
        if "\n".join(lines) != text:
            _storage.write_bytes(folder / MANIFEST, "\n".join(lines).encode())


def _column(names: list[str], column: str) -> int:
    return next(index for index, own in enumerate(names) if own in _projects.MANIFEST_COLUMNS[column])


def _split(line: str, at: int) -> str:
    """The area or unit of a row, whose name stands in this column."""
    return next(iter(_projects.SPLIT_TOKEN_RE.findall("".join(line.strip().strip("|").split("|")[at:at + 1]))), "")


def set_cell(folder: Path, target: Path, name: str, column: str, value: str) -> None:
    """Write one cell of an area's row."""
    def change(lines: list[str], names: list[str], held: slice) -> None:
        at = _column(names, column)
        for number in range(held.start, held.stop):
            cells = lines[number].strip().strip("|").split("|")
            if len(cells) == len(names) and _split(lines[number], _column(names, "split")) == name and cells[at].strip() != value:
                cells[at] = f" {value} "
                lines[number] = f"|{'|'.join(cells)}|"

    _edit(folder, target, change)


def add_row(folder: Path, target: Path, make: Callable[[int], dict[str, str]]) -> str:
    """Add an area in the order of the numbers; `make` is given the next one and returns what stands in which column.
    Returns its name."""
    added = []

    def change(lines: list[str], names: list[str], held: slice) -> None:
        known = [*(_split(line, _column(names, "split")) for line in lines[held]), *(path.name for path in _storage.entries(folder) if _policy.SPLIT_RE.match(path.name))]
        cells = make(max((int(split[:2]) for split in known if split), default=0) + 1)
        added.append(cells["split"])
        row = f"| {' | '.join(next((cells[column] for column, own in _projects.MANIFEST_COLUMNS.items() if name in own), '') for name in names)} |"
        lines.insert(next((number for number in range(held.start, held.stop) if _split(lines[number], _column(names, "split")) > added[0]), held.stop), row)
        end = next((number for number, line in enumerate(lines) if line.strip().startswith("END_MANIFEST")), None)
        if end is None:
            raise ValueError(f"{folder / MANIFEST} has no SPLIT_MANIFEST block.")
        begin = next(number for number in range(end, -1, -1) if number == 0 or "SPLIT_MANIFEST" in lines[number]) + 1
        if added[0] not in map(str.strip, lines[begin:end]):
            lines.insert(next((number for number in range(begin, end) if lines[number].strip() > added[0]), end), added[0])

    _edit(folder, target, change)
    return added[0]
