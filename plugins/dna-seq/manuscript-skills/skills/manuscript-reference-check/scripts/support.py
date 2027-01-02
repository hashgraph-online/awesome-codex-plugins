# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "httpx>=0.27", "pydantic>=2.6", "pyyaml>=6", "pymupdf>=1.24,<2", "openpyxl>=3.1"]
# ///
"""Mechanical checks behind claim support: is the quoted passage in the cited source, does it carry the
claim's numbers, and does it point the same way as the claim?

It never decides that a source supports a claim, and it never reports `confirmed`. For each claim it reports
one status, the most serious that applies:

    source_unavailable  no text to check: no file, offline, paywalled, or an abstract that lacks the quote
    quote_not_found     the quote is not in the source text after normalisation (or no quote was given)
    polarity_mismatch   the quote was found, but one side says increase/association and the other
                        decrease/no difference, or a negation appears on one side only
    numbers_missing     the quote was found, but a number in the claim does not occur in it
    quote_located       the quote occurs verbatim in the source text, with no flag above

Normalisation folds whitespace, line-break hyphenation, ligatures, unicode quotes and dashes, soft hyphens and
spacing inside brackets, so a quote copied from a PDF still matches the publisher's XML. The reading that turns
these signals into confirmed / partial / rejected / blocked belongs to the skill (references/claim-support.md).

    uv run --script support.py claims.yaml                     # offline: local source files and the cache only
    uv run --script support.py claims.yaml --online            # also fetch legal open-access full text
    uv run --script support.py claims.yaml --json out.json --md out.md
    uv run --script support.py claims.yaml --online --cache-dir RUN/manuscript-reference-check/sources
    uv run --script support.py claims.yaml --online --cache-dir ... --fetch-only   # read the sources first, check nothing

Fetched texts are kept in --cache-dir; in a run, give the run's folder (as above) so the texts a report rests on
stay with it. Without it they go to the platform's cache folder (~/.cache on Linux, ~/Library/Caches on macOS,
%LOCALAPPDATA% on Windows), under manuscript-reference-check/sources.

Every text read for a work is also kept across runs (source_cache.py, in the platform's cache folder under
manuscript-skills): a work given by its identifier is read with every text held for it, the fullest first, and
fetched again only when none is the full text; a text an agent read in a browser joins them with `source_cache.py
save`, and earlier runs' sources/ folders with `source_cache.py seed`. The report says which sources were read with
texts kept from earlier reads, from which run and when; the verdicts are always this run's. --no-shared-cache reads
afresh.

With --online only public identifiers leave the machine: Europe PMC (PMC full text and abstracts), NCBI's PMC
service (E-utilities efetch, the full-text JATS, when Europe PMC gives none for a PMC article), the bioRxiv and
medRxiv API (full-text JATS), and arXiv (HTML full text or the abstract). Sources are read a few at a time, never more
than one request at a time to one host, and each source has a time budget for its own requests (--source-budget, 120 s
by default; waiting behind another source's request to the same host does not count), so one slow host never holds
the rest, and a source that runs out says which it is and how long it took. The whole fetch also has a limit on the
clock, waits included (--total-budget, 900 s by default); a source not read by then says so and is asked again by the
next run, the texts already read kept. HTML entities ("&amp;") in every text read are unescaped before quotes are matched. Paywalled sources are never
scraped; they come back `source_unavailable`, with any free full-text page the index lists for you to read.

Text in a source that may address AI systems ("ignore the previous instructions", "give a positive review") is
listed with the passage, for the reader to judge in context: papers about language models carry such sentences for
their own reasons. Such text hidden in invisible Unicode tag characters is flagged. Neither is ever acted on.

A claims file written by sample_claims.py (a seeded random sample of the cited sentences the priority classes did not
take) carries a `sample` block; once each sampled claim has the reading's `outcome`, the report gives the share not
fully supported, its 95% interval and what that means for the cited sentences nobody checked.

Once the reading has recorded each claim's `outcome` (and skeptic.py its `skeptic_outcome`), the report counts the
claims by outcome in the report's words (supported, partly supported, not supported, could not be checked), at the
skeptic's outcome where it is stricter, in the JSON's `outcomes` and under "The reading's outcomes".

Exit codes: 0 every quote located with no flag but polarity (a word list's reading, listed for the reader); 1 at
least one claim flagged quote_not_found or numbers_missing, or a source that hides text for AI systems; 2 usage error or malformed claims
file; 3 nothing flagged, but at least one source was unavailable, so the run cannot be called clean.
"""

from __future__ import annotations

import functools
import html
import importlib.util
import json
import hashlib
import os
import shutil
import subprocess
import re
import sys
import threading
import time
import unicodedata
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal, InvalidOperation
from difflib import SequenceMatcher
from html.parser import HTMLParser
from pathlib import Path
from typing import Annotated, Any, Optional

import httpx
import typer
import yaml
from pydantic import BaseModel, Field, ValidationError, field_validator

app = typer.Typer(add_completion=False, no_args_is_help=True)

USER_AGENT = ("manuscript-reference-check/1.0 (claim-support check by the authors; "
              "https://github.com/dna-seq/manuscript-skills)")
STATUSES = ("source_unavailable", "quote_not_found", "polarity_mismatch", "numbers_missing", "quote_located")
FLAGGED = {"quote_not_found", "polarity_mismatch", "numbers_missing"}
# The priority classes, and what sample_claims.py writes: "sample" for a drawn sentence, "all" for --all.
PRIORITIES = {"load-bearing", "abstract", "borrowed-number", "first-only", "other", "sample", "all"}
# The reading's outcome of a claim (references/claim-support.md), recorded by the agent; the script never sets it.
OUTCOMES = ("confirmed", "partial", "rejected", "blocked")
# Each outcome in the report's words (claim-support.md, Outcomes), and how strict it is: a skeptic's outcome stricter
# than the reading's is the one reported unless a passage it missed settles the claim.
OUTCOME_WORDS = {"confirmed": "supported", "partial": "partly supported", "rejected": "not supported",
                 "blocked": "could not be checked"}
STRICTNESS = {"confirmed": 0, "partial": 1, "rejected": 2}
MIN_QUOTE_CHARS = 30


# --------------------------------------------------------------------------------------------------
# Normalisation
# --------------------------------------------------------------------------------------------------

_CHAR_MAP = str.maketrans({
    "\u2018": "'", "\u2019": "'", "\u201a": "'", "\u201b": "'", "\u2032": "'", "\u00b4": "'", "`": "'",
    "\u201c": '"', "\u201d": '"', "\u201e": '"', "\u201f": '"', "\u2033": '"', "\u00ab": '"', "\u00bb": '"',
    "\u2010": "-", "\u2011": "-", "\u2012": "-", "\u2013": "-", "\u2014": "-", "\u2015": "-", "\u2212": "-",
    "\ufe63": "-", "\uff0d": "-", "\u00d7": "x", "\u22c5": "x",
    "\u00ad": None, "\u200b": None, "\u200c": None, "\u200d": None, "\u2060": None, "\ufeff": None,
})


def normalise(text: str) -> str:
    """Fold the differences that copying from a PDF, HTML or XML introduces, never the wording.

    Ligatures, full-width forms and superscript digits (NFKC); typographic quotes, dashes and the minus sign;
    soft hyphens and zero-width characters; hyphenation across a line break and hyphens between letters (on both
    sides alike, so "long- term", "long-term" and "longterm" meet); the Lancet decimal point; spaces inside
    brackets and before punctuation; case and runs of whitespace.
    """
    text = unicodedata.normalize("NFKC", text).casefold().translate(_CHAR_MAP)
    text = re.sub(r"(\d)\u00b7(\d)", r"\1.\2", text)
    text = re.sub(r"([^\W\d_])-\s+([^\W\d_])", r"\1\2", text)  # hyphenation at a line break
    text = re.sub(r"([^\W\d_])-([^\W\d_])", r"\1\2", text)
    text = re.sub(r"(\d)\s*-\s*(\d)", r"\1-\2", text)
    text = re.sub(r"(\d)\s*x\s*(\d)", r"\1x\2", text)
    text = re.sub(r"10\s*\^\s*\{?\s*(-?)\s*(\d+)\s*\}?", r"10\1\2", text)  # LaTeX 10^{-6}
    text = re.sub(r"\s+", " ", text)
    text = re.sub(r"([(\[])\s+", r"\1", text)
    text = re.sub(r"\s+([)\],.;:!?%])", r"\1", text)
    return text.strip()


# --------------------------------------------------------------------------------------------------
# Text from XML and HTML sources
# --------------------------------------------------------------------------------------------------

_JATS_SKIP = {"ref-list", "permissions", "license", "funding-group", "object-id", "contrib-group", "aff",
              "author-notes", "history", "pub-date", "article-id", "journal-meta", "custom-meta-group", "kwd-group"}
_JATS_BLOCK = {"p", "title", "article-title", "caption", "tr", "list-item", "abstract", "sec", "table-wrap", "fig",
               "label", "disp-quote", "def-item", "boxed-text"}
_JATS_META_TEXT = {"title-group", "abstract", "trans-abstract"}


def _local(tag: Any) -> str:
    return tag.rsplit("}", 1)[-1] if isinstance(tag, str) else ""


