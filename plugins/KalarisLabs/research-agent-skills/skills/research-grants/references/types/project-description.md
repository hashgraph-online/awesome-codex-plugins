# Project Description (NSF; ERC Part B2; Horizon Europe Part B; generic technical narrative)

Read when the funder wants a free-form technical narrative. Map section titles to the fetched template, not to this list.

```yaml
section: project_description
limit: {ref: requirements.sections.project_description}   # NSF: 15 pages including prior support (facts: nsf.project_description.pages)
purpose: "State the problem, approach, evidence it can work, who benefits and how success is measured"
required_moves: [objectives, background_with_verified_citations, preliminary_results, work_plan_with_timeline, evaluation_and_metrics, risks_and_alternatives, results_from_prior_support_if_required, broader_impacts_section_if_required]
required_inputs: [objectives, preliminary_results, work_plan, team, prior_support_awards]
forbidden: [prior award numbers not given by the user, invented collaborators, unsupported market or population figures]
maps_to_criteria: [funder criteria ids from requirements.yaml]
checks: [check_limits, check_sections, criteria_matrix]
```

Variants: NSF needs a section headed "Broader Impacts" and Results from Prior NSF Support when applicable. Horizon
Europe uses Excellence, Impact, Implementation (`funders/horizon-europe.md`). ERC splits Part I and Part II
(`funders/erc.md`). Results from Prior Support: list only awards the user names, with their numbers.
