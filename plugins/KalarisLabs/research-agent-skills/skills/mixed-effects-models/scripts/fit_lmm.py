#!/usr/bin/env python3
"""Fit a linear mixed model with statsmodels MixedLM and print a reportable summary.

Python fallback for lme4::lmer. Gaussian outcome only. Exit 0 = converged and non-singular,
1 = not converged or singular (do not report), 2 = usage/input/dependency error.
"""
from __future__ import annotations

import argparse
import json
import sys


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("csv")
    ap.add_argument("--formula", required=True, help='fixed effects, e.g. "Reaction ~ Days"')
    ap.add_argument("--group", required=True, help="grouping column")
    ap.add_argument("--re", default=None, help='random-effects formula, e.g. "~Days"; default random intercept only')
    ap.add_argument("--ml", action="store_true", help="use ML instead of REML (needed to compare fixed effects by LRT)")
    ap.add_argument("--allow-singular", action="store_true", help="exit 0 on singular fit (still flagged in output)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        import numpy as np
        import pandas as pd
        import statsmodels.formula.api as smf
    except ImportError as e:
        print(f"error: {e}. Install: uv pip install statsmodels pandas numpy", file=sys.stderr)
        return 2
    try:
        df = pd.read_csv(a.csv)
        if a.group not in df.columns:
            raise KeyError(f"group column {a.group!r} not in {list(df.columns)}")
        model = smf.mixedlm(a.formula, df.dropna(), groups=df.dropna()[a.group], re_formula=a.re)
        fit = model.fit(reml=not a.ml)
    except Exception as e:  # noqa: BLE001 - surface any patsy/KeyError/linalg error as usage error
        print(f"error: {type(e).__name__}: {e}", file=sys.stderr)
        return 2
    cov = np.atleast_2d(fit.cov_re.values)
    names = list(fit.cov_re.columns)
    sd = np.sqrt(np.clip(np.diag(cov), 0, None))
    corr = None
    if len(names) == 2 and sd.min() > 0:
        corr = float(cov[0, 1] / (sd[0] * sd[1]))
    singular = bool(float(fit.scale) <= 0 or (sd < 1e-6 * max(float(np.sqrt(fit.scale)), 1e-12)).any()
                    or (corr is not None and abs(corr) > 0.99))
    n_groups = int(df[a.group].nunique())
    icc = None
    if len(names) == 1 and (cov[0, 0] + fit.scale) > 0:
        icc = float(cov[0, 0] / (cov[0, 0] + fit.scale))
    out = {
        "estimator": "ML" if a.ml else "REML", "n_obs": int(fit.nobs), "n_groups": n_groups,
        "converged": bool(fit.converged), "singular": singular, "loglik": float(fit.llf),
        "fixed": {k: {"est": float(fit.fe_params[k]), "se": float(fit.bse_fe[k]), "z": float(fit.tvalues[k]),
                      "p_wald_z": float(fit.pvalues[k])} for k in fit.fe_params.index},
        "random": {"names": names, "variances": [float(x) for x in np.diag(cov)], "sds": [float(x) for x in sd],
                   "corr": corr},
        "residual_variance": float(fit.scale), "icc": icc,
        "notes": ["p-values are Wald z (no Satterthwaite/Kenward-Roger df); with few groups use R lmerTest/pbkrtest"],
    }
    if a.json:
        print(json.dumps(out, indent=2))
    else:
        print(fit.summary())
        print("converged:", out["converged"], "singular:", singular)
    ok = out["converged"] and (not singular or a.allow_singular)
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