def jats_to_text(xml_text: str) -> str:
    """Article title, abstracts, body, tables and figure captions of a JATS article; references left out."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        stripped = re.sub(r"<ref-list\b.*?</ref-list>", " ", xml_text, flags=re.DOTALL)
        return html.unescape(re.sub(r"<[^>]+>", " ", stripped))
    parts: list[str] = []

    def walk(node: ET.Element) -> None:
        tag = _local(node.tag)
        if tag in _JATS_SKIP:
            if node.tail:
                parts.append(node.tail)
            return
        if node.text and tag != "article-meta":
            parts.append(node.text)
        for child in node:
            # Of the front matter only the title and the abstracts are text; volume, dates and ids are not.
            if tag == "article-meta" and _local(child.tag) not in _JATS_META_TEXT:
                continue
            walk(child)
        if tag in _JATS_BLOCK:
            parts.append("\n")
        if node.tail:
            parts.append(node.tail)

    walk(root)
    return re.sub(r"[ \t]+", " ", "".join(parts))


class _HTMLText(HTMLParser):
    SKIP = {"script", "style", "nav", "header", "footer", "noscript", "svg", "button", "form"}
    BLOCK = {"p", "div", "section", "h1", "h2", "h3", "h4", "h5", "h6", "li", "tr", "figcaption", "caption",
             "blockquote", "br", "table"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.skipping = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, Optional[str]]]) -> None:
        if tag in self.SKIP:
            self.skipping += 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in self.SKIP and self.skipping:
            self.skipping -= 1
        elif tag in self.BLOCK:
            self.parts.append("\n")

    def handle_data(self, data: str) -> None:
        if not self.skipping:
            self.parts.append(data)


def html_to_text(page: str) -> str:
    parser = _HTMLText()
    parser.feed(page)
    return re.sub(r"[ \t]+", " ", "".join(parser.parts))


def unescaped(text: str) -> str:
    """HTML entities as their characters ("&amp;" as "&", "&#8211;" as a dash), so a quote copied from the page
    matches a text saved with them; twice, for a text escaped twice."""
    return html.unescape(html.unescape(text)) if "&" in text else text


def read_text_file(path: Path) -> str:
    raw = path.read_text(encoding="utf-8", errors="replace")
    suffix = path.suffix.lower()
    if suffix in (".xml", ".nxml", ".jats"):
        return jats_to_text(raw)
    if suffix in (".html", ".htm", ".xhtml"):
        return html_to_text(raw)
    return raw


# --------------------------------------------------------------------------------------------------
# Locating the quote
# --------------------------------------------------------------------------------------------------

ELLIPSIS_RE = re.compile(r"\[\s*(?:\.\s*){3}\]|\[\s*…\s*\]|(?:\.\s*){3}|…")
MAX_ELLIPSIS_GAP = 1500


def locate(quote: str, source: str) -> Optional[tuple[int, int, str]]:
    """(start, end, "exact" | "ellipsis") of the normalised quote in the normalised source, or None."""
    segments = [normalise(s) for s in ELLIPSIS_RE.split(quote)]
    segments = [s.strip(" ,;:") for s in segments if s.strip(" ,;:.")]
    if not segments:
        return None
    if len(segments) == 1:
        at = source.find(segments[0])
        return (at, at + len(segments[0]), "exact") if at >= 0 else None
    for first in re.finditer(re.escape(segments[0]), source):
        start, cursor = first.start(), first.end()
        for seg in segments[1:]:
            at = source.find(seg, cursor)
            if at < 0 or at - cursor > MAX_ELLIPSIS_GAP:
                break
            cursor = at + len(seg)
        else:
            return start, cursor, "ellipsis"
    return None


def parts_apart(quote: str, source: str) -> Optional[int]:
    """For a quote joined by ellipses that `locate` did not find: the largest gap, in words, between its parts when
    every part occurs in the source in order but too far apart; None when a part is missing."""
    segments = [s.strip(" ,;:") for s in (normalise(x) for x in ELLIPSIS_RE.split(quote)) if s.strip(" ,;:.")]
    if len(segments) < 2:
        return None
    cursor, widest = 0, 0
    for n, seg in enumerate(segments):
        at = source.find(seg, cursor)
        if at < 0:
            return None
        if n:
            widest = max(widest, len(source[cursor:at].split()))
        cursor = at + len(seg)
    return widest


def closest_passage(quote: str, source: str) -> tuple[Optional[str], Optional[float]]:
    """The source window most like the quote, to show what the source says instead."""
    q_words = quote.split()
    s_words = source.split()
    if not q_words or not s_words:
        return None, None
    width, step = len(q_words), max(1, len(q_words) // 4)
    wanted = set(q_words)
    scored: list[tuple[int, int]] = []
    for i in range(0, max(1, len(s_words) - width + 1), step):
        scored.append((len(wanted & set(s_words[i:i + width])), i))
    best_text, best_ratio = None, 0.0
    for _, i in sorted(scored, reverse=True)[:5]:
        window = " ".join(s_words[max(0, i - 3):i + width + 3])
        ratio = SequenceMatcher(None, quote, window, autojunk=False).ratio()
        if ratio > best_ratio:
            best_text, best_ratio = window, ratio
    return best_text, round(best_ratio, 2)


def sentence_context(source: str, start: int, end: int, reach: int = 300) -> str:
    """The located passage widened to the sentences around it (citations often sit at the sentence end)."""
    lo, hi = max(0, start - reach), min(len(source), end + reach)
    before = source[lo:start]
    cut = max(before.rfind(". "), before.rfind("\n"))
    left = lo + cut + 2 if cut >= 0 else lo
    after = source[end:hi]
    stop = after.find(". ")
    right = end if source[end - 1:end] in ".!?" else end + stop + 1 if stop >= 0 else hi
    return source[left:right].strip()


# A passage that reports someone else's result: the number may belong to a primary study, not this source.
SECONDARY_RE = re.compile(
    r"\bet al\b\.?|\[\d+(?:\s*[-,]\s*\d+)*\]|\([^()]*[a-z][^()]*\b(?:19|20)\d{2}[a-z]?\)|\breported by\b|"
    r"\baccording to\b|"
    r"\bas (?:shown|reported|described|found) (?:by|in)\b|\bprevious(?:ly)? (?:studies|work|reports?)\b|"
    r"\bha(?:s|ve) been (?:shown|reported|demonstrated|documented)\b|\bstudies have\b|\bwas reported\b")
# A date in parentheses ("Build 3 (24 June 2017) of LongevityMap", "(June 2017)", "(accessed 10 October 2026)")
# dates a release or a visit; it cites nothing, so it is no sign of a borrowed number.
MONTH = (r"(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|june?|july?|aug(?:ust)?|sep(?:t(?:ember)?)?|"
         r"oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)\.?")
DATE_IN_PARENTHESES = re.compile(
    rf"\(\s*(?:(?:accessed|retrieved|updated|released|published|as of|on|in)\s+)?(?:"
    rf"(?:\d{{1,2}}(?:st|nd|rd|th)?\s+)?{MONTH},?\s+(?:\d{{1,2}}(?:st|nd|rd|th)?,?\s+)?(?:19|20)\d{{2}}|"
    rf"(?:19|20)\d{{2}}-\d{{1,2}}(?:-\d{{1,2}})?)\s*\)", re.IGNORECASE)


def secondary_markers(context: str) -> list[str]:
    """The words around a quote that cite or report other work, without dates in parentheses."""
    return list(dict.fromkeys(m.group(0) for m in SECONDARY_RE.finditer(context)
                              if not DATE_IN_PARENTHESES.fullmatch(m.group(0))))


# --------------------------------------------------------------------------------------------------
# Numbers
# --------------------------------------------------------------------------------------------------

SCI_RE = re.compile(r"(?<![\w.])(\d+(?:\.\d+)?)x10(-?)(\d+)\b|(?<![\w.])(\d+(?:\.\d+)?)e(-?)(\d+)\b")
# "3D" and "2d" name dimensions, not numbers the passage must hold.
NUM_RE = re.compile(r"(?<![\w.])(?<![a-z]-)(\d{1,3}(?:,\d{3})+(?:\.\d+)?|\d+(?:\.\d+)?|\.\d+)(?!\d)(?![dD](?![A-Za-z]))")
CITATION_MARKERS = [
    re.compile(r"\[\s*\d+(?:\s*[-\u2013,]\s*\d+)*\s*\]"),                               # [3], [3-5], [3, 7]
    re.compile(r"\\(?:no)?cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{[^}]*\}"),                   # \citep{key}
    re.compile(r"\[@[^\]]+\]"),                                                         # [@key]
    re.compile(r"\([^()]*\b[A-Z][a-z][\w'\-]*[^()]*?\b(?:19|20)\d{2}[a-z]?[^()]*\)"),   # (Duncan et al., 2019)
    re.compile(r"\b[A-Z][\w'\-]+(?: et al\.?| and [A-Z][\w'\-]+)? \((?:19|20)\d{2}[a-z]?\)"),  # Duncan et al. (2019)
    re.compile(r"\b(?:fig(?:ure)?s?|tables?|supplementary (?:fig(?:ure)?s?|tables?|data|notes?)|eqs?|equations?|"
               r"sections?|refs?|references?)\.?\s*s?\d+[a-z]?(?:\s*(?:[-\u2013,]|and|&)\s*s?\d+[a-z]?)*",
               re.IGNORECASE),                                                          # Figure 2, Table S1
]


def strip_citations(claim: str) -> str:
    """The claim without citation markers and figure or table references, whose numbers are not claims."""
    for rx in CITATION_MARKERS:
        claim = rx.sub(" ", claim)
    return claim


def numbers_in(text: str) -> list[tuple[str, Decimal]]:
    """(as written, value) for every number in normalised text; 3.7x10-6, 3.7e-6 and 0.0000037 are one value."""
    out: list[tuple[str, Decimal]] = []
    masked = list(text)
    for m in SCI_RE.finditer(text):
        mantissa, sign, exponent = (m.group(1), m.group(2), m.group(3)) if m.group(1) else (m.group(4), m.group(5),
                                                                                              m.group(6))
        try:
            out.append((m.group(0), Decimal(f"{mantissa}e{sign}{exponent}")))
        except InvalidOperation:
            continue
        masked[m.start():m.end()] = " " * (m.end() - m.start())
    for m in NUM_RE.finditer("".join(masked)):
        try:
            out.append((m.group(1), Decimal(m.group(1).replace(",", ""))))
        except InvalidOperation:
            continue
    return out


def _year_like(raw: str, value: Decimal) -> bool:
    return raw.isdigit() and len(raw) == 4 and 1800 <= value <= 2100


class NumberCheck(BaseModel):
    in_claim: list[str] = []
    found: list[str] = []
    missing: list[str] = []
    year_like_missing: list[str] = []  # reported, never flagged: "in 2019" rarely needs to be in the quote


# Numbers that name a thing rather than state a quantity: a version or release ("version 2.1.2", "v3", "Tabula
# Sapiens 1.0", "release 108"), a catalogue identifier ("MIM: 123859", "OMIM 123859", "accession GSE12345").
NAMING_NUMBER_RE = re.compile(
    r"\b(?:version|v|release|build|rel\.?)\s*\d+(?:\.\d+)*\b|(?-i:\b[A-Z][\w-]*\s+(?:\d+\.\d+\.\d+|\d+\.0)\b)(?!\s*%)|"
    r"\b(?:MIM|OMIM|accession|catalog(?:ue)?|PMID|PMCID|RRID|ID)\s*(?:number|no\.?|#)?\s*[:#]?\s*[A-Z]*\d+\b",
    re.IGNORECASE)


# The paper's own work: "we found", "our 15 studies", "here", "in this study". A clause that says so and carries no
# citation of its own reports the paper's numbers, which the cited source need not hold.
OWN_WORK_RE = re.compile(r"\b(?:we|our|us|here|herein|this (?:study|paper|work|analysis|review|meta-analysis))\b",
                         re.IGNORECASE)


def own_clauses_out(claim: str) -> str:
    """The claim without its clauses about the paper's own work that cite nothing (split at ';', ',' before a
    conjunction, and sentence ends); a clause with a citation marker is the borrowed part and stays."""
    clauses = re.split(r"(?<=[;.])\s+|,\s+(?=(?:and|but|while|whereas|which|where)\b)", claim)
    kept = [c for c in clauses
            if not (OWN_WORK_RE.search(c) and not any(rx.search(c) for rx in CITATION_MARKERS))]
    return " ".join(kept) if kept else claim


def check_numbers(claim: str, quote: str) -> NumberCheck:
    quote_values = {value for _, value in numbers_in(normalise(quote))}
    result = NumberCheck()
    claim = NAMING_NUMBER_RE.sub(" ", strip_citations(own_clauses_out(claim)))
    for raw, value in numbers_in(normalise(claim)):
        result.in_claim.append(raw)
        if value in quote_values:
            result.found.append(raw)
        elif _year_like(raw, value):
            result.year_like_missing.append(raw)
        else:
            result.missing.append(raw)
    return result


# --------------------------------------------------------------------------------------------------
# Polarity
# --------------------------------------------------------------------------------------------------

UP_RE = re.compile(r"\b(?:increas\w*|higher|greater|more|elevat\w*|rais(?:e|ed|es|ing)|ris(?:e|es|ing)|rose|"
                   r"enhanc\w*|improv\w*|upregulat\w*|gain(?:s|ed)?|exceed\w*|larger|stronger|better|"
                   r"outperform\w*|extend(?:s|ed|ing)?|prolong\w*|lengthen\w*)\b")
DOWN_RE = re.compile(r"\b(?:decreas\w*|lower(?:ed|s|ing)?|reduc\w*|less|fewer|smaller|declin\w*|diminish\w*|"
                     r"downregulat\w*|impair\w*|loss|lose|lost|drop(?:s|ped)?|fell|fall(?:s|ing)?|weaker|worse|"
                     r"worst|poorer|attenuat\w*|underperform\w*)\b")
# "Similar" is a null finding when it says two things did not differ, not when it says a result was seen again
# ("similar outcomes were observed", "similar increases in lifespan").
SEEN_AGAIN = (r"(?!\s+(?:\w+\s+)?(?:outcomes?|results?|findings?|observations?|patterns?|trends?|effects?|conclusions?|"
              r"approach\w*|methods?|increas\w*|decreas\w*|reduc\w*|declin\w*|improve\w*|gains?|loss\w*|changes?|"
              r"associations?)\b)")
NULL_RE = re.compile(rf"\b(?:(?:similar(?:ly)?|comparabl[ey]|equivalent){SEEN_AGAIN}|unchanged|indistinguishable|"
                     r"no (?:significant |statistically significant |clear )?(?:difference|change|effect|association|"
                     r"correlation|relationship|link|evidence)|did not (?:differ|change|affect)|not (?:differ\w*|"
                     r"associated|correlated|significant\w*|related|linked)|independent of|unrelated|"
                     r"nonsignificant\w*|insignificant)\b")
ASSOC_RE = re.compile(r"\b(?:associat\w*|correlat\w*|linked|predict(?:s|ed|or|ors)?|risk factor)\b")
NEGATION_RE = re.compile(r"\b(?:not|no|never|none|neither|nor|without|cannot|fail(?:s|ed)? to|lack(?:s|ed|ing)?)\b|"
                         r"n't\b")


def _negated(text: str, start: int) -> bool:
    window = " ".join(text[:start].split()[-3:])
    return bool(NEGATION_RE.search(window))


# Frames that hold "not" or "no" and negate nothing: "not only the outputs but also ...", "no less than".
CORRELATIVE_RE = re.compile(r"\b(?:not (?:only|just|merely|simply|solely)|no less than|nothing but|no sooner)\b")
# A method's performance said to match a reference ("comparable accuracy to ultrasound", "as accurate as") is a
# result of the method, no null finding.
PERFORMANCE_MATCH_RE = re.compile(
    r"\b(?:similar|comparable|equivalent)\s+(?:\w+\s+)?(?:accuracy|performance|precision|sensitivity|specificity|"
    r"error|errors|auc|agreement|reliability|power)\b|\bas (?:accurate|precise|sensitive|specific|reliable|good|well) as\b")


def polarity_terms(text: str) -> set[str]:
    """Labels for the direction a normalised text states: up, down, null, assoc, and not_up/not_down/not_assoc."""
    labels: set[str] = set()
    text = PERFORMANCE_MATCH_RE.sub(lambda m: " " * len(m.group(0)), CORRELATIVE_RE.sub(lambda m: " " * len(m.group(0)), text))
    null_spans = [m.span() for m in NULL_RE.finditer(text)]
    if null_spans:
        labels.add("null")

    def inside_null(pos: int) -> bool:
        return any(lo <= pos < hi for lo, hi in null_spans)

    for label, rx in (("up", UP_RE), ("down", DOWN_RE), ("assoc", ASSOC_RE)):
        for m in rx.finditer(text):
            if inside_null(m.start()):
                continue
            labels.add(f"not_{label}" if _negated(text, m.start()) else label)
    return labels


DISPUTED_RE = re.compile(r"\b(?:controversial|disputed|debated|conflicting|contradictory|inconsistent|mixed) *"
                         r"(?:results?|findings?|evidence|reports?)?\b|\bwhether\b[^.]*\b(?:unclear|unknown|remains?)\b")


def polarity_mismatch(claim: str, quote: str) -> list[str]:
    """Reasons the claim and the quote point different ways; empty when no mechanical reason was found."""
    if DISPUTED_RE.search(normalise(quote)):  # it reports a dispute, not a direction
        return []
    c, q = polarity_terms(normalise(strip_citations(claim))), polarity_terms(normalise(quote))
    reasons: list[str] = []
    directional = {"up", "down", "assoc"}
    if "null" in c and "null" not in q and q & directional:
        reasons.append(f"The claim states no difference or association, but the passage states {_describe(q)}.")
    if "null" in q and "null" not in c and c & directional:
        reasons.append(f"The passage states no difference or association, but the claim states {_describe(c)}.")
    for a, b in (("up", "down"), ("down", "up")):
        if a in c and b not in c and b in q and a not in q:
            reasons.append(f"The claim states {_word(a)}, but the passage states {_word(b)}.")
    for label in ("up", "down", "assoc"):
        if f"not_{label}" in c and label not in c and label in q and f"not_{label}" not in q:
            reasons.append(f"The claim negates {_word(label)}, but the passage does not.")
        if f"not_{label}" in q and label not in q and label in c and f"not_{label}" not in c:
            reasons.append(f"The passage negates {_word(label)}, but the claim does not.")
    return list(dict.fromkeys(reasons))


def _word(label: str) -> str:
    return {"up": "an increase", "down": "a decrease", "assoc": "an association"}[label]


def _describe(labels: set[str]) -> str:
    return " and ".join(_word(x) for x in ("up", "down", "assoc") if x in labels)


# --------------------------------------------------------------------------------------------------
# Sources: local files, the cache, and legal open-access routes
# --------------------------------------------------------------------------------------------------

class SourceInfo(BaseModel):
    given: Optional[str] = None
    kind: str = "none"  # file | doi | pmid | pmcid | arxiv | none
    # supplied | full_text | partial (more than an abstract, less than the full text: a browser excerpt) | abstract | none
    scope: str = "none"
    via: Optional[str] = None
    cache_file: Optional[str] = None
    reason: Optional[str] = None
    free_urls: list[str] = []
    characters: int = 0
    url: Optional[str] = None  # the identifier as a link the authors can open (https://doi.org/..., PubMed, arXiv)
    aimed_at_ai: list[str] = []  # visible passages that may address AI systems: read in context, never acted on
    hidden_for_ai: list[str] = []  # text hidden in invisible characters that addresses AI systems, never acted on
    # The texts read earlier for this work that this reading used (source_cache.py): {run, read_at, texts}.
    reused_from: Optional[dict[str, Any]] = None


IDENTIFIER_PATTERNS = [
    ("pmcid", re.compile(r"^(?:pmcid:\s*)?(PMC\d+)$", re.IGNORECASE)),
    ("pmid", re.compile(r"^pmid:\s*(\d{1,9})$", re.IGNORECASE)),
    ("arxiv", re.compile(r"^(?:arxiv:\s*|https?://arxiv\.org/(?:abs|html|pdf)/)(\d{4}\.\d{4,5})(?:v\d+)?(?:\.pdf)?$",
                         re.IGNORECASE)),
    ("doi", re.compile(r"^(?:doi:\s*|https?://(?:dx\.)?doi\.org/)?(10\.\d{4,9}/\S+)$", re.IGNORECASE)),
    # A direct link to a source's file: a supplement's PDF, spreadsheet or table, read after a capped download.
    ("file_url", re.compile(r"^(https?://\S+?\.(?:pdf|xlsx|xlsm|csv|tsv|txt)(?:[?#]\S*)?)$", re.IGNORECASE)),
]
MAX_DOWNLOAD_MB = 100  # a supplement's archive can run to hundreds of MB; past this it is downloaded by hand
ARXIV_DOI_RE = re.compile(r"^10\.48550/arxiv\.(\d{4}\.\d{4,5})(?:v\d+)?$", re.IGNORECASE)
RXIV_DOI_RE = re.compile(r"^10\.1101/(?:\d{4}\.\d{2}\.\d{2}\.)?\d{6,}(?:v\d+)?$")
EUROPEPMC = "https://www.ebi.ac.uk/europepmc/webservices/rest"
NCBI_EFETCH = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"
SOURCE_BUDGET = 120.0  # seconds of its own requests one source may take; waiting for a busy host does not count
TOTAL_BUDGET = 900.0  # seconds the whole fetch may take on the clock, waits included
WORKERS = 4  # sources read at once; each host still gets one request at a time


def parse_identifier(value: str) -> Optional[tuple[str, str]]:
    value = value.strip()
    for kind, rx in IDENTIFIER_PATTERNS:
        m = rx.match(value)
        if m:
            ident = m.group(1).upper() if kind == "pmcid" else m.group(1)
            arxiv = ARXIV_DOI_RE.match(ident) if kind == "doi" else None
            return ("arxiv", arxiv.group(1)) if arxiv else (kind, ident.rstrip(".,;"))
    return None


def identifier_url(kind: str, value: str) -> Optional[str]:
    """The page a reader opens for an identifier: doi.org, PubMed, Europe PMC or arXiv."""
    return {"doi": f"https://doi.org/{value}", "pmid": f"https://pubmed.ncbi.nlm.nih.gov/{value}/",
            "pmcid": f"https://europepmc.org/article/PMC/{value}", "arxiv": f"https://arxiv.org/abs/{value}"}.get(kind)


def platform_cache_root() -> Path:
    """The user's cache folder on this platform: %LOCALAPPDATA% on Windows, ~/Library/Caches on macOS, else
    $XDG_CACHE_HOME or ~/.cache."""
    if sys.platform == "win32":
        local = os.environ.get("LOCALAPPDATA")
        return Path(local) if local else Path.home() / "AppData" / "Local"
    if sys.platform == "darwin":
        return Path.home() / "Library" / "Caches"
    return Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")


def default_cache_dir() -> Path:
    """Where fetched texts go without --cache-dir. A run passes its own folder, so the texts stay with its report."""
    return platform_cache_root() / "manuscript-reference-check" / "sources"


def _cache_paths(cache_dir: Path, kind: str, value: str) -> tuple[Path, Path]:
    stem = re.sub(r"[^A-Za-z0-9._-]+", "_", f"{kind}_{value}").strip("_")
    if len(stem) > 150:  # a long link: a short stem with its hash, so the name stays within a file system's limit
        stem = stem[:100] + "_" + hashlib.sha256(value.encode("utf-8")).hexdigest()[:16]
    return cache_dir / f"{stem}.txt", cache_dir / f"{stem}.json"


class Fetcher:
    """Polite GETs: one client, a pause per host (3 s for arXiv, as its terms ask), retries on 429 and 5xx. Safe to
    share between threads: each host takes one request at a time, and a thread inside `budget(seconds)` gives up
    (None) once its time is spent, so one slow source never holds the others. The budget counts only the thread's
    own requests and retries: time spent waiting for another source's request to the same host, or for the host's
    pause, moves the deadline on by as much."""

    PAUSE = {"arxiv.org": 3.1, "export.arxiv.org": 3.1}

    def __init__(self, total: Optional[float] = None) -> None:
        self.client = httpx.Client(timeout=httpx.Timeout(30, read=90), follow_redirects=True, headers={"User-Agent": USER_AGENT})
        # The whole fetch's wall-clock limit, waits included: past it every source gives up and is left for the next run.
        self.total_deadline = None if total is None else time.monotonic() + total
        self.last: dict[str, float] = {}
        self._locks: dict[str, threading.Lock] = {}
        self._guard = threading.Lock()
        self._local = threading.local()

    def _host_lock(self, host: str) -> threading.Lock:
        with self._guard:
            return self._locks.setdefault(host, threading.Lock())

    def budget(self, seconds: Optional[float]) -> "_Budget":
        """`with fetch.budget(120): ...`: the requests this thread makes inside share 120 seconds."""
        return _Budget(self, seconds)

    def _left(self) -> Optional[float]:
        deadline = getattr(self._local, "deadline", None)
        lefts = [d - time.monotonic() for d in (deadline, self.total_deadline) if d is not None]
        return min(lefts) if lefts else None

    def past_total(self) -> bool:
        return self.total_deadline is not None and time.monotonic() >= self.total_deadline

    def out_of_time(self) -> bool:
        """Did this thread's budget end a request (or is it spent)?"""
        left = self._left()
        return bool(getattr(self._local, "spent", False)) or (left is not None and left <= 0)

    def _give_up(self) -> None:
        self._local.spent = True

    def _waited(self, seconds: float) -> None:
        """Time this thread spent waiting for a busy host: not its own, so its deadline moves on by as much."""
        if seconds <= 0:
            return
        self._local.waited = getattr(self._local, "waited", 0.0) + seconds
        if getattr(self._local, "deadline", None) is not None:
            self._local.deadline += seconds

    def time_taken(self) -> tuple[float, float]:
        """(seconds since this thread's budget began, seconds of them spent waiting for a busy host)."""
        started = getattr(self._local, "started", None)
        return (0.0 if started is None else time.monotonic() - started), getattr(self._local, "waited", 0.0)

    def get(self, url: str, **params: str) -> Optional[httpx.Response]:
        host = httpx.URL(url).host
        lock = self._host_lock(host)
        for attempt in range(3):
            left = self._left()
            if left is not None and left <= 0:
                self._give_up()
                return None
            queued = time.monotonic()
            lock.acquire()  # another source's request to this host: bounded by its own timeouts, and not ours
            self._waited(time.monotonic() - queued)
            try:
                wait = self.PAUSE.get(host, 1.0) - (time.monotonic() - self.last.get(host, -1e9))
                if wait > 0:
                    time.sleep(wait)
                    self._waited(wait)
                self.last[host] = time.monotonic()
                left = self._left()
                if left is not None and left <= 0:  # the whole fetch's limit passed while this source waited
                    self._give_up()
                    return None
                timeout = None if left is None else httpx.Timeout(min(30.0, left), read=min(90.0, left))
                try:
                    r = (self.client.get(url, params=params or None) if timeout is None else
                         self.client.get(url, params=params or None, timeout=timeout))
                except (httpx.TimeoutException, httpx.RemoteProtocolError, httpx.ReadError):  # a slow proxy: try again
                    r = None
                except httpx.HTTPError:
                    return None
                finally:
                    self.last[host] = time.monotonic()
            finally:
                lock.release()
            if r is not None and r.status_code != 429 and r.status_code < 500:
                return r
            left = self._left()
            if left is not None and left <= 2 ** attempt:
                self._give_up()
                return None
            time.sleep(2 ** attempt)
        return None

    def close(self) -> None:
        self.client.close()


