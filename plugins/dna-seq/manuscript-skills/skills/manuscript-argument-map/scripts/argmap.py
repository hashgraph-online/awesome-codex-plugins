# /// script
# requires-python = ">=3.11"
# dependencies = ["pyyaml>=6"]
# ///
"""Check a paper's argument map (references/method.md), write its flags as the stage's findings, and draw it.

    uv run --script argmap.py workspace mapper --paper PAPER.md --into DIR
    uv run --script argmap.py check MAP.yaml --paper PAPER.md [--json FLAGS.json] [--md FLAGS.md]
    uv run --script argmap.py workspace reader --map MAP.yaml --paper PAPER.md --into DIR
    uv run --script argmap.py findings MAP.yaml --paper PAPER.md --run RUN
    uv run --script argmap.py tree MAP.yaml [--md TREE.md]
    uv run --script argmap.py graph MAP.yaml [--md GRAPH.md] [--html GRAPH.html]

`check` first refuses a map that is not the paper's (a quote the paper lacks, an unknown node, a link of an unknown
kind, a field outside its values, an id that is a code such as C12 rather than words), exit 2. Then it reads the map's structure only and lists what a referee would
ask about, each flag with the nodes it rests on (a sentence about future work supports nothing):

- unsupported: a root claim with no path of `supports` down to the paper's own evidence (a root of the
  Introduction, Background or case history is the paper's starting point, not checked);
- unsupported-intermediate: a claim that is no root and carries other claims, with nothing under it (a Methods
  step says what was done, and is not checked);
- citation-only: a claim whose support is only citations or stated assumptions;
- discussion-only: a claim whose only own evidence is stated first in the Discussion;
- single-support: a root claim with two or more pieces of evidence that all pass through one node (not when that
  node is a Results claim or the root's own claim in other words);
- unanswered-attack: what the paper says against a claim and never answers, one flag per claim however many
  statements make the point;
- conflicting-quantity: one quantity given two values that differ by more than rounding (numbers with units:
  "fourfold" agrees with 408 %, 38 % with 38.1 %, "twofold" not with 153 %);
- causal-from-observation: a causal claim whose own evidence all observes the factor it names (the design on the
  link from the evidence, else the evidence's own; a modal or a hypothesis in the quote, "can", "may",
  "supports the hypothesis", is a guess and not flagged);
- comparison-one-sided: a comparative claim whose evidence never measured one of the groups it compares (names
  matched loosely: case, plurals, hyphens, word order, a name whose words all occur in the other);
- general-from-one-system: a general claim whose evidence comes from one model, strain, dataset or cohort (evidence
  naming no system is not counted as one; a node whose `spans` names several, "34 tissue groups", is several);
- stronger-than-support: a strongly worded claim whose supporting claims are all hedged;
- novel-without-search: a novelty claim supported by no citation;
- not-shown: evidence the paper reports and never shows (`shown_in: none`);
- circular: a claim that supports itself through others;
- unlinked: a node tied to nothing (a node named in an `answered_by` counts as tied; the Title, Abstract,
  Introduction, case history and Methods set the scene and are not flagged);
- absent-from-results: an item of a list in a title or Abstract claim that the Results section never names (the
  paper's text is read for this one; a paper with no Results heading is not checked);
- arithmetic: a quantity whose `parts` (other quantities' names) do not add up to it beyond rounding;
- shallow: most root claims rest straight on evidence, with no Results claim between (the paper leaps from data to
  conclusion, or the map skipped its steps: check which);
- uneven: one root claim holds most of the evidence while others rest on one leaf or none.

`workspace` builds a fresh agent's folder: the mapper's (the paper as `paper.md`, references/method.md and a brief
asking for `argument.yaml`) or the second reader's (the paper, the worksheet `reading.yaml` and a brief; never the
map). Neither brief asks the agent to run the plugin's scripts: the coordinator checks what comes back. Both say that
shell commands may read and write the folder's files, since some CLIs have no other way to open a file. It prints
the folder, the brief, the file to expect back and the next command, and never writes into a folder that holds
anything.

`findings` checks the map the same way and writes the stage's report and findings.json through
manuscript-dashboard's stage_findings.py (prefix AM, category Claims and evidence, stage writing, never a decision;
major for an unsupported root claim, a causal claim from observation at the root and a conflicting quantity, info
for an unlinked node, minor otherwise), each finding quoting the paper's node word for word; beside them it writes
`argument-map.json` (nodes, links, flags with their finding ids, shape), which the dashboard's Argument map tab
draws. Three or more flags of one kind under one root claim are one finding that lists them (one question for the
authors, not twenty). `graph` draws the map as a Mermaid diagram, in Markdown or an HTML page.

Exit 0 checked or written (flags or none), 1 the findings were refused (each problem printed), 2 the map is refused.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import re
import shutil
import statistics
import sys
import unicodedata
from collections import defaultdict
from pathlib import Path
from typing import Any

import yaml

SKILL = "manuscript-argument-map"
PREFIX = "AM"
STAGE_FINDINGS = Path(__file__).resolve().parents[2] / "manuscript-dashboard" / "scripts" / "stage_findings.py"
KINDS = {"claim", "evidence", "citation", "assumption", "caveat"}
TYPES = {"causal", "comparative", "general", "novel", "descriptive"}
STRENGTHS = {"strong", "plain", "hedged"}
DESIGNS = {"intervention", "observation"}
LINKS = {"supports", "attacks", "qualifies"}
NOT_SHOWN = {"none", "not shown"}
LATE = re.compile(r"discussion|conclusion", re.IGNORECASE)
RESULTS = re.compile(r"result", re.IGNORECASE)
HEADLINE = re.compile(r"^(?:title|abstract)", re.IGNORECASE)
METHODS = re.compile(r"method|procedure|protocol|experimental (?:design|procedures)|materials", re.IGNORECASE)
# Prose that sets the scene rather than argues: no unlinked flag there, and a root claim there is background.
SCENE = re.compile(r"^(?:title|abstract|introduction|background|case (?:history|report|presentation|description))",
                   re.IGNORECASE)
BACKGROUND = re.compile(r"^(?:introduction|background|case (?:history|report|presentation|description))", re.IGNORECASE)
# A modal or a hypothesis in the quote is a guess whatever the map's strength says ("can", "supports the hypothesis").
MODAL = re.compile(r"\b(?:may|might|could|can|would|possibly|perhaps|likely|suggests?|suggesting|"
                   r"(?:supports?|consistent with) the (?:hypothesis|idea|notion|possibility))\b", re.IGNORECASE)
# What the paper leaves to later work shows nothing yet and supports no claim.
FUTURE = re.compile(r"\bfuture (?:work|stud(?:y|ies)|research)\b|\bremains? to be\b|\bwill be (?:needed|required|"
                    r"necessary)\b|\bfurther (?:work|stud(?:y|ies)|research|experiments)\b.{0,40}\b(?:needed|required|"
                    r"warranted|will)\b|\bwe (?:plan|intend) to\b", re.IGNORECASE)
# An answer that only reads the result again at a looser threshold than the paper's own is no answer.
LOOSER = re.compile(r"\b(?:9[0-4]|[5-8]\d)\s?%\s*(?:confidence|level|significance)|\bp\s*[<≤]\s*0?\.1\b|"
                    r"\bmarginal(?:ly)?\s+significan|\b(?:trend(?:ed|ing)?|approach(?:ed|ing))\s+(?:toward|towards)?\s*"
                    r"significan", re.IGNORECASE)
# Words that turn a group into its opposite: "no DNase treatment" is not "DNase treatment".
NEGATIONS = {"no", "non", "not", "without", "untreated", "absent", "none", "minus"}

# Each flag's finding: a title of at most fifteen words and the smallest change that answers it.
SUMMARY = {
    "unsupported": "A headline claim has no evidence of the paper's own beneath it",
    "unsupported-intermediate": "A step of the argument carries other claims with nothing beneath it",
    "citation-only": "A claim rests only on cited work or stated assumptions",
    "discussion-only": "A claim's only evidence is first given in the Discussion",
    "single-support": "Every line of evidence for a headline claim passes through one result",
    "unanswered-attack": "The paper raises a point against its own claim and leaves it unanswered",
    "conflicting-quantity": "One quantity is given two different values",
    "causal-from-observation": "A causal claim rests on observation only; nothing manipulated the factor",
    "comparison-one-sided": "A comparison whose evidence measured only one side",
    "general-from-one-system": "A general claim rests on evidence from one system",
    "stronger-than-support": "A strongly worded claim rests on hedged findings",
    "novel-without-search": "A novelty claim cites no closest prior work",
    "not-shown": "Evidence the paper reports but never shows",
    "circular": "Claims that support each other in a ring",
    "unlinked": "A statement the paper ties to no claim",
    "shallow": "Most headline claims rest straight on data, with no finding between",
    "uneven": "One headline claim holds most of the evidence; others hold almost none",
    "absent-from-results": "A headline claim names something the Results never report",
    "arithmetic": "Stated parts do not add up to their stated total",
}
# Several flags of one kind under one root claim, as one finding: its title, with the count.
GROUPED = {
    "causal-from-observation": "{n} causal claims under one headline claim rest on observation only",
    "discussion-only": "{n} claims under one headline claim have evidence only in the Discussion",
    "not-shown": "{n} measurements under one headline claim are reported but never shown",
    "unsupported-intermediate": "{n} steps under one headline claim carry others with nothing beneath",
    "citation-only": "{n} claims under one headline claim rest only on cited work",
    "unanswered-attack": "{n} claims under one headline claim face points the paper leaves unanswered",
    "comparison-one-sided": "{n} comparisons under one headline claim measured only one side",
    "general-from-one-system": "{n} general claims under one headline claim rest on one system",
    "stronger-than-support": "{n} strongly worded claims under one headline claim rest on hedged findings",
    "novel-without-search": "{n} novelty claims under one headline claim cite no closest prior work",
}
GROUP_AT = 3
ACTION = {
    "unsupported": "Point the claim to the result that shows it, or narrow it to what the paper shows.",
    "unsupported-intermediate": "Give the evidence for this step, or state it as an assumption.",
    "citation-only": "Add the paper's own result for it, or word it as resting on the cited work.",
    "discussion-only": "Report the evidence in the Results, or word the claim as an interpretation.",
    "single-support": "Add an independent line of evidence, or say that the claim rests on that one result.",
    "unanswered-attack": "Answer the point where the paper raises it, or narrow the claim it weighs against.",
    "conflicting-quantity": "Give one value, or say why the values differ (cohort, measure, rounding).",
    "causal-from-observation": "Word the claim as an association, or add the experiment that changes the factor.",
    "comparison-one-sided": "Show the measurement of the missing group, or narrow the comparison.",
    "general-from-one-system": "Narrow the claim to the system tested, or add a second system.",
    "stronger-than-support": "Match the claim's wording to the hedged findings beneath it.",
    "novel-without-search": "Cite the closest prior work and say what differs from it.",
    "not-shown": "Show the measurement (a figure, table or number), or say where it is.",
    "circular": "Rest one of these claims on evidence outside the ring.",
    "unlinked": "Tie it to the claim it serves, or cut it.",
    "shallow": "Give the findings that carry each conclusion, or check the map for skipped steps.",
    "uneven": "Give the thinly supported claims their evidence, or narrow them.",
    "absent-from-results": "Report the finding in the Results, or take it out of the headline claim.",
    "arithmetic": "Correct the total or the parts, or say why they do not add up.",
}


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKC", text)
    text = re.sub(r"[*_`]|\^|\[|\]", "", text)
    text = text.replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return " ".join(text.split()).lower()


def refusals(doc: dict, paper: str) -> list[str]:
    out: list[str] = []
    nodes = doc.get("nodes") or []
    ids = [n.get("id") for n in nodes]
    if len(ids) != len(set(ids)):
        out.append("Two nodes share an id.")
    text = norm(paper)
    for n in nodes:
        nid = n.get("id")
        if not word_id(nid):
            out.append(f"{nid}: name the node in words, lower case joined by hyphens (male-lifespan-fourfold), "
                       "not a code of letters and a number: a reader cannot follow tens of codes.")
        if n.get("kind") not in KINDS:
            out.append(f"{nid}: kind must be one of {sorted(KINDS)}.")
        if not n.get("quote") or norm(str(n["quote"])) not in text:
            out.append(f"{nid}: the quote is not in the paper: {str(n.get('quote'))[:80]!r}")
        for field, allowed in (("type", TYPES), ("strength", STRENGTHS), ("design", DESIGNS)):
            if n.get(field) is not None and n[field] not in allowed:
                out.append(f"{nid}: {field} must be one of {sorted(allowed)}.")
        q = n.get("quantity")
        if q is not None and (not isinstance(q, dict) or q.get("name") is None or q.get("value") is None):
            out.append(f"{nid}: quantity needs a name and a value.")
        elif q is not None and q.get("parts") is not None and not (isinstance(q["parts"], list) and len(q["parts"]) >= 2):
            out.append(f"{nid}: a quantity's parts are a list of two or more other quantities' names.")
        # On a citation it says nothing new (a citation is what others found) and is read past; elsewhere it would
        # change the reading.
        if n.get("background") and n.get("kind") != "citation" and (n.get("kind") != "claim" or n.get("root")):
            out.append(f"{nid}: background is for a claim that is no root (what the paper takes as known).")
    known = set(ids)
    for i, link in enumerate(doc.get("links") or [], 1):
        if link.get("type") not in LINKS:
            out.append(f"link {i}: type must be one of {sorted(LINKS)}.")
        if link.get("design") is not None and (link["design"] not in DESIGNS or link.get("type") != "supports"):
            out.append(f"link {i}: design is one of {sorted(DESIGNS)}, on a supports link only.")
        for end in ("from", "to"):
            if link.get(end) not in known:
                out.append(f"link {i}: {end} names no node ({link.get(end)}).")
        for other in link.get("answered_by") or []:
            if other not in known:
                out.append(f"link {i}: answered_by names no node ({other}).")
    return out


# ---------- groups and quantities, compared loosely ----------

def _singular(word: str) -> str:
    if len(word) > 3 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 3 and word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def group_words(name: str) -> frozenset[str]:
    return frozenset(_singular(w) for w in re.findall(r"[^\W_]+", norm(str(name))))


def same_group(a: str, b: str) -> bool:
    """One group under two labels: case, plurals, hyphens and word order aside, or one name's words all in the
    other's ("Cellpose" and "Cellpose-SAM", "daf-2 males" and "male daf-2 mutants")."""
    wa, wb = group_words(a), group_words(b)
    if (wa ^ wb) & NEGATIONS:  # one name says the other's opposite
        return False
    return bool(wa and wb) and (wa <= wb or wb <= wa)


