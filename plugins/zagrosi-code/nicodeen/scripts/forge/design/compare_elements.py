"""What changed between two readings of a page: which elements by themselves, and what merely went along with them."""
from __future__ import annotations

from collections import Counter
from collections.abc import Iterable, Iterator
from dataclasses import dataclass, field
from functools import cache, lru_cache
import re
from typing import NamedTuple

from .compare_visit import Kin, Row, Visit, Way
from .element_match import Pairs
from .element_readings import LITTLE, ONE, PAINTED, PIXELS, PLACED, Readings, Size, under

NUMBER = re.compile(r"-?\d+(?:\.\d+)?")
TURNED = {"transform", "rotate", "scale"}  # Those by which it takes up another box, though it is laid out as it was.
LETTERS = {"font-family", "font-size", "font-weight", "font-style", "font-stretch", "font-variation-settings", "font-feature-settings", "line-height"}  # What says how wide or high a letter is.
SHARED = {"font-size", "line-height", "letter-spacing", "word-spacing", "vertical-align", "text-indent"}  # Whose share is one of the type size.
WIDER = 1.5  # Pixels by which a line must be longer or shorter to be another one, and not only set a hair wider.
INKS = {"color", "background-color", "border", "outline", "text-decoration", "column-rule", "accent-color"}
SIDED = {"margin", "padding", "border", "border-radius", "inset", "text-align"}  # What may be written for the start or the end of a line.
LAID = {"width", "height", "inset", "grid-template-columns", "grid-template-rows"}  # What a part that a rule adds gives away only as it comes out.


class Fact(NamedTuple):
    name: str  # A CSS property, or `words`, `title`, `options`, `lines`, `breaks`, `place`, `picture`, `file`, `unsure`, `scroll`, `stays` or `there`.
    before: str
    now: str


@dataclass
class Change:
    """One element that is no longer what it was."""
    kind: str  # `own` changed by itself, `then` looks different because of that, `moved` only went along, and `held` grew with what is in it.
    now: int | None  # Its number in the new version, if it is there.
    was: int | None
    facts: list[Fact] = field(default_factory=list)
    size: Size | None = None  # When they differ.
    shift: tuple[float, float] = (0, 0)


class Written(NamedTuple):
    """How somebody wrote a property of an element."""
    rules: str = ""  # The rules that say so, in one.
    goes: frozenset[str] = frozenset()  # Rules that fit it by its place, custom properties that have a value of their own here, and a star where a script has a hand in it.
    units: str = ""  # What else its words go by, a letter for each, as in `design_wrote.js`.
    kinds: frozenset[str] = frozenset()  # The boxes whose size they go by,
    boxes: frozenset[str] = frozenset()  # and the same with how large each is.

    @property
    def scripted(self) -> bool:
        return any(one == "*" or "~!" in one for one in self.goes)


NOBODY = Written()  # Of a property that the browser alone gives an element.


@lru_cache(4096)
def _written(way: Way) -> dict[str, Written]:
    """How each property that somebody gave an element is written."""
    found = {}
    for name, text in way:
        rules, *more = text.split(" ")
        boxes = frozenset(one for one in more if one[0] == "@")
        found[name] = Written(rules, frozenset(one for one in more if one[0] not in "@^"), next((one[1:] for one in more if one[0] == "^"), ""), frozenset(one.rpartition("~")[0] for one in boxes), boxes)
    return found


def _scaled(before: str, now: str, ratio: float) -> bool:
    """Whether only lengths differ, and all that do by this factor: what the browser itself gives an element in em follows its type size."""
    pairs = [(float(a), float(b)) for a, b in zip(PIXELS.findall(before), PIXELS.findall(now))]
    return ratio != 1 and PIXELS.sub("", before) == PIXELS.sub("", now) and all(abs(a - b) < LITTLE or abs(a * ratio - b) <= max(0.6, abs(b) * 0.01) for a, b in pairs)


def _by_a_hair(before: str, now: str) -> bool:
    """Whether two values differ by less than anyone can see, as shares of the height of a page do."""
    if NUMBER.sub("", before) != NUMBER.sub("", now):
        return False
    pairs = zip(NUMBER.finditer(before), NUMBER.finditer(now))
    return all(abs(float(a[0]) - float(b[0])) < (LITTLE if before.startswith("px", a.end()) else 0.0002) for a, b in pairs)


