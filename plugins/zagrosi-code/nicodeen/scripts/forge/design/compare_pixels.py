"""What of a change can be seen: two pictures of each stop side by side, and what they show that no element's own change explains."""
from __future__ import annotations

import base64
from bisect import bisect_right
from collections import Counter
from collections.abc import Callable, Collection, Iterable, Iterator, Mapping
from functools import lru_cache
import re

from . import browser as _browser
from . import design_look as _look
from . import page_script
from .compare_elements import Change, Fact, Moment
from .compare_visit import Row, Stop, Visit
from .element_readings import ADDRESSED, BY_HAND, DRAWN, FIELDS, ONE, PAINTED, PAINTS, PIXELS, PLACED, TURNS, holders, under
from .held_page import TILE
from .picture_files import ADDRESS, FILMS

APART, APART_SHA256 = "compare_pixels.js", "4daaa091cfd74874956f32c916549c25c269e6c8569954266af9a3030fcc9a12"
LEAST = 4  # Pixels that make a spot.
ROOM = 2  # Pixels around an element that belong to it: smoothed edges, and an outline.
LAYER = re.compile(r"(?<=px), |(?<=inset), ")  # Between two shadows of one element.
OUTSIDE = {"box-shadow", "text-shadow", "text-decoration", "text-underline-offset", "filter", "outline", "list-style-type", "besides", "rest"}  # Properties that draw around an element.
# Those by which it changes how a picture in it looks: the ground, and what lies over all of it.
THROUGH = {"background-color", "background-image", "opacity", "filter", "backdrop-filter", "mix-blend-mode", "clip-path", "mask-image", "transform", "rotate", "scale", "overflow", "border-radius", "rest"}
# Properties by which an element pushes others about while it stays as it is itself.
PUSHES = {"margin", "display", "position", "inset", "float", "order", "flex-grow", "flex-shrink", "flex-basis", "align-self", "justify-self", "grid-area", "vertical-align"}
STILL = PAINTED - {*PLACED} | {"filter", "backdrop-filter", "stays", "scroll"}  # What moves nothing, but for the first filter around something that is placed by hand.
FILES = {"picture", "file", "unsure"}
INNER = re.compile(r"\([^()]*\)")
SPOKEN = {"title", "options"}  # What an element says where no picture shows it: in the browser's tab, or once a list is opened.
# Properties that say how an element is laid out, which shows by where it and its neighbours lie, or not at all.
LAYOUT = PUSHES | {"flex-direction", "flex-wrap", "justify-content", "align-items", "align-content", "justify-items", "grid-auto-flow", "overflow", "z-index", "box-sizing", "aspect-ratio", "column-count", "column-width", "padding",
                   "width", "height", "min-width", "min-height", "max-width", "max-height", "row-gap", "column-gap", "grid-template-columns", "grid-template-rows"}

Box = tuple[float, float, float, float]
Room = tuple[float, float]


def beside(old: Visit, new: Visit, pairs: Mapping[int, int], tops: Iterable[float]) -> list[int]:
    """Where the old page shows what the new one does at each of these places: as far down as what lies across the top edge there has moved, or else what lies above."""
    rows = sorted((row.y, row.y + row.h, round(row.y - was.y)) for at, row in new.rows.items() if row.see and not row.pin and (was := old.rows.get(pairs.get(at, -1))) and was.see and not was.pin
                  and max(abs(row.w - was.w), abs(row.h - was.h)) < ONE)
    starts = [y for y, _, _ in rows]
    found = []
    for top in tops:
        above = rows[:bisect_right(starts, top + 1)] if top else []
        across = [shift for _, end, shift in above if end > top + 1][-3:] or [shift for *_, shift in above[-9:]]
        found.append(max(0, top - (Counter(across).most_common(1)[0][0] if across else 0)))
    return found


@lru_cache(4096)
def _room(values: tuple[str, ...], names: tuple[str, ...]) -> Room:
    """How far beside and above its box an element draws: letters reach out of a tight line, a list's marks stand before their items, shadows fall, and lines are drawn under words and around it."""
    look = dict(zip(names, values))
    letter = float(look["font-size"].removesuffix("px"))
    cast = (sum(abs(float(length)) for length in PIXELS.findall(layer)) * reach for name, reach in (("box-shadow", 1.5), ("text-shadow", 1.5), ("filter", 3), ("outline", 1), ("text-underline-offset", 1))
            for layer in LAYER.split(look[name]))
    far = ROOM + max(letter / 4, *cast)
    return max(far, 3 * letter if look["display"] == "list-item" and look["list-style-type"] != "none" else 0), far


