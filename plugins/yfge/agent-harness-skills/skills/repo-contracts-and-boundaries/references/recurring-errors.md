# Prevent a repeated mistake

Group corrections by the invariant they broke. Look for separate changes, reversions or incidents. Two comments about one patch count once. Keep the triggering input, observed failure, correct outcome and a redacted evidence reference. A single critical incident can warrant an immediate test even without a repeated pattern.

Prefer one owner or an unrepresentable invalid state, then an existing type check or lint, then a behavior test. Use prose for remaining judgment calls. In read-only work propose the smallest change and a reproducer. Never infer permission to edit the target, loosen checks or enable CI.

## A literal rule

When the mistake has a stable text signature, turn the incident records into a rule like this one. Save it in the approved check location. The file is the executable policy input. The interpreter contains no repository-specific rules.

```json
{
  "id": "supported-import",
  "pattern": "src/*.py",
  "forbid": "from legacy import",
  "hint": "Import the supported API from shared instead.",
  "examples": [
    {"source":"review-10","bad":"from legacy import read","good":"from shared import read"},
    {"source":"revert-31","bad":"from legacy import write","good":"from shared import write"}
  ]
}
```

Use one of `forbid` or `require` per rule. Each checks the whole file for a case-sensitive substring. Patterns use Python fnmatch on normalized relative paths, where * can also match slashes. Comments and quoted strings count. For semantic checks, generate a native analyzer or an assertion against the observable outcome instead.

From the target checkout, set GUARD to this skill's `scripts/guard.py` and provide regular files explicitly.

```sh
python3 "$GUARD" rule.json replay
python3 "$GUARD" rule.json check src/reader.py src/writer.py
```

Replay rejects repeated sources, missed violations and false positives. Check replays first, then reports the first offending line in each matching file or a missing marker. Exit 0 means calibration or a clean scan, 1 means violations, 2 means invalid data, missing input or no coverage. The report covers only listed matching files and cannot establish that references are genuine.

## Derive a candidate automatically

For incidents sharing one identical offending line, omit the predicate. The following input demonstrates the narrower derivation mode.

```json
{
  "id": "import-path",
  "pattern": "src/*.py",
  "hint": "Use the shared module.",
  "examples": [
    {"source":"change-14","bad":"import legacy\nread()","good":"import shared\nread()"},
    {"source":"change-21","bad":"import legacy\nwrite()","good":"import shared\nwrite()"}
  ]
}
```

Run `python3 "$GUARD" incidents.json derive`. It trims blank space, intersects whole nonempty lines from the violations, removes any appearing in a valid control, then replays the unique remaining substring. It prints a proposed rule on stdout. Save a successful result separately and review its specificity. No unique line means no automatic proposal. Use an explicit invariant or a behavioral test for that case. Never infer a general ban solely from a coincidental line of context.

## Promotion

Inspect a held-out case before adoption. Compare with a fixed baseline to distinguish historical violations. When authorized, use the same checker in local and CI paths. Verify that the new violation fails for the intended reason and its fix passes. Store the rule ID, owner, enforcement entrypoint and references to both runs. Leave runtime, permission and operational safeguards in place until effective enforcement has been verified. Retire redundant reminders only within the requested scope.
