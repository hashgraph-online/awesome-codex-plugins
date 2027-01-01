# Checking a retry invariant with TLA+ and Lean 4

Two workers retry the same logical request. Each reads whether the effect already exists. Both can observe an empty result before either writes. The safety claim is that this key has at most one effect. If both workers finish, it should have exactly one.

## Run the example

Use locally trusted Java, TLC and Lean 4 installations. Set `TLC_JAR` to the absolute path of the tools JAR and `LEAN` to the actual compiler executable. Run from the skill directory. If Java is outside the standard system path, add `--java` with its absolute path.

```sh
python3 scripts/formal.py --tlc-jar "$TLC_JAR" --lean "$LEAN"
```

The command checks only the bundled files in `references/formal/` in a temporary directory. It neither installs dependencies nor loads project build files. It gives each invocation 60 seconds. Preserve the JSON with the exact tool versions and the source snapshot. The JSON includes file digests, tool output and exit codes. Inspect the trace and each result before citing it.

| Result | What to inspect |
| --- | --- |
| `counterexample` | `Broken.cfg` permits two reads followed by two unconditional writes. TLC must show `AtMostOnce` failing with `effects = 2`. A syntax error provides no counterexample. |
| `checked` | `Atomic.cfg` rechecks and applies together in `Commit`. Expect nine distinct states, four without an effect and five with one. Inspect both invariants for the two workers in `Retry.tla`. |
| `proved` | `Retry.lean` removes reads and projects each pending commit to `claim`. Induction shows that starting at zero, any positive number of these atomic attempts gives exactly one effect. Check the theorem and its printed axiom dependencies. |

Exit 0 requires all three observations. Exit 1 leaves an observation unconfirmed, including unfamiliar output formats. Exit 2 indicates a missing input, launch error, timeout or invalid invocation. Missing tools or a failed control leave the corresponding claim open.

## Apply this to a change

1. Freeze one invariant, the key scope, the implementation revision, initial state and permitted transitions. Map a read, claim, durable effect and acknowledgement to concrete implementation steps. Record any atomicity or persistence assumption.
2. In an authorized isolated workspace, adapt a copy of the example. Keep a failing control that removes the proposed protection. Recheck both configurations against the same invariant. Include a path that actually completes the operation. Preserve bounds, state counts and the shortest observed counterexample.
3. State what the Lean model projects away. Show why the concrete steps preserve that projection. Check the revised theorem with Lean and inspect `#print axioms`. A proof with an admitted goal or unreviewed assumptions leaves that obligation open. Review executable code in model files before running it.
4. Replay the failing schedule against the baseline and candidate implementations. Pause both workers after reading. Release both and count durable effects for the same key. Then verify an unrelated key still succeeds. Attach separate observations, commands, revisions and unresolved gaps.

This model treats the claim and effect as one atomic operation. If an implementation can crash between them, split that step and model recovery before drawing a conclusion. The finite search covers two workers. The induction covers the projected sequence of atomic attempts. Neither establishes fairness, crash recovery, implementation equivalence or permission to release.