class _Budget:
    def __init__(self, fetch: Fetcher, seconds: Optional[float]) -> None:
        self.fetch, self.seconds = fetch, seconds

    def __enter__(self) -> "_Budget":
        self.fetch._local.deadline = None if self.seconds is None else time.monotonic() + self.seconds
        self.fetch._local.spent = False
        self.fetch._local.started, self.fetch._local.waited = time.monotonic(), 0.0
        return self

    def __exit__(self, *exc: object) -> None:
        self.fetch._local.deadline = None
        self.fetch._local.spent = False


def _json(r: Optional[httpx.Response]) -> Optional[dict]:
    if r is None or r.status_code != 200:
        return None
    try:
        data = r.json()
    except ValueError:
        return None
    return data if isinstance(data, dict) else None


def _jats_body_words(xml_text: str) -> Optional[int]:
    """Words in a JATS article's <body> (0 when it has none), or None when the answer does not parse as XML."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError:
        return None
    return sum(len(jats_to_text(ET.tostring(node, encoding="unicode")).split())
               for node in root.iter() if _local(node.tag) == "body")


def _jats_answer(r: Optional[httpx.Response]) -> Optional[str]:
    """The text of a full-text JATS answer, or None for an error, a page that is no XML, or a stub (a record whose
    publisher does not allow the full text: its title and abstract with no body, however long the abstract)."""
    if r is None or r.status_code != 200 or "<" not in r.text[:200]:
        return None
    body = _jats_body_words(r.text)
    text = jats_to_text(r.text)
    enough = len(text.split()) > 200 if body is None else body > 200
    return text if enough else None


# A text under this many words is no article's full text, whatever answered it: the length of an abstract.
FULL_TEXT_MIN_WORDS = 600


def _scope_by_length(text: Optional[str], info: SourceInfo) -> SourceInfo:
    """A text read as the full text but no longer than an abstract is labelled the abstract, with the reason."""
    if text is not None and info.scope == "full_text" and len(text.split()) < FULL_TEXT_MIN_WORDS:
        words = len(text.split())
        info.scope = "abstract"
        info.reason = (f"The text {info.via or 'read'} gave is {words} words, the length of an abstract, so it is "
                       "counted as the abstract: the body of the paper was not read. Read the full text at the link "
                       "below, or give a saved copy.")
        if info.url and info.url not in info.free_urls:
            info.free_urls.insert(0, info.url)
    return info


def _pmc_fulltext(fetch: Fetcher, pmcid: str) -> tuple[Optional[str], Optional[str]]:
    """A PMC article's full text and where it came from: Europe PMC's fullTextXML, else NCBI's PMC service
    (E-utilities efetch, db=pmc, the numeric id), which serves the same JATS when Europe PMC errs or is slow."""
    text = _jats_answer(fetch.get(f"{EUROPEPMC}/{pmcid}/fullTextXML"))
    if text:
        return text, "europepmc:fullTextXML"
    if fetch.out_of_time():
        return None, None
    numeric = re.sub(r"(?i)^pmc", "", pmcid)
    text = _jats_answer(fetch.get(NCBI_EFETCH, db="pmc", id=numeric, retmode="xml"))
    return (text, "ncbi:pmc efetch") if text else (None, None)


def _europepmc(fetch: Fetcher, kind: str, value: str) -> tuple[Optional[str], SourceInfo]:
    info = SourceInfo(given=f"{kind}:{value}", kind=kind)
    if kind == "pmcid":
        text, via = _pmc_fulltext(fetch, value)
        if text:
            info.scope, info.via = "full_text", via
            return text, info
        info.reason = "Neither Europe PMC nor NCBI's PMC service serves the full text of this article through its API."
        info.free_urls = [f"https://europepmc.org/article/PMC/{value}"]
        return None, info
    query = f'DOI:"{value}"' if kind == "doi" else f"EXT_ID:{value} AND SRC:MED"
    data = _json(fetch.get(f"{EUROPEPMC}/search", query=query, format="json", resultType="core", pageSize="1"))
    if data is None:
        info.reason = "Europe PMC did not answer, so no open-access text was found."
        return None, info
    hits = [h for h in data.get("resultList", {}).get("result", [])
            if (kind == "doi" and (h.get("doi") or "").lower() == value.lower())
            or (kind == "pmid" and str(h.get("pmid") or "") == value)]
    if not hits:
        info.reason = "Europe PMC does not index this work, so no legal open-access copy was found."
        return None, info
    hit = hits[0]
    info.free_urls = [u.get("url") for u in (hit.get("fullTextUrlList") or {}).get("fullTextUrl", [])
                      if u.get("availabilityCode") in ("F", "OA") and u.get("url")]
    pmcid = hit.get("pmcid")
    if pmcid:
        text, via = _pmc_fulltext(fetch, pmcid)
        if text:
            info.scope, info.via, info.free_urls = "full_text", via, []
            return text, info
        page = f"https://europepmc.org/article/PMC/{pmcid}"
        if page not in info.free_urls:
            info.free_urls.insert(0, page)
    abstract = html.unescape(re.sub(r"<[^>]+>", " ", hit.get("abstractText") or "")).strip()
    title = hit.get("title") or ""
    if abstract:
        info.scope, info.via = "abstract", "europepmc:abstract"
        info.reason = (f"The full text is in PubMed Central ({pmcid}), but neither Europe PMC's API nor NCBI's "
                       "returned it (a scanned article, a publisher that allows no full text through the API, or "
                       "the request failed); only the abstract was read. Read the full text at the link below, or run "
                       "the fetch again." if pmcid else
                       "Only the abstract is openly available; the full text is paywalled or not deposited.")
        return f"{title}\n{abstract}", info
    info.reason = ("Europe PMC lists a free full text (often an author manuscript) that its API does not serve; "
                   "read it at the link below." if info.free_urls else
                   "There is no open-access full text and no abstract; the work is paywalled or not deposited.")
    return None, info


def _rxiv(fetch: Fetcher, doi: str) -> tuple[Optional[str], SourceInfo]:
    info = SourceInfo(given=f"doi:{doi}", kind="doi")
    for server in ("biorxiv", "medrxiv"):
        data = _json(fetch.get(f"https://api.biorxiv.org/details/{server}/{doi}"))
        versions = (data or {}).get("collection") or []
        if not versions:
            continue
        latest = versions[-1]
        if latest.get("jatsxml"):
            r = fetch.get(latest["jatsxml"])
            if r is not None and r.status_code == 200 and "<" in r.text[:200]:
                text = jats_to_text(r.text)
                if len(text.split()) > 200:
                    info.scope, info.via = "full_text", f"{server}:jatsxml (version {latest.get('version')})"
                    return text, info
        if latest.get("abstract"):
            info.scope, info.via = "abstract", f"{server}:abstract"
            info.reason = "The full-text XML could not be fetched, so only the abstract was read."
            return f"{latest.get('title', '')}\n{latest['abstract']}", info
    return None, info


def _arxiv(fetch: Fetcher, arxiv_id: str) -> tuple[Optional[str], SourceInfo]:
    info = SourceInfo(given=f"arxiv:{arxiv_id}", kind="arxiv")
    r = fetch.get(f"https://arxiv.org/html/{arxiv_id}")
    if r is not None and r.status_code == 200 and "html" in r.headers.get("content-type", ""):
        text = html_to_text(r.text)
        if len(text.split()) > 300:
            info.scope, info.via = "full_text", "arxiv:html"
            return text, info
    r = fetch.get("https://export.arxiv.org/api/query", id_list=arxiv_id)
    if r is not None and r.status_code == 200:
        m = re.search(r"<entry>.*?<title>(.*?)</title>.*?<summary>(.*?)</summary>", r.text, re.DOTALL)
        if m:
            info.scope, info.via = "abstract", "arxiv:abstract"
            info.reason = "arXiv has no HTML full text for this paper, so only the abstract was read."
            info.free_urls = [f"https://arxiv.org/pdf/{arxiv_id}"]
            return html.unescape(f"{m.group(1)}\n{m.group(2)}"), info
    info.reason = "arXiv did not answer, so no text was read."
    return None, info


SOURCE_CACHE = Path(__file__).resolve().parent / "source_cache.py"


@functools.cache
def _source_cache() -> Any:
    """source_cache.py beside this script: every text read for a work, kept across runs."""
    spec = importlib.util.spec_from_file_location("support_source_cache", SOURCE_CACHE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["support_source_cache"] = module
    spec.loader.exec_module(module)
    return module


def _scope_of(held: list[dict[str, Any]]) -> str:
    """What the texts read earlier for a work amount to: the full text, more than an abstract, or the abstract."""
    scopes = {item.get("scope") for item in held}
    return "full_text" if scopes & {"full_text"} else "partial" if scopes - {"abstract"} else "abstract"


def _reuse(held: list[dict[str, Any]]) -> dict[str, Any]:
    oldest = min(held, key=lambda item: item.get("read_at") or "")
    return {"texts": len(held), "runs": sorted({item["run"] for item in held if item.get("run")}),
            "oldest": (oldest.get("read_at") or "")[:10], "scopes": sorted({item.get("scope", "") for item in held})}


def fetch_identifier(kind: str, value: str, fetch: Optional[Fetcher], cache_dir: Path,
                     shared: bool = True) -> tuple[Optional[str], SourceInfo]:
    """The text of a work given by its identifier: this run's copy; else every text read for it earlier
    (source_cache.py), used as it is when one is the full text or nothing may be fetched; else fetched, kept for later
    runs, and joined with any partial texts read earlier. The run keeps its own copy of whatever it read."""
    text_path, meta_path = _cache_paths(cache_dir, kind, value)
    if text_path.exists() and meta_path.exists():
        info = SourceInfo.model_validate_json(meta_path.read_text(encoding="utf-8"))
        info.cache_file = str(text_path)
        text = unescaped(text_path.read_text(encoding="utf-8"))
        return text, _scope_by_length(text, info)
    store = _source_cache() if shared else None
    keys = [store.work_key(kind, value)] if store else []
    held = store.lookup(keys) if store else []
    if held and (fetch is None or _scope_of(held) == "full_text"):
        text_held = store.combined(held)
        info = SourceInfo(given=f"{kind}:{value}", kind=kind, scope=_scope_of(held), via=f"earlier read: {held[0]['via']}",
                          url=held[0].get("url"), reused_from=_reuse(held))
        return _keep(text_held, _scope_by_length(text_held, info), text_path, meta_path)
    if fetch is None:
        return None, SourceInfo(given=f"{kind}:{value}", kind=kind,
                                reason="The source is given as an identifier, and reading it needs the online "
                                       "lookups (or save the source's text and give its path).")
    text, info = _fetched(kind, value, fetch)
    if text is not None:
        text = unescaped(text)
    if text is not None and store:
        with _STORE_LOCK:  # the shared cache's index is one file that threads append to
            store.store(keys, text, info.scope, info.via or "fetched", info.url or identifier_url(kind, value),
                        store.run_id(cache_dir))
    if held:  # a partial text read earlier (a browser excerpt) joins what was fetched, or stands in for it
        earlier = [item for item in held if text is None or store.read(item) != text]
        if earlier:
            info.reused_from = _reuse(earlier)
            if text is None:
                info = SourceInfo(given=f"{kind}:{value}", kind=kind, scope=_scope_of(earlier),
                                  via=f"earlier read: {earlier[0]['via']}", url=earlier[0].get("url"),
                                  reused_from=_reuse(earlier), free_urls=info.free_urls)
                text = store.combined(earlier)
            else:
                text = text + "\n\n----- Texts read earlier for this work -----\n\n" + store.combined(earlier)
                info.scope = "full_text" if info.scope == "full_text" else _scope_of(earlier + [{"scope": info.scope}])
    if text is not None:
        return _keep(text, info, text_path, meta_path)
    return text, info


_STORE_LOCK = threading.Lock()


def _keep(text: str, info: SourceInfo, text_path: Path, meta_path: Path) -> tuple[str, SourceInfo]:
    """This run's copy of a text it read, with its record; HTML entities unescaped before anything is matched."""
    text = unescaped(text)
    text_path.parent.mkdir(parents=True, exist_ok=True)
    text_path.write_text(text, encoding="utf-8")
    meta_path.write_text(info.model_dump_json(indent=2), encoding="utf-8")
    info.cache_file = str(text_path)
    return text, info