def _reversed(name: str, before: str, now: str, listed: bool) -> bool:
    """Whether two values say the same of a line that runs the other way. What is `listed` begins 40 pixels in by itself, on the side that nobody gave it a value for."""
    if name == "text-align":
        return {before, now} == {"left", "right"}
    if name == "border-radius":  # From the top left, clockwise.
        return [_four(part) for part in now.split(" / ")] == [[b, a, d, c] for a, b, c, d in map(_four, before.split(" / "))]
    was, says = (re.split(r"(?:^|, )(?:top|right|bottom|left) ", value)[1:] or _four(value) for value in (before, now))
    apart = [{a, b} for a, b in zip(was, says) if a != b]
    return says == [was[side] for side in (0, 3, 2, 1)] or listed and (was[0], was[2], apart) == (says[0], says[2], [{"0px", "40px"}])


def _four(value: str) -> list[str]:
    """The four sides or corners of what may be written shorter, clockwise."""
    parts = re.split(r" (?![^(]*\))", value)
    return [parts[at % len(parts)] for at in (0, 1, 2, 1 if len(parts) == 3 else 3)]


def near(before: str, now: str) -> bool:
    """Whether two values differ by no more than a scene does that has a few pixels more to scroll."""
    pairs = [(float(a), float(b)) for a, b in zip(NUMBER.findall(before), NUMBER.findall(now))]
    return NUMBER.sub("", before) == NUMBER.sub("", now) and all(abs(a - b) <= max(1 if abs(a) > 10 else 0.02, abs(a) * 0.02) for a, b in pairs)


