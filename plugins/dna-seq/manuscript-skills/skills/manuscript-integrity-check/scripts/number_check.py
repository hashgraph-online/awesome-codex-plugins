# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "pydantic>=2.6"]
# ///
"""Deterministic number and statistics checks for a manuscript (Markdown, LaTeX or plain text).

Five checks. Each reports candidates for the authors to verify, with the arithmetic shown:

1. **Number ledger.** A named quantity stated with values that disagree between sections: a sample size
   ("412 participants", "patients (n = 412)", a table header "All participants (n = 421)") or a headline
   metric ("AUROC 0.87") in the Abstract, Methods, Results, tables and Conclusions. Values are compared only
   when the words around them can name the same population ("15 plasma samples" and "40 tissue samples" are two);
   a noun stated with many values around which the words name different populations is listed last, as
   information to look at, never as a conflict. A named sample (a test, an instrument, a group written as a term
   of its own: "test-retest (n = 122)", a table row "Test retest | Total (n = 122)") given two sizes is listed.
   So is a small group counted two ways, in words or digits ("the seven donors", "eight selected donors"), and a
   total whose parts in the same or the next sentence do not add up ("116 clones. 52 of these ... and 63 ...").
2. **GRIM and GRIMMER.** A mean, and its SD, of integer-valued data (Likert ratings, counts) that no set of
   n whole numbers can produce at the reported precision; a percentage of n that is no whole count.
   Applied only where the text gives n and names integer data, or with --assume-integer.
3. **Statcheck-style recomputation.** The p-value implied by a reported t, F, chi-square, r or z
   statistic and its degrees of freedom, allowing for the rounding of both ("F(2, 1728)" or "F(2 1728)"; an r with
   no df takes df = n − 2 from the n its sentence, paragraph or table gives). An inconsistency is "gross"
   when it changes significance at the stated alpha (default 0.05). An R² with its p is read too (with one predictor
   |r| = √R²), and says when the values fit r and not R²; so is one p beside "k of n" in two or more groups, for the
   groups as printed and for each pooling of neighbours.
4. **Table arithmetic.** A column total, in a "Total" row or in a sentence that cites the table ("across 19
   versions"), against the sum of the column's cells, allowing for their rounding; and a "mean ± SEM" column
   against its SD column divided by the square root of the row's n.
5. **Estimates and intervals.** An estimate printed outside its own confidence or credible interval ("OR 1.20, 95% CI
   0.78 to 0.88"), in a sentence, one table cell or two neighbouring columns, allowing for rounding.

A calculator cannot know whether a number is exact or rounded, which data are integers, or which n a mean
was computed over. Every finding is a candidate, never a verdict. A statement that looks like a test
result or an integer mean but cannot be parsed is skipped and counted as not assessed, never passed.

Covered by scan.py instead: percentages stated beside their counts ("12 of 40 (30%)") and Abstract
figures that never reappear in the body.

Statistics use only the standard library: math.erfc for z, and the regularised incomplete beta (t, F, r)
and gamma (chi-square) functions computed by continued fractions. No scipy.

    uv run --script number_check.py PAPER.md
    uv run --script number_check.py PAPER.tex --alpha 0.01 --json numbers.json --md numbers.md
    uv run --script number_check.py PAPER.md --assume-integer     # GRIM every mean that states its n
    uv run --script number_check.py p-r 0.901 --n 10              # the p of a correlation; with --squared, of an R²
    uv run --script number_check.py p-r 0.901 --p 0.0004          # which n fits, read as r and as R²
    uv run --script number_check.py p-table 1/11 2/26 3/13 --p 0.153   # k/n per group: usual tests, every pooling

Exit codes: 0 no major or minor candidate (informational ones, such as adjusted p-values, may remain); 1 at least
one major or minor candidate (read each in context); 2 usage error.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import sys
from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path
from typing import Annotated, Optional

import typer
from pydantic import BaseModel

app = typer.Typer(add_completion=False, no_args_is_help=True)


class Severity(str, Enum):  # the same tiers as scan.py; this script never emits a blocker
    blocker = "blocker"
    major = "major"
    minor = "minor"
    info = "info"


class Finding(BaseModel):
    check: str  # ledger | grim | grimmer | percent-of-n | table-percent | table-total | sem-sd | statcheck | constant | named-sample
    #          | group-size | parts | interval
    severity: Severity
    line: Optional[int] = None
    excerpt: str = ""
    message: str
    arithmetic: str = ""
    suggestion: str = ""
    section: Optional[str] = None  # where a reader finds it: "Results", "Table 1, row Women"
    quote: str = ""  # the sentence or table row as written, shortened with [...] around the number
    quote_span: Optional[tuple[int, int]] = None  # where the number sits inside `quote`
    # Numbers that disagree are fixed now, while the analysis is open (references/author-priorities.md).
    stage: str = "now"


class Skipped(BaseModel):
    line: Optional[int] = None
    excerpt: str = ""
    reason: str
    section: Optional[str] = None


class CheckSummary(BaseModel):
    assessed: int = 0  # statements the check could evaluate
    consistent: int = 0
    candidates: int = 0  # inconsistent: a finding was written
    not_informative: int = 0  # evaluated, but the precision and n make every value possible
    not_assessed: list[Skipped] = []


class StatResult(BaseModel):
    line: Optional[int]
    excerpt: str
    test: str
    df: list[float]
    statistic: str
    reported_p: str
    p_two_tailed: tuple[float, float]
    p_one_tailed: Optional[tuple[float, float]] = None
    status: str  # consistent | consistent-one-tailed | inconsistent | gross | adjusted?
    note: str = ""


class Mention(BaseModel):
    key: str
    value: str
    line: Optional[int]
    section: str
    excerpt: str


class NumbersReport(BaseModel):
    path: str
    sha256: str
    alpha: float
    alpha_source: str
    findings: list[Finding]
    checks: dict[str, CheckSummary]
    statistics: list[StatResult]
    ledger: dict[str, list[Mention]]


# --------------------------------------------------------------------------------------------------
# Distributions (standard library only)
# --------------------------------------------------------------------------------------------------

_TINY = 1e-300


def _beta_cf(a: float, b: float, x: float) -> float:
    """Continued fraction for the incomplete beta function (modified Lentz evaluation)."""
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1.0)
    d = 1.0 / (d if abs(d) > _TINY else _TINY)
    h = d
    for m in range(1, 5000):
        for numerator in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
                          -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1.0 + numerator * d
            d = 1.0 / (d if abs(d) > _TINY else _TINY)
            c = 1.0 + numerator / c
            c = c if abs(c) > _TINY else _TINY
            h *= d * c
        if abs(d * c - 1.0) < 1e-15:
            break
    return h


def betainc(a: float, b: float, x: float) -> float:
    """Regularised incomplete beta function I_x(a, b)."""
    if x <= 0.0:
        return 0.0
    if x >= 1.0:
        return 1.0
    log_front = (math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x))
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(log_front) * _beta_cf(a, b, x) / a
    return 1.0 - math.exp(log_front) * _beta_cf(b, a, 1.0 - x) / b


def gammaincc(a: float, x: float) -> float:
    """Regularised upper incomplete gamma function Q(a, x)."""
    if x <= 0.0:
        return 1.0
    log_front = -x + a * math.log(x) - math.lgamma(a)
    if x < a + 1.0:  # series for P(a, x)
        term = total = 1.0 / a
        ap = a
        for _ in range(10000):
            ap += 1.0
            term *= x / ap
            total += term
            if abs(term) < abs(total) * 1e-16:
                break
        return max(0.0, 1.0 - total * math.exp(log_front))
    b = x + 1.0 - a  # continued fraction for Q(a, x)
    c, d = 1.0 / _TINY, 1.0 / b
    h = d
    for i in range(1, 10000):
        an = -i * (i - a)
        b += 2.0
        d = an * d + b
        d = 1.0 / (d if abs(d) > _TINY else _TINY)
        c = b + an / c
        c = c if abs(c) > _TINY else _TINY
        h *= d * c
        if abs(d * c - 1.0) < 1e-15:
            break
    return math.exp(log_front) * h


def p_z(z: float) -> float:
    """Two-tailed p for a standard normal statistic."""
    return math.erfc(abs(z) / math.sqrt(2.0))


def p_t(t: float, df: float) -> float:
    """Two-tailed p for Student's t."""
    return betainc(df / 2.0, 0.5, df / (df + t * t))


def p_f(f: float, df1: float, df2: float) -> float:
    """Upper-tail p for F(df1, df2)."""
    if f <= 0:
        return 1.0
    return betainc(df2 / 2.0, df1 / 2.0, df2 / (df2 + df1 * f))


def p_chi2(x: float, df: float) -> float:
    """Upper-tail p for chi-square(df)."""
    return gammaincc(df / 2.0, x / 2.0)


def p_r(r: float, df: float) -> float:
    """Two-tailed p for a Pearson correlation with df = n - 2 (through its t statistic)."""
    if abs(r) >= 1.0:
        return 0.0
    return p_t(r * math.sqrt(df / (1.0 - r * r)), df)


def group_tests(groups: list[tuple[int, int]]) -> dict[str, float]:
    """The usual p-values for k of n in two or more groups: Pearson's chi-square, Fisher's exact test (two-sided; for
    two groups each one-sided value too) and, for three or more groups in order, the trend test."""
    events, total = sum(k for k, _ in groups), sum(n for _, n in groups)
    if not 0 < events < total:
        return {}
    rate = events / total
    out = {"Pearson chi-square": p_chi2(sum((k - n * rate) ** 2 / (n * rate * (1 - rate)) for k, n in groups),
                                        len(groups) - 1)}

    def log_choose(n: int, k: int) -> float:
        return math.lgamma(n + 1) - math.lgamma(k + 1) - math.lgamma(n - k + 1)

    whole = log_choose(total, events)
    observed = sum(log_choose(n, k) for k, n in groups) - whole
    if math.prod(min(n, events) + 1 for _, n in groups[:-1]) <= 200_000:
        exact = 0.0
        tables = [(0, 0.0)]
        for i, (_, n) in enumerate(groups):
            if i < len(groups) - 1:
                tables = [(used + k, logp + log_choose(n, k)) for used, logp in tables
                          for k in range(min(n, events - used) + 1)]
            else:
                exact = sum(math.exp(logp + log_choose(n, events - used) - whole) for used, logp in tables
                            if events - used <= n
                            and logp + log_choose(n, events - used) - whole <= observed + 1e-7)
        out["Fisher exact, two-sided"] = min(1.0, exact)
    if len(groups) == 2:
        (a, n1), (_, n2) = groups
        chance = {k: math.exp(log_choose(n1, k) + log_choose(n2, events - k) - whole)
                  for k in range(max(0, events - n2), min(n1, events) + 1)}
        out["Fisher exact, one-sided"] = min(1.0, min(sum(p for k, p in chance.items() if k >= a),
                                                      sum(p for k, p in chance.items() if k <= a)))
    else:
        mean = sum(i * n for i, (_, n) in enumerate(groups)) / total
        spread = sum(n * (i - mean) ** 2 for i, (_, n) in enumerate(groups))
        out["trend across the groups"] = p_z(sum(k * (i - mean) for i, (k, _) in enumerate(groups))
                                             / math.sqrt(rate * (1 - rate) * spread))
    return out


def poolings(groups: list[tuple[int, int]]) -> list[tuple[str, list[tuple[int, int]]]]:
    """The groups as printed, then every way to join neighbouring groups into two or more."""
    out = [("the groups as printed", groups)]
    k = len(groups)
    for mask in range(1, 2 ** (k - 1)):  # a set bit joins group i to group i + 1
        joined = [[groups[0]]]
        for i in range(1, k):
            joined[-1].append(groups[i]) if mask >> (i - 1) & 1 else joined.append([groups[i]])
        if len(joined) < 2:
            continue
        pooled = [(sum(x for x, _ in g), sum(n for _, n in g)) for g in joined]
        out.append((" against ".join(f"{x} of {n}" for x, n in pooled), pooled))
    return out


def fitting_n(value: float, half: float, reported: tuple[float, float], squared: bool, top: int = 500) -> list[int]:
    """Every n from 4 to `top` at which a correlation of `value` (its square when `squared`), within its rounding,
    has a p in the reported range."""
    lo, hi = max(0.0, value - half), min(1.0, value + half)
    if squared:
        lo, hi = math.sqrt(lo), math.sqrt(hi)
    return [n for n in range(4, top + 1) if _overlaps(reported, (p_r(hi, n - 2), p_r(lo, n - 2)))]


# --------------------------------------------------------------------------------------------------
# Reading the manuscript
# --------------------------------------------------------------------------------------------------

NUM = r"(?:\d+(?:\.\d+)?|\.\d+)"
INT = r"(?:\d{1,3}(?:,\d{3})+|\d+)"

SECTION_NAMES = [
    ("abstract", r"abstract|summary|author summary|significance(?: statement)?|key points"),
    ("introduction", r"introduction|background"),
    ("methods", r"(?:materials? and |patients and |subjects and |participants and )?methods?(?: and materials)?|"
                r"online methods|star methods|methodology|study design|experimental (?:procedures|design)|"
                r"statistical analys[ie]s|participants|data(?: collection| sources)?|implementation"),
    ("results", r"results(?: and discussion)?|findings|evaluation|benchmarks?"),
    ("discussion", r"discussion|limitations"),
    ("conclusion", r"conclusions?|concluding remarks"),
    ("references", r"references|bibliography|literature cited|works cited"),
    ("supplement", r"supplementary.*|supporting information|appendi(?:x|ces).*"),
    ("back", r"acknowledge?ments?|funding|declarations?|competing interests?|conflicts? of interest|"
             r"author contributions?|data availability|code availability|availability.*|ethics.*"),
]
_SECTION_RES = [(label, re.compile(rf"^(?:[\dIVX]+[.)]?\s*)?(?:{pattern})\s*:?$", re.IGNORECASE))
                for label, pattern in SECTION_NAMES]
HEADLINE = {"abstract", "conclusion"}
TOTAL_SECTIONS = {"abstract", "methods", "table", "conclusion"}  # where a study states its sample size
UNCHECKED = {"references", "back"}

MD_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
BOLD_HEADING = re.compile(r"^\*\*([^*]{2,60})\*\*\s*:?\s*$")
TEX_HEADING = re.compile(r"\\(section|subsection|subsubsection|paragraph)\*?\s*(?:\[[^\]]*\])?\s*"
                         r"\{((?:[^{}]|\{[^{}]*\})*)\}")
TEX_LEVEL = {"section": 1, "subsection": 2, "subsubsection": 3, "paragraph": 4}
TABLE_CAPTION = re.compile(r"^\W{0,3}(?:table|tab\.)\s+([A-Z]?\d+[A-Za-z]?|[IVX]+)\b", re.IGNORECASE)

_SUPERSCRIPTS = str.maketrans("⁰¹²³⁴⁵⁶⁷⁸⁹⁻", "0123456789-")


def _canonical(title: str) -> Optional[str]:
    title = re.sub(r"[*_`]|\\[a-z]+\{|[{}]", "", title).strip()
    for label, rx in _SECTION_RES:
        if rx.match(title):
            return label
    return None


def _tex_comment_free(line: str) -> str:
    """The line up to its first unescaped %."""
    i = 0
    while i < len(line):
        if line[i] == "\\":
            i += 2
            continue
        if line[i] == "%":
            return line[:i]
        i += 1
    return line


TEX_SUBS = [
    (re.compile(r"\\%"), "%"), (re.compile(r"\\pm(?![a-zA-Z])"), "±"), (re.compile(r"\\(?:times|cdot)(?![a-zA-Z])"), "×"),
    (re.compile(r"\\chi\s*\^\s*\{?\s*2\s*\}?"), "χ2"), (re.compile(r"\\chi(?![a-zA-Z])"), "χ"),
    (re.compile(r"\\leq?(?![a-zA-Z])|\\leqslant"), "≤"), (re.compile(r"\\geq?(?![a-zA-Z])|\\geqslant"), "≥"),
    (re.compile(r"\\textless(?![a-zA-Z])"), "<"), (re.compile(r"\\textgreater(?![a-zA-Z])"), ">"),
    (re.compile(r"\\alpha(?![a-zA-Z])"), "α"), (re.compile(r"\\approx(?![a-zA-Z])"), "≈"),
    (re.compile(r"\\(?:textit|emph|mathit|mathrm|textrm|text|textbf|mathbf|mbox|textsf|mathsf|textup|textnormal)"
                r"\s*\{([^{}]*)\}"), r"\1"),
    (re.compile(r"\\multicolumn\{[^{}]*\}\{[^{}]*\}\{([^{}]*)\}"), r"\1"),
    (re.compile(r"\^\s*\{\s*([-−]?\s*\d+)\s*\}"), r"^\1"), (re.compile(r"_\s*\{([^{}]*)\}"), r"\1"),
    (re.compile(r"\\[,;:! ]"), " "), (re.compile(r"(?<!\\)~"), " "), (re.compile(r"(?<!\\)\$"), ""),
    (re.compile(r"\{,\}"), ","), (re.compile(r"---?"), "–"),
    (re.compile(r"\\(?:hline|toprule|midrule|bottomrule|cmidrule(?:\([^)]*\))?\{[^}]*\})"), " "),
]
MD_SUBS = [
    (re.compile(r"<sup>\s*([^<]*?)\s*</sup>"), r"^\1"), (re.compile(r"</?(?:sub|em|i|b|strong)>"), ""),
    (re.compile(r"(?<![\w*])\*{1,2}([^*\n]{1,60}?)\*{1,2}(?![\w*])"), r"\1"),
    (re.compile(r"(?<![\w])_{1,2}([^_\n]{1,40}?)_{1,2}(?![\w])"), r"\1"),
]
COMMON_SUBS = [
    (re.compile(r"(?<=\d)[\u2009\u202f](?=\d{3}\b)"), ""), (re.compile(r"[\u00a0\u2009\u202f]"), " "),
    (re.compile(r"\u2212"), "-"), (re.compile(r"χ²|Χ2|Χ²|X²"), "χ2"), (re.compile(r"R²"), "R2"),
    (re.compile(r"h²"), "h2"),
]


def _normalise(line: str, latex: bool) -> str:
    for rx, sub in (TEX_SUBS if latex else MD_SUBS):
        line = rx.sub(sub, line)
    for rx, sub in COMMON_SUBS:
        line = rx.sub(sub, line)
    return line.translate(_SUPERSCRIPTS)


