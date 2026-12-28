"""Template: sample a Stan model with CmdStanPy, then run the diagnostics gate. Not run in CI (no CmdStan).

Usage: python run_cmdstanpy.py model.stan data.json
Check CmdStanPy method names in references/facts.yaml (cmdstanpy.api_methods) before editing.
"""
import subprocess
import sys
from pathlib import Path

from cmdstanpy import CmdStanModel

stan_file, data = sys.argv[1], sys.argv[2]
model = CmdStanModel(stan_file=stan_file)
fit = model.sample(data=data, chains=4, seed=1, output_dir="out")
print(fit.diagnose())
gate = Path(__file__).resolve().parents[1] / "scripts" / "diagnostics_gate.py"
csvs = sorted(str(p) for p in Path("out").glob("*.csv"))
sys.exit(subprocess.run([sys.executable, str(gate), *csvs, "--ignore", "^y_rep|^log_lik"]).returncode)
