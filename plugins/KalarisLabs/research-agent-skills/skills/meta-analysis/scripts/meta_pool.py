#!/usr/bin/env python3
"""Random-effects meta-analysis, meta-regression and small-study tests (standard library only).

Python fallback for when R/metafor is unavailable. Reproduces metafor's rma.uni() for
REML (default), DL, and EE fits, including the Knapp-Hartung adjustment, and regtest()
(Egger) in its "lm" and "rma" forms, plus PET-PEESE.

Usage:
    python meta_pool.py es.csv --json                                  # REML random effects
    python meta_pool.py es.csv --mods ablat,year --json                # meta-regression
    python meta_pool.py es.csv --method DL --dl-reason "REML did not converge" --json
    python meta_pool.py es.csv --test knha --json                      # Knapp-Hartung CIs
    python meta_pool.py es.csv --bias --json                           # Egger lm + rma, PET-PEESE
    python meta_pool.py es.csv --forest forest.png --funnel funnel.png --transf exp

Input: CSV with columns yi, vi (or sei) and optional study label column 'study' plus moderator
columns. Output JSON keys: model, k, p, tau2, se_tau2, I2, H2, R2, QE, QE_df, QE_p, QM, QM_df,
QM_p, coefficients[], pred (intercept-only), bias{} (when --bias), warnings[].

Exit codes: 0 fit done; 1 fit done but a gate failed (REML non-convergence, k < 3 for
heterogeneity, I2 not estimable); 2 usage/input error.
Validated against metafor documentation output for dat.bcg and dat.egger2001
(tests/test_meta_analysis.py; values in references/validation.md).
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from _dist import chi2_sf, f_sf, norm_ppf, norm_sf, t_ppf, t_sf  # noqa: E402

Matrix = list[list[float]]


# ---------------------------------------------------------------- small linear algebra
def inv(a: Matrix) -> Matrix:
    """Gauss-Jordan inverse with partial pivoting; raises ValueError if singular."""
    n = len(a)
    m = [row[:] + [1.0 if i == j else 0.0 for j in range(n)] for i, row in enumerate(a)]
    for c in range(n):
        piv = max(range(c, n), key=lambda r: abs(m[r][c]))
        if abs(m[piv][c]) < 1e-14 * max(1.0, max(abs(x) for x in m[piv][:n])):
            raise ValueError("model matrix is not of full rank (collinear moderators?)")
        m[c], m[piv] = m[piv], m[c]
        pv = m[c][c]
        m[c] = [x / pv for x in m[c]]
        for r in range(n):
            if r != c and m[r][c] != 0.0:
                f = m[r][c]
                m[r] = [x - f * y for x, y in zip(m[r], m[c])]
    return [row[n:] for row in m]


def xtwx(x: Matrix, w: list[float]) -> Matrix:
    p = len(x[0])
    return [[sum(w[i] * x[i][a] * x[i][b] for i in range(len(x))) for b in range(p)] for a in range(p)]


def xtwy(x: Matrix, w: list[float], y: list[float]) -> list[float]:
    return [sum(w[i] * x[i][a] * y[i] for i in range(len(x))) for a in range(len(x[0]))]


def matvec(a: Matrix, v: list[float]) -> list[float]:
    return [sum(r[j] * v[j] for j in range(len(v))) for r in a]


def p_matrix(x: Matrix, w: list[float]) -> Matrix:
    """P = W - W X (X'WX)^-1 X'W."""
    k = len(x)
    xi = inv(xtwx(x, w))
    wx = [[w[i] * v for v in x[i]] for i in range(k)]
    t = [matvec(xi, row) for row in wx]  # rows: (X'WX)^-1 x_i w_i
    return [[(w[i] if i == j else 0.0) - sum(wx[i][a] * t[j][a] for a in range(len(x[0]))) for j in range(k)]
            for i in range(k)]


def trace(a: Matrix) -> float:
    return sum(a[i][i] for i in range(len(a)))


def quad(a: Matrix, y: list[float]) -> float:
    return sum(y[i] * sum(a[i][j] * y[j] for j in range(len(y))) for i in range(len(y)))


# ---------------------------------------------------------------- estimators
def tau2_dl(y: list[float], v: list[float], x: Matrix) -> float:
    """Generalized DerSimonian-Laird (method of moments with inverse-variance weights)."""
    p0 = p_matrix(x, [1 / vi for vi in v])
    return max(0.0, (quad(p0, y) - (len(y) - len(x[0]))) / trace(p0))


def tau2_he(y: list[float], v: list[float], x: Matrix) -> float:
    """Hedges (HE) estimator; metafor's default starting value for REML."""
    k, p = len(y), len(x[0])
    pu = p_matrix(x, [1.0] * k)
    rss = quad(pu, y)
    # trace(P_unweighted V) = sum_i v_i * P_ii for the identity-weight projection
    return max(0.0, (rss - sum(v[i] * pu[i][i] for i in range(k))) / (k - p))


def tau2_reml(y: list[float], v: list[float], x: Matrix, maxiter: int = 1000, tol: float = 1e-10) -> tuple[float, bool, int]:
    """REML via Fisher scoring with step halving (Harville, 1977; as in metafor)."""
    tau2 = tau2_he(y, v, x)
    for it in range(1, maxiter + 1):
        p = p_matrix(x, [1 / (vi + tau2) for vi in v])
        py = matvec(p, y)
        pp_tr = sum(p[i][j] * p[j][i] for i in range(len(y)) for j in range(len(y)))
        score = 0.5 * (sum(z * z for z in py) - trace(p))
        step = score / (0.5 * pp_tr)
        new = tau2 + step
        while new < 0:
            step /= 2
            new = tau2 + step
            if abs(step) < tol:
                new = 0.0
                break
        if abs(new - tau2) < tol:
            return new, True, it
        tau2 = new
    return tau2, False, maxiter


# ---------------------------------------------------------------- model fit
def fit(y: list[float], v: list[float], x: Matrix, names: list[str], method: str = "REML",
        test: str = "z", level: float = 0.95, btt: list[int] | None = None) -> dict:
    k, p = len(y), len(x[0])
    warnings: list[str] = []
    converged, iters = True, 0
    if method == "EE":
        tau2 = 0.0
    elif method == "DL":
        tau2 = tau2_dl(y, v, x)
    else:
        tau2, converged, iters = tau2_reml(y, v, x)
        if not converged:
            warnings.append("REML did not converge; do not report. Rescale moderators or report DL with the reason.")
    w = [1 / (vi + tau2) for vi in v]
    vb = inv(xtwx(x, w))
    b = matvec(vb, xtwy(x, w, y))
    p_full = p_matrix(x, w)
    se_tau2 = None
    if method == "REML":
        pp_tr = sum(p_full[i][j] * p_full[j][i] for i in range(k) for j in range(k))
        se_tau2 = math.sqrt(2 / pp_tr)
    df = k - p
    if test == "knha":
        if df < 1:
            raise ValueError("Knapp-Hartung needs k > p")
        s2 = quad(p_full, y) / df
        vb = [[e * s2 for e in row] for row in vb]
    p0 = p_matrix(x, [1 / vi for vi in v])
    qe = quad(p0, y)
    s2_typ = (k - p) / trace(p0) if k > p else float("nan")
    i2 = 100 * tau2 / (tau2 + s2_typ) if k > p else float("nan")
    h2 = (tau2 + s2_typ) / s2_typ if k > p else float("nan")
    use_t = test in ("t", "knha")
    crit = t_ppf(1 - (1 - level) / 2, df) if use_t else norm_ppf(1 - (1 - level) / 2)
    coefs = []
    for j in range(p):
        se = math.sqrt(vb[j][j])
        stat = b[j] / se
        pval = 2 * (t_sf(abs(stat), df) if use_t else norm_sf(abs(stat)))
        coefs.append({"name": names[j], "estimate": b[j], "se": se, "stat": stat, "pval": pval,
                      "ci_lb": b[j] - crit * se, "ci_ub": b[j] + crit * se})
    out = {"model": "EE" if method == "EE" else method, "test": test, "k": k, "p": p, "tau2": tau2,
           "tau": math.sqrt(tau2), "se_tau2": se_tau2, "I2": i2, "H2": h2, "QE": qe, "QE_df": df,
           "QE_p": chi2_sf(qe, df) if df > 0 else None, "coefficients": coefs, "converged": converged,
           "iterations": iters, "warnings": warnings, "vb": vb}
    has_int = names[0] == "intrcpt"
    tested = btt or (list(range(1, p)) if has_int else list(range(p)))
    if tested and (p > 1 or not has_int):
        sub = [[vb[a][c] for c in tested] for a in tested]
        bs = [b[a] for a in tested]
        qm = quad(inv(sub), bs)
        m = len(tested)
        if use_t:
            out.update({"QM": qm / m, "QM_df": [m, df], "QM_p": f_sf(qm / m, m, df), "QM_stat": "F"})
        else:
            out.update({"QM": qm, "QM_df": m, "QM_p": chi2_sf(qm, m), "QM_stat": "chi2"})
    if p == 1 and has_int and method != "EE":
        est, se = b[0], math.sqrt(vb[0][0])
        pi_half = crit * math.sqrt(se * se + tau2)
        out["pred"] = {"pred": est, "ci_lb": est - crit * se, "ci_ub": est + crit * se,
                       "pi_lb": est - pi_half, "pi_ub": est + pi_half}
    if k < 5 and method != "EE":
        warnings.append(f"k = {k}: tau2 and I2 are very imprecise; report the prediction interval and say so.")
    return out


# ---------------------------------------------------------------- small-study / bias tests
def egger_lm(y: list[float], v: list[float]) -> dict:
    """Classical Egger test: weighted regression of yi on sei with multiplicative dispersion."""
    k = len(y)
    if k < 3:
        raise ValueError("Egger test needs k >= 3")
    sei = [math.sqrt(vi) for vi in v]
    x = [[1.0, s] for s in sei]
    w = [1 / vi for vi in v]
    xi = inv(xtwx(x, w))
    b = matvec(xi, xtwy(x, w, y))
    rss = sum(w[i] * (y[i] - b[0] - b[1] * sei[i]) ** 2 for i in range(k))
    s2 = rss / (k - 2)
    se = [math.sqrt(xi[j][j] * s2) for j in range(2)]
    t = b[1] / se[1]
    crit = t_ppf(0.975, k - 2)
    return {"model": "lm", "predictor": "sei", "stat": t, "df": k - 2, "pval": 2 * t_sf(abs(t), k - 2),
            "limit_estimate": b[0], "limit_ci": [b[0] - crit * se[0], b[0] + crit * se[0]],
            "limit_pval": 2 * t_sf(abs(b[0] / se[0]), k - 2)}


def pet_peese(y: list[float], v: list[float]) -> dict:
    """PET-PEESE (Stanley & Doucouliagos, 2014): use PEESE (predictor vi) if the PET limit estimate is significant."""
    pet = egger_lm(y, v)
    k = len(y)
    x = [[1.0, vi] for vi in v]
    w = [1 / vi for vi in v]
    xi = inv(xtwx(x, w))
    b = matvec(xi, xtwy(x, w, y))
    s2 = sum(w[i] * (y[i] - b[0] - b[1] * v[i]) ** 2 for i in range(k)) / (k - 2)
    se0 = math.sqrt(xi[0][0] * s2)
    crit = t_ppf(0.975, k - 2)
    peese = {"limit_estimate": b[0], "limit_ci": [b[0] - crit * se0, b[0] + crit * se0]}
    use = "PEESE" if pet["limit_pval"] < 0.05 else "PET"
    chosen = peese if use == "PEESE" else {"limit_estimate": pet["limit_estimate"], "limit_ci": pet["limit_ci"]}
    return {"PET": {"limit_estimate": pet["limit_estimate"], "limit_ci": pet["limit_ci"],
                    "limit_pval": pet["limit_pval"]}, "PEESE": peese, "selected": use, "estimate": chosen,
            "rule": "PEESE if PET intercept p < .05 (two-sided), else PET"}


def bias_tests(y: list[float], v: list[float], method: str) -> dict:
    res = {"egger_lm": egger_lm(y, v)}
    x = [[1.0, math.sqrt(vi)] for vi in v]
    m = fit(y, v, x, ["intrcpt", "sei"], method=method)
    c = m["coefficients"]
    res["egger_rma"] = {"model": "rma", "predictor": "sei", "stat": c[1]["stat"], "pval": c[1]["pval"],
                        "limit_estimate": c[0]["estimate"], "limit_ci": [c[0]["ci_lb"], c[0]["ci_ub"]]}
    res["pet_peese"] = pet_peese(y, v)
    res["note"] = ("Asymmetry tests detect small-study effects, not publication bias specifically. "
                   "Power is low for k < 10; do not run them below k = 10 (report 'not assessed').")
    return res


# ---------------------------------------------------------------- plots (optional matplotlib)
def plots(labels, y, v, res, forest: Path | None, funnel: Path | None, transf: str | None) -> None:
    try:
        import matplotlib

        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except ImportError as exc:  # pragma: no cover - depends on environment
        raise SystemExit("error: plotting needs matplotlib (uv pip install matplotlib)") from exc
    tf = math.exp if transf == "exp" else (lambda z: z)
    z = norm_ppf(0.975)
    if forest:
        k = len(y)
        fig, ax = plt.subplots(figsize=(7, 0.35 * k + 1.6))
        for i in range(k):
            se = math.sqrt(v[i])
            row = k - i
            ax.plot([tf(y[i] - z * se), tf(y[i] + z * se)], [row, row], color="black", lw=1)
            ax.plot(tf(y[i]), row, "s", color="black", ms=4)
        pr = res.get("pred")
        if pr:
            ax.fill([tf(pr["ci_lb"]), tf(pr["pred"]), tf(pr["ci_ub"]), tf(pr["pred"])], [0, 0.3, 0, -0.3], "black")
            ax.plot([tf(pr["pi_lb"]), tf(pr["pi_ub"])], [-0.6, -0.6], color="grey", lw=2)
        ax.axvline(tf(0), color="grey", ls=":")
        ax.set_yticks(list(range(k, 0, -1)) + [0], labels + ["RE model"])
        if transf == "exp":
            ax.set_xscale("log")
        ax.set_xlabel("Effect (back-transformed)" if transf else "Effect")
        fig.tight_layout()
        fig.savefig(forest, dpi=200)
        plt.close(fig)
    if funnel:
        est = res["coefficients"][0]["estimate"]
        se = [math.sqrt(vi) for vi in v]
        mx = max(se) * 1.05
        fig, ax = plt.subplots(figsize=(5, 4))
        ax.plot([est - z * mx, est, est + z * mx], [mx, 0, mx], color="grey", lw=1)
        ax.scatter(y, se, color="black", s=12)
        ax.axvline(est, color="black", lw=1)
        ax.invert_yaxis()
        ax.set_xlabel("Effect (yi)")
        ax.set_ylabel("Standard error")
        fig.tight_layout()
        fig.savefig(funnel, dpi=200)
        plt.close(fig)


# ---------------------------------------------------------------- CLI
def read_input(path: Path, mods: list[str]) -> tuple[list[str], list[float], list[float], Matrix]:
    with path.open(newline="", encoding="utf-8-sig") as fh:
        rows = list(csv.DictReader(fh))
    if not rows:
        raise ValueError("no data rows")
    labels, y, v, x = [], [], [], []
    for i, r in enumerate(rows, start=1):
        try:
            yi = float(r["yi"])
            if (r.get("vi") or "").strip():
                vi = float(r["vi"])
            elif (r.get("sei") or "").strip():
                vi = float(r["sei"]) ** 2
            else:
                raise ValueError("needs vi or sei")
            row = [1.0] + [float(r[m]) for m in mods]
        except KeyError as exc:
            raise ValueError(f"row {i}: missing column {exc}") from exc
        except ValueError as exc:
            raise ValueError(f"row {i}: {exc}") from exc
        if vi <= 0:
            raise ValueError(f"row {i}: sampling variance must be > 0 (did you pass SEs as vi?)")
        labels.append(r.get("study") or r.get("author") or str(i))
        y.append(yi)
        v.append(vi)
        x.append(row)
    return labels, y, v, x


def main(argv: list[str] | None = None) -> int:
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("csv", type=Path)
    ap.add_argument("--method", choices=["REML", "DL", "EE"], default="REML")
    ap.add_argument("--dl-reason", help="required with --method DL: why REML is not used")
    ap.add_argument("--mods", default="", help="comma-separated moderator columns (meta-regression)")
    ap.add_argument("--test", choices=["z", "t", "knha"], default="z")
    ap.add_argument("--level", type=float, default=95.0)
    ap.add_argument("--bias", action="store_true", help="Egger (lm and rma) and PET-PEESE")
    ap.add_argument("--forest", type=Path)
    ap.add_argument("--funnel", type=Path)
    ap.add_argument("--transf", choices=["exp"], help="back-transform plot axis and 'pred_transf' (log OR/RR)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    if args.method == "DL" and not args.dl_reason:
        print("error: --method DL needs --dl-reason (REML is the default; DL only as a stated fallback)",
              file=sys.stderr)
        return 2
    mods = [m.strip() for m in args.mods.split(",") if m.strip()]
    try:
        labels, y, v, x = read_input(args.csv, mods)
        if len(y) < 2:
            raise ValueError("need at least 2 studies")
        names = ["intrcpt"] + mods
        res = fit(y, v, x, names, args.method, args.test, args.level / 100)
        if mods and args.method != "EE":
            base = fit(y, v, [[1.0] for _ in y], ["intrcpt"], args.method)
            res["R2"] = max(0.0, 100 * (base["tau2"] - res["tau2"]) / base["tau2"]) if base["tau2"] > 0 else 0.0
        if args.method == "DL":
            res["dl_reason"] = args.dl_reason
        if args.bias:
            if mods:
                res["warnings"].append("--bias runs on the intercept-only data; moderators ignored for bias tests.")
            if len(y) < 10:
                res["bias"] = {"status": "not-assessed", "reason": f"k = {len(y)} < 10"}
            else:
                res["bias"] = bias_tests(y, v, "REML" if args.method == "EE" else args.method)
        if args.transf == "exp" and "pred" in res:
            res["pred_transf"] = {k2: math.exp(val) for k2, val in res["pred"].items()}
        if args.forest or args.funnel:
            plots(labels, y, v, res, args.forest, args.funnel, args.transf)
    except (OSError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    res.pop("vb", None)
    gate_fail = (not res["converged"]) or (res["k"] < 3 and args.method != "EE")
    if args.json:
        print(json.dumps(res, indent=2, default=lambda o: None))
    else:
        c0 = res["coefficients"]
        print(f"{res['model']} k={res['k']} tau2={res['tau2']:.4f} I2={res['I2']:.2f}% "
              f"QE({res['QE_df']})={res['QE']:.4f} p={res['QE_p']}")
        for c in c0:
            print(f"  {c['name']:>10} {c['estimate']:9.4f} se={c['se']:.4f} p={c['pval']:.4g} "
                  f"[{c['ci_lb']:.4f}, {c['ci_ub']:.4f}]")
        for wmsg in res["warnings"]:
            print("WARNING:", wmsg)
    return 1 if gate_fail else 0


if __name__ == "__main__":
    sys.exit(main())
