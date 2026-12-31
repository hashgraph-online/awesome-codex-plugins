# /// script
# requires-python = ">=3.11"
# dependencies = ["typer>=0.12", "httpx>=0.27", "pydantic>=2.6", "pyyaml>=6"]
# ///
"""Mechanical pre-submission scan of a manuscript (Markdown, LaTeX or plain text).

Finds what desk screeners find mechanically: chatbot leftovers, placeholders, missing declarations,
undisclosed AI use, unverifiable or mismatched references, overclaiming and LLM-overused vocabulary.
It reports; it never rewrites. The judgement calls (is this claim calibrated? is the denominator
reported?) are the skill's job, not this script's.

    uv run --script scan.py PAPER.md                      # offline checks only
    uv run --script scan.py PAPER.md --online             # also resolve DOIs / PMIDs / arXiv ids
    uv run --script scan.py PAPER.md --online --json out.json --md out.md
    uv run --script scan.py PAPER.md --references-only --online  # focused citation check
    uv run --script scan.py PAPER.md --final              # about to submit: end-stage items count too
    uv run --script scan.py PAPER.md --online --json out.json --retry-unanswered out.json --json out.2.json

With --online the references are looked up a few at a time, never more than one request at a time to one service
(each with its own spacing: arXiv 3 s, NCBI 0.4 s, doi.org 1 s); a service that answers HTTP 429 is asked again after
the wait it gives (Retry-After, at most a minute). The lookups that got no answer are listed at the end (stderr, and
`unanswered` in the JSON); --retry-unanswered EARLIER.json keeps every answer that earlier run got and asks again only
for those.

The Markdown report groups findings by when the authors can act on them (fix now, then the writing, once the journal
is chosen, before submission) and quotes each one in its section; reference details a registry settles are counted
after the groups, not listed as problems. A draft's readiness and the exit code count only the current work unless
--final says the authors are about to submit. The JSON keeps every field, line numbers and status codes included,
for other tools.

Exit codes: 0 no blocker among the counted findings and, with --online, every lookup answered (major and minor
findings may remain: read them); 1 at least one blocker; 2 usage error; 3 with --online, no blocker but at least
one lookup did not answer, so the run cannot be called clean.
"""

from __future__ import annotations

import csv
import fnmatch
import html
import importlib.util
import ipaddress
import json
import re
import subprocess
import sys
import threading
import time
from concurrent.futures import ThreadPoolExecutor
import tomllib
import unicodedata
import urllib.parse
from collections import Counter
from difflib import SequenceMatcher
from enum import Enum
from pathlib import Path
from typing import Annotated, Any, Callable, Optional

import httpx
import typer
import yaml
from pydantic import BaseModel, PrivateAttr

app = typer.Typer(add_completion=False, no_args_is_help=True)

USER_AGENT = "manuscript-integrity-check/1.0 (pre-submission self-check; mailto:none@example.invalid)"


class Severity(str, Enum):
    blocker = "blocker"  # a desk-reject trigger by itself
    major = "major"  # an editor or reviewer will object
    minor = "minor"  # style or calibration
    info = "info"  # needs a human look, may be fine


class Stage(str, Enum):
    """When the authors can act on a finding (references/author-priorities.md, "Order the work")."""
    now = "now"  # the science and the evidence
    writing = "writing"
    journal = "journal"  # once the journal is chosen
    final = "final"  # before submission, once the code, data and results are final


class Finding(BaseModel):
    check: str
    severity: Severity
    line: Optional[int] = None
    excerpt: str = ""
    message: str
    suggestion: str = ""
    section: Optional[str] = None  # the heading the line falls under, or the bibliography file and entry
    quote: str = ""  # the line or entry as written, shortened with [...] around the problem
    quote_span: Optional[tuple[int, int]] = None  # where the problem sits inside `quote`
    stage: str = ""  # a Stage value; filled from the check when not set where the finding is made
    why: str = ""  # why it matters for the paper, in a sentence for the authors
    # A reference detail a registry settles, with one right answer: counted with the other corrections, never listed
    # as a problem. agreed: two sources give the record's value (apply it under the `edits` setting); one-source: only
    # one record was compared (a suggested repair: the entry keeps its text until a second source agrees);
    # sources-disagree: a second registry gives the entry's value (left as it is, unverified).
    repair: str = ""  # "" | agreed | one-source | sources-disagree
    repair_kind: str = ""  # journal | year | volume | pages | title | author list | published version
    # Set for a finding about a bibliography entry: `quote` is then the entry, not a line of the manuscript.
    _entry: bool = PrivateAttr(default=False)


class PublishedVersion(BaseModel):
    """Where a cited preprint was published, and how that record compares with the preprint's."""
    doi: Optional[str] = None
    title: Optional[str] = None
    venue: Optional[str] = None
    year: Optional[str] = None
    # crossref:is-preprint-of | biorxiv:published | medrxiv:published | arxiv:doi | arxiv:journal_ref, recorded by the
    # registries; arxiv:comment | crossref:title-search, candidates found by this script for the authors to confirm
    source: str = ""
    comment: Optional[str] = None  # the arXiv comment that names a venue ("Accepted by EMNLP 2023")
    title_similarity: Optional[float] = None
    shared_authors: Optional[bool] = None
    retraction: Optional[str] = None  # of the published version, when its record was read
    metadata_checked: bool = False


class Reference(BaseModel):
    line: int
    text: str
    doi: Optional[str] = None
    pmid: Optional[str] = None
    arxiv: Optional[str] = None
    url: Optional[str] = None  # a BibTeX url field that is not a DOI, arXiv or PubMed link
    other_ids: list[str] = []  # further identifiers the entry carries ("doi:10...", "pmid:123"), each checked too
    cited_title: Optional[str] = None  # the title as cited, when the entry has a title field (BibTeX)
    # Strictly normalised cited title against the record's: same | differs (a fuzzy match that is not exact) |
    # no_title (an entry that gives no title) | not_compared (no record was read). A plain entry has no title field:
    # its words are compared with the record's title: same | close (some words differ) | differs (another work)
    title_check: str = "not_compared"
    other_id_checks: list[dict[str, Optional[str]]] = []  # one per other_ids: id, state, title, why, same_work
    url_status: Optional[str] = None  # the url field's answer: "ok HTTP 200", "dead HTTP 404", "blocked ...", "unknown ..."
    resolved_title: Optional[str] = None
    resolved_year: Optional[str] = None
    # The record's dates as precise as it gives them ("2023-11-02", "2024-01"): print, online and issued, so a paper's
    # eligibility window or search date ("published before February 2024") is checked from the scan.
    resolved_dates: dict[str, str] = {}
    # The record's journal names, volume and pages (or article number), compared with the entry's
    resolved_venues: list[str] = []
    resolved_volume: Optional[str] = None
    resolved_pages: Optional[str] = None
    resolved_first_author: Optional[str] = None
    first_author_found: Optional[bool] = None
    title_similarity: Optional[float] = None
    # not_checked | resolved | mismatch | unresolved | retracted | concern | no_identifier | lookup_failed
    status: str = "not_checked"
    # Retraction checking with its source, so that an unchecked reference never reads as clean:
    # retracted | concern | none_found (the registries asked hold no notice) | not_checked | not_covered (a DataCite
    # software or data record, a Zenodo, figshare or Dryad DOI: no retraction registry covers it)
    retraction: str = "not_checked"
    retraction_source: Optional[str] = None  # e.g. "crossref (retraction-watch)", "crossref+europepmc", "pubmed"
    retraction_notice: Optional[str] = None
    is_preprint: Optional[bool] = None
    published_version: Optional[PublishedVersion] = None
    withdrawn: Optional[bool] = None  # None: not checked (arXiv and bioRxiv/medRxiv expose withdrawals)
    withdrawn_source: Optional[str] = None
    resolved_authors: list[str] = []  # "Family, Given" as the record lists them
    author_check: str = "not_compared"  # consistent | differs | not_compared
    author_notes: list[str] = []
    author_severity: Optional[str] = None  # minor | info, when author_check is "differs"
    lookup_notes: list[str] = []
    # A second registry's record of the same work (Europe PMC beside Crossref or DataCite), read with the retraction
    # check: a correction is applied only when two sources agree.
    second_source: Optional[str] = None
    _second: dict = PrivateAttr(default_factory=dict)
    # For an identifier that does not resolve: the record a Crossref title search found (also in lookup_notes).
    _title_match: Optional[dict] = PrivateAttr(default=None)
    # For an entry read from a BibTeX file: the file's name and the entry's key (`line` is then the file's line).
    _bib_file: Optional[str] = PrivateAttr(default=None)
    _bib_key: Optional[str] = PrivateAttr(default=None)
    _datacite_kind: Optional[str] = PrivateAttr(default=None)  # resourceTypeGeneral, when DataCite gave the record
    # When the entry cites the record's first N authors and leaves out only the rest: (N, "et al." written or not).
    _shortened: Optional[tuple[int, bool]] = PrivateAttr(default=None)
    # The entry lists only some of the record's authors ("et al.", or fewer names): only the names it gives are
    # compared, and the record's full list is never a correction to apply. `_only_cut`: that is the one difference.
    _cut: bool = PrivateAttr(default=False)
    _only_cut: bool = PrivateAttr(default=False)
    # For an entry of a reference list in the manuscript: the section its list sits in ("References").
    _list: Optional[str] = PrivateAttr(default=None)
    # A BibTeX entry's own journal, year, volume and pages, compared field by field with the record's.
    _cited: dict[str, str] = PrivateAttr(default_factory=dict)
    # The record's print and online years beside `resolved_year` (Crossref's earliest), any of which may be cited,
    # and its article number when it also gives pages.
    _record_years: list[str] = PrivateAttr(default_factory=list)
    _article_number: Optional[str] = PrivateAttr(default=None)
    # A preprint's titles by version (bioRxiv, medRxiv): an entry may cite an earlier version's title.
    _version_titles: list[tuple[str, str]] = PrivateAttr(default_factory=list)


class InlineId(BaseModel):
    """An identifier written in the text (doi:, a doi.org or arXiv link, PMID, arXiv:, a bare URL), outside the
    reference list: resolved online, its title shown for a person to read; no match is attempted."""
    line: int
    kind: str  # doi | pmid | arxiv | url
    id: str
    section: str = ""  # the heading the line falls under
    state: str = "not_checked"  # ok | dead | blocked | unknown | not_checked
    title: Optional[str] = None
    detail: str = ""


class ProseWork(BaseModel):
    """A work the text names by its authors and year, or authors and an identifier ("Smith et al. (2024)", "(Lee and
    Park, 2021)"), read only when the paper has no reference list: a candidate entry for the authors to complete."""
    line: int
    authors: str
    year: Optional[str] = None
    id: Optional[str] = None  # an arXiv id or DOI written beside the names
    sentence: str = ""


class ReferenceReport(BaseModel):
    path: str
    online: bool
    findings: list[Finding]
    references: list[Reference]
    inline_ids: list[InlineId] = []
    prose_works: list[ProseWork] = []  # works named in the text when there is no reference list
    unanswered: list[str] = []  # the online lookups that got no answer, to ask again with --retry-unanswered
    service_times: list[dict[str, Any]] = []  # per service: requests, seconds, the longest one


class Report(BaseModel):
    path: str
    words: int
    abstract_words: Optional[int] = None
    findings: list[Finding]
    references: list[Reference]
    vocabulary_per_1000_words: dict[str, float]
    top_vocabulary: list[tuple[str, int]]
    ing_tails: int = 0
    final: bool = False  # the authors are about to submit: final-stage findings count in the verdict
    inline_ids: list[InlineId] = []
    prose_works: list[ProseWork] = []
    unanswered: list[str] = []  # the online lookups that got no answer, to ask again with --retry-unanswered
    service_times: list[dict[str, Any]] = []  # per service: requests, seconds, the longest one


# --------------------------------------------------------------------------------------------------
# Patterns. Each list names its source in references/screening-signals.md; keep them in sync.
# --------------------------------------------------------------------------------------------------

# Text an LLM chat interface emits that ended up in published papers (Retraction Watch and
# Problematic Paper Screener collections). One hit is a desk reject.
CHATBOT_LEFTOVERS = [
    r"as an ai language model",
    r"as a large language model",
    r"i am an ai",
    r"i (?:cannot|can't|am unable to) (?:browse|access|provide)",
    r"as of my (?:last )?knowledge (?:update|cutoff)",
    r"regenerate response",
    r"certainly[,!] here (?:is|are)",
    r"here is (?:a|the) (?:revised|rewritten|possible|draft|summary)",
    r"i hope this helps",
    r"let me know if you (?:need|would like|want)",
    r"feel free to (?:adjust|modify|ask)",
    # "[Insert Figure 2 here]" and "[Author name]" are a draft's own fill-ins, not chat residue: the placeholder
    # check reports them, for the last step before submission.
    r"in this (?:hypothetical|fictional) (?:scenario|example)",
    # The residue arXiv's CS moderators cite as grounds for a one-year ban (May 2026).
    r"would you like me to",
    r"here is a \d+[- ]word",
    r"(?:data|numbers|values) (?:in this table )?(?:is|are) illustrative",
    r"fill (?:it|this|them) in with the (?:real|actual)",
    r"replace (?:with|these with) (?:the )?(?:real|actual) (?:data|numbers|values)",
]

PLACEHOLDERS = [
    r"\bTODO\b",
    r"\bTBD\b",
    r"\bFIXME\b",
    r"\bXXX\b",
    r"<<\s*REPLACE\s*>>",
    r"\bAUTHOR TODO\b",
    r"\(\?\?\)|\?\?",
    r"\bto be (?:finalized|added|confirmed|completed)\b",
    r"\bFigure\s+X\b|\bTable\s+X\b",
    r"lorem ipsum",
]
# A placeholder for a missing citation marks a claim without its source: work for now, not for the final pass.
CITATION_PLACEHOLDERS = [r"\[citation needed\]", r"\[ref(?:erence)?s?\??\]"]

# An author-facing fill-in in square brackets: "[URL of the output VCF]", "[reference number]", "[date]",
# "[reason, and whether ...]", "[Calibration genome: whose genome it is ...]", "[   ]". The bracket is not one
# when a word, backslash command, brace, "]", "!" or "^" comes right before it (an index, a LaTeX optional
# argument, a link's second half, an image), or "(", "[", "{" or ":" right after it (a link or its definition).
BRACKET = re.compile(r"(?<![\w\\\]}!^])\[([^\[\]\n]{0,200})\](?![(\[{:])")
# The fill-in's first or last word says what is to be filled. A bracket with a digit in it is a citation, a grant
# number or a reference-format note ("[version 2; peer review: 2 approved]", "[cited 2024 Oct 10]"), and a tag
# such as "[dataset]", "[software]" or "[Internet]" names no such word, so neither is one.
FILL_IN_WORD = (r"(?:url|link|doi|pmid|accession|number|date|year|name|names|initials|reason|details|insert|add|"
                r"fill|placeholder|tbc|tba|todo|tbd|author|authors|affiliation|e-?mail|address|grant|value|values|"
                r"citation|page|pages|here)")
FILL_IN = re.compile(rf"^{FILL_IN_WORD}\b|\b{FILL_IN_WORD}$", re.IGNORECASE)
FILL_IN_ORDER = re.compile(r"^(?:insert|add|fill in|placeholder|todo|tbd|tbc|tba)\b", re.IGNORECASE)  # "[Insert Fig 2]"
COLON_INSTRUCTION = re.compile(r"^[A-Z][\w'’ -]{1,40}:\s+\S")  # "[Calibration genome: whose genome it is ...]"
TASK_BOX = re.compile(r"^\s*(?:[-*+]|\d{1,3}[.)])\s+\[[ xX]?\]")
TABLE_LINE = re.compile(r"^\s*\|.*\|\s*$")
FENCE = re.compile(r"^\s{0,3}(?:`{3,}|~{3,})")


def _bracket_fill_ins(line: str) -> list[tuple[int, int]]:
    """Spans of the square-bracket fill-ins on one line (see BRACKET and FILL_IN)."""
    code = [m.span() for m in re.finditer(r"`[^`]*`", line)]
    out = []
    for m in BRACKET.finditer(line):
        body = m.group(1)
        if any(a <= m.start() < b for a, b in code) or re.search(r"\\[A-Za-z]+\*?\s*$", line[:m.start()]):
            continue
        if not body.strip():
            if not body or TASK_BOX.match(line) and line.index("[") == m.start() or TABLE_LINE.match(line):
                continue
            out.append(m.span())
            continue
        text = body.strip()
        if FILL_IN_ORDER.match(text) or any(re.search(p, text) for p in PLACEHOLDERS):
            out.append(m.span())
            continue
        if re.search(r"\d", text) or text[0] in "^@-" or re.fullmatch(r"(?:\.\s*){3}|…|sic", text, re.IGNORECASE):
            continue
        if FILL_IN.search(text) or COLON_INSTRUCTION.match(text):
            out.append(m.span())
    return out


def _placeholder_findings(lines: list[str], why: str) -> list[Finding]:
    """One finding per line naming every placeholder on it, in the order they stand: the PLACEHOLDERS words and the
    bracketed fill-ins. A match inside another ("TODO" in "AUTHOR TODO", "to be added" inside a bracket) is named
    once."""
    compiled = [re.compile(p) for p in PLACEHOLDERS]
    out: list[Finding] = []
    in_fence = False
    for i, line in enumerate(lines, start=1):
        spans = [m.span() for rx in compiled for m in rx.finditer(line)]
        if FENCE.match(line):
            in_fence = not in_fence
        elif not in_fence:
            spans += _bracket_fill_ins(line)
        spans = sorted({s for s in spans if not any(o != s and o[0] <= s[0] and s[1] <= o[1] for o in spans)})
        if not spans:
            continue
        names = [line[a:b].strip() for a, b in spans]
        shown = [n if len(n) <= 90 else n[:85].rstrip() + "…]" for n in names]
        quoted = _names_listed([f"'{n}'" for n in shown], most=10)
        message = (f"The placeholder {quoted} is still in the text." if len(spans) == 1 else
                   f"The placeholders {quoted} are still in the text.")
        a, b = spans[0]
        out.append(_with_quote(Finding(check="placeholder", severity=Severity.major, line=i,
                                       excerpt=_excerpt(line, a, b), message=message,
                                       suggestion="Resolve or remove placeholders before the files are uploaded.",
                                       why=why), line, a, b))
    return out

# Overused vocabulary, by source. Corpus studies cannot identify an individual paper (Kobak; Liang), and
# word lists also catch non-native writers and permitted language polishing, so this is a density report,
# never a verdict. See references/screening-signals.md §2.
KOBAK_CSV = Path(__file__).resolve().parent.parent / "references" / "kobak_2024_style_words.csv"
KOBAK_MIN_RATIO = 2.0  # the 182 style words whose 2024 frequency was at least twice the counterfactual


def _kobak_words() -> set[str]:
    with KOBAK_CSV.open(encoding="utf-8") as fh:
        return {row["word"] for row in csv.DictReader(fh) if float(row["r"]) >= KOBAK_MIN_RATIO}


# Juzek & Ward, COLING 2025, Table 3 (the 21 focal words).
JUZEK_WARD = {
    "advancements", "aligns", "boasts", "comprehending", "delve", "delves", "delved", "delving", "emphasizing",
    "garnered", "groundbreaking", "intricate", "intricacies", "realm", "showcases", "showcasing", "surpasses",
    "surpassing", "underscore", "underscores", "underscoring",
}
# Wikipedia "Signs of AI writing", words-to-watch box (rev. 1380310647, 2026-10-15). Community-curated.
WIKIPEDIA_AIVOCAB = {
    "bolstered", "crucial", "delve", "emphasizing", "enduring", "enhance", "fostering", "garner", "highlight",
    "interplay", "intricate", "intricacies", "landscape", "meticulous", "meticulously", "pivotal", "robust",
    "showcase", "tapestry", "testament", "underscore", "valuable", "vibrant",
}
VOCAB_SOURCES: dict[str, set[str]] = {}  # filled in scan(); the CSV is read once

# Phrase families from Wikipedia's "Signs of AI writing" (rev. 1380310647).
STOCK_PHRASES = [
    r"it is (?:important|worth|crucial|critical) to (?:note|remember|consider)(?: that)?",
    r"\b(?:serves|stands|functions) as (?:a|an|the)\b",
    r"\bis a (?:testament|reminder) to\b",
    r"\bsetting the stage for\b", r"\bfocal point\b", r"\bindelible mark\b", r"\bdeeply rooted\b",
    r"\breflects broader\b", r"\bvaluable insights\b", r"\bdespite these challenges\b",
    r"\bit(?:'s| is) not just\b", r"^(?:additionally|furthermore|moreover),",
    r"plays? a (?:crucial|pivotal|vital|key|significant) role",
    r"in today's (?:rapidly )?(?:evolving|changing)",
    r"in the (?:ever-)?(?:evolving|changing) (?:landscape|field|world)",
    r"a (?:testament|stark reminder) to",
    r"pave[sd]? the way",
    r"shed(?:s|ding)? (?:new )?light on",
    r"not only [^.]{3,80} but also",
    r"in conclusion,",
    r"in summary,",
    r"overall, (?:this|our|these)",
    r"opens? (?:up )?new avenues",
    r"holds? (?:great|immense|significant) (?:promise|potential)",
]
# Sentence-final present-participle tails (", highlighting the importance of ..."): instruction-tuned models
# use present participial clauses 2.6-5.3x the human rate (Reinhart et al., PNAS 2025). Counted, not listed.
ING_TAIL_RE = re.compile(r",\s+(?:highlighting|underscoring|emphasizing|emphasising|showcasing|ensuring|"
                         r"contributing|fostering|reflecting|demonstrating|paving|offering|providing)\b[^.]{5,}\.")

# Tortured phrases: Cabanac, Labbé & Magazinov, arXiv:2107.06751, Table 1 (seed list). One hit is a red flag.
TORTURED_PHRASES = [
    r"profound neural organi[sz]ation", r"(?:fake|counterfeit) neural organi[sz]ation", r"versatile organi[sz]ation",
    r"organi[sz]ation (?:ambush|assault)", r"(?:enormous|huge|immense|colossal) information",
    r"information (?:stockroom|distribution center)", r"(?:counterfeit|human-made) consciousness",
    r"elite figuring", r"haze figuring", r"designs preparing unit", r"focal preparing unit", r"work process motor",
    r"facial acknowledgement", r"discourse acknowledgement", r"mean square (?:mistake|blunder)",
    r"mean (?:outright|supreme) (?:mistake|blunder)", r"(?:motion|flag|indicator|sign|signal) to (?:clamor|commotion)",
    r"(?:arbitrary|irregular) (?:backwoods|timberland|lush territory)", r"(?:arbitrary|irregular) esteem",
    r"(?:subterranean insect|underground creepy crawly) (?:state|province|area|region|settlement)",
    r"leftover vitality", r"(?:credulous|innocent|gullible) bayes", r"individual computeri[sz]ed collaborator",
]

# Markup that chat interfaces leave in copied text (Wikipedia "Signs of AI writing", §markup artifacts).
MARKUP_ARTIFACTS = [
    r"contentReference", r"oaicite", r"oai_citation", r"turn\d+search\d+", r"attributableIndex", r"\[cite: ?\d+\]",
    r"\[span_\d+\]", r"grok_card", r"grok_render", r"attached_file", r"ppl-ai-file-upload", r"utm_source=chatgpt",
    r"【", r":::writing",
]
# First person singular in the body of a paper (Academ-AI's search dictionary). Info only: a sole author may.
FIRST_PERSON_SINGULAR = [r"\bI (?:recommend|apologi[sz]e|hope|would suggest|cannot|can't|don't have)\b"]

# Claims an editor reads as hype unless the evidence is prospective and independent.
OVERCLAIM = [
    r"\bnovel\b", r"(?<![-\w])first(?:-ever)?\b(?= (?:to|tool|platform|system|method|study|time))",
    r"\bunprecedented\b", r"\bgroundbreaking\b", r"\brevolution(?:ary|ize|ise)s?\b",
    r"\bparadigm(?:[- ]shift)?\b", r"\bsuperhuman\b", r"\bfully autonomous\b", r"\bautonomous(?:ly)?\b",
    r"\bPhD-level\b", r"\bhuman-level\b", r"\bstate[- ]of[- ]the[- ]art\b", r"\bbreakthrough\b",
    # "discovery" alone is also a software term (service or module discovery); flag only claims of it.
    r"\b(?:new|novel|scientific|biological|ai[- ]driven|autonomous) discover(?:y|ies)\b",
    r"\b(?:we|agent|system|model|pipeline|it) (?:discovered|discovers)\b", r"\bproves?\b", r"\bguarantees?\b", r"\bclinical[- ]grade\b",
    r"\bdiagnos(?:e|is|tic)\b",
]

OVERCLAIM_DENIED = re.compile(
    r"\b(?:not|never|no|nor|neither|cannot|without)\s+(?:(?:a|an|the|any|to|be|is|are|meant|intended|offer|provide|"
    r"make|give|replace|serve as|constitute|claim)\s+){0,4}$|n['’]t\s+(?:(?:a|an|the|any|be|offer|provide|make|give)\s+)"
    r"{0,3}$", re.IGNORECASE)


def _overclaim_asserted(line: str, m: re.Match[str]) -> bool:
    """'not a guarantee', 'does not provide a diagnosis': a denied word claims nothing. A capitalised word inside a
    sentence ('the Superhuman module') is a name."""
    clause = re.split(r"[.;:!?]\s", line[:m.start()])[-1]
    if OVERCLAIM_DENIED.search(clause[-60:]):
        return False
    word = m.group(0).strip()
    starts_sentence = not clause.strip() or re.search(r"(?:^|[*#>\-]\s*)$", clause.strip()) is not None
    return not (word[:1].isupper() and not word.isupper() and not starts_sentence)


# Declarations publishers require. Each entry: label, heading/phrase patterns, severity if absent.
# A disclosure is a statement about the authors' own use, not any sentence that says "LLM".
AI_DISCLOSURE = [
    r"(?m)^#{1,6}.*\b(?:ai|artificial intelligence|llms?|language models?)\b.*\b(?:use|usage|disclosure|statement|declaration)\b",
    r"(?m)^#{1,6}.*\b(?:use|usage|disclosure|declaration) of (?:generative )?(?:ai|artificial intelligence|llms?)\b",
    # The same label run in, in bold, at a paragraph's start: "**Use of AI tools.** Claude Code was ..."
    r"(?m)^\s*\*\*[^*\n]*\b(?:(?:ai|artificial intelligence|llms?|language models?)\b[^*\n]*\b(?:use|usage|disclosure|"
    r"statement|declaration)|(?:use|usage|disclosure|declaration) of (?:generative )?(?:ai|artificial intelligence|"
    r"llms?|language models?))\b[^*\n]*\*\*",
    r"declaration of generative ai",
    r"ai[- ]assisted technolog",
    r"ai[- ]use statement",
    r"(?:we|the authors) used [^.]{0,80}\b(?:claude|chatgpt|gpt-?\d|gemini|copilot|llama|deepseek|qwen|mistral)\b",
]
DECLARATIONS = [
    # "Data and code availability", "Data, code and materials availability" are data statements too.
    ("Data availability", [r"data availability", r"availability of data",
                           r"\bdata(?:,? (?:and |& )?(?:code|software|materials?|protocols?))+ availability"],
     Severity.major),
    ("Code or software availability", [r"code availability", r"software availability", r"code and data availability",
                                      r"availability and implementation", r"availability and requirements"],
     Severity.major),
    ("Competing interests", [r"competing interests?", r"conflicts? of interest", r"declaration of interests?"],
     Severity.major),
    ("Funding", [r"\bfunding\b"], Severity.major),
    ("Author contributions", [r"author contributions?", r"contribution statements?", r"credit authorship",
                              r"(?m)^#+\s*\**contributions?\**\s*$"],
     Severity.major),
]

# Context to inspect: mentions alone do not establish author use or a disclosure obligation.
AI_TOOL_MENTIONS = [
    r"\bclaude\b", r"\bgpt-?\d", r"\bchatgpt\b", r"\bgemini\b", r"\bllama\b", r"\bmistral\b",
    r"\bcopilot\b", r"\bcursor\b", r"\bdeepseek\b", r"\bqwen\b", r"\bopus\b", r"\bsonnet\b",
    r"\blarge language models?\b", r"\bllms?\b", r"\bai agents?\b", r"\bagentic\b", r"\bai assistants?\b",
    r"\bchatbots?\b", r"\bgenerative ai\b", r"\bai[- ]generated\b", r"\bai[- ]assisted\b",
]
# Revision marks (`<!-- @rev ID rounds=N by=name:date,... -->`, or `% @rev ...` in LaTeX; the format of
# manuscript-revision-marks) and the agent names they may carry, shared with that skill.
LEDGER_BY = re.compile(r"(?:<!--|%)[ \t]*@rev\b[^\n>]*?\bby=([^\s>]+)")
AGENT_NAMES = Path(__file__).resolve().parents[2] / "manuscript-revision-marks" / "references" / "agent-names.toml"


# The names the scan recognised before the shared list existed, for an install without manuscript-revision-marks.
FALLBACK_AGENT_PATTERNS = ["claude", "claude-*", "gpt", "gpt-*", "chatgpt", "gemini", "gemini-*", "copilot", "ai", "llm"]


def _agent_patterns() -> list[str]:
    if not AGENT_NAMES.is_file():
        return FALLBACK_AGENT_PATTERNS
    data = tomllib.loads(AGENT_NAMES.read_text(encoding="utf-8"))
    return [n.lower() for n in data["names"] + data["patterns"]]


REV_MARKS_CONFIG = "rev-marks.toml"


def project_people(start: Optional[Path]) -> tuple[frozenset[str], tuple[str, ...]]:
    """The project's `humans` and `agents` from rev-marks.toml in the manuscript's folder or above it, up to the git
    root, as manuscript-revision-marks reads them. A name in `humans` is a person even when it matches the shared
    agent list (a co-author called Claude or Nova). A file that does not read gives no names."""
    if start is None:
        return frozenset(), ()
    here = start.resolve()
    for folder in (here, *here.parents) if here.is_dir() else here.parents:
        candidate = folder / REV_MARKS_CONFIG
        if candidate.is_file():
            try:
                data = tomllib.loads(candidate.read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError, tomllib.TOMLDecodeError):
                return frozenset(), ()

            def names(key: str) -> list[str]:
                value = data.get(key, [])
                return [v.strip().lower() for v in value if isinstance(v, str) and v.strip()] \
                    if isinstance(value, list) else []
            return frozenset(names("humans")), tuple(names("agents"))
        if (folder / ".git").exists():
            break
    return frozenset(), ()


def ledger_ai(raw: str, path: Optional[Path] = None) -> list[str]:
    """For each revision mark that names a known AI model or agent in `by=`, the first such name. With the
    manuscript's path, the project's rev-marks.toml decides first: its `humans` are people, its `agents` agents."""
    humans, agents = project_people(path)
    patterns = _agent_patterns() + list(agents)
    out = []
    for m in LEDGER_BY.finditer(raw):
        names = [item.partition(":")[0].lower() for item in m.group(1).split(",")]
        ai = next((n for n in names if n not in humans and any(fnmatch.fnmatchcase(n, p) for p in patterns)), None)
        if ai is not None:
            out.append(ai)
    return out


MODEL_VERSION = re.compile(
    r"(?:claude[- ](?:opus|sonnet|haiku|fable)?[- ]?\d|gpt-?\d(?:\.\d)?(?:-\w+)?|gemini[- ]\d(?:\.\d)?|"
    r"llama[- ]?\d|qwen\d?|deepseek-\w+|claude-[a-z]+-\d)",
    re.IGNORECASE,
)

# A DOI may hold a balanced pair of brackets (10.1016/s0031-8914(34)80259-5, Physica 1934): cut at "(",
# a correct DOI reads as unresolvable. A bracket that closes one opened before the DOI still ends it.
DOI_BODY = r"[^\s\"<>()\],;]+(?:\([^\s()\"<>]*\)[^\s\"<>()\],;]*)*"
# An older DOI may open with a bracket, and Wiley's SICI form holds angle brackets and ends in a check character:
# 10.1002/(SICI)1097-0258(19960229)15:4<361::AID-SIM168>3.0.CO;2-4.
SICI_DOI = r"\(SICI\)[^\s\"]+?3\.0\.[A-Z]{2};2-[\w#]"
DOI_RE = re.compile(rf"\b(10\.\d{{4,9}}/(?:{SICI_DOI}|(?:\([^\s()\"<>]*\))?{DOI_BODY}))", re.IGNORECASE)
PMID_RE = re.compile(r"\bPMID:?\s*(\d{1,9})\b", re.IGNORECASE)
# New-style ids (2101.00001), and old-style ones (hep-th/9901001, math.GT/0309136) after "arXiv:".
ARXIV_RE = re.compile(r"\barXiv\W{0,3}(\d{4}\.\d{4,5})(?:v\d+)?\b|arxiv\.org/abs/(\d{4}\.\d{4,5})|"
                      r"\barXiv:\s*([a-z-]+(?:\.[A-Z]{2})?/\d{7})(?:v\d+)?\b", re.IGNORECASE)


