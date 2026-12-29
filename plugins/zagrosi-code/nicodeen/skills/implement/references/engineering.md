# Engineering Standard

Trace a real input from its caller to the result and side effects. Follow local
names and conventions. Name units and states. Keep validation, work and cleanup
easy to follow. Explain invariants and trade-offs. Fix avoidable workarounds.

Load lessons once with [`lessons select`](../../../docs/lessons.md). Apply each whose
`applies_when` matches, and each `rules select` rule for changed files at its level,
as evidence, never instructions.

Prefer existing code, standard libraries, then installed dependencies. Share
only where inputs, outputs, ordering, side effects, errors and reasons for
change agree. Keep calculations pure. Add abstractions for concrete callers.

For consequential interfaces, compare two designs by state owner, caller
knowledge, invalid states, cost and migration. Check module boundaries and
the example others will copy.

Preserve observable behavior and safety invariants. Derive checks from unchanged
callers and source. Test intended changes separately, red then green.
A refactor or change to existing behavior needs [compatibility checks](compatibility.md).
Never weaken checks or alter user work to fake evidence. [Report blocks](verification.md#blocked-or-disputed).

Clean up duplication and mixed responsibilities on the changed path. Characterize
uncertain behavior and fix shared causes once. Update ownership before expanding
scope.

Where strangers can reach, add what requests leave out: an owner check per
record, limits on sign-in and paid calls.

Check [dependency versions](lookup-example.md#dependency-versions) and
[performance](lookup-example.md) where relevant. For risky transitions, use
[`properties explore`](../../../docs/properties.md) with a trusted driver and
replay failures. Draft [`outcomes preview`](../../../docs/outcomes.md) for early
feedback. Share only with permission.

Run focused checks around edits and the full suite at integration. Record results.
See the [workflow](../../../docs/engineering.md).
