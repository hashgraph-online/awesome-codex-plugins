# Backup and recovery records

Use these optional starters for an existing backup workflow or a backup design the user has selected. Record operating state, planned changes, and outstanding verification separately. Workspace setup can document a workflow and check its navigation. Apply the workspace approval rules to any preview, backup, restore, deletion or schedule change.

Adapt the [template conventions](README.md#template-conventions). Substitute the confirmed workflow name for `{{WORKFLOW_NAME}}` and write the passages marked with `<<...>>` from known facts and approved choices. For a new topic, place the two records as `automation/<topic>/backup.md` and `automation/<topic>/restore.md` and link them from the topic guide. When existing records already own the work, add the relevant sections there and keep their paths and incoming links. Adjust relative links for the saved locations. If one note owns both procedures, use section links within it.

## Backup operating record

```markdown
# Backup operations for {{WORKFLOW_NAME}}

> Keep the approved coverage, operating policy, and verification limits current. Label planned operation **Planned** until activation is verified. Record outstanding checks separately from observed operation. Link to the owning configuration, deployment procedure, and restore procedure. Record actual runs and decisions in dated history.

<<Summarize the purpose, current operating state and latest verification. Identify planned activation and outstanding checks separately from observed operation.>>

## Coverage and copy behavior

<<Identify the source and destination, the owning account or service, the transfer direction, and the trusted way to verify each endpoint. Link to the paths inventory and configuration for their exact selections. List the covered groups and exclusions and explain the consequences of replacements and deletions. Say whether the destination is a current mirror, holds retained recovery points, or both. Record the protection offered by independent copies and any shared failure dependencies. Say which metadata the backup must preserve, what the copy and restore targets support, and any known limits.>>

## Operation and approval

<<Link to the owning procedure for prerequisites, ordinary operation and recovery from interruption. Describe the approved preview, what it inspects, and any effects or limits. Identify the operation, targets and expected deletion or overwrite scope to review before approval. Recheck that identities and scope still match before running a write. Explain how to observe, stop and safely retry a run, and when a new preview or decision is needed.>>

## Schedule and status

<<Record who starts the backup, any approved schedule and its owner, and where completion, warnings, failures and interruptions are reported. Distinguish observed completion from a started or scheduled run. Link to outstanding verification and record only the cadence that has actually been selected.>>

## Retention and recovery

<<Describe which recovery points are retained, what permits retirement and how deletions propagate. Keep backup retention and independent copies explicit. Link to the policy or task that owns any outstanding decision.>>

See the [restore verification procedure](restore.md). Use the [evidence retention rules](../../local/README.md#retention-and-completion-review) for retained receipts and task evidence.
```

## Restore verification procedure

```markdown
# Restore verification for {{WORKFLOW_NAME}}

> Keep the restore procedure and its verification limits current. Link to the owning backup record and record actual results in dated history and any private evidence bundle.

See the [backup operating record](backup.md) for the approved coverage and copy behavior.

## Select the recovery point

<<Identify the files or application data to recover, the source of the copy, the desired time or version, and how to confirm that the selected point contains the needed data. Record known coverage gaps, expected integrity information, access requirements, and any application-specific recovery dependencies.>>

## Restore to an isolated target

Place the restore outside live paths and routine backup or sync targets. Use a fresh private task directory outside any Git worktree or a verified ignored evidence bundle. Confirm the resolved destination and output scope with a verified no-write preview when available. Otherwise, check the planned output mapping read-only before retrieving any data.

<<Record the selected test destination, capacity, ownership and access checks. Link to the approved restore procedure and explain how to preserve the source copy and current originals.>>

## Verify the result

Before reopening restored data or following any link, check that the verification reads and writes stay within the approved test scope. Examine symlink targets and application settings that can reference live paths. Use a literal link check or defer any check whose isolation remains unverified.

<<State the trusted expectations for content and required metadata at the selected point. Check the applicable paths, link types or topology, modes, ownership and other required properties using the approved access. Record what passed, failed or stayed unverified, the sample scope, and any limits of the target or tool. Preserve originals and useful evidence when checks fail.>>

## Handoff and retention

Resolve any gaps in required checks before live replacement. Use the verified isolated result for an approved handoff. For a fresh retrieval, bind it to the exact approved recovery point and verify the retrieved content and required metadata before writing to live paths.

<<Describe the approved live destination, retained original or rollback checkpoint, and follow-up check. Link pending work from the task index. Record the selected point, test scope and actual results in dated history.>>

Include restored test copies and supporting captures in the [evidence retention review](../../local/README.md#retention-and-completion-review).
```