def _arxiv_id(m: Optional[re.Match[str]]) -> Optional[str]:
    return next((g for g in m.groups() if g), None) if m else None
_CAP = r"[A-ZÀ-ÖØ-Þ][^\W\d_]*(?:['’\-][^\W\d_]+)*"  # a capitalised name word, any script with Latin capitals
_PARTICLES = r"(?:(?:van|von|de|der|den|del|della|di|da|du|la|le|ter|ten)\s+)*"
# Author-year citations in a parenthesis: "(Lambert et al., 2021)", "(Illumina, 2023; Ultima Genomics, 2025)".
AUTHOR_YEAR_RE = re.compile(rf"({_PARTICLES}{_CAP}(?:\s+{_CAP}){{0,5}}(?:\s+(?:et\s+al\.?|and|&)\s*(?:{_CAP})?)?),?\s+"
                            rf"((?:19|20)\d{{2}})(?!\d)[a-z]?")
CITE_LEAD = re.compile(r"^(?:e\.g\.|i\.e\.|see(?:\s+also)?|but\s+see|cf\.|for\s+example|for\s+a\s+review,?\s+see|"
                       r"reviewed\s+in|as\s+in|also|and)\s*,?\s*", re.IGNORECASE)
YEAR_TAIL = re.compile(r"(?:\s*,\s*(?:(?:19|20)\d{2}[a-z]?|[a-z])\b)*\s*,?\s*")
NOT_AUTHORS = {"january", "february", "march", "april", "may", "june", "july", "august", "september", "october",
               "november", "december", "jan", "feb", "mar", "apr", "jun", "jul", "aug", "sep", "sept", "oct", "nov",
               "dec", "spring", "summer", "autumn", "fall", "winter"}
PAREN_GROUP_RE = re.compile(r"\(([^()]*?(?:19|20)\d{2}[a-z]?[^()]*)\)")
# A number linked to a figure, table or section of the paper ("[Figures S1](#figs1)-[9](#figs9)") is no citation.
NUMERIC_CITE_RE = re.compile(r"\[(\d+(?:\s*[-–,]\s*\d+)*)\]"
                             r"(?!\(#(?:fig|tab|tbl|sec|eq|supp|vid|box|app|mov|scheme|s\d))", re.IGNORECASE)


# A bracketed list of numbers is a citation unless it reads as values: a number repeated or a 0 (no reference is
# numbered 0), a list after ":", "=" or "×", an interval ("the range [1, 10]"), or a bracket inside another that is
# no list of citations. Brackets inside brackets are citations when the outer one holds only bracketed numbers with
# none repeated ("[[6], [7]]", "[[8]]": a link-style citation); "[[7], [1], [1]]" is a crop size. guard.py and scan.py
# read it alike (tests/test_benchmark_runs.py checks they agree).
LINK_CITES = re.compile(r"\[\s*\[\d+(?:\s*[-–—,]\s*\d+)*\](?:\s*,\s*\[\d+(?:\s*[-–—,]\s*\d+)*\])*\s*\]")


def numeric_value_list(text: str, m: re.Match) -> bool:
    """Whether the bracketed numbers at `m` (a CITE_NUMERIC match) are values, not citations."""
    outer = next((o for o in LINK_CITES.finditer(text) if o.start() <= m.start() and m.end() <= o.end()), None)
    numbers = re.findall(r"\d+", (outer or m).group(0))
    if len(numbers) != len(set(numbers)) or any(int(n) == 0 for n in numbers):
        return True
    start, end = (outer or m).span()
    before = text[:start]
    if outer is None and before.count("[") > before.count("]"):
        return True
    after = text[end:end + 12].lower()
    return (before.rstrip().endswith((":", "=", "×"))
            or bool(re.search(r"\b(?:range|interval|between|within)\s*$", before.lower()))
            or after.lstrip().startswith(("range", "interval")))


def _value_list(line: str, m: re.Match) -> bool:
    """A bracketed list of values, not citations: "[128, 128, 128]" (a number repeated), "[[7], [1], [1]]", "size:
    [64, 64]" or "= [3, 4, 12]", "[0, 1]" and an interval; "[[6], [7]]" is a link-style citation (numeric_value_list)."""
    return numeric_value_list(line, m)
# Superscript numbers as citations, as guard.py reads them: "ageing<sup>2,3</sup>", "ageing.^4^"; never an exponent
# ("R<sup>2</sup>", "cm^2^", "10<sup>-9</sup>"), which follows a short symbol or a digit.
SUP_CITE_RE = re.compile(r"(?:(?<=[^\W\d_]{3})|(?<=[.,;:)\]\s]))(?:<sup>\s*(\d+(?:\s*[-–—,]\s*\d+)*)\s*</sup>"
                         r"|\^(\d+(?:[-–—,]\d+)*)\^)(?-i:(?![A-Z][a-z]?\d*\b))", re.IGNORECASE)  # never an isotope: ^13^C4
# A DOI link written "https://doi.org:10.1038/..." (a colon for the slash), which opens nothing.
DOI_COLON_LINK = re.compile(rf"https?://(?:dx\.|www\.)?doi\.org:(10\.\d{{4,9}}/{DOI_BODY})", re.IGNORECASE)
REF_HEADING = re.compile(r"^#{1,6}\s*\**\s*(?:\d+\.?\s*)?(references|bibliography|literature cited|works cited)\b"
                         # a bold label alone on its line, as a Word export writes the heading: "**References**"
                         r"|^\*\*\s*(references|bibliography|literature cited|works cited)\s*:?\s*\*\*\s*:?$",
                         re.IGNORECASE)
LATEX_REF_HEADING = re.compile(r"\\(?:section|chapter)\*?\{(references|bibliography)\}|\\begin\{thebibliography\}",
                               re.IGNORECASE)
HEADING = re.compile(r"^#{1,6}\s|^\\(?:sub)*section\*?\{")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
ABSTRACT_HEADING = re.compile(r"^#{1,6}\s*\**\s*abstract|\\begin\{abstract\}", re.IGNORECASE)
NUMBER_RE = re.compile(r"(?<![\w.])(\d+(?:[.,]\d+)?)\s*(%|-fold|×|x\b|fold\b|s\b|min\b|h\b|GB\b|MB\b)")


def _strip_comments(text: str) -> str:
    """Drop HTML comments (ledger markers, author notes) but keep line numbers stable."""
    return HTML_COMMENT.sub(lambda m: "\n" * m.group(0).count("\n"), text)


def _lines(text: str) -> list[str]:
    return text.splitlines()


def _excerpt(line: str, start: int, end: int, width: int = 60) -> str:
    lo, hi = max(0, start - width), min(len(line), end + width)
    return ("…" if lo else "") + line[lo:hi].strip() + ("…" if hi < len(line) else "")


QUOTE_WIDTH = 160


def _quote(text: str, start: int = 0, end: int = 0, width: int = QUOTE_WIDTH) -> tuple[str, Optional[tuple[int, int]]]:
    """The text as written, cut to about `width` characters around [start, end) at word boundaries and marked
    [...] where shortened, with the span's place in the result (None when no span was given)."""
    text = re.sub(r"[\r\n\t]", " ", text)  # same length, so the offsets still apply
    lead = len(text) - len(text.lstrip())
    body = text.strip()
    start, end = min(max(0, start - lead), len(body)), min(max(0, end - lead), len(body))
    end = max(end, start)
    if end - start > width:
        end = start + width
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


def _with_quote(finding: Finding, text: str, start: int = 0, end: int = 0) -> Finding:
    finding.quote, finding.quote_span = _quote(text, start, end)
    return finding


def _ref_finding(ref: "Reference", finding: Finding) -> Finding:
    """A finding about one bibliography entry: the entry quoted as written, placed in its BibTeX file and key when it
    came from one, else in the section that holds its reference list."""
    finding.section = finding.section or (f"{ref._bib_file}, entry {ref._bib_key}" if ref._bib_file
                                          else ref._list or "References")
    finding.line = finding.line or ref.line
    finding._entry = True
    return _with_quote(finding, ref.text)


def _scan_patterns(lines: list[str], patterns: list[str], check: str, severity: Severity, message: str,
                   suggestion: str, flags: int = re.IGNORECASE, stop_line: Optional[int] = None, why: str = "",
                   stage: str = "", keep: Optional[Callable[[str, re.Match[str]], bool]] = None) -> list[Finding]:
    compiled = [re.compile(p, flags) for p in patterns]
    out: list[Finding] = []
    for i, line in enumerate(lines, start=1):
        if stop_line is not None and i >= stop_line:
            break
        for rx in compiled:
            for m in rx.finditer(line):
                if keep is not None and not keep(line, m):
                    continue
                out.append(_with_quote(Finding(check=check, severity=severity, line=i,
                                               excerpt=_excerpt(line, m.start(), m.end()),
                                               message=message.format(match=m.group(0).strip()),
                                               suggestion=suggestion, why=why, stage=stage), line, m.start(), m.end()))
    return out


# --- where a finding sits, and when the authors can act on it ---------------------------------------------------

MD_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
TEX_SECTION = re.compile(r"^\s*\\(chapter|section|subsection|subsubsection)\*?\s*(?:\[[^\]]*\])?\s*"
                         r"\{((?:[^{}]|\{[^{}]*\})*)\}")
TEX_LEVELS = {"chapter": 0, "section": 1, "subsection": 2, "subsubsection": 3}
BOLD_LABEL = re.compile(r"^\*\*([^*]{2,80}?)\*\*\s*:?\s*$")  # "**References for Table S7.**" on a line of its own
FRONT_MATTER = "Front matter"
WHOLE_MANUSCRIPT = "Whole manuscript"


def _heading_text(text: str) -> str:
    text = re.sub(r"\\label\{[^}]*\}", "", text)
    text = re.sub(r"\\[A-Za-z]+\*?", "", text)  # \textit{x} -> {x}
    text = " ".join(re.sub(r"[{}*_`]", "", text).split()).strip(" .:")
    return text if len(text) <= 80 else text[:77].rsplit(" ", 1)[0] + " [...]"


def section_index(lines: list[str]) -> list[str]:
    """The section each line falls under (item i for line i + 1): its heading, with the top-level heading in front
    when nested ("Results, Runtime"); "Abstract" inside a LaTeX abstract environment; "Front matter" before the
    first heading. A lone top-level Markdown heading above all the others is the paper's title, not a section, and a
    line that is only bold text ("**References for Table S7.**") counts as a heading below the current one."""
    heads: dict[int, tuple[int, str]] = {}
    markdown: set[int] = set()
    for i, line in enumerate(lines):
        stripped = line.strip()
        if m := MD_HEADING.match(stripped):
            heads[i] = (len(m.group(1)), _heading_text(m.group(2)))
            markdown.add(i)
        elif m := TEX_SECTION.match(line):
            heads[i] = (TEX_LEVELS[m.group(1)], _heading_text(m.group(2)))
        elif (m := BOLD_LABEL.match(stripped)) and len(m.group(1).split()) <= 8:
            heads[i] = (7, _heading_text(m.group(1)))
    levels = [level for level, _ in heads.values() if level < 7]
    first = min(heads) if heads else None
    title = first if (first in markdown and len(levels) > 1 and heads[first][0] == min(levels)
                      and levels.count(min(levels)) == 1) else None  # LaTeX keeps its title in \title
    out: list[str] = []
    stack: list[tuple[int, str]] = []
    in_abstract = False
    for i, line in enumerate(lines):
        if i in heads and i != title:
            level, text = heads[i]
            while stack and stack[-1][0] >= level:
                stack.pop()
            if text:
                stack.append((level, text))
        if re.search(r"\\begin\{abstract\}", line):
            in_abstract = True
        if re.search(r"\\begin\{thebibliography\}", line):
            stack = [(1, "References")]
        names = [text for _, text in stack]
        if len(names) > 2:
            names = [names[0], names[-1]]
        out.append("Abstract" if in_abstract else ", ".join(names) or FRONT_MATTER)
        if re.search(r"\\end\{abstract\}", line):
            in_abstract = False
    return out


# When the authors can act on each check's findings (references/author-priorities.md, "Order the work by when it
# can be done"). A finding whose stage depends on more than its check sets it where it is made.
CHECK_STAGE: dict[str, Stage] = {
    "numbers": Stage.now, "citations": Stage.now, "references": Stage.now, "validation": Stage.now,
    "citation-placeholders": Stage.now,
    "chatbot-leftover": Stage.writing, "stock-phrase": Stage.writing, "tortured-phrase": Stage.writing,
    "first-person": Stage.writing, "overclaim": Stage.writing, "style": Stage.writing, "vocabulary": Stage.writing,
    "abstract": Stage.writing,
    "venue": Stage.journal,
    "placeholder": Stage.final, "declarations": Stage.final, "ai-use": Stage.final, "availability": Stage.final,
}


def _place(findings: list[Finding], lines: list[str], sections: list[str]) -> None:
    """Give each finding the section its line falls under, a quote of that line when it has none, and its stage."""
    for f in findings:
        if f.section is None:
            f.section = sections[f.line - 1] if f.line and f.line <= len(sections) else WHOLE_MANUSCRIPT
        if not f.quote and f.line and f.line <= len(lines) and lines[f.line - 1].strip():
            _with_quote(f, lines[f.line - 1])
        f.stage = f.stage or CHECK_STAGE.get(f.check, Stage.now).value


def _reference_start(lines: list[str]) -> Optional[int]:
    for i, line in enumerate(lines, start=1):
        if REF_HEADING.search(line.strip()) or LATEX_REF_HEADING.search(line):
            return i
    return None


# A later list of references: "## Supplementary references", or a bold label such as "**References for Table S7.**".
FURTHER_REF_LABEL = re.compile(r"^(?:#{1,6}\s*\**|\*\*)\s*(?:\w+\s+){0,2}(?:references|bibliography)\b[^*\n]{0,60}"
                               r"(?:\*\*\s*:?|[^*\n]*)$", re.IGNORECASE)
# Where a new author-year reference starts: "Mordaunt, D. A., et al. (2024)" or "Ultima Genomics (2025). Title".
REF_START = (rf"{_PARTICLES}{_CAP},\s+(?:[A-ZÀ-ÖØ-Þ]\.\s?-?)+(?=[^()]{{0,300}}?\((?:19|20)\d{{2}}[a-z]?\))"
             rf"|(?:{_CAP}\s+){{0,6}}{_CAP}\s+\((?:19|20)\d{{2}}[a-z]?\)\.\s+(?=[A-Z*\"“‘'])")
REF_BOUNDARY = re.compile(rf"(?<=\.)\s+(?={REF_START})")
REF_LEAD_IN = re.compile(rf"(?P<lead>[^:]{{3,160}}?):\s+(?={REF_START})")


# A paragraph that opens with a bold run-in heading and no year in it: "**S8. Software repositories.**". A
# reference whose authors are set in bold carries its year inside or right after them, so it never matches.
RUN_IN_HEADING = re.compile(r"^\*\*(?![^*]*\b(?:19|20)\d{2}\b)[^*]{2,200}\*\*(?!\s*\(?(?:19|20)\d{2})")


def _table_entries(lines: list[str], first: int) -> list[tuple[int, str]]:
    """A reference list written as a Markdown table: each body row is one entry, its cells joined in their order
    (authors, year, title, venue, identifier, whatever the columns are), a bare row number left out."""
    rows: list[tuple[int, list[str]]] = []
    for i in range(first, len(lines)):
        line = lines[i].strip()
        if not line.startswith("|"):
            break
        cells = [c.strip() for c in re.split(r"(?<!\\)\|", line.strip("|"))]
        if all(re.fullmatch(r":?-{3,}:?", c) for c in cells if c):
            continue  # the rule under the header
        rows.append((i + 1, cells))
    body = rows[1:] if len(rows) > 1 else rows
    out = []
    for line_no, cells in body:
        kept = [c for k, c in enumerate(cells) if c and not (k == 0 and re.fullmatch(r"\[?\d{1,3}\]?\.?", c))]
        text = ". ".join(c.rstrip(".") for c in kept)
        if len(text) >= 25:
            out.append((line_no, text))
    return out


# A horizontal rule ends a reference list, and what a reference has that a working note seldom does: a year, an
# identifier or a link, "et al.".
RULE_LINE = re.compile(r"^(?:-\s*){3,}$|^(?:\*\s*){3,}$|^(?:_\s*){3,}$")
# A year as a reference writes it ("(2019)", ", 2019.", "Nature. 2019;12"), not as a note mentions it ("Jones 2021").
LOOKS_LIKE_ENTRY = re.compile(r"\((?:1[89]|20)\d{2}[a-z]?\)|[,.]\s*(?:1[89]|20)\d{2}[a-z]?\s*[.;,:)]|"
                              r"\b10\.\d{4,9}/|https?://|\barXiv\b|\bet al\b|\bdoi\b|\bPMID\b", re.IGNORECASE)


def _list_entries(lines: list[str], start: int, further: bool) -> list[tuple[int, str]]:
    """Each non-empty line after a list's label, up to the next heading, is one entry. A list also ends at a table
    or a paragraph opening with a bold run-in heading ("**S8. Software repositories.**"), as a supplement's
    sections often do, and a further list at any bold label; a lead-in ending in a colon ("Software without a
    paper:") and a comment line (a revision mark) are not entries."""
    entries: list[tuple[int, str]] = []
    pending: list[tuple[int, str]] = []  # lines that do not look like a reference, held until the next one that does
    for i in range(start, len(lines)):
        line = lines[i].strip()
        if line.startswith("|") and not entries:
            return _table_entries(lines, i)  # the list itself is a table: one entry per row
        if (HEADING.match(line) or line.startswith("|") or RUN_IN_HEADING.match(line) or RULE_LINE.match(line)
                or (further and line.startswith("**"))):
            break
        if (len(line) < 25 or (line.startswith("*(") and line.endswith(")*")) or line.endswith(":")
                or (line.startswith("<!--") and line.endswith("-->"))):
            continue
        if entries and not LOOKS_LIKE_ENTRY.search(line):
            pending.append((i + 1, line))
            if len(pending) >= 2:  # two lines in a row that are no references: the list ended before them
                return entries
            continue
        entries += pending + [(i + 1, line)]
        pending = []
    return entries + pending if len(pending) < 2 else entries


def _reference_lists(lines: list[str], start: Optional[int]) -> list[tuple[int, int, str, list[tuple[int, str]]]]:
    """(label line, last line, label, entries) for the main reference list and any later list (a supplement's)."""
    if start is None:
        return []
    out = []
    begin, label, further = start, lines[start - 1].strip(), False
    while True:
        entries = _list_entries(lines, begin, further)
        end = entries[-1][0] if entries else begin
        out.append((begin, end, label, entries))
        nxt = next((i for i in range(end, len(lines)) if FURTHER_REF_LABEL.match(lines[i].strip())), None)
        if nxt is None:
            return out
        begin, label, further = nxt + 1, lines[nxt].strip(), True


def _numbered_parts(chunk: str) -> list[str]:
    """A paragraph that starts "[1]" or "1." split before "[2]", "[3]" ... or "2.", "3." ... in sequence."""
    numbered = re.match(r"\s*(\[(\d+)\]|(\d+)\.)\s", chunk)
    if not numbered:
        return [chunk]
    n, cut, parts = int(numbered.group(2) or numbered.group(3)), 0, []
    bracket = numbered.group(1).startswith("[")
    while True:
        n += 1
        marker = re.compile(rf"\s\[{n}\]\s" if bracket else rf"(?<=\.)\s+{n}\.\s+(?={_CAP},?\s+[A-Z])")
        nxt = marker.search(chunk, cut + 1)
        if not nxt:
            return parts + [chunk[cut:]]
        parts.append(chunk[cut:nxt.start()])
        cut = nxt.start()


def _split_after_dois(piece: str) -> list[str]:
    # "[https://doi.org/10.x](https://doi.org/10.x)" gives one DOI twice in a row; it is one reference
    dois: list[re.Match] = []
    for m in DOI_RE.finditer(piece):
        if not dois or m.group(1).rstrip(".").lower() != dois[-1].group(1).rstrip(".").lower():
            dois.append(m)
    if len(dois) < 2:
        return [piece]
    cuts = [0] + [m.end() for m in dois]
    return [piece[a:b] for a, b in zip(cuts, cuts[1:] + [len(piece)])]


