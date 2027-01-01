# Specific Aims (NIH one page; adaptable to other funders)

Read when drafting or editing an aims page. `limit` comes from `requirements.yaml`, never from this file.
Shared rule for every contract: numbers and results come from the user's data or a script; citations are verified
(`citation-verification`); anything missing is `[INPUT NEEDED: ...]`.

```yaml
section: specific_aims
limit: {ref: requirements.sections.specific_aims}   # NIH: 1 page (facts: nih.page_limits.specific_aims)
purpose: "A reviewer can state the gap, the hypothesis and the payoff after one read"
required_moves:
  - hook_gap            # 2-4 sentences: what is known, what is missing, why it matters
  - long_term_goal_and_objective
  - central_hypothesis  # user-supplied, testable
  - rationale           # preliminary data; each figure cited to a user file
  - aims                # 2-4 aims; each: question, approach in one sentence, expected result, how it tests the hypothesis
  - payoff
required_inputs: [central_hypothesis, aims_list, preliminary_data]
forbidden: [epidemiology numbers without a verified citation, results not in user data, aims so dependent that failure of Aim 1 sinks all]
maps_to_criteria: [NIH.F1, NIH.F2]
checks: [check_limits, check_sections, every_number_has_source]
```

NIH assist mode: interview the PI for each move, give an annotated skeleton, edit the PI's text. Do not write the page
from nothing. Aim independence and a stated contingency per aim are rigor checks.
