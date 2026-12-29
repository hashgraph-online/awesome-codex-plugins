# Stage 1 and Stage 2 section contracts

Journal criteria are in `facts.yaml` (`pci_rr.stage1_criteria`, `pci_rr.stage2_criteria`).
Use them as the checklist the reviewer will apply. Follow the target journal's template if
it differs.

## Stage 1 (before data collection)

| Section | Must contain | Source |
|---|---|---|
| Introduction | The question, the rationale, the hypotheses stated as in the design table | user, sources opened |
| Design table | The table from `design_table.csv` | `check_design_table.py` exit 0 |
| Methods | Participants or materials, procedure, measures, exclusion rules, stopping rule | user |
| Sampling plan | Target N, method, script, output file | power script output |
| Analysis plan | Each test or model per row, thresholds, handling of outliers and missing data | user |
| Outcome-neutral conditions | Checks that show the test can work: positive controls, floor and ceiling, manipulation checks, with pass criteria fixed in advance | user |
| Pilot data (if any) | What was collected and how it informs the plan | user |
| Timeline | Dates for data collection and analysis, ethics and funding status | user; `[INPUT NEEDED]` if absent |

## Stage 2 (after data)

Keep Stage 1 text unchanged. Add: Results by row id, in the table order; Deviations
(what changed, when, why, and whether the recommender or editor approved); Exploratory
analyses in a separate, labelled section; Discussion limited to conclusions the registered
tests justify. Outcome-neutral checks are reported first; if one fails, say so and stop
interpreting the affected hypothesis.
