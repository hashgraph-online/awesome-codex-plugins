#!/usr/bin/env python3
"""Build and gate the novelty overlap matrix: problem / method / data / claim per prior work.

Input is a JSON file the agent fills in after reading each candidate (abstract or full text):

    {
      "idea": {"problem": "...", "method": "...", "data": "...", "claim": "..."},
      "search_report": "hits.json",              # output of search_sources.py (required)
      "candidates": [
        {"id": "10.1234/abc", "id_type": "doi", "title": "...", "year": 2021,
         "evidence": "abstract",                  # abstract | full-text | title-only
         "problem": "same", "method": "partial", "data": "different", "claim": "partial",
         "notes": "uses GNNs for stability but only on soluble proteins"}
      ]
    }

Each dimension takes: same | partial | different | unknown. The script scores overlap
(same=1, partial=0.5, different=0, unknown=0.5 counted as uncertainty), ranks candidates,
picks the closest prior work, and proposes a verdict with a confidence level. It also enforces
the evidence rules: a "no prior work" verdict needs a complete search log, and every candidate
needs a resolvable identifier.

Usage:
    python overlap_matrix.py matrix.json                  # markdown table + verdict
    python overlap_matrix.py matrix.json --json out.json  # machine-readable result
    python overlap_matrix.py matrix.json --min-queries 6 --min-sources 4

Exit codes: 0 gate passed; 1 gate failed (missing log, unresolved IDs, too few searches);
2 bad input. Standard library only.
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

DIMS = ("problem", "method", "data", "claim")
LEVELS = {"same": 1.0, "partial": 0.5, "different": 0.0, "unknown": 0.5}
# Identifier shapes that count as resolvable (checked by pattern; resolution itself is citation-verification's job).
ID_PATTERNS = {
    "doi": r"^10\.\d{4,9}/\S+$",
    "arxiv": r"^(\d{4}\.\d{4,5}|[a-z\-]+(\.[A-Z]{2})?/\d{7})$",
    "pmid": r"^\d{1,9}$",
    "openalex": r"^W\d+$",
    "s2": r"^[0-9a-f]{40}$",
    "nct": r"^NCT\d{8}$",
    "nih_project_num": r"^[0-9A-Z][0-9A-Z\-]{6,}$",
    "nsf_award": r"^\d{7}$",
    "cordis_project": r"^\d{3,9}$",
    "patent_pub_no": r"^[A-Z]{2}\d+[A-Z]\d?$",
    "lens_id": r"^\d{3}-\d{3}-\d{3}-\d{3}-\d{3}$",
}


def check_id(c: dict) -> str | None:
    """Return a problem string if the candidate's identifier is missing or malformed, else None."""
    t, i = c.get("id_type", ""), str(c.get("id", "")).strip()
    if not i or not t:
        return "missing id or id_type"
    pat = ID_PATTERNS.get(t)
    if pat is None:
        return f"id_type '{t}' is not one of {sorted(ID_PATTERNS)}"
    if not re.match(pat, i, flags=re.I if t in ("doi", "nih_project_num") else 0):
        return f"id '{i}' does not look like a {t}"
    return None


def score(c: dict) -> tuple[float, int]:
    """Return (overlap score 0-4, count of unknown dimensions)."""
    vals = [str(c.get(d, "unknown")).lower() for d in DIMS]
    return sum(LEVELS.get(v, 0.5) for v in vals), sum(v not in ("same", "partial", "different") for v in vals)


def verdict(best: dict | None, best_score: float, unknowns: int, complete_log: bool) -> tuple[str, str]:
    """Map the closest candidate's overlap onto a verdict and a confidence."""
    if best is None:
        return ("no-close-prior-work-found", "medium" if complete_log else "low")
    same = {d for d in DIMS if str(best.get(d, "")).lower() == "same"}
    if {"problem", "method", "claim"} <= same:
        v = "already-done"
    elif best_score >= 2.5 or {"problem", "method"} <= same:
        v = "incremental"
    elif best_score >= 1.5:
        v = "partially-novel"
    else:
        v = "novel-relative-to-search"
    weak_evidence = str(best.get("evidence", "")).lower() == "title-only"
    conf = "high" if complete_log and unknowns == 0 and not weak_evidence else "medium"
    if unknowns >= 2 or not complete_log or (weak_evidence and v != "already-done"):
        conf = "low"
    return v, conf


