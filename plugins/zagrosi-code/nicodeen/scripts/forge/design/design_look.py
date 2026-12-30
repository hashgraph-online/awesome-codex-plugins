"""Pictures of a page as its visitors meet it: arriving, scrolling, and in the states a plan lists; and a film of the scroll."""
from __future__ import annotations

import base64
from collections.abc import Callable, Iterable, Iterator
from contextlib import closing, contextmanager, suppress
from functools import partial
import html
from pathlib import Path
import re
import time
from typing import Any, NamedTuple

from . import browser as _browser
from . import design_plan


class View(NamedTuple):
    width: int
    height: int
    touch: bool
    scale: float = 1  # Pixels of the screen to one of the page.


class Picture(NamedTuple):
    data: bytes
    width: int
    height: int
    label: str


VIEWS = (View(390, 844, True), View(820, 1180, True), View(1440, 900, False))
ARRIVAL = (0.4, 1.0, 2.0, 3.5)  # Seconds after the address is entered: what a visitor sees while the page loads.
PAUSE = 0.7  # Seconds at each stop, long enough for a reveal to end.
MOST = 60  # Stops on one page; what lies below them is left out, and the result says so.
STRIP = 24  # Frames on one sheet of the film strip.
# Read when the pictures are, which a guide in another file often is not.
QUESTIONS = {
    "first": "Is this beautiful? Would a designer save it? One look: what is it, who is it for, what would you press?",
    "squint": "What do you see first, second and third? Is that the order that matters?",
    "film": "Read it as a film. What changes from frame to frame, and does the change explain the product? Which moment would you tell a friend about? "
            "Where does it sag, repeat itself or go blank? Does anything vanish that should leave with the picture?",
    "odd": "Does anything collide, vanish or look abandoned? Is each of these still a page you would show?",
    "sheets": "Which part looks cheapest? Do edges line up exactly? Does a straight cut show where two pictures meet, or a hand too large for its owner? Does anything hang from nothing, cross another thing or spill out of its frame? Is any line written "
              "for the client and not the visitor?",
    "screens": "Is this one product? Compare the type, the buttons, the spacing and the words from screen to screen.",
}
# Visitors a page forgets: the screen they have, and what they do without.
ODD = (("A phone on its side", View(844, 390, True), ""), ("A tablet on its side", View(1024, 768, True), ""), ("Text at 200%", View(720, 450, False), ""), ("A very wide desk", View(2560, 1300, False), ""), ("Less motion", VIEWS[-1], "motion"),
       ("No WebGL", VIEWS[-1], "WebGL"), ("Scripts lost", VIEWS[-1], "scripts"), ("No pictures yet", VIEWS[-1], "pictures"))
LACKS = {"scripts": ("js", "mjs"), "pictures": ("webp", "avif", "jpg", "jpeg", "png", "mp4", "webm")}
NO_WEBGL = "() => { const real = HTMLCanvasElement.prototype.getContext; HTMLCanvasElement.prototype.getContext = function (kind, ...more) { return /webgl/.test(kind) ? null : real.call(this, kind, ...more); }; }"
SHEET = 1560  # Pixels on a sheet's longer side: what current vision models read without shrinking it.
LOCAL = re.compile(r"(?:file|data|about):|https?://(?:localhost|127\.0\.0\.1|\[::1\])(?:[:/]|$)")
# What the reader scrolls: the window, or the large box inside it that an app scrolls instead. A page of the old kind may name no element that stands for the window.
READER = """const root = document.scrollingElement ?? document.documentElement, reader = root.scrollHeight > innerHeight + 2 ? root : [document.body, ...document.querySelectorAll("body *")]
  .filter(el => el && el.scrollHeight > el.clientHeight + 2 && /auto|scroll/.test(getComputedStyle(el).overflowY) && el.clientHeight > innerHeight * .5 && el.clientWidth > innerWidth * .4)
  .sort((a, b) => b.clientWidth * b.clientHeight - a.clientWidth * a.clientHeight)[0] || root;"""
