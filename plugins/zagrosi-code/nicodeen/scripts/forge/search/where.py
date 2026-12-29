"""`where`: the few places to open first for a few words, with what each is for, the tests that prove to be about it and why it came up."""

from __future__ import annotations

import argparse
from collections import Counter
from collections.abc import Iterable, Iterator, Mapping
from concurrent.futures import ThreadPoolExecutor
from itertools import islice
import math
import os
from pathlib import Path, PurePosixPath
from typing import Any

from ..changes import changed_file as _changed_file
from ..changes import leftovers as _leftovers
from ..changes import provenance as _provenance
from ..changes import whose_files as _whose_files
from ..core import output as _output
from ..core import recognize_tests as _recognize_tests
from ..core import storage as _storage
from ..core import wording as _wording
from . import code_search as _code_search
from . import own_code as _own_code
from . import past_changes as _past_changes
from . import purpose as _purpose
from . import split_plan as _split_plan
from . import test_finder as _test_finder
from .code_search import Place, Search
from .own_code import Sources
from .request_words import COMMON, JOINING, SAID, stems
from .search_cli import THEN

NAMED = 3  # Definitions, tests and other files named with a place.
STRETCH = 120  # Lines without a definition after which another stretch of code begins.
LONGEST = 200  # Letters past which what was typed is a key or packed data and no name.
CLOSELY = 100  # Files whose definitions are read to rank them; the others are too far down to reach the top.
ALIKE = .3  # How much of the words an older change has to share to be a reason.
SUBJECT = 100  # Characters of its subject that are shown.


def looked_for(words: str) -> dict[str, str]:
    """The words as the names in code hold them, each with how it was typed. Common ones count only where there are hardly any others: in
    `sync release version` all three say what is meant."""
    found = {stem: name for name in SAID.findall(words) if len(name) <= LONGEST for stem in stems(name)}
    telling = [stem for stem in found if stem not in COMMON]
    telling = telling if len(telling) > 1 else [stem for stem in found if stem not in JOINING]
    return {stem: found[stem] for stem in telling} or found


def _stretches(path: str, text: str) -> Iterator[tuple[int, str, int, list[str]]]:
    """A file from one definition to the next, each with the comments above it: the line where the definition stands, counted from 1, its name,
    the line where the stretch begins, and its lines."""
    lines, suffix = text.split("\n"), PurePosixPath(path).suffix.lower()
    bare, notes, _ = _changed_file.lex_lines(lines, suffix)
    begins = [(0, 0, "")]
    for number, line in enumerate(bare):
        name, value = _code_search.defined(line)
        if name and not value:
            begins.append((_split_plan.above(bare, notes, number, begins[-1][1], suffix), number, name))
        elif number - begins[-1][0] == STRETCH:
            begins.append((number, number, ""))
    for (first, number, name), (end, *_) in zip(begins, [*begins[1:], (len(lines),)]):
        yield number + 1, name, first + 1, lines[first:end]


def _start(path: str, text: str, weights: Mapping[str, float]) -> tuple[int, list[str]]:
    """The line to start reading from, the first of those that say as much, and the definitions whose names hold the words."""
    best, line, named = 0., 1, []
    for number, name, first, lines in _stretches(path, text):
        said, own = _code_search.count("\n".join(lines), weights), {*stems(name)} & weights.keys()
        score = math.fsum(weights[word] * (1. if word in own else times / (times + _code_search.REPEATS)) for word, times in said.items())
        if own:
            named.append((-math.fsum(weights[word] for word in own), number, name))
        if score > best:
            best, line = score, number if name else next(at for at, text in enumerate(lines, first) if _code_search.count(text, weights))
    return line, list(dict.fromkeys(name for *_, name in sorted(named)))


def _defines(path: str, text: str, named: Iterable[str]) -> list[str]:
    """What a file defines, those `named` first, then what others can use, from the outside in."""
    names: dict[str, tuple[bool, int, bool]] = {}
    for line in _changed_file.lex_lines(text.split("\n"), PurePosixPath(path).suffix.lower())[0]:
        name, value = _code_search.defined(line)
        if name and not value:
            names.setdefault(name, (name[0] == "_", len(line) - len(line.lstrip()), not name[0].isupper()))
    return list(dict.fromkeys([*named, *sorted(names, key=names.__getitem__)]))


def _also(root: Path, sources: Sources, finder: _test_finder.Tests, words: Mapping[str, str]) -> list[str]:
    """Other files that are named so: documents, settings, and code that is called like a test."""
    found = []
    for path in sources.names.keys() - sources.hidden:
        if not (_whose_files.is_code(path) or _recognize_tests.is_test_path(f"{PurePosixPath(path).parent}/x") or _whose_files.TRIES.search(path)):
            named = _code_search.named(PurePosixPath(path).name)
            if held := sum(word in named for word in words):
                found.append((-held, path.count("/"), path))
    return list(islice((path for *_, path in sorted(found) if os.path.isfile(root / path) and not finder.tries(path)), NAMED))