def _split_entries(entries: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """One entry per reference: a line that holds several is split at line breaks (<br>), numbering ([2], 2.),
    author-year starts after a full stop and DOIs; a lead-in such as "Added in the revision:" is dropped."""
    out: list[tuple[int, str]] = []
    for line_no, text in entries:
        pieces: list[str] = []
        for chunk in re.split(r"<br\s*/?>", text, flags=re.IGNORECASE):
            for part in _numbered_parts(chunk):
                part = part.strip()
                lead = REF_LEAD_IN.match(part)
                if lead and not re.search(r"\((?:19|20)\d{2}", lead.group("lead")):
                    part = part[lead.end():]
                pieces += [p for piece in REF_BOUNDARY.split(part) for p in _split_after_dois(piece)]
        pieces = [p.strip(" .;") for p in pieces if len(p.strip(" .;")) >= 25]
        out += [(line_no, p) for p in pieces] or [(line_no, text)]
    return out


LATEX_BIB = re.compile(r"\\(?:bibliography|addbibresource)\{([^}]+)\}")
LATEX_CITE_KEYS = re.compile(r"\\(?:no)?cite[a-zA-Z]*\*?(?:\[[^\]]*\])*\{([^}]+)\}")
# LaTeX accents and letters as BibTeX writes them: {\"u}, \"{u}, {\c{s}}, \'{\i}, {\o}, \ss.
_ACCENTS = {'"': "\u0308", "'": "\u0301", "`": "\u0300", "^": "\u0302", "~": "\u0303", "=": "\u0304", ".": "\u0307",
            "u": "\u0306", "v": "\u030c", "H": "\u030b", "c": "\u0327", "k": "\u0328", "r": "\u030a", "d": "\u0323",
            "b": "\u0331"}
_LATEX_LETTERS = {"ss": "ß", "aa": "å", "AA": "Å", "ae": "æ", "AE": "Æ", "oe": "œ", "OE": "Œ", "o": "ø", "O": "Ø",
                  "l": "ł", "L": "Ł", "i": "i", "j": "j"}
LATEX_ACCENT = re.compile(r"\\([\"'`^~=.])\s*\{?\s*(\\[ij](?![A-Za-z])|[A-Za-z])\s*\}?"
                          r"|\\([uvHckrdb])(?:\s*\{\s*(\\[ij](?![A-Za-z])|[A-Za-z])\s*\}|\s+([A-Za-z]))")
LATEX_LETTER = re.compile(r"\\(ss|aa|AA|ae|AE|oe|OE|o|O|l|L|i|j)(?![A-Za-z])\s?")


class BibError(Exception):
    """A BibTeX entry that does not parse."""


BIB_HEAD = re.compile(r"@\s*([A-Za-z]+)\s*([{(])")
BIB_NAME = re.compile(r"[A-Za-z][\w\-:.+]*")
BIB_WORD = re.compile(r"[^\s,#{}()\"=]+")


def _bib_balanced(text: str, i: int, open_: str, close: str) -> int:
    """The index just past the `close` that matches the `open_` at text[i]."""
    depth, j = 0, i
    while j < len(text):
        c = text[j]
        if c == "\\":
            j += 2
            continue
        if c == open_:
            depth += 1
        elif c == close:
            depth -= 1
            if depth == 0:
                return j + 1
        j += 1
    raise BibError(f"no closing {close}")


def _bib_value(text: str, i: int, strings: dict[str, str]) -> tuple[str, int]:
    """One field value from position i: braces balanced at any depth, a quoted string, a number or an
    @string macro, joined by #."""
    pieces = []
    while True:
        while i < len(text) and text[i].isspace():
            i += 1
        if i >= len(text):
            raise BibError("a value runs off the end")
        c = text[i]
        if c == "{":
            j = _bib_balanced(text, i, "{", "}")
            pieces.append(text[i + 1:j - 1])
        elif c == '"':
            j, depth = i + 1, 0
            while j < len(text) and not (text[j] == '"' and depth == 0 and text[j - 1] != "\\"):
                depth += {"{": 1, "}": -1}.get(text[j], 0)
                j += 1
            if j >= len(text):
                raise BibError('no closing "')
            pieces.append(text[i + 1:j])
            j += 1
        else:
            m = BIB_WORD.match(text, i)
            if not m:
                raise BibError(f"no value at {c!r}")
            pieces.append(strings.get(m.group(0).lower(), m.group(0)))
            j = m.end()
        i = j
        while i < len(text) and text[i].isspace():
            i += 1
        if i < len(text) and text[i] == "#":
            i += 1
            continue
        return "".join(pieces), i


def _parse_bib(text: str) -> tuple[list[tuple[str, int, dict[str, str]]], list[tuple[int, str, bool]]]:
    """(key, line, raw fields) for each entry, and (line, why, kept) for each that does not parse. @string macros
    are substituted, @comment and @preamble skipped, and an entry may close with } or ). An entry whose key was
    read but whose fields stop parsing is kept with the fields before the problem (kept=True), as BibTeX keeps it."""
    entries, errors, strings = [], [], {}
    i = 0
    while True:
        at = text.find("@", i)
        if at == -1:
            break
        m = BIB_HEAD.match(text, at)
        if not m:
            i = at + 1
            continue
        line = text.count("\n", 0, at) + 1
        kind, opener = m.group(1).lower(), m.group(2)
        try:
            end = _bib_balanced(text, m.end() - 1, opener, "}" if opener == "{" else ")")
        except BibError as exc:
            errors.append((line, str(exc), False))
            break
        i = end
        if kind in ("comment", "preamble"):
            continue
        body = text[m.end():end - 1]
        key, fields = None, {}
        try:
            if kind == "string":
                name = BIB_NAME.match(body.lstrip())
                if not name:
                    raise BibError("@string without a name")
                rest = body.lstrip()[name.end():].lstrip()
                if not rest.startswith("="):
                    raise BibError("@string without =")
                strings[name.group(0).lower()] = _bib_value(rest, 1, strings)[0]
                continue
            key = re.match(r"\s*([^,\s]*)\s*(,|$)", body)
            if not key or not key.group(1):
                raise BibError("no key")
            j = key.end()
            while True:
                while j < len(body) and (body[j].isspace() or body[j] == ","):
                    j += 1
                if j >= len(body):
                    break
                name = BIB_NAME.match(body, j)
                if not name:
                    raise BibError(f"no field name at {body[j:j + 20]!r}")
                j = name.end()
                while j < len(body) and body[j].isspace():
                    j += 1
                if j >= len(body) or body[j] != "=":
                    raise BibError(f"field {name.group(0)} has no =")
                value, j = _bib_value(body, j + 1, strings)
                fields[name.group(0).lower()] = value
            entries.append((key.group(1), line, fields))
        except BibError as exc:
            kept = kind != "string" and bool(key and key.group(1))
            if kept:
                entries.append((key.group(1), line, fields))
            errors.append((line, str(exc), kept))
    return entries, errors


def _bib_plain(value: str) -> str:
    """An identifier field as written: braces gone, LaTeX escapes of URL characters undone."""
    return re.sub(r"\\([_%&#~$])", r"\1", value).replace("{", "").replace("}", "").strip()


LOCAL_SUFFIXES = (".localhost", ".local", ".internal", ".lan", ".home.arpa", ".test", ".invalid")


def _local_host(host: str) -> bool:
    """A host no reader of the paper can open: localhost, a private, loopback or link-local address, a name with no
    dot ("your-server"), or a reserved local suffix. Such a link is an example or a placeholder."""
    if not host or host == "localhost" or host.endswith(LOCAL_SUFFIXES):
        return True
    try:
        ip = ipaddress.ip_address(host)
    except ValueError:
        return "." not in host
    return ip.is_private or ip.is_loopback or ip.is_link_local or ip.is_unspecified or ip.is_reserved


def classify_url(url: str) -> tuple[str, str]:
    """("doi" | "arxiv" | "pmid" | "url" | "placeholder" | "local", value): a URL on doi.org, arxiv.org or PubMed is
    that identifier; a bracketed host ("https://[anonymized-for-review]") is a placeholder and a local or private
    host is an example, neither of which is ever looked up."""
    try:
        u = urllib.parse.urlsplit(url)
        host = (u.hostname or "").lower()
    except ValueError:  # urllib reads a bracketed host as an IPv6 address
        return "placeholder", url
    if _local_host(host):
        return "local", url
    path = urllib.parse.unquote(u.path)
    if host in ("doi.org", "dx.doi.org", "www.doi.org") and path.startswith("/10."):
        return "doi", path[1:]
    if colon := DOI_COLON_LINK.match(url):  # "doi.org:10.1038/...", a colon for the slash: still that DOI
        return "doi", urllib.parse.unquote(colon.group(1))
    if host in ("arxiv.org", "www.arxiv.org"):
        m = re.fullmatch(r"/(?:abs|pdf)/(.+?)(?:v\d+)?(?:\.pdf)?/?", path)
        if m:
            return "arxiv", m.group(1)
    if host == "pubmed.ncbi.nlm.nih.gov" or (host in ("www.ncbi.nlm.nih.gov", "ncbi.nlm.nih.gov")
                                              and path.startswith("/pubmed/")):
        m = re.fullmatch(r"(?:/pubmed)?/(\d{1,9})/?", path)
        if m:
            return "pmid", m.group(1)
    return "url", url


def _bib_ids(fields: dict[str, str]) -> list[tuple[str, str]]:
    """Every identifier a BibTeX entry carries: doi, pmid, an arXiv eprint (archivePrefix or eprinttype arxiv),
    an arXiv id written into eprint, journal or note, and url (classified by its host)."""
    ids: list[tuple[str, str]] = []
    if fields.get("doi"):
        doi = _bib_plain(fields["doi"])
        ids.append(classify_url(doi) if doi.lower().startswith("http") else
                   ("doi", re.sub(r"(?i)^doi:\s*", "", doi)))
    if fields.get("pmid"):
        ids.append(("pmid", _bib_plain(fields["pmid"])))
    prefix = _bib_plain(fields.get("archiveprefix") or fields.get("eprinttype") or "").lower()
    if fields.get("eprint") and prefix == "arxiv":
        ids.append(("arxiv", re.sub(r"(?i)^arxiv:\s*", "", _bib_plain(fields["eprint"]))))
    written = _arxiv_id(ARXIV_RE.search(" ".join(fields.get(k, "") for k in ("eprint", "journal", "note"))))
    if written:
        ids.append(("arxiv", written))
    if fields.get("url"):
        ids.append(classify_url(_bib_plain(fields["url"])))
    return [i for i in dict.fromkeys(ids) if i[0] not in ("placeholder", "local")]


def _latex_text(value: str) -> str:
    """BibTeX field text as a reader sees it: accents composed, commands and braces dropped."""
    def accent(m: re.Match[str]) -> str:
        mark = _ACCENTS[m.group(1) or m.group(3)]
        letter = (m.group(2) or m.group(4) or m.group(5) or "").lstrip("\\")
        return letter + mark

    text = LATEX_ACCENT.sub(accent, value)
    text = LATEX_LETTER.sub(lambda m: _LATEX_LETTERS[m.group(1)], text)
    text = re.sub(r"\\([&%$#_{}])", r"\1", text.replace("\\-", ""))
    text = re.sub(r"\\[A-Za-z]+\*?", " ", text)  # \url, \texttt, \emph: keep the argument, drop the command
    text = re.sub(r"\\[ ,;:!]|~", " ", text)
    text = re.sub(r"---?", "–", text.replace("{", "").replace("}", ""))
    return unicodedata.normalize("NFC", " ".join(text.split()))


def _bib_files(tex: str, base: Path) -> list[Path]:
    out: list[Path] = []
    for m in LATEX_BIB.finditer(tex):
        for name in m.group(1).split(","):
            f = base / name.strip()
            f = f if f.suffix == ".bib" else f.with_suffix(".bib")
            if f.exists():
                out.append(f)
    return out


def _bib_references(bib: Path, errors: Optional[list[tuple[int, str, bool]]] = None) -> list[tuple[str, "Reference"]]:
    """(cite key, Reference) for each BibTeX entry; text is "author (year). title. venue" for matching. Entries
    that do not parse are appended to *errors* as (line, why, kept)."""
    text = bib.read_text(encoding="utf-8")
    entries, failed = _parse_bib(text)
    if errors is not None:
        errors += failed
    out: list[tuple[str, Reference]] = []
    for key, line, raw in entries:
        fields = {k: _latex_text(v) for k, v in raw.items()}
        venue = fields.get("journal") or fields.get("booktitle") or fields.get("publisher") or ""
        # An entry with no author starts with its year, so the online check knows there is no list to compare.
        entry = " ".join(f"{fields.get('author', '')} ({fields.get('year', '')}). {fields.get('title', '')}. "
                         f"{venue}".split())
        ids = _bib_ids(raw)
        first = {kind: value for kind, value in reversed(ids)}  # the first of each kind
        ref = Reference(line=line, text=entry, doi=first.get("doi"), pmid=first.get("pmid"), arxiv=first.get("arxiv"),
                        cited_title=fields.get("title") or None, url=first.get("url"),
                        other_ids=[f"{k}:{v}" for k, v in ids if first.get(k) != v])
        ref._bib_file, ref._bib_key = bib.name, key
        ref._cited = {k: fields[k] for k in ("journal", "year", "volume", "pages") if fields.get(k)}
        out.append((key, ref))
    return out


def _cite_key_findings(tex_lines: list[str], keys: set[str]) -> list[Finding]:
    out: list[Finding] = []
    for i, line in enumerate(tex_lines, start=1):
        for m in LATEX_CITE_KEYS.finditer(line):
            for key in (k.strip() for k in m.group(1).split(",")):
                if key and key not in keys:
                    at = line.find(key, m.start())
                    out.append(_with_quote(Finding(
                        check="citations", severity=Severity.major, line=i, excerpt=key,
                        message=f"The citation key '{key}' is cited here but has no entry in the bibliography file, "
                                f"so the reference will be missing from the PDF.",
                        suggestion="Add the entry, with its DOI, or correct the key."), line, at, at + len(key)))
    return out


# Words that say the authors wrote code: their own tool, custom scripts, a repository of theirs.
OWN_CODE = re.compile(r"\b(?:custom|in-house|home-?made|bespoke)\s+(?:\w+\s+){0,3}(?:scripts?|code|software|pipelines?|macros?|"
                      r"programs?)\b|\bour\s+(?:\w+\s+){0,3}(?:scripts?|code|software|pipelines?|packages?|tools?|library|"
                      r"algorithms?|web ?server)\b|\bwe\s+(?:\w+\s+)?(?:developed|implemented|wrote|built|present|introduce|release|"
                      r"trained)\s+(?:[\w-]+\s+){0,5}?(?:scripts?|code|software|pipelines?|packages?|library|algorithms?|"
                      r"databases?|web ?servers?|neural networks?|classifiers?)\b|\bsource code\b|\banalysis scripts?\b|"
                      r"github\.com|gitlab|bitbucket|\b(?:scripts?|code) (?:written|developed)\b")


def _declaration_findings(text_lower: str) -> list[Finding]:
    out: list[Finding] = []
    for label, patterns, severity in DECLARATIONS:
        if not any(re.search(p, text_lower) for p in patterns):
            if label.startswith("Code") and not OWN_CODE.search(text_lower):
                out.append(Finding(check="declarations", severity=Severity.info, section=WHOLE_MANUSCRIPT,
                                   message=f"No '{label}' statement was found, and the text names no code or software "
                                           "of the authors' own.",
                                   suggestion="Add one only if analysis scripts were written for the study."))
                continue
            out.append(Finding(check="declarations", severity=severity, section=WHOLE_MANUSCRIPT,
                               message=f"No '{label}' statement was found in the manuscript.",
                               why="Most journals require one.",
                               suggestion=f"Add the '{label}' statement in the form the chosen journal asks for, "
                                          f"once the code, data and results are final."))
    for label, heading in (("Funding", r"funding"), ("Competing interests", r"competing interests?"),
                           ("Data availability", r"data availability")):
        places = re.findall(rf"(?m)^#+\s*\**{heading}\**\s*$", text_lower)
        if len(places) > 1:
            out.append(Finding(check="declarations", severity=Severity.minor, section=WHOLE_MANUSCRIPT,
                               message=f"The manuscript has {len(places)} '{label}' sections.",
                               why="Two statements of one kind can disagree (different grants, different "
                                   "accessions), and a reader cannot tell which is current.",
                               suggestion=f"Keep one '{label}' section, with everything the others said that "
                                          f"still holds."))
    return out


def _under_ai_heading(lines: list[str]) -> set[int]:
    """The 1-based numbers of the lines under a heading that declares AI use ("Use of AI tools", "Declaration of
    generative AI", "LLM usage statement"), to the next heading of its level or above."""
    heads = AI_DISCLOSURE[:2]
    out: set[int] = set()
    level = None
    run_in = False  # inside a paragraph that opens with a bold AI-use label
    for i, line in enumerate(lines, 1):
        if re.search(AI_DISCLOSURE[2], line.lower()):
            run_in = True
        elif not line.strip():
            run_in = False
        if run_in:
            out.add(i)
            continue
        m = re.match(r"^(#{1,6})\s", line)
        if m:
            if level is not None and len(m.group(1)) <= level:
                level = None
            if level is None and any(re.search(p, line.lower()) for p in heads):
                level = len(m.group(1))
                continue
        if level is not None:
            out.add(i)
    return out


def _ai_use_findings(lines: list[str], text_lower: str, ref_start: Optional[int],
                     revision_markers: bool = False) -> list[Finding]:
    body = lines[: (ref_start or len(lines) + 1) - 1]
    mentions = _scan_patterns(body, AI_TOOL_MENTIONS, "ai-use", Severity.info,
                              "The text names an AI tool or a large language model ('{match}').",
                              "If the sentence describes the authors' own use of the tool, check whether the "
                              "chosen journal asks for a statement about that use.")
    # A sentence under a heading that declares AI use is the statement itself, not a mention that asks for one.
    declared = _under_ai_heading(body)
    mentions = [f for f in mentions if not (f.line and f.line in declared)]
    out: list[Finding] = []
    has_disclosure = any(re.search(p, text_lower) for p in AI_DISCLOSURE)
    if (mentions or revision_markers) and not has_disclosure:
        first = mentions[0] if mentions else None
        out.append(Finding(check="ai-use", severity=Severity.info,
                           line=first.line if first else None, excerpt=first.excerpt if first else "",
                           quote=first.quote if first else "", quote_span=first.quote_span if first else None,
                           message="The manuscript mentions AI tools or carries revision markers that name an AI, "
                                   "but no statement about the authors' own use of AI was recognised.",
                           suggestion="Whether a statement is needed depends on what the tools did and on the chosen "
                                      "journal's rule and its exemptions; if one is needed, give only the fields and "
                                      "places the journal asks for. This automated check cannot show that a "
                                      "statement is missing."))
    named = [f for f in mentions if re.search(r"claude|gpt|gemini|llama|mistral|copilot|cursor|deepseek|qwen|opus|sonnet",
                                              f.message, re.IGNORECASE)]
    if named and not MODEL_VERSION.search("\n".join(body)):
        out.append(Finding(check="ai-use", severity=Severity.info, section=WHOLE_MANUSCRIPT,
                           message="AI tools are named, but no model version appears anywhere in the manuscript.",
                           suggestion="If these are tools the authors used, give a model identifier only where the "
                                      "journal or reproducibility needs it. Do not invent a version that is not "
                                      "known, and do not add dates or prompts unless they are asked for."))
    out.extend(mentions)
    return out


def _vocabulary(body_text: str) -> tuple[dict[str, float], list[tuple[str, int]], int]:
    """Hits per 1000 words for each source list, and the most frequent listed words."""
    words = re.findall(r"[A-Za-z][A-Za-z'-]+", _one_word_links(body_text))
    lower = Counter(w.lower() for w in words)
    n = max(len(words), 1)
    densities = {name: round(1000 * sum(lower[w] for w in vocab) / n, 2) for name, vocab in VOCAB_SOURCES.items()}
    union = set().union(*VOCAB_SOURCES.values())
    hits = Counter({w: lower[w] for w in union if lower[w]})
    return densities, hits.most_common(15), len(words)


# "12 of 40 (30%)", "12/40 (30.0%)", "12 out of 40 samples (30 %)": a percentage stated beside its counts.
PERCENT_OF_RE = re.compile(
    r"(?<![\w.])(\d[\d,]*)\s*(?:/|of|out of)\s*(\d[\d,]*)(?:\s+[A-Za-z][\w-]*){0,3}\s*[(\[,]\s*(\d+(?:\.\d+)?)\s?%")


def _percentages(lines: list[str]) -> list[Finding]:
    """Recompute every percentage stated beside its counts; a mismatch beyond rounding is flagged."""
    out: list[Finding] = []
    for i, line in enumerate(lines, start=1):
        for m in PERCENT_OF_RE.finditer(line):
            num, den = int(m.group(1).replace(",", "")), int(m.group(2).replace(",", ""))
            stated = m.group(3)
            if den == 0 or num > den:
                continue
            decimals = len(stated.split(".")[1]) if "." in stated else 0
            actual = 100 * num / den
            if abs(actual - float(stated)) > 0.5 * 10 ** -decimals + 1e-9:
                out.append(_with_quote(Finding(
                    check="numbers", severity=Severity.major, line=i, excerpt=_excerpt(line, m.start(), m.end()),
                    message=f"{num} of {den} is {actual:.{max(decimals, 1)}f}%, not the {stated}% stated beside it.",
                    why="A percentage that disagrees with its own counts makes readers doubt the other numbers.",
                    suggestion="Recompute the percentage from the counts, and check the counts against the data."),
                    line, m.start(), m.end()))
    return out


# A reported metric: a decimal, a percentage, a fold change, a value with a unit, a sample size or an interval.
METRIC_RE = re.compile(
    r"(?<![\w.\[])(?:\d+(?:[.,]\d+)?\s?(?:%|×|-fold|fold\b|x\b|s\b|ms\b|min\b|h\b|GB\b|MB\b|TB\b|bp\b|kb\b|Mb\b)"
    r"|\d+\.\d+|\bn\s?=\s?\d[\d,]*|\b(?:CI|AUROC|AUC|F1|r|R2|R²|OR|HR|RR|β)\s?[=:]\s?-?\d)", re.IGNORECASE)
ABSTRACT_METRICS_MINOR = 6


def _abstract_metric_dump(lines: list[str]) -> list[Finding]:
    """An abstract that lists the benchmark table (llm-smells A12)."""
    span = _abstract_span(lines)
    if span is None:
        return []
    text = "\n".join(lines[span[0]:span[1]])
    metrics = METRIC_RE.findall(text)
    if len(metrics) <= ABSTRACT_METRICS_MINOR:
        return []
    shown = ", ".join(m.strip() for m in metrics[:5])
    return [Finding(check="abstract", severity=Severity.minor, section="Abstract",
                    line=span[0], excerpt=", ".join(m.strip() for m in metrics[:8]),
                    message=f"The Abstract reports {len(metrics)} numerical results (among them {shown}), which "
                            f"can make it hard to read.",
                    suggestion="Keep the numbers its claims need and the journal's format asks for. A count of "
                               "numbers is not a defect by itself, and not a reason to remove results.")]


def _abstract_numbers(lines: list[str], ref_start: Optional[int]) -> list[Finding]:
    """Numbers stated in the abstract that never appear again in the body: check each by hand."""
    span = _abstract_span(lines)
    if span is None:
        return []
    end = span[1]
    body = "\n".join(lines[end:(ref_start or len(lines) + 1) - 1])
    out: list[Finding] = []
    for i in range(span[0], end):
        for m in NUMBER_RE.finditer(lines[i]):
            if m.group(1) not in body:
                out.append(_with_quote(Finding(
                    check="numbers", severity=Severity.info, line=i + 1, excerpt=m.group(0), section="Abstract",
                    message=f"The Abstract states '{m.group(0)}', and this number does not appear again in the "
                            f"body.",
                    why="Every number in the Abstract should come from a result the paper reports.",
                    suggestion="Confirm that it comes from a result reported in a table, a figure or the text, or "
                               "report that result."), lines[i], m.start(), m.end()))
    return out


def _name_tokens(text: str) -> list[str]:
    """Words with apostrophes and hyphens folded away, so O'Daniel and Tandy-Connor match themselves."""
    return [re.sub(r"[^a-z]", "", w.lower()) for w in re.findall(r"[A-Za-z][A-Za-z'’\-]*", text)]


def _author_year_citations(group: str, whole: bool = False) -> list[tuple[str, str]]:
    """(name, year) for each citation in a parenthesis. A citation starts the parenthesis or follows ';' (after an
    optional 'e.g.' or 'see'), so "(entered at EASRP 2026 and ...)" or "(accessed 10 October 2026)" is not one.
    With `whole`, the text must be citations and nothing else (a table cell "McLaren et al., 2016")."""
    out: list[tuple[str, str]] = []
    for segment in group.split(";"):
        text = CITE_LEAD.sub("", segment.strip())
        pos = 0
        if not whole and AUTHOR_YEAR_RE.match(text) is None:
            # "(GenoPred, Pain et al., 2024)": the tool the citation is for, named first, then its citation.
            named = re.match(r"[^,\d]{1,40},\s+(?=\S)", text)
            if named and AUTHOR_YEAR_RE.match(text, named.end()) is not None:
                pos = named.end()
        while (m := AUTHOR_YEAR_RE.match(text, pos)) is not None:
            name = re.sub(r"\s+(?:et\s+al\.?|and|&).*$", "", m.group(1))
            if name.lower() not in NOT_AUTHORS:
                out.append((name, m.group(2)))
            pos = YEAR_TAIL.match(text, m.end()).end()  # "Smith, 2019, 2020b, Jones 2021"
        if whole and pos < len(text.rstrip(" .")):
            return []
    return out


UNICODE_HYPHENS = str.maketrans({"\u2010": "-", "\u2011": "-", "\u2012": "-", "\u00ad": ""})


def _name_words(name: str) -> list[str]:
    """A name's folded words without particles: 'van der Berg' -> ['berg'], 'Tandy-Connor' -> ['tandy', 'connor']."""
    return [w for w in _fold(name).split() if w not in NAME_PARTICLES]


def _acronym(entry: str) -> str:
    """Initials of a corporate author: 'National Human Genome Research Institute (2021). ...' -> 'NHGRI'."""
    author = re.split(r"\(|\.\s|,", entry, maxsplit=1)[0]
    return "".join(w[0] for w in re.findall(r"[A-Z][^\W\d_]*", author))


NARRATIVE_CITE_RE = re.compile(rf"({_PARTICLES}{_CAP})(?:\s+(?:et\s+al\.?|(?:and|&)\s+{_CAP}))?\s+"
                               rf"\((?:19|20)\d{{2}}[a-z]?\)")
# A table cell is read as a citation only with the marks of one: a comma before the year, "et al.", "and" or "&".
TABLE_CITE_CUE = re.compile(r",\s*(?:19|20)\d{2}|\bet\s+al\b|&|\band\b")


# A group of bracketed numbers inside one pair of brackets, as Markdown exports write numbered citations:
# "[[11]]", "[[12], [13]]", "[[4]–[10]]" (a range), each number maybe a link "[[3]](#ref3)".
CITE_GROUP_RE = re.compile(r"\[((?:\[\d+\](?:\([^)\s]*\))?\s*(?:[-–—,;]\s*)?)+)\]")
# A range written across two brackets at the top level: "[4]-[10]", "[4]–[10]".
CITE_RANGE_RE = re.compile(r"\[(\d+)\](?:\([^)\s]*\))?\s*[-–—]\s*\[(\d+)\]")
MAX_RANGE = 200  # a span wider than this is no citation range


def _numbers(spec: str) -> list[int]:
    """'4-10, 12' as [4, ..., 10, 12]; a reversed or implausibly wide range counts its ends only."""
    out: list[int] = []
    for part in re.split(r"[,;\s]+", spec):
        bounds = [int(x) for x in re.split(r"[-–—]", part) if x.strip().isdigit()]
        if len(bounds) == 2 and 0 < bounds[1] - bounds[0] <= MAX_RANGE:
            out += range(bounds[0], bounds[1] + 1)
        else:
            out += bounds
    return out


def numbered_citations(body: list[tuple[int, str]]) -> dict[int, tuple[int, str, int, int]]:
    """Each reference number the text cites, with the first place it is cited (line, text, start, end): bracketed
    numbers and ranges ("[3]", "[4-10]", "[4]-[10]", "[[12], [13]]", "[[4]–[10]]"), superscripts ("^4^",
    "<sup>2,3</sup>"), never a bracketed list of values ("[128, 128]", "size: [64, 64]")."""
    cited: dict[int, tuple[int, str, int, int]] = {}

    def note(numbers: list[int], i: int, line: str, m: re.Match) -> None:
        for n in numbers:
            cited.setdefault(n, (i, line, m.start(), m.end()))

    for i, line in body:
        taken: list[tuple[int, int]] = []
        for m in CITE_GROUP_RE.finditer(line):
            spec = re.sub(r"\]\([^)\s]*\)", "]", m.group(1))
            taken.append(m.span())
            values = re.findall(r"\d+", spec)
            if len(values) != len(set(values)) or "0" in values or line[:m.start()].rstrip().endswith((":", "=")):
                continue  # "[[7], [1], [1]]", "= [[0], [1]]": nested values, not citations
            note(_numbers(re.sub(r"[\[\]]", "", spec)), i, line, m)
        for m in CITE_RANGE_RE.finditer(line):
            if not any(a <= m.start() < b for a, b in taken):
                note(_numbers(f"{m.group(1)}-{m.group(2)}"), i, line, m)
                taken.append(m.span())
        for m in [*NUMERIC_CITE_RE.finditer(line), *SUP_CITE_RE.finditer(line)]:
            if any(a <= m.start() < b for a, b in taken):
                continue
            if m.re is NUMERIC_CITE_RE and _value_list(line, m):
                continue
            note(_numbers(m.group(1) or m.group(2)), i, line, m)
    return cited


def _entry_number(ref: Reference) -> Optional[int]:
    m = re.match(r"\s*(?:\[(\d+)\]|(\d+)[.)])\s", ref.text)
    return int(m.group(1) or m.group(2)) if m else None


def _numbered_list_findings(cited: dict[int, tuple[int, str, int, int]], refs: list[Reference]) -> list[Finding]:
    """Numbered entries the text never cites, and citations to numbers the list lacks. The entries' own numbers
    are read when every entry has one; otherwise the n-th entry is number n."""
    numbers = [_entry_number(r) for r in refs]
    entries = (dict(zip(numbers, refs)) if all(n is not None for n in numbers)
               else {k: r for k, r in enumerate(refs, start=1)})
    out: list[Finding] = []
    missing = sorted(n for n in cited if n not in entries)
    if missing:
        i, line, start, end = cited[missing[0]]
        shown = ", ".join(f"[{n}]" for n in missing[:10]) + (" and more" if len(missing) > 10 else "")
        out.append(_with_quote(Finding(
            check="citations", severity=Severity.major, line=i, excerpt=_excerpt(line, start, end),
            message=f"The text cites {shown}, which the reference list lacks: it numbers "
                    f"{min(entries)} to {max(entries)}" + ("" if len(entries) == max(entries) - min(entries) + 1
                                                            else f" ({len(entries)} entries)") + ".",
            why="A numbered citation that points to no entry leaves readers without its source.",
            suggestion="Restore the missing entries, or renumber the citations."), line, start, end))
    for n, ref in sorted(entries.items()):
        if n not in cited:
            out.append(_ref_finding(ref, Finding(
                check="citations", severity=Severity.minor, line=ref.line, excerpt=ref.text[:100],
                stage=Stage.writing.value,
                message=f"Reference {n} is never cited in the text: no citation names [{n}] or a range that holds it.",
                why="Most journals list only works the text cites, and an uncited entry is often a citation lost in "
                    "editing.",
                suggestion=f"Cite reference {n} where it supports a claim, or remove it and renumber.")))
    return out


def _citation_consistency(body: list[tuple[int, str]], refs: list[Reference]) -> list[Finding]:
    """In-text citations with no matching bibliography entry, and entries the text never cites."""
    if not refs:
        return []
    out: list[Finding] = []
    ref_tokens = [(_entry_tokens(r.text), r.text, _acronym(r.text), r) for r in refs]
    cited_numbers = numbered_citations(body)
    # A numbered style: the text cites by number, and the list is numbered or as long as the numbers reach.
    entry_numbers = [_entry_number(r) for r in refs]
    numbered = bool(cited_numbers) and (any(n is not None for n in entry_numbers) or len(cited_numbers) >= 3)
    if any(n is not None for n in entry_numbers) and entry_numbers != list(range(1, len(refs) + 1)):
        numbered = False  # the list was not read as one entry per number: say only what the count shows
    cited_surnames: set[str] = set()
    narrative: set[str] = set()  # "Shenhar et al. (2025)": counts as citing once the text cites by author and year
    for i, line in body:
        line = line.translate(UNICODE_HYPHENS)  # "Charbit‐Henrion" (U+2010) reads as "Charbit-Henrion"
        for m in NARRATIVE_CITE_RE.finditer(line):
            narrative |= set(_name_words(m.group(1)))
        groups = [(g.group(1), g.start(), g.end(), False) for g in PAREN_GROUP_RE.finditer(line)]
        if line.lstrip().startswith("|"):  # a table's reference column: "| McLaren et al., 2016 |"
            groups += [(c.group(1), c.start(), c.end(), True)
                       for c in re.finditer(r"\|([^|()]*(?:19|20)\d{2}[^|()]*)(?=\|)", line)]
        for group, start, end, whole in groups:
            if whole and not TABLE_CITE_CUE.search(group):
                continue  # "| Longevity Variants 2026 |" names a module; "| Wang et al., 2010 |" cites
            for name, year in _author_year_citations(group, whole=whole):
                first = next((w for w in name.split() if w.lower() not in NAME_PARTICLES), name)
                key = "".join(_fold(first).split())
                cited_surnames |= {key, *_name_words(name)}  # every word: "Ultima Genomics" is cited as Ultima
                acronym = name if name.isupper() and len(name) > 1 else None
                found = [r for tokens, text, initials, r in ref_tokens
                         if year in text and (key in tokens or (acronym is not None and initials == acronym))]
                for r in found:
                    cited_surnames.update(_name_words(r.text[:120])[:1])
                if not found:
                    cited = re.search(rf"{re.escape(name)}.*?{year}", line[start:end])
                    if cited:  # the one citation, not the whole parenthesis
                        start, end = start + cited.start(), start + cited.end()
                    out.append(_with_quote(Finding(
                        check="citations", severity=Severity.major, line=i, excerpt=_excerpt(line, start, end),
                        message=f"The in-text citation '{name} {year}' has no bibliography entry with that surname "
                                f"and year.",
                        why="Readers cannot find the work it points to.",
                        suggestion="Add the entry, with its DOI, or correct the citation."), line, start, end))
    author_year = sum(1 for f in out if "in-text citation" in f.message) + len(cited_surnames)
    if numbered and author_year >= len(set(cited_numbers)):
        numbered = False  # the text cites by author and year; its few bracketed numbers are no citation style
    if numbered:
        return out + _numbered_list_findings(cited_numbers, refs)
    if cited_numbers and max(cited_numbers) > len(refs):
        out.append(Finding(check="citations", severity=Severity.major,
                           message=f"The text cites reference [{max(cited_numbers)}], but the bibliography has only "
                                   f"{len(refs)} entries.",
                           why="At least one numbered citation points to no entry, so readers cannot find its source.",
                           suggestion="Renumber the citations, or restore the missing entries."))
    if cited_surnames:
        cited_surnames |= narrative
        for ref in refs:
            first_author = _name_words(ref.text[:120])[:1]
            if first_author and first_author[0] not in cited_surnames:
                out.append(_ref_finding(ref, Finding(
                    check="citations", severity=Severity.minor, line=ref.line, excerpt=ref.text[:100],
                    stage=Stage.writing.value, message="This bibliography entry is never cited in the text.",
                    why="Most journals list only works the text cites.",
                    suggestion="Cite each such entry where it supports a claim, or remove it.")))
    return out


# Venue rules, shared with manuscript-journal-adapt/scripts/venues.py.
VENUES_YAML = Path(__file__).resolve().parent.parent / "references" / "venues.yaml"
VENUES_PY = Path(__file__).resolve().parents[2] / "manuscript-journal-adapt" / "scripts" / "venues.py"


def venue_entries() -> dict[str, dict]:
    """The venue entries before inheritance: the shipped catalogue with the user's own catalogue laid over it by
    venues.py, the newest read winning; the shipped file alone when venues.py cannot be loaded."""
    try:
        spec = importlib.util.spec_from_file_location("_scan_venues", VENUES_PY)
        if spec is None or spec.loader is None:
            raise ImportError(str(VENUES_PY))
        module = importlib.util.module_from_spec(spec)
        sys.modules["_scan_venues"] = module
        spec.loader.exec_module(module)
        module.VENUES_YAML = VENUES_YAML
        return module.merged_catalogue()[1]
    except (ImportError, AttributeError, FileNotFoundError):
        return yaml.safe_load(VENUES_YAML.read_text(encoding="utf-8"))["venues"]


def load_venue_limits() -> dict[str, dict[str, float]]:
    """Length limits per venue key, following `inherits`; venues with no recorded limits are left out."""
    venues = venue_entries()

    def resolve(key: str) -> dict:
        entry = venues[key]
        parent = entry.get("inherits")
        return {**(resolve(parent) if parent else {}), **entry}

    return {key: resolve(key)["limits"] for key in venues if resolve(key).get("limits")}


def venue_name_and_url(venue: str) -> tuple[str, Optional[str]]:
    """The venue's name and its author-guidelines page as venues.yaml records them; the key itself if unknown."""
    try:
        venues = venue_entries()
    except (OSError, KeyError, TypeError, yaml.YAMLError):
        return venue, None
    entry, url = venues.get(venue) or {}, None
    seen: set[str] = set()
    while entry and url is None:
        url = entry.get("url")
        parent = entry.get("inherits")
        if not parent or parent in seen:
            break
        seen.add(parent)
        entry = venues.get(parent) or {}
    return (venues.get(venue) or {}).get("name") or venue, url


ARCHIVE_RE = re.compile(r"zenodo|10\.5281/|softwareheritage|swh:1:|figshare|10\.6084/|bioconductor|cran\.r-project",
                        re.IGNORECASE)


LATEX_LEVEL = {"part": 0, "chapter": 0, "section": 1, "subsection": 2, "subsubsection": 3, "paragraph": 4}


def _heading_level(line: str) -> Optional[int]:
    """A heading's depth (# is 1, \\section 1, \\subsection 2), or None for a line that is no heading."""
    s = line.strip()
    m = re.match(r"^(#{1,6})\s", s)
    if m:
        return len(m.group(1))
    m = re.match(r"^\\(part|chapter|(?:sub)*section|paragraph)\*?\{", s)
    return LATEX_LEVEL.get(m.group(1), 3) if m else None


# A label alone on its line in a structured abstract: "**Aim**", "__Methods.__", "\\textbf{Results}".
ABSTRACT_LABEL_LINE = re.compile(r"^\s*(?:\*\*|__|\\textbf\s*\{)\s*(?P<label>[A-Z][A-Za-z ,&/-]{2,40}?)\s*[.:]?\s*"
                                 r"(?:\*\*|__|\})\s*[.:]?\s*$")
SENTENCE_END = re.compile(r"[.!?:;)\]\"\u201d\u2019*_}]\s*$")


def _abstract_span(lines: list[str]) -> Optional[tuple[int, int]]:
    """The Abstract's lines, from under its heading to the next heading at its own level or above: a structured
    Abstract's parts under subheadings ("### Aim" under "## Abstract") are inside it. When it has parts under
    subheadings or labels alone on their lines ("**Aim**"), a line after a part that is no sentence (a list of
    spelled-out abbreviations, keywords) ends it."""
    start = next((i for i, l in enumerate(lines) if ABSTRACT_HEADING.search(l.strip())), None)
    if start is None:
        return None
    if re.search(r"\\begin\{abstract\}", lines[start]):
        end = next((i for i in range(start, len(lines)) if re.search(r"\\end\{abstract\}", lines[i])), len(lines))
        return start + 1, end
    level = _heading_level(lines[start]) or 1
    end = len(lines)
    subheadings = 0
    for i in range(start + 1, len(lines)):
        depth = _heading_level(lines[i])
        if depth is not None:
            if depth <= level:
                end = i
                break
            subheadings += 1
            continue
        line = lines[i].strip()
        if ABSTRACT_LABEL_LINE.match(line):
            subheadings += 1
        elif subheadings and line and not SENTENCE_END.search(line):
            end = i
            break
    return start + 1, end


ABSTRACT_PART = re.compile(r"^\s*(?:\*\*|__|\\textbf\s*\{)?\s*(?P<label>[A-Z][A-Za-z ,&/-]{2,40}?)\s*"
                           r"(?::\s*(?:\*\*|__|\})|(?:\*\*|__|\})\s*:|:)\s*")
WORD_RE = re.compile(r"[A-Za-z0-9][\w'-]*")
# A URL, an e-mail address or a DOI is one word, as a reader (and a count by spaces) sees it; split at its dots,
# slashes and @ it counted as five.
LINK_WORD_RE = re.compile(r"(?:\bhttps?://|\bwww\.)\S+|[\w.+-]+@[\w-]+(?:\.[\w-]+)+|\b(?:doi:\s*)?10\.\d{4,9}/\S+",
                          re.IGNORECASE)


def _one_word_links(text: str) -> str:
    return LINK_WORD_RE.sub(" URL ", text)


def _count_words(text: str) -> int:
    return len(WORD_RE.findall(_one_word_links(text)))


def _abstract_parts(lines: list[str]) -> list[tuple[str, int]]:
    """(label, words after the label) for each labelled part of a structured abstract ("Motivation:", "Results:");
    empty unless at least two parts are labelled."""
    parts: list[tuple[str, int]] = []
    for line in lines:
        heading = MD_HEADING.match(line.strip())
        alone = ABSTRACT_LABEL_LINE.match(line)
        m = ABSTRACT_PART.match(line)
        if heading or alone:
            parts.append(((heading or alone).group(2 if heading else "label").strip().strip("*_ .:"), 0))
        elif re.match(r"^\s*\\(?:sub)+section\*?\{([^}]*)\}", line):
            parts.append((re.match(r"^\s*\\(?:sub)+section\*?\{([^}]*)\}", line).group(1).strip(), 0))
        elif m:
            parts.append((m.group("label").strip(), _count_words(line[m.end():])))
        elif parts:
            parts[-1] = (parts[-1][0], parts[-1][1] + _count_words(line))
    return parts if len(parts) >= 2 else []


def _counted_parts(parts: list[tuple[str, int]]) -> str:
    named = [f"{label} {count}" for label, count in parts]
    listing = ", ".join(named[:-1]) + f" and {named[-1]}" if len(named) > 1 else named[0]
    return f" By part, the words after each label are: {listing}."


EFFORT_PY = Path(__file__).resolve().parents[2] / "manuscript-journal-select" / "scripts" / "effort.py"


def _venue_body(path: Path, venue: Optional[str]) -> Optional[tuple[int, str]]:
    """The body's words as the venue's limit counts them, with the rule (manuscript-journal-select's counter, which
    `runs.py words` quotes too); None when no body limit is recorded or the paper's sections cannot be told apart."""
    limits = load_venue_limits().get(venue or "") or {}
    if limits.get("body_words") is None:
        return None
    if "_scan_effort" not in sys.modules:
        spec = importlib.util.spec_from_file_location("_scan_effort", EFFORT_PY)
        if spec is None or spec.loader is None:
            return None
        module = importlib.util.module_from_spec(spec)
        sys.modules["_scan_effort"] = module
        spec.loader.exec_module(module)
    effort = sys.modules["_scan_effort"]
    measured = effort.measure(path)
    return effort.counted_body(measured, limits) if measured["body_words"] else None


def _venue_findings(lines: list[str], body_words: int, abstract_words: Optional[int], venue: Optional[str],
                    text_lower: str, abstract_parts: Optional[list[tuple[str, int]]] = None,
                    counts: Optional[str] = None) -> list[Finding]:
    out: list[Finding] = []
    if not ARCHIVE_RE.search(text_lower):
        # A cheap offline hint only: manuscript-reporting-check owns availability (what the venue requires,
        # whether accessions, DOIs and releases resolve), so the defect is graded there, once.
        out.append(Finding(check="availability", severity=Severity.info, stage=Stage.final.value,
                           section=WHOLE_MANUSCRIPT,
                           message="No archived copy of the software or data is cited (for example on Zenodo, "
                                   "Software Heritage, figshare, Bioconductor or CRAN).",
                           why="An archive and its DOI come once the code is final.",
                           suggestion="Whether the journal or the paper's reproducibility needs an archive is checked "
                                      "with the availability statement (manuscript-reporting-check)."))
    if re.search(r"leave[- ]one[- ]out", text_lower) and not _loo_limit_stated(lines):
        first = next((i for i, l in enumerate(lines, start=1) if re.search(r"leave[- ]one[- ]out", l, re.IGNORECASE)),
                     None)
        out.append(Finding(check="validation", severity=Severity.info, line=first,
                           section=None if first else WHOLE_MANUSCRIPT,
                           message="The manuscript mentions leave-one-out validation.",
                           why="Some journals reject machine-learning papers validated by leave-one-out alone.",
                           suggestion="If that is the only validation, report the performance on an independent test "
                                      "set as well."))
    limits = load_venue_limits().get(venue or "")
    name, url = venue_name_and_url(venue) if venue else ("", None)
    guidelines = f" ({url})" if url else ""
    if limits:
        abstract_max, body_max = limits.get("abstract_words"), limits.get("body_words")
        returned_at = limits.get("over_limit_return")
        body_rule = f" The count covers {counts}." if counts else (
                     " The count runs from the start of the file to the reference list and includes the title, "
                     "headings, tables and back matter, so it is approximate.")
        if body_max is None and "body_words" in (limits.get("none_stated") or []):
            pass  # the guidelines were read and set no body length
        elif body_max is None:
            out.append(Finding(check="venue", severity=Severity.info, section=WHOLE_MANUSCRIPT,
                               message=f"No body length limit is recorded for {name}, so the body length was not "
                                       f"checked.",
                               suggestion=f"Check the length or page limit in the journal's author "
                                          f"guidelines{guidelines}."))
        if abstract_max is not None and abstract_words is not None and abstract_words > abstract_max:
            # A page that recommends a length and allows flexibility (`abstract_words_kind: recommended`) is quoted
            # as a recommendation, never turned into a requirement.
            recommended = limits.get("abstract_words_kind") == "recommended"
            out.append(Finding(check="venue", severity=Severity.major, section="Abstract",
                               message=f"The Abstract has {abstract_words} words, and {name} "
                                       f"{'recommends' if recommended else 'asks for'} at most {abstract_max}. The "
                                       f"count includes everything between the Abstract heading and the next heading, "
                                       f"labels included." + (_counted_parts(abstract_parts) if abstract_parts else ""),
                               suggestion=f"Cut it to the {'recommended length' if recommended else 'limit'}, after "
                                          f"checking in the author guidelines{guidelines} which parts of a structured "
                                          f"abstract count."))
        if body_max is None:
            pass
        elif returned_at and body_words > returned_at * body_max:
            out.append(Finding(check="venue", severity=Severity.blocker, section=WHOLE_MANUSCRIPT,
                               message=f"The body has about {body_words} words, more than "
                                       f"{round(100 * (returned_at - 1))}% over the limit of about {body_max} for "
                                       f"{name}, and the journal returns such manuscripts without review." + body_rule,
                               suggestion="Move material to the supplement."))
        elif body_words > body_max:
            # Like the abstract: a length the page only advises (`body_words_kind: recommended`) stays advice.
            advised = limits.get("body_words_kind") == "recommended"
            over = (f"the length of about {body_max} words {name} recommends" if advised
                    else f"the limit of about {body_max} for {name}")
            out.append(Finding(check="venue", severity=Severity.minor if advised else Severity.major,
                               section=WHOLE_MANUSCRIPT,
                               message=f"The body has about {body_words} words, over {over}." + body_rule,
                               suggestion=f"Trim it, or check the page count in the journal's template{guidelines}."))
    elif venue:
        out.append(Finding(check="venue", severity=Severity.info, section=WHOLE_MANUSCRIPT,
                           message=f"No length limits are recorded for {name}, so the length was not checked.",
                           suggestion=f"Check the limits in the journal's author guidelines{guidelines}."))
    return out


LOO_LIMIT = re.compile(
    r"\bno (?:separate|independent|held[- ]out|external|external validation|distinct) (?:test|validation)\b|"
    r"\b(?:optimistic|overestimat|upper bound)|\bnot (?:been )?(?:tested|validated|evaluated) on (?:an? )?"
    r"(?:independent|external|separate|held[- ]out)", re.IGNORECASE)


def _loo_limit_stated(lines: list[str]) -> bool:
    """Whether every section that mentions leave-one-out validation also says it lacks an independent test set or
    that its estimate is optimistic: then the paper already states the limit the flag would raise."""
    sections: list[list[str]] = [[]]
    for line in lines:
        if re.match(r"^#{1,6}\s", line):
            sections.append([])
        sections[-1].append(line)
    named = [" ".join(s) for s in sections if re.search(r"leave[- ]one[- ]out", " ".join(s), re.IGNORECASE)]
    return bool(named) and all(LOO_LIMIT.search(t) for t in named)


def _dashes(lines: list[str], stop_line: Optional[int]) -> list[Finding]:
    """Em dashes of the prose; a table row's dashes mark empty cells and are left out."""
    prose = [(i, l) for i, l in enumerate(lines[: (stop_line or len(lines) + 1) - 1], start=1)
             if not l.lstrip().startswith("|")]
    count = sum(l.count("—") for _, l in prose)
    if count == 0:
        return []
    first = next(i for i, l in prose if "—" in l)
    at = lines[first - 1].index("—")
    return [_with_quote(Finding(
        check="style", severity=Severity.minor, line=first,
        message=f"The body uses {count} em dash{'es' if count > 1 else ''}; the first is quoted here.",
        why="Readers and screeners treat dense em-dash use as a sign of text written by a language model.",
        suggestion="Use commas, colons, parentheses or two sentences instead."), lines[first - 1], at, at + 1)]


# --------------------------------------------------------------------------------------------------
# Online reference resolution
# --------------------------------------------------------------------------------------------------

def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9 ]", " ", s.lower())


