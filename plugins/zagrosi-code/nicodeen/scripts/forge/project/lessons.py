"""Check the lessons a project keeps for its agents: `.nicodeen/lessons.md` and the files in `.nicodeen/lessons/`.

A Forge-era `.forge` folder is read alike. Each file keeps its caps and the store grows by adding files. An entry may
open with `id:`, `level:`, `paths:` and `superseded_by:` lines that make it a rule; one without `level` stays advisory.
"""

from __future__ import annotations

import codecs
import difflib
import os
import re
import stat
from dataclasses import dataclass
from pathlib import Path
from typing import Any
import unicodedata

from ..core import markdown_layout as _markdown_layout
from ..core import policy as _policy
from ..core import storage as _storage
from ..core import wording as _wording
from . import rule_globs as _rule_globs
from . import rule_sources as _rule_sources
from .rule_limits import LESSON_BYTES, LESSON_ENTRIES, LEVELS

# DEC-003: a Forge-era target keeps its lessons in `.forge`; receipts ignore the store's files.
PATHS = tuple(f"{state}/lessons.md" for state in _policy.STATE_DIRS)
FOLDERS = tuple(f"{state}/lessons" for state in _policy.STATE_DIRS)
FIELDS = ("applies_when", "retire_when")
# Rule fields count only in the `name: value` lines directly under the title, so prose further down never parses
# as one.
RULE_FIELDS = ("id", "level", "paths", "superseded_by")
FIELD_NAMES = (*RULE_FIELDS, *FIELDS)
FIELD_LINE = re.compile(r"([a-z_]+):(.*)")
# A field written another way, in capitals, with hyphens or misspelled, never counts, so it warns.
LOOSE_FIELD = re.compile(r"[ \t]*([A-Za-z][A-Za-z_-]*)[ \t]*:")
WHEN = re.compile(r"applies_when:[ \t]*(\S.*)")
# Words that a title may gain or lose and still say the same.
FILLER = frozenset("a all always an and any are as at be each every for in is it its of on or our the their this to with your".split())
FULL = ("Move whole entries from each file over a cap into another .md file directly in {folder}/, such as one named "
        "for the area their paths cover, and retire entries whose retire_when holds; the store has no total cap.")


def is_lesson_path(relative: str) -> bool:
    """Whether a target-relative POSIX path names a file the store reads: a `lessons.md`, or a `*.md` file directly
    in a `lessons/` folder, of either state folder, whose name does not start with a dot, as an editor's lock file's
    or a copied file's metadata does. The store lists its files by this test, so receipts skip exactly what it
    reads."""
    folder, _, name = relative.rpartition("/")
    return relative in PATHS or (folder in FOLDERS and name.lower().endswith(".md") and not name.startswith("."))


@dataclass
class _File:
    """One file of the store: its path, its size as the cap counts it, why it fails, its text (None when it cannot
    be used, its last problem saying why), its entries and its own warnings."""
    path: str
    size: int
    problems: list[str]
    text: str | None
    entries: list[dict[str, Any]]
    warnings: list[str]


@dataclass
class _Store:
    """What reports name (`lessons.md`, else the folder), the state folder's `lessons/`, each file in reading order,
    what could not be read with the problem saying why, and a warning for each subfolder whose lessons never load."""
    name: str
    folder: str
    files: list[_File]
    unread: list[tuple[str, str]]
    warnings: list[str]


def _kept(target_dir: Path, name: str, folder: bool) -> bool:
    """Whether a state folder keeps this part of the store: `lessons.md` as a file, or a `lessons/` folder holding a
    lesson file, so an empty folder, or one left with other files, keeps nothing. A link counts without being
    followed, so reading it reports the link, and so does a path that cannot be checked, so reading it reports why
    on every Python version."""
    path = target_dir / name
    try:
        mode = path.lstat().st_mode
        if stat.S_ISLNK(mode):
            return True
        if not folder:
            return stat.S_ISREG(mode)
        if not stat.S_ISDIR(mode):
            return False
        with os.scandir(path) as listing:
            return any(is_lesson_path(f"{name}/{entry.name}") and not entry.is_dir(follow_symlinks=False)
                       for entry in listing)
    except (FileNotFoundError, NotADirectoryError):
        return False
    except OSError:
        return True


def _held(target_dir: Path) -> list[tuple[str, str, list[str]]]:
    """Each state folder keeping `lessons.md` or a `lessons/` folder with a lesson file, with its `lessons/` folder
    and what it keeps of the two."""
    found = []
    for state, file, folder in zip(_policy.STATE_DIRS, PATHS, FOLDERS):
        if items := [name for name, kind in ((file, False), (folder, True)) if _kept(target_dir, name, kind)]:
            found.append((state, folder, items))
    return found


