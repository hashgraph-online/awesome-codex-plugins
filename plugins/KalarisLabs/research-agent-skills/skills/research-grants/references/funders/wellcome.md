# Wellcome

Read before step 3 for Wellcome schemes (for example Discovery Awards, Early-Career Awards, Career Development).
Facts: `wellcome.ai.applicants`. Scheme pages set the questions, word limits and eligibility.

## Fetch
The scheme page and its application guidance on https://wellcome.org/research-funding, the AI policy page
(`wellcome.ai.applicants`, policy last updated 2026-04-08 at the time of reading) and the current eligibility notes.

## AI declaration (decision step, not prose)
Applicants may use generative AI but must tell Wellcome about substantive use on the application form; minimal use
need not be declared. Ask the user how AI (including you) contributed: ideas, drafting, editing, translation, code.
Record the answer in `disclosures.yaml` and give the user the decision; the user fills the form. Do not decide that
use was "minimal" yourself.

## Structure
Online form of word-limited questions; limits differ per scheme. List each question as a section with
`unit: words` and a quote. Typical blocks to expect (verify per scheme): research question and approach, team, track
record, environment, ethics and outputs/data management, costs. Outputs management: Wellcome expects a plan for
sharing outputs; read the scheme text.

## Traps
- Career-stage eligibility is scheme-specific; quote it before drafting anything.
- Do not assume UKRI limits apply.
