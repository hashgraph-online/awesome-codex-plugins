# /// script
# requires-python = ">=3.11"
# dependencies = []
# ///
"""Renumber a manuscript's tables, figures, equations or sections in one pass, as one operation.

    uv run --script numbering.py plan PAPER.md --kind table [--order mention|position] [--map 3=2,2=3]

Renumbering is no edit one stage proposes sentence by sentence: two stages that each propose it write competing
lists, and later edits bring the old labels back. A figures-stage finding ("items are not numbered in order")
names it as the fix, and the revise step runs it once, after every other proposal is applied, over the whole text:
`runs.py renumber RUN --kind table` (which calls this module, applies its edits and records them). `plan` only
prints what it would do: the mapping per series, the edits, the mentions it left as a cited work's, and each
mention it could not decide.

Each series is numbered apart: the main text's (Table 2), the supplement's (Table S2, Supplementary Table 2) and
Extended Data's. Tables and figures take the order of their first mention outside their own caption (`--order
mention`, their default; an item never mentioned follows, in the order of its caption); sections and equations
take the order in which they stand (`--order position`). A section's subsections follow it (Section 3.2 becomes
4.2). `--map` gives the mapping instead, for a series the authors order themselves.

A mention is left as it is, and listed, when it names another work's item (in one pair of brackets with a
citation, "Table 2 of Smith et al.", "their Figure 4", anything after the reference list), names a number no
caption or heading of the series defines, or is a range whose new numbers would not be a range. A LaTeX manuscript
numbers its items itself: reorder its environments instead.
"""
from __future__ import annotations

import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

KINDS = ("table", "figure", "equation", "section")
NOUN = {"table": r"Tables?|Tabs?\.", "figure": r"Figures?|Figs?\.", "equation": r"Equations?|Eqs?\.",
        "section": r"Sections?|Sects?\.|§§?"}
WORD = {"table": "Table", "figure": "Figure", "equation": "Equation", "section": "Section"}
PREFIX = r"(?P<pre>(?:Supplementary|Suppl\.|Extended\s+Data)\s+)?"
NUM = r"\(?S?\d{1,3}(?:\.\d{1,3})*[A-Za-z]?(?![\w])\)?"
SEP = r"\s*(?:,\s*(?:and\s+|&\s*)?|and\s+|&\s*|or\s+|[-–—]|to\s+)\s*"
NUMBER = re.compile(r"\(?(?P<s>S)?(?P<n>\d{1,3}(?:\.\d{1,3})*)(?P<panel>[A-Za-z]?)\)?|(?P<dash>[-–—]|\bto\b)", re.I)
# The supplement attached to an eLife figure ("Figure 3—figure supplement 1"): the 3 is Figure 3's; the 1 is not ours.
ATTACHED = re.compile(r"\s*[-–—]\s*(?:figure\s+supplements?|source\s+(?:data|code)|videos?|animations?)\b", re.I)
HIDDEN = re.compile(r"<!--.*?-->|^\s{0,3}(`{3,}|~{3,})[^\n]*\n.*?^\s{0,3}\1[^\n]*$|`[^`\n]+`", re.S | re.M)
REFERENCES_START = re.compile(r"^(?:#{1,6}\s*)?\**(?:References|Bibliography|Literature cited|Works cited)\**\s*$",
                              re.I | re.M)
CITED_WORK = re.compile(r"\bet\s+al\b|[A-Z][A-Za-z-]+,?\s+(?:19|20)\d{2}[a-z]?\b|\[\d+(?:[,–-]\s*\d+)*\]|\[@|\bref\.")
OF_WORK_AFTER = re.compile(r"^\s+(?:of|in|from)\s+(?:the\s+)?(?:[A-Z][\w-]+(?:\s+(?:et al\.?|and\s+[A-Z][\w-]+))?|"
                           r"refs?\.|reference|\[\d|\[@|\\cite)")
OF_WORK_BEFORE = re.compile(r"(?:\btheir|\bits|\bthe authors'|\b[A-Z][\w-]+(?:\s+et al\.?)?'s?)\s+"
                            r"(?:Supplementary\s+|Extended Data\s+)?$")
LATEX = re.compile(r"\\(?:documentclass|begin\{document\}|section\{)")


def mention_pattern(kind: str) -> re.Pattern[str]:
    return re.compile(rf"(?<![\w]){PREFIX}(?P<noun>{NOUN[kind]})\s*(?P<list>{NUM}(?:{SEP}{NUM})*)", re.I)


def caption_pattern(kind: str) -> re.Pattern[str]:
    """A caption's own label at a line's start: "**Table 2.**", "Table S1:", "![Figure 3. ...](f.png)"."""
    return re.compile(rf"^[ \t]*(?:!\[)?[*_]{{0,3}}[ \t]*{PREFIX}(?P<noun>{NOUN[kind]})[ \t]*(?P<s>S)?"
                      rf"(?P<n>\d{{1,3}}(?:\.\d{{1,3}})?)(?![\w.]\d)[*_]{{0,3}}[ \t]*(?=[.:|—–-])", re.I | re.M)


