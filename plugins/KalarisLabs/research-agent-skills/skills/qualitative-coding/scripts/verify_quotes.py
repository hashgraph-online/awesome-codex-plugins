"""Verify that every coded quotation really exists in the transcripts (the main hallucination risk when an LLM does a first
coding pass), that the speaker matches, and that codes belong to the codebook.

Usage:
  python verify_quotes.py codings.csv --transcripts transcripts/ [--codebook codebook.csv] [--min-words 3] [--json]

codings.csv columns: code,file,quote   (optional: speaker)
codebook.csv columns: code,definition   (more columns allowed)
Transcript lines may look like "[00:01:23] P01: text" (from transcript_qc.py) or plain text. A quote passes only if it occurs
verbatim in the named file (case, spacing and curly/straight quotes ignored; [...] ellipses split the quote into parts that must
occur in order). A near match is reported with the exact transcript text so the coding can be corrected, but it still FAILS.

Exit codes: 0 all quotes verified, 1 any failure, 2 usage/input error.
"""

from __future__ import annotations

import argparse
import csv
import difflib
import json
import re
import sys
from pathlib import Path

TURN = re.compile(r"^\[(\d\d:\d\d:\d\d)\]\s*([^:]{1,40}):\s*(.*)$")


def norm(s: str) -> str:
    s = s.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"')
    return re.sub(r"\s+", " ", s.lower()).strip()


def load_transcript(path: Path) -> tuple[str, list[tuple[int, int, str]]]:
    """Return normalised full text and turn spans (start, end, speaker) inside it."""
    full, spans, cur = "", [], 0
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        m = TURN.match(line)
        sp, body = (m.group(2).strip(), m.group(3)) if m else ("", line)
        nb = norm(body)
        if not nb:
            continue
        spans.append((len(full) + (1 if full else 0), len(full) + (1 if full else 0) + len(nb), sp))
        full += (" " if full else "") + nb
    return full, spans


def find_part_spans(full: str, quote: str) -> list[tuple[int, int]] | None:
    """(start, end) of every [...]-separated part of the quote, found in order; None if any part is missing."""
    pos, found = 0, []
    for part in [p for p in re.split(r"\[\.\.\.\]|\u2026|\.\.\.", quote) if norm(p)]:
        needle = norm(part).strip(" .,;")
        i = full.find(needle, pos)
        if i < 0:
            return None
        found.append((i, i + len(needle)))
        pos = i + len(needle)
    return found or None


def find_parts(full: str, quote: str) -> int | None:
    """Start of the first matched part (kept for callers that only need the position)."""
    spans = find_part_spans(full, quote)
    return spans[0][0] if spans else None


def speakers_in(spans: list[tuple[int, int, str]], start: int, end: int) -> set[str]:
    """Speakers whose turns overlap [start, end) of the joined transcript text."""
    return {s for a0, b0, s in spans if a0 < end and start < b0}


def best_match(full: str, quote: str) -> tuple[float, str]:
    q = norm(quote)
    if not q or not full:
        return 0.0, ""
    n = len(q)
    best, txt = 0.0, ""
    step = max(1, n // 4)
    for i in range(0, max(1, len(full) - n + 1), step):
        w = full[i:i + n + n // 5]
        r = difflib.SequenceMatcher(None, q, w).ratio()
        if r > best:
            best, txt = r, w
    return round(best, 2), txt


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("codings")
    ap.add_argument("--transcripts", required=True, help="directory of transcript .txt/.md files")
    ap.add_argument("--codebook")
    ap.add_argument("--min-words", type=int, default=3, help="shorter quotes are flagged as too short to verify (default 3)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        rows = list(csv.DictReader(open(a.codings, encoding="utf-8-sig", newline="")))
        if not rows or not {"code", "file", "quote"} <= set(rows[0]):
            raise ValueError("codings.csv needs columns code,file,quote")
        tdir = Path(a.transcripts)
        if not tdir.is_dir():
            raise ValueError(f"not a directory: {a.transcripts}")
        book = {r["code"].strip() for r in csv.DictReader(open(a.codebook, encoding="utf-8-sig", newline=""))} if a.codebook else None
    except (OSError, ValueError, KeyError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    cache: dict[str, tuple[str, list]] = {}
    problems, ok = [], 0
    for n, r in enumerate(rows, 2):
        code, fname, quote = r["code"].strip(), r["file"].strip(), r["quote"].strip()
        def bad(kind: str, **kw):
            problems.append({"row": n, "code": code, "file": fname, "problem": kind, **kw})
        if book is not None and code not in book:
            bad("code_not_in_codebook")
        if len(quote.split()) < a.min_words:
            bad("quote_too_short")
            continue
        p = tdir / fname
        if not p.is_file():
            bad("file_not_found")
            continue
        if fname not in cache:
            cache[fname] = load_transcript(p)
        full, spans = cache[fname]
        parts = find_part_spans(full, quote)
        if parts is None:
            ratio, txt = best_match(full, quote)
            bad("quote_not_verbatim" if ratio >= 0.6 else "quote_not_found", similarity=ratio, closest=txt if ratio >= 0.6 else "")
            continue
        sp = (r.get("speaker") or "").strip()
        if sp:
            # Every part must lie inside turns of the claimed speaker; a quote that runs on into the next
            # speaker's turn is not one speaker's words.
            actual = sorted(set().union(*(speakers_in(spans, a0, b0) for a0, b0 in parts)) - {""})
            if actual and actual != [sp]:
                bad("speaker_mismatch", claimed=sp, actual=" + ".join(actual))
                continue
        if not any(p["row"] == n for p in problems):
            ok += 1
    res = {"checked": len(rows), "verified": ok, "problems": problems,
           "not_checked": "whether the quote supports the code; that is the analyst's judgement"}
    if a.json:
        print(json.dumps(res, indent=2, ensure_ascii=False))
    else:
        print(f"{ok}/{len(rows)} verified")
        for p in problems:
            print(f"- row {p['row']} [{p['code']}] {p['problem']}" + (f" closest: {p['closest']!r}" if p.get("closest") else ""))
    return 1 if problems else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
