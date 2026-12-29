#!/usr/bin/env python3
"""Check a thesis or dissertation plan: dates, dependencies, department rules, and aim coverage.

Input (JSON):
  {"aims": ["A1", "A2"],
   "milestones": [{"id": "M1", "name": "Proposal defense", "start": "2027-03-01", "end": "2027-03-01", "covers": []},
                  {"id": "M2", "name": "Chapter 1 experiments", "start": "2027-04-01", "end": "2027-09-30", "covers": ["A1"]}],
   "depends_on": [["M1", "M2"]],                       # M2 may start only after M1 ends
   "rules": [{"rule": "min gap", "before": "M1", "after": "M9", "min_gap_days": 180,
              "source": "handbook section 4.2", "quote": "verbatim sentence from the department handbook"}]}

Rules (minimum gaps, maximum total duration) come from the department handbook and MUST carry a
`source` and a verbatim `quote`; this script supplies none. A rule without a quote fails.

Usage:
    python scripts/timeline_check.py plan.json [--json]

Exit codes: 0 = pass, 1 = check failed, 2 = usage or input error.
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
import sys
from pathlib import Path


def check(plan: dict) -> list[str]:
    problems: list[str] = []
    ms = {m["id"]: m for m in plan.get("milestones", [])}
    if not ms:
        return ["no milestones"]
    dates = {}
    for i, m in ms.items():
        try:
            s, e = dt.date.fromisoformat(m["start"]), dt.date.fromisoformat(m["end"])
        except (KeyError, ValueError) as exc:
            problems.append(f"{i}: bad or missing date ({exc})")
            continue
        if e < s:
            problems.append(f"{i}: end {e} before start {s}")
        dates[i] = (s, e)
    for a, b in plan.get("depends_on", []):
        if a not in dates or b not in dates:
            problems.append(f"dependency {a}->{b}: unknown milestone")
        elif dates[b][0] <= dates[a][1]:
            problems.append(f"{b} starts {dates[b][0]} but depends on {a} which ends {dates[a][1]}")
    for r in plan.get("rules", []):
        if not r.get("source") or len(str(r.get("quote", "")).strip()) < 15:
            problems.append(f"rule {r.get('rule')!r}: needs source and a verbatim quote from the handbook")
            continue
        if "min_gap_days" in r:
            b, a = r.get("before"), r.get("after")
            if b in dates and a in dates:
                gap = (dates[a][0] - dates[b][1]).days
                if gap < r["min_gap_days"]:
                    problems.append(f"rule {r['rule']!r}: gap {gap} days < required {r['min_gap_days']} ({b}->{a})")
            else:
                problems.append(f"rule {r['rule']!r}: unknown milestone")
        if "max_total_days" in r and dates:
            span = (max(e for _, e in dates.values()) - min(s for s, _ in dates.values())).days
            if span > r["max_total_days"]:
                problems.append(f"rule {r['rule']!r}: plan spans {span} days > {r['max_total_days']}")
    covered = {a for m in ms.values() for a in m.get("covers", [])}
    for aim in plan.get("aims", []):
        if aim not in covered:
            problems.append(f"aim {aim} is covered by no milestone")
    return problems


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("plan")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        plan = json.loads(Path(a.plan).read_text(encoding="utf-8"))
        problems = check(plan)
    except UnicodeDecodeError:
        print(f"error: {a.plan} is not UTF-8; save it as UTF-8 and try again", file=sys.stderr)
        return 2
    except (OSError, json.JSONDecodeError, TypeError, AttributeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if a.json:
        print(json.dumps({"problems": problems, "pass": not problems}, indent=2))
    else:
        for p in problems:
            print(f"PROBLEM  {p}")
        print("PASS" if not problems else "FAIL")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