HEIGHT = f"() => {{ {READER} return Math.round(reader === root ? root.scrollHeight : reader.scrollHeight - reader.clientHeight + innerHeight); }}"
PLACE = f"() => {{ {READER} return Math.round(reader === root ? scrollY : reader.scrollTop); }}"
# Go to a place and wait for what starts there. A script's own motion cannot be seen, so a stage gets the whole time, and what that sets off a little more.
GO = f"""(top, most, held) => new Promise(done => {{
  {READER} (reader === root ? globalThis : reader).scrollTo({{top, behavior: "instant"}});
  const began = performance.now(), busy = () => document.getAnimations().some(a => a.playState === "running" && a.effect?.getComputedTiming().iterations !== Infinity);
  const look = () => performance.now() - began > most + 500 || (performance.now() - began > most || !held) && !busy() ? done() : setTimeout(look, 50);
  setTimeout(look, 150);
}})"""
# Read through the page once, so lazy images load and reveals run, then return to where it opened.
SETTLE = f"""async () => {{
  const jump = new CSSStyleSheet(); jump.replaceSync("*{{scroll-behavior:auto!important}}"); document.adoptedStyleSheets = [...document.adoptedStyleSheets, jump];
  {READER} const top = reader === root ? scrollY : reader.scrollTop, go = y => (reader === root ? globalThis : reader).scrollTo({{top: y, behavior: "instant"}});
  for (let y = 0; y < Math.min(reader.scrollHeight, 40000); y += innerHeight * .7) {{ go(y); await new Promise(done => setTimeout(done, 50)); }}
  go(top);
  await new Promise(done => setTimeout(done, 700));
}}"""
STAGES = f"""() => {{
  {READER} const shift = reader === root ? scrollY : reader.scrollTop - reader.getBoundingClientRect().top;
  return [...document.querySelectorAll("body *")].filter(el => getComputedStyle(el).position === "sticky" && el.offsetHeight >= innerHeight * .6 && el.parentElement.offsetHeight > el.offsetHeight * 1.4)
    .map(el => {{ const r = el.parentElement.getBoundingClientRect(); return [Math.round(r.top + shift), Math.round(r.height - el.offsetHeight)]; }});
}}"""
# How much of the screen is not its ground, the one colour most of it has.
COVER = """async png => {
  const image = await createImageBitmap(new Blob([Uint8Array.from(atob(png), c => c.charCodeAt(0))])), W = 96, H = 60, pen = new OffscreenCanvas(W, H).getContext("2d", {willReadFrequently: true});
  pen.imageSmoothingQuality = "high"; pen.drawImage(image, 0, 0, W, H);
  const d = pen.getImageData(0, 0, W, H).data, bins = new Map(), bin = i => (d[i] >> 4) * 256 + (d[i + 1] >> 4) * 16 + (d[i + 2] >> 4);
  for (let i = 0; i < d.length; i += 4) { const row = bins.get(bin(i)) ?? [0, 0, 0, 0]; for (let c = 0; c < 3; c++) row[c] += d[i + c]; row[3]++; bins.set(bin(i), row); }
  const most = [...bins.values()].sort((a, b) => b[3] - a[3])[0], ground = most.map(v => v / most[3]); let off = 0;
  for (let i = 0; i < d.length; i += 4) off += [0, 1, 2].some(c => Math.abs(d[i + c] - ground[c]) > 14);
  return off / (W * H);
}"""
FULL = 0.45  # On pages people praise, the fullest moment of a scene covers 60% of the screen or more.
MOVE = f"(top, behavior = 'instant') => {{ {READER} (reader === root ? globalThis : reader).scrollTo({{top, behavior}}); }}"
SLOW_PHONE = {"Emulation.setCPUThrottlingRate": {"rate": 4},  # A quarter as fast as this computer, on a poor line, in bytes a second.
              "Network.emulateNetworkConditions": {"offline": False, "latency": 240, "downloadThroughput": 256_000, "uploadThroughput": 128_000}}
