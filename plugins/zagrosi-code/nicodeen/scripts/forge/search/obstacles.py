"""What held past searches up, each with its fix, in the order of the reading that a replay of the fix saves."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Collection, Iterable, Sequence
from dataclasses import dataclass, field, replace
import heapq
from pathlib import Path, PurePosixPath
import posixpath
import re
from typing import Any

from ..core import wording as _wording
from . import own_code as _own_code
from . import split_plan as _split_plan
from .code_search import Place, Ranked, Search, place
from .own_code import Sources
from .past_changes import Change
from .replay import ONE_READ, Found, Replay, follow, opened

PLANNED = 12  # Big files that are planned and replayed: those that cost the most reading.
NEARLY = .9  # The share of a folder's files that a tool wrote from which the folder is the tool's.
WORTH = .01  # The share of all reading that a fix has to save to be worth a line where it finds more changes,
PLENTY = .05  # and where it finds none.
FEW = 2  # Changes that a fix has to help, so that one odd commit asks for nothing.


@dataclass
class Fix:
    """Files that leave the search, what stands there instead, and where a change is looked for then."""
    kind: str
    path: str
    hides: frozenset[str]
    puts: Search
    turn: Callable[[Change], Change] = lambda change: change
    plan: _split_plan.Plan | None = None
    others: list[str] = field(default_factory=list)  # What it hides as well though it bears no sign of a tool, so that people may have written it.
    # What it does to the replays.
    helps: int = field(default=0)  # Changes that need less reading.
    saves: int = field(default=0)  # Bytes less for all of them.
    finds: int = field(default=0)  # Changes found in time that were not, less those that no longer are.


def _merged(ranked: Ranked, fixes: Sequence[Fix], change: Change) -> tuple[Iterable[Place], Change]:
    """The order in which a search comes up with places once these fixes are made."""
    hides = frozenset().union(*(fix.hides for fix in fixes))
    rows = [(item for item in ranked if item[1].path not in hides)]
    for fix in fixes:
        change = fix.turn(change)
        rows.append(fix.puts.plain(change.words, change.own))
    return (place for _, place in heapq.merge(*rows)), change


def _judge(search: Search, changes: Sequence[Change], fixes: Sequence[Fix]) -> None:
    """Replay each fix on its own."""
    for change in changes:
        ranked = search.plain(change.words, change.own)
        now, seen = opened((place for _, place in ranked), change)
        for fix in fixes:
            if not fix.hides.isdisjoint(seen):
                then = follow(*_merged(ranked, [fix], change))
                fix.helps += then.read < now.read
                fix.saves += now.read - then.read
                fix.finds += then.within - now.within


def fixed(search: Search, changes: Sequence[Change], fixes: Sequence[Fix]) -> list[Found]:
    """What the changes come to with all of these fixes."""
    return [follow(*_merged(search.plain(change.words, change.own), fixes, change)) for change in changes]


def _rule(path: str) -> str:
    """The line of an ignore file that names this place and nothing else."""
    return path if path.startswith("*") else re.sub(r"^(?=[^/]+/?$)", "/", re.sub(r"([\\*?\[\]!#])", r"\\\1", path))


def _but(place: str, file: str) -> str:
    """The lines that hide a place but for one file in it: below a folder that is hidden whole, nothing can be let in again."""
    if not place.endswith("/"):
        return f"{_rule(place)}, !{_rule(file)}"
    lines, *inside = [_rule(place) + "*"], *file[len(place):].split("/")
    for name in inside[:-1]:
        place += f"{name}/"
        lines += [f"!{_rule(place)}", f"{_rule(place)}*"]
    return ", ".join([*lines, f"!{_rule(file)}"])


def hiding(fix: Fix) -> dict[str, Any]:
    """How a flood is kept out of searches: the line for `.ignore`, what people may have written there, and the lines that let one of those in again."""
    if not fix.others:
        return {"line": _rule(fix.path)}
    return {"line": _rule(fix.path), "others": fix.others, "but": _but(fix.path, min(fix.others, key=lambda path: path.count("/")))}


def unsigned(fix: Fix) -> str:
    """The files of a flood that bear no sign of a tool, to be looked at before a rule hides them."""
    return f"; no sign of that in {_wording.some(fix.others, 3)}" if fix.others else ""


def _ending(path: str) -> str:
    """The two last parts of a name such as `Users.Designer.cs`, by which a tool may mark what it writes."""
    found = re.search(r"(?:\.[A-Za-z]\w*|_pb2(?:_grpc)?)\.\w+$", posixpath.basename(path))
    return f"*{found[0]}" if found else ""


def floods(sources: Sources, changes: Sequence[Change]) -> list[Fix]:
    """The files that a tool wrote or that come from elsewhere: by the folder they fill, else by the ending that marks them, else one by one."""
    right = {path for change in changes for path in change.right}
    made = sources.made & sources.code.keys()
    under: dict[str, set[str]] = defaultdict(set)
    for path in sources.code:
        for folder in PurePosixPath(path).parents:
            if folder.name:
                under[f"{folder}/"].add(path)
        if ending := _ending(path):
            under[ending].add(path)
    filled = {name for name, files in under.items() if len(files & made) >= max(2, NEARLY * len(files)) and right.isdisjoint(files - made)}
    fixes, left = [], set(made)
    for name in [*sorted(filled, key=lambda name: (name[0] == "*", name)), *sorted(made)]:
        files = under.get(name, {name})
        if left.isdisjoint(files):
            continue
        # A folder that only leads to another one is not what a tool fills.
        path = f"{posixpath.commonpath([posixpath.dirname(file) for file in files])}/" if name.endswith("/") else name
        fixes.append(Fix("flood", path, frozenset(files & made), Search([]), others=sorted(files - made)))
        left -= files
    return fixes


def split(path: str, text: str, wanted: Collection[str]) -> Fix | None:
    """The same file as the parts it would split into."""
    plan = _split_plan.plan(path, text)
    if plan is None:
        return None
    places = [replace(place(path, part.text, wanted), path=f"{path}#{number}") for number, part in enumerate([plan.rest, *plan.parts]) if part.text]

    def turn(change: Change) -> Change:
        if path not in change.right:
            return change
        number, at = plan.find(change.right[path])
        right = {f"{path}#{number}" if name == path else name: at if name == path else where for name, where in change.right.items()}
        return replace(change, right=right, own=change.own | ({f"{path}#{number}": change.own[path]} if path in change.own else {}))

    return Fix("big", path, frozenset({path}), Search(places), turn, plan)


def worth(root: Path, done: Replay, fixes: Sequence[Fix]) -> list[Fix]:
    """Those of the fixes that would have saved past changes reading, the most first."""
    _judge(done.search, done.changes, fixes)
    paid = sorted((fix for fix in fixes if fix.saves >= (WORTH if fix.finds > 0 else PLENTY) * done.spent and fix.helps >= FEW), key=lambda fix: (-fix.saves, fix.path))
    for fix in paid:
        if fix.path.endswith("/"):
            fix.others = _own_code.unclaimed(root, done.sources, fix.path)
    return paid


@dataclass
class Obstacles:
    """The fixes worth making, and of the other files that are too big for one read: those that a split would hardly make easier to find, those
    in which no groups of definitions were found, and those that were not tried because searches read less of them."""
    fixes: list[Fix]
    fine: list[str]
    whole: list[str]
    untried: list[str]


def find(root: Path, done: Replay) -> Obstacles:
    sources, flooded = done.sources, floods(done.sources, done.changes)
    theirs = sources.made.union(*(fix.others for fix in flooded))
    big = [path for path in done.read if done.search.by_path[path].size > ONE_READ and path not in theirs and _own_code.is_program(path)]
    big.sort(key=lambda path: (-done.read[path], path))
    wanted = {word for change in done.changes for word in change.words}
    splits = {path: split(path, sources.code[path], wanted) for path in big[:PLANNED]}
    fixes = worth(root, done, [*flooded, *filter(None, splits.values())])
    listed = {fix.path for fix in fixes}
    return Obstacles(fixes, [path for path, fix in splits.items() if fix and path not in listed], [path for path, fix in splits.items() if not fix], big[PLANNED:])
