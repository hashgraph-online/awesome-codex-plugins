# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pillow>=10", "pymupdf>=1.24,<2"]  # 2.x adds onnxruntime and numpy; 1.x is one wheel
# ///
"""Find a manuscript's figures and tables, in the paper and its supplement, and show each figure at the size
it will be printed.

    uv run --script figures.py inventory PAPER.md --supplement SUPP.md --output-dir RUN/manuscript-figures/figures
    uv run --script figures.py inventory main.tex --output-dir OUT --column-mm 89 --min-pt 7
    uv run --script figures.py workspace PAPER.md --into SEAT_WORKSPACE/figures
    uv run --script figures.py export CORRECTED.md --into RUN/manuscript-figures/export --code CODE_DIR

Looking at a figure is the reviewer's job; this script does only what looking cannot. A model or a person
sees pixels, not millimetres: a 3,000-pixel plot looks sharp on screen and its labels may print at 4 pt in
an 85 mm column. So `inventory` reads a Markdown or LaTeX manuscript (following \\input and \\include),
finds each figure's files, caption and label, and writes for each figure:

- `view.png`: the figure at 300 dpi at its printed width, to look at the details;
- `sheet.png`: the figure at its printed size (the column width, or the page width for a `figure*`) at
  150 dpi, in colour, in greyscale and as people with red-green colour blindness see it (deuteranopia and
  protanopia, simulated after Machado et al. 2009), to judge legibility, greyscale print and colour choice.

It measures the smallest text and the thinnest line as printed, exactly, where a PDF or SVG keeps them as
vectors (a raster's text is judged on the sheet), and the resolution of a raster at its printed width. It
measures the space each figure takes: its printed height, and how much of it is empty (blank margins, and
blank bands wider than the spacing between panels), with the size it would print at cut to its content. A
main-text figure that spans the page is also written as `column.png`, at the column width, with its smallest
vector text at that width, so a reader can see whether it fits one column; for a column figure whose text is
too small, the size the text would reach across the page is given. A figure that has a caption but no image
file is listed too. For each table (a Markdown pipe table or a LaTeX
table environment) it gives the columns and rows, the width it needs printed at the table font, and the
columns that mix decimal places, hold numbers under a header with no unit, or have empty cells. It lists
every citation of each figure and table, in the paper and the supplement, with its section and line, and
items never cited, first cited out of order, or cited but absent. Supplementary items (`--supplement`, or
numbered S1, S2...) are measured against the supplement's looser minimums. `figures.json` holds the records,
`figures.md` lists them with the screening notes: each a place to look, not a verdict.

`workspace` gives a simulated referee or reader the figures as PNG images with an index of numbers,
captions and file names, and nothing else, so the seat looks for itself.

`export` writes the files to submit, one folder per figure and table: the figure's own files unchanged, a
TIFF at its printed width, its caption, the code files that name it (`--code`), and a redrawn draft beside it
(`--proposed`); a table as CSV. A raster under the venue's resolution is said, never enlarged.

Exit codes: 0 when the files were written, 1 when outputs already exist, 2 for a usage error.
"""
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated, Any

import typer
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageOps

app = typer.Typer(add_completion=False, no_args_is_help=True, help=__doc__.split("\n\n")[0])

RASTER = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".gif", ".webp", ".bmp"}
VECTOR = {".pdf", ".svg"}
POSTSCRIPT = {".eps", ".ps"}
TRY_EXTENSIONS = (".pdf", ".png", ".jpg", ".jpeg", ".eps", ".svg", ".tif", ".tiff")
VIEW_DPI, PRINT_DPI = 300, 150
# Empty space as printed: a pixel within INK_TOLERANCE of the background colour is blank; a blank margin up to
# MARGIN_MM and a blank band up to GAP_MM between the parts of a figure are spacing, the rest is empty.
INK_TOLERANCE, MARGIN_MM, GAP_MM = 24, 2.0, 4.0
SAVING = 0.25  # a note when cutting the empty space would make a figure a quarter shorter, or its contents a quarter larger
# Machado, Oliveira & Fernandes (2009), severity 1.0, applied to linear RGB.
CVD = {
    "Deuteranopia": ((0.367322, 0.860646, -0.227968), (0.280085, 0.672501, 0.047413), (-0.011820, 0.042940, 0.968881)),
    "Protanopia": ((0.152286, 1.052583, -0.204868), (0.114503, 0.786281, 0.099216), (-0.003882, -0.048116, 1.051998)),
}


# ---------- reading the manuscript ----------

@dataclass
class Source:
    path: Path
    text: str  # comments and code blocks blanked to spaces, so offsets stay put
    kind: str  # markdown | latex
    pieces: list[tuple[int, Path, int]]  # (offset in text, file, offset in that file) where each stretch starts

    def where(self, offset: int) -> str:
        start, path, local = next(p for p in reversed(self.pieces) if p[0] <= offset)
        original = path.read_text(encoding="utf-8", errors="replace")
        return f"{path.name} line {original.count(chr(10), 0, local + offset - start) + 1}"


@dataclass
class Figure:
    """A display item: a figure or a table, in the main text or the supplement."""
    number: str  # "2", "S1", or "" when the manuscript gives none
    order: int
    start: int  # the span of the item and its caption in the text
    end: int
    files: list[str] = field(default_factory=list)
    caption: str = ""
    labels: list[str] = field(default_factory=list)
    wide: bool = False
    kind: str = "figure"  # figure | table
    part: str = "main"  # main | supplement
    source: str = ""  # the file of the manuscript it is in
    cells: list[list[str]] = field(default_factory=list)  # a table's rows, header first
    columns: int = 0
    rows: int = 0  # a table's body rows
    unlinked: bool = False  # its files were found by their names, not linked from the text

    @property
    def noun(self) -> str:
        return {"figure": "Figure", "box": "Box"}.get(self.kind, "Table")

    @property
    def id(self) -> str:
        return f"{self.noun} {self.number}" if self.number else f"Unnumbered {self.kind} {self.order}"

    @property
    def slug(self) -> str:
        """figure-2, figure-s1, figure-3-supplement-1 (for "Figure 3—figure supplement 1"), table-u2."""
        if not self.number:
            return f"{self.kind}-u{self.order}"
        return f"{self.kind}-" + re.sub(r"[^a-z0-9]+", "-", self.number.lower().replace("figure supplement", "supplement")).strip("-")


def blank(text: str, pattern: re.Pattern[str]) -> str:
    """Spaces in place of every match (newlines kept), so offsets and line numbers stay as in the file."""
    return pattern.sub(lambda m: re.sub(r"[^\n]", " ", m.group(0)), text)


MD_HIDDEN = re.compile(r"<!--.*?-->|^\s{0,3}(`{3,}|~{3,})[^\n]*\n.*?^\s{0,3}\1[^\n]*$", re.S | re.M)
TEX_HIDDEN = re.compile(r"(?<!\\)%[^\n]*|\\begin\{(verbatim|lstlisting|minted|comment)\}.*?\\end\{\1\}", re.S)
TEX_INPUT = re.compile(r"\\(?:input|include|subfile)\s*\{([^}]+)\}")


def read_latex(path: Path, at: int = 0, depth: int = 0) -> tuple[str, list[tuple[int, Path, int]]]:
    """The source with \\input and \\include inlined, and where each stretch came from."""
    text = blank(path.read_text(encoding="utf-8", errors="replace"), TEX_HIDDEN)
    out, pieces, done = [], [], 0
    for match in TEX_INPUT.finditer(text):
        child = path.parent / match.group(1).strip()
        child = child if child.suffix == ".tex" else child.with_name(child.name + ".tex")
        if depth >= 6 or not child.is_file():
            continue
        pieces.append((at, path, done))
        out.append(text[done:match.start()])
        at += match.start() - done
        child_text, child_pieces = read_latex(child, at, depth + 1)
        out.append(child_text)
        pieces += child_pieces
        at += len(child_text)
        done = match.end()
    pieces.append((at, path, done))
    out.append(text[done:])
    return "".join(out), pieces


def read_source(paper: Path) -> Source:
    if paper.suffix.lower() == ".tex":
        text, pieces = read_latex(paper)
        return Source(paper, text, "latex", pieces)
    return Source(paper, blank(paper.read_text(encoding="utf-8", errors="replace"), MD_HIDDEN), "markdown", [(0, paper, 0)])


def latex_plain(text: str) -> str:
    """LaTeX reduced to the words a reader sees: enough to read a caption, not to typeset it."""
    text = re.sub(r"\\label\{[^}]*\}", "", text).replace("~", " ").replace("\\%", "%").replace("\\&", "&").replace("--", "–")
    for _ in range(3):
        text = re.sub(r"\\[a-zA-Z]+\*?(?:\[[^\]]*\])?\{([^{}]*)\}", r"\1", text)
    return re.sub(r"\s+", " ", re.sub(r"\\[a-zA-Z]+\*?|[{}$]", "", text)).strip()


def braced(text: str, at: int) -> str:
    """The contents of the balanced {...} group that starts at or after `at`."""
    start, depth = text.find("{", at), 0
    for i in range(max(start, 0), len(text)):
        depth += {"{": 1, "}": -1}.get(text[i], 0) if text[i - 1] != "\\" else 0
        if depth == 0:
            return text[start + 1:i]
    return text[start + 1:]


MD_IMAGE = re.compile(r"!\[(?P<alt>(?:[^\[\]]|\[[^\]]*\])*)\]\(\s*<?(?P<src>[^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)(?P<attrs>\{[^}]*\})?"
                      r"|<img\b[^>]*?\bsrc=[\"'](?P<html>[^\"']+)[\"']", re.I)


LABEL = {"figure": r"(?:Figure|Fig\.?)", "table": r"Table", "box": r"Box"}
TABLE_RULE = re.compile(r"^\s*\|?\s*:?-{3,}:?\s*(?:\|\s*:?-{3,}:?\s*)*\|?\s*$")


