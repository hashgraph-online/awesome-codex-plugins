# UKRI (Funding Service)

Read before step 3 for UKRI councils (AHRC, BBSRC, EPSRC, ESRC, MRC, NERC, STFC, Innovate UK, Research England).
Facts: `ukri.capability_section.words`, `ukri.ai.applicants`. Word limits are set per opportunity.

## Fetch
The opportunity page on https://www.ukri.org/opportunity/ and the council's guidance for applicants. Save the page.
The question list and the word limit for each question go into `requirements.yaml` with `unit: words` and a quote.

## Structure
Question-based form with word limits. Typical questions: Vision, Approach, Applicant and team capability to deliver,
Ethics, Resources and cost justification, Project partners. The capability section often uses a narrative CV
(Resume for Research and Innovation, R4RI): the example opportunity in `facts.yaml` allows 1,650 words. Do not apply
that number to another opportunity.

## AI policy (`ukri.ai.applicants`)
Applicants must not use generative AI to generate an entire application or sections without human involvement; must
not use it in interviews; must not enter others' sensitive or personal data. Mode: `assist`. Reviewers have their own
rules. Put the quote into `ai_policy`.

## Script usage
`check_limits.py draft.md --req requirements.yaml` with `unit: words` for every question. Section titles in the draft
must equal the question titles in `requirements.yaml`.

## Traps
- Stating a UKRI-wide word limit. There is none; read the opportunity.
- Narrative CV modules: write what the user provides, never invent roles, outputs, contributions or awards.
- Full economic costing rules (FEC percentages) change; supply the funder's current guidance as `source` for `budget_check.py`.
