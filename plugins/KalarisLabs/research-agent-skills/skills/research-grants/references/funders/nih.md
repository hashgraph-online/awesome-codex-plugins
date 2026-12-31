# NIH

Read this before step 3 of the procedure when `target.funder` is NIH (or an HHS agency such as NIAID, NCI).
Limits below are in `facts.yaml` (keys `nih.*`). The NOFO you fetch overrides everything here.

## Assist mode is mandatory
`facts.yaml: nih.ai.substantially_developed` (NOT-OD-25-132). NIH will not treat applications, or sections,
substantially developed by AI as original ideas of the applicant. So for NIH:
- You MAY: interview the PI, build the outline, critique the PI's own text, edit for clarity and length, check limits,
  map review factors, check citations, compute numbers.
- You MUST NOT: write a whole section (Specific Aims, Research Strategy, Significance, Approach) from nothing.
  If asked, produce an outline with `[INPUT NEEDED: ...]` slots and questions, and say why.
- Tell the PI that the cap is 6 applications per PI per calendar year (`nih.application_cap_per_pi`); ask how many
  they have already submitted this year. Never assume the count.

## Mechanism picker (verify against the NOFO)
| Mechanism | Research Strategy | Notes |
|---|---|---|
| R01 and most research project grants | 12 pages (`nih.page_limits.research_strategy_r01`) | follow the NOFO when it differs |
| R03, R21 | 6 pages | same |
| RP1 (new activity code) | exploratory 6 / standard 12 / extended 12 (`nih.rp1.options`) | options and budgets are in Section IV of each RP1 NOFO; details still changing |
| K awards | Candidate Info + Research Strategy 12 pages combined (`nih.page_limits.k_awards`) | mentors, training plan, letters |
| F30/F31/F32 | Research Training Project Strategy 6 pages (`nih.page_limits.fellowships`) | see `types/career.md` |
| SBIR/STTR | per NOFO | `nih.sbir.reauthorization`: HHS cap of nine new/resubmission Phase I-type applications per small business per fiscal year |

## Review (3 factors, `nih.review.simplified_framework`)
Factor 1 Importance of the Research (Significance + Innovation), scored 1-9. Factor 2 Rigor and Feasibility (Approach),
scored 1-9. Factor 3 Expertise and Resources (Investigator + Environment), rated appropriate / gaps. Fellowships use
three different criteria (`nih.review.fellowship_criteria`). Put these ids in `requirements.yaml: criteria` as
`NIH.F1`, `NIH.F2`, `NIH.F3`. Fellowship ids: `NIH.FELL.PREP`, `NIH.FELL.PLAN`, `NIH.FELL.COMMIT`.
The NOFO's Section V may add criteria (for example for clinical trials or training): copy them in with quotes.

## Required pieces to inventory in `requirements.yaml`
Project Summary (30 lines), Project Narrative (3 sentences), Specific Aims (1 page), Research Strategy, Bibliography,
Human Subjects / Clinical Trial forms, Vertebrate Animals, Authentication of Key Biological and/or Chemical Resources,
Resource Sharing Plan, Data Management and Sharing Plan (new format since 2026-05-25, `nih.dms.plan_elements_2026`),
Common Forms biosketch and Other Support through SciENcv (`nih.common_forms.enforcement`), budget. Page limits come from
the page-limits table (`nih.page_limits.*`); limits not in `facts.yaml` get `status: unverified` until you read the table.

## Resubmission (A1)
1-page Introduction (`nih.page_limits.summary_narrative_intro`). Parse the Summary Statement into atomic critiques with
ids, answer each in the Introduction, then run `scripts/coverage_check.py`. See `types/resubmission-introduction.md`.

## Budget
Modular budgets, salary cap and fringe/F&A rates change; never state them from memory. Ask the PI for the sponsored
programs office rates and give them to `budget_check.py` with a `source`.

## Traps
- Funding opportunity instructions supersede the application guide; a NIH Guide notice supersedes both (quote in `nih.page_limits.research_strategy_r01`).
- The old five scored criteria are gone for research project grants; do not write "Investigator" and "Environment" scores.
- Unfilled legacy: older biosketch formats are rejected since 2026-05-08.
