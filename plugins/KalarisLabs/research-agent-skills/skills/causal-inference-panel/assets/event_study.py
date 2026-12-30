"""Event-study template. NOT run in CI; check pyfixest/diff-diff docs (references/facts.yaml) for current signatures first.

Goal: write es.csv with columns event_time,coef,se (reference period: se 0) for scripts/pretrend_check.py.

Usage:
    python event_study.py data.csv [--out es.csv]

Exit codes: 0 es.csv written, 1 template not filled in yet, 2 usage error (missing input or package).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("data", help="panel data CSV")
    ap.add_argument("--out", default="es.csv", help="where to write event_time,coef,se (default es.csv)")
    args = ap.parse_args(argv)
    if not Path(args.data).is_file():
        print(f"error: input not found: {args.data}", file=sys.stderr)
        return 2
    try:
        import pandas as pd
        import pyfixest as pf  # noqa: F401
    except ImportError:
        print("error: pyfixest/pandas not installed: uv pip install pyfixest (needs Python >= 3.11)", file=sys.stderr)
        return 2
    data = pd.read_csv(args.data)  # noqa: F841
    # Adapt: call pf.event_study(...) or diff_diff.CallawaySantAnna(...) with your unit/time/cohort columns,
    # then collect event_time, coef, se into a DataFrame `es` and save: es.to_csv(args.out, index=False)
    print("edit this template: fill in the estimator call from the package documentation", file=sys.stderr)
    return 1


if __name__ == "__main__":
    sys.exit(main())
