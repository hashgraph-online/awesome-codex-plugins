#!/usr/bin/env python3
"""Summarise pre-treatment event-study coefficients: joint Wald test, largest |t|, and linear pre-trend slope.

Input CSV columns: event_time, coef, se. Optional --vcov CSV: square matrix, rows/cols in the order of the
non-reference coefficients sorted by event_time. Without a vcov the test assumes independent coefficients and is
labelled approximate. A non-rejection does NOT show parallel trends: the report always says so.
Exit 0 = no flagged pre-trend, 1 = joint test rejects at --alpha or a pre-period |t| exceeds the cutoff, 2 = usage error.
"""
from __future__ import annotations

import argparse
import csv
import json
import math
import sys


def chi2_sf(x: float, k: int) -> float:
    """Upper tail of the chi-square distribution via the regularised incomplete gamma function."""
    if x <= 0:
        return 1.0
    a, z = k / 2.0, x / 2.0
    if z < a + 1:  # series for P(a, z)
        term = total = 1.0 / a
        n = a
        for _ in range(1000):
            n += 1
            term *= z / n
            total += term
            if abs(term) < abs(total) * 1e-15:
                break
        return 1.0 - total * math.exp(-z + a * math.log(z) - math.lgamma(a))
    b, c, d = z + 1 - a, 1e300, 1 / (z + 1 - a)  # Lentz continued fraction for Q(a, z)
    h = d
    for i in range(1, 1000):
        an = -i * (i - a)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d
        delta = d * c
        h *= delta
        if abs(delta - 1) < 1e-15:
            break
    return math.exp(-z + a * math.log(z) - math.lgamma(a)) * h


def solve_quadratic_form(v, b):
    """b' V^{-1} b by Gaussian elimination (V symmetric positive definite)."""
    n = len(b)
    m = [list(v[i]) + [b[i]] for i in range(n)]
    for i in range(n):
        p = max(range(i, n), key=lambda r: abs(m[r][i]))
        if abs(m[p][i]) < 1e-14:
            raise ValueError("vcov is singular")
        m[i], m[p] = m[p], m[i]
        for r in range(i + 1, n):
            f = m[r][i] / m[i][i]
            for c in range(i, n + 1):
                m[r][c] -= f * m[i][c]
    x = [0.0] * n
    for i in reversed(range(n)):
        x[i] = (m[i][n] - sum(m[i][j] * x[j] for j in range(i + 1, n))) / m[i][i]
    return sum(bi * xi for bi, xi in zip(b, x))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv")
    ap.add_argument("--vcov", default=None)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--t-cutoff", type=float, default=1.96)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        with open(a.csv, newline="", encoding="utf-8-sig") as f:
            rows = [(float(r["event_time"]), float(r["coef"]), float(r["se"])) for r in csv.DictReader(f)]
        vc = None
        if a.vcov:
            with open(a.vcov, newline="", encoding="utf-8-sig") as f:
                vc = [[float(x) for x in r] for r in csv.reader(f) if r]
    except (OSError, KeyError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    rows.sort()
    free = [r for r in rows if r[2] > 0]  # the omitted reference period has se 0 or is absent
    pre = [r for r in free if r[0] < 0]
    if len(pre) < 2:
        print("error: need at least 2 non-reference pre-period coefficients", file=sys.stderr)
        return 2
    pre_idx = [i for i, r in enumerate(free) if r[0] < 0]
    try:
        if vc is not None:
            if len(vc) != len(free):
                raise ValueError(f"vcov is {len(vc)}x? but there are {len(free)} non-reference coefficients")
            sub = [[vc[i][j] for j in pre_idx] for i in pre_idx]
            exact = True
        else:
            sub = [[pre[i][2] ** 2 if i == j else 0.0 for j in range(len(pre))] for i in range(len(pre))]
            exact = False
        wald = solve_quadratic_form(sub, [r[1] for r in pre])
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    p = chi2_sf(wald, len(pre))
    tmax = max(abs(r[1] / r[2]) for r in pre)
    xs, ys, ws = [r[0] for r in pre], [r[1] for r in pre], [1 / r[2] ** 2 for r in pre]
    sw = sum(ws)
    xb, yb = sum(w * x for w, x in zip(ws, xs)) / sw, sum(w * y for w, y in zip(ws, ys)) / sw
    sxx = sum(w * (x - xb) ** 2 for w, x in zip(ws, xs))
    slope = sum(w * (x - xb) * (y - yb) for w, x, y in zip(ws, xs, ys)) / sxx
    slope_se = math.sqrt(1 / sxx)
    flagged = p < a.alpha or tmax > a.t_cutoff
    res = {"n_pre": len(pre), "wald_chi2": round(wald, 4), "df": len(pre), "p_value": p, "joint_test_is_approximate": not exact,
           "max_abs_t": round(tmax, 3), "pre_trend_slope": slope, "pre_trend_slope_se": slope_se, "flagged": flagged,
           "caution": "A non-significant pre-trend test does not establish parallel trends; run a sensitivity analysis (HonestDiD) "
                      "and report the pre-trend power, not only the p-value."}
    print(json.dumps(res, indent=2) if a.json else json.dumps(res))
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())
