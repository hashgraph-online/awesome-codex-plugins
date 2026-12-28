#!/usr/bin/env python3
"""Gate for Stan (NUTS) output: divergences, treedepth, E-BFMI, rank-normalised split R-hat, bulk/tail ESS.

Input: CmdStan output CSV files, one per chain (CmdStanPy/cmdstanr write these). Standard library only.
Thresholds follow the Stan 'diagnostics warnings' page (see references/facts.yaml).
Exit 0 = every check passes, 1 = at least one check failed, 2 = usage/input error.
"""
from __future__ import annotations

import argparse
import json
import math
import re
import statistics
import sys
from statistics import NormalDist

_ND = NormalDist()


def read_chain(path: str):
    """Return (columns, rows, meta) from a CmdStan CSV; drops warmup rows when saved."""
    meta, header, rows = {}, None, []
    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            if line.startswith("#"):
                m = re.match(r"#\s*(\w+)\s*=\s*([\w.+-]+)", line)
                if m:
                    meta.setdefault(m.group(1), m.group(2))
                continue
            if header is None:
                header = line.split(",")
                continue
            rows.append([float(x) for x in line.split(",")])
    if header is None or not rows:
        raise ValueError(f"{path}: no draws found")
    if meta.get("save_warmup") == "1":
        rows = rows[int(float(meta.get("num_warmup", 0))):]
    return header, rows, meta


def split_chains(chains):
    out = []
    for c in chains:
        h = len(c) // 2
        out += [c[:h], c[h:2 * h]]
    return out


def rank_normalise(chains):
    flat = [(v, i, j) for i, c in enumerate(chains) for j, v in enumerate(c)]
    order = sorted(range(len(flat)), key=lambda k: flat[k][0])
    ranks = [0.0] * len(flat)
    k = 0
    while k < len(order):  # average ranks over ties
        e = k
        while e + 1 < len(order) and flat[order[e + 1]][0] == flat[order[k]][0]:
            e += 1
        for t in range(k, e + 1):
            ranks[order[t]] = (k + e) / 2 + 1
        k = e + 1
    s = len(flat)
    z = [_ND.inv_cdf((r - 3 / 8) / (s + 1 / 4)) for r in ranks]
    out, p = [], 0
    for c in chains:
        out.append(z[p:p + len(c)])
        p += len(c)
    return out


def _rhat(chains):
    n, m = len(chains[0]), len(chains)
    means = [sum(c) / n for c in chains]
    w = sum(statistics.variance(c) for c in chains) / m
    b = n * statistics.variance(means) if m > 1 else 0.0
    if w <= 0:
        return float("nan")
    return math.sqrt(((n - 1) / n * w + b / n) / w)


def rhat(chains):
    """Rank-normalised split R-hat: max of bulk and folded versions."""
    sc = split_chains(chains)
    med = statistics.median([v for c in sc for v in c])
    folded = [[abs(v - med) for v in c] for c in sc]
    return max(_rhat(rank_normalise(sc)), _rhat(rank_normalise(folded)))


def _ess(chains):
    n, m = len(chains[0]), len(chains)
    means = [sum(c) / n for c in chains]
    w = sum(statistics.variance(c) for c in chains) / m
    b_over_n = statistics.variance(means) if m > 1 else 0.0
    var_plus = (n - 1) / n * w + b_over_n
    if var_plus <= 0:
        return float("nan")
    cent = [[v - mu for v in c] for c, mu in zip(chains, means)]

    def rho(t):
        acov = sum(sum(c[i] * c[i + t] for i in range(n - t)) / n for c in cent) / m
        return 1 - (w - acov) / var_plus

    total, prev, t = 0.0, float("inf"), 0
    while t + 1 < n:
        pair = rho(t) + rho(t + 1)
        if pair < 0:
            break
        prev = min(prev, pair)
        total += prev
        t += 2
    tau = max(-1 + 2 * total, 1 / math.log10(n * m))
    return n * m / tau


def ess_bulk(chains):
    return _ess(rank_normalise(split_chains(chains)))


def ess_tail(chains):
    sc = split_chains(chains)
    flat = sorted(v for c in sc for v in c)
    vals = []
    for q in (0.05, 0.95):
        thr = flat[min(len(flat) - 1, int(q * len(flat)))]
        vals.append(_ess([[1.0 if v <= thr else 0.0 for v in c] for c in sc]))
    return min(vals)


