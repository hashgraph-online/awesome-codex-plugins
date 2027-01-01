"""One visit to one version of a page: what it shows at each stop of the scroll, as a list of its elements and as a picture."""
from __future__ import annotations

import base64
from collections import defaultdict
from collections.abc import Callable, Collection, Iterable, Iterator, Sequence
from dataclasses import dataclass, field
from functools import reduce
from operator import or_
import re
from typing import Any, NamedTuple
from urllib.parse import unquote, urlsplit

from ..core import redaction
from . import browser as _browser
from . import design_look as _look
from . import design_plan, page_script, site_pages
from .held_page import HeldPage

SEEN, SEEN_SHA256 = "design_seen.js", "75420f0d3419f24beab57e43c592908f052a35e0dbe0af6adf9ac17d5a3a3830"
WROTE, WROTE_SHA256 = "design_wrote.js", "ae70b7d4219ee4f388db6a5659fbcc8b805f6378d675f73972223b18a5410bba"
ENTRANCE, REST, PASS = 2000, 700, 100  # Milliseconds a page lives as it opens, at each stop, and at each step of the first read-through.
TRAIL = 1500  # And at a place that is only read, so that what trails behind the scroll has caught up.
QUERY = re.compile(r"""((?:https?:/)?/[^\s?#"']*)\?[^\s)"']+""")
PLACE = re.compile(r":\d+(?::\d+)?\b")  # Of a line in a script.
WORDLESS = {"Stylesheet", "Font", "Image", "Media", "EventSource", "Preflight", "Ping", "CSPViolationReport"}  # What a page asks for that gives its scripts nothing to go by, or not as one file.
VERSIONED = re.compile(r"""(["'][^"'\s?]*)\?[tv]=[\w.-]+(?=\\?["'&])""")  # What a server adds to the address of a file in a script, which is another one after each build.
LONGEST = 40_000  # Pixels that are read through before the first stop.
ROUND = 8  # The read-through takes a multiple of so many steps, for what moves by the clock is elsewhere after one step more, on a page that is only a little longer.


def server_path(address: str) -> str:
    """Where a picture lies on its server. A page may give an address that is none."""
    try:
        return unquote(urlsplit(address).path)
    except ValueError:
        return ""


def unbroken(words: str) -> str:
    """Words without the marks of where somebody has them go on in the next line."""
    return words.replace("↵ ", "")


def clean(words: str) -> str:
    """Words of a page as an answer may hold them. What follows the question mark of an address may be a key, or another number on each visit."""
    return redaction.redact(QUERY.sub(r"\1", words))


class Kin(NamedTuple):
    """What an element is, whichever way it looks."""
    up: int  # The number of the element that holds it.
    tag: str
    id: str
    test: str
    classes: str
    label: str
    meant: int  # Which of the selectors of what was meant to change fit it or what holds it, a bit for each.


# Each property that is given to an element, with how that is written, as `how` in `design_wrote.js` says.
Way = tuple[tuple[str, str], ...]


class Row(NamedTuple):
    """What an element looks like at one moment. Places are pixels from the top of the page, or of the screen for what stays put while it scrolls."""
    see: int  # 2 in sight, 1 cut off by a box around it, 0 not drawn, and 3 where the page was scrolled and it is not on the screen, though it was there when the page was first read.
    pin: int
    x: float
    y: float
    w: float
    h: float
    lines: int
    along: str  # Where its own words lie on their lines: the same for the same places.
    down: str  # And how far down in its box.
    wide: str  # How wide each of those lines is.
    aside: float  # How far the words stick out beside its box,
    beyond: float  # and above or below it.
    look: tuple[str, ...]
    words: str
    way: Way  # How it is written, whatever that comes to.


class Stop(NamedTuple):
    top: float
    scale: float  # Pixels of the picture to one of the page. A phone shrinks a page that is wider than its screen.
    rows: dict[int, Row]  # Of those in sight that are not as they were when the page was first read.
    picture: bytes
    fine: bytes = b""  # The same picture for people, in more pixels.

    def box(self, row: Row) -> tuple[float, float, float, float]:
        """Where an element lies in the picture."""
        return tuple(value * self.scale for value in (row.x, row.y - (0 if row.pin else self.top), row.w, row.h))