# What eLife-style papers attach to a figure or table: "Figure 3—figure supplement 1", "Table 1—source data 2".
# A figure supplement is a figure of its own; the others are not display items.
ATTACHED = r"[-–—]\s*(?P<what>figure\s+supplements?|source\s+(?:data|code)|videos?|animations?)\s*"


def supplement_number(figure: str, supplement: str) -> str:
    """The number of a figure supplement as the paper writes it: "3—figure supplement 1"."""
    return f"{figure.upper()}—figure supplement {supplement}"


def caption_number(block: str, kind: str = "figure") -> str | None:
    """The number a caption gives itself ("**Figure 2.**", "Table S1:", "Supplementary Table 3.", "**Figure
    3—figure supplement 1.**", which is its own item, never Figure 3). A sentence that starts "Figure 2 shows"
    is not a caption: a caption's label is set off by markup or punctuation. The number is matched whole: "Figure
    3—source data 1" captions no display item, and "Figure 31" is not Figure 3."""
    m = re.match(rf"^\s*(?P<open>[*_]{{1,2}})?\s*(?P<supp>Supplementary\s+)?{LABEL[kind]}\s*(?P<num>S?\d+)(?![\d])"
                 rf"(?:\s*{ATTACHED}(?P<sub>\d+))?\s*(?P<punct>[.:|])?", block, re.I)
    if not m or not (m.group("open") or m.group("punct")):
        return None
    number = m.group("num").upper()
    number = f"S{number}" if m.group("supp") and not number.startswith("S") else number
    if m.group("what"):
        if kind != "figure" or not m.group("what").lower().startswith("figure"):
            return None
        return supplement_number(number, m.group("sub"))
    return number


def pipe_table(block: str) -> tuple[int, list[list[str]]] | None:
    """Where a pipe table starts in a paragraph (a header row, then a rule) and its rows, header first."""
    lines = block.split("\n")
    for i in range(len(lines) - 1):
        if lines[i].strip().startswith("|") and TABLE_RULE.match(lines[i + 1]):
            body = [l for l in lines[i:] if l.strip().startswith("|") and not TABLE_RULE.match(l)]
            rows = [[c.strip() for c in re.split(r"(?<!\\)\|", l.strip().strip("|"))] for l in body]
            return sum(len(l) + 1 for l in lines[:i]), rows
    return None


def parse_markdown(source: Source, part: str = "main") -> list[Figure]:
    """A paragraph with images is a figure; its caption is the paragraph after it (or before it) that starts
    "Figure N", else the image's alt text. A "Figure N." paragraph with no image is a figure whose file is
    missing. A pipe table is a table; its caption is the "Table N" paragraph before it (or after it)."""
    paragraphs = [(m.start(), m.end(), m.group(0)) for m in re.finditer(r"(?:[^\n]*\S[^\n]*(?:\n|$))+", source.text)]
    items: list[Figure] = []
    used: set[int] = set()
    name = source.path.name

    def caption_near(index: int, kind: str, order: tuple[int, int]) -> int | None:
        for i in (index + order[0], index + order[1]):
            if 0 <= i < len(paragraphs) and i not in used and caption_number(paragraphs[i][2], kind) is not None \
                    and not MD_IMAGE.search(paragraphs[i][2]) and not pipe_table(paragraphs[i][2]):
                return i
        return None

    for index, (start, end, block) in enumerate(paragraphs):
        if table := pipe_table(block):
            at, cells = table
            item = Figure("", 0, start, end, kind="table", part=part, source=name, cells=cells,
                          columns=max(len(r) for r in cells), rows=len(cells) - 1)
            lead = block[:at].strip()
            if lead and caption_number(lead, "table") is not None:
                item.caption, item.number = lead, caption_number(lead, "table") or ""
            elif lead and caption_number(lead, "box") is not None:  # a box set as a table is a box
                item.kind, item.caption, item.number = "box", lead, caption_number(lead, "box") or ""
            elif (c := caption_near(index, "table", (-1, 1))) is not None:
                used.add(c)
                cap_start, cap_end, caption = paragraphs[c]
                item.caption, item.number = caption.strip(), caption_number(caption, "table") or ""
                item.start, item.end = min(start, cap_start), max(end, cap_end)
            elif (c := caption_near(index, "box", (-1, 1))) is not None:
                used.add(c)
                cap_start, cap_end, caption = paragraphs[c]
                item.kind, item.caption, item.number = "box", caption.strip(), caption_number(caption, "box") or ""
                item.start, item.end = min(start, cap_start), max(end, cap_end)
            used.add(index)
            items.append(item)
            continue
        images = list(MD_IMAGE.finditer(block))
        if not images:
            continue
        figure = Figure("", 0, start, end, files=[m.group("src") or m.group("html") for m in images], part=part, source=name)
        figure.labels = [l for m in images for l in re.findall(r"#(fig[:\-][\w:.\-]+)", m.group("attrs") or "")]
        if (c := caption_near(index, "figure", (1, -1))) is not None:
            used.add(c)
            cap_start, cap_end, caption = paragraphs[c]
            figure.caption, figure.number = caption.strip(), caption_number(caption) or ""
            figure.start, figure.end = min(start, cap_start), max(end, cap_end)
        elif len(images) == 1 and (images[0].group("alt") or "").strip():
            figure.caption = images[0].group("alt").strip()
            figure.number = caption_number(figure.caption) or ""
        used.add(index)
        items.append(figure)
    for index, (start, end, block) in enumerate(paragraphs):  # a caption whose figure has no image
        if index not in used and caption_number(block) is not None:
            items.append(Figure(caption_number(block) or "", 0, start, end, caption=block.strip(), part=part, source=name))
    items.sort(key=lambda f: f.start)
    for kind in ("figure", "table"):
        mine = [f for f in items if f.kind == kind]
        if mine and not any(f.number for f in mine):
            for n, item in enumerate(mine, 1):  # numbered in order of appearance, as pandoc does
                item.number = str(n)
    return number_items(items, part)


def number_items(items: list[Figure], part: str) -> list[Figure]:
    """Each kind counted in its own order; in a supplement file a plain number is a supplementary one (S2)."""
    for kind in ("figure", "table"):
        for n, item in enumerate((f for f in items if f.kind == kind), 1):
            item.order = n
            if "figure supplement" in item.number:  # Figure 3—figure supplement 1 belongs to Figure 3, wherever it is
                item.part = "supplement"
                continue
            if part == "supplement" and item.number and not item.number.startswith("S"):
                item.number = f"S{item.number}"
            if item.number.startswith("S"):
                item.part = "supplement"
    return items


TEX_FIGURE = re.compile(r"\\begin\{(?P<env>figure\*?|SCfigure\*?|wrapfigure)\}(?P<body>.*?)\\end\{(?P=env)\}", re.S)
TEX_TABLE = re.compile(r"\\begin\{(?P<env>table\*?|sidewaystable\*?)\}(?P<body>.*?)\\end\{(?P=env)\}", re.S)
TEX_GRAPHICS = re.compile(r"\\(?:includegraphics|includesvg)\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}")
TEX_SUPPLEMENT = {"figure": re.compile(r"\\renewcommand\s*\{?\\thefigure\}?\s*\{\s*S"),
                  "table": re.compile(r"\\renewcommand\s*\{?\\thetable\}?\s*\{\s*S")}
TEX_TABULAR = re.compile(r"\\begin\{(?:tabular\*?|tabularx|longtable|tabulary)\}(?:\{[^}]*\})?\s*\{((?:[^{}]|\{[^{}]*\})*)\}(.*?)\\end\{", re.S)


def parse_latex(source: Source, part: str = "main") -> list[Figure]:
    """Each figure and table environment, numbered in order; after \\renewcommand{\\thefigure}{S...} (or
    \\thetable) they are S1, S2..."""
    items, counts = [], {("figure", ""): 0, ("figure", "S"): 0, ("table", ""): 0, ("table", "S"): 0}
    for kind, pattern in (("figure", TEX_FIGURE), ("table", TEX_TABLE)):
        switch = next((m.start() for m in TEX_SUPPLEMENT[kind].finditer(source.text)), len(source.text))
        for match in pattern.finditer(source.text):
            body, prefix = match.group("body"), "S" if match.start() > switch or part == "supplement" else ""
            counts[(kind, prefix)] += 1
            item = Figure(f"{prefix}{counts[(kind, prefix)]}", 0, match.start(), match.end(), kind=kind, part=part, source=source.path.name,
                          files=[f.strip() for f in TEX_GRAPHICS.findall(body)] if kind == "figure" else [],
                          labels=re.findall(r"\\label\{([^}]+)\}", body), wide=match.group("env").endswith("*"))
            if caption := re.search(r"\\caption\*?\s*(?:\[[^\]]*\])?", body):
                item.caption = latex_plain(braced(body, caption.end()))
            if kind == "table" and (tab := TEX_TABULAR.search(body)):
                spec = re.sub(r"\{[^{}]*\}", "", tab.group(1))
                rows = [r for r in re.split(r"\\\\", tab.group(2)) if r.strip() and not re.fullmatch(r"\s*\\(?:hline|toprule|midrule|bottomrule)\s*", r)]
                item.cells = [[latex_plain(c).strip() for c in r.split("&")] for r in rows]
                item.columns, item.rows = len(re.findall(r"[lcrpmbXS]", spec)), max(len(item.cells) - 1, 0)
            items.append(item)
    items.sort(key=lambda f: f.start)
    return number_items(items, part)