def ebfmi(energy):
    d = sum((energy[i] - energy[i - 1]) ** 2 for i in range(1, len(energy)))
    mu = sum(energy) / len(energy)
    den = sum((e - mu) ** 2 for e in energy)
    return d / den if den > 0 else float("nan")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv", nargs="+", help="CmdStan CSV, one file per chain")
    ap.add_argument("--rhat-max", type=float, default=1.01)
    ap.add_argument("--ess-min", type=float, default=400.0)
    ap.add_argument("--ebfmi-min", type=float, default=0.3)
    ap.add_argument("--max-treedepth-frac", type=float, default=0.0, help="allowed fraction of transitions at max_depth")
    ap.add_argument("--params", default=None, help="regex; only these parameters get R-hat/ESS (default: all non-sampler columns)")
    ap.add_argument("--ignore", default=None, help="regex of parameters to skip (e.g. '^y_rep')")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        data = [read_chain(p) for p in a.csv]
    except (OSError, ValueError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    cols = data[0][0]
    if any(d[0] != cols for d in data):
        print("error: chains have different columns", file=sys.stderr)
        return 2
    if len({len(d[1]) for d in data}) != 1:
        print("error: chains have different numbers of draws", file=sys.stderr)
        return 2
    idx = {c: i for i, c in enumerate(cols)}
    need = ["divergent__", "treedepth__", "energy__"]
    if any(c not in idx for c in need):
        print(f"error: missing sampler columns {[c for c in need if c not in idx]}; was this a NUTS run?", file=sys.stderr)
        return 2
    n_chains, n_draws = len(data), len(data[0][1])
    failures, report = [], {"n_chains": n_chains, "draws_per_chain": n_draws}
    if n_chains < 4:
        failures.append(f"only {n_chains} chains; Stan guidance is to run at least four")
    div = sum(int(r[idx["divergent__"]]) for _, rows, _ in data for r in rows)
    report["divergences"] = div
    if div:
        failures.append(f"{div} divergent transitions")
    md = int(float(data[0][2].get("max_depth", 10)))
    hits = sum(1 for _, rows, _ in data for r in rows if r[idx["treedepth__"]] >= md)
    report.update(max_depth=md, treedepth_hits=hits)
    if hits / (n_chains * n_draws) > a.max_treedepth_frac:
        failures.append(f"{hits} transitions hit max treedepth {md}")
    report["ebfmi"] = [round(ebfmi([r[idx["energy__"]] for r in rows]), 4) for _, rows, _ in data]
    if any(e < a.ebfmi_min for e in report["ebfmi"]):
        failures.append(f"E-BFMI below {a.ebfmi_min}: {report['ebfmi']}")
    pat = re.compile(a.params) if a.params else None
    skip = re.compile(a.ignore) if a.ignore else None
    params = {}
    for c in cols:
        if c.endswith("__") or (pat and not pat.search(c)) or (skip and skip.search(c)):
            continue
        chains = [[r[idx[c]] for r in rows] for _, rows, _ in data]
        if min(len(set(ch)) for ch in chains) <= 1 and len({v for ch in chains for v in ch}) <= 1:
            continue  # constant quantity
        rh, eb, et = rhat(chains), ess_bulk(chains), ess_tail(chains)
        params[c] = {"rhat": round(rh, 4), "ess_bulk": round(eb, 1), "ess_tail": round(et, 1)}
        if rh > a.rhat_max or math.isnan(rh):
            failures.append(f"{c}: rank-normalised split R-hat {rh:.4f} > {a.rhat_max}")
        if eb < a.ess_min or et < a.ess_min:
            failures.append(f"{c}: ESS bulk {eb:.0f} / tail {et:.0f} < {a.ess_min:.0f}")
    report.update(parameters_checked=len(params), parameters=params, failures=failures, ok=not failures)
    if a.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"chains={n_chains} draws/chain={n_draws} divergences={div} treedepth_hits={hits} ebfmi={report['ebfmi']}")
        worst = sorted(params.items(), key=lambda kv: -kv[1]["rhat"])[:5]
        for k, v in worst:
            print(f"  {k}: {v}")
        print("PASS" if not failures else "FAIL")
        for f in failures[:20]:
            print("  -", f)
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
