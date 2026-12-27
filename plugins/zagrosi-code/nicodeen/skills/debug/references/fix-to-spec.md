# Tie the fix to the spec

Once the cause is proven, and before planning the fix, decide where the bug
lives:

- **The code broke a requirement.** The fix restores it; name that `REQ-*`.
- **The spec had a gap.** No requirement covers the behavior; add one with a
  [spec delta](#spec-deltas).
- **The requirement itself was wrong.** Correct it with a
  [spec delta](#spec-deltas). Ask the user first when the correction changes
  intended behavior.

## One section, no separate plan

With an active plan, fix through the section that owns the behavior, updating
its ownership and acceptance first; when no section owns it, add one through
[Plan](../../plan/SKILL.md). A
[Direct](../../implement/references/direct.md) record fixes through its
own stages. Otherwise keep the fix small: one section and no separate plan file.
Run `plan-setup --file "{planning_dir}/spec.md"` on the case's report, and keep
its single section as the
[canonical plan](../../plan/references/plan-format.md#one-section),
without `codex-plan.md` or a separate review file. Title its Contract
requirement with the broken requirement's ID, such as `### REQ-003`, or a new ID
for a gap, and name the spec that ID comes from in its evidence. Map it with
Behavior, Expected and the regression check as Command; the record path and
cause are its evidence too. Review the section once against the record, run the
plan postflight, then [Implement](../../implement/SKILL.md).

A Direct record keeps no requirements, so its fixes take no `--req`, and neither
do a state-first plan's when its `plan.md` and brief name no `REQ-*` IDs.

## Red, then green

Run each `debug-record` below with the symptom's `--planning-dir` and
`--target-dir`, and describe what each run showed. Captures spend the plan's
[verification allowance](../../implement/references/verification.md#allowance);
pass `--allowance-seconds TOTAL` only when the user sets one. A symptom or fix
the allowance cut short is refused with that reason; evidence it cut short, and
a symptom or evidence run that could not observe the tree, are kept with a
`warnings` entry. A fix needs its tree, so it is refused until the tree can be
observed, and a reproduction or pass whose tree could not be observed carries
none.

1. Write a regression check that fails for this cause, and capture it failing:
   `debug-record --evidence "{what it shows}" -- {check}`. A symptom whose
   reproduction is the check already holds its red run. When a section of an
   ordinary plan owns the check, activate it with `implement-setup --section`,
   then capture it failing with `implement-verify --section`; a state-first
   plan saves `implement-progress --stage red`.
2. Fix at the source.
3. Unless the check is the reproduction, capture the reproduction again after
   the last change, so it runs on the tree the check will see:
   `debug-record --evidence "{what it shows}" -- {reproduction}`.
4. Record `debug-record --fix "{change}" --req REQ-003 -- {check}`, adding
   `--spec-delta` when a delta changed or added REQ-003. It passes only when
   the check and that reproduction run both pass. nicodeen refuses a check not
   captured failing in this case and directory since any passing fix, a tree
   unchanged since its latest failing run (a failed fix's included), a
   reproduction not captured on the check's tree since then, and a requirement
   the plan lacks or whose contract does not hold. The tree is the target's
   code: plan and spec edits are no change. Once a fix failed on this tree, a
   change outside it, such as rebuilt ignored output, needs the check captured
   passing here as `--evidence` since its last failing run; the fix names that
   run as `seen_passing` and warns, since a flaky check can pass by chance.
5. Finish through Implement. `traceability` lists each fix under its
   requirement and flags a fix whose requirement has gone.

## Spec deltas

For a gap or a wrong requirement, append a bullet under `## Spec deltas`, kept
last in the spec, which for a state-first plan is its brief; never rewrite
earlier lines:

```markdown
## Spec deltas

- REQ-003 changed: a coupon applies once per cart, not per line. Debug S1.
- REQ-009 added: an expired coupon is refused at checkout. Debug S2.
```

Name the requirement when the spec's requirements carry IDs, first on its
bullet; wrapped lines, nested bullets, later IDs and lines outside a bullet are
references. When the contract assigns them instead, write `Changed:` or
`Added:` without an ID, and cover the new lines, heading included, with Source
ranges: extend a changed requirement's range to its delta bullet, or point an
added one at the heading through its bullet. Map an added requirement in the
contract before its fix, then record the fix with `--spec-delta`; nicodeen
refuses it without the delta bullet, and `traceability` flags a fix that held,
with no later fix in its case, whose delta disappears. A delta changes the
plan's inputs: review and record again every recorded section whose contract
reads the new lines, which for the heading or a line without an ID is every
section, with fresh receipts. In a team-prepared plan, commit the changed
shared spec and prepare again, as
[team coordination](../../nicodeen/references/collaboration.md) describes.
Leave an earlier plan's spec as it is: its contract would no longer hold.
