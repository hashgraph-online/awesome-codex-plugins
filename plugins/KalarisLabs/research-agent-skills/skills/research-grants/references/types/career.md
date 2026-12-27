# Career development and candidate sections (NIH K, NIH F, NSF CAREER)

Read for K99/R00, K08, K23, F30/F31/F32 and CAREER. For fellowships as a whole use the `fellowship-applications` skill.

```yaml
section: candidate_and_training_plan
limit: {ref: requirements.sections.candidate}   # K: Candidate info + Research Strategy 12 pages combined (nih.page_limits.k_awards); F: nih.page_limits.fellowships
purpose: "Show training gaps, the plan that closes them, and the environment that makes it possible"
required_moves: [candidate_goals_and_gaps, training_activities_and_timeline, mentor_team_and_roles, protected_effort_and_environment, research_plan_linked_to_training]
required_inputs: [cv, career_goal, mentor_names_and_letters, effort_percentages]
forbidden: [invented mentor commitments, achievements not in the CV, effort numbers not given]
maps_to_criteria: [NIH.FELL.PREP, NIH.FELL.PLAN, NIH.FELL.COMMIT]   # or the K criteria quoted from the NOFO
checks: [check_limits, criteria_matrix, effort_sums_to_100]
```

Fellowship criteria are in `nih.review.fellowship_criteria`. K award review criteria and eligibility differ by
institute: copy them from the NOFO with quotes. NSF CAREER: fetch the current solicitation; verify eligibility and the
integrated education plan rules from it; no numbers are stored here. NIH assist mode applies to all of these.