NUMBER_WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
                "ten": 10, "eleven": 11, "twelve": 12, "thirteen": 13, "fourteen": 14, "fifteen": 15, "sixteen": 16,
                "seventeen": 17, "eighteen": 18, "nineteen": 19, "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50,
                "sixty": 60, "seventy": 70, "eighty": 80, "ninety": 90, "hundred": 100, "thousand": 1000,
                "twice": 2, "double": 2, "doubled": 2, "triple": 3, "tripled": 3, "half": 0.5}
RATIO_WORDS = {"twice", "double", "doubled", "triple", "tripled", "half"}
QUALIFIERS = re.compile(r"^(?:nearly|almost|about|approximately|around|roughly|over|more than|less than|under|"
                        r"some|circa|ca\.?|~|≈)\s*", re.IGNORECASE)
RANGE = re.compile(r"^\s*(?:between|from)?\s*([-+]?\d[\d,]*(?:\.\d+)?)\s*%?\s*(?:-|–|—|to|and)\s*"
                   r"([-+]?\d[\d,]*(?:\.\d+)?)", re.IGNORECASE)


def number_word(text: str) -> float | None:
    """A number written in words, compounds included ("eighteen", "twenty-five", "Twenty five")."""
    parts = [w for w in re.split(r"[\s-]+", text) if w]
    if not parts or any(w not in NUMBER_WORDS for w in parts):
        return None
    if len(parts) == 2 and NUMBER_WORDS[parts[0]] in (20, 30, 40, 50, 60, 70, 80, 90) and NUMBER_WORDS[parts[1]] < 10:
        return float(NUMBER_WORDS[parts[0]] + NUMBER_WORDS[parts[1]])
    return float(NUMBER_WORDS[parts[0]]) if len(parts) == 1 else None