def _reach(row: Row, names: tuple[str, ...]) -> Room:
    """The same for one whose words may stick out of its box."""
    across, along = _room(row.look, names)
    return max(across, row.aside + ROOM), max(along, row.beyond + ROOM)


@lru_cache(4096)
def _stretches(values: tuple[str, ...], names: tuple[str, ...]) -> bool:
    """Whether what an element draws goes by its size, so that all of one that grew looks different: a gradient, a photo that covers it, a slanted edge, or a turn about its middle."""
    look = dict(zip(names, values))
    ground = f"{look['background-image']} {look['mask-image']}"
    while (less := INNER.sub("", ground)) != ground:
        ground = less
    return bool("gradient" in ground and "px" not in ground or re.search(r"cover|contain|%", ground) or "%" in look["clip-path"] + look["border-radius"] or not look["border-image"].startswith("none")
                or look["rotate"] != "none" or look["scale"] != "none" or TURNS.search(look["transform"]))


def _parted(row: Row) -> bool:
    """Whether a border of the squares the browser draws in runs through it."""
    return any(start // TILE != (start + length) // TILE for start, length in ((row.x, row.w), (row.y, row.h)))


def _wider(box: Box, room: Room) -> Box:
    return box[0] - room[0], box[1] - room[1], box[2] + 2 * room[0], box[3] + 2 * room[1]


def _within(box: Box, other: Box) -> bool:
    return box[0] >= other[0] and box[1] >= other[1] and box[0] + box[2] <= other[0] + other[2] and box[1] + box[3] <= other[1] + other[3]


def _spread(stop: Stop, rows: dict[int, Row], below: dict[int, list[int]], at: int | None, near: Collection[int], names: tuple[str, ...], room: Room) -> tuple[Box | None, list[Box]]:
    """The box of an element, or the one around all in it that is `near` when it has none of its own, and everywhere it draws: there, and wherever something in it reaches out of that."""
    drawn = [(one, row, stop.box(row)) for one in under(at, below, near) if (row := rows.get(one)) and row.see == 2] if at is not None else []
    if not drawn:
        return None, []
    left, top = min(box[0] for *_, box in drawn), min(box[1] for *_, box in drawn)
    own = drawn[0][2] if drawn[0][0] == at else (left, top, max(box[0] + box[2] for *_, box in drawn) - left, max(box[1] + box[3] for *_, box in drawn) - top)
    around = _wider(own, room)
    return own, [around, *(wide for _, row, box in drawn if not _within(wide := _wider(box, _reach(row, names)), around))]


def _pictured(change: Change, tag: str) -> bool:
    """Whether a change says of itself that an element shows another picture, or one that has another address."""
    return any(fact.name in FILES | {"there"} or fact.name == "words" and tag in ADDRESSED or ADDRESS.findall(fact.before) != ADDRESS.findall(fact.now) for fact in change.facts)


def _far(old: Box, new: Box) -> tuple[float, float]:
    """How far something moved on the screen."""
    return round(new[0] - old[0], 2), round(new[1] - old[1], 2)


def _around(box: Box, x: float, y: float) -> bool:
    return box[0] <= x <= box[0] + box[2] and box[1] <= y <= box[1] + box[3]


def _touch(box: Box, other: Box) -> bool:
    return box[0] < other[0] + other[2] and other[0] < box[0] + box[2] and box[1] < other[1] + other[3] and other[1] < box[1] + box[3]


def meets(box: Box, size: _look.View) -> bool:
    return box[0] < size.width and box[1] < size.height and box[0] + box[2] > 0 and box[1] + box[3] > 0


def _between(rows: tuple[Row, Row], scale: float) -> int:
    """Whether an element lies at another part of a pixel of the page than before. That goes by the page and not by the picture, as a phone shows a wide page smaller."""
    old, new = rows
    return int(any(round((a - b) * scale, 2) % 1 for a, b in ((old.x, new.x), (old.y, new.y))))


def _edges(old: Box, new: Box, room: Room) -> Iterator[Box]:
    """What a box that only grew uncovers or covers: strips along the sides that moved."""
    (x, y, w, h), (a, b, c, d) = old, new
    left, top, right, bottom = min(x, a), min(y, b), max(x + w, a + c), max(y + h, b + d)
    for one, other, upright in ((x, a, True), (x + w, a + c, True), (y, b, False), (y + h, b + d, False)):
        if abs(one - other) > 0.01:
            across, along = room if upright else room[::-1]
            start, thick = min(one, other) - across - 24, abs(one - other) + 2 * across + 48
            yield (start, top - along, thick, bottom - top + 2 * along) if upright else (left - along, start, right - left + 2 * along, thick)


class Pictures:
    """Compares the pictures of two visits."""

    def __init__(self, browser: _browser.Browser, size: _look.View):
        self.browser, self.size = browser, size

    def _apart(self, old: bytes, new: bytes, places: list, expected: list[Box]) -> dict:
        return self.browser.lab().evaluate(page_script.read(APART, APART_SHA256), *(base64.b64encode(data).decode() for data in (old, new)), places, expected, LEAST)

    def visible(self, old: Visit, new: Visit, moments: list[Moment], changes: list[Change], shows: Mapping[int, bool | None], known: bool = True) -> dict[int, set[int]]:
        """The stops at which each change can be seen, by its place in the list. What no change explains is added to the list. `shows` says of all that show a picture whether it is another one,
        as far as that is `known`, which it is not of two visits to one version."""
        seen: dict[int, set[int]] = {}
        dark: list[int] = []  # Stops that differ though no change is seen in them.
        grounds = {at for at, kin in new.kin.items() if kin.tag in ("html", "body")}
        unread = {at for at, other in shows.items() if other is not False and known}  # Those whose picture may be another one, until they were compared,
        differ: set[int] = set()  # and those of them that did not look the same then.
        far = max((max(_reach(row, moments[0].names)) for one in (old, new) for row in one.rows.values()), default=ROOM)
        for stop, (was, now) in enumerate(zip(old.stops, new.stops)):
            moment = moments[stop]
            if was.picture == now.picture:
                unread -= {at for at in unread if self._sight(moment, stop, at)}
                continue
            places, asked, expected = [], [], []
            others: tuple[list[tuple[int | None, Box]], ...] = [], []  # The boxes of what changed or moved, in either picture, each with its element.
            near = self._near(old, was, moment.olds, far), self._near(new, now, moment.news, far)
            stretched = {change.now for change in changes if (change.size or change.kind == "held") and moment.size(change.now) and any(_stretches(row.look, moment.names) for row in moment.drawn(change.now))}
            for index, change in enumerate(changes):
                if change.was not in near[0] and change.now not in near[1]:
                    continue
                sides = [(was, moment.olds, moment.held, change.was, near[0]), (now, moment.news, moment.below, change.now, near[1])]
                room = max((_reach(row, moment.names) for _, rows, _, at, _ in sides if (row := rows.get(-1 if at is None else at))), default=(ROOM, ROOM))
                spreads = [_spread(*side, moment.names, room) for side in sides]
                boxes, around = [box for box, _ in spreads], [everywhere for _, everywhere in spreads]
                if not any(meets(box, self.size) for everywhere in around for box in everywhere):
                    continue
                if change.kind == "held" and all(boxes) and change.now not in stretched:
                    around = [[*_edges(*boxes, room)]] * 2
                elif change.now in grounds and (change.now in stretched or any(fact.name.startswith("background") for fact in change.facts)):
                    around = [[*everywhere, (0, 0, self.size.width, self.size.height)] for everywhere in around]  # What lies behind the page fills the screen.
                bare = moment.bare(change.now, change.was)
                for side, everywhere in zip(others, around):
                    expected += everywhere if bare is not False else []  # What only may do something to what it holds explains nothing there,
                    side += [(change.now, box) for box in everywhere] if bare is None else []  # and what shows nothing itself covers nothing.
                if change.kind not in ("own", "then"):
                    continue
                if all(boxes) and moment.shift(change.now) != moment.shift(new.kin[change.now].up):
                    seen.setdefault(index, set()).add(stop)  # It lies elsewhere among its neighbours, whatever it looks like.
                    continue
                if all(boxes) and not moment.size(change.now) and was.scale == now.scale:
                    x, y = boxes[1][0] - boxes[0][0], boxes[1][1] - boxes[0][1]
                    whole, *beyond = spreads[1][1]
                    anew = _between(rows, now.scale) if (rows := moment.drawn(change.now)) else 0
                    places += (of_it := [[box[0] - x, box[1] - y, *box, 1, anew] for box in (boxes[1] if OUTSIDE.isdisjoint(fact.name for fact in change.facts) else whole, *beyond[:8])])
                else:  # Of a box that shows nothing itself, whatever it holds may look different, or be cut off past its edges.
                    parts = [box for box in boxes if box] if bare is None else [box for everywhere in around for box in everywhere if meets(box, self.size)]
                    x, y = min(box[0] for box in parts), min(box[1] for box in parts)
                    places += (of_it := [[x, y, x, y, max(box[0] + box[2] for box in parts) - x, max(box[1] + box[3] for box in parts) - y, int(bare is None), 0]])
                asked += [index] * len(of_it)
            for side, strayed in zip(others, self._strayed(moment, was, now, near)):
                expected += [box for _, box in strayed]
                side += strayed
            drawn = [*self._drawn(moment, was, now, near, others, shows)] if was.scale == now.scale else []
            places += (place for _, place in drawn)
            unread.difference_update(at for at, place in drawn if not self._hidden(place, bool(shows.get(at))))
            drawn = [at for at, _ in drawn]
            got = self._apart(was.picture, now.picture, places, expected)
            for index, count in zip(asked, got["counts"]):
                if count:
                    seen.setdefault(index, set()).add(stop)
            told = {change.now: index for index, change in enumerate(changes) if change.kind == "own"}
            altered = stretched | {change.now for change in changes if change.kind in ("own", "then") and not THROUGH.isdisjoint(fact.name for fact in change.facts)}
            counts, laid = dict(zip(drawn, got["counts"][len(asked):])), self._laid_on(moment, changes)
            apart = [at for at, count in counts.items() if abs(count) >= LEAST]
            differ |= {at for at in apart if known and shows.get(at, False) is not False}
            behind = {up for at in apart for up in holders(new, at)}
            apart = [at for at in apart if at not in behind or new.kin[at].tag in DRAWN or shows.get(at, False) is not False]  # The words around a drawing are as they were.
            films = [now.box(moment.news[at]) for at in apart if new.kin[at].tag in FILMS]
            spots = [((left + right) / 2, (top + bottom) / 2) for left, top, right, bottom, _ in got["spots"]]
            # Words that lie over a film look different with it.
            for at in dict.fromkeys([*apart, *(self._at(moment, now, *spot) for spot in spots if not any(_around(film, *spot) for film in films))]):
                words = at in counts and new.kin[at].tag not in DRAWN and shows.get(at, False) is False
                kind = "then" if shows.get(at, False) is False and self._follows(moment, at, counts.get(at, 0) < 0 or at in laid, altered) else "own"
                if words and kind == "then":
                    continue  # That words look different on another ground goes without saying.
                if words and self._elsewhere(moment, was, now, near[1], at):
                    kind = "then"
                if at not in told:
                    told[at] = len(changes)
                    changes.append(Change(kind, at, moment.pairs.get(at), [Fact("picture", "", "")]))
                elif kind == "own":  # At another stop it lies on an even ground.
                    changes[told[at]].kind = kind
                seen.setdefault(told[at], set()).add(stop)
            if got["all"] >= LEAST and not any(stop in stops for stops in seen.values()):
                dark.append(stop)
        self._pushed(moments, changes, seen, dark, old.height != new.height)
        own, looks = {change.now: change for change in changes if change.kind == "own"}, {change.now: change for change in changes if change.facts == [Fact("picture", "", "")]}
        unread |= differ
        for at in (at for at in new.kin if at in unread and at in moments[0].pairs):
            fact = Fact("file" if shows[at] else "unsure", "", "")
            if at in own:  # Whatever else was edited about it.
                own[at].facts[:0] = [] if _pictured(own[at], new.kin[at].tag) else [fact]
                continue
            if at not in looks:
                changes.append(looks.setdefault(at, Change("own", at, moments[0].pairs[at])))
            looks[at].kind, looks[at].facts = "own", [fact]
        if not any(change.kind == "own" for change in changes):  # There is nothing that a picture could follow.
            for change in changes:
                change.kind = "own" if change.facts and {fact.name for fact in change.facts} <= {"picture", "stays"} else change.kind
        if not any(self._moves(moments[0], change) for change in changes):
            self._unexplained(moments, changes, seen)
        return seen

    @staticmethod
    def _hidden(place: list, other: bool) -> bool:
        """Whether something else covers a picture where it was to be compared: all of it, or, of one that is known to be an`other`, any part, for that may be what differs."""
        x, y, *box, _, _, covers = place
        return any(other or _within(one, cover) for one, side in zip(((x, y, *box[2:]), box), covers) for cover in side)

    def _drawn(self, moment: Moment, was: Stop, now: Stop, near: tuple[Collection[int], ...], others: tuple[list[tuple[int | None, Box]], ...], shows: Mapping[int, bool | None]) -> Iterator[tuple[int, list]]:
        """The pictures and words that are the same by their own account, each with its place in either picture and with what covers it there."""
        news = moment.news
        counted = {one for at, kin in moment.new.kin.items() if kin.tag[0] == ":" and at in news and "counter" in news[at].words for one in (at, kin.up)} if any(moment.passed) else ()  # Their numbers go by what came or went.
        # What stays put lies over other things once these moved.
        pinned = [(at, *(_spread(stop, rows, below, one, close, moment.names, _reach(rows[one], moment.names))[1] for stop, rows, below, one, close in (
            (was, moment.olds, moment.held, moment.pairs.get(at), near[0]), (now, news, moment.below, at, near[1]))))
            for at in news if at in near[1] and news[at].pin and not ((up := news.get(moment.new.kin[at].up)) and up.pin) and moment.drawn(at)]
        for at in news:
            if at not in near[1] or not (rows := moment.drawn(at)) or not rows[0].see == rows[1].see == 2 or moment.size(at):
                continue
            boxes = [was.box(rows[0]), now.box(rows[1])]
            if moment.new.kin[at].tag not in DRAWN and shows.get(at, False) is False:
                # Letters that lie at another part of a pixel are smoothed anew, and nobody says where in its holder a part lies that a rule adds and nobody placed.
                if not rows[1].words or rows[0][6:9] != rows[1][6:9] or moment.looks(at) or at in counted or _between(rows, now.scale):
                    continue
                if moment.new.kin[at].tag.startswith("::") and not moment.free(at) and (moment.prompted(at) or moment.reworded(up := moment.new.kin[at].up) or moment.looks(up)):
                    continue
                across, along = _room(rows[1].look, moment.names)
                if across > along and not moment.regrouped(1, at):  # The mark of a list stands beside its words.
                    boxes = [_wider(box, (across, 0)) for box in boxes]
            if not all(meets(box, self.size) for box in boxes):
                continue
            around, moved = {at, *holders(moment.new, at)}, boxes[0][:2] != boxes[1][:2]
            covers = [[box for owner, box in [*side, *((one, box) for one, *both in pinned if moved for box in both[number])] if owner not in around and _touch(box, boxes[number])] for number, side in enumerate(others)]
            if moment.new.kin[at].tag in FILMS:  # Which tells nothing of what lies over it, such as a header that has the other ink of the page.
                for one in {*near[1]} - around - {*under(at, moment.below)}:
                    if moment.looks(one) and (both := moment.drawn(one)) and both[0].see == both[1].see == 2 and moment.paints(moment.new, both[1], one):
                        for cover, box, stop, row in zip(covers, boxes, (was, now), both):
                            cover += [wide] if _touch(wide := _wider(stop.box(row), _reach(row, moment.names)), box) else []
            anew, letters = _between(rows, now.scale) or rows[0][2:4] != rows[1][2:4] and any(map(_parted, rows)), moment.new.kin[at].tag in FIELDS and shows.get(at, False) is False
            yield at, [*boxes[0][:2], *boxes[1], 0, int(anew) * (1 + letters), covers]

    def _pushed(self, moments: list[Moment], changes: list[Change], seen: dict[int, set[int]], dark: list[int], taller: bool) -> None:
        """Find who moved the others, or made the page `taller`: an element whose margin grew looks as it did. Where nobody did, the first of those that moved is the change."""
        first = moments[0]
        for index, change in enumerate(changes):
            facts, among = {fact.name for fact in change.facts}, range(len(moments))
            if not (change.size or "there" in facts and not self._by_hand(first, change) or not PUSHES.isdisjoint(facts)):
                among = dark if change.now is not None and first.resized(change.now) else ()  # By a share of a pixel, which shows only in how the letters beside it are smoothed.
            if change.kind != "own" or index in seen or not among:
                continue
            one, up = change.now, first.new.kin[change.now].up if change.now is not None else first.now.get(first.old.kin[change.was].up, -1)
            while up in first.new.kin:
                near = {*first.below[up]} | ({one} if one is not None else set())
                if stops := {stop for stop in among if any(self._sight(moments[stop], stop, at) for at in near) and any(moments[stop].shift(at) != moments[stop].shift(up) or moments[stop].size(at) for at in near)}:
                    seen[index] = stops
                    break
                if one is None or not (longer := self._longer(first, one, up)) and not self._touch(first, one, up):
                    break
                if longer and up == first.root and taller:  # The page goes on for longer below its last element.
                    seen[index] = {stop for stop, moment in enumerate(moments) if self._sight(moment, stop, change.now)} or {len(moments) - 1}
                one, up = up, first.new.kin[up].up  # A margin at the edge of what holds it pushes that instead.
        blamed = set()
        for stop in dark:
            if any(stop in stops for stops in seen.values()):
                continue
            made_way = self._made_way(moments[stop], [changes[index] for index in seen])
            strays: dict[tuple[int, int], list[int]] = {}  # The elements that moved for no reason that is told, by how far.
            for index, change in enumerate(changes):
                if change.kind == "moved" and max(map(abs, change.shift)) >= ONE and not made_way(change.now):
                    strays.setdefault((round(change.shift[0]), round(change.shift[1])), []).append(index)
            for far, those in strays.items():
                if far not in blamed and any(self._sight(moments[stop], stop, changes[index].now) for index in those):
                    blamed.add(far)
                    change = changes[those[0]]
                    change.kind, change.facts = "own", [Fact("place", "", "")]
                    seen[those[0]] = {at for at, moment in enumerate(moments) if self._sight(moment, at, change.now)} or {stop}

    def _moves(self, moment: Moment, change: Change) -> bool:
        """Whether a change may have moved others, or given them other room: not one that only paints an element, or shows another picture as large as the one before."""
        facts = {fact.name for fact in change.facts if fact.name not in STILL or "filter" in fact.name and "none" in fact[1:]}
        if change.kind != "own" or "there" in facts and self._by_hand(moment, change):
            return False
        return not change.facts or bool(facts - FILES) or bool(facts) and (change.size is not None or change.now is not None and moment.new.kin[change.now].tag.startswith("::"))

    def _unexplained(self, moments: list[Moment], changes: list[Change], seen: dict[int, set[int]]) -> None:
        """Name what grew or moved though nothing that is told moves others: the innermost that grew, such as a heading with a larger first letter, and the first of the others that moved each way, as those
        do that an empty box between them pushes on."""
        first, ways = moments[0], {}
        grown = {change.now: index for index, change in enumerate(changes) if change.size and change.now is not None}
        inner = [grown[at] for at in first.new.kin if at in grown and grown.keys().isdisjoint(first.below[at])][:1]
        made_way = self._made_way(first, [changes[index] for index in inner])
        for index, change in enumerate(changes):
            if change.kind == "moved" and max(map(abs, change.shift)) >= ONE and not made_way(change.now):
                ways.setdefault((round(change.shift[0]), round(change.shift[1])), index)
        for index in (*inner, *ways.values()):
            change = changes[index]
            change.kind, change.facts = "own", change.facts or ([] if change.size else [Fact("place", "", "")])
            if stops := {stop for stop, moment in enumerate(moments) if self._sight(moment, stop, change.now)}:
                seen.setdefault(index, stops)

    def _by_hand(self, moment: Moment, change: Change) -> bool:
        """Whether what came or went was placed by hand, so that nothing made way for it."""
        row = moment.news.get(change.now) if any(fact.name == "there" and fact.now for fact in change.facts) else moment.olds.get(change.was)
        return bool(row) and moment.says(row, "position") in BY_HAND

    def _made_way(self, moment: Moment, told: list[Change]) -> Callable[[int], bool]:
        """Tells of an element whether something beside it, or beside what holds it, came, went or takes up other room for a reason that is told."""
        kin, grown, emptied = moment.new.kin, set(), set()
        for change in told:
            facts = {fact.name for fact in change.facts}
            if change.now is None:
                emptied.add(up := moment.now.get(moment.old.kin[change.was].up, -1))
            elif change.kind != "moved" and ("there" in facts or moment.resized(change.now) or not PUSHES.isdisjoint(facts)):
                grown.add(change.now)
                up = kin[change.now].up
            else:
                continue
            while up in kin and moment.resized(up):
                grown.add(up)
                up = kin[up].up
        return lambda at: any(kin[one].up in emptied or any(other != one and other in grown for other in moment.below[kin[one].up]) for one in (at, *holders(moment.new, at)))

    def _laid_on(self, moment: Moment, changes: list[Change]) -> set[int]:
        """What stands on the ground of a box that came, or no longer on that of one that went, and all to which such a box gives another look."""
        found: set[int] = set()
        for change in changes:
            new = change.was is None
            at, rows, below = (change.now, moment.news, moment.below) if new else (change.was, moment.olds, moment.held)
            if change.facts[:1] == [Fact("there", "", "new") if new else Fact("there", "gone", "")]:
                for box in under(at, below):
                    if moment.veils[new].get(box) or box == at and (row := rows.get(at)) and any(moment.says(row, name) != PAINTS[name] for name in ("background-color", "background-image", "backdrop-filter")):
                        found |= {one if new else moment.now.get(one, -1) for one in under(box, below)}
        return found

    def _follows(self, moment: Moment, at: int, shone: bool, altered: set[int | None]) -> bool:
        """Whether what shows the same picture as before looks different only with what holds it or shines through it, or in the ink that a drawing takes from there."""
        tag = moment.new.kin[at].tag
        if tag in ("svg", "img") or tag == "canvas" and not moment.look(at, "picture").endswith("?") or tag not in FILMS and moment.looks(at).keys() - {"picture", "ink"}:
            return True  # What is drawn in these, and in which ink, they say themselves.
        return shone or not altered.isdisjoint(holders(moment.new, at))

    def _elsewhere(self, moment: Moment, was: Stop, now: Stop, near: Collection[int], at: int) -> bool:
        """Whether words lie over another part of a picture than before, or at another place of an edge, as only one of the two moved. Their own account tells of all else about them."""
        def boxes(one: int) -> tuple[Box, Box] | None:
            return (was.box(rows[0]), now.box(rows[1])) if (rows := moment.drawn(one)) and rows[0].see == rows[1].see == 2 else None

        own, holds = boxes(at), {*holders(moment.new, at)}
        inside = {*under(at, moment.below)}
        for one in near:
            if one in inside or not (other := boxes(one)) or _far(*other) == _far(*own) or not any(map(_touch, own, other)):
                continue
            row, tag = moment.news[one], moment.new.kin[one].tag
            pictured = tag in DRAWN or row.look[moment.names.index("background-image")] != "none" or bool(row.words) and one not in holds
            if pictured or moment.paints(moment.new, row._replace(words=""), one) and not all(map(_within, own, other)):
                return True
        return False

    def _touch(self, moment: Moment, at: int, up: int) -> bool:
        """Whether an element begins or ends where what holds it does."""
        one, other = moment.new.rows.get(at), moment.new.rows.get(up)
        return bool(one and other) and (abs(one.y - other.y) < ONE or abs(one.y + one.h - other.y - other.h) < ONE)

    def _longer(self, moment: Moment, at: int, up: int) -> bool:
        """Whether what holds an element goes on below it for more or less than before."""
        one, other = moment.drawn(at), moment.drawn(up)
        return bool(one and other) and abs((other[1].y + other[1].h - one[1].y - one[1].h) - (other[0].y + other[0].h - one[0].y - one[0].h)) >= ONE

    def beyond(self, old: Visit, new: Visit, moments: list[Moment], changes: list[Change], seen: Collection[int]) -> set[int]:
        """The changes that no picture can show, as they lie where none was taken: at the end of a page that became shorter, or cut off by a box around them."""
        def covered(visit: Visit, rows: dict[int, Row], at: int | None) -> bool:
            row = rows.get(-1 if at is None else at)
            if not row or row.see != 2 or row.x * visit.stops[0].scale >= self.size.width:
                return False
            if row.pin:
                return meets(visit.stops[0].box(row), self.size)
            reached = row.y
            for top, bottom in sorted((stop.top, stop.top + self.size.height / stop.scale) for stop in visit.stops):
                if top <= reached + 1:
                    reached = max(reached, bottom)
            return reached + 1 >= row.y + row.h

        def shows(change: Change) -> bool:
            """Whether it would be seen in a picture, going by what the page says of itself."""
            facts, moment = {fact.name for fact in change.facts} - LAYOUT - SPOKEN, moments[0]
            if change.size or facts & {"there", "words"} or change.now is None:
                return True
            if moment.shift(change.now) != moment.shift(new.kin[change.now].up) or not moment.inherited.issuperset(facts):
                return True
            return any(row.words and not facts.isdisjoint(moment.looks(at)) for at in under(change.now, moment.below) if (row := moment.news.get(at)))

        return {index for index, change in enumerate(changes) if change.kind == "own" and index not in seen and (change.facts in ([Fact("file", "", "")], [Fact("unsure", "", "")]) or shows(change)
                and not covered(new, moments[0].news, change.now) and not covered(old, moments[0].olds, change.was))}

    def _sight(self, moment: Moment, stop: int, at: int | None) -> bool:
        row = moment.news.get(-1 if at is None else at)
        return bool(row and row.see == 2 and meets(moment.new.stops[stop].box(row), self.size))

    def _near(self, seen: Visit, stop: Stop, rows: dict[int, Row], far: float) -> set[int]:
        """What lies on the screen at a stop, or so many pixels above or below it, with all that holds it. A long page has thousands of elements elsewhere."""
        found: set[int] = set()
        start, end = -far / stop.scale, (self.size.height + far) / stop.scale
        for at, row in rows.items():
            y = row.y if row.pin else row.y - stop.top
            if row.see == 2 and y < end and y + row.h > start:
                while at in seen.kin and at not in found:
                    found.add(at)
                    at = seen.kin[at].up
        return found

    def _strayed(self, moment: Moment, was: Stop, now: Stop, near: tuple[set[int], set[int]]) -> tuple[list[tuple[int, Box]], list[tuple[int, Box]]]:
        """The elements that lie elsewhere on the screen than before, or their words do, with their boxes in either picture. What went along inside another goes without saying."""
        found: tuple[list[tuple[int, Box]], ...] = [], []
        away: dict[int, tuple[tuple[float, float], Box]] = {}  # How far, and where it draws now.
        for at, kin in moment.new.kin.items():
            if at not in near[1] and moment.pairs.get(at) not in near[0] or not (rows := moment.drawn(at)):
                continue
            before, after = was.box(rows[0]), now.box(rows[1])
            far, room = _far(before, after), max(_reach(row, moment.names) for row in rows)
            if moment.size(at) or not any(far):
                if self._reset(moment, at, rows, any(far)):
                    for side, box in zip(found, (before, after)):
                        side.append((at, _wider(box, room)))
            else:
                away[at] = far, _wider(after, room)
                if kin.up not in away or away[kin.up][0] != far or not _within(away[at][1], away[kin.up][1]):
                    for side, box in zip(found, (before, after)):
                        if meets(wide := _wider(box, room), self.size):
                            side.append((at, wide))
        return found

    def _reset(self, moment: Moment, at: int, rows: tuple[Row, Row], moved: bool) -> bool:
        """Whether the words of an element that has another size, or that is where it was, lie elsewhere for a reason that is told of another. Nobody says where those before and after it lie."""
        resized = moment.size(at) is not None
        if moment.new.kin[at].tag.startswith("::"):
            return moment.paints(moment.new, rows[1], at) and (resized or rows[1].look[moment.names.index("position")] in ("static", "relative") and moment.prompted(at))
        along = rows[0].along != rows[1].along
        if not rows[1].words or not (moved or along or rows[0].down != rows[1].down):
            return False
        return moment.prompted(at, words=True) if along and abs(rows[0].w - rows[1].w) < ONE else resized or moment.prompted(at)

    def _at(self, moment: Moment, stop: Stop, x: float, y: float) -> int:
        """The smallest element around a point."""
        around = [(box[2] * box[3], -at, at) for at, row in moment.news.items() if row.see == 2 and _around(box := stop.box(row), x, y)]
        return min(around)[2] if around else moment.root