def _listed(target_dir: Path, folder: str) -> tuple[list[str], list[tuple[str, str]], list[str]]:
    """The store's files in the folder by name, links included so each is refused on its own; the folder itself when
    it cannot be read, with why; and each subfolder, whose files are never read. Nothing in the folder is followed."""
    try:
        if _rule_sources._linked(target_dir, folder):
            return [], [(folder, f"{folder} is reached through a symbolic link.")], []
        with os.scandir(target_dir / folder) as listing:
            children = sorted((f"{folder}/{entry.name}", entry.is_dir(follow_symlinks=False)) for entry in listing)
    except OSError as error:
        return [], [(folder, f"{folder} cannot be read: {error.strerror or error}.")], []
    return ([relative for relative, subfolder in children if not subfolder and is_lesson_path(relative)], [],
            [relative for relative, subfolder in children if subfolder])


def _subfolders(target_dir: Path, folder: str) -> list[str]:
    """The subfolders of a `lessons/` folder the store does not list, as it lists none holding no lesson file; none
    when the path is missing or is not a folder."""
    try:
        if not stat.S_ISDIR((target_dir / folder).lstat().st_mode):
            return []
    except OSError:
        return []
    return _listed(target_dir, folder)[2]


def _read(target_dir: Path, name: str, most: int | None = None) -> _File:
    """One file of the store, never read when it is over `most` bytes on disk."""
    def refused(problem: str) -> _File:
        return _File(name, 0, [problem], None, [], [])

    path = target_dir / name
    try:
        # A link, as the file or as a folder holding it, could read outside the target.
        if _rule_sources._linked(target_dir, name):
            return refused(f"{name} is reached through a symbolic link.")
        info = path.stat()
        # A pipe or device could block the read or never end it.
        if not stat.S_ISREG(info.st_mode):
            return refused(f"{name} is not a regular file.")
        # As with other rule sources, rules skip a file this large without reading it.
        if most is not None and info.st_size > most:
            return _File(name, info.st_size, [f"it is over {most // 1024} KiB."], None, [], [])
        data = path.read_bytes()
    except OSError as error:
        return refused(f"{name} cannot be read: {error.strerror or error}.")
    # Count the bytes every checkout shares: no byte order mark, LF line endings.
    data = data.removeprefix(codecs.BOM_UTF8).replace(b"\r\n", b"\n")
    problems = []
    if len(data) > LESSON_BYTES:
        problems.append(f"{name} has {len(data)} bytes; the cap is {LESSON_BYTES}. Retire or merge entries.")
    try:
        text: str | None = data.decode("utf-8")
    except UnicodeDecodeError:
        text = None
        problems.append(f"{name} is not UTF-8 text.")
    return _File(name, len(data), problems, text, [], [])


def _store(target_dir: Path, most: int | None = None) -> _Store | None:
    """Every file of the store not over `most` bytes, read and parsed with entry ids unique across it, and a warning
    for each subfolder of either state folder's `lessons/`; None when neither keeps `lessons.md`, a lesson file in
    `lessons/` or a subfolder there."""
    held = _held(target_dir)
    if held:
        (state, folder, items), *others = held
    else:
        # No lesson loads, yet the lessons gate still says why a subfolder's lessons never do.
        folder = next((folder for folder in FOLDERS if _subfolders(target_dir, folder)), "")
        if not folder:
            return None
        state, items, others = "", [folder], []
    name = items[0]
    if others:
        # Only one state folder's lessons are read, so the other's would be hidden.
        other_state, _, (other, *_) = others[0]
        problem = (f"{other} and {name} both exist; merge them into {name}." if other in PATHS and name in PATHS
                   else f"{other} and {name} both exist; move the lessons in {other_state} into {state}.")
        return _Store(name, folder, [], [(name, problem)], [])
    names, unread, nested = _listed(target_dir, folder) if folder in items else ([], [], [])
    nested += [relative for other in FOLDERS if other not in items for relative in _subfolders(target_dir, other)]
    warnings = [f"{relative} is a folder inside {relative.rpartition('/')[0]}, so its files are never read; move each "
                f"lesson that should load directly into {folder}." for relative in nested]
    files = [_read(target_dir, file, most) for file in ([name] if name in PATHS else []) + names]
    owners: dict[str, tuple[str, str]] = {}
    for file in files:
        if file.text is not None:
            file.entries, file.warnings = _entries(file.text, file.path, owners)
    return _Store(name, folder, files, unread, warnings)


