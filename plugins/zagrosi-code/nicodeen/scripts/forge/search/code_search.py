"""Rank the files of a project for a few words: as a plain search would, and by names, definitions and past changes."""

from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Collection, Iterable, Iterator, Mapping
from dataclasses import dataclass
import functools
import heapq
import math
import re

from ..changes import leftover_comments as _leftover_comments
from ..pull_requests import merge_loss as _merge_loss
from .request_words import NAME, spellings, stem, stems

JOINED = 5  # Letters past which a word is also looked for in two parts, such as `rate_limit` for `ratelimit`.
MOST = 50  # Mentions of one word that count; a file that repeats it further says no more.
# How much a word counts in a file's name and in the name of something it defines, next to one mention in its text.
IN_NAME, DEFINES = 5, 2
REPEATS, LENGTH = 1.2, .3  # How soon more mentions stop to count, and how much a long file has to say a word more often.
CALLED = 2  # How much more a word counts in the name of a file that is called just so. Of 4,796 changes in 17 projects `where` found 92 more by it.
WORD = re.compile(_leftover_comments.WORD.pattern.encode())
# What makes a function of a value in JavaScript.
FUNCTION = re.compile(r"=\s*(?:async\s*)?(?:function\b|\([^()]*(?:\([^()]*\)[^()]*)*(?:\)\s*(?::[^=]+)?=>|$)|[\w$]+\s*=>|(?:[\w$]+\.)?(?:memo|forwardRef|lazy|observer|styled|defineComponent)\b)")
CALLS = re.compile(r"=>|\bfunction\b")  # With more brackets opened than closed, such a line hands a function to the one it names.
MARKED = re.compile(r"(\s*)(?:@(?!include\b)[\w.:]+(?:\((?:[^()]|\([^()]*\))*\))?\s+)+(?=\w)")  # Annotations on the line of what they are for.
QUERY = re.compile(r":not\(|\b(?:and|or|not)\s+\(")  # In a style sheet, which defines nothing by that, unlike `def not(other)`.
STYLES = frozenset({".css", ".scss", ".sass", ".less"})  # Style sheets, whose rules have no names that say what hangs together.
HALF = .3  # How alike an older change is that counts for half of what the words do.


@dataclass(frozen=True, eq=False)
class Place:
    """What a search can come up with: a file, or a part that it would split into."""
    path: str
    size: int
    said: Mapping[str, int]
    named: frozenset[str]
    defines: Mapping[str, int]


INNER = re.compile(r"(?:(?:::|\.)(\w+))+")


def defined(line: str) -> tuple[str, bool]:
    """The name that a line defines, or "", and whether it is only a value. `const save = (…) => {` defines a function, and `useEffect(() => {` calls one."""
    marked = MARKED.match(line) if "@" in line else None
    name, value = _merge_loss.defined(marked[1] + line[marked.end():] if marked else line)
    if name in ("and", "or", "not") and QUERY.search(line):
        return "", False
    if name and not value and CALLS.search(line.partition("(")[2]) and line.count("(") > line.count(")"):
        return "", False
    if name and (inner := INNER.match(line.partition(name)[2])):  # In `class Till::Desk` and `fun String.openTill()` it stands behind what it belongs to.
        name = inner[1]
    return name, value and not FUNCTION.search(line)


def count(text: str, wanted: Collection[str]) -> Counter[str]:
    """How often a text says each of the `wanted` stems."""
    said: Counter[str] = Counter()
    for name, times in Counter(NAME.findall(text)).items():
        for word in stems(name):
            if word in wanted:
                said[word] += times
    return said


@functools.lru_cache(maxsize=None)
def _stem(word: bytes) -> str:
    return stem(word.decode().lower())


def counted(data: bytes, wanted: Iterable[str]) -> dict[str, int]:
    """What `count` comes to for a file with a few words, many times faster: only the names around each are looked at."""
    lower, joined = data.lower(), None
    said: Counter[str] = Counter()
    for asked in wanted:
        if not asked.isascii():
            said[asked] = count(data.decode("utf-8", "replace"), {asked})[asked]
            continue
        for key in map(str.encode, spellings(asked)):
            at = lower.find(key)
            while at >= 0:
                # A word begins after what is no letter, and in the middle of a name with a capital.
                before, first = data[at - 1:at] if at else b"", data[at:at + 1]
                if not before.isalpha() if first.islower() else not before.isupper() or data[at + 1:at + 2].islower():
                    if word := WORD.match(data, at):
                        after = WORD.match(data, word.end())
                        said[asked] += _stem(word[0]) == asked or bool(after) and _stem(word[0] + after[0]) == asked
                at = lower.find(key, at + len(key))
            if len(asked) > JOINED:
                joined = lower.replace(b"_", b"") if joined is None else joined
                said[asked] += max(0, joined.count(key) - lower.count(key))
    return +said


