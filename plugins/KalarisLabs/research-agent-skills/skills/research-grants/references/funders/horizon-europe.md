# Horizon Europe (RIA, IA, CSA)

Read before step 3 for Horizon Europe collaborative proposals. Facts: `horizon_europe.part_b.pages` (secondary source:
confirm in the Standard Application Form on the topic page). The topic text overrides everything here.

## Fetch
The topic page on the EU Funding and Tenders Portal (expected outcomes, scope, eligibility, budget, type of action),
the Standard Application Form template for that action type and year, the General Annexes, and the Online Manual.

## Structure
- Part A: administrative forms and budget, filled in the Portal by the coordinator.
- Part B (document upload): 1 Excellence, 2 Impact, 3 Quality and efficiency of the implementation (work packages,
  deliverables, milestones, risks, consortium).
- Part B limit for 2026-2027: 40 pages RIA/IA (45 for lump sum), 25 pages CSA (28 for lump sum); verify on the template.
- Evaluation: each criterion is scored 0-5 with thresholds set by the topic (typically per-criterion and overall;
  read the General Annexes and write the exact numbers into `requirements.yaml` with quotes).

## Section contracts (see `types/project-description.md` for the base)
| Section | Must show | Check |
|---|---|---|
| Excellence | objectives, methodology, openness, gender dimension where relevant | each topic "expected outcome" and "scope" bullet has a locator |
| Impact | pathways to expected outcomes, dissemination, exploitation | outcomes table lists the topic's own wording |
| Implementation | WP table, deliverable and milestone tables, risk table, consortium roles | person-months in the table equal the budget form |

## Scripts
- `criteria_matrix.py`: map topic expected outcomes to sections (put each outcome in `criteria:` with its quote).
- `budget_check.py`: only arithmetic; funding rates, indirect cost flat rate and eligible-cost rules come from the
  call and the Annotated Model Grant Agreement, supplied with `source`.

## Traps
- Template versions change between calls; a draft built on last year's headings fails the format check.
- Do not claim consortium partners have agreed or contributed unless the user provides a signed letter or confirmation
  (`[INPUT NEEDED: partner confirmation]`).
- Dual-use, ethics and security sections are separate Part A items; list them under checks, not prose.
