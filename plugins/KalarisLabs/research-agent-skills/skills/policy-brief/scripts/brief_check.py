#!/usr/bin/env python3
"""Check a policy brief, white paper summary or technical briefing for plain language and evidence discipline.

Checks:
  * word count against --max-words (the limit comes from the commissioning body, never from this script)
  * a "Key messages" or "Summary" section appears in the first 25% of the text
  * mode advocacy: a "Recommendations" section exists and every recommendation names an actor
  * mode impartial: no recommendation language ("should", "must", "we recommend", "urge")
  * every sentence containing a number carries a source tag such as [S3], a DOI, a URL, or "(Author, 2024)"
  * acronyms are defined at first use
  * reading grade (Flesch-Kincaid) at or below --max-grade (default 12), reported as an estimate
  * placeholder text and unverified markers are listed (not failures when --allow-unverified)

Usage:
    python brief_check.py brief.md --mode advocacy --max-words 1500 --json
    python brief_check.py brief.md --mode impartial --json

Exit codes: 0 = pass, 1 = check failed, 2 = usage/input error. Standard library only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

SOURCE_TAG = re.compile(r"\[(S|E|ref)?\s?\d+[^\]]*\]|10\.\d{4,9}/\S+|https?://\S+|\([A-Z][A-Za-z-]+( et al\.)?,? \d{4}\)")
RECO_WORDS = re.compile(r"\b(should|must|we recommend|i recommend|urge[sd]?|need[s]? to be adopted|ought to)\b", re.IGNORECASE)
ACRONYM = re.compile(r"\b[A-Z][A-Z0-9]{2,}s?\b")
DEFINED = re.compile(r"\(([A-Z][A-Z0-9]{2,})\)")
COMMON_ACRONYMS = {"USA", "UK", "EU", "UN", "NHS", "PDF", "DOI", "URL", "FAQ", "GDP", "CEO", "HTML"}
PLACEHOLDER = re.compile(r"\bTODO\b|\bTBD\b|\[INPUT NEEDED[^\]]*\]|\[UNVERIFIED[^\]]*\]", re.IGNORECASE)


def syllables(word: str) -> int:
    """Estimate the syllable count of an English word."""
    w = re.sub(r"[^a-z]", "", word.lower())
    if not w:
        return 0
    groups = re.findall(r"[aeiouy]+", w)
    n = len(groups)
    if w.endswith("e") and not w.endswith("le") and n > 1:
        n -= 1
    return max(1, n)


def grade(text: str) -> float:
    """Flesch-Kincaid grade level estimate."""
    sents = [s for s in re.split(r"(?<=[.!?])\s+", text) if re.search(r"\w", s)]
    words = re.findall(r"[A-Za-z][A-Za-z'-]*", text)
    if not sents or not words:
        return 0.0
    syl = sum(syllables(w) for w in words)
    return round(0.39 * len(words) / len(sents) + 11.8 * syl / len(words) - 15.59, 1)


def headings(text: str) -> list[tuple[int, str]]:
    """Return (char offset, lower-case heading) pairs."""
    return [(m.start(), m.group(2).strip().lower()) for m in re.finditer(r"^(#{1,4})\s+(.+?)\s*$", text, re.MULTILINE)]


def check(text: str, mode: str, max_words: int | None, max_grade: float, allow_unverified: bool) -> tuple[list[dict], dict]:
    """Return (findings, stats)."""
    out: list[dict] = []

    def add(sev: str, code: str, msg: str) -> None:
        out.append({"severity": sev, "code": code, "message": msg})

    body = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
    words = len(re.findall(r"\b[\w'’-]+\b", re.sub(r"^#{1,6}\s+", "", body, flags=re.MULTILINE)))
    if max_words is not None and words > max_words:
        add("error", "too-long", f"{words} words exceeds the limit {max_words}")
    hs = headings(body)
    summary = [o for o, h in hs if re.search(r"key (messages|findings|points)|summary|at a glance|overview", h)]
    if not summary:
        add("error", "no-summary", "no Key messages / Summary / Overview heading")
    elif summary[0] > 0.25 * max(len(body), 1):
        add("error", "summary-late", "summary appears after the first 25% of the text; move it to the top")
    reco = [(o, h) for o, h in hs if "recommend" in h]
    if mode == "advocacy":
        if not reco:
            add("error", "no-recommendations", "advocacy mode needs a Recommendations section")
        else:
            start = reco[0][0]
            nxt = [o for o, _ in hs if o > start]
            section = body[start: nxt[0] if nxt else len(body)]
            items = [ln for ln in section.splitlines() if re.match(r"\s*(\d+[.)]|[-*])\s+", ln)]
            if not items:
                add("error", "recommendations-not-list", "list the recommendations as numbered or bulleted items")
            for ln in items:
                if not re.search(r"\b(the|a)?\s*(ministry|department|government|agency|council|committee|parliament|"
                                 r"funder|regulator|university|institution|minister|commission|board|authority|"
                                 r"legislature|congress|office|municipality|city|state|national|federal)\b|\[ACTOR:", ln,
                                 re.IGNORECASE):
                    add("warning", "recommendation-no-actor", f"name who must act: '{ln.strip()[:70]}'")
    else:
        for m in RECO_WORDS.finditer(body):
            add("error", "recommendation-language", f"impartial brief uses '{m.group(0)}'; describe options and trade-offs instead")
    unsourced = []
    for s in re.split(r"(?<=[.!?])\s+|\n+", body):
        if re.search(r"\d", s) and not s.lstrip().startswith("#") and not SOURCE_TAG.search(s) and len(s.split()) > 3:
            unsourced.append(s.strip()[:80])
    for s in unsourced[:20]:
        add("error", "number-no-source", f"sentence with a number has no source tag: '{s}'")
    defined = set(DEFINED.findall(body)) | COMMON_ACRONYMS
    seen = set()
    for m in ACRONYM.finditer(body):
        a = m.group(0).rstrip("s")
        if a in seen or a in defined:
            continue
        seen.add(a)
        add("warning", "acronym-undefined", f"'{a}' is used without a definition such as 'Full name ({a})'")
    g = grade(body)
    if g > max_grade:
        add("warning", "reading-grade", f"estimated reading grade {g} is above {max_grade}; shorten sentences and words")
    ph = PLACEHOLDER.findall(body)
    if ph and not allow_unverified:
        add("error", "placeholder", f"{len(ph)} placeholder or [UNVERIFIED]/[INPUT NEEDED] marker(s) remain")
    return out, {"words": words, "reading_grade_estimate": g, "mode": mode}


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("brief", help="brief.md")
    ap.add_argument("--mode", choices=("advocacy", "impartial"), required=True)
    ap.add_argument("--max-words", type=int, help="limit set by the commissioning body")
    ap.add_argument("--max-grade", type=float, default=12.0)
    ap.add_argument("--allow-unverified", action="store_true", help="do not fail on remaining markers")
    ap.add_argument("--json", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        text = Path(args.brief).read_text(encoding="utf-8-sig")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    findings, stats = check(text, args.mode, args.max_words, args.max_grade, args.allow_unverified)
    errors = [f for f in findings if f["severity"] == "error"]
    report = {"tool": "brief_check", "status": "fail" if errors else "pass", "file": args.brief, **stats,
              "errors": len(errors), "warnings": len(findings) - len(errors), "findings": findings,
              "note": "Heuristic: sentence and acronym detection are approximate; a human must check that cited sources say what the text claims."}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"{report['status'].upper()}: {stats['words']} words, grade ~{stats['reading_grade_estimate']}, {len(errors)} errors")
        for f in findings:
            print(f"  {f['severity']:7} {f['code']:24} {f['message']}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
