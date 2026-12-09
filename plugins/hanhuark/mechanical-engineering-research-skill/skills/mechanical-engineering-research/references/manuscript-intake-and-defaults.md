# Plain-Language Manuscript And Proposal Requests

Use this route when a user gives a file path and a request such as:

> Improve this paper using the mechanical engineering research skill.

or:

> Improve this proposal for professional language, consistency, and fewer
> AI-style writing patterns.

The user does not need to identify a mode or specialist skill. Select the
smallest workflow that can improve the requested artifact without silently
changing its scientific position.

## Default: Adaptive Manuscript Improvement

1. **Inspect before editing.** Identify the file type, document genre, target
   venue or sponsor if supplied, comments or tracked changes, equations,
   figures, tables, citations, references, and available source materials.
   Render the document when layout matters. Record what is present and what is
   unavailable; do not infer missing evidence from fluent prose.
2. **Build a short audit.** Check reader path and paragraph purpose, claim and
   evidence alignment, equation and figure explanations, citation placement and
   consistency, terminology and symbols, repeated conclusions, and
   formulaic/AI-like patterns. For a thermal-fluid document, also check
   assumptions, units, regimes, applicability limits, uncertainty, and
   physics-based interpretation.
3. **Classify proposed changes.**
   - **Direct edits:** grammar, concise wording, paragraph flow, repeated
     language, undefined terms, obvious cross-reference inconsistencies, and
     other revisions that preserve the scientific story and protected technical
     content.
   - **Author decisions:** a changed claim, competing physical explanation,
     missing evidence, a conclusion that needs narrowing or strengthening,
     unclear research contribution, a reorganization that changes the story,
     or a source that must be checked. Do not decide these by default.
4. **Revise direct edits.** Create a new revised copy or a marked version;
   never overwrite the supplied manuscript unless the user explicitly asks.
   Preserve numbers, units, equations, citations, symbols, figure/table
   references, sample sizes, uncertainty, and claim boundaries.
5. **Ask only the smallest useful question set.** If author decisions remain,
   ask up to three questions that name the affected location, the decision, and
   why the answer changes the revision. Continue direct editing elsewhere.
6. **Verify and report.** Recheck technical invariants and changed claims,
   compile/render the actual deliverable when feasible, and report direct
   edits, unresolved decisions, verification performed, and residual risks.

The initial audit is not a request for permission to begin. It is the first
work product. Do not ask broad setup questions that can be answered by reading
the artifact.

## When To Use The Interactive Author-Guided Mode

Run the full author interview and decision record only when one or more of the
following is true:

- the user explicitly asks to be interviewed, grilled, or author-guided;
- the user requests a full manuscript or proposal rewrite, a new draft, or a
  major structural revision;
- the audit finds that the central problem, gap, contribution, mechanism,
  claim ceiling, or figure takeaways are unclear or internally inconsistent;
- the revision would otherwise require the AI to choose between materially
  different interpretations of the evidence; or
- the document is consequential enough that the author wants a durable
  decision record.

For a local paragraph, response letter, abstract, or language-only request,
do not initiate a multi-round interview. Use the short form only if the
takeaway, evidence, or claim ceiling cannot be recovered from the text.

## Specialist Checks Selected By The Default Route

Do not load every skill merely because the request says "improve." Select
checks based on what is in the artifact:

| Artifact or issue | Apply |
| --- | --- |
| Any manuscript, proposal, or report | reader-focused technical prose, anti-formulaic editing, terminology and cross-reference consistency |
| Literature review or introduction | literature synthesis, citation integrity, gap logic |
| Methods, equations, results, or figures | technical argument audit, method completeness, figure/equation narrative |
| Thermal-fluid experiments, CFD, models, or correlations | thermal-fluid validity, assumptions, uncertainty, regime and applicability checks |
| Proposal | solicitation/review alignment, feasibility, risks, milestones, and preliminary-evidence checks |
| Requested author interview or story-level conflict | full author-guided workflow and decision record |

## Request Interpretation Examples

| User request | Default behavior |
| --- | --- |
| "Improve this paper at X." | Adaptive manuscript improvement: inspect, audit, directly revise safe issues, then ask only questions that block a responsible revision. |
| "Make this proposal more professional and less AI-written." | Preserve technical claims, apply reader-first and anti-formulaic passes, inspect proposal logic, and flag any feasibility or evidence issue for the author. |
| "Grill me before rewriting the introduction." | Full author-guided interview, then decision record, narrative map, and unit-by-unit revision. |
| "Fix this abstract; do not ask questions." | Direct clarity and claim-preservation pass; retain an explicit open item if the evidence cannot support a needed change. |

## User-Facing Intake Note

At the start of a plain-language request, state the selected route in one
sentence:

> I will first audit the manuscript, revise language and consistency issues that
> do not change the scientific story, and ask focused questions only where an
> author decision or new evidence is needed.

Do not expose a long list of skills or ask the user to choose a workflow unless
two materially different routes remain viable after inspecting the artifact.