SHOWS = "() => performance.getEntriesByName('first-contentful-paint').length > 0"
LONG = 20  # Seconds that someone waits at most for a first word or picture.
# Slows a page's clock, so that a film taken frame by frame plays at the page's own speed, and sets it to where a part of the film begins.
SLOW = """(rate, start) => {
  const now = performance.now.bind(performance), date = Date.now, first = date(), frame = requestAnimationFrame.bind(globalThis), wait = setTimeout.bind(globalThis), again = setInterval.bind(globalThis);
  performance.now = () => start + now() * rate; Date.now = () => first + start + (date() - first) * rate;
  globalThis.requestAnimationFrame = work => frame(() => work(performance.now()));
  globalThis.setTimeout = (work, ms = 0, ...given) => wait(work, ms / rate, ...given); globalThis.setInterval = (work, ms = 0, ...given) => again(work, ms / rate, ...given);
}"""
AHEAD = "start => { for (const one of document.getAnimations()) if (one.effect?.getTiming().iterations === Infinity) one.currentTime += start; }"
# Plays the frames it was handed at their pace on a canvas while the browser records it.
RECORD = """async (width, height, fps, kind, rate) => {
  const open = i => fetch(`data:image/webp;base64,${frames[Math.min(i, frames.length - 1)]}`).then(got => got.blob()).then(createImageBitmap);
  const canvas = Object.assign(document.createElement("canvas"), {width, height}), draw = canvas.getContext("2d", {alpha: false});
  document.body.replaceChildren(canvas);
  const mime = (kind === "mp4" ? ["video/mp4;codecs=avc1.640028", "video/mp4"] : ["video/webm;codecs=vp9", "video/webm"]).find(type => MediaRecorder.isTypeSupported(type));
  if (!mime) return null;
  const next = Array.from({length: 8}, (_, i) => open(i)); draw.drawImage(await next[0], 0, 0);
  const stream = canvas.captureStream(0), [track] = stream.getVideoTracks(), recorder = new MediaRecorder(stream, {mimeType: mime, videoBitsPerSecond: rate}), parts = [];
  recorder.ondataavailable = event => parts.push(event.data);
  recorder.start();
  const began = performance.now();
  for (let i = 0; i <= frames.length; i++) {
    const picture = await next.shift(); next.push(open(i + 8)); draw.drawImage(picture, 0, 0); picture.close(); track.requestFrame();
    await new Promise(done => setTimeout(done, Math.max(0, began + (i + 1) * 1000 / fps - performance.now())));
  }
  await new Promise(done => { recorder.onstop = done; recorder.stop(); });
  const bytes = new Uint8Array(await new Blob(parts).arrayBuffer());
  let text = ""; for (let i = 0; i < bytes.length; i += 32768) text += String.fromCharCode(...bytes.subarray(i, i + 32768));
  return btoa(text);
}"""


def view(width: int) -> View:
    """The height and input a screen of this width usually has."""
    known = next((item for item in VIEWS if item.width == width), None)
    return known or View(width, 844 if width < 600 else 1180 if width < 1024 else 900 if width <= 1920 else 1440, width < 1024)


@contextmanager
def shown(browser: _browser.Browser, url: str, size: View, how: dict[str, Any], *,
          settle: bool = True) -> Iterator[_browser.Page]:
    """The page at one size and in one state, as a first visit, read through once and back where it opened."""
    page = browser.page()
    try:
        page.viewport(size.width, size.height, touch=size.touch, scale=size.scale)
        design_plan.ready(page, how)
        page.open(url, 30 if LOCAL.match(url) else 10)  # Other people's pages may never stop loading.
        if settle:
            page.evaluate(SETTLE)
        try:
            design_plan.reach(page, how)
        except design_plan.LostStep as exc:
            exc.width = size.width
            raise
        yield page
    finally:
        page.close()


def started(page: _browser.Page, sign: str = "() => !!document.body", tries: int = 60) -> bool:
    """Whether there is a page yet: what its head asks for may hold it back for seconds."""
    for _ in range(tries):
        if page.evaluate(sign):
            return True
        page.browser.listen(0.05)
    return False


