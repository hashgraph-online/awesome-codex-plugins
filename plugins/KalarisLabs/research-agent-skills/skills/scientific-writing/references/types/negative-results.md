# Negative, null or inconclusive results

A study whose main result is no detectable effect, or an effect smaller than expected.
Written with the same structure and guideline as the design's full article
(`original-research-article.md`). This file adds the parts that decide whether the
paper is informative or merely non-significant.

## Reporting guideline

Use the design guideline (`select_reporting_guidelines.py select --study-design <design>`).
Some venues have dedicated null-result article types; fetch their scope page before
choosing the venue.

## What must be added

| Item | Contract |
|---|---|
| Sensitivity or power | The smallest effect the study could detect (sensitivity analysis or prespecified power), computed by script. |
| Inference type | "No evidence of an effect" (absence of evidence) unless an equivalence test or Bayes factor supports "evidence of no meaningful effect". |
| Estimate | Point estimate with confidence or credible interval, always. |
| Quality checks | Manipulation checks, positive controls, assay sensitivity: show the study could have found an effect. |
| Comparison | How the interval relates to effect sizes reported before (verified `E` IDs). |

## Research before writing

1. Get the analysis outputs and compute: the interval, the sensitivity (minimum
   detectable effect at the achieved sample size), and, if prespecified, an equivalence
   test against stated bounds. Store as `N` IDs with the script and input hash.
2. Ask the user for the equivalence bounds or smallest effect of interest and where they
   came from. Never choose them after seeing the data without labelling the analysis
   post hoc.
3. Get the positive-control or manipulation-check results.

## Section contracts

```yaml
section: results
required_moves: [estimate_with_interval, sensitivity_or_power, equivalence_or_bayes_result_if_prespecified, quality_checks]
forbidden: ["trend toward significance", "marginally significant", "no effect" from p > 0.05 alone, dropping secondary outcomes that were positive]
checks: [check_consistency, every_number_has_N_id]
---
section: discussion
required_moves: [what_effect_sizes_are_ruled_out, reasons_effect_may_exist_undetected, implications_for_prior_claims]
forbidden: [speculative rescue explanations presented as findings]
checks: [audit_claims]
```

## Checks

```bash
python3 scripts/check_consistency.py consistency_manifest.json
python3 scripts/lint_manuscript.py manuscript.md --manifest manuscript_manifest.json
```

Search the draft for spin phrases (`trend`, `marginal`, `approached significance`,
`no difference` without an interval) and rewrite each.
