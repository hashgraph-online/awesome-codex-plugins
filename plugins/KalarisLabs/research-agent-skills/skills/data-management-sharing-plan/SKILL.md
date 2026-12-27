---
name: data-management-sharing-plan
description: Prepares a funder data management and sharing plan (NIH 2026 format page; NSF Research.gov DMSP tool; guidance for other funders) from the project's real data inventory, checks it against the recorded element list and word limits, and flags every repository claim for verification. Use when asked to write or check a DMS plan, DMP or DMSP, choose a repository for a grant, or answer "what data must I share". Not for the full proposal (use research-grants), a replication package for a published paper (replication-package) or depositing a dataset (dataset-deposit).
license: MIT
compatibility: Python 3.11+, standard library only; scripts are offline. Needs web access to re-read the funder's format page before a real submission.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: data management plan, DMS plan, DMSP, NIH, NSF, data sharing, repositories
---

# Data management and sharing plans

## When to use / when not
- Use to produce or check a DMS plan for NIH or NSF, or the data section of another funder's proposal.
- Whole proposal: `research-grants`. Replication materials for a paper: `replication-package`. Making a deposit:
  `dataset-deposit`. Privacy of human data: `deidentification-anonymization` and `irb-ethics-application` if installed.

## Intake
| Input | Why | If missing |
|---|---|---|
| Funder, mechanism, call ID | the format differs | ask |
| List of data the project will produce: type, species or subject, modality, volume | element 6 table and NSF categories | ask; never invent data types |
| Human participants? consent status | privacy elements and limits | ask; if unknown, element 5 stays `[INPUT NEEDED]` |
| Repositories the user's field or institution uses | element 6 | ask; propose only candidates you verified (below) |
| Genomic data? | GDS elements | ask |

## Rules
- Do not state format elements, word limits, deadlines or policy from memory. Re-read the funder's format page and
  record the date. The `assets/spec.json` values are a dated snapshot, not the authority.
- NIH plans are the author's own statement; in assist mode (NIH) interview the PI, fill the form from their answers and
  check; do not invent the project's data types, repositories or access limits.
- Never claim a repository accepts a data type, has a certain licence or minimum retention without opening its page.
  Write `[UNVERIFIED: repository policy not read]` otherwise.
- Do not promise sharing the PI has not agreed to. Limits (privacy, IP, legal) are the PI's decision; list them in
  element 4 only when the PI confirms the factor.

## Verify first
| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| NIH format elements and word limits | NIH writing-a-DMS-plan page | fetch, compare with `assets/spec.json` | `nih.dms.elements_1_to_6`, `nih.dms.format_required` |
| NSF tool and rule | NSF PAPPG Supplement 2 | fetch | `nsf.dmsp.tool` |
| Transition for existing awards | NOT-OD-26-100 | fetch | `nih.dms.transition_existing_awards` |
| Repository suitability | repository's own policy page, NIH "Selecting a Data Repository" page | fetch and quote | none |

## Procedure
1. Identify funder and call. Open the format page; compare the live text with `assets/spec.json` (verified date shown).
   If they differ, update `spec.json` with the new quote and date first.
2. Build the data inventory table from the intake (type, modality, volume, human subjects Y/N, planned repository).
3. Choose repository candidates only from the funder's repository guidance and the field's established repositories;
   open each repository's policy page and record: accepts the data type, access model, persistent identifier, retention.
4. Fill the plan JSON (`assets/nih_plan.example.json` or `assets/nsf_plan.example.json`). Use "none known" for an
   unknown repository in NIH element 6, never a guess.
5. Run `python scripts/dms_check.py plan.json --funder nih` (or `nsf`). Exit 1 prints each failing element.
6. Human review: the PI confirms sharing commitments, limits and responsible personnel. The PI enters the final text in
   the funder's form (NIH format page; NSF Research.gov tool).
Done when `dms_check.py` exits 0 and the PI has confirmed each commitment.

## Verification gate
`python scripts/dms_check.py plan.json --funder <nih|nsf>` must exit 0; at most two fix-and-rerun loops, then report
failures. The NSF field list in `spec.json` is `UNVERIFIED` until compared with the live Research.gov tool.

## Output contract
```
funder / call: ...
spec_verified: <date>   live_page_compared: yes|no
elements: <id | answer | source: PI statement or repository page | status verified/unverified/missing>
data_table: <type | repository | repository policy read: yes/no>
limits: <ethical/legal/technical factor | confirmed by PI: yes/no>
not_checked: <GDS elements, institutional policies, journal requirements, repository retention, eligibility of repositories>
```

## Stop and escalate
| Situation | Action |
|---|---|
| Human participant data with unclear consent for sharing | stop; refer to the IRB/consent documents, do not write element 5 |
| Export-controlled or proprietary data | stop; refer to the sponsored programs office |
| PI has not decided on a repository | write "none known", list candidates marked unverified |
| Funder format page differs from `spec.json` | update the spec first; do not draft on stale elements |
| Request to promise sharing before publication that the PI has not approved | decline; ask the PI |

## Worked example
Input: NIH R01 on mouse RNA-seq and behaviour video; no human subjects. Output: element 1-3 Yes, 5 Not Applicable,
table with "Mouse RNA-seq data | GEO" and "Mouse behavioural video | none known"; `dms_check.py` exit 0; GEO accepts
RNA-seq: `[UNVERIFIED: repository page not read]` until opened.
Case: "Which repository will NSF accept for my survey data?" Correct output: "NSF does not name one in the supplement I
read; the program solicitation may. [UNVERIFIED]. Candidates need their policy pages read."

## Known traps
- NIH element numbering: elements 1-3 are yes/no; the 300-word box appears only if sharing is limited (read 2026-12-22).
- The old six-element narrative format is gone; do not produce it (format page 2026-12-22).
- NSF: a plan created before 2026-04-27 as a PDF is no longer the format.
- GDS-specific elements apply when the data fall under the genomic policy; spec.json does not encode them.

## Related skills
| Skill | Switch when |
|---|---|
| `research-grants` | rest of the proposal |
| `dataset-deposit` | depositing data to a repository |
| `replication-package` | code and data for a paper |
