# Broader Impacts, societal impact, dissemination

Read for NSF Broader Impacts, Horizon Europe Impact, or an impact narrative.

```yaml
section: broader_impacts
limit: {ref: requirements.sections.broader_impacts}   # NSF: part of the Project Description; the headed section is required
purpose: "Concrete, assessable activities with named partners and a plan to measure results"
required_moves: [named_activity, who_participates_and_how_recruited, partner_commitments_given_by_user, resources_and_budget_link, assessment_plan_with_metrics, timeline]
required_inputs: [activities, partners_and_letters, assessment_measures]
forbidden: [quota-style participation targets as a goal, partners not confirmed by the user, unsupported claims of societal benefit]
maps_to_criteria: [funder impact criterion]
checks: [check_sections, check_limits]
```

NSF: before choosing activities, read https://www.nsf.gov/updates-on-priorities and the solicitation
(`nsf.priorities.broadening_participation`). Tie each activity to a category you read on those pages; never list
categories from memory. Put the activity cost in the budget so the narrative and `budget_check.py` agree.
