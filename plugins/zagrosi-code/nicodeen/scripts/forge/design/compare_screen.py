"""One screen at one width, before and now: two looks at each version, and what is different for certain."""
from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Collection, Sequence
from dataclasses import dataclass, field
from functools import partial
from typing import Any, NamedTuple

from . import browser as _browser
from . import design_look as _look
from . import design_plan, element_match, scroll_driven, site_pages
from .compare_elements import Change, Fact, Moment, merged, stays
from .compare_pixels import SPOKEN, Box, Pictures, beside, meets
from .compare_visit import Kin, Row, Stop, Visit, clean, server_path, visit
from .compare_words import names, says
from .element_readings import held_by, holders, under
from .picture_files import FILMS, FRAMES, replaced

PLAIN = (".css", ".html", ".htm")  # Files that draw no picture.
FONTS = (".woff2", ".woff", ".ttf", ".otf")
PHOTOS = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".avif")  # And files that no script draws from, but on a canvas.
# Facts that may differ between two visits to one version, and the properties by which scripts move and fade things.
RESTLESS = {"words", "title", "options", "there", "place", "picture", "lines", "breaks", "transform", "translate", "rotate", "scale", "opacity", "inset", "clip-path", "filter"}
Unsteady = dict[int, set[str]]  # What differs about an element between two visits to one version, by its number.
Face = tuple[int, ...]  # The same numbers for the same look: how each element looks, and then the picture of each stop.


class Mark(NamedTuple):
    """Where a change lies in the two pictures of a stop."""
    change: int
    before: Box | None
    now: Box | None


class Shot(NamedTuple):
    """The two pictures of one stop, for people."""
    before: bytes
    now: bytes
    marks: list[Mark]


@dataclass
class Told:
    """One change with what a reader needs to know of its element."""
    kind: str  # `own`, `then` or `moved`, as in `Change`.
    name: str
    says: str
    tag: str
    classes: str
    meant: bool
    hidden: bool  # Whether it is on the page and out of sight in both versions, such as in a menu that is closed.
    facts: list[Fact]
    size: tuple[float, float, float, float] | None
    shift: tuple[float, float]


@dataclass
class Screen:
    """What became of a screen at one width."""
    state: str = "same"  # Or `changed`, `new`, `lost`, `absent` from both versions, `led` to another page in both, or `unread` where something kept it from being compared.
    why: str = ""  # What keeps it from being opened or compared, as the end of a sentence that its name begins.
    once: str = ""  # What kept it from being looked at twice, so that nobody knows what differs from visit to visit.
    looked: bool = True  # Whether the old version had to be opened at all.
    failed: bool = False  # Whether that is the browser's or a server's trouble, and says nothing of the page.
    fits: int = 0  # Which of the selectors of what was meant to change fit something here, a bit for each.
    trouble: list[str] = field(default_factory=list)  # What is wrong with it now and was not before.
    changes: list[Told] = field(default_factory=list)
    unseen: int = 0  # Changes that no picture shows.
    unsteady: list[str] = field(default_factory=list)  # Elements that also differ between two visits to the same version.
    taller: int = 0
    shots: list[Shot] = field(default_factory=list)
    faces: tuple[Face, Face] = ((), ())  # Before and now.
    missed: dict[str, bool] = field(default_factory=dict)  # What a version asked its own server for in vain and the other did not get either, as in `Visit`.
    asked: set[str] = field(default_factory=set)  # And all that it asked for.
    leads: str = ""  # Where the new version led by itself, as in `Visit`.

    def like(self, other: Screen) -> bool:
        """Whether by their elements both versions look as they did at another time, with the same changes. A shade of a pixel here and there may be another one on any visit."""
        return [face[:1] for face in self.faces] == [face[:1] for face in other.faces] and (self.changes, self.trouble) == (other.changes, other.trouble)