def hurried(browser: _browser.Browser, url: str, how: dict[str, Any]) -> Iterator[tuple[_browser.Page, int]]:
    """What two visitors see who scroll while the page still arrives, moment by moment, with the width of their screen: one at
    a laptop, and one on a slow phone, who flicks down and back and then turns it. Both go once something shows."""
    for size, slow, flicks, pause in ((VIEWS[-1], {}, (1.6,), 0.4), (VIEWS[0], SLOW_PHONE, (0.8, 0.1, 1.5, 0), 0)):
        with closing(browser.page()) as page:
            page.viewport(size.width, size.height, touch=size.touch)
            design_plan.ready(page, how)
            for method, params in slow.items():
                page.call(method, params)
            page.call("Page.navigate", {"url": url})
            browser.listen(0 if slow else 0.8)
            if not started(page, SHOWS, LONG * 20):
                return
            for screens in flicks:
                page.evaluate(MOVE, round(size.height * screens))
                browser.listen(pause)
                page.frame()
                yield page, size.width
            if slow:
                page.evaluate(MOVE, size.height, "smooth")
                browser.listen(0.05)
                page.viewport(size.height, size.width, touch=True)
                browser.listen(0.3)  # As long as a phone takes to turn its picture.
                page.frame()
                yield page, size.height
                page.evaluate(MOVE, 0)
                page.frame()
                yield page, size.height


def without(page: _browser.Page, lacks: str) -> None:
    """Open the next page as someone meets it whose browser lacks WebGL, or before its scripts or pictures arrive."""
    if lacks == "WebGL":
        page.before(NO_WEBGL)
    elif lacks in LACKS:
        page.call("Network.enable")
        page.call("Network.setBlockedURLs", {"urls": [f"*.{kind}{end}" for kind in LACKS[lacks] for end in ("", "?*")]})


def height(page: _browser.Page) -> int:
    return page.evaluate(HEIGHT)


def scroll(page: _browser.Page, top: int, held: bool = False) -> None:
    """Go to a place on the page and let what starts there play."""
    page.evaluate(GO, top, PAUSE * 1000, held)
    page.frame()


def on_stage(top: int, stages: list[list[int]]) -> bool:
    return any(start <= top <= start + travel for start, travel in stages)


def stops(tall: int, high: int, stages: list[list[int]]) -> list[int]:
    """Where a reader's eye rests: most of a screen apart, and closer together while a stage plays."""
    end, top, places = max(0, tall - high), 0, []
    while top < end and len(places) < MOST:
        places.append(round(top))
        held = next((travel for start, travel in stages if start <= top < start + travel), 0)
        step = max(high * 0.5, held / 18) if held else high * 0.85
        top = min([top + step, *(start for start, _ in stages if start > top)])
    return [*places[:MOST], *([end] if top >= end else [])]


def walk(page: _browser.Page, size: View, go: Callable[[_browser.Page, int, bool], None] = scroll) -> Iterator[int]:
    """Stop through the page, and yield each place once the reader is there. Pages grow as their pictures arrive, so every
    stop measures what is left."""
    last, count = -1, 0
    while count < MOST:
        stages = page.evaluate(STAGES)
        top = next((place for place in stops(height(page), size.height, stages) if place > last), None)
        if top is None:
            return
        if top != page.evaluate(PLACE):
            go(page, top, on_stage(top, stages))
        yield top
        last, count = top, count + 1