class Moment(Readings):
    """Two readings side by side, and what of their differences is a change by itself."""

    def __init__(self, old: Visit, new: Visit, pairs: Pairs, olds: dict[int, Row], news: dict[int, Row], redrawn: bool = False, plain: bool = True, screens: tuple[tuple[float, float], ...] = ()):
        super().__init__(old, new, pairs, olds, news, screens)
        self.redrawn = redrawn  # Whether scripts have the same to go by in both, so that what these draw differs only with the room for it,
        self.plain = plain  # and whether they have the same pictures, which a script may put on a canvas.
        self.inherited = {*new.names[0]}
        self._unmarked = cache(self._as_marked)

    # ---- What fits an element only by its place among others.

    def _as_marked(self, up: int) -> bool:
        """Whether all that this holds, and that was there before, meets the same conditions of rules that go by place: a class, a state or an attribute that such a rule asks for besides."""
        def marks(row: Row | None) -> set[str]:
            return {one for one in _written(row.way).get("", NOBODY).goes if one.partition("/")[0] in known} if row else set()

        known = self.old.placed & self.new.placed
        return all(self.new.kin[at].tag == self.old.kin[was].tag and marks(self.olds.get(was)) == marks(self.news.get(at)) for at in self.below[up] if (was := self.pairs.get(at)) is not None)

    def regrouped(self, side: int, at: int) -> bool:
        """Whether an element, or what holds it, has another place among others or holds others now, since something in sight came, went or moved there, and nothing else about those that a rule may go by differs."""
        kin, seen, found = self.new.kin, (self.old, self.new)[side].kin[at], False
        one = seen.up if seen.tag.startswith("::") else at
        one = one if side else self.now.get(one, -1)
        while one in self.pairs:
            if not self._unmarked(up := kin[one].up):
                return False
            found = found or one in self.visited or up in self.visited and self.ranks[0].get(self.pairs[one]) != self.ranks[1].get(one)
            one = up
        return found and one not in kin

    def _ways(self, side: int, at: int, name: str) -> tuple[Written, ...]:
        """How a property of an element was written, and how it is now. `at` is its number in the version of that `side`."""
        ats = (self.pairs.get(at), at) if side else (at, self.now.get(at))
        return tuple(_written(row.way).get(name, NOBODY) if (row := rows.get(-1 if one is None else one)) else NOBODY for rows, one in zip((self.olds, self.news), ats))

    def _turned(self, side: int, at: int, name: str) -> bool | None:
        """Whether a property is written in another way only because rules that were there before fit the element, or no longer do. None where it is written as it was."""
        old, new = self._ways(side, at, name)
        if old[:4] == new[:4]:
            return None
        flipped = old.goes ^ new.goes
        return old.rules == new.rules and bool(flipped) and all(one in self.old.placed and one in self.new.placed if one[0] == ":" else "~" in one and self._handed(side, at, one.partition("~")[0]) for one in flipped)

    def _handed(self, side: int, at: int, name: str) -> bool:
        """The same for a custom property that comes from an element or from what holds it."""
        kin = (self.old, self.new)[side].kin
        while at in kin and (turned := self._turned(side, at, name)) is None:
            at = kin[at].up
        return at in kin and bool(turned)

    def by_place(self, side: int, at: int, name: str) -> bool:
        """Whether an element has another look, or comes or goes, only for its place among others: stripes, or the line above all but the first. By its number in the version of that `side`."""
        return any(self._turned(side, at, one) for one in (("content", "display", "visibility") if name == "there" else (name,))) and self.regrouped(side, at)

    def _by_room(self, side: int, at: int) -> bool:
        """Whether an element comes or goes only by the size of a box that its rules ask for."""
        old, new = self._ways(side, at, "display")
        return "display" in self.looks(at if side else self.now.get(at, -1)) and old[:4] == new[:4] and old.boxes != new.boxes and (self.redrawn or not old.scripted)

    def _passes(self, side: int, at: int) -> Change:
        """What came into sight or went out of it, which only follows where nothing else about it differs, nor about anything in it."""
        now, was = (at, self.pairs.get(at)) if side else (self.now.get(at), at)
        facts, alone = [Fact("there", "", "shown" if was is not None else "new") if side else Fact("there", "hidden" if now is not None else "gone", "")], True
        if now is not None and was is not None:
            facts += (fact for fact in self.facts(now) if fact.name != "display")
            # The parts that rules add are read only of what is shown.
            inside, were = ([one for one in under(top, below) if seen.kin[one].tag[0] != ":"][1:] for top, below, seen in ((now, self.below, self.new), (was, self.held, self.old)))
            alone = len(facts) == 1 and [self.pairs.get(one) for one in inside] == were and not any(map(self.facts, inside))
        return Change("then" if alone and (self.by_place(side, at, "there") or self._by_room(side, at)) else "own", now, was, facts)

    def loosened(self, at: int) -> bool:
        """Whether something explains that an element stays in sight now, or no longer does: the same element holds it, and has another size, or was changed itself, or what holds that was."""
        kin, up = self.new.kin, self.new.kin[at].up
        if up not in kin or self.pairs.get(up) != self.old.kin[self.pairs[at]].up:
            return False
        found = self.size(up) is not None
        while up in kin and not found:
            found, up = up in self.pairs and bool({fact.name for fact in self.facts(up)} - (PAINTED - {*PLACED})), kin[up].up
        return found

    # ---- What goes by something else, and that was measured to be another one.

    def _follows(self, at: int, name: str, before: str, now: str) -> bool:
        """Whether a property is written as it was, and comes to something else with what it goes by: the room, the type size, a colour. Where nothing of that differs, nobody knows why it does."""
        old, new = self._ways(1, at, name)
        if name == "font-family" or old[:4] != new[:4]:  # A typeface may have the same name and other letters.
            return False
        if name == "picture":  # A script draws anew for the room it has.
            return old.scripted and self.redrawn and self.resized(at) and (self.plain or self.new.kin[at].tag != "canvas")
        if old.scripted:
            return self.redrawn  # Else the script, or what it goes by, may be another one.
        return old.boxes != new.boxes or self._caused(at, name, before, now, old) or self.new.kin[at].tag[0] == ":" and self._laid(at, name, before, now, old)

    def _caused(self, at: int, name: str, before: str, now: str, how: Written) -> bool:
        """Whether one of the things that a value goes by differs, on the element itself or on what holds it."""
        holds = self.home(at)
        looks, around, top = self.looks(at), self.looks(holds), self.looks(self.root) if at != self.root else {}
        typed = around if name == "font-size" else looks  # What gives an em its size.
        went = any(self.shift(at)) or self.resized(at)
        found = {"e": "font-size" in typed, "f": not LETTERS.isdisjoint(typed), "r": "font-size" in top, "g": not LETTERS.isdisjoint(top), "i": "color" in (around if name == "color" else looks),
                 "s": "color-scheme" in looks, "h": name in around, "a": went, "t": went or self.old.height != self.new.height, "p": name in SHARED and "font-size" in typed}
        if any(found.get(letter) for letter in how.units) or self._mirrored(at, name, before, now):
            return True
        if name == "display":  # An item of a row of boxes is one itself, and so is what floats.
            return "display" in around or not {"position", "float"}.isdisjoint(looks)
        return how == NOBODY and name in INKS and "color-scheme" in looks or at != self.root and _scaled(before, now, self.ratio(holds if name == "font-size" else at))

    def _mirrored(self, at: int, name: str, before: str, now: str) -> bool:
        """Whether a value is the one there was, for a line that runs the other way now."""
        return name in SIDED and "direction" in self.looks(at) and _reversed(name, before, now, self.new.kin[at].tag in ("ul", "ol", "menu", "dd"))

    def _laid(self, at: int, name: str, before: str, now: str, how: Written) -> bool:
        """Whether a part that a rule adds, whose lengths come only in pixels, has others with what is in it or around it, and all of them are written as they were."""
        up, written = self.new.kin[at].up, (self.old.written(self.pairs[at], name, before), self.new.written(at, name, now))
        if None not in written and written[0] != written[1] and not _scaled(*written, self.ratio(at)) and not self._mirrored(at, name, *written):  # The browser itself says so, whichever rule it is.
            return False
        if how == NOBODY and name in self.inherited:  # It has what its holder has, which there may be written without a unit.
            return name in self.looks(up)
        if name in LAID:
            return self.reworded(at) or self.reworded(up) or bool(self.looks(at).keys() - PAINTED - LAID) or self.pressed(at)
        return "display" in self.looks(up) if name in ("min-width", "min-height") else "p" in how.units and (self.resized(up) or self.resized(at))

    def facts(self, at: int) -> list[Fact]:
        """What was changed on this element itself: not what it inherits, nor what only follows."""
        looks, given = self.looks(at), self.looks(self.home(at))
        old, new = self.olds.get(self.pairs[at]), self.news.get(at)
        if not old or not new:
            return []
        found = [Fact("words", old.words, new.words)] if old.words != new.words else []
        for name, (before, now) in looks.items():
            if name in self.inherited and given.get(name) == (before, now) and not self._rewritten(at, name) or name == "inset" and not (before and now) or _by_a_hair(before, now) or self._follows(at, name, before, now):
                continue
            if name != "ink":
                found.append(Fact(name, before, now))
            elif "picture" not in {fact.name for fact in found}:
                found.append(Fact("picture", before, now))
        if self.drawn(at) and old.words == new.words and self._broken(old, new):
            free = abs(old.w - new.w) >= ONE and self.look(at, "white-space") not in ("pre", "nowrap")  # The room says where they go on in the next line.
            if not free and not self.prompted(at, words=True):
                found.append(Fact("breaks", "", ""))
        return found

    def _rewritten(self, at: int, name: str) -> bool:
        """Whether somebody wrote another value for an element that had one, which may be the one that its holder got as well."""
        old, new = self._ways(1, at, name)
        return "" not in (old.rules, new.rules) and old.rules != new.rules

    def _broken(self, old: Row, new: Row) -> bool:
        """Whether the same words go on elsewhere in the next line, or take up more or less of theirs."""
        return old.lines != new.lines or any(abs(float(a) - float(b)) >= WIDER for a, b in zip(old.wide.split(), new.wide.split()))

    def place(self, side: int, at: int) -> tuple[float, bool] | None:
        """How far below the top of the screen one version draws an element at this stop, and whether a reader sees it there."""
        row, (top, bottom) = (self.olds, self.news)[side].get(at), self.screens[side]
        if not row or row.see < 2:
            return None
        y = row.y - (0 if row.pin else top)
        return y, row.see == 2 and y < bottom - top and y + row.h > 0

    def changes(self) -> Iterator[Change]:
        """Everything that differs. What only went along is told by its outermost elements."""
        new, pairs, (came, went) = self.new.kin, self.pairs, self.passers
        yield from (self._passes(side, at) for side, those in ((1, came), (0, went)) for at in those)
        settled: set[int] = set()  # Resized by a change of their own, so that what is in them went along goes without saying.
        carried: set[int] = set()  # Told of already, with where they went.
        for at, kin in new.items():
            rows = self.drawn(at)
            if kin.up in settled:
                settled.add(at)
            if not rows:
                continue
            facts, size, shift, part = self.facts(at), self.size(at), self.shift(at), kin.tag.startswith("::")
            along = kin.up in carried and shift == self.shift(kin.up)
            if facts:  # That it moved is worth a word where what holds it did not go the same way.
                own = [fact for fact in facts if not self.by_place(1, at, fact.name)]
                yield Change("own" if own else "then", at, pairs[at], own or facts, None if part else size, (0, 0) if part or shift == self.shift(kin.up) else shift)
                (settled if size else carried).add(at)
            elif part:
                continue
            elif size and self.outgrown(at, size):
                settled.add(at)
                yield Change("own", at, pairs[at], size=size, shift=shift)
            elif not along and max(map(abs, shift)) and (at in pairs.away or (at in self.loose or at in self.beyond[0]) and not self.stayed(at)):
                carried.add(at)
                yield Change("own", at, pairs[at], [Fact("place", "", "")], shift=shift)
            elif size:
                yield self._resized(at, rows, size, shift)
            elif along or max(map(abs, shift)) and at not in settled:
                carried.add(at)
                if not along:
                    yield Change("moved", at, pairs[at], shift=shift)

    def _resized(self, at: int, rows: tuple[Row, Row], size: Size, shift: tuple[float, float]) -> Change:
        """An element of another size, though nothing about itself was changed."""
        kids = any(map(self.drawn, self.below[at]))
        change = Change("held", at, self.pairs[at], size=size, shift=shift)
        if not self.prompted(at) and TURNED.isdisjoint(self.looks(at)):
            change.kind = "own"  # A picture of another size, or a typeface that sets wider.
        elif not kids and rows[0].lines != rows[1].lines and rows[0].lines and rows[1].lines:
            change.kind, change.facts = "then", [Fact("lines", str(rows[0].lines), str(rows[1].lines))]
        elif (not kids or abs(size[0] - size[2]) >= ONE) and self.paints(self.new, rows[1]._replace(words=""), at):
            change.kind = "then"
        return change


