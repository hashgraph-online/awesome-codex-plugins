---
name: hyper-documentation
description: "Use this skill when asked to create or maintain a README, AGENTS.md and its Korean mirror, runbook, prompt pack or agent memory. Do not use for reusable skill folders, CHANGELOG, CONTRIBUTING, LICENSE, release notes, answer-only research, or implementation work; it never writes CLAUDE.md."
compatibility: "Requires file-reading and file-editing capabilities, plus repository search for the readme and agents-md modes. Source-sensitive work also requires an approved retrieval capability; unavailable optional capabilities are skipped and reported, while unavailable outcome-critical capabilities block completion."
---

# Hyper Documentation

- **Purpose**: Route documentation requests to one of five modes (`readme`, `agents-md`, `prompt`, `docs`, `memory`), load only that mode's contract, ground every claim in inspected files, and verify before handoff.
- **Do not use when**: Creating reusable skill folders, `CHANGELOG.md`/`CONTRIBUTING.md`/`LICENSE`/release notes, `CLAUDE.md`, unsaved chat research, or product code implementations.
- **Input**: Target repository or existing document/prompt/memory files and the requested documentation deliverable.
- **Output**: Grounded target documentation artifact(s) (with `AGENTS.ko.md` mirror in `agents-md`) plus a Korean `ship` / `caveated ship` / `block` handoff.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Produce or improve the documentation artifact named in the request, verified against the selected mode's gates.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Produce or improve the documentation artifact named in the request, verified against the selected mode's gates. |
| Trigger | Create or maintain a README, AGENTS.md and its Korean mirror, runbook, prompt pack or agent memory. |
| Scope | Own the target artifact, required Korean mirror, mode-allowed support files, and Korean completion report. Never edit product code, manifests, CI, licenses, unrelated docs, or `CLAUDE.md`. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Ground every command, path, API, and project claim in an inspected repository file; give volatile, provider-sensitive, security, or comparative claims provenance, absolute date/version, and caveats. |
| Tools | Read, search, and edit inside the target repository; retrieval only when a mode requires current external sources. With no edit capability, return an exact patch and state it was not applied. |
| Loop | Bounded per mode (`loop_policy`); self-grading alone, changed baselines, and unbounded polishing are never acceptance. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Finish when critical mode gates pass and residual risk is stated; block on unknown targets, conflicting instructions, unreadable required evidence, unsafe effects, `CLAUDE.md` output, or spent loop budget. |
</instruction_contract>

<activation_examples>
Accept: create or maintain a README, AGENTS.md and its Korean mirror, runbook, prompt pack or agent memory.
Reject: Creating reusable skill folders, `CHANGELOG.md`/`CONTRIBUTING.md`/`LICENSE`/release notes, `CLAUDE.md`, unsaved chat research, or product code implementations.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
Bounded per mode (`loop_policy`); self-grading alone, changed baselines, and unbounded polishing are never acceptance.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/mode-routing.md](rules/mode-routing.md)

By task

