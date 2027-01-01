"""Which element of a page was which in an older version of it, whatever was renamed, wrapped, moved or put in between."""
from __future__ import annotations

from collections import Counter, defaultdict
from collections.abc import Container, Hashable, Iterator
from difflib import SequenceMatcher
from itertools import accumulate
import re

from .compare_visit import Kin, Visit, unbroken

COUNTED = re.compile(r"\d{3,}|[:«]r|_r_")  # An id that a library counts out is another one after the next change.
ALIKE = 0.34  # Of the words, classes and parts of two elements, how much they share when one may be the other rewritten.
LEVEL = 0.3  # What the same tag and classes count for, or the same parts in rows that have the same.
DIGIT = re.compile(r"\d")
WIDE = 80  # Neighbours that are compared one by one. In a longer row those with the same tag and classes find each other in their order.
BOXES = 3  # How many boxes that were put around something at once are seen through, and how many of what is in one tell.


class Pairs(dict[int, int]):
    """For each element of the new page that was there before, its number in the old one."""

    def __init__(self) -> None:
        super().__init__()
        self.away: set[int] = set()  # Those that stand among others now, or in another order.
        self.boxed: set[int] = set()  # Those that only got or lost a box around them, which may lie where they did.


class _Tree:
    """A page's elements, with what each holds."""

    def __init__(self, seen: Visit, known: dict[Hashable, int]):
        self.kin = seen.kin
        self.words = {at: unbroken(row.words) if (row := seen.first(at)) else "" for at in seen.kin}
        self.below: dict[int, list[int]] = defaultdict(list)
        for at, kin in self.kin.items():
            self.below[kin.up].append(at)
        self.whole: dict[int, int] = {}  # The same number for the same element with the same things in it, in both pages.
        self.weighty: set[int] = set()  # Those that say something, by which they can be told from others.
        for at in reversed(self.kin):
            kids = self.below[at]
            self.whole[at] = known.setdefault((self.kin[at][1:6], self.words[at], tuple(self.whole[kid] for kid in kids)), len(known))
            if self.words[at] or self.kin[at].label or steady_id(self.kin[at]) or not self.weighty.isdisjoint(kids):
                self.weighty.add(at)

    def bag(self, at: int) -> Counter[str]:
        """What an element is made of."""
        found = Counter(self.kin[at].classes.split())
        waiting = [at]
        while waiting:
            one = waiting.pop()
            found.update(self.words[one].lower().split() + self.kin[one].label.lower().split())
            waiting += self.below[one]
            found.update(self.kin[kid].tag for kid in self.below[one])
        return found


def steady_id(kin: Kin) -> str:
    """The id an element keeps from one build to the next, or the one its tests know it by."""
    return kin.test or ("" if COUNTED.search(kin.id) else kin.id)


