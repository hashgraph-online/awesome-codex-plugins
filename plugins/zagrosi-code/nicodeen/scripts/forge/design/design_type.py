"""Cast typefaces the way a designer does: set the real headline in several faces, over the page's own ground, and choose by eye."""
from __future__ import annotations

import base64
import html
from pathlib import Path
import re
from urllib.parse import quote_plus

from . import browser as _browser
from .typefaces import FACES
SPECIMEN = """async (links, cells, look, across, high, size, share, exact) => {
  const at = px => `${exact ? px : px * 3 / across}px`, small = exact && size < 24, room = exact ? "100%" : at((innerWidth / 3 - 56) * share);  // Fewer columns, larger words.
  document.head.innerHTML = links + `<style>body{margin:0;background:#222;display:flex;flex-wrap:wrap;align-content:flex-start;gap:6px}section{width:calc((100% - ${6 * (across - 1)}px) / ${across});position:relative;min-height:${at(high)};padding:${at(34)} ${at(26)} ${at(28)};box-sizing:border-box;${look}}
    h1{margin:0;font-weight:var(--weight,400);font-size:${at(size)};max-width:${small ? room : `min(9.4em,${room})`};line-height:${small ? 1.4 : 1.05};letter-spacing:${small ? 0 : -.035}em;text-wrap:balance}.serif h1{letter-spacing:${small ? 0 : -.02}em}.body{font-size:${at(small ? size : 13)};line-height:1.5;margin:1em 0 0;max-width:min(22em,${room});opacity:.88}
    b{display:inline-block;margin-top:1em;font-weight:500;font-size:${at(13)}}.note{position:absolute;right:${at(14)};bottom:${at(10)};margin:0;font:${at(12)} system-ui;opacity:.75}</style>`;
  document.body.innerHTML = cells;
  await Promise.all([...document.querySelectorAll("link")].map(l => l.sheet ? 0 : new Promise(r => { l.onload = l.onerror = r; })));
  return Promise.all([...document.querySelectorAll("section")].map(async el => [el.dataset.asked, (await Promise.all([400, 500].map(w => document.fonts.load(`${w} 40px "${el.dataset.face}"`)))).some(faces => faces.length)]));
}"""


def chosen(kinds: list[str], named: list[str]) -> list[str]:
    """The families asked for by name, then those of each kind; the plain sans faces when neither is given."""
    wanted = [face for kind in (kinds or ([] if named else ["sans"])) for face in FACES[kind]]
    return list(dict.fromkeys([*named, *wanted]))


def link(face: str) -> str:
    """The stylesheet address that serves a family in the weights a page needs, or on the axes it names."""
    name, _, axes = face.partition(":")
    return f"https://fonts.googleapis.com/css2?family={quote_plus(name)}:{axes or 'wght@400;500;600'}&display=swap"


def styled(face: str) -> tuple[str, str]:
    """A family and the style its axes ask for, written as Google Fonts does: `Archivo:ital,wdth,wght@1,88,400` leans, is narrow and regular."""
    name, _, axes = face.partition(":")
    if axes and not (match := re.fullmatch(r"([a-zA-Z,]+)@([-\d.,]+)", axes)) or axes and match[1].count(",") != match[2].count(","):
        raise ValueError(f"A face carries its axes as Google Fonts writes them, such as Archivo:ital,wdth,wght@1,88,400, not {face}.")
    set_ = dict(zip(match[1].split(","), match[2].split(","))) if axes else {}
    drawn = [{"ital": "font-style:italic" if value == "1" else "", "wdth": f"font-stretch:{value}%", "wght": f"--weight:{value}"}.get(axis, "") for axis, value in set_.items()]
    other = ",".join(f"'{axis}' {value}" for axis, value in set_.items() if axis not in ("ital", "wdth", "wght"))
    return name, ";".join(filter(None, [f"font-family:'{name}'", *drawn, f"font-variation-settings:{other}" if other else ""]))


def specimen(browser: _browser.Browser, faces: list[str], text: str, body: str, *, over: Path | None, ground: str, ink: str, exact: int | None = None) -> tuple[list[bytes], list[str]]:
    """Sheets with the words in every face, about as large as a page sets them or at an `exact` size, and the families that did not load. Over a
    picture a cell has the shape of a wide one, so that the words fall on it where they will on the page."""
    look = f"color:{ink};background:{ground}"
    if over:
        kind = {".jpg": "jpeg", ".jpeg": "jpeg"}.get(over.suffix.lower(), over.suffix.lower().lstrip("."))
        look += f" url(data:image/{kind};base64,{base64.b64encode(over.read_bytes()).decode()}) 50% 40%/cover"
    serif = {*FACES["serif"]}
    cells = [f'<section data-face="{html.escape(name)}" data-asked="{html.escape(face)}" class="{"serif" if name in serif else ""}" style="{html.escape(style)}"><h1>{html.escape(text)}</h1>'
                    f'<p class=body>{html.escape(body)}</p><b>{html.escape(name)} 500</b><p class=note>{html.escape(face)}</p></section>' for face in faces for name, style in (styled(face),)]
    # A family with one weight refuses the longer address, so ask for both.
    links = [f'<link rel=stylesheet href="{html.escape(link(face))}"><link rel=stylesheet href="https://fonts.googleapis.com/css2?family={quote_plus(face.partition(":")[0])}&display=swap">'
             for face in faces]
    # How many go on a sheet, how high a cell is and how large the headline, at two thirds of their size on it, and the share of its width for words: the half a first picture leaves empty.
    each, high, size, room = (6, 344, exact or 34, 0.46) if over else (12, 90, exact, 1) if exact and exact < 24 else (8, 240, exact or 44, 1)
    page, sheets, lost = browser.page(), [], []
    try:
        page.viewport(1560, 600)
        for start in range(0, len(faces), each):
            some = slice(start, start + each)
            loaded = page.evaluate(SPECIMEN, "".join(links[some]), "".join(cells[some]), look, min(2, len(faces)), high, size, room, bool(exact), seconds=60)
            page.frame()
            sheets.append(page.capture((0, 0, 1560, page.evaluate("() => Math.ceil(document.body.lastElementChild.getBoundingClientRect().bottom)")), small=True))
            lost += [face for face, got in loaded if not got]
    finally:
        page.close()
    return sheets, lost