def resolve(name: str, source: Source) -> Path | None:
    """The figure file, beside the manuscript or in a \\graphicspath folder; LaTeX may leave out the extension."""
    dirs = [source.path.parent] + [source.path.parent / d for m in re.finditer(r"\\graphicspath\s*\{((?:\{[^}]*\})+)\}", source.text)
                                   for d in re.findall(r"\{([^}]*)\}", m.group(1))]
    name = name.replace("%20", " ")
    for folder in dirs:
        base = folder / name
        for candidate in [base, *(base.with_name(base.name + ext) for ext in TRY_EXTENSIONS)]:
            if candidate.is_file():
                return candidate.resolve()
    return None


# ---------- citations ----------

NUMBER_LIST = r"(?P<list>S?\d+[a-zA-Z]?(?:\s*(?:[-–—]|,|and|&)\s*S?\d+[a-zA-Z]?)*)"
TEXT_CITE = {"figure": re.compile(r"(?P<supp>Supplementary\s+)?(?:Figures?|Figs?\.?)\s*" + NUMBER_LIST, re.I),
             "table": re.compile(r"(?P<supp>Supplementary\s+)?Tables?\s*" + NUMBER_LIST, re.I),
             "box": re.compile(r"(?P<supp>Supplementary\s+)?\bBox(?:es)?\s+" + NUMBER_LIST)}
# "Figure 3—figure supplement 1B", "Figure 3—figure supplements 1 and 2": the supplement, not Figure 3.
SUPPLEMENT_CITE = re.compile(r"(?P<supp>Supplementary\s+)?(?:Figures?|Figs?\.?)\s*(?P<num>S?\d+)\s*" + ATTACHED + NUMBER_LIST, re.I)
REF_CITE = re.compile(r"\\(?:c|C|auto|sub|name)?ref\*?\{([^}]+)\}|@((?:fig|tab|tbl)[:\-][\w:.\-]+)")
HEADING = {"markdown": re.compile(r"^#{1,6}\s+(.+?)\s*#*\s*$", re.M),
           "latex": re.compile(r"\\(?:sub)*section\*?\s*(?:\[[^\]]*\])?\s*\{([^}]*)\}")}


def cited_numbers(supp: bool, listing: str) -> list[str]:
    """"2", "2a, 3", "2–4", "S1 and S3" as item numbers; a range counts every item in it."""
    parts, numbers = re.findall(r"S?\d+|[-–—]", listing, re.I), []
    for i, part in enumerate(parts):
        if part in "-–—" and 0 < i < len(parts) - 1:
            lo, hi = int(parts[i - 1].lstrip("Ss")), int(parts[i + 1].lstrip("Ss"))
            prefix = "S" if parts[i + 1].upper().startswith("S") else ""
            numbers += [f"{prefix}{n}" for n in range(lo + 1, hi) if hi - lo < 30]
        elif part not in "-–—":
            number = part.upper()
            numbers.append(f"S{number}" if supp and not number.startswith("S") else number)
    return numbers


def citations(source: Source, items: list[Figure], part: str = "main") -> list[dict]:
    """Every mention of a figure or table in one file of the manuscript, outside its own caption, in text order,
    with its section and line, and whether the mention is in the main text or the supplement."""
    by_number = {(f.kind, f.number): f for f in items if f.number}
    by_label = {label: f for f in items for label in f.labels}
    here = [f for f in items if f.source == source.path.name]
    heads = [(m.start(), latex_plain(m.group(1)) if source.kind == "latex" else re.sub(r"[*_`]", "", m.group(1)))
             for m in HEADING[source.kind].finditer(source.text)]
    found = []

    def add(kind: str, number: str, item: Figure | None, at: int, label: str = "") -> None:
        if item is not None and item.source == source.path.name and item.start <= at < item.end:
            return  # the caption's own "Figure 2."
        if item is None and not label and of_a_cited_work(source.text, at):
            return  # "(Boshar et al. 2025, Fig. 3E)": a figure of the cited paper, not of this one
        caption = next((f.id for f in here if f.start <= at < f.end), "")
        noun = {"figure": "Figure", "box": "Box"}.get(kind, "Table")
        found.append({"id": item.id if item else (number if label else f"{noun} {number}"), "kind": kind, "exists": item is not None,
                      "offset": at, "part": part, "label": label, "in_caption_of": caption, "where": source.where(at),
                      "section": next((t for s, t in reversed(heads) if s <= at), "Before the first heading")})

    attached = []  # the spans of "Figure 3—figure supplement 1" and "Table 1—source data 1", which do not cite Figure 3 or Table 1
    for m in SUPPLEMENT_CITE.finditer(source.text):
        attached.append((m.start(), m.end()))
        if m.group("what").lower().startswith("figure"):
            figure = m.group("num").upper()
            figure = f"S{figure}" if m.group("supp") and not figure.startswith("S") else figure
            for sub in cited_numbers(False, m.group("list")):
                number = supplement_number(figure, sub)
                add("figure", number, by_number.get(("figure", number)), m.start())
    for m in re.finditer(r"Tables?\s*S?\d+\s*" + ATTACHED + r"\d+", source.text, re.I):
        attached.append((m.start(), m.end()))
    def plain_own(kind: str) -> bool:
        """Whether this file captions its own items of a kind with plain numbers ("Figure 1." in a supplement)."""
        return any(f.kind == kind and re.match(rf"^\s*[*_]{{0,2}}\s*{LABEL[kind]}\s*\d", f.caption, re.I) for f in here)

    for kind, pattern in TEXT_CITE.items():
        own = part == "supplement" and plain_own(kind)
        for m in pattern.finditer(source.text):
            if any(start <= m.start() < end for start, end in attached):
                continue
            # Within a supplement that numbers its own items "Figure 1", "Figure 1" is its Figure S1; one that writes
            # "Figure S1" means the main text's Figure 4 by "Figure 4".
            for number in cited_numbers(bool(m.group("supp")) or own, m.group("list")):
                add(kind, number, by_number.get((kind, number)), m.start())
    for m in REF_CITE.finditer(source.text):
        for label in (x.strip() for x in (m.group(1) or m.group(2)).split(",")):
            if label in by_label or label.startswith(("fig", "tab", "tbl")):  # a section or equation label is not ours
                kind = by_label[label].kind if label in by_label else ("figure" if label.startswith("fig") else "table")
                add(kind, label, by_label.get(label), m.start(), label)
    return sorted(found, key=lambda c: (c["part"] != "main", c["offset"]))


CITED_WORK = re.compile(r"\bet\s+al\b|[A-Z][A-Za-z-]+,?\s+(?:19|20)\d{2}[a-z]?\b|\[\d+(?:[,–-]\s*\d+)*\]|\[@")


# Another work's item named in the sentence: "Fig. 3 of Smith et al.", "Table 2 in ref. 14", "their Table 2",
# "Smith et al.'s Figure 4", and anything after the reference list (notes, a cited work's supplementary table).
OF_WORK_AFTER = re.compile(r"^[\s\dA-Za-z]{0,6}?\s+(?:of|in|from)\s+(?:the\s+)?(?:[A-Z][\w-]+(?:\s+(?:et al\.?|and\s+[A-Z]"
                           r"[\w-]+))?|refs?\.|reference|\[\d|\[@|\\cite)")
OF_WORK_BEFORE = re.compile(r"(?:\btheir|\bits|\bthe authors'|\b[A-Z][\w-]+(?:\s+et al\.?)?'s?)\s+"
                            r"(?:Supplementary\s+|Extended Data\s+)?$")
REFERENCES_START = re.compile(r"^(?:#{1,6}\s*)?\**(?:References|Bibliography|Literature cited)\**\s*$|\\begin\{thebibliography\}|"
                              r"\\bibliography\{", re.I | re.M)


def of_a_cited_work(text: str, at: int) -> bool:
    """Whether the mention at `at` is another paper's figure or table: in one pair of brackets with a citation, named
    as that work's ("Fig. 3 of Smith et al.", "their Table 2"), or after the reference list."""
    refs = REFERENCES_START.search(text)
    if refs is not None and at > refs.start():
        return True
    if OF_WORK_BEFORE.search(text[max(0, at - 40):at]):
        return True
    end = re.match(r"(?:Fig(?:ure)?s?\.?|Tables?|Box(?:es)?)\s*S?\d+[A-Za-z]?", text[at:at + 30], re.I)
    if end and OF_WORK_AFTER.match(text[at + end.end():at + end.end() + 60]):
        return True
    opened = text.rfind("(", max(0, at - 120), at)
    if opened < 0 or text.find(")", opened, at) >= 0:
        return False
    closed = text.find(")", at, at + 120)
    return closed >= 0 and CITED_WORK.search(text[opened + 1:closed]) is not None


SECTION_POINTER = re.compile(r"\bSupplementary\s+(?P<kind>Section|Note|Text|Methods|Information|Results|Discussion)s?"
                             r"(?:\s+(?P<num>S?\d+))?|\bSection\s+(?P<snum>S\d+)", re.I)
SECTION_HEADING = {"markdown": re.compile(r"^(?P<level>#{1,6})\s+(?P<title>.+?)\s*#*\s*$", re.M),
           "latex": re.compile(r"\\(?P<level>(?:sub)*section)\*?\{(?P<title>[^}]*)\}")}


def pointed_items(sources: list[tuple["Source", str]], items: list[Figure]) -> set[str]:
    """Supplementary items inside a section of the supplement that the main text points to ("Supplementary Section
    S3", "Supplementary Note 2", "the Supplementary Methods"): a reader sent to the section finds them there."""
    main = " ".join(source.text for source, part in sources if part == "main")
    wanted = []
    for m in SECTION_POINTER.finditer(main):
        number = (m["num"] or m["snum"] or "").upper()
        wanted.append((number.removeprefix("S"), "" if number else m["kind"].lower()))
    pointed: set[str] = set()
    for source, part in sources:
        if part != "supplement" or not wanted:
            continue
        heads = [(h.start(), len(h["level"]) if source.kind == "markdown" else h["level"].count("sub") + 1, h["title"])
                 for h in SECTION_HEADING["markdown" if source.kind == "markdown" else "latex"].finditer(source.text)]
        for n, (start, level, title) in enumerate(heads):
            words = title.lower()
            hit = any((num and re.search(rf"(?:^|\b(?:section|note|text)\s+)s?{num}\b", words))
                      or (word and word in words) for num, word in wanted)
            if not hit:
                continue
            end = next((s for s, lv, _ in heads[n + 1:] if lv <= level), len(source.text))
            pointed |= {f.id for f in items if f.part == "supplement" and f.source == source.path.name
                        and start <= f.start < end}
    return pointed


