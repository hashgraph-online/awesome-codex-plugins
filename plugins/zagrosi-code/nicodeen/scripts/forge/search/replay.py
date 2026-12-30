"""Replay past changes as searches: how much an agent reads before it has the right lines in front of it."""

from __future__ import annotations

from collections import Counter
from collections.abc import Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from itertools import islice
from pathlib import Path

from . import code_search as _code_search
from . import own_code as _own_code
from . import past_changes as _past_changes
from .code_search import Place, Search
from .own_code import Sources
from .past_changes import Change, History
from .search_cli import PLACES, THEN

ONE_READ = 40_000  # Bytes that one call shows in Claude Code, Codex and Gemini CLI alike; past them each cuts something off.
REACH = 100_000  # Bytes of reading after which a search counts as failed: about 40,000 tokens of code.
GIVE_UP = 10 * ONE_READ
FIRST = 10


@dataclass(frozen=True)
class Found:
    """At which place the right file came up, and how many bytes were read by then; without a place it never did."""
    rank: int | None
    read: int

    @property
    def within(self) -> bool:
        return self.rank is not None and self.read <= REACH


def opened(ranked: Iterable[Place], change: Change) -> tuple[Found, dict[str, int]]:
    """Open the places in order, each as far as one call shows it, and page through the first right one until its changed lines come up; and
    what was read of each file."""
    seen: dict[str, int] = {}
    read = 0
    for place in ranked:
        if place.path in change.absent:
            continue
        right = change.right.get(place.path)
        seen[place.path] = min(place.size, ONE_READ if right is None else (right // ONE_READ + 1) * ONE_READ)
        read += seen[place.path]
        if right is not None:
            return Found(len(seen), min(GIVE_UP, read)), seen
        if len(seen) >= FIRST and read >= GIVE_UP:
            break
    return Found(None, GIVE_UP), seen


def follow(ranked: Iterable[Place], change: Change) -> Found:
    return opened(ranked, change)[0]


@dataclass(frozen=True)
class Score:
    """What a set of replays came to."""
    of: int
    within: int
    ten: int
    first: int
    average: int  # Bytes read for one.

    @classmethod
    def sum(cls, found: Sequence[Found]) -> Score:
        ranks = [one.rank for one in found if one.rank is not None]
        return cls(len(found), sum(one.within for one in found), sum(rank <= FIRST for rank in ranks), ranks.count(1), sum(one.read for one in found) // max(1, len(found)))

    def as_dict(self) -> dict[str, int]:
        return {"within": self.within, "first_ten": self.ten, "first": self.first, "average_bytes": self.average}


@dataclass
class Replay:
    """Past changes replayed as searches in the project as it stands."""
    sources: Sources
    history: History
    search: Search
    changes: list[Change]
    left_out: Counter[str]
    found: list[Found]
    read: Counter[str]  # Bytes that the searches took of each file.

    @property
    def score(self) -> Score:
        return Score.sum(self.found)

    @property
    def spent(self) -> int:
        """All bytes that the searches took."""
        return sum(one.read for one in self.found)

    def guided(self) -> list[Found]:
        """The same changes looked up with `where`, which ranks hand-written code alone, knows the changes that were older then, and names no
        more places than it prints."""
        words = {word for change in self.changes for word in change.words}
        written = Search(_code_search.place(path, text, words, closely=True) for path, text in self.sources.code.items() if path not in self.sources.made)
        past, found = _past_changes.Past(self.history), []
        for change in self.changes:
            ranked = written.guided(change.words, past.like(change.words, change.age), change.own)
            found.append(follow(islice((place for _, place in ranked if place.path not in change.absent), PLACES + THEN), change))
        return found


def replay(root: Path, *, most: int, pinned: Collection[str] = ()) -> tuple[Replay, Replay]:
    """The last changes, and those `pinned` by the start of their names."""
    return judged(root, _own_code.read(root), _past_changes.read(root), most=most, pinned=pinned)


def judged(root: Path, sources: Sources, history: History, *, most: int = 0, pinned: Collection[str] = (), said: Mapping[str, str] = {}) -> tuple[Replay, Replay]:
    """The same with a project that was read before, and with what was `said` elsewhere in place of a commit's subject."""
    last, kept, left_out = _past_changes.requests(root, sources, history, most=most, pinned=pinned, said=said)
    wanted = {word for change in (*last, *kept) for word in change.words}
    search = Search(_code_search.place(path, text, wanted) for path, text in sources.code.items())
    results = {change.sha: opened((place for _, place in search.plain(change.words, change.own)), change) for change in {change.sha: change for change in (*last, *kept)}.values()}

    def replayed(changes: list[Change], left_out: Counter[str]) -> Replay:
        read: Counter[str] = Counter()
        for change in changes:
            read.update(results[change.sha][1])
        return Replay(sources, history, search, changes, left_out, [results[change.sha][0] for change in changes], read)

    return replayed(last, left_out), replayed(kept, Counter())
