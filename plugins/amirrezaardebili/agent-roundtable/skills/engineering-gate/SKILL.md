---
name: engineering-gate
description: Review backend, frontend, API, architecture, database, queues and code correctness.
---

# engineering-gate

Identify boundaries and invariants. Trace inputs through validation/auth, services, persistence and output. Consider migration and rollback, caching, concurrency, retries, API compatibility and reproducibility. Prefer test-first changes after approval. Record exact test output and failures; no passing claim without evidence.

For engineering decisions verify actual framework, runtime and dependency versions, support status and applicable official standards from authorized evidence. Identify correctness invariants and testability before optimization. Consider measured bottlenecks, explicit performance budgets, alternatives, compatibility, security, privacy, accessibility, reliability, resource costs and operational complexity. Apply performance-gate for a reproducible baseline and acceptance plan; avoid unnecessary upgrades and premature optimization. Mark unknown or unmeasured claims, and stop before implementation without approval.

## Project integrity during fixes and features

For each authorized bug fix, refactor or feature, record the baseline diff (including existing staged, unstaged and untracked work), approved paths, architecture/dependency boundaries and affected behavior contracts before implementation. Preserve unrelated files and user work; do not reset, reformat broadly, delete, or alter unrelated features. Keep API/schema/data invariants, state and accessibility, security, performance and compatibility unless an explicit approved contract change specifies migration, consumers and rollback. Trace callers and dependencies; choose the smallest coherent change and an isolated authorized worktree when applicable. Verify the change with a targeted reproducer or feature acceptance test plus affected integration and regression tests; compare the actual diff against the baseline and approved paths, keeping preexisting changes separate. If unexpected edits, missing evidence, changed contracts, failing tests or unresolved regressions remain, HOLD; describe the blocker and obtain separate approval before expanding scope. Never hide regressions or claim completion from an unrun test. This is review and verification guidance, not automatic enforcement or permission to edit/deploy.

When authorized before work, use scope-gate's optional private dirty-worktree comparison for already-dirty files; path-only diff scope cannot prove existing bytes stayed unchanged. Select applicable local quality tools and native tests, with explicit limitations; missing/unsafe baseline is INCOMPLETE, observed off-scope drift is HOLD.
