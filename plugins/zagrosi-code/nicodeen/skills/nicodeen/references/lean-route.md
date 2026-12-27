# Lean route

For a feature or a fix with a known cause: `lean` depth, one section, one fresh
review; not for state-first, Direct, detached or sealed runs.

## Commands

Prefix each with `python3 "{plugin_root}/scripts/zagrosi_skills.py"`; follow its output.

1. `team status --target-dir "{target_dir}"`; work solo on `unconfigured`.
   Save a chat brief unchanged as `{planning_dir}/spec.md`, then
   `plan-setup --file "{spec_file}" --plugin-root "{plugin_root}" --target-dir "{target_dir}" --depth lean --model "{model}"`.
2. Delete the `NICODEEN_SCAFFOLD` lines. In `sections/index.md`,
   set `runtime` and `test_command` (whole suite, literal argv); write `sections/section-01-contract.md`
   as below. A refactor or change to existing behavior declares `required`
   [compatibility checks](../../implement/references/compatibility.md) instead. Then
   `postflight --phase plan --planning-dir "{planning_dir}" --target-dir "{target_dir}" --depth lean --strict`.
3. `implement-setup --sections-dir "{sections_dir}" --target-dir "{target_dir}" --depth lean`.
   For `required`, capture the baseline now.
4. Write a failing test; capture it failing (a refactor: passing):
   `implement-verify --planning-dir "{planning_dir}" --target-dir "{target_dir}" --section "{section}" -- {test_command argv}`.
5. Change the code; for `required`, rerun its checks with `--stage candidate`. Capture `test_command` passing:
   `implement-verify --planning-dir "{planning_dir}" --target-dir "{target_dir}" --section "{section}" --integration -- {test_command argv}`.
6. Review in a fresh context on the [most capable tier](providers.md#model-tiers); wait
   for it: `nicodeen:reviewer`, else a subagent given `{plugin_root}/agents/reviewer.md`. Fix confirmed findings; capture again.
7. `implement-record-section --sections-dir "{sections_dir}" --section "{section}" --review-status pass --verification-receipt "{receipt}" --depth lean --flight off --file "{file}" --test-file "{test file}" --model "{model}" --review-model "{review model}"`,
   `fixed` after fixes, `--notes` for deferrals; a refactor adds `--red-waiver refactor "{reason}"`.
8. For the whole-change review, run
   `integrity-scan --planning-dir "{planning_dir}" --target-dir "{target_dir}"`. With no flag
   and a review that saw the final diff, save the rulings:
   `implement-progress --planning-dir "{planning_dir}" --section "{section}" --stage review --notes 'Whole-change rulings: Not reviewed: one section, reviewed fresh. Deferred: {deferrals}'`;
   otherwise follow the [whole-change review](../../implement/references/finish-review.md).
   Always run its rules check and [Learn](../../implement/references/finish-review.md#learn), then
   `postflight --phase implement --planning-dir "{planning_dir}" --sections-dir "{sections_dir}" --target-dir "{target_dir}" --depth lean`.

## Section skeleton

`Source:` covers every brief line; `Expected:` names a test failing today.

````markdown
# section-01-contract

## Contract
### REQ-001
Source: spec.md#L1-L2
Behavior: trim_label strips edge spaces; case and inner spaces stay.
Expected: test_trim_label maps " A  b " to "A  b"; it fails today.
Command: pytest -q tests/test_labels.py

## Owned files
- src/labels.py
- tests/test_labels.py

## Compatibility
```json
{"version": 1, "mode": "not_required", "reason": "New function; no caller."}
```

## Evidence
src/labels.py: no caller; `rules select --touched src/labels.py`: no rule. Risk: a caller needing edge spaces. Rollback: revert both files.

## Review
Verdict: pass
Reviewed: REQ-001, edge cases and rollback; no findings.
````

## Read only when

- [Plan](../../plan/references/plan-format.md) and [section](../../plan/references/section-format.md)
  formats: several sections, inspection-only checks or acceptance journeys.
- [Elicitation](elicitation.md): a choice costly to reverse.
- [Review map](../../implement/references/review-map.md): proof for a PR body; [packet](../../../docs/review-packet.md) for its approver.