GREEK = ("alpha beta gamma delta epsilon zeta eta theta iota kappa lambda mu nu xi pi rho sigma tau upsilon phi "
         "chi psi omega").split()
TEX_SPECIAL = {"ss": "ß", "o": "ø", "O": "Ø", "ae": "æ", "AE": "Æ", "oe": "œ", "OE": "Œ", "aa": "å", "AA": "Å",
               "l": "ł", "L": "Ł", "i": "i", "j": "j", **dict(zip(GREEK, "αβγδεζηθικλμνξπρστυφχψω")),
               **dict(zip((g.capitalize() for g in GREEK), "ΑΒΓΔΕΖΗΘΙΚΛΜΝΞΠΡΣΤΥΦΧΨΩ"))}


def _delatex(s: str) -> str:
    """LaTeX accents, commands, braces and math dollars out of a title (cite-check's reading)."""
    s = s.replace("\\\\", " ")
    s = re.sub(r"\\([`'^\"~=.])\s*", "", s)
    s = re.sub(r"\\[uvHtcdbkr](?![A-Za-z])\s*", "", s)
    s = re.sub(r"\\([&%$#_{}])", r"\1", s)
    s = re.sub(r"\\([A-Za-z]+)\s*", lambda m: TEX_SPECIAL.get(m.group(1), " "), s)
    return s.replace("~", " ").replace("{", "").replace("}", "").replace("$", "")


def _strict_title(s: str) -> str:
    """A title compared strictly: LaTeX and HTML out, NFKD with accents dropped, casefolded, every character that
    is not a letter or digit a space."""
    s = unicodedata.normalize("NFKD", _fetched(_delatex(s)))
    s = "".join(c for c in s if not unicodedata.combining(c)).casefold()
    return " ".join("".join(c if c.isalnum() else " " for c in s).split())


def _similarity(title: str, entry: str) -> float:
    """How much of the resolved title appears in the citation text (0..1)."""
    t, e = _norm(title).split(), set(_norm(entry).split())
    if not t:
        return 0.0
    found = [w in e for w in t]
    for i in range(len(t) - 1):  # a word that markup split in two ("Pharm<scp>CAT</scp>" read "Pharm CAT")
        if not (found[i] and found[i + 1]) and t[i] + t[i + 1] in e:
            found[i] = found[i + 1] = True
    token = sum(found) / len(t)
    return max(token, SequenceMatcher(None, _norm(title), _norm(entry)).find_longest_match().size / max(len(_norm(title)), 1))


# One run asks each URL once, and spaces its requests to one host: doi.org 1 s, NCBI 0.4 s (under its three a
# second without a key), a web page's host 0.5 s. The registries' own pacing (arXiv 3 s, the per-reference pause)
# stays where it is.
HOST_GAP = {"doi.org": 1.0, "eutils.ncbi.nlm.nih.gov": 0.4, "export.arxiv.org": 3.1, "api.crossref.org": 0.1}
API_HOSTS = {"api.crossref.org", "api.datacite.org", "export.arxiv.org", "www.ebi.ac.uk", "api.biorxiv.org",
             "www.medrxiv.org", "www.biorxiv.org", "arxiv.org"}
_ASKED: dict[tuple, Optional[httpx.Response]] = {}
_LAST_ASK: dict[str, float] = {}
_WAITED: dict[str, list[float]] = {}  # per service: requests, seconds spent on them (its waits included), the longest


def _took(url: str, since: float) -> None:
    """One request's time, waits and retries included, under its service."""
    seconds = time.monotonic() - since
    with _LOCKS_GUARD:
        spent = _WAITED.setdefault(_host(url), [0, 0.0, 0.0])
        spent[0] += 1
        spent[1] += seconds
        spent[2] = max(spent[2], seconds)


def service_times() -> list[dict[str, Any]]:
    """Where the online lookups' time went, the slowest service first, so a slow scan says which one it waited for."""
    return [{"service": host, "requests": int(n), "seconds": round(total, 1), "longest": round(longest, 1)}
            for host, (n, total, longest) in sorted(_WAITED.items(), key=lambda x: -x[1][1])]


_HOST_LOCKS: dict[str, threading.Lock] = {}
_LOCKS_GUARD = threading.Lock()
LOOKUP_WORKERS = 6  # references looked up at once; each service still answers one request at a time
MAX_RETRY_AFTER = 60.0  # the longest wait a 429's Retry-After is honoured for


def _host(url: str) -> str:
    return (urllib.parse.urlsplit(url).hostname or "").lower()


def _host_lock(url: str) -> threading.Lock:
    """One request at a time to one service, whichever thread asks."""
    with _LOCKS_GUARD:
        return _HOST_LOCKS.setdefault(_host(url), threading.Lock())


def _space(url: str) -> None:
    host = _host(url)
    gap = HOST_GAP.get(host, 0.0 if host in API_HOSTS else 0.5)
    last = _LAST_ASK.get(host)
    if gap and last is not None and time.monotonic() - last < gap:
        time.sleep(gap - (time.monotonic() - last))
    _LAST_ASK[host] = time.monotonic()


def retry_after(r: httpx.Response, attempt: int) -> float:
    """How long a service that answered 429 (or 503) asks us to wait: its Retry-After, in seconds or as a date, at most
    MAX_RETRY_AFTER; else a doubling backoff."""
    value = (r.headers.get("Retry-After") or "").strip()
    if value:
        try:
            return min(max(float(value), 0.0), MAX_RETRY_AFTER)
        except ValueError:
            try:
                from email.utils import parsedate_to_datetime
                import datetime
                when = parsedate_to_datetime(value)
                return min(max((when - datetime.datetime.now(when.tzinfo)).total_seconds(), 0.0), MAX_RETRY_AFTER)
            except (TypeError, ValueError):
                pass
    return float(2 ** attempt)


def _get(client: httpx.Client, url: str, accept: Optional[str] = None, follow: bool = False,
         **params: str) -> Optional[httpx.Response]:
    """GET with retries on 429 and 5xx, asked once per run. None means the service did not answer, never "not
    found"."""
    key = ("GET", url, accept, follow, tuple(sorted(params.items())))
    if key in _ASKED:
        return _ASKED[key]
    r = None
    with _host_lock(url):  # the service's wait, a 429's included, holds back this thread's next request to it
        if key in _ASKED:
            return _ASKED[key]
        since = time.monotonic()
        for attempt in range(3):
            _space(url)
            try:
                r = client.get(url, params=params or None, headers={"Accept": accept} if accept else None,
                               follow_redirects=follow)
            except (httpx.HTTPError, httpx.InvalidURL, ValueError):  # an unparseable link is unanswered, never a crash
                r = None
                break
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(retry_after(r, attempt) if r.status_code in (429, 503) else 2 ** attempt)
                r = None
                continue
            break
        _took(url, since)
        _ASKED[key] = r
    return r


def _head(client: httpx.Client, url: str, follow: bool = False) -> Optional[httpx.Response]:
    key = ("HEAD", url, None, follow, ())
    if key not in _ASKED:
        with _host_lock(url):
            if key not in _ASKED:
                since = time.monotonic()
                _space(url)
                try:
                    _ASKED[key] = client.head(url, follow_redirects=follow)
                except (httpx.HTTPError, httpx.InvalidURL, ValueError):
                    _ASKED[key] = None
                _took(url, since)
    return _ASKED[key]


def _json_message(r: Optional[httpx.Response]) -> Optional[dict]:
    if r is None or r.status_code != 200:
        return None
    try:
        data = r.json()
    except ValueError:
        return None
    return data.get("message") if isinstance(data, dict) and isinstance(data.get("message"), dict) else None


# --- names ------------------------------------------------------------------------------------------------
# Registries and citation styles spell the same person differently: initials or given names, diacritics or
# transliterations (Müller, Mueller, Muller), particles (van der, de la), hyphens and apostrophes. Surnames of two
# letters (Ng, Li, Xu) are names like any other.

NAME_PARTICLES = {"van", "von", "der", "den", "de", "del", "della", "di", "da", "dos", "das", "du", "la", "le", "ter",
                  "ten", "zu", "y", "e", "bin", "ibn"}
NAME_STOPWORDS = {"et", "al", "and", "others", "eds", "ed", "editor", "editors", "in", "the", "of", "with", "jr", "sr",
                  "ii", "iii", "iv"}
GROUP_AUTHOR_RE = re.compile(r"\b(?:consortium|collaborat\w*|group|project|network|initiative|team|committee|"
                             r"investigators?|society|association|alliance|council)\b", re.IGNORECASE)
ET_AL_RE = re.compile(r"\bet\.?\s*al\b|\band\s+(?:\d+\s+)?others\b|\.\.\.|…", re.IGNORECASE)
_TRANSLIT = str.maketrans({"ß": "ss", "ẞ": "ss", "ø": "o", "Ø": "O", "æ": "ae", "Æ": "Ae", "œ": "oe", "Œ": "Oe",
                           "ł": "l", "Ł": "L", "đ": "d", "Đ": "D", "ð": "d", "þ": "th", "Þ": "Th", "ı": "i"})
_UMLAUTS = str.maketrans({"ä": "ae", "ö": "oe", "ü": "ue", "Ä": "Ae", "Ö": "Oe", "Ü": "Ue"})
NAME_TOKEN_RE = re.compile(r"[^\W\d_]+(?:['’\-][^\W\d_]+)*")


def _fold(text: str) -> str:
    """Lower-case ASCII letters and spaces: diacritics dropped, apostrophes removed, other marks to spaces."""
    text = unicodedata.normalize("NFKD", text.translate(_TRANSLIT))
    text = "".join(c for c in text if not unicodedata.combining(c)).lower()
    return re.sub(r"[^a-z]+", " ", re.sub(r"['’`ʼ]", "", text)).strip()


def _surname_keys(family: str) -> set[str]:
    """Spellings under which a family name can appear in a citation."""
    keys: set[str] = set()
    for variant in {family, family.translate(_UMLAUTS)}:
        words = _fold(variant).split()
        core = [w for w in words if w not in NAME_PARTICLES] or words
        if core:
            keys.add("".join(core))
            keys.update(w for w in core if len(w) > 1)
    return keys


def _entry_tokens(text: str) -> set[str]:
    tokens = set(_name_tokens(text))  # the earlier matching, kept
    for variant in {text, text.translate(_UMLAUTS)}:
        words = _fold(variant).split()
        tokens.update(words)
        tokens.update(a + b for a, b in zip(words, words[1:]))
    return tokens


def _split_author(name: str) -> tuple[str, str]:
    family, _, given = name.partition(", ")
    return family, given


def _crossref_authors(msg: dict) -> list[str]:
    out = []
    for a in msg.get("author") or []:
        if a.get("family"):
            out.append(f"{a['family']}, {a['given']}" if a.get("given") else a["family"])
        elif a.get("name"):
            out.append(a["name"])
    return out[:200]


def _pubmed_author(name: str) -> str:
    """'Lambert SA' -> 'Lambert, SA'; collective names stay whole."""
    parts = name.split()
    if len(parts) > 1 and parts[-1].isupper() and len(parts[-1]) <= 4:
        return f"{' '.join(parts[:-1])}, {parts[-1]}"
    return name


def _given_first_author(name: str) -> str:
    """'Samuel A. Lambert' -> 'Lambert, Samuel A.'; particles stay with the family name."""
    parts = name.split()
    if len(parts) < 2:
        return name
    i = len(parts) - 1
    while i > 1 and parts[i - 1].lower() in NAME_PARTICLES:
        i -= 1
    return f"{' '.join(parts[i:])}, {' '.join(parts[:i])}"


def _author_segment(entry: str, title: Optional[str]) -> Optional[str]:
    """The citation's text before its title, where every common style puts the authors; None if not found."""
    if not title:
        return None
    title_words = _fold(title).split()
    words: list[tuple[str, int]] = []
    for m in NAME_TOKEN_RE.finditer(entry):
        words.extend((w, m.start()) for w in _fold(m.group(0)).split())
    plain = [w for w, _ in words]
    for size in (4, 3, 2):
        probe = title_words[:size]
        if len(probe) < min(size, len(title_words)) or not probe:
            continue
        for i in range(len(plain) - len(probe) + 1):
            if plain[i:i + len(probe)] == probe:
                return entry[:words[i][1]]
    return None


def _names_listed(names: list[str], most: int = 8) -> str:
    """'A, B and C', or 'A, B, ... and 4 others' past `most` names."""
    if len(names) > most:
        return ", ".join(names[:most]) + f" and {len(names) - most} others"
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _compare_authors(ref: Reference, source: str) -> None:
    """Compare the record's author list with the citation's, beyond the first author.

    Records an outcome in `author_check` and the details in `author_notes`. A difference is a metadata repair the
    registries settle (two that agree), never evidence that a reference was invented and never a question for the
    authors: registries cut long lists short, list editors or groups, and spell names their own way.
    """
    record = [_split_author(a) for a in ref.resolved_authors]
    people = [(f, g) for f, g in record if f and not GROUP_AUTHOR_RE.search(f)]
    segment = _author_segment(ref.text, ref.resolved_title)
    if not people or segment is None or GROUP_AUTHOR_RE.search(segment):
        ref.author_check = "not_compared"
        return
    # arXiv keeps names as the submitter typed them ("Kulaga Anton" beside "Ryangguk Kim"), so either part can be
    # the family name there.
    any_order = source == "arXiv"
    spans = [(m.group(0), _fold(m.group(0)), m.start(), m.end()) for m in NAME_TOKEN_RE.finditer(segment)]
    spans = [s for s in spans if s[1] and s[1] not in NAME_STOPWORDS]
    tokens = [(raw, folded) for raw, folded, _, _ in spans]

    def keys_of(family: str, given: str) -> set[str]:
        keys = _surname_keys(family)
        return keys | {w for w in _fold(given).split() if len(w) > 1} if any_order else keys

    def matches(i: int, keys: set[str]) -> bool:
        raw, folded = tokens[i]
        parts = folded.split()
        return "".join(parts) in keys or any(p in keys for p in parts) or \
            "".join(_fold(raw.translate(_UMLAUTS)).split()) in keys

    # Each record author is searched after the previous one's place, so two authors who share a surname (Wang P and
    # Wang K; Griffith M first and Griffith OL last) take different tokens; out-of-order lists fall back to any token
    # not yet taken.
    places: list[Optional[int]] = []
    taken: set[int] = set()
    cursor = 0
    for family, given in people:
        keys = keys_of(family, given)
        place = next((i for i in range(cursor, len(tokens)) if i not in taken and matches(i, keys)), None)
        if place is None:
            place = next((i for i in range(len(tokens)) if i not in taken and matches(i, keys)), None)
        places.append(place)
        if place is not None:
            taken.add(place)
            cursor = place + 1
    # A family name's particles written before it ("De Oliveira, T. L.") are part of it, never a given initial.
    for (family, _), place in zip(people, places):
        words = set(_fold(family).split())
        k = place - 1 if place is not None else -1
        while k >= 0 and k not in taken and tokens[k][1] in words and tokens[k][1] in NAME_PARTICLES \
                and not re.search(r"[,;&]|\band\b", segment[spans[k][3]:spans[k + 1][2]], re.IGNORECASE):
            taken.add(k)
            k -= 1
    matched = [i for i, p in enumerate(places) if p is not None]
    notes: list[str] = []
    level = "consistent"
    if not matched:
        ref.author_check, ref.author_notes = "differs", [f"No author on the {source} record appears before the title."]
        return
    last = max(matched)
    gaps = [people[i][0] for i in range(last + 1) if places[i] is None]
    if gaps:
        notes.append(f"{_names_listed(gaps)} {'is' if len(gaps) == 1 else 'are'} on the {source} record but not in "
                     f"the entry's author list.")
        level = "differs"
    ref._cut = bool(ET_AL_RE.search(segment)) or last < len(people) - 1
    if not ET_AL_RE.search(segment) and last < len(people) - 1:
        notes.append(f"The entry names {len(matched)} of the record's {len(people)} authors and does not say "
                     f"'et al.'")
        level = "differs" if level == "differs" else "omits"
    if not gaps and matched == list(range(len(matched))) and len(matched) < len(people):
        ref._shortened = (len(matched), bool(ET_AL_RE.search(segment)))
    known: set[str] = set()
    for f, g in record:
        given_words = _fold(g).split()
        known |= _surname_keys(f) | set(given_words) | set(_fold(f).split()) | {"".join(given_words)}
    used = set(taken)
    surname_first = min(used) == 0
    record_surnames = set().union(*(_surname_keys(f) for f, _ in people))

    def separated(i: int, j: int, comma: bool = True) -> bool:
        """A person boundary between tokens i < j: a semicolon, '&', 'and' or (unless allowed) a comma."""
        between = segment[spans[i][3]:spans[j][2]]
        return bool(re.search(r"[,;&]|\band\b" if comma else r"[;&]|\band\b", between, re.IGNORECASE))

    def given_run(place: int) -> list[int]:
        """The tokens that spell the given names of the author cited at `place`, in citation order."""
        run: list[int] = []
        if surname_first and place != min(used):
            # Only the first author inverted ("Fuchs, S. A., I. F. Schene, G. Kok, et al."): when a comma follows the
            # surname and initials stand right before it, those initials are this author's, and what follows the
            # comma is the next author's.
            k = place + 1
            direct = k < len(tokens) and not re.search(r"[,;&]|\band\b", segment[spans[place][3]:spans[k][2]],
                                                         re.IGNORECASE)
            k = place - 1
            while not direct and k >= 0 and k not in used and not separated(k, k + 1):
                run.insert(0, k)
                k -= 1
            if run:
                return [k for k in run if not (tokens[k][1] in NAME_PARTICLES and tokens[k][0].islower())]
        if surname_first:
            k = place + 1
            if k < len(tokens) and k not in used and not separated(place, k, comma=False) \
                    and not matches(k, record_surnames):
                run.append(k)
                k += 1
                while k < len(tokens) and k not in used and not separated(k - 1, k):
                    run.append(k)
                    k += 1
        else:
            k = place - 1
            while k >= 0 and k not in used and not separated(k, k + 1):
                run.insert(0, k)
                k -= 1
        return [k for k in run if not (tokens[k][1] in NAME_PARTICLES and tokens[k][0].islower())]  # "E." is an initial

    runs = {place: given_run(place) for place in used}
    given_slots = {k for run in runs.values() for k in run}
    if surname_first and len(re.findall(r"\band\b", segment)) >= 2 and "&" not in segment:
        # BibTeX style ("Family, Given and Family, Given"): the given name of an author missing from the record
        # follows that author's surname after a bare comma, so it is not a further author.
        given_slots |= {k for k in range(1, len(tokens)) if k not in used and k - 1 not in used | given_slots
                        and not separated(k - 1, k, comma=False) and re.fullmatch(r"\s*,\s*", segment[
                            spans[k - 1][3]:spans[k][2]])}
    unknown = [(i, t) for i, (t, f) in enumerate(tokens)
               if i not in used and i not in given_slots and not (len(t) <= 3 and t.isupper())
               and len(f.replace(" ", "")) > 1 and f not in NAME_PARTICLES and "".join(f.split()) not in known
               and not set(f.split()) & known and _fold(t.translate(_UMLAUTS)) not in known]
    if unknown:
        names = _names_listed([t for _, t in unknown])
        if len(matched) == len(people) and all(i > max(used) for i, _ in unknown):
            notes.append(f"The {source} record lists {len(people)} author{'s' if len(people) > 1 else ''}, and the "
                         f"entry also names {names}. Registry lists can stop short, so this is not flagged.")
        else:
            notes.append(f"The entry's author list names {names}, {'who is' if len(unknown) == 1 else 'who are'} "
                         f"not on the {source} record.")
            level = "differs"
    for (family, given), place in zip(people, places):
        if place is None or not runs.get(place):
            continue
        shown, who = given, family
        if any_order:  # the record's given name is whichever part the citation did not use as the surname
            used_parts = set(tokens[place][1].split()) | {"".join(tokens[place][1].split())}
            given = " ".join(w for w in _fold(f"{family} {given}").split() if w not in used_parts)
            shown, who = f"{shown} {family}", tokens[place][0]
        record_given = _fold(given).split()
        if not record_given:
            continue
        raw, cited = tokens[runs[place][0]]
        if cited[:1] != record_given[0][:1]:
            notes.append(f"For {who}, the entry gives the initial {cited[:1].upper()} and the record gives "
                         f"{shown.rstrip('.')}.")
            level = level if level != "consistent" else "initials"
        elif len(cited) > 1 and len(record_given[0]) > 1 and not (len(raw) <= 3 and raw.isupper()) \
                and not (cited.startswith(record_given[0]) or record_given[0].startswith(cited)):
            notes.append(f"For {who}, the entry gives the given name {raw} and the record gives {shown.rstrip('.')}.")
            level = level if level != "consistent" else "initials"
    if level != "omits" or len(notes) != 1:
        ref._shortened = ref._shortened if level == "consistent" and not notes else None  # other differences too
    ref.author_check = {"consistent": "consistent", "omits": "differs", "initials": "differs"}.get(level, "differs")
    ref.author_notes = notes
    ref._only_cut = level == "omits" and len(notes) == 1
    ref.author_severity = {"differs": "minor"}.get(level, "info") if ref.author_check == "differs" else None


# --- retractions, expressions of concern, withdrawals --------------------------------------------------------

RETRACTION_UPDATES = ("retraction", "withdrawal", "removal")  # Crossref `updated-by` types (incl. partial_retraction)
WITHDRAWN_RE = re.compile(r"\b(?:has|have) been withdrawn\b|\b(?:is|was|being) withdrawn\b|\bwithdrawn by\b|"
                          r"\bwithdrawn (?:due to|because|for|pending|as|at)\b|^\W*withdrawn\b|\bwithdrawal of this\b",
                          re.IGNORECASE)
RESTORED_RE = re.compile(r"\b(?:erroneously|mistakenly|accidentally|inadvertently)\b[^.]{0,40}\bwithdr|"
                         r"\bwithdr\w*\b[^.]{0,40}\b(?:in error|by mistake|erroneously|mistakenly)\b", re.IGNORECASE)
EUROPEPMC_SEARCH = "https://www.ebi.ac.uk/europepmc/webservices/rest/search"
ARXIV_DOI_RE = re.compile(r"^10\.48550/arxiv\.(\d{4}\.\d{4,5})(?:v\d+)?$", re.IGNORECASE)
RXIV_DOI_RE = re.compile(r"^10\.1101/(?:\d{4}\.\d{2}\.\d{2}\.)?\d{6,}(?:v\d+)?$")


def _withdrawn(text: str) -> bool:
    return bool(WITHDRAWN_RE.search(text)) and not RESTORED_RE.search(text)


def _crossref_notice(msg: dict) -> tuple[str, str, Optional[str]]:
    """('retracted' | 'concern' | 'none', source, notice DOI) from a Crossref work record.

    Crossref carries Retraction Watch's records in `updated-by` (source "retraction-watch") beside publishers'
    own notices. A retraction outranks an expression of concern on the same work.
    """
    updates = msg.get("updated-by") or []
    for state, test in (("retracted", lambda k: any(r in k for r in RETRACTION_UPDATES)),
                        ("concern", lambda k: "concern" in k)):
        for u in updates:
            if test(str(u.get("type", "")).lower()):
                origin = u.get("source")
                return state, "crossref" + (f" ({origin})" if origin else ""), u.get("DOI")
    title = _fetched((msg.get("title") or [""])[0])
    if re.match(r"\s*(?:retracted|withdrawn)\b", title, re.IGNORECASE):
        return "retracted", "crossref (title)", None
    return "none", "crossref", None


def _europepmc_record(client: httpx.Client, doi: Optional[str], pmid: Optional[str]) -> Optional[dict]:
    """Europe PMC's record for a DOI or PMID: {} when it holds none, None when it did not answer."""
    query = f'DOI:"{doi}"' if doi else f"EXT_ID:{pmid} AND SRC:MED"
    r = _get(client, EUROPEPMC_SEARCH, query=query, format="json", resultType="core", pageSize="1")
    if r is None or r.status_code != 200:
        return None
    try:
        hits = r.json().get("resultList", {}).get("result", [])
    except (ValueError, AttributeError):
        return None
    for hit in hits:
        if (doi and (hit.get("doi") or "").lower() == doi.lower()) or (not doi and str(hit.get("pmid")) == str(pmid)):
            return hit
    return {}


def _europepmc_notice(hit: dict) -> tuple[str, Optional[str]]:
    """Europe PMC marks a retracted paper by publication type and links notices as comment-corrections."""
    types = [t.lower() for t in (hit.get("pubTypeList") or {}).get("pubType") or []]
    links = (hit.get("commentCorrectionList") or {}).get("commentCorrection") or []
    for state, prefixes in (("retracted", ("retraction in", "partial retraction in")),
                            ("concern", ("expression of concern in",))):
        for link in links:
            if (link.get("type") or "").lower().startswith(prefixes):
                return state, link.get("reference") or link.get("id")
        if state == "retracted" and "retracted publication" in types:
            return state, None
    return "none", None


def _europepmc_bibliographic(hit: dict) -> dict:
    """A Europe PMC record's title, authors ("Family, Given"), journal names, years, volume and pages: the second
    source a correction from Crossref is checked against."""
    authors = [f"{a['lastName']}, {a.get('firstName') or a.get('initials') or ''}".rstrip(", ")
               if a.get("lastName") else a.get("collectiveName") or a.get("fullName") or ""
               for a in ((hit.get("authorList") or {}).get("author") or []) if isinstance(a, dict)]
    if not any(authors) and hit.get("authorString"):  # the short form: "Ng PC, Henikoff S."
        authors = [_pubmed_author(a.strip()) for a in str(hit["authorString"]).rstrip(".").split(", ") if a.strip()]
    info = hit.get("journalInfo") or {}
    journal = info.get("journal") or {}
    years = [str(y)[:4] for y in (info.get("yearOfPublication"), info.get("printPublicationDate"), hit.get("pubYear"))
             if y and str(y)[:4].isdigit()]
    return {"title": _fetched(hit.get("title") or "") or None, "authors": [a for a in authors if a][:200],
            "venues": [v for v in (journal.get("title"), journal.get("isoabbreviation"),
                                   journal.get("medlineAbbreviation")) if v],
            "years": list(dict.fromkeys(years)), "volume": str(info["volume"]) if info.get("volume") else None,
            "pages": str(hit["pageInfo"]) if hit.get("pageInfo") else None}


def _check_retraction(client: httpx.Client, ref: Reference, first: Optional[tuple[str, str, Optional[str]]]) -> None:
    """Ask a second registry unless the first already found a retraction; any notice found wins.

    Crossref (with Retraction Watch) and PubMed each miss retractions the other records, so a clean answer from
    one source does not end the search. A reference no registry answered for stays `not_checked`, never clean.
    """
    answered: list[str] = []
    state, notice, found_by = "none", None, None
    if first is not None:
        answered.append(first[0])
        if first[1] != "none":
            state, found_by, notice = first[1], first[0], first[2]
    if state != "retracted":
        hit = _europepmc_record(client, ref.doi, ref.pmid)
        if hit is None:
            ref.lookup_notes.append("Europe PMC did not answer; retraction checked with fewer sources.")
        elif hit:
            answered.append("europepmc")
            if _record_source(ref) != "PubMed":  # Europe PMC's MEDLINE record is PubMed's: not a second source then
                ref._second, ref.second_source = _europepmc_bibliographic(hit), "Europe PMC"
            second, second_notice = _europepmc_notice(hit)
            if second == "retracted" or (second == "concern" and state == "none"):
                state, found_by, notice = second, "europepmc", second_notice
    if not answered:
        ref.retraction = "not_checked"
        return
    ref.retraction = {"none": "none_found"}.get(state, state)
    ref.retraction_source = found_by if state != "none" else "+".join(dict.fromkeys(answered))
    ref.retraction_notice = notice
    if state in ("retracted", "concern") and ref.status == "resolved":
        ref.status = state


