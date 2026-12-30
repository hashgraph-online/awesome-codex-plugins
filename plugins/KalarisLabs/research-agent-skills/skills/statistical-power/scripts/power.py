"""Unified closed-form power / sample-size interface over statsmodels and scipy.

One function each for the three things people actually want:
  - sample_size(...)  : solve for n given effect size, alpha, power
  - power(...)        : solve for achieved power given n and effect size
  - mde(...)          : solve for the minimum detectable effect given n and power
  - power_curve(...)  : plot power vs. n (or vs. effect size) for planning figures

Every call routes to the right statsmodels solver based on `test=`, so callers
don't need to remember which Power class belongs to which test. All four solver
quantities (effect_size, nobs, alpha, power) obey the identity "fix three, solve
the fourth"; these helpers just expose that cleanly.

Supported tests:
  t_ind          two independent means (Cohen's d)
  t_paired/t_one paired or one-sample mean (Cohen's d)
  anova          one-way ANOVA, k groups (Cohen's f)
  two_proportions  two independent proportions (give prop1, prop2; uses Cohen's h)
  one_proportion   one proportion vs. a reference (give prop1, prop0)
  correlation    Pearson r (give effect_size=r)
  chi2           goodness-of-fit / contingency (Cohen's w; give dof)
  linear_regression  added predictors via Cohen's f^2 (give f2 as effect_size, df_num)

Command line (t_ind, anova and correlation, two-sided):
  python power.py sample-size --test t_ind --effect-size 0.5 --power 0.80
  python power.py power --test anova --k-groups 4 --effect-size 0.25 --n 180
  python power.py mde --test correlation --n 85

Requires: statsmodels>=0.14.6, scipy>=1.11, numpy, matplotlib.
"""

from __future__ import annotations
# research-agent-skills: utf-8 console output
import sys as _ras_sys
for _ras_stream in (_ras_sys.stdout, _ras_sys.stderr):
    if hasattr(_ras_stream, "reconfigure"):
        _ras_stream.reconfigure(encoding="utf-8", errors="replace")

import argparse
import math
import sys
import warnings
from dataclasses import dataclass


# --------------------------------------------------------------------------- #
# internal: build the statsmodels solver and the kwargs for the given test
# --------------------------------------------------------------------------- #
def _resolve(test, effect_size, alpha, alternative, **kw):
    """Return (solver, base_kwargs, n_key) for a test.

    n_key is the keyword the solver uses for "number of observations" so the
    sample_size/power/mde wrappers can fill in the right argument generically.
    """
    # imported here so that --help works without statsmodels
    from statsmodels.stats.power import (
        FTestAnovaPower,
        GofChisquarePower,
        NormalIndPower,
        TTestIndPower,
        TTestPower,
    )
    from statsmodels.stats.proportion import proportion_effectsize

    test = test.lower()

    if test == "t_ind":
        solver = TTestIndPower()
        es = effect_size
        base = dict(effect_size=es, alpha=alpha, alternative=alternative,
                    ratio=kw.get("ratio", 1.0))
        return solver, base, "nobs1"

    if test in ("t_paired", "t_one"):
        solver = TTestPower()
        base = dict(effect_size=effect_size, alpha=alpha, alternative=alternative)
        return solver, base, "nobs"

    if test == "anova":
        solver = FTestAnovaPower()
        k = kw.get("k_groups")
        if k is None:
            raise ValueError("anova requires k_groups=")
        base = dict(effect_size=effect_size, alpha=alpha, k_groups=k)
        return solver, base, "nobs"  # nobs = TOTAL n across all groups

    if test == "two_proportions":
        # convert proportions to Cohen's h, then use the normal approximation
        p1, p2 = kw.get("prop1"), kw.get("prop2")
        if p1 is None or p2 is None:
            raise ValueError("two_proportions requires prop1= and prop2=")
        h = proportion_effectsize(p1, p2)
        solver = NormalIndPower()
        base = dict(effect_size=h, alpha=alpha, alternative=alternative,
                    ratio=kw.get("ratio", 1.0))
        return solver, base, "nobs1"

    if test == "one_proportion":
        p1, p0 = kw.get("prop1"), kw.get("prop0")
        if p1 is None or p0 is None:
            raise ValueError("one_proportion requires prop1= and prop0=")
        h = proportion_effectsize(p1, p0)
        # one-sample: NormalIndPower with an effectively infinite second group
        solver = NormalIndPower()
        base = dict(effect_size=h, alpha=alpha, alternative=alternative, ratio=0.0)
        return solver, base, "nobs1"

    if test == "correlation":
        # Power for Pearson r via Fisher z; handled analytically below, but we
        # still route through a solver-shaped object for a uniform interface.
        return "correlation", dict(effect_size=effect_size, alpha=alpha,
                                   alternative=alternative), "nobs"

    if test == "chi2":
        solver = GofChisquarePower()
        dof = kw.get("dof")
        if dof is None:
            raise ValueError("chi2 requires dof= (n_bins-1, or (r-1)(c-1))")
        base = dict(effect_size=effect_size, alpha=alpha, n_bins=dof + 1)
        return solver, base, "nobs"

    if test == "linear_regression":
        # Handled by a dedicated noncentral-F solver (statsmodels' FTestPower is
        # unreliable when solving for sample size). See _reg_* helpers below.
        df_num = kw.get("df_num")
        if df_num is None:
            raise ValueError("linear_regression requires df_num= (number of tested predictors)")
        return "regression", dict(effect_size=effect_size, alpha=alpha,
                                  df_num=df_num,
                                  k_total=kw.get("k_total", df_num)), "nobs"

    raise ValueError(f"unknown test '{test}'")