def citation_problems(items: list[Figure], cites: list[dict], pointed: set[str] | None = None) -> list[dict]:
    """Items never cited, cited only in another caption, a main-text item first cited out of order, a
    supplementary item the main text never points to (to it, or to the supplement's section that holds it), or an
    item cited but absent."""
    pointed = pointed or set()
    body = [c for c in cites if c["exists"] and not c["in_caption_of"]]
    first: dict[str, dict] = {}
    for c in body:
        first.setdefault(c["id"], c)
    notes = []
    for item in items:
        if item.id in pointed and (item.id not in first or first[item.id]["part"] != "main"):
            continue  # the main text sends the reader to the section that holds it
        if item.id not in first:
            captions = sorted({c["in_caption_of"] for c in cites if c["id"] == item.id and c["in_caption_of"]})
            notes.append({"check": "citation", "figure": item.id, "note": f"{item.id} is cited only in the caption of {', '.join(captions)}, never in the text."
                          if captions else f"{item.id} is never cited, in the paper or the supplement." if item.part == "supplement"
                          else f"{item.id} is never cited in the text."})
        elif item.part == "supplement" and first[item.id]["part"] != "main":
            notes.append({"check": "citation", "figure": item.id,
                          "note": f"{item.id} is cited only within the supplement; the main text never points a reader to it."})
        elif item.part == "main" and first[item.id]["part"] != "main":
            notes.append({"check": "citation", "figure": item.id, "note": f"{item.id} is cited only in the supplement, never in the main text."})
    for kind in ("figure", "table"):
        main = sorted((f for f in items if f.kind == kind and f.number.isdigit() and f.id in first and first[f.id]["part"] == "main"),
                      key=lambda f: first[f.id]["offset"])
        for i, item in enumerate(main):
            if lower := [g for g in main[i + 1:] if int(g.number) < int(item.number)]:
                c = first[item.id]
                notes.append({"check": "citation", "figure": item.id,
                              "note": f"{item.id} is first cited before {lower[0].id} ({c['section']}, {c['where']})."})
    for c in cites:
        if not c["exists"] and not any(n["figure"] == c["id"] and n["note"].startswith("The text cites") for n in notes):
            what = f"a {c['kind']} labelled {c['label']}" if c["label"] else c["id"]
            notes.append({"check": "citation", "figure": c["id"], "note": f"The text cites {what}, which does not exist ({c['section']}, {c['where']})."})
    return notes


# ---------- tables ----------

UNIT = re.compile(r"%|×|\bx\b|\(\s*(?:[µu]?s|ms|min|h|days?|MB|GB|kB|KB|bp|kb|Mb|mm|cm|kg|g|mg|ml|°C|fold|n|N)\s*\)|"
                  r"\b(?:n|N|count|number|rank|score|ratio|fold|speed-?ups?|version|ID|id|r|p|rate|percent|year|days?|seconds?|minutes?|hours?)\b", re.I)
NUMBER = re.compile(r"^[~≈<>±+−-]?\s*\d[\d,]*(?:\.(\d+))?\s*(?:[%×x]|[a-zA-Zµ]{1,3})?(?:\s*(?:±|\(|\[).*)?$")


# A unit after a comma or a slash at the header's end: "Time, s", "Memory, GB", "Speed / reads s-1".
HEADER_UNIT = re.compile(r"[,/]\s*[A-Za-zµ°%][\w°µ/·^⁻¹²³-]{0,8}\s*$")
# A unit in brackets at the header's end, whatever the unit: "Age (years)", "Latency [ms]", "Dose (mg/kg)". Words that
# say which statistic a column gives are no unit: "Age (mean)", "Score (SD)".
BRACKET_UNIT = re.compile(r"[(\[]\s*(?!(?:mean|median|sd|se|sem|iqr|range|ci|95\s*%\s*ci|total|all|n\b)[\s)\]])"
                          r"[A-Za-zµ°%][\w°µ/·^⁻¹²³ .-]{0,14}[)\]]\s*$", re.I)
# A caption that states the unit for the table, or for a column it names: "Times are in seconds", "all values in
# ms", "Memory in GB".
CAPTION_UNIT = re.compile(r"\b(?:(?P<column>[\w -]{2,30}?)\s+(?:is|are|was|were)?\s*(?:given|shown|reported|expressed|measured)?\s*"
                          r"in|in\s+units\s+of|units?:)\s+(?:[µu]?s|ms|seconds?|minutes?|hours?|days?|years?|[KMGT]i?B|"
                          r"bytes|bp|kb|Mb|mm|cm|m|kg|g|mg|ml|°C|%|percent|fold)\b", re.I)
CELL_UNIT = re.compile(r"%|×|\d\s*(?:[µu]?s|ms|min|h|MB|GB|TB|kB|KB|[KMGT]iB|bp|kb|Mb|Gb|mm|cm|kg|mg|ml|x|°C|[KMB])\b")


def measured(values: list[str]) -> bool:
    """A column of measurements that needs a unit: decimals beyond the range of a proportion or a correlation,
    with no unit in the cells. Counts, ranks, percentages and coefficients do not."""
    if any(CELL_UNIT.search(v) for v in values):
        return False
    numbers = [m.group(0) for v in values if (m := re.search(r"[-−]?\d[\d,]*(?:\.\d+)?", v))]
    decimals = [float(n.replace(",", "").replace("−", "-")) for n in numbers if "." in n]
    return bool(decimals) and any(abs(x) > 1 for x in decimals)


def cell_text(cell: str) -> str:
    """A cell as printed: links reduced to their text, emphasis and code marks dropped."""
    cell = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", cell)
    return re.sub(r"[*_`]|\\\|", lambda m: "|" if m.group(0) == "\\|" else "", cell).strip()


def table_notes(item: Figure, settings: dict) -> tuple[dict, list[str]]:
    """What a table needs printed and what to look at: its width at the table font against the column and the
    page, columns that mix decimal places, numbers under a header with no unit, empty cells, length."""
    cells = [[cell_text(c) for c in row] for row in item.cells]
    record: dict[str, Any] = {"columns": item.columns, "rows": item.rows}
    if not cells:
        return record, ["has no rows the script could read: check it by reading"]
    char_mm, pad_mm = 0.5 * settings["table_pt"] * 25.4 / 72, 2.5  # an average character at the table font; padding per column
    width = max(len(r) for r in cells)
    natural = sum(max((len(r[i]) for r in cells if i < len(r)), default=0) * char_mm + pad_mm for i in range(width))
    wrapped = sum(max((len(w) for r in cells if i < len(r) for w in (r[i].split() or [""])), default=0) * char_mm + pad_mm for i in range(width))
    fits = "column" if natural <= settings["column_mm"] else "page" if natural <= settings["page_mm"] else \
        "page, with wrapped columns" if wrapped <= settings["page_mm"] else "neither"
    record |= {"natural_mm": round(natural), "wrapped_mm": round(wrapped), "fits": fits}
    notes = []
    if fits == "neither":
        notes.append(f"needs about {wrapped:.0f} mm at {settings['table_pt']:g} pt even with every column wrapped, wider than the page "
                     f"({settings['page_mm']:g} mm): split it, turn it, or move part of it to the supplement")
    header, body = cells[0], cells[1:]
    stray = [n for n, r in enumerate(body, 1) if len(r) > len(header) and any(r[len(header):])]
    if stray:
        notes.append(f"row{'s' if len(stray) > 1 else ''} {', '.join(map(str, stray[:5]))} "
                     f"{'have' if len(stray) > 1 else 'has'} more cells than the header's {len(header)}: a stray cell "
                     "or a missing column heading")
    stated = [m for m in CAPTION_UNIT.finditer(item.caption or "")]
    whole_unit = any(not m["column"] or re.search(r"\b(?:all|values|numbers|entries)\b", m["column"], re.I)
                     for m in stated)

    def caption_names(name: str) -> bool:
        stems = lambda text: {w.lower().rstrip("s") for w in re.findall(r"[A-Za-z]{3,}", text)}  # noqa: E731
        return whole_unit or any(stems(name) & stems(m["column"] or "") for m in stated)
    # A group-heading row (one filled cell, the rest empty: "Generation I") heads the rows under it; its blanks are
    # no missing values.
    body = [r for r in body if not (len(r) > 1 and sum(bool(c) for c in r) == 1 and r[0] and not NUMBER.match(r[0]))]
    for i, name in enumerate(header):
        values = [r[i] for r in body if i < len(r) and r[i]]
        numbers = [NUMBER.match(v) for v in values]
        if len(values) >= 2 and sum(bool(n) for n in numbers) >= len(values) / 2:
            places = sorted({len(n.group(1) or "") for n in numbers if n and "." in n.group(0)})
            if len(places) > 1:
                notes.append(f"column “{name}” gives numbers to {', '.join(map(str, places))} decimal places")
            if not UNIT.search(name) and not HEADER_UNIT.search(name) and not BRACKET_UNIT.search(name) \
                    and not caption_names(name) and measured(values):
                notes.append(f"column “{name}” holds measured values, and neither its header nor its cells name a unit")
    empty = sum(1 for r in body for i in range(len(header)) if i >= len(r) or not r[i] or r[i] in {"-", "–", "—"})
    if empty:
        notes.append(f"has {empty} empty or dashed cells: say whether each means zero, not measured or not applicable")
    if item.part == "main" and item.rows > settings["max_rows"]:
        notes.append(f"has {item.rows} rows: a reader of the main text needs the rows that carry the claim; the rest can go to the supplement")
    return record, notes