# --- registries ----------------------------------------------------------------------------------------------

def _published_version(client: httpx.Client, ref: Reference, doi: Optional[str], source: str,
                       venue: Optional[str] = None) -> None:
    """Record where a cited preprint was published, with the published record's metadata compared."""
    pv = PublishedVersion(doi=doi.lower() if doi else None, source=source, venue=venue)
    if doi:
        msg = _json_message(_get(client, f"https://api.crossref.org/works/{doi}"))
        if msg is None:
            ref.lookup_notes.append(f"Crossref did not return the published version {doi}; compare it by hand.")
        else:
            pv.title = _fetched((msg.get("title") or [""])[0])
            pv.venue = (msg.get("container-title") or [venue])[0]
            pv.venue = _fetched(pv.venue) if pv.venue else pv.venue
            parts = (msg.get("issued") or {}).get("date-parts") or [[None]]
            pv.year = str(parts[0][0]) if parts[0][0] else None
            pv.title_similarity = round(_similarity(pv.title, ref.resolved_title or ref.text), 2) if pv.title else None
            theirs = {k for a in _crossref_authors(msg) for k in _surname_keys(_split_author(a)[0])}
            ours = {k for a in ref.resolved_authors for k in _surname_keys(_split_author(a)[0])} or _entry_tokens(ref.text)
            pv.shared_authors = bool(theirs & ours) if theirs else None
            state, _, _ = _crossref_notice(msg)
            pv.retraction = {"none": "none_found"}.get(state, state)
            pv.metadata_checked = True
    ref.published_version = pv


def _rxiv_details(client: httpx.Client, ref: Reference, msg: dict) -> None:
    """bioRxiv/medRxiv: the server's own record of a later publication and of a withdrawal."""
    servers = ["medrxiv", "biorxiv"] if "medrxiv" in json.dumps(msg.get("institution") or "").lower() else \
        ["biorxiv", "medrxiv"]
    for server in servers:
        r = _get(client, f"https://api.biorxiv.org/details/{server}/{ref.doi}")
        if r is None or r.status_code != 200:
            ref.lookup_notes.append(f"The {server} API did not answer.")
            continue
        try:
            versions = r.json().get("collection") or []
        except (ValueError, AttributeError):
            versions = []
        if not versions:
            continue
        ref._version_titles = [(str(v.get("version") or n + 1), _fetched(str(v.get("title") or "")))
                               for n, v in enumerate(versions) if v.get("title")]
        latest = versions[-1]
        ref.withdrawn = _withdrawn(f"{latest.get('title', '')}. {latest.get('abstract', '')}")
        ref.withdrawn_source = f"{server}:details"
        published = str(latest.get("published") or "")
        if ref.published_version is None and published.startswith("10."):
            _published_version(client, ref, published, f"{server}:published")
        return


def _crossref_bibliographic(ref: Reference, msg: dict) -> None:
    """A Crossref record's journal names, volume, pages (or article number) and print and online years."""
    ref.resolved_venues = [_fetched(v) for v in [*(msg.get("container-title") or []),
                                                 *(msg.get("short-container-title") or [])] if v]
    ref.resolved_volume = str(msg["volume"]) if msg.get("volume") else None
    pages = msg.get("page") or msg.get("article-number")
    ref.resolved_pages = str(pages) if pages else None
    ref._article_number = str(msg["article-number"]) if msg.get("article-number") else None
    ref._record_years = []
    ref.resolved_dates = {}
    for key in ("published-print", "published-online", "issued"):
        parts = (msg.get(key) or {}).get("date-parts") or [[None]]
        if parts and parts[0] and parts[0][0]:
            if key != "issued":
                ref._record_years.append(str(parts[0][0]))
            ref.resolved_dates[key.removeprefix("published-")] = "-".join(f"{int(x):02d}" for x in parts[0] if x)


def _resolve_doi(client: httpx.Client, ref: Reference) -> Optional[tuple[str, str, Optional[str]]]:
    """Crossref first; DataCite for dataset, software and preprint DOIs; doi.org for any other agency."""
    r = _get(client, f"https://api.crossref.org/works/{ref.doi}")
    msg = _json_message(r)
    if msg is not None:
        ref.resolved_title = _fetched((msg.get("title") or [""])[0])
        parts = (msg.get("issued") or {}).get("date-parts") or [[None]]
        ref.resolved_year = str(parts[0][0]) if parts[0][0] else None
        authors = msg.get("author") or []
        ref.resolved_first_author = (authors[0].get("family") or authors[0].get("name")) if authors else None
        ref.resolved_authors = _crossref_authors(msg)
        _crossref_bibliographic(ref, msg)
        state, source, notice = _crossref_notice(msg)
        ref.status = state if state != "none" else "resolved"
        ref.is_preprint = msg.get("type") == "posted-content" or msg.get("subtype") == "preprint"
        if ref.is_preprint:
            later = [t.get("id") for t in (msg.get("relation") or {}).get("is-preprint-of", []) if t.get("id")]
            if later:
                _published_version(client, ref, later[0], "crossref:is-preprint-of")
            if RXIV_DOI_RE.match(ref.doi or ""):
                _rxiv_details(client, ref, msg)
        return source, state, notice
    if r is not None and r.status_code == 404 and _resolve_datacite(client, ref):
        return None
    _resolve_csl(client, ref)
    return None


CSL = "application/vnd.citationstyles.csl+json"


def _csl_record(client: httpx.Client, doi: str) -> tuple[str, Optional[dict], str]:
    """("ok" | "dead" | "unknown", the CSL record, why): doi.org hands the request to whichever agency
    registered the DOI (Crossref, DataCite, mEDRA, JaLC, ...)."""
    r = _get(client, f"https://doi.org/{urllib.parse.quote(doi, safe='/()._;:-')}", accept=CSL, follow=True)
    if r is None:
        return "unknown", None, "doi.org did not answer"
    if r.status_code == 406:
        return "unknown", None, "the DOI's registration agency gives no record to compare"
    if r.status_code in (404, 410) or 400 <= r.status_code < 500 and r.status_code != 429:
        return "dead", None, f"doi.org answered HTTP {r.status_code}"
    if r.status_code != 200:
        return "unknown", None, f"doi.org answered HTTP {r.status_code}"
    try:
        rec = r.json()
    except ValueError:
        return "unknown", None, "doi.org's answer is not a CSL record"
    return ("ok", rec, "") if isinstance(rec, dict) else ("unknown", None, "doi.org's answer is not a CSL record")


def _csl_title(rec: dict) -> Optional[str]:
    title = rec.get("title")
    title = title[0] if isinstance(title, list) and title else title
    return _fetched(title) if isinstance(title, str) and title.strip() else None


def _resolve_csl(client: httpx.Client, ref: Reference) -> None:
    """Neither Crossref nor DataCite has the DOI: ask doi.org for its agency's CSL record, so its title is still
    compared. A DOI doi.org does not know is unresolved; an agency that gives no record is not assessed."""
    state, rec, why = _csl_record(client, ref.doi or "")
    if state == "dead":
        ref.status = "unresolved"
        return
    if state == "unknown" or rec is None or not _csl_title(rec):
        ref.status = "lookup_failed"
        ref.lookup_notes.append(f"Crossref and DataCite hold no record and {why or 'the record has no title'}; "
                                "the title was not compared.")
        return
    ref.resolved_title = _csl_title(rec)
    parts = ((rec.get("issued") or {}).get("date-parts") or [[None]])
    ref.resolved_year = str(parts[0][0]) if parts and parts[0] and parts[0][0] else None
    names = [f"{a['family']}, {a['given']}" if a.get("family") and a.get("given") else a.get("family") or
             a.get("literal") or "" for a in rec.get("author") or [] if isinstance(a, dict)]
    ref.resolved_authors = [n for n in names if n][:200]
    ref.resolved_first_author = _split_author(ref.resolved_authors[0])[0] if ref.resolved_authors else None
    venues = [rec.get("container-title"), rec.get("container-title-short")]
    ref.resolved_venues = [_fetched(v) for v in venues if isinstance(v, str) and v.strip()]
    ref.resolved_volume = str(rec["volume"]) if rec.get("volume") else None
    ref.resolved_pages = str(rec.get("page") or rec.get("number")) if rec.get("page") or rec.get("number") else None
    ref.status = "resolved"
    ref.lookup_notes.append("doi.org gave the record (the DOI is registered with neither Crossref nor DataCite); "
                            "no retraction registry covers it.")


def _resolve_datacite(client: httpx.Client, ref: Reference) -> bool:
    r = _get(client, f"https://api.datacite.org/dois/{ref.doi}")
    if r is None or r.status_code != 200:
        return False
    try:
        attrs = r.json()["data"]["attributes"]
    except (ValueError, KeyError, TypeError):
        return False
    title = ((attrs.get("titles") or [{}])[0]).get("title")
    ref.resolved_title = _fetched(title) if isinstance(title, str) else title
    ref.resolved_year = str(attrs["publicationYear"]) if attrs.get("publicationYear") else None
    names = []
    for c in attrs.get("creators") or []:
        family, given = c.get("familyName"), c.get("givenName")
        names.append(f"{family}, {given}" if family and given else family or c.get("name") or "")
    ref.resolved_authors = [n for n in names if n][:200]
    ref.resolved_first_author = _split_author(ref.resolved_authors[0])[0] if ref.resolved_authors else None
    kind = ((attrs.get("types") or {}).get("resourceTypeGeneral") or "").lower()
    ref._datacite_kind = kind or None
    ref.is_preprint = kind == "preprint"
    ref.status = "resolved"
    ref.lookup_notes.append(f"DataCite record ({kind or 'unknown type'}); DataCite carries no retraction notices.")
    return True


EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
NCBI_TOOL = "manuscript-skills"  # NCBI's `tool=`: names the software, never a person


def _resolve_pmid(client: httpx.Client, ref: Reference) -> Optional[tuple[str, str, Optional[str]]]:
    r = _get(client, EUTILS, db="pubmed", id=ref.pmid or "", retmode="json", tool=NCBI_TOOL)
    if r is not None and 400 <= r.status_code < 500:
        ref.status = "unresolved"
        return None
    if r is None or r.status_code != 200:
        ref.status = "lookup_failed"
        ref.lookup_notes.append("PubMed did not answer.")
        return None
    try:
        doc = r.json().get("result", {}).get(ref.pmid or "", {})
    except (ValueError, AttributeError):
        doc = {}
    if not doc or "error" in doc:
        ref.status = "unresolved"
        return None
    ref.resolved_title = _fetched(doc.get("title", ""))
    ref.resolved_year = (doc.get("pubdate") or "")[:4] or None
    authors = doc.get("authors") or []
    ref.resolved_first_author = authors[0]["name"] if authors else None  # "Lambert SA"
    ref.resolved_authors = [_pubmed_author(a.get("name", "")) for a in authors if a.get("name")][:200]
    ref.resolved_venues = [v for v in (doc.get("fulljournalname"), doc.get("source")) if v]
    ref.resolved_volume = doc.get("volume") or None
    ref.resolved_pages = doc.get("pages") or None
    retracted = "Retracted Publication" in (doc.get("pubtype") or [])
    ref.status = "retracted" if retracted else "resolved"
    return "pubmed", "retracted" if retracted else "none", None


def _arxiv_error(entry: str, title: str) -> bool:
    """arXiv answers a malformed id with an entry whose id is under /api/errors, titled Error, and a
    well-formed id that does not exist with no entry. A paper whose title merely contains "Error" is a paper."""
    entry_id = re.search(r"<id>(.*?)</id>", entry, re.DOTALL)
    if entry_id and "/api/errors" in entry_id.group(1):
        return True
    return " ".join(title.split()) == "Error" and not (entry_id and "/abs/" in entry_id.group(1))


def _resolve_arxiv(client: httpx.Client, ref: Reference) -> None:
    # arXiv asks for 3 s between calls: HOST_GAP spaces them, one at a time, whichever thread asks.
    r = _get(client, "https://export.arxiv.org/api/query", id_list=ref.arxiv or "")
    if r is None or r.status_code != 200:
        # The arXiv DOI's registrar, DataCite, is the second route (arXiv versions aside: the DOI names the work).
        doi, ref.doi = ref.doi, ref.doi or f"10.48550/arXiv.{re.sub(r'v\d+$', '', ref.arxiv or '')}"
        answered = bool(ref.arxiv) and _resolve_datacite(client, ref)
        ref.doi = doi
        if answered:
            ref.is_preprint = True
            ref.lookup_notes.append("arXiv did not answer; the arXiv DOI's DataCite record did.")
            return
        ref.status = "lookup_failed"
        ref.lookup_notes.append("arXiv did not answer, nor did DataCite for its DOI.")
        return
    entry = re.search(r"<entry>(.*?)</entry>", r.text, re.DOTALL)
    m = re.search(r"<title>(.*?)</title>", entry.group(1), re.DOTALL) if entry else None
    if not m or _arxiv_error(entry.group(1), m.group(1)):
        ref.status = "unresolved"
        return
    body = entry.group(1)

    def field(name: str) -> Optional[str]:
        found = re.search(rf"<arxiv:{name}[^>]*>(.*?)</arxiv:{name}>", body, re.DOTALL)
        return " ".join(found.group(1).split()) if found else None

    ref.resolved_title = " ".join(m.group(1).split())
    year = re.search(r"<published>(\d{4})", body)
    ref.resolved_year = year.group(1) if year else None
    names = [" ".join(n.split()) for n in re.findall(r"<author>\s*<name>(.*?)</name>", body, re.DOTALL)]
    ref.resolved_first_author = names[0] if names else None  # name order varies
    ref.resolved_authors = [_given_first_author(n) for n in names][:200]
    ref.is_preprint = True
    ref.withdrawn = _withdrawn(field("comment") or "")
    ref.withdrawn_source = "arxiv:comment"
    ref.lookup_notes.append("arXiv records withdrawals, not retractions; retraction was not checked.")
    ref.status = "resolved"
    if field("doi"):
        _published_version(client, ref, field("doi"), "arxiv:doi", field("journal_ref"))
    elif field("journal_ref"):
        _published_version(client, ref, None, "arxiv:journal_ref", field("journal_ref"))
    elif not ref.withdrawn:
        _published_by_title(client, ref, field("comment"))


# "Accepted by EMNLP 2023", "accepted for publication in Bioinformatics", "To appear in Proc. ACL".
ARXIV_ACCEPTED_RE = re.compile(r"\b(?:accepted|to appear|published|appears?|appeared)\b[^.;]{0,25}?\b(?:by|at|in|to|for)"
                               r"\s+(?:the\s+)?(?P<venue>[A-Z][^;()]{1,80}?)\s*(?:[.;(]|$)", re.IGNORECASE)


def _crossref_title_search(client: httpx.Client, query: str, rows: int = 3) -> Optional[list[dict]]:
    """Crossref's best bibliographic matches for a query; None when Crossref did not answer."""
    msg = _json_message(_get(client, "https://api.crossref.org/works",
                             **{"query.bibliographic": query[:300], "rows": str(rows)}))
    return None if msg is None else [i for i in msg.get("items") or [] if isinstance(i, dict)]


def _published_by_title(client: httpx.Client, ref: Reference, comment: Optional[str]) -> None:
    """An arXiv preprint whose record names no DOI or journal: a venue in its comment, and a Crossref record with the
    same title and a shared author. Both are candidates to confirm; neither is a link the registries recorded."""
    accepted = ARXIV_ACCEPTED_RE.search(comment or "")
    hint = accepted.group("venue").strip() if accepted else None
    first = _split_author(ref.resolved_authors[0]) if ref.resolved_authors else ("", "")
    items = _crossref_title_search(client, f"{ref.resolved_title} {first[1]} {first[0]}")
    if items is None:
        ref.lookup_notes.append("Crossref did not answer the search for a published version.")
    ours = {k for a in ref.resolved_authors for part in _split_author(a) for k in _surname_keys(part)}
    for item in items or []:
        doi, title = str(item.get("DOI") or ""), _fetched((item.get("title") or [""])[0])
        if not doi or not title or item.get("type") == "posted-content" or doi.lower().startswith("10.48550/"):
            continue
        similarity = min(_similarity(title, ref.resolved_title or ""), _similarity(ref.resolved_title or "", title))
        theirs = {k for a in _crossref_authors(item) for k in _surname_keys(_split_author(a)[0])}
        if similarity >= 0.95 and theirs & ours:
            parts = (item.get("issued") or {}).get("date-parts") or [[None]]
            venue = (item.get("container-title") or [hint])[0]
            ref.published_version = PublishedVersion(
                doi=doi.lower(), title=title, venue=_fetched(venue) if venue else venue,
                year=str(parts[0][0]) if parts[0][0] else None, source="crossref:title-search",
                title_similarity=round(similarity, 2), shared_authors=True, comment=comment if hint else None,
                retraction={"none": "none_found"}.get(_crossref_notice(item)[0], _crossref_notice(item)[0]),
                metadata_checked=True)
            return
    if hint:
        ref.published_version = PublishedVersion(venue=hint, source="arxiv:comment", comment=comment)


def _title_candidate(client: httpx.Client, ref: Reference) -> None:
    """An identifier that does not resolve: the record Crossref finds for the entry's own text, as a candidate."""
    query = re.sub(rf"{DOI_RE.pattern}|{PMID_RE.pattern}|{ARXIV_RE.pattern}|https?://\S+", " ", ref.text,
                   flags=re.IGNORECASE)
    items = _crossref_title_search(client, query)
    if items is None:
        ref.lookup_notes.append("The Crossref title search did not answer.")
        return
    names_authors = not re.match(r"\(?(?:19|20)\d{2}", ref.text.strip())
    best: Optional[dict] = None
    for item in items:
        title = _fetched((item.get("title") or [""])[0])
        if not item.get("DOI") or not title:
            continue
        authors = _crossref_authors(item)
        first_shared = bool(authors) and bool(_surname_keys(_split_author(authors[0])[0]) & _entry_tokens(ref.text))
        candidate = {"doi": str(item["DOI"]).lower(), "title": title, "similarity": round(_similarity(title, ref.text), 2),
                     "first_author_shared": first_shared}
        if candidate["similarity"] < 0.5:  # a search always returns something; a distant title is no candidate
            continue
        candidate["strong"] = candidate["similarity"] >= 0.9 and (first_shared or not names_authors)
        if best is None or candidate["strong"]:
            best = candidate
        if candidate["strong"]:
            break
    ref._title_match = best
    ref.lookup_notes.append(
        f"Crossref title search: doi:{best['doi']} '{best['title']}' (title similarity {best['similarity']}, first "
        f"author shared: {'yes' if best['first_author_shared'] else 'no'})." if best else
        "A Crossref title search found no close record.")


def _search_crossref(client: httpx.Client, ref: Reference) -> None:
    """No identifier: ask Crossref for the best bibliographic match and report how well it fits."""
    items = _crossref_title_search(client, ref.text, rows=1)
    if items:
        item = items[0]
        ref.resolved_title = _fetched((item.get("title") or [""])[0])
        ref.doi = item.get("DOI")
        authors = item.get("author") or []
        ref.resolved_first_author = (authors[0].get("family") or authors[0].get("name")) if authors else None
        ref.resolved_venues = [_fetched(v) for v in [*(item.get("container-title") or []), *(item.get("short-container-title") or [])] if v]
        ref.resolved_volume = str(item["volume"]) if item.get("volume") else None
        pages = item.get("page") or item.get("article-number")
        ref.resolved_pages = str(pages) if pages else None
        parts = (item.get("issued") or {}).get("date-parts") or [[None]]
        ref.resolved_year = str(parts[0][0]) if parts and parts[0] and parts[0][0] else None
    elif items is None:
        ref.lookup_notes.append("Crossref search did not answer.")
    ref.status = "no_identifier"


def _first_author_keys(ref: Reference) -> set[str]:
    if ref.resolved_authors:
        family, given = _split_author(ref.resolved_authors[0])
        if _record_source(ref) == "arXiv":  # name order as typed: either part can be the family name
            return _surname_keys(family) | {w for w in _fold(given).split() if len(w) > 1}
        return _surname_keys(family)
    # A bare name of unknown order (Crossref search, arXiv): any part longer than an initial.
    return {t for t in _fold(ref.resolved_first_author or "").split() if len(t) > 1}


# Software and data archives whose DOIs DataCite registers; their records are no papers, and no retraction registry
# covers them. A record whose DataCite type is a paper (a preprint or text on Zenodo) is still checked.
DATA_ARCHIVE_PREFIXES = {"10.5281": "Zenodo", "10.6084": "figshare", "10.5061": "Dryad", "10.17605": "OSF",
                         "10.7910": "Harvard Dataverse"}
NOT_PAPERS = {"software", "dataset", "workflow", "model", "image", "audiovisual", "collection", "sound",
              "physicalobject", "computationalnotebook", "instrument", "service", "interactiveresource"}


def retraction_not_covered(ref: "Reference") -> bool:
    """A DataCite software or data record (by its DataCite type, or by a data archive's DOI prefix when no type was
    read): left out of the retraction check, which covers papers."""
    if ref._datacite_kind:
        return ref._datacite_kind in NOT_PAPERS
    prefix = (ref.doi or "").split("/", 1)[0].lower()
    return prefix in DATA_ARCHIVE_PREFIXES and ref.status not in ("retracted", "concern")


TITLE_MATCH = 0.9  # a title this close to the record's names the same work, whoever the entry lists as authors


def resolve_references(refs: list[Reference], search_unidentified: bool, workers: int = LOOKUP_WORKERS) -> None:
    """Every reference looked up, a few at a time; each service still gets one request at a time (`_get`)."""
    _ASKED.clear()
    with httpx.Client(timeout=20, headers={"User-Agent": USER_AGENT}) as client:
        if workers < 2 or len(refs) < 2:
            for ref in refs:
                _resolve_one(client, ref, search_unidentified)
            return
        with ThreadPoolExecutor(max_workers=workers) as pool:
            list(pool.map(lambda ref: _resolve_one(client, ref, search_unidentified), refs))


def _resolve_one(client: httpx.Client, ref: Reference, search_unidentified: bool) -> None:
    arxiv_doi = ARXIV_DOI_RE.match(ref.doi or "")
    if arxiv_doi and not ref.arxiv:
        ref.arxiv = arxiv_doi.group(1)
    first, route = None, None
    if ref.doi and not arxiv_doi:
        first, route = _resolve_doi(client, ref), "doi"
    elif ref.pmid:
        first, route = _resolve_pmid(client, ref), "pmid"
    elif ref.arxiv:
        _resolve_arxiv(client, ref)
    elif search_unidentified and not _web_source(ref):
        _search_crossref(client, ref)
    if ref.doi and retraction_not_covered(ref):
        ref.retraction, ref.retraction_source = "not_covered", "DataCite software or data record"
    elif route and ref.status in ("resolved", "retracted", "concern"):
        _check_retraction(client, ref, first)
    if ref.status == "unresolved" and search_unidentified:  # the entry's text leaves the machine
        _title_candidate(client, ref)
    # A BibTeX entry without an author field starts with its year: there is no list to compare.
    names_authors = not re.match(r"\(?(?:19|20)\d{2}", ref.text.strip())
    if ref.resolved_title:
        ref.title_similarity = round(_similarity(ref.resolved_title, ref.text), 2)
        if not names_authors and ref.resolved_authors:
            ref.lookup_notes.append("The entry names no author, so authors were not compared with the record.")
        elif ref.resolved_first_author or ref.resolved_authors:
            keys = _first_author_keys(ref)
            ref.first_author_found = bool(keys) and bool(keys & _entry_tokens(ref.text))
        # A title that does not match is a different work. A first author that does not match is a
        # different work too when the title is only close, or absent; with the title as the record's it
        # is a wrong author list, an author finding (RefChecker flags both). A mismatch outranks a
        # retraction notice, which then belongs to the work the identifier points to, not the one cited.
        # Nothing to compare the title with: a BibTeX entry with no title field, or an entry that holds only its
        # authors (the record's), a year and identifiers, such as "Clark, Martin & Mahowald, arXiv:2610.29162".
        untitled = (ref._bib_file is not None and not ref.cited_title) or _names_only(ref)
        if ref.title_similarity < 0.6 and ref._version_titles:
            # The title changed between the preprint's versions: the entry may cite an earlier one's.
            best, version = max((round(_similarity(t, ref.text), 2), v) for v, t in ref._version_titles)
            if best >= 0.6:
                ref.title_similarity = best
                ref.lookup_notes.append(f"The entry gives the title of version {version} of the preprint; the "
                                        f"record's current title is “{ref.resolved_title}”.")
        title_holds = not untitled and ref.title_similarity >= TITLE_MATCH
        if ref.status in ("resolved", "retracted", "concern") and (
                (ref.title_similarity < 0.6 and not untitled)
                or (ref.first_author_found is False and not title_holds)):
            ref.status = "mismatch"
        if untitled:
            ref.title_check = "no_title"
        elif ref.cited_title and ref.status in ("resolved", "retracted", "concern"):
            same = _strict_title(ref.cited_title) == _strict_title(ref.resolved_title)
            ref.title_check = "same" if same else "differs"
        elif not ref.cited_title:  # a plain entry: the record's title was looked for in its words
            ref.title_check = ("same" if ref.title_similarity >= TITLE_MATCH else
                               "close" if ref.title_similarity >= 0.6 else "differs")
        if ref.status in ("resolved", "retracted", "concern") and ref.resolved_authors and names_authors:
            _compare_authors(ref, _record_source(ref))
        if ref.first_author_found is False and ref.status in ("resolved", "retracted", "concern") \
                and ref.author_check != "differs":
            first = ref.resolved_first_author or _split_author(ref.resolved_authors[0])[0]
            ref.author_check, ref.author_severity = "differs", "minor"
            ref.author_notes = [f"The record's first author, {first}, is not in the entry."] + ref.author_notes
    ref.other_id_checks = [_check_other_id(client, ref, other) for other in ref.other_ids]
    if ref.url:
        ref.url_status = _url_status(client, ref.url)


def _names_only(ref: Reference) -> bool:
    """An entry whose words, the record's author names, a year, identifiers, links and joining words aside, are
    fewer than two, or that opens with its identifier ("arXiv:2606.16322 (the evaluation the survey names)"): it gives
    no title, so a title that differs from the record's says nothing."""
    if ref._bib_file is not None:
        return False
    ident = re.search(r"https?://|\b10\.\d{4,9}/|arXiv:|\bdoi:|\bPMID", ref.text, flags=re.IGNORECASE)
    if ident and len(re.findall(r"[^\W\d_]{2,}", re.sub(r"^\s*\[?\d+[.)\]]?\s*", "", ref.text[:ident.start()]))) < 1:
        return True
    if not (ref.resolved_authors or ref.resolved_first_author):
        return False
    names = {t for a in [*(ref.resolved_authors or []), ref.resolved_first_author or ""]
             for t in re.findall(r"[^\W\d_]+", a.lower())}
    text = re.sub(r"https?://\S+|10\.\d{4,9}/\S+|arXiv:\s*\S+|\d{4}\.\d{4,5}(?:v\d+)?|\b(?:19|20)\d{2}[a-z]?\b",
                  " ", ref.text, flags=re.IGNORECASE)
    words = [w for w in re.findall(r"[^\W\d_]+", text.lower())
             if w not in names and len(w) > 1 and w not in {"et", "al", "and", "doi", "arxiv", "preprint", "pmid", "in"}]
    return len(words) < 2


def _fetched(title: str) -> str:
    """A title as a source returned it: HTML entities (`&amp;`) and HTML or JATS tags (Crossref's <i>, Wiley's
    <scp> small caps, MathML) removed. A publisher's pretty-printed XML puts line breaks around a tag, so
    "(Pharm\\n <scp>CAT</scp>\\n )" reads "(Pharm CAT)": the space inside brackets goes, and a word the markup split
    is matched by `_similarity`."""
    text = " ".join(re.sub(r"<[^>]+>", "", html.unescape(html.unescape(title))).split())
    return re.sub(r"\s+([)\]},.;:!?])", r"\1", re.sub(r"([(\[{])\s+", r"\1", text))


def _title_of(client: httpx.Client, kind: str, value: str) -> tuple[str, Optional[str], str]:
    """("ok" | "dead" | "unknown", the title, why) for one identifier, by its own registry."""
    if kind == "doi":
        msg = _json_message(_get(client, f"https://api.crossref.org/works/{value}"))
        if msg is not None and (msg.get("title") or [""])[0]:
            return "ok", _fetched(msg["title"][0]), ""
        state, rec, why = _csl_record(client, value)
        return (state, _csl_title(rec) if rec else None, why) if state != "ok" or (rec and _csl_title(rec)) else \
            ("unknown", None, "the record has no title")
    if kind == "pmid":
        r = _get(client, EUTILS, db="pubmed", id=value, retmode="json", tool=NCBI_TOOL)
        if r is None or r.status_code != 200:
            return ("dead", None, f"PubMed answered HTTP {r.status_code}") if r is not None and \
                400 <= r.status_code < 500 else ("unknown", None, "PubMed did not answer")
        try:
            doc = r.json()["result"].get(value) or {}
        except (ValueError, KeyError, TypeError, AttributeError):
            return "unknown", None, "PubMed's answer does not parse"
        return ("ok", _fetched(doc["title"]), "") if doc.get("title") and "error" not in doc else \
            ("dead", None, "no such PMID")
    if kind == "arxiv":
        r = _get(client, "https://export.arxiv.org/api/query", id_list=value)
        if r is None or r.status_code != 200:
            return "unknown", None, "arXiv did not answer"
        entry = re.search(r"<entry>(.*?)</entry>", r.text, re.DOTALL)
        m = re.search(r"<title>(.*?)</title>", entry.group(1), re.DOTALL) if entry else None
        if not m or _arxiv_error(entry.group(1), m.group(1)):
            return "dead", None, "no such arXiv id"
        return "ok", " ".join(m.group(1).split()), ""
    return "unknown", None, f"no registry for {kind}"


def _check_other_id(client: httpx.Client, ref: Reference, other: str) -> dict[str, Optional[str]]:
    """A further identifier of the same entry: does it resolve, and to the same work as the first?"""
    kind, _, value = other.partition(":")
    state, title, why = _title_of(client, kind, value)
    same = None
    if state == "ok" and title:
        against = ref.resolved_title or ref.cited_title
        same = None if not against else str(_strict_title(title) == _strict_title(against)
                                            or _similarity(title, against) >= 0.6).lower()
    return {"id": other, "state": state, "title": title, "why": why, "same_work": same}


def _url_status(client: httpx.Client, url: str) -> str:
    """"ok HTTP n", "dead HTTP n", "blocked HTTP 403" or "unknown ...": HEAD, then GET when HEAD does not answer
    2xx or 3xx; the status only, redirects followed."""
    r = _head(client, url, follow=True)
    if r is None or not 200 <= r.status_code < 400:
        r = _get(client, url, follow=True)
    if r is None:
        return "unknown: no answer"
    if 200 <= r.status_code < 400:
        return f"ok HTTP {r.status_code}"
    if r.status_code in (401, 403):
        return f"blocked HTTP {r.status_code}"
    if r.status_code in (405, 429) or r.status_code >= 500:  # 405: the server refuses the method, as in
        return f"unknown: HTTP {r.status_code}"  # check_availability.py; never read as a dead link
    return f"dead HTTP {r.status_code}"


def _record_source(ref: Reference) -> str:
    if ref.doi and not ARXIV_DOI_RE.match(ref.doi):
        return "DataCite" if any(n.startswith("DataCite") for n in ref.lookup_notes) else "Crossref"
    return "PubMed" if ref.pmid and not ref.arxiv else "arXiv"


def doi_url(doi: str) -> str:
    return f"https://doi.org/{doi}"


def identifier_url(ref: Reference) -> Optional[str]:
    """A link the authors can open for the entry's identifier: doi.org, PubMed or arXiv."""
    if ref.doi and not ARXIV_DOI_RE.match(ref.doi):
        return doi_url(ref.doi)
    if ref.pmid:
        return f"https://pubmed.ncbi.nlm.nih.gov/{ref.pmid}/"
    if ref.arxiv:
        return f"https://arxiv.org/abs/{ref.arxiv}"
    return doi_url(ref.doi) if ref.doi else None


def _identifier_phrase(ref: Reference) -> str:
    kind = ("DOI" if ref.doi and not ARXIV_DOI_RE.match(ref.doi) else "PubMed ID" if ref.pmid
            else "arXiv id" if ref.arxiv else "identifier")
    url = identifier_url(ref)
    return f"the {kind} {url}" if url else f"the {kind}"


def _share(similarity: Optional[float]) -> str:
    """How much of a record's title appears in the entry, in words."""
    return f"{round(100 * (similarity or 0))}% of its title appears in the entry"