def systems_of(node: dict) -> list[str]:
    """The systems an evidence node names: `system` as one name or a list."""
    value = node.get("system")
    if isinstance(value, list):
        return [str(v) for v in value if str(v).strip()]
    return [str(value)] if value and str(value).strip() else []


def shown_system(node: dict) -> str:
    """The node's systems as the dashboard shows them: "e1370, e1368", "GTEx (34 tissue groups)"."""
    names = ", ".join(systems_of(node))
    span = str(node.get("spans") or "").strip()
    return f"{names} ({span})" if names and span else names or span


def span_count(node: dict) -> float:
    """How many systems an evidence node's `spans` says it covers ("34 tissue groups", "twelve cohorts"); 0 if none."""
    text = str(node.get("spans") or "").strip().lower()
    if not text:
        return 0
    digits = re.match(r"(\d[\d,]*)", text)
    if digits:
        return float(digits.group(1).replace(",", ""))
    words = []
    for w in re.split(r"[\s-]+", text):
        if w in NUMBER_WORDS:
            words.append(w)
        elif words:
            break
    return number_word(" ".join(words)) or 0


FOLD = {"fold", "x", "×", "times", "-fold"}
PERCENT = {"%", "percent", "per cent", "pct"}
NUMBER = re.compile(r"[-+]?\d[\d,]*(?:\.(\d+))?")


def measure(value: Any, unit: Any) -> tuple[float, float, str] | None:
    """(the value in its family's base unit, the half step it was written to, the family), or None when it is no
    number. "fourfold" and "4 fold" are 4 in the ratio family, "408 %" 4.08; any other unit is its own family."""
    text = QUALIFIERS.sub("", norm(str(value)))
    unit_text = norm(str(unit or ""))
    span = RANGE.match(text)
    m = NUMBER.search(text)
    if span:  # a range is its middle, written to half its width
        low, high = (float(x.replace(",", "")) for x in span.groups())
        number, step = (low + high) / 2, abs(high - low) / 2
        rest = text[span.end():].strip()
    elif m:
        number = float(m.group(0).replace(",", ""))
        step = 0.5 * 10 ** -len(m.group(1) or "")
        rest = (text[:m.start()] + text[m.end():]).strip()
    else:
        word = re.fullmatch(r"([a-z][a-z -]*?)-?(fold)?", text)
        found = number_word(word.group(1).strip()) if word else None
        if found is None:
            return None
        number, step, rest = found, 0.5, "fold" if word.group(2) else ""
    unit_text = unit_text or rest
    if unit_text in FOLD or unit_text.endswith("fold"):
        return number, step, "ratio"
    if unit_text in PERCENT or unit_text.startswith("%"):
        return number / 100, step / 100, "ratio"
    return number, step, " ".join(_singular(w) for w in unit_text.split())


def agree(a: tuple[float, float, str] | None, b: tuple[float, float, str] | None) -> bool | None:
    """Whether two measures are one value as written (within the coarser rounding, at most 5 % of the larger), or
    None when they cannot be compared (no number, or two families)."""
    if a is None or b is None or a[2] != b[2]:
        return None
    tolerance = min(max(a[1], b[1]), 0.05 * max(abs(a[0]), abs(b[0])))
    return abs(a[0] - b[0]) <= tolerance + 1e-12


def written(q: dict) -> str:
    """A value as the paper writes it, with its unit unless the value already says it ("fourfold", "twice")."""
    value, unit = str(q.get("value")), str(q.get("unit") or "")
    said = norm(value)
    if unit and (norm(unit) in said or any(w in RATIO_WORDS for w in said.split())):
        return value
    return f"{value} {unit}".strip()


# ---------- the check ----------

def future_work(node: dict | None) -> bool:
    """A sentence about work still to do (future studies, what remains to be shown), which supports no claim."""
    return bool(node) and bool(FUTURE.search(str(node.get("quote") or "")))


def supporters_of(doc: dict) -> dict[str, list[str]]:
    nodes = {n["id"]: n for n in doc.get("nodes") or []}
    out: dict[str, list[str]] = defaultdict(list)
    for link in doc.get("links") or []:
        if link.get("type") == "supports" and not future_work(nodes.get(link["from"])):
            out[link["to"]].append(link["from"])
    return out


def results_text(paper: str) -> str | None:
    """The paper's Results section (a heading that names results, to the next heading of its level or above), or
    None when no heading names one."""
    lines = paper.splitlines()
    inside: list[tuple[int, str]] = []  # the headings above this line, to skip a structured Abstract's Results
    for i, line in enumerate(lines):
        m = re.match(r"^(#+)\s+(.*)", line)
        if not m:
            continue
        inside = [h for h in inside if h[0] < len(m.group(1))] + [(len(m.group(1)), m.group(2).strip())]
        if any(HEADLINE.match(h[1]) for h in inside[:-1]):
            continue
        if RESULTS.search(m.group(2)) and not HEADLINE.match(m.group(2).strip()):
            level, body = len(m.group(1)), []
            for nxt in lines[i + 1:]:
                h = re.match(r"^(#+)\s", nxt)
                if h and len(h.group(1)) <= level:
                    break
                body.append(nxt)
            if any(x.strip() for x in body):
                return "\n".join(body)
    return None


STOP = {"with", "from", "that", "this", "these", "their", "which", "into", "over", "under", "also", "both", "such",
        "phenotype", "phenotypes", "patient", "patients", "disease", "including", "other", "more", "less"}


def list_items(quote: str) -> list[str]:
    """The items of a list a sentence names ("a, b, c, and d"): three or more short items, else none."""
    parts = [x.strip(" .;:") for x in re.split(r",|;|\band\b|\bor\b", quote) if x.strip(" .;:")]
    items = [x for x in parts if 1 <= len(x.split()) <= 3]
    return items if len(items) >= 3 else []


ENDINGS = ("ations", "ation", "ically", "ical", "ities", "ity", "ness", "ics", "ias", "ia", "ic", "ous", "al",
           "ies", "es", "ed", "ing", "s", "y")


def stem(word: str) -> str:
    """A word's stem across its forms ("ataxia", "ataxic"; "epilepsy", "epileptic"): a common ending off, at least
    four letters kept, at most six compared."""
    for end in ENDINGS:
        if word.endswith(end) and len(word) - len(end) >= 4:
            word = word[: -len(end)]
            break
    return word[:6]


def absent_from(item: str, text: str) -> bool:
    """Whether none of an item's own words (five letters or more) occurs in the text in any of its forms."""
    words = [w for w in re.findall(r"[^\W\d_]+", norm(item)) if len(w) >= 5 and w not in STOP]
    low = norm(text)
    return bool(words) and not any(stem(w) in low for w in words)


CODE_ID = re.compile(r"^[A-Za-z]{1,4}[-_]?\d+[a-z]?$")


def word_id(nid: Any) -> bool:
    """An id made of words (bin-width-causes-swap), never a code of letters and a number (C12, E5, CT1)."""
    return isinstance(nid, str) and not CODE_ID.match(nid) and bool(re.search(r"[A-Za-z]{3,}", nid))


def kind_word(node: dict) -> str:
    return "headline claim" if node.get("root") else str(node.get("kind") or "node")


def named(node: dict, limit: int = 160) -> str:
    """A node as a reader meets it: its kind in a word, its section and its quote, never its id."""
    return f"the {kind_word(node)} ({node.get('section') or '?'}): \"{clip(node['quote'], limit)}\""


def clip(text: Any, limit: int) -> str:
    """A quote shortened at a word, never inside one, with "[...]" where it was cut."""
    text = str(text)
    if len(text) <= limit:
        return text
    cut = text[:limit].rsplit(" ", 1)[0].rstrip(" ,;:")
    return f"{cut} [...]"


