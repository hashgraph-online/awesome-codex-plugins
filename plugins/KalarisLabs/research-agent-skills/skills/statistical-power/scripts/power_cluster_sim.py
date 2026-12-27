#!/usr/bin/env python3
"""Simulation-based power for a balanced cluster-randomised trial (Gaussian outcome). Standard library only.

Model: y = arm * effect + u_cluster + e, Var(u)=icc, Var(e)=1-icc (total variance 1, so `--effect` is in SD units).
Analysis: two-sample t-test on cluster means (valid for equal cluster sizes; df = 2*(m-1)).
Reports power with a Wilson interval, the design effect 1 + (n-1)*icc, and with --check-null the type I error.
Exit 0 = ran (and, with --target, target met), 1 = target power not reached, 2 = usage error.
For unequal cluster sizes, covariates, binary outcomes or random slopes, simulate the real model: references/simulation-multilevel.md.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys


def _betacf(a, b, x):
    tiny = 1e-300
    qab, qap, qam = a + b, a + 1.0, a - 1.0
    c, d = 1.0, 1.0 - qab * x / qap
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 1000):
        m2 = 2 * m
        aa = m * (b - m) * x / ((qam + m2) * (a + m2))
        d = 1.0 + aa * d
        d = d if abs(d) > tiny else tiny
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        d = 1.0 / d
        h *= d * c
        aa = -(a + m) * (qab + m) * x / ((a + m2) * (qap + m2))
        d = 1.0 + aa * d
        d = d if abs(d) > tiny else tiny
        c = 1.0 + aa / c
        c = c if abs(c) > tiny else tiny
        d = 1.0 / d
        delta = d * c
        h *= delta
        if abs(delta - 1.0) < 1e-15:
            break
    return h


def betainc(a, b, x):
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    ln_front = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log1p(-x)
    if x < (a + 1.0) / (a + b + 2.0):
        return math.exp(ln_front) * _betacf(a, b, x) / a
    return 1.0 - math.exp(ln_front) * _betacf(b, a, 1.0 - x) / b


def t_p2(t, df):
    return betainc(df / 2.0, 0.5, df / (df + t * t))


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z * z / n
    centre = (p + z * z / (2 * n)) / den
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / den
    return max(0.0, centre - half), min(1.0, centre + half)


def design_effect(cluster_size, icc):
    return 1 + (cluster_size - 1) * icc


def simulate(effect, icc, cluster_size, m, sims, alpha, seed):
    rng = random.Random(seed)
    tau, sig = math.sqrt(icc), math.sqrt(1 - icc)
    hits = 0
    for _ in range(sims):
        means = [[], []]
        for arm in (0, 1):
            for _ in range(m):
                u = rng.gauss(0, tau)
                means[arm].append(arm * effect + u + sum(rng.gauss(0, sig) for _ in range(cluster_size)) / cluster_size)
        a, b = means
        ma, mb = sum(a) / m, sum(b) / m
        va = sum((x - ma) ** 2 for x in a) / (m - 1)
        vb = sum((x - mb) ** 2 for x in b) / (m - 1)
        se = math.sqrt((va + vb) / m)
        if se > 0 and t_p2((mb - ma) / se, 2 * m - 2) < alpha:
            hits += 1
    lo, hi = wilson(hits, sims)
    return {"clusters_per_arm": m, "power": hits / sims, "ci95": [lo, hi], "sims": sims}


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--effect", type=float, required=True, help="mean difference in total-SD units")
    ap.add_argument("--icc", type=float, required=True)
    ap.add_argument("--cluster-size", type=int, required=True)
    ap.add_argument("--clusters-per-arm", type=int, nargs="+", required=True, help="one or more values of m to evaluate")
    ap.add_argument("--sims", type=int, default=2000)
    ap.add_argument("--alpha", type=float, default=0.05)
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--target", type=float, default=None, help="exit 1 unless some m reaches this power (lower CI bound not used)")
    ap.add_argument("--check-null", action="store_true", help="also simulate effect = 0 to confirm type I error is near alpha")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    if not (0 < a.alpha < 1):
        print("error: --alpha must be strictly between 0 and 1", file=sys.stderr)
        return 2
    if not (0 <= a.icc < 1) or a.cluster_size < 1 or any(m < 2 for m in a.clusters_per_arm) or a.sims < 100:
        print("error: need 0 <= icc < 1, cluster-size >= 1, clusters-per-arm >= 2, sims >= 100", file=sys.stderr)
        return 2
    res = {"assumptions": {"effect_sd": a.effect, "icc": a.icc, "cluster_size": a.cluster_size, "alpha": a.alpha,
                           "analysis": "t-test on cluster means (balanced clusters)"},
           "design_effect": design_effect(a.cluster_size, a.icc),
           "results": [simulate(a.effect, a.icc, a.cluster_size, m, a.sims, a.alpha, a.seed) for m in a.clusters_per_arm]}
    if a.check_null:
        res["null_check"] = simulate(0.0, a.icc, a.cluster_size, a.clusters_per_arm[0], a.sims, a.alpha, a.seed + 1)
    ok = a.target is None or any(r["power"] >= a.target for r in res["results"])
    print(json.dumps(res, indent=2) if a.json else json.dumps(res))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
