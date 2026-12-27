#!/usr/bin/env python3
"""Compute effect sizes (yi) and sampling variances (vi) for meta-analysis from a study CSV.

Usage:
    python effect_sizes.py studies.csv --measure SMD --out es.csv [--json]
    python effect_sizes.py studies.csv --measure OR --out es.csv
    python effect_sizes.py es_d.csv --convert d2logor --out es_logor.csv

Measures and the columns each needs (column names follow metafor's escalc() arguments):
    SMD   Hedges' g. Per row, the first complete route is used:
            means:  m1i, sd1i, n1i, m2i, sd2i, n2i
            t:      ti, n1i, n2i            (independent-samples t; sign = direction)
            F:      fi, n1i, n2i, sign      (one-way F with df1 = 1 only; sign = +1/-1)
            d:      di, n1i, n2i            (reported Cohen's d)
    MD    raw mean difference: m1i, sd1i, n1i, m2i, sd2i, n2i
    OR    log odds ratio: ai, bi, ci, di  or  ai, n1i, ci, n2i
    RR    log risk ratio: ai, bi, ci, di  or  ai, n1i, ci, n2i
    ZCOR  Fisher r-to-z: ri, ni
    COR   raw correlation: ri, ni
Conversions (input columns yi, vi):
    d2logor, logor2d, r2d (needs ni), d2r (needs n1i, n2i), z2r

Zero cells (OR/RR): 0.5 is added to all four cells of a study with any zero cell
(metafor default add=1/2, to="only0"). A study with zero events in both arms is flagged.

Exit codes: 0 all rows computed, 1 one or more rows could not be computed, 2 usage/input error.
Formulas and their sources: references/effect-size-formulas.md.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

MEASURES = ("SMD", "MD", "OR", "RR", "ZCOR", "COR")
CONVERSIONS = ("d2logor", "logor2d", "r2d", "d2r", "z2r")


class RowError(ValueError):
    """A row lacks the inputs for the requested measure."""


def _num(row: dict, key: str) -> float | None:
    v = (row.get(key) or "").strip()
    if v == "" or v.upper() in {"NA", "NAN", "NULL"}:
        return None
    try:
        return float(v)
    except ValueError as exc:
        raise RowError(f"column {key!r} is not numeric: {v!r}") from exc


def _have(row: dict, *keys: str) -> list[float] | None:
    vals = [_num(row, k) for k in keys]
    return None if any(v is None for v in vals) else vals  # type: ignore[return-value]


def hedges_j(m: float) -> float:
    """Exact small-sample correction J(m) = Gamma(m/2) / (sqrt(m/2) Gamma((m-1)/2)) (Hedges, 1981)."""
    return math.exp(math.lgamma(m / 2) - 0.5 * math.log(m / 2) - math.lgamma((m - 1) / 2))


def smd_from_d(d: float, n1: float, n2: float) -> tuple[float, float]:
    """Bias-corrected g and its large-sample variance 1/n1 + 1/n2 + g^2 / (2 (n1 + n2))."""
    if n1 < 2 or n2 < 2:
        raise RowError("SMD needs n1i >= 2 and n2i >= 2")
    g = hedges_j(n1 + n2 - 2) * d
    return g, 1 / n1 + 1 / n2 + g * g / (2 * (n1 + n2))


def smd(row: dict) -> tuple[float, float, str]:
    """Hedges' g via the first complete input route."""
    v = _have(row, "m1i", "sd1i", "n1i", "m2i", "sd2i", "n2i")
    if v:
        m1, s1, n1, m2, s2, n2 = v
        sp = math.sqrt(((n1 - 1) * s1 ** 2 + (n2 - 1) * s2 ** 2) / (n1 + n2 - 2))
        if sp <= 0:
            raise RowError("pooled SD is zero")
        return (*smd_from_d((m1 - m2) / sp, n1, n2), "means")
    v = _have(row, "ti", "n1i", "n2i")
    if v:
        t, n1, n2 = v
        return (*smd_from_d(t * math.sqrt(1 / n1 + 1 / n2), n1, n2), "t")
    v = _have(row, "fi", "n1i", "n2i")
    if v:
        sign = _num(row, "sign")
        if sign not in (1.0, -1.0):
            raise RowError("F route needs a 'sign' column of +1 or -1 (F carries no direction)")
        f, n1, n2 = v
        return (*smd_from_d(sign * math.sqrt(f) * math.sqrt(1 / n1 + 1 / n2), n1, n2), "F(df1=1)")
    v = _have(row, "di", "n1i", "n2i")
    if v:
        return (*smd_from_d(*v), "d")
    raise RowError("SMD needs means+SDs+ns, or ti+n1i+n2i, or fi+n1i+n2i+sign, or di+n1i+n2i")


def md(row: dict) -> tuple[float, float, str]:
    v = _have(row, "m1i", "sd1i", "n1i", "m2i", "sd2i", "n2i")
    if not v:
        raise RowError("MD needs m1i, sd1i, n1i, m2i, sd2i, n2i")
    m1, s1, n1, m2, s2, n2 = v
    return m1 - m2, s1 ** 2 / n1 + s2 ** 2 / n2, "means"


