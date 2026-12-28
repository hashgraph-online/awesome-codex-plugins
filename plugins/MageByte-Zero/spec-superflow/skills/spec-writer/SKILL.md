---
name: spec-writer
description: Create or refine spec-superflow planning artifacts. Invoke when the change is understood well enough to write proposal.md, specs/, design.md, and tasks.md.
---

# Spec Writer

## Bundled runtime

Before executing a CLI line below, replace its leading `SSF` with `node "<plugin-root>/scripts/spec-superflow.mjs"`; `<plugin-root>` is the absolute directory two levels above this file. Never run `SSF` literally or call an `ssf` from `PATH`.

## Workflow routing

A new request follows this file without loading legacy instructions. For an existing change, inspect the recorded state and receipt/plan (available through `SSF workflow show <change-dir> --json` and `SSF execution show <dir> --json` when needed). Current paths are `workflow_variant: direct` with a valid workflow-selection receipt `schema_version: 3`, or `workflow_variant: planned` with an execution plan `schema_version: 2`. Older receipts (schema 1/2), legacy plans and other recorded variants use the matching section of `SSF runtime asset read docs/legacy-workflow.md`; follow that section for this change. A direct variant alone is insufficient: legacy Quick/Hotfix/Lightweight can also record it. The internal `workflow: full` value alone is not a legacy signal. Missing or corrupt state, receipt or a required plan is a recovery problem; preserve evidence rather than reinitialize or downgrade the change.

Create or refine planning artifacts when the change has moved beyond exploration.

## New planned changes

For a new request, an expanding direct change, or workflow_variant planned, write proposal.md, design.md, one delta `specs/<capability>/spec.md` for every capability declared in design's affected-capability section, and tasks.md together without pausing between individual artifacts. Proposal holds the goal, in/out scope, acceptance and risks; design declares the affected capabilities and technical decisions; tasks holds ordered deliverables and proof commands. A planned change cannot register for approval with only proposal.md + tasks.md. For a docs, config or tooling-only change without behavior changes, register with `--minimal-plan "<one-line description>"` instead of silently omitting design/specs. Do not create execution-contract.md or duplicate the task list in another plan.

## Mandatory templates

Every planning artifact MUST start from its bundled template. Read the template through the runtime before writing, and never copy the structure of a historical `changes/*` artifact or `docs/examples/`:

- proposal.md: `SSF runtime asset read templates/proposal.md`
- design.md: `SSF runtime asset read templates/design.md`
- delta specs: `SSF runtime asset read templates/spec.md`
- tasks.md: `SSF runtime asset read templates/tasks.md`

`tasks.md` MUST be generated only from `templates/tasks.md`. Historical changes and example fixtures are evidence, not formats.

Check shared interfaces against the real source once, then self-check the problem, scope, dependencies and proof. Register the plan with `SSF workflow start <dir> --path planned`; it refuses to execute until the current proposal is approved and prints the proposal hash and token. If a valid approval already covers the current artifacts, continue with `SSF workflow start <dir> --path planned` without re-showing or re-asking. Otherwise show the user the current plan, and only after their explicit approval run `SSF workflow approve <dir> --proposal-hash <sha256> --artifacts-hash <sha256> --token <token> --approval-quote "<the user's exact words>"`, then `SSF workflow start <dir> --path planned`; the recorded approval is reused and `--reason` is optional. Any later edit to proposal.md, tasks.md, specs or design invalidates the approval. No intermediate planning/bridging transitions or independent reader agent. A semantic revision repeats registration and approval; a nonsemantic correction uses execution resync and retains failed-review history.

## Artifact checks

- proposal.md records the problem, in/out scope, acceptance, impact and risks.
- tasks.md is the only task list: unique numbered checkboxes, dependency order, affected paths or bounded areas, observable outcomes and proof commands. Keep test-cycle details in execution notes rather than repeating the plan.
- design.md MUST declare every affected capability under `## 受影响能力（Affected Capabilities）`; each declared capability MUST have a non-empty delta spec.
- Add specs/ for durable behavior scenarios: each requirement uses SHALL/MUST and a `#### Scenario:` with WHEN/THEN, grouped under the applicable delta headers. Every capability declared in design.md needs its own `specs/<capability>/spec.md`.
- Add design.md for real technical decisions: choice, rationale, alternatives, consequences and risks. Reference existing architecture instead of copying it.

Self-check five questions once: problem, command boundary, invalidation boundary, continuation boundary and document flow. Fix contradictions and missing acceptance evidence before presenting the one concrete plan for approval. Keep existing approval when it still covers that exact plan. After workflow-start records approval, continue to build-executor.