SECTION_HEADING = re.compile(r"^#{1,6}[ \t]+(?:\*\*)?(?P<n>\d{1,2})(?=(?:\.\d{1,2})*\.?[ \t])", re.M)
EQUATION_LABEL = re.compile(r"\\tag\{(?P<n>\d{1,3}(?:\.\d{1,3})?)\}|\$\$[ \t]*\((?P<m>\d{1,3}(?:\.\d{1,3})?)\)[ \t]*$",
                            re.M)


@dataclass
class Label:
    series: str      # "" the main text's, "S" the supplement's, "ED" Extended Data's
    key: str         # what the mapping maps: "3" (Section 3.2's key is "3"), "3.2" for an equation so numbered
    start: int       # the span of the number to rewrite, without an S, a panel letter or a subsection
    end: int
    line: int
    definition: bool = False
    cited_work: bool = False
    why: str = ""    # set when the mention is left undecided


@dataclass
class Plan:
    kind: str
    order: str
    series: dict[str, dict] = field(default_factory=dict)
    edits: list[dict] = field(default_factory=list)
    changes: list[dict] = field(default_factory=list)
    cited_work: list[dict] = field(default_factory=list)
    undecided: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {"kind": self.kind, "order": self.order, "series": self.series,
                "in_order": not self.changes, "changes": self.changes, "edits": self.edits,
                "cited_work": self.cited_work, "undecided": self.undecided}


def series_of(pre: str | None, s: str | None) -> str:
    if pre and pre.lower().startswith("extended"):
        return "ED"
    return "S" if pre or s else ""


def hidden_spans(text: str) -> list[tuple[int, int]]:
    spans = [(m.start(), m.end()) for m in HIDDEN.finditer(text)]
    refs = REFERENCES_START.search(text)
    if refs is not None:
        spans.append((refs.start(), len(text)))
    return spans


def of_a_cited_work(text: str, at: int, end: int) -> bool:
    """Whether the mention at `at`..`end` names another work's item: named as that work's, or in one pair of
    brackets with a citation."""
    if OF_WORK_BEFORE.search(text[max(0, at - 40):at]) or OF_WORK_AFTER.match(text[end:end + 60]):
        return True
    opened = text.rfind("(", max(0, at - 120), at)
    if opened < 0 or text.find(")", opened, at) >= 0:
        return False
    closed = text.find(")", at, end + 120)
    return closed >= 0 and CITED_WORK.search(text[opened + 1:closed]) is not None


def line_of(text: str, at: int) -> int:
    return text.count("\n", 0, at) + 1


def definitions(text: str, kind: str, hidden: list[tuple[int, int]]) -> list[Label]:
    found = []
    inside = lambda at: any(a <= at < b for a, b in hidden)  # noqa: E731
    if kind in ("table", "figure"):
        for m in caption_pattern(kind).finditer(text):
            if inside(m.start()) or ATTACHED.match(text, m.end("n")):
                continue
            found.append(Label(series_of(m.group("pre"), m.group("s")), m.group("n"), m.start("n"), m.end("n"),
                               line_of(text, m.start()), definition=True))
    elif kind == "section":
        for m in SECTION_HEADING.finditer(text):
            if not inside(m.start()):
                found.append(Label("", m.group("n"), m.start("n"), m.end("n"), line_of(text, m.start()), True))
    else:
        for m in EQUATION_LABEL.finditer(text):
            group = "n" if m.group("n") else "m"
            if not inside(m.start()):
                found.append(Label("", m.group(group), m.start(group), m.end(group), line_of(text, m.start()), True))
    return found


def mentions(text: str, kind: str, hidden: list[tuple[int, int]], defined: set[tuple[str, str]],
             skip: set[int]) -> list[Label]:
    """Every number a mention of KIND names, in text order, with a range's numbers marked by `why` when its new
    numbers cannot be told yet (the caller decides ranges once the mapping is known)."""
    found = []
    for m in mention_pattern(kind).finditer(text):
        if any(a <= m.start() < b for a, b in hidden) or any(m.start("list") <= at < m.end("list") for at in skip):
            continue
        cited = of_a_cited_work(text, m.start(), m.end())
        tokens = list(NUMBER.finditer(m.group("list")))
        base = m.start("list")
        for i, t in enumerate(tokens):
            if t.group("dash"):
                continue
            number = t.group("n")
            key = number.split(".")[0] if kind == "section" else number
            start = base + t.start("n")
            end = start + (len(key) if kind == "section" else len(number))
            label = Label(series_of(m.group("pre"), t.group("s")), key, start, end, line_of(text, start),
                          cited_work=cited)
            dashed = (i > 0 and tokens[i - 1].group("dash")) or (i + 1 < len(tokens) and tokens[i + 1].group("dash"))
            if dashed:
                label.why = "range"
            found.append(label)
    return found


