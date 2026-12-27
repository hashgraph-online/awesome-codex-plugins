---
name: research-grants
description: Router for research proposals to any funder (NIH, NSF, ERC, Horizon Europe, MSCA, UKRI, Wellcome, DOE, DARPA, foundations, industry). Builds a sourced requirements.yaml from the fetched call, then runs gated outline, evidence, limit, criteria and budget checks before a human signs off. Use when drafting or checking an NIH R01 Specific Aims page, Research Strategy, Project Description, Broader Impacts, a budget justification, a LOI or white paper, an NIH biosketch, or a resubmission Introduction answering a summary statement. Not for fellowships or career awards as a whole (use fellowship-applications), thesis proposals (thesis-proposal), compute or telescope time (resource-allocation-proposals), data management plans (data-management-sharing-plan), finding calls (funder-opportunity-search) or reviewing someone else's proposal (peer-review).
license: MIT
compatibility: Python 3.11+, standard library only; scripts are offline. Needs web access to fetch the funder's call text; the call you fetch overrides every number in this skill.
metadata:
  version: '2.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: grant writing, proposals, NIH, NSF, ERC, Horizon Europe, UKRI, Wellcome, requirements
---

# Research proposals

## When to use / when not
- Use for a grant or proposal to a funder: aims, narrative, impact, budget, LOI, white paper, resubmission response.
- Candidate-centred applications (NIH F/K, GRFP, MSCA-PF as a person): `fellowship-applications`.
- Thesis or qualifying-exam proposal: `thesis-proposal`. Compute, telescope, beamtime: `resource-allocation-proposals`.
- Data Management and Sharing Plan alone: `data-management-sharing-plan`. Finding a call: `funder-opportunity-search`.
- Scoring or reviewing someone else's proposal: `peer-review`. Journal manuscripts: `scientific-writing`.

## Intake
| Input | Why | If missing |
|---|---|---|
| Funder, programme, call ID / NOFO number, year | selects the call text to fetch | ask; do not guess the programme |
| Stage (LOI, full, resubmission, renewal) and deadline | limits and checks differ | ask |
| Applicant role, career stage, institution | eligibility, assist mode | ask |
| Aims, hypothesis, preliminary data files, team, budget rates | the content | ask; use `[INPUT NEEDED: x]` in the draft |
| Existing draft or summary statement | edit or resubmission | none: build an outline |

## Rules
- MUST fetch the governing call text first and save it under `sources/` with date; every limit comes from it.
- MUST NOT state page limits, word limits, criteria, deadlines, rates, fees, eligibility or policy from memory. Get
  them from the fetched call or `references/facts.yaml` (then re-check the quoted source). If the lookup fails, write
  `[UNVERIFIED: reason]` and keep going; never fill the gap.
- MUST work in assist mode when `ai_policy.mode` is `assist` (always for NIH; `facts.yaml: nih.ai.substantially_developed`):
  interview, outline, critique, edit the author's text, run checks. NEVER write a whole substantive section from nothing.
- NEVER invent preliminary data, citations, collaborators, award numbers, letters, signatures, budget rates or reviewer text.
- NEVER submit, sign or certify. A human sets sign-off.
- One call at a time: the call text beats the agency-wide guide; a policy notice beats both.

## Verify first
| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| Section limits and format | the call / template | fetch, quote | per section in `requirements.yaml` |
| NIH review factors, caps, AI rule, Common Forms | NOT-OD notices | `references/funders/nih.md` | `nih.*` |
| NSF PAPPG, DMSP webform, AI, priorities | nsf.gov | `references/funders/nsf.md` | `nsf.*` |
| ERC, Horizon Europe, MSCA, UKRI, Wellcome | funder pages | `references/funders/<funder>.md` | `erc.*`, `horizon_europe.*`, `msca.*`, `ukri.*`, `wellcome.*` |
| Any fact with `expires` before today | its `source` | re-open the page, replace value, quote and dates | any |

## Procedure
Do not skip steps; do not draft before step 6 passes.
1. **Route.** Pick the funder file in `references/funders/` (nih, nsf, erc, horizon-europe, msca, ukri, wellcome,
   doe-darpa-white-papers, foundations-lois, industry-proposals) and read it. For each section needed read the matching
   `references/types/` file: specific-aims, research-strategy, resubmission-introduction, project-description,
   broader-impacts, career, grfp-statements, budget-justification, biosketch-common-forms, letters-of-support.
2. **Fetch and save the call.** Retrieve the call, template and guide; save them under `sources/` as dated files (and
   record `sha256`). If a page cannot be fetched, do not guess; mark its limits unverified.
3. **Build `requirements.yaml`.** Copy `assets/requirements.template.yaml`; each limit needs `source`, a verbatim
   `quote` containing the number, and a `locator`. Add `ai_policy` and review `criteria`. Run
   `python scripts/validate_requirements.py requirements.yaml --root .` (exit 0 required; 1 = fix; 2 = bad input).
4. **Inputs.** List what the user must provide for each section (`required_inputs` in the type file). Missing items
   become an open-questions list. Do not proceed to prose for a section whose inputs are missing; use placeholders.
