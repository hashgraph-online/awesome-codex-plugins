# Case report (CARE)

A clinical report of one patient or a small series. The prose belongs here; the
structure check, de-identification and consent workflow belong to `clinical-reports`.
Run both: draft here, then check the JSON record there.

## Reporting guideline

CARE: a 13-item checklist (`facts.yaml`: `care.items`). Fetch the checklist from
https://www.care-statement.org/checklist and fill the location column with real
line or page numbers.

```bash
python3 scripts/select_reporting_guidelines.py select --study-design case_report
```

## Required structure (CARE item order)

| # | Item | Contract |
|---|---|---|
| 1 | Title | Diagnosis or intervention of focus, then "case report". |
| 2 | Keywords | 2-5 keywords including "case report". |
| 3 | Abstract | What is unique; main findings; diagnoses, interventions, outcomes; take-away. |
| 4 | Introduction | Why the case is unique, with references. |
| 5 | Patient information | De-identified details, concerns, history, past interventions. |
| 6 | Clinical findings | Relevant examination and clinical findings. |
| 7 | Timeline | Table or figure of dated events. |
| 8 | Diagnostic assessment | Methods, challenges, differential diagnosis, prognosis. |
| 9 | Therapeutic intervention | Type, administration (dose, duration), changes with rationale. |
| 10 | Follow-up and outcomes | Clinician- and patient-assessed outcomes, tests, adherence, adverse events. |
| 11 | Discussion | Strengths and limitations, literature, rationale for conclusions, take-away. |
| 12 | Patient perspective | The patient's own view, when appropriate. |
| 13 | Informed consent | Statement that consent was obtained; document available on request. |

## Research before writing

1. STOP unless the user confirms written informed consent for publication (or the
   ethics-committee alternative the journal accepts). Record who holds the form. Do not
   draft identifying details before this.
2. Get the timeline from the clinical record extract the user provides; every date,
   dose and lab value comes from it. Never fill gaps with "typical" values.
3. De-identify: remove names, exact dates where the journal requires, rare
   occupations, locations and images that identify. This needs a human check;
   `clinical-reports` documents the procedure.
4. Search and verify the literature that makes the case unique (`E` IDs). "First
   reported case" needs a logged search with date and strings.

## Section contracts

```yaml
section: timeline
purpose: "Reader can reconstruct the episode of care in order"
required_moves: [dated_events, investigations, interventions, outcomes]
required_inputs: [clinical_record_extract]
forbidden: [dates or values not in the record, identifying details]
checks: [check_consistency]
---
section: discussion
required_moves: [strengths_and_limitations, literature_with_E_ids, rationale_for_conclusions, take_away]
forbidden: ["first ever case" without a logged search, causal claims beyond one patient]
checks: [audit_claims]
```

## Checks

```bash
python3 scripts/check_consistency.py consistency_manifest.json
python3 scripts/lint_manuscript.py manuscript.md --manifest manuscript_manifest.json   # sensitive-content warnings
```

Then run the `clinical-reports` CARE structure check on its JSON template.
