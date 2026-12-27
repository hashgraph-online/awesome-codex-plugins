# Research Strategy (NIH) and equivalent technical narratives

Read when outlining the main technical section (Significance, Innovation, Approach). Shared rule: numbers come from
user data or scripts; citations verified; gaps are `[INPUT NEEDED: ...]`.

```yaml
section: research_strategy
limit: {ref: requirements.sections.research_strategy}  # R01 12 pages, R21/R03 6; verify per NOFO (facts: nih.page_limits.research_strategy_r01)
headings: [Significance, Innovation, Approach]
purpose: "Show the work matters (Factor 1) and can be done rigorously (Factor 2)"
required_moves:
  significance: [problem_and_gap, state_of_field_with_verified_citations, what_changes_if_successful]
  innovation: [what_is_new_vs_named_closest_prior_work, why_not_incremental]
  approach_per_aim: [rationale, design, sample_size_from_script, analysis_plan, rigor_and_reproducibility, expected_results, pitfalls_and_alternatives, timeline]
required_inputs: [preliminary_data, methods, power_inputs, team_roles]
forbidden: [invented preliminary results, power numbers not computed by a script, "novel" without a named closest prior work]
maps_to_criteria: [NIH.F1, NIH.F2, NIH.F3]
checks: [check_limits, check_sections, criteria_matrix, aims_match_headings]
```

Sample size: compute with the `statistical-power` skill and keep the inputs and output in the evidence ledger.
Rigor items: biological variables, authentication of key resources, blinding/randomisation where relevant.