def check(doc: dict, paper: str | None = None) -> list[dict]:
    nodes = {n["id"]: n for n in doc.get("nodes") or []}
    links = doc.get("links") or []
    supporters = supporters_of(doc)
    supported = {x for under in supporters.values() for x in under}
    flags: list[dict] = []

    def is_root(nid: str) -> bool:
        return bool(nodes[nid].get("root"))

    def flag(kind: str, nodes_: list[str], why: str, node: str | None = None, severity: str = "minor") -> None:
        flags.append({"kind": kind, "nodes": nodes_, "node": node or nodes_[0], "why": why, "severity": severity})

    def below(nid: str) -> set[str]:
        """Every node reached from nid down supports links, nid aside."""
        seen: set[str] = set()
        stack = list(supporters.get(nid, []))
        while stack:
            x = stack.pop()
            if x in seen or x == nid:
                continue
            seen.add(x)
            stack += supporters.get(x, [])
        return seen

    def leaves(nid: str, seen: frozenset = frozenset()) -> set[str]:
        """The nodes without supporters of their own reached from nid by supports."""
        if nid in seen:
            return set()
        under = supporters.get(nid, [])
        if not under:
            return {nid}
        out: set[str] = set()
        for b in under:
            out |= leaves(b, seen | {nid})
        return out

    def paths(nid: str, seen: tuple = ()) -> list[tuple[str, ...]]:
        if nid in seen:
            return []
        under = supporters.get(nid, [])
        if not under:
            return [(nid,)]
        return [(nid, *p) for b in under for p in paths(b, seen + (nid,))]

    def own_evidence(nid: str) -> list[str]:
        return sorted(x for x in leaves(nid) if x != nid and nodes[x]["kind"] == "evidence")

    design_of = {(link["from"], link["to"]): link.get("design") for link in links if link["type"] == "supports"}

    def design_for(evidence: str, claim: str) -> str | None:
        """The evidence's design as it bears on this claim, route by route from the claim down: the design written on
        the link nearest the claim wins, else the evidence node's own. An intervention that reaches the claim by a
        route with no observational step above it counts; one under a step marked observation (the yeast changed
        the variant, nothing changed the patient's phenotype) does not."""
        designs = set()
        for route in paths(claim):
            if route[-1] != evidence:
                continue
            steps = [design_of.get((route[i + 1], route[i])) for i in range(len(route) - 1)]
            designs.add(next((d for d in steps if d), None) or nodes[evidence].get("design"))
        return "intervention" if "intervention" in designs else "observation" if designs == {"observation"} else None

    def quote(nid: str) -> str:
        return named(nodes[nid])

    # circular
    def cycle(nid: str, stack: tuple) -> tuple | None:
        if nid in stack:
            return stack[stack.index(nid):] + (nid,)
        for b in supporters.get(nid, []):
            found = cycle(b, stack + (nid,))
            if found:
                return found
        return None
    seen_cycles: set[frozenset] = set()
    for nid in nodes:
        c = cycle(nid, ())
        if c and frozenset(c) not in seen_cycles:
            seen_cycles.add(frozenset(c))
            flag("circular", list(c)[:-1], "These claims support each other in a ring; none rests on evidence outside it.")

    for nid, n in nodes.items():
        if n["kind"] != "claim" or n.get("background"):  # what the paper takes as known asks nothing of it
            continue
        under = leaves(nid) - {nid}
        evidence = own_evidence(nid)
        cited_only = bool(under) and all(nodes[x]["kind"] in ("citation", "assumption") for x in under)
        if is_root(nid) and not evidence and not cited_only and not BACKGROUND.match(str(n.get("section") or "")):
            flag("unsupported", [nid], "No path of support leads from this root claim to the paper's own evidence.",
                 severity="major")
        elif cited_only:
            flag("citation-only", [nid, *sorted(under)],
                 "Everything under this claim is other work or a stated assumption; the paper shows none of it.")
        # A step of the Methods says what was done; the procedure under it is no missing support.
        procedure = bool(METHODS.search(str(n.get("section") or "")))
        if not is_root(nid) and nid in supported and not supporters.get(nid) and not procedure:
            carried = sorted({link["to"] for link in links if link["type"] == "supports" and link["from"] == nid})
            flag("unsupported-intermediate", [nid, *carried],
                 f"This claim carries {'; '.join(named(nodes[x], 80) for x in carried)}, but nothing in the paper "
                 "supports it in turn.")
        if evidence and all(LATE.search(nodes[x].get("section") or "") for x in evidence):
            flag("discussion-only", [nid, *evidence], "The only evidence for this claim is first stated in the Discussion.")
        if is_root(nid) and len(evidence) >= 2:
            routes = [p for p in paths(nid) if nodes[p[-1]]["kind"] == "evidence"]
            common = set(routes[0][1:]) if routes else set()
            for p in routes[1:]:
                common &= set(p[1:])
            key = sorted(common, key=lambda x: routes[0].index(x))[0] if common else None
            # A Results claim that carries a headline is its finding, not a weak point; one result standing for a
            # claim of the Discussion, the Introduction or a single measurement is.
            if key and not (nodes[key]["kind"] == "claim" and (RESULTS.search(nodes[key].get("section") or "")
                                                               or restates(nodes[key], n))):
                flag("single-support", [nid, key],
                     f"Every line of evidence for this root claim passes through {key}; if it falls, the claim has none.")
        # "may reflect" already says it is a guess; a modal in the quote says so at a root too
        hedged_step = (n.get("strength") == "hedged" and not is_root(nid)) or bool(MODAL.search(str(n.get("quote") or "")))
        if (n.get("type") == "causal" and evidence and not hedged_step
                and all(design_for(x, nid) == "observation" for x in evidence)):
            flag("causal-from-observation", [nid, *evidence],
                 "A causal claim whose evidence all observes, and none manipulates, the factor it names.",
                 severity="major" if is_root(nid) else "minor")
        if n.get("type") == "comparative" and n.get("compares") and evidence:
            # A group another paper measured, cited under the claim, is measured: the question is then whether the
            # two are comparable, which the referees ask, not a missing side.
            cited = [x for x in leaves(nid) | below(nid) if nodes[x]["kind"] == "citation"]
            measured = [a for x in [*evidence, *cited] for a in nodes[x].get("about") or []]
            missing = [g for g in n["compares"] if not any(same_group(g, m) for m in measured)]
            if missing:
                flag("comparison-one-sided", [nid, *evidence],
                     f"The claim compares {', '.join(n['compares'])}, but no evidence under it measured "
                     f"{', '.join(missing)}.")
        if n.get("type") == "general" and evidence:
            systems = {norm(s) for x in evidence for s in systems_of(nodes[x])}
            # evidence naming no system is unknown, not one; a node that spans several (a consortium's dataset
            # across 34 tissue groups) is several
            if len(systems) == 1 and not any(span_count(nodes[x]) > 1 for x in evidence):
                flag("general-from-one-system", [nid, *evidence],
                     f"A general claim whose evidence comes from one system ({', '.join(systems) or 'unnamed'}).")
        if n.get("strength") == "strong":
            claims_below = [b for b in supporters.get(nid, []) if nodes[b]["kind"] == "claim"]
            if claims_below and all(nodes[b].get("strength") == "hedged" for b in claims_below):
                flag("stronger-than-support", [nid, *claims_below],
                     "Strongly worded, while every claim supporting it is hedged.")
        if n.get("type") == "novel" and not any(nodes[x]["kind"] == "citation" for x in leaves(nid)):
            flag("novel-without-search", [nid], "A novelty claim with no citation of the closest prior work under it.")

    for nid, n in nodes.items():
        if n["kind"] == "evidence" and norm(str(n.get("shown_in") or "")) in NOT_SHOWN:
            flag("not-shown", [nid], "The paper reports this measurement but shows no figure, table or number for it.")

    # One flag per claim for everything the paper leaves unanswered against it: several statistics or sentences
    # that make one point against one claim are one question for the authors.
    against: dict[str, list[str]] = defaultdict(list)
    looser: dict[str, list[str]] = defaultdict(list)
    for link in links:
        if link["type"] != "attacks" or link["from"] in against.get(link["to"], []):
            continue
        answers = link.get("answered_by") or []
        weak = [x for x in answers if x in nodes and LOOSER.search(str(nodes[x]["quote"]))]
        if not answers or len(weak) == len(answers):
            against[link["to"]].append(link["from"])
            looser[link["to"]] += weak
    for target, sources in against.items():
        said = "; ".join(quote(s) for s in sources[:3]) + (f"; and {len(sources) - 3} more" if len(sources) > 3 else "")
        weak = looser[target]
        why = (f"The paper states this against the claim and does not answer it: {said}." if not weak else
               f"The paper states this against the claim: {said}; its only answer reads the result at a looser "
               f"threshold than its own: {'; '.join(quote(x) for x in weak[:2])}.")
        flag("unanswered-attack", [target, *sources, *weak], why, node=target)

    values: dict[str, list[tuple[str, dict]]] = defaultdict(list)
    for nid, n in nodes.items():
        q = n.get("quantity")
        if isinstance(q, dict) and q.get("name") is not None:
            values[norm(str(q["name"]))].append((nid, q))
    for name, given in values.items():
        measures = [measure(q.get("value"), q.get("unit")) for _, q in given]
        differ = False
        for i in range(len(given)):
            for j in range(i + 1, len(given)):
                same = agree(measures[i], measures[j])
                if same is None and (measures[i] is None) != (measures[j] is None):
                    continue  # one value is no number this check reads: no conflict claimed
                if same is None:
                    same = norm(written(given[i][1])) == norm(written(given[j][1]))
                differ |= not same
        if differ:
            by_value: dict[str, list[str]] = defaultdict(list)
            for nid, q in given:
                by_value[written(q)].append(nid)
            flag("conflicting-quantity", sorted(nid for nid, _ in given),
                 f"'{name}' is given as " + " and as ".join(
                     f"{v} ({'; '.join(named(nodes[x], 80) for x in ids)})" for v, ids in by_value.items())
                 + ", which differ by more than rounding.", severity="major")

    for name, given in values.items():
        for nid, q in given:
            parts = [norm(str(x)) for x in q.get("parts") or []]
            if not parts:
                continue
            found = [values.get(x) for x in parts]
            if not all(found):
                missing = [x for x, f in zip(parts, found) if not f]
                flag("arithmetic", [nid], f"'{name}' is said to add up from {', '.join(parts)}, but the map gives no "
                     f"value for {', '.join(missing)}.")
                continue
            each = [measure(f[0][1].get("value"), f[0][1].get("unit")) for f in found]
            total = measure(q.get("value"), q.get("unit"))
            if total is None or any(m is None or m[2] != total[2] for m in each):
                continue
            added = sum(m[0] for m in each)
            step = max([total[1], *(m[1] for m in each)]) * len(each)
            if abs(added - total[0]) > step + 1e-9:
                shown = " + ".join(written(f[0][1]) for f in found)
                flag("arithmetic", [nid, *(f[0][0] for f in found)],
                     f"'{name}' is given as {written(q)}, but its parts {shown} add up to "
                     f"{added * (100 if total[2] == 'ratio' and '%' in written(q) else 1):g}.", severity="major")

    if paper is not None and (results := results_text(paper)) is not None:
        for nid, n in nodes.items():
            if n["kind"] != "claim" or not n.get("root") or not HEADLINE.match(str(n.get("section") or "")):
                continue
            gone = [item for item in list_items(str(n["quote"])) if absent_from(item, results)]
            if gone:
                flag("absent-from-results", [nid], f"The claim names {', '.join(gone)}; the Results section never "
                     "mentions " + ("it." if len(gone) == 1 else "them."), severity="major")

    shape = shape_of(nodes, supporters)
    roots = shape["roots"]
    if len(roots) >= 2:
        flat = [r for r in roots if r["depth"] <= 1]
        if len(flat) * 2 > len(roots):
            flag("shallow", [r["id"] for r in flat],
                 f"{len(flat)} of {len(roots)} root claims rest straight on evidence, with no Results claim between.")
        counts = sorted((r["evidence"] for r in roots), reverse=True)
        total = sum(counts)
        if total >= 4 and counts[0] * 3 >= total * 2 and sum(1 for c in counts if c <= 1) >= 1:
            heavy = [r["id"] for r in roots if r["evidence"] == counts[0]]
            thin = [r["id"] for r in roots if r["evidence"] <= 1]
            flag("uneven", heavy + thin,
                 f"{'; '.join(named(nodes[x], 80) for x in heavy)} holds {counts[0]} of {total} pieces of evidence; "
                 f"{'; '.join(named(nodes[x], 80) for x in thin)} rest on one or none.")

    linked = {link["from"] for link in links} | {link["to"] for link in links}
    linked |= {x for link in links for x in link.get("answered_by") or []}
    for nid, n in nodes.items():
        if nid not in linked and not n.get("root") and not SCENE.match(str(n.get("section") or "")) \
                and not METHODS.search(str(n.get("section") or "")):
            flag("unlinked", [nid], "The paper states this but the map ties it to no claim.", severity="info")
    return flags