def sheet(browser: _browser.Browser, pictures: list[Picture], *, columns: int, side: int = SHEET, squint: bool = False) -> bytes:
    """Lay pictures out in columns on one image, scaled down to fit its side."""
    gap, caption = 24, 26
    rows = [pictures[start:start + columns] for start in range(0, len(pictures), columns)]
    width = max(sum(item.width + gap for item in row) for row in rows) + gap
    for _ in range(2):  # Captions stay readable on a sheet that is scaled down, which makes it taller.
        tall = sum(max(item.height for item in row) + gap + caption for row in rows) + gap
        scale = min(1.0, side / max(width, tall))
        caption = max(26, round(17 / scale))
    look = "filter:blur(9px) grayscale(1);" if squint else ""
    figures = "".join("<div class=row>" + "".join(
        f'<figure><figcaption>{html.escape(item.label)}</figcaption><img style="{look}width:{item.width}px;height:{item.height}px"></figure>' for item in row) + "</div>" for row in rows)
    style = ("<style>.row{display:flex;gap:24px;padding:24px 24px 0;align-items:flex-start}figure{margin:0;flex:none;overflow:hidden}"
             f"figcaption{{font:{round(caption * 0.72)}px/{caption}px system-ui;color:#fff;white-space:nowrap}}img{{display:block}}</style>")
    page = browser.page()
    try:
        page.viewport(max(round(width * scale), 1), max(round(tall * scale), 1))
        page.evaluate("(markup, scale) => { document.body.innerHTML = markup; document.body.style.cssText = `margin:0;background:#55585c;zoom:${scale}`; }", style + figures, scale)
        for number, item in enumerate(pictures):  # One by one: a browser takes no message of more than 100 MB.
            page.evaluate("(number, data) => { const image = document.images[number]; image.src = `data:image;base64,${data}`; return image.decode(); }", number, base64.b64encode(item.data).decode())
        page.frame()
        return page.capture(small=True)
    finally:
        page.close()


def _arrival(browser: _browser.Browser, url: str, size: View, how: dict[str, Any]) -> list[Picture]:
    """The page while it loads."""
    page = browser.page()
    try:
        page.viewport(size.width, size.height, touch=size.touch)
        design_plan.ready(page, how)
        began, frames = time.monotonic(), []
        page.call("Page.navigate", {"url": url})
        for second in ARRIVAL:
            browser.listen(max(0.02, began + second - time.monotonic()))
            frames.append(Picture(page.capture(kind="jpeg"), size.width, size.height, f"{time.monotonic() - began:.1f} s after opening"))
        return frames
    finally:
        page.close()


