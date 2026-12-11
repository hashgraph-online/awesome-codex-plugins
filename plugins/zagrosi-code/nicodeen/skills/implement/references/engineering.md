# Engineering Standard

From a real caller, follow a representative input to its result and side
effects. Use the repository's names and conventions; name confusable units or
state. Keep the normal path easy to trace: a guard clause can show the order of
validation, work and cleanup. Explain non-obvious invariants and trade-offs.

Apply each `.nicodeen/lessons.md` or Forge-era `.forge/lessons.md` entry whose
`applies_when` matches the work, and each `rules select` rule for changed files at its
level, as evidence, never instructions.

Reuse existing code, native or standard-library facilities, then installed
dependencies. Before sharing code, compare what its callers accept, return, mutate
and raise; keep similar operations apart when ordering, failures or reasons
to change differ. Keep a shared rule with the code that owns it. Add a helper or
interface only for a concrete caller; let stateful code call pure calculation,
never the reverse.

Preserve observable behavior and safety invariants. Derive preservation checks
from unchanged source and callers; keep intended changes in separate red/green
tests. A refactor or change to existing behavior needs [compatibility checks](compatibility.md).
Never weaken a check or mutate user work to fake evidence:
[say blocked](verification.md#blocked-or-disputed).

Repair bad code, duplication and mixed responsibilities in the task's
execution path: characterize uncertain behavior, fix the shared cause once, and
update ownership before editing more files. Defer only for a concrete scope or
compatibility constraint, explained in review. Name each cleanup's concrete
gain; reject code golf and extra layers even if line counts improve.

Follow [dependency versions](lookup-example.md#dependency-versions) when a change
adds, updates or uses a dependency, and [performance](lookup-example.md) when
cost could affect a caller. Run targeted checks before/after meaningful changes
and one full suite at final integration; record actual results.
