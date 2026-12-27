# What makes a package ready, and the tiers

Read this when `eval validate` lists a package as not ready, or the user
asks about the tier.

## What must hold

- Every scenario of the export is in a package (`scenario`, or `journey`) or
  in `out_of_scope`, bound (`spec_ref`) to the current export.
- Every line of a covered scenario has a gating check whose `then` is the
  line, or is manual with a reason; never both. Every accepted requirement
  has a gating check unless all its scenarios are out of scope or all its
  lines manual.
- `dependencies` lists every outside dependency with its mode and stand-in; a
  live one has `access`, which the user confirms.
- The package is sealed, or declares the `live` dependency that opens it.
- `instruction.md` is the exact input; the environment builds `main` and
  exposes no expected result; `tests/test.sh` is beyond its template.
- The copies `eval sync` writes match; an adapter is named.
- The last `eval check` proved the package as it is: the probe left every
  gating check but a code test `unknown`, every fixture got its expected
  results, and every generated near miss got what it expects. In the full
  tier also: every line without rules has a reviewer's counterexample, and
  each such gating check that asserts absence or belongs to a package with a
  live dependency has a fixture that leaves it `unknown` with the scenario
  run and its evidence missing.
- The project's `.dockerignore` has a `.genesis` line.

## Tiers

`eval validate` gives one tier for the change: `tier: { eligible, reasons,
readiness }`. The light tier needs all of these: no live dependency and no
named model; every package sealed; no kit adapter module that imports a
model SDK or an HTTP client, and no adapter outside the kit; and no package
that passed and failed on the same code, reported model use or lost records
on this machine. The user may confirm the full tier for an eligible change;
the light tier is refused for one that is not (`tier_light_unfit`).
`variability_signals` (SDKs, key and token names, browser state, model and
service hosts) decide nothing.

In the light tier, each line's proof that it can fail (a baseline failure, a
rule's near misses or a reviewer's counterexample) is asked for at
confirmation (`line_unproven`). In the full tier it is asked for before a
package is ready. The accepted run proves a check can pass.

## New project

Packages connect to an entry skeleton: an entry point that does nothing of
the business, and a `.dockerignore` with its `.genesis` line. A baseline
there expects `fail` for everything (`pass` and `any` are refused; a
skeleton that passes gives `baseline_mismatch`) and proves nothing, so each
line needs a rule's near misses or a counterexample. Code written after
`spec new`, the `.dockerignore` line included, is shown to the user
(`code_changed_before_baseline`).

## Limits of this release

- Checks are decided by programs in the package; a change whose every line is
  manual cannot pass a run.
- Sealing is read from the package's files. The adapter runs on the host, and
  an adapter that sends requests without an SDK or HTTP client import is not
  seen.
- The CLI cannot tell that an expectation is faithful to its line; the
  review and the user's confirmation cover that.