class Gone(NamedTuple):
    """Why one version of a screen could not be looked at."""
    verb: str  # `be opened`, `be reached` or `be read`.
    reason: str
    answered: int = 0  # What the server said, if that is why.
    trouble: bool = False  # Whether nobody answers there, or the page keeps the browser from working.

    @property
    def failed(self) -> bool:
        """Whether that is the browser's or a server's trouble, and says nothing of the page."""
        return self.trouble or self.answered >= 500

    def __str__(self) -> str:
        return f"{self.verb}: {self.reason}"


@dataclass
class Apart:
    """What differs between two visits, and at which stops each part of it can be seen."""
    old: Visit
    new: Visit
    pairs: element_match.Pairs
    changes: list[Change] = field(default_factory=list)
    seen: dict[int, set[int]] = field(default_factory=dict)
    beyond: set[int] = field(default_factory=set)  # The changes that lie where no picture was taken.
    early: set[int] = field(default_factory=set)  # Those that are there only until somebody scrolls the page.

    @classmethod
    def between(cls, pictures: Pictures, old: Visit, new: Visit, pairs: element_match.Pairs, files: Collection[str] | None = None, look: scroll_driven.Look = lambda *_: None,
                served: bool = False) -> Apart:
        """Compare two visits. `files` are the changed ones that the new page asked for: of a page that is `served` by a program its pictures, and else whatever Git tells of. `look` visits either version again."""
        found = cls(old, new, pairs)
        plain = all(file.lower().endswith(PLAIN) for file in files or ())  # A picture may have been replaced where none of ours shows it.
        if plain and [stop[:4] for stop in old.stops] == [stop[:4] for stop in new.stops] and list(old.rows.items()) == list(new.rows.items()) and old.kin == new.kin and old.opening == new.opening:
            return found
        same = files is not None and (served or all(file.lower().endswith(PLAIN + FONTS + PHOTOS) for file in files)) and old.scripts == new.scripts
        moments = [Moment(old, new, pairs, old.at(stop), new.at(stop), same, plain, tuple((one.top, one.top + pictures.size.height / one.scale) for one in (was, now)))
                   for stop, (was, now) in enumerate(zip(old.stops, new.stops))]
        turns = [(0, list(Moment(old, new, pairs, old.rows, new.rows, same, plain).changes()))]
        turns += [(stop + 1, list(moment.changes())) for stop, (moment, was, now) in enumerate(zip(moments, old.stops, new.stops)) if was.rows or now.rows]
        shifted = old.height != new.height or any(was.top != now.top for was, now in zip(old.stops, new.stops)) or any(change.size or any(change.shift) for change in turns[0][1])
        if shifted:
            scroll_driven.sweep(old, new, moments, turns, pictures.size.height, look)
        found.changes = merged([*(changes for _, changes in turns), stays(moments)])
        shows = replaced(old, new, files, served, same and plain)
        if served:  # A program may name its folder in what it answers, so of a page in this one only the picture tells.
            shows.update({at: None for at, other in shows.items() if other and new.kin[at].tag in FRAMES})
        found.seen = pictures.visible(old, new, moments, found.changes, shows, files is not None)
        found.beyond = pictures.beyond(old, new, moments, found.changes, found.seen)
        early = found._opening(Moment(old, new, pairs, old.rows | old.opening, new.rows | new.opening, same, plain))
        found.early |= {*range(len(found.changes), len(found.changes) + len(early))}
        found.changes += early
        # A film that the scroll winds is at another picture then, too, unless a script or a picture may have changed.
        if shifted and same and plain:
            own = [change for change in found.changes if change.kind == "own"]
            films = [change for change in own if change.facts == [Fact("picture", "", "")] and new.kin[change.now].tag in (FILMS if old.frames == new.frames else FILMS - FRAMES)]
            for change in films if len(films) < len(own) else ():
                change.kind = "then"
        return found

    def _opening(self, moment: Moment) -> list[Change]:
        """What differs only until somebody scrolls the page, such as which link of a menu is marked as it opens. What the same scripts show further up or down goes by that."""
        told = {(change.now, change.was): {fact.name for fact in change.facts} for change in self.changes}
        found = []
        for change in moment.changes() if self.old.opening or self.new.opening else ():
            facts = [fact for fact in change.facts if fact.name not in told.get((change.now, change.was), ())]
            if change.kind == "own" and facts and (change.now in self.new.opening or change.was in self.old.opening):
                went = moment.redrawn and change.now is not None and moment.shift(change.now)[1]
                found.append(Change("then", change.now, change.was, [Fact("scroll", "", "")]) if went else Change("own", change.now, change.was, [*facts, Fact("opening", "", "")]))
        return found

    def ends(self, size: _look.View, most: int) -> list[tuple[int, int]]:
        """Up to so many places, before and now, for pictures of what changed where no stop shows it, such as at the end of a page that became shorter."""
        found: list[tuple[int, int]] = []
        back = {was: at for at, was in self.pairs.items()}
        for change in (self.changes[index] for index in sorted(self.beyond)):
            side = int(change.now is not None)
            seen, other, pairs = (self.new, self.old, self.pairs) if side else (self.old, self.new, back)
            row = seen.rows.get(change.now if side else change.was)
            if len(found) >= most or not row or row.see != 2 or row.pin or any(place[side] <= row.y <= place[side] + size.height * 0.8 for place in found):
                continue
            top = max(0, min(round(row.y - size.height / 4), seen.height - size.height))
            there = beside(other, seen, pairs, [top])[0]
            found.append((there, top) if side else (top, there))
        return found

    def unsteady(self) -> Unsteady:
        """The same difference between two visits to one version is no change."""
        found: Unsteady = defaultdict(set)
        for change in self.changes:
            if change.kind == "held":
                continue
            facts = {fact.name for fact in change.facts if fact.name != "opening"} | ({"size"} if change.size else set()) | ({"place"} if any(change.shift) else set())
            if change.was is None:  # What came has no number in the first visit, but what holds it has.
                found[self.pairs.get(self.new.kin[change.now].up, -1)] |= {"inside", _sort(self.new.kin[change.now])}
            else:
                found[change.was] |= facts
                if "there" in facts:
                    found[self.old.kin[change.was].up] |= {"inside", _sort(self.old.kin[change.was])}
        return found

    def at_home(self) -> tuple[Unsteady, Unsteady]:
        """The elements of either version that say nothing new but the page's own address, which is another one for each version."""
        found: tuple[Unsteady, Unsteady] = defaultdict(set), defaultdict(set)
        for change in self.changes:
            if any(fact.name == "words" and fact.before.replace(self.old.host, "") == fact.now.replace(self.new.host, "") for fact in change.facts):
                for side, at in zip(found, (change.was, change.now)):
                    side[at] |= {"words", "size", "place", "picture"}
        return found


