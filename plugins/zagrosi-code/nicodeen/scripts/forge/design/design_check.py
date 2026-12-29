"""Measure a rendered page: at every width, in every state, with real pixels, a keyboard and reduced motion."""
from __future__ import annotations

import base64
from collections import Counter, defaultdict
from collections.abc import Callable
from contextlib import closing
from functools import partial
import re
import time
from typing import Any, NamedTuple

from . import browser as _browser
from . import design_look as _look
from . import design_plan, page_script
from . import design_words as _said

PROBE, PROBE_SHA256 = "design_probe.js", "c25b340a813628e637695e46331dbe099916870a512afb6cae7f19429815a4ab"
LOW = (_look.View(844, 390, True), _look.View(1280, 640, False))  # A phone on its side, or a laptop at 200%, and a small laptop: the bar meets the headline here, and a scene its own words.
SWEEP = (*range(320, 1921, 64), 2560)  # Widths between the usual three are where generated pages break, and then a large screen.
LAPTOP = _look.VIEWS[-1].width
TAB_STOPS = 80
MOST_AGAIN = 40  # Places given a second look.
EMPTY = 14  # A screen whose colours spread less than this, of 255, shows nothing.


class Rule(NamedTuple):
    level: str  # "fail" stops the check; "warn" asks for a decision.
    says: str
    fix: str


RULES = {
    "sideways-scroll": Rule("fail", "The page scrolls sideways", "let the named element shrink, wrap or scroll on its own"),
    "cut-off": Rule("fail", "Text is cut off", "give the text room; never hide its overflow"),
    "text-overlap": Rule("fail", "Text is drawn over other text", "give each its own space, or its own moment in the scene"),
    "escapes-box": Rule("fail", "Text runs out of its box", "let the box grow with its text"),
    "broken-word": Rule("fail", "A word breaks without a hyphen", "use a smaller size at this width, or rewrite the line"),
    "covers-page": Rule("fail", "A fixed layer covers the page", "make it smaller, or let it scroll away on short screens; a picker or menu that opens over the page is a dialog"),
    "low-contrast": Rule("fail", "Text is too faint for its background", "4.5 to 1, or 3 to 1 from 24 px, measured on the drawn pixels"),
    "tap-target": Rule("fail", "A control is too small to touch", "at least 24 px each way, 44 px for the main ones"),
    "no-focus": Rule("fail", "Keyboard focus cannot be seen", "draw a clear :focus-visible style"),
    "focus-escapes": Rule("fail", "Keyboard focus leaves an open dialog", "open it with showModal(), or make the rest of the page inert"),
    "hidden-focus": Rule("warn", "Keyboard focus lands on something hidden", "keep hidden controls out of the tab order"),
    "no-keyboard": Rule("fail", "Only a pointer can use a control", "use a button or a link"),
    "no-name": Rule("fail", "A control or image has no name", "label it in words a person would use"),
    "dead-link": Rule("fail", "A link leads nowhere", "give it a real destination, or remove it; a route in an app reads #/name"),
    "broken-image": Rule("fail", "An image did not load", "fix or remove it"),
    "stretched-image": Rule("fail", "An image is out of proportion", "set object-fit, or keep its own ratio"),
    "script-error": Rule("fail", "The browser console reports an error", "fix it: visitors meet the broken part"),
    "ignores-reduced-motion": Rule("fail", "Motion runs for people who asked for none", "stop it under prefers-reduced-motion"),
    "blank-screen": Rule("fail", "A reader who scrolls meets an empty screen", "a reveal never ran or comes late, or a section has no content"),
    "waits-for-script": Rule("warn", "Text stays invisible if the script fails", "hide it only once the script says it runs, as with a `js` class "
                             "on the html element that `onerror` on the script tag takes away"),
    "heavy-start": Rule("warn", "The page fetches a lot before anybody scrolls", "load what lies further down when it comes near, and save pictures smaller"),
    "unmarked-preload": Rule("warn", "Safari shows returning visitors old copies of what the page preloads", "put a hash of the contents into the address, for imported scripts through an import map"),
    "waits-for-picture": Rule("warn", "Words cannot be read until a picture arrives", "give the picture's box a colour from the picture"),
    "dead-control": Rule("fail", "A button does nothing", "make it work, or remove it"),
    "fallback-font": Rule("fail", "A typeface never loads", "load it, or name a face the page has"),
    "faux-style": Rule("warn", "The browser fakes a weight or an italic", "load the real one, or use a weight the face has"),
    "near-twins": Rule("warn", "Two sizes are nearly the same", "use one of them for both"),
    "many-sizes": Rule("warn", "The page uses many text sizes", "give each size a job; the best product pages use six to eleven"),
    "near-miss": Rule("warn", "Edges almost line up", "make them line up, or set them clearly apart"),
    "wrapped-label": Rule("warn", "A short label wraps", "keep it on one line, shorten it or restack the row"),
    "lonely-word": Rule("warn", "A heading leaves one word alone", "use text-wrap: balance, another size or other words"),
    "long-heading": Rule("warn", "A large heading runs long", "say less, or set it smaller"),
    "wide-text": Rule("warn", "Lines of text are too long to follow", "hold running text to about 65 characters"),
    "narrow-text": Rule("warn", "Lines of text are too short to read well", "widen the column, or drop one"),
    "tight-lines": Rule("warn", "Lines of running text are too close", "a line height of 1.4 to 1.6"),
    "small-text": Rule("warn", "Text is very small", "12 px at the least, 16 px for reading"),
    "worn-habit": Rule("warn", "A habit that marks generated pages", "take it out, or give it a reason only this page has"),
    "heading-order": Rule("warn", "Headings skip a level or repeat the first", "one h1, then no gaps"),
    "page-basics": Rule("warn", "The page lacks a basic part", "add it"),
    "input-zoom": Rule("warn", "Phones will zoom into a field", "16 px text in fields"),
    "soft-image": Rule("warn", "An image is blown up", "use a larger file, or show it smaller"),
    "soft-rest": Rule("warn", "The camera rests on a picture that is too small for the screen", "take it again with `design pictures --sharpen`, and hand the large one to sharp screens"),
    "placeholder-text": Rule("fail", "Filler is still on the page", "write the real words"),
    "unsourced": Rule("fail", "The page states something its sources do not", "cut it, source it, mark it as a sample, or put a figure the page works out in an <output>"),
    "unmarked-sample": Rule("fail", "Sample data looks real", "say on the page that it is an example"),
    "lost-state": Rule("fail", "The steps of a state lead nowhere", "make the steps match the page, or the page match its plan"),
    "partial-state": Rule("warn", "The steps of a state lead nowhere at some widths", "right for what only a phone has, such as a menu; otherwise make the steps match the page"),
    "missing-state": Rule("fail", "A screen has no design for a state it will meet", "add the state to the plan and the screen, or give the "
                          "reason under `never`"),
    "long-text": Rule("warn", "The layout breaks when words get longer", "let boxes grow and rows wrap: names, prices and languages vary"),
    "off-centre": Rule("warn", "A label is not in the middle of its button", "adjust the padding by eye; typefaces carry uneven space"),
    "drift": Rule("warn", "One screen has a value no other uses", "use the shared one, or add it to the system on purpose"),
    "endless-motion": Rule("warn", "Something moves without end", "stop it, or show what live change it reports"),
}

