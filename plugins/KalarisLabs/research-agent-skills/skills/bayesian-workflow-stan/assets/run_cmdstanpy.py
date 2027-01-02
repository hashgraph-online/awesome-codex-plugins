"""Template: sample a Stan model with CmdStanPy, then run the diagnostics gate. Not run in CI (no CmdStan).

Usage: python run_cmdstanpy.py model.stan data.json [--adapt-delta 0.95] [--gate PATH]

Run it in place, or copy it next to your model: it looks for diagnostics_gate.py in the skill's scripts/
folder, then next to this file. If you copied it elsewhere, pass --gate <skill>/scripts/diagnostics_gate.py.
Check CmdStanPy method names in references/facts.yaml (cmdstanpy.api_methods) before editing.
"""

import argparse
import subprocess
import sys
from pathlib import Path

GATE = "diagnostics_gate.py"


def find_gate(explicit: str | None) -> Path | None:
    """Return the diagnostics gate: --gate if given, else the skill's scripts/ folder, else next to this file."""
    here = Path(__file__).resolve().parent
    candidates = [Path(explicit)] if explicit else [here.parent / "scripts" / GATE, here / GATE]
    return next((p for p in candidates if p.is_file()), None)


def fit_csv_files(fit) -> list[str]:
    """The CSV files of this fit: CmdStanMCMC.csv_files (CmdStanPy 2.x), or fit.runset.csv_files (1.x)."""
    files = getattr(fit, "csv_files", None)
    if files is None:
        files = fit.runset.csv_files
    return [str(f) for f in files]


def main() -> int:
    """Sample with 4 chains and a fixed seed into out/, then return the gate's exit code."""
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("stan_file")
    ap.add_argument("data", help="data file (JSON)")
    ap.add_argument("--adapt-delta", type=float, help="target acceptance rate, e.g. 0.95 after divergences")
    ap.add_argument("--gate", help="path to diagnostics_gate.py, when this file was copied out of the skill")
    args = ap.parse_args()
    gate = find_gate(args.gate)
    if gate is None:  # checked before sampling, so a copied template does not fail after the run
        print(f"error: {GATE} not found; pass --gate <skill>/scripts/{GATE}", file=sys.stderr)
        return 2

    from cmdstanpy import CmdStanModel  # imported here so --help and the check above work without CmdStan

    model = CmdStanModel(stan_file=args.stan_file)
    options = {} if args.adapt_delta is None else {"adapt_delta": args.adapt_delta}
    fit = model.sample(data=args.data, chains=4, seed=1, output_dir="out", **options)
    print(fit.diagnose())
    csvs = fit_csv_files(fit)  # only this fit's chains: out/ keeps the CSVs of earlier runs (e.g. before a retry)
    return subprocess.run([sys.executable, str(gate), *csvs, "--ignore", "^y_rep|^log_lik"]).returncode


if __name__ == "__main__":
    sys.exit(main())