@dataclass
class Table:
    label: str
    caption: str = ""
    start_line: int = 0
    header: list[str] = field(default_factory=list)
    col_n: dict[int, int] = field(default_factory=dict)
    rows: list["Unit"] = field(default_factory=list)
    ref_key: str = ""  # the LaTeX \label, which the text cites as \ref{key}


@dataclass
class Unit:
    text: str
    starts: list[tuple[int, int]]  # (offset into text, source line number)
    section: str  # canonical label
    section_id: str  # what a reader calls the place: "Abstract", "Methods", "Table 1"
    kind: str = "prose"  # prose | row | caption
    table: Optional[Table] = None
    cells: list[str] = field(default_factory=list)

    def line_at(self, offset: int) -> int:
        line = self.starts[0][1]
        for start, number in self.starts:
            if start > offset:
                break
            line = number
        return line


@dataclass
class Document:
    units: list[Unit]
    latex: bool
    text: str  # normalised body text, for document-wide cues (one-tailed tests, alpha)


def _split_cells(row: str, latex: bool) -> list[str]:
    if latex:
        row = re.sub(r"\\\\\s*(?:\[[^\]]*\])?\s*$", "", row.strip())
        return [c.strip() for c in re.split(r"(?<!\\)&", row)]
    return [c.strip() for c in row.strip().strip("|").split("|")]


def _column_n(cells: list[str]) -> dict[int, int]:
    out: dict[int, int] = {}
    for j, cell in enumerate(cells):
        m = re.search(rf"\b[nN]\s*=\s*({INT})\b", cell)
        if m:
            out[j] = int(m.group(1).replace(",", ""))
    return out


def _strip_comments(raw: str, latex: bool) -> list[str]:
    """Source lines with comments, commented-out blocks and the LaTeX preamble blanked; line numbers kept."""
    blank = lambda m: "\n" * m.group(0).count("\n")  # noqa: E731
    if not latex:
        return re.sub(r"<!--.*?-->", blank, raw, flags=re.DOTALL).split("\n")
    text = "\n".join(_tex_comment_free(l) for l in raw.splitlines())
    for rx in (r"\\begin\{comment\}.*?\\end\{comment\}", r"\\iffalse\b.*?\\fi\b"):
        text = re.sub(rx, blank, text, flags=re.DOTALL)
    doc_start = re.search(r"\\begin\{document\}", text)
    if doc_start:  # the preamble is not the paper
        text = "\n" * text[:doc_start.end()].count("\n") + text[doc_start.end():]
    return text.split("\n")


class _Builder:
    """Turns normalised source lines into units: prose paragraphs, table rows and table captions."""

    def __init__(self, lines: list[str], latex: bool) -> None:
        self.lines, self.latex = lines, latex
        self.units: list[Unit] = []
        self.section, self.section_id = "other", "Body"
        self.stack: list[tuple[int, Optional[str], str]] = []
        self.para: list[tuple[int, str]] = []
        self.consumed: set[int] = set()  # line indexes already used as table captions
        self.tex_tables = 0

    def flush(self) -> None:
        if not self.para:
            return
        parts, starts, offset = [], [], 0
        for number, content in self.para:
            starts.append((offset, number))
            parts.append(content)
            offset += len(content) + 1
        self.units.append(Unit(" ".join(parts), starts, self.section, self.section_id))
        self.para.clear()

    def heading(self, level: int, title: str) -> None:
        self.flush()
        canonical = _canonical(title)
        while self.stack and self.stack[-1][0] >= level:
            self.stack.pop()
        self.stack.append((level, canonical, title))
        named = next((c for _, c, _ in reversed(self.stack) if c), None)
        clean = lambda t: re.sub(r"[*_`{}]|\\[a-z]+", "", t).strip()  # noqa: E731
        self.section = named or "other"
        first = next((k for k, (_, c, _) in enumerate(self.stack) if c), 0)  # not the document title
        self.section_id = ", ".join(clean(t) for _, _, t in self.stack[first:])

    def set_section(self, section: str, section_id: str) -> None:
        self.flush()
        self.stack.clear()
        self.section, self.section_id = section, section_id

    def build(self) -> list[Unit]:
        if self.latex:
            self._latex()
        else:
            self._markdown()
        self.flush()
        return self.units

    def _markdown(self) -> None:
        lines, i = self.lines, 0
        if lines[:1] == ["---"]:  # pandoc YAML front matter: an `abstract:` block is the abstract
            i = 1
            while i < len(lines) and lines[i].strip() not in ("---", "..."):
                stripped = lines[i].strip()
                if re.match(r"^abstract\s*:", stripped, re.IGNORECASE):
                    self.set_section("abstract", "Abstract")
                    rest = stripped.split(":", 1)[1].strip(" |>")
                    if rest:
                        self.para.append((i + 1, rest))
                elif re.match(r"^[A-Za-z][\w-]*\s*:", lines[i]):
                    self.set_section("other", "Front matter")
                elif self.section == "abstract" and stripped:
                    self.para.append((i + 1, stripped))
                i += 1
            self.set_section("other", "Body")
            i += 1
        while i < len(lines):
            line, stripped = lines[i], lines[i].strip()
            if i in self.consumed:
                i += 1
                continue
            heading = MD_HEADING.match(line)
            bold = BOLD_HEADING.match(stripped)
            if heading:
                self.heading(len(heading.group(1)), heading.group(2))
            elif bold and _canonical(bold.group(1)):
                self.heading(2, bold.group(1))
            elif not self.para and stripped and len(stripped.split()) <= 5 and _canonical(stripped):
                self.heading(2, stripped)  # a bare "Methods" line in a plain-text export
            elif stripped.startswith("|"):
                self.flush()
                end = i
                while end < len(lines) and lines[end].strip().startswith("|"):
                    end += 1
                self._md_table(i, end)
                i = end
                continue
            elif not stripped:
                self.flush()
            else:
                self.para.append((i + 1, stripped))
            i += 1

    def _md_table(self, start: int, end: int) -> None:
        lines = self.lines
        caption, label, caption_index = "", f"the table at line {start + 1}", None
        before = [j for j in range(start - 1, max(-1, start - 4), -1)]
        after = [j for j in range(end, min(len(lines), end + 3))]
        for j in before + after:
            candidate = lines[j].strip().lstrip(":").strip()
            match = TABLE_CAPTION.match(candidate)
            if match:
                caption, label, caption_index = candidate, "Table " + match.group(1), j
                break
        table = Table(label=label, caption=caption, start_line=start + 1)
        if caption_index is not None:
            if caption_index < start:  # already read as a paragraph: make that paragraph the caption
                for unit in reversed(self.units):
                    if unit.kind == "prose" and len(unit.starts) == 1 and unit.starts[0][1] == caption_index + 1:
                        unit.section, unit.section_id, unit.kind, unit.table = "table", label, "caption", table
                        break
            else:
                self.consumed.add(caption_index)
                self.units.append(Unit(caption, [(0, caption_index + 1)], "table", label, "caption", table))
        rows = [(k + 1, lines[k]) for k in range(start, end) if not re.fullmatch(r"\s*\|?[\s:|-]+\|?\s*", lines[k])]
        for number, row in rows:
            self._row(table, _split_cells(row, latex=False), number)

    def _row(self, table: Table, cells: list[str], number: int) -> None:
        if not table.header:
            table.header = cells
        if not table.col_n:
            table.col_n = _column_n(cells)
        unit = Unit(" | ".join(cells), [(0, number)], "table", table.label, "row", table, cells)
        table.rows.append(unit)
        self.units.append(unit)

    def _latex(self) -> None:
        table: Optional[Table] = None
        rows: Optional[list[tuple[int, str]]] = None
        bare = False
        for i, line in enumerate(self.lines):
            number = i + 1
            if re.search(r"\\begin\{abstract\}", line):
                self.set_section("abstract", "Abstract")
                line = line.split("\\begin{abstract}", 1)[1]
            if re.search(r"\\end\{abstract\}", line):
                self.para.append((number, line.split("\\end{abstract}", 1)[0]))
                self.set_section("other", "Body")
                continue
            if re.search(r"\\begin\{thebibliography\}|\\bibliography\{|\\printbibliography", line):
                self.set_section("references", "References")
                continue
            heading = TEX_HEADING.search(line)
            if heading and table is None:
                self.heading(TEX_LEVEL[heading.group(1)], heading.group(2))
                continue
            if re.search(r"\\begin\{table\*?\}", line):
                self.flush()
                self.tex_tables += 1
                table, bare = Table(label=f"Table {self.tex_tables}", start_line=number), False
            if re.search(r"\\begin\{tabular", line):
                self.flush()
                if table is None:
                    table, bare = Table(label=f"the table at line {number}", start_line=number), True
                rows = []
                line = re.sub(r"^.*?\\begin\{tabular[x*]?\}(?:\{[^{}]*\})?(?:\{(?:[^{}]|\{[^{}]*\})*\})?", "", line)
            if table is not None:
                label = re.search(r"\\label\{([^}]*)\}", line)
                if label and rows is None:
                    table.ref_key = label.group(1)
                caption = re.search(r"\\caption\s*(?:\[[^\]]*\])?\s*\{(.*)", line)
                if caption and rows is None:
                    table.caption = caption.group(1).rstrip("} ")
                    self.units.append(Unit(table.caption, [(0, number)], "table", table.label, "caption", table))
                elif rows is not None:
                    content = line.split("\\end{tabular", 1)[0]
                    if content.strip():
                        rows.append((number, content))
                    if "\\end{tabular" in line:
                        self._latex_rows(table, rows)
                        rows = None
                        if bare:
                            table = None
                if table is not None and re.search(r"\\end\{table\*?\}", line):
                    table = None
                continue
            if not line.strip():
                self.flush()
            else:
                self.para.append((number, line.strip()))

    def _latex_rows(self, table: Table, rows: list[tuple[int, str]]) -> None:
        joined, starts = "", []
        for number, content in rows:
            starts.append((len(joined), number))
            joined += content + " "
        position = 0
        for chunk in re.split(r"\\\\(?:\s*\[[^\]]*\])?", joined):
            line = next((n for off, n in reversed(starts) if off <= position + len(chunk) - len(chunk.lstrip())),
                        starts[0][1])
            position += len(chunk) + 2
            if "&" in chunk and chunk.strip():
                self._row(table, _split_cells(chunk, latex=True), line)


def parse(path: Path) -> Document:
    raw = path.read_text(encoding="utf-8", errors="replace")
    latex = path.suffix.lower() in {".tex", ".ltx"} or bool(re.search(r"\\begin\{document\}|\\section\*?\{", raw))
    lines = [_normalise(l, latex) for l in _strip_comments(raw, latex)]
    units = _Builder(lines, latex).build()
    body = "\n".join(u.text for u in units if u.section not in UNCHECKED)
    return Document(units, latex, body)


ABBREVIATIONS = re.compile(r"(?:\bet al|\be\.g|\bi\.e|\bvs|\bFig|\bFigs|\bEq|\bNo|\bapprox|\bca|\bcf|\bRef|\bSupp|\bTab)\.$",
                           re.IGNORECASE)


def sentences(unit: Unit) -> list[tuple[int, str]]:
    """(offset, sentence) pairs; a table row or caption is one sentence."""
    if unit.kind != "prose":
        return [(0, unit.text)]
    out: list[tuple[int, str]] = []
    start = 0
    for m in re.finditer(r"(?<=[.!?])\s+(?=[A-Z(\[])", unit.text):
        candidate = unit.text[start:m.start()]
        if ABBREVIATIONS.search(candidate):
            continue
        out.append((start, candidate))
        start = m.end()
    out.append((start, unit.text[start:]))
    return out


def _excerpt(text: str, start: int, end: int, width: int = 50) -> str:
    lo, hi = max(0, start - width), min(len(text), end + width)
    return ("…" if lo else "") + text[lo:hi].strip() + ("…" if hi < len(text) else "")


QUOTE_WIDTH = 160