TREES = "const trees = [document]; for (const tree of trees) for (const el of tree.querySelectorAll('*')) if (el.shadowRoot) trees.push(el.shadowRoot);"
# Takes the letters away and leaves what is painted in their colour.
HIDE_TEXT = f"""() => {{ {TREES}
  const sheet = globalThis[Symbol.for("nicodeen.hide")] = new CSSStyleSheet();
  sheet.replaceSync("*,*::before,*::after,*::placeholder{{-webkit-text-fill-color:transparent!important;-webkit-text-stroke-color:transparent!important;text-shadow:none!important;text-decoration-color:transparent!important;caret-color:transparent!important;transition:none!important}}text,tspan{{fill:transparent!important;stroke:transparent!important}}");
  for (const tree of trees) tree.adoptedStyleSheets = [...tree.adoptedStyleSheets, sheet];
}}"""
SHOW_TEXT = f"""() => {{ {TREES} for (const tree of trees) tree.adoptedStyleSheets = tree.adoptedStyleSheets.filter(sheet => sheet !== globalThis[Symbol.for("nicodeen.hide")]); }}"""
# For each line of text, the contrast between its colour and the pixels behind it, letter by letter: the worst place and the usual one.
CONTRAST = """async (png, rows) => {
  const bytes = Uint8Array.from(atob(png), c => c.charCodeAt(0)), image = await createImageBitmap(new Blob([bytes]));
  const canvas = new OffscreenCanvas(image.width, image.height).getContext("2d", {willReadFrequently: true});
  const ink = new OffscreenCanvas(1, 1).getContext("2d", {willReadFrequently: true}), middle = list => list.sort((a, b) => a - b)[list.length >> 1];
  canvas.drawImage(image, 0, 0);
  const linear = v => (v /= 255) <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4;
  const light = p => .2126 * linear(p[0]) + .7152 * linear(p[1]) + .0722 * linear(p[2]);
  return rows.map(row => {
    const cells = [], known = new Map();
    const ratio = (r, g, b) => {
      const id = `${r},${g},${b}`;
      if (!known.has(id)) {
        ink.globalAlpha = 1; ink.fillStyle = `rgb(${id})`; ink.fillRect(0, 0, 1, 1);
        ink.globalAlpha = row.fade; ink.fillStyle = row.color; ink.fillRect(0, 0, 1, 1);
        const a = light(ink.getImageData(0, 0, 1, 1).data), b_ = light([r, g, b]);
        known.set(id, (Math.max(a, b_) + .05) / (Math.min(a, b_) + .05));
      }
      return known.get(id);
    };
    for (const [x, y, w, h] of row.lines) {
      const left = Math.max(0, x), over = Math.max(0, Math.round(y + h * .15));
      const wide = Math.min(w, image.width - left), tall = Math.min(Math.round(h * .7), image.height - over);
      if (wide < 1 || tall < 1) continue;
      const data = canvas.getImageData(left, over, wide, tall).data, cell = Math.max(row.size * 1.5, 12);
      for (let from = 0; from < wide; from += cell) {
        const ratios = [];
        for (let j = 0; j < tall; j += Math.max(1, tall >> 3)) for (let i = from | 0; i < Math.min(from + cell, wide); i += 3) { const at = 4 * (j * wide + i); ratios.push(ratio(data[at], data[at + 1], data[at + 2])); }
        cells.push(middle(ratios));
      }
    }
    return cells.length ? [Math.min(...cells), middle(cells)] : null;
  });
}"""


