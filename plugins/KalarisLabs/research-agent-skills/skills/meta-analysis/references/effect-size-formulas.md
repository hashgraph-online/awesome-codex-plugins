# Effect-size formulas used by `scripts/effect_sizes.py`

All estimates are on the analysis scale (log for ratios, Fisher z for correlations). Back-transform
only for display (`--transf exp` in `meta_pool.py`).

| Measure | Estimate `yi` | Variance `vi` | Source |
|---|---|---|---|
| SMD (Hedges' g) from means | `J(m) * (m1 - m2) / sp`, `sp = sqrt(((n1-1)sd1^2 + (n2-1)sd2^2)/(n1+n2-2))`, `m = n1+n2-2` | `1/n1 + 1/n2 + g^2 / (2(n1+n2))` | Hedges (1981) doi:10.3102/10769986006002107; pooled-SD form as in metafor `escalc(measure="SMD")` |
| `J(m)` exact correction | `Gamma(m/2) / (sqrt(m/2) Gamma((m-1)/2))` | | Hedges (1981); approx `1 - 3/(4m - 1)` |
| SMD from independent t | `d = t * sqrt(1/n1 + 1/n2)`, then `J` | as above | Borenstein et al. (2009) *Introduction to Meta-Analysis*, ch. 4 |
| SMD from F (df1 = 1 only) | `t = sign * sqrt(F)`; a sign column is required | as above | same; F with df1 > 1 cannot be converted to a two-group d |
| MD | `m1 - m2` | `sd1^2/n1 + sd2^2/n2` | Borenstein et al. (2009) ch. 4 |
| log OR | `log(a d / (b c))` | `1/a + 1/b + 1/c + 1/d` | standard; 0.5 added to all cells of studies with a zero cell (metafor default `add=1/2, to="only0"`) |
| log RR | `log((a/n1)/(c/n2))` | `1/a - 1/n1 + 1/c - 1/n2` | standard; same zero-cell rule |
| Fisher z | `atanh(r)` | `1/(n-3)` | Fisher (1921); metafor `ZCOR` |
| r (raw) | `r` | `(1-r^2)^2/(n-1)` | metafor `COR` large-sample variance |
| d -> log OR | `d * pi / sqrt(3)` | `v * pi^2 / 3` | Borenstein et al. (2009) ch. 7 (logistic approximation) |
| log OR -> d | `logOR * sqrt(3) / pi` | `v * 3 / pi^2` | same |
| r -> d | `2r / sqrt(1-r^2)` | `4 v / (1-r^2)^3` | same |
| d -> r | `d / sqrt(d^2 + a)`, `a = (n1+n2)^2/(n1 n2)` | `a^2 v / (d^2+a)^3` | same |

## Decisions the script will not make for you

| Situation | What to do |
|---|---|
| Paired / repeated-measures design reports t or means | Do not use the independent-groups formulas. The d for change scores needs the pre-post correlation; if it is not reported, record `[UNVERIFIED: pre-post r not reported]`, use an assumed r only as a labelled sensitivity analysis (0.5 and 0.7). |
| F with df1 > 1, or a factorial ANOVA F | Not convertible to a two-group d. Extract cell means/SDs instead or exclude with reason. |
| Medians/IQR only | Do not plug medians into SMD. Use an estimation method (e.g. R `estmeansd`) and flag the study for sensitivity analysis. |
| SE reported instead of SD | `sd = se * sqrt(n)` per group; write the conversion in the extraction sheet. |
| Cluster-randomised trial ignoring clustering | Inflate `vi` by the design effect `1 + (m-1) ICC`; note the ICC source. |
| Mixed measures in one analysis (OR and SMD) | Convert to one scale with the rows above and run a sensitivity analysis without converted studies. |
