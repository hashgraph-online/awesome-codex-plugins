#!/usr/bin/env python3
"""Check that an answer's citations point at real pages and real quotes in the converted corpus.

Citation form in the answer:  [file.md p.N]  or  [file.md p.N-M]  (the .md name is optional).
A double-quoted passage of 4+ words placed directly before a citation must appear on the cited
page(s) (whitespace and case ignored). Pages come from the `<!-- page: N -->` markers written by
paper_convert.py.

Usage:
    python check_citations.py answer.md --corpus papers_md/ [--json]

Checks per citation: file exists, page exists, quote found. Also reports factual-looking
sentences with no citation at all (sentences containing a digit or "%").
Exit codes: 0 = all citations valid, 1 = problems found, 2 = usage or input error.
Standard library only. No network access.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

PAGE_RE = re.compile(r"<!--\s*page:\s*(\d+)\s*-->")
CITE_RE = re.compile(r"\[([^\[\]]+?)\s+p\.?\s*(\d+)(?:\s*[-\u2013]\s*(\d+))?\]")
QUOTE_RE = re.compile(r"[\"\u201c]([^\"\u201d]{12,})[\"\u201d]\s*(?:\(|\[)?\s*$")


def _squash(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip().lower()


def load_pages(path: Path) -> dict[int, str]:
    """Split a converted file into {page: text} using page markers."""
    text = path.read_text(encoding="utf-8-sig")
    parts = PAGE_RE.split(text)
    pages: dict[int, str] = {}
    for i in range(1, len(parts) - 1, 2):
        pages[int(parts[i])] = pages.get(int(parts[i]), "") + parts[i + 1]
    return pages


def find_file(corpus: Path, name: str) -> Path | None:
    name = name.strip().strip("`")
    for cand in (corpus / name, corpus / (name + ".md")):
        if cand.is_file():
            return cand
    hits = [p for p in corpus.rglob("*.md") if p.name == Path(name).name or p.stem == Path(name).stem]
    return hits[0] if len(hits) == 1 else None


def check(answer: str, corpus: Path) -> tuple[list[dict], int]:
    problems: list[dict] = []
    cache: dict[Path, dict[int, str]] = {}
    n_cites = 0
    for m in CITE_RE.finditer(answer):
        n_cites += 1
        label = m.group(0)
        f = find_file(corpus, m.group(1))
        if f is None:
            problems.append({"kind": "file-not-found", "cite": label, "detail": m.group(1)})
            continue
        pages = cache.setdefault(f, load_pages(f))
        p1 = int(m.group(2))
        p2 = int(m.group(3) or p1)
        wanted = range(p1, p2 + 1)
        missing = [p for p in wanted if p not in pages]
        if missing:
            problems.append({"kind": "page-not-found", "cite": label, "detail": f"pages {missing} not in {f.name}"})
            continue
        qm = QUOTE_RE.search(answer[: m.start()])
        if qm and len(qm.group(1).split()) >= 4:
            q = _squash(qm.group(1)).rstrip(".,;")
            if not any(q in _squash(pages[p]) for p in wanted):
                problems.append({"kind": "quote-not-found", "cite": label, "detail": qm.group(1)[:80]})
    for sent in re.split(r"(?<=[.!?])\s+", answer):
        if re.search(r"\d|%", sent) and not CITE_RE.search(sent) and len(sent.split()) >= 6:
            problems.append({"kind": "uncited-claim", "cite": "-", "detail": sent.strip()[:100]})
    return problems, n_cites


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("answer", type=Path)
    ap.add_argument("--corpus", type=Path, required=True, help="folder of converted .md files")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not args.corpus.is_dir():
        print(f"error: corpus folder not found: {args.corpus}", file=sys.stderr)
        return 2
    try:
        answer = args.answer.read_text(encoding="utf-8-sig")
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    problems, n = check(answer, args.corpus)
    status = "FAIL" if problems or n == 0 else "PASS"
    if n == 0:
        problems.append({"kind": "no-citations", "cite": "-", "detail": "answer contains no [file p.N] citation"})
    if args.json:
        print(json.dumps({"status": status, "citations": n, "problems": problems}, indent=2))
    else:
        for p in problems:
            print(f"{p['kind']}: {p['cite']}: {p['detail']}")
        print(f"{n} citations checked: {status}")
    return 0 if status == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
