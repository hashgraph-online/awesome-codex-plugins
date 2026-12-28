#!/usr/bin/env python3
"""Check that a converted reference file lost nothing important.

Compares a SOURCE library with the CONVERTED file (BibTeX, RIS or CSL-JSON, inferred from
the extension) after parsing both with convert_refs.py. Checks: reference count, duplicate
keys, DOI set, and per matched entry: year, first-author family name, title, container.

Usage:
    python check_roundtrip.py library.ris references.bib [--json]

Exit codes: 0 = no differences, 1 = differences found, 2 = usage or parse error.
Standard library only. No network access.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import convert_refs as cr  # noqa: E402


def _norm(s: str) -> str:
    s = re.sub(r"[{}\\]", "", s or "").lower()
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def _doi(item: dict) -> str:
    d = (item.get("DOI") or "").strip().lower()
    return re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", d)


def _year(item: dict):
    try:
        return item["issued"]["date-parts"][0][0]
    except (KeyError, IndexError, TypeError):
        return None


def _first_author(item: dict) -> str:
    a = item.get("author") or []
    return _norm(a[0].get("family") or a[0].get("literal") or "") if a else ""


def load(path: Path) -> list[dict]:
    fmt = cr.EXT.get(path.suffix.lower())
    if not fmt:
        raise ValueError(f"cannot infer format from extension {path.suffix!r}")
    return cr.FORMATS[fmt][0](path.read_text(encoding="utf-8-sig"))


def compare(src: list[dict], dst: list[dict]) -> list[dict]:
    """Return a list of findings (dicts with kind, ref, detail)."""
    out: list[dict] = []

    def add(kind: str, ref: str, detail: str) -> None:
        out.append({"kind": kind, "ref": ref, "detail": detail})

    if len(src) != len(dst):
        add("count", "-", f"source has {len(src)} references, converted has {len(dst)}")
    for name, items in (("source", src), ("converted", dst)):
        for key, n in Counter(i.get("id") for i in items if i.get("id")).items():
            if n > 1:
                add("duplicate-key", str(key), f"key used {n} times in {name}")
    by_doi = {_doi(i): i for i in dst if _doi(i)}
    by_title = {_norm(i.get("title", "")): i for i in dst if i.get("title")}
    for s in src:
        ref = str(s.get("id") or s.get("title", "?")[:40])
        d = by_doi.get(_doi(s)) if _doi(s) else None
        if d is None:
            d = by_title.get(_norm(s.get("title", "")))
        if d is None:
            add("missing", ref, "no entry with the same DOI or title in the converted file")
            continue
        if _doi(s) != _doi(d):
            add("doi", ref, f"DOI {_doi(s) or '-'} -> {_doi(d) or '-'}")
        if _year(s) != _year(d):
            add("year", ref, f"year {_year(s)} -> {_year(d)}")
        if _first_author(s) != _first_author(d):
            add("author", ref, f"first author {_first_author(s) or '-'} -> {_first_author(d) or '-'}")
        if _norm(s.get("title", "")) != _norm(d.get("title", "")):
            add("title", ref, "title text differs")
        if _norm(s.get("container-title", "")) != _norm(d.get("container-title", "")):
            add("container", ref, "journal/book title differs")
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("source", type=Path)
    ap.add_argument("converted", type=Path)
    ap.add_argument("--json", action="store_true", help="machine-readable output")
    args = ap.parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        src, dst = load(args.source), load(args.converted)
    except (OSError, ValueError, IndexError, AttributeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    findings = compare(src, dst)
    status = "PASS" if not findings else "FAIL"
    if args.json:
        print(json.dumps({"status": status, "source_count": len(src), "converted_count": len(dst),
                          "findings": findings}, indent=2))
    else:
        for f in findings:
            print(f"{f['kind']}: {f['ref']}: {f['detail']}")
        print(f"{len(src)} -> {len(dst)} references: {status}")
    return 0 if not findings else 1


if __name__ == "__main__":
    sys.exit(main())