def _sort(kin: Kin) -> str:
    """What an element has in common with others that come and go in the same place."""
    return f"<{kin.tag} {kin.classes}>"


def _steady(apart: Apart, loose: tuple[Unsteady, Unsteady]) -> tuple[dict[int, Change], set[int]]:
    """The changes, by their place in the list, without what also differs from visit to visit, and those that lost something by it."""
    if not any(loose):
        return dict(enumerate(apart.changes)), set()
    sides = [(apart.old, loose[0], held_by(apart.old.kin)), (apart.new, loose[1], held_by(apart.new.kin))]
    back = {was: at for at, was in apart.pairs.items()}
    kept, less = {}, set()
    for index, change in enumerate(apart.changes):
        # What comes and goes there on other visits, in either version.
        kin = apart.new.kin[change.now] if change.now is not None else apart.old.kin[change.was]
        homes = (apart.pairs.get(kin.up), kin.up) if change.now is not None else (kin.up, back.get(kin.up))
        passing = _sort(kin) in set().union(*(wild.get(home, set()) for wild, home in zip(loose, homes)))
        own, around, near = set(), set(), set()
        for (seen, wild, below), at in zip(sides, (change.was, change.now)):
            above = [at, *holders(seen, at)] if at in seen.kin else []
            own |= wild.get(at, set())
            around |= set().union(*(wild.get(one, set()) for one in above))
            near |= around.union(*(wild.get(one, set()) for one in under(at, below) if at is not None))
        facts = [fact for fact in change.facts if fact.name not in own and not (fact.name == "there" and passing)
                 and not (fact.name == "picture" and near - {"place", "file", "unsure"}) and not (fact.name == "lines" and "size" in own)]
        size, shift = None if own & {"size", "inside"} else change.size, (0, 0) if "place" in around else change.shift
        if (facts, size, shift) != (change.facts, change.size, change.shift):
            less.add(index)
        if {fact.name for fact in facts} - {"opening"} or size or change.kind == "moved" and any(shift):
            kept[index] = Change(change.kind, change.now, change.was, facts, size, shift)
    return kept, less


