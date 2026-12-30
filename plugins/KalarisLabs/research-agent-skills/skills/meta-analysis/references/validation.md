# Validation of the Python fallback against metafor

`tests/test_meta_analysis.py` reproduces published metafor output to the printed precision (4 decimals).
Reference pages were read on 2026-12-18.

| Dataset and call | Quantity | metafor | Source |
|---|---|---|---|
| dat.bcg, `escalc("RR")`, `rma(yi, vi)` | tau2 (SE) | 0.3132 (0.1664) | https://wviechtb.github.io/metafor/reference/rma.uni.html |
| | I2, H2 | 92.22%, 12.86 | same |
| | Q(12) | 152.2330 | same |
| | estimate, se, z, CI | -0.7145, 0.1798, -3.9744, [-1.0669, -0.3622] | same |
| | `predict(res, transf=exp)` | 0.4894 [0.3441, 0.6962], PI [0.1546, 1.5490] | https://wviechtb.github.io/metadat/reference/dat.bcg.html |
| dat.bcg, `mods = ~ ablat + year` | tau2, I2, R2 | 0.1108, 71.98%, 64.63% | rma.uni page |
| | QE(10), QM(2) | 28.3251, 12.2043 | same |
| | ablat estimate, p | -0.0280, 0.0062 | same |
| dat.egger2001 (without ISIS-4), `escalc("OR")` | `regtest(res, model="lm")` | t = -3.1783, df = 13, p = 0.0073; limit -0.1512 [-0.5130, 0.2106] | https://wviechtb.github.io/metafor/reference/regtest.html |
| | `regtest(res)` | z = -2.8062, p = 0.0050; limit -0.1639 | same |

Not validated in Python (use R): three-level models, selection models, RoBMA, Q-profile CIs for tau2,
location-scale models, Mantel-Haenszel and Peto pooling.
