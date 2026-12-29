---
name: spec-writer
description: Use for explicit spec-superflow requests for architecture, behavior specifications or consequential technical choices.
---

# Spec Writer

Start with callers, project constraints and failure modes. Choose the simplest applicable domain practices. A threshold may need only configuration. For independently varying algorithms, check existing extension points. Explain which assumption would change the choice and how to verify it. Check high-risk or version-sensitive facts against primary sources. Seek further expertise or run a bounded experiment only when it can change the decision.

Reuse project documents and stable references. Use spec.md for durable scope and observable acceptance. For important architecture decisions write design.md or update the requested ADR. Cover ownership, data flow, failure, rollout, rollback and proof. Only if design gaps remain consult `SSF runtime asset read templates/architecture.md`. Stop at design when requested.

For complex handoff link outcomes in tasks.md. Keep progress outside approved scope. For formal approval or baseline capture consult `SSF runtime asset read templates/v3.md` unless current. Use `SSF runtime asset read templates/spec.md` only for structured Delta work. Approval, implementation and publication require distinct authority.

Use `node "<plugin-root>/scripts/spec-superflow.mjs"` for `SSF`. The plugin root is two levels above this file.
