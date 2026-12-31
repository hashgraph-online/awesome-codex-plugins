# Change impact and verification upkeep

## Trace a change

For a review, freeze each repository's base and candidate, including uncommitted changes. Include added, deleted and both sides of renamed paths. Look beyond imports to persisted data, events, cached state, permissions, retries, consumers on older releases, cleanup and rollback. Trace each plausible failure from the change to an observable effect. Select the one or two assumptions that would invalidate the delivery if false. Spell out a counterexample and what would disprove it. State the limit of source-only evidence.

Prefer an existing feature inventory. For a small repository, map stable feature IDs to workspace-relative source anchors, a verification entrypoint, dependencies, the actual user path and an observable claim. An example for two independently released components follows.

```json
{
  "ordering": {
    "sources": ["core/order.py"], "driver": "core/check_order.py",
    "surface": "public API", "claim": "Equal keys retain insertion order."
  },
  "export": {
    "sources": ["tools/export.py"], "driver": "tools/check_export.py",
    "depends": ["ordering"], "surface": "export command",
    "claim": "Repeated keys keep the same order in the saved output."
  }
}
```

Set TOOL to the absolute path of this skill's `scripts/coverage.py` (Python 3.11+). Use a common root for multiple checkouts. This tool only reads files. It expects exact paths and never executes a driver.

```sh
python3 "$TOOL" map.json --root . --changed core/order.py
python3 "$TOOL" map.json --root . --all > inventory.json
python3 "$TOOL" map.json --root . --all --baseline last-verified.json
```

Repeat `--changed` per path. Read `via` for a shortest dependency chain to each affected feature. The command above selects both ordering and export. Unmapped paths, deleted files or missing drivers need investigation. A path that is out of scope needs a reason. Check real consumers for missing edges. The graph only describes declared dependencies.

An inventory fingerprints the map entries and file contents. A baseline comparison returns changed, added and removed IDs in `drift` and surviving downstream checks in `recheck`. Exit 0 indicates no recorded gaps in this scan, 1 indicates gaps or drift, 2 indicates unusable input. A clean inventory gives no behavioral verdict. A removed feature still needs review even when no downstream checks remain.

## Maintain verification

Run a focused check on contract or driver changes. For a periodic audit, use an existing maintenance schedule or the requested cadence. Compare the complete inventory to the last reviewed copy. Reconcile recent additions, moves and removals against real entrypoints and the release list, including features with no map row. For each feature do the following within the allowed environment.

1. Verify the launched instance, build identity, usable initial state, dependencies and isolation. If the environment is unavailable, record the blocker and continue independent checks.
2. Drive the original user path. Capture the action, observed value, side effect and evidence pointer with the snapshot ID. Exercise a negative control. A check that stays green on a known failure needs repair.
3. Compare baseline and candidate under the same conditions. Separate broken checks, pre-existing failures, product regressions and blocked or missing evidence. Do not adapt expected behavior to a failure. Stop a shared session after an unexpected outcome until it is healthy again.
4. Restore the test state and verify restoration without discarding evidence. Record incomplete cleanup as open. Retain the old baseline until a reviewer confirms intended changes and reruns affected paths. For a full maintenance pass exercise each feature even when hashes match.

Report the feature, dependency path, claim, baseline and candidate evidence, restoration, verdict and remaining gaps. In an audit, leave the product, checks and schedules untouched. For a maintenance change, repair only authorized verification resources, then rerun the failed case and its control. Escalate product defects separately.