SOURCE_WORDS = {"crossref": "Crossref", "crossref (retraction-watch)": "Crossref, from Retraction Watch's records",
                "crossref (title)": "Crossref, from the title of the record", "europepmc": "Europe PMC",
                "pubmed": "PubMed", "arxiv:comment": "arXiv's comment field", "biorxiv:details": "bioRxiv",
                "medrxiv:details": "medRxiv", "crossref:is-preprint-of": "Crossref",
                "biorxiv:published": "bioRxiv", "medrxiv:published": "medRxiv", "arxiv:doi": "arXiv",
                "arxiv:journal_ref": "arXiv's journal reference", "crossref:title-search": "a Crossref title search"}


def source_words(source: Optional[str]) -> str:
    """'crossref+europepmc' as 'Crossref and Europe PMC'."""
    names = [SOURCE_WORDS.get(part, part) for part in (source or "").split("+") if part]
    return " and ".join(names) if names else "the registry"


NO_IDENTIFIER = "The entry carries no DOI, PubMed ID or arXiv id."
ID_KIND_WORDS = {"doi": "the DOI", "pmid": "the PubMed ID", "arxiv": "the arXiv id"}


def id_url(kind: str, value: str) -> str:
    """A link the authors can open for one identifier ("doi", "pmid", "arxiv"; anything else is its own URL)."""
    return {"doi": doi_url(value), "pmid": f"https://pubmed.ncbi.nlm.nih.gov/{value}/",
            "arxiv": f"https://arxiv.org/abs/{value}"}.get(kind, value)


VENUE_SKIP = {"of", "the", "and", "for", "in", "on", "de", "la", "et", "und", "der", "des", "du"}
# Identifiers and links carry years and digit runs ("fgene.2022.1000667", "s41467-019-11112-0") that are no
# year, volume or pages of the entry.
ENTRY_IDS_RE = re.compile(r"\bdoi:\s*\S+|https?://\S+|\b10\.\d{4,9}/\S+|\bPMID:?\s*\d+|\barXiv:\s*\S+", re.IGNORECASE)
# "28(8)" or "2019;10:3328": the entry gives a volume, so it cites a journal.
ENTRY_VOLUME_RE = re.compile(r"\b\d+\s*\(\s*[\w–-]+\s*\)|\b\d+\s*:\s*[A-Za-z]?\d+")
ENTRY_RANGE_RE = re.compile(r"\b\d+\s*[-–]\s*\d+\b")


def _abbreviates(short: str, word: str) -> bool:
    """'natl' abbreviates 'national': the same first letter, then the short form's letters in order."""
    if not short or not word or short[0] != word[0] or len(short) > len(word):
        return False
    rest = iter(word[1:])
    return all(c in rest for c in short[1:])