@dataclass
class Visit:
    names: list[list[str]] = field(default_factory=list)  # Of what a look holds: inherited, its own, and lengths as they are written.
    kin: dict[int, Kin] = field(default_factory=dict)
    rows: dict[int, Row] = field(default_factory=dict)
    opening: dict[int, Row] = field(default_factory=dict)  # Of those on the first screen that were not yet the same before anybody scrolled the page.
    looks: list[tuple[str, ...]] = field(default_factory=list)
    ways: list[Way] = field(default_factory=list)
    placed: set[str] = field(default_factory=set)  # The rules of the page that fit an element by its place among others.
    stops: list[Stop] = field(default_factory=list)
    lengths: dict[int, tuple[list[str], list[str]]] = field(default_factory=dict)  # Of each part that a rule adds and that is still there in the end, by the last names of a look: what they came to then, and how they are written.
    width: int = 0
    height: int = 0
    status: int = 200  # What the server answered.
    landed: str = ""  # Where the page led by itself as it opened, if that is another one.
    base: str = ""  # What the version's address has after its host, where it lies below a path.
    host: str = ""  # And with that host.
    scripts: tuple[Any, ...] = ()  # The same for two pages that have the same scripts, and where these got the same to go by.
    pictures: dict[str, int | None] = field(default_factory=dict)  # Those from the page's own server, by the address that the page asked for, with the same number for the same picture.
    frames: dict[str, int] = field(default_factory=dict)  # The same for all that a page inside this one is made of, by the address of that page.
    asked: set[str] = field(default_factory=set)  # All that the page asked its own server for.
    problems: dict[str, str] = field(default_factory=dict)  # What the console says, by the words that stay the same when a script grows by a line.
    missed: dict[str, bool] = field(default_factory=dict)  # What the page asked its own server for in vain, and whether it is a style or a script.
    broken: str = ""  # The first file that never came from there, or only in part, as the connection broke off, and what the browser says of that.

    @property
    def every_name(self) -> tuple[str, ...]:
        """The names of all that a look holds, in its order."""
        return tuple(name for part in self.names for name in part)

    @property
    def fits(self) -> int:
        """Which of those selectors fit an element here."""
        return reduce(or_, (one.meant for one in self.kin.values()), 0)

    def read(self, page: HeldPage, meant: Sequence[str], source: str = "", stale: Sequence[str] = (), opening: bool = False) -> tuple[float, float, dict[int, Row]]:
        """Where the page is, how large it is shown, and the rows that are new since it was first read. The first time it takes the page as its server sent it.
        Of a page at its `opening` it keeps those on the first screen."""
        got = _ask(page, source, list(stale), list(meant), self.base, opening)
        self.names = got["names"]
        self.looks += map(tuple, got["looks"])
        self.ways += (tuple(map(tuple, way)) for way in got["ways"])
        self.placed.update(got["placed"])
        self.kin.update((at, Kin(*about)) for at, *about in got["kin"])
        rows = {at: Row(*seen, self.looks[look], words, self.ways[way]) for at, *seen, look, words, way in got["rows"]}
        if opening:
            self.opening = {at: row for at, row in rows.items() if row.y < got["screen"] / got["scale"] and row.y + row.h > 0}
        elif not self.rows:
            self.rows, self.width, self.height, self.scripts = rows, got["width"], got["height"], (got["scripts"],)
        return got["top"], got["scale"], rows

    def at(self, stop: int) -> dict[int, Row]:
        """Every element as it was at one stop."""
        return {**self.rows, **self.stops[stop].rows}

    def first(self, at: int) -> Row | None:
        """An element as it was where it was read first, for a script may put it on the page further down."""
        return next((rows[at] for rows in (self.rows, *(stop.rows for stop in self.stops), self.opening) if at in rows), None)

    def written(self, at: int, name: str, value: str) -> str | None:
        """How a length of a part that a rule adds is written, if it still came to this `value` at the end, when the browser told."""
        return next((says for one, laid, says in zip(self.names[2], *self.lengths.get(at, ((), ()))) if (one, laid) == (name, value)), None)

    def replaced(self, old: Visit) -> list[str]:
        """The addresses of the pictures that are others than in the old version, or may be."""
        return [address for address, number in self.pictures.items() if number is None or old.pictures.get(address, number) != number]

    def driven(self) -> dict[int, set[str]]:
        """What the scroll drives: the properties of each element that are not the same at every stop, `words`, `there` for what comes and goes, and `new` as well for what was not on the page before."""
        found, known = defaultdict(set), dict(self.rows)
        for stop in self.stops:
            for at, row in stop.rows.items():
                first = known.setdefault(at, row)
                if at not in self.rows:
                    found[at] |= {"new", "there"}
                if bool(first.see) != bool(row.see):
                    found[at].add("there")
                if first.words != row.words:
                    found[at].add("words")
                if first.look != row.look:
                    found[at] |= {name for name, before, now in zip(self.every_name, first.look, row.look) if before != now}
        return found


def _go(page: HeldPage, top: int, ms: float = REST) -> None:
    page.evaluate(_look.MOVE, top)
    page.advance(ms)


