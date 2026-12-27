# Replication study

Repeats a published study to test whether its claim holds. Direct (close) replications
keep the original procedure; conceptual replications change the operationalisation on
purpose. Say which, and why. A replication planned before data collection is best
submitted as a registered report (`registered-reports`).

## Reporting guideline

The original study's design guideline applies (run `select_reporting_guidelines.py
select --study-design <design>`). There is no single EQUATOR guideline for replications;
report the extra items below.

## Required structure

| Section | Contract |
|---|---|
| Introduction | The original claim quoted with its source and locator; why replicate it now. |
| Original study summary | Design, sample, key estimate with uncertainty, taken from the original paper (`E` ID). |
| Replication protocol | Materials obtained (from whom, when), changes from the original with reasons, preregistration link. |
| Success criterion | Stated before data collection: for example, an equivalence bound, a "small telescopes" threshold, a Bayes factor cut-off. Copy it from the preregistration. |
| Results | Replication estimate with uncertainty, plus the prespecified comparison with the original. |
| Discussion | Whether the criterion was met, plausible reasons for differences, what this does to the original claim. |
| Contact with original authors | What was asked, what was received. Neutral wording. |

## Research before writing

1. Get the original paper and quote the exact claim tested with page/figure locator.
2. Record which original materials (stimuli, code, data) were obtained and from where.
   If they were not available, say so; do not describe reconstructed materials as original.
3. Get the preregistration and copy the success criterion verbatim. If the criterion was
   chosen after seeing the data, report the replication as exploratory.
4. Compute the comparison by script (equivalence test, Bayes factor, or the
   prespecified method) and store the output as `N` IDs.

## Section contracts

```yaml
section: success_criterion
purpose: "Reader can see the test was fixed before the data"
required_moves: [criterion_quoted_from_preregistration, preregistration_link_and_date, effect_size_of_interest_rationale]
required_inputs: [preregistration]
forbidden: [criterion chosen after results, "failed to replicate" without a stated criterion]
checks: [criterion_text_matches_preregistration]
---
section: discussion
forbidden: [claims that the original authors erred without evidence, treating one non-significant result as proof of no effect]
checks: [audit_claims]
```

## Checks

```bash
python3 scripts/check_consistency.py consistency_manifest.json
python3 scripts/audit_claims.py manuscript.md claims.csv source_manifest.json
```
