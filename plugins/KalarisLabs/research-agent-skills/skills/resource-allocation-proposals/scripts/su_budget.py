#!/usr/bin/env python3
"""Compute a resource request (service units or telescope hours) from measured evidence.

The script does arithmetic only. It never supplies a charge factor, an overhead or an efficiency
threshold: each must come from the resource's own policy and carry a `source`. A production
estimate must be tied to a benchmark run by label; otherwise the check fails.

HPC input (JSON):
  {"mode": "hpc", "resource": "...",
   "charge_factor": {"value": 1.0, "unit": "SU per core-hour", "source": "<policy page>"},
   "benchmarks": [{"label": "n1", "cores": 128, "wall_hours": 10.0}, ...],
   "production": {"runs": 100, "cores": 256, "wall_hours_per_run": 12.0, "benchmark_label": "n2"},
   "margin": {"value": 0.2, "source": "<why>"}, "stated_total_su": 1234567}
Telescope input (JSON):
  {"mode": "telescope", "facility": "...",
   "targets": [{"name": "A", "exposure_s": 3600, "visits": 2, "overhead_s": 600, "etc_run_id": "ETC-1"}],
   "stated_total_hours": 3.3}

Usage:
    python scripts/su_budget.py request.json [--json]

Exit codes: 0 = pass, 1 = check failed, 2 = usage or input error.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def hpc(d: dict) -> tuple[dict, list[str]]:
    problems: list[str] = []
    cf = d.get("charge_factor") or {}
    if not isinstance(cf.get("value"), (int, float)) or not cf.get("source"):
        problems.append("charge_factor needs a numeric value and a source (resource policy); none is supplied by this script")
    bms = d.get("benchmarks") or []
    if not bms:
        problems.append("no benchmark runs: a request without measurements is not allowed")
    rows = []
    for b in bms:
        ch = b["cores"] * b["wall_hours"]
        rows.append({"label": b["label"], "cores": b["cores"], "wall_hours": b["wall_hours"], "core_hours": ch})
    base = min(rows, key=lambda r: r["cores"]) if rows else None
    for r in rows:
        r["efficiency_vs_smallest"] = (round((base["core_hours"]) / r["core_hours"], 3) if base else None)
    prod = d.get("production") or {}
    label = prod.get("benchmark_label")
    tied = next((r for r in rows if r["label"] == label), None)
    if not tied:
        problems.append("production estimate must name a benchmark_label that exists in benchmarks")
    ch_run = prod.get("cores", 0) * prod.get("wall_hours_per_run", 0)
    if tied and prod.get("cores") != tied["cores"]:
        problems.append(f"production cores {prod.get('cores')} differ from benchmark {label} cores {tied['cores']}: "
                        "extrapolating scaling needs another measurement")
    prod_ch = ch_run * prod.get("runs", 0)
    margin = d.get("margin") or {}
    if margin and not margin.get("source"):
        problems.append("margin needs a source (why this safety factor)")
    m = margin.get("value", 0) if margin else 0
    su = prod_ch * cf.get("value", 0) * (1 + m)
    res = {"mode": "hpc", "benchmarks": rows, "production_core_hours": prod_ch, "margin": m, "total_su": round(su, 2)}
    stated = d.get("stated_total_su")
    if stated is not None and su and abs(stated - su) / su > 0.01:
        problems.append(f"stated_total_su {stated} differs from computed {round(su, 2)} by more than 1%")
    return res, problems


def telescope(d: dict) -> tuple[dict, list[str]]:
    problems: list[str] = []
    rows, total = [], 0.0
    for t in d.get("targets") or []:
        secs = (t.get("exposure_s", 0) + t.get("overhead_s", 0)) * t.get("visits", 1)
        if not t.get("etc_run_id"):
            problems.append(f"target {t.get('name')}: no etc_run_id (exposure time must come from an exposure-time-calculator run)")
        rows.append({"name": t.get("name"), "hours": round(secs / 3600, 4)})
        total += secs
    if not rows:
        problems.append("no targets")
    hours = round(total / 3600, 4)
    stated = d.get("stated_total_hours")
    if stated is not None and abs(stated - hours) > 0.01 * max(hours, 1e-9) + 0.005:
        problems.append(f"stated_total_hours {stated} differs from computed {hours}")
    return {"mode": "telescope", "targets": rows, "total_hours": hours}, problems


def main(argv: list[str] | None = None) -> int:
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("request")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        d = json.loads(Path(a.request).read_text(encoding="utf-8"))
        mode = d["mode"]
        res, problems = hpc(d) if mode == "hpc" else telescope(d) if mode == "telescope" else (None, None)
        if res is None:
            raise ValueError("mode must be 'hpc' or 'telescope'")
    except (OSError, json.JSONDecodeError, KeyError, ValueError, TypeError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    res["problems"] = problems
    res["pass"] = not problems
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        for k, v in res.items():
            if k not in ("problems", "pass"):
                print(f"{k}: {v}")
        for p in problems:
            print(f"PROBLEM  {p}")
        print("PASS" if not problems else "FAIL")
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
