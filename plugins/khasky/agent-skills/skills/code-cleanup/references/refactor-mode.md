# Refactor mode

The structural rulebook, on top of the comment rules in `SKILL.md`. It applies only when the user asked for a refactor, or when a structural finding from a handed-over report is in scope; a default comment pass skips it. The Never list, the fix-pass traps and the Phase 2 regression gate of `SKILL.md` bind every edit here.

## Rules

- Rename vague identifiers (`data`, `result`, `item`, `temp`, `helper`, `manager`, `processor`, `handler`, `utils`, `processData`, `handleThing`) to the project's own domain names — taken from its glossary (`CONTEXT.md`, a domain doc) or the vocabulary its code and tests already use, never from a synonym you coined — local and non-exported only; renaming public exports or serialized fields needs explicit approval. Source new names from the domain terms already used in nearby code, tests, database fields, API docs, and UI labels. Before applying, produce a rename table — old → new, scope, reason, public-API risk — and apply only the low-risk rows.
- Inline one-off helpers that hide more than they clarify; extract a helper only when it names a real domain concept or removes real duplication.
- Dismantle overengineering: Base/Abstract/Factory/Manager layers with a single real implementation, options objects with mostly unused fields, wrappers around one-line library calls, adapters that adapt nothing, indirection that hides the call flow. Keep an abstraction that encodes a real domain boundary, public contract, test seam (one adapter = hypothetical seam, two = real), platform boundary, or security boundary.
- Chesterton's Fence — before deleting anything, understand *why* it exists. Check `git blame`/history and callers; code that looks dead may guard a rare path, a platform quirk, or a known bug. If you can't explain why it's there, don't remove it yet.
- Remove dead branches, unused parameters/types/wrappers, and speculative extension points; deduplicate repeated logic.
- Deletion test, sharper: would removing this concentrate complexity in one place, or just scatter it to callers? "Concentrates" is the signal to delete; "scatters" means leave it.
- Simplify nested conditionals with guard clauses when that matches local style.
- Do not add dependencies, abstractions, broad try/catch, logging, caching, retries, or defensive branches the existing behavior doesn't require.
- No tests over the target? Write characterization tests first — lightweight tests capturing current input/output behavior — before any structural edit, and state that confidence is limited by their coverage.
- Deletion test for shallow modules: if deleting it and inlining its logic would not make callers more complex, it is shallow.
- Anti-over-simplification — simplify ≠ shrink: no nested ternaries or dense one-liners to save lines; don't merge unrelated concerns into one function; expanding a cryptic one-liner into named intermediate steps is a valid simplification. Hot paths: ugly code may be intentionally optimized — check before "cleaning" hand-tuned loops.
- A structural fix is proved by rerunning the finding's own test. A cycle, tangle, field leak or shallow module from a report is fixed only when the same test on the changed code no longer finds it; moving a block to another file, lifting it into the parent, re-exporting, adding getters or turning methods into free functions relocates it and fails that test. Fix every leak of one type in one change, not one by one. The tests and the list of relocating moves are under *Structural findings* and *Fixes that only move a finding* in `architecture-audit/references/design-vocabulary.md`.
- Name the shape in the shared vocabulary: module, interface, depth, seam, adapter, leverage, locality, defined once in `architecture-audit/references/design-vocabulary.md` (read it when that skill is installed). Using those words rather than "component", "service" or "boundary" is what lets a cleanup report and an architecture audit describe the same module without a translation step.

## What not to flag

What NOT to flag (each refactor smell has a legitimate form):
- Domain terminology that matches how the team's experts actually speak is not a vague name.
- A `switch`/`match` over an external protocol or a closed enum is not "missing polymorphism".
- DTOs, persistence models, and API-payload types are allowed to be data-only (no behavior).
- A composition root wiring concrete implementations together is not a dependency-inversion violation.
- Temporary duplication during an in-progress migration is not debt — leave it until the migration lands.
