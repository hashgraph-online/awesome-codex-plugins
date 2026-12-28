# Introduction to Resubmission (NIH A1) and resubmission notes

Read when responding to a Summary Statement, panel feedback or reviewer reports.

```yaml
section: introduction
limit: {ref: requirements.sections.introduction}   # NIH: 1 page (facts: nih.page_limits.summary_narrative_intro)
purpose: "Every critique is answered or respectfully declined, and every change is findable"
required_moves: [summary_of_changes, per_critique_response_with_id, pointers_to_revised_text]
required_inputs: [summary_statement_text, revised_draft]
forbidden: [claiming a change not in the revised text, defensive tone, critiques you invented]
checks: [coverage_check, check_limits]
```

Procedure:
1. Split the Summary Statement into atomic critiques with ids (R1.1, R2.3) in `critiques.yaml`
   (`- {id: R1.1, text: "...", severity: major}`).
2. Write each answer as `R1.1: <what changed> (see: <Heading in revised draft>)`. A declined item uses the word
   "decline" or "disagree" and a reason of more than a few words.
3. Run `python scripts/coverage_check.py --critiques critiques.yaml --response intro.md --draft revised.md`.
4. Run `check_limits.py` for the page limit. Fetch how the guide wants changes marked; do not recall it.

NIH assist mode applies: help structure and verify; the PI writes the responses.