- [mode-contract.md](rules/readme/mode-contract.md)
- [project-discovery.md](rules/readme/project-discovery.md)
- [section-design.md](rules/readme/section-design.md)
- [readme-templates.md](references/readme/readme-templates.md)
- [validation.md](rules/readme/validation.md)
- [mode-contract.md](rules/agents-md/mode-contract.md)
- [project-discovery.md](rules/agents-md/project-discovery.md)
- [nested-placement.md](rules/agents-md/nested-placement.md)
- [instruction-design.md](rules/agents-md/instruction-design.md)
- [rule-file-splitting.md](rules/agents-md/rule-file-splitting.md)
- [validation.md](rules/agents-md/validation.md)
- [mode-contract.md](rules/prompt/mode-contract.md)
- [artifact-levels.md](rules/prompt/artifact-levels.md)
- [prompt-contract.md](rules/prompt/prompt-contract.md)
- [prompt-pack-workflow.md](rules/prompt/prompt-pack-workflow.md)
- [context-source-safety.md](rules/prompt/context-source-safety.md)
- [source-ledger.template.md](assets/prompt/source-ledger.template.md)
- [evaluation-and-iteration.md](rules/prompt/evaluation-and-iteration.md)
- [eval-harness-guide.md](references/prompt/eval-harness-guide.md)
- [prompt-pack-schema.md](references/prompt/prompt-pack-schema.md)
- [prompt-pack.template.md](assets/prompt/prompt-pack.template.md)
- [anti-patterns.md](rules/prompt/anti-patterns.md)
- [mode-contract.md](rules/docs/mode-contract.md)
- [structured-reasoning.md](rules/docs/structured-reasoning.md)
- [layer-model.md](rules/docs/layer-model.md)
- [context-engineering.md](rules/docs/context-engineering.md)
- [harness-engineering.md](rules/docs/harness-engineering.md)
- [sourcing.md](rules/docs/sourcing.md)
- [anthropic.md](references/official/anthropic.md)
- [openai.md](references/official/openai.md)
- [validation.md](rules/docs/validation.md)
- [required-behaviors.md](rules/docs/required-behaviors.md)
- [forbidden-patterns.md](rules/docs/forbidden-patterns.md)
- [mode-contract.md](rules/memory/mode-contract.md)
- [structure.md](rules/memory/structure.md)
- [safety.md](rules/memory/safety.md)
- [lifecycle.md](rules/memory/lifecycle.md)
- [validation.md](rules/memory/validation.md)
- [evidence-ledger.md](references/memory/evidence-ledger.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 0. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 0 | Request + disk | Select one mode per output → `mode` | Mode and selecting signal printed in Korean | Loading multiple modes bloats context and mixes incompatible rules |
| 1 | `mode` | Verify commands against the repository → `sources` | Evidence map of real commands, paths, and APIs recorded | Drafting from templates without reading repo files fabricates commands |
| 2 | `sources` | Name owned files and exclusions → `scope` | Design contract explicitly bounded before editing | Prevents touching product code, CI, or forbidden `CLAUDE.md` paths |
| 3 | `scope` | Write only grounded changes → `artifact` | Candidate artifact(s) written on disk with unknowns marked | Bloated or ungrounded prose causes agent drift and stale docs |
| 4 | `artifact` | Run mode checks → `checks` | Every mode check inspected and recorded | Prose readback misses broken links, missing mirrors, and unverified commands |
| 5 | `checks` | Reconcile mirrors and report the verdict → `verdict` | Handoff lists inspected files, changed sections, check results, and caveats | Gives downstream readers explicit verification status and open limits |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Did I inspect disk state first, print the Korean route line from `rules/mode-routing.md`, and load only that mode's support files? (Yes/No) | Step 0 |
| 2 | Does every command, path, env var, and API claim in the artifact trace to an inspected file (with unknowns marked rather than invented)? (Yes/No) | Step 1 |
| 3 | Were zero `CLAUDE.md` / `.claude/CLAUDE.md` / `CLAUDE.local.md` or product code/manifest files created or modified? (Yes/No) | Step 3 |
| 4 | Did the selected mode's validation gate run within its loop bound rather than relying on prose readback? (Yes/No) | Step 4 |
| 5 | Does the Korean handoff state mode, inspected files, check results, caveats, and `ship` / `caveated ship` / `block`? (Yes/No) | Step 5 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Copying `npm run test` from `references/readme/readme-templates.md` without checking `package.json` -> Good: Inspecting `package.json` / `Makefile` / `Cargo.toml` first and writing only commands that actually exist.
- Bad: Creating `CLAUDE.md` or symlinking it to `AGENTS.md` when asked -> Good: Stating that this skill writes `AGENTS.md` and `AGENTS.ko.md` only and leaving `CLAUDE.md` untouched.
- Bad: Loading all five `rules/<mode>/` directories before choosing a mode -> Good: Reading `rules/mode-routing.md` first, printing the route line, and loading only the chosen mode's files.
</forbidden>

<validation>
- [ ] Target and mode still match.
- [ ] Every applicable step has distinct proof.
- [ ] Required outputs exist and pass their own checks.
- [ ] State any unverified item and respect the mode terminal.
</validation>

## Sources

> Checked 2026-12-12.

`rules/execution.md`, `assets/runtime/check-steps.jq`, `instructions/harness-engineering/references/skill-common-rules.md` (LOCAL)