class _Match:
    def __init__(self, old: Visit, new: Visit):
        known: dict[Hashable, int] = {}
        self.old, self.new = _Tree(old, known), _Tree(new, known)
        self.now: dict[int, int] = {}  # By the element's number before.
        self.was = Pairs()  # By its number now.

    def pair(self, old: int, new: int) -> None:
        """Take two elements for the same one, and pair what they hold."""
        waiting = [(old, new)]
        while waiting:
            old, new = waiting.pop()
            if old in self.now or new in self.was:
                continue
            self.now[old], self.was[new] = new, old
            olds, news = self.old.below[old], self.new.below[new]
            if self.old.whole[old] == self.new.whole[new]:
                waiting += zip(olds, news)
            else:
                waiting += self.align([at for at in olds if at not in self.now], [at for at in news if at not in self.was])

    def key(self, tree: _Tree, at: int, level: int) -> Hashable:
        """What two neighbours must have in common, less at each level."""
        kin, words = tree.kin[at], tree.words[at]
        if level == 0:
            return tree.whole[at] if at in tree.weighty else None
        if level == 1:
            return (kin.tag, own) if (own := steady_id(kin)) else (kin.tag, kin.classes, kin.label, words) if words or kin.label else None
        if level == 2:
            return (kin.tag, kin.label, words) if words or kin.label else None
        return kin.tag, steady_id(kin), kin.classes

    def align(self, olds: list[int], news: list[int], level: int = 0) -> list[tuple[int, int]]:
        """Pair two rows of neighbours: the same ones first, then those left between them by less and less."""
        if not olds or not news:
            return []
        if level == 4 or level == 3 and max(len(olds), len(news)) <= WIDE:
            return self.alike(olds, news)
        keys = [[(level, at, side) if (key := self.key(tree, at, level)) is None else key for at in row] for side, (tree, row) in enumerate(((self.old, olds), (self.new, news)))]
        found, i, j = [], 0, 0
        # In a long list all rows may have the same key, and looking for the longest run among them would take minutes.
        alike = len({*keys[0], *keys[1]}) == 1
        for start, other, length in [(0, 0, min(len(olds), len(news)))] if alike else SequenceMatcher(None, *keys, autojunk=False).get_matching_blocks():
            found += self.align(olds[i:start], news[j:other], level + 1)
            found += zip(olds[start:start + length], news[other:other + length])
            i, j = start + length, other + length
        return found

    def alike(self, olds: list[int], news: list[int]) -> list[tuple[int, int]]:
        """Pair neighbours that were rewritten, in their order, so that they have most in common: much of the same in them, their tag and classes, or the same parts where there are as many as before.
        Where some were put in a box, or taken out of one, they are paired and not the box."""
        def shape(tree: _Tree, at: int) -> tuple[str, ...]:
            return tree.kin[at].tag, *(tree.kin[kid].tag for kid in tree.below[at])

        level = [shape(self.old, at) for at in olds] == [shape(self.new, at) for at in news]
        if len(olds) > WIDE or len(news) > WIDE:
            return list(zip(olds, news)) if level else []
        bags = [[tree.bag(at) for at in row] for tree, row in ((self.old, olds), (self.new, news))]
        often = Counter(word for row in bags for bag in row for word in bag)

        def weight(bag: Counter[str]) -> float:  # What all rows say tells none of them, and a number less than a name.
            return sum(count * min(1, 2 / often[word]) * (0.25 if DIGIT.search(word) else 1) for word, count in bag.items())

        def share(one: Counter[str], other: Counter[str]) -> float:
            return 2 * weight(one & other) / (weight(one) + weight(other) or 1)

        def opened(tree: _Tree, row: list[int], made: list[Counter[str]], other: _Tree, rest: list[int], known: list[Counter[str]]) -> list[int]:
            """A row with what is in a box in place of the box, where that is what the other row holds and nothing there has more in common with the box itself."""
            kept, found, keys = defaultdict(list), [], [self.key(tree, at, 3) for at in row]
            for at, bag in zip(rest, known):
                kept[self.key(other, at, 3)].append(bag)
            for at, bag, own in zip(row, made, keys):
                rival = max((weight(one & bag) for key, those in kept.items() if key[0] == own[0] and key not in keys for one in those), default=0)  # What the box may be itself, by another class now.
                around = own not in kept and any(share(one, held) >= ALIKE and weight(one & held) >= rival for key, held in self.inside(tree, at, kept) for one in kept[key])
                found += tree.below[at] if around else [at]
            return found

        if (inside := opened(self.new, news, bags[1], self.old, olds, bags[0])) != news:
            return self.align(olds, inside)
        if (inside := opened(self.old, olds, bags[0], self.new, news, bags[1])) != olds:
            return self.align(inside, news)
        best = [[0.0] * (len(news) + 1) for _ in range(len(olds) + 1)]  # The most that the rows from here on can have in common.
        common = [[0.0] * len(news) for _ in olds]
        for i, old in reversed([*enumerate(olds)]):
            for j, new in reversed([*enumerate(news)]):
                if self.old.kin[old].tag == self.new.kin[new].tag:
                    much = share(bags[0][i], bags[1][j])
                    common[i][j] = much + LEVEL if level or self.key(self.old, old, 3) == self.key(self.new, new, 3) else much if much >= ALIKE else 0
                best[i][j] = max(best[i + 1][j], best[i][j + 1], best[i + 1][j + 1] + common[i][j] if common[i][j] else 0)
        found, i, j = [], 0, 0
        while i < len(olds) and j < len(news):
            if common[i][j] and best[i][j] == best[i + 1][j + 1] + common[i][j]:
                found.append((olds[i], news[j]))
                i, j = i + 1, j + 1
            else:
                i, j = (i + 1, j) if best[i][j] == best[i + 1][j] else (i, j + 1)
        return found

    def inside(self, tree: _Tree, box: int, keys: Container[Hashable]) -> Iterator[tuple[Hashable, Counter[str]]]:
        """The first few elements in a box, or in boxes in it, that have one of these tags and classes: that, and what each is made of."""
        row, often = [box], Counter()
        for _ in range(BOXES):
            row = [kid for one in row for kid in tree.below[one]]
            for one in row:
                if (key := self.key(tree, one, 3)) in keys and often[key] < BOXES:
                    often[key] += 1
                    yield key, tree.bag(one)

    def rejoin(self) -> None:
        """Find what went to another place: with all that is in it, by its name, or by its words; then the boxes around what was found."""
        for level in (0, 1, 2):
            places: list[dict[Hashable, list[int]]] = [defaultdict(list), defaultdict(list)]
            for tree, found in zip((self.old, self.new), places):
                for at in tree.kin:
                    if (key := self.key(tree, at, level)) is not None:
                        found[key].append(at)
            for key, news in places[1].items():
                # A button that every row has did not move from a row that went to one that came: all that have this key are away from their places, or none.
                olds = places[0].get(key, [])
                if len(olds) == len(news) and self.now.keys().isdisjoint(olds) and self.was.keys().isdisjoint(news):
                    self.was.away.update(news)
                    for old, new in zip(olds, news):
                        self.pair(old, new)
        for new in reversed(self.new.kin):
            if new not in self.was:
                homes = Counter(self.old.kin[self.was[kid]].up for kid in self.new.below[new] if kid in self.was)
                if homes and (old := homes.most_common(1)[0][0]) in self.old.kin and old not in self.now:
                    self.pair(old, new)

    def box(self) -> None:
        """Tell what only got or lost a box around it, be it among what went away: it stands in the same order with all else that the same element holds."""
        def home(tree: _Tree, at: int, known: Container[int]) -> int:
            while (at := tree.kin[at].up) in tree.kin and at not in known:
                pass
            return at

        rows: dict[int, list[int]] = defaultdict(list)
        for at in self.new.kin:
            if at in self.was:
                rows[home(self.new, at, self.was)].append(at)
        order = {at: place for place, at in enumerate(self.old.kin)}
        found = self.was.away | {at for at, was in self.was.items() if any(up in tree.kin and up not in known for tree, up, known in ((self.new, self.new.kin[at].up, self.was), (self.old, self.old.kin[was].up, self.now)))}
        for holds, row in rows.items():
            if found.isdisjoint(row):
                continue
            places = [order[self.was[at]] for at in row]
            before, behind = [-1, *accumulate(places, max)], [*accumulate(places[::-1], min)][::-1][1:] + [len(order)]
            self.was.boxed |= {at for at, place, low, high in zip(row, places, before, behind)
                               if at in found and low < place < high and home(self.old, self.was[at], self.now) == self.was.get(holds, -1)}
        self.was.away -= self.was.boxed


def match(old: Visit, new: Visit) -> Pairs:
    """Find each element of the new page in the old one."""
    pages = _Match(old, new)
    for one, two in pages.align(pages.old.below[-1], pages.new.below[-1]):
        pages.pair(one, two)
    pages.rejoin()
    pages.box()
    return pages.was
