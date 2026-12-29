---
name: workflow-start
description: Use for explicit spec-superflow work, delivery checks or recovery.
---

# Workflow Start

Honor design-only and review-only scope. Implement and verify bounded fixes with no workflow files or commands unless protected. Load specialists only for concrete gaps.

Check authority separately for delegation, Git writes, publication and external effects. Require formal review for sensitive permissions, funds, risky migrations, irreversible changes or major public contracts. Before approval or baseline capture consult `SSF runtime asset read templates/v3.md` unless current.

For complex work or handoff reuse the checklist or initialize once with `SSF init changes/<name> --tasks`. Keep one tasks.md checkbox per outcome including secondary deliverables, acceptance references and proof links. Update progress and `## Handoff` in place with decisions, limits, failures, receipts and next action.

On takeover or lost context run `SSF resume <dir> --json` once for managed work. Inspect gaps even on error. Fetch only missing evidence. Reconcile scope, authority, code and effects. Restore omissions, reopen stale checks and never replay uncertain effects.

Verify original requirements. Reuse valid evidence. If critical assertions or fixtures change, replay original cases on new code in isolation or report the gap. For test design gaps see `SSF runtime asset read templates/writing-good-tests.md`. At managed delivery run `SSF workflow check <dir> --json` once unless current. Report failures and unverified scope. Delivery grants no merge or release permission.

Use `node "<plugin-root>/scripts/spec-superflow.mjs"` for `SSF`. The plugin root is two levels above this file.
