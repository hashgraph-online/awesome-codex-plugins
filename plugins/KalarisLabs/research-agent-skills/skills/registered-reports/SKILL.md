---
name: registered-reports
description: Prepare a Registered Report protocol or results paper with a checked study design table linking question, hypothesis, sampling plan, analysis plan, interpretation and falsifiable theory. Use when the user says "registered report", "in-principle acceptance", "IPA", "PCI RR", "design table", "study design template", or wants a journal-reviewed preregistration. Also covers the sample size, effect size and power justification for the registered report sampling plan and estimation-only studies with no hypotheses, where you must fill the design table. Runs check_design_table.py. Not for a plain OSF or AsPredicted preregistration with no journal review; use hypothesis-generation instead. Not for results already collected before submission; use scientific-writing instead.
license: MIT
compatibility: Python 3.9+ standard library. Offline. Journal rules were checked on 2026-12-18 and must be re-checked at the sources in references/facts.yaml; the PCI RR site blocks automated fetching, so open it in a browser.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-18'
  review-interval-days: '90'
  status: active
  tags: registered report, Stage 1, Stage 2, preregistration, PCI RR, design table, in-principle acceptance, power analysis
---

# Registered reports

A registered report is peer-reviewed before data exist (Stage 1) and accepted in principle
whatever the results are; Stage 2 reports the outcome against the approved plan. The
agent's job is to make the plan precise and checkable, never to invent numbers.

## When to use / when not

- Use for a Stage 1 protocol manuscript, a Stage 2 manuscript, or a design table.
- Use `hypothesis-generation` for a plain preregistration scaffold without journal review.
- Use `experimental-design` for choosing the design itself; use `scientific-writing` for a paper written after data collection.
- Use `rebuttal-and-response-to-reviewers` for the Stage 1 reviewer round.
- Use `reproducibility-statement` for availability statements.

## Intake

| Input | Why | If missing |
|---|---|---|
| Target journal or PCI RR | Templates and criteria differ | Ask; default to the PCI RR criteria in `facts.yaml` only if the user agrees |
| Stage (1 or 2) | Different sections and checks | Ask |
| Research questions and the direction of each predicted effect | Hypotheses need a direction or bound | Ask. Do not infer one |
| Smallest effect of interest and its justification | Sensitivity of the test | `[INPUT NEEDED: SESOI and source]` |
| Pilot data or published effect sizes | Power or precision basis | Ask; none is a valid answer, then say so in the table |
| Analysis script or tool (R, Python, JASP) | Power and tests are computed by script | Ask; do not quote a sample size from memory |
| Stage 2 only: approved Stage 1 table and manuscript | Deviation check | Stop; Stage 2 cannot start without them |

## Rules

- MUST give each hypothesis a direction or an equivalence bound. A hypothesis that "X affects Y" fails the check.
- MUST give every sample size with its method (power, Bayes factor design, precision, SESOI) and the script that produced it. Do not invent a number or compute it mentally.
- MUST state, for each row, what each outcome means: support, non-support and inconclusive.
- MUST NOT change any Stage 1 row text in Stage 2. Report deviations separately and label unregistered analyses "Exploratory".
- Do not state journal requirements, editorial criteria or policies from memory; read `references/facts.yaml` and open its source. If a lookup fails, write `[UNVERIFIED: reason]` and keep going; never fill the gap.
- NEVER describe data as collected before IPA unless the journal allows it and the user says so; if existing data are involved, ask the journal's policy and write `[UNVERIFIED]`.

## Verify first

| Fact | Where to check | How | facts.yaml key |
|---|---|---|---|
| Is the design table mandatory? | PCI RR Guide for Authors | Open in a browser | `pci_rr.design_table_mandatory` |
| Table columns | same | Open; download template | `pci_rr.design_table_columns`, `pci_rr.template_download` |
| Stage 1 and 2 review criteria | same | Open | `pci_rr.stage1_criteria`, `pci_rr.stage2_criteria` |
| What to do when the plan must change after IPA | same | Open | `pci_rr.protocol_change_after_ipa` |
| Other journals (RSOS, Nature, ...) | the journal's RR page | Open | `rsos.stage1_cover_letter`, `nature.rr_stage1_template` |