def visit(browser: _browser.Browser, site: str, size: _look.View, how: dict[str, Any], start: float, *, path: str = "", whole: bool = True, meant: Sequence[str] = (),
          places: Callable[[Visit], Iterable[int]] | None = None, fine: Collection[int] = (), stale: Sequence[str] = (), drawn: bool = True, served: bool = False) -> Visit:
    """Read the page that lies at `path` below the address of a version, as `design look` does: the whole of it, or only the screen a state leads to,
    or at the `places` found for what it holds. At the stops numbered in `fine`, a sharper picture is taken too, and none at all where it is not to be `drawn`.
    The typefaces in the files `stale` are others in the new version. Of a page that is `served` by a program, only what it got tells whether its scripts and pictures are the same."""
    url, home, page = f"{site}{path}", urlsplit(site), HeldPage(browser, start)
    base = home.path if path else ""
    seen = Visit(base=base, host=f"{home.netloc}{base}")
    try:
        page.viewport(size.width, size.height, touch=size.touch)
        design_plan.ready(page, how)
        try:
            page.open(url, 30 if _look.LOCAL.match(url) else 10)
        except _browser.Unreachable:
            if (answered := _status(page)) < 400:
                raise
            seen.status = answered  # With nothing but that, so the browser shows a page of its own.
            return seen
        source = _source(page)
        page.advance(ENTRANCE)
        landed = [page.evaluate("() => location.href")]
        if whole:
            seen.read(page, meant, source, stale, opening=True)
            # Lazy pictures load and reveals run, so that what follows is the page as it stays.
            opened, step = page.evaluate(_look.PLACE), round(size.height * 0.7)
            turns = -(-min(_look.height(page), LONGEST) // step)
            for turn in range(turns + -turns % ROUND):
                _go(page, min(turn, turns - 1) * step, PASS)
            _go(page, opened)
        design_plan.reach(page, how)
        page.advance(REST)
        seen.read(page, meant, source, stale)
        for number, _ in enumerate(_stops(page, size, whole, places and places(seen), REST if drawn else TRAIL)):
            picture = page.picture() if drawn else b""
            seen.stops.append(Stop(*seen.read(page, meant), picture, page.capture(kind="webp", scale=2 if size.touch else 1.5) if number in fine else b""))
        seen.opening = {at: row for at, row in seen.opening.items() if seen.rows.get(at) != row}
        seen.status = _status(page) or 200
        if not how.get("do"):  # Steps may well lead past it.
            route = urlsplit(url).fragment  # Of which a server is not told.
            landed += (answer["response"]["url"] + (f"#{route}" if route else "") for answer in _answers(page)[-1:])  # It may have gone on later.
            seen.landed = next(filter(None, (site_pages.led(url, one, base) for one in landed)), "")
        for note in page.problems():
            said, *frames = clean(note.replace(f"{home.scheme}://{seen.host}", "").replace(f"{home.scheme}://{home.netloc}", "")).split("\n")
            seen.problems.setdefault(PLACE.sub("", said), " ".join([said, *(frame.strip() for frame in frames[:1] if frame.strip().startswith("at "))]))
        seen.missed = _missed(page, home.netloc)
        seen.broken = _broken(page, home.netloc, offline=bool(how.get("offline")))
        _given(seen, page, home.netloc, served)
        seen.lengths = {at: (laid, written) for at, laid, written in _ask(page, "", [], [], base, False, True)}
        return seen
    except design_plan.LostStep as exc:
        exc.width = size.width
        raise
    finally:
        page.close()


def _ask(page: HeldPage, *args: Any) -> Any:
    return page.evaluate(f"(...rest) => ({page_script.read(SEEN, SEEN_SHA256)})({page_script.read(WROTE, WROTE_SHA256)}, ...rest)", *args)


def _answers(page: HeldPage) -> list[dict[str, Any]]:
    """What the server said when the page was asked for, and the one it went on to."""
    return [event for event in page.events("Network.responseReceived") if event.get("type") == "Document" and event.get("frameId") == page.target]


def _status(page: HeldPage) -> int:
    return asked[-1]["response"]["status"] if (asked := _answers(page)) else 0


def _source(page: HeldPage) -> str:
    """The page as its server sent it, before any script worked on it, or nothing where the browser no longer has it."""
    try:
        got = page.call("Network.getResponseBody", {"requestId": _answers(page)[-1]["requestId"]})
    except (IndexError, _browser.BrowserError):
        return ""
    return base64.b64decode(got["body"]).decode("utf-8", "replace") if got["base64Encoded"] else got["body"]


def _missed(page: HeldPage, host: str) -> dict[str, bool]:
    """The files that a page asked its own server for and did not get. One that knows a single page answers with that one for whatever it lacks."""
    found = {}
    for event in page.events("Network.responseReceived"):
        answer, kind = event["response"], event.get("type")
        if urlsplit(answer["url"]).netloc == host and kind != "Document" and (answer["status"] >= 400 or kind in ("Stylesheet", "Script", "Image", "Font") and answer.get("mimeType") == "text/html"):
            found[server_path(answer["url"])] = kind in ("Stylesheet", "Script")
    return found


def _broken(page: HeldPage, host: str, *, offline: bool) -> str:
    """The first file that a page asked its own server for and that never came, and the browser's words for why. What the page gave up on, does not allow, or asked for in a state that is `offline`,
    is no fault of the connection. A server may end a stream of events when it likes, and hang up on what a page sends it before it has read all of that."""
    asked = {event["requestId"]: event["request"] for event in page.events("Network.requestWillBeSent")}
    for event in page.events("Network.loadingFailed"):
        request = asked.get(event["requestId"], {"url": "", "method": ""})
        meant = event.get("canceled") or event.get("blockedReason") or offline and event["errorText"] == "net::ERR_INTERNET_DISCONNECTED"
        if urlsplit(request["url"]).netloc == host and request["method"] == "GET" and event["type"] != "EventSource" and not meant:
            return f"{clean(server_path(request['url']))} never arrived ({event['errorText']})"
    return ""


def _given(seen: Visit, page: HeldPage, host: str, served: bool) -> None:
    """Keep what the pages inside this one are made of. Where a program has `served` it, also the pictures that came from its own server, and what its scripts got to go by."""
    first: dict[str, str] = {}  # What the page asked for, wherever its server sent it on to.
    for event in page.events("Network.requestWillBeSent"):
        ahead = any(name.lower().endswith("purpose") and "prefetch" in value for name, value in event["request"].get("headers", {}).items())  # For the next page.
        if not ahead and (event.get("type") != "Other" or event["initiator"]["type"] != "other"):  # What the browser asks for by itself is an icon for its tab, or a picture once it comes into view.
            first.setdefault(event["requestId"], event["request"]["url"])
    goes_by = [("", _same(event["data"] if "data" in event else event["response"]["payloadData"], host)) for event in page.events("Network.eventSourceMessageReceived", "Network.webSocketFrameReceived")]
    inside: dict[str, list[tuple[str, int]]] = defaultdict(list)
    homes: dict[str, str] = {}
    for event in page.events("Network.responseReceived"):
        answer, kind, asked, frame = event["response"], event.get("type"), first.get(event["requestId"], ""), event.get("frameId")
        own, within = urlsplit(asked).netloc == host, bool(frame) and frame != page.target
        if own and served:
            seen.asked.add(unquote(answer["url"]))
        address, pictured = asked.partition("://")[2].removeprefix(seen.host).removeprefix(host), kind in ("Image", "Media") or kind == "Other" and answer.get("mimeType", "").startswith("image/")
        if within and own:
            if kind == "Document":
                homes[frame] = address
            inside[frame].append((address, _number(page, event, host, seen)))
        elif served and own and pictured:
            seen.pictures[address] = _number(page, event, host)
        elif served and not within and kind not in WORDLESS and kind != "Document" and (own or kind in ("XHR", "Fetch")):
            goes_by.append((address, _number(page, event, host, seen)))
    seen.frames = {homes.get(frame, ""): hash(tuple(sorted(files))) for frame, files in inside.items()}
    if served:
        seen.scripts += tuple(sorted(goes_by))


def _same(text: str, host: str) -> int:
    """The same number for the same text, though it names the address of its version, or a file by a number of its build."""
    return hash(VERSIONED.sub(r"\1", text.replace(host, "")))


def _number(page: HeldPage, event: dict[str, Any], host: str, seen: Visit | None = None) -> int | None:
    """The same number for the same file. Where the browser has not kept it, its length must do, if that is known. Else it is like none that another visit has `seen`."""
    try:
        return _same(page.call("Network.getResponseBody", {"requestId": event["requestId"]})["body"], host)
    except _browser.BrowserError:  # A film, or more than the browser keeps.
        long = next((value for name, value in event["response"]["headers"].items() if name.lower() == "content-length"), "")
        return hash(long) if long else id(seen) if seen else None


def _stops(page: HeldPage, size: _look.View, whole: bool, places: Iterable[int] | None, ms: float) -> Iterator[int]:
    """Bring the page to each place in turn, and let it live there for so many milliseconds."""
    if places is None:
        yield from _look.walk(page, size, lambda _, top, __: _go(page, top)) if whole else [page.evaluate(_look.PLACE)]
        return
    for number, top in enumerate(places):
        if number or top != page.evaluate(_look.PLACE):  # As much time as in the other version, also where this one has no further to go.
            _go(page, top, ms)
        yield top