def _meant(name: str) -> str | None:
    """The field a name written another way stands for, in capitals, with hyphens or misspelled; None for prose."""
    plain = name.casefold().replace("-", "_")
    return plain if plain in FIELD_NAMES else next(iter(difflib.get_close_matches(plain, FIELD_NAMES, 1, 0.8)), None)


def _misnamed(title: str, name: str, line: int, meant: str) -> str:
    if name.casefold() == meant:
        return (f"Lesson '{title}' has {name}: on line {line}, which does not count; write {meant}: in lowercase at "
                "the start of the line.")
    return (f"Lesson '{title}' has {name}: on line {line}, which does not count; if it means {meant}:, write that "
            "in lowercase at the start of the line.")


def _fields(title: str, lines: list[str], title_line: int) -> tuple[dict[str, str], list[str], list[str]]:
    """An entry's rule fields, the defects that make them unusable, and warnings for field lines too far down."""
    fields: dict[str, str] = {}
    defects: list[str] = []
    warnings: list[str] = []
    leading = True
    for offset, line in enumerate(lines, 1):
        match = FIELD_LINE.fullmatch(line)
        if match is None or match[1] not in FIELD_NAMES:
            loose = LOOSE_FIELD.match(line)
            meant = _meant(loose[1]) if loose else None
            if loose and meant:
                warnings.append(_misnamed(title, loose[1], title_line + offset, meant))
            # A field written another way still reads as one, so the fields after it stay directly under the title.
            leading = leading and (match is not None or meant is not None)
            continue
        if match[1] not in RULE_FIELDS:
            continue
        name, value = match[1], match[2].strip(" \t")
        if not leading:
            warnings.append(f"Lesson '{title}' has {name}: on line {title_line + offset}, below its opening lines, "
                            "so it does not count; move it directly under the title.")
        elif name in fields:
            defects.append(f"Lesson '{title}' repeats {name}.")
        else:
            fields[name] = value
            if not value:
                defects.append(f"Lesson '{title}' has an empty {name}.")
    if (value := fields.get("id")) and not _rule_sources.ID.fullmatch(value):
        defects.append(f"Lesson '{title}' has id {value!r}; use at most 64 letters, digits, '.', '_' or '-', "
                       "starting with a letter or digit.")
    if value := fields.get("level"):
        level = " ".join(value.upper().split())
        if level not in LEVELS:
            defects.append(f"Lesson '{title}' has level {value!r}; use MUST, MUST NOT, SHOULD or SHOULD NOT.")
        elif "id" not in fields:
            defects.append(f"Lesson '{title}' has a level but no id.")
        fields["level"] = level
    for pattern in _patterns(fields):
        if problem := _rule_globs.pattern_problem(pattern):
            defects.append(f"Lesson '{title}' has paths entry {pattern!r}, which {problem}.")
    return fields, defects, warnings


def _patterns(fields: dict[str, str]) -> list[str]:
    return [item.strip() for item in fields["paths"].split(",")] if fields.get("paths") else []


def _entries(text: str, name: str, owners: dict[str, tuple[str, str]]) -> tuple[list[dict[str, Any]], list[str]]:
    """Each entry under a `##` heading: its title, title line, text, rule fields, problems, the defects among them
    and warnings; and the file's own warnings. `owners` maps each id the store has read to its lesson and file.

    HTML comments and fenced or indented code never start an entry or give one a field; an entry's text keeps its
    code examples and leaves out comments, which hold disabled text. What is said about an entry of a folder file
    starts with that file's name."""
    entries: list[dict[str, Any]] = []
    prefix = "" if name in PATHS else f"{name}: "
    shown = [line.rstrip() for line in _markdown_layout.LINE_ENDING.split(_markdown_layout.visible_markdown(text))]
    visible, warnings = _rule_sources.visible_lines(name, text)
    headings = [(index, heading[1]) for index, line in enumerate(visible)
                if (heading := _markdown_layout.atx_heading(line)) and heading[0] == 2]
    for (start, title), end in zip(headings, [*(index for index, _ in headings[1:]), len(visible)]):
        rest = visible[start + 1:end]
        fields, defects, notes = _fields(title, rest, start + 1)
        if (identifier := fields.get("id")) and identifier in owners:
            owner, source = owners[identifier]
            defects.append(f"Lesson '{title}' repeats the id {identifier!r} of lesson '{owner}'"
                           f"{'' if source == name else f' in {source}'}.")
        elif identifier:
            owners[identifier] = (title, name)
        lacks = [field for field in FIELDS if not any(re.match(rf"{field}:[ \t]*\S", line) for line in rest)]
        missing = [f"Lesson '{title}' lacks {field}." for field in lacks]
        when = next((match[1].strip() for line in rest if (match := WHEN.match(line))), "")
        entries.append({"title": title, "line": start + 1, "text": "\n".join([title, *shown[start + 1:end]]).strip(),
                        "fields": fields, "when": when, "lacks": lacks,
                        "problems": [prefix + problem for problem in missing + defects],
                        "defects": defects, "warnings": [prefix + note for note in notes]})
    return entries, warnings


