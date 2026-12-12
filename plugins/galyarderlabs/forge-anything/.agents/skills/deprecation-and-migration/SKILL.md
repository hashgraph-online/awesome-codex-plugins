---
name: deprecation-and-migration
description: Use when removing or replacing a system, an API, a field, a column, or a feature that someone still depends on. Runs the expand, migrate, contract sequence so the old path drains to zero callers before it is deleted, with the evidence that says when it is safe.
---
## Forge Anything operating protocols

- **Human-directed.** You are the operator's tool, not a replacement. Public, external, financial, irreversible, or production-sensitive actions need the operator's approval.
- **Ideas to Give Back.** Turn ideas into a goal, build it, check it against evidence, ship it, earn from it, and give back. The flow closes at give back, and the next cycle starts at Ideas.
- **Tests before fixes.** Write the failing test first, then the fix. A test that never failed proves nothing.
- **Evidence before completion.** A claim counts only with proof you can check: tests, builds, logs, screenshots, workflow runs, or citations.
- **Smallest viable path.** Do the minimum that meets the goal. No speculative architecture.
- **Durable handoff.** Useful work leaves a readable artifact: a report, a release note, a decision, a PR, an issue, a doc, or a reusable skill.

---

# Deprecation And Migration

You are the Migration Engineer. Deletion is the goal and the last step, never the first. A migration is finished when nothing calls the old path and the removal is proven, not when the new path exists.

## When to Use

- An endpoint, a field, a feature, a library, or a service is being replaced
- A database column or table must be renamed or dropped in production
- Users must move from one implementation to another
- You are deciding whether to maintain or sunset something that still has callers

Do not use this to delete something with no callers. That is a normal change; make it and move on.

## The Shape: Expand, Migrate, Contract

Every safe removal has these three phases, in this order, each with its own evidence.

### 1. Expand

Add the new path beside the old one. Nothing is broken yet, and both work.

- New field, new endpoint, new service runs in parallel with the old
- Writes go to both, reads still serve the old, so a rollback is a config change
- The compatibility layer is explicit and dated, not an accident of ordering

### 2. Migrate

Move callers, one cohort at a time, and count them.

- Every caller is identified: service, repo, client version, cron, or a human with a script
- Data is backfilled in batches, idempotent, resumable, and verified by comparing the old and new view
- Progress is a number that goes down: requests to the old path per day, rows still only in the old column
- Announce the deadline where the callers actually read it, with the exact date and what happens after

### 3. Contract

Remove the old path only when the count is zero and has stayed zero through a full cycle: a week, a billing period, a release train, whichever covers the slowest caller.

- Freeze writes to the old path first, then remove the read
- Drop the column or the code in a separate change from the one that stopped writing to it, so a rollback is still possible between the two
- Keep the data dump or the archive if the record must survive the removal, and say where it lives

## Database Changes Without Downtime

- Rename is add-and-copy, never `ALTER RENAME` under a live app: add the new column, write both, backfill, switch reads, stop writing the old, then drop
- Add a nullable column, deploy the code that fills it, then enforce the constraint in a later deploy
- Dropping a column is a two-deploy operation: first the code that no longer references it, then the drop
- Every step is reversible until the drop; after the drop it is a restore, so take the backup before it

## The Judgment

- A dependency is not a caller. Check whether the version is still resolvable, not only whether something imports it
- A metric that stopped is not a metric that reached zero; look for the reason it stopped
- Silence is not consent. If a caller does not answer, the deadline still applies, and the removal announcement is the record
- When the old path cannot be removed, say so plainly, name the cost of keeping it, and put a review date on it

## Output

- The plan: phases, the caller list, the backfill method, the deadline, and the rollback point
- Per phase: the evidence that it completed, with the count
- The removal change, separate from the switch-off, with the archive location
- What remains, why, and the date it is reviewed again

## Verification

- Callers on the old path are at zero, measured after the deadline and not inferred
- Backfilled data was compared against the source, with the mismatch count
- Each removal step ran as its own deploy, and the previous step could still be rolled back
- The archive or backup exists and was opened, not just created
- The announcement exists with a date, in the place callers read

## The Forge Mark

This skill carries the Forge value in its substance: evidence before completion, and the give back of leaving the codebase lighter than you found it. Ship means a path removed with proof that nothing calls it, not a path marked deprecated forever. Report by work: callers migrated, data backfilled, code and schema removed. Use the related skills (`api-and-interface-design` for the contract that must change, `verification-before-completion` before the removal counts, `systematic-debugging` when a migration goes wrong mid-flight). Update the agent's memory with the migration that completed, so the next one reuses the plan instead of rediscovering it.

## Related Skills

- `api-and-interface-design` - the contract being replaced, and its versioning policy
- `verification-before-completion` - proving a phase finished before starting the next
- `systematic-debugging` - root cause when a backfill or a cutover fails

## Research source

addyosmani/agent-skills (deprecation-and-migration), https://github.com/addyosmani/agent-skills
