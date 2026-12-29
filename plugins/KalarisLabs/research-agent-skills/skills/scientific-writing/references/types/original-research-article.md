# Original research article

Full report of new empirical work: one study or a coherent set of studies, written
as IMRaD or the venue's variant (for example, a summary paragraph plus Methods, or
a Results-first layout with methods at the end). Use `short-communication-letter.md`
when the venue caps the paper at one claim and a few displays.

## Required structure

| Section | Contract (what it must do) |
|---|---|
| Title | Name the system, design and main variable. No result claim the data do not support. |
| Abstract | Structured or unstructured per venue. Every number appears in Results with the same value. |
| Introduction | Gap -> question/hypothesis -> what this study does. Ends with the objective, not the result. |
| Methods | As performed: design, setting, participants/samples, materials, measurements, analysis, deviations. |
| Results | In the declared order and analysis population. Estimates with uncertainty. No interpretation words such as "suggests". |
| Discussion | Principal finding, comparison with verified prior work, limitations, generalisability, implications. |
| Declarations | Ethics, registration, funding, conflicts, data/code availability, CRediT, AI use. |

## Reporting guideline

Pick by design, not by topic. Run:

```bash
python3 scripts/select_reporting_guidelines.py select --study-design <design> [--ai] [--llm] [--protocol]
```

Designs in the bundled registry: `randomized_trial`, `pilot_randomized_trial`, `cohort`,
`case_control`, `cross_sectional`, `observational`, `diagnostic_accuracy`,
`prediction_model`, `diagnostic_prediction_model`, `prognostic_prediction_model`,
`animal_in_vivo`, `qualitative`, `quality_improvement`, `health_economic_evaluation`,
`systematic_review`, `meta_analysis`, `case_report`, `scoping_review`.
If the design is not listed (for example, a lab experiment in physics or a
software benchmark), search the EQUATOR library (equator-network.org) or the
field's own standard and record "no matching guideline found on <date>" rather
than forcing a clinical checklist onto it.

## Research before writing

1. Fetch the target journal's current author instructions; record URL and access date
   in `manuscript_manifest.json`. Copy word, display and reference limits from there,
   never from memory.
2. Collect the protocol, registration ID, analysis plan and every amendment.
3. Get the analysis outputs (tables, logs, scripts with input hashes). Every number in
   the text comes from these, recorded as `N` IDs in `consistency_manifest.json`.
4. Search and verify prior work for Introduction and Discussion; each source gets an
   `E` ID and human verification (`references/evidence_workflow.md`).
5. Confirm authorship, CRediT roles and declarations with the authors.

## Section contracts

```yaml
section: results
purpose: "Reader can see each prespecified outcome with estimate and uncertainty"
required_moves: [participant_or_sample_flow, baseline_characteristics, primary_outcome, secondary_outcomes, harms_or_failures]
required_inputs: [analysis_outputs, analysis_population_definitions]
evidence_allowed: [user_data_N_ids]
forbidden: [results not in analysis outputs, p-value without estimate, "trend toward significance"]
checks: [check_consistency, every_number_has_N_id]
---
section: discussion
purpose: "Reader knows what the result means, how sure we are, and where it stops applying"
required_moves: [principal_finding, comparison_with_verified_work, limitations, generalisability, implications]
evidence_allowed: [user_data_N_ids, verified_E_ids]
forbidden: [causal language for observational designs, claims outside the studied population]
checks: [audit_claims]
```

## Checks

```bash
python3 scripts/check_consistency.py consistency_manifest.json
python3 scripts/audit_claims.py manuscript.md claims.csv source_manifest.json
python3 scripts/section_budget.py manuscript.md --limits limits.json --json   # limits copied from the journal page
python3 scripts/lint_manuscript.py manuscript.md --manifest manuscript_manifest.json
```