def parse_map(spec: str | None) -> dict[str, dict[str, str]]:
    """"3=2,2=3,S4=S1" as {series: {old: new}}; an S on both sides keeps the supplement's series."""
    out: dict[str, dict[str, str]] = {}
    for part in filter(None, (p.strip() for p in (spec or "").split(","))):
        if "=" not in part:
            raise ValueError(f"--map takes OLD=NEW pairs separated by commas, not {part!r}")
        old, new = (x.strip().upper() for x in part.split("=", 1))
        series = "S" if old.startswith("S") else ""
        if new.startswith("S") != bool(series) or not old.lstrip("S") or not new.lstrip("S"):
            raise ValueError(f"--map {part!r}: both sides name the same series (S2=S1, or 2=1)")
        out.setdefault(series, {})[old.lstrip("S")] = new.lstrip("S")
    return out


def as_int(key: str) -> int | None:
    return int(key) if key.isdigit() else None


def plan(text: str, kind: str, order: str | None = None, mapping: dict[str, dict[str, str]] | None = None) -> Plan:
    if kind not in KINDS:
        raise ValueError(f"--kind is one of {', '.join(KINDS)}")
    if LATEX.search(text):
        raise ValueError("A LaTeX manuscript numbers its items itself (\\label and \\ref): reorder the environments "
                         "or sections instead of renumbering them.")
    order = order or ("mention" if kind in ("table", "figure") else "position")
    hidden = hidden_spans(text)
    defs = definitions(text, kind, hidden)
    defined = {(d.series, d.key) for d in defs}
    found = mentions(text, kind, hidden, defined, skip={d.start for d in defs})
    result = Plan(kind, order)
    maps: dict[str, dict[str, str]] = {}
    for series in sorted({d.series for d in defs} | set(mapping or {})):
        own = [d for d in defs if d.series == series]
        keys = list(dict.fromkeys(d.key for d in own))
        duplicated = [] if kind == "section" else sorted({k for k in keys if sum(d.key == k for d in own) > 1})
        if mapping and series in mapping:
            chosen = dict(mapping[series])
            how = "given"
        else:
            if any(as_int(k) is None for k in keys):
                result.series[series or "main"] = {"defined": keys, "left": "numbers with a dot are not renumbered"}
                continue
            if order == "mention":
                first = list(dict.fromkeys(m.key for m in found if m.series == series and not m.cited_work
                                           and (series, m.key) in defined))
                ranked = first + [k for k in keys if k not in first]
            else:
                ranked = keys
            chosen = {old: str(n) for n, old in enumerate(ranked, 1)}
            how = order
        info = {"defined": keys, "mapping": {k: v for k, v in chosen.items() if k != v}, "by": how}
        if order == "mention" and how == "mention":
            if never := [k for k in keys if not any(m.key == k and m.series == series and not m.cited_work
                                                       for m in found)]:
                info["never_cited"] = never
        if duplicated:
            info["captioned_twice"] = duplicated
        result.series[series or "main"] = info
        maps[series] = chosen

    def where(at: int) -> str:
        start, end = text.rfind("\n", 0, at) + 1, text.find("\n", at)
        return text[start:end if end >= 0 else len(text)].strip()[:160]

    rewrites: list[tuple[int, int, str]] = []
    for label in sorted(defs + found, key=lambda x: x.start):
        prefix = {"S": "S", "ED": "Extended Data "}.get(label.series, "")
        if label.cited_work:
            result.cited_work.append({"line": label.line, "number": prefix + label.key, "text": where(label.start)})
            continue
        chosen = maps.get(label.series)
        if chosen is None:
            if not label.definition and defs:
                result.undecided.append({"line": label.line, "number": prefix + label.key, "text": where(label.start),
                                         "why": "no caption or heading of this series is numbered"
                                                if not any(d.series == label.series for d in defs)
                                                else "this series is not renumbered"})
            continue
        if (label.series, label.key) not in defined:
            if not label.definition:
                result.undecided.append({"line": label.line, "number": prefix + label.key, "text": where(label.start),
                                         "why": f"no {WORD[kind].lower()} {prefix}{label.key} is captioned or "
                                                "numbered in the text: another work's, or a slip"})
            continue
        new = chosen.get(label.key, label.key)
        if label.why == "range":
            continue  # decided below, with its neighbours
        if new != label.key:
            rewrites.append((label.start, label.end, new))
            result.changes.append({"line": label.line, "old": prefix + label.key, "new": prefix + new,
                                   "definition": label.definition, "text": where(label.start)})
    # A range keeps its form only when its new numbers are again a range in the same order.
    for m in mention_pattern(kind).finditer(text):
        if any(a <= m.start() < b for a, b in hidden) or of_a_cited_work(text, m.start(), m.end()):
            continue
        tokens = list(NUMBER.finditer(m.group("list")))
        for i, t in enumerate(tokens):
            if not t.group("dash") or i == 0 or i + 1 >= len(tokens):
                continue
            lo, hi = tokens[i - 1], tokens[i + 1]
            if lo.group("dash") or hi.group("dash"):
                continue
            series = series_of(m.group("pre"), lo.group("s") or hi.group("s"))
            chosen = maps.get(series)
            low, high = (x.group("n").split(".")[0] if kind == "section" else x.group("n") for x in (lo, hi))
            if chosen is None or as_int(low) is None or as_int(high) is None:
                continue
            old = list(range(int(low), int(high) + 1))
            new = [as_int(chosen.get(str(n), str(n))) for n in old]
            if set(new) == set(old):
                continue  # the same items, in another order: the range still names them
            base = m.start("list")
            span_lo = (base + lo.start("n"), base + lo.start("n") + len(low))
            span_hi = (base + hi.start("n"), base + hi.start("n") + len(high))
            if None not in new and sorted(new) == list(range(min(new), max(new) + 1)):
                rewrites += [(*span_lo, str(min(new))), (*span_hi, str(max(new)))]
                prefix = {"S": "S", "ED": "Extended Data "}.get(series, "")
                result.changes.append({"line": line_of(text, span_lo[0]), "old": f"{prefix}{low}–{high}",
                                       "new": f"{prefix}{min(new)}–{max(new)}", "definition": False,
                                       "text": where(span_lo[0])})
            else:
                result.undecided.append({"line": line_of(text, span_lo[0]), "number": f"{low}–{high}",
                                         "text": where(span_lo[0]),
                                         "why": "the range's items are no longer numbered in a row: write them out"})
    result.edits = edits(text, sorted(set(rewrites)), kind, result)
    return result


