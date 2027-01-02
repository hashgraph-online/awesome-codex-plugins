# Review

The active agent owns review in either host; a second model CLI is optional.
For selected external providers/models, follow the shared
[provider review protocol](../../nicodeen/references/providers.md).

Review material requirement/ownership gaps, security, data integrity, compatibility,
concurrency/retry, recovery, test adequacy, and unnecessary complexity. Match
scrutiny to [depth](depth-standards.md); independent perspectives need a concrete risk.
Compare assumptions with the unchanged source brief: they cannot narrow its
promises. For refactors, map promised caller surfaces to baseline regressions.
Where coverage is uncertain, identify a plausible wrong result and a check that
distinguishes it; keep this in the existing Contract/Review. Check proposed
boundaries and any deferral of encountered cleanup.

Check the plan against the rules that cover it after its last edit. Pass both
commands the target and the key words research used: `rules check` selects
again, so give it the same `--words` and `--limit` as `rules select`:

```bash
python3 "{plugin_root}/scripts/zagrosi_skills.py" rules select --planning-dir "{planning_dir}" --target-dir "{target_dir}" --stage plan --words "{key words}"
python3 "{plugin_root}/scripts/zagrosi_skills.py" rules check --planning-dir "{planning_dir}" --target-dir "{target_dir}" --stage plan --words "{key words}" --verdicts "{verdicts_file}"
```

Keep the verdicts file outside the target or in
`{planning_dir}/implementation/code_review/`; elsewhere in the plan, a later edit
to it stales receipts. It is a JSON file holding `{"verdicts": [...]}`: one entry
with `id`, `verdict` and `evidence` per selected MUST or MUST NOT rule, or none:

- `followed`: the evidence quotes at least 8 characters of one plan line that
  follows the rule; a line that only repeats or cites the rule does not count.
- `not_applicable`: the evidence gives the reason.
- `conflicting` or `requires_decision`: add `ruling`, the bare `DEC-*` id of a
  [decision-log](../../nicodeen/references/elicitation.md#log) row that links a
  `REQ-*`, is `Decided by: user`, names the rule id and quotes, in double
  quotes, the user's answer on this rule. Fix a conflicting plan or put the rule
  to the user: a standing delegation or another agent's message never rules,
  and never write or edit such a row without the user's answer.

When `omitted` lists a MUST rule, run both commands again with the same larger
`--limit`, up to 50, or `all` past that. A refusal prints no summary: fix its input and run again.
Cite the summary on one line in `## Review` as `Rules: <summary>`, and report
each warning, such as a skipped rule source, as a finding; `no rules apply` and
`not checked` are never `conforming`. A blocked or not-checked result means
`Verdict: blocked.`

Write `## Review` in the canonical artifact with literal
`Reviewed: <concrete scope, evidence, and result>`, findings
(`severity: problem -> fix`), resolutions, and residual risks. Finish with
`Verdict: pass.` or `Verdict: fixed.`; a verdict alone is insufficient. Blocked
findings prevent admission. Apply fixes to their owning contracts.

Legacy `reviews/codex.md` and separate reviews remain supported; never duplicate
them merely to satisfy artifact count. Re-review changed risks only.