def _cells(row: dict) -> tuple[float, float, float, float, str]:
    v = _have(row, "ai", "bi", "ci", "di")
    if v:
        a, b, c, d = v
    else:
        v = _have(row, "ai", "n1i", "ci", "n2i")
        if not v:
            raise RowError("needs ai, bi, ci, di or ai, n1i, ci, n2i")
        a, n1, c, n2 = v
        b, d = n1 - a, n2 - c
    if min(a, b, c, d) < 0:
        raise RowError("negative cell count")
    note = "cells"
    if (a == 0 and c == 0) or (b == 0 and d == 0):
        note = "cells; WARNING no events (or only events) in both arms - consider excluding (drop00)"
    if min(a, b, c, d) == 0:
        a, b, c, d = a + 0.5, b + 0.5, c + 0.5, d + 0.5
        note += "; +0.5 added to all cells (zero cell)"
    return a, b, c, d, note


def log_or(row: dict) -> tuple[float, float, str]:
    a, b, c, d, note = _cells(row)
    return math.log(a * d / (b * c)), 1 / a + 1 / b + 1 / c + 1 / d, note


def log_rr(row: dict) -> tuple[float, float, str]:
    a, b, c, d, note = _cells(row)
    n1, n2 = a + b, c + d
    return math.log((a / n1) / (c / n2)), 1 / a - 1 / n1 + 1 / c - 1 / n2, note


def zcor(row: dict) -> tuple[float, float, str]:
    v = _have(row, "ri", "ni")
    if not v:
        raise RowError("ZCOR needs ri, ni")
    r, n = v
    if not -1 < r < 1 or n <= 3:
        raise RowError("ZCOR needs -1 < ri < 1 and ni > 3")
    return math.atanh(r), 1 / (n - 3), "r"


def cor(row: dict) -> tuple[float, float, str]:
    v = _have(row, "ri", "ni")
    if not v:
        raise RowError("COR needs ri, ni")
    r, n = v
    if not -1 < r < 1 or n <= 1:
        raise RowError("COR needs -1 < ri < 1 and ni > 1")
    return r, (1 - r * r) ** 2 / (n - 1), "r"


def convert(row: dict, how: str) -> tuple[float, float, str]:
    """Convert an existing yi/vi between metrics (Borenstein et al., 2009, ch. 7)."""
    v = _have(row, "yi", "vi")
    if not v:
        raise RowError("conversion needs yi and vi columns")
    y, vi = v
    if how == "d2logor":
        return y * math.pi / math.sqrt(3), vi * math.pi ** 2 / 3, how
    if how == "logor2d":
        return y * math.sqrt(3) / math.pi, vi * 3 / math.pi ** 2, how
    if how == "r2d":
        if not -1 < y < 1:
            raise RowError("r must be in (-1, 1)")
        return 2 * y / math.sqrt(1 - y * y), 4 * vi / (1 - y * y) ** 3, how
    if how == "d2r":
        ns = _have(row, "n1i", "n2i")
        if not ns:
            raise RowError("d2r needs n1i and n2i")
        a = (ns[0] + ns[1]) ** 2 / (ns[0] * ns[1])
        return y / math.sqrt(y * y + a), a * a * vi / (y * y + a) ** 3, how
    if how == "z2r":
        r = math.tanh(y)
        return r, vi * (1 - r * r) ** 2, how  # delta method
    raise RowError(f"unknown conversion {how}")


FUNCS = {"SMD": smd, "MD": md, "OR": log_or, "RR": log_rr, "ZCOR": zcor, "COR": cor}


def compute(rows: list[dict], measure: str | None, conversion: str | None) -> tuple[list[dict], list[dict]]:
    out, errors = [], []
    for i, row in enumerate(rows, start=1):
        try:
            yi, vi, route = convert(row, conversion) if conversion else FUNCS[measure](row)  # type: ignore[index]
            if not (math.isfinite(yi) and math.isfinite(vi)) or vi <= 0:
                raise RowError("non-finite estimate or non-positive variance")
            new = dict(row)
            new.update({"yi": f"{yi:.10g}", "vi": f"{vi:.10g}", "measure": conversion or measure, "route": route})
            out.append(new)
        except RowError as exc:
            errors.append({"row": i, "study": row.get("study") or row.get("id") or str(i), "error": str(exc)})
    return out, errors


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("csv", type=Path)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--measure", choices=MEASURES)
    g.add_argument("--convert", choices=CONVERSIONS)
    ap.add_argument("--out", type=Path, help="write rows with yi, vi, measure, route columns")
    ap.add_argument("--json", action="store_true", help="print a JSON report")
    args = ap.parse_args(argv)
    try:
        with args.csv.open(newline="", encoding="utf-8-sig") as fh:
            rows = list(csv.DictReader(fh))
    except OSError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if not rows:
        print("error: no data rows", file=sys.stderr)
        return 2
    out, errors = compute(rows, args.measure, args.convert)
    if args.out and out:
        with args.out.open("w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=list(out[0].keys()))
            w.writeheader()
            w.writerows(out)
    report = {"measure": args.measure or args.convert, "computed": len(out), "failed": errors,
              "rows": [{k: r[k] for k in ("yi", "vi", "route")} for r in out]}
    if args.json:
        print(json.dumps(report, indent=2))
    else:
        print(f"computed {len(out)} of {len(rows)} rows ({report['measure']})")
        for e in errors:
            print(f"  row {e['row']} ({e['study']}): {e['error']}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
