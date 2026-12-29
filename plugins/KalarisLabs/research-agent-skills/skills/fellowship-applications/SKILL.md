---
name: fellowship-applications
description: Helps a student or early-career researcher prepare fellowship and career-award applications (NIH F and K awards, NSF GRFP, MSCA Postdoctoral Fellowships, HFSP, EMBO, Humboldt, Wellcome early-career schemes) in assist mode. It checks eligibility windows from the quoted call, structures the candidate's goals, training plan, mentor alignment and research plan, and critiques the applicant's own text. Use when asked about a fellowship, GRFP, K99, F31, MSCA-PF or personal statement. Not for lab grants (use research-grants), a thesis prospectus (thesis-proposal), or locating calls (funder-opportunity-search).
license: MIT
compatibility: Python 3.11+, standard library only; scripts are offline. Needs web access to read the call; the call overrides every rule here.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '90'
  status: active
  tags: fellowship, GRFP, NIH F31, K99, MSCA, personal statement, career development
---

# Fellowship and career-award applications

## When to use / when not
- Use when the applicant's own record, plans and fit are scored: F, K, GRFP, MSCA-PF, HFSP, EMBO, Humboldt, Wellcome.
- Lab or project grants: `research-grants` (it holds the section contracts for career/candidate text too).
- Thesis proposal: `thesis-proposal`. Finding fellowships: `funder-opportunity-search`.
- Writing a referee letter or mentor statement: draft support for the writer only; never sign for them.

## Intake
| Input | Why | If missing |
|---|---|---|
| Programme, call ID, deadline | rules differ per call | ask; fetch the call |
| PhD (or degree) date, career breaks, current stage | eligibility window | ask; do not guess dates |
| CV, publications list, awards | evidence | ask; use `[INPUT NEEDED]` |
| Career goal; mentor or host name and what they agreed to | alignment | ask; never write commitments they did not give |
| Research idea and preliminary data | research plan | ask |

## Rules
- Applicant's voice: in assist mode (always for NIH, `facts.yaml: nih.ai.substantially_developed`; for GRFP and
  personal statements by default) interview, outline, critique and edit the applicant's own text. Do not write the
  personal statement, career story or research plan from nothing, and do not invent experiences, outcomes or numbers.
- Do not state limits, criteria, eligibility rules or deadlines from memory; read the call and quote it.
- Check eligibility with `scripts/eligibility_window.py`, which requires the rule quote and source.
- Never invent mentor, sponsor or host commitments, letters, awards or publications. Verify publications with
  `citation-verification`.
- If the call has an AI policy, record its quote and follow it (Wellcome: `wellcome.ai.applicants`).

## Verify first
| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| NIH F criteria and limits | NOT-OD-24-107, page-limits table | fetch | `nih.fellowship.criteria`, `nih.fellowship.page_limits` |
| NIH K limit | page-limits table and the K NOFO | fetch | `nih.k_award.page_limit` |
| GRFP rules | the current solicitation | fetch | `nsf.grfp.solicitation` |
| MSCA-PF rules | Guide for Applicants | fetch | `msca.pf.eligibility`, `msca.pf.part_b1_pages` |
| Any other scheme | its call page | fetch, quote | none |

## Procedure
1. Fetch the call; save it dated. Build `requirements.yaml` with `research-grants/assets/requirements.template.yaml`
   (sections, limits, criteria with quotes) and validate it with `research-grants/scripts/validate_requirements.py`.
2. Eligibility: run `python scripts/eligibility_window.py --phd-date YYYY-MM-DD --deadline YYYY-MM-DD --max-years N
   --rule-quote "<verbatim>" --rule-source <url>` (add `--min-years`, `--break-months` with `--break-quote` as the call
   allows). Exit 1 = outside the window: stop and tell the user why. A WARN within 30 days: check the counting rule.
3. Map each criterion to a section (`research-grants/scripts/criteria_matrix.py`). Typical shapes: NIH F (preparedness,
   training plan, commitment of sponsor), K (candidate gaps, training plan, mentoring team, research), MSCA (excellence,
   impact, implementation), GRFP (intellectual merit, broader impacts from the solicitation).
4. Interview the applicant for each section's inputs; build an outline with `[INPUT NEEDED]` slots; applicant approves.
5. Critique and edit the applicant's draft against the criteria; do not add experiences.
6. Run `research-grants/scripts/check_limits.py` and `check_sections.py` against `requirements.yaml`.
7. Disclosures: AI use per the call; the applicant decides what to declare.
Done when the eligibility check passes and steps 1-6 report no failures.

## Verification gate
`eligibility_window.py` exits 0, `validate_requirements.py` exits 0, `check_limits.py` and `check_sections.py --final`
exit 0 on the applicant's final text. Two fix-and-rerun loops at most; then report remaining failures.

## Output contract
```
programme / call / deadline: ... (call read: yes/no)
eligibility: <rule quote + source | result | status verified/unverified>
criteria_map: <criterion | section | status>
sections: <id | limit | measured | status>
claims: <claim | source (CV, user file, verified citation) | status>
placeholders: <every [INPUT NEEDED] / [UNVERIFIED]>
not_checked: <letters, institutional endorsements, rendered page counts, portal validation>
```

## Stop and escalate
| Situation | Action |
|---|---|
| Applicant outside the eligibility window | stop; report the quote and dates; suggest checking the call's exceptions with the programme officer |
| Request to write the personal statement or stories | decline; offer interview questions and an outline |
| Mentor or sponsor commitment not confirmed | placeholder only; do not draft their statement as fact |
| Rules in the call and this skill differ | the call wins; update `facts.yaml` |
| Applicant's dates unclear (PhD awarded vs defended) | ask; the call's wording defines the date |

## Worked example
Input: "MSCA-PF, PhD awarded 2019-06-20, deadline 2027-03-01." Run the script with the Guide's eight-year quote:
latest eligible date 2027-06-20, `PASS`, with a WARN if within 30 days. Output records the quote and URL. The
applicant's draft is checked against the 10-page limit read from the Guide.
Case: "Write my GRFP personal statement about my first research project." No details provided. Correct output: refuses to
invent; asks seven interview questions; supplies an outline with `[INPUT NEEDED]` slots.

## Known traps
- GRFP and MSCA limits change by year; the facts here are dated (2026-12-18).
- MSCA mobility and career-break rules have exceptions: quote them, do not paraphrase.
- NIH F and K applications fall under NIH's AI rule and the 6-application cap (`nih.ai.substantially_developed`).

## Related skills
| Skill | Switch when |
|---|---|
| `research-grants` | lab grants; section contracts and checks |
| `thesis-proposal` | prospectus or qualifying exam |
| `citation-verification` | verifying the publication list |
