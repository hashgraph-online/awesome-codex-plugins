#!/usr/bin/env python3
"""GRIM and GRIMMER consistency checks for means and SDs of integer data.

GRIM: a mean of n integers (or of n respondents averaging `items` items) must equal k / (n * items) for an integer k.
GRIMMER (necessary conditions): for each admissible sum k, the sum of squares Q = (n-1)*SD^2 + k^2/n must be an
integer with Q = k (mod 2) and within the bounds implied by integer data (and --min/--max when given).
A pass means "not shown inconsistent", never "verified". Standard library only.
Exit 0 = consistent so far, 1 = inconsistent, 2 = usage error.
"""
from __future__ import annotations

import argparse
import json
import math
import sys


def candidate_sums(mean: float, n: int, digits: int, items: int):
    """Integer sums k (of n*items integers) whose mean rounds to the reported mean (rounding inclusive)."""
    m = n * items
    half = 0.5 * 10 ** -digits
    lo, hi = math.ceil((mean - half) * m - 1e-9), math.floor((mean + half) * m + 1e-9)
    return [k for k in range(lo, hi + 1) if abs(k / m - mean) <= half + 1e-12]


def grim(mean, n, digits, items=1):
    ks = candidate_sums(mean, n, digits, items)
    return {"test": "GRIM", "consistent": bool(ks), "candidate_sums": ks[:5], "n_total": n * items}


def grimmer(mean, sd, n, digits_mean, digits_sd, lo=None, hi=None):
    ks = candidate_sums(mean, n, digits_mean, 1)
    if not ks:
        return {"test": "GRIMMER", "consistent": False, "reason": "mean fails GRIM", "candidate_sums": []}
    h = 0.5 * 10 ** -digits_sd
    var_lo, var_hi = max(sd - h, 0.0) ** 2, (sd + h) ** 2
    passing = []
    for k in ks:
        q_lo = (n - 1) * var_lo + k * k / n
        q_hi = (n - 1) * var_hi + k * k / n
        q, r = divmod(k, n)
        q_min = r * (q + 1) ** 2 + (n - r) * q * q  # most equal integers with sum k
        q_max = float("inf")
        if lo is not None and hi is not None:
            if not (n * lo <= k <= n * hi):
                continue
            span, rest = hi - lo, k - n * lo
            full, rem = divmod(rest, span)
            q_max = full * hi * hi + (lo + rem) ** 2 + (n - full - 1) * lo * lo if full < n else n * hi * hi
        for Q in range(math.ceil(max(q_lo, q_min) - 1e-9), math.floor(min(q_hi, q_max) + 1e-9) + 1):
            if (Q - k) % 2 == 0:
                passing.append((k, Q))
                break
    return {"test": "GRIMMER", "consistent": bool(passing), "feasible_sum_and_sumsq": passing[:3],
            "caveat": "necessary conditions only (parity and bounds); a pass does not prove the data exist"}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--mean", required=True, help="reported mean as printed, e.g. 5.30 (decimals are counted)")
    ap.add_argument("--n", required=True, type=int)
    ap.add_argument("--sd", default=None, help="reported SD as printed (enables GRIMMER); sample SD (n-1)")
    ap.add_argument("--items", type=int, default=1, help="items averaged into each respondent's score (GRIM only)")
    ap.add_argument("--min", type=int, default=None, dest="lo", help="scale minimum (integer data)")
    ap.add_argument("--max", type=int, default=None, dest="hi", help="scale maximum (integer data)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if a.n < 2 and a.sd is not None or a.n < 1 or a.items < 1:
        print("error: need n >= 2 for GRIMMER, n >= 1 and items >= 1", file=sys.stderr)
        return 2
    try:
        mean, dm = float(a.mean), (len(a.mean.split(".")[1]) if "." in a.mean else 0)
        results = [grim(mean, a.n, dm, a.items)]
        if a.sd is not None:
            if a.items != 1:
                print("error: GRIMMER here supports items=1 only", file=sys.stderr)
                return 2
            ds = len(a.sd.split(".")[1]) if "." in a.sd else 0
            results.append(grimmer(mean, float(a.sd), a.n, dm, ds, a.lo, a.hi))
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    ok = all(r["consistent"] for r in results)
    out = {"inputs": {"mean": a.mean, "n": a.n, "sd": a.sd, "items": a.items}, "results": results, "consistent": ok}
    print(json.dumps(out, indent=2) if a.json else json.dumps(out))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