def restates(step: dict, claim: dict) -> bool:
    """Whether a claim under another says the same thing (most of its content words are the other's): the headline's
    own finding in other words, in whatever section, is no single point of failure."""
    def content(n: dict) -> set[str]:
        return {stem(w) for w in re.findall(r"[^\W\d_]+", norm(str(n.get("quote") or ""))) if len(w) >= 4
                and w not in STOP}
    a, b = content(step), content(claim)
    return bool(a and b) and len(a & b) >= 0.5 * min(len(a), len(b))


def shape_of(nodes: dict, supporters: dict) -> dict:
    """Each root claim's depth (the longest chain of supports down to the paper's evidence) and its evidence count."""
    def depth(nid: str, seen: frozenset = frozenset()) -> int:
        below = [b for b in supporters.get(nid, []) if b not in seen]
        return 0 if not below else 1 + max(depth(b, seen | {nid}) for b in below)

    def evidence(nid: str, seen: frozenset = frozenset()) -> set[str]:
        out = {nid} if nodes[nid]["kind"] == "evidence" else set()
        for b in supporters.get(nid, []):
            if b not in seen:
                out |= evidence(b, seen | {nid})
        return out

    roots = [{"id": nid, "depth": depth(nid), "evidence": len(evidence(nid) - {nid})}
             for nid, n in nodes.items() if n.get("root")]
    depths = sorted(r["depth"] for r in roots)
    return {"roots": roots, "median_depth": statistics.median_low(depths) if depths else 0,
            "max_depth": max(depths, default=0)}


def shape_line(doc: dict) -> tuple[dict, str]:
    nodes = {n["id"]: n for n in doc.get("nodes") or []}
    shape = shape_of(nodes, supporters_of(doc))
    return shape, (f"{len(nodes)} nodes, {len(doc.get('links') or [])} links. Root claims: {len(shape['roots'])}; "
                   f"median depth {shape['median_depth']}, deepest {shape['max_depth']}.")


