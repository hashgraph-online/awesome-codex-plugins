# Tie the fix to the spec

Once the cause is proven, and before planning the fix, decide where the bug lives:

- **The code broke a requirement.** The fix restores it; name that `REQ-*`.
- **The spec had a gap.** Add a requirement with a [spec delta](#spec-deltas).
- **The requirement was wrong.** Correct it with a [spec delta](#spec-deltas). Ask the user first when that
  changes intended behavior.

## One section, no separate plan

With an active plan, fix through the section that owns the behavior, updating its ownership and acceptance
first. When no section owns it, add one through [Plan](../../plan/SKILL.md). A
[Direct](../../implement/references/direct.md) record fixes through its own stages.

Otherwise run `plan-setup --file "{planning_dir}/spec.md"` on the case's report and keep its single section as
the [canonical plan](../../plan/references/plan-format.md#one-section). Title its Contract requirement with the
broken requirement's ID, such as `### REQ-003`, or a new ID for a gap, and name the spec that ID comes from in
its evidence, with the record path and cause. Map it with Behavior, Expected and the regression check as
Command. Review the section once against the record, run the plan postflight, then
[Implement](../../implement/SKILL.md).

A Direct record's fixes take no `--req`, and neither do a state-first plan's when its `plan.md` and brief name
no `REQ-*` IDs.

## Red, then green

Run each `debug-record` below with the symptom's `--planning-dir` and `--target-dir`, and describe what each run
showed. Captures spend the plan's
[verification allowance](../../implement/references/verification.md#allowance); pass `--allowance-seconds TOTAL`
only when the user sets one.

1. Write a regression check that fails for this cause, and capture it failing:
   `debug-record --evidence "{what it shows}" -- {check}`. A symptom whose reproduction is the check already
   holds its red run. When a section of an ordinary plan owns the check, activate it with
   `implement-setup --section`, then capture it failing with `implement-verify --section`; a state-first plan
   saves `implement-progress --stage red`.
2. Fix at the source.
3. Unless the check is the reproduction, capture the reproduction again after the last change, so it runs on the
   tree the check will see: `debug-record --evidence "{what it shows}" -- {reproduction}`.
4. Record `debug-record --fix "{change}" --req REQ-003 -- {check}`, adding `--spec-delta` when a delta changed
   or added REQ-003.
5. Finish through Implement. `traceability` lists each fix under its requirement and flags one whose requirement
   has gone.

A fix passes only when the check and that reproduction both pass. nicodeen refuses:

- a check not captured failing in this case and directory since any passing fix;
- a tree unchanged since the check's latest failing run, a failed fix's included. The tree is the target's code:
  plan and spec edits are no change;
- a reproduction not captured on the check's tree since then, or a tree that can't be observed;
- a requirement the plan lacks or whose contract does not hold.

After a failed fix, a change outside the tree, such as rebuilt ignored output, needs the check captured passing
as `--evidence` first. The fix names that run as `seen_passing` and warns, since a flaky check can pass by
chance.

## Spec deltas

Append a bullet under `## Spec deltas`, kept last in the spec, which for a state-first plan is its brief; never
rewrite earlier lines:

```markdown
## Spec deltas

- REQ-003 changed: a coupon applies once per cart, not per line. Debug S1.
- REQ-009 added: an expired coupon is refused at checkout. Debug S2.
```

- When the spec's requirements carry IDs, put the ID first on its bullet. When the contract assigns them, write
  `Changed:` or `Added:` without one, and cover the new lines, heading included, with Source ranges: extend a
  changed requirement's range to its bullet, or point an added one at the heading through its bullet.
- Map an added requirement in the contract before its fix, then record the fix with `--spec-delta`.
  `traceability` flags a held fix whose delta disappears.
- A delta changes the plan's inputs: review and record again, with fresh receipts, every recorded section whose
  contract reads the new lines, which for the heading or a line without an ID is every section. In a
  team-prepared plan, commit the changed spec and prepare again, as
  [team coordination](../../nicodeen/references/collaboration.md) describes.
- Leave an earlier plan's spec as it is: its contract would no longer hold.
