# Budget and budget justification

```yaml
section: budget_justification
limit: {ref: requirements.sections.budget_justification}
purpose: "Every cost is necessary, reasonable, computed correctly and linked to an activity"
required_moves: [personnel_effort_and_salary_basis, fringe, equipment_with_quotes, travel, participant_support, other_direct, subawards, indirect_basis]
required_inputs: [rates_from_budget_office, salaries, effort, quotes, subaward_budgets]
forbidden: [any rate not given by the institution or the call, effort not matching the narrative, totals not produced by budget_check.py]
checks: [budget_check, person_months_match_narrative]
```

Procedure:
1. Copy `assets/budget.example.yaml` to `budget.yaml`; replace every value and every `source`.
2. Run `python scripts/budget_check.py budget.yaml --json` (exit 1 means a total, a rate source or a cap fails).
3. Write the justification from the script output: each line states role, effort, base, fringe, and total.

The script supplies no rates. Salary caps, modular rules, indirect (F&A) rates and escalation change; ask the user
for the call text and the institution's current figures and record each as a `source`.
