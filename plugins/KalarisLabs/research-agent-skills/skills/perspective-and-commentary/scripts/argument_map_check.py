#!/usr/bin/env python3
"""Check an argument map for a perspective, commentary, opinion piece or position paper.

Every sentence of argument is a row. A factual premise must carry a source; an opinion must be
labelled as opinion; the central position must be short; at least one real counter-argument must
be answered. The script checks structure only; it cannot judge whether an argument is sound.

Input: CSV or JSON list with columns
    id, kind, text, source, supports, status
  kind     position | premise | opinion | counter | reply
  source   DOI, URL, evidence-ledger ID (E12) or the word "none" (only for opinion)
  supports id of the row this row backs (premise/opinion -> position or counter; reply -> counter)
  status   verified | unverified | missing   (verified = the user or you opened the source)

Usage:
    python argument_map_check.py map.csv --json
    python argument_map_check.py map.csv --min-counters 2 --max-position-sentences 3 --json

Exit codes: 0 = pass, 1 = check failed, 2 = usage/input error. Standard library only.
"""

from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

KINDS = {"position", "premise", "opinion", "counter", "reply"}
STATUSES = {"verified", "unverified", "missing"}
SOURCE_OK = re.compile(r"(10\.\d{4,9}/\S+|https?://\S+|\bE\d+\b|\bPMID:?\s*\d+|arXiv:\s*\d{4}\.\d{4,5})", re.IGNORECASE)
HEDGE_FREE_ABSOLUTE = re.compile(r"\b(everyone agrees|it is well known|all experts|no one disputes|"
                                 r"the consensus is|studies show|research shows|scientists agree)\b", re.IGNORECASE)
STRAWMAN = re.compile(r"\b(some people (think|say|claim)|critics (might|may) (say|argue)|one might (say|object))\b",
                      re.IGNORECASE)


def load(path: Path) -> list[dict]:
    """Read rows from CSV or JSON."""
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        rows = data.get("rows", data) if isinstance(data, dict) else data
    else:
        rows = list(csv.DictReader(text.splitlines()))
    if not isinstance(rows, list) or not rows:
        raise ValueError("argument map has no rows")
    return [{k.strip().lower(): ("" if v is None else str(v).strip()) for k, v in r.items()} for r in rows]


def sentences(text: str) -> int:
    """Count sentences by terminal punctuation."""
    return max(1, len(re.findall(r"[.!?](?:\s|$)", text)))


def check(rows: list[dict], min_counters: int, max_pos: int) -> list[dict]:
    """Return findings."""
    out: list[dict] = []

    def add(sev: str, code: str, rid: str | None, msg: str) -> None:
        out.append({"severity": sev, "code": code, "id": rid, "message": msg})

    ids = [r.get("id", "") for r in rows]
    if len(set(ids)) != len(ids) or "" in ids:
        add("error", "bad-ids", None, "every row needs a unique non-empty id")
    byid = {r.get("id", ""): r for r in rows}
    positions = [r for r in rows if r.get("kind") == "position"]
    if len(positions) != 1:
        add("error", "position-count", None, f"exactly one 'position' row is required, found {len(positions)}")
    for p in positions:
        if sentences(p.get("text", "")) > max_pos:
            add("error", "position-too-long", p["id"], f"position must fit in {max_pos} sentences")
    for r in rows:
        rid, kind = r.get("id", ""), r.get("kind", "")
        if kind not in KINDS:
            add("error", "bad-kind", rid, f"kind '{kind}' not in {sorted(KINDS)}")
            continue
        if r.get("status", "") not in STATUSES:
            add("error", "bad-status", rid, f"status must be one of {sorted(STATUSES)}")
        text, src = r.get("text", ""), r.get("source", "")
        if not text:
            add("error", "empty-text", rid, "text is empty")
        if kind in ("premise", "counter") and not SOURCE_OK.search(src):
            add("error", "premise-no-source", rid, f"{kind} needs a DOI, URL, E-ID or PMID as source")
        if kind in ("premise", "counter") and r.get("status") == "unverified":
            add("warning", "premise-unverified", rid, "source not opened; mark text [UNVERIFIED] in the draft")
        if kind == "opinion" and src.lower() not in ("none", ""):
            add("warning", "opinion-with-source", rid, "opinion with a source: should this be a premise?")
        if HEDGE_FREE_ABSOLUTE.search(text):
            add("error", "invented-consensus", rid, "'everyone agrees / studies show' style claim needs a named source")
        if kind == "counter" and STRAWMAN.search(text):
            add("warning", "strawman-risk", rid, "counter-argument is phrased vaguely; name who argues it and cite")
        target = r.get("supports", "")
        if kind in ("premise", "opinion", "reply") and target not in byid:
            add("error", "orphan", rid, f"'supports' must name an existing row id, got '{target}'")
    counters = [r for r in rows if r.get("kind") == "counter"]
    if len(counters) < min_counters:
        add("error", "too-few-counters", None, f"need {min_counters} counter-argument(s), found {len(counters)}")
    for c in counters:
        if not any(r.get("kind") == "reply" and r.get("supports") == c.get("id") for r in rows):
            add("error", "counter-unanswered", c.get("id"), "no 'reply' row answers this counter-argument")
    pid = positions[0]["id"] if len(positions) == 1 else None
    if pid and not any(r.get("kind") in ("premise",) and r.get("supports") == pid for r in rows):
        add("error", "position-unsupported", pid, "no premise supports the position")
    return out


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("map", help="argument map (.csv or .json)")
    ap.add_argument("--min-counters", type=int, default=1)
    ap.add_argument("--max-position-sentences", type=int, default=3)
    ap.add_argument("--json", action="store_true")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    try:
        rows = load(Path(args.map))
    except (OSError, ValueError, csv.Error) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    findings = check(rows, args.min_counters, args.max_position_sentences)
    errors = [f for f in findings if f["severity"] == "error"]
    report = {"tool": "argument_map_check", "status": "fail" if errors else "pass", "rows": len(rows),
              "errors": len(errors), "warnings": len(findings) - len(errors), "findings": findings,
              "note": "Structure only; soundness of the argument and truth of sources are not judged."}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"{report['status'].upper()}: {len(rows)} rows, {len(errors)} errors")
        for f in findings:
            print(f"  {f['severity']:7} {f['code']:22} {f['id'] or '-'}: {f['message']}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
