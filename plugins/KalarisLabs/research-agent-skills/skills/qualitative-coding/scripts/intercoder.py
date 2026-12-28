"""Intercoder agreement for categorical codes: percent agreement, Cohen's kappa (two coders), Krippendorff's alpha (nominal,
any number of coders, missing values allowed) and per-code agreement.

Usage:
  python intercoder.py codes.csv [--min-alpha 0.667] [--json]

codes.csv is long format: unit,coder,code   (one row per coder per unit; leave a unit out for a coder who did not code it).
A unit = the segment that BOTH coders were given (decide units before coding). Units coded by only one coder are ignored for
agreement and counted in the report. Multi-label coding: run once per code as binary present/absent, not on a joined string.

Thresholds are conventions, not laws; pass the one your study preregistered or your field uses via --min-alpha / --min-kappa. With no
threshold the script reports numbers and exits 0.

Exit codes: 0 computed (and thresholds met if given), 1 a given threshold not met, 2 usage/input error.
"""

from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from itertools import permutations


def load(path: str) -> dict[str, dict[str, str]]:
    units: dict[str, dict[str, str]] = defaultdict(dict)
    rows = list(csv.DictReader(open(path, encoding="utf-8-sig", newline="")))
    if not rows or not {"unit", "coder", "code"} <= set(rows[0]):
        raise ValueError("codes.csv needs columns unit,coder,code")
    for r in rows:
        u, c, k = r["unit"].strip(), r["coder"].strip(), r["code"].strip()
        if not u or not c or k == "":
            continue
        if c in units[u]:
            raise ValueError(f"unit {u!r} coded twice by {c!r}: use one code per row or split multi-label codes")
        units[u][c] = k
    return units


def cohen_kappa(pairs: list[tuple[str, str]]) -> tuple[float | None, float]:
    n = len(pairs)
    po = sum(a == b for a, b in pairs) / n
    ca, cb = Counter(a for a, _ in pairs), Counter(b for _, b in pairs)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / n**2
    return (None if pe == 1 else round((po - pe) / (1 - pe), 4)), round(po, 4)


def krippendorff_alpha_nominal(units: dict[str, dict[str, str]]) -> float | None:
    coin: Counter = Counter()
    for vals in units.values():
        v = list(vals.values())
        m = len(v)
        if m < 2:
            continue
        for a, b in permutations(range(m), 2):
            coin[(v[a], v[b])] += 1 / (m - 1)
    n = sum(coin.values())
    if n <= 1:
        return None
    marg: Counter = Counter()
    for (c, _), w in coin.items():
        marg[c] += w
    do = sum(w for (c, k), w in coin.items() if c != k) / n
    de = sum(marg[c] * marg[k] for c in marg for k in marg if c != k) / (n * (n - 1))
    return None if de == 0 else round(1 - do / de, 4)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("codes")
    ap.add_argument("--min-alpha", type=float)
    ap.add_argument("--min-kappa", type=float)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    try:
        units = load(a.codes)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    both = {u: v for u, v in units.items() if len(v) >= 2}
    if not both:
        print("error: no unit was coded by two or more coders", file=sys.stderr)
        return 2
    coders = sorted({c for v in both.values() for c in v})
    res: dict = {"units_total": len(units), "units_multi_coded": len(both), "units_single_coder_ignored": len(units) - len(both),
                 "coders": coders, "alpha_nominal": krippendorff_alpha_nominal(both)}
    allv = [v for vals in both.values() for v in vals.values()]
    res["code_frequencies"] = dict(Counter(allv))
    if len(set(allv)) == 1:
        res["warning"] = "only one code value used: agreement statistics are undefined or misleading"
    if len(coders) == 2:
        pairs = [(v[coders[0]], v[coders[1]]) for v in both.values() if coders[0] in v and coders[1] in v]
        res["kappa"], res["percent_agreement"] = cohen_kappa(pairs)
        res["disagreements"] = Counter(f"{x} vs {y}" for x, y in pairs if x != y).most_common(10)
        per = {}
        for code in sorted(set(allv)):
            bp = [(x == code, y == code) for x, y in pairs if x == code or y == code]
            per[code] = round(sum(p == q for p, q in bp) / len(bp), 3) if bp else None
        res["per_code_agreement_when_used_by_either"] = per
    else:
        res["note"] = "Cohen's kappa is for exactly two coders; use alpha"
    fail = []
    if a.min_alpha is not None and (res["alpha_nominal"] is None or res["alpha_nominal"] < a.min_alpha):
        fail.append(f"alpha {res['alpha_nominal']} < {a.min_alpha}")
    if a.min_kappa is not None and (res.get("kappa") is None or res["kappa"] < a.min_kappa):
        fail.append(f"kappa {res.get('kappa')} < {a.min_kappa}")
    res["threshold_failures"] = fail
    if a.json:
        print(json.dumps(res, indent=2))
    else:
        for k, v in res.items():
            print(f"{k}: {v}")
    return 1 if fail else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
