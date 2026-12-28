# NSF

Read before step 3 when `target.funder` is NSF. Facts: `facts.yaml` keys `nsf.*`. The solicitation overrides the PAPPG.

## Documents to fetch and save under `sources/`
1. The solicitation (program page; it may add or change limits).
2. The current PAPPG and its supplements: `nsf.pappg.current` (PAPPG 24-1 plus Supplements; the Guidance on Financial
   Assistance is expected to replace it in early 2027, so re-read https://www.nsf.gov/policies/pappg before use).
3. https://www.nsf.gov/updates-on-priorities (`nsf.priorities.broadening_participation`).

## Core contract (standard research proposal)
| Section | Limit | Notes |
|---|---|---|
| Project Summary | 1 page (`nsf.project_summary`) | three labelled parts: Overview, Intellectual Merit, Broader Impacts, each as its own heading; set `headings:` in requirements |
| Project Description | 15 pages including Results from Prior NSF Support, which is limited to 5 pages (`nsf.project_description.pages`) | must contain a section headed "Broader Impacts" |
| Data Management and Sharing Plan | Research.gov webform since 2026-04-27 (`nsf.dmsp.webform`) | no PDF; draft the answers as text per data category, the PI enters them |
| Biosketch, Current and Pending | Common Forms through SciENcv | see `types/biosketch-common-forms.md` |

Merit review criteria are Intellectual Merit and Broader Impacts (set in the solicitation; copy the quote). Do not
describe quotas for participation groups in Broader Impacts; read the priorities page and write category-neutral
activities tied to the statutory categories listed there.

## AI policy (`nsf.ai.proposers`)
Proposers are encouraged, not required, to state in the Project Description whether and how generative AI was used.
Reviewers may not upload proposal content to non-approved tools. For NSF, draft mode may be `draft-allowed`; still
mark every claim with the evidence ledger, and ask the PI whether to include the disclosure.

## Program-specific
- CAREER: integrated research and education plan; verify the current CAREER solicitation number and eligibility
  (untenured status, rank) from the solicitation; see `types/career.md`.
- GRFP: `nsf.grfp.solicitation`; see `types/grfp-statements.md`.
- Collaborative proposals: lead and non-lead rules are in the PAPPG chapter on collaborative proposals; read it.
- SBIR/STTR (America's Seed Fund): start with the Project Pitch; verify current status in `nih.sbir.reauthorization`
  (authority) and the NSF program page (process).
- Postdoctoral Mentoring Plan is required when postdocs are funded; fetch the exact page limit (page limit: read the PAPPG, `[UNVERIFIED]` until you do).

## Traps
- A Broader Impacts paragraph inside the summary does not replace the headed section in the Project Description.
- The 15-page limit includes Results from Prior Support; count it.
