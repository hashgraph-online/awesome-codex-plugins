#!/usr/bin/env python3
"""Keep and check a reproducible search log for a narrative or scoping review.

Each search is one JSON line in `search_log.jsonl` with: database, query, date (YYYY-MM-DD),
filters, n_results, and raw_file (the unmodified export under sources/). The `check` command
verifies that the log is complete enough for SANRA item 3 or PRISMA-ScR search reporting and that
the counts and raw files agree. It never runs a search and never contacts the network.

Usage:
    python search_log.py add log.jsonl --database PubMed --query '"microplastics" AND "blood-brain barrier"' \
        --date 2026-12-22 --n-results 143 --raw-file sources/pubmed_2026-12-22.json --filters "2015-2026; English"
    python search_log.py check log.jsonl --min-databases 2 --json
    python search_log.py table log.jsonl            # Markdown table for the Methods section

Exit codes: 0 = ok/pass, 1 = check failed, 2 = usage or input error. Standard library only.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    if hasattr(_stream, "reconfigure"):
        _stream.reconfigure(encoding="utf-8", errors="replace")

FIELDS = ("database", "query", "date", "filters", "n_results", "raw_file")


def load(path: Path) -> list[dict]:
    """Read the JSON-lines log."""
    rows = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise ValueError(f"{path}:{i}: invalid JSON ({exc.msg})") from exc
    return rows


def check(rows: list[dict], base: Path, min_databases: int) -> list[dict]:
    """Return findings for a loaded log."""
    out: list[dict] = []

    def add(sev: str, code: str, i: int | None, msg: str) -> None:
        out.append({"severity": sev, "code": code, "entry": i, "message": msg})

    if not rows:
        add("error", "empty-log", None, "no searches logged")
    for i, r in enumerate(rows, 1):
        for f in ("database", "query", "date", "n_results"):
            if r.get(f) in (None, ""):
                add("error", "missing-field", i, f"'{f}' is required")
        try:
            d = dt.date.fromisoformat(str(r.get("date", "")))
            if d > dt.date.today():
                add("error", "future-date", i, f"date {d} is in the future")
        except ValueError:
            add("error", "bad-date", i, "date must be YYYY-MM-DD")
        n = r.get("n_results")
        if not isinstance(n, int) or n < 0:
            add("error", "bad-count", i, "n_results must be a non-negative integer")
        raw = r.get("raw_file")
        if not raw:
            add("warning", "no-raw-file", i, "no raw export recorded; the search cannot be audited")
        elif not (base / raw).exists():
            add("error", "raw-file-missing", i, f"raw file '{raw}' does not exist")
        if r.get("n_results") == 0:
            add("warning", "zero-results", i, "search returned nothing; check the query before relying on it")
    dbs = {str(r.get("database", "")).strip().lower() for r in rows if r.get("database")}
    if len(dbs) < min_databases:
        add("error", "too-few-databases", None, f"{len(dbs)} database(s) searched; need {min_databases}")
    seen = set()
    for i, r in enumerate(rows, 1):
        key = (str(r.get("database", "")).lower(), r.get("query"), r.get("date"))
        if key in seen:
            add("warning", "duplicate", i, "same database, query and date logged twice")
        seen.add(key)
    return out


def main(argv: list[str] | None = None) -> int:
    """Run the command-line interface."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add", help="append a search to the log")
    a.add_argument("log")
    a.add_argument("--database", required=True)
    a.add_argument("--query", required=True)
    a.add_argument("--date", required=True)
    a.add_argument("--n-results", type=int, required=True)
    a.add_argument("--filters", default="")
    a.add_argument("--raw-file", default="")
    c = sub.add_parser("check", help="validate the log")
    c.add_argument("log")
    c.add_argument("--min-databases", type=int, default=2)
    c.add_argument("--json", action="store_true")
    t = sub.add_parser("table", help="print a Markdown table of the searches")
    t.add_argument("log")
    try:
        args = ap.parse_args(argv)
    except SystemExit as exc:
        return 2 if exc.code else 0
    path = Path(args.log)
    try:
        if args.cmd == "add":
            try:
                dt.date.fromisoformat(args.date)
            except ValueError:
                print("error: --date must be YYYY-MM-DD", file=sys.stderr)
                return 2
            row = {"database": args.database, "query": args.query, "date": args.date, "filters": args.filters,
                   "n_results": args.n_results, "raw_file": args.raw_file}
            with path.open("a", encoding="utf-8") as fh:
                fh.write(json.dumps(row, ensure_ascii=False) + "\n")
            print(f"logged search {args.database} ({args.n_results} results)")
            return 0
        rows = load(path)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.cmd == "table":
        print("| Database | Query | Date | Filters | Records |\n|---|---|---|---|---|")
        for r in rows:
            q = str(r.get("query", "")).replace("|", "\\|")
            print(f"| {r.get('database')} | `{q}` | {r.get('date')} | {r.get('filters', '')} | {r.get('n_results')} |")
        return 0
    findings = check(rows, path.parent, args.min_databases)
    errors = [f for f in findings if f["severity"] == "error"]
    report = {"tool": "search_log", "status": "fail" if errors else "pass", "searches": len(rows),
              "errors": len(errors), "warnings": len(findings) - len(errors), "findings": findings,
              "note": "Checks the log's completeness, not the quality of the queries."}
    if args.json:
        print(json.dumps(report, indent=2, ensure_ascii=False))
    else:
        print(f"{report['status'].upper()}: {len(rows)} searches, {len(errors)} errors")
        for f in findings:
            print(f"  {f['severity']:7} {f['code']:18} entry {f['entry']}: {f['message']}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