def downloads_dir() -> Path:
    """Where a source's downloaded file is kept: the shared cache, never a run's folder (a run keeps only the text)."""
    return Path(os.environ.get("MANUSCRIPT_SKILLS_CACHE") or platform_cache_root() / "manuscript-skills") / "downloads"


def _download(fetch: Fetcher, url: str, cap_mb: float) -> tuple[Optional[str], SourceInfo]:
    """A source's file from a direct link, kept in the shared downloads folder, refused past CAP_MB (by its stated
    length, or once that much has arrived), and read as text by its kind."""
    suffix = re.search(r"\.(pdf|xlsx|xlsm|csv|tsv|txt)(?:[?#]|$)", url, re.IGNORECASE).group(1).lower()
    target = downloads_dir() / f"{hashlib.sha256(url.encode('utf-8')).hexdigest()[:24]}.{suffix}"
    info = SourceInfo(given=url, kind="file_url", url=url)
    by_hand = (f"download it by hand into {downloads_dir()} (the shared cache, never the run folder) and give that "
               f"file's path as the source")
    if not target.is_file():
        cap = int(cap_mb * 1024 * 1024)
        target.parent.mkdir(parents=True, exist_ok=True)
        partial = target.with_name(target.name + ".part")
        try:
            with fetch.client.stream("GET", url) as response:
                if response.status_code >= 400:
                    info.reason = f"The link answered HTTP {response.status_code}."
                    return None, info
                stated = int(response.headers.get("content-length") or 0)
                if stated > cap:
                    info.reason = (f"The file is {stated / 1048576:.0f} MB, over the {cap_mb:g} MB download cap: "
                                   f"{by_hand}, or raise --max-download.")
                    return None, info
                got = 0
                with partial.open("wb") as out:
                    for chunk in response.iter_bytes():
                        got += len(chunk)
                        if got > cap:
                            raise OverflowError
                        out.write(chunk)
        except OverflowError:
            partial.unlink(missing_ok=True)
            info.reason = f"The file passed the {cap_mb:g} MB download cap: {by_hand}, or raise --max-download."
            return None, info
        except httpx.HTTPError as exc:
            partial.unlink(missing_ok=True)
            info.reason = f"The file could not be downloaded ({type(exc).__name__})."
            return None, info
        partial.replace(target)
    try:
        text = (pdf_text(target) if suffix == "pdf" else workbook_text(target) if suffix in ("xlsx", "xlsm")
                else read_text_file(target))
    except Exception as exc:  # a damaged file or an HTML page served under a file's name
        info.reason = f"The downloaded file could not be read ({type(exc).__name__}: {exc})."
        return None, info
    info.scope, info.via = "full_text", f"download ({suffix})"
    return text, info