# ---------- rendering and measuring ----------

@dataclass
class Page:
    path: Path
    page: int  # 1-based
    vector: bool
    width_pt: float = 0.0  # a vector page's width
    pixels: tuple[int, int] = (0, 0)


def ghostscript() -> str | None:
    """The Ghostscript command on this computer: `gs` on Linux and macOS, `gswin64c` or `gswin32c` on Windows."""
    names = ("gswin64c", "gswin32c", "gs") if sys.platform == "win32" else ("gs", "gswin64c", "gswin32c")
    return next((found for name in names if (found := shutil.which(name))), None)


def pages_of(path: Path, scratch: Path) -> tuple[list[Page], str]:
    """The renderable pages of a figure file, or none and the reason."""
    suffix = path.suffix.lower()
    if suffix in POSTSCRIPT:
        target = scratch / f"{path.stem}.from-eps.pdf"
        gs = ghostscript()
        try:
            failed = gs is None or subprocess.run([gs, "-q", "-dNOPAUSE", "-dBATCH", "-dSAFER", "-dEPSCrop", "-sDEVICE=pdfwrite",
                                                   f"-sOutputFile={target}", str(path)], capture_output=True, timeout=120).returncode
        except (OSError, subprocess.TimeoutExpired):
            failed = True
        if failed:
            return [], "an EPS file needs Ghostscript (gs; gswin64c on Windows) to render, and it is missing or failed"
        path, suffix = target, ".pdf"
    if suffix in VECTOR:
        import pymupdf

        try:
            with pymupdf.open(str(path)) as doc:
                return [Page(path, n + 1, True, width_pt=doc[n].rect.width) for n in range(doc.page_count)], ""
        except Exception as exc:  # a damaged file: report it and go on
            return [], f"could not be opened ({exc})"
    if suffix in RASTER:
        try:
            with Image.open(path) as image:
                return [Page(path, 1, False, pixels=image.size)], ""
        except OSError as exc:
            return [], f"could not be opened ({exc})"
    return [], f"{suffix or 'a file without an extension'} is not an image format this script renders"


def render(page: Page, width_px: int) -> Image.Image:
    """The page `width_px` pixels wide, on white."""
    if page.vector:
        import pymupdf

        with pymupdf.open(str(page.path)) as doc:
            zoom = width_px / doc[page.page - 1].rect.width
            pix = doc[page.page - 1].get_pixmap(matrix=pymupdf.Matrix(zoom, zoom), alpha=False)
            return Image.frombytes("RGB", (pix.width, pix.height), pix.samples)
    with Image.open(page.path) as source:
        image = source.convert("RGBA")
    flat = Image.new("RGBA", image.size, "white")
    flat.alpha_composite(image)
    return flat.convert("RGB").resize((width_px, max(1, round(image.height * width_px / image.width))), Image.Resampling.LANCZOS)


def vector_sizes(page: Page, scale: float) -> dict[str, Any]:
    """The smallest text and the thinnest stroked line of a vector page, in points as printed."""
    import pymupdf

    with pymupdf.open(str(page.path)) as doc:
        target = doc[page.page - 1]
        spans = sorted((round(span["size"] * scale, 1), span["text"].strip()) for block in target.get_text("dict")["blocks"]
                       for line in block.get("lines", []) for span in line["spans"] if span["text"].strip())
        try:
            widths = [d["width"] * scale for d in target.get_drawings()[:20000] if d.get("width") and "s" in (d.get("type") or "")]
        except Exception:  # unusual drawings: the line weight stays unmeasured
            widths = []
    return {"min_text_pt": spans[0][0] if spans else None, "smallest_text": [{"pt": s, "text": t} for s, t in spans[:4]],
            "min_line_pt": round(min(widths), 2) if widths else None}


def simulated(image: Image.Image, matrix: tuple) -> Image.Image:
    lin = [round(((v / 255) / 12.92 if v <= 10 else (((v / 255) + 0.055) / 1.055) ** 2.4) * 255) for v in range(256)] * 3
    srgb = [round((12.92 * (v / 255) if v <= 1 else 1.055 * (v / 255) ** (1 / 2.4) - 0.055) * 255) for v in range(256)] * 3
    return image.point(lin).convert("RGB", tuple(x for row in matrix for x in (*row, 0.0))).point(srgb)