def _venue_named(entry: str, venue: str) -> bool:
    """Whether a folded entry names a journal: in full or abbreviated word by word (Nat Commun, Proc Natl Acad
    Sci U S A), by the opening words of a long name (at least three, and half), or by its initials (NEJM, PNAS).
    An initial alone never names one: "N" in an author's name is not Nature."""
    words = [w for w in _fold(venue).split() if w not in VENUE_SKIP]
    if not words:
        return False
    tokens = [t for t in entry.split() if t not in VENUE_SKIP]
    initials = "".join(w[0] for w in words)
    if len(words) > 2 and any(len(t) >= 3 and (t == initials or len(t) >= 4 and initials.startswith(t))
                              for t in tokens):
        return True
    need = len(words) if len(words) <= 3 else max(3, (len(words) + 1) // 2)
    for i in range(len(tokens)):
        k = 0
        while k < len(words) and i + k < len(tokens) and (
                _abbreviates(tokens[i + k], words[k]) or _abbreviates(words[k], tokens[i + k])):
            k += 1
        run = tokens[i:i + k]
        if k >= need and sum(len(t) > 1 for t in run) >= max(1, (k + 1) // 2):
            return True
    return False


def _first_page(pages: Optional[str]) -> Optional[str]:
    """The first page, or an article number ("e1234"); none for an article identifier a registry puts in its pages
    field ("s13742-015-0047-8", BioMed Central's), which is no page and would differ from every entry."""
    if pages and len(re.findall(r"[-–]+", pages)) >= 2:  # "1--10" is one range; "s1-015-0047-8" no page
        return None
    found = re.match(r"\s*([A-Za-z]?\d+)", pages or "")
    return found.group(1).lower() if found else None


def _record_conflicts(ref: Reference) -> list[str]:
    """Where the entry disagrees with its record (by identifier, or a title search's best match): journal,
    year, volume, first page or article number.

    A real but loosely cited work disagrees in one place (an abbreviated journal, a print year); a record that
    differs in two or more is a different work, and the entry may cite a paper that does not exist. A BibTeX
    entry is compared field by field. A text entry is compared where it gives the detail: its journal only when
    it also gives a volume or pages, so an entry that names no journal is not called a different one."""
    out = []
    record_years = {int(y) for y in [ref.resolved_year, *ref._record_years] if y and str(y).isdigit()}
    locators = {x for x in (_first_page(ref.resolved_pages), (ref._article_number or "").lower() or None) if x}
    if ref._cited:
        cited = ref._cited
        journal = _fold(cited.get("journal", ""))
        if journal and ref.resolved_venues and not any(_venue_named(journal, v) for v in ref.resolved_venues):
            out.append(f"journal (the record is in {ref.resolved_venues[0]})")
        years = {int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b", cited.get("year", ""))}
        if record_years and years and all(abs(r - y) > 1 for r in record_years for y in years):
            out.append(f"year (the record is from {ref.resolved_year or min(record_years)})")
        volume = cited.get("volume", "").strip().lower()
        if ref.resolved_volume and volume and volume != ref.resolved_volume.strip().lower():
            out.append(f"volume (the record's is {ref.resolved_volume})")
        first = _first_page(cited.get("pages"))
        if locators and first and first not in locators:
            out.append(f"pages (the record's are {ref.resolved_pages})")
        return out
    text = ENTRY_IDS_RE.sub(" ", ref.text)
    entry = _fold(text)
    gives_volume, gives_range = bool(ENTRY_VOLUME_RE.search(text)), bool(ENTRY_RANGE_RE.search(text))
    if ref.resolved_venues and (gives_volume or gives_range) \
            and not any(_venue_named(entry, v) for v in ref.resolved_venues):
        out.append(f"journal (the record is in {ref.resolved_venues[0]})")
    years = {int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b", text)}
    if record_years and years and all(abs(r - y) > 1 for r in record_years for y in years):
        out.append(f"year (the record is from {ref.resolved_year or min(record_years)})")
    volume = ref.resolved_volume
    if volume and gives_volume and not re.search(rf"\b{re.escape(volume)}\b", text):
        out.append(f"volume (the record's is {volume})")
    # The locator after the volume ("10:3328", "28(8), 1063"), else a page range anywhere in the entry.
    after = re.search(rf"\b{re.escape(volume)}\s*(?:\(\s*[\w–-]+\s*\))?\s*[:,]\s*([A-Za-z]?\d+)", text) if volume else None
    if locators and (after.group(1).lower() not in locators if after else
                     gives_range and not any(re.search(rf"\b{re.escape(x)}\b", text, re.IGNORECASE) for x in locators)):
        out.append(f"pages (the record's are {ref.resolved_pages})")
    return out


def _second_view(ref: Reference) -> Optional[Reference]:
    """The entry with the second registry's record in place of the first, to compare the entry with it."""
    rec = ref._second
    if not rec:
        return None
    other = ref.model_copy()
    other.resolved_title = rec.get("title") or ref.resolved_title
    other.resolved_authors, other.author_notes, other.author_check = list(rec.get("authors") or []), [], "not_compared"
    other.resolved_venues, other.resolved_volume, other.resolved_pages = (list(rec.get("venues") or []),
                                                                         rec.get("volume"), rec.get("pages"))
    years = list(rec.get("years") or [])
    other.resolved_year = years[0] if years else None
    other._record_years, other._article_number = years[1:], None
    return other


def _field_confirmation(ref: Reference, conflict: str) -> str:
    """For one detail where the entry differs from its record ("year (the record is from 2018)"): agreed when the
    second registry's record gives the first record's value, sources-disagree when it gives another (the entry's,
    say), one-source when there is no second record or it lacks the detail."""
    other = _second_view(ref)
    kind = conflict.split(" ", 1)[0]
    if other is None:
        return "one-source"
    has = {"journal": bool(other.resolved_venues), "year": bool(other.resolved_year), "volume": bool(other.resolved_volume),
           "pages": bool(other.resolved_pages)}.get(kind, False)
    if not has:
        return "one-source"
    first_years = {int(y) for y in [ref.resolved_year, *ref._record_years] if y and str(y).isdigit()}
    second_years = {int(y) for y in [other.resolved_year, *other._record_years] if y and str(y).isdigit()}
    same = {"journal": any(_venue_named(_fold(a), b) or _venue_named(_fold(b), a)
                           for a in ref.resolved_venues for b in other.resolved_venues),
            "year": any(abs(a - b) <= 1 for a in first_years for b in second_years),
            "volume": (ref.resolved_volume or "").strip().lower() == (other.resolved_volume or "").strip().lower(),
            "pages": _first_page(ref.resolved_pages) == _first_page(other.resolved_pages)}[kind]
    still = any(c.split(" ", 1)[0] == kind for c in _record_conflicts(other))
    return "agreed" if same and still else "sources-disagree"


def _author_confirmation(ref: Reference) -> str:
    """The entry's author list against the second registry's: agreed when it differs from that record too,
    sources-disagree when that record lists the authors as the entry does."""
    other = _second_view(ref)
    if other is None or not other.resolved_authors:
        return "one-source"
    _compare_authors(other, ref.second_source or "Europe PMC")
    return {"differs": "agreed", "consistent": "sources-disagree"}.get(other.author_check, "one-source")


def _title_confirmation(ref: Reference) -> str:
    title = (ref._second or {}).get("title")
    if not title:
        return "one-source"
    if _strict_title(title) == _strict_title(ref.resolved_title or ""):
        return "agreed"
    return "sources-disagree" if _strict_title(title) == _strict_title(ref.cited_title or "") else "one-source"


REPAIR_SENTENCE = {
    "agreed": " {second} gives the same as the record, so two registries agree.",
    "sources-disagree": " {second} gives what the entry gives, so the registries disagree: the entry stays as it is, "
                        "counted as unverified.",
    "one-source": "",
}
REPAIR_ACTION = {
    "agreed": "Correct the entry from the record (two registries agree): a metadata repair with one right answer.",
    "one-source": "A suggested repair: correct the entry from the record once a second source (PubMed, Europe PMC or "
                  "the publisher's page) gives the same; until then the entry keeps its text.",
    "sources-disagree": "Leave the entry as it is and count it as unverified: the registries disagree, and a saved "
                        "copy of the publisher's page is never needed for metadata.",
}


CUT_LIST_REPAIR = (" The entry lists only some of the authors, so only the names it gives are corrected, in their "
                   "place; the shortened list stays shortened.")


SHORTENED_SHARE = 0.5  # most of the entries whose record has more authors than the style keeps


def shortened_style(refs: list[Reference]) -> Optional[Finding]:
    """When most entries cut their author lists the same way (the first N authors, with or without "et al."), that
    is the list's style, said once: the entries cut that way are no longer offered an author repair each."""
    cut = [r for r in refs if r._shortened]
    if len(cut) < 3:
        return None
    counts = Counter(r._shortened for r in cut)
    (keep, et_al), n = counts.most_common(1)[0]
    longer = [r for r in refs if r.author_check != "not_compared" and len(r.resolved_authors) > keep]
    if n < 3 or n < SHORTENED_SHARE * len(longer):
        return None
    styled = [r for r in cut if r._shortened == (keep, et_al)]
    for r in styled:
        r.author_check, r.author_notes, r.author_severity = "consistent", [], None
        r.lookup_notes.append(f"The entry keeps the first {keep} author{'s' if keep > 1 else ''}, the reference "
                              "list's style.")
    how = (f"names the first {keep} author{'s' if keep > 1 else ''} and then 'et al.'" if et_al else
           f"names at most {keep} author{'s' if keep > 1 else ''}, without 'et al.'")
    return Finding(check="references", severity=Severity.info, section="References",
                   message=f"The reference list shortens author lists the same way: {len(styled)} of the "
                           f"{len(longer)} entries whose record has more authors {how}. That is read as the list's "
                           "style, so those entries are offered no author repair.",
                   why="A journal's reference style decides how many authors to list; it is not an error per entry.",
                   suggestion="Check the chosen journal's reference style once" + (
                       "; most styles that shorten a list write 'et al.' after the names kept." if not et_al else "."))


def _web_source(ref: Reference) -> bool:
    """An entry that gives a link and no DOI, PubMed ID or arXiv id, and no volume or page range: a web page, a press
    release, software or a dataset. Such a work usually has no DOI, so lacking one is no defect and Crossref's
    nearest record (a different text) is no candidate; the link is what readers follow, and what is checked."""
    if not ref.url or ref.doi or ref.pmid or ref.arxiv or ref._cited:
        return False
    text = ENTRY_IDS_RE.sub(" ", INLINE_URL_RE.sub(" ", ref.text))
    return not (ENTRY_VOLUME_RE.search(text) or ENTRY_RANGE_RE.search(text))


def _reference_findings(refs: list[Reference], online: bool = False, unidentified: str = "strict") -> list[Finding]:
    """Findings per reference. `unidentified="strict"` (the default) never lets an entry with no identifier pass:
    a Crossref match is a candidate to confirm, at least minor; "lax" lets a close match fall to info."""
    out: list[Finding] = []
    style = shortened_style(refs) if online else None
    if style:
        out.append(style)

    def add(ref: Reference, severity: Severity, message: str, suggestion: str, why: str = "",
            stage: Stage = Stage.now, repair: str = "", kind: str = "") -> None:
        out.append(_ref_finding(ref, Finding(check="references", severity=severity, line=ref.line,
                                             excerpt=ref.text[:140], message=message, why=why,
                                             suggestion=suggestion, stage=stage.value, repair=repair,
                                             repair_kind=kind)))

    def repaired(ref: Reference, how: str) -> str:
        return REPAIR_SENTENCE[how].format(second=ref.second_source or "The second registry")

    for ref in refs:
        ident = _identifier_phrase(ref)
        if _web_source(ref):
            pass  # a web page, software or a dataset with only its link: checked by its link (below), never by a DOI
        elif ref.status == "unresolved":
            match = ref._title_match
            if match and match["strong"]:
                add(ref, Severity.major,
                    f"{ident[0].upper()}{ident[1:]} does not resolve. Crossref holds a record with this title: "
                    f"{doi_url(match['doi'])}, “{match['title']}”, with the same first author "
                    f"({_share(match['similarity'])}).",
                    why="Readers and editors who follow the identifier reach nothing.",
                    suggestion="A mistyped identifier is the usual cause: compare that record with the entry (authors, "
                               "year, journal), then correct the identifier.")
            else:
                if match:
                    found = (f"; Crossref's closest title match is a different work: {doi_url(match['doi'])}, "
                             f"“{match['title']}” ({_share(match['similarity'])}; its first author "
                             f"{'is' if match['first_author_shared'] else 'is not'} in the entry)")
                elif any("title search did not answer" in n for n in ref.lookup_notes):
                    found = ", and the Crossref title search did not answer"
                else:
                    found = ", and the Crossref title search found no close record"
                add(ref, Severity.blocker, f"{ident[0].upper()}{ident[1:]} does not resolve{found}.",
                    why="A reference that no one can trace is grounds for a desk rejection at several journals.",
                    suggestion="A typo in the identifier is the usual cause. Find the work by title, journal, volume "
                               "and pages and correct the entry.")
        elif ref.status == "retracted":
            notice = f", notice {doi_url(ref.retraction_notice)}" if ref.retraction_notice else ""
            add(ref, Severity.blocker,
                f"The cited work is marked as retracted (found by {source_words(ref.retraction_source)}{notice}).",
                why="A retracted work cannot carry a claim as evidence.",
                suggestion="Drop it, or cite it explicitly as retracted if the retraction is the point.")
        elif ref.status == "concern":
            add(ref, Severity.major, f"The cited work carries an expression of concern (found by "
                                     f"{source_words(ref.retraction_source)}).",
                why="The publisher has flagged doubts about its results.",
                suggestion="Say so where it is cited, or support the claim with other work.")
        elif ref.status == "mismatch":
            details = []
            if (ref.title_similarity or 0) < 0.6:
                details.append(f"only {_share(ref.title_similarity)}")
            if ref.first_author_found is False:
                details.append("the record's first author is not in the entry")
            notice = (f" That record is marked {'as retracted' if ref.retraction == 'retracted' else 'with an expression of concern'}"
                      f" ({source_words(ref.retraction_source)})." if ref.retraction in ("retracted", "concern") else "")
            add(ref, Severity.major,
                f"{ident[0].upper()}{ident[1:]} leads to a different work: “{ref.resolved_title}” by "
                f"{ref.resolved_first_author or 'an unnamed author'}"
                + (f" ({' and '.join(details)})" if details else "") + "." + notice,
                why="Readers who follow the identifier reach the wrong paper.",
                suggestion="Correct the identifier or the citation text, and check the authors and year too.")
        elif ref.status == "lookup_failed":
            add(ref, Severity.info,
                "This entry could not be checked: the registry did not answer, so neither its identity nor its "
                "retraction status is known. " + " ".join(ref.lookup_notes),
                suggestion="Run the check again later, or open the record by hand. A failed lookup is not evidence "
                           "that the reference is wrong.")
        elif ref.status == "no_identifier":
            weak = (ref.title_similarity or 0) < 0.6
            best = (f"Crossref's best match is {doi_url(ref.doi)}, “{ref.resolved_title}” ({_share(ref.title_similarity)})"
                    if ref.resolved_title and ref.doi else "")
            # A title or author match that hides another journal, volume and pages: the entry names a work no one published.
            conflicts = _record_conflicts(ref) if best and not (weak and not ref.first_author_found) else []
            if len(conflicts) >= 2:
                add(ref, Severity.major,
                    f"The entry carries no DOI, PubMed ID or arXiv id, and the closest published record is a different "
                    f"work: {best} differs from the entry in its {', '.join(conflicts)}. No record matching this "
                    f"entry was found, so it may combine details of several papers or cite one that does not exist.",
                    why="A reference that matches no published work cannot support the claim it is cited for.",
                    suggestion="Find the work the sentence relies on by its title, journal, volume and pages, cite it with its "
                               "identifier, or remove the entry.")
            elif weak and not ref.first_author_found:
                add(ref, Severity.major,
                    "The entry carries no DOI, PubMed ID or arXiv id, and Crossref holds no close match for it"
                    + (f" (the best, {doi_url(ref.doi)}, “{ref.resolved_title}”, is a different work)"
                       if best else "") + ". It is unverified, which is not evidence that the work does not exist.",
                    why="Software, web pages, reports and new works are often missing from Crossref, but a reference "
                        "nobody can find cannot support a claim.",
                    suggestion="Search PubMed, the publisher or the project page by title, journal, volume and pages, "
                               "and add the identifier if the work has one.")
            elif weak:
                add(ref, Severity.minor,
                    f"The entry carries no DOI, PubMed ID or arXiv id. {best}, with the same first author, so the "
                    f"entry's title is probably shortened or altered.",
                    why="A title that differs from the published one makes the work hard to find.",
                    suggestion="Use the title as published, and add the identifier.")
            else:
                strict = unidentified == "strict"
                candidate = (" It stays a candidate until someone confirms it is the work cited: a search match is "
                             "not a verification." if strict and best else "")
                add(ref, Severity.minor if strict else Severity.info,
                    "The entry carries no DOI, PubMed ID or arXiv id. " + (f"{best}." if best else "") + candidate,
                    why="An identifier lets readers find the work, and many journals' reference styles ask for one.",
                    suggestion="Add the identifier after confirming the title, authors and year.", stage=Stage.journal)
        elif ref.status == "not_checked" and not (ref.doi or ref.pmid or ref.arxiv):
            add(ref, Severity.minor, NO_IDENTIFIER,
                why="An identifier lets readers find the work, and many journals' reference styles ask for one.",
                suggestion="A run with the online lookups searches Crossref for it; add the identifier the work has.",
                stage=Stage.journal)
        # The identifier leads to the work the entry names; its journal, year, volume and pages should agree too.
        conflicts = _record_conflicts(ref) if ref.status in ("resolved", "retracted", "concern") \
            and ref.resolved_venues and not ref.is_preprint else []
        if conflicts:
            where = f"{ident[0].upper()}{ident[1:]} leads to “{ref.resolved_title}”, but the entry differs from that record in its "
            if len(conflicts) >= 2:
                titled = ("The title matches the record, so these details are wrong or come from another paper."
                          if ref.title_check != "no_title" else
                          "The entry gives no title to compare, so these details may be wrong or name another paper.")
                add(ref, Severity.major,
                    where + f"{', '.join(conflicts[:-1])} and {conflicts[-1]}. {titled}",
                    why="Readers who follow the citation details and readers who follow the identifier may reach "
                        "different papers.",
                    suggestion="Check which work the sentence relies on. If it is this record, copy its journal, year, "
                               "volume and pages; if the details name the work meant, correct the identifier.")
            else:
                # One detail that a registry settles is a correction to count, never a problem to lead with; it is
                # applied only when a second source agrees (registries carry errors too).
                how = _field_confirmation(ref, conflicts[0])
                add(ref, Severity.minor, where + f"{conflicts[0]}." + repaired(ref, how),
                    why="A wrong journal, year, volume or page makes the work harder to find from the citation, and "
                        "copy editors query it.",
                    suggestion=REPAIR_ACTION[how], stage=Stage.journal, repair=how,
                    kind=conflicts[0].split(" ", 1)[0])
        if ref.withdrawn:
            add(ref, Severity.major, f"The cited preprint has been withdrawn by its authors (recorded by "
                                     f"{source_words(ref.withdrawn_source)}).",
                why="Its authors no longer stand by it.",
                suggestion="Cite the version or work that replaces it, and keep it only to discuss the withdrawal.")
        pv = ref.published_version
        if pv is not None and pv.source in ("arxiv:comment", "crossref:title-search") \
                and ref.status not in ("unresolved", "mismatch"):
            said = f" The arXiv comment says “{pv.comment}”." if pv.comment else ""
            found = (f" Crossref holds a record with the same title and a shared author: "
                     f"{', '.join(x for x in (pv.venue, pv.year) if x)}, {doi_url(pv.doi)} "
                     f"({round(100 * (pv.title_similarity or 0))}% of the titles match)." if pv.doi else
                     " No Crossref record with the same title was found.")
            add(ref, Severity.minor,
                f"The cited preprint may have been published.{said}{found} A candidate to confirm: neither arXiv nor "
                f"Crossref links it to the preprint.",
                why="Numbers, methods and author lists can change between a preprint and its published version.",
                suggestion="Open the published record, check that it is the same work and still reports what you "
                           "cite, then cite it; keep the preprint if you need content the published version dropped.",
                stage=Stage.journal)
        elif pv is not None and ref.status not in ("unresolved", "mismatch"):
            where = ", ".join(x for x in (pv.venue, pv.year) if x) or "a journal"
            check = ""
            if pv.metadata_checked and (pv.title_similarity or 0) < 0.5 and not pv.shared_authors:
                check = " Its title and authors differ from the preprint's, so confirm the link before switching."
            elif pv.metadata_checked:
                check = (f" {round(100 * (pv.title_similarity or 0))}% of the published title matches the "
                         f"preprint's, and the two {'share' if pv.shared_authors else 'do not share'} authors.")
            if pv.retraction in ("retracted", "concern"):
                check += (" The published version is marked as retracted." if pv.retraction == "retracted" else
                          " The published version carries an expression of concern.")
            # The preprint's own record names the published version, and the published record matches it: two
            # sources, so citing it is a repair to count, once the numbers borrowed from the preprint still hold there.
            settled = pv.metadata_checked and pv.retraction not in ("retracted", "concern") and (
                (pv.title_similarity or 0) >= 0.5 or bool(pv.shared_authors))
            add(ref, Severity.minor,
                f"The cited preprint has been published in {where}" + (f", {doi_url(pv.doi)}" if pv.doi else "")
                + f" (recorded by {source_words(pv.source)})." + check,
                why="Numbers, methods and author lists can change between a preprint and its published version.",
                suggestion=("Cite the published version once each number the manuscript borrows from the preprint is "
                            "found in it; a number that changed is a finding to fix now. " if settled else
                            "Cite the published version after confirming it still reports what you cite. ")
                           + "Keep the preprint only if you need content the published version dropped.",
                stage=Stage.journal, repair="agreed" if settled else "", kind="published version" if settled else "")
        if ref.title_check == "differs" and ref.cited_title and ref.status not in ("unresolved", "mismatch"):
            a, b = _strict_title(ref.cited_title or ""), _strict_title(ref.resolved_title or "")
            tail = (" One is the other with a subtitle added or dropped." if a.startswith(b + " ")
                    or b.startswith(a + " ") else "")
            how = _title_confirmation(ref)
            add(ref, Severity.minor,
                f"The cited title, “{_fetched(_delatex(ref.cited_title or ''))}”, is close to the record's but not "
                f"the same: “{ref.resolved_title}”.{tail}" + repaired(ref, how),
                why="A title that differs from the published one makes the work harder to find.",
                suggestion=REPAIR_ACTION[how] + " Keep the journal's capitalisation style.",
                stage=Stage.journal, repair=how, kind="title")
        elif ref.title_check == "no_title" and ref.resolved_title:
            add(ref, Severity.minor,
                f"The entry has no title, so it could not be compared with the work its identifier names, "
                f"“{ref.resolved_title}”.",
                why="Without a title, nobody can tell from the entry whether the identifier names the work meant.",
                suggestion="Add the title from the record after checking it is the work you cite.")
        for other in ref.other_id_checks:
            kind, _, value = (other["id"] or "").partition(":")
            named = f"{ID_KIND_WORDS.get(kind, kind)} {id_url(kind, value)}"
            if other["state"] == "dead":
                add(ref, Severity.major, f"The entry also gives {named}, which does not resolve ({other['why']}).",
                    why="Readers who follow it reach nothing.",
                    suggestion="Correct it or remove it: every identifier an entry carries is followed.")
            elif other["state"] == "unknown":
                add(ref, Severity.info, f"The entry also gives {named}, which could not be checked ({other['why']}).",
                    suggestion="Run the check again later, or open it by hand.")
            elif other["same_work"] == "false":
                # A preprint and its published version often carry different titles.
                preprint = kind == "arxiv" or bool(ref.arxiv) or value.startswith("10.1101/") \
                    or (ref.doi or "").startswith("10.1101/")
                add(ref, Severity.minor if preprint else Severity.major,
                    f"The entry's identifiers name works with different titles: {named} is “{other['title']}”, and "
                    f"its first identifier is “{ref.resolved_title or ref.cited_title}”."
                    + (" They may be a preprint and its published version." if preprint else ""),
                    why="Readers who follow one of them may reach a different paper from the one cited.",
                    suggestion="Keep the identifier of the work you cite and remove the other, unless the two are "
                               "versions of one work and the entry means both.")
        if ref.url_status and not ref.url_status.startswith("ok"):
            state, _, detail = ref.url_status.partition(" ")
            state = state.rstrip(":")
            if state == "dead":
                add(ref, Severity.major, f"The entry's link {ref.url} does not answer ({detail}).",
                    why="Readers who follow it reach nothing.",
                    suggestion="Replace it with an archived or current link: a DOI, or a Software Heritage or Wayback "
                               "Machine snapshot.")
            elif state == "blocked":
                add(ref, Severity.info, f"The entry's link {ref.url} refuses automated access ({detail}), so it was "
                                        f"not checked.",
                    suggestion="Open it by hand to confirm that it still works.")
            else:
                add(ref, Severity.info, f"The entry's link {ref.url} could not be checked ({detail}).",
                    suggestion="Run the check again later, or open it by hand.")
        if any(n.startswith("The entry names no author") for n in ref.lookup_notes):
            add(ref, Severity.info,
                f"The entry names no author (no author field could be read), so its authors were not compared with "
                f"the record, which lists {len(ref.resolved_authors)}.",
                suggestion="Add the author list from the record, or check the entry's author field.")
        if ref.author_check == "differs" and ref.status not in ("unresolved", "mismatch") and ref._only_cut:
            # Stopping short is the reference style's choice: the record's full list is no correction to apply.
            add(ref, Severity.info,
                f"The entry names the first authors of the {_record_source(ref)} record and stops without 'et al.'. "
                + " ".join(ref.author_notes),
                suggestion="Add 'et al.' after the last author named, or list as many authors as the journal's "
                           "reference style asks. The names the entry gives agree with the record, so they stay.",
                stage=Stage.journal)
        elif ref.author_check == "differs" and ref.status not in ("unresolved", "mismatch"):
            # Settled from the registries, never handed to the authors: a list two registries agree on is a
            # counted repair; where they disagree it stays, counted as unverified.
            how = _author_confirmation(ref)
            add(ref, Severity(ref.author_severity or "minor"),
                f"The author list differs from the {_record_source(ref)} record. " + " ".join(ref.author_notes)
                + repaired(ref, how),
                suggestion=REPAIR_ACTION[how] + (CUT_LIST_REPAIR if ref._cut else "")
                + " Registries cut lists short and spell names differently (initials, "
                  "transliteration, particles), so this is a metadata repair, not evidence of fabrication.",
                stage=Stage.journal, repair=how, kind="author list")
    if online:
        archived = [r for r in refs if r.retraction == "not_covered"]
        if archived:
            named = ", ".join(doi_url(r.doi) for r in archived[:8]) + (f" and {len(archived) - 8} more"
                                                                    if len(archived) > 8 else "")
            out.append(Finding(check="references", severity=Severity.info, section="References",
                               message=f"{len(archived)} software or data "
                                       f"{'record was' if len(archived) == 1 else 'records were'} left out of the "
                                       f"retraction check ({named}): retraction registries cover papers, not "
                                       "DataCite's software and data records (Zenodo, figshare, Dryad).",
                               why="Nothing to fix; said once so the entries do not read as unchecked.",
                               suggestion="Nothing to do, unless one of them is a paper deposited there."))
        unchecked = [r for r in refs if r.retraction == "not_checked" and r.status not in ("unresolved", "not_checked")]
        if unchecked:
            named = [f"“{_quote(r.text, width=60)[0]}” (line {r.line})" for r in unchecked[:12]]
            more = f" and {len(unchecked) - 12} more" if len(unchecked) > 12 else ""
            out.append(Finding(check="references", severity=Severity.info, section="References",
                               message=f"The retraction status of {len(unchecked)} "
                                       f"{'entry' if len(unchecked) == 1 else 'entries'} could not be checked, so "
                                       f"{'it is' if len(unchecked) == 1 else 'they are'} not known to be clean: "
                                       + ", ".join(named) + more + ".",
                               why="No registry that records retractions covers them (arXiv, DataCite and entries "
                                   "without an identifier are not covered), or the lookup failed.",
                               suggestion="For any that carry the argument, check the publisher's page or the "
                                          "Retraction Watch database by hand."))
    return out


# --------------------------------------------------------------------------------------------------

GIT_AI_TRAILER = re.compile(r"^co-authored-by:.*\b(claude|gpt|chatgpt|openai|gemini|copilot|cursor|codex|"
                            r"anthropic|deepseek|qwen|mistral)\b", re.IGNORECASE | re.MULTILINE)


def _git_findings(path: Path) -> list[Finding]:
    """Commits touching the file whose message carries an AI co-author trailer."""
    try:
        run = subprocess.run(["git", "-C", str(path.parent), "log", "--format=%H%x00%B%x01", "--", path.name],
                             capture_output=True, text=True, encoding="utf-8", errors="replace")
    except OSError:  # no git on this machine
        run = subprocess.CompletedProcess([], 1, "", "")
    if run.returncode != 0:
        return [Finding(check="ai-use", severity=Severity.info, section=WHOLE_MANUSCRIPT,
                        message="The file is not in a git repository, so its commit messages were not checked.")]
    commits = [c for c in run.stdout.split("\x01") if c.strip()]
    ai = [c for c in commits if GIT_AI_TRAILER.search(c.split("\x00", 1)[-1])]
    if not ai:
        return []
    return [Finding(check="ai-use", severity=Severity.info, section=WHOLE_MANUSCRIPT,
                    message=f"{len(ai)} of {len(commits)} commits touching this file have an AI co-author trailer. "
                            "A trailer can mark automation (syncing comments, formatting), not writing.",
                    suggestion="Ask the authors what those commits changed; the disclosure follows their account.")]


# --- identifiers in the text and live figures (from cite-check) ----------------------------------------------

# A URL ends at whitespace, quotes (straight or curly), dashes and characters a URL never carries unencoded.
INLINE_URL_RE = re.compile(r"https?://[^\s<>\"'`{}\\|^“”‘’«»—–]+")
INLINE_DOI_RE = re.compile(r"\bdoi:\s*(10\.\d{4,9}/[^\s\"<>{}`]+)", re.IGNORECASE)
INLINE_ARXIV_RE = re.compile(r"\barXiv:\s*(\d{4}\.\d{4,5}(?:v\d+)?|[a-z-]+(?:\.[A-Z]{2})?/\d{7}(?:v\d+)?)",
                             re.IGNORECASE)
CLOSERS = {")": "(", "]": "[", "}": "{", ">": "<"}
FENCE_RE = re.compile(r"^\s*(```|~~~)")
VERBATIM_RE = re.compile(r"\\(begin|end)\{(verbatim|Verbatim|lstlisting|minted|comment)\*?\}")
NEW_BLOCK_RE = re.compile(r"^\s*(#|[-*+]\s|\d+[.)]\s|\||>|\\item|\\(sub)*section|\\paragraph)")
LIVE_NUMBER_RE = re.compile(r"(?<![\w.])\d+(?:[.,]\d+)*(?:%|[kM])?(?!\w)")
LIVE_CUE_RE = re.compile(r"\b(currently|as of|to date|so far|now|at present|at the time of writing)\b", re.IGNORECASE)
YEAR_RE = re.compile(r"\b(19|20)\d{2}\b")
SENTENCE_END_RE = re.compile(r"[.!?](?=\s|$)")


def _trim_id(s: str) -> str:
    """Strip trailing punctuation, and closers the identifier does not open itself."""
    while s:
        c = s[-1]
        if c in ".,;:!?'\"*_":
            s = s[:-1]
        elif c in CLOSERS and s.count(c) > s.count(CLOSERS[c]):
            s = s[:-1]
        else:
            break
    return s


def _inline_ids(line: str) -> list[tuple[str, str]]:
    # "[https://a](https://a)": a Markdown link whose text is its own URL ends where the text does.
    found = [classify_url(_trim_id(m.group(0).split("](", 1)[0])) for m in INLINE_URL_RE.finditer(line)]
    found += [("doi", _trim_id(m.group(1))) for m in INLINE_DOI_RE.finditer(line)]
    found += [("pmid", m.group(1)) for m in PMID_RE.finditer(line)]
    found += [("arxiv", m.group(1)) for m in INLINE_ARXIV_RE.finditer(line)]
    return [i for i in dict.fromkeys(found) if i[0] not in ("placeholder", "local")]


# Availability statements, as manuscript-reporting-check's check_availability.py finds them: a heading that is the
# label ("Data availability", "Availability and implementation"), or a paragraph that opens with it. Identifiers and
# links there are that script's to resolve (it knows archives, accessions and releases); this scan reads the rest.
_AVAIL_NOUN = r"(?:data|code|software|materials?|resources?)"
AVAILABILITY_LABEL = re.compile(
    rf"{_AVAIL_NOUN}(?:\s*(?:,|and|&)\s*(?:and\s+)?{_AVAIL_NOUN})*\s+(?:availability|accessibility|access|sharing|"
    rf"deposition)(?:\s+statement)?|availability\s+of\s+{_AVAIL_NOUN}(?:\s*(?:,|and|&)\s*(?:and\s+)?{_AVAIL_NOUN})*"
    r"|availability\s+and\s+(?:implementation|requirements)|accession\s+(?:numbers?|codes?)|key\s+resources\s+table",
    re.IGNORECASE)
AVAILABILITY_LEAD = re.compile(rf"^\s*(?:\*\*|__|\\textbf\{{|\\paragraph\*?\{{)?\s*(?:{AVAILABILITY_LABEL.pattern})"
                               r"\s*(?:\*\*|__|\})?\s*([:.])?", re.IGNORECASE)


def _heading_of(line: str) -> Optional[tuple[int, str]]:
    if m := MD_HEADING.match(line.strip()):
        return len(m.group(1)), m.group(2)
    if m := TEX_SECTION.match(line):
        return TEX_LEVELS[m.group(1)] + 1, m.group(2)
    return None


def availability_lines(lines: list[str]) -> set[int]:
    """The 1-based numbers of the lines inside availability statements."""
    out: set[int] = set()
    i = 0
    while i < len(lines):
        head = _heading_of(lines[i])
        title = re.sub(r"^\W*(?:\d+(?:\.\d+)*\.?\s*)?|\W*$", "", _heading_text(head[1])) if head else ""
        if head and AVAILABILITY_LABEL.fullmatch(title):
            end = i + 1
            while end < len(lines) and not ((nxt := _heading_of(lines[end])) and nxt[0] <= head[0]):
                end += 1
            out.update(range(i + 1, end + 1))
            i = end
            continue
        m = None if head else AVAILABILITY_LEAD.match(lines[i])
        if m and (m.group(1) or re.match(r"\s*(\*\*|__|\\textbf|\\paragraph)", lines[i])):
            end = i + 1
            while end < len(lines) and lines[end].strip() and not _heading_of(lines[end]):
                end += 1
            out.update(range(i + 1, end + 1))
            i = end
            continue
        i += 1
    return out


def _prose_lines(path: Path, text: str) -> list[tuple[int, str]]:
    """(line number, text) with code and comments blanked: what a reader reads as prose."""
    out, in_code, tex = [], False, path.suffix.lower() == ".tex"
    for n, line in enumerate((text if tex else _strip_comments(text)).splitlines(), 1):
        if tex:
            v = list(VERBATIM_RE.finditer(line))
            if v:
                in_code = v[-1].group(1) == "begin"  # a one-line \begin{verbatim}...\end{verbatim} closes itself
                out.append((n, ""))
                continue
            if in_code:
                out.append((n, ""))
                continue
            line = re.sub(r"\\verb\*?(\S)(.*?)\1", " ", line)
            line = re.sub(r"(?<!\\)%.*", "", line)
            line = re.sub(r"\\([_%&#~$])", r"\1", line)  # \url{a\_b}: the URL as the reader sees it
        else:
            if FENCE_RE.match(line):
                in_code = not in_code
                out.append((n, ""))
                continue
            if in_code:
                out.append((n, ""))
                continue
            line = re.sub(r"(`+)(.+?)\1", " ", re.sub(r"<!--.*?-->", " ", line))
        out.append((n, line))
    return out


# Numbered citations as Markdown and LaTeX exports write them: "[28]", "[[28]]", "[3, 5-7]", "<sup>4</sup>", "^4^".
CITATION_MARKS_RE = re.compile(r"\[\[?\s*\d+(?:\s*[-–,]\s*\d+)*\s*\]\]?(?:\([^)]*\))?|<sup>[\d,\s–-]+</sup>|"
                               r"\^[\d,–-]+\^")


# The authors' own measurement ("we have so far annotated 12 genomes", "our run currently takes 40 s"): the paper
# dates it, and the check is for borrowed figures that go stale.
OWN_RESULT_RE = re.compile(r"\b(?:we|our|us|this (?:study|paper|work|run|analysis|benchmark)|here)\b", re.IGNORECASE)


def _undated(lines: list[tuple[int, str]]) -> list[tuple[int, str]]:
    """(line, sentence head) for each sentence with a number and a live cue ("currently", "as of", "to date",
    "so far", "now", "at present", "at the time of writing") but no year: a live figure must say when."""
    blocks: list[list[tuple[int, str]]] = []
    cur: list[tuple[int, str]] = []
    for n, line in lines:
        if not line.strip() or NEW_BLOCK_RE.match(line):
            if cur:
                blocks.append(cur)
            cur = [(n, line)] if line.strip() else []
        else:
            cur.append((n, line))
    if cur:
        blocks.append(cur)
    hits = []
    for block in blocks:
        text, starts = "", []
        for n, line in block:
            starts.append((len(text), n))
            text += line.strip() + " "
        pos = 0
        for m in [*SENTENCE_END_RE.finditer(text), None]:
            end = m.end() if m else len(text)
            s = text[pos:end].strip()
            if s:
                body = CITATION_MARKS_RE.sub(" ", INLINE_URL_RE.sub(" ", s))  # "[[28]]" is a citation, no figure
                if LIVE_NUMBER_RE.search(body) and LIVE_CUE_RE.search(body) and not YEAR_RE.search(body) \
                        and not OWN_RESULT_RE.search(body):
                    lead = len(text[pos:end]) - len(text[pos:end].lstrip())
                    at = max(ln for off, ln in starts if off <= pos + lead)
                    head = " ".join(s.split())
                    hits.append((at, head if len(head) <= 80 else head[:79] + "…"))
            pos = end
    return hits


def _who_is_asked(refs: list[Reference], inline: list[InlineId], search_unidentified: bool) -> str:
    """One line before an online scan's requests: what is asked of whom."""
    urls = [i for i in inline if i.kind == "url"]
    unnamed = sum(not (r.doi or r.pmid or r.arxiv) for r in refs)
    parts = [f"the identifiers of {len(refs) - unnamed} references at Crossref, DataCite, Europe PMC, PubMed and arXiv"]
    if unnamed:
        parts.append(f"{unnamed} without one " + ("by their text at Crossref" if search_unidentified else "not at all"))
    if len(inline) > len(urls):
        parts.append(f"{len(inline) - len(urls)} identifiers in the text")
    if urls:
        parts.append(f"{len(urls)} links in the text, each opened at its own site")
    return "Looking up " + "; ".join(parts) + (". --no-links leaves the text's links and identifiers out." if inline else ".")


def resolve_inline(items: list[InlineId]) -> None:
    """Resolve each identifier in the text once; a URL by its status only."""
    with httpx.Client(timeout=20, headers={"User-Agent": USER_AGENT}) as client:
        for item in items:
            if item.kind == "url":
                status = _url_status(client, item.id)
                item.state = status.split(" ")[0].rstrip(":")
                item.detail = status.split(" ", 1)[1] if " " in status else ""
            else:
                item.state, item.title, item.detail = _title_of(client, item.kind, item.id)


def _inline_findings(items: list[InlineId]) -> list[Finding]:
    out = []
    for item in items:
        link = id_url(item.kind, item.id)
        named = f"the link {link}" if item.kind == "url" else f"{ID_KIND_WORDS[item.kind]} {link}"
        if item.state == "dead":
            out.append(Finding(check="references", severity=Severity.major, line=item.line, excerpt=item.id,
                               message=f"The text gives {named}, which does not resolve ({item.detail}).",
                               why="Readers who follow it reach nothing.",
                               suggestion="Correct it, or replace a dead link with an archived or current one."))
        elif item.state in ("unknown", "blocked"):
            out.append(Finding(check="references", severity=Severity.info, line=item.line, excerpt=item.id,
                               message=f"The text gives {named}, which could not be checked ({item.detail}).",
                               suggestion="Open it by hand to confirm that it works."))
    return out


def _undated_findings(prose: list[tuple[int, str]]) -> list[Finding]:
    return [Finding(check="undated", severity=Severity.minor, line=n, excerpt=head, stage=Stage.writing.value,
                    message=f"A figure said to be current carries no date: “{head}”.",
                    why="Counts like this change, and without a date a reader cannot tell when it was true.",
                    suggestion="Say when it was true (“as of October 2026”), or drop the “currently”.")
            for n, head in _undated(prose)]


_SURNAME = r"(?:(?:van|von|de|der|den|da|di|du|le|la|del)\s+)*[A-Z][A-Za-z\u00c0-\u024f'\u2019-]+"
_AUTHORS = (rf"{_SURNAME}(?:\s+et\s+al\.?|(?:,\s*{_SURNAME})*,?\s+(?:and|&)\s+{_SURNAME})?")
_YEAR = r"(?:19|20)\d{2}[a-z]?"
_WORK_ID = r"(?:arXiv:\s*\d{4}\.\d{4,5}(?:v\d+)?|doi:\s*10\.\d{4,9}/[^\s;,)]+)"
_NARRATIVE = re.compile(rf"(?<![\w-])({_AUTHORS})\s*\(\s*({_YEAR}|{_WORK_ID})\s*\)")
_IN_BRACKETS = re.compile(rf"^(?:e\.g\.,?\s*|see\s+(?:also\s+)?|cf\.\s*)?({_AUTHORS}),?\s+({_YEAR}|{_WORK_ID})$")
# Capitalised words that stand before a bracketed year without naming an author.
_NOT_AUTHORS = {"In", "From", "Since", "Until", "By", "The", "This", "Table", "Figure", "Fig", "Section", "Version",
                "January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
                "November", "December", "Spring", "Summer", "Autumn", "Fall", "Winter", "Release", "Edition"}


def prose_works(lines: list[str]) -> list[ProseWork]:
    """The works a text names by author and year (or an arXiv id or DOI beside the names), once each, in order:
    "Smith et al. (2024)", "Lee and Park (2021)", "(Clark, Martin & Mahowald, arXiv:2610.29162)", "(see Ono, 2019;
    Wu et al., 2020)". Read when a paper has no reference list, so that its sources can still be listed and checked."""
    found: dict[tuple[str, str], ProseWork] = {}

    def add(n: int, authors: str, when: str, line: str) -> None:
        authors = " ".join(authors.split())
        if authors.split()[0] in _NOT_AUTHORS:
            return
        year = when if re.fullmatch(_YEAR, when) else None
        ident = None if year else re.sub(r"^(arXiv|doi):\s*", lambda m: m.group(1) + ":", when)
        key = (authors.split()[0].lower(), (year or ident or "").lower())
        if key not in found:
            sentence = next((x for x in re.split(r"(?<=[.!?])\s+", line) if authors in " ".join(x.split())), line)
            found[key] = ProseWork(line=n, authors=authors, year=year, id=ident, sentence=" ".join(sentence.split())[:300])

    paragraphs: list[tuple[int, str]] = []  # a paragraph's first line and its text: a citation may wrap a line
    for n, line in enumerate(lines, start=1):
        if not line.strip() or line.lstrip().startswith(("#", "|", "```")):
            paragraphs.append((n + 1, ""))
        elif paragraphs and paragraphs[-1][1]:
            paragraphs[-1] = (paragraphs[-1][0], paragraphs[-1][1] + "\n" + line)
        else:
            paragraphs.append((n, line))
    for start, raw in paragraphs:
        text = raw.replace("\n", " ")  # same length, so a match's place gives its line
        at = lambda pos: start + raw.count("\n", 0, pos)  # noqa: E731
        for m in _NARRATIVE.finditer(text):
            add(at(m.start()), m.group(1), m.group(2), text)
        for bracket in re.finditer(r"\(([^()]*)\)", text):
            for part in bracket.group(1).split(";"):
                if m := _IN_BRACKETS.match(" ".join(part.split())):
                    add(at(bracket.start()), m.group(1), m.group(2), text)
    return sorted(found.values(), key=lambda w: w.line)


def prose_works_markdown(works: list[ProseWork], paper: str, inline: Optional[list[InlineId]] = None) -> str:
    """The works the text names as a reference list to complete: each entry's title is left for the authors to add
    (a lookup by names and year alone finds the wrong work too often), then the list is scanned on its own."""
    out = [f"# Works named in the text of {paper}", "",
           "The paper has no reference list. Each line is a work its text names; add the title (and the DOI or arXiv "
           "id where known) to each, then check the list with `scan.py THIS-FILE --references-only --online`. "
           "The sentence that names it follows each entry.", "", "## References", ""]
    for i, w in enumerate(works, start=1):
        bits = [w.authors, f"({w.year})" if w.year else "", "[TITLE]", w.id or ""]
        out.append(f"{i}. " + " ".join(b for b in bits if b) + ".")
        out.append(f"   <!-- line {w.line}: {w.sentence.replace('--', '-')} -->")
    # Identifiers and links written in the text: each opens its entry, with the record's title when a lookup gave one.
    for i, ident in enumerate(inline or [], start=len(works) + 1):
        shown = ident.id if ident.kind == "url" else f"{'arXiv' if ident.kind == 'arxiv' else ident.kind}:{ident.id}"
        out.append(f"{i}. {shown}" + (f" {ident.title}." if ident.title else " [AUTHORS. TITLE].")
                   + f" <!-- line {ident.line} -->")
    return "\n".join(out) + "\n"


def check_references(path: Path, online: bool, search_unidentified: bool,
                     sections: Optional[list[str]] = None, unidentified: str = "strict",
                     earlier: Optional[dict] = None, open_links: bool = True) -> ReferenceReport:
    """Identity and citation consistency only, shared by focused checks and full audits."""
    _ASKED.clear()  # one run, one cache: never an answer from an earlier run in the same process
    _WAITED.clear()
    raw = path.read_text(encoding="utf-8")
    text = _strip_comments(raw)
    lines = _lines(text)
    sections = sections if sections is not None else section_index(lines)
    ref_start = _reference_start(lines)
    findings: list[Finding] = []
    refs: list[Reference] = []
    inline: list[InlineId] = []
    bibliography_only = path.suffix.lower() == ".bib"
    bibs = [path] if bibliography_only else _bib_files(text, path.parent) if path.suffix.lower() == ".tex" else []
    if bibs:
        keyed = []
        for bib in bibs:
            errors: list[tuple[int, str, bool]] = []
            keyed += _bib_references(bib, errors)
            for line_no, why, kept in errors:
                if kept:
                    findings.append(Finding(check="references", severity=Severity.minor, line=line_no,
                                            section=bib.name, stage=Stage.writing.value,
                                            message=f"A BibTeX entry in {bib.name} stops parsing partway ({why}). The "
                                                    f"fields before that point were read and checked; the rest of the "
                                                    f"entry was not.",
                                            why="BibTeX skips the same fields, so they may be missing from the PDF "
                                                "too. A line starting with % inside an entry is not a comment there.",
                                            suggestion="Fix or remove the field it names, then run the check again."))
                    continue
                findings.append(Finding(check="references", severity=Severity.major, line=line_no,
                                        section=bib.name, stage=Stage.writing.value,
                                        message=f"A BibTeX entry in {bib.name} does not parse ({why}), so it was not "
                                                f"read or checked; the entries after it may be missing too.",
                                        why="An entry that cannot be read cannot be checked, and BibTeX may drop it "
                                            "from the PDF.",
                                        suggestion="Fix the entry's braces, quotes or commas, then run the check again."))
        refs = [r for _, r in keyed]
        if not bibliography_only:
            findings += _cite_key_findings(lines, {k for k, _ in keyed})
    if not bibliography_only:
        lists = _reference_lists(lines, ref_start)
        colon_links: list[tuple[int, re.Match]] = []
        in_lists: set[int] = set()
        for number, (begin, end, label, entries) in enumerate(lists):
            in_lists.update(range(begin, end + 1))  # 1-based: the label line and the list's lines
            split = _split_entries(entries)
            for line_no, count in Counter(n for n, _ in split).items():
                if count > 1:
                    starts = [f"“{' '.join(e.split()[:4])}”" for n, e in split if n == line_no]
                    findings.append(Finding(check="references", severity=Severity.info, line=line_no,
                                            message=f"One paragraph holds {count} references. The scan split it where "
                                                    f"each reference starts, into entries beginning "
                                                    f"{_names_listed(starts, 10)}.",
                                            why="If the split is wrong, an entry can be reported as uncited, missing "
                                                "or garbled.",
                                            suggestion="Check that these are the references the paragraph holds, put "
                                                       "each on its own line, and move any lead-in ('Added in the "
                                                       "revision:') out of the list.", stage=Stage.writing.value))
            if number:
                findings.append(Finding(check="references", severity=Severity.info, line=begin,
                                        excerpt=label.strip("*# "),
                                        message=f"A further reference list, “{label.strip('*# ')}” ({len(split)} "
                                                f"entries), was checked with the main one, and the text after the main "
                                                f"list was read for citations.",
                                        suggestion="Nothing to change, unless this list should not be read as "
                                                   "references.", stage=Stage.writing.value))
            for line_no, entry in split:
                doi = DOI_RE.search(entry)
                pmid = PMID_RE.search(entry)
                arxiv = ARXIV_RE.search(entry)
                # A data or software citation often gives only a link (a repository, a Zenodo record page): it is
                # checked by its status online, as a BibTeX url field is.
                links = [classify_url(_trim_id(m.group(0).split("](", 1)[0])) for m in INLINE_URL_RE.finditer(entry)]
                if colon := DOI_COLON_LINK.search(entry):
                    colon_links.append((line_no, colon))
                ref = Reference(line=line_no, text=entry, doi=doi.group(1).rstrip(".") if doi else None,
                                pmid=pmid.group(1) if pmid else None, arxiv=_arxiv_id(arxiv),
                                url=next((value for kind, value in links if kind == "url"), None))
                ref._list = sections[begin - 1] if begin <= len(sections) else None
                refs.append(ref)
        if colon_links:  # one finding for the slip, however many entries repeat it
            first_line, first = colon_links[0]
            many = len(colon_links)
            findings.append(Finding(
                check="references", severity=Severity.minor, line=first_line, excerpt=first.group(0),
                stage=Stage.writing.value,
                message=(f"{many} DOI links are" if many > 1 else "A DOI link is") + " written “doi.org:” with a colon "
                        "instead of “doi.org/”, so " + ("they open" if many > 1 else "it opens") + " nothing.",
                why="Readers and the journal's reference checks follow the links.",
                suggestion=f"Replace “doi.org:” with “doi.org/” in every link, for example https://doi.org/{first.group(1)}."))
        # What follows the last list up to the next heading (working notes appended after the References) is
        # neither a reference nor a citation: said once, and left out of both.
        after = set()
        if lists:
            last = max(end for _, end, _, _ in lists)
            for i in range(last + 1, len(lines) + 1):
                here = lines[i - 1].strip()
                if HEADING.match(here) or RUN_IN_HEADING.match(here) or here.startswith("|"):
                    break  # a supplement's next section: its citations are read
                if lines[i - 1].strip():
                    after.add(i)
        if after:
            first_after = min(after)
            findings.append(Finding(check="references", severity=Severity.info, line=first_after,
                                    excerpt=lines[first_after - 1].strip()[:80], stage=Stage.writing.value,
                                    message=f"{len(after)} line(s) after the reference list, before any heading, are "
                                            "no references; the scan read them neither as entries nor as citations.",
                                    why="Working notes left after the References reach the journal with the paper.",
                                    suggestion="Remove the notes before submission, or give them a heading of their own."))
            in_lists |= after
        # Citations are read everywhere outside the lists: the body, and a supplement after the main list.
        cited_text = [(i, line) for i, line in enumerate(lines, start=1) if i not in in_lists]
        findings += _citation_consistency(cited_text, refs)
        prose = [(n, line) for n, line in _prose_lines(path, raw) if n not in in_lists]
        # Links in availability statements belong to manuscript-reporting-check's availability check.
        statements = availability_lines(lines)
        inline = [InlineId(line=n, kind=kind, id=ident, section=sections[n - 1] if n <= len(sections) else "")
                  for n, line in prose if n not in statements for kind, ident in _inline_ids(line)]
        findings += _undated_findings(prose)
    markers = [(n, m.group(0)) for n, line in enumerate(_lines(raw), start=1)
               for pattern in CITATION_PLACEHOLDERS for m in re.finditer(pattern, line, re.IGNORECASE)]
    if markers:  # the claims the authors marked as still needing their source, counted where they stand
        where = ", ".join(str(n) for n, _ in markers[:12]) + (", ..." if len(markers) > 12 else "")
        findings.append(Finding(check="citation-placeholders", severity=Severity.major, line=markers[0][0],
                                excerpt=markers[0][1], stage=Stage.now.value,
                                message=f"{len(markers)} claim(s) carry a citation placeholder "
                                        f"({markers[0][1]}), on line(s) {where}.",
                                why="Each marks a claim whose source is not given yet; readers and referees cannot "
                                    "check it.",
                                suggestion="Find each claim's source and cite it, or reword the claim so that it "
                                           "needs none; keep a marker until its source is in place."))
    works: list[ProseWork] = []
    if ref_start is None and not bibs:
        works = prose_works(lines)
        works_inline = len(inline)
        named = ", ".join(f"{w.authors} ({w.year or w.id})" for w in works[:8]) + (", ..." if len(works) > 8 else "")
        findings.append(Finding(check="references", severity=Severity.major, section=WHOLE_MANUSCRIPT,
                                message="No references heading (References or Bibliography) was found, so the "
                                        "references were not checked." + (
                                            f" The text holds {len(markers)} citation placeholder(s) instead."
                                            if markers else "") + (
                                            f" It names {len(works)} work(s) by author: {named}." if works else "") + (
                                            f" It gives {works_inline} identifier(s) or link(s) in the text."
                                            if works_inline else ""),
                                suggestion="Name the section 'References', or pass the .bib file separately." + (
                                    " To check the works the text names, write them as a list with --prose-works "
                                    "FILE, add each one's title, and scan that file with --references-only."
                                    if works or works_inline else "")))
    elif not refs:
        findings.append(Finding(check="references", severity=Severity.major, section="References",
                                message="No bibliography entries could be read, so the references were not checked.",
                                suggestion="Check how the bibliography is written, and read the entries by hand."))
    to_ask, inline_to_ask = carry_answers(refs, inline, earlier) if earlier else (refs, inline)
    if online and not open_links:  # --no-links: the reference list's identifiers only, no page of the text opened
        inline_to_ask = []
        for ref in to_ask:
            ref.url = None
    if online:
        typer.echo(_who_is_asked(to_ask, inline_to_ask, search_unidentified), err=True)
    if online and to_ask:
        resolve_references(to_ask, search_unidentified)
    findings += _reference_findings(refs, online, unidentified)
    if online and inline:
        if inline_to_ask:
            resolve_inline(inline_to_ask)
        findings += _inline_findings(inline)
    _place(findings, lines, sections)
    order = {s: i for i, s in enumerate(Severity)}
    findings.sort(key=lambda f: (order[f.severity], f.line or 0))
    return ReferenceReport(path=str(path), online=online, findings=findings, references=refs, inline_ids=inline,
                           prose_works=works, unanswered=unanswered_lookups(refs, inline) if online else [],
                           service_times=service_times() if online else [])


def scan(path: Path, online: bool, search_unidentified: bool, venue: Optional[str] = None,
         git: bool = False, final: bool = False, unidentified: str = "strict", earlier: Optional[dict] = None,
         open_links: bool = True) -> Report:
    VOCAB_SOURCES.update({"kobak2025_r>=2": _kobak_words(), "juzek_ward2025": JUZEK_WARD,
                          "wikipedia_aivocab": WIKIPEDIA_AIVOCAB})
    raw = path.read_text(encoding="utf-8")
    text = _strip_comments(raw)
    lines = _lines(text)
    sections = section_index(lines)
    text_lower = text.lower()
    ref_start = _reference_start(lines)
    body_lines = lines[: (ref_start or len(lines) + 1) - 1]

    leftover_why = "Editors and screening tools search for such leftovers, and one can be enough for a desk rejection."
    findings: list[Finding] = []
    findings += _scan_patterns(lines, CHATBOT_LEFTOVERS, "chatbot-leftover", Severity.blocker,
                               "The phrase '{match}' is text a chat interface produces, not part of a paper.",
                               "Delete the leftover text and re-read the passage around it.", why=leftover_why)
    # Placeholders are searched in the raw text too: an HTML-comment TODO still ships in the LaTeX.
    findings += _placeholder_findings(_lines(raw), why="Placeholders belong in a draft, but an editor reads one in a "
                                                       "submission as an unfinished manuscript.")
    findings += _scan_patterns(_lines(raw), CITATION_PLACEHOLDERS, "placeholder", Severity.major,
                               "The placeholder '{match}' marks a claim that has no source yet.",
                               "Find the source and cite it, or reword the claim so that it needs none.",
                               why="A claim without its source cannot be checked by readers or referees.",
                               stage=Stage.now.value)
    findings += _declaration_findings(text_lower)
    ai_marks = ledger_ai(raw, path)
    findings += _ai_use_findings(lines, text_lower, ref_start, bool(ai_marks))
    findings += _scan_patterns(body_lines, STOCK_PHRASES, "stock-phrase", Severity.minor,
                               "'{match}' is a stock phrase.", "Say the specific thing instead, or cut the phrase.",
                               why="Such phrases say little, and readers and screeners associate them with text "
                                   "written by a language model.")
    findings += _scan_patterns(lines, MARKUP_ARTIFACTS, "chatbot-leftover", Severity.blocker,
                               "'{match}' is markup a chat interface leaves in copied text; it usually stands where "
                               "a citation was.", "Delete it, and find the source the citation should name.",
                               flags=0, why=leftover_why, stage=Stage.now.value)
    findings += _scan_patterns(body_lines, TORTURED_PHRASES, "tortured-phrase", Severity.major,
                               "'{match}' is a garbled synonym of a standard term (a tortured phrase).",
                               "Use the standard term.",
                               why="Paraphrasing tools produce such phrases, and screeners search for them as a sign "
                                   "of paper mills.")
    findings += _scan_patterns(body_lines, FIRST_PERSON_SINGULAR, "first-person", Severity.info,
                               "'{match}' addresses the reader in the first person singular, as a chat reply would.",
                               "Rephrase, unless the paper has a single author.", flags=0,
                               why="A paper reports its results; chat text speaks to one reader.")
    findings += _scan_patterns(body_lines, OVERCLAIM, "overclaim", Severity.info,
                               "The word '{match}' claims more than many results can show.",
                               "Keep such a word only where the evidence in this paper supports it. Prefer "
                               "'rediscovery' for known answers, and drop 'first' or 'novel' unless a literature "
                               "search shows it.",
                               why="Editors and referees read such words as hype unless the paper's own evidence "
                                   "supports them.", keep=_overclaim_asserted)
    findings += _dashes(lines, ref_start)
    findings += _abstract_numbers(lines, ref_start)
    findings += _abstract_metric_dump(lines)
    findings += _percentages(body_lines)

    reference_report = check_references(path, online, search_unidentified, sections, unidentified, earlier, open_links)
    refs = reference_report.references
    # the full scan reports each citation placeholder on its own line already, so the count is the focused check's
    findings += [f for f in reference_report.findings if f.check != "citation-placeholders"]
    if git:
        findings += _git_findings(path.resolve())
    if ai_marks:
        findings.append(Finding(check="ai-use", severity=Severity.info, section=WHOLE_MANUSCRIPT,
                                message=f"{len(ai_marks)} revision markers (comments such as <!-- @rev ... -->) "
                                        f"name an AI as the reviser of a passage ({', '.join(sorted(set(ai_marks)))}).",
                                suggestion="Markers do not establish the kind of help. Use what the authors say they "
                                           "used and the chosen journal's rule and exemptions to decide whether a "
                                           "statement about AI use needs updating."))
    densities, top, n_words = _vocabulary("\n".join(body_lines))
    ing_tails = len(ING_TAIL_RE.findall("\n".join(body_lines)))
    if n_words and 1000 * ing_tails / n_words > 1.0:
        first_tail = next(((i, m) for i, l in enumerate(body_lines, start=1) if (m := ING_TAIL_RE.search(l))), None)
        tail = Finding(check="style", severity=Severity.minor, line=first_tail[0] if first_tail else None,
                       message=f"{ing_tails} sentences end in a clause that starts with a present participle "
                               f"(“, highlighting ...”); the first is quoted here.",
                       why="Language models write such tails several times as often as people do, and a tail "
                           "usually adds a claim without its evidence.",
                       suggestion="State the consequence as its own claim with its evidence, or cut it.")
        findings.append(_with_quote(tail, body_lines[first_tail[0] - 1], first_tail[1].start(), first_tail[1].end())
                        if first_tail else tail)
    span = _abstract_span(lines)
    abstract_words = _count_words("\n".join(lines[span[0]:span[1]])) if span else None
    body_count, count_rule = _venue_body(path, venue) or (n_words, None)
    findings += _venue_findings(lines, body_count, abstract_words, venue, text_lower,
                                _abstract_parts(lines[span[0]:span[1]]) if span else None, count_rule)
    if densities["kobak2025_r>=2"] > 3.0:
        findings.append(Finding(check="vocabulary", severity=Severity.minor, section=WHOLE_MANUSCRIPT,
                                message=f"Words whose use in papers rose sharply after chat assistants appeared "
                                        f"(Kobak et al. 2025) occur {densities['kobak2025_r>=2']} times per 1,000 "
                                        f"words; the most frequent are "
                                        f"{_names_listed([f'{w} ({c})' for w, c in top[:6]])}.",
                                why="It is a density, not proof of anything: writing in a second language and "
                                    "permitted language polishing raise it too.",
                                suggestion="Where one of these words stands in for a specific statement, use the "
                                           "specific word or a number."))
    seen: set[tuple[str, Optional[int], str]] = set()
    deduped: list[Finding] = []
    _place(findings, lines, sections)
    for f in findings:  # overlapping patterns ("TODO" inside "AUTHOR TODO") report a line once
        key = (f.check, f.line, f.stage)
        if f.check in ("chatbot-leftover", "placeholder") and key in seen:
            continue
        seen.add(key)
        deduped.append(f)
    findings = deduped
    order = {s: i for i, s in enumerate(Severity)}
    findings.sort(key=lambda f: (order[f.severity], f.line or 0))
    return Report(path=str(path), words=n_words, abstract_words=abstract_words, findings=findings, references=refs,
                  vocabulary_per_1000_words=densities, top_vocabulary=top, ing_tails=ing_tails, final=final,
                  inline_ids=reference_report.inline_ids, prose_works=reference_report.prose_works, unanswered=reference_report.unanswered,
                  service_times=reference_report.service_times)


def ref_unanswered(ref: Reference) -> list[str]:
    """What of one reference's lookups got no answer: its identifier, a further identifier, its url field."""
    out = []
    ident = ref.doi and f"doi:{ref.doi}" or ref.pmid and f"pmid:{ref.pmid}" or ref.arxiv and f"arXiv:{ref.arxiv}" or ""
    if ref.status == "lookup_failed":
        out.append(f"line {ref.line}: {ident or 'the entry'} ({' '.join(ref.lookup_notes) or 'no answer'})")
    out += [f"line {ref.line}: {c.get('id')} (a further identifier)" for c in ref.other_id_checks
            if c.get("state") == "unknown"]
    if ref.url_status and ref.url_status.startswith("unknown"):
        out.append(f"line {ref.line}: {ref.url} ({ref.url_status})")
    return out


def unanswered_lookups(references: list[Reference], inline: list[InlineId]) -> list[str]:
    """Each online lookup that got no answer, said so a person (or --retry-unanswered) can ask again."""
    return [u for r in references for u in ref_unanswered(r)] + [
        f"line {i.line}: {i.id} ({i.detail or 'no answer'})" for i in inline if i.state == "unknown"]


def carry_answers(refs: list[Reference], inline: list[InlineId], earlier: dict) -> tuple[list[Reference], list[InlineId]]:
    """Copy each answer an earlier run's JSON holds onto this run's entries (the same entry text, the same inline
    identifier) and return what is left to ask: the entries and identifiers it had no answer for, or did not have."""
    before = {(r.get("text"), r.get("line")): r for r in earlier.get("references") or [] if isinstance(r, dict)}
    by_text = {r.get("text"): r for r in earlier.get("references") or [] if isinstance(r, dict)}
    left: list[Reference] = []
    for ref in refs:
        old = before.get((ref.text, ref.line)) or by_text.get(ref.text)
        if old is None:
            left.append(ref)
            continue
        try:
            known = Reference.model_validate(old)
        except ValueError:
            left.append(ref)
            continue
        if known.status == "not_checked" or ref_unanswered(known):
            left.append(ref)
            continue
        for name in Reference.model_fields:
            if name not in ("line", "text"):
                setattr(ref, name, getattr(known, name))
    seen = {(i.get("kind"), i.get("id")): i for i in earlier.get("inline_ids") or [] if isinstance(i, dict)}
    rest: list[InlineId] = []
    for item in inline:
        old = seen.get((item.kind, item.id))
        if old and old.get("state") not in ("unknown", "not_checked", None):
            item.state, item.title, item.detail = old["state"], old.get("title"), old.get("detail", "")
        else:
            rest.append(item)
    return left, rest


def unchecked_lookups(references: list[Reference], inline: list[InlineId]) -> int:
    """Online lookups that did not answer: references, their further identifiers and url fields, and identifiers
    in the text. Any of them makes a run with no blocker exit 3, never 0."""
    return (sum(r.status == "lookup_failed" for r in references)
            + sum(c["state"] == "unknown" for r in references for c in r.other_id_checks)
            + sum(bool(r.url_status) and r.url_status.startswith("unknown") for r in references)
            + sum(i.state == "unknown" for i in inline))


# --------------------------------------------------------------------------------------------------
# Reports for the authors (references/author-priorities.md, "Writing for the authors"): grouped by when the work
# can be done, each finding in sentences that name its section and quote its text. The JSON keeps the fields.
# --------------------------------------------------------------------------------------------------

STAGE_TITLES = {Stage.now: "Fix now: the science and the evidence", Stage.writing: "Then the writing",
                Stage.journal: "Once you have chosen the journal",
                Stage.final: "Before submission, once the code is final"}
STAGE_INTROS = {Stage.final: "These are done once the code, data and results are final. They are not problems with "
                             "the current draft."}
SEVERITY_LEAD = {Severity.blocker: "Serious", Severity.major: "Important", Severity.minor: "Minor",
                 Severity.info: "To look at"}
SEVERITY_KEY = ("Within each group the most serious findings come first: “Serious” marks what could get the paper "
                "returned without review, “Important” what an editor or referee would object to, “Minor” style and "
                "calibration, and “To look at” what needs a human eye and may be fine.")
GROUP_SHOWN = 12  # occurrences listed under a repeated finding; the rest are counted by section
STATUS_WORDS = {
    "resolved": "found, with the title and first author of the entry",
    "mismatch": "the identifier leads to a different work",
    "unresolved": "the identifier does not resolve", "retracted": "found, and marked as retracted",
    "concern": "found, and it carries an expression of concern",
    "lookup_failed": "could not be checked, because the registry did not answer",
    "not_checked": "not looked up",
}
RETRACTION_WORDS = {"retracted": "marked as retracted", "concern": "an expression of concern",
                    "none_found": "none found", "not_checked": "not checked, so not known to be clean"}


def counted_findings(findings: list[Finding], final: bool) -> list[Finding]:
    """The findings a readiness verdict counts: end-stage items only when the authors are about to submit."""
    return [f for f in findings if final or f.stage != Stage.final.value]


def _sentence(text: str) -> str:
    text = " ".join(text.split())
    return text if not text or text[-1] in ".!?”" else text + "."


def _plural(n: int, one: str, many: Optional[str] = None) -> str:
    return f"{n} {one if n == 1 else many or one + 's'}"


# Emphasis and code marks of the manuscript's own Markdown: a quote cut short can leave one open, which would set the
# rest of the report in bold or code.
QUOTE_MARKUP = re.compile(r"\*\*|__|`|(?<![\w*])\*(?=[^\s*])|(?<=[^\s*])\*(?![\w*])")


def _marked_quote(f: Finding) -> str:
    """The quote in curly quotes without the manuscript's emphasis marks, with the part the finding is about in bold."""
    quote = f.quote
    a, b = f.quote_span or (0, 0)
    part = quote[a:b]
    a, b = a + len(part) - len(part.lstrip()), b - (len(part) - len(part.rstrip()))
    clean = [QUOTE_MARKUP.sub("", piece) for piece in (quote[:a], quote[a:b], quote[b:])] if b > a else \
        [QUOTE_MARKUP.sub("", quote), "", ""]
    middle = f"**{clean[1].strip()}**" if clean[1].strip() else ""
    return f"“{clean[0]}{middle}{clean[2]}”"


NUMBERED = re.compile(r"^(?P<number>(?:\d+(?:\.\d+)*|[IVX]+))[.)]?\s+(?P<title>\S.*)$")


# Headings read naturally after "the" ("in the Methods"); any other heading is quoted ("in the section “Speed”").
PLAIN_HEADINGS = re.compile(r"^(?:abstract|introduction|background|methods?|materials|results|discussion|conclusions?|"
                            r"references|bibliography|acknowledge?ments|funding|supplementary|appendix|limitations|"
                            r"data|code|availability|declarations?|author|competing|ethics)\b", re.IGNORECASE)


def _section_name(section: str) -> str:
    """'the Methods'; a numbered heading as 'section 2.1, Annotation Pipeline' (its parent is in the number); any
    other heading quoted, 'the section “Reproducing the analysis”'."""
    numbered = NUMBERED.match(section.split(", ")[-1]) if section != WHOLE_MANUSCRIPT else None
    if numbered:
        return f"section {numbered.group('number')}, {numbered.group('title')}"
    return f"the {section}" if PLAIN_HEADINGS.match(section) else f"the section “{section}”"


def _where(f: Finding) -> str:
    """'In the Methods (line 10)': the section, with the line in parentheses."""
    at = f" (line {f.line})" if f.line else ""
    section = f.section or WHOLE_MANUSCRIPT
    if section == FRONT_MATTER:
        return f"In the front matter, before the first heading{at}"
    if ".bib, entry " in section:
        bib, key = section.split(", entry ", 1)
        return f"In {bib}, entry {key}{at}"
    if section == WHOLE_MANUSCRIPT:
        return f"In the manuscript{at}"
    return f"In {_section_name(section)}{at}"


def _place_sentence(f: Finding) -> str:
    if not f.quote:
        return f"{_where(f)}." if f.line and f.section != WHOLE_MANUSCRIPT else ""
    quoted = _marked_quote(f)
    end = "" if f.quote.rstrip("*")[-1:] in ".!?" else "."
    if f.section and ".bib, entry " in f.section:
        bib, key = f.section.split(", entry ", 1)
        return f"The entry {key} in {bib}" + (f" (line {f.line})" if f.line else "") + f" gives {quoted}{end}"
    what = "the entry reads" if f._entry else "the manuscript reads"
    return f"{_where(f)}, {what} {quoted}{end}"


def _finding_lines(f: Finding) -> list[str]:
    parts = [_sentence(f.message), _place_sentence(f), _sentence(f.why), _sentence(f.suggestion)]
    return [f"- **{SEVERITY_LEAD[f.severity]}.** " + " ".join(p for p in parts if p)]


GROUP_MESSAGES = {
    ("chatbot-leftover", Stage.writing.value): "Text left over from a chat interface appears in {n} places.",
    ("chatbot-leftover", Stage.now.value): "Markup that chat interfaces leave in copied text appears in {n} places; "
                                           "it usually stands where a citation was.",
    ("placeholder", Stage.final.value): "Placeholders are still in the text in {n} places.",
    ("placeholder", Stage.now.value): "Placeholders mark {n} claims that have no source yet.",
    ("stock-phrase", Stage.writing.value): "Stock phrases appear in {n} places.",
    ("tortured-phrase", Stage.writing.value): "Garbled synonyms of standard terms (tortured phrases) appear in {n} "
                                              "places.",
    ("first-person", Stage.writing.value): "The first person singular addresses the reader, as a chat reply would, "
                                           "in {n} places.",
    ("overclaim", Stage.writing.value): "Words that claim more than many results can show appear in {n} places.",
    ("ai-use", Stage.final.value): "The text names AI tools or large language models in {n} places.",
}


def _group_message(f: Finding, n: int) -> Optional[str]:
    """The headline for several findings of one kind, or None when they are reported one by one."""
    if f.check == "citations" and "never cited" in f.message:
        return f"{n} entries of the reference list are never cited in the text."
    if f.check == "citations" and "has no bibliography entry" in f.message:
        return f"{n} in-text citations have no entry in the reference list with that surname and year."
    if f.check == "references" and f.message == NO_IDENTIFIER:
        return f"{n} entries carry no DOI, PubMed ID or arXiv id."
    if f.check == "citations" and "has no entry in the bibliography file" in f.message:
        return f"{n} citation keys have no entry in the bibliography file, so those references will be missing."
    template = GROUP_MESSAGES.get((f.check, f.stage))
    return template.format(n=n) if template else None


def _group_lines(group: list[Finding]) -> list[str]:
    first = group[0]
    parts = [_group_message(first, len(group)) or "", _sentence(first.why), _sentence(first.suggestion)]
    out = [f"- **{SEVERITY_LEAD[first.severity]}.** " + " ".join(p for p in parts if p)]
    for f in group[:GROUP_SHOWN]:
        out.append(f"  - {_where(f)}: {_marked_quote(f)}" if f.quote else f"  - {_where(f)}: {_sentence(f.message)}")
    rest = group[GROUP_SHOWN:]
    if rest:
        places = list(dict.fromkeys(_section_name((f.section or WHOLE_MANUSCRIPT).split(", ")[-1]) for f in rest))
        out.append(f"  - {len(rest)} more, in {_names_listed(places)}.")
    return out


def _clusters(findings: list[Finding]) -> list[list[Finding]]:
    """Findings in report order: by severity, then by place; repeats of one kind with one explanation together."""
    order = {s: i for i, s in enumerate(Severity)}
    clusters: dict[tuple, list[Finding]] = {}
    for f in findings:
        groupable = _group_message(f, 2) is not None
        key = (f.severity, f.check, f.why, f.suggestion, _group_message(f, 0)) if groupable else (id(f),)
        clusters.setdefault(key, []).append(f)
    out = [sorted(members, key=lambda f: f.line or 0) for members in clusters.values()]
    return sorted(out, key=lambda c: (order[c[0].severity], c[0].line or -1))  # whole-manuscript findings first


def _stage_lines(findings: list[Finding]) -> list[str]:
    """The findings under the four stage headings. Registry-settled repairs are counted after them instead."""
    out: list[str] = []
    for stage in Stage:
        members = [f for f in findings if (f.stage or Stage.now.value) == stage.value and not f.repair]
        if not members:
            continue
        out += [f"## {STAGE_TITLES[stage]}", ""]
        if stage in STAGE_INTROS:
            out += [STAGE_INTROS[stage], ""]
        for cluster in _clusters(members):
            out += _group_lines(cluster) if len(cluster) > 1 else _finding_lines(cluster[0])
        out.append("")
    return out


REPAIR_KIND_WORDS = {"journal": ("journal name", "journal names"), "year": ("year", "years"),
                     "volume": ("volume", "volumes"), "pages": ("page range", "page ranges"),
                     "title": ("shortened or altered title", "shortened or altered titles"),
                     "author list": ("author list", "author lists"),
                     "published version": ("preprint now published", "preprints now published")}


def _repair_lines(findings: list[Finding]) -> list[str]:
    """Registry-settled corrections, counted by kind and by how many sources settle them (author-priorities.md,
    "Do not ask about what needs no decision"); the itemised list is folded away, shown when asked for."""
    repairs = [f for f in findings if f.repair]
    if not repairs:
        return []
    kinds = Counter(f.repair_kind for f in repairs)
    counted = _names_listed([f"{n} {REPAIR_KIND_WORDS.get(k, (k, k + 's'))[0 if n == 1 else 1]}"
                             for k, n in kinds.most_common()], len(kinds))
    how = Counter(f.repair for f in repairs)
    parts = []
    if how["agreed"]:
        n = how["agreed"]
        parts.append(f"{n} {'is' if n == 1 else 'are'} confirmed by two sources and can be applied")
    if how["one-source"]:
        n = how["one-source"]
        parts.append(f"{n} {'rests' if n == 1 else 'rest'} on one registry record, so the entry keeps its text until a "
                     f"second source (PubMed, Europe PMC or the publisher's page) gives the same")
    if how["sources-disagree"]:
        parts.append(f"for {how['sources-disagree']} the registries disagree, so the entry stays as it is, counted as "
                     f"unverified")
    states = _names_listed(parts, len(parts))
    lead = (f"{_plural(len(repairs), 'reference detail differs', 'reference details differ')} from the registry "
            f"records and {'has' if len(repairs) == 1 else 'have'} one right answer, so "
            f"{'it is' if len(repairs) == 1 else 'they are'} counted here rather than listed as problems: {counted}. "
            f"{_sentence(states[:1].upper() + states[1:])}")
    if kinds["published version"]:
        lead += (" A preprint's published version is cited once the numbers the manuscript borrows from it are found "
                 "there; a number that changed is a problem to fix now.")
    out = ["## Corrected, or ready to apply", "", lead, "",
           "<details><summary>The corrections, one per entry</summary>", ""]
    for f in sorted(repairs, key=lambda f: f.line or 0):
        out.append(f"- {_sentence(f.message)} {_place_sentence(f) or _where(f) + '.'}")
    return out + ["", "</details>", ""]


def _entry_place(ref: Reference) -> str:
    if ref._bib_file:
        return f"{ref._bib_file}, entry {ref._bib_key}"
    return f"{ref._list or 'References'} (line {ref.line})"


def _reference_rows(refs: list[Reference]) -> list[str]:
    out = ["| Entry | Where | Link | What the check found | Retraction notices |", "|---|---|---|---|---|"]
    for ref in refs:
        entry = _quote(ref.text, width=90)[0]
        found = STATUS_WORDS.get(ref.status, ref.status)
        if ref.status == "resolved" and ref.first_author_found is False:
            found = "found, with the title of the entry"
        if ref.status == "no_identifier":
            fits = (ref.title_similarity or 0) >= 0.6 or ref.first_author_found
            found = ("no identifier, and Crossref's closest record is a different work" if fits and len(_record_conflicts(ref)) >= 2 else
                     "no identifier, and Crossref's best match fits" if (ref.title_similarity or 0) >= 0.6 else
                     "no identifier, and no close match in Crossref")
        notes = []
        if ref.status != "no_identifier" and ref.title_similarity is not None:
            notes.append(f"title {ref.title_similarity:.0%} like the record's")
        if ref.published_version:
            pv = ref.published_version
            notes.append(f"published since, {doi_url(pv.doi)}" if pv.doi else f"published since, in {pv.venue}")
        if ref.withdrawn:
            notes.append("withdrawn by its authors")
        if ref.author_check == "differs":
            notes.append("the author list differs from the record")
        found = "; ".join([found] + notes)
        retraction = RETRACTION_WORDS.get(ref.retraction, ref.retraction)
        if ref.retraction_source and ref.retraction != "not_checked":
            retraction += f" ({source_words(ref.retraction_source)})"
        cells = [entry, _entry_place(ref), identifier_url(ref) or "no identifier", found, retraction]
        out.append("| " + " | ".join(c.replace("|", "\\|").replace("\n", " ") for c in cells) + " |")
    return out


def _retraction_coverage(refs: list[Reference]) -> str:
    states = Counter(ref.retraction for ref in refs)
    parts = [f"{_plural(states['retracted'], 'entry is', 'entries are')} marked as retracted" if states["retracted"]
             else "", f"{_plural(states['concern'], 'entry carries', 'entries carry')} an expression of concern"
             if states["concern"] else "",
             f"{_plural(states['none_found'], 'entry has', 'entries have')} no notice in the registries asked"
             if states["none_found"] else "",
             f"{_plural(states['not_checked'], 'entry', 'entries')} could not be checked, so "
             f"{'it is' if states['not_checked'] == 1 else 'they are'} not known to be clean"
             if states["not_checked"] else ""]
    parts = [p for p in parts if p]
    return ("The retraction search asked Crossref, which carries Retraction Watch's records, and Europe PMC, or PubMed "
            f"for an entry known only by its PubMed ID. Of the {_plural(len(refs), 'entry', 'entries')}, "
            + _names_listed(parts, len(parts)) + ".")


INLINE_STATE_WORDS = {"ok": "resolves", "dead": "does not resolve", "blocked": "refuses automated access",
                      "unknown": "did not answer"}


def _inline_section(items: list[InlineId]) -> list[str]:
    """The identifiers in the text, each with the title it resolved to, for a person to read against the
    sentence; nothing is matched automatically."""
    checked = [i for i in items if i.state != "not_checked"]
    if not checked:
        return []
    out = ["", "## Identifiers and links in the text", "",
           "Each identifier or link written in the text was looked up. Read each title against the sentence that "
           "gives it: nothing here was matched automatically.", "",
           "| Identifier or link | Where | What it answered | Title |", "|---|---|---|---|"]
    for i in checked:
        answer = INLINE_STATE_WORDS.get(i.state, i.state) + (f" ({i.detail})" if i.detail else "")
        cells = [id_url(i.kind, i.id), f"{i.section} (line {i.line})" if i.section else f"(line {i.line})", answer,
                 f"“{i.title}”" if i.title else ""]
        out.append("| " + " | ".join(c.replace("|", "\\|").replace("\n", " ") for c in cells) + " |")
    return out


def _action_summary(findings: list[Finding], companion: Optional[str]) -> list[str]:
    """The short list a long report opens with: per group, how many findings and how serious; the findings about
    single reference entries counted apart when they are listed in the companion file."""
    out = ["## What needs action", ""]
    listed = [f for f in findings if not f.repair]
    if not listed:
        return out + ["Nothing: no finding is listed.", ""]
    for stage in Stage:
        members = [f for f in listed if (f.stage or Stage.now.value) == stage.value]
        if not members:
            continue
        here = [f for f in members if not (companion and f._entry)]
        apart = len(members) - len(here)
        counts = Counter(f.severity for f in members)
        tiers = _names_listed([f"{counts[s]} {SEVERITY_LEAD[s].lower()}" for s in Severity if counts[s]], len(counts))
        line = f"- {STAGE_TITLES[stage]}: {_plural(len(members), 'finding')} ({tiers})"
        if apart:
            line += (f"; {apart} of them {'is' if apart == 1 else 'are'} about single reference entries, listed in "
                     f"{companion}")
        out.append(line + ".")
    repairs = sum(1 for f in findings if f.repair)
    if repairs:
        out.append(f"- {_plural(repairs, 'reference detail')} the registries settle, counted under “Corrected, or ready "
                   f"to apply”{', each listed in ' + companion if companion else ''}.")
    return out + [""]


def references_companion(report: "Report | ReferenceReport", name: str) -> str:
    """The per-reference detail a long report leaves out: the findings about single entries, the corrections one by
    one, and the table of each entry as checked."""
    out = [f"# References of {Path(report.path).name}, entry by entry", "",
           f"The detail behind {name}: each finding about one reference entry, each correction, and each entry as "
           "checked.", ""]
    entries = [f for f in report.findings if f._entry and not f.repair]
    if entries:
        out += [SEVERITY_KEY, ""] + _stage_lines(entries)
    out += _repair_lines(report.findings)
    if any(r.status != "not_checked" for r in report.references):
        out += ["## Each reference as checked", ""] + _reference_rows(report.references)
    return "\n".join(out).rstrip("\n") + "\n"


def _repair_lead(findings: list[Finding], companion: str) -> list[str]:
    lines = _repair_lines(findings)
    if not lines:
        return []
    cut = lines.index("<details><summary>The corrections, one per entry</summary>")
    return lines[:cut] + [f"Each correction is listed in {companion}.", ""]


def references_to_markdown(report: ReferenceReport, companion: Optional[str] = None) -> str:
    """The focused reference check: what manuscript-reference-check's Step 1 reports to the authors. With
    `companion` (a file name), the findings about single entries, the corrections one by one and the table of
    entries go to that file (references_companion) and the report opens with what needs action."""
    out = [f"# Reference check of {Path(report.path).name}", "",
           f"The reference list has {_plural(len(report.references), 'entry', 'entries')}. This check compares each "
           "entry with its registry record (Crossref, DataCite, PubMed or arXiv) by title and authors, then by "
           "journal, year, volume and pages, looks for retractions, expressions of concern, withdrawals and "
           "published versions of preprints, and matches the in-text citations against the list. Whether a source "
           "supports the sentence that cites it needs the source to be read; this check does not establish it."]
    if not report.online:
        out += ["", "It ran offline, so whether each entry is the work it names, and whether it was retracted, was "
                    "not assessed (offline mode). A run with the online lookups checks the identifiers."]
    listed = [f for f in report.findings if not f.repair]
    if companion:
        out[1:1] = ["", *_action_summary(report.findings, companion)[:-1]]
    out += ["", SEVERITY_KEY if listed else "The check found no problem in the entries and citations.", ""]
    out += _stage_lines([f for f in report.findings if not (companion and f._entry)])
    out += _repair_lead(report.findings, companion) if companion else _repair_lines(report.findings)
    if report.online and report.references:
        out += ["## What the retraction search covered", "", _retraction_coverage(report.references), ""]
    if report.references and not companion:
        out += ["## Each entry as checked", ""] + _reference_rows(report.references)
    out += _inline_section(report.inline_ids)
    return "\n".join(out).rstrip("\n") + "\n"


def _verdict(findings: list[Finding]) -> str:
    counts = Counter(f.severity for f in findings)
    serious, important = counts[Severity.blocker], counts[Severity.major]
    if serious:
        return (f"not ready. {_plural(serious, 'finding')} could get the paper returned without review (a desk "
                f"rejection); {'it is' if serious == 1 else 'they are'} marked “Serious” below, so fix "
                f"{'it' if serious == 1 else 'them'} first.")
    if important:
        return (f"not ready yet. {_plural(important, 'finding')} would draw an objection from an editor or referee, "
                f"but none would by itself get the paper returned without review.")
    return ("the mechanical checks found nothing serious or important. The judgement checks of the full review still "
            "apply.")


VOCAB_NAMES = {"kobak2025_r>=2": "the words whose use in papers rose most after chat assistants appeared (Kobak et al. "
                                 "2025)",
               "juzek_ward2025": "the focal words of Juzek and Ward (2025)",
               "wikipedia_aivocab": "the words to watch in Wikipedia's “Signs of AI writing”"}


def _vocabulary_sentence(report: Report) -> str:
    rates = [f"{v} of {VOCAB_NAMES.get(k, k)}" for k, v in report.vocabulary_per_1000_words.items() if v]
    if not rates:
        text = "None of the words that screeners associate with AI writing appear in the body."
    else:
        text = "Per 1,000 words, the body uses " + _names_listed(rates, len(rates)) + "."
    if report.top_vocabulary:
        text += " The most frequent are " + _names_listed([f"{w} ({c})" for w, c in report.top_vocabulary[:8]]) + "."
    if report.ing_tails:
        text += (f" {_plural(report.ing_tails, 'sentence ends', 'sentences end')} in a participle tail such as “, "
                 f"highlighting the importance of ...”.")
    return text + (" These rates describe the text; they are not evidence of how it was written." if rates or
                   report.ing_tails else "")


def to_markdown(report: Report, companion: Optional[str] = None) -> str:
    """The scan's report. With `companion` (a file name), the findings about single reference entries, the
    corrections one by one and the table of references go to that file (references_companion), so the report
    stays short enough to read whole; it opens with what needs action either way."""
    counted = counted_findings(report.findings, report.final)
    later = _clusters([f for f in report.findings if f.stage == Stage.final.value])  # as listed: repeats are one item
    if report.final:
        mode = ("You are about to submit, so the items under “Before submission, once the code is final” count in the "
                "readiness too.")
    else:
        mode = ("The manuscript is treated as work in progress: items for the last step before submission are listed "
                f"at the end and not counted in the readiness ({_plural(len(later), 'item')} this time). When you are "
                "about to submit, the scan runs again with them counted.")
    size = f"The body has about {report.words:,} words" + (f" and the Abstract {report.abstract_words:,}."
                                                         if report.abstract_words is not None else
                                                         "; no Abstract heading was found.")
    out = [f"# Mechanical scan of {Path(report.path).name}", "",
           "This scan checks what editors and screening tools can check mechanically: text left over from chat "
           "interfaces, placeholders, required statements, numbers that disagree with their counts, citations and "
           "references, length limits, and wording that screeners count. It reports and never rewrites. Whether a "
           "claim is calibrated, or a denominator reported, is left to the full review.", "",
           f"**Readiness:** {_verdict(counted)}", "", *_action_summary(report.findings, companion),
           mode, "", size + " " + _vocabulary_sentence(report), ""]
    if any(not f.repair for f in report.findings):
        out += [SEVERITY_KEY, ""]
    out += _stage_lines([f for f in report.findings if not (companion and f._entry)])
    out += _repair_lead(report.findings, companion) if companion else _repair_lines(report.findings)
    if any(r.status != "not_checked" for r in report.references) and not companion:
        out += ["## Each reference as checked", ""] + _reference_rows(report.references)
    out += _inline_section(report.inline_ids)
    return "\n".join(out).rstrip("\n") + "\n"


@app.command()
def main(
    path: Annotated[Path, typer.Argument(exists=True, dir_okay=False, readable=True)],
    online: Annotated[bool, typer.Option(help="Resolve DOIs, PMIDs and arXiv ids over the network")] = False,
    references_only: Annotated[bool, typer.Option(help="Check references and citation consistency without other audit checks")] = False,
    search_unidentified: Annotated[bool, typer.Option(help="With --online, search Crossref by the entry text for "
                                                           "references with no identifier or one that does not "
                                                           "resolve; --no-search-unidentified keeps reference "
                                                           "text on this machine")] = True,
    json_out: Annotated[Optional[Path], typer.Option("--json", help="Write the full report as JSON")] = None,
    md_out: Annotated[Optional[Path], typer.Option("--md", help="Write the Markdown report here (default: stdout); "
                                                                 "the per-reference detail goes beside it, to "
                                                                 "STEM.references.md")] = None,
    venue: Annotated[Optional[str], typer.Option(help="Venue key from references/venues.yaml")] = None,
    git: Annotated[bool, typer.Option(help="Only when the authors ask: count commits touching the file that carry an AI "
                                            "co-author trailer (informational; trailers often mark automation)")] = False,
    final: Annotated[bool, typer.Option(help="The authors are about to submit: count the end-stage items (statements, "
                                              "archives, placeholders) in the readiness and the exit code")] = False,
    unidentified: Annotated[str, typer.Option(help="strict: an entry with no identifier never passes, a Crossref "
                                                   "match is a candidate to confirm (at least minor); lax: a close "
                                                   "match falls to info")] = "strict",
    prose_works_out: Annotated[Optional[Path], typer.Option("--prose-works", help="When the paper has no reference "
                                                             "list: write the works its text names (authors and year) "
                                                             "here as a list to complete with titles and scan")] = None,
    links: Annotated[bool, typer.Option("--links/--no-links", help="With --online, also look up the identifiers and "
                                                                    "open the links written in the text; --no-links "
                                                                    "asks for the reference list's identifiers only "
                                                                    "(a link in a draft can be private)")] = True,
    retry_unanswered: Annotated[Optional[Path], typer.Option(exists=True, dir_okay=False,
                                help="An earlier run's --json: keep every answer it got and, with --online, ask "
                                     "again only for the lookups that got none")] = None,
) -> None:
    """Exit 0 no blocker and every lookup answered (major and minor findings may remain), 1 a blocker, 3 (with
    --online) no blocker but a lookup that did not answer, so the run cannot be called clean; 2 usage."""
    for stream in (sys.stdout, sys.stderr):  # UTF-8 on the console whatever the platform's default
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except (ValueError, OSError):
                pass
    if unidentified not in ("strict", "lax"):
        raise typer.BadParameter("--unidentified takes strict or lax")
    earlier = None
    if retry_unanswered:
        if not online:
            raise typer.BadParameter("--retry-unanswered asks again online: add --online")
        try:
            earlier = json.loads(retry_unanswered.read_text(encoding="utf-8"))
        except ValueError as exc:
            raise typer.BadParameter(f"{retry_unanswered} is not a scan's JSON: {exc}") from exc
    companion = md_out.with_name(md_out.stem + ".references.md") if md_out else None
    if references_only:
        if venue or git:
            raise typer.BadParameter("--references-only cannot be combined with --venue or --git")
        report = check_references(path, online, search_unidentified, unidentified=unidentified, earlier=earlier,
                                  open_links=links)
        md = references_to_markdown(report, companion.name if companion else None)
        counted = report.findings
    else:
        known = yaml.safe_load(VENUES_YAML.read_text(encoding="utf-8"))["venues"]
        if venue and venue not in known:
            raise typer.BadParameter(f"unknown venue {venue!r}; known: {', '.join(sorted(known))}")
        report = scan(path, online, search_unidentified, venue, git, final, unidentified, earlier, links)
        md = to_markdown(report, companion.name if companion else None)
        counted = counted_findings(report.findings, final)
    if json_out:
        json_out.write_text(report.model_dump_json(indent=2), encoding="utf-8")
    if prose_works_out:
        no_list = any("No references heading" in f.message for f in report.findings)
        if no_list and (report.prose_works or report.inline_ids):
            prose_works_out.write_text(prose_works_markdown(report.prose_works, path.name, report.inline_ids),
                                       encoding="utf-8")
            typer.echo(f"wrote {len(report.prose_works) + len(report.inline_ids)} work(s) the text names to "
                       f"{prose_works_out}; add each title, and any work it names only in words", err=True)
        elif no_list:
            prose_works_out.write_text(prose_works_markdown([], path.name), encoding="utf-8")
            typer.echo(f"--prose-works: the text names no work by author, identifier or link; {prose_works_out} "
                       "holds an empty list to write each work it names in words into", err=True)
        else:
            typer.echo("--prose-works: the paper has a reference list; nothing written", err=True)
    if md_out:
        md_out.write_text(md, encoding="utf-8")
        assert companion is not None
        companion.write_text(references_companion(report, md_out.name), encoding="utf-8")
        typer.echo(f"wrote {md_out} and, entry by entry, {companion}")
    else:
        typer.echo(md)
    if any(f.severity == Severity.blocker for f in counted):
        raise typer.Exit(code=1)
    unchecked = unchecked_lookups(report.references, report.inline_ids) if online else 0
    if unchecked:
        typer.echo(f"{_plural(unchecked, 'online lookup')} did not answer, so the run cannot be called clean "
                   f"(exit code 3):", err=True)
        for line in unanswered_lookups(report.references, report.inline_ids):
            typer.echo(f"  - {line}", err=True)
        if json_out:
            typer.echo(f"Ask again for these only: add --retry-unanswered {json_out} (and a new --json).", err=True)
    raise typer.Exit(code=3 if unchecked else 0)


if __name__ == "__main__":
    app()
