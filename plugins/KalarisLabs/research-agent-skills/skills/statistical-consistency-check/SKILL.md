---
name: statistical-consistency-check
description: Audits a manuscript's reported statistics for internal consistency - recomputes p-values from t, F, chi-square, z and r results with statcheck-style rounding rules, applies GRIM and GRIMMER tests to means and SDs of integer data, and traces every reported number to an analysis output file. Use when the user says check my statistics, statcheck, recompute p-values, GRIM test, GRIMMER, are these numbers consistent, trace numbers to outputs, or reviews a paper for numerical errors. Not for fixing or running the analysis (use statistical-analysis), not for pooling effect sizes (use meta-analysis), not for judging misconduct (report inconsistencies only).
license: MIT
compatibility: Python >= 3.10 standard library only (scripts/stats_check.py, grim_check.py, trace_numbers.py, _dist.py). Optional R statcheck/scrutiny as cross-checks. No network or credentials.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: statcheck, GRIM, GRIMMER, p-values, reproducibility, manuscript audit, numeric consistency
---

# Statistical consistency check

Find reported numbers that cannot be right, and numbers that cannot be traced to an output. Recompute with scripts, never by mental arithmetic.

## When to use / when not

- Use before submission to audit your own manuscript, or when reviewing a paper's reported statistics.
- Use to prove each number in a draft appears in a results file.
- Not for running or repairing the analysis: use `statistical-analysis`.
- Not for combining studies: use `meta-analysis`.
- Not for accusing authors: report "inconsistent", "decision error" or "untraced" only; never "fraud".

## Intake

| Input | Why | If missing |
|---|---|---|
| Manuscript text (.txt, .md, .tex; or text extracted from PDF) | source of reported numbers | stop; ask |
| Analysis output files (CSV/JSON/log) | needed for tracing | run steps 1-2 only; say tracing was not done |
| Whether tests were one-tailed | changes recomputed p | ask; default two-tailed and say so |
| Data type of each reported mean (integer / continuous), n, items per scale | GRIM validity | ask; skip GRIM for continuous data |

## Rules

- MUST run the scripts; NEVER recompute p-values or means by hand.
- MUST describe findings as inconsistencies and give the recomputed value with the rounding range used.
- NEVER run GRIM/GRIMMER on continuous data (reaction times, BMI) or on means of non-integer-scored variables (`grim.applicability`).
- NEVER treat a GRIMMER pass as proof: it applies necessary conditions only.
- NEVER treat a match in `trace_numbers.py` as proof the number is the right quantity; check the `how` flags (sign, percent).
- Do not state the behaviour of statcheck, GRIM or GRIMMER from memory; read `references/facts.yaml` and the cited source. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.

## Verify first

| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| statcheck recompute and rounding behaviour | statcheck README | read "statcheck searches..." | `statcheck.behaviour`, `statcheck.apa_format` |
| GRIM definition and applicability | scrutiny GRIM vignette | read first section | `grim.definition`, `grim.applicability` |
| GRIMMER SD convention (sample SD, n-1) | scrutiny GRIMMER vignette | read "Single cases" | `grimmer.reference_case` |
| R package versions (cross-check only) | CRAN | `Rscript -e 'packageVersion("statcheck")'` | `statcheck.cran_version`, `scrutiny.cran_version` |

## Procedure

Do not stop until step 5 is done.

1. **Recompute p-values.** `python scripts/stats_check.py manuscript.md --json` (add `--one-tailed` only if the paper states it).
   Expect `n_checked`, `n_inconsistent`, `n_decision_errors`, and per result the recomputed p and the p range from the statistic's rounding.
   Exit 3 = no APA-format tests found: say that nothing was checkable, do not say "all consistent".