def sheet(printed: Image.Image, width_mm: float) -> Image.Image:
    """The printed size in colour, in greyscale and under the two red-green colour blindnesses, two by two."""
    tiles = [(printed, f"As printed, {width_mm:g} mm wide"), (ImageOps.grayscale(printed).convert("RGB"), "Greyscale"),
             *((simulated(printed, matrix), f"{name} (simulated)") for name, matrix in CVD.items())]
    pad, head, (w, h) = 12, 22, printed.size
    canvas = Image.new("RGB", (2 * w + 3 * pad, 2 * (h + head) + 3 * pad), (236, 236, 232))
    draw = ImageDraw.Draw(canvas)
    try:
        label = ImageFont.load_default(size=14)
    except TypeError:  # Pillow before 10.1 has only the bitmap font
        label = ImageFont.load_default()
    for n, (tile, text) in enumerate(tiles):
        x, y = pad + (n % 2) * (w + pad), pad + (n // 2) * (h + head + pad)
        draw.text((x, y), text, fill=(30, 30, 30), font=label)
        canvas.paste(tile, (x, y + head))
    return canvas


def empty_space(image: Image.Image, width_mm: float) -> dict[str, Any]:
    """How much of a figure as printed is empty: blank margins beyond MARGIN_MM and blank bands across it wider
    than GAP_MM, against the commonest colour of its border (the lightest of equals); and the height it would
    print at, cut to its content at the same width, with how much larger everything in it would be."""
    w, h = image.size
    border: dict[tuple, int] = {}
    for box in ((0, 0, w, 1), (0, h - 1, w, h), (0, 0, 1, h), (w - 1, 0, w, h)):
        strip = image.crop(box)
        for count, colour in strip.getcolors(strip.width * strip.height) or []:
            border[colour] = border.get(colour, 0) + count
    background = max(border, key=lambda colour: (border[colour], sum(colour)))
    red, green, blue = ImageChops.difference(image, Image.new("RGB", image.size, background)).split()
    ink = ImageChops.lighter(ImageChops.lighter(red, green), blue).point(lambda v: 255 if v > INK_TOLERANCE else 0)
    mm = width_mm / w
    record: dict[str, Any] = {"printed_mm": [round(width_mm, 1), round(h * mm, 1)]}
    if (box := ink.getbbox()) is None:
        return record | {"empty_share": 1.0}
    left, top, right, bottom = box

    def kept(blank: list[bool], before: int, after: int) -> float:
        """Pixels along one axis that hold content or spacing: all but what blank bands exceed GAP_MM by, plus
        the margins up to MARGIN_MM."""
        run, cut = 0, 0.0
        for flag in [*blank, False]:
            if flag:
                run += 1
            else:
                cut, run = cut + max(run - GAP_MM / mm, 0), 0
        return len(blank) - cut + min(before, MARGIN_MM / mm) + min(after, MARGIN_MM / mm)

    rows = [ink.crop((left, y, right, y + 1)).getbbox() is None for y in range(top, bottom)]
    columns = [ink.crop((x, top, x + 1, bottom)).getbbox() is None for x in range(left, right)]
    width, height = kept(columns, left, w - right), kept(rows, top, h - bottom)
    scale = w / width
    return record | {"empty_share": round(1 - width * height / (w * h), 2),
                     "margins_mm": [round(v * mm, 1) for v in (top, w - right, h - bottom, left)],
                     "trimmed_mm": [round(width_mm, 1), round(height * scale * mm, 1)], "trimmed_scale": round(scale, 2)}


def measure(page: Page, folder: Path, width_mm: float, settings: dict, other_mm: float | None = None) -> tuple[dict, list[str]]:
    """Write view.png and sheet.png for one page and measure it as printed; return the record and the notes.
    `other_mm` is the main text's other printed width (the page for a column figure, the column for one that
    spans the page); None in the supplement, which is not asked to save space. A figure across the page is
    also written as column.png, at the column width."""
    folder.mkdir(parents=True, exist_ok=True)
    render(page, round(width_mm / 25.4 * VIEW_DPI)).save(folder / "view.png")
    printed = render(page, round(width_mm / 25.4 * PRINT_DPI))
    sheet(printed, width_mm).save(folder / "sheet.png")
    narrower = other_mm is not None and other_mm < width_mm
    if narrower:
        render(page, round(other_mm / 25.4 * PRINT_DPI)).save(folder / "column.png")
    record: dict[str, Any] = {"page": page.page, "vector": page.vector} | empty_space(printed, width_mm)
    notes = []
    if other_mm is not None and "trimmed_mm" in record:  # a blank render has nothing to cut to
        (w, h), cut, scale = record["printed_mm"], record["trimmed_mm"][1], record["trimmed_scale"]
        if cut <= (1 - SAVING) * h or scale >= 1 + SAVING:
            notes.append(f"prints {w:g} × {h:.0f} mm and about {record['empty_share']:.0%} of that is empty (blank margins, or gaps wider than "
                         f"{GAP_MM:g} mm between its parts); cut to its content it would print {w:g} × {cut:.0f} mm"
                         + (f", with everything in it {scale:.1f} times larger" if scale >= 1.1 else ""))
    if page.vector:
        record |= vector_sizes(page, width_mm / 25.4 * 72 / page.width_pt)
        if record["min_text_pt"] is not None and other_mm is not None:
            record["min_text_pt_at"] = {"width_mm": other_mm, "pt": round(record["min_text_pt"] * other_mm / width_mm, 1)}
        elsewhere = record.get("min_text_pt_at", {}).get("pt", 0)
        if record["min_text_pt"] is None:
            notes.append("holds no text (drawn as outlines), so its size was not measured: judge it on the sheet")
        elif record["min_text_pt"] < settings["min_pt"]:
            words = ", ".join(f"“{s['text'][:30]}” {s['pt']:g} pt" for s in record["smallest_text"][:3])
            notes.append(f"has text as small as {record['min_text_pt']:g} pt printed {width_mm:g} mm wide ({words}); the minimum used is {settings['min_pt']:g} pt"
                         + (f"; across the page ({other_mm:g} mm) it would print at {elsewhere:g} pt" if not narrower and elsewhere >= settings["min_pt"] else ""))
        elif narrower and elsewhere >= settings["min_pt"]:
            notes.append(f"spans the page, and printed in one column ({other_mm:g} mm) its smallest text would still be {elsewhere:g} pt, at or above "
                         f"the {settings['min_pt']:g} pt minimum: column.png shows whether it reads at that width")
        if record["min_line_pt"] is not None and record["min_line_pt"] < settings["min_line_pt"]:
            notes.append(f"has lines as thin as {record['min_line_pt']:g} pt printed {width_mm:g} mm wide; the minimum used is {settings['min_line_pt']:g} pt")
    else:
        record |= {"pixels": list(page.pixels), "dpi": round(page.pixels[0] / (width_mm / 25.4))}
        if record["dpi"] < settings["min_dpi"]:
            notes.append(f"is {page.pixels[0]} pixels wide, {record['dpi']} dpi printed {width_mm:g} mm wide; the minimum used is {settings['min_dpi']} dpi")
    return record, notes


# ---------- commands ----------

def next_folder(folder: Path) -> Path:
    """The next attempt's folder: figures, then figures.2, figures.3 (the dashboard's numbering)."""
    match = re.fullmatch(r"(.+?)\.(\d+)", folder.name)
    base, number = (match[1], int(match[2])) if match else (folder.name, 1)
    while (candidate := folder.with_name(f"{base}.{number + 1}")).exists():
        number += 1
    return candidate


def refuse_existing(path: Path) -> None:
    if path.exists():
        typer.echo(f"{path.name} exists in {path.parent.name}; write this attempt to {next_folder(path.parent).name} "
                   "so the earlier one stays.", err=True)
        raise typer.Exit(1)


FIGURE_FOLDERS = ("", "figures", "figs", "fig", "images", "img")  # where a draft keeps images it does not link
FIGURE_FILE = re.compile(r"^(?P<supp>supp\w*?[ _.-]*)?fig(?:ure)?(?:s(?=[ _.-]))?[ _.-]*(?P<s>s)?[ _.-]*0*(?P<n>\d+)(?!\d)", re.I)


def unlinked_files(figures: list[Figure], source: Source, folders: list[Path] | None = None) -> None:
    """A figure the text captions but links no image for takes the files named for its number ("figure-3.png",
    "Fig3b.pdf", "supp_fig_S1.png") in the given folders, else beside the manuscript or in its figures folder."""
    wanting = {f.number.upper(): f for f in figures if f.kind == "figure" and not f.files and re.fullmatch(r"S?\d+", f.number)}
    if not wanting:
        return
    places = list(folders or []) or [source.path.parent / name for name in FIGURE_FOLDERS]
    for folder in places:
        found: dict[str, list[Path]] = {}
        for path in sorted(folder.iterdir()) if folder.is_dir() else []:
            match = FIGURE_FILE.match(path.stem)
            if path.is_file() and path.suffix.lower() in TRY_EXTENSIONS and match:
                key = ("S" if match["s"] or match["supp"] else "") + str(int(match["n"]))
                found.setdefault(key, []).append(path)
        for key, paths in found.items():
            if (figure := wanting.get(key)) and not figure.files:
                figure.files = [beside(p, source) for p in paths]
                figure.unlinked = True


def beside(path: Path, source: Source) -> str:
    """A found image's name relative to the manuscript, as a link would give it (absolute on another drive)."""
    try:
        return Path(os.path.relpath(path.resolve(), source.path.parent.resolve())).as_posix()
    except ValueError:
        return path.resolve().as_posix()


def find_figures(paper: Path, part: str = "main", folders: list[Path] | None = None) -> tuple[Source, list[Figure]]:
    """The display items of one document; with `folders`, or by default beside it, the images it does not link."""
    source = read_source(paper)
    figures = parse_latex(source, part) if source.kind == "latex" else parse_markdown(source, part)
    unlinked_files(figures, source, folders)
    return source, figures


READABLE = {".md", ".markdown", ".qmd", ".rmd", ".tex"}
REFERENCE_LISTS = {".bib", ".ris", ".enl", ".nbib"}


def lines_of(path: Path) -> set[str]:
    try:
        return {" ".join(l.split()) for l in path.read_text(encoding="utf-8", errors="replace").splitlines() if l.strip()}
    except OSError:
        return set()


def mostly_same(a: set[str], b: set[str]) -> bool:
    """Two texts that share most of their lines: one document, edited a little."""
    return bool(a and b) and len(a & b) / len(a | b) >= 0.6


def run_inputs(run: Path, paper: Path, given: list[Path]) -> tuple[list[Path], list[dict]]:
    """The run's other inputs beside the paper and the supplements given: Markdown and LaTeX ones to read as
    supplements, and the rest (spreadsheets, PDFs, Word files) to list as files the inventory cannot read.
    Reference lists are no supplement. Each is read where the project keeps it, else from the run's copy."""
    record = run / "run.json"
    if not record.is_file():
        raise typer.BadParameter(f"{run} holds no run.json: give the run folder runs.py start made.")
    data = json.loads(record.read_text(encoding="utf-8"))
    taken = {paper.resolve(), *(g.resolve() for g in given)}
    taken_names = {paper.name, *(g.name for g in given)}
    texts = [lines_of(p) for p in (paper, *given)]
    read, other = [], []
    for source in data.get("inputs") or []:
        original = Path(str(source.get("original") or ""))
        path = original if original.is_file() else run / str(source.get("snapshot") or "")
        if not path.is_file() or path.resolve() in taken or original.name in taken_names:
            continue
        if original.suffix.lower() in READABLE and any(mostly_same(lines_of(path), t) for t in texts):
            continue  # the manuscript itself, read under another name (a working copy given as the paper)
        suffix = original.suffix.lower()
        if suffix in REFERENCE_LISTS:
            continue
        if suffix in READABLE:
            read.append(path)
        else:
            other.append({"path": original.as_posix(), "format": suffix or "no extension"})
    return read, other


def gather(paper: Path, supplement: list[Path] | None, figures_dir: list[Path] | None,
           run: Path | None) -> tuple[list[Path], list[dict], list[tuple[Source, str]], list[Figure]]:
    """The supplements read (given, then the run's), the run's files not read, each document with its part, and
    every display item of them in order."""
    supplement, unread = list(supplement or []), []
    if run is not None:
        more, unread = run_inputs(run, paper, supplement)
        supplement += more
    sources, items = [], []
    for path, part in [(paper, "main"), *((p, "supplement") for p in supplement)]:
        source, found = find_figures(path, part, figures_dir)
        sources.append((source, part))
        items += found
    return supplement, unread, sources, items


@app.command()
def inventory(
    paper: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="The manuscript, Markdown or LaTeX")],
    output_dir: Annotated[Path, typer.Option("--output-dir", help="Where the images, figures.json and figures.md go")],
    supplement: Annotated[list[Path] | None, typer.Option("--supplement", exists=True, dir_okay=False,
                                                          help="A supplementary file, Markdown or LaTeX; repeatable")] = None,
    column_mm: Annotated[float, typer.Option(help="The venue's single-column width, mm")] = 85.0,
    page_mm: Annotated[float, typer.Option(help="The venue's full-page width, for a figure that spans the page, mm")] = 178.0,
    min_pt: Annotated[float, typer.Option(help="The smallest printed text the venue allows, pt")] = 6.0,
    min_line_pt: Annotated[float, typer.Option(help="The thinnest printed line to accept, pt")] = 0.25,
    min_dpi: Annotated[int, typer.Option(help="The lowest resolution of a raster image as printed, dpi")] = 300,
    supplement_min_pt: Annotated[float, typer.Option(help="The smallest text accepted in a supplementary figure, pt")] = 5.0,
    supplement_min_dpi: Annotated[int, typer.Option(help="The lowest resolution accepted in a supplementary figure, dpi")] = 150,
    table_pt: Annotated[float, typer.Option(help="The font size tables are printed at, pt")] = 8.0,
    max_rows: Annotated[int, typer.Option(help="Rows above which a main-text table is noted as long")] = 30,
    figures_dir: Annotated[list[Path] | None, typer.Option("--figures-dir", exists=True, file_okay=False,
                                                           help="A folder of figure images the text does not link, named by number (figure-3.png); repeatable. Default: beside the manuscript and its figures/ folder")] = None,
    run: Annotated[Path | None, typer.Option("--run", exists=True, file_okay=False,
                                             help="The run folder: every other Markdown or LaTeX input of the run is read as a supplement, and its other files (spreadsheets, PDFs) are listed as not read")] = None,
) -> None:
    """Find every figure and table in the paper and its supplement, render each figure as printed, measure it,
    measure each table, and list their citations."""
    refuse_existing(output_dir / "figures.json")
    supplement, unread, sources, items = gather(paper, supplement, figures_dir, run)
    settings = {"column_mm": column_mm, "page_mm": page_mm, "min_pt": min_pt, "min_line_pt": min_line_pt, "min_dpi": min_dpi,
                "supplement_min_pt": supplement_min_pt, "supplement_min_dpi": supplement_min_dpi, "table_pt": table_pt, "max_rows": max_rows}
    looser = settings | {"min_pt": supplement_min_pt, "min_dpi": supplement_min_dpi}
    cites = sorted((c for source, part in sources for c in citations(source, items, part)), key=lambda c: (c["part"] != "main", c["offset"]))
    records, notes = [], citation_problems(items, cites, pointed_items(sources, items))
    by_name = {source.path.name: source for source, _ in sources}
    for item in items:
        source = by_name[item.source]
        supp = item.part == "supplement"
        own = [c for c in cites if c["id"] == item.id]
        record = {"id": item.id, "kind": item.kind, "part": item.part, "label": item.labels[0] if item.labels else "",
                  "caption": item.caption, "where": source.where(item.start),
                  "cited": [{k: c[k] for k in ("section", "where", "in_caption_of", "part")} for c in own]}
        if item.kind == "table":
            measured, problems = table_notes(item, settings)
            record |= measured
            notes += [{"check": "table", "figure": item.id, "note": f"{item.id} {p}."} for p in problems]
            records.append(record)
            continue
        width_mm = page_mm if item.wide or supp else column_mm
        other_mm = None if supp else column_mm if item.wide else page_mm
        files = []
        if not item.files:
            notes.append({"check": "file", "figure": item.id,
                          "note": f"{item.id} has a caption but no image in the manuscript, so there is nothing to render: review the caption, and say that the image is missing."})
        elif item.unlinked:
            notes.append({"check": "file", "figure": item.id,
                          "note": f"{item.id} is not linked from the manuscript; its image was read from {', '.join(item.files)}, found by its name: check that it is the figure meant."})
        for name in item.files:
            path = resolve(name, source)
            pages, problem = pages_of(path, output_dir) if path else ([], "was not found")
            if problem:
                files.append({"path": name, "problem": problem})
                notes.append({"check": "file", "figure": item.id, "note": f"{item.id}: {name} {problem}."})
            for page in pages:
                folder = output_dir / item.slug / (path.stem if len(item.files) > 1 else "") / (f"page-{page.page}" if len(pages) > 1 else "")
                measured, problems = measure(page, folder, width_mm, looser if supp else settings, other_mm)
                at = f"{name}, page {page.page}" if len(pages) > 1 else name
                notes += [{"check": "size", "figure": item.id, "note": f"{item.id}: {at} {p}."} for p in problems]
                files.append({"path": name, **measured, "view": (folder / "view.png").relative_to(output_dir).as_posix(),
                              "sheet": (folder / "sheet.png").relative_to(output_dir).as_posix()}
                             | ({"column": (folder / "column.png").relative_to(output_dir).as_posix()} if (folder / "column.png").is_file() else {}))
        records.append(record | {"printed_mm": width_mm, "files": files,
                                 "printed_width": "page (supplement)" if supp else "page (figure*)" if item.wide else "column"})
    for other in unread:
        notes.append({"check": "file", "figure": None,
                      "note": f"{other['path']} is one of the run's supplementary files, a {other['format']} file this "
                              "inventory does not read: open it and review its figures and tables by hand."})
    for leftover in output_dir.glob("*.from-eps.pdf"):
        leftover.unlink()
    document = {"paper": str(paper), "supplements": [str(p) for p in supplement], "not_read": unread,
                "settings": settings, "items": records, "findings": notes}
    output_dir.mkdir(parents=True, exist_ok=True)
    (output_dir / "figures.json").write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (output_dir / "figures.md").write_text(markdown(document), encoding="utf-8")
    count = lambda kind, part: sum(r["kind"] == kind and r["part"] == part for r in records)
    typer.echo(json.dumps({"output_dir": str(output_dir.resolve()), "figures": count("figure", "main"), "tables": count("table", "main"),
                           "supplementary_figures": count("figure", "supplement"), "supplementary_tables": count("table", "supplement"),
                           "notes": len(notes)}, indent=2))