def flags_markdown(flags: list[dict], doc: dict) -> str:
    nodes = {n["id"]: n for n in doc.get("nodes") or []}
    shape, line = shape_line(doc)
    lines = ["# The argument map's flags", "", f"{line} {len(flags)} flags.", "",
             "| Root | Depth | Evidence |", "|---|---|---|",
             *[f"| {clip(nodes[r['id']]['quote'], 80)} | {r['depth']} | {r['evidence']} |" for r in shape["roots"]], ""]
    by: dict[str, list[dict]] = defaultdict(list)
    for f in flags:
        by[f["kind"]].append(f)
    for kind, group in by.items():
        lines += [f"## {kind} ({len(group)})", ""]
        for f in group:
            lines.append(f"- {f['why']}")
            for nid in f["nodes"][:4]:
                n = nodes[nid]
                lines.append(f"  - {named(n)}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


# ---------- the stage's findings ----------

def verbatim(quote: str, paper: str) -> str | None:
    """The paper's own words for a map quote (which the check matched after setting case and markup aside), or
    None when they cannot be found again or are under three words."""
    words = re.findall(r"[^\W_]+", unicodedata.normalize("NFKC", str(quote)))
    if len(words) < 3:
        return None
    m = re.search(r"[\W_]+".join(re.escape(w) for w in words), paper, re.IGNORECASE)
    if not m or "@rev" in m.group(0):
        return None
    end = m.end()
    tail = re.match(r"[%‰°)\]}]+", paper[end:])  # "(37%)" keeps its "%)", never cut to "(37"
    if tail and str(quote).rstrip(" .,;:\"'”’").endswith(tail.group(0)[-1]):
        end += tail.end()
    elif tail and "%" in tail.group(0) and "%" in str(quote):
        end += tail.group(0).index("%") + 1
    found = paper[m.start():end]
    if found.count("(") > found.count(")"):  # a bracket the quote opened closes within a few characters
        close = re.match(r"[^()\n]{0,12}?\)", paper[end:])
        if close:
            found += close.group(0)
    return found


def root_of(doc: dict, nid: str) -> str | None:
    """The nearest root claim a node carries, up its supports links (its own id when it is a root), or None."""
    nodes = {n["id"]: n for n in doc.get("nodes") or []}
    up: dict[str, list[str]] = defaultdict(list)
    for link in doc.get("links") or []:
        if link.get("type") == "supports":
            up[link["from"]].append(link["to"])
    queue, seen = [nid], {nid}
    while queue:
        x = queue.pop(0)
        if nodes.get(x, {}).get("root"):
            return x
        for y in sorted(up.get(x, [])):
            if y not in seen:
                seen.add(y)
                queue.append(y)
    return None


def grouped(doc: dict, flags: list[dict]) -> list[list[dict]]:
    """The flags as the findings they become: three or more of one kind under one root claim are one finding (A4's
    25 causal claims from observation were 25 findings saying one thing); the rest one each, in the check's order."""
    key = {i: (f["kind"], root_of(doc, f["node"])) for i, f in enumerate(flags) if f["kind"] in GROUPED}
    members: dict[tuple, list[int]] = defaultdict(list)
    for i, k in key.items():
        if k[1] is not None:
            members[k].append(i)
    out, done = [], set()
    for i, f in enumerate(flags):
        if i in done:
            continue
        group = members.get(key.get(i), []) if i in key else []
        if len(group) >= GROUP_AT:
            out.append([flags[j] for j in group])
            done |= set(group)
        else:
            out.append([f])
            done.add(i)
    return out


def finding_items(doc: dict, flags: list[dict], paper: str) -> dict:
    """The items file stage_findings.py writes the report and findings.json from: one finding per flag, or one for
    several flags of one kind under one root claim."""
    nodes = {n["id"]: n for n in doc.get("nodes") or []}
    findings = []
    for i, group in enumerate(grouped(doc, flags), 1):
        if len(group) > 1:
            findings.append(_group_item(i, group, nodes, paper, root_of(doc, group[0]["node"])))
            continue
        f = group[0]
        node = nodes[f["node"]]
        others = [x for x in f["nodes"] if x != f["node"]]
        lead = {"shallow": " The others: ", "uneven": " The others: ", "circular": " The others: "}.get(f["kind"], " It rests on: ")
        rests = ("" if f["kind"] in ("unanswered-attack", "unsupported-intermediate") or not others else lead + "; ".join(
            named(nodes[x]) for x in others[:3])
            + (f"; and {len(others) - 3} more" if len(others) > 3 else "") + ".")
        found = verbatim(node["quote"], paper)
        item = {"id": f"{PREFIX}-{i}", "summary": SUMMARY[f["kind"]],
                "detail": f"Argument map, {f['kind']}, on {named(node, 120)}: {f['why']}{rests}",
                "action": ACTION[f["kind"]], "quote": found, "category": "Claims and evidence",
                "section": str(node.get("section") or "Whole paper"), "severity": f["severity"], "stage": "writing",
                "confidence": "candidate", "decision": False}
        if found is None:
            item["looked_in"] = [f"{node.get('section') or 'the paper'}, the map's {kind_word(node)}: "
                                 f"\"{clip(node['quote'], 120)}\""]
        f["finding_ids"] = [item["id"]]
        findings.append(item)
    _, line = shape_line(doc)
    return {"intro": (f"The paper's argument mapped as a graph and read for its structure only. {line} Each point "
                      "is a question for the authors, never a verdict: the paper may answer it in words the map did "
                      "not catch."), "findings": findings}


def _group_item(i: int, group: list[dict], nodes: dict, paper: str, root: str | None) -> dict:
    """One finding for several flags of one kind under one root claim: the first flagged node quoted, every one
    listed with its own reason."""
    kind = group[0]["kind"]
    order = {"blocker": 0, "major": 1, "minor": 2, "info": 3}
    lead = next((f for f in group if verbatim(nodes[f["node"]]["quote"], paper)), group[0])
    found = verbatim(nodes[lead["node"]]["quote"], paper)
    each = "; ".join(named(nodes[f["node"]], 120) for f in group)
    under = f" under the headline claim \"{clip(nodes[root]['quote'], 120)}\"" if root else ""
    item = {"id": f"{PREFIX}-{i}", "summary": GROUPED[kind].format(n=len(group)),
            "detail": (f"Argument map, {kind}, {len(group)} nodes{under}: "
                       f"{group[0]['why']} The claims: {each}."),
            "action": ACTION[kind], "quote": found, "category": "Claims and evidence",
            "section": str(nodes[lead["node"]].get("section") or "Whole paper"),
            "severity": min((f["severity"] for f in group), key=lambda s: order.get(s, 2)), "stage": "writing",
            "confidence": "candidate", "decision": False}
    if found is None:
        item["looked_in"] = [f"the map's {kind_word(nodes[f['node']])}: \"{clip(nodes[f['node']]['quote'], 80)}\""
                             for f in group]
    for f in group:
        f["finding_ids"] = [item["id"]]
    return item


def map_record(doc: dict, flags: list[dict], paper_name: str | None = None) -> dict:
    """What the dashboard's Argument map tab draws: the nodes, the links, the flags with their findings, the shape."""
    shape, _ = shape_line(doc)
    keep = ("id", "kind", "root", "type", "strength", "section", "quote", "text", "shown_in", "design")
    nodes = [{k: (bool(n[k]) if k == "root" else str(n[k])) for k in keep if n.get(k) is not None}
             | ({"system": shown_system(n)} if shown_system(n) else {}) for n in doc.get("nodes") or []]
    links = [{"source": link["from"], "target": link["to"], "type": link["type"],
              **({"warrant": str(link["warrant"])} if link.get("warrant") else {}),
              **({"answered_by": [str(x) for x in link["answered_by"]]} if link.get("answered_by") else {})}
             for link in doc.get("links") or []]
    return {"paper": paper_name or str(doc.get("paper") or ""), "nodes": nodes, "links": links,
            "flags": [{k: f[k] for k in ("kind", "nodes", "node", "why", "severity", "finding_ids", "graph_only") if k in f}
                      for f in flags],
            "shape": shape}


def _stage_findings() -> Any:
    spec = importlib.util.spec_from_file_location("argmap_stage_findings", STAGE_FINDINGS)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["argmap_stage_findings"] = module
    spec.loader.exec_module(module)
    return module


READING_FIELDS = ("claim", "undermined_by", "answered", "change")


def reading_sheet(doc: dict, paper: str) -> str:
    """The second reader's worksheet: each would-be finding with its flag, and the four fields to fill from the
    paper itself (the precise claim, the passage that undermines it, any passage that answers it, the change)."""
    items = finding_items(doc, check(doc, paper), paper)["findings"]
    lines = ["# A second reading of the argument map's flags. For each item, read the paper (not the map) and fill:",
             "#   claim: the precise claim at stake, copied from the paper",
             "#   undermined_by: the passage (evidence, caveat, method) that undermines it, copied from the paper",
             "#   answered: a passage elsewhere in the paper that answers the point, copied; leave empty when none",
             "#   change: what the authors should change, one sentence; empty when the answer settles the point",
             "# An item becomes a finding with claim, undermined_by and change filled; an answer beside a change is a",
             "# partial one, named in the finding. Any other stays on the graph alone. Leave claim empty when the flag",
             "# names no real problem.",
             "readings:"]
    for item in items:
        lines.append(f"  {item['id']}:")
        lines.append(f"    # {item['summary']} ({item['severity']})")
        lines.append("    # " + " ".join(str(item["detail"]).split())[:600])
        if item.get("quote"):
            lines.append("    # quote: " + " ".join(str(item["quote"]).split())[:300])
        lines += [f"    {k}: null" for k in READING_FIELDS]
    return "\n".join(lines) + "\n"


def gate(items: list[dict], readings: dict, paper: str) -> tuple[list[dict], dict[str, str], list[str]]:
    """The items a second reading holds, the reason each other one stays on the graph alone, and the problems that
    refuse the reading (an item not read, an id the map does not have, a quote the paper lacks)."""
    ids = {i["id"] for i in items}
    problems = [f"The reading names {r}, which is no item of this map." for r in readings if r not in ids]
    problems += [f"{i} has no reading." for i in sorted(ids - set(readings))]
    kept, held = [], {}
    for item in items:
        r = readings.get(item["id"]) or {}
        found = {}
        for key in ("claim", "undermined_by", "answered"):
            if r.get(key):
                found[key] = verbatim(str(r[key]), paper)
                if found[key] is None:
                    problems.append(f"{item['id']}: its {key} is not in the paper: \"{clip(str(r[key]), 120)}\"")
        change = str(r.get("change") or "").strip()
        if not r.get("claim") or not r.get("undermined_by"):
            held[item["id"]] = "the second reading found no claim undermined by the paper's own text"
        elif r.get("answered") and not change:
            held[item["id"]] = f"answered in the paper: \"{clip(str(found.get('answered') or r['answered']), 120)}\""
        elif not change:
            held[item["id"]] = "the second reading named no change"
        else:
            # A change written beside an answer says the answer is partial: the point stands, with the answer named.
            partly = (f" The paper answers it in part: \"{clip(found.get('answered') or '', 160)}\"."
                      if r.get("answered") else "")
            # A grouped flag's item quotes its headline node; the finding quotes the claim the reading is about.
            quote = item.get("quote")
            if found.get("claim") and " ".join(str(found["claim"]).split()) not in " ".join(str(quote or "").split()):
                quote = found["claim"]
            kept.append({**item, "quote": quote, "action": " ".join(change.split()),
                         "detail": f"{item['detail']} Second reading: the claim \"{clip(found['claim'] or '', 160)}\" "
                                   f"is undermined by \"{clip(found['undermined_by'] or '', 160)}\".{partly}"})
    return kept, held, problems


def write_findings(doc: dict, paper_path: Path, run: Path, reading: Path | None = None) -> int:
    paper = paper_path.read_text(encoding="utf-8")
    flags = check(doc, paper)
    items = finding_items(doc, flags, paper)
    if reading is not None:
        readings = (yaml.safe_load(reading.read_text(encoding="utf-8")) or {}).get("readings") or {}
        kept, held, problems = gate(items["findings"], readings, paper)
        if problems:
            print("\n".join(problems))
            return 2
        items["findings"] = kept
        for f in flags:
            if set(f.get("finding_ids") or []) & set(held):
                f["graph_only"] = "; ".join(held[i] for i in f["finding_ids"] if i in held)
                f["finding_ids"] = []
    folder = run / SKILL
    folder.mkdir(parents=True, exist_ok=True)
    items_path = folder / "argument-map.items.yaml"
    items_path.write_text(yaml.safe_dump(items, sort_keys=False, allow_unicode=True, width=120), encoding="utf-8")
    code = _stage_findings().main([str(items_path), "--run", str(run), "--skill", SKILL, "--paper", str(paper_path),
                                   "--heading", "## What the argument map asks"])
    if code == 0:
        (folder / "argument-map.json").write_text(json.dumps(map_record(doc, flags, paper_path.name), indent=2, ensure_ascii=False)
                                                  + "\n", encoding="utf-8")
    return code


# ---------- the fresh agents' folders ----------

METHOD = Path(__file__).resolve().parents[1] / "references" / "method.md"

MAPPER_BRIEF = """# Map this paper's argument

You are mapping the argument of the paper in `paper.md`, in this folder.

1. Read `method.md` whole: it says what a node and a link are, how nodes are named, and the file's form.
2. Read `paper.md` whole.
3. Write `argument.yaml` in this folder, beginning `paper: paper.md`. Every quote is copied word for word from
   `paper.md`. Map what the paper offers, not what it should have offered.

Read and write the files here with whatever your tool gives you, plain shell commands such as `cat` and `sed`
included. Run no check of your own and write no other file: the coordinator checks the map when you are done and
sends back anything the check refuses (a quote the paper lacks, an unknown node, an id that is a code such as C12).
"""

READER_BRIEF = """# Read these points again, from the paper

`reading.yaml`, in this folder, lists points a structural check raised about the paper in `paper.md`. Most are
noise. For each item, read the paper (you are not given the map, on purpose) and fill its four fields in
`reading.yaml` itself, keeping its ids:

- `claim`: the precise claim at stake, copied word for word from `paper.md`;
- `undermined_by`: the passage (evidence, caveat, method) that undermines it, copied word for word;
- `answered`: a passage elsewhere in the paper that answers the point, copied; empty when none;
- `change`: what the authors should change, one sentence; empty when the answer settles the point.

Leave all four empty when the item names no real problem. Of two items on one problem at one place, fill only one.

Read and write the files here with whatever your tool gives you, plain shell commands such as `cat` and `sed`
included. Write no other file: the coordinator reads `reading.yaml` back.
"""


def build_workspace(role: str, paper_path: Path, into: Path, doc: dict | None = None) -> dict:
    """A fresh agent's folder for the mapper or the second reader, and what the coordinator does with it."""
    if into.exists() and any(into.iterdir()):
        raise SystemExit(f"{into} already holds something; give a fresh folder ({into.name}.2).")
    into.mkdir(parents=True, exist_ok=True)
    paper = paper_path.read_text(encoding="utf-8")
    (into / "paper.md").write_text(paper, encoding="utf-8")
    here = into.resolve()
    if role == "mapper":
        shutil.copyfile(METHOD, into / "method.md")
        (into / "brief.md").write_text(MAPPER_BRIEF, encoding="utf-8")
        expect = "argument.yaml"
        after = (f"uv run --script scripts/argmap.py check {here / expect} --paper {paper_path} --md FLAGS.md; "
                 "the map's paper: field may stay paper.md, since --paper names the run's input")
    else:
        (into / "reading.yaml").write_text(reading_sheet(doc or {}, paper), encoding="utf-8")
        (into / "brief.md").write_text(READER_BRIEF, encoding="utf-8")
        expect = "reading.yaml"
        after = (f"uv run --script scripts/argmap.py findings MAP.yaml --paper {paper_path} --run RUN "
                 f"--reading {here / expect}")
    return {"role": role, "workspace": str(here), "brief": str(here / "brief.md"), "expect": expect,
            "run_with": f"models.py run CLI --workspace {here} --brief {here / 'brief.md'} --expect {expect}",
            "then": after}


# ---------- drawings ----------

def tree_markdown(doc: dict) -> str:
    nodes = {n["id"]: n for n in doc.get("nodes") or []}
    under: dict[str, list[tuple[str, str]]] = defaultdict(list)
    for link in doc.get("links") or []:
        under[link["to"]].append((link["type"], link["from"]))
    mark = {"supports": "+", "attacks": "-", "qualifies": "~"}
    lines = ["# Argument map", "", "`+` supports, `-` attacks, `~` qualifies.", ""]

    def walk(nid: str, depth: int, how: str, seen: frozenset) -> None:
        n = nodes[nid]
        tag = "/".join(x for x in (n["kind"], n.get("type"), n.get("strength")) if x)
        lines.append(f"{'  ' * depth}- {how}[{tag}] {n.get('text') or n['quote']}")
        if nid in seen:
            return
        for kind, child in under.get(nid, []):
            walk(child, depth + 1, f"{mark[kind]} ", seen | {nid})

    for nid, n in nodes.items():
        if n.get("root"):
            walk(nid, 0, "", frozenset())
    return "\n".join(lines) + "\n"


KIND_COLOURS = {"claim": ("#eef4fb", "#2c6db5"), "evidence": ("#eef8ef", "#2e8540"), "citation": ("#f4f0fa", "#6b4fa3"),
                "assumption": ("#fdf6e3", "#b7791f"), "caveat": ("#fbefe9", "#c0622d")}
SHAPES = {"claim": ('["', '"]'), "evidence": ('("', '")'), "citation": ('[["', '"]]'), "assumption": ('{{"', '"}}'),
          "caveat": ('>"', '"]')}


def part_of(doc: dict, root: str) -> set[str]:
    """A root claim and every node that reaches it by any link: the part of the map that argues for it."""
    down: dict[str, list[str]] = defaultdict(list)
    for link in doc.get("links") or []:
        down[link["to"]].append(link["from"])
    seen, stack = {root}, [root]
    while stack:
        for x in down.get(stack.pop(), []):
            if x not in seen:
                seen.add(x)
                stack.append(x)
    return seen


def mermaid(doc: dict, flagged: set[str], only: set[str] | None = None) -> str:
    """The map, or the part of it `only` names, as a Mermaid flowchart: shapes and colours by kind, roots thick,
    flagged nodes dashed, attacks red."""
    nodes = {n["id"]: n for n in doc.get("nodes") or [] if only is None or n["id"] in only}
    key = {nid: f"n{i}" for i, nid in enumerate(n["id"] for n in doc.get("nodes") or [])}  # Mermaid's own names
    out = ["flowchart BT"]
    for nid, n in nodes.items():
        label = f"{kind_word(n).capitalize()}: {n.get('text') or n['quote']}"
        label = re.sub(r'["<>{}\[\]|#]', "'", label)[:90]
        left, right = SHAPES[n["kind"]]
        out.append(f"  {key[nid]}{left}{label}{right}")
    styles = []
    shown = [link for link in doc.get("links") or [] if link["from"] in nodes and link["to"] in nodes]
    for i, link in enumerate(shown):
        arrow = {"supports": "-->", "attacks": "-->", "qualifies": "-.->"}[link["type"]]
        out.append(f"  {key[link['from']]} {arrow} {key[link['to']]}")
        if link["type"] == "attacks":
            styles.append(f"  linkStyle {i} stroke:#c0392b,stroke-width:2px")
    out += styles
    for kind, (fill, stroke) in KIND_COLOURS.items():
        out.append(f"  classDef {kind} fill:{fill},stroke:{stroke}")
        members = [key[nid] for nid, n in nodes.items() if n["kind"] == kind]
        if members:
            out.append(f"  class {','.join(members)} {kind}")
    out.append("  classDef root stroke-width:4px")
    out.append("  classDef flagged stroke:#c0392b,stroke-width:2px,stroke-dasharray:5 3")
    roots = [nid for nid, n in nodes.items() if n.get("root")]
    if roots:
        out.append(f"  class {','.join(key[r] for r in roots)} root")
    if flagged & set(nodes):
        out.append(f"  class {','.join(key[x] for x in sorted(flagged & set(nodes)))} flagged")
    return "\n".join(out) + "\n"


def graph_html(diagrams: list[tuple[str, str]], title: str) -> str:
    """The map as one Mermaid diagram per root claim (a whole map of 60 to 150 nodes drew 9,000 to 21,000 pixels wide,
    unreadable at any zoom), each under its heading; nodes under no root last."""
    import html as _html
    parts = "".join(f"<h2>{_html.escape(re.sub(r'[*_`]', '', head))}</h2><pre class='mermaid'>{diagram}</pre>" for head, diagram in diagrams)
    return (f"<!doctype html><html><head><meta charset='utf-8'><title>{title}</title>"
            "<style>body{font-family:sans-serif;margin:16px;background:#fff}h2{font-size:16px;margin:28px 0 6px}"
            "pre.mermaid{overflow:auto}</style></head><body>"
            f"<h1>{title}</h1><p>Blue boxes are claims, green rounded boxes evidence, purple double boxes citations, "
            "yellow diamonds assumptions, orange flags the paper's own caveats; arrows point to what they support, red "
            "ones attack, dashed ones qualify; thick borders are root claims, dashed red ones carry a flag. One diagram "
            "per root claim: a node that carries two roots is drawn under each.</p>"
            f"{parts}"
            "<script type='module'>import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@11.4.1/dist/mermaid.esm.min.mjs';"
            "mermaid.initialize({startOnLoad:true,flowchart:{useMaxWidth:false}});</script></body></html>\n")


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = ap.add_subparsers(dest="command", required=True)
    c = sub.add_parser("check")
    c.add_argument("map", type=Path)
    c.add_argument("--paper", type=Path, required=True)
    c.add_argument("--json", type=Path)
    c.add_argument("--md", type=Path)
    fi = sub.add_parser("findings")
    fi.add_argument("map", type=Path)
    fi.add_argument("--paper", type=Path, required=True)
    fi.add_argument("--run", type=Path, required=True)
    fi.add_argument("--reading", type=Path, help="The second reading (argmap.py reading): only the items it holds "
                                                  "become findings; the rest stay on the graph")
    w = sub.add_parser("workspace", help="A fresh agent's folder and brief: the mapper's, or the second reader's")
    w.add_argument("role", choices=("mapper", "reader"))
    w.add_argument("--paper", type=Path, required=True)
    w.add_argument("--into", type=Path, required=True)
    w.add_argument("--map", type=Path, help="The checked map (the reader's worksheet is written from it)")
    rd = sub.add_parser("reading")
    rd.add_argument("map", type=Path)
    rd.add_argument("--paper", type=Path, required=True)
    rd.add_argument("--out", type=Path, required=True)
    t = sub.add_parser("tree")
    t.add_argument("map", type=Path)
    t.add_argument("--md", type=Path)
    g = sub.add_parser("graph")
    g.add_argument("map", type=Path)
    g.add_argument("--md", type=Path)
    g.add_argument("--html", type=Path)
    args = ap.parse_args(argv)
    if args.command == "workspace":
        if args.role == "reader" and not args.map:
            ap.error("workspace reader needs --map, the checked map its worksheet is written from")
        doc = (yaml.safe_load(args.map.read_text(encoding="utf-8")) or {}) if args.map else None
        if doc is not None and (problems := refusals(doc, args.paper.read_text(encoding="utf-8"))):
            print("\n".join(problems))
            return 2
        print(json.dumps(build_workspace(args.role, args.paper, args.into, doc), indent=2, ensure_ascii=False))
        return 0
    doc = yaml.safe_load(args.map.read_text(encoding="utf-8")) or {}
    if args.command == "graph":
        flagged = {x for f in check(doc) for x in f["nodes"]}
        diagram = mermaid(doc, flagged)
        if args.html:
            nodes = {n["id"]: n for n in doc.get("nodes") or []}
            roots = [nid for nid, n in nodes.items() if n.get("root")]
            covered = set().union(*(part_of(doc, r) for r in roots)) if roots else set()
            diagrams = [(f"Headline claim: {str(nodes[r]['quote'])[:110]}", mermaid(doc, flagged, part_of(doc, r))) for r in roots]
            if rest := set(nodes) - covered:
                diagrams.append(("Under no root claim", mermaid(doc, flagged, rest)))
            args.html.write_text(graph_html(diagrams, f"Argument map: {doc.get('paper', '')}"), encoding="utf-8")
        md = "```mermaid\n" + diagram + "```\n"
        (args.md.write_text(md, encoding="utf-8") if args.md else print(md if not args.html else ""))
        return 0
    if args.command == "tree":
        out = tree_markdown(doc)
        (args.md.write_text(out, encoding="utf-8") if args.md else print(out))
        return 0
    if problems := refusals(doc, args.paper.read_text(encoding="utf-8")):
        print("\n".join(problems))
        return 2
    if args.command == "findings":
        return write_findings(doc, args.paper, args.run, args.reading)
    if args.command == "reading":
        if args.out.exists():
            print(f"{args.out} exists; fill it, or write the next one under a new name.")
            return 2
        args.out.write_text(reading_sheet(doc, args.paper.read_text(encoding="utf-8")), encoding="utf-8")
        return 0
    flags = check(doc, args.paper.read_text(encoding="utf-8"))
    if args.json:
        args.json.write_text(json.dumps({"flags": flags}, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    md = flags_markdown(flags, doc)
    if args.md:
        args.md.write_text(md, encoding="utf-8")
        _, line = shape_line(doc)
        print(f"{len(flags)} flag(s) written to {args.md}. {line}".strip())
    else:
        print(md)
    return 0


if __name__ == "__main__":
    sys.exit(main())