2. **GRIM and GRIMMER** for each mean (and SD) of integer data: `python scripts/grim_check.py --mean 5.27 --n 43 [--sd 1.20] [--items 3] [--min 1 --max 7] --json`.
   Pass the mean exactly as printed ("5.30" counts two decimals). Use the group n, not the total n. Exit 1 means inconsistent.
3. **Trace numbers.** `python scripts/trace_numbers.py manuscript.md --outputs results/*.csv results/*.json --json`.
   Each untraced number needs an action: find its source, correct it, or list it as "unverified".
4. **Triage each finding** with this table:
   | Finding | Likely cause to check first | Report as |
   |---|---|---|
   | p off by rounding of stat | stat rounded before recomputation | consistent (script already allows this) |
   | inconsistent p, same decision | typo or one-tailed test | inconsistency; ask author about tails |
   | decision error (significance flips) | wrong test statistic or df | decision error; highest priority |
   | GRIM fail | wrong n (missing data), non-integer data, items | inconsistency; ask for n per cell |
   | untraced number | hand-copied from an old run | untraced; request output file |
5. **Report** with the output contract. Include the Not-checked list (tables, figures, non-APA formats, corrected df).

## Verification gate

All three scripts ran on the final manuscript version, every flagged finding appears in the report with its script output, and `uv run python -m pytest -q tests/test_statistical_consistency_check.py` passes (it reproduces scrutiny's published GRIM and GRIMMER cases). Max 2 fix-and-rerun loops, then report what still fails.

## Output contract

```markdown
## Summary
- p-values checked: <n>; inconsistent: <n>; decision errors: <n> (source: stats_check.py)
- GRIM/GRIMMER: <n tested>, <n inconsistent> (source: grim_check.py; applicable only to integer data)
- Numbers traced: <n traced> / <n total>; untraced: <n> (source: trace_numbers.py)
## Findings
| id | location | reported | recomputed / reason | type | status |
|---|---|---|---|---|---|
## Not checked
- <tables/figures, non-APA formats, corrected df, one-tailed tests if not declared, continuous-data means>
```

Every finding carries a status: verified (script output attached) | unverified | not-applicable.

## Stop and escalate

| Situation | Action |
|---|---|
| Many decision errors in one paper | Report neutrally; recommend the authors check the raw analysis; never speculate about intent. |
| `stats_check.py` finds nothing (exit 3) | Say the text had no APA-style tests; do not claim consistency. |
| Statistics reported only in tables or figures | Say not checked; ask for a text export or the output files. |
| Mean reported for continuous data | Skip GRIM; state why. |
| User wants a misconduct verdict | Decline; provide the factual findings only. |

## Worked example

Input text: `t(28) = 2.20, p = .01` and `mean = 5.27 (n = 43, 1-7 scale item)`. Output: p recomputed 0.0362 (range for rounded t: 0.0358-0.0366); reported .01 is inconsistent, same significance decision at alpha .05, so type "inconsistency". GRIM: 5.27 with n = 43 has no integer sum (226/43 = 5.26, 227/43 = 5.28), so GRIM-inconsistent (matches the scrutiny reference case).

"Cannot do" case: a mean of reaction times (ms) reported to two decimals. Correct output: "GRIM not applicable: continuous data. Status: not-applicable."

## Known traps

- GRIMMER here uses the sample SD (divides by n-1); NumPy's `np.std()` divides by n by default, so an SD computed that way will appear inconsistent (scrutiny docs, 2026-12-22).
- A mean printed as 5.3 may have been 5.30; pass it with the decimals as printed to `--mean`.
- Scale scores averaged over several items have granularity 1/(n x items); pass `--items`.
- Greenhouse-Geisser or Welch-corrected df make recomputation inexact; the script does not detect corrections.

## Related skills

| Skill | Switch when |
|---|---|
| statistical-analysis | the analysis itself must be run or fixed |
| meta-analysis | effect sizes are being pooled |
| citation-verification | references, not numbers, need verification |
| scientific-writing | the manuscript needs restructuring after corrections |