def check(target_dir: Path) -> dict[str, Any] | None:
    """Report each file's and entry's problems and each exceeded cap; None when the target keeps no lessons file and
    no `lessons/` folder holding a lesson file or a subfolder. A store of `lessons.md` alone gives the report it
    always has; one with folder files adds `files`."""
    store = _store(target_dir)
    if store is None:
        return None
    problems = [problem for _, problem in store.unread]
    warnings: list[str] = []
    listed, full = [], False
    for file in store.files:
        problems.extend(file.problems)
        if len(file.entries) > LESSON_ENTRIES:
            problems.append(f"{file.path} has {len(file.entries)} entries; the cap is {LESSON_ENTRIES}. "
                            "Retire or merge entries.")
        full = full or len(file.entries) > LESSON_ENTRIES or file.size > LESSON_BYTES
        warnings += [*file.warnings, *(warning for entry in file.entries for warning in entry["warnings"])]
        problems.extend(problem for entry in file.entries for problem in entry["problems"])
        listed.append({"path": file.path, "entries": len(file.entries), "bytes": file.size})
    warnings += store.warnings
    return {"path": store.name, "entries": sum(item["entries"] for item in listed),
            "bytes": sum(item["bytes"] for item in listed),
            **({"files": listed} if any(item["path"] not in PATHS for item in listed) else {}),
            "problems": problems, "success": not problems, **({"warnings": warnings} if warnings else {}),
            **({"next_action": FULL.format(folder=store.folder)} if full else {})}


def _governing(target_dir: Path) -> tuple[list[tuple[dict[str, Any], dict[str, Any]]], list[str], int]:
    """Each entry that governs, advisory ones included, as rule sources describe rules and as parsed; why any file or
    entry was skipped; and how many files were read. A subfolder of `lessons/` is the lessons gate's warning alone:
    it holds no lesson either reads."""
    store = _store(target_dir, _rule_sources.MAX_BYTES)
    if store is None:
        return [], [], 0
    found: list[tuple[dict[str, Any], dict[str, Any]]] = []
    warnings = [f"{name} is skipped: {problem}" for name, problem in store.unread]
    read = 0
    for file in store.files:
        if file.text is None:
            warnings.append(f"{file.path} is skipped: {file.problems[-1]}")
            continue
        read += 1
        warnings.extend(file.warnings)
        for entry in file.entries:
            warnings.extend(entry["warnings"])
            fields = entry["fields"]
            if entry["defects"]:
                warnings.append(f"{file.path}: lesson '{entry['title']}' is skipped until the lessons gate's "
                                "problems with it are fixed.")
            elif "superseded_by" not in fields:
                paths = _patterns(fields)
                found.append(({"id": fields.get("id"), "level": fields.get("level"), "title": entry["title"],
                               "text": entry["text"], "source": file.path, "line": entry["line"],
                               "root": "" if paths else None, "paths": paths}, entry))
    return found, warnings, read


