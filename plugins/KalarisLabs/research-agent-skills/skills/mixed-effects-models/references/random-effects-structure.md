# Random-effects structure

| Design | Random terms |
|---|---|
| Repeated measures on participants | `(1 | participant)`; add `(0 + x | participant)` or `(x | participant)` for each within-participant predictor in the hypothesis |
| Items sampled too (crossed) | add `(1 | item)` and slopes for predictors that vary within item |
| Students in classes in schools (nested) | `(1 | school/class)` |
| Treatment assigned to whole clusters | random intercept for cluster; the treatment cannot have a random slope within cluster |
| Few levels (< 5) | consider fixed effect; random variance will be unreliable (`glmmfaq.singular_causes`) |

Simplification order after a singular fit (log every step): remove correlation; remove smallest-variance slope; keep intercept.
Compare fixed-effect structures with ML fits and a likelihood-ratio test, then refit the final model with REML.