def place(path: str, text: str, wanted: Collection[str], *, closely: bool = False) -> Place:
    """A file as a search sees it, and looked at `closely` with what it defines, which takes much longer."""
    said = count(text, wanted)
    defines: Counter[str] = Counter()
    if said and closely:
        for line in text.split("\n"):
            if name := defined(line)[0]:
                defines.update(word for word in stems(name) if word in wanted)
    return Place(path, len(text.encode()), said, named(path), defines)


@functools.lru_cache(maxsize=None)
def named(path: str) -> frozenset[str]:
    """The words in a file's path, without its ending."""
    return frozenset(word for name in NAME.findall(path.rpartition(".")[0]) for word in stems(name))


Key = tuple[float | str, ...]


class Ranked:
    """Places in their order, which is worked out only as far as somebody reads on: most of the thousands that hold a word are never opened."""

    def __init__(self, rows: list[tuple[Key, Place]]):
        self.rest, self.read = rows, []
        heapq.heapify(rows)

    def __len__(self) -> int:
        return len(self.read) + len(self.rest)

    def __iter__(self) -> Iterator[tuple[Key, Place]]:
        for at in range(len(self)):
            if at == len(self.read):
                self.read.append(heapq.heappop(self.rest))
            yield self.read[at]


class Search:
    """The places of a project by the words they hold. Those that hold none may be given by their number and size alone."""

    def __init__(self, places: Iterable[Place], others: int = 0, size: int = 0):
        self.places = list(places)
        self.by_path = {place.path: place for place in self.places}
        self.count = len(self.places) + others
        self.by_word: dict[str, list[tuple[Place, int, bool, int]]] = defaultdict(list)
        for place in self.places:
            for word, said in place.said.items():
                self.by_word[word].append((place, said, word in place.named, place.defines.get(word, 0)))
            for word in place.named - place.said.keys():
                self.by_word[word].append((place, 0, True, 0))
        self.length = (sum(place.size for place in self.places) + size) / max(1, self.count) or 1.

    def rarity(self, held: int) -> float:
        """What a word says about the places that hold it, by their number."""
        return math.log(1 + (self.count - held + .5) / (held + .5))

    def _held(self, word: str, own: Mapping[str, Place]) -> list[tuple[Place, int, bool, int]]:
        """The places that hold a word, how often they say it, whether their name does, and how many definitions. What `own` holds of a file does
        not count."""
        held = self.by_word.get(word, [])
        if any(word in brought.said or word in brought.named for brought in own.values()):
            held = [(place, said - brought.said.get(word, 0), name and word not in brought.named, defines - brought.defines.get(word, 0))
                    if (brought := own.get(place.path)) else (place, said, name, defines) for place, said, name, defines in held]
            held = [item for item in held if item[1] > 0 or item[2]]
        return held

    def plain(self, words: Iterable[str], own: Mapping[str, Place] = {}) -> Ranked:
        """What searching for each word and putting the results together comes to: the places with most of the words first, then those named
        after them, then those that say them most."""
        found: dict[Place, list[int]] = {}
        for word in words:
            for place, said, name, _ in self._held(word, own):
                tally = found.get(place)
                if tally is None:
                    tally = found[place] = [0, 0, 0]
                tally[0] -= 1
                tally[1] -= name
                tally[2] -= said if 0 < said < MOST else MOST if said > 0 else 0
        return Ranked([((*tally, place.path), place) for place, tally in found.items()])

    def guided(self, words: Iterable[str], before: Mapping[str, float], own: Mapping[str, Place] = {}) -> Ranked:
        """The same places by how much the words say about each: more for a rare word, for one in a name, most of all where the name says little
        else, and for a file that like requests changed `before`."""
        score: dict[str, float] = defaultdict(float)
        called: dict[str, list[float]] = defaultdict(list)
        whole = 0.
        for word in words:
            held = self._held(word, own)
            rarity = self.rarity(len(held))
            whole += rarity
            for place, said, name, defines in held:
                weight = IN_NAME * name + (said + DEFINES * defines if said > 0 else 0)
                score[place.path] += rarity * weight * (REPEATS + 1) / (weight + REPEATS * (1 - LENGTH + LENGTH * place.size / self.length))
                if name and word in named(place.path.rpartition("/")[2]):
                    called[place.path].append(rarity)
        for path, held in called.items():
            score[path] += CALLED * math.fsum(held) * len(held) / len(named(path.rpartition("/")[2]))
        for path, like in before.items():
            if path in self.by_path:
                score[path] += whole * like / (like + HALF)
        return Ranked([((-points, path), self.by_path[path]) for path, points in score.items()])