def stays(stops: list[Moment]) -> Iterator[Change]:
    """What keeps its place on the screen while the page scrolls in one version, and scrolls away in the other. A header does so once something around it cuts off what overflows, say,
    though nobody touched the header, or once it stands in a box of its own. A scene that stays for a while in both, and longer in one, goes by the length of what holds it."""
    first = stops[0]

    def pinned(rows: dict[int, Row], kin: dict[int, Kin], at: int) -> bool:
        """Whether an element is held there by its own position, and not only by that of what holds it."""
        return at in rows and bool(rows[at].pin) and not ((up := rows.get(kin[at].up)) and up.pin)

    for at in first.new.kin:
        was = first.pairs.get(at, -1)
        if not pinned(first.olds, first.old.kin, was) and not pinned(first.news, first.new.kin, at):
            continue
        ways = [[stop.place(side, one) for stop in stops] for side, one in enumerate((was, at))]
        # The places on the screen where it is seen from more than one place of the page.
        spots = [Counter(y for _, y in {(round(stop.screens[side][0]), round(place[0])) for stop, place in zip(stops, way) if place and place[1]}) for side, way in enumerate(ways)]
        held = [{y for y, count in seen.items() if count > 1} for seen in spots]
        for side, (mine, other) in enumerate((ways, ways[::-1])):
            to_the_end = mine[-1] and mine[-1][1]
            if (to_the_end or not held[1 - side]) and any(one and one[1] and round(one[0]) in held[side] and two and not two[1] for one, two in zip(mine, other)):
                yield Change("then" if first.loosened(at) else "own", at, was, [Fact("stays", "", "in sight") if side else Fact("stays", "in sight", "")])
                break


def merged(moments: Iterable[Iterable[Change]]) -> list[Change]:
    """The changes of several moments, each told once."""
    found: dict[tuple[int | None, int | None], Change] = {}
    for changes in moments:
        for one in changes:
            known = found.setdefault((one.now, one.was), one)
            if known is not one and (new := [fact for fact in one.facts if fact.name not in {fact.name for fact in known.facts}]):
                known.facts += new
                known.kind = "own" if "own" in (one.kind, known.kind) else one.kind
    for change in found.values():
        if change.kind == "own":  # What it does of its own accord says more than that the scroll moves it too.
            change.facts = [fact for fact in change.facts if fact.name != "scroll"]
    return list(found.values())
