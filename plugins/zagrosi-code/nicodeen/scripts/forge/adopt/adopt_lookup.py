"""Let `features lookup` find what an adopted codebase does by the names of its areas, its ways in or its words."""

from __future__ import annotations

from collections.abc import Callable, Iterator
from contextlib import contextmanager
from pathlib import Path
import re
from typing import Any

from ..project import features as _features
from . import adopted as _adopted
from . import code_places as _places
from . import observed as _observed

SMALL = frozenset("a an the of to in on at it its is are be by or and for from with what when where who how does do can this that".split())


@contextmanager
def _lists() -> Iterator[None]:
    """Tell what is wrong with an area's files as it is: the feature map has no part in it."""
    try:
        yield
    except ValueError as error:
        raise RuntimeError(str(error)) from error


def _keys(behavior: _observed.Behavior) -> set[str]:
    """What finds a requirement: its ID, and each of its ways in with and without the method."""
    named = [behavior.id, *behavior.ways, *(way.partition(" ")[2] for way in behavior.ways if " /" in way)]
    return {key for name in named if (key := _features._key(name))}


def _stems(text: str) -> set[str]:
    """The words of a text without the endings that a sentence gives them: `deletes entries` and `delete an entry` agree."""
    return {re.sub(r"(?:ies|ing|es|ed|s|e|y)$", "", word) if len(word) > 4 else word for word in _features._key(text).split()} - SMALL


def _told(product: _adopted.Product, area: _observed.Area, wanted: list[str]) -> list[dict[str, Any]]:
    states = _observed.states(area, _observed.load(area.folder), _places.Files(product.target), product.said)
    return [{"id": own, "title": area.behaviors[own].title, "state": states[own][0].state, "why": states[own][0].why,
             "says": product.said.get(own), "code": area.behaviors[own].code, "proof": area.behaviors[own].proof} for own in wanted]


def _asked(product: _adopted.Product, area: _observed.Area, query: str) -> list[dict[str, Any]]:
    """The requirements that a query names, or all of the area."""
    return _told(product, area, [own for own, behavior in area.behaviors.items() if _features._key(query) in _keys(behavior)] or list(area.behaviors))


def _said(areas: list[tuple[_adopted.Product, _observed.Area]], query: str) -> list[dict[str, Any]]:
    """The requirements of any area that say most of a query's words, and at least half of them."""
    words, close = _stems(query), {}
    for number, (product, area) in enumerate(areas):
        for own, behavior in area.behaviors.items():
            close[number, own] = len(words & _stems(" ".join((behavior.title, product.said.get(own, ""), *behavior.ways))))
    best = max(close.values(), default=0)
    if not best or best * 2 < len(words):
        return []
    return [row for number, (product, area) in enumerate(areas) for row in _told(product, area, [own for own in area.behaviors if close[number, own] == best])]


def join(target: Path, rows: list[dict[str, Any]], index: dict[str, list[dict[str, Any]]]) -> Callable[[dict[str, Any] | None, str], dict[str, Any]]:
    """Add each area to the feature map's rows, or to the row that is about it. What the map names itself stays its own."""
    known, areas = set(index), {}
    with _lists():
        products = [_adopted.read(target, str(folder)) for folder in _adopted.folders(target)]
    for product in products:
        for split, area in product.areas.items():
            where, name = area.folder.relative_to(target).as_posix(), split[3:].replace("-", " ")
            row = next((row for row in rows if row.get("area") == where or "area" not in row and _features._key(row["name"]) == _features._key(name)), None)
            if row is None:
                rows.append(row := {"name": name, "entry": f"{where}/spec.md"})
            row["area"], areas[where] = where, (product, area)
            for key in {_features._key(name)}.union(*map(_keys, area.behaviors.values())) - known:
                index.setdefault(key, []).append(row)

    def asked(row: dict[str, Any] | None, query: str) -> dict[str, Any]:
        with _lists():
            if row is None:
                return {"requirements": found} if (found := _said(list(areas.values()), query)) else {}
            return {"requirements": _asked(*areas[row["area"]], query)} if row.get("area") in areas else {}

    return asked


def run(args: Any) -> int:
    return _features.run(args, join)