def _search(sources: Sources, rough: Search, words: Mapping[str, str], before: Mapping[str, float]) -> tuple[Search, list[Place]]:
    """The same search with the most promising files looked at closely, and those in their order."""
    close = {place.path for _, place in islice(rough.guided(words, before), CLOSELY)}
    exact = [_code_search.place(place.path, sources.code[place.path], words, closely=True) if place.path in close else place for place in rough.places]
    search = Search(exact, rough.count - len(exact), round(rough.length * rough.count) - sum(place.size for place in rough.places))
    return search, [place for _, place in search.guided(words, before) if place.path in close]


def answer(root: Path, text: str, most: int) -> dict[str, Any]:
    words = looked_for(text)
    if not words:
        raise ValueError("Give the words to look for, such as: where invoice reminder")
    with ThreadPoolExecutor() as pool:
        reading = pool.submit(lambda: _past_changes.Past(_past_changes.read(root)))
        sources, rough = _own_code.holding(root, words, lambda: [path for path, _ in Counter(reading.result().like(words)).most_common(CLOSELY)])
    past = reading.result()
    before = past.like(words)
    search, ranked = _search(sources, rough, words, before)
    first, then = ranked[:most], ranked[most:most + THEN]
    weights = {word: search.rarity(len(search.by_word.get(word, ()))) for word in words}
    asked: dict[str, tuple[float, int]] = {}
    for age, share in past.alike(words).items():
        for file in past.commits[age].files:
            asked[file.now] = max(asked.get(file.now, (0., 0)), (share, -age))
    shown = {place.path: sources.code[place.path] for place in first}
    # A link to a file is no other file of its name.
    finder, places = _test_finder.Tests(root, {name: raw for name, raw in sources.names.items() if sources.unread.get(name) != _own_code.LINK}), []
    covered = finder.of(shown, NAMED)
    for place in first:
        text = shown[place.path]
        line, named = _start(place.path, text, weights)
        role = _purpose.purpose(place.path, text)
        why = [f"defines {_wording.some(named, NAMED)}"] if named and role else []
        share, age = asked.get(place.path, (0., 0))
        why += [f"changed for: {_wording.brief(past.commits[-age].subject, SUBJECT)}"] if share >= ALIKE else []
        for how, held in (("says", place.said), ("is named after", place.named)):
            told = dict.fromkeys(words[word] for word in words if word in held)
            why += [f"{how} {', '.join(told)}"] if told and len(why) < (2 if held is place.said else 1) else []
        if not role and (defines := _defines(place.path, text, named)):
            role = f"It defines {_wording.some(defines, NAMED + 1)}."
        places.append({"path": place.path, "line": line, "bytes": place.size, "role": role, "why": why, "tests": covered[place.path]})
    return {"success": True, "root": str(root), "words": list(dict.fromkeys(words.values())), "places": places,
            "then": [{"path": place.path, "line": _start(place.path, sources.code[place.path], weights)[0]} for place in then],
            "more": max(0, len(rough.places) - len(first) - len(then)), "also": _also(root, sources, finder, words),
            "gaps": _leftovers.few(sorted(finder.gaps) + sources.not_read, NAMED) + ([] if places else sources.no_code)}


def _text(report: dict[str, Any]) -> list[str]:
    if not report["success"]:
        return [report["error"]]
    lines = []
    for place in report["places"]:
        lines += [f"{place['path']}:{place['line']}  {place['role']}".rstrip(), f"    {'; '.join(place['why'])}"]
        lines += [f"    tests: {', '.join(place['tests'])}"] if place["tests"] else []
    if not lines:
        lines = [f"Found no code that says {', '.join(report['words'])}. Try the words its names would use."]
    lines += ["After those: " + ", ".join(f"{place['path']}:{place['line']}" for place in report["then"])] if report["then"] else []
    lines += [f"About {_wording.plural(report['more'], 'more file')} with some of these words"] if report["more"] else []
    lines += [f"Also named so: {', '.join(report['also'])}"] if report["also"] else []
    lines += [f"These paths start at {report['root']}."] if report["places"] and Path(report["root"]) != Path.cwd() else []
    return lines + [f"Not looked at: {gap}" for gap in report["gaps"]]


def run(args: argparse.Namespace) -> int:
    try:
        report = answer(_provenance.repo_root(_storage.resolve_path(args.target_dir)), " ".join(args.words), args.limit)
    except (OSError, ValueError) as exc:
        report = {"success": False, "error": str(exc)}
    return _output.print_json(_wording.shown(report), 0 if report["success"] else 1, text=_text)