def rules(target_dir: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """The entries that govern, advisory ones included, as rule sources describe rules; and why any was skipped."""
    governing, warnings, _ = _governing(target_dir)
    return [rule for rule, _ in governing], warnings


def loadable(target_dir: Path) -> tuple[list[dict[str, Any]], list[str], int]:
    """The lessons `lessons select` may load, in reading order: each governing entry as `rules` gives it, with its
    `applies_when`; why any file or entry was skipped; and how many files were read. An entry that lacks
    `applies_when` or `retire_when` still governs as a rule, as it always has, but never loads as a lesson."""
    governing, warnings, read = _governing(target_dir)
    warnings += [f"{rule['source']}: lesson '{rule['title']}' never loads: it lacks {' and '.join(entry['lacks'])}."
                 for rule, entry in governing if entry["lacks"]]
    return ([{**rule, "applies_when": entry["when"]} for rule, entry in governing if not entry["lacks"]],
            warnings, read)


def _sense(title: str) -> list[str]:
    """The words of a title that carry it, in order: two lessons that share them say the same."""
    return [word.removesuffix("s") for word in re.findall(r"\w+", title.casefold()) if word not in FILLER]


def _unfit(words: str) -> str | None:
    """Why these words may not enter a file that a project shares and terminals print."""
    from ..core import redaction as _redaction

    if (plain := _redaction.redact(words)) != words:
        return f"This looks like it holds a secret, and lessons are shared with the project: {_wording.brief(plain, 200)}"
    if any(unicodedata.category(char) == "Cc" and char not in "\n\t" for char in words):
        return "This holds control characters, which a terminal would act on; leave them out."
    return None


def add(target_dir: Path, title: str, *, file: str | None = None, text: str = "", **fields: str | None) -> dict[str, Any]:
    """Write one entry at the end of `lessons.md`, or of `lessons/FILE.md`, once the store would load it. Raises for
    one that is said already, would not parse, holds a secret, or would take the file over its caps, and then leaves the store as it is."""
    state = next((state for state, _, _ in _held(target_dir)), _policy.STATE_DIRS[0])
    name = f"{state}/lessons/{file.removesuffix('.md')}.md" if file else f"{state}/lessons.md"
    if file and (not _rule_sources.ID.fullmatch(file) or not is_lesson_path(name)):
        raise ValueError(f"{file!r} cannot name a lessons file; use letters, digits, '-', '_' or '.', such as jobs.")
    title, text = " ".join(title.split()), text.replace("\r\n", "\n").strip()
    if not _sense(title):
        raise ValueError("Give the lesson a title that says what to do.")
    given = [f"{field}: {' '.join(value.split())}" for field in FIELD_NAMES if (value := fields.get(field))]
    if problem := _unfit("\n".join([title, *given, text])):
        raise ValueError(problem)
    # Two runs at once would each write what they read, and lose the other's lesson. Git ignores the lock in this folder, and receipts skip it.
    with _storage.file_lock(Path(_storage.ignored_folder(str(target_dir / state), "briefs")) / "lessons"):
        store = _store(target_dir)
        if store and store.unread:
            raise ValueError(store.unread[0][1])
        files = {item.path: item for item in store.files} if store else {}
        likeness = sorted(((difflib.SequenceMatcher(None, title.casefold(), entry["title"].casefold()).ratio(), item.path, entry)
                           for item in files.values() for entry in item.entries), key=lambda row: -row[0])
        if same := next((f"{path}:{entry['line']} {entry['title']}" for _, path, entry in likeness if _sense(entry["title"]) == _sense(title)), None):
            raise ValueError(f"The lessons already say this; edit that entry instead: {_wording.shown(same)}")
        near = [f"{path}:{entry['line']} {entry['title']}" for score, path, entry in likeness if score >= 0.5][:3]
        kept = files.get(name)
        if kept and (kept.text is None or kept.problems):
            raise ValueError(kept.problems[-1])
        before = (kept.text or "").rstrip() if kept else ""
        added = "\n".join([f"## {title}", *given, *(["", text] if text else [])]) + "\n"
        after = f"{before}\n\n{added}" if before else added
        owners = {entry["fields"]["id"]: (entry["title"], path) for path, item in files.items() if path != name
                  for entry in item.entries if "id" in entry["fields"]}
        entries, _ = _entries(after, name, dict(owners))
        # A code block or comment left open would swallow whatever lesson comes after this one.
        following, _ = _entries(f"{after}\n## Next\n", name, owners)
        if [len(entries), len(following)] != [count := (len(kept.entries) if kept else 0) + 1, count + 1] or entries[-1]["title"] != title:
            raise ValueError("The lesson must read as one entry: a plain title, no heading in its text, and no comment or code block left open in it or before it.")
        if problems := entries[-1]["problems"] + entries[-1]["warnings"]:
            raise ValueError(" ".join(problems))
        if len(entries) > LESSON_ENTRIES or len(after.encode()) > LESSON_BYTES:
            raise ValueError(f"{name} is full. {FULL.format(folder=f'{state}/lessons')}")
        path = target_dir / name
        path.parent.mkdir(parents=True, exist_ok=True)
        # What the file holds stays as it is, down to its byte order mark and line endings.
        held = path.read_bytes().rstrip() if before else b""
        ending = b"\r\n" if b"\r\n" in held else b"\n"
        _storage.write_bytes(path, held + (ending * 2 if held else b"") + added.encode().replace(b"\n", ending))
        return _wording.shown({"success": True, "path": name, "line": entries[-1]["line"], "text": entries[-1]["text"], "near": near})