def _chosen(seen: dict[int, set[int]], most: int) -> list[int]:
    """The fewest stops that show every change, or most of them."""
    left, found = {index: stops for index, stops in seen.items() if stops}, []
    while left and len(found) < most:
        best = max({stop for stops in left.values() for stop in stops}, key=lambda stop: (sum(stop in stops for stops in left.values()), -stop))
        found.append(best)
        left = {index: stops for index, stops in left.items() if best not in stops}
    return sorted(found)


def _reach(browser: _browser.Browser, look: Callable[..., Visit], site: str, **more: Any) -> Visit | Gone:
    """A visit, or what stood in its way. One page that nobody can read leaves the answer for all others as it is, as long as the browser itself is well."""
    late = None
    while True:
        try:
            seen = look(site, **more)
            if seen.status >= 400:
                return Gone("be opened", f"the server answers {seen.status}", seen.status)
            if not seen.broken:
                return seen
            why = seen.broken
        except design_plan.LostStep as exc:
            return late or Gone("be reached", clean(str(exc)))
        except _browser.BrowserError as exc:
            browser.call("Browser.getVersion", seconds=10)
            if isinstance(exc, _browser.Unreachable):
                return Gone("be opened", clean(str(exc).partition(": ")[2]), trouble=not isinstance(exc, _browser.NoPage))
            waited = str(exc).rpartition(" within ")[2].rstrip(".") if isinstance(exc, _browser.Unanswered) else ""
            why = f"it did not answer within {waited}" if waited else clean(str(exc))
        if late:
            return late
        # On a busy computer the browser loses a frame now and then, or a file on its way. A page that hangs, or whose server hangs up on it, does so again.
        late = Gone("be read", why, trouble=True)


