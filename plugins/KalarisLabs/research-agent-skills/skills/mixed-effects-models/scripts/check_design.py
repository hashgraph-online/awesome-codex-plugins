#!/usr/bin/env python3
"""Check the grouping structure of a dataset BEFORE fitting a mixed model.

Reports levels per grouping factor, observations per level, singleton levels,
nested vs crossed structure for two factors, and whether each predictor varies
within groups. Exit 0 = structure usable, 1 = a blocking problem, 2 = usage error.
"""
from __future__ import annotations

import argparse
import csv
import json
import statistics
import sys
from collections import defaultdict


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv")
    ap.add_argument("--group", action="append", required=True, help="grouping column (repeat for crossed/nested)")
    ap.add_argument("--predictors", default="", help="comma-separated predictor columns to classify within/between")
    ap.add_argument("--min-levels", type=int, default=5,
                    help="warn below this many levels (glmm FAQ: singular fits common with <5 levels)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        with open(a.csv, newline="", encoding="utf-8-sig") as f:
            rows = list(csv.DictReader(f))
    except OSError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    preds = [p for p in a.predictors.split(",") if p]
    if not rows:
        print("error: empty file", file=sys.stderr)
        return 2
    missing = [c for c in a.group + preds if c not in rows[0]]
    if missing:
        print(f"error: columns not found: {missing}", file=sys.stderr)
        return 2
    problems, warnings, res = [], [], {"n_rows": len(rows), "groups": {}, "predictors": {}}
    for g in a.group:
        cnt = defaultdict(int)
        for r in rows:
            cnt[r[g]] += 1
        sizes = list(cnt.values())
        info = {"levels": len(cnt), "min": min(sizes), "median": statistics.median(sizes), "max": max(sizes),
                "singletons": sum(1 for s in sizes if s == 1)}
        res["groups"][g] = info
        if info["levels"] < 2:
            problems.append(f"{g}: only {info['levels']} level; a random effect needs >= 2")
        elif info["levels"] < a.min_levels:
            warnings.append(f"{g}: {info['levels']} levels < {a.min_levels}; variance estimate unreliable, consider fixed effect")
        if info["levels"] >= len(rows):
            problems.append(f"{g}: one level per row; random intercept not identifiable from residual")
        if info["singletons"]:
            warnings.append(f"{g}: {info['singletons']} levels with a single row")
    if len(a.group) == 2:
        g1, g2 = a.group
        parents = defaultdict(set)
        for r in rows:
            parents[r[g2]].add(r[g1])
        res["structure"] = "nested (%s within %s)" % (g2, g1) if all(len(v) == 1 for v in parents.values()) else "crossed"
        if res["structure"] == "crossed" and any(len(v) == 1 for v in parents.values()):
            res["structure"] = "partially crossed"
    for p in preds:
        varying = 0
        by = defaultdict(set)
        for r in rows:
            by[r[a.group[0]]].add(r[p])
        varying = sum(1 for v in by.values() if len(v) > 1)
        kind = "between-group only" if varying == 0 else ("within-group" if varying == len(by) else "mixed")
        res["predictors"][p] = {"groups_where_varies": varying, "kind": kind}
        if kind == "between-group only":
            warnings.append(f"{p}: constant within {a.group[0]}; a random slope on it is not estimable")
    res.update(problems=problems, warnings=warnings, ok=not problems)
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        print(json.dumps(res["groups"]), res.get("structure", ""))
        for m in problems:
            print("PROBLEM:", m)
        for m in warnings:
            print("WARN:", m)
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
