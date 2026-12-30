#!/usr/bin/env python3
"""k-anonymity and distinct l-diversity check for a tabular dataset (CSV/TSV).

Groups records by the quasi-identifier (QI) columns you name and reports equivalence-class sizes, records in
classes smaller than k, prosecutor re-identification risk (1 / class size) and, for each sensitive column,
the number of distinct sensitive values per class (distinct l-diversity). Passing k and l is a necessary
check, not proof of anonymity: it says nothing about attributes you did not list as QIs, linkage to outside
data, or free-text fields.

Usage:
  python kanon_check.py data.csv --qi age_band,sex,zip3 --k 5
  python kanon_check.py data.csv --qi age_band,sex,zip3 --sensitive diagnosis --k 5 --l 2 --json
  python kanon_check.py data.tsv --qi region,year_of_birth --show-smallest 10

Exit codes: 0 all requested thresholds met (or no threshold given), 1 a threshold failed, 2 usage/input error.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass


def read_rows(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    text = path.read_text(encoding="utf-8-sig")
    dialect = csv.excel_tab if path.suffix.lower() in (".tsv", ".tab") else csv.excel
    reader = csv.DictReader(text.splitlines(), dialect=dialect)
    rows = list(reader)
    return list(reader.fieldnames or []), rows


def analyse(rows: list[dict[str, str]], qi: list[str], sensitive: list[str]) -> dict:
    classes: dict[tuple, list[dict[str, str]]] = defaultdict(list)
    for r in rows:
        classes[tuple((r.get(c) or "").strip() for c in qi)].append(r)
    sizes = Counter({k: len(v) for k, v in classes.items()})
    n = len(rows)
    result = {"records": n, "equivalence_classes": len(classes),
              "min_class_size": min(sizes.values()) if sizes else 0,
              "max_prosecutor_risk": round(1 / min(sizes.values()), 4) if sizes else None,
              "average_risk": round(len(classes) / n, 4) if n else None,
              "unique_records": sum(1 for s in sizes.values() if s == 1),
              "size_histogram": dict(sorted(Counter(sizes.values()).items()))}
    ldiv = {}
    for s in sensitive:
        # A blank sensitive value is "unknown", not a distinct value: it must not make a class look diverse.
        per_class = {k: len({(r.get(s) or "").strip() for r in v} - {""}) for k, v in classes.items()}
        ldiv[s] = {"min_distinct": min(per_class.values()) if per_class else 0, "per_class": per_class}
    return {"summary": result, "classes": classes, "sizes": sizes, "ldiv": ldiv}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("data", help="CSV or TSV file with a header row")
    ap.add_argument("--qi", required=True, help="comma-separated quasi-identifier columns")
    ap.add_argument("--sensitive", default="", help="comma-separated sensitive columns for l-diversity")
    ap.add_argument("--k", type=int, help="required minimum class size (your policy / data-sharing agreement)")
    ap.add_argument("--l", type=int, help="required minimum distinct sensitive values per class")
    ap.add_argument("--show-smallest", type=int, default=5, help="list N smallest classes (default 5)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    path = Path(args.data)
    if not path.is_file():
        print(f"error: {path} not found", file=sys.stderr)
        return 2
    try:
        header, rows = read_rows(path)
    except (UnicodeDecodeError, csv.Error) as exc:
        print(f"error: cannot read {path}: {exc}", file=sys.stderr)
        return 2
    qi = [c.strip() for c in args.qi.split(",") if c.strip()]
    sens = [c.strip() for c in args.sensitive.split(",") if c.strip()]
    unknown = [c for c in qi + sens if c not in header]
    if unknown:
        print(f"error: columns not in header: {', '.join(unknown)}. Header: {', '.join(header)}", file=sys.stderr)
        return 2
    if not rows:
        print("error: no data rows", file=sys.stderr)
        return 2
    if args.l is not None and not sens:
        print("error: --l needs --sensitive", file=sys.stderr)
        return 2

    a = analyse(rows, qi, sens)
    s = a["summary"]
    failures = []
    if args.k is not None:
        below = {k: v for k, v in a["sizes"].items() if v < args.k}
        s["k_required"] = args.k
        s["classes_below_k"] = len(below)
        s["records_in_classes_below_k"] = sum(below.values())
        if below:
            failures.append(f"{len(below)} classes ({sum(below.values())} records) smaller than k={args.k}")
    for col, info in a["ldiv"].items():
        s[f"l_min_distinct[{col}]"] = info["min_distinct"]
        if args.l is not None:
            bad = [k for k, v in info["per_class"].items() if v < args.l]
            s[f"classes_below_l[{col}]"] = len(bad)
            if bad:
                failures.append(f"{len(bad)} classes have fewer than l={args.l} distinct '{col}' values")
    smallest = sorted(a["sizes"].items(), key=lambda kv: kv[1])[:args.show_smallest]
    s["smallest_classes"] = [{"qi": dict(zip(qi, k)), "size": v} for k, v in smallest]
    s["qi"], s["sensitive"] = qi, sens
    s["status"] = "fail" if failures else ("pass" if args.k or args.l else "no-threshold")
    s["failures"] = failures
    s["caveat"] = ("k/l are computed only over the listed QIs. Residual risk remains from unlisted attributes, "
                   "external linkage and free text. Do not call the data anonymous.")
    if args.json:
        print(json.dumps(s, indent=2, default=str))
    else:
        print(f"records={s['records']} classes={s['equivalence_classes']} min_class={s['min_class_size']} "
              f"unique={s['unique_records']} max_prosecutor_risk={s['max_prosecutor_risk']} "
              f"avg_risk={s['average_risk']}")
        for c in s["smallest_classes"]:
            print(f"  size {c['size']}: {c['qi']}")
        for f in failures:
            print(f"FAIL: {f}")
        print(f"status: {s['status']}. {s['caveat']}")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