def edits(text: str, rewrites: list[tuple[int, int, str]], kind: str, result: Plan) -> list[dict]:
    """One edit per paragraph that changes: the lines holding its changed numbers, widened to the paragraph when
    those lines stand elsewhere too, so `runs.py apply` finds each before-text once."""
    if not rewrites:
        return []
    paragraphs = [(m.start(), m.end()) for m in re.finditer(r"(?:[^\n]+\n?)+", text)]
    grouped: dict[tuple[int, int], list[tuple[int, int, str]]] = {}
    for r in rewrites:
        span = next(p for p in paragraphs if p[0] <= r[0] < p[1])
        grouped.setdefault(span, []).append(r)
    mapping = "; ".join(f"{c['old']} → {c['new']}" for c in result.changes if c["definition"]) or \
        "; ".join(sorted({f"{c['old']} → {c['new']}" for c in result.changes}))
    reason = f"Renumbered the {WORD[kind].lower()}s in order ({mapping})."
    out = []
    for (p_start, p_end), items in grouped.items():
        start = text.rfind("\n", p_start, items[0][0]) + 1 or p_start
        start = max(start, p_start)
        end = text.find("\n", items[-1][1], p_end)
        end = p_end if end < 0 else end
        if text.count(text[start:end]) > 1:
            start, end = p_start, p_end
        before = text[start:end].rstrip("\n")
        if text.count(before) > 1:
            for item in items:
                result.undecided.append({"line": line_of(text, item[0]), "number": text[item[0]:item[1]],
                                         "text": before[:160],
                                         "why": "this paragraph stands twice in the text: change it by hand"})
            continue
        after, shift = before, start
        for a, b, new in sorted(items, reverse=True):
            after = after[:a - shift] + new + after[b - shift:]
        out.append({"before": before, "after": after, "reason": reason})
    return out


def main(argv: list[str]) -> int:
    import argparse
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    sub = parser.add_subparsers(dest="command", required=True)
    p = sub.add_parser("plan", help="print the mapping, the edits and what was left, changing nothing")
    p.add_argument("paper", type=Path)
    p.add_argument("--kind", required=True, choices=KINDS)
    p.add_argument("--order", choices=("mention", "position"))
    p.add_argument("--map", dest="mapping")
    args = parser.parse_args(argv)
    text = args.paper.read_text(encoding="utf-8")
    try:
        result = plan(text, args.kind, args.order, parse_map(args.mapping))
    except ValueError as exc:
        print(exc, file=sys.stderr)
        return 2
    print(json.dumps(result.as_dict(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(encoding="utf-8")  # type: ignore[union-attr]
    raise SystemExit(main(sys.argv[1:]))