def markdown(document: dict) -> str:
    s = document["settings"]
    lines = [f"# Figures and tables of {Path(document['paper']).name}" + (" and its supplement" if document["supplements"] else ""), "",
             f"Main-text figures measured printed {s['column_mm']:g} mm wide (one column; {s['page_mm']:g} mm for a figure that spans the page), "
             f"against {s['min_pt']:g} pt text, {s['min_line_pt']:g} pt lines and {s['min_dpi']} dpi; supplementary figures at the page width "
             f"against {s['supplement_min_pt']:g} pt and {s['supplement_min_dpi']} dpi. Tables measured at {s['table_pt']:g} pt. Open each sheet: "
             "it is the figure at its printed size, in greyscale and under red-green colour blindness. Every note is a place to look.", ""]
    for part, title in (("main", "Main text"), ("supplement", "Supplement")):
        mine = [r for r in document["items"] if r["part"] == part]
        if not mine:
            continue
        lines += [f"## {title}", ""]
        for r in mine:
            lines += [f"### {r['id']}" + (f" ({r['label']})" if r["label"] else ""), "", f"- Where: {r['where']}",
                      f"- Caption: {' '.join(r['caption'].split()) or '(none found)'}"]
            if r["kind"] == "table":
                if "natural_mm" in r:
                    lines.append(f"- {r['columns']} columns, {r['rows']} rows; about {r['natural_mm']} mm wide at {s['table_pt']:g} pt unwrapped, "
                                 f"{r['wrapped_mm']} mm with every column wrapped; fits: {r['fits']}")
            else:
                lines.append(f"- Printed {r['printed_mm']:g} mm wide" + ("" if r["files"] else "; no image file"))
                for f in r["files"]:
                    if "problem" in f:
                        lines.append(f"- {f['path']}: {f['problem']}")
                        continue
                    size = (f"smallest text {f['min_text_pt']:g} pt" if f.get("min_text_pt") else "no vector text") if f["vector"] \
                        else f"{f['dpi']} dpi as printed"
                    line = f"; thinnest line {f['min_line_pt']:g} pt" if f.get("min_line_pt") is not None else ""
                    space = f"; prints {f['printed_mm'][0]:g} × {f['printed_mm'][1]:.0f} mm, {f['empty_share']:.0%} of it empty"
                    at = f"; {f['min_text_pt_at']['pt']:g} pt at {f['min_text_pt_at']['width_mm']:g} mm" if f.get("min_text_pt_at") else ""
                    column = f", [in one column]({f['column']})" if f.get("column") else ""
                    lines.append(f"- {f['path']}" + (f" page {f['page']}" if f["page"] > 1 else "")
                                 + f": {size}{at}{line}{space}. [sheet]({f['sheet']}), [view]({f['view']}){column}")
            body = [c for c in r["cited"] if not c["in_caption_of"]]
            main_cites = [c for c in body if c["part"] == "main"]
            lines.append(f"- Cited {len(main_cites)} times in the main text" + (f", first in {main_cites[0]['section']} ({main_cites[0]['where']})" if main_cites else "")
                         + (f"; {len(body) - len(main_cites)} times in the supplement" if len(body) > len(main_cites) else ""))
            lines += [f"- Note: {n['note']}" for n in document["findings"] if n["figure"] == r["id"]] + [""]
    if other := [n for n in document["findings"] if n["figure"] is not None and n["figure"] not in {r["id"] for r in document["items"]}]:
        lines += ["## Citations of items that do not exist", ""] + [f"- {n['note']}" for n in other] + [""]
    if unread := [n for n in document["findings"] if n["figure"] is None]:
        lines += ["## Supplementary files not read", ""] + [f"- {n['note']}" for n in unread] + [""]
    return "\n".join(lines)


