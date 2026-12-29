---
name: change-readiness
description: Check the completeness of a scoped change review before separately authorized software implementation or release.
---
# Change readiness review

This is an advisory hold/completeness check, not an execution harness, policy enforcement mechanism, authorization grant, or substitute for the applicable domain gates. Use it after an independent Roundtable review; do not make changes during the meeting.

1. Establish exact outcome, scope, non-goals, repository/environment, preexisting changes and approved operation. Record unresolved ambiguity and stop implementation on unclear scope, unexpected diffs or unknown approvals. Do not clean up unrelated work.
2. Confirm version-matched authoritative evidence. Reuse scope, security, database, performance, design and other applicable gates. For tests record expected versus observed results, environment and version, independent review, unavailable checks and reproducible acceptance criteria. Proposed checks remain proposed.
3. For applicable release changes, record recovery mechanism, safe migration stages, rollback/recovery criteria and explicit release approval boundaries. For applicable UX changes, distinguish pending, confirmed, failed and unknown outcomes; preserve entered values when appropriate, keyboard access, semantic controls and meaningful feedback. A retry must not duplicate an unknown prior write.
4. Redact secrets, logs and identifiable data; never copy private instructions, local inventories or real project artifacts into a public report. When a write was attempted without durable confirmation, independently verify exact outcome before any separately authorized retry. Mark missing evidence unknown.
5. Produce sanitized evidence JSON matching [example.json](example.json). Every core check is required; only `rollback_release` and `ux_accessibility` permit `not_applicable` with an explicit reason. Use `pass` only when the relevant evidence/decision is actually supplied, not to suppress a blocker. Use `hold` for known blockers and `unknown` for incomplete evidence.

Run from this skill directory: `python3 scripts/check-review.py < sanitized-review.json`. It reads bounded JSON from stdin only, rejects unexpected fields and prints fixed check names—not input content. Exit 0: checklist complete, not verification or approval. Exit 10: HOLD. Exit 2: incomplete/invalid. No file/project/network operations or execution beyond the checker.

Never treat a pass as permission: separate human approval, applicable policies, independent review and actual verification still govern changes. See docs/safe-workflows.md in the source kit.

## Project integrity during fixes and features

For each authorized bug fix, refactor or feature, record the baseline diff (including existing staged, unstaged and untracked work), approved paths, architecture/dependency boundaries and affected behavior contracts before implementation. Preserve unrelated files and user work; do not reset, reformat broadly, delete, or alter unrelated features. Keep API/schema/data invariants, state and accessibility, security, performance and compatibility unless an explicit approved contract change specifies migration, consumers and rollback. Trace callers and dependencies; choose the smallest coherent change and an isolated authorized worktree when applicable. Verify the change with a targeted reproducer or feature acceptance test plus affected integration and regression tests; compare the actual diff against the baseline and approved paths, keeping preexisting changes separate. If unexpected edits, missing evidence, changed contracts, failing tests or unresolved regressions remain, HOLD; describe the blocker and obtain separate approval before expanding scope. Never hide regressions or claim completion from an unrun test. This is review and verification guidance, not automatic enforcement or permission to edit/deploy.

For an approved implementation, distinguish a scope-only pass from a verified behavior contract. Use the scope-gate private before/after evidence when available; preserve preexisting dirty/staged changes and report unavailable evidence or off-scope drift as unresolved, never auto-fix it.