# --------------------------------------------------------------------------- #
# correlation power (Fisher z transform) -- closed form, no statsmodels solver
# --------------------------------------------------------------------------- #
def _corr_power(r, n, alpha, alternative):
    """Handle corr power."""
    from scipy import stats
    z = math.atanh(r)
    se = 1.0 / math.sqrt(n - 3)
    if alternative == "two-sided":
        zc = stats.norm.ppf(1 - alpha / 2)
    else:
        zc = stats.norm.ppf(1 - alpha)
    return float(stats.norm.cdf(z / se - zc) + stats.norm.cdf(-z / se - zc))


def _corr_sample_size(r, alpha, power, alternative):
    """Handle corr sample size."""
    from scipy import stats
    z = abs(math.atanh(r))
    if alternative == "two-sided":
        zc = stats.norm.ppf(1 - alpha / 2)
    else:
        zc = stats.norm.ppf(1 - alpha)
    zp = stats.norm.ppf(power)
    return ((zc + zp) / z) ** 2 + 3


# --------------------------------------------------------------------------- #
# multiple-regression power via the noncentral F (Cohen's f^2)
# --------------------------------------------------------------------------- #
def _reg_power(f2, n, df_num, k_total, alpha):
    """Power of the F-test for df_num tested predictors in a model with k_total
    total predictors, total sample size n. Noncentrality lambda = f^2 * n."""
    from scipy import stats
    df_denom = n - k_total - 1
    if df_denom < 1:
        return 0.0
    ncp = f2 * n
    crit = stats.f.ppf(1 - alpha, df_num, df_denom)
    return float(1 - stats.ncf.cdf(crit, df_num, df_denom, ncp))


def _reg_sample_size(f2, df_num, k_total, alpha, power):
    """Handle reg sample size."""
    n = k_total + 2  # smallest n with df_denom >= 1
    while _reg_power(f2, n, df_num, k_total, alpha) < power:
        n += 1
        if n > 1_000_000:
            raise RuntimeError("sample size did not converge below 1e6")
    return n


def _reg_mde(n, df_num, k_total, alpha, power):
    """Smallest detectable f^2 at fixed n (bisection)."""
    lo, hi = 1e-6, 100.0
    for _ in range(200):
        mid = (lo + hi) / 2
        if _reg_power(mid, n, df_num, k_total, alpha) < power:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def _solve(solver, base):
    """Run solve_power and return a float; its fallback solver returns a one-element array."""
    import numpy as np
    return float(np.asarray(solver.solve_power(**base)).item())


