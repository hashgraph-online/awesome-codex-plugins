# Simulation-based power for multilevel and cluster designs

Use when a design has clusters, repeated measures, binary/count outcomes or unequal cluster sizes.

| Design | Tool | Notes |
|---|---|---|
| Balanced cluster-randomised, Gaussian outcome | `python scripts/power_cluster_sim.py --effect 0.4 --icc 0.05 --cluster-size 20 --clusters-per-arm 15 20 25 --check-null --json` | analysis is a t-test on cluster means; effect is in total-SD units; validated against the noncentral t (`tests/test_statistical_power_cluster.py`) |
| Unequal cluster sizes, covariates, random slopes, binary/count | R `simr` (power by simulation for lme4 models; CRAN 1.0.11, 2026-12-22) or the harness in `scripts/simulate_power.py` | simulate the exact model you will fit |
| Any design declared as model + inquiry + data strategy + answer strategy | R `DeclareDesign` (CRAN 2.0.0, 2026-12-22) | |

Procedure: (1) fix the smallest effect of interest and an ICC from prior data (a range, not one value); (2) run the script over a grid of
clusters per arm; (3) always add `--check-null` and confirm the type I error is near alpha; (4) report power with its Monte Carlo interval and
the design effect `1 + (n-1)*ICC`; (5) when ICC is uncertain, report power at the pessimistic ICC.

Never report power from fewer than 1000 simulations. Never extrapolate beyond the simulated grid.