@app.command()
def workspace(
    paper: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="The manuscript the seat reads")],
    into: Annotated[Path, typer.Option("--into", help="The seat workspace's figures folder")],
    width: Annotated[int, typer.Option(help="Width of each image, pixels")] = 1600,
    figures_dir: Annotated[list[Path] | None, typer.Option("--figures-dir", exists=True, file_okay=False,
                                                           help="A folder of figure images the text does not link, named by number (figure-3.png); repeatable. Default: beside the manuscript and its figures/ folder")] = None,
) -> None:
    """Put the figures in a simulated referee's or reader's workspace: a PNG per figure (per file or page of a
    multi-part one) and index.md with each figure's number, caption and images. No measurement, no note."""
    refuse_existing(into / "index.md")
    into.mkdir(parents=True, exist_ok=True)
    source, figures = find_figures(paper, folders=figures_dir)
    lines = ["# Figures", "", "Each figure of the manuscript as an image. Open one when your reading reaches it, as you would look at it on the page.", ""]
    for figure in (f for f in figures if f.kind == "figure"):
        names = []
        for n, name in enumerate(figure.files, 1):
            path = resolve(name, source)
            for page in (pages_of(path, into)[0] if path else []):
                stem = figure.slug + (f"-{n}" if len(figure.files) > 1 else "") + (f"-p{page.page}" if page.page > 1 else "")
                target, again = into / f"{stem}.png", 1
                while target.exists():  # two items the manuscript numbers alike never share one image
                    again += 1
                    target = into / f"{stem}-{again}.png"
                render(page, width if page.vector else min(width, page.pixels[0])).save(target)
                names.append(target.name)
        lines.append(f"- **{figure.id}**: " + (", ".join(f"`{n}`" for n in names) or "(no image)") + (f". {' '.join(figure.caption.split())}" if figure.caption else ""))
    for leftover in into.glob("*.from-eps.pdf"):
        leftover.unlink()
    (into / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    typer.echo(json.dumps({"into": str(into.resolve()), "images": sorted(p.name for p in into.glob("*.png"))}, indent=2))


CODE_SUFFIXES = {".py", ".r", ".rmd", ".qmd", ".ipynb", ".jl", ".m", ".js", ".ts", ".sh", ".gp", ".plt", ".do", ".sas", ".vl", ".vg"}
CODE_SKIP = {".git", ".venv", "venv", "node_modules", "__pycache__", ".worktrees", ".ipynb_checkpoints"}


def code_files(folders: list[Path]) -> dict[Path, str]:
    """The text of every code file under the folders (notebooks and Vega specs included), up to 5 MB each."""
    texts: dict[Path, str] = {}
    for folder in folders:
        for path in sorted(folder.rglob("*")):
            name = path.name.lower()
            if (path.suffix.lower() in CODE_SUFFIXES or name.endswith((".vl.json", ".vg.json"))) and path.is_file() \
                    and not CODE_SKIP & set(path.relative_to(folder).parts):
                try:
                    if path.stat().st_size <= 5 * 1024 * 1024:
                        texts[path] = path.read_text(encoding="utf-8", errors="replace")
                except OSError:
                    continue
    return texts


def drawn_by(files: list[Path], texts: dict[Path, str]) -> list[str]:
    """The code files that name one of a figure's files: by its file name, or by its stem when the stem is
    distinctive (eight characters or more), since a script often adds the extension when it saves."""
    names = {p.name for p in files} | {p.stem for p in files if len(p.stem) >= 8}
    return sorted(code.as_posix() for code, text in texts.items() if any(n in text for n in names))


def tiff(image: Image.Image, target: Path, dpi: float) -> None:
    image.save(target, format="TIFF", compression="tiff_lzw", dpi=(dpi, dpi))


@app.command()
def export(
    paper: Annotated[Path, typer.Argument(exists=True, dir_okay=False, help="The manuscript, Markdown or LaTeX: the version to submit")],
    into: Annotated[Path, typer.Option("--into", help="The export folder, e.g. RUN/manuscript-figures/export")],
    supplement: Annotated[list[Path] | None, typer.Option("--supplement", exists=True, dir_okay=False,
                                                          help="A supplementary file, Markdown or LaTeX; repeatable")] = None,
    figures_dir: Annotated[list[Path] | None, typer.Option("--figures-dir", exists=True, file_okay=False,
                                                           help="A folder of figure images the text does not link, named by number; repeatable")] = None,
    run: Annotated[Path | None, typer.Option("--run", exists=True, file_okay=False,
                                             help="The run folder: its other Markdown or LaTeX inputs are exported as supplements")] = None,
    code: Annotated[list[Path] | None, typer.Option("--code", exists=True, file_okay=False,
                                                    help="A folder of the project's code; each figure lists the files that name it; repeatable")] = None,
    proposed: Annotated[Path | None, typer.Option("--proposed", exists=True, file_okay=False,
                                                  help="The redrawn drafts' folder (RUN/manuscript-figures/proposed): each figure's own folder is copied beside it")] = None,
    column_mm: Annotated[float, typer.Option(help="The venue's single-column width, mm")] = 85.0,
    page_mm: Annotated[float, typer.Option(help="The venue's full-page width, mm")] = 178.0,
    dpi: Annotated[int, typer.Option(help="The resolution a drawn (vector) figure is written at as TIFF, dpi")] = 600,
    min_dpi: Annotated[int, typer.Option(help="The lowest resolution of a main-text raster as printed, dpi")] = 300,
    supplement_min_dpi: Annotated[int, typer.Option(help="The lowest resolution of a supplementary raster as printed, dpi")] = 150,
) -> None:
    """Write the files to submit, one folder per figure and table: each figure's own files unchanged, a TIFF at
    its printed width, its caption, and the code that names it; each table as CSV with its caption."""
    refuse_existing(into / "export.json")
    supplement, unread, sources, items = gather(paper, supplement, figures_dir, run)
    texts = code_files(list(code or []))
    by_name = {source.path.name: source for source, _ in sources}
    records, problems = [], []
    for item in items:
        source = by_name[item.source]
        supp = item.part == "supplement"
        folder = into / item.part / item.slug
        folder.mkdir(parents=True, exist_ok=True)
        caption = " ".join(item.caption.split())
        (folder / "caption.md").write_text(f"{item.id}\n\n{caption or '(no caption found)'}\n", encoding="utf-8")
        record: dict[str, Any] = {"id": item.id, "kind": item.kind, "part": item.part, "folder": folder.relative_to(into).as_posix(),
                                  "caption": "caption.md", "files": []}
        if item.kind == "table":
            import csv

            if item.cells:
                with (folder / f"{item.slug}.csv").open("w", encoding="utf-8", newline="") as handle:
                    csv.writer(handle).writerows([[cell_text(c) for c in row] for row in item.cells])
                record["files"].append({"file": f"{item.slug}.csv", "from": "the table's cells"})
            else:
                problems.append({"figure": item.id, "note": f"{item.id}: its cells could not be read, so no CSV was written: export it from its source."})
            records.append(record)
            continue
        width_mm = page_mm if item.wide or supp else column_mm
        floor = supplement_min_dpi if supp else min_dpi
        record["printed_mm"] = width_mm
        found = []
        if not item.files:
            problems.append({"figure": item.id, "note": f"{item.id} has a caption but no image file: there is nothing to export."})
        for n, name in enumerate(item.files, 1):
            path = resolve(name, source)
            if path is None:
                problems.append({"figure": item.id, "note": f"{item.id}: {name} was not found."})
                continue
            found.append(path)
            stem = item.slug + (f"-{n}" if len(item.files) > 1 else "")
            original = folder / f"{stem}{path.suffix.lower()}"
            shutil.copy2(path, original)
            entry: dict[str, Any] = {"file": original.name, "from": name, "vector": path.suffix.lower() in VECTOR | POSTSCRIPT}
            pages, problem = pages_of(path, into)
            if problem:
                problems.append({"figure": item.id, "note": f"{item.id}: {name} {problem}; it was copied, not converted."})
            for page in pages:
                target = folder / f"{stem}{f'-p{page.page}' if len(pages) > 1 else ''}.tif"
                if page.vector:
                    tiff(render(page, round(width_mm / 25.4 * dpi)), target, dpi)
                    printed = dpi
                else:
                    printed = round(page.pixels[0] / (width_mm / 25.4))
                    if path.suffix.lower() not in {".tif", ".tiff"}:
                        tiff(render(page, page.pixels[0]), target, printed)  # never enlarged: more pixels add no detail
                    else:
                        target = original
                    if printed < floor:
                        problems.append({"figure": item.id, "note": f"{item.id}: {name} is {page.pixels[0]} pixels wide, {printed} dpi printed "
                                                                    f"{width_mm:g} mm wide; the minimum used is {floor} dpi: export it again from its "
                                                                    "source at a higher resolution, or as a vector (PDF, SVG or EPS)."})
                entry.setdefault("tiff", []).append({"file": target.name, "dpi": printed} | ({"page": page.page} if len(pages) > 1 else {}))
            record["files"].append(entry)
        if texts:
            record["drawn_by"] = drawn_by(found, texts)
        if proposed is not None and (draft := proposed / item.slug).is_dir():
            shutil.copytree(draft, folder / "proposed", dirs_exist_ok=True)
            record["proposed"] = sorted(p.relative_to(folder).as_posix() for p in (folder / "proposed").rglob("*") if p.is_file())
        records.append(record)
    for leftover in into.glob("*.from-eps.pdf"):
        leftover.unlink()
    document = {"paper": str(paper), "supplements": [str(p) for p in supplement], "not_exported": unread,
                "settings": {"column_mm": column_mm, "page_mm": page_mm, "dpi": dpi, "min_dpi": min_dpi,
                             "supplement_min_dpi": supplement_min_dpi},
                "items": records, "problems": problems}
    into.mkdir(parents=True, exist_ok=True)
    (into / "export.json").write_text(json.dumps(document, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    (into / "README.md").write_text(export_markdown(document), encoding="utf-8")
    typer.echo(json.dumps({"into": str(into.resolve()), "figures": sum(r["kind"] != "table" for r in records),
                           "tables": sum(r["kind"] == "table" for r in records), "problems": len(problems)}, indent=2))


def export_markdown(document: dict) -> str:
    s = document["settings"]
    lines = [f"# Figures and tables of {Path(document['paper']).name}, to submit", "",
             "One folder per figure and table, main text under `main/` and the supplement under `supplement/`. Each figure's "
             "own files are copied unchanged (send a vector file, PDF, SVG or EPS, where the journal takes one), with a TIFF at "
             f"its printed width ({s['column_mm']:g} mm for a column, {s['page_mm']:g} mm across the page; drawn figures at "
             f"{s['dpi']} dpi) and its caption in `caption.md`. Each table is a CSV with its caption.", ""]
    if document["problems"]:
        lines += ["## Before you send them", ""] + [f"- {p['note']}" for p in document["problems"]] + [""]
    for part, title in (("main", "Main text"), ("supplement", "Supplement")):
        mine = [r for r in document["items"] if r["part"] == part]
        if not mine:
            continue
        lines += [f"## {title}", ""]
        for r in mine:
            files = []
            for f in r["files"]:
                files.append(f"`{f['file']}`" + "".join(f", `{t['file']}` ({t['dpi']} dpi)" for t in f.get("tiff", []) if t["file"] != f["file"]))
            line = f"- **{r['id']}** (`{r['folder']}/`): " + ("; ".join(files) or "no file")
            if r.get("drawn_by"):
                line += "; drawn by " + ", ".join(f"`{c}`" for c in r["drawn_by"])
            elif "drawn_by" in r:
                line += "; no code found that names it"
            if r.get("proposed"):
                line += f"; a redrawn draft in `{r['folder']}/proposed/`, the authors' to take or leave"
            lines.append(line)
        lines.append("")
    if document["not_exported"]:
        lines += ["## Supplementary files not exported", ""] + [f"- {o['path']} ({o['format']}): send it as it is, after reviewing it by hand."
                                                               for o in document["not_exported"]] + [""]
    return "\n".join(lines)


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on every platform, a Windows console included
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    app()
