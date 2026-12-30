---
name: hyper-prd
description: "Use this skill when asked to write, update or review a product requirements document (PRD) with measurable goals and acceptance scenarios. Do not use it for user flows, wireframes, diagrams, HTML previews, technical design, task breakdowns, or implementation."
compatibility: Needs file read and search for repository and existing-document context, and a writable working directory for `.hyper/prd/`. No network, tracker, or subagent is required; the optional no-context reader test runs only when a subagent is available.
---

# Hyper PRD Skill

- **Purpose**: Write, revise, or review one `prd.md` for a web, iOS, Android, or desktop product, holding the problem, goals and metrics, scope, testable requirements, acceptance scenarios, platform blocks, assumptions, open questions, risks, and handoff inputs.
- **Do not use when**: The deliverable is a user flow, wireframe, diagram, HTML preview, technical design, task breakdown, implementation plan, research report, README, or release notes, or the work implements an existing PRD.
- **Input**: A product idea, feature set, or app concept, or an existing `prd.md` to revise or review, plus repository and pasted context and an optional mode flag (`--create`/`--update`/`--review`).
- **Output**: `.hyper/prd/<slug>/prd.md`; for `review`, a pass/fail table and no file edit; a blocking question leaves `status: draft`.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Produce one `prd.md` with the problem, goals and metrics, scope, testable requirements, acceptance scenarios, platform blocks, assumptions, open questions, risks, and next-stage inputs.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Produce one `prd.md` with the problem, goals and metrics, scope, testable requirements, acceptance scenarios, platform blocks, assumptions, open questions, risks, and next-stage inputs. |
| Trigger | Write, update or review a product requirements document (PRD) with measurable goals and acceptance scenarios. |
| Scope | Own platform and size judgment, bounded context reading, the question budget, section authoring, inline markers, the pre-save checklist, and the write to `.hyper/prd/<slug>/prd.md`. Flows, wireframes, diagrams, previews, technical design, task breakdowns, and implementation are out. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Repository facts with paths, quoted user statements, existing documents, measured numbers. A claim with no source is marked `[가정: …]` or `[확인 필요: …]`, never written as fact. |
| Tools | File read and search, directory listing, a shell for read-only inspection, and file write for `.hyper/prd/<slug>/prd.md`. A missing capability is named, never simulated. |
| Loop | No loop: one intake, one bounded question sequence, one authoring pass, one checklist pass; a failed checklist item is fixed in place, not retried under another reading. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | `create`/`update`: `prd.md` saved and the checklist passes. `review`: the pass/fail table is reported. A remaining blocking question is reported with the document left at `status: draft`. |
</instruction_contract>

<activation_examples>
Accept: write, update or review a product requirements document (PRD) with measurable goals and acceptance scenarios.
Reject: The deliverable is a user flow, wireframe, diagram, HTML preview, technical design, task breakdown, implementation plan, research report, README, or release notes, or the work implements an existing PRD.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
No loop: one intake, one bounded question sequence, one authoring pass, one checklist pass; a failed checklist item is fixed in place, not retried under another reading.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/intake-and-questions.md](rules/intake-and-questions.md)
- [rules/requirements-writing.md](rules/requirements-writing.md)
- [rules/validation.md](rules/validation.md)
- [references/prd-template.md](references/prd-template.md)

By task

- [web.md](references/platforms/web.md)
- [ios.md](references/platforms/ios.md)
- [android.md](references/platforms/android.md)
- [desktop.md](references/platforms/desktop.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 0. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 0 | Request + disk | Read existing PRD and select mode → `mode` | Mode chosen and any existing `prd.md` with meta block, history, and handoff read | Restarting an existing PRD loses decisions and overwrites prior work |
| 1 | `mode` | Size the platform scope → `platform` | Both recorded in the document head with a one-line reason each | They drive checklist loading and the question budget |
| 2 | `platform` | Resolve facts from files → `context` | Context read and every repo-answerable fact captured | Asking what the sources answer burns the question budget |
| 3 | `context` | Resolve owner decisions within budget → `questions` | Every question answered, or the recommendation taken and marked an assumption | Unbounded questioning stalls the run; silent guesses hide decisions |
| 4 | `questions` | Map stories to acceptance criteria → `stories` | All sections in template order and every gate row concluded | Empty sections, `N/A`, and unclosed gate rows make the document unusable |
| 5 | `stories` | Check the saved text → `validation` | Every checklist item passes over the saved text | A checklist passed on intent ships defects the build stage inherits |
| 6 | `validation` | Deliver or mark blockers → `handoff` | File saved (or review table reported) and evidence reported | An unreported draft or missing evidence reads as a finished PRD |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Did I check `.hyper/prd/` and read any existing document's meta block, history, and handoff before deciding anything? (Yes/No) | Step 0 |
| 2 | Are the platform and size decisions recorded with a one-line reason each, before any question? (Yes/No) | Step 1 |
| 3 | Were the repository, existing documents, and pasted context read before the first question? (Yes/No) | Step 2 |
| 4 | Is every question single, within `S 1, M 3, L 5`, with two to five options and one recommendation, and did each unanswered one become an assumption? (Yes/No) | Step 3 |
| 5 | Is every section in template order, non-applicable sections deleted rather than `N/A`, and every `[M]`/`[M-조건]` gate row concluded? (Yes/No) | Step 4 |
| 6 | Did the pre-save checklist pass over the saved text, and is the completion evidence (or `status: draft` plus its blocking question) reported? (Yes/No) | Step 5 |
</workflow>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Asking "어떤 플랫폼인가요? 규모는요?" before opening the named repository -> Good: Reading the repository and existing docs first, then asking only what they cannot answer.
- Bad: Filling a missing measurement time with a plausible date -> Good: Writing `[확인 필요: 측정 시점]` and staying at `status: draft` if it blocks.
- Bad: Naming a library or `src/auth/session.ts` inside a requirement -> Good: Stating the observable behavior and quoting the store or OS rule that forces a name.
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