5. **Outline as section contracts.** Copy `assets/outline.template.yaml`, fill it from the type files, then run
   `python scripts/criteria_matrix.py --req requirements.yaml --outline outline.yaml`. Every criterion must map to a
   section. Show the outline to the user and wait for approval.
6. **Evidence ledger.** Register every claim and number: cite a user file, a verified citation
   (`citation-verification`) or a script output (`statistical-power` for power). Compute budget with
   `python scripts/budget_check.py budget.yaml --json`.
7. **Draft or assist.** In assist mode write only annotated skeletons, questions and edits of the user's own text.
   Otherwise draft from the ledger only. Headings in the draft must equal the `title`s in `requirements.yaml`.
8. **Checks.** Run, fixing and re-running at most twice each:
   `python scripts/check_sections.py draft.md --req requirements.yaml`
   `python scripts/check_limits.py draft.md --req requirements.yaml --words-per-page <measured>`
   `python scripts/criteria_matrix.py --req requirements.yaml --outline outline.yaml --draft draft.md`
   Resubmission: `python scripts/coverage_check.py --critiques critiques.yaml --response intro.md --draft revised.md`.
9. **Policy and disclosure.** Write `disclosures.yaml` (AI use per `ai_policy`, conflicts, data, ethics, NIH
   application-count question). The user decides what to declare.
10. **Hand over.** Produce the output contract below. The user renders the PDF in the funder's template and submits.

## Verification gate
All must exit 0 before you call the draft ready for human review: `validate_requirements.py`, `check_sections.py
--final`, `check_limits.py`, `criteria_matrix.py`, and `budget_check.py` when a budget exists. Two fix-and-rerun loops
at most; then report what still fails. `check_limits.py` estimates pages from a declared density: say "approximate" and
tell the user to confirm in the rendered PDF.

## Output contract
```
status: ready-for-human-review | blocked
target: <funder, call id, stage, deadline (verified from call: yes/no)>
requirements: <validate result; unverified limits listed>
sections: <id | limit | measured | status verified/unverified/missing>
criteria: <id | where answered | status>
claims: <claim | source (file/citation/script) | status verified/unverified/missing/not-applicable>
placeholders: <every [INPUT NEEDED] / [UNVERIFIED]>
disclosures: <AI mode and decision needed from user>
not_checked: <rendered page count, fonts/margins, portal validation, eligibility letters, institutional approvals>
```

## Stop and escalate
| Situation | Action |
|---|---|
| Call text cannot be fetched or limits are unreadable | mark unverified, ask the user to paste the call; no numbers |
| NIH target and user asks for a full section written | refuse the section; give outline, questions and edit mode; cite NOT-OD-25-132 |
| Programme is invitation-only and none exists | stop; advise contacting the programme officer |
| Call forbids or restricts AI use | follow it; record the quote; stop drafting that part |
| User asks to state success rates or "priority areas" | decline; give the source link to fetch and quote |
| Restricted, export-controlled or confidential content | ask if it may leave the machine; stop if not |
| Budget rate, F&A, salary cap not supplied | ask for the budget office figures; never supply |
| Requests to submit, sign certifications or fill SciENcv | decline; the human does it |

## Worked example
Input: "NIH R01, aims page, PI gave hypothesis and three aims, no preliminary data."
Output: `status: blocked`. Ran `validate_requirements.py` (passes with `data_sharing` unverified). Assist mode (NIH):
delivered an annotated outline for the Specific Aims page with `[INPUT NEEDED: preliminary data figures]` and
`[INPUT NEEDED: epidemiology citation]`, asked four questions, and did not write the page.
Case whose correct output is "unverified": "What is the R01 Research Strategy limit for PA-XX?" with no NOFO available.
Answer: `Research Strategy limit: [UNVERIFIED: NOFO not fetched]`; point to `nih.page_limits.research_strategy_r01` as the
general rule and tell the user to confirm the NOFO.

## Known traps
- NIH review is now three factors, not five scored criteria (since 2025-01-25 due dates; observed 2026-12-18).
- NSF DMSP is a Research.gov webform since 2026-04-27; do not produce a 2-page PDF (2026-12-18).
- Common Forms biosketches are required; NIH blocks non-compliant submissions since 2026-05-08 (2026-12-18).
- UKRI word limits differ by opportunity; the 1,650-word example is not a rule (2026-12-18).
- Success rates and "priorities" sections go stale; the old versions of this skill listed them. Fetch current sources.

## Related skills
| Skill | Switch when |
|---|---|
| `fellowship-applications` | the applicant is the object (F, K, GRFP, MSCA-PF, HFSP) |
| `data-management-sharing-plan` | writing a DMS/DMP |
| `funder-opportunity-search` | finding the call |
| `resource-allocation-proposals` | compute, telescope, beamtime |
| `thesis-proposal` | prospectus / qualifying exam |
| `citation-verification`, `statistical-power` | verifying references, computing sample size |
| `peer-review`, `rebuttal-and-response-to-reviewers` | reviewing others, journal rebuttals |
| `clinical-reports` | trial protocol (SPIRIT 2025) |