def compare(browser: _browser.Browser, old: str, new: str, size: _look.View, how: dict[str, Any], start: float, *, path: str = "", whole: bool, meant: Sequence[str] = (),
            files: Callable[[], list[str] | None] = lambda: None, served: bool = False, sharp: int = 0, light: Screen | None = None) -> Screen | None:
    """Look at the screen that lies at `path` in both versions. `files` gives, once the new one is loaded, the changed files that it asked for, where that is known, which it is not
    where programs have `served` them. Up to `sharp` places of what changed come with pictures for people. In the dark, `light` is what became of it in the light: a screen that has no look
    for the dark in either version gives None."""
    fonts: list[str] = []  # Those that changed, once that is known.
    seek = partial(_reach, browser, partial(visit, browser, size=size, how=how, start=start, path=path, whole=whole, meant=meant))

    def reach(site: str, **more: Any) -> Visit | Gone:
        return seek(site, stale=fonts if site == old else (), **more)

    now = reach(new, served=served)
    if isinstance(now, Gone):
        was = reach(old)
        if isinstance(was, Gone):
            why = next((one for one in (now, was) if one.failed), now)
            return Screen("unread" if why.failed else "absent", f"cannot {why.verb} in either version: {why.reason}", failed=why.failed)
        return Screen("lost", f"can no longer {now}", failed=now.trouble and now.verb == "be opened", fits=was.fits)
    if now.landed and not site_pages.itself(path, now.landed) and isinstance(was := reach(old), Visit) and was.landed == now.landed:
        return Screen("led", f"leads to {site_pages.shown(now.landed)} in both versions. Name that page, or give design.json a state whose steps lead past it.", leads=now.landed)
    changed, as_lit = files(), light is not None and _face(now) == light.faces[1]
    fonts += [file for file in changed or () if file.lower().endswith(FONTS)]
    if changed == []:
        screen = Screen(looked=False, faces=((), _face(now)), fits=now.fits, leads=now.landed)
        return None if light and screen.like(light) else screen
    # Where only styles and pages changed, the elements tell of a look for the dark. A picture further down may have one of its own.
    if as_lit and changed and all(file.lower().endswith(PLAIN) for file in changed) and _face(reach(old, places=lambda _: [now.stops[0].top])) == light.faces[0][:2]:
        return None
    was = reach(old, places=lambda seen: beside(seen, now, element_match.match(seen, now), [stop.top for stop in now.stops]), served=served)
    if isinstance(was, Gone):
        if was.failed or was.answered not in (0, 404, 410):  # It may well have been there.
            return Screen("unread", f"cannot be compared, as the old version cannot {was}", failed=True, fits=now.fits)
        shown = reach(new, places=lambda _: [now.stops[0].top], fine=[0]) if sharp or now.problems else now
        seen = [now, *([shown] if isinstance(shown, Visit) else [])]
        return Screen("new", f"could not {was}", trouble=_trouble([], seen, size), shots=[Shot(b"", seen[-1].stops[0].fine, [])] if sharp else [], faces=((), _face(now)), fits=now.fits, missed=now.missed, leads=now.landed)
    if as_lit and _face(was) == light.faces[0]:
        return None
    pictures = Pictures(browser, size)
    apart = Apart.between(pictures, was, now, element_match.match(was, now), now.replaced(was) if served else changed, lambda side, tops: reach((old, new)[side], places=lambda _: tops, drawn=False), served)
    own = {index: at for index, at in apart.seen.items() if at and (apart.changes[index].kind == "own" or any(fact.name == "stays" for fact in apart.changes[index].facts))}
    stops, doubt = _chosen(own or apart.seen, sharp), _doubt(apart, changed is None)
    at, ends = [*range(len(now.stops))] if doubt else stops, apart.ends(size, sharp - len(stops))
    again, missed = [], ""
    if at or ends:
        places = [[*(seen.stops[stop].top for stop in at), *(end[side] for end in ends)] for side, seen in enumerate((was, now))]
        fine = [*map(at.index, stops), *range(len(at), len(at) + len(ends))]
        looks = [reach(site, places=lambda _, tops=tops: tops, fine=fine, served=served) for site, tops in zip((old, new), places)]
        missed = next((str(lost) for lost in looks if isinstance(lost, Gone)), "")  # A step that deletes something can be taken once.
        again = [] if missed else looks
    loose = apart.at_home()
    if doubt and again:
        for wild, seen, other in zip(loose, (was, now), again):
            for number, facts in Apart.between(pictures, seen, other, element_match.match(seen, other)).unsteady().items():
                wild[number] |= facts
            for number, other_file in replaced(other, seen, (), served, True).items():
                wild[number] |= {"file", "unsure"} if other_file else set()  # A server may write a page or a picture anew each time.
    elif served:  # So nobody knows whether another file is another one.
        for change in apart.changes:
            change.facts = [Fact("unsure", "", "") if fact.name == "file" else fact for fact in change.facts]
    shots = [(stop, *(seen.stops[at.index(stop)] for seen in again)) for stop in stops] + [(None, *(seen.stops[len(at) + number] for seen in again)) for number in range(len(ends))] if again else [
        (stop, was.stops[stop], now.stops[stop]) for stop in stops]
    screen = _told(apart, *_steady(apart, loose), shots, size)
    screen.faces, screen.fits, screen.trouble = (_face(was), _face(now)), was.fits | now.fits, _trouble([was, *again[:1]], [now, *again[1:]], size)
    screen.state, screen.once = "changed" if screen.changes or screen.trouble else "same", missed if doubt else ""
    screen.asked, screen.leads = was.asked | now.asked, now.landed
    screen.missed = {path: vital for one, other in ((was, now), (now, was)) for path, vital in one.missed.items() if path in other.missed or path not in map(server_path, other.asked)}
    return None if light and screen.like(light) else screen


