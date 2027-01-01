"""Say in words what changed on a page: which element, what about it, and by how much."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable
from functools import cache
from html.entities import codepoint2name
from pathlib import PurePosixPath
import re

from .compare_elements import Fact
from .compare_visit import Visit, clean, server_path, unbroken
from .element_match import steady_id
from .element_readings import ADDRESSED, DRAWN, FIELDS, under
from .picture_files import FRAMES

CLASS = re.compile(r"[A-Za-z][\w-]{1,30}")
LONG = re.compile(r"-?\d+\.\d{3,}")
PART = re.compile(r"[\w-]+\([^()]*\)|[^\s,()]+|[\s,()]+")  # A colour, a word or a number, or what stands between two of them.
COLOUR = re.compile(r"rgba?\(([\d., ]+)\)|color\(srgb ([\d.e -]+)(?:/ ([\d.]+))?\)")
MOST = 5  # Properties of one element that are written out.


def cut(text: str, most: int = 48) -> str:
    return text if len(text) <= most else text[:most - 1].rstrip() + "…"


def _colour(found: re.Match[str]) -> str:
    if found[1]:
        red, green, blue, *alpha = map(float, found[1].split(","))
    else:
        red, green, blue = (float(part) * 255 for part in found[2].split())
        alpha = [float(found[3])] if found[3] else []
    if alpha == [0]:
        return "transparent"
    solid = "#" + "".join(f"{min(255, max(0, round(part))):02x}" for part in (red, green, blue))
    return f"{solid} at {alpha[0]:.0%}" if alpha and alpha[0] < 1 else solid


def _parted(before: str, now: str, nothing: str) -> list[str]:
    """Two long texts without what they have in common at either end, which may leave `nothing`."""
    parts = [PART.findall(text) for text in (before, now)]
    start = next((at for at, (a, b) in enumerate(zip(*parts)) if a != b), min(map(len, parts)))
    end = next((at for at, (a, b) in enumerate(zip(*(part[start:][::-1] for part in parts))) if a != b), min(len(part) - start for part in parts))
    return [f"{'… ' if start else ''}{''.join(part[start:len(part) - end]).strip() or nothing}{' …' if end else ''}" for part in parts]


def values(before: str, now: str) -> tuple[str, str]:
    """Two values of a property as a person writes them, long ones without what they have in common."""
    pair = [COLOUR.sub(_colour, text) for text in (before, now)]
    short = [LONG.sub(lambda found: f"{round(float(found[0]), 2 if abs(float(found[0])) >= 1 else 3):g}", text) for text in pair]
    pair = pair if short[0] == short[1] else short
    if min(map(len, pair)) > 40:
        pair = _parted(*pair, "nothing")
    return cut(pair[0], 72), cut(pair[1], 72)


def number(size: float) -> str:
    return f"{size:,.1f}".removesuffix(".0") if size < 10 else f"{round(size):,}"


def fact(one: Fact, tag: str = "") -> str:
    """One thing that is no longer the same about an element."""
    if one.name == "there":
        return {"new": "new", "shown": "shown now", "gone": "gone", "hidden": "hidden now"}[one.now or one.before]
    if one.name == "picture":
        return "drawn differently"
    if one.name == "file":
        return "a file of the page in it changed" if tag in FRAMES else "another file under the same name"
    if one.name == "unsure":
        return "may show something else, which nobody could compare"
    if one.name == "stays":
        return "stays in sight now while the page scrolls" if one.now else "no longer stays in sight while the page scrolls"
    if one.name == "opening":
        return "until somebody scrolls the page"
    if one.name == "breaks":
        return "its words lie elsewhere on their lines"
    if one.name == "lines":
        return f"{one.now} lines, was {one.before}" if one.now != "1" else f"1 line, was {one.before}"
    before, now = clean(one.before), clean(one.now)
    if one.name == "words" and tag in ADDRESSED:
        before, now = (cut(PurePosixPath(server_path(address)).name or address, 60) for address in (before, now))
        return f"shows {now or 'nothing'}, was {before or 'nothing'}" if before != now else f"shows another {now}"
    if one.name == "words":
        if before.split() == now.split():  # Nobody sees which space it is.
            before, now = (re.sub(r"[^\S ]", lambda space: f"&{codepoint2name.get(ord(space[0]), f'#{ord(space[0])}')};", text) for text in (before, now))
        if before == now:  # They differ by a key, or by what else an answer leaves out.
            return f"says another “{cut(now)}”"
        if cut(before) == cut(now):
            before, now = map(str.strip, _parted(before, now, ""))
        return f"“{cut(before)}” → “{cut(now)}”" if before and now else f"says “{cut(now)}”" if now else f"no longer says “{cut(before)}”"
    if one.name == "font-family" and before.replace(" as it was", "") == now:
        return "a typeface comes from another file under the same name"
    before, now = values(before, now)
    if before == now:  # Cut before the part that differs.
        before, now = "another value", "a new one"
    elif one.name in ("title", "options"):
        before, now = f"“{before}”", f"“{now}”"
    return f"{one.name} {before} → {now}"


def size(sizes: tuple[float, float, float, float]) -> str:
    """The new size, along the sides that differ."""
    w, h, wide, tall = sizes
    if abs(h - tall) < 0.5:
        return f"{number(w)} → {number(wide)} px wide"
    return f"{number(h)} → {number(tall)} px tall" if abs(w - wide) < 0.5 else f"{number(w)} × {number(h)} → {number(wide)} × {number(tall)} px"


def _rest(one: Fact) -> list[Fact]:
    """Each property for itself of those that have no name of their own."""
    if one.name not in ("besides", "rest"):
        return [one]
    before, now = (dict(line.split(": ", 1) for line in text.split("\n") if line) for text in (one.before, one.now))
    return [Fact(name, *(text.get(name, "none" if name == "empty lines" else "not set") for text in (before, now))) for name in sorted(before.keys() | now.keys()) if before.get(name) != now.get(name)]


def _gap(parts: list[Fact]) -> list[Fact]:
    """The gaps between rows and between columns as one where they are the same, as most people write them."""
    rows, columns = (next((one for one in parts if one.name == name), None) for name in ("row-gap", "column-gap"))
    if not rows or not columns or (rows.before, rows.now) != (columns.before, columns.now):
        return parts
    return [Fact("gap", rows.before, rows.now) if one is rows else one for one in parts if one is not columns]


def facts(changed: list[Fact], tag: str) -> list[str]:
    """What is different about one element, the most telling first."""
    said = [fact(part, tag) for part in _gap([part for one in changed if one.name != "place" for part in _rest(one)])]
    return said if len(said) <= MOST else [*said[:MOST - 1], f"and {len(said) - MOST + 1} more properties"]


def moved(x: float, y: float) -> str:
    ways = [f"{way} {number(abs(by))} px" for by, way in ((y, "down" if y > 0 else "up"), (x, "right" if x > 0 else "left")) if abs(by) >= 1]
    return "moved " + (" and ".join(ways) or "by less than a pixel")


def names(seen: Visit) -> Callable[[int], str]:
    """Gives each element the shortest path of selectors that leads to it alone, and the first words in it."""
    kin, below = seen.kin, defaultdict(list)
    for at, one in kin.items():
        below[one.up].append(at)
    classes = Counter(name for one in kin.values() for name in {*one.classes.split()})
    ids = Counter(one.id for one in kin.values())

    @cache
    def step(at: int) -> tuple[str, str]:
        """An element by itself, and among its neighbours."""
        one = kin[at]
        if (own := steady_id(one)) and own == one.id and ids[own] == 1:
            return f"#{own}", f"#{own}"
        named = min((name for name in one.classes.split() if CLASS.fullmatch(name)), key=classes.__getitem__, default="")
        plain, twins = one.tag + (f".{named}" if named else ""), [other for other in below[one.up] if kin[other].tag == one.tag]
        return plain, plain + (f":nth-of-type({twins.index(at) + 1})" if len(twins) > 1 else "")

    @cache
    def path(at: int, length: int, exact: bool) -> str:
        parts: list[str] = []
        while len(parts) < length and at in kin and kin[at].tag not in ("html", "body") and not (parts and parts[0].startswith("#")):
            part = step(at)[exact]
            if parts and parts[0].startswith("::"):
                parts[0] = part + parts[0]
            else:
                parts.insert(0, part)
            at = kin[at].up
        return " > ".join(parts)

    @cache
    def lead(length: int, exact: bool) -> Counter[str]:
        return Counter(path(at, length, exact) for at in kin)

    @cache
    def name(at: int) -> str:
        if kin[at].tag in ("html", "body"):
            return kin[at].tag
        for exact, most in ((False, 3), (True, 12)):
            for length in range(2 if kin[at].tag.startswith("::") else 1, most + 1):
                if lead(length, exact)[path(at, length, exact)] == 1:
                    return path(at, length, exact)
        return path(at, 3, True)

    return name


def says(seen: Visit, at: int, below: dict[int, list[int]]) -> str:
    """The words by which a person knows an element: its own, its label, or the first in it."""
    if seen.kin[at].tag in ("html", "body", "main"):
        return ""
    for one in under(at, below):
        kin, row = seen.kin[one], seen.first(one)
        if text := kin.label or (row.words if row and (kin.tag not in DRAWN or kin.tag in FIELDS | {"svg"}) else ""):
            return cut(clean(" ".join(unbroken(text).split())), 32)
    return ""