def log_stats(report: dict) -> dict:
    """Summarise a search_sources.py report: distinct queries, sources that answered, failures."""
    log = report.get("log") or []
    answered = {r["source"] for r in log if r.get("status") in ("ok", "empty")}
    return {"queries": len({r.get("query") for r in log}), "sources_answered": sorted(answered),
            "failed": [f"{r['source']}: {r.get('status')} ({r.get('error', '')[:80]})" for r in log
                       if r.get("status") in ("error", "skipped")]}


def build(data: dict, report: dict | None, min_queries: int, min_sources: int) -> dict:
    """Score candidates, apply the gate and return the full result."""
    problems: list[str] = []
    if not isinstance(data.get("idea"), dict) or not all(data["idea"].get(d) for d in DIMS):
        problems.append("idea must state problem, method, data and claim")
    stats = log_stats(report) if report else {"queries": 0, "sources_answered": [], "failed": ["no search report"]}
    complete = stats["queries"] >= min_queries and len(stats["sources_answered"]) >= min_sources
    if not report:
        problems.append("search_report missing: a verdict without a search log is not allowed")
    elif not complete:
        problems.append(f"search log too thin: {stats['queries']} queries (need {min_queries}), "
                        f"{len(stats['sources_answered'])} sources answered (need {min_sources})")
    rows = []
    for c in data.get("candidates") or []:
        s, unk = score(c)
        idp = check_id(c)
        if idp:
            problems.append(f"candidate '{c.get('title', '?')[:50]}': {idp}")
        rows.append({**{k: c.get(k) for k in ("id", "id_type", "title", "year", "evidence", "notes")},
                     **{d: str(c.get(d, "unknown")).lower() for d in DIMS}, "score": s, "unknowns": unk})
    rows.sort(key=lambda r: (-r["score"], r["unknowns"]))
    best = rows[0] if rows else None
    v, conf = verdict(best, best["score"] if best else 0.0, best["unknowns"] if best else 0, complete)
    if best is None and report and not complete:
        v = "inconclusive"
    return {"verdict": v, "confidence": conf, "closest": best, "matrix": rows, "search": stats,
            "gate": {"passed": not problems, "problems": problems}}


def to_markdown(res: dict) -> str:
    """Render the matrix and verdict as markdown."""
    lines = ["| Rank | Prior work (ID) | Year | Problem | Method | Data | Claim | Score | Evidence |",
             "|---:|---|---|---|---|---|---|---:|---|"]
    for i, r in enumerate(res["matrix"], 1):
        lines.append(f"| {i} | {(r.get('title') or '')[:60]} ({r.get('id_type')}:{r.get('id')}) | {r.get('year') or '?'} | "
                     f"{r['problem']} | {r['method']} | {r['data']} | {r['claim']} | {r['score']:.1f} | "
                     f"{r.get('evidence') or '?'} |")
    c = res["closest"]
    lines += ["", f"**Verdict:** {res['verdict']} (confidence: {res['confidence']})",
              f"**Closest prior work:** {c['title']} ({c['id_type']}:{c['id']})" if c else
              "**Closest prior work:** none found in the logged search",
              f"**Search:** {res['search']['queries']} queries; sources answered: "
              f"{', '.join(res['search']['sources_answered']) or 'none'}"]
    if res["search"]["failed"]:
        lines.append("**Not searched / failed:** " + "; ".join(res["search"]["failed"]))
    if res["gate"]["problems"]:
        lines += ["", "**GATE FAILED:**"] + [f"- {p}" for p in res["gate"]["problems"]]
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("matrix", type=Path)
    ap.add_argument("--json", type=Path)
    ap.add_argument("--min-queries", type=int, default=6, help="distinct queries required in the log (default 6)")
    ap.add_argument("--min-sources", type=int, default=3, help="sources that must have answered (default 3)")
    args = ap.parse_args(argv)
    try:
        data = json.loads(args.matrix.read_text(encoding="utf-8"))
        if not isinstance(data, dict):
            print(f"error: {args.matrix}: expected a JSON object, got {type(data).__name__}", file=sys.stderr)
            return 2
        report = None
        if data.get("search_report"):
            rp = Path(data["search_report"])
            rp = rp if rp.is_absolute() else args.matrix.parent / rp
            report = json.loads(rp.read_text(encoding="utf-8"))
            if not isinstance(report, dict):
                print(f"error: {rp}: expected a JSON object, got {type(report).__name__}", file=sys.stderr)
                return 2
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    res = build(data, report, args.min_queries, args.min_sources)
    print(to_markdown(res))
    if args.json:
        args.json.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
    return 0 if res["gate"]["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