def probe() -> str:
    """The script that looks for faults from inside a page."""
    return page_script.read(PROBE, PROBE_SHA256)


class Findings:
    """What every pass found, merged so that one fault at twenty widths reads as one line."""

    def __init__(self) -> None:
        self._seen: dict[tuple[str, str, str], dict[str, Any]] = {}

    def add(self, rule: str, at: str, note: str, width: int, box: list[int] | None = None) -> None:
        row = self._seen.setdefault((rule, at, note if at == "html" or rule in ("script-error", "partial-state") else ""), {"rule": rule, "at": at, "note": note, "widths": [], "box": box})
        if width not in row["widths"]:
            row["widths"].append(width)

    def take(self, result: dict[str, Any], width: int) -> dict[str, Any]:
        """Keep the findings of one pass of the page script, and hand the pass back."""
        for row in result["findings"]:
            self.add(row["rule"], row["at"], row["note"], width, row["box"])
        return result

    def join(self, other: Findings) -> None:
        for row in other.rows():
            for width in row["widths"]:
                self.add(row["rule"], row["at"], row["note"], width, row["box"])

    def rows(self) -> list[dict[str, Any]]:
        order = list(RULES)
        for row in self._seen.values():
            row["widths"].sort()
        return sorted(self._seen.values(), key=lambda row: (order.index(row["rule"]), row["widths"][0]))


# How much a screen varies: the largest spread of any colour channel over a small copy, so noise and flat grounds count as empty.
SPREAD = """async (png, [from, to]) => {
  const image = await createImageBitmap(new Blob([Uint8Array.from(atob(png), c => c.charCodeAt(0))])), pen = new OffscreenCanvas(60, 38).getContext("2d", {willReadFrequently: true});
  pen.imageSmoothingQuality = "high"; pen.drawImage(image, 0, from * image.height, image.width, (to - from) * image.height, 0, 0, 60, 38);
  const data = pen.getImageData(0, 0, 60, 38).data;
  return Math.max(...[0, 1, 2].map(c => { const all = []; for (let i = c; i < data.length; i += 4) all.push(data[i]); all.sort((a, b) => a - b); return all[all.length - 12] - all[12]; }));
}"""


def _compare(page: _browser.Page, rows: list[dict[str, Any]]) -> list[list[float] | None]:
    """The worst and the usual contrast of each text with the pixels behind it now."""
    page.evaluate(HIDE_TEXT)
    page.frame()
    picture = base64.b64encode(page.capture()).decode()
    page.evaluate(SHOW_TEXT)
    return page.browser.lab().evaluate(CONTRAST, picture, rows)