# --------------------------------------------------------------------------- #
# public API
# --------------------------------------------------------------------------- #
def sample_size(test, effect_size=None, alpha=0.05, power=0.80,
                alternative="two-sided", round_up=True, **kw):
    """Solve for required sample size.

    For per-group tests (t_ind, two_proportions) returns n PER GROUP.
    For anova returns TOTAL n across all groups. For chi2/regression returns total n.
    """
    solver, base, n_key = _resolve(test, effect_size, alpha, alternative, **kw)

    if solver == "correlation":
        n = _corr_sample_size(effect_size, alpha, power, alternative)
        return math.ceil(n) if round_up else n

    if solver == "regression":
        return _reg_sample_size(base["effect_size"], base["df_num"],
                                base["k_total"], alpha, power)

    base["power"] = power
    base[n_key] = None
    n = _solve(solver, base)
    if round_up:
        n = math.ceil(n)
    return n


def power(test, effect_size=None, nobs1=None, nobs=None, alpha=0.05,
          alternative="two-sided", **kw):
    """Solve for achieved power given the sample size.

    Pass nobs1 for per-group tests (t_ind, two_proportions), nobs for total-n tests.
    """
    solver, base, n_key = _resolve(test, effect_size, alpha, alternative, **kw)

    n = nobs1 if nobs1 is not None else nobs
    if n is None:
        raise ValueError("provide nobs1= (per-group tests) or nobs= (total-n tests)")

    if solver == "correlation":
        return _corr_power(effect_size, n, alpha, alternative)

    if solver == "regression":
        return _reg_power(base["effect_size"], n, base["df_num"],
                          base["k_total"], alpha)

    base[n_key] = n
    return float(solver.solve_power(**base))


def mde(test, nobs1=None, nobs=None, alpha=0.05, power=0.80,
        alternative="two-sided", **kw):
    """Solve for the minimum detectable effect (standardized) at a fixed n.

    Returns the effect size in the test's native units (d, f, h, w, r, ...).
    """
    solver, base, n_key = _resolve(test, None, alpha, alternative, **kw)

    n = nobs1 if nobs1 is not None else nobs
    if n is None:
        raise ValueError("provide nobs1= or nobs=")

    if solver == "correlation":
        # invert the Fisher-z sample-size formula
        from scipy import stats
        zc = stats.norm.ppf(1 - alpha / 2) if alternative == "two-sided" \
            else stats.norm.ppf(1 - alpha)
        zp = stats.norm.ppf(power)
        z = (zc + zp) / math.sqrt(n - 3)
        return float(math.tanh(z))

    if solver == "regression":
        return _reg_mde(n, base["df_num"], base["k_total"], alpha, power)

    base["power"] = power
    base["effect_size"] = None
    base[n_key] = n
    return _solve(solver, base)


def power_curve(test, effect_size=None, n_range=None, alpha=0.05, power_target=0.80,
                alternative="two-sided", save=None, show=False, **kw):
    """Plot power vs. sample size. Returns (n_array, power_array).

    n_range iterates the per-group n for per-group tests, total n otherwise.
    """
    import matplotlib.pyplot as plt
    import numpy as np

    if n_range is None:
        n_range = range(5, 205, 5)
    ns = np.array(list(n_range), dtype=float)

    pwr = []
    for n in ns:
        if test in ("t_ind", "two_proportions"):
            pwr.append(power(test, effect_size=effect_size, nobs1=n, alpha=alpha,
                             alternative=alternative, **kw))
        else:
            pwr.append(power(test, effect_size=effect_size, nobs=n, alpha=alpha,
                             alternative=alternative, **kw))
    pwr = np.array(pwr)

    fig, ax = plt.subplots(figsize=(7, 4.5))
    ax.plot(ns, pwr, lw=2)
    ax.axhline(power_target, ls="--", color="crimson", lw=1,
               label=f"target power = {power_target:g}")
    ax.set_xlabel("Sample size" + (" per group" if test in ("t_ind", "two_proportions") else " (total)"))
    ax.set_ylabel("Power (1 - β)")
    ax.set_ylim(0, 1.02)
    es_label = effect_size if effect_size is not None else ""
    ax.set_title(f"Power curve: {test} (effect = {es_label}, α = {alpha:g})")
    ax.legend()
    ax.grid(alpha=0.3)
    fig.tight_layout()

    if save:
        fig.savefig(save, dpi=150)
    if show:
        plt.show()
    plt.close(fig)
    return ns, pwr


