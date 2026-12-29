"""Two readings of a page side by side: how each element was and is, what came and went, and what was stirred by something around it."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Collection, Iterable, Iterator, Mapping
from functools import cached_property, lru_cache
from itertools import takewhile
import re

from .compare_visit import Kin, Row, Visit
from .element_match import Pairs

PIXELS = re.compile(r"-?\d+(?:\.\d+)?(?=px)")
ONE = 0.9  # Pixels from which a move or another size is worth a word.
LITTLE = 0.02  # Pixels below which there is none: a box is read to a hundredth.
# Properties by which an element only paints itself. No other lies elsewhere for them, nor do its words.
PAINTED = {"color", "text-shadow", "text-decoration", "text-underline-offset", "background-color", "background-image", "border-radius", "outline", "box-shadow", "opacity", "filter", "backdrop-filter", "mix-blend-mode",
           "clip-path", "mask-image", "z-index", "object-fit", "object-position", "accent-color", "color-scheme", "transform", "translate", "rotate", "scale", "ink", "title"}
PLACED = ("position", "transform", "translate", "rotate", "scale", "filter", "backdrop-filter")  # By which an element is the box that others in it are placed in by hand.
BY_HAND = ("absolute", "fixed")  # Positions for which nothing makes way.
LINES = {"border", "outline", "column-rule", "text-decoration"}  # Which name the colour of the text where they have it.
# What a box says of itself that is where it comes in its line, that moves nothing in it either and gives nothing another size, and what it says besides where it stands in a row or a grid.
IN_LINE = {"float": "none", "clear": "none", "transform": "none", "translate": "none", "rotate": "none", "scale": "none", "zoom": "1"}
IDLE = {"overflow": "visible", "aspect-ratio": "auto", "column-count": "auto", "column-width": "auto", "border": "none", "margin": "0px", "padding": "0px", "width": "auto", "height": "auto",
        "min-width": "auto", "min-height": "auto", "max-width": "none", "max-height": "none", "rest": ""}
# What gives all in a box another look, though the box shows nothing itself, and what may do so: cut something off, or put it before or behind something else.
VEILS = {"opacity": "1", "filter": "none", "mix-blend-mode": "normal", "clip-path": "none", "mask-image": "none"}
HANDLES = {"overflow": "visible", "rotate": "none", "scale": "none", "z-index": "auto", "rest": ""}
TURNS = re.compile("rotate|scale|skew|matrix|perspective")  # A `transform` that does more than move.
ITEM = {"flex-grow": "0", "flex-shrink": "1", "flex-basis": "auto", "order": "0", "align-self": "auto", "justify-self": "auto", "grid-area": "auto"}
FIELDS = {"input", "select", "textarea"}
ADDRESSED = {"img", "canvas", "video", "iframe", "object", "embed", "meter", "progress"}  # Whose words are the address of what they show, or how far along they are.
DRAWN = ADDRESSED | FIELDS | {"svg"}
# What an element shows of itself, however empty it is, and the value that shows nothing.
PAINTS = {"background-color": "rgba(0, 0, 0, 0)", "background-image": "none", "border": "none", "box-shadow": "none", "outline": "none", "backdrop-filter": "none"}

Size = tuple[float, float, float, float]  # Width and height before and now.


def under(at: int, below: dict[int, list[int]], among: Collection[int] | None = None) -> Iterator[int]:
    """An element and all that is in it, or `among` these, in the order of the page."""
    waiting = [at]
    while waiting:
        yield (one := waiting.pop())
        kids = below.get(one, [])
        waiting += reversed(kids if among is None else [kid for kid in kids if kid in among])


def holders(seen: Visit, at: int) -> Iterator[int]:
    """All that hold an element, the nearest first."""
    while (at := seen.kin[at].up) in seen.kin:
        yield at


def same_ink(before: str, now: str, parts: bool) -> bool:
    """Whether a drawing has the ink it had, in its lines and in its letters: its own, or as before that of the text around it. An icon may have the colour of the text by chance. Where it has the `parts`
    it had, each has its own, and else, as a script drew it anew, all of them together have the same."""
    return all(any(a == b or not parts and a.partition("+")[0] == b.partition("+")[0] for a, b in zip(*(kind.split("/") for kind in kinds))) for kinds in zip(before.split(";"), now.split(";")))


@lru_cache(4096)
def _veils(values: tuple[str, ...], names: tuple[str, ...]) -> bool | None:
    """Whether a box gives all in it another look by what it says of itself, or None where it may."""
    look = dict(zip(names, values))
    if any(look[name] != usual for name, usual in VEILS.items()):
        return True
    return None if TURNS.search(look["transform"]) or any(look[name] != usual for name, usual in HANDLES.items()) else False


def _spelt(name: str, value: str, ink: str) -> str:
    """A value with the colour that it says it has from the text, as somebody may have written that colour and only the text got another."""
    return f"{value} {ink}" if name == "text-decoration" and value != "none" and not value.endswith(")") else value.replace("currentcolor", ink)


def held_by(kin: dict[int, Kin]) -> dict[int, list[int]]:
    """What each element holds."""
    found: dict[int, list[int]] = defaultdict(list)
    for at, one in kin.items():
        found[one.up].append(at)
    return found


class Readings:
    """How every element was read in both versions, as they were at one moment."""

    def __init__(self, old: Visit, new: Visit, pairs: Pairs, olds: dict[int, Row], news: dict[int, Row], screens: tuple[tuple[float, float], ...] = ()):
        self.old, self.new, self.pairs, self.olds, self.news = old, new, pairs, olds, news
        self.screens = screens  # From where to where a reader sees either page, if this is a stop and not the whole of it.
        self.now = {was: at for at, was in pairs.items()}
        self.names = new.every_name
        self.below, self.held = held_by(new.kin), held_by(old.kin)  # What each element of the new page holds, and of the old one.
        self.root = next(iter(new.kin))
        self._looks: dict[int, dict[str, tuple[str, str]]] = {}

    def drawn(self, at: int) -> tuple[Row, Row] | None:
        """An element in both versions, when both draw it."""
        old, new = self.olds.get(self.pairs.get(at, -1)), self.news.get(at)
        return (old, new) if old and new and old.see and new.see else None

    def looks(self, at: int) -> dict[str, tuple[str, str]]:
        """Every property that differs, wherever that comes from."""
        if at not in self._looks:
            old, new, self._looks[at] = self.olds.get(self.pairs.get(at, -1)), self.news.get(at), {}
            if old and new and old.look != new.look:
                (ink, drawn), (inked, redrawn) = ([row.look[self.names.index(name)] for name in ("color", "picture")] for row in (old, new))
                self._looks[at] = {name: (a, b) for name, a, b in zip(self.names, old.look, new.look)
                                   if a != b and not (same_ink(a, b, drawn == redrawn) if name == "ink" else name in LINES and _spelt(name, a, ink) == _spelt(name, b, inked))}
        return self._looks[at]

    def says(self, row: Row, name: str) -> str:
        return row.look[self.names.index(name)]

    def look(self, at: int, name: str) -> str:
        return self.says(self.news[at], name)

    def reworded(self, at: int) -> bool:
        old, new = self.olds.get(self.pairs.get(at, -1)), self.news.get(at)
        return bool(old and new) and old.words != new.words

    def home(self, at: int) -> int:
        """The nearest that holds an element and did so before, whatever was put between the two."""
        while (at := self.new.kin[at].up) in self.new.kin and at not in self.pairs:
            pass
        return at

    def ratio(self, at: int) -> float:
        """By how much the type of an element is larger than it was."""
        before, now = (float(size.removesuffix("px")) for size in self.looks(at).get("font-size", ("1px", "1px")))
        return now / before if before else 1

    def shift(self, at: int) -> tuple[float, float]:
        """How far it lies from where it was, as far as it is still there."""
        if not (rows := self.drawn(at)) or rows[0].see == 3 or rows[1].see == 3:
            return 0, 0
        x, y = rows[1].x - rows[0].x, rows[1].y - rows[0].y
        return (0 if abs(x) < LITTLE else x, 0 if abs(y) < LITTLE else y)

    def size(self, at: int) -> Size | None:
        rows = self.drawn(at)
        return (rows[0].w, rows[0].h, rows[1].w, rows[1].h) if rows and max(abs(rows[0].w - rows[1].w), abs(rows[0].h - rows[1].h)) >= ONE else None

    def resized(self, at: int) -> bool:
        """Whether it takes up other room, be it by a share of a pixel: enough for what lies below to be smoothed anew."""
        rows = self.drawn(at)
        return bool(rows) and max(abs(rows[0].w - rows[1].w), abs(rows[0].h - rows[1].h)) >= LITTLE

    def free(self, at: int) -> bool:
        """Whether an element is placed by hand, so that nothing makes way for it."""
        return self.look(at, "position") in BY_HAND

    # ---- Boxes that only one version has around something that both have.

    def _side(self, side: int) -> tuple[Visit, dict[int, list[int]], dict[int, Row], Mapping[int, int]]:
        """One version: the visit, what each element holds, how each is drawn at this moment, and those that the other version has too, by their numbers in this one."""
        return ((self.old, self.held, self.olds, self.now), (self.new, self.below, self.news, self.pairs))[side]

    def _boxed(self, side: int, at: int) -> list[int]:
        """The boxes that only one version has around an element, the nearest first. `at` is its number there."""
        seen, *_, known = self._side(side)
        return [*takewhile(lambda up: up not in known, holders(seen, at))]

    def _flows(self, side: int, at: int) -> bool:
        """Whether one version draws an element in a line with others."""
        seen, _, rows, _ = self._side(side)
        return bool(row := rows.get(at)) and row.see > 0 and seen.kin[at].tag[0] != ":" and self.says(row, "position") not in BY_HAND

    @cached_property
    def boxes(self) -> tuple[dict[int, bool], ...]:
        """Those of the old version, and those of the new one, each with whether it moves what is in it, or beside it, or gives it another size."""
        return tuple({box: self._acts(side, box) for box in {box for at in self.pairs.boxed for box in self._boxed(side, at if side else self.pairs[at])}} for side in (0, 1))

    @cached_property
    def veils(self) -> tuple[dict[int, bool], ...]:
        """The boxes that only one version has around something that both have and that may give that another look, each with whether it does so to all of it, or draws a line under the words there."""
        found: tuple[dict[int, bool], ...] = {}, {}
        for side, boxes in enumerate(found):
            seen, below, rows, known = self._side(side)
            for box, row in rows.items():
                if box in known or not row.see or (veils := _veils(row.look, self.names)) is False and self.says(row, "text-decoration") == "none":
                    continue
                inside = [one for one in under(box, below) if one in known and one in rows]
                lined = self.says(row, "text-decoration") != "none" and any(rows[one].words and seen.kin[one].tag not in DRAWN for one in inside)
                if inside and (veils is not False or lined):
                    boxes[box] = bool(veils) or lined
        return found

    def bare(self, now: int | None, was: int | None) -> bool | None:
        """The same of what came or went, by its number in either version, if it is such a box and shows nothing of its own."""
        side, at = (0, was) if now is None else (1, now)
        seen, _, rows, _ = self._side(side)
        return self.veils[side].get(at) if None in (now, was) and not self.paints(seen, rows.get(at), at) else None

    def _in_line(self, row: Row) -> bool:
        """Whether a box is where it comes among the others."""
        return self.says(row, "position") not in BY_HAND and self.says(row, "inset") in ("", "auto") and all(self.says(row, name) == usual for name, usual in IN_LINE.items())

    def _acts(self, side: int, box: int) -> bool:
        seen, below, rows, _ = self._side(side)
        if not (row := rows.get(box)) or row.words or any(seen.kin[one].tag[0] == ":" for one in below[box]):
            return True
        kind, around, inside = self.says(row, "display"), rows.get(seen.kin[box].up), [rows[one] for one in below[box] if self._flows(side, one)]
        if kind == "contents":
            return False
        if kind not in ("block", "inline") or not self._in_line(row) or any(self.says(row, name) != usual for name, usual in IDLE.items()) or any("%" in self.says(one, name) for one in inside for name in ("height", "min-height", "max-height")):
            return True
        if around and re.search("flex|grid|box", self.says(around, "display")):  # There it takes the place of the one in it, if neither asks for another and that one fills it.
            return len(inside) != 1 or any(self.says(one, name) != usual for one in (row, *inside) for name, usual in ITEM.items()) or any(abs(a - b) >= LITTLE for a, b in zip(row[2:6], inside[0][2:6]))
        return kind == "block" and any(self.says(one, "display").startswith("inline") for one in inside)

    def _places(self, row: Row | None) -> bool:
        """Whether an element is the box that others in it are placed in by hand."""
        return bool(row) and any(self.says(row, name) not in ("static", "none") for name in PLACED)

    @cached_property
    def loose(self) -> set[int]:
        """The elements to which such a box may do something, whatever else does: what is in it, and what is placed by hand there."""
        found = {at for at in self.pairs.boxed if any(self.boxes[side][box] for side, one in enumerate((self.pairs[at], at)) for box in self._boxed(side, one))}
        for side, boxes in enumerate(self.boxes):
            seen, below, rows, known = self._side(side)
            for box in boxes:
                if self._places(rows.get(box)):
                    found |= {at if side else known[at] for at in under(box, below) if at in known and at in rows and self.says(rows[at], "position") in BY_HAND
                              and next(up for up in holders(seen, at) if self._places(rows.get(up))) == box}
        return found

    @cached_property
    def beyond(self) -> tuple[set[int], set[int]]:
        """What comes right after such a box, and what holds one at its end and is longer or shorter by what that takes up below all in it."""
        after: set[int] = set()
        longer: set[int] = set()
        for at in self.loose & self.pairs.boxed:
            old, new = (self._beside(side, one, 1) for side, one in enumerate((self.pairs[at], at)))
            if new is not None and self.pairs.get(new) == old:
                after.add(new)
            elif old is new is None and (rows := self.drawn(at)) and (holds := self.drawn(self.home(at))):
                ends = [around.y + around.h - row.y - row.h for row, around in zip(rows, holds)]
                if abs(ends[0] - ends[1]) >= ONE and abs(self._rims(0, self.pairs[at])[1] - self._rims(1, at)[1]) >= ONE:
                    longer.add(self.home(at))
        return after, longer

    def _rims(self, side: int, at: int) -> tuple[float, float]:
        """How far the boxes that only one version has around an element begin above it and end below it, with the margin there: far more than any does where nobody knows."""
        rows, boxes = self._side(side)[2], self._boxed(side, at)
        if not boxes or boxes[-1] not in rows:
            return 0, 0
        box, own, margins = rows[boxes[-1]], rows[at], self.says(rows[boxes[-1]], "margin").split(" ")
        above, below = (0 if one == "auto" else float(found[0]) if (found := PIXELS.match(one)) else 1e6 for one in (margins[0], margins[2] if len(margins) > 2 else margins[0]))
        return own.y - box.y + above, box.y + box.h - own.y - own.h + below

    def _kept_level(self, at: int) -> bool:
        """Whether the boxes that only one version has around an element leave it as far down as it would be without them, and so does what stands before it."""
        if at not in self.pairs.boxed or at in self.beyond[0] or re.search("flex|grid|table", self.look(self.home(at), "display")):
            return False
        for side, one in enumerate((self.pairs[at], at)):
            rows = [self._side(side)[2].get(box) for box in self._boxed(side, one)]
            if abs(self._rims(side, one)[0]) >= LITTLE or not all(row and self._in_line(row) and self.says(row, "display") in ("block", "flow-root", "flex", "grid") for row in rows):
                return False
        return True

    def outgrown(self, at: int, size: Size) -> bool:
        """Whether such a box is why an element has another size: what holds both has not as much more room, or less, and nothing in it needs that."""
        rows, holds, wider = self.drawn(at), self.drawn(self.home(at)), size[2] - size[0]
        if at not in self.loose:
            return at in self.beyond[1]
        return abs(wider) >= ONE and abs(wider - (holds[1].w - holds[0].w if holds else 0)) >= ONE or abs(size[1] - size[3]) >= ONE and rows[0].lines == rows[1].lines and not self._grown(at)

    def _beside(self, side: int, at: int, step: int) -> int | None:
        """What one version draws right before an element, or after it, whatever boxes only this version has around either."""
        seen, below, _, known = self._side(side)
        while at in seen.kin:
            row = below[seen.kin[at].up]
            for one in row[row.index(at) + 1:] if step > 0 else row[:row.index(at)][::-1]:
                while one in self.boxes[side] and (inside := [kid for kid in below[one] if self._flows(side, kid)]):
                    one = inside[0 if step > 0 else -1]
                if self._flows(side, one):
                    return one
            if (at := seen.kin[at].up) in known:
                break
        return None

    def stayed(self, at: int) -> bool:
        """Whether an element with other boxes around it lies as far as before from where that begins which holds them all, or from what stands before it there. Where that has other room now, it may
        be as far from the middle as before, or from the end of a line."""
        rows, holds, middle = self.drawn(at), self.drawn(up := self.home(at)), up in self.news and re.search("flex|grid|table", self.look(up, "display"))
        before, behind = ([self._side(side)[2].get(self._beside(side, one, step)) for side, one in enumerate((self.pairs[at], at))] for step in (-1, 1))
        if not rows or not holds:
            return False
        for start, long in ((2, 4), (3, 5)):  # Across, and down.
            near, around = ([(row[start], row[start] + row[long]) for row in both] for both in (rows, holds))
            far = [[a[0] - b[0] for a, b in zip(near, around)]] + ([[a[0] - b[start] - b[long] for a, b in zip(near, before)]] if all(before) else [])
            if abs(holds[0][long] - holds[1][long]) >= ONE:
                if long == 4 or middle:  # Nothing else puts what it holds halfway down.
                    far.append([(sum(a) - sum(b)) / 2 for a, b in zip(near, around)])
                if long == 4:
                    far += [[b[1] - a[1] for a, b in zip(near, around)]] + ([[b[start] - a[1] for a, b in zip(near, behind)]] if all(behind) else [])
            if all(abs(was - now) >= ONE for was, now in far) and not (long == 5 and self._kept_level(at)):
                return False
        return True

    # ---- What came and went.

    def paints(self, seen: Visit, row: Row | None, at: int) -> bool:
        """Whether an element shows something of its own, and does not only hold others."""
        if not row or not row.see:
            return False
        look = dict(zip(self.names, row.look))
        return bool(row.words) or seen.kin[at].tag in DRAWN or any(look[name] != blank for name, blank in PAINTS.items())

    def _spaces(self, seen: Visit, row: Row | None, at: int) -> bool:
        """Whether an element without anything in it keeps others apart."""
        return bool(row) and row.see == 2 and min(row.w, row.h) >= ONE and self.says(row, "position") not in BY_HAND and seen.kin[at].tag[0] != ":"

    def _outermost(self, side: int, passed: set[int]) -> Iterator[int]:
        """The elements that show something, or give what is in them another look, or are there for the room they take up, and that nothing else holds which came or went with them."""
        (seen, below, rows, _), veils = self._side(side), self.veils[side]
        chosen = passed | veils.keys()
        for at in seen.kin:
            if at in chosen and seen.kin[at].up not in chosen:
                inside = [*under(at, below)]
                if any(one in veils or self.paints(seen, rows.get(one), one) for one in inside if one in chosen) or chosen.issuperset(inside) and self._spaces(seen, rows.get(at), at):
                    yield at

    @cached_property
    def passed(self) -> tuple[set[int], set[int]]:
        """What came, by its numbers in the new version, and what went, by those in the old one, but for boxes that do nothing."""
        went, came = ({at for at in seen.kin if at in rows and at not in known and (self.boxes[side].get(at, True) or self.paints(seen, rows[at], at))} for side, (seen, _, rows, known) in enumerate(map(self._side, (0, 1))))
        for at, was in self.pairs.items():
            rows = self.olds.get(was), self.news.get(at)
            before, now = (bool(row and row.see) for row in rows)
            # What a script puts on the page or takes from it is not there now, which counts where the other version shows it.
            if before != now and (all(rows) or self._watched(int(now), rows[now])):
                came.add(at) if now else went.add(was)
        return came, went

    def _watched(self, side: int, row: Row) -> bool:
        """Whether an element lies where a reader looks."""
        return not self.screens or bool(row.pin) or row.y < self.screens[side][1] and row.y + row.h > self.screens[side][0]

    @cached_property
    def passers(self) -> tuple[list[int], list[int]]:
        """What came and what went in sight, by its outermost elements."""
        came, went = self.passed
        return [*self._outermost(1, came)], [*self._outermost(0, went)]

    @cached_property
    def visited(self) -> set[int]:
        """What holds something that came, went or changed its place in sight."""
        (came, went), away = self.passers, self.pairs.away
        return {self.new.kin[at].up for at in (*came, *away)} | {self._was_in(at) for at in (*went, *(self.pairs[at] for at in away))}

    @cached_property
    def restless(self) -> set[int]:
        """What came, and what holds something that came or went: it has a reason to change."""
        came, went = self.passed
        return came | {self.new.kin[at].up for at in came} | {up for at in went if self.old.kin[at].up not in went and (up := self._was_in(at)) >= 0}

    def _was_in(self, at: int) -> int:
        """What held an element of the old version and is there now, or -1."""
        return next((self.now[up] for up in holders(self.old, at) if up in self.now), -1)

    @cached_property
    def ranks(self) -> tuple[dict[int, tuple[int, ...]], ...]:
        """The place of each element among others and among how many, and the same for those that are drawn: a rule may count either."""
        found: tuple[dict[int, tuple[int, ...]], ...] = {}, {}
        for ranks, seen, rows, below in zip(found, (self.old, self.new), (self.olds, self.news), (self.held, self.below)):
            for kids in below.values():
                real = [at for at in kids if not seen.kin[at].tag.startswith("::")]
                for some in (real, [at for at in real if (row := rows.get(at)) and row.see]):
                    ranks.update((at, (*ranks.get(at, ()), place, len(some))) for place, at in enumerate(some))
        return found

    # ---- What was stirred.

    def stirred(self, at: int) -> bool:
        return at in self.restless or self.reworded(at) or bool(self.size(at) or self.looks(at).keys() - PAINTED)

    def _bounds(self, at: int, free: bool) -> bool:
        """Whether what is in an element goes by the room there, and no longer by what is around: of what is placed by hand only if the element is so itself, or was turned."""
        return self._places(self.news[at]) if free else self.look(at, "display") not in ("inline", "contents") and self.boxes[1].get(at, True)

    def _allows(self, at: int, lengths: Iterable[tuple[float, float]]) -> bool:
        """Whether a box that takes up other room by less than a pixel is why `lengths` that go by it differ: each by less than a pixel more than the same part of it. They come as by how much each differs, and how long it is."""
        if not self.resized(at):
            return False
        old, new = self.drawn(at)
        part = max(abs(old.w - new.w) / max(old.w, ONE), abs(old.h - new.h) / max(old.h, ONE))
        return all(far < ONE + long * part for far, long in lengths)

    def pressed(self, at: int, *lengths: tuple[float, float]) -> bool:
        """Whether the box that an element goes by takes up other room, or something on the way there or beside that does. Where that is less than a pixel, it must be enough for the `lengths` of the element."""
        kin, free = self.new.kin, self.free(at)
        while (up := kin[at].up) in kin:
            if self.stirred(up) or any(self.stirred(one) for one in self.below[up] if one != at and not (one in self.news and self.free(one))):
                return True
            if self._bounds(up, free):
                return self._allows(up, lengths)
            at = up
        return False

    def _grown(self, at: int) -> bool:
        """Whether an element has another size for what is in it, or for what it is itself."""
        shift = self.shift(at)
        return at in self.restless or bool(self.looks(at).keys() - PAINTED) or any(self.stirred(kid) or self.shift(kid) != shift for kid in self.below[at] if self.drawn(kid) and not self.free(kid))

    def prompted(self, at: int, words: bool = False) -> bool:
        """Whether something around an element or in it says why it has another size, or why its `words` lie elsewhere on their lines."""
        kin, up, rows = self.new.kin, self.new.kin[at].up, self.drawn(at)
        if at == self.root:  # The page ends below all that is in it, and a margin or a float may reach out of what holds it.
            return any(self.stirred(one) for one in kin if one != at) or bool(self.looks(at).keys() - PAINTED)
        if self._grown(at):
            return True
        wide, high = ((abs(rows[0].w - rows[1].w), rows[1].w), (abs(rows[0].h - rows[1].h), rows[1].h)) if rows else ((0, 0), (0, 0))
        broken = bool(rows) and rows[0].lines != rows[1].lines
        words = words or broken and wide[0] < ONE
        # On a line as long as before, words break elsewhere only for what is in it or floats, or where a column ends.
        apart = up in kin and self.look(up, "column-count") == self.look(up, "column-width") == "auto" and self.look(at, "display") != "inline"
        shorter = LITTLE <= wide[0] < ONE and self.look(at, "white-space") not in ("pre", "nowrap")
        # Lines make a box as high as they need it, however little it is narrower.
        if not (apart and words and not shorter) and self.pressed(at, wide, *([] if words or broken else [high])):
            return True
        one = at
        while (up := kin[one].up) in kin:
            if any(other != one and other in self.news and self.look(other, "float") != "none" and self.stirred(other) for other in self.below[up]):
                return True
            one = up
        return False