def _read(page: _browser.Page, script: str, size: _look.View, found: Findings, blanks: bool) -> int:
    """Read the page as a visitor does, stop by stop: no two texts share a place, and the words stand out from the pixels behind them.
    Words that scroll by are judged where they read best. Words that stay on a stage, and bars, have to be readable at
    every stop that shows them fully lit, but for one, as grounds change. Returns how many pixels at the end were not reached."""
    seen: dict[tuple, list] = defaultdict(list)

    def look(top: int, blanks: bool) -> None:
        rows = page.evaluate(script, "texts")
        if blanks and all(row["bar"] for row in rows):  # A bar that stays put says nothing about the page that scrolls under it.
            start, end = room = page.evaluate(script, "between")
            free = not any(start <= line[1] / size.height < end for row in rows for line in row["lines"])
            if free and page.browser.lab().evaluate(SPREAD, base64.b64encode(page.capture()).decode(), room) < EMPTY:
                found.add("blank-screen", "page", f"nothing to see {top} px down", size.width, [0, top, size.width, size.height])
        found.take(page.evaluate(script, "clashes"), size.width)
        for row in rows:
            if row["size"] < 12:
                found.add("small-text", row["at"], f"“{row['text']}” is {row['size']:g} px", size.width)
        if not (rows := [row for row in rows if row["color"]]):
            return
        ratios, needs = _compare(page, rows), [3 if row["large"] else 4.5 for row in rows]
        if any(ratio and ratio[0] < need for ratio, need in zip(ratios, needs)):  # A colour may have been on its way to another: look twice.
            later = [row for row in page.evaluate(script, "texts") if row["color"]]
            again = {(row["id"], row["text"]): ratio for row, ratio in zip(later, _compare(page, later))}
            ratios = [ratio and (ratio if ratio[0] >= need else max(ratio, again.get((row["id"], row["text"])) or [0, 0]) if (row["id"], row["text"]) in again else None)
                      for row, ratio, need in zip(rows, ratios, needs)]
        for row, ratio, need in zip(rows, ratios, needs):
            if ratio:
                x, y, width, height = row["lines"][0]
                seen[row["id"], row["text"], row["bar"]].append({
                    "worst": ratio[0], "usual": ratio[1], "need": need, "box": [x, y + top, width, height],
                    "at": row["at"], "place": y, "lit": (row["color"], round(row["fade"], 2))})

    if blanks:
        page.browser.listen(1.5)  # An entrance ends before the first screen is judged.
        if (weight := page.evaluate(WEIGHT) / 1e6) > HEAVY:
            found.add("heavy-start", "page", f"{weight:.1f} MB of pictures, films and fonts for the first screen; {HEAVY:g} MB is plenty", size.width)
    reached = 0
    for reached in _look.walk(page, size):
        look(reached, blanks)
    unread = max(0, _look.height(page) - size.height - reached)
    faint = lambda stops: [stop for stop in stops if stop["worst"] < stop["need"] - 0.05]
    # What no stop showed well gets a second look, one third down the screen, where a reader would have it.
    last, stages, end = None, page.evaluate(_look.STAGES), max(0, _look.height(page) - size.height)
    for y in sorted({stops[0]["box"][1] for (_, _, bar), stops in seen.items() if not bar and len(faint(stops)) == len(stops)})[:MOST_AGAIN]:
        if last is None or y - last > size.height / 16:
            top, last = max(0, min(y - size.height // 3, end)), y
            _look.scroll(page, top, _look.on_stage(top, stages))
            look(top, False)
    for (_, text, bar), stops in seen.items():
        if not bar:
            best = max(stops, key=lambda stop: stop["worst"])
            lit = [stop for stop in stops if stop["lit"] == best["lit"]]
            stay = max(([other for other in lit if abs(other["place"] - stop["place"]) < 8] for stop in lit), key=len)
            stops = stay if len(stay) > 1 else [best]
        poor = sorted(faint(stops), key=lambda stop: stop["worst"])
        if len(poor) > 1 or poor and len(stops) < 3:
            worst = poor[0]
            spread = f"{worst['worst']:.1f}" if worst["usual"] - worst["worst"] < 0.3 else f"{worst['worst']:.1f} to {worst['usual']:.1f}"
            where = f" at {len(poor)} of {len(stops)} stops" if len(poor) < len(stops) else ""
            found.add("low-contrast", worst["at"], f"“{text}” has {spread} to 1{where}; needs {worst['need']:g}", size.width, worst["box"])
    return unread


def _tab(page: _browser.Page, script: str, held: int = 0) -> dict[str, Any] | None:
    """What has the focus after Tab: nothing when it left the page, or is back where it began."""
    page.press("Tab", 9, held)
    stop = page.evaluate(script, "focus")
    for wait in (0.15, 0.35, 1):  # A guard at the edge of a dialog sends the focus back in later on a busy computer.
        if not (stop and stop.get("escapes")):
            break
        page.browser.listen(wait)
        stop = page.evaluate(script, "focus")
    return stop


def _keyboard(page: _browser.Page, script: str, width: int, found: Findings) -> int:
    """Tab through the page, or through its open dialog and past both its ends; returns the number of stops."""
    stops, back = 0, None
    if page.evaluate(script, "start"):
        back = _tab(page, script, design_plan.HELD["Shift"])
        page.evaluate(script, "start")
        stop = page.evaluate(script, "focus")  # The dialog's first control, which no Tab leads to.
    else:
        stop = _tab(page, script)
    while stop and not stop.get("escapes") and stops < TAB_STOPS:
        stops += 1
        if stop.get("same"):  # A date or a player has several stops of its own.
            pass
        elif stop["hidden"]:
            found.add("hidden-focus", stop["at"], f"“{stop['text']}” cannot be seen when it has focus: it is hidden, off the screen or under a fixed layer",
                      width, stop["box"])
        elif not stop["shown"]:
            found.add("no-focus", stop["at"], f"“{stop['text']}” looks the same with and without focus", width, stop["box"])
        stop = _tab(page, script)
    if out := next((one for one in (back, stop) if one and one.get("escapes")), None):
        found.add("focus-escapes", out["at"], f"“{out['text']}” behind the dialog takes the focus", width, out["box"])
    return stops


# Text that is in the page but cannot be seen, as a share of all its text.
UNSEEN = """() => {
  let all = 0, unseen = 0, first = null;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let node; (node = walker.nextNode());) {
    const el = node.parentElement, size = node.data.trim().length, r = el?.getBoundingClientRect();
    if (!size || !el || !r.width || !r.height || !el.checkVisibility() || el.closest("[aria-hidden=true], [inert], dialog, [popover], details:not([open])")) continue;
    let fade = 1;
    for (let e = el; e; e = e.parentElement) fade *= +getComputedStyle(e).opacity;
    all += size;
    if (fade < .08 || getComputedStyle(el).visibility === "hidden") { unseen += size; first ??= node.data.trim().slice(0, 48); }
  }
  return {share: all ? unseen / all : 0, first};
}"""
HEAVY = 2  # Megabytes a visitor pays for one look at the first screen.
WEIGHT = """() => performance.getEntriesByType("resource").filter(one => /\\.(webp|avif|jpe?g|png|gif|svg|mp4|webm|woff2?|ttf|otf)(\\?|$)/i.test(one.name)).reduce((sum, one) => sum + one.encodedBodySize, 0)"""
MOVING = """() => document.getAnimations().filter(a => a.playState === "running" && a.effect?.target?.checkVisibility({opacityProperty: true, visibilityProperty: true})).map(a => {
  const t = a.effect.getComputedTiming(), el = a.effect.target;
  return {endless: t.iterations === Infinity, name: a.animationName || a.transitionProperty || a.id || "script", at: el.localName + (el.id ? "#" + el.id : el.classList[0] ? "." + el.classList[0] : "")};
})"""


def _poor(browser: _browser.Browser, url: str, how: dict[str, Any], found: Findings) -> None:
    """Load with scripts off, then with the script files lost on the way, then before any picture has arrived."""
    size, told = _look.VIEWS[-1], False
    for missing in ("", "scripts", "pictures"):
        with closing(browser.page()) as page:
            page.viewport(size.width, size.height)
            design_plan.ready(page, how)
            if missing:
                _look.without(page, missing)
            else:
                page.call("Emulation.setScriptExecutionDisabled", {"value": True})
            page.call("Page.navigate", {"url": url})
            browser.listen(1.5)
            if missing == "pictures":
                rows = [row for row in page.evaluate(probe(), "texts") if row["color"]] if _look.started(page) else []
                for row, ratio in zip(rows, _compare(page, rows) if rows else []):
                    if ratio and ratio[1] < 1.8:
                        found.add("waits-for-picture", row["at"], f"“{row['text']}” has {ratio[1]:.1f} to 1 without it", size.width, row["lines"][0])
            elif not told and _look.started(page) and (told := (unseen := page.evaluate(UNSEEN))["share"] > 0.12):
                found.add("waits-for-script", "page", f"{unseen['share']:.0%} of the text, from “{unseen['first']}” on{', when a script file is lost' if missing else ''}", size.width)


def _motion(browser: _browser.Browser, url: str, how: dict[str, Any], found: Findings) -> None:
    """Load for people in a hurry, once at rest, and once for a reader who asked for less motion."""
    size = _look.VIEWS[-1]
    widths = set()
    for page, width in _look.hurried(browser, url, how):
        found.take(page.evaluate(probe(), "clashes"), width)
        widths.add(width)
    visitors = {size.width: "a laptop", _look.VIEWS[0].width: "a slow phone"}
    if blank := next((width for width in visitors if width not in widths), None):  # Where a laptop waits in vain, no slow phone is tried.
        found.add("heavy-start", "page", f"{visitors[blank]} shows nothing for {_look.LONG} s", blank)
    with _look.shown(browser, url, size, how, settle=False) as page:
        browser.listen(1.2)
        for item in page.evaluate(MOVING):
            if item["endless"]:
                found.add("endless-motion", item["at"], f"animation “{item['name']}” never stops", size.width)
    with _look.shown(browser, url, size, {**how, "still": True}, settle=False) as page:
        browser.listen(1.2)
        named = page.evaluate(MOVING)
        for item in named:
            found.add("ignores-reduced-motion", item["at"], f"animation “{item['name']}” still runs", size.width)
        if not named:  # A script, a canvas or a film moves without telling the browser.
            pictures = []
            for _ in range(3):  # One change may be a notice that arrives; two in a row are motion.
                pictures.append(page.capture())
                browser.listen(0.8)
            if (share := min(browser.lab().changed(*pair) for pair in zip(pictures, pictures[1:]))) > 0.005:
                found.add("ignores-reduced-motion", "page", f"{share:.0%} of the first screen still changes, by script or film", size.width)


def _words(blocks: list[dict[str, Any]], sources: str | None, width: int, found: Findings) -> None:
    for block in blocks:
        if filler := _said.PLACEHOLDER.search(block["prose"]):
            found.add("placeholder-text", block["at"], f"“{filler[0]}”", width, block["box"])
    if sources is not None:
        for block, why in _said.claims(blocks, sources):
            found.add("unsourced", block["at"], why, width, block["box"])


def _harmless(page: _browser.Page) -> None:
    """From here on nothing the page or anyone it can ask changes anything on a server."""
    page.call("Page.setInterceptFileChooserDialog", {"enabled": True})
    page.browser.answer({"*": "read"})
    page.everywhere(design_plan.GUARD, True)  # What asks for nothing, such as a socket, is stopped in the page.


def _press(page: _browser.Page, script: str, tried: list[str]) -> dict[str, Any]:
    """Press the buttons that have not been `tried`. Nothing they would write reaches the server: a page may well be served by somebody's own."""
    _harmless(page)
    return page.evaluate(script, "press", tried, seconds=400)


def _draws(page: _browser.Page, script: str, way: str, late: bool) -> bool:
    """Whether a button that caused no event, no request and no change in the page answers a genuine press, or changes the picture of the page, as one that draws on a canvas does.
    On a page that moves by itself a picture proves nothing: then it counts whether it had answered `late` before."""
    _harmless(page)
    if not (spot := page.evaluate(script, "aim", way)):
        return False
    page.point(spot["x"], spot["y"])  # What the pointer alone changes is no answer.
    page.browser.listen(0.4)
    page.evaluate(script, "hush", way)
    page.browser.listen(1.1)  # A clock has ticked by then.
    asked = page.evaluate(script, "heard")
    # Hold existing loops still on this disposable page so they cannot hide what the click draws.
    page.evaluate("() => { for (const a of document.getAnimations()) if (a.effect?.getTiming().iterations === Infinity) a.pause(); }")
    before, moves = page.capture(), True
    for _ in range(3):  # Words that change late, as a clock's do on a busy computer, leave the picture once. What still moves then moves by itself.
        page.evaluate("() => new Promise(done => setTimeout(done, 1200))")
        page.frame()
        last, before = before, page.capture()
        if not (moves := page.changed(last, before) > 0):
            break
    restless = page.evaluate(script, "heard") > asked

    def drew() -> bool:
        page.browser.listen(1)
        return page.changed(before, page.capture()) > 0

    page.point(spot["x"], spot["y"], click=True)
    drawn = drew()
    if not restless and page.evaluate(script, "heard") > asked:  # It listens to people alone, and has just tried to tell the server something.
        return True
    return late if moves else drawn and drew()  # What it drew stays. Its own pressed look, which a busy computer shows late, goes.


ROUNDS = 4  # How often a page is opened again for buttons that others took away.
LOOKED = 10  # Silent buttons that get a genuine press on a fresh page.
Pass = Callable[[_browser.Browser, Findings], dict[str, Any] | None]
USUAL = {size.width for size in _look.VIEWS}
NEAR = {usual: [width for width in SWEEP if width not in USUAL and min(sorted(USUAL), key=lambda one: abs(one - width)) == usual] for usual in USUAL}


def _passes(url: str, how: dict[str, Any], first: bool, sources: str | None) -> tuple[list[Pass], list[Pass]]:
    """What reads one page in one state, and what presses its buttons. A later state of a screen skips what cannot differ."""
    script, laptop = probe(), _look.VIEWS[-1]

    def read(size: _look.View, browser: _browser.Browser, found: Findings) -> dict[str, Any]:
        with _look.shown(browser, url, size, how, settle=False) as page:  # As a first visit, with nothing revealed yet.
            return {"unread": _read(page, script, size, found, first)}

    def study(size: _look.View, browser: _browser.Browser, found: Findings) -> dict[str, Any]:
        with _look.shown(browser, url, size, how) as page:
            for problem in page.problems():
                if not (how.get("offline") and ("ERR_INTERNET_DISCONNECTED" in problem or problem.startswith("Console: "))):  # Offline a page may well say so.
                    found.add("script-error", "page", problem, size.width)
            for name in ("layout", "structure"):
                found.take(page.evaluate(script, name, tools=name == "structure"), size.width)
            if size is laptop:
                system = found.take(page.evaluate(script, "system"), size.width)
            said, until = page.evaluate(script, "words"), time.monotonic() + 4
            while time.monotonic() < until:  # A figure that is still counting up is no claim yet.
                page.browser.listen(0.3)
                before, said = said, page.evaluate(script, "words")
                if [block["text"] for block in before["blocks"]] == [block["text"] for block in said["blocks"]]:
                    break
            _words(found.take(said, size.width)["blocks"], sources, size.width, found)
            return {"stops": _keyboard(page, script, size.width, found), **({"system": {key: system[key] for key in ("sizes", "faces", "buttons")}} if size is laptop else {})}

    def sweep(usual: _look.View, browser: _browser.Browser, found: Findings) -> None:
        """The widths around a usual one, since a phone's steps may lead to what a laptop lacks. The window only grows: what a script has placed
        stays where it was until it comes into view, and in a window that shrinks that would look cut off."""
        narrowest = _look.view(NEAR[usual.width][0])
        for opened in (narrowest, usual):
            try:
                with _look.shown(browser, url, opened, how) as page:
                    for width in NEAR[usual.width]:
                        size = _look.view(width)
                        page.viewport(size.width, size.height, touch=size.touch)
                        page.frame()
                        found.take(page.evaluate(script, "layout"), width)
                return
            except design_plan.LostStep:
                if opened is usual:
                    raise

    def low(size: _look.View, browser: _browser.Browser, found: Findings) -> None:
        with _look.shown(browser, url, size, how, settle=False) as page:
            page.evaluate(_look.GO, 0, 1200, True)  # The first screen has arrived by then.
            found.take(page.evaluate(script, "layout"), size.width)
            for _ in _look.walk(page, size):
                found.take(page.evaluate(script, "clashes"), size.width)

    def sharp(browser: _browser.Browser, found: Findings) -> None:
        with _look.shown(browser, url, laptop._replace(scale=2), how, settle=False) as page:
            browser.listen(1)
            if page.evaluate(script, "rests")["any"]:
                page.evaluate(_look.SETTLE)  # Only a picture that has come says how large it is.
                found.take(page.evaluate(script, "rests"), laptop.width)

    def motion(browser: _browser.Browser, found: Findings) -> None:
        _motion(browser, url, how, found)

    def poor(browser: _browser.Browser, found: Findings) -> dict[str, Any]:
        _poor(browser, url, how, found)
        return {"arrived": False}  # Without scripts or pictures nobody takes the steps, so this says nothing about where they lead.

    def stretch(size: _look.View, browser: _browser.Browser, found: Findings) -> None:
        with _look.shown(browser, url, size, how) as page:
            found.take(page.evaluate(script, "stretch"), size.width)

    def press(browser: _browser.Browser, found: Findings) -> dict[str, Any]:
        """On a laptop, then what only a phone shows. A button may take others away with it, as one that closes a dialog does, so the page is opened again for those."""
        tried: list[str] = []
        left: set[str] | None = None
        looks, busy, why = 0, False, None
        for size in (laptop, _look.VIEWS[0]):
            for _ in range(ROUNDS):
                try:
                    with _look.shown(browser, url, size, {**how, "guarded": True}) as page:
                        done = _press(page, script, tried)
                    for one in done["dead"]:
                        if (looks := looks + 1) <= LOOKED:
                            with _look.shown(browser, url, size, {**how, "still": True, "guarded": True}) as page:
                                if _draws(page, script, one["way"], one["late"]):
                                    continue
                        found.add("dead-control", one["at"], f"“{one['text']}” does nothing when pressed", size.width, one["box"])
                except design_plan.LostStep as exc:
                    why = exc
                    break
                tried += done["tried"]
                busy = busy or done.get("busy", False)
                left = {*(left or ()), *done["left"]}
                if not done["tried"] or not done["left"]:
                    break
        if why and left is None:
            raise why
        return {"pressed": len(tried), "buttons": len({*tried, *(left or ())}), "restless": busy and not tried}

    # The longest passes start first, so that the short ones fill the gaps.
    return [*(partial(read, size) for size in _look.VIEWS), *([*(partial(low, size) for size in LOW), motion, poor, sharp] if first else []), *(partial(sweep, size) for size in _look.VIEWS),
            *(partial(study, size) for size in _look.VIEWS), *(partial(stretch, size) for size in (_look.VIEWS[0], laptop))], [press]


def measure(share: Callable[..., list[Any]], pages: list[tuple[str, dict[str, Any], bool]], *, sources: str | None = None,
            told: Callable[[int], None] = lambda number: None) -> list[dict[str, Any]]:
    """Every finding for each page or state, and what was looked at: its address, how to reach it, and whether it opens its screen.
    All of them share the browsers. Buttons may change what a server keeps, so they are pressed once everything is read."""
    missed: dict[int, dict[int, str]] = {}  # Why the steps of a state led nowhere, by width. Those in `reached` did lead there somewhere.
    reached: set[int] = set()
    answers: list[list[tuple[Findings, dict[str, Any]]]] = [[] for _ in pages]

    def run(number: int, work: Pass, last: bool, browser: _browser.Browser) -> tuple[Findings, dict[str, Any]]:
        own, seen = Findings(), {}
        if number in reached or not USUAL <= missed.get(number, {}).keys():  # Where neither a phone, a tablet nor a laptop gets, nobody does.
            try:
                seen = work(browser, own) or {}
                if seen.pop("arrived", True):
                    reached.add(number)
            except design_plan.LostStep as exc:
                missed.setdefault(number, {})[exc.width] = str(exc)
        if last:
            told(number)
        return own, seen

    plans = [_passes(*page, sources) for page in pages]
    for turn in (0, 1):
        jobs = [(number, work, turn == 0 and work is plan[turn][-1]) for number, plan in enumerate(plans) for work in plan[turn]]
        for (number, *_), answer in zip(jobs, share([partial(run, *job) for job in jobs])):
            answers[number].append(answer)
    reports = []
    for number, passed in enumerate(answers):
        found, facts = Findings(), {**NOTHING}
        for own, seen in passed:
            found.join(own)
            facts |= {key: max(facts[key], value) if key in ("unread", "stops") else value for key, value in seen.items()}
        if number not in reached:
            reports.append(lost(next(iter(missed[number].values()))))
            continue
        for width, why in missed.get(number, {}).items():
            found.add("partial-state", "page", why, width)
        unseen = {width for lost_at in missed.get(number, {}) for width in (lost_at, *NEAR.get(lost_at, ()))}
        reports.append({"findings": found.rows(), "widths": sorted({*SWEEP, *USUAL} - unseen), **facts})
    return reports


NOTHING = {"stops": 0, "pressed": 0, "buttons": 0, "unread": 0, "restless": False, "system": None}


def lost(why: str) -> dict[str, Any]:
    """The report on a state whose steps no longer lead anywhere."""
    return {"findings": [{"rule": "lost-state", "at": "page", "note": why, "widths": [LAPTOP], "box": None}], "widths": [LAPTOP], **NOTHING}


def drift(systems: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    """Type sizes, faces and buttons that one screen has and no other, once there are enough screens to call the rest a system."""
    if len(systems) < 3:
        return []
    values = {name: {*(f"text at {row['size']:g} px" for row in system["sizes"]), *(f"the face {face}" for face in system["faces"]),
                     *(f"a button {shape}" for shape in system["buttons"])} for name, system in systems.items()}
    count = Counter(value for held in values.values() for value in held)
    return [{"rule": "drift", "at": name, "note": f"only this screen has {', '.join(alone)}", "widths": [LAPTOP], "box": None}
            for name, held in values.items() if (alone := sorted(value for value in held if count[value] == 1))]


def accepted(findings: list[dict[str, Any]], accept: list[dict[str, str]]) -> tuple[list[dict[str, Any]], list[dict[str, str]]]:
    """Findings left once those the plan accepts, each with its reason, are taken out; and the acceptances nothing needs.
    When nothing is found at the very place, it is known by its names without their numbers, which change whenever a neighbour is added."""
    used, left, exact, plain = [], [], {(row["rule"], row["at"]) for row in findings}, lambda at: re.sub(r":nth-of-type\(\d+\)", "", at)

    def takes(item: dict[str, str], row: dict[str, Any]) -> bool:
        there = item["at"] in ("*", row["at"]) or (item["rule"], item["at"]) not in exact and plain(item["at"]) == plain(row["at"])
        return item["rule"] == row["rule"] and there and item.get("says", "") in row["note"]

    for row in findings:
        reason = next((item for item in accept if takes(item, row)), None)
        (used if reason else left).append(reason or row)
    return left, [item for item in accept if item not in used]


def spans(widths: list[int]) -> str:
    """Widths as the ranges they form in the sweep: `320 to 512, 768`."""
    known, runs = sorted({*SWEEP, *(view.width for view in _look.VIEWS), *widths}), []
    for width in sorted(widths):
        if runs and known.index(width) == known.index(runs[-1][1]) + 1:
            runs[-1][1] = width
        else:
            runs.append([width, width])
    return ", ".join(f"{low} to {high}" if low != high else str(low) for low, high in runs) + " px"


def lines(result: dict[str, Any], limit: int = 4) -> list[str]:
    """A report an agent can act on: each rule once, with its worst places and its fix."""
    groups = defaultdict(list)
    for row in result["findings"]:
        groups[row["rule"]].append(row)
    text = []
    for name, rows in groups.items():
        rule = RULES[name]
        text.append(f"{rule.level.upper()} {name}: {rule.says}. Fix: {rule.fix}.")
        text += [f"  {spans(row['widths'])}: {row['at']}: {row['note']}" for row in rows[:limit]]
        if len(rows) > limit:
            text.append(f"  and {len(rows) - limit} more")
    failed = sum(RULES[row["rule"]].level == "fail" for row in result["findings"])
    text.append(f"{failed} to fix, {len(result['findings']) - failed} to decide; {len(result['widths'])} widths from "
                f"{result['widths'][0]} to {result['widths'][-1]} px, {result['stops']} keyboard stops, "
                + ("no buttons pressed because the page changes by itself." if result["restless"] else
                   f"{result['pressed']}{f' of {total}' if (total := result['buttons']) > result['pressed'] else ''} buttons pressed."))
    if result["unread"]:
        text.append(f"The last {result['unread']:,} px of the page were not read: it is too long to stop everywhere.")
    return text