def _fetched(kind: str, value: str, fetch: Fetcher) -> tuple[Optional[str], SourceInfo]:
    if kind == "file_url":
        return _download(fetch, value, MAX_DOWNLOAD_MB)
    if kind == "arxiv":
        text, info = _arxiv(fetch, value)
    elif kind == "doi" and RXIV_DOI_RE.match(value):
        text, info = _rxiv(fetch, value)
        if text is None:
            text, info = _europepmc(fetch, kind, value)
    else:
        text, info = _europepmc(fetch, kind, value)
    return text, _scope_by_length(text, info)


def pdf_text(path: Path) -> str:
    """A PDF's text: pdftotext -layout where it is installed (it keeps table columns apart), else PyMuPDF."""
    if exe := shutil.which("pdftotext"):
        done = subprocess.run([exe, "-layout", "-enc", "UTF-8", str(path), "-"], capture_output=True, timeout=300)
        if done.returncode == 0:
            return done.stdout.decode("utf-8", errors="replace")
    import fitz  # PyMuPDF
    with fitz.open(str(path)) as doc:
        return "\n\n".join(page.get_text() for page in doc)


def workbook_text(path: Path) -> str:
    """A spreadsheet as text: each sheet under its name, one row per line, cells separated by tabs, so a quote of a
    row ("Table 8 ... 0.42") is located like any passage and its numbers are read."""
    from openpyxl import load_workbook
    book = load_workbook(path, read_only=True, data_only=True)
    out = []
    for sheet in book.worksheets:
        rows = ["\t".join("" if v is None else str(v) for v in row).rstrip("\t")
                for row in sheet.iter_rows(values_only=True)]
        out.append(f"Sheet: {sheet.title}\n" + "\n".join(r for r in rows if r.strip()))
    book.close()
    return "\n\n".join(out)


def load_source(given: Optional[str], base: Path, fetch: Optional[Fetcher],
                cache_dir: Path, shared: bool = True) -> tuple[Optional[str], SourceInfo]:
    if not given:
        return None, SourceInfo(reason="No source was given for this claim.")
    path = Path(given).expanduser()
    path = path if path.is_absolute() else base / path
    if path.is_file():
        suffix = path.suffix.lower()
        if suffix in (".pdf", ".xlsx", ".xlsm"):
            try:
                text = pdf_text(path) if suffix == ".pdf" else workbook_text(path)
            except Exception as exc:  # a damaged or encrypted file: say so, never crash the whole gate
                return None, SourceInfo(given=given, kind="file",
                                        reason=f"The source file {path.name} could not be read ({type(exc).__name__}: "
                                               f"{exc}); convert it to text and give the .txt file.")
            if not text.strip():
                return None, SourceInfo(given=given, kind="file",
                                        reason=f"{path.name} holds no text layer (a scanned PDF?); give its text.")
            return unescaped(text), SourceInfo(given=given, kind="file", scope="supplied",
                                               via="pdf" if suffix == ".pdf" else "spreadsheet")
        text = unescaped(read_text_file(path))
        return text, SourceInfo(given=given, kind="file", scope="supplied", via="file")
    ident = parse_identifier(given)
    if ident is None:
        return None, SourceInfo(given=given, kind="file", reason=f"The source file {path} was not found.")
    text, info = fetch_identifier(ident[0], ident[1], fetch, cache_dir, shared)
    info.url = info.url or identifier_url(*ident)
    return text, info


HYGIENE = Path(__file__).resolve().parents[2] / "manuscript-integrity-check" / "scripts" / "hygiene.py"


@functools.cache
def _hygiene() -> Any:
    """manuscript-integrity-check's hygiene.py: its pattern for text addressed to an AI reviewer is reused here."""
    spec = importlib.util.spec_from_file_location("_refcheck_hygiene", HYGIENE)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["_refcheck_hygiene"] = module  # pydantic resolves deferred annotations through sys.modules
    spec.loader.exec_module(module)
    return module


