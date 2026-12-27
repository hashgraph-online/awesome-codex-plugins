#!/usr/bin/env python3
"""Compute whether a candidate falls inside a career-stage eligibility window.

The script does date arithmetic only. The rule (maximum years since PhD, or minimum/maximum) must
be passed with a verbatim quote and a source URL taken from the fetched call; the script refuses to
run without them. Career breaks are subtracted only when you pass --break-months together with the
quote that allows them.

Usage:
    python scripts/eligibility_window.py --phd-date 2019-06-20 --deadline 2027-03-01 --max-years 8 \
        --rule-quote "maximum of eight years experience in research, from the date of the award of their PhD" \
        --rule-source <URL-of-the-call>
    python scripts/eligibility_window.py ... --min-years 5 --max-years 15 ...   # window with a lower bound
    python scripts/eligibility_window.py ... --break-months 12 --break-quote "<quote allowing it>"

Exit codes: 0 = inside the window, 1 = outside (or boundary within 30 days: reported as WARN, still 0),
2 = usage or input error.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys


def add_years(d: dt.date, n: int) -> dt.date:
    try:
        return d.replace(year=d.year + n)
    except ValueError:  # 29 Feb
        return d.replace(year=d.year + n, day=28)


def add_months(d: dt.date, n: int) -> dt.date:
    m = d.month - 1 + n
    y, m = d.year + m // 12, m % 12 + 1
    day = min(d.day, [31, 29 if y % 4 == 0 and (y % 100 or y % 400 == 0) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31][m - 1])
    return dt.date(y, m, day)


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--phd-date", required=True)
    ap.add_argument("--deadline", required=True)
    ap.add_argument("--max-years", type=int)
    ap.add_argument("--min-years", type=int)
    ap.add_argument("--rule-quote", required=True)
    ap.add_argument("--rule-source", required=True)
    ap.add_argument("--break-months", type=int, default=0)
    ap.add_argument("--break-quote")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        phd, dl = dt.date.fromisoformat(a.phd_date), dt.date.fromisoformat(a.deadline)
    except ValueError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if a.max_years is None and a.min_years is None:
        print("error: give --max-years and/or --min-years", file=sys.stderr)
        return 2
    if len(a.rule_quote.strip()) < 20 or not a.rule_source.startswith("http"):
        print("error: --rule-quote must be a verbatim sentence from the call and --rule-source a URL", file=sys.stderr)
        return 2
    if a.break_months and not a.break_quote:
        print("error: --break-months needs --break-quote (the call text allowing the extension)", file=sys.stderr)
        return 2
    if phd > dl:
        print("error: PhD date is after the deadline; the PhD must be awarded by then unless the call says otherwise", file=sys.stderr)
        return 2
    problems, warns = [], []
    latest = add_years(phd, a.max_years) if a.max_years is not None else None
    if latest and a.break_months:
        latest = add_months(latest, a.break_months)
    earliest = add_years(phd, a.min_years) if a.min_years is not None else None
    if latest and dl > latest:
        problems.append(f"deadline {dl} is after the latest eligible date {latest}")
    if earliest and dl < earliest:
        problems.append(f"deadline {dl} is before the earliest eligible date {earliest}")
    for label, bound in (("latest", latest), ("earliest", earliest)):
        if bound and abs((dl - bound).days) <= 30 and not problems:
            warns.append(f"deadline within 30 days of the {label} eligible date {bound}: confirm the exact counting rule in the call")
    res = {"phd_date": str(phd), "deadline": str(dl), "earliest_eligible": str(earliest) if earliest else None,
           "latest_eligible": str(latest) if latest else None, "rule_source": a.rule_source, "rule_quote": a.rule_quote,
           "problems": problems, "warnings": warns, "pass": not problems}
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"window: {res['earliest_eligible'] or '-'} .. {res['latest_eligible'] or '-'} for deadline {dl}")
        for w in warns:
            print(f"WARN  {w}")
        for p in problems:
            print(f"PROBLEM  {p}")
        print("PASS" if not problems else "FAIL")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