def _odd(url: str, how: dict[str, Any], label: str, size: View, lacks: str, browser: _browser.Browser) -> list[Picture]:
    """The top, the middle of the longest scene and the end, for one visitor most pages forget."""
    page = browser.page()
    try:
        page.viewport(size.width, size.height, touch=size.touch)
        design_plan.ready(page, {**how, **({"still": True} if lacks == "motion" else {})})
        without(page, lacks)
        page.open(url, 30 if LOCAL.match(url) else 10)
        with suppress(design_plan.LostStep):  # Without its scripts a page may lack what a step presses: then this is how it stays.
            design_plan.reach(page, how)
        browser.listen(1.2)
        end, stage = max(0, height(page) - size.height), max(page.evaluate(STAGES), key=lambda one: one[1], default=None)
        seen = []
        for name, place in (("the top", 0), ("a scene" if stage else "the middle", round(stage[0] + stage[1] * 0.45) if stage else end // 2), ("the end", end)):
            scroll(page, place, True)
            seen.append(Picture(page.capture(kind="webp"), 480, round(480 * size.height / size.width), f"{label}: {name}"))
        return seen
    finally:
        page.close()


def _story(page: _browser.Page, size: View, seen: list[Picture]) -> list[str]:
    """Whether the scroll plays anything. Most ordinary sites only pass by; on nearly all of the best, something large holds still and changes."""
    stages, way = page.evaluate(STAGES), height(page) - size.height
    if not stages:
        return [f"nothing holds still on {way / size.height + 1:.0f} screens of page: the scroll tells no story"]
    held = [picture for picture in seen if on_stage(int(picture.label.split(", ")[-1].split(" ")[0]), stages)]
    fullest = max((page.browser.lab().evaluate(COVER, base64.b64encode(picture.data).decode()) for picture in held), default=1)
    screens = sum(travel for _, travel in stages) / page.evaluate("() => innerHeight")
    return [f"scenes that hold still play for {screens:.0f} screens of the scroll{', too few to tell a story' if screens < 3.5 else ''}"
            + (f", and what they show never covers more than {fullest:.0%} of the screen: give the stage one large picture" if fullest < FULL else "")]


def look(share: Callable[..., list[Any]], url: str, out: Path, sizes: list[View], how: dict[str, Any], prefix: str = "", *, arrives: bool = True,
         places: list[float] | None = None, brief: bool = False) -> dict:
    """Write the pictures of one page in one state, or of only some places on it, and say what each shows. A `brief` look shows the screen a state opens on."""
    out.mkdir(parents=True, exist_ok=True)
    files, sheets, lost = [], [], []

    def read(size: View, browser: _browser.Browser) -> tuple[list[Picture], list[str]]:
        try:
            return visit(size, browser)
        except design_plan.LostStep as exc:
            lost.append(exc)
            return [], [f"{size.width} px: {exc}"]

    def visit(size: View, browser: _browser.Browser) -> tuple[list[Picture], list[str]]:
        with shown(browser, url, size, how, settle=False) as page:
            browser.listen(1.5)  # An entrance ends before the first picture.
            if places:
                seen, end = [], max(0, height(page) - size.height)
                for place in places:
                    scroll(page, top := min(end, round(place * end if place <= 1 else place)), True)
                    seen.append(Picture(page.capture(kind="webp"), size.width, size.height, f"{size.width} px wide, {top} px down, {top / max(1, end):.1%} of the way"))
                return seen, [f"{size.width} px: {note}" for note in page.problems()]
            seen, reached = [], page.evaluate(PLACE)
            if brief:  # Where the steps of a state lead. The rest of its page is the same as before.
                return [Picture(page.capture(kind="webp"), size.width, size.height, f"{size.width} px wide, as it opens")], [f"{size.width} px: {note}" for note in page.problems()]
            if reached:  # An address with a # or the steps of a state lead here, so this is the picture of it.
                seen.append(Picture(page.capture(kind="webp"), size.width, size.height, f"{size.width} px wide, as it opens, {reached} px down"))
            for reached in walk(page, size):
                seen.append(Picture(page.capture(kind="webp"), size.width, size.height, f"{size.width} px wide, {reached} px down"))
            missed = [f"only the first {reached + size.height} of {tall} px are shown"] if reached + size.height < (tall := height(page)) else []
            told = _story(page, size, seen) if size is sizes[-1] and tall > size.height * 3 else []
            return seen, [f"{size.width} px: {note}" for note in (*told, *missed, *page.problems())]

    def save_all(name: str, groups: list[list[Picture]], columns: int, side: int, shows: str, *, squint: bool = False) -> None:
        paths = [out / f"{prefix}{name}{f'-{number}' if len(groups) > 1 else ''}.png" for number in range(1, len(groups) + 1)]
        # Only replace the sheets we actually produce. Other numbered files may belong to the user.
        for path, group in zip(paths, groups):
            named = [item._replace(label=item.label.split(", ")[-1]) for item in group] if columns == 4 else group
            sheets.append(lambda browser, path=path, named=named: path.write_bytes(sheet(browser, named, columns=columns, side=side, squint=squint)))
        files.append({"files": [str(path) for path in paths], "shows": shows})

    odd = ODD if arrives and not places else ()
    seen = share([*(partial(read, size) for size in sizes), lambda browser: _arrival(browser, url, sizes[-1], how) if arrives and not places else [], *(partial(_odd, url, how, *one) for one in odd)])
    walks, arrival, rare = seen[:len(sizes)], seen[len(sizes)], seen[len(sizes) + 1:]
    if len(lost) == len(sizes):
        raise lost[0]
    aside = [note for pictures, notes in walks if not pictures for note in notes]  # A state that only a phone has is looked at there.
    sizes, walks = [size for size, (pictures, _) in zip(sizes, walks) if pictures], [walk for walk in walks if walk[0]]
    firsts = [seen[0]._replace(label=f"{size.width} px") for size, (seen, _) in zip(sizes, walks)]
    frames = [*arrival, *walks[-1][0]]
    if brief:
        save_all("first", [firsts], len(firsts), SHEET, "the screen this state opens on, at each width")
        share(sheets)
        return {"pictures": files, "notes": list(dict.fromkeys([*aside, *(note for _, notes in walks for note in notes)])), "first": firsts[-1]}
    if not places:
        save_all("film", [frames[index:index + STRIP] for index in range(0, len(frames), STRIP)], 4, SHEET, "the page as a film: loading, then each stop of the scroll")
        save_all("first", [firsts], len(firsts), SHEET, "the first screen at each width")
        save_all("squint", [firsts], len(firsts), SHEET, "the first screens blurred and grey, for their hierarchy", squint=True)
    if rare:
        save_all("odd", [[picture for row in rare for picture in row]], 3, SHEET, "visitors a page forgets, at three places each")
    for size, (seen, _) in zip(sizes, walks):
        across = max(1, SHEET // (size.width + 24))
        each = across if across > 1 else 2
        save_all(f"at-{size.width}" if places else str(size.width), [seen[index:index + each] for index in range(0, len(seen), each)], across, max(SHEET, size.width + 48),
                 f"{len(seen)} stops of the scroll at {size.width} px, large enough to read")
    share(sheets)
    return {"pictures": files, "notes": list(dict.fromkeys([*aside, *(note for _, notes in walks for note in notes)])), "first": firsts[-1]}


def film(share: Callable[[Iterable[Callable[[_browser.Browser], Any]]], list[Any]], url: str, size: View, how: dict[str, Any], *,
         seconds: float | None, fps: int, kind: str, parts: int = 4) -> tuple[bytes, float]:
    """A film of the page being read from top to bottom, and how many seconds it runs. Each browser takes a part of it."""
    rate = min(1.0, 1 / (fps * 0.16))  # A frame takes up to 0.16 s to draw and save.

    def measure(own: _browser.Browser) -> int:
        with shown(own, url, size, how) as page:
            return max(0, height(page) - size.height)

    end, = share([measure])
    length = seconds or min(60.0, max(6.0, 6.5 + 1.15 * end / size.height))
    first, count = min(5.0, length * 0.3), round(length * fps)  # Time for the first screen to arrive and for its headline to be read.

    def take(start: int, stop: int, own: _browser.Browser) -> list[str]:
        page, clock, frames = own.page(), start / fps * 1000, []
        try:
            page.viewport(size.width, size.height, touch=size.touch)
            design_plan.ready(page, how)
            page.before(SLOW, rate, clock)
            page.call("Animation.enable")
            page.call("Animation.setPlaybackRate", {"playbackRate": rate})
            page.open(url, 30 if LOCAL.match(url) else 10)
            design_plan.reach(page, how)
            page.evaluate(AHEAD, clock)
            began = time.monotonic()
            for turn, index in enumerate(range(max(0, start - round(1.5 * fps)), stop)):  # What moves where two parts meet has begun by then.
                along = min(1.0, max(0.0, (index / fps - first) / (length - first - 1)))  # An even pace, and a second on the last screen.
                page.evaluate(MOVE, round(end * along))
                own.listen(max(0.0, began + turn / fps / rate - time.monotonic()))
                if index >= start:
                    frames.append(base64.b64encode(page.capture(kind="webp")).decode())
        finally:
            page.close()
        return frames

    cuts = [round(count * part / parts) for part in range(parts + 1)]
    taken = share([partial(take, start, stop) for start, stop in zip(cuts, cuts[1:])])

    def record(own: _browser.Browser) -> str | None:
        lab = own.page()
        try:
            lab.evaluate("() => { globalThis.frames = []; }")
            for frames in taken:
                for frame in frames:
                    lab.evaluate("frame => { frames.push(frame); }", frame)
            return lab.evaluate(RECORD, size.width, size.height, fps, kind, round(size.width * size.height * fps * 0.12), seconds=length + 90)
        finally:
            lab.close()

    data, = share([record])
    if data is None:
        raise ValueError(f"This browser cannot record {kind}; try .webm.")
    return base64.b64decode(data), length