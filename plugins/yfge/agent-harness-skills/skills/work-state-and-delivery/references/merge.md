# Bounded local integration

Ordinary batches end at human handoff. Use this optional fast-forward only for an explicitly authorized, trusted, local bare integration repository with no attached checkouts. It advances a single local branch to the reviewed commit. It creates no commits and never contacts a remote. Use the host's protected review and merge process for a remote request. Preserve required reviews, checks, hooks and branch rules. A local result says nothing about remote acceptance.

## Approval and evidence

The operator controls the immutable [routing policy](dispatch.md) and its digest outside the working directory. Keep the candidate and worker processes unable to edit that policy or the trusted coordinator. The live snapshot is independently metered and short lived. Withdraw authorization by stopping the coordinator and revoking its write access. Do not run the writer in a worker-controlled environment. A file alone cannot confer authority.

Only when the operator has approved the exact scope, replace `merge: null` in the policy with a record like the one below. These illustrative strings have to be replaced with observed values.

```json
{
  "action":"local-fast-forward",
  "repo":"absolute canonical path to the bare integration repository",
  "source":"reviewed",
  "target":"integration",
  "base":"full current target commit ID",
  "head":"full reviewed source commit ID",
  "paths":["src/order.py","tests/test_order.py"],
  "task":"final-review",
  "reviewer":"independent-reviewer",
  "units":1
}
```

Use an isolated repository with trusted local configuration and hooks. Inspect the history, file modes and actual diff. Include both old and new names of a move. The exact set of changed paths must match in the net diff and across the incoming history, including submodule pointers and reverted changes. Pin the author and review identities outside worker control. The named reviewer must have independently verified the final commit, including the real integration checks, and own no task in the batch. Do not equate a model alias with a separate reviewer. Establish a fresh, approved plan for any changed candidate.

## Preview and execution

Set `tools` to the skill's scripts directory. From the run parent use the operator's policy digest, the separately retained live digest and the current batch base. The batch base identifies all inputs and can differ from the target commit ID.

```sh
python3 "$tools/merge.py" run policy.json live.json --base "$current_base" --heads heads.json \
  --policy-sha256 "$policy_pin" --live-sha256 "$live_pin"
```

Only a successful `preview` with matching branches, revisions and scoped paths is eligible. For an unattended operation explicitly covered by the operator's grant, the trusted coordinator may repeat the same command with `--apply` while authorization is current. Recheck policy, budget and evidence. Stop if any input has changed since preview. Before changing a ref the tool exclusively creates `merge-attempt.json` in the run directory. This spends the approval even on interruption or failure. Keep that directory under one coordinator, prevent rollback or duplication and never clear the marker to retry. Across multiple hosts or restored backups the operator needs an external single-use register. The transaction checks the old IDs of both branches. Verify the resulting target independently and retain the decision, proof references and cost. Resolve an interrupted run by reading the current target before any retry. Never force an update or automatically undo another change.

Exit 0 reports `preview` or `merged`. Exit 2 refuses missing approval, expired time, stale evidence, incomplete accounting, a non-fast-forward or a mismatched repository. If a repository check fails, inspect it locally before any new authorization.