## Procedure

1. **Pick journal and stage.** Run `grep -n expires references/facts.yaml`; open each source whose date has passed. Done when you can list the journal's Stage 1 criteria with a source for each.
2. **Write `design_table.csv`** with columns id, question, hypothesis, sampling_plan, analysis_plan, rationale, interpretation, theory (see `assets/design_table_example.csv`). One row per hypothesis-test pair.
3. **Compute sample sizes** with the user's script; save the output file; cite its name in `sampling_plan`.
4. **Check the table.** Run `python scripts/check_design_table.py design_table.csv --json`. Add `--estimation` if the study has no hypotheses, `--non-inferential` for qualitative work. Fix errors; do not stop until exit 0. At most 2 loops, then report.
5. **Draft the Stage 1 manuscript** from `references/stage-sections.md`: Introduction, Methods, Analysis plan, Outcome-neutral conditions, Pilot data, Timeline. Cite each row id (H1...) where it is used.
6. **Check ids appear.** `python scripts/check_design_table.py design_table.csv --manuscript stage1.md --json` exits 0.
7. **Stage 2 only.** Copy the approved table; add a `results` column. Run `python scripts/check_design_table.py stage2.csv --stage 2 --stage1 approved.csv --manuscript stage2.md --json`. Exit 1 with `changed-after-ipa` means you edited a frozen cell: restore it and describe the change under Deviations.
8. **Report** using the Output contract. The agent never submits or contacts the journal.

## Verification gate

`check_design_table.py` exits 0 for the right stage and flags; every sample size has a saved script output; every journal rule cited has a `facts.yaml` key checked within its `expires` date. Max 2 fix-and-rerun loops.

## Output contract

```
Journal/stage: <name>, Stage <n> (rules checked <date>)
Files: design_table.csv, stage<n>.md, power outputs
Gate: check_design_table.py -> exit <n>, errors <n>, warnings <n>
Rows: | id | hypothesis | N | method | status verified/unverified/missing |
Deviations (Stage 2): <list or none>
Not checked: scientific soundness of hypotheses and effect sizes, ethics approval, funding in place, journal editor's fit decision
```

## Stop and escalate

| Situation | Action |
|---|---|
| Data already collected or analysed | Ask the journal's rules on existing data; do not call it a registered report without the user's confirmation |
| User cannot justify the smallest effect of interest | Write `[INPUT NEEDED]`; do not choose one to make the power look good |
| Protocol must change after IPA | Tell the user to contact the recommender or editor before data collection ends (`pci_rr.protocol_change_after_ipa`) |
| Stage 2 needs a different analysis from Stage 1 | Keep the registered analysis as primary; label the new one Exploratory |
| Check script exits 2 | Fix the input file format; do not guess columns |

## Worked example

Input row: hypothesis "Retrieval practice affects recall". `check_design_table.py` -> `no-direction` error. Rewrite: "Mean delayed-recall accuracy is higher after retrieval practice than after restudy"; the `interpretation` must also say what a null or equivalence result means (see the asset). Re-run: exit 0.

Case with no answer: "Tell me the sample size you need." With no SESOI and no pilot data, the correct output is `[INPUT NEEDED: SESOI and source]` and the request for the user's power script; no number is given.

## Known traps

- The PCI RR site blocks automated fetching with a proof-of-work page; use a browser (observed 2026-12-18).
- The design table is mandatory for full Stage 1 hypothesis-testing manuscripts, not for RR snapshots (2026-12-18).
- The script checks structure only; a well-formed table can still describe a poor study.
- Importance and novelty are not Stage 1 criteria at PCI RR; do not argue them in the rationale.

## Related skills

| Skill | Switch when |
|---|---|
| `hypothesis-generation` | Plain preregistration, no journal |
| `experimental-design` | Choosing design and controls |
| `rebuttal-and-response-to-reviewers` | Answering Stage 1 reviewers |
| `scientific-writing` | Writing the Stage 2 sections and ledger |
