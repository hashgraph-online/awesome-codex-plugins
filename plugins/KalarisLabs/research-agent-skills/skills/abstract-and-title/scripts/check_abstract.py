#!/usr/bin/env python3
"""Check an abstract, title list, highlights or lay summary against limits and against its source.

Weak drafts fail in predictable ways: over the word limit, a highlight over the character
limit, a missing heading, a number that is not in the notes, "significantly" with no test
behind it, hype words, or chatter such as "Here is your abstract:". This script checks all
of them so the agent does not have to count by eye.

Usage:
    python check_abstract.py draft.txt --source notes.txt --max-words 250
    python check_abstract.py draft.txt --source notes.txt --headings "Background,Methods,Results,Conclusions"
    python check_abstract.py highlights.txt --source notes.txt --lines 3-5 --max-line-chars 85
    python check_abstract.py titles.txt --per-line-max-words 15
    python check_abstract.py draft.txt --req requirements.json --json

--req takes a JSON file (or a flat "key: value" YAML file) with any of the option names
below, e.g. {"max_words": 250, "headings": ["Background", "Methods"]}. Command-line flags win.

Exit codes: 0 no errors (warnings allowed), 1 at least one error, 2 bad input.
Standard library only.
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

HYPE = ["groundbreaking", "ground-breaking", "revolutionary", "revolutionize", "revolutionise", "unprecedented",
        "game-changing", "game changer", "breakthrough", "paradigm shift", "paradigm-shifting", "cutting-edge",
        "remarkable", "unlock", "unlocks", "miracle", "cure", "transformative", "first-ever", "ultra-",
        "boost", "boosts", "dramatically", "extremely", "pivotal", "seamless"]
CHATTER = re.compile(r"^\s*(\**\s*(abstract|summary|highlights|titles?)\s*:?\s*\**\s*$|here (is|are)\b|sure[,!]|"
                     r"certainly[,!]|below (is|are)\b)", re.I)
CITATION = re.compile(r"\\cite\w*\{|\[\d+(?:[,\u2013-]\d+)*\]|\([A-Z][A-Za-z-]+ et al\.,? \d{4}\)")
NUMBER = re.compile(r"\d+(?:[.,]\d+)*")
BULLET = re.compile(r"^\s*(?:[-*\u2022\u2023\u25e6]|\d+[.)])\s+")
SIGNIF = re.compile(r"\bsignifican(t|tly|ce)\b", re.I)
SOURCE_STATS = re.compile(r"\bsignifican|\bp\s*[<=>\u2264]|\bp-value|\bconfidence interval|\b95\s*%", re.I)


def norm_number(tok: str) -> str:
    """Normalise a number token: drop thousands separators and trailing zeros after a decimal point."""
    if re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", tok):
        tok = tok.replace(",", "")
    tok = tok.replace(",", ".") if re.fullmatch(r"\d+,\d+", tok) and len(tok.split(",")[1]) != 3 else tok
    if "." in tok:
        tok = tok.rstrip("0").rstrip(".") or "0"
    return tok


def numbers(text: str) -> set[str]:
    """Return the set of normalised numbers in a text."""
    out = set()
    for m in NUMBER.finditer(text):
        tok = m.group(0).rstrip(".,")
        out.add(norm_number(tok))
        if "," in tok and not re.fullmatch(r"\d{1,3}(,\d{3})+(\.\d+)?", tok):
            out.update(norm_number(p) for p in tok.split(","))
    return out


def word_count(text: str) -> int:
    """Count whitespace-separated tokens that contain a letter or digit (headings included)."""
    return sum(1 for t in text.split() if re.search(r"\w", t))


def parse_range(spec: str | int | None) -> tuple[int, int] | None:
    """Parse "3" or "3-5" into an inclusive (low, high) range."""
    if spec is None:
        return None
    s = str(spec).strip()
    m = re.fullmatch(r"(\d+)(?:\s*-\s*(\d+))?", s)
    if not m:
        raise ValueError(f"bad range '{spec}' (use 3 or 3-5)")
    lo = int(m.group(1))
    return lo, int(m.group(2) or lo)


def load_req(path: Path) -> dict:
    """Load requirements from JSON or a flat key: value YAML subset."""
    text = path.read_text(encoding="utf-8-sig")
    try:
        data = json.loads(text)
        if not isinstance(data, dict):
            raise ValueError("requirements JSON must be an object")
        return data
    except json.JSONDecodeError:
        data = {}
        for line in text.splitlines():
            line = line.split("#", 1)[0].rstrip()
            if not line.strip():
                continue
            if ":" not in line:
                raise ValueError(f"cannot parse requirements line: {line!r}")
            k, v = (x.strip() for x in line.split(":", 1))
            v = v.strip("'\"")
            if v.startswith("[") and v.endswith("]"):
                data[k] = [x.strip().strip("'\"") for x in v[1:-1].split(",") if x.strip()]
            else:
                data[k] = int(v) if v.isdigit() else v
        return data


def content_lines(text: str) -> list[str]:
    """Non-empty lines with bullet markers removed."""
    return [BULLET.sub("", ln).strip() for ln in text.splitlines() if ln.strip()]


def check(text: str, source: str | None, opts: dict) -> dict:
    """Run every check and return a report dict."""
    findings: list[dict] = []

    def add(sev: str, code: str, msg: str) -> None:
        findings.append({"severity": sev, "code": code, "message": msg})

    words = word_count(text)
    lines = content_lines(text)
    if opts.get("max_words") and words > int(opts["max_words"]):
        add("error", "over-word-limit", f"{words} words; limit is {opts['max_words']}. Cut context before results")
    if opts.get("min_words") and words < int(opts["min_words"]):
        add("error", "under-word-minimum", f"{words} words; minimum is {opts['min_words']}")
    if opts.get("max_chars") and len(text.strip()) > int(opts["max_chars"]):
        add("error", "over-char-limit", f"{len(text.strip())} characters; limit is {opts['max_chars']}")

    rng = parse_range(opts.get("lines"))
    if rng and not rng[0] <= len(lines) <= rng[1]:
        want = rng[0] if rng[0] == rng[1] else f"{rng[0]}-{rng[1]}"
        add("error", "line-count", f"{len(lines)} non-empty lines; required {want}")
    if opts.get("max_line_chars"):
        for i, ln in enumerate(lines, 1):
            if len(ln) > int(opts["max_line_chars"]):
                add("error", "line-too-long", f"line {i} has {len(ln)} characters (limit {opts['max_line_chars']}, "
                                              f"spaces included): {ln[:60]}")
    if opts.get("per_line_max_words"):
        for i, ln in enumerate(lines, 1):
            n = word_count(ln)
            if n > int(opts["per_line_max_words"]):
                add("error", "line-too-many-words", f"line {i} has {n} words (limit {opts['per_line_max_words']})")

    headings = opts.get("headings") or []
    if isinstance(headings, str):
        headings = [h.strip() for h in headings.split(",") if h.strip()]
    pos = -1
    for h in headings:
        m = re.search(rf"(?im)^\s*[#*_]*\s*{re.escape(h)}\s*[#*_]*\s*[:.\u2014-]?", text)
        if not m:
            add("error", "missing-heading", f"heading '{h}' not found at the start of a line")
        elif m.start() < pos:
            add("error", "heading-order", f"heading '{h}' is out of the required order")
        else:
            pos = m.start()

    first = next((ln for ln in text.splitlines() if ln.strip()), "")
    if CHATTER.search(first) and not any(first.strip(" *#:").lower() == h.lower() for h in headings):
        add("error", "chatter", f"first line is a label or preamble, not content: {first.strip()[:60]!r}. "
                                "Reply with the text only")

    if source is not None:
        src_nums = numbers(source)
        extra = sorted(numbers(text) - src_nums - {str(x) for x in opts.get("allow_numbers", [])},
                       key=lambda s: (len(s), s))
        if extra:
            add("error", "untraceable-number", f"numbers not in the source: {', '.join(extra)}. Remove them or get them "
                                               "from the authors; never convert or invent figures")
        dropped = sorted(src_nums - numbers(text), key=lambda s: (len(s), s))
        if dropped:
            add("info", "numbers-not-used", f"source numbers not in the draft (fine if deliberate): {', '.join(dropped[:20])}")
        if SIGNIF.search(text) and not SOURCE_STATS.search(source):
            add("error", "unsupported-significance", "'significant(ly)' used but the source reports no test, p-value or CI")
    elif SIGNIF.search(text):
        add("warning", "significance-unchecked", "'significant(ly)' used; pass --source to check it is backed by a test")

    low = text.lower()
    hype = sorted({h for h in HYPE if re.search(rf"(?<![\w-]){re.escape(h)}", low)})
    if hype:
        add("warning", "hype", f"hype words: {', '.join(hype)}. Replace with the number or the plain claim")
    if CITATION.search(text) and not opts.get("allow_citations"):
        add("warning", "citation", "citation in the text; most abstracts and highlights must not cite")
    for i, ln in enumerate(lines, 1):
        for sent in re.split(r"(?<=[.!?])\s+", ln):
            if re.match(r"\d", sent):
                add("warning", "numeral-start", f"line {i}: sentence starts with a numeral ({sent[:30]!r}); spell it out or reword")
                break

    return {"words": words, "characters": len(text.strip()), "lines": len(lines),
            "line_chars": [len(ln) for ln in lines], "findings": findings,
            "ok": not any(f["severity"] == "error" for f in findings)}


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("draft", help="text file with the draft ('-' for stdin)")
    ap.add_argument("--source", help="notes, results or original abstract the draft must not go beyond")
    ap.add_argument("--req", type=Path, help="JSON or flat YAML requirements file")
    ap.add_argument("--max-words", type=int)
    ap.add_argument("--min-words", type=int)
    ap.add_argument("--max-chars", type=int, help="limit on total characters including spaces")
    ap.add_argument("--headings", help="comma-separated headings that must appear, in order")
    ap.add_argument("--lines", help="required number of non-empty lines, e.g. 3 or 3-5")
    ap.add_argument("--max-line-chars", type=int, help="per-line character limit (bullet marker excluded)")
    ap.add_argument("--per-line-max-words", type=int, help="per-line word limit, e.g. for candidate titles")
    ap.add_argument("--allow-number", action="append", default=[], help="number allowed although not in the source")
    ap.add_argument("--allow-citations", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    try:
        text = sys.stdin.read() if args.draft == "-" else Path(args.draft).read_text(encoding="utf-8-sig")
        source = Path(args.source).read_text(encoding="utf-8-sig") if args.source else None
        opts = load_req(args.req) if args.req else {}
        for key in ("max_words", "min_words", "max_chars", "headings", "lines", "max_line_chars", "per_line_max_words"):
            val = getattr(args, key)
            if val is not None:
                opts[key] = val
        opts["allow_numbers"] = list(opts.get("allow_numbers", [])) + args.allow_number
        opts["allow_citations"] = args.allow_citations or opts.get("allow_citations", False)
        parse_range(opts.get("lines"))
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not text.strip():
        print("error: the draft is empty", file=sys.stderr)
        return 2

    rep = check(text, source, opts)
    if args.json:
        print(json.dumps(rep, indent=2, ensure_ascii=False))
    else:
        for f in rep["findings"]:
            print(f"{f['severity']:<7} {f['code']}: {f['message']}")
        print(f"\n{rep['words']} words, {rep['characters']} characters, {rep['lines']} lines: "
              f"{'PASS' if rep['ok'] else 'FAIL'}")
    return 0 if rep["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
