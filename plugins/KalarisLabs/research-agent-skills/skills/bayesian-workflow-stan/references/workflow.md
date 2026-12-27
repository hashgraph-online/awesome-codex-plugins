# Workflow checklist

1. Standardise or sensibly scale predictors; put priors on that scale.
2. For group-level parameters use a non-centred form (`theta = mu + tau * z`, `z ~ normal(0, 1)`) when divergences appear.
3. Put `log_lik` and `y_rep` in generated quantities; exclude them from the gate with `--ignore`.
4. Prior predictive first, then fit, then gate, then posterior predictive, then LOO.
5. Run `bin/diagnose output_*.csv` too when CmdStan is installed (`cmdstan.diagnose_utility`) and compare with the gate.