def _quote(text: str, start: int = 0, end: int = 0, width: int = QUOTE_WIDTH) -> tuple[str, Optional[tuple[int, int]]]:
    """The text as written, cut to about `width` characters around [start, end) at word boundaries and marked
    [...] where shortened, with the span's place in the result (the same rule as scan.py)."""
    text = re.sub(r"[\r\n\t]", " ", text)
    lead = len(text) - len(text.lstrip())
    body = text.strip()
    start, end = min(max(0, start - lead), len(body)), min(max(0, end - lead), len(body))
    end = min(max(end, start), start + width)
    if len(body) <= width:
        return body, (start, end) if end > start else None
    lo = max(0, start - (width - (end - start)) // 2)
    hi = min(len(body), max(lo + width, end))
    if hi == len(body):
        lo = max(0, min(lo, hi - width))
    if lo > 0:
        space = body.find(" ", lo, start + 1)
        lo = space + 1 if space >= 0 else lo
    if hi < len(body):
        space = body.rfind(" ", end, hi)
        hi = space if space > end else hi
    prefix, suffix = ("[...] " if lo > 0 else ""), (" [...]" if hi < len(body) else "")
    shift = len(prefix) - lo
    return prefix + body[lo:hi].strip() + suffix, ((start + shift, end + shift) if end > start else None)


def _place_name(unit: Unit) -> str:
    """What a reader calls the unit's place: its section, a table, or a table's row."""
    if unit.kind == "row" and unit.table is not None and unit.cells:
        label = re.sub(r"[*_`]", "", unit.cells[0]).strip()
        return f"{unit.table.label}, row “{label[:60]}”" if label else unit.table.label
    return unit.section_id


def _cell_offset(unit: Unit, j: int) -> int:
    """Where cell j starts in a row unit's text (its cells joined by ' | ')."""
    return sum(len(c) + 3 for c in unit.cells[:j])


def _placed(finding: Finding, unit: Unit, start: int, end: int) -> Finding:
    """The finding with its section and the unit's text quoted around [start, end)."""
    finding.section = _place_name(unit)
    finding.quote, finding.quote_span = _quote(unit.text, start, end)
    finding.message = finding.message[:1].upper() + finding.message[1:]
    return finding


def _decimals(literal: str) -> int:
    literal = literal.replace(",", "")
    return len(literal.split(".", 1)[1]) if "." in literal else 0


def _half_ulp(literal: str) -> float:
    return 0.5 * 10 ** -_decimals(literal)


CITATION = re.compile(r"\[\d+(?:\s*[-–,]\s*\d+)*\]|\\cite|\bet al\.?,? \(?(?:19|20)\d{2}|\((?:[A-Z][A-Za-z'-]+[^()]{0,40}?,? "
                      r"(?:19|20)\d{2}[a-z]?(?:; ?)?)+\)|\[@")


# --------------------------------------------------------------------------------------------------
# 1. Number ledger
# --------------------------------------------------------------------------------------------------

SAMPLE_NOUNS = {
    "participants": r"participants?", "patients": r"patients?", "subjects": r"subjects?",
    "individuals": r"individuals?", "people": r"people|persons", "respondents": r"respondents?",
    "volunteers": r"volunteers?", "donors": r"donors?", "cases": r"cases?", "controls": r"controls?",
    "probands": r"probands?", "families": r"famil(?:y|ies)", "trios": r"trios?", "samples": r"samples?",
    "specimens": r"specimens?", "genomes": r"genomes?", "exomes": r"exomes?", "children": r"child(?:ren)?",
    "adults": r"adults?", "infants": r"infants?", "women": r"wom[ae]n", "men": r"m[ae]n", "students": r"students?",
    "mice": r"mice|mouse", "rats": r"rats?", "animals": r"animals?", "studies": r"stud(?:y|ies)",
    "users": r"users?", "clinicians": r"clinicians?", "raters": r"raters?", "isolates": r"isolates?",
}
_NOUN_ALT = "|".join(f"(?P<{k}>{v})" for k, v in SAMPLE_NOUNS.items())
_STOP_ADJ = {"of", "and", "or", "the", "more", "fewer", "were", "was", "from", "with", "in", "to", "for", "per", "at",
             "on", "by", "had", "have", "than", "these", "those", "out", "a", "an", "each", "other", "same"}
COUNT_NOUN = re.compile(rf"(?<![\w.,%-])(?P<num>{INT})\s+(?P<adj>(?:[a-z][a-z-]+\s+){{0,2}})(?:{_NOUN_ALT})\b")
NOUN_N = re.compile(rf"\b(?:{_NOUN_ALT})\s*[(\[,]\s*[nN]\s*=\s*(?P<num>{INT})\b")
N_NOUN = re.compile(rf"\b[nN]\s*=\s*(?P<num>{INT})\s+(?:[a-z][a-z-]+\s+)?(?:{_NOUN_ALT})\b")
OVERALL_N = re.compile(rf"\b(?:all|total|overall|whole sample|entire (?:sample|cohort)|full cohort)\s*[(\[,]?\s*[nN]\s*=\s*"
                       rf"(?P<num>{INT})\b", re.IGNORECASE)
TOTAL_CONTEXT = re.compile(r"\b(?:total|all|overall|in all|enrol+ed|recruited|included|randomi[sz]ed|analy[sz]ed|"
                           r"completed|participated|took part|sequenced|genotyped|comprised|consisted|sample of|"
                           r"cohort of|study population|eligible|surveyed|interviewed|N\s*=)\b", re.IGNORECASE)

METRICS = {  # abbreviations are case-sensitive ("OR" is an odds ratio, "or" is not); names are not
    "AUROC": r"AUROC|AUC(?:-ROC)?|ROC[- ]AUC|(?i:area under the (?:receiver[- ]operating[- ]characteristic )?"
             r"(?:\(ROC\) )?curve)",
    "AUPRC": r"AUPRC|PR[- ]AUC|AUC[- ]PR|(?i:area under the precision[- ]recall curve)",
    "C-index": r"C[- ]index|(?i:concordance index)|C[- ]statistic",
    "balanced accuracy": r"(?i:balanced accuracy)",
    "accuracy": r"(?i:(?<!balanced )accuracy)",
    "sensitivity": r"(?i:sensitivity)",
    "specificity": r"(?i:specificity)",
    "PPV": r"PPV|(?i:positive predictive value)",
    "NPV": r"NPV|(?i:negative predictive value)",
    "precision": r"(?i:precision)",
    "recall": r"(?i:recall)",
    "F1": r"F1(?:[- ]score)?|(?i:F-score|F-measure)",
    "MCC": r"MCC|(?i:Matthews(?:'s)? correlation coefficient)",
    "R2": r"R2|R\^2|(?i:R-squared|coefficient of determination)",
    "heritability": r"(?i:SNP[- ]heritability|heritability)|h2",
    "odds ratio": r"(?i:odds ratio)|OR",
    "hazard ratio": r"(?i:hazard ratio)|HR",
    "relative risk": r"(?i:relative risk|risk ratio)|RR",
    "kappa": r"(?i:Cohen's kappa|kappa)|κ",
}
METRIC_RES = {key: re.compile(rf"(?:{pattern})(?![\w-])") for key, pattern in METRICS.items()}
_METRIC_ALT = "|".join(f"(?:{v})" for v in METRICS.values())
METRIC_AFTER = re.compile(rf"(?<![\w-])(?P<name>{_METRIC_ALT})(?![\w-])\s*(?:\([^()]{{0,30}}\)\s*)?"
                          rf"(?i:of|=|:|was|were|is|reached|achieved|of up to)?\s*(?i:approximately|about|~|≈)?\s*"
                          rf"(?P<num>-?{NUM})\s*(?P<pct>%)?(?![\d.])")
METRIC_BEFORE = re.compile(rf"(?<![\w.])(?P<num>{NUM})\s*(?P<pct>%)\s+(?P<name>(?i:accuracy|sensitivity|specificity|"
                           rf"precision|recall))\b")
METRIC_PAIR = re.compile(rf"(?<![\w-])(?P<a>(?i:sensitivity|specificity|precision|recall|accuracy)|PPV|NPV)\s+"
                         rf"(?i:and|/)\s+(?P<b>(?i:sensitivity|specificity|precision|recall|accuracy)|PPV|NPV)\s*"
                         rf"(?i:of|were|=|:)?\s*(?P<v1>{NUM})\s*(?P<p1>%)?\s*(?i:and|/)\s*(?P<v2>{NUM})\s*(?P<p2>%)?")
BARE_NUMBER = re.compile(rf"(?<![\w.])(?P<num>{INT}(?:\.\d+)?|\.\d+)\s*(?P<pct>%)?")


@dataclass
class LedgerMention:
    key: str
    kind: str  # sample | metric
    literal: str
    percent: bool
    unit: Unit
    offset: int
    total_like: bool
    cited: bool
    population: frozenset[str] = frozenset()  # the words around the count that say which population it counts


    @property
    def value(self) -> float:
        return float(self.literal.replace(",", ""))

    @property
    def line(self) -> int:
        return self.unit.line_at(self.offset)


# Words around a count that say nothing about which population it is.
_POPULATION_STOP = _STOP_ADJ | {"all", "total", "overall", "remaining", "additional", "further", "final", "our", "their",
                               "its", "this", "that", "which", "who", "whose", "we", "they", "study", "studies", "dataset",
                               "datasets", "n", "including", "included", "analysed", "analyzed", "used", "only",
                               "both", "any", "some", "several", "many", "across", "into", "after", "before", "under",
                               "is", "are", "be", "been", "being", "as", "not", "no", "using", "within", "between"}
_AFTER_NOUN = re.compile(r"^\s*(?:\([^()]{0,20}\)\s*)?(?:from|of|with|without|in|at|lacking|having|that|which|who)\s+"
                         r"((?:[A-Za-z][\w-]*\s*){1,3})")


def population_words(sentence: str, noun_start: int, noun_end: int, count_start: int) -> frozenset[str]:
    """The content words between the count and its noun, or just before a noun the count follows, and in the phrase
    after the noun ("15 [plasma] samples [from healthy donors]", "[plasma] samples (n = 15)"), lower-cased: what tells
    one population from another. Words before the count ("we sequenced 15 ...") say what was done, not to whom."""
    if count_start < noun_start:
        before = re.findall(r"[A-Za-z][\w-]*", sentence[count_start:noun_start])
    else:
        before = re.findall(r"[A-Za-z][\w-]*", sentence[max(0, noun_start - 40):noun_start])[-2:]
    after = _AFTER_NOUN.match(sentence[noun_end:noun_end + 60])
    words = before + (re.findall(r"[A-Za-z][\w-]*", after.group(1)) if after else [])
    return frozenset(w.lower() for w in words if w.lower() not in _POPULATION_STOP and len(w) > 2)


def same_population(a: LedgerMention, b: LedgerMention) -> bool:
    """Two counts can describe one population unless both say which and share no word of it."""
    return not a.population or not b.population or bool(a.population & b.population)


MANY_VALUES = 4  # a noun stated with this many values is listed only when its words name one population


def one_population(group: list[LedgerMention]) -> bool:
    """Every count of the noun, where its words say which population, names a shared one."""
    named = [m.population for m in group if m.population]
    if len(named) < 2:
        return True
    return bool(frozenset.intersection(*named))


def _same_value(a_lit: str, a_pct: bool, b_lit: str, b_pct: bool) -> bool:
    va, vb = float(a_lit.replace(",", "")), float(b_lit.replace(",", ""))
    ha, hb = _half_ulp(a_lit), _half_ulp(b_lit)
    if a_pct and not b_pct and vb <= 1.0:
        va, ha = va / 100, ha / 100
    elif b_pct and not a_pct and va <= 1.0:
        vb, hb = vb / 100, hb / 100
    return abs(va - vb) <= max(ha, hb) + 1e-9


def _looks_like_year(sentence: str, start: int, literal: str) -> bool:
    return (re.fullmatch(r"(?:19|20)\d{2}", literal) is not None
            and re.search(r"(?:\bin|since|from|during|by|until|of)\s*$", sentence[max(0, start - 8):start],
                          re.IGNORECASE) is not None)


def _sample_key(match: re.Match[str]) -> Optional[str]:
    return next((k for k in SAMPLE_NOUNS if match.groupdict().get(k)), None)


def ledger_mentions(doc: Document) -> tuple[list[LedgerMention], dict[str, int]]:
    mentions: list[LedgerMention] = []
    skipped = {"cited": 0, "introduction": 0}
    overall: list[LedgerMention] = []
    for unit in doc.units:
        if unit.section in UNCHECKED:
            continue
        for s_off, sent in sentences(unit):
            cited = bool(CITATION.search(sent))
            total_like = bool(TOTAL_CONTEXT.search(sent)) or unit.kind in ("row", "caption")
            found: list[LedgerMention] = []
            taken: list[tuple[int, int]] = []
            for rx, explicit in ((NOUN_N, True), (N_NOUN, True), (COUNT_NOUN, False)):
                for m in rx.finditer(sent):
                    span = m.span("num")
                    if any(a <= span[0] < b for a, b in taken):
                        continue
                    if not explicit and any(w in _STOP_ADJ for w in m.group("adj").split()):
                        continue
                    key = _sample_key(m)
                    if key is None or _looks_like_year(sent, m.start("num"), m.group("num")):
                        continue
                    taken.append(span)
                    noun = m.span(key)
                    found.append(LedgerMention(key, "sample", m.group("num"), False, unit, s_off + span[0],
                                               total_like or explicit, cited,
                                               population_words(sent, noun[0], max(noun[1], span[1]), span[0])))
            for m in OVERALL_N.finditer(sent):
                if not any(a <= m.start("num") < b for a, b in taken):
                    overall.append(LedgerMention("overall n", "sample", m.group("num"), False, unit,
                                                 s_off + m.start("num"), True, cited))
            pair_spans: list[tuple[int, int]] = []
            for m in METRIC_PAIR.finditer(sent):
                pair_spans.append(m.span())
                for name, value, pct in ((m.group("a"), m.group("v1"), m.group("p1")),
                                         (m.group("b"), m.group("v2"), m.group("p2") or m.group("p1"))):
                    key = _metric_key(name)
                    if key:
                        found.append(LedgerMention(key, "metric", value, bool(pct), unit, s_off + m.start(), False, cited))
            for rx in (METRIC_AFTER, METRIC_BEFORE):
                for m in rx.finditer(sent):
                    if any(a <= m.start() < b for a, b in pair_spans):
                        continue
                    key = _metric_key(m.group("name"))
                    if key is None:
                        continue
                    found.append(LedgerMention(key, "metric", m.group("num"), bool(m.group("pct")), unit,
                                               s_off + m.start("num"), False, cited))
            for mention in found:
                if mention.cited:
                    skipped["cited"] += 1
                elif unit.section == "introduction":
                    skipped["introduction"] += 1
                else:
                    mentions.append(mention)
    # "All (n = 64)" in a table header counts towards the paper's main sample noun.
    sample_keys = [m.key for m in mentions if m.kind == "sample" and m.unit.section in ("abstract", "methods")]
    main_key = max(set(sample_keys), key=sample_keys.count) if sample_keys else None
    for mention in overall:
        if mention.cited or mention.unit.section == "introduction":
            continue
        mention.key = main_key or "overall n"
        mentions.append(mention)
    return mentions, skipped


def _metric_key(text: str) -> Optional[str]:
    return next((key for key, rx in METRIC_RES.items() if rx.match(text.strip())), None)


def _number_index(doc: Document) -> dict[str, list[tuple[str, bool]]]:
    index: dict[str, list[tuple[str, bool]]] = {}
    for unit in doc.units:
        if unit.section in UNCHECKED:
            continue
        for m in BARE_NUMBER.finditer(unit.text):
            index.setdefault(unit.section_id, []).append((m.group("num"), bool(m.group("pct"))))
    return index


def _appears_in(index: dict[str, list[tuple[str, bool]]], sections: set[str], literal: str, pct: bool) -> bool:
    return any(_same_value(literal, pct, lit, p) for sid in sections for lit, p in index.get(sid, []))


def _where(m: LedgerMention) -> str:
    return f"{m.unit.section_id} (line {m.line})"


def check_ledger(doc: Document, summary: CheckSummary) -> tuple[list[Finding], dict[str, list[Mention]]]:
    mentions, skipped = ledger_mentions(doc)
    index = _number_index(doc)
    all_sections = {u.section_id for u in doc.units if u.section not in UNCHECKED}
    by_key: dict[str, list[LedgerMention]] = {}
    for m in mentions:
        by_key.setdefault(m.key, []).append(m)
    findings: list[Finding] = []
    for key, group in sorted(by_key.items()):
        sections = {m.unit.section_id for m in group}
        if len(sections) < 2:
            continue
        summary.assessed += 1
        reported: set[tuple[str, str]] = set()
        problems: list[str] = []
        anchor: Optional[LedgerMention] = None
        # Rule 1: within the sample-size statements that read as totals, a section whose values share
        # nothing with any other section, and whose values occur nowhere else as a number.
        if group[0].kind == "sample":
            totals = [m for m in group if m.total_like]
            per_section: dict[str, list[LedgerMention]] = {}
            for m in totals:
                per_section.setdefault(m.unit.section_id, []).append(m)
            if len(per_section) >= 2:
                for sid, ms in per_section.items():
                    if ms[0].unit.section not in TOTAL_SECTIONS:
                        continue  # a Results or Discussion count is usually a subgroup; it only counts as "other"
                    others = [o for o in totals if o.unit.section_id != sid]
                    if any(_same_value(m.literal, m.percent, o.literal, o.percent) for m in ms for o in others):
                        continue
                    if not any(same_population(m, o) for m in ms for o in others):
                        continue  # each states another population ("15 plasma samples", "40 tissue samples")
                    if any(_appears_in(index, all_sections - {sid}, m.literal, m.percent) for m in ms):
                        continue
                    for m in ms:
                        reported.add((m.unit.section_id, m.literal))
                    anchor = anchor or ms[0]
                    problems.append(f"{sid} states {', '.join(sorted({m.literal for m in ms}))}")
        # Rule 2: a value stated in the Abstract or Conclusions that the body never states for this quantity.
        body = [m for m in group if m.unit.section not in HEADLINE]
        if body:
            body_sections = {sid for sid in all_sections
                             if not any(u.section_id == sid and u.section in HEADLINE for u in doc.units)}
            for m in group:
                if m.unit.section not in HEADLINE or (m.unit.section_id, m.literal) in reported:
                    continue
                if any(_same_value(m.literal, m.percent, b.literal, b.percent) for b in body):
                    continue
                if body and not any(same_population(m, b) for b in body):
                    continue
                if _appears_in(index, body_sections, m.literal, m.percent):
                    continue
                reported.add((m.unit.section_id, m.literal))
                anchor = anchor or m
                problems.append(f"{m.unit.section_id} states {m.literal}{'%' if m.percent else ''}, which the body "
                                f"never states")
        if not problems:
            summary.consistent += 1
            continue
        summary.candidates += 1
        values: dict[str, list[str]] = {}
        for m in group:
            values.setdefault(m.literal + ("%" if m.percent else ""), []).append(_where(m))
        stated = [f"{v} in {' and '.join(dict.fromkeys(places))}" for v, places in values.items()]
        listing = stated[0] if len(stated) == 1 else ", ".join(stated[:-1]) + " and " + stated[-1]
        assert anchor is not None
        # Many values whose words name different populations are counts of different things, not one quantity
        # stated two ways: listed last, to look at, never a conflict.
        many = len(values) >= MANY_VALUES and group[0].kind == "sample" and not one_population(group)
        findings.append(_placed(Finding(
            check="ledger", severity=Severity.info if many else Severity.major, line=anchor.line,
            excerpt=_excerpt(anchor.unit.text, anchor.offset, anchor.offset + len(anchor.literal)),
            message=(f"'{key}' is stated with {len(values)} values whose surrounding words name different "
                     f"populations; listed only, to check the flow from one count to the next."
                     if many else f"'{key}' is stated with different values: {'; '.join(problems)}."),
            arithmetic=f"'{key}' is stated as {listing}.",
            suggestion="Check each value against the data. If both are right (a subset, an exclusion, another "
                       "dataset), say which population or analysis each describes where it is stated."),
            anchor.unit, anchor.offset, anchor.offset + len(anchor.literal)))
    for reason, count in skipped.items():
        if count:
            summary.not_assessed.append(Skipped(reason=f"{count} {'statement was' if count == 1 else 'statements were'} "
                                                       f"skipped because {'it reports' if count == 1 else 'they report'} "
                                                       f"{'cited prior work' if reason == 'cited' else 'background in the Introduction'}"))
    ledger = {key: [Mention(key=key, value=m.literal + ("%" if m.percent else ""), line=m.line,
                            section=m.unit.section_id, excerpt=_excerpt(m.unit.text, m.offset, m.offset + len(m.literal), 30))
                    for m in group] for key, group in sorted(by_key.items())}
    return findings, ledger


# A named sample: a test, an instrument or a group written as a term of its own ("test-retest", "TROG-2", "ICU"),
# with the n stated beside it. One name given two sizes in two places is one sample counted two ways, or two samples
# under one name; either way the reader cannot tell which n an analysis used.
NAME_TERM = re.compile(r"(?<![\w‐‑-])(?:[A-Za-z][A-Za-z0-9]*(?:[-‐‑][A-Za-z0-9]+)+|[A-Z]{2,}[A-Za-z0-9]*(?:[-‐‑ ]\d+\b)?)"
                       r"(?![\w‐‑-])")
NOT_A_NAME = {"ci", "sd", "se", "sem", "iqr", "or", "hr", "rr", "anova", "ancova", "manova", "bmi", "us", "uk", "eu",
              "usa", "dna", "rna", "auc", "roc", "fdr", "n", "nb", "ie", "eg", "vs", "pi", "md", "phd", "covid19"}
# A word before the name that says which part of it: "low SES (n = 200)", "female CKD (n = 40)".
NAME_QUALIFIER = re.compile(r"\b(?:low|lower|high|higher|middle|average|male|female|young|younger|old|older|first|second|"
                            r"third|case|control|treated|untreated|positive|negative|non|without|with|no|each|per|"
                            r"remaining|excluded|included)\s+$", re.IGNORECASE)


def _name_key(term: str) -> str:
    return re.sub(r"[-‐‑\s]", "", term).lower()


def _name_keys(text: str) -> set[str]:
    keys = set()
    for t in NAME_TERM.finditer(text):
        key = _name_key(t.group())
        if key in NOT_A_NAME or key.isdigit() or NAME_QUALIFIER.search(text[:t.start()]):
            continue
        keys.add(key)
    return keys


def named_sample_mentions(doc: Document) -> list[tuple[str, int, Unit, int]]:
    """(name, n, unit, offset) for each n stated beside a named sample. In prose, the names in the clause before the
    n (back to the previous n); a total ("total n = 129") after a list of subgroup sizes takes the names before the
    first of them, and those subgroup sizes take none. In a table row, the row's label is the name."""
    out: list[tuple[str, int, Unit, int]] = []
    for unit in doc.units:
        if unit.section in UNCHECKED or unit.section == "introduction":
            continue
        if unit.kind == "row":
            if not unit.cells:
                continue
            label = re.sub(r"[*_`]", "", unit.cells[0])
            n_here = list(N_IN_TEXT.finditer(unit.text))
            if not n_here:
                continue
            keys = _name_keys(label)
            words = re.findall(r"[A-Za-z][A-Za-z0-9]*", label)
            if 1 < len(words) <= 3:
                keys.add("".join(w.lower() for w in words))
            first = n_here[0]
            out += [(k, int(first.group("num").replace(",", "")), unit, first.start("num")) for k in keys]
            continue
        if unit.kind != "prose":
            continue
        for s_off, sent in sentences(unit):
            if CITATION.search(sent):
                continue
            ns = list(N_IN_TEXT.finditer(sent))
            if not ns:
                continue
            totals = [m for m in ns if OVERALL_N.match(sent, max(0, m.start() - 20)) or
                      re.search(r"\b(?:all|total|overall)\s*[(\[,]?\s*$", sent[:m.start()], re.IGNORECASE)]
            per_n: list[tuple[re.Match[str], set[str]]] = []
            previous = 0
            for m in ns:
                segment = re.split(r"[;:]", sent[previous:m.start()])[-1]
                previous = m.end()
                if totals and m is not totals[-1]:
                    per_n.append((m, set()))
                elif totals and m is totals[-1] and len(ns) > 1:
                    per_n.append((m, _name_keys(sent[:ns[0].start()])))
                else:
                    per_n.append((m, _name_keys(segment)))
            # A name stated with several sizes in one sentence divides the sample ("SES"), it does not name one.
            seen: dict[str, set[int]] = {}
            for m, keys in per_n:
                for k in keys:
                    seen.setdefault(k, set()).add(int(m.group("num").replace(",", "")))
            for m, keys in per_n:
                for k in keys:
                    if len(seen[k]) == 1:
                        out.append((k, int(m.group("num").replace(",", "")), unit, s_off + m.start("num")))
    return out


def check_named_samples(doc: Document, summary: CheckSummary) -> list[Finding]:
    by_name: dict[str, list[tuple[int, Unit, int]]] = {}
    for key, n, unit, offset in named_sample_mentions(doc):
        by_name.setdefault(key, []).append((n, unit, offset))
    findings: list[Finding] = []
    for key, group in sorted(by_name.items()):
        places = {(u.line_at(o)) for _, u, o in group}
        if len(places) < 2:
            continue
        summary.assessed += 1
        values: dict[int, list[str]] = {}
        for n, unit, offset in group:
            values.setdefault(n, []).append(f"{_place_name(unit)} (line {unit.line_at(offset)})")
        if len(values) < 2:
            summary.consistent += 1
            continue
        summary.candidates += 1
        n0, unit0, off0 = next(g for g in group if g[0] != group[0][0])
        listing = "; ".join(f"n = {n} in {', '.join(dict.fromkeys(where))}" for n, where in values.items())
        written = next((t.group() for _, u, o in group for t in NAME_TERM.finditer(u.text)
                        if _name_key(t.group()) == key), key)
        findings.append(_placed(Finding(
            check="named-sample", severity=Severity.minor, line=unit0.line_at(off0),
            excerpt=_excerpt(unit0.text, off0, off0 + len(str(n0))),
            message=f"the sample named “{written}” is given {len(values)} sizes: {listing}.",
            arithmetic=f"“{written}”: " + ", ".join(str(n) for n in values) + ".",
            suggestion="Say which n each analysis used and why they differ (drop-out, exclusions, a subsample), or "
                       "correct the one that is wrong."),
            unit0, off0, off0 + len(str(n0))))
    return findings


# A group counted in words or digits with its noun ("the seven donors", "eight selected donors", "9 maize lines"). The
# ledger above reads digits and a study's totals; this reads a small group, wherever it is counted.
SMALL_NUMBERS = {w: i for i, w in enumerate(
    "two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen "
    "nineteen twenty".split(), start=2)}
_WORD_COUNT = "|".join(SMALL_NUMBERS)
GROUP_NOUNS = (r"participants|patients|subjects|individuals|people|respondents|volunteers|donors|probands|families|"
               r"samples|specimens|genomes|infants|children|students|mice|rats|animals|raters|isolates|plots|fields|"
               r"sites|hospitals|schools|villages|countries|cities|lakes|streams|stations|strains|mutants|lines|clones|"
               r"cultivars|varieties|accessions|populations|cohorts|datasets|species|plants|trees|birds|fish|colonies|"
               r"embryos|organoids|tumou?rs|biopsies|cybrids|hybrids|laboratories|centres|centers|interviews|"
               r"interviewees|catalysts|electrodes|devices|sensors|galaxies|stars")
GROUP_COUNT = re.compile(
    rf"(?<![\w.,%/-])(?P<num>{_WORD_COUNT}|{INT})\s+(?P<adj>(?:(?!of\b|and\b|or\b|the\b|to\b)[A-Za-z][\w-]*\s+){{0,3}}?)"
    rf"(?P<noun>{GROUP_NOUNS})\b", re.IGNORECASE)
# What makes a count a part, a rate or a repeat of the group rather than the group itself.
GROUP_PART = re.compile(r"\b(?:other|remaining|additional|further|more|new|first|last|another|only|at least|up to|over|"
                        r"under|than|about|approximately|around|between|per|each|every|any|out|one of|of)\s+(?:the\s+)?$",
                        re.IGNORECASE)
GROUP_PART_ADJ = {"other", "remaining", "additional", "further", "more", "new", "first", "last", "different", "such",
                  "independent", "healthy", "control", "male", "female", "affected", "unaffected", "treated",
                  "untreated", "positive", "negative", "long-lived"}
CHOSEN = {"selected", "chosen", "included", "studied", "sampled", "tested", "of", "all"}
# The group as a whole ("the seven donors", "platelets from seven donors"), not a count of some ("seven donors fell ill").
GROUP_WHOLE = re.compile(r"\b(?:the|our|these|those|all|of|from|in|using)\s+$", re.IGNORECASE)
GROUP_NEAR = 0.2  # a group miscounted differs a little; seven against forty are two groups


def _count_value(literal: str) -> int:
    return SMALL_NUMBERS.get(literal.lower()) or int(literal.replace(",", ""))


def check_group_sizes(doc: Document, summary: CheckSummary, known: set[str]) -> list[Finding]:
    """One group's noun counted two ways in two sections: sizes close to each other, neither said to be a part of the
    group and no word of theirs telling two groups apart; where the noun has further sizes, only two counts written
    as the whole group. `known`: nouns the ledger already lists."""
    by_noun: dict[str, list[tuple[int, str, frozenset[str], Unit, int, bool]]] = {}
    for unit in doc.units:
        if unit.section in UNCHECKED or unit.section == "introduction" or unit.kind == "row":
            continue
        for s_off, sent in sentences(unit):
            if CITATION.search(sent):
                continue
            for m in GROUP_COUNT.finditer(sent):
                adjectives = {w.lower() for w in m.group("adj").split()}
                before = sent[:m.start()]
                of_group = re.search(r"\bof\s+$", before) and not re.search(
                    r"(?:\d|\b(?:one|both|some|most|many|none|each|any|all|half|" + _WORD_COUNT + r"))\s+of\s+$", before,
                    re.IGNORECASE)
                if (GROUP_PART.search(before) and not of_group) or adjectives & GROUP_PART_ADJ \
                        or _looks_like_year(sent, m.start("num"), m.group("num")):
                    continue
                words = population_words(sent, m.start("noun"), m.end("noun"), m.end("num")) - CHOSEN
                by_noun.setdefault(m.group("noun").lower(), []).append(
                    (_count_value(m.group("num")), m.group("num"), frozenset(words), unit, s_off + m.start("num"),
                     bool(GROUP_WHOLE.search(before))))
    findings: list[Finding] = []
    for noun, group in sorted(by_noun.items()):
        if noun in known or len({g[3].section_id for g in group}) < 2:
            continue
        summary.assessed += 1
        sizes = sorted({n for n, *_ in group})
        if len(sizes) == 1:
            summary.consistent += 1
            continue
        pairs = [(x, y) for x in group for y in group if 3 <= x[0] < y[0] and y[0] - x[0] <= max(1, GROUP_NEAR * y[0])
                 and x[3].section_id != y[3].section_id and (not x[2] or not y[2] or x[2] & y[2])
                 and (len(sizes) == 2 or (x[5] and y[5]))]
        if not pairs:
            continue  # several groups, or two that nothing says are one: nothing to list, and not called consistent
        small, large = pairs[0][0][0], pairs[0][1][0]
        summary.candidates += 1
        places: dict[str, list[str]] = {}
        for size, literal, _, unit, offset, _ in group:
            if size in (small, large):
                places.setdefault(literal.lower(), []).append(f"{_place_name(unit)} (line {unit.line_at(offset)})")
        _, literal, _, unit, offset, _ = pairs[0][1]
        findings.append(_placed(Finding(
            check="group-size", severity=Severity.minor, line=unit.line_at(offset),
            excerpt=_excerpt(unit.text, offset, offset + len(literal)),
            message=f"the {noun} are counted two ways: " + "; ".join(
                f"{n} in {', '.join(dict.fromkeys(where))}" for n, where in places.items()) + ".",
            arithmetic=f"{small} {noun} in one place and {large} in another.",
            suggestion="Correct the wrong count, or, if one count is a part of the group, say so and say what the "
                       "difference is."),
            unit, offset, offset + len(literal)))
    return findings


# "Of these 33 factors, 25 ... and 5 ...", "116 clones. 52 of these were ... and 63 were ...": parts of a stated total.
PART_VERB = (r"(?:was|were|are|is|had|have|did|do|could|can|came|grew|fell|rose|went|kept|lost|died|gave|showed?|shown|"
             r"remain\w*|carr(?:y|ied)|belong\w*|[a-z]+ed)\b")
PARTS_CUE = re.compile(rf"\b[Oo]f\s+(?:(?:these|those|the|them|all)\s+)?(?:(?P<total>{INT}|{_WORD_COUNT})\s+)?"
                       rf"(?P<noun>(?:[A-Za-z][\w-]*\s+){{0,3}}?[a-z][\w-]*)?\s*,", re.IGNORECASE)
PART_FIRST = re.compile(rf"(?<![\w.,])(?P<num>{INT}|{_WORD_COUNT})\s+of\s+(?:these|those|them)\b(?:\s+(?P<noun>[a-z][\w-]*s)\b)?",
                        re.IGNORECASE)
PART_COUNT = re.compile(rf"(?<![\w.,=/-])(?P<num>{INT}|{_WORD_COUNT})\s+(?:\(\s*{NUM}\s*%\s*\)\s+)?"
                        rf"(?:of\s+(?:these|those|them|the)\s+)?(?:(?!of\b)[A-Za-z][\w-]*\s+){{0,2}}?{PART_VERB}", re.IGNORECASE)
REST_SAID = re.compile(r"\b(?:the rest|remaining|remainder|others?|among them|at least one|overlap\w*|"
                       r"respectively|some|including|(?:had|have|with|showed|for) (?:both|either))\b", re.IGNORECASE)
PARTS_NEAR = 0.25  # a miscount leaves a few out; more than a quarter missing is a part the text does not list


def check_parts(doc: Document, summary: CheckSummary) -> list[Finding]:
    """A total whose parts, listed in the same or the next sentence, do not add up to it."""
    findings: list[Finding] = []
    for unit in doc.units:
        if unit.section in UNCHECKED or unit.kind == "row":
            continue
        text = unit.text  # a caption is one unit; its sentences are still read one by one
        spans, start = [], 0
        for m in re.finditer(r"(?<=[.!?])\s+(?=[A-Z(\[\d])", text):
            if not ABBREVIATIONS.search(text[start:m.start()]):
                spans.append((start, text[start:m.start()]))
                start = m.end()
        spans.append((start, text[start:]))
        previous = ""
        for s_off, sent in spans:
            before, previous = previous, sent
            if REST_SAID.search(sent) or CITATION.search(sent):
                continue
            total: Optional[int] = None
            cue, first = PARTS_CUE.search(sent), PART_FIRST.search(sent)
            if cue and cue.group("total"):
                total, body = _count_value(cue.group("total")), cue.end()
            elif cue and re.search(r"\b(?:these|those|them)\b", cue.group(), re.IGNORECASE):
                total, body = _total_before(before, cue.group("noun")), cue.end()
            elif first:
                total, body = _total_before(before, first.group("noun")), first.start()
            if not total or total < 3:
                continue
            parts = [(m.group("num"), body + m.start("num")) for m in PART_COUNT.finditer(sent[body:])
                     if not _looks_like_year(sent, body + m.start("num"), m.group("num"))]
            if first and first.start() == body and (not parts or parts[0][1] != first.start("num")):
                parts.insert(0, (first.group("num"), first.start("num")))
            counts = [_count_value(p) for p, _ in parts]
            if len(counts) < 2 or max(counts) >= total:
                continue
            summary.assessed += 1
            added = sum(counts)
            if added == total:
                summary.consistent += 1
                continue
            if abs(added - total) > PARTS_NEAR * total:
                continue
            summary.candidates += 1
            gap = total - added
            at, end = parts[0][1], parts[-1][1] + len(parts[-1][0])
            findings.append(_placed(Finding(
                check="parts", severity=Severity.minor, line=unit.line_at(s_off + at), excerpt=_excerpt(sent, at, end),
                message=f"the parts listed for a total of {total} add up to {added}" + (
                    f", so {gap} {'is' if gap == 1 else 'are'} not accounted for." if gap > 0 else
                    f", {-gap} more than the total."),
                arithmetic=" + ".join(str(c) for c in counts) + f" = {added}, not {total}.",
                suggestion="Correct the count that is wrong, or say what became of the rest." if gap > 0 else
                           "Correct the count that is wrong, or say that the parts overlap."),
                unit, s_off + at, s_off + end))
    return findings


def _total_before(sentence: str, noun: Optional[str]) -> Optional[int]:
    """The total "these" points back to: the previous sentence's last count of that noun, else of any plural noun."""
    last = (noun or "").split()[-1:] or [""]
    word = re.escape(last[0]) if last[0] else r"[a-z][\w-]*s"
    found = list(re.finditer(rf"(?<![\w.,-])(?P<num>{INT}|{_WORD_COUNT})\s+(?:(?!of\b|and\b)[A-Za-z][\w-]*\s+){{0,3}}?{word}\b",
                             sentence, re.IGNORECASE))
    found = [m for m in found if not _looks_like_year(sentence, m.start("num"), m.group("num"))]
    return _count_value(found[-1].group("num")) if found else None


# --------------------------------------------------------------------------------------------------
# 2. GRIM and GRIMMER
# --------------------------------------------------------------------------------------------------

INTEGER_CONTEXT = re.compile(r"likert|\b\d+[- ]point\b|\bratings?\b|\brated\b|\bnumber of\b|\bcounts?\b|\b(?:visits|episodes|"
                             r"admissions|errors|relapses|pregnancies|siblings|teeth|cigarettes|drinks)\b|\bitems?\b|"
                             r"\b(?:sum|total) score|\bscored? (?:on|from) (?:a|the)?\s*\d", re.IGNORECASE)
NOT_INTEGER = re.compile(r"\bage[ds]?\b|\byears?\b|\bBMI\b|\bweight\b|\bheight\b|\blength\b|\bconcentration|\bkg\b|"
                         r"\bmg\b|\bml\b|\bmmol|\bseconds?\b|\bminutes?\b|\bhours?\b|\bdays?\b", re.IGNORECASE)
ITEMS = re.compile(r"\b(\d+)[- ]item\b", re.IGNORECASE)
SD_LABEL = re.compile(r"\bSD\b|\bs\.d\.|standard deviation", re.IGNORECASE)
SE_LABEL = re.compile(r"\bSEM?\b|\bs\.e\.(?:m\.)?|standard error|\bCI\b|confidence interval", re.IGNORECASE)
MEAN_APA = re.compile(rf"(?<![\w])M\s*=\s*(?P<mean>-?{NUM})(?:\s*[,;(]\s*SD\s*[=:]\s*(?P<sd>{NUM}))?")
MEAN_WORD = re.compile(rf"\bmean\b(?:\s*(?:\(\s*SD\s*\)|±\s*SD))?[^0-9;±]{{0,60}}?(?<![\w.])(?P<mean>-?{NUM})"
                       rf"(?:\s*\(\s*(?:SD\s*[=:]?\s*)?(?P<sd>{NUM})\s*\)|\s*±\s*(?P<sd2>{NUM})|\s*[,;]\s*SD\s*[=:]?\s*(?P<sd3>{NUM}))?",
                       re.IGNORECASE)
PLUS_MINUS = re.compile(rf"(?<![\w.])(?P<mean>-?{NUM})\s*±\s*(?P<sd>{NUM})")
N_IN_TEXT = re.compile(rf"\b[nN]\s*=\s*(?P<num>{INT})\b")
PERCENT_OF_N = re.compile(rf"(?<![\w.])(?P<pct>{NUM})\s?%\s+of\s+(?:the\s+|all\s+)?(?P<num>{INT})\s+"
                          rf"(?:[a-z][a-z-]+\s+){{0,2}}(?:{_NOUN_ALT})\b")
CELL_MEAN_SD = re.compile(rf"^\s*(?P<mean>-?{NUM})\s*(?:\(\s*(?P<sd>{NUM})\s*\)|±\s*(?P<sd2>{NUM}))\s*$")
CELL_COUNT_PCT = re.compile(rf"^\s*(?P<k>{INT})\s*\(\s*(?P<pct>{NUM})\s*%?\s*\)\s*$")


def grim_sums(mean: str, n: int) -> list[int]:
    """Whole-number sums S with S/n rounding to the reported mean under any common rounding rule."""
    m, h = float(mean), _half_ulp(mean)
    lo, hi = math.floor((m - h) * n) - 1, math.ceil((m + h) * n) + 1
    return [s for s in range(lo, hi + 1) if abs(s / n - m) <= h + 1e-9]


def grim_informative(mean: str, n: int) -> bool:
    return n < 10 ** _decimals(mean)


def grimmer_consistent(mean: str, sd: str, n: int) -> Optional[bool]:
    """False when no whole-number data of size n give this mean and SD (sample or population SD).

    The sum of squares Q of whole numbers is a whole number with the parity of their sum S. For each sum S
    that passes GRIM, the reported SD (allowing for its rounding) bounds Q; no admissible Q means the pair
    is impossible. None when the bound is too wide to exclude anything.
    """
    sums = grim_sums(mean, n)
    if not sums or n < 2:
        return None if n < 2 else False
    s, h = float(sd), _half_ulp(sd)
    s_lo, s_hi = max(0.0, s - h), s + h
    if (n - 1) * (s_hi ** 2 - s_lo ** 2) >= 2:
        return None
    for total in sums:
        for divisor in (n - 1, n):  # sample SD, then population SD
            q_lo = divisor * s_lo ** 2 + total * total / n
            q_hi = divisor * s_hi ** 2 + total * total / n
            for q in range(math.ceil(q_lo - 1e-9), math.floor(q_hi + 1e-9) + 1):
                if (q - total) % 2 == 0:
                    return True
    return False


def _round_display(value: float, decimals: int) -> str:
    return f"{value:.{decimals}f}"


def _grim_arithmetic(mean: str, n: int, items: int) -> str:
    d, total_n = _decimals(mean), n * items
    product = float(mean) * total_n
    lo, hi = math.floor(product), math.ceil(product)
    if lo == hi:
        hi = lo + 1
    unit = f"{n} × {items} items = {total_n}" if items > 1 else f"n = {n}"
    return (f"{mean} × {total_n} = {product:.{max(d, 2)}f} ({unit}). Whole-number sums {lo} and {hi} give means "
            f"{lo / total_n:.{d + 3}f} and {hi / total_n:.{d + 3}f}, which round to {_round_display(lo / total_n, d)} "
            f"and {_round_display(hi / total_n, d)}, not {mean}.")


def _nearest_n(sentence: str, position: int, unit: Unit, col_n: Optional[int]) -> Optional[int]:
    if col_n:
        return col_n
    candidates = [(abs(m.start() - position), int(m.group("num").replace(",", ""))) for m in N_IN_TEXT.finditer(sentence)]
    candidates += [(abs(m.start() - position), int(m.group("num").replace(",", "")))
                   for m in COUNT_NOUN.finditer(sentence)
                   if not any(w in _STOP_ADJ for w in m.group("adj").split())]
    if not candidates:
        return None
    return min(candidates)[1]


def check_grim(doc: Document, assume_integer: bool, grim: CheckSummary, grimmer: CheckSummary,
               percent: CheckSummary) -> list[Finding]:
    findings: list[Finding] = []
    for unit in doc.units:
        if unit.section in UNCHECKED:
            continue
        if unit.kind == "row" and unit.table is not None:
            findings += _grim_table_row(unit, assume_integer, grim, grimmer, percent)
            continue
        if unit.kind == "row":
            continue
        for s_off, sent in sentences(unit):
            findings += _grim_sentence(unit, s_off, sent, assume_integer, grim, grimmer)
            for m in PERCENT_OF_N.finditer(sent):
                findings += _percent_of_n(unit, s_off + m.start(), sent, m, percent)
    return findings


def _mean_candidates(sentence: str) -> list[tuple[int, str, Optional[str]]]:
    out: dict[int, tuple[int, str, Optional[str]]] = {}
    sd_ok = bool(SD_LABEL.search(sentence)) and not SE_LABEL.search(sentence)
    for m in MEAN_APA.finditer(sentence):
        out[m.start("mean")] = (m.start("mean"), m.group("mean"), m.group("sd"))
    for m in MEAN_WORD.finditer(sentence):
        sd = m.group("sd3") or ((m.group("sd") or m.group("sd2")) if sd_ok else None)
        out.setdefault(m.start("mean"), (m.start("mean"), m.group("mean"), sd))
    if re.search(r"\bmean\b|\bM\b", sentence):
        for m in PLUS_MINUS.finditer(sentence):
            out.setdefault(m.start("mean"), (m.start("mean"), m.group("mean"), m.group("sd") if sd_ok else None))
    return sorted(out.values())


def _grim_one(unit: Unit, offset: int, text: str, position: int, mean: str, sd: Optional[str], n: int, items: int,
              grim: CheckSummary, grimmer: CheckSummary, where: str = "") -> list[Finding]:
    line = unit.line_at(offset)
    excerpt = _excerpt(text, position, position + len(mean))
    total_n = n * items
    if not grim_informative(mean, total_n):
        grim.not_informative += 1
        return []
    grim.assessed += 1
    if not grim_sums(mean, total_n):
        grim.candidates += 1
        assumption = (f"assuming each of the {items} items is a whole number" if items > 1
                      else "assuming one whole-number value per participant")
        return [_placed(Finding(check="grim", severity=Severity.major, line=line, excerpt=excerpt,
                                message=f"Mean {mean}{where} with n = {n} is not possible for whole-number data "
                                        f"({assumption}).",
                                arithmetic=_grim_arithmetic(mean, n, items),
                                suggestion="Check the mean and n against the data: the n behind this mean may differ "
                                           "(missing responses, exclusions), the data may not be whole numbers, or a "
                                           "digit may be mistyped."), unit, offset, offset + len(mean))]
    grim.consistent += 1
    if sd is None:
        return []
    if items > 1:
        grimmer.not_assessed.append(Skipped(line=line, excerpt=excerpt, reason="multi-item scale: GRIMMER needs "
                                                                               "single whole-number values"))
        return []
    verdict = grimmer_consistent(mean, sd, n)
    if verdict is None:
        grimmer.not_informative += 1
        return []
    grimmer.assessed += 1
    if verdict:
        grimmer.consistent += 1
        return []
    grimmer.candidates += 1
    s, h = float(sd), _half_ulp(sd)
    sums = grim_sums(mean, n)
    ranges = []
    for total in sums:
        q_lo = (n - 1) * max(0.0, s - h) ** 2 + total * total / n
        q_hi = (n - 1) * (s + h) ** 2 + total * total / n
        ranges.append(f"sum {total}: sum of squares between {q_lo:.3f} and {q_hi:.3f}")
    return [_placed(Finding(check="grimmer", severity=Severity.major, line=line, excerpt=excerpt,
                    message=f"SD {sd} with mean {mean}{where} and n = {n} is not possible for whole-number data.",
                    arithmetic=f"SD {sd} (±{h:g} rounding) implies, for each sum that fits the mean, "
                               + "; ".join(ranges) + ". The sum of squares of whole numbers is a whole number with "
                               "the same parity as their sum; none fits (sample or population SD).",
                    suggestion="Check the SD, the mean and n against the data, and whether the dispersion is an SD "
                               "and not a standard error."), unit, offset, offset + len(mean))]


def _grim_sentence(unit: Unit, s_off: int, sent: str, assume_integer: bool, grim: CheckSummary,
                   grimmer: CheckSummary) -> list[Finding]:
    means = _mean_candidates(sent)
    if not means:
        return []
    if not (assume_integer or INTEGER_CONTEXT.search(sent)):
        return []
    items_m = ITEMS.search(sent)
    items = int(items_m.group(1)) if items_m else 1
    out: list[Finding] = []
    for position, mean, sd in means:
        # "mean age 41.3 years" in a sentence about ratings is not a rating: judge each mean by its own words
        if not assume_integer and NOT_INTEGER.search(sent[max(0, position - 30):position + len(mean) + 12]):
            continue
        n = _nearest_n(sent, position, unit, None)
        if n is None:
            grim.not_assessed.append(Skipped(line=unit.line_at(s_off + position),
                                             excerpt=_excerpt(sent, position, position + len(mean)),
                                             reason="mean of whole-number data with no n in the sentence"))
            continue
        out += _grim_one(unit, s_off + position, sent, position, mean, sd, n, items, grim, grimmer)
    return out


def _percent_of_n(unit: Unit, offset: int, sent: str, m: re.Match[str], percent: CheckSummary) -> list[Finding]:
    pct, n = m.group("pct"), int(m.group("num").replace(",", ""))
    d = _decimals(pct)
    if n == 0 or 100 / n <= 10 ** -d:
        percent.not_informative += 1
        return []
    percent.assessed += 1
    h = _half_ulp(pct)
    target = float(pct) * n / 100
    ks = [k for k in range(max(0, math.floor(target) - 1), min(n, math.ceil(target) + 1) + 1)
          if abs(100 * k / n - float(pct)) <= h + 1e-9]
    if ks:
        percent.consistent += 1
        return []
    percent.candidates += 1
    lo, hi = math.floor(target), math.ceil(target) if math.ceil(target) != math.floor(target) else math.floor(target) + 1
    return [_placed(Finding(check="percent-of-n", severity=Severity.major, line=unit.line_at(offset),
                            excerpt=_excerpt(sent, m.start(), m.end()),
                            message=f"{pct}% of {n} is not a whole count.",
                            arithmetic=f"{pct}% × {n} = {target:.3f}; {lo}/{n} = {100 * lo / n:.{d + 2}f}% and "
                                       f"{hi}/{n} = {100 * hi / n:.{d + 2}f}%, neither of which rounds to {pct}%.",
                            suggestion="Check the percentage and its denominator."),
                    unit, offset, offset + m.end() - m.start())]


def _grim_table_row(unit: Unit, assume_integer: bool, grim: CheckSummary, grimmer: CheckSummary,
                    percent: CheckSummary) -> list[Finding]:
    table = unit.table
    assert table is not None
    if not unit.cells or unit.cells is table.header:
        return []
    label = unit.cells[0]
    context = f"{label} {table.caption}"
    out: list[Finding] = []
    count_pct = bool(re.search(r"\bn\s*\(\s*%\s*\)|\bno\.\s*\(\s*%\s*\)|\(%\)", context, re.IGNORECASE))
    mean_sd = bool(re.search(r"mean\s*(?:\(\s*SD\s*\)|±\s*SD)|\bM\s*\(\s*SD\s*\)", context, re.IGNORECASE))
    integer = assume_integer or (INTEGER_CONTEXT.search(label) and not NOT_INTEGER.search(label))
    for j, cell in enumerate(unit.cells[1:], start=1):
        n = table.col_n.get(j)
        cm = CELL_COUNT_PCT.match(cell)
        if cm and (count_pct or "%" in cell):
            if n is None:
                percent.not_assessed.append(Skipped(line=unit.line_at(0), excerpt=f"{label}: {cell}",
                                                    reason="count (%) cell with no column n"))
                continue
            k, pct = int(cm.group("k").replace(",", "")), cm.group("pct")
            percent.assessed += 1
            actual = 100 * k / n
            if k <= n and abs(actual - float(pct)) <= _half_ulp(pct) + 1e-9:
                percent.consistent += 1
                continue
            percent.candidates += 1
            header = table.header[j] if j < len(table.header) else f"column {j + 1}"
            at = _cell_offset(unit, j)
            out.append(_placed(Finding(check="table-percent", severity=Severity.major, line=unit.line_at(0),
                                       excerpt=f"{label}: {cell}",
                                       message=f"{table.label}, row '{label}', column '{header}': {k} of {n} is "
                                               f"{actual:.{max(1, _decimals(pct))}f}%, not {pct}%.",
                                       arithmetic=f"100 × {k} / {n} = {actual:.3f}.",
                                       suggestion="Recompute from the count and the column n, or correct the n in "
                                                  "the header."), unit, at, at + len(cell)))
            continue
        mm = CELL_MEAN_SD.match(cell)
        if mm and mean_sd and integer:
            if n is None:
                grim.not_assessed.append(Skipped(line=unit.line_at(0), excerpt=f"{label}: {cell}",
                                                 reason="mean (SD) cell with no column n"))
                continue
            items_m = ITEMS.search(context)
            out += _grim_one(unit, _cell_offset(unit, j), cell, 0, mm.group("mean"), mm.group("sd") or mm.group("sd2"), n,
                             int(items_m.group(1)) if items_m else 1, grim, grimmer,
                             where=f" ({table.label}, '{label}')")
    return out


# --------------------------------------------------------------------------------------------------
# Table arithmetic: column totals, and SEM against SD / sqrt(n)
# --------------------------------------------------------------------------------------------------

# A total row's label is the total word alone ("Total", "Sum", "All", "Grand total", "Total (n)"); a longer name that
# begins with it ("Total RNA-seq", "Total cholesterol", "All variants called") is a row of its own.
TOTAL_ROW = re.compile(r"^\W*(?:grand\s+)?(?:totals?|sum|overall|all)\W*(?:\([^)]*\))?\W*$", re.IGNORECASE)
CELL_NUMBER = re.compile(rf"^\s*(?P<num>{INT}(?:\.\d+)?)\s*(?P<pct>%)?\s*(?:[a-z][a-z ]{{0,24}})?$", re.IGNORECASE)
EMPTY_CELL = re.compile(r"^\s*(?:[-–—]{1,2}|n/?a|\.|)\s*$", re.IGNORECASE)
NOT_A_SUM = re.compile(r"mean|median|average|\bavg\b|\bsd\b|\bsem?\b|ratio|rate|%|percent|proportion|fraction|score|"
                       r"p[- ]?value|\bci\b|±|range|\bmin|\bmax|time|age\b|accuracy|recall|precision|auc|\bf1\b|"
                       r"\br2\b|÷|fold|ram|cpu|memory|correlat|\br\b|\brho\b|ρ|pearson|spearman|coefficient|"
                       r"\bbeta\b|β|odds|hazard|effect|density|concentration|dose", re.IGNORECASE)
TOTAL_CUE = re.compile(r"\b(?:total|in all|altogether|overall|combined|together|sum|holds?|contains?|"
                       r"compris\w+)\b", re.IGNORECASE)
N_HEADER = re.compile(r"^\s*(?:n|no\. of runs|number of (?:runs|samples|replicates))\b(?!\s*\(\s*%)", re.IGNORECASE)
SEM_HEADER = re.compile(r"\bSEM?\b|standard error", re.IGNORECASE)
SD_HEADER = re.compile(r"\bSD\b|standard deviation", re.IGNORECASE)
PM_CELL = re.compile(rf"^\s*-?{INT}(?:\.\d+)?\s*±\s*(?P<num>{INT}(?:\.\d+)?)\s*$")


def _cell_value(cell: str) -> Optional[str]:
    m = CELL_NUMBER.match(cell)
    return m.group("num") if m else None


def _noun_forms(header: str) -> set[str]:
    words = re.findall(r"[A-Za-z]{3,}", header)
    if not words:
        return set()
    w = words[-1].lower()
    forms = {w, w + "s", w[:-1] if w.endswith("s") else w}
    if w.endswith("ies"):
        forms.add(w[:-3] + "y")
    if w.endswith("y"):
        forms.add(w[:-1] + "ies")
    return forms


def _column_sum(j: int, rows: list[Unit]) -> tuple[list[str], Optional[str]]:
    """The numbers in column j of the data rows, or why the column cannot be added up."""
    literals: list[str] = []
    for row in rows:
        cell = row.cells[j] if j < len(row.cells) else ""
        if EMPTY_CELL.match(cell):
            continue
        literal = _cell_value(cell)
        if literal is None:
            return literals, f"cell '{cell}' (row '{row.cells[0]}') is not a plain number"
        literals.append(literal)
    if len(literals) >= 2 and all("." in v and abs(float(v.replace(",", ""))) <= 1 for v in literals):
        return literals, "its cells are values between -1 and 1 (correlations, ratios or rates), not counts"
    return literals, None if len(literals) >= 2 else "fewer than two numbers to add"


def check_tables(doc: Document, totals: CheckSummary, sem: CheckSummary) -> list[Finding]:
    findings: list[Finding] = []
    tables = {id(u.table): u.table for u in doc.units if u.table is not None and u.kind == "row"}
    for table in tables.values():
        if table is None or len(table.rows) < 3 or any(u.section in UNCHECKED for u in table.rows[:1]):
            continue
        header = table.header
        body = table.rows[1:]
        total_at = next((k for k, row in enumerate(body) if row.cells and TOTAL_ROW.match(row.cells[0])), None)
        data = body[:total_at] if total_at is not None else body
        findings += _table_totals(doc, table, header, data, body[total_at] if total_at is not None else None, totals)
        findings += _table_sem(table, header, data, sem)
    return findings


def _text_totals(doc: Document, table: Table, forms: set[str]) -> list[tuple[Unit, int, str]]:
    """(unit, offset, number) for each sentence that cites the table and states a total of this column's noun."""
    out: list[tuple[Unit, int, str]] = []
    if not forms:
        return out
    noun = re.compile(rf"(?<![\w.,])(?P<num>{INT})\s+(?:[a-z-]+\s+){{0,2}}(?:{'|'.join(sorted(forms))})\b")
    for unit in doc.units:
        if unit.kind != "prose" or unit.section in UNCHECKED:
            continue
        cites = (table.ref_key and f"\\ref{{{table.ref_key}}}" in unit.text) or (
            table.label.startswith("Table") and re.search(rf"\b{re.escape(table.label)}\b", unit.text))
        if not cites:
            continue
        for s_off, sent in sentences(unit):
            if TOTAL_CUE.search(sent):
                out += [(unit, s_off + m.start(), m.group("num")) for m in noun.finditer(sent)]
    return out


def _table_totals(doc: Document, table: Table, header: list[str], data: list[Unit], total_row: Optional[Unit],
                  summary: CheckSummary) -> list[Finding]:
    """A column's total, in a total row or in a sentence that cites the table, against the sum of its cells."""
    out: list[Finding] = []
    for j in range(1, len(header)):
        name = header[j]
        stated = _cell_value(total_row.cells[j]) if total_row is not None and j < len(total_row.cells) else None
        texts = [] if NOT_A_SUM.search(name) else _text_totals(doc, table, _noun_forms(name))
        if stated is None and not texts:
            continue
        where_line = total_row.line_at(0) if stated is not None else texts[0][0].line_at(texts[0][1])
        literals, reason = _column_sum(j, data)
        if NOT_A_SUM.search(name) or reason:
            summary.not_assessed.append(Skipped(line=where_line, excerpt=name, reason=f"{table.label}, column "
                                                f"'{name}': {reason or 'not a column of counts'}"))
            continue
        column = sum(float(v.replace(",", "")) for v in literals)
        rounding = lambda v: _half_ulp(v) if "." in v else 0.0  # noqa: E731  (whole-number cells are exact counts)
        tolerance = sum(rounding(v) for v in literals)
        place = f"{table.label} ({table.ref_key})" if table.ref_key else table.label
        claims = [(stated, f"the total row says {total_row.cells[j]} (line {total_row.line_at(0)})",
                   total_row.line_at(0), total_row, _cell_offset(total_row, j), len(total_row.cells[j]))
                  ] if stated is not None else []
        claims += [(number, f"the text says {number} (line {unit.line_at(offset)})", unit.line_at(offset), unit, offset,
                    len(number)) for unit, offset, number in texts]
        wrong = [c for c in claims if abs(column - float(c[0].replace(",", ""))) > tolerance + rounding(c[0]) + 1e-9]
        summary.assessed += 1
        if not wrong:
            summary.consistent += 1
            continue
        summary.candidates += 1
        in_row = stated is not None and wrong[0][2] == total_row.line_at(0)
        shown = f"{column:.{max(_decimals(v) for v in literals)}f}"
        out.append(_placed(Finding(check="table-total", severity=Severity.major if in_row else Severity.minor,
                                   line=wrong[0][2], excerpt=f"{place}: {name}",
                                   message=f"{place}, column '{name}': the cells add up to {shown}, but "
                                           + "; ".join(c[1] for c in wrong) + ".",
                                   arithmetic=" + ".join(literals) + f" = {shown}"
                                              + (f" (± {tolerance:g} from the cells' rounding)." if tolerance >= 0.05
                                                 else "."),
                                   suggestion="Recount the column, or say what the total covers if it includes items "
                                              "the table leaves out."),
                           wrong[0][3], wrong[0][4], wrong[0][4] + wrong[0][5]))
    return out


def _table_sem(table: Table, header: list[str], data: list[Unit], summary: CheckSummary) -> list[Finding]:
    n_col = next((j for j, h in enumerate(header) if N_HEADER.match(h)), None)
    sem_col = next((j for j, h in enumerate(header) if SEM_HEADER.search(h)), None)
    sd_col = next((j for j, h in enumerate(header) if SD_HEADER.search(h) and not SEM_HEADER.search(h)), None)
    if n_col is None or sem_col is None or sd_col is None:
        return []
    out: list[Finding] = []
    for row in data:
        cells = row.cells
        if max(n_col, sem_col, sd_col) >= len(cells):
            continue
        n_lit = _cell_value(cells[n_col])
        sem_m = PM_CELL.match(cells[sem_col])
        sem_lit = sem_m.group("num") if sem_m else _cell_value(cells[sem_col])
        sd_m = PM_CELL.match(cells[sd_col])
        sd_lit = sd_m.group("num") if sd_m else _cell_value(cells[sd_col])
        if not (n_lit and sem_lit and sd_lit):
            if any(not EMPTY_CELL.match(cells[k]) for k in (n_col, sem_col, sd_col)):
                summary.not_assessed.append(Skipped(line=row.line_at(0), excerpt=f"{cells[0]}",
                                                    reason=f"{table.label}: n, SEM or SD is not a plain number"))
            continue
        n = int(float(n_lit.replace(",", "")))
        if n < 2:
            continue
        sd, h_sd = float(sd_lit.replace(",", "")), _half_ulp(sd_lit)
        se, h_se = float(sem_lit.replace(",", "")), _half_ulp(sem_lit)
        lo, hi = max(0.0, sd - h_sd) / math.sqrt(n), (sd + h_sd) / math.sqrt(n)
        summary.assessed += 1
        if _overlaps((lo, hi), (se - h_se, se + h_se)):
            summary.consistent += 1
            continue
        summary.candidates += 1
        at = _cell_offset(row, sem_col)
        out.append(_placed(Finding(check="sem-sd", severity=Severity.major, line=row.line_at(0), excerpt=f"{cells[0]}",
                           message=f"{table.label}, row '{cells[0]}': SEM {sem_lit} does not match SD {sd_lit} and "
                                   f"n = {n}.",
                           arithmetic=f"SD / √n = {sd_lit} / √{n} = {sd / math.sqrt(n):.{_decimals(sem_lit) + 2}f} "
                                      f"(between {lo:.{_decimals(sem_lit) + 2}f} and {hi:.{_decimals(sem_lit) + 2}f} "
                                      f"with the SD's rounding), not {sem_lit}.",
                           suggestion="Recompute the SEM from the SD and the number of runs, or check which n each "
                                      "statistic was computed over."), row, at, at + len(cells[sem_col])))
    return out


# --------------------------------------------------------------------------------------------------
# 3. Test statistics and their p-values
# --------------------------------------------------------------------------------------------------

P_NUMBER = r"(?P<p>(?:\d+(?:\.\d+)?|\.\d+)(?:\s*[×x*]\s*10\s*\^?\s*[-–]?\s*\d+|[eE][-–]?\d+)?)"
STAT_RE = re.compile(
    r"(?<![\w^])(?P<kind>t|F|r|z|Z|χ2|X2|chi[- ]?squared?|chi2)"
    # The two df of an F are separated by a comma, a semicolon or a space alone ("F(2 1728)").
    r"\s*(?:[(\[]\s*(?P<df1>\d+(?:\.\d+)?)\s*(?:(?:[,;]\s*|\s+)(?P<df2>\d+(?:\.\d+)?))?\s*(?:,\s*[nN]\s*=\s*[\d,]+\s*)?[)\]])?"
    r"\s*(?P<op>=|<|>|≤|≥)\s*(?P<stat>[-–]?\s*(?:\d+(?:\.\d+)?|\.\d+))"
    # Between the statistic and its p: no semicolon, except one right before the p ("(95% CI 0.8 to 0.9; p = .01)").
    r"(?P<mid>(?:[^;]|;(?=\s*[pP](?:[- ]?value)?\s*[<>=≤≥])){0,45}?)"
    r"(?<![\w])[pP](?:[- ]?value)?\s*(?P<prel><=|>=|=|<|>|≤|≥)\s*" + P_NUMBER)
LOOSE_STAT = re.compile(r"(?<![\w^])(?:t|F|r|z|Z|χ2|X2|chi[- ]?squared?|chi2)\s*(?:[(\[][^)\]]{0,25}[)\]])?\s*(?:=|<|>|≤|≥)"
                        r"\s*[-–]?\s*\.?\d")
OTHER_TESTS = re.compile(r"(?<![\w])(?:U|W|H|V|Q|D)\s*(?:[(\[][^)\]]{0,15}[)\]])?\s*=\s*\d[^;]{0,40}?\b[pP]\s*[=<>≤]")
LONE_P = re.compile(r"(?<![\w])[pP](?:[- ]?value)?\s*(?:<=|=|<|≤)\s*(?:\d+(?:\.\d+)?|\.\d+)")
ONE_TAILED = re.compile(r"one[- ]tailed|one[- ]sided|directional (?:test|hypothes)", re.IGNORECASE)
ADJUSTED = re.compile(r"bonferroni|holm|benjamini|hochberg|\bfdr\b|false discovery|adjusted|corrected|\bq[- ]values?\b",
                      re.IGNORECASE)
ALPHA_RES = [
    re.compile(r"(?<!cronbach's )(?<!cronbach )(?:α|alpha|significance (?:level|threshold))\s*(?:of|=|was set (?:at|to)|<|≤|:)"
               r"\s*(0?\.\d+)", re.IGNORECASE),
    re.compile(r"[pP]\s*(?:<|≤|<=)\s*(0?\.\d+)\s+(?:was|were) (?:considered|deemed|taken as|regarded as|defined as) "
               r"(?:statistically )?significant", re.IGNORECASE),
    re.compile(r"significan(?:ce|t) (?:was set |was defined )?at (?:[pP]\s*(?:<|≤)\s*)?(0?\.\d+)", re.IGNORECASE),
]


def _parse_p(text: str) -> tuple[float, float]:
    """(value, half rounding unit) for '.04', '0.040', '1.2 × 10^-5', '1.2e-5'."""
    text = text.replace("–", "-").replace(" ", "")
    m = re.match(r"(\d+(?:\.\d+)?|\.\d+)(?:[×x*]10\^?(-?\d+)|[eE](-?\d+))?$", text)
    if not m:
        raise ValueError(text)
    mantissa = m.group(1)
    exponent = int(m.group(2) or m.group(3) or 0)
    return float(mantissa) * 10 ** exponent, _half_ulp(mantissa) * 10 ** exponent


def find_alpha(text: str) -> tuple[float, str]:
    values = []
    for rx in ALPHA_RES:
        for m in rx.finditer(text):
            v = float(m.group(1))
            if 0.001 <= v <= 0.1:
                values.append(v)
    distinct = sorted(set(values))
    if len(distinct) == 1:
        return distinct[0], "stated in the text"
    if len(distinct) > 1:
        return 0.05, f"default (the text states several: {', '.join(f'{v:g}' for v in distinct)}; pass --alpha)"
    return 0.05, "default (none stated)"


def _p_interval(kind: str, stat: float, h: float, df1: Optional[float], df2: Optional[float],
                hdf1: float, hdf2: float) -> tuple[float, float]:
    """Range of the recomputed p over the rounding intervals of the statistic and the df."""
    lo_x, hi_x = max(0.0, abs(stat) - h), abs(stat) + h
    if kind == "r":
        lo_x, hi_x = min(lo_x, 1.0), min(hi_x, 1.0)
    values = []
    for x in (lo_x, hi_x):
        for d1 in ((df1 - hdf1, df1 + hdf1) if df1 is not None else (None,)):
            for d2 in ((df2 - hdf2, df2 + hdf2) if df2 is not None else (None,)):
                if kind == "z":
                    values.append(p_z(x))
                elif kind == "t":
                    values.append(p_t(x, d1))
                elif kind == "r":
                    values.append(p_r(x, d1))
                elif kind == "F":
                    values.append(p_f(x, d1, d2))
                else:
                    values.append(p_chi2(x, d1))
    return min(values), max(values)


def _kind(raw: str) -> str:
    if raw in ("t", "F", "r"):
        return raw
    if raw in ("z", "Z"):
        return "z"
    return "chi2"


def _overlaps(a: tuple[float, float], b: tuple[float, float]) -> bool:
    return a[0] <= b[1] + 1e-12 and b[0] <= a[1] + 1e-12


def _fmt_p(p: float) -> str:
    return f"{p:.2e}" if p < 1e-4 else f"{p:.4f}"


def check_statistics(doc: Document, alpha: float, summary: CheckSummary,
                     results: list[StatResult]) -> tuple[list[Finding], int, int]:
    findings: list[Finding] = []
    lone_p = other_tests = 0
    one_tailed_anywhere = bool(ONE_TAILED.search(doc.text))
    for unit in doc.units:
        if unit.section in UNCHECKED:
            continue
        for s_off, sent in sentences(unit):
            parsed_spans: list[tuple[int, int]] = []
            position = 0
            while (m := STAT_RE.search(sent, position)) is not None:
                inner = LOOSE_STAT.search(m.group("mid"))
                if inner:  # another statistic sits between this one and the p-value: resume from that one
                    position = m.start("mid") + inner.start()
                    continue
                position = m.end()
                parsed_spans.append(m.span())
                finding = _check_one(unit, s_off, sent, m, alpha, one_tailed_anywhere, summary, results)
                if finding:
                    findings.append(_placed(finding, unit, s_off + m.start(), s_off + m.end()))
            for m in LOOSE_STAT.finditer(sent):
                if any(a <= m.start() < b for a, b in parsed_spans):
                    continue
                window = sent[m.start():m.start() + 80]
                if not re.search(r"(?<![\w])[pP](?:[- ]?value)?\s*(?:<=|>=|=|<|>|≤|≥)", window):
                    continue
                summary.not_assessed.append(Skipped(line=unit.line_at(s_off + m.start()),
                                                    excerpt=_excerpt(sent, m.start(), m.end()),
                                                    reason="test statistic and p-value could not be parsed together"))
            other_tests += len(OTHER_TESTS.findall(sent))
            lone_p += sum(1 for m in LONE_P.finditer(sent) if not any(a <= m.start() < b for a, b in parsed_spans))
    return findings, lone_p, other_tests


# A coefficient of determination with its p, and further values of the same sentence written the same way
# ("R-squared values as high as 0.90 (p = 0.0004) or 0.83 (p = 0.003)").
R2_NAME = re.compile(r"(?<![\w^])(?:[Rr]\s?\^?2\^?(?!\d)|(?i:r[- ]squared|coefficients? of determination))")
R2_VALUE = re.compile(r"(?P<stat>(?<![\d.])0?\.\d+)\s*[,;(\[]?\s*(?:and\s+)?[pP](?:[- ]?value)?\s*(?P<prel>=|<|≤)\s*" + P_NUMBER)


def _reported(rel: str, literal: str) -> tuple[float, float]:
    value, half = _parse_p(literal)
    return (max(0.0, value - half), min(1.0, value + half)) if rel == "=" else (0.0, value or half)


def check_r_squared(doc: Document, summary: CheckSummary) -> tuple[list[Finding], int]:
    """R² beside a p: with one predictor the p follows from |r| = √R² and n. A pair that fits only when the printed
    value is read as r itself is a possible label error; one that fits no reading may come from several predictors."""
    findings: list[Finding] = []
    read = 0
    for unit in doc.units:
        if unit.section in UNCHECKED:
            continue
        for s_off, sent in sentences(unit):
            name = R2_NAME.search(sent)
            if not name:
                continue
            pairs = [m for m in R2_VALUE.finditer(sent, name.end())
                     if not re.search(r"(?<![\w])(?:r|ρ|rho|t|F|z|β|D)\s*=\s*$", sent[:m.start()])]
            if not pairs:
                continue
            read += len(pairs)
            values = [(float(m.group("stat")), _half_ulp(m.group("stat")), _reported(m.group("prel"), m.group("p")))
                      for m in pairs]
            stated = _correlation_n(unit, s_off, sent, pairs[0].start())
            as_square, as_r = ([n for n in range(4, 501) if all(n in fit for fit in fits)] for fits in (
                [set(fitting_n(v, h, p, squared)) for v, h, p in values] for squared in (True, False)))
            shown = ", ".join(f"{m.group('stat')} (p {m.group('prel')} {m.group('p')})" for m in pairs)
            exact = all(m.group("prel") == "=" for m in pairs)
            line, at, end = unit.line_at(s_off + pairs[0].start()), pairs[0].start(), pairs[-1].end()
            if (stated and stated[0] in as_square) or (not stated and (as_square or not exact)):
                if stated:
                    summary.assessed += 1
                    summary.consistent += 1
                else:
                    summary.not_assessed.append(Skipped(line=line, excerpt=shown, reason="R² with no n stated"))
                continue
            fits_r = [stated[0]] if stated and stated[0] in as_r else [] if stated else as_r
            if not fits_r:
                summary.not_assessed.append(Skipped(line=line, excerpt=shown, reason=(
                    f"these p-values do not follow from R² with one predictor{f' and n = {stated[0]}' if stated else ''}; "
                    "a model with several predictors would explain it")))
                continue
            summary.assessed += 1
            summary.candidates += 1
            n_text = f"n = {fits_r[0]}" if len(fits_r) == 1 else f"n from {fits_r[0]} to {fits_r[-1]}"
            source = f" (from {stated[1]})" if stated else ""
            recomputed = "; ".join(
                f"{m.group('stat')} at n = {fits_r[0]} gives p = {_fmt_p(p_r(math.sqrt(v), fits_r[0] - 2))} as R² and "
                f"{_fmt_p(p_r(v, fits_r[0] - 2))} as r" for m, (v, _, _) in zip(pairs, values))
            findings.append(_placed(Finding(
                check="statcheck", severity=Severity.minor, line=line, excerpt=shown,
                message=f"{'The values' if len(pairs) > 1 else 'The value'} printed as R² may be r: "
                        f"{'their p-values fit' if len(pairs) > 1 else 'its p-value fits'} a correlation coefficient at "
                        f"{n_text}{source}, and no {'such n' if stated else 'n up to 500'} fits R² with one predictor.",
                arithmetic=recomputed + ".",
                suggestion="Check against the analysis output whether r or R² is printed, correct the label or the "
                           "value, and state n beside it."), unit, s_off + at, s_off + end))
    return findings, read


GROUP_SHARE = re.compile(rf"(?<![\w.,/])(?P<k>{INT}|{_WORD_COUNT}|one|none)\s*(?:/|\s(?:out\s+)?of\s+(?:the\s+)?)\s*(?P<n>{INT})\b(?![/.]\d)")


def check_group_p(doc: Document, summary: CheckSummary) -> tuple[list[Finding], int]:
    """k of n in two or more groups and one p in the same sentence: the usual tests for the groups as printed and for
    each pooling of neighbours, so a p that belongs to other groups than those printed is seen."""
    findings: list[Finding] = []
    read = 0
    for unit in doc.units:
        if unit.section in UNCHECKED or unit.kind == "row":
            continue
        for s_off, sent in sentences(unit):
            p_values = list(LONE_P.finditer(sent))
            if len(p_values) != 1 or LOOSE_STAT.search(sent):
                continue
            groups = [(1 if m.group("k") == "one" else 0 if m.group("k") == "none" else _count_value(m.group("k")),
                       int(m.group("n").replace(",", ""))) for m in GROUP_SHARE.finditer(sent)]
            shown = re.search(r"(<=|=|<|≤)\s*(" + NUM + r")", p_values[0].group())
            if not 2 <= len(groups) <= 6 or any(k > n or n < 2 for k, n in groups) or not shown:
                continue
            tests = group_tests(groups)
            if not tests:
                continue
            read += 1
            rel = "=" if shown.group(1) == "=" else "<"
            reported = _reported(rel, shown.group(2))
            line, at = unit.line_at(s_off + p_values[0].start()), p_values[0]
            values = ", ".join(f"{name} {_fmt_p(p)}" for name, p in tests.items())
            if any(_overlaps(reported, (p, p)) for p in tests.values()):
                summary.assessed += 1
                summary.consistent += 1
                continue
            printed = " / ".join(f"{k} of {n}" for k, n in groups)
            pooled = [(label, name, p) for label, joined in poolings(groups)[1:]
                      for name, p in group_tests(joined).items() if rel == "=" and _overlaps(reported, (p, p))]
            if not pooled:
                summary.not_assessed.append(Skipped(line=line, excerpt=f"{printed}, {at.group()}", reason=(
                    f"no usual test on these groups gives this p ({values}); the test may use other data or a model")))
                continue
            summary.assessed += 1
            summary.candidates += 1
            label, name, p = pooled[0]
            findings.append(_placed(Finding(
                check="statcheck", severity=Severity.minor, line=line, excerpt=f"{printed}, {at.group()}",
                message=f"the printed p does not fit the {len(groups)} groups printed, and fits {label} ({name}).",
                arithmetic=f"For {printed}: {values}. For {label}: {name} {_fmt_p(p)}. Reported: {at.group()}.",
                suggestion="Name the test and the groups it compared, one-sided or two-sided, and say why groups were "
                           "joined if they were."), unit, s_off + at.start(), s_off + at.end()))
    return findings, read


def _correlation_n(unit: Unit, s_off: int, sent: str, position: int) -> Optional[tuple[int, str]]:
    """The n a correlation was computed over, when no df is printed: an n in its sentence (a total first, else the
    nearest), else a total n earlier in its paragraph, else the paragraph's only n, else its table's column n."""
    def total(text: str) -> Optional[re.Match[str]]:
        found = list(OVERALL_N.finditer(text))
        return found[-1] if found else None
    here = total(sent)
    if here:
        return int(here.group("num").replace(",", "")), f"“{here.group().strip()}” in the same sentence"
    ns = list(N_IN_TEXT.finditer(sent))
    if ns:
        near = min(ns, key=lambda x: abs(x.start() - position))
        return int(near.group("num").replace(",", "")), f"“{near.group().strip()}” in the same sentence"
    before = unit.text[:s_off]
    earlier = total(before)
    if earlier:
        return int(earlier.group("num").replace(",", "")), f"“{earlier.group().strip()}” earlier in the paragraph"
    ns = {int(x.group("num").replace(",", "")) for x in N_IN_TEXT.finditer(unit.text)}
    if len(ns) == 1:
        return ns.pop(), "the paragraph's n"
    if unit.kind == "row" and unit.table is not None and unit.table.col_n:
        values = set(unit.table.col_n.values())
        if len(values) == 1:
            return values.pop(), "the table's n"
    return None


def _check_one(unit: Unit, s_off: int, sent: str, m: re.Match[str], alpha: float, one_tailed_anywhere: bool,
               summary: CheckSummary, results: list[StatResult]) -> Optional[Finding]:
    kind = _kind(m.group("kind"))
    line = unit.line_at(s_off + m.start())
    excerpt = sent[m.start():m.end()].strip()
    df1_s, df2_s = m.group("df1"), m.group("df2")
    if df1_s is None:
        df_mid = re.search(r"\bdf\s*=\s*(\d+(?:\.\d+)?)", m.group("mid"))
        df1_s = df_mid.group(1) if df_mid else None
    n_note = ""
    if kind == "r" and df1_s is None:  # a correlation's df is n - 2: take the n the sentence, its paragraph or table gives
        n_found = _correlation_n(unit, s_off, sent, m.start())
        if n_found is not None and n_found[0] > 2:
            df1_s = str(n_found[0] - 2)
            n_note = f" (df = n − 2, from {n_found[1]})"
    missing = {"t": df1_s is None, "r": df1_s is None, "chi2": df1_s is None, "F": df1_s is None or df2_s is None,
               "z": False}[kind]
    if missing:
        summary.not_assessed.append(Skipped(line=line, excerpt=excerpt, reason="no degrees of freedom stated"))
        return None
    if m.group("op") != "=":
        summary.not_assessed.append(Skipped(line=line, excerpt=excerpt, reason="statistic reported as a bound"))
        return None
    stat_s = m.group("stat").replace("–", "-").replace(" ", "")
    stat = float(stat_s)
    if kind == "r" and abs(stat) > 1:
        summary.assessed += 1
        summary.candidates += 1
        return Finding(check="statcheck", severity=Severity.major, line=line, excerpt=excerpt,
                       message=f"A correlation of {stat_s} is impossible (|r| ≤ 1).",
                       suggestion="Check the coefficient; it may be another statistic.")
    try:
        p_val, p_h = _parse_p(m.group("p"))
    except ValueError:
        summary.not_assessed.append(Skipped(line=line, excerpt=excerpt, reason="p-value could not be read"))
        return None
    df1 = float(df1_s) if df1_s else None
    df2 = float(df2_s) if df2_s else None
    two = _p_interval(kind, stat, _half_ulp(stat_s), df1, df2, _half_ulp(df1_s) if df1_s and "." in df1_s else 0.0,
                      _half_ulp(df2_s) if df2_s and "." in df2_s else 0.0)
    one = (two[0] / 2, two[1] / 2) if kind in ("t", "z", "r") else None
    rel = {"<=": "≤", ">=": "≥"}.get(m.group("prel"), m.group("prel"))
    note = ""
    if rel == "=" and p_val == 0:
        reported = (0.0, p_h)
        note = "p reported as zero; report it as a bound (for example p < .001)."
    elif rel == "=":
        reported = (max(0.0, p_val - p_h), min(1.0, p_val + p_h))
    elif rel in ("<", "≤") and p_val == 0:  # "p ≤ 0.000" is a rounded zero: below half its last digit
        reported = (0.0, p_h)
        note = "p written as below zero; report it as a bound (for example p < .001)."
    elif rel in ("<", "≤"):
        reported = (0.0, p_val)
    else:
        reported = (p_val, 1.0)
    summary.assessed += 1
    df_text = ", ".join(x for x in (df1_s, df2_s) if x)
    stat_text = f"{m.group('kind')}({df_text}) = {stat_s}" if df_text else f"{m.group('kind')} = {stat_s}"
    tails_here = bool(ONE_TAILED.search(sent))
    status = "consistent"
    if _overlaps(reported, two):
        pass
    elif one and _overlaps(reported, one) and tails_here:
        status = "consistent-one-tailed"
    else:
        status = "inconsistent"
    result = StatResult(line=line, excerpt=excerpt, test=kind, df=[x for x in (df1, df2) if x is not None],
                        statistic=stat_s, reported_p=f"p {rel} {m.group('p')}", p_two_tailed=two,
                        p_one_tailed=one, status=status, note=note)
    results.append(result)
    if status != "inconsistent":
        summary.consistent += 1
        return None
    # The reported decision against the computed one, each only where it is determinate.
    if rel == "=":
        reported_sig: Optional[bool] = p_val < alpha
    elif rel in ("<", "≤"):
        reported_sig = True if p_val <= alpha else None
    else:
        reported_sig = False if p_val >= alpha else None
    computed_sig = True if two[1] < alpha else False if two[0] >= alpha else None
    gross = reported_sig is not None and computed_sig is not None and reported_sig != computed_sig
    adjusted = bool(ADJUSTED.search(sent)) and reported[0] > two[1]
    one_match = one is not None and _overlaps(reported, one)
    one_note = ""
    if one_match:
        one_note = (" The value matches a one-tailed test; the paper mentions one-tailed tests elsewhere, so say beside "
                    "this result if it was one." if one_tailed_anywhere else
                    " The value matches a one-tailed test, which the text does not state.")
    computed_text = f"{_fmt_p(two[0])}–{_fmt_p(two[1])}" if _fmt_p(two[0]) != _fmt_p(two[1]) else _fmt_p(two[0])
    arithmetic = (f"{stat_text} gives a {'two-tailed ' if one else ''}p of {computed_text} (allowing for the rounding "
                  f"of the statistic{' and df' if df1_s and '.' in df1_s else ''})"
                  + (f"; one-tailed {_fmt_p(one[0])}–{_fmt_p(one[1])}" if one else "")
                  + f". Reported: p {rel} {m.group('p')}." + n_note)
    summary.candidates += 1
    if adjusted:
        result.status = "adjusted?"
        return Finding(check="statcheck", severity=Severity.info, line=line, excerpt=excerpt,
                       message="Reported p is larger than the p recomputed from the statistic; the sentence mentions a "
                               "multiplicity adjustment, which would explain it.",
                       arithmetic=arithmetic, suggestion="Confirm the p is adjusted and say which adjustment.")
    if gross:
        result.status = "gross"
        direction = ("significant" if reported_sig else "not significant")
        return Finding(check="statcheck", severity=Severity.major, line=line, excerpt=excerpt,
                       message=f"Gross inconsistency: the reported p reads as {direction} at α = {alpha:g}, the "
                               f"recomputed p does not.",
                       arithmetic=arithmetic + one_note,
                       suggestion="Recheck the statistic, the df and the p against the analysis output; if a one-tailed "
                                  "or adjusted test was used, say so beside the result.")
    return Finding(check="statcheck", severity=Severity.minor, line=line, excerpt=excerpt,
                   message="The reported p does not match the p recomputed from the test statistic and df (the "
                           "conclusion at α = {:g} is unchanged).".format(alpha),
                   arithmetic=arithmetic + one_note,
                   suggestion="Recheck the statistic, the df and the p against the analysis output.")


# --------------------------------------------------------------------------------------------------


# A design constant: a threshold, a cut-off, a count of agreeing runs, a tuning factor, a mapping of categories.
COUNT = r"(?:\d+|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve)"
CONSTANT = re.compile(
    rf"\bat least\s+{COUNT}\s+(?:of|out of)\s+(?:the\s+)?{COUNT}\b|\b{COUNT}\s+(?:of|out of)\s+(?:the\s+)?{COUNT}\s+"
    r"(?:replicate|run|sample|genome|seed|read|model|annotator)s?\b|"
    r"\b(?:outer(?:most)?|top|bottom|upper|lower)\s+\d+(?:\.\d+)?\s*%|\bfactor of\s+\d+(?:\.\d+)?|"
    r"\b(?:threshold|cut-?off|cutoff)\s+(?:of\s+|at\s+|=\s*)?\d+(?:\.\d+)?|\bscaled by\s+(?:a factor of\s+)?\d+(?:\.\d+)?|"
    r"\bweight(?:ed)?\s+(?:of|by)\s+\d+(?:\.\d+)?|\b\w+\s+(?:labels|categories|classes|bins|tiers|levels)\s+(?:are\s+|were\s+)?"
    r"(?:mapped|grouped|collapsed|merged)\s+(?:to|into|onto)\b|"
    # Training constants (a network's settings, otherwise none found): a learning rate, momentum,
    # batch size, dropout, weight decay, a count of iterations or trials, a value "set to" a number.
    r"\b(?:learning rate|momentum|batch size|dropout(?: rate)?|weight decay|patience|temperature|margin)\s+"
    r"(?:of\s+|=\s*|was\s+|is\s+)?[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?|\blr\s*=\s*[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?|"
    r"\b\d[\d,]*(?:\.\d+)?\s*k?\s+(?:iterations|epochs|training steps|steps|trials|warm-?up steps)\b|"
    r"\b(?:set|fixed|clipped|capped)\s+(?:to|at)\s+[-+]?\d+(?:\.\d+)?(?:e[-+]?\d+)?", re.IGNORECASE)
# A constant written as a comparison, with its variable: "FSR > 20%", "NG80>1000", "EFL ≥ 100 bp", "a canonical
# correlation exceeding 0.999", "coverage below 10", "at least 5 reads". The variable is the word (or the words)
# before the comparator; a p-value, q-value or FDR cut-off is a convention and is left out.
_CMP_NUM = r"[-+]?\d[\d,]*(?:\.\d+)?(?:e[-+]?\d+)?\s*(?:%|bp|kb|Mb|nt|x|×|reads|fold)?"
COMPARISON = re.compile(
    rf"(?P<var>\b[A-Za-z][\w./-]*?)\s*(?P<op>>=|<=|≥|≤|>|<|⩾|⩽)\s*(?P<num>{_CMP_NUM})(?!\w|\.\d)|"
    rf"(?P<wvar>\b[A-Za-z][\w./-]*(?:\s+[A-Za-z][\w./-]*){{0,2}}?)\s+(?:(?:was|were|is|are|be|being)\s+)?"
    rf"(?P<word>exceed(?:s|ed|ing)?|(?:greater|higher|larger|more|lower|less|smaller|fewer) than|above|below|at least|at most|"
    rf"not (?:less|more) than|under|over)\s+(?:(?:a|an|the)\s+)?(?:(?:threshold|cut-?off|value) of\s+)?"
    rf"(?P<wnum>{_CMP_NUM})(?!\w|\.\d)", re.IGNORECASE)
CONVENTIONAL = re.compile(r"^(?:p|q|n|p-?values?|q-?values?|p\.?adj(?:usted)?|adjusted p(?:-?values?)?|fdr|alpha|α|"
                          r"\w*p-?values?)$", re.IGNORECASE)
# Outside the Methods a comparison is a constant only in a sentence that applies it as a rule.
RULE_VERB = re.compile(r"\b(?:classif|categori[sz]|defin|consider|exclud|remov|discard|retain|kept|keep|filter|"
                       r"select|flag|label|call(?:ed)?\b|requir|threshold|cut-?off|deemed|treated as|regarded as|"
                       r"assigned|grouped|merg|collaps|combin|pool|trimm|mask|drop|accept|reject|"
                       r"only (?:samples|genes|reads|datasets|batches|cells))", re.IGNORECASE)
# In the design sections a condition applies a comparison as a rule too: "merged when their correlation exceeds 0.999".
CONDITION = re.compile(r"\b(?:when|if|unless)\b", re.IGNORECASE)
_NOT_VARIABLE = {"than", "and", "or", "of", "the", "a", "an", "with", "to", "in", "at", "for", "by", "on", "from",
                 "that", "which", "was", "were", "is", "are", "be", "not", "all", "any", "each", "only", "values",
                 "value", "when", "where", "if", "had", "have", "has", "we", "it", "they", "this", "these"}


def comparison_constants(sentence: str, rule_only: bool, conditions: bool = False) -> list[re.Match[str]]:
    """Each constant the sentence writes as a comparison with a named variable; with rule_only, none unless the
    sentence applies it as a rule (classified, excluded, defined, retained ...; with conditions, also when, if)."""
    if rule_only and not (RULE_VERB.search(sentence) or (conditions and CONDITION.search(sentence))):
        return []
    out = []
    for m in COMPARISON.finditer(sentence):
        variable = (m.group("var") or m.group("wvar") or "").strip()
        words = [w for w in variable.split() if w.lower() not in _NOT_VARIABLE]
        if not words or CONVENTIONAL.match(words[-1]) or any(CONVENTIONAL.match(w) for w in words):
            continue
        if re.fullmatch(r"(?:19|20)\d{2}", (m.group("num") or m.group("wnum") or "").strip()):
            continue  # a year ("after 2010"), not a threshold
        out.append(m)
    return out


# Where a reader meets the design: everything but the framing sections (a paper's own "Implementation" or
# "Algorithm" section is read as `other`) and the back matter.
NOT_DESIGN = {"abstract", "introduction", "results", "discussion", "conclusion", "references", "back"}
# What says where a constant's value comes from: a citation, a calibration or a table that shows one, a convention or
# a default, the authors' choice, a sensitivity analysis. A purpose ("because a real genome's score is then not on
# the reference scale") says why there is a threshold, not why it is this one, and a co-author still asks.
CONSTANT_REASON = re.compile(
    r"\[@|\\cite|\(\s*[A-Z][A-Za-z-]+(?:\s+et al\.)?,?\s+\d{4}|\b(?:Table|Fig(?:ure)?)\s*S?\d|"
    r"calibrat|convention|\bdefault|\bchosen|\bfollowing\b|\bas in\b|recommend|sensitiv|\btuned|optimi[sz]ed|"
    r"selected (?:on|by|to)|cross-validat", re.IGNORECASE)


# A value reported as what an earlier version or a past setting held sets no rule of this paper.
CONSTANT_HISTORY = re.compile(
    r"\b(?:stored|previous(?:ly)?|earlier|former(?:ly)?|originally|used to|had (?:been )?(?:set|used|stored)|"
    r"older|legacy|prior version)\b", re.IGNORECASE)
# Elsewhere in the paper or its supplement: a sentence, a caption or a table row that varies the same value.
SENSITIVITY = re.compile(r"sensitiv|robust|alternative (?:thresholds?|cut-?offs?|values?)|"
                         r"\b(?:varied|varying|vary)\b|\bacross (?:thresholds?|cut-?offs?)", re.IGNORECASE)


def _value_of(m: re.Match[str]) -> Optional[str]:
    found = re.findall(r"\d+(?:\.\d+)?", m.group(0))
    return found[-1] if found else None


def _varied_elsewhere(doc: Document, value: str) -> bool:
    """Whether a sentence or a table anywhere in the document varies this value: "Table S5 gives the audit at 5, 10
    and 20 %" with "threshold sensitivity" in its caption, or a sensitivity analysis naming the value."""
    token = re.compile(rf"(?<![\d.]){re.escape(value)}(?![\d]|\.\d)")
    for unit in doc.units:
        if not token.search(unit.text):
            continue
        if unit.kind != "prose" and SENSITIVITY.search(unit.text):
            return True
        if any(token.search(x) and SENSITIVITY.search(x) for _, x in sentences(unit)):
            return True
    varied = [u.table for u in doc.units if u.kind == "caption" and u.table is not None and SENSITIVITY.search(u.text)]
    return any(u.kind == "row" and u.table is not None and any(u.table is t for t in varied) and token.search(u.text)
               for u in doc.units)


SCHEDULE_BEFORE = re.compile(r"\b(?:at|after|from|until|till|by|before|every|each|for the first|within the first|"
                             r"resumed at|restarted at|forked at|evaluated at)\s+$", re.IGNORECASE)


def schedule_point(sentence: str, m: re.Match[str]) -> bool:
    """'after 40k steps', 'at 200 epochs', 'every 5,000 iterations': when a run was forked, restarted or evaluated, a
    point in its schedule rather than a setting tuned for the result."""
    return bool(re.match(r"\d", m.group(0))) and bool(SCHEDULE_BEFORE.search(sentence[max(0, m.start() - 40):m.start()]))


# A count of agreeing items ("12 of 20 runs") or a run's length ("40,000 steps") is a setting only where the sentence
# sets it; "12 of 20 runs converged" and "the run reached 40,000 steps" report a result.
REPORTED_KIND = re.compile(rf"^(?:at least\s+)?{COUNT}\s+(?:of|out of)\b|^\d[\d,]*(?:\.\d+)?\s*k?\s+(?:iterations|epochs|"
                           r"training steps|steps|trials|warm-?up steps)\b", re.IGNORECASE)
SETS = re.compile(r"\b(?:set|fixed|chose|chosen|choose|required?|requiring|at least|up to|maximum|minimum|limit(?:ed)?|"
                  r"cap(?:ped)?|we (?:train\w*|ran|run\w*|use\w*|kept|keep)|trained\b|run for|ran for|for a total of|"
                  r"was used|were used)\b", re.IGNORECASE)


def sets_it(sentence: str, m: re.Match[str]) -> bool:
    """Whether the sentence sets this value rather than reports it: a count of agreeing items or a run's length
    needs a verb of choosing or a rule; every other constant pattern names a setting by itself."""
    return not REPORTED_KIND.match(m.group(0)) or bool(SETS.search(sentence) or RULE_VERB.search(sentence))


def check_constants(doc: Document, summary: CheckSummary) -> list[Finding]:
    """Sentences that set a design constant (outside the Abstract, Introduction, Results and Discussion; a comparison
    such as "FSR > 20%" also where a Results, Discussion or legend sentence applies it as a rule) with no reason in
    that sentence or the next one: referees read an unexplained threshold as overfitting, and only the authors know
    where it came from."""
    out = []
    for unit in doc.units:
        framing = unit.section in NOT_DESIGN or unit.kind != "prose"
        if unit.section in ("abstract", "introduction", "references", "back") or unit.kind == "row":
            continue
        said = sentences(unit)
        for n, (offset, sentence) in enumerate(said):
            found = [] if framing else [m for m in CONSTANT.finditer(sentence)
                                        if not schedule_point(sentence, m) and sets_it(sentence, m)]
            spans = [m.span() for m in found]
            # A comparison is a constant where the sentence applies it as a rule ("we classified batches with a median
            # FSR > 10% as gDNA-free", "reads with MAPQ < 20 were removed"), in any section; "coverage was above 30x in
            # every sample" reports a measured value.
            found += [m for m in comparison_constants(sentence, rule_only=True, conditions=not framing)
                      if not any(a < m.end() and m.start() < b for a, b in spans)]
            found.sort(key=lambda m: m.start())
            if not found:
                continue
            summary.assessed += 1
            following = said[n + 1][1] if n + 1 < len(said) else ""
            if CONSTANT_REASON.search(sentence) or CONSTANT_REASON.search(following):
                summary.consistent += 1
                continue
            if CONSTANT_HISTORY.search(sentence):
                summary.consistent += 1  # a value an earlier version held, reported as history
                continue
            values = [v for v in (_value_of(m) for m in found) if v]
            if values and all(_varied_elsewhere(doc, v) for v in values):
                summary.consistent += 1  # a sensitivity analysis elsewhere varies it
                continue
            summary.candidates += 1
            named = ", ".join(f"“{m.group().strip()}”" for m in found)
            finding = Finding(
                check="constant", severity=Severity.minor, line=unit.line_at(offset + found[0].start()),
                excerpt=_excerpt(unit.text, offset + found[0].start(), offset + found[-1].end()), stage="writing",
                message=f"a design constant with no stated reason: {named}",
                suggestion="Say where each one comes from: a citation, a calibration in the paper or the supplement, a "
                           "convention, or that the authors chose it, with how much the results move when it changes. "
                           "Only the authors know which; ask them, and never supply a reason.")
            out.append(_placed(finding, unit, offset + found[0].start(), offset + found[-1].end()))
    return out


# An estimate and its interval: "OR 1.20 (95% CI 0.78 to 0.88)", "2.4 (0.9 to 1.6; 95% CI)".
_SIGNED = rf"[-+]?(?:\d{{1,3}}(?:,\d{{3}})+(?:\.\d+)?|{NUM})"
_BOUNDS = (rf"(?P<lo>{_SIGNED})\s*(?P<lo_pct>%)?\s*(?:to|–|—|-|,(?=\s)|;)\s*(?P<hi>{_SIGNED})(?![\d.]*\d)\s*(?P<hi_pct>%)?"
           r"(?!\s*(?:×|x\s*10|[eE][-+]?\d))")
_LEVEL = r"(?:\d\d(?:\.\d+)?\s*%\s*)"
_CI = rf"(?:{_LEVEL}?(?:CIs?|CrIs?|HDI|(?:confidence|credible|credibility)\s+intervals?)\b)"
_ESTIMATE = rf"(?<![\w.,/^–-])(?P<est>{_SIGNED})(?![\d,.]*\d)\s*(?P<est_pct>%)?(?P<unit>(?:\s+[^\W\d]+){{0,2}})"
ESTIMATE_CI = (re.compile(rf"{_ESTIMATE}\s*[,;:]?\s*[(\[]?\s*{_CI}\s*[:=,]?\s*(?:of\s+)?[(\[]?\s*{_BOUNDS}"),
               re.compile(rf"{_ESTIMATE}\s*[(\[]\s*{_BOUNDS}\s*[,;]\s*{_CI}"))
CELL_ESTIMATE = re.compile(rf"^\W{{0,3}}(?P<est>{_SIGNED})\s*(?P<est_pct>%)?\W{{0,3}}[(\[]\s*{_BOUNDS}\s*[)\]]")
CELL_BOUNDS = re.compile(rf"^[(\[]?\s*{_BOUNDS}\s*[)\]]?\W{{0,3}}$")
ESTIMATE_CELL = re.compile(rf"^(?P<est>{_SIGNED})\s*(?P<est_pct>%)?\W{{0,3}}$")
# The number before the interval is another one: a second value, a test's p or n, an age, a figure's number.
NOT_ESTIMATE = re.compile(r"(?:\b(?:to|and|(?-i:or)|vs\.?|versus|than|over|under|above|below|aged?|[pPnN]|df|fig(?:ure|s?\.)?|table|"
                          r"section|equation|day|week|month|year)|[<>≤≥–—±×/]|\b[pPnN]\s*[=<>≤≥])\s*$", re.IGNORECASE)
NO_ESTIMATE_COLUMN = re.compile(r"^\W*(?:p\b|q\b|n\b|no\b|number\b|events?\b|cases?\b|df\b|z\b|t\b|FDR)|p.?value", re.IGNORECASE)


def interval_fault(m: re.Match[str], bounds: re.Match[str]) -> Optional[str]:
    """What is wrong when the estimate lies outside its interval beyond rounding, read in every way that would fit: a
    percentage beside a proportion or a ratio, a fall whose sign the words carry."""
    value = float(m.group("est").replace(",", ""))
    lo, hi = sorted(float(bounds.group(k).replace(",", "")) for k in ("lo", "hi"))
    slack = max(_half_ulp(bounds.group("lo")), _half_ulp(bounds.group("hi")))
    readings = [(value, _half_ulp(m.group("est"))), (-value, _half_ulp(m.group("est")))]
    in_percent = bool(m.group("est_pct"))
    if in_percent != bool(bounds.group("lo_pct") or bounds.group("hi_pct")):
        scale = 0.01 if in_percent else 100
        half = _half_ulp(m.group("est")) * scale
        readings += [(value * scale, half), (-value * scale, half)]
        if in_percent:
            readings += [(1 - value * scale, half), (1 + value * scale, half)]
    if any(lo - slack - half - 1e-9 <= v <= hi + slack + half + 1e-9 for v, half in readings):
        return None
    return f"{m.group('est')} is {'below' if value < lo else 'above'} the interval's {'lower' if value < lo else 'upper'} " \
           f"bound, {bounds.group('lo') if value < lo else bounds.group('hi')}"


def check_intervals(doc: Document, summary: CheckSummary) -> list[Finding]:
    """An estimate printed outside its own confidence or credible interval, in a sentence or a table."""
    findings: list[Finding] = []

    def judge(unit: Unit, est: re.Match[str], bounds: re.Match[str], start: int, end: int) -> None:
        summary.assessed += 1
        fault = interval_fault(est, bounds)
        if not fault:
            summary.consistent += 1
            return
        summary.candidates += 1
        findings.append(_placed(Finding(
            check="interval", severity=Severity.major, line=unit.line_at(start), excerpt=_excerpt(unit.text, start, end),
            message="an estimate lies outside its own interval.", arithmetic=fault + ".",
            suggestion="Compare both with the analysis output: one of the three numbers is wrong, or the interval belongs "
                       "to another quantity, which the text then has to name."), unit, start, end))

    for unit in doc.units:
        if unit.section in UNCHECKED:
            continue
        if unit.kind == "row":
            header = unit.table.header if unit.table else []
            if unit.cells == header:
                continue
            for j, cell in enumerate(unit.cells):
                if j >= len(header) or not re.search(_CI, header[j]):
                    continue
                at = _cell_offset(unit, j)
                whole, bounds = CELL_ESTIMATE.match(cell), CELL_BOUNDS.match(cell)
                if whole:
                    judge(unit, whole, whole, at + whole.start("est"), at + whole.end())
                elif bounds and j and not NO_ESTIMATE_COLUMN.search(header[j - 1]):
                    before = ESTIMATE_CELL.match(unit.cells[j - 1])
                    if before:
                        judge(unit, before, bounds, _cell_offset(unit, j - 1), at + len(cell))
            continue
        for offset, sentence in sentences(unit):
            taken = -1
            for m in sorted((m for rx in ESTIMATE_CI for m in rx.finditer(sentence)), key=lambda m: m.start()):
                if m.start() < taken or NOT_ESTIMATE.search(sentence[:m.start()]):
                    continue
                if m.group("unit") and "." not in m.group("est"):
                    continue  # a whole number with a noun after it is a count or an age as often as an estimate
                taken = m.end()
                judge(unit, m, m, offset + m.start("est"), offset + m.end())
    return findings


def run(path: Path, alpha: Optional[float] = None, assume_integer: bool = False) -> NumbersReport:
    doc = parse(path)
    found_alpha, alpha_source = find_alpha(doc.text)
    if alpha is None:
        alpha = found_alpha
    else:
        alpha_source = "--alpha"
    checks = {name: CheckSummary() for name in ("ledger", "grim", "grimmer", "percent-of-n", "table-total", "sem-sd",
                                                "statcheck", "constant", "named-sample", "group-size", "parts",
                                                "interval")}
    statistics: list[StatResult] = []
    findings, ledger = check_ledger(doc, checks["ledger"])
    findings += check_grim(doc, assume_integer, checks["grim"], checks["grimmer"], checks["percent-of-n"])
    findings += check_tables(doc, checks["table-total"], checks["sem-sd"])
    stat_findings, lone_p, other_tests = check_statistics(doc, alpha, checks["statcheck"], statistics)
    findings += stat_findings
    findings += check_constants(doc, checks["constant"])
    findings += check_named_samples(doc, checks["named-sample"])
    listed = {f.message.split("'")[1] for f in findings if f.check == "ledger" and f.message.count("'") >= 2}
    findings += check_group_sizes(doc, checks["group-size"], listed)
    findings += check_parts(doc, checks["parts"])
    findings += check_intervals(doc, checks["interval"])
    for more, read in (check_r_squared(doc, checks["statcheck"]), check_group_p(doc, checks["statcheck"])):
        findings += more
        lone_p = max(0, lone_p - read)
    if lone_p:
        one = lone_p == 1
        checks["statcheck"].not_assessed.append(Skipped(
            reason=f"{lone_p} p-value{'' if one else 's'} {'stands' if one else 'stand'} without a test statistic beside "
                   f"{'it' if one else 'them'}, so {'it' if one else 'they'} cannot be recomputed"))
    if other_tests:
        checks["statcheck"].not_assessed.append(Skipped(
            reason=f"{other_tests} {'result comes' if other_tests == 1 else 'results come'} from tests this script does "
                   f"not recompute (Mann-Whitney U, Wilcoxon W, Kruskal-Wallis H and others)"))
    places = {number: _place_name(unit) for unit in doc.units for _, number in unit.starts}
    for summary in checks.values():
        for item in summary.not_assessed:
            item.section = places.get(item.line) if item.line else None
    order = {s: i for i, s in enumerate(Severity)}
    findings.sort(key=lambda f: (order[f.severity], f.line or 0))
    return NumbersReport(path=str(path), sha256=hashlib.sha256(path.read_bytes()).hexdigest(), alpha=alpha,
                         alpha_source=alpha_source, findings=findings, checks=checks, statistics=statistics,
                         ledger=ledger)


CHECK_TITLES = {"ledger": "The same quantity stated with different values",
                "grim": "Means of whole-number data (GRIM test)",
                "grimmer": "Standard deviations of whole-number data (GRIMMER test)",
                "percent-of-n": "Percentages of a stated n",
                "table-total": "Table column totals against their cells",
                "sem-sd": "Standard errors in a table against the SD and n",
                "statcheck": "Test statistics against their p-values",
                "constant": "Design constants and where each comes from",
                "named-sample": "A named sample given two sizes",
                "group-size": "A group counted two ways",
                "parts": "Parts that do not add up to their total",
                "interval": "An estimate against its own interval"}
def _alpha_source(source: str) -> str:
    several = re.search(r"states several: ([^;)]+)", source)
    if several:
        return (f"the usual default, because the text states several levels ({several.group(1)}); the check can be "
                f"run again at the level that applies")
    return {"stated in the text": "as the text states", "--alpha": "as set for this check"}.get(
        source, "the usual default, because the text states none")


SEVERITY_LEAD = {Severity.blocker: "Serious", Severity.major: "Important", Severity.minor: "Minor",
                 Severity.info: "To look at"}
NUMBERED = re.compile(r"^(?P<number>(?:\d+(?:\.\d+)*|[IVX]+))[.)]?\s+(?P<title>\S.*)$")
# Headings read naturally after "the" ("in the Methods"); any other heading is quoted ("in the section “Speed”").
PLAIN_HEADINGS = re.compile(r"^(?:abstract|introduction|background|methods?|materials|results|discussion|conclusions?|"
                            r"references|bibliography|acknowledge?ments|funding|supplementary|appendix|limitations|"
                            r"data|code|availability|declarations?|author|competing|ethics)\b", re.IGNORECASE)


def _where_in(section: Optional[str], line: Optional[int]) -> str:
    """'In the Results (line 12)', 'In Table 1, row “Women” (line 30)', 'In section 2.1, Data (line 8)'."""
    at = f" (line {line})" if line else ""
    if not section:
        return f"At line {line}" if line else "In the manuscript"
    if section.lower().startswith(("table", "the table")):
        return f"In {section}{at}"
    numbered = NUMBERED.match(section.split(", ")[-1])
    if numbered:
        return f"In section {numbered.group('number')}, {numbered.group('title')}{at}"
    return f"In the {section}{at}" if PLAIN_HEADINGS.match(section) else f"In the section “{section}”{at}"


def _marked(quote: str, span: Optional[tuple[int, int]]) -> str:
    quote = re.sub(r"\*\*|__|`", "", quote) if not span else quote
    if span and span[1] > span[0]:
        a, b = span
        quote = re.sub(r"\*\*|__|`", "", quote[:a]) + "**" + re.sub(r"\*\*|__|`", "", quote[a:b]).strip() + "**" + \
            re.sub(r"\*\*|__|`", "", quote[b:])
    return f"“{quote}”"


def _sentence(text: str) -> str:
    text = " ".join(text.split())
    return text if not text or text[-1] in ".!?”" else text + "."


def _finding_line(f: Finding) -> str:
    place = ""
    if f.quote:
        end = "" if f.quote[-1:] in ".!?" else "."
        place = f"{_where_in(f.section, f.line)}, the manuscript reads {_marked(f.quote, f.quote_span)}{end}"
    arithmetic = ("" if not f.arithmetic else _sentence(f.arithmetic) if f.check == "ledger"
                  else f"The arithmetic: {_sentence(f.arithmetic)}")
    parts = [_sentence(f.message), place, arithmetic, _sentence(f.suggestion)]
    return f"- **{SEVERITY_LEAD[f.severity]}.** " + " ".join(p for p in parts if p)


def to_markdown(report: NumbersReport) -> str:
    out = [f"# Numbers and statistics in {Path(report.path).name}", "",
           "These are candidates for the authors to check, each with its arithmetic. A calculator cannot tell an exact "
           "value from a rounded one, or know which n a value was computed over, so none of them is a verdict. "
           f"Gross inconsistencies in test results are judged at a significance level of α = {report.alpha:g}, "
           + _alpha_source(report.alpha_source) + ".", "",
           "| What was checked | Statements checked | Consistent | To check | Too imprecise to tell | Could not be read |",
           "|---|---|---|---|---|---|"]
    for name, s in report.checks.items():
        out.append(f"| {CHECK_TITLES[name]} | {s.assessed} | {s.consistent} | {s.candidates} | {s.not_informative} | "
                   f"{len(s.not_assessed)} |")
    out.append("")
    if report.findings:
        out += ["## Fix now: the science and the evidence", "",
                "Within this group the most serious findings come first: “Important” marks what an editor or referee "
                "would object to, “Minor” a value that is off without changing a conclusion, and “To look at” what "
                "may be fine.", ""]
        out += [_finding_line(f) for f in report.findings]
        out.append("")
    else:
        out += ["No candidate was found by these checks. This does not establish that the numbers are right.", ""]
    skipped = [(name, s) for name, s in report.checks.items() if s.not_assessed]
    if skipped:
        out += ["## What could not be checked", ""]
        for name, s in skipped:
            out += [f"**{CHECK_TITLES[name]}.**", ""]
            for item in s.not_assessed:
                if item.line:
                    quoted = f", “{item.excerpt}”," if item.excerpt else ""
                    out.append(f"- {_where_in(item.section, item.line)}{quoted} could not be checked ({item.reason}).")
                else:
                    out.append(f"- {_sentence(item.reason[:1].upper() + item.reason[1:])}")
            out.append("")
    return "\n".join(out).rstrip("\n") + "\n"


@app.command()
def main(
    path: Annotated[Path, typer.Argument(exists=True, dir_okay=False, readable=True)],
    alpha: Annotated[Optional[float], typer.Option(help="Significance level for gross inconsistencies (default: "
                                                        "the one the text states, else 0.05)")] = None,
    assume_integer: Annotated[bool, typer.Option(help="Apply GRIM/GRIMMER to every mean that states its n, not only "
                                                      "to ratings and counts")] = False,
    json_out: Annotated[Optional[Path], typer.Option("--json", help="Write the full report as JSON")] = None,
    md_out: Annotated[Optional[Path], typer.Option("--md", help="Write the Markdown report here (default: stdout)")] = None,
) -> None:
    """Exit 0 no major or minor candidate (informational ones may remain), 1 at least one, 2 usage error."""
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on the console whatever the platform's default
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass
    if alpha is not None and not 0 < alpha < 1:
        raise typer.BadParameter("--alpha must be between 0 and 1")
    report = run(path, alpha, assume_integer)
    md = to_markdown(report)
    if json_out:
        json_out.write_text(json.dumps(report.model_dump(mode="json"), indent=2, ensure_ascii=False), encoding="utf-8")
    if md_out:
        md_out.write_text(md, encoding="utf-8")
        typer.echo(f"wrote {md_out}")
    else:
        typer.echo(md)
    raise typer.Exit(code=1 if any(f.severity in (Severity.major, Severity.minor) for f in report.findings) else 0)


calculators = typer.Typer(add_completion=False, no_args_is_help=True)


@calculators.command("p-r")
def p_of_r(value: Annotated[float, typer.Argument(min=0, max=1, help="|r|, or R² with --squared")],
           n: Annotated[Optional[int], typer.Option(min=3, help="Number of points")] = None,
           squared: Annotated[bool, typer.Option(help="The value is R² (one predictor)")] = False,
           p: Annotated[Optional[str], typer.Option(help="The printed p: gives the n that fit it, as r and as R²")] = None,
           ) -> None:
    """The two-tailed p of a correlation, or the n a printed p fits (the value taken to three decimals)."""
    if n is None and p is None:
        raise typer.BadParameter("give --n, or --p to find the n that fit")
    if n is not None:
        r = math.sqrt(value) if squared else value
        typer.echo(f"{'R²' if squared else 'r'} = {value:g}, n = {n}: p = {_fmt_p(p_r(r, n - 2))} (two-tailed, df = {n - 2})")
    if p is not None:
        for name, square in (("r", False), ("R²", True)):
            fits = fitting_n(value, 0.0005, _reported("=", p), square)
            typer.echo(f"p = {p} read as {name}: " + (f"n = {', '.join(map(str, fits[:12]))}" if fits else "no n up to 500"))


@calculators.command("p-table")
def p_of_table(groups: Annotated[list[str], typer.Argument(help="k/n for each group, in order")],
               p: Annotated[Optional[str], typer.Option(help="The printed p: marks the tests that give it")] = None) -> None:
    """The usual tests for k of n in each group, for the groups as given and for each pooling of neighbours."""
    try:
        table = [(int(k), int(n)) for k, n in (g.split("/") for g in groups)]
    except ValueError as exc:
        raise typer.BadParameter("write each group as k/n, for example 3/13") from exc
    if not 2 <= len(table) <= 6 or any(not 0 <= k <= n or n < 1 for k, n in table):
        raise typer.BadParameter("give two to six groups, each k no larger than its n")
    if not group_tests(table):
        raise typer.BadParameter("no test: every group has none or all")
    for label, joined in poolings(table):
        typer.echo(f"{label}:")
        for name, value in group_tests(joined).items():
            fits = p is not None and _overlaps(_reported("=", p), (value, value))
            typer.echo(f"  {name}: p = {_fmt_p(value)}" + ("   <- fits the printed p" if fits else ""))


if __name__ == "__main__":
    if sys.argv[1:2] in (["p-r"], ["p-table"]):
        for stream in (sys.stdout, sys.stderr):  # UTF-8 on the console whatever the platform's default
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")
        calculators()
    app()