def _face(seen: Visit | Gone) -> Face:
    return () if isinstance(seen, Gone) else (hash(tuple((at, *row[:-1]) for at, row in seen.rows.items())), *(hash(stop.picture) for stop in seen.stops))


def _doubt(apart: Apart, served: bool) -> bool:
    """Whether something differs that may do so from visit to visit: words, pictures, what comes and goes, or a complaint in the console. A colour or a file that was edited does not,
    unless the page is `served` by a program, which may choose one. Where no picture shows any of it, one more look tells whether there is anything to say."""
    unseen = not any(apart.seen.values())
    return any(note not in apart.old.problems for note in apart.new.problems) or any(
        change.kind == "own" and (served or change.facts != [Fact("file", "", "")] and (unseen or not change.facts or any(fact.name in RESTLESS for fact in change.facts))) or change.facts == [Fact("picture", "", "")]
        for change in apart.changes)


def _trouble(before: list[Visit], after: list[Visit], size: _look.View) -> list[str]:
    """What is wrong on every visit now, and was on none before. A page that is new has none."""
    now, edge = after[0], size.width + 1
    found = [f"runs {now.width - size.width} px past the edge of its screen"] if now.width > edge and all(was.width <= edge for was in before[:1]) else []
    return found + [f"logs {note}" for said, note in now.problems.items() if all(said in seen.problems for seen in after) and not any(said in seen.problems for seen in before)]


def _told(apart: Apart, kept: dict[int, Change], less: set[int], shots: list[tuple[int | None, Stop, Stop]], size: _look.View) -> Screen:
    """The changes in the words of the page, and where they are in the pictures: of a stop, by its number, or of a place that none of them shows."""
    was, now, seen = apart.old, apart.new, apart.seen
    called, below = (names(was), names(now)), (held_by(was.kin), held_by(now.kin))
    screen = Screen(taller=now.height - was.height if was.stops[0].scale == now.stops[0].scale else 0)  # A phone makes a page higher that it shrinks.

    def told(index: int, change: Change) -> Told:
        side, at = (0, change.was) if change.now is None else (1, change.now)
        kin = (was, now)[side].kin[at]
        meant = bool(kin.meant or change.was is not None and was.kin[change.was].meant)
        hidden = index in apart.beyond and not any(row and row.see == 2 for row in (was.rows.get(change.was), now.rows.get(change.now)))
        return Told(change.kind, called[side](at), says((was, now)[side], at, below[side]), kin.tag, kin.classes, meant, hidden, change.facts, change.size, change.shift)

    numbers: dict[int, int] = {}
    for index, change in kept.items():
        if change.kind == "held":
            continue
        if change.kind == "moved" or seen.get(index) or index in apart.beyond | apart.early or not SPOKEN.isdisjoint(fact.name for fact in change.facts):
            numbers[index] = len(screen.changes)
            screen.changes.append(told(index, change))
        else:
            screen.unseen += 1
    if not any(change.kind != "moved" for change in screen.changes):  # Nothing in sight is different.
        screen.changes.clear()
        numbers.clear()
    screen.unsteady = list(dict.fromkeys(told(index, apart.changes[index]).name for index in sorted(less) if apart.changes[index].kind != "held" and (seen.get(index) or index in apart.beyond | apart.early)))
    for stop, *views in shots:
        sides: list[dict[int, Row]] = [seen.rows if stop is None else seen.at(stop) for seen in (was, now)]
        marks = []
        for index, number in numbers.items():
            rows = [side.get(at) for side, at in zip(sides, (kept[index].was, kept[index].now))]
            boxes = [view.box(row) if row and row.see == 2 else None for view, row in zip(views, rows)]
            if stop in seen.get(index, ()) if stop is not None else index in apart.beyond and any(box and meets(box, size) for box in boxes):
                marks.append(Mark(number, *boxes))
        if marks:
            screen.shots.append(Shot(*(view.fine or view.picture for view in views), marks))
    return screen