# --------------------------------------------------------------------------- #
# command line
# --------------------------------------------------------------------------- #
EFFECT_NAMES = {"t_ind": "Cohen's d", "anova": "Cohen's f", "correlation": "r"}


def _build_parser():
    """Build the parser with one subcommand per function."""
    ap = argparse.ArgumentParser(description="Closed-form sample size, power and minimum detectable effect.")
    sub = ap.add_subparsers(dest="command", required=True)
    for name, text in (
        ("sample-size", "required n for an effect size and a target power"),
        ("power", "achieved power for an effect size and n"),
        ("mde", "minimum detectable effect for n and a target power"),
    ):
        p = sub.add_parser(name, help=text, description=text)
        p.add_argument("--test", required=True, choices=list(EFFECT_NAMES))
        if name != "mde":
            p.add_argument(
                "--effect-size", type=float, required=True, help="d for t_ind, f for anova, r for correlation"
            )
        if name != "sample-size":
            p.add_argument(
                "--n", type=int, required=True, help="n per group for t_ind, total n for anova and correlation"
            )
        if name != "power":
            p.add_argument("--power", type=float, default=0.80, help="target power (default: %(default)s)")
        p.add_argument(
            "--alpha", type=float, default=0.05, help="two-sided for t_ind and correlation (default: %(default)s)"
        )
        p.add_argument("--k-groups", type=int, help="number of groups (anova only)")
    return ap


def _check_args(ap, args):
    """Exit with a usage error for values the formulas have no answer for."""
    if (args.test == "anova") != (args.k_groups is not None):
        ap.error("--k-groups is required for anova and only allowed there")
    if args.k_groups is not None and args.k_groups < 2:
        ap.error("--k-groups must be at least 2")
    if not 0 < args.alpha < 1:
        ap.error("--alpha must be between 0 and 1")
    if args.command != "power" and not args.alpha < args.power < 1:
        ap.error("--power must be between alpha and 1")
    if args.command != "mde":
        if args.test == "correlation":
            if not 0 < abs(args.effect_size) < 1:
                ap.error("--effect-size must be between -1 and 1 and not 0 for correlation")
        elif not 0 < args.effect_size < math.inf:
            ap.error("--effect-size must be positive")
    if args.command != "sample-size":
        smallest = {"t_ind": 2, "correlation": 4}.get(args.test) or args.k_groups + 1
        if args.n < smallest:
            ap.error(f"--n must be at least {smallest} here")


def main(argv=None):
    """Run one calculation and print the result."""
    ap = _build_parser()
    args = ap.parse_args(argv)
    _check_args(ap, args)

    kw = {"alpha": args.alpha}
    if args.k_groups is not None:
        kw["k_groups"] = args.k_groups
    if args.command != "sample-size":
        kw["nobs1" if args.test == "t_ind" else "nobs"] = args.n
    try:
        from statsmodels.tools.sm_exceptions import ConvergenceWarning

        with warnings.catch_warnings():
            # some statsmodels versions only warn and return their last guess
            warnings.simplefilter("error", ConvergenceWarning)
            if args.command == "sample-size":
                label = "n per group" if args.test == "t_ind" else "total n"
                result = sample_size(args.test, effect_size=args.effect_size, power=args.power, **kw)
            elif args.command == "power":
                label, result = "power", power(args.test, effect_size=args.effect_size, **kw)
            else:
                label = f"minimum detectable {EFFECT_NAMES[args.test]}"
                result = mde(args.test, power=args.power, **kw)
                # the solver can stop early, for example at the upper limit of its search range;
                # a valid answer can also miss by a little, so allow 0.001 (and "not >=" catches nan)
                if not power(args.test, effect_size=result, **kw) >= args.power - 1e-3:
                    raise ValueError("the solver did not reach the requested power")
        if not math.isfinite(result):
            raise ValueError("the solver did not converge")
    except ImportError as e:
        print(f"power.py needs statsmodels and scipy ({e}): uv pip install statsmodels scipy", file=sys.stderr)
        return 2
    except (ValueError, OverflowError, TypeError, Warning) as e:
        print(f"power.py found no solution for these values ({str(e).strip()})", file=sys.stderr)
        return 1
    print(f"{label} = {result}" if isinstance(result, int) else f"{label} = {result:#.4g}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
