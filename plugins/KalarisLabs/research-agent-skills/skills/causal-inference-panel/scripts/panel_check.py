#!/usr/bin/env python3
"""Check a unit-by-time panel before any difference-in-differences estimate.

Reports duplicates, balance, whether treatment is absorbing, treatment cohorts (first treated period),
never-treated units, and which estimator family the design allows. Standard library only.
Exit 0 = design usable, 1 = blocking problem, 2 = usage/input error.
"""
from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv")
    ap.add_argument("--unit", required=True)
    ap.add_argument("--time", required=True, help="numeric period column")
    ap.add_argument("--treat", required=True, help="0/1 treatment-status column (1 once treated)")
    ap.add_argument("--min-cohort", type=int, default=2, help="warn when a cohort has fewer units")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        with open(a.csv, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
        for c in (a.unit, a.time, a.treat):
            if not rows or c not in rows[0]:
                raise KeyError(f"column {c!r} not found")
        data = defaultdict(dict)
        dup = 0
        for r in rows:
            t, d = float(r[a.time]), r[a.treat].strip()
            if d not in ("0", "1", "0.0", "1.0"):
                raise ValueError(f"treatment must be 0/1, got {d!r}")
            if t in data[r[a.unit]]:
                dup += 1
            data[r[a.unit]][t] = int(float(d))
    except (OSError, KeyError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    periods = sorted({t for u in data.values() for t in u})
    first, problems, warnings = periods[0], [], []
    cohorts, never, nonabs, always, unbalanced = defaultdict(int), 0, [], [], 0
    for unit, series in data.items():
        ts = sorted(series)
        if len(ts) != len(periods):
            unbalanced += 1
        seq = [series[t] for t in ts]
        on = [t for t in ts if series[t] == 1]
        if not on:
            never += 1
            continue
        g = on[0]
        if any(series[t] == 0 for t in ts if t > g):
            nonabs.append(unit)
        if g == first:
            always.append(unit)
        cohorts[g] += 1
    n_units = len(data)
    treated = n_units - never
    if dup:
        problems.append(f"{dup} duplicate unit-period rows")
    if treated == 0:
        problems.append("no treated units")
    if len(always) == treated and treated:
        problems.append("all treated units are treated in the first period; no pre-period to identify effects")
    if nonabs:
        warnings.append(f"{len(nonabs)} units switch treatment off after switching on; standard staggered DiD estimators assume absorbing treatment")
    if always:
        warnings.append(f"{len(always)} units already treated in the first period; drop them or treat as always-treated")
    if unbalanced:
        warnings.append(f"{unbalanced} units have missing periods (unbalanced panel); check estimator support")
    small = {str(g): n for g, n in cohorts.items() if n < a.min_cohort}
    if small:
        warnings.append(f"cohorts with fewer than {a.min_cohort} units: {small}")
    if never == 0 and treated:
        warnings.append("no never-treated units; controls are not-yet-treated only and the last cohort has no controls after adoption")
    timing = "single adoption date" if len(cohorts) == 1 else "staggered adoption"
    if nonabs:
        family = "treatment reverses: use a reversible-treatment estimator, not standard TWFE/CS"
    elif len(cohorts) <= 1:
        family = "classic DiD / TWFE event study is valid under parallel trends"
    else:
        family = "staggered: avoid plain TWFE; use Callaway-Sant'Anna, Sun-Abraham or an imputation estimator"
    res = {"units": n_units, "periods": len(periods), "treated_units": treated, "never_treated": never, "timing": timing,
           "cohorts": {str(g): n for g, n in sorted(cohorts.items())}, "estimator_family": family,
           "problems": problems, "warnings": warnings, "ok": not problems}
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(json.dumps({k: v for k, v in res.items() if k not in ("problems", "warnings")}))
        for m in problems:
            print("PROBLEM:", m)
        for m in warnings:
            print("WARN:", m)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
