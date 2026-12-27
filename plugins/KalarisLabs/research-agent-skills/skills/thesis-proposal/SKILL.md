---
name: thesis-proposal
description: Helps a graduate student structure and check a thesis or dissertation proposal (prospectus, candidacy or qualifying-exam document, thesis-by-publication plan) against their own department handbook, covering aims, chapters, methods, preliminary results, risks and a timeline checked for dependencies and handbook rules. Use when asked for a thesis proposal, prospectus, candidacy document, dissertation plan or chapter outline. Not for grant proposals (use research-grants), fellowship applications (fellowship-applications) or writing thesis chapters as papers (use scientific-writing).
license: MIT
compatibility: Python 3.11+, standard library only; scripts are offline. The department handbook (supplied by the student) is the authority; no web access needed.
metadata:
  version: '1.0'
  category: research-writing
  maintainer: Kalaris Labs
  last-reviewed: '2026-12-22'
  review-interval-days: '180'
  status: active
  tags: thesis proposal, prospectus, dissertation, candidacy exam, qualifying exam, chapters
---

# Thesis and dissertation proposals

## When to use / when not
- Use for a student's proposal to a committee: prospectus, candidacy or qualifying-exam document, plan for a thesis by
  publication.
- Grants: `research-grants`. Fellowships: `fellowship-applications`. Turning a chapter into a paper: `scientific-writing`.
- Literature review chapters: `literature-review`; systematic ones: `systematic-review-prisma`.

## Intake
| Input | Why | If missing |
|---|---|---|
| Department handbook or graduate-school rules for the proposal (length, format, defence rules, timing) | requirements | ask for the file or text; without it every limit is `[UNVERIFIED]` |
| Committee members and their expectations the student knows | audience | ask |
| Research question, aims, hypotheses, methods | content | ask; `[INPUT NEEDED]` slots |
| Preliminary data and publications | evidence | ask; never invent |
| Current progress and dates | timeline | ask |

## Rules
- Requirements come from the student's handbook, quoted. Do not state a department's page limit, defence timing, committee
  size or format from memory; they differ by institution.
- The student's thesis is their own intellectual work: in assist mode interview, outline, critique and edit; do not write
  the research question, results or contribution claims. Follow the institution's AI-use policy for theses; ask the student for it and quote it.
- Never invent preliminary results, publications, committee approvals or advisor statements.
- For thesis-by-publication, publisher reuse permissions for each paper must be checked by the student; do not assume
  reuse is allowed.
- Verify every reference with `citation-verification`; compute every number from data with a script.

## Verify first
| Fact | Where | How | facts.yaml key |
|---|---|---|---|
| Proposal requirements and timing | department handbook / graduate school | student supplies; quote | none (this skill stores no institutional facts) |
| AI-use policy for theses | graduate school | student supplies; quote | none |
| Journal reuse permission (thesis by publication) | publisher policy page | fetch; quote | none |

## Procedure
1. Collect the handbook text; list each requirement with a verbatim quote and source (use the table in
   `research-grants/assets/requirements.template.yaml` if useful). Anything not found is `[UNVERIFIED]`.
2. Build the contract below from the student's inputs; get approval of the outline.
3. Draft in assist mode: annotated skeletons, questions, edits of the student's text.
4. Timeline: write `plan.json` (schema in `scripts/timeline_check.py`), with each aim covered by a milestone and each
   handbook rule quoted. Run `python scripts/timeline_check.py plan.json`. Exit 1 prints each problem.
5. Run `research-grants/scripts/check_limits.py` against the quoted limits if the handbook gives them.
6. Student and advisor review. You do not submit or claim approval.
Done when the timeline check exits 0, aims map to chapters, and placeholders are listed.

## Section contract (use the handbook's headings if they differ)
| Section | Must contain | Inputs |
|---|---|---|
| Introduction and significance | the problem, gap (with verified citations), why it matters | question, literature |
| Aims and hypotheses | 2-4 aims; each testable; each mapped to a chapter | aims |
| Background | only what the aims need | citations |
| Methods per aim | design, data, analysis, power from a script, risks and alternatives | methods |
| Preliminary results | only the student's data with file references | data files |
| Chapter plan | chapter-aim-paper mapping; publication status as stated by the student | student |
| Timeline | milestones with dates, dependencies, committee meetings | student |
| Risks and contingencies | per aim | student |
| References | verified | `citation-verification` |

## Verification gate
`python scripts/timeline_check.py plan.json` exits 0 and `check_limits.py` passes where limits are quoted. Two fix-and-rerun
loops at most; then report.

## Output contract
```
handbook read: yes/no   requirements: <item | quote | status>
sections: <section | status | inputs missing>
aims_to_chapters: <aim | chapter | milestone>
timeline_check: <result>
claims: <claim | source | status verified/unverified/missing>
not_checked: <committee preferences, defence scheduling, ethics approvals, institution AI policy>
```

## Stop and escalate
| Situation | Action |
|---|---|
| No handbook text available | list requirements as unverified; ask for the document; do not use another school's rules |
| Request to write results or contribution claims | decline; ask for data and the student's claim |
| Timeline conflicts with a handbook rule | report the quote and the gap; advisor decides |
| Student wants to include other authors' unpublished work | ask about permission; stop until granted |
| Institution forbids AI assistance in theses | stop drafting; offer only checks the policy allows |

## Worked example
Input: student gives aims A1, A2 and a milestone plan; the handbook quote says the final defence is no sooner than six
months after the proposal. `timeline_check.py` passes; the output lists aims-to-chapters and the `[INPUT NEEDED: preliminary data for A2]`.
Case: "What is the page limit for my department's proposal?" with no handbook provided. Correct output: "[UNVERIFIED: no
handbook supplied]; send the handbook text and I will quote it."

## Known traps
- Copying a peer institution's requirements: handbooks differ.
- Chapters that duplicate published papers need the publisher's reuse permission (checked by the student).
- Timelines that omit committee meetings or ethics approvals pass the script but fail in practice; ask.

## Related skills
| Skill | Switch when |
|---|---|
| `research-grants` | funding proposal |
| `fellowship-applications` | fellowship |
| `scientific-writing` | chapters as papers |
| `citation-verification` | verifying references |
