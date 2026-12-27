# NSF GRFP: Personal Statement and Graduate Research Plan

Facts: `nsf.grfp.solicitation`. Fetch the current GRFP solicitation and copy the statement page limits, review
criteria, eligibility and field rules into `requirements.yaml` with quotes. State none of them from memory.

```yaml
section: personal_statement
limit: {ref: requirements.sections.personal_statement}
purpose: "Past experience, intellectual merit and broader impacts, shown through the applicant's own story"
required_moves: [experiences_with_evidence, intellectual_merit_examples, broader_impacts_examples, future_plans]
required_inputs: [applicant_history, outcomes, roles]
forbidden: [achievements the applicant did not state, invented anecdotes, fabricated numbers]
---
section: graduate_research_plan
limit: {ref: requirements.sections.research_plan}
required_moves: [question_and_significance, approach, expected_results, intellectual_merit, broader_impacts]
required_inputs: [project_idea, advisor_alignment, methods]
```

The statements are the applicant's own voice. Use assist mode: interview, outline, critique, edit. Do not generate the
stories. Eligibility: ask for the degree history and check it against the solicitation quote; say "not eligible per
<quote>" when it fails.
