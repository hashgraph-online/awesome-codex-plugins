"""Tell a change from what scrolling drives. On a page that became longer, a scene, a reveal or a header that shrinks is at another point of its run, which is no change of its own."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Callable

from . import element_match
from .compare_elements import Change, Fact, Moment, near
from .compare_visit import Row, Visit

TURNS = 3  # Stops at which one property of an element is looked at again.
SHIFTS = 3  # Distances by which things on the page moved that are tried, the most common first.
SCROLLED = Fact("scroll", "", "")
AGAIN = 40  # Places at which a version is read again, those first that settle most.

Kind = tuple[str, ...]
Look = Callable[[int, list[int]], object]  # One more `Visit` to the old version or the new one, at these places, or what stood in its way.
Doubt = tuple[int | None, int | None, str]  # An element, by its numbers before and now, and what about it differs.


def _kind(seen: Visit, at: int) -> Kind:
    """The words of a line that light up one by one are of one kind."""
    up = seen.kin.get(seen.kin[at].up)
    return seen.kin[at].tag, *((up.tag, up.classes) if up else ())


class Way:
    """How the elements of both versions look on the way through the page: as it was first read, at each stop, and where it was read again."""

    def __init__(self, old: Visit, new: Visit, moments: list[Moment], high: int):
        self.sides, self.highs = (old, new), [high / seen.stops[0].scale for seen in (old, new)]  # A phone shows more of a page that it shrinks.
        self.rows: tuple[list[dict[int, Row]], ...] = [old.rows, *(moment.olds for moment in moments)], [new.rows, *(moment.news for moment in moments)]
        self.tops = [[seen.stops[0].top, *(stop.top for stop in seen.stops)] for seen in self.sides]
        self.place = {name: at for at, name in enumerate(moments[0].names)}
        self.pairs = moments[0].pairs
        self.driven: tuple[dict[Kind, set[str]], ...] = defaultdict(set), defaultdict(set)  # What of each kind is not the same at every stop.
        for seen, found in zip(self.sides, self.driven):
            for at, facts in seen.driven().items():
                found[_kind(seen, at)] |= facts
        both = [rows for rows in map(moments[0].drawn, new.kin) if rows and not (rows[0].pin or rows[1].pin)]
        # Whether something moved on the first screen, and how far things moved anywhere.
        self.stirred = any(abs(was.y - now.y) >= 1 and (was.y < self.highs[0] or now.y < self.highs[1]) for was, now in both)
        self.shifts = [*dict.fromkeys([*(shift for shift, _ in Counter(round(now.y - was.y) for was, now in both).most_common(SHIFTS)), new.height - old.height])]
        self.again: dict[tuple[int, int], dict[int, Row]] = {}  # The rows at other places, by the version and the place.

    def drives(self, moment: Moment, at: int) -> bool:
        """Whether something that differs about an element is not the same at every stop, in either version."""
        kind = _kind(self.sides[1], at)
        return not moment.looks(at).keys().isdisjoint(self.driven[0].get(kind, set()) & self.driven[1].get(kind, set()))

    def _value(self, row: Row | None, name: str) -> str | bool | None:
        return bool(row and row.see) if name == "there" else None if row is None else row.words if name == "words" else row.look[self.place[name]]

    def _sights(self, ats: tuple[int, int], turn: int) -> list[bool]:
        """Whether each version has an element in sight at a stop."""
        rows = [rows[turn].get(at) for rows, at in zip(self.rows, ats)]
        return [bool(row and row.see) and -row.h < row.y - (0 if row.pin else tops[turn]) < tall for row, tops, tall in zip(rows, self.tops, self.highs)]

    def follows(self, turn: int, change: Change, name: str) -> bool | None:
        """Whether a property differs only by the place from which it is seen, or None where that takes another look."""
        kind = _kind(self.sides[1], change.now) if change.now is not None else _kind(self.sides[0], change.was)
        if change.was is None or change.now is None:  # Only one version has it at all.
            side, at = (1, change.now) if change.was is None else (0, change.was)
            return at not in self.sides[side].rows and all("new" in found[kind] for found in self.driven)
        if any(name not in found[kind] for found in self.driven):
            return False
        ats = change.was, change.now
        if not any(self._sights(ats, turn)) and any(all(self._sights(ats, other)) for other in range(len(self.tops[0]))):
            return True  # What it looks like where a reader sees it counts.
        was, now = (rows[turn].get(at) for rows, at in zip(self.rows, ats))
        if self.tops[0][turn] == self.tops[1][turn] == 0 and not self.stirred and (not was or not now or abs(was.y - now.y) < 1):
            return False  # Nothing has been scrolled yet, and nothing lies elsewhere.
        return None

    def _places(self, side: int, turn: int, change: Change) -> dict[str, int]:
        """Where one version should look as the other does at a stop, by what may drive it: how far the page is scrolled, or what share of it; where the element, what is around it, or the scene
        that holds it lies on the screen, or what share of its way is behind it; and for what no scene holds, where other things on the page are."""
        here, one, kin = 1 - side, change.now, self.sides[1].kin
        top, (tall, high) = self.tops[here][turn], (self.highs[side], self.highs[here])
        end, last = self.sides[side].height - tall, self.sides[here].height - high
        found = {"scrolled": top, "share": top * end / last if last > 0 else 0}
        while one in kin and (row := self.rows[1][turn].get(one)) and row.pin:
            one = kin[one].up
        (there, mine), around = ([self.rows[which][turn].get((self.pairs.get(at, -1), at)[which]) for which in (side, here)] for at in (one, kin[one].up))
        if all(around):  # It may itself be moved by as much as it has been scrolled.
            found["around"] = around[0].y + top - around[1].y
        if there and mine:
            found["place"] = there.y + top - mine.y
            if one == change.now:
                found["way"] = there.y - tall + (high - mine.y + top) * (tall + there.h) / (high + mine.h)
            elif mine.h > high:
                found["scene"] = there.y + (top - mine.y) * (there.h - tall) / (mine.h - high)
        if not there or not mine or mine.y < high and mine.y + mine.h > last:  # It is on every screen of the page.
            found |= {f"beside {shift}": top + (shift if side else -shift) for shift in self.shifts}
        return {why: max(0, min(round(place), int(end))) for why, place in found.items() if -1 <= place <= end + 1}

    def settle(self, doubts: dict[Doubt, list[tuple[int, Change]]], visit: Look) -> set[Doubt]:
        """Read both versions again, each where it should look as the other does, and tell which properties one and the same reason explains at every stop."""
        often = Counter(turn for seen in doubts.values() for turn, _ in seen)
        chosen = {doubt: sorted(seen, key=lambda one: (-often[one[0]], one[0]))[:TURNS] for doubt, seen in doubts.items()}
        for side in (0, 1):
            stops = {round(self.tops[side][turn]) for seen in chosen.values() for turn, _ in seen}
            others = Counter(place for seen in chosen.values() for turn, change in seen for place in {*self._places(side, turn, change).values()} - stops)
            places = sorted(stops | {place for place, _ in others.most_common(max(0, AGAIN - len(stops)))})
            again = visit(side, places)
            if isinstance(again, Visit):
                own = element_match.match(self.sides[side], again)
                self.again |= {(side, place): {own[at]: row for at, row in again.at(number).items() if at in own} for number, place in enumerate(places)}
        return {doubt for doubt, seen in chosen.items() if set.intersection(*(self._reasons(turn, change, doubt[2]) for turn, change in seen))}

    def _runs(self, side: int, at: int, name: str) -> bool:
        """Whether an element itself, and not only one of its kind, is not the same everywhere."""
        readings = [*self.rows[side], *(rows for (one, _), rows in self.again.items() if one == side)]
        return len({self._value(row, name) for rows in readings if (row := rows.get(at))}) > 1

    def _reasons(self, turn: int, change: Change, name: str) -> set[str]:
        """By which of them one version looks as the other does at a stop. From another place it does so only nearly."""
        ats, found = (change.was, change.now), set()
        runs = all(self._runs(side, at, name) for side, at in enumerate(ats))
        for side in (0, 1):
            here, top = 1 - side, round(self.tops[1 - side][turn])
            for why, place in self._places(side, turn, change).items():
                if name == "picture" and runs:  # Nobody can say how near two drawings are.
                    found.add(why)
                elif (here, top) in self.again and (side, place) in self.again:
                    mine, other = self._value(self.again[here, top].get(ats[here]), name), self._value(self.again[side, place].get(ats[side]), name)
                    if None not in (mine, other) and (mine == other or runs and name != "there" and place != top and near(mine, other)):
                        found.add(why)
        return found


def sweep(old: Visit, new: Visit, moments: list[Moment], turns: list[tuple[int, list[Change]]], high: int, visit: Look) -> None:
    """Take out of the changes, each list with the number of its reading, what only follows from where the page was scrolled to, on screens so many pixels `high`.
    Something else must have made it longer: where nothing did, all stays."""
    way = Way(old, new, moments, high)
    own = [(change, [(change.was, change.now, fact.name) for fact in change.facts], [way.follows(turn, change, fact.name) for fact in change.facts], turn) for turn, changes in turns for change in changes if change.kind == "own"]
    doubts: dict[Doubt, list[tuple[int, Change]]] = defaultdict(list)
    for change, names, along, turn in own:
        for doubt, goes in zip(names, along):
            if goes is None:
                doubts[doubt].append((turn, change))
    same = way.settle(doubts, visit) if doubts else set()
    left = [(change, [fact for fact, doubt, goes in zip(change.facts, names, along) if not (doubt in same if goes is None else goes)]) for change, names, along, _ in own]
    if all(change.facts and not facts for change, facts in left):
        return
    for change, facts in left:
        if change.facts and not facts:
            change.kind, facts = "then", [SCROLLED]
        change.facts = facts
    # What the same script makes of another place is no fact, and worth a word all the same.
    for (_, changes), moment in zip(turns[1:], (moments[turn - 1] for turn, _ in turns[1:])):
        told = {change.now: change for change in changes}
        for at in new.kin:
            if at not in told and way.drives(moment, at):
                changes.append(Change("then", at, moment.pairs[at], [SCROLLED]))
            elif at in told and told[at].kind != "own" and not told[at].facts and way.drives(moment, at):
                told[at].kind, told[at].facts = "then", [SCROLLED]