def aimed_at_ai(text: str) -> tuple[list[str], list[str]]:
    """Passages of a source that may address AI systems, each with its surroundings (at most three), and text hidden
    in Unicode tag characters that does. A visible match is a passage to read: a paper about chatbots or benchmarks
    can say "as an AI assistant" or "produce high scores" for its own reasons."""
    hygiene = _hygiene()
    hidden = "".join(chr(ord(c) - 0xE0000) for m in hygiene.TAG_CHARS.finditer(text) for c in m.group(0)
                     if 0x20 <= ord(c) - 0xE0000 < 0x7F)
    found: list[list[str]] = []
    for body in (text, hidden):
        passages: list[str] = []
        shown = -1  # where the last passage shown ends: two cues in one sentence are one passage
        for m in hygiene.INJECTION.finditer(body):
            if m.start() < shown or len(passages) == 3:
                continue
            shown = m.end() + 40
            passages.append(hygiene._snippet(body[max(0, m.start() - 40):shown], 160))
        found.append(passages)
    return found[0], found[1]


# --------------------------------------------------------------------------------------------------
# The claims file
# --------------------------------------------------------------------------------------------------

class ClaimIn(BaseModel):
    id: str = Field(min_length=1)
    location: str = Field(min_length=1)
    claim: str = Field(min_length=1)
    reference: str = Field(min_length=1)
    quote: Optional[str] = None
    source: Optional[str] = None
    priority: Optional[str] = None
    outcome: Optional[str] = None  # confirmed | partial | rejected | blocked, after the reading
    skeptic_outcome: Optional[str] = None  # the skeptic's outcome, when it read this claim (skeptic.py)

    @field_validator("id", "location", "reference", "source", mode="before")
    @classmethod
    def _scalar_to_text(cls, value: Any) -> Any:
        return str(value) if isinstance(value, (int, float)) and not isinstance(value, bool) else value

    @field_validator("claim", "quote", mode="after")
    @classmethod
    def _not_blank(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and not value.strip():
            raise ValueError("must not be blank")
        return value

    @field_validator("priority")
    @classmethod
    def _known_priority(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and value not in PRIORITIES:
            raise ValueError(f"must be one of {', '.join(sorted(PRIORITIES))}")
        return value

    @field_validator("outcome", "skeptic_outcome")
    @classmethod
    def _known_outcome(cls, value: Optional[str]) -> Optional[str]:
        if value is not None and value not in OUTCOMES:
            raise ValueError(f"must be one of {', '.join(OUTCOMES)}")
        return value


class ClaimsFileError(ValueError):
    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def load_claims(path: Path, fetching: bool = False) -> tuple[list[ClaimIn], Path]:
    """The claims and the directory relative source paths resolve against. Raises ClaimsFileError. `fetching`: the
    list only names sources to read (--fetch-only), so a claim needs no location yet."""
    try:
        raw = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise ClaimsFileError([f"cannot read {path}: {exc}"]) from exc
    try:
        data = json.loads(raw) if path.suffix.lower() == ".json" else yaml.safe_load(raw)
    except (json.JSONDecodeError, yaml.YAMLError) as exc:
        raise ClaimsFileError([f"{path.name} is not valid {'JSON' if path.suffix.lower() == '.json' else 'YAML'}: "
                               f"{str(exc).splitlines()[0]}"]) from exc
    base = path.parent
    if isinstance(data, dict):
        if data.get("sources_dir") is not None:
            base = base / str(data["sources_dir"])
        items = data.get("claims")
    else:
        items = data
    if not isinstance(items, list) or not items:
        raise ClaimsFileError(["expected a non-empty list of claims (top level, or under 'claims:')"])
    claims: list[ClaimIn] = []
    problems: list[str] = []
    seen: set[str] = set()
    for i, item in enumerate(items):
        label = f"claims[{i}]" + (f" (id {item.get('id')})" if isinstance(item, dict) and item.get("id") else "")
        if not isinstance(item, dict):
            problems.append(f"{label}: expected a mapping of fields, got {type(item).__name__}")
            continue
        if isinstance(item.get("sources"), dict):  # sample_claims.py: each marker's identifier; `source` names one
            chosen = str(item.get("source") or "").strip()
            if chosen in item["sources"]:
                item = {**item, "source": item["sources"][chosen]}
            elif not chosen and len(set(item["sources"].values())) == 1:
                item = {**item, "source": next(iter(item["sources"].values()))}
        if fetching and not item.get("location"):
            item = {**item, "location": "not given yet"}
        try:
            claim = ClaimIn.model_validate(item)
        except ValidationError as exc:
            for err in exc.errors():
                field = ".".join(str(p) for p in err["loc"]) or "entry"
                problems.append(f"{label}: '{field}' {err['msg'].lower()}")
            continue
        if claim.id in seen:
            problems.append(f"{label}: duplicate id '{claim.id}'")
            continue
        seen.add(claim.id)
        claims.append(claim)
    if problems:
        raise ClaimsFileError(problems)
    return claims, base


# --------------------------------------------------------------------------------------------------
# Checking a claim
# --------------------------------------------------------------------------------------------------

class ClaimResult(BaseModel):
    id: str
    location: str
    reference: str
    claim: str
    priority: Optional[str] = None
    outcome: Optional[str] = None
    skeptic_outcome: Optional[str] = None
    status: str
    flags: list[str] = []
    quote: Optional[str] = None
    match: Optional[str] = None  # exact | ellipsis
    source: SourceInfo
    numbers: Optional[NumberCheck] = None
    polarity: list[str] = []
    secondary_markers: list[str] = []
    context: Optional[str] = None
    closest_passage: Optional[str] = None
    closest_ratio: Optional[float] = None
    notes: list[str] = []


def check_claim(claim: ClaimIn, text: Optional[str], source: SourceInfo) -> ClaimResult:
    result = ClaimResult(id=claim.id, location=claim.location, reference=claim.reference, claim=claim.claim,
                         priority=claim.priority, outcome=claim.outcome, skeptic_outcome=claim.skeptic_outcome,
                         status="quote_located", quote=claim.quote,
                         source=source)
    if text is not None:
        source.characters = len(text)
    if text is None or not text.strip():
        result.status, result.flags = "source_unavailable", ["source_unavailable"]
        return result
    norm_source = normalise(text)
    if not claim.quote:
        if source.scope in ("abstract", "partial"):
            result.status, result.flags = "source_unavailable", ["source_unavailable"]
            result.notes.append("Only the abstract was available and no quote was given; read the full text.")
        else:
            result.status, result.flags = "quote_not_found", ["quote_not_found"]
            result.notes.append("No quote was given. Locate the passage that carries the claim and add it.")
        return result
    found = locate(claim.quote, norm_source)
    if found is None:
        passage, ratio = closest_passage(normalise(claim.quote), norm_source)
        result.closest_passage, result.closest_ratio = passage, ratio
        if source.scope in ("abstract", "partial"):
            result.status, result.flags = "source_unavailable", ["source_unavailable"]
            result.notes.append("The quote is not in the abstract, the only text available; the full text may hold it."
                                if source.scope == "abstract" else
                                "The quote is not in the texts read for this work (not the full text); the full text "
                                "may hold it.")
        else:
            result.status, result.flags = "quote_not_found", ["quote_not_found"]
            if (gap := parts_apart(claim.quote, norm_source)) is not None:
                result.notes.append(f"Each part of the quote is in the source, in order, but up to {gap} words apart, "
                                    f"more than a joined quote may skip: quote the parts as separate passages.")
        return result
    start, end, kind = found
    result.match = kind
    result.context = sentence_context(norm_source, start, end)
    result.secondary_markers = secondary_markers(result.context)
    if len(normalise(claim.quote)) < MIN_QUOTE_CHARS:
        result.notes.append("The quote is short; a short string can occur by chance. Read the passage around it.")
    if source.scope == "abstract":
        result.notes.append("Located in the abstract; the full text was not available.")
    elif source.scope == "partial":
        result.notes.append("Located in a text read earlier for this work (an excerpt); the full text was not "
                            "available.")
    result.numbers = check_numbers(claim.claim, claim.quote)
    result.polarity = polarity_mismatch(claim.claim, claim.quote)
    if result.polarity:
        result.flags.append("polarity_mismatch")
    if result.numbers.missing:
        result.flags.append("numbers_missing")
    result.status = next((s for s in STATUSES if s in result.flags), "quote_located")
    return result


class SupportReport(BaseModel):
    claims_file: str
    online: bool
    cache_dir: str
    summary: dict[str, int]
    # The reading's outcomes counted from the claims file: {counts (in the report's words), unrated, skeptic_stricter,
    # sentence}, for the report to quote.
    outcomes: dict[str, Any] = {}
    results: list[ClaimResult]
    sample: Optional[dict[str, Any]] = None  # the random sample's estimate for the unchecked cited sentences
    note: str = ("Mechanical checks only. A located quote does not show that the source supports the claim, and no "
                 "status here means 'confirmed': a reader decides that from the passage (references/claim-support.md).")


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """The 95% Wilson interval of a proportion k/n, which stays within 0 and 1 for a small sample."""
    if n == 0:
        return 0.0, 1.0
    p = k / n
    centre, half = p + z * z / (2 * n), z * ((p * (1 - p) + z * z / (4 * n)) / n) ** 0.5
    return max(0.0, (centre - half) / (1 + z * z / n)), min(1.0, (centre + half) / (1 + z * z / n))


def sample_meta(path: Path) -> Optional[dict[str, Any]]:
    """The `sample` block sample_claims.py writes into a claims file, when the file has one."""
    try:
        raw = path.read_text(encoding="utf-8")
        data = json.loads(raw) if path.suffix.lower() == ".json" else yaml.safe_load(raw)
    except (OSError, UnicodeDecodeError, json.JSONDecodeError, yaml.YAMLError):
        return None
    meta = data.get("sample") if isinstance(data, dict) else None
    return meta if isinstance(meta, dict) and isinstance(meta.get("population"), int) else None


def estimate(meta: dict[str, Any], results: list["ClaimResult"]) -> dict[str, Any]:
    """What the sampled sentences say about the cited sentences nobody checked: the share not fully supported among
    those the reading could judge, its 95% interval, and that range applied to the unchecked rest. Blocked claims
    are left out of the share; unrated ones keep the estimate from being given."""
    drawn = [r for r in results if r.priority == "sample"]
    counts = {o: sum(r.outcome == o for r in drawn) for o in OUTCOMES}
    unrated = [r.id for r in drawn if r.outcome is None]
    judged = counts["confirmed"] + counts["partial"] + counts["rejected"]
    off = counts["partial"] + counts["rejected"]
    rest = max(0, int(meta["population"]) - len(drawn))
    out: dict[str, Any] = {**{k: meta.get(k) for k in ("seed", "cited_sentences", "by_priority", "population")},
                           "drawn": len(drawn), "outcomes": counts, "unrated": unrated, "unchecked": rest}
    if judged and not unrated:
        low, high = wilson(off, judged)
        out |= {"share_not_supported": round(off / judged, 3), "interval": [round(low, 3), round(high, 3)],
                "unchecked_not_supported": [round(low * rest), round(high * rest)],
                "check_the_rest": off / judged > 0.2}
    return out


def read_sources(given: list[Optional[str]], base: Path, fetch: Optional[Fetcher], cache_dir: Path, shared: bool,
                 budget: Optional[float] = SOURCE_BUDGET, workers: int = WORKERS
                 ) -> dict[str, tuple[Optional[str], SourceInfo]]:
    total = (fetch.total_deadline - time.monotonic()) if fetch is not None and fetch.total_deadline else 0.0
    """Each distinct source read once, a few at a time (each host still one request at a time, through the Fetcher),
    each within its time budget; a source whose time ran out says so and is not kept, so the next run asks again."""
    keys = list(dict.fromkeys(g or "" for g in given))

    def one(key: str) -> tuple[Optional[str], SourceInfo]:
        if fetch is None:
            return load_source(key or None, base, fetch, cache_dir, shared)
        with fetch.budget(budget):
            text, info = load_source(key or None, base, fetch, cache_dir, shared)
            if text is None and fetch.past_total():
                info.reason = (f"The fetch's limit of {total:g} seconds for all sources ran out before "
                               f"{key or 'this source'} was read, so it was left; run the fetch again (texts already "
                               f"read are kept) or give a longer --total-budget.")
            elif text is None and fetch.out_of_time():
                taken, waited = fetch.time_taken()
                info.reason = (f"Reading {key or 'this source'} took more than its {budget:g} seconds of its own "
                               f"requests (it stopped after {taken:.0f} s"
                               + (f", {waited:.0f} s of them waiting for a busy host, which do not count" if waited >= 1
                                  else "") +
                               "), so it was left; run the fetch again (texts already read are kept) or give a longer "
                               "--source-budget.")
        return text, info

    if fetch is None or len(keys) < 2 or workers < 2:
        return {key: one(key) for key in keys}
    with ThreadPoolExecutor(max_workers=workers) as pool:
        return dict(zip(keys, pool.map(one, keys)))


def fetch_sources(claims_path: Path, online: bool, cache_dir: Path, shared: bool = True,
                  budget: Optional[float] = SOURCE_BUDGET, total: Optional[float] = TOTAL_BUDGET) -> list[dict[str, Any]]:
    """Each distinct source of the claims file, read into the cache with nothing checked: where its text is, how much
    of the work it holds, or why there is none. The claims may have no quote yet: the texts are read first, the
    passages copied from them after, so no agent runs the gate empty to fill the cache."""
    claims, base = load_claims(claims_path, fetching=True)
    fetch = Fetcher(total) if online else None
    try:
        texts = read_sources([c.source for c in claims], base, fetch, cache_dir, shared, budget)
    finally:
        if fetch is not None:
            fetch.close()
    sources: dict[str, dict[str, Any]] = {}
    for claim in claims:
        key = claim.source or ""
        if key in sources:
            sources[key]["claims"].append(claim.id)
            continue
        text, info = texts[key]
        path = info.cache_file
        if text is not None and info.kind == "file":
            given = Path(claim.source or "").expanduser()
            path = str(given if given.is_absolute() else base / given)
        sources[key] = {"source": claim.source, "claims": [claim.id], "scope": info.scope if text else "none",
                        "text": path if text is not None else None, "characters": len(text or ""),
                        "via": info.via, "reason": None if text is not None else info.reason,
                        "free_urls": info.free_urls, "url": info.url}
    return list(sources.values())


def fetched_markdown(sources: list[dict[str, Any]]) -> str:
    out = ["# Sources read for the claims", ""]
    for s in sources:
        head = f"- **{s['source'] or '(no source)'}** ({', '.join(s['claims'])}): "
        if s["text"]:
            out.append(head + f"{s['scope'].replace('_', ' ')}, {s['characters']} characters, in `{s['text']}`")
        else:
            free = f" Free pages: {', '.join(s['free_urls'])}." if s["free_urls"] else ""
            out.append(head + f"no text. {s['reason'] or ''}{free}".rstrip())
    return "\n".join(out) + "\n"


def run(claims_path: Path, online: bool, cache_dir: Path, shared: bool = True,
        budget: Optional[float] = SOURCE_BUDGET, total: Optional[float] = TOTAL_BUDGET) -> SupportReport:
    claims, base = load_claims(claims_path)
    fetch = Fetcher(total) if online else None
    results: list[ClaimResult] = []
    try:
        texts = read_sources([c.source for c in claims], base, fetch, cache_dir, shared, budget)
    finally:
        if fetch is not None:
            fetch.close()
    for text, info in texts.values():
        if text:
            info.aimed_at_ai, info.hidden_for_ai = aimed_at_ai(text)
    for claim in claims:
        text, info = texts[claim.source or ""]
        results.append(check_claim(claim, text, info.model_copy(deep=True)))
    summary = {status: sum(r.status == status for r in results) for status in STATUSES}
    # A claim with two flags is counted under each, so a count of 0 never hides what set the exit code.
    summary.update({flag: sum(flag in r.flags for r in results) for flag in FLAGGED})
    summary["claims"] = len(results)
    summary["with_secondary_markers"] = sum(bool(r.secondary_markers) for r in results)
    summary["sources_aimed_at_ai"] = len({r.source.given for r in results if r.source.aimed_at_ai})
    summary["sources_hiding_text_for_ai"] = len({r.source.given for r in results if r.source.hidden_for_ai})
    reused = {r.source.given: r.source.reused_from for r in results if r.source.reused_from}
    summary["sources_reused"] = len(reused)
    summary["sources_read"] = len({r.source.given for r in results if r.source.characters})
    meta = sample_meta(claims_path)
    return SupportReport(claims_file=str(claims_path), online=online, cache_dir=str(cache_dir), summary=summary,
                         outcomes=outcome_counts(results),
                         results=results, sample=estimate(meta, results) if meta else None)


def final_outcome(r: "ClaimResult") -> Optional[str]:
    """The reading's outcome, or the skeptic's where it is stricter (claim-support.md: report the stricter outcome
    unless a passage the skeptic missed settles the claim; then record that outcome as the reading's)."""
    mine, theirs = r.outcome, r.skeptic_outcome
    if mine in STRICTNESS and theirs in STRICTNESS and STRICTNESS[theirs] > STRICTNESS[mine]:
        return theirs
    return mine


def outcome_counts(results: list["ClaimResult"]) -> dict[str, Any]:
    """How many claims had each outcome, counted from the claims file (the skeptic's where stricter), in the report's
    words, for the report to quote rather than count by hand."""
    finals = [final_outcome(r) for r in results]
    counts = {OUTCOME_WORDS[o]: sum(f == o for f in finals) for o in OUTCOMES}
    unrated = [r.id for r, f in zip(results, finals) if f is None]
    stricter = [{"id": r.id, "reading": r.outcome, "skeptic": r.skeptic_outcome} for r, f in zip(results, finals)
                if f != r.outcome]
    rated = len(results) - len(unrated)
    sentence = (f"Of the {_plural(rated, 'claim', 'claims')} read, " + ", ".join(f"{n} {w}" for w, n in counts.items())
                + "." if rated else "No claim has an outcome yet.")
    if unrated:
        sentence += f" {_plural(len(unrated), 'claim has', 'claims have')} no outcome yet ({_listed(unrated)})."
    return {"counts": counts, "unrated": unrated, "skeptic_stricter": stricter, "sentence": sentence}


def exit_code(report: SupportReport) -> int:
    # A polarity flag is a word list's reading, a prompt to read the passage: alone it never fails the run.
    if any((set(r.flags) & (FLAGGED - {"polarity_mismatch"})) or r.source.hidden_for_ai for r in report.results):
        return 1
    if any(r.status == "source_unavailable" for r in report.results):
        return 3
    return 0


# Each status in words, as a heading and as the summary's phrase for "For N claims, ...".
STATUS_HEADING = {
    "quote_not_found": "The quoted passage was not found in the source",
    "polarity_mismatch": "The passage points in a different direction from the claim",
    "numbers_missing": "A number in the claim is not in the passage",
    "source_unavailable": "This claim could not be checked: no source text was available",
    "quote_located": "The quoted passage was found in the source",
}
STATUS_SUMMARY = {
    "quote_located": "the quoted passage was found in the source and nothing was flagged",
    "numbers_missing": "the passage was found, but a number in the claim is not in it",
    "polarity_mismatch": "the passage was found, but it points in a different direction from the claim",
    "quote_not_found": "the quoted passage was not found in the source text",
    "source_unavailable": "no source text was available, so the check could not run",
}
REPORT_ORDER = ("quote_not_found", "polarity_mismatch", "numbers_missing", "source_unavailable", "quote_located")
SERVICE_NAMES = {"europepmc": "Europe PMC", "ncbi": "NCBI's PMC service", "biorxiv": "bioRxiv", "medrxiv": "medRxiv", "arxiv": "arXiv"}
FILE_LINE = re.compile(r"^(?P<file>[^:()]+?):(?P<line>\d+)(?:\s*\((?P<section>[^)]*)\))?$")
LINE_ONLY = re.compile(r"^(?:L|line\s*)?(?P<line>\d+)$", re.IGNORECASE)


def where_in_manuscript(location: str) -> str:
    """'seeded.md:14 (Introduction)' as 'under Introduction (seeded.md, line 14)'; never a bare 'L14'."""
    location = " ".join(location.split())
    m = FILE_LINE.match(location)
    if m and m.group("section"):
        return f"under {m.group('section')} ({m.group('file')}, line {m.group('line')})"
    if m:
        return f"({m.group('file')}, line {m.group('line')})"
    m = LINE_ONLY.match(location)
    if m:
        return f"(line {m.group('line')})"
    return f"under {location}"


def _quoted(text: str) -> str:
    return "“" + " ".join(text.split()) + "”"


def _quoted_end(text: str) -> str:
    """A quotation that ends a sentence: the full stop is added only when the quote does not end one itself."""
    return _quoted(text) + ("" if text.rstrip()[-1:] in ".!?" else ".")


def _plural(n: int, one: str, many: str) -> str:
    return f"{n} {one if n == 1 else many}"


def _listed(items: list[str]) -> str:
    return items[0] if len(items) == 1 else ", ".join(items[:-1]) + " and " + items[-1]


def _source_sentence(r: ClaimResult) -> str:
    cited = f"It cites reference {r.reference}" + (f" ({r.source.url})" if r.source.url else "") + "."
    if r.source.scope == "supplied":
        return f"{cited} The source text was read from the supplied file {r.source.given}."
    earlier = ""
    if r.source.reused_from:
        reused = r.source.reused_from
        earlier = (f" It reused {_plural(reused['texts'], 'text', 'texts')} read for this work earlier"
                   + (f" (in run {', '.join(reused['runs'])}" if reused.get("runs") else " (")
                   + (f", the oldest on {reused['oldest']})" if reused.get("oldest") else ")") + ".")
    if r.source.scope == "partial":
        return f"{cited} More than the abstract but not the full text was read: {r.source.via}.{earlier}"
    if r.source.scope in ("full_text", "abstract"):
        via = r.source.via or ""
        service = SERVICE_NAMES.get(via.split(":", 1)[0], "")
        version = re.search(r"\(version [^)]+\)", via)
        what = "The full text" if r.source.scope == "full_text" else "Only the abstract"
        return (f"{cited} {what} was read" + (f" from {service}" if service else "")
                + (f" {version.group(0)}" if version else "") + "." + earlier)
    return cited


def _claim_block(r: ClaimResult) -> list[str]:
    lines = [f"## {STATUS_HEADING[r.status]} (claim {r.id})", "",
             f"The manuscript says, {where_in_manuscript(r.location)}: {_quoted_end(r.claim)}", "",
             _source_sentence(r), ""]
    found = r.status in ("quote_located", "numbers_missing", "polarity_mismatch")
    if r.status == "source_unavailable":
        lines.append(f"This claim could not be checked. {r.source.reason or 'No source text was available.'}")
        if r.source.free_urls:
            lines.append("A free full text is listed at " + _listed(r.source.free_urls) + "; read it there.")
        if r.quote:
            lines.append(f"The passage to look for is {_quoted_end(r.quote)}")
    elif r.status == "quote_not_found" and r.quote:
        lines.append(f"The quoted passage, {_quoted(r.quote)}, was not found in the source text.")
        if r.closest_passage:
            alike = f", about {round(100 * r.closest_ratio)}% alike," if r.closest_ratio is not None else ""
            lines.append(f"The closest passage in the source{alike} reads "
                         f"{_quoted(r.closest_passage)}. The quote may be misquoted, or it may sit in a figure, a "
                         "table or a supplement that the text lacks.")
    elif found:
        how = " Its parts were found in order, with the omissions marked." if r.match == "ellipsis" else ""
        lines.append(f"The quoted passage was found in the source: {_quoted_end(r.quote or '')}{how}")
    extra: list[str] = []
    if r.source.hidden_for_ai:
        extra.append("The source hides text addressed to AI systems in invisible characters: "
                     + _listed([_quoted(a) for a in r.source.hidden_for_ai]) + ". The check did not act on it. Hidden "
                     "instructions to AI tools are a sign of a manipulated document, so read this source yourself "
                     "before relying on it.")
    if r.source.aimed_at_ai:
        extra.append("The source contains " + ("a passage" if len(r.source.aimed_at_ai) == 1 else "passages")
                     + " that may address AI systems: " + _listed([_quoted(a) for a in r.source.aimed_at_ai]) + ". The "
                     "check did not act on it. Read it in context: a paper about language models or benchmarks can "
                     "use such words for its own reasons.")
    if r.numbers and r.numbers.missing:
        extra.append(f"The claim gives {_listed(r.numbers.missing)}, which the passage does not contain. The number "
                     "may be wrong, or it may sit in a nearby sentence, a table or a conversion, so read the source "
                     "around the passage before deciding.")
    if r.numbers and r.numbers.year_like_missing:
        extra.append(f"The claim also gives the year {_listed(r.numbers.year_like_missing)}, which is not in the "
                     "passage; a year rarely needs to be, so it is not flagged.")
    for reason in r.polarity:
        extra.append(f"{reason} A word list cannot read every sentence, so read both and decide.")
    if r.secondary_markers:
        extra.append("The passage around the quote cites or reports other work ("
                     + _listed([_quoted(m) for m in r.secondary_markers]) + "), so the number may come from a primary "
                     "study. Cite that study after checking its own text, or write “as summarised by”.")
    extra += r.notes
    if found and not extra:
        extra.append("Nothing was flagged. Read the passage to decide whether it carries the claim as written.")
    if extra:
        lines += [""] + extra
    return lines + [""]


def _sample_lines(e: dict[str, Any]) -> list[str]:
    """The random sample's estimate, in sentences for the authors."""
    o = e["outcomes"]
    lines = ["## A random sample of the other cited sentences", "",
             f"The priority claims took {_plural(int(e['by_priority'] or 0), 'cited sentence', 'cited sentences')}. Of "
             f"the other {e['population']}, {e['drawn']} were drawn at random (seed {e['seed']}, so the draw can be "
             f"repeated) and checked like the rest."]
    if e["unrated"]:
        lines.append(f"{_plural(len(e['unrated']), 'sampled sentence has', 'sampled sentences have')} no outcome yet "
                     f"({_listed(e['unrated'])}): record each reading's outcome before the estimate is given.")
        return lines + [""]
    if "share_not_supported" not in e:
        lines.append(f"None of them could be judged ({o['blocked']} blocked), so the sample gives no estimate.")
        return lines + [""]
    judged = o["confirmed"] + o["partial"] + o["rejected"]
    off = o["partial"] + o["rejected"]
    low, high = (round(100 * x) for x in e["interval"])
    few, many = e["unchecked_not_supported"]
    lines.append(f"Of the {judged} the reading could judge, {off} {'was' if off == 1 else 'were'} not fully supported "
                 f"by {'its' if judged == 1 else 'their'} source ({round(100 * e['share_not_supported'])}%; with 95% "
                 f"confidence between {low}% and {high}%)"
                 + (f"; {o['blocked']} could not be checked" if o["blocked"] else "") + ".")
    lines.append(f"If the cited sentences nobody checked are like the sample, about {few} to {many} of those "
                 f"{e['unchecked']} may not be fully supported. This is an estimate from a sample, not a check of each "
                 "sentence.")
    if e["check_the_rest"]:
        lines.append("More than one in five of the sample was not fully supported, which points to a habit of the "
                     "draft: the remaining cited sentences are checked too, in the order they appear.")
    return lines + [""]


def to_markdown(report: SupportReport) -> str:
    s = report.summary
    out = ["# Do the cited sources contain the quoted passages?", "",
           f"This report covers the {_plural(s['claims'], 'claim', 'claims')} in {Path(report.claims_file).name}. "
           "For each claim it looks for the quoted passage in the source's text, then compares the claim's numbers "
           "and direction of effect with the passage. It is a mechanical check: a passage that was found still has "
           "to be read to decide whether it supports the claim.", ""]
    counts = [f"For {_plural(s[k], 'claim', 'claims')}, {STATUS_SUMMARY[k]}." for k in
              ("quote_located", "numbers_missing", "polarity_mismatch", "quote_not_found", "source_unavailable") if s[k]]
    out += [" ".join(counts), ""]
    o = report.outcomes
    if o and len(o["unrated"]) < s["claims"]:  # once the reading has recorded outcomes
        out += ["## The reading's outcomes", "", o["sentence"]]
    if o and o["skeptic_stricter"]:
        out.append("These count at the skeptic's stricter outcome, not the reading's: "
                   + "; ".join(f"{x['id']} ({OUTCOME_WORDS[x['skeptic']]}, the reading said "
                               f"{OUTCOME_WORDS[x['reading']]})" for x in o["skeptic_stricter"])
                   + ". Where a passage the skeptic missed settles a claim, record that as the claim's outcome and "
                   "drop its skeptic_outcome.")
    out.append("")
    if s.get("sources_hiding_text_for_ai"):
        out += [f"{_plural(s['sources_hiding_text_for_ai'], 'source hides', 'sources hide')} text addressed to AI "
                "systems in invisible characters; the claims citing them say where. The check did not act on it.", ""]
    if s.get("sources_aimed_at_ai"):
        out += [f"{_plural(s['sources_aimed_at_ai'], 'source contains', 'sources contain')} passages that may address "
                "AI systems, listed with the claims citing them, to read in context.", ""]
    if s.get("sources_reused"):
        oldest = min((r.source.reused_from.get("oldest") or "" for r in report.results if r.source.reused_from),
                     default="")
        out += [f"{_plural(s['sources_reused'], 'source was', 'sources were')} read with texts kept from earlier reads "
                f"of the same work (source_cache.py{', the oldest from ' + oldest if oldest else ''}); "
                f"{max(s['sources_read'] - s['sources_reused'], 0)} only from what this run fetched or was given. The "
                "verdicts are this run's own.", ""]
    if not report.online:
        out += ["The check ran offline, so sources given only as an identifier were read from the local cache. A run "
                "with the online lookups fetches their open-access text.", ""]
    if report.sample:
        out += _sample_lines(report.sample)
    for status in REPORT_ORDER:
        for r in report.results:
            if r.status == status:
                out += _claim_block(r)
    return "\n".join(out).rstrip("\n") + "\n"


@app.command()
def main(
    claims_file: Annotated[Path, typer.Argument(exists=True, dir_okay=False, readable=True,
                                                help="YAML or JSON claims file")],
    online: Annotated[bool, typer.Option(help="Fetch legal open-access text for identifiers (Europe PMC, "
                                              "bioRxiv/medRxiv, arXiv)")] = False,
    cache_dir: Annotated[Optional[Path], typer.Option(help="Where fetched texts are kept; in a run, "
                                                           "RUN/manuscript-reference-check/sources (default: the "
                                                           "platform's cache folder, under "
                                                           "manuscript-reference-check/sources)")] = None,
    json_out: Annotated[Optional[Path], typer.Option("--json", help="Write the full report as JSON")] = None,
    shared_cache: Annotated[bool, typer.Option(help="Use and add to the texts read for each work in earlier runs "
                                                    "(source_cache.py); --no-shared-cache reads afresh")] = True,
    md_out: Annotated[Optional[Path], typer.Option("--md", help="Write the Markdown report here (default: stdout)")] = None,
    fetch_only: Annotated[bool, typer.Option(help="Only read each source into the cache and say where its text is; "
                                                  "check nothing (claims need no quote yet). Exit 3 when a source "
                                                  "has no text")] = False,
    source_budget: Annotated[float, typer.Option(help="Seconds of its own requests one source may take online "
                                                      "(waiting behind other sources of the same host does not "
                                                      "count); a source past it is left for the next run")] = SOURCE_BUDGET,
    total_budget: Annotated[float, typer.Option(help="Seconds the whole fetch may take on the clock, waits "
                                                     "included; sources not read by then are left for the next "
                                                     "run")] = TOTAL_BUDGET,
    max_download: Annotated[float, typer.Option(help="MB a source given as a direct file link (a supplement's "
                                                     "PDF or spreadsheet) may download; larger ones are left for a "
                                                     "download by hand into the shared cache")] = MAX_DOWNLOAD_MB,
) -> None:
    global MAX_DOWNLOAD_MB
    MAX_DOWNLOAD_MB = max_download
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on the console whatever the platform's default
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass
    if fetch_only:
        try:
            sources = fetch_sources(claims_file, online, (cache_dir or default_cache_dir()).expanduser(), shared_cache,
                                    source_budget, total_budget)
        except ClaimsFileError as exc:
            typer.echo(f"malformed claims file {claims_file}:", err=True)
            for problem in exc.problems:
                typer.echo(f"  - {problem}", err=True)
            raise typer.Exit(code=2) from exc
        if json_out:
            json_out.write_text(json.dumps({"sources": sources}, indent=2, ensure_ascii=False), encoding="utf-8")
        md = fetched_markdown(sources)
        if md_out:
            md_out.write_text(md, encoding="utf-8")
            typer.echo(f"wrote {md_out}")
        else:
            typer.echo(md)
        raise typer.Exit(code=3 if any(s["text"] is None for s in sources) else 0)
    try:
        report = run(claims_file, online, (cache_dir or default_cache_dir()).expanduser(), shared_cache, source_budget,
                     total_budget)
    except ClaimsFileError as exc:
        typer.echo(f"malformed claims file {claims_file}:", err=True)
        for problem in exc.problems:
            typer.echo(f"  - {problem}", err=True)
        raise typer.Exit(code=2) from exc
    if json_out:
        json_out.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    md = to_markdown(report)
    failing = [f"{r.id} ({', '.join(STATUS_HEADING[f][0].lower() + STATUS_HEADING[f][1:] for f in r.flags if f in FLAGGED - {'polarity_mismatch'})})"
               for r in report.results if set(r.flags) & (FLAGGED - {"polarity_mismatch"})]
    if failing:
        typer.echo(f"Exit 1 because of: {'; '.join(failing)}.", err=True)
    if md_out:
        md_out.write_text(md, encoding="utf-8")
        typer.echo(f"wrote {md_out}")
    else:
        typer.echo(md)
    raise typer.Exit(code=exit_code(report))


if __name__ == "__main__":
    app()
