---
name: hyper
description: "Use this skill when asked to run an end-to-end development task without a named stage, or explicitly use hyper to select and execute a workflow. Do not use it when one stage skill is named directly, or for a one-place edit, a commit-only request, a PRD package, a diagram, or a plain question."
compatibility: "Needs file read and search over the target repository and write access for `.hyper/workflows/`, plus one route to stage skills: loading an installed skill by name, or reading `../<stage>/SKILL.md` beside this skill's folder. When neither route reaches a stage, it reports the chosen chain and install command instead of simulating it."
---

# Hyper

- **Purpose**: Select the shortest justified chain of Hyper stage skills, persist state on disk, verify each stage's saved artifact, and run every stage to completion without asking between stages.
- **Do not use when**: A single stage skill is named directly, or the request is a one-place edit, a commit/push-only task, a PRD/wireframe package, a diagram, or a plain Q&A question.
- **Input**: The user's development request, target repository files, and optional resume state (`.hyper/handoff/`, `.hyper/workflows/<slug>/state.json`, or `.hyper/execute/`).
- **Output**: Korean route/stage banners, `.hyper/workflows/<slug>/state.json` and `.hyper/workflows/<slug>.md`, verified per-stage disk artifacts, and a Korean closing report.

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Turn one request into a verified result via the shortest justified stage chain.
</purpose>

<routing_rule>
Use this skill when the requested output needs one or more stage skills below in sequence, or when `hyper` is called by name. By user instruction, this orchestrator names its stage skills and companion skill here, in `rules/workflow-routing.md`, in `rules/stage-handoff.md`, in Sources, and in eval routes.

| Stage skill | What the stage produces |
|---|---|
| `hyper-research` | Cited research report under `.hyper/research/` |
| `hyper-issue` | English issues with `hyper:` blocks + `.hyper/issues/<slug>/` manifest |
| `hyper-seo` | Search-visibility audit, report, or optimize loop under `.hyper/seo/<slug>/` |
| `hyper-google-analytics` | GA4 audit, install, property change, analysis, or fix at `.hyper/google-analytics/<slug>/report.md` |
| `hyper-google-tagmanager` | GTM audit, install, container change, verification, or fix at `.hyper/gtm/<slug>/report.md` |
| `hyper-architecture` | Stack architecture, tooling, or perf findings, or direct edits as last stage |
| `hyper-database` | DB review/brief under `.hyper/database/<slug>/`, or verified schema/migration/query/ops change as last stage |
| `hyper-mcp` | MCP audit under `.hyper/mcp/<slug>/`, or Inspector-verified MCP build/fix/migration as last stage |
| `hyper-decision` | Decision-API contract, questions, caller, template, eval, audit, or route under `.hyper/decision/<topic>/` |
| `hyper-design` | Craft-floor UI design/restyle/mockup, or pre-plan brief/audit under `.hyper/design/<slug>/` |
| `hyper-frontend` | Browser-verified web UI build/fix/match or `verify` report at `.hyper/frontend/<slug>/report.md` |
| `hyper-feedback` | Product-language feedback itemized and applied under `.hyper/feedback/<slug>/` (`brief.md` on `handoff`) |
| `hyper-debug` | Reproduced failure + toggle-proven cause in `.hyper/debug/<slug>.md`, plus minimal fix or `handoff` brief |
| `hyper-review` | Content-bound verdict (`passed`/`failed`/`inconclusive`/`fixed`) + QA matrix at `.hyper/review/<slug>.md` |
| `hyper-cleanup` | Behavior-locked cleanup with mutation-proven test deletions at `.hyper/cleanup/<slug>.md` |
| `hyper-data` | Dataset answer with query, row counts, timing, and digest at `.hyper/data/<slug>/report.md` |
| `hyper-handoff` | Standalone continuation memo at `.hyper/handoff/<slug>/memo.md` (tail on write/check; re-entry on resume) |
| `hyper-imagegen` | Generated/edited image or prompt with terminal state under `.hyper/imagegen/<topic>/` |
| `hyper-plan` | Decision-complete plan at `.hyper/plans/<slug>.md`, continuing into execution itself |
| `hyper-debate` | Opt-in 5-perspective 3-round plan under `.hyper/debate/<slug>/` -> `.hyper/plans/<slug>.md`; replaces `hyper-plan` and never runs alongside it |
| `hyper-execute` | Existing plan executed wave by wave with `.hyper/execute/<slug>/state.json` and completion block |
| `hyper-mass` | Dependency-ordered graph phase run under `.hyper/mass/<run-key>/` |
| `hyper-loop` | Dependent multi-goal loop with `final-gate.json` under `.hyper/loop/<slug>/` |
| `hyper-skill` | Created or refactored skill folder under `skills/<name>/` passing its validator |
| `hyper-documentation` | README, `AGENTS.md`, AI-readable doc, runbook, rule pack, or prompt artifact with validation handoff |
| `hyper-git` | Delivery stage after non-delivering tail: commits pushed/propagated or merged and confirmed on remotes |
| `hyper-deploy` | Readiness verdict, setup, verified deploy, config change, or fix at `.hyper/deploy/<slug>/report.md` |

Companion skill: `hyper-browsing` opens blocked sources inside web-sourced `hyper-research` (`rules/workflow-routing.md` §3) without taking a chain slot.

Do not use when: one stage skill is named directly; the change is a single-spot typo/copy/config edit; the request is commit/push/merge/PR only; the deliverable is a plain answer; or an independent skill owns it, such as a PRD (`hyper-prd`), pre-code screen mockups (`hyper-uiux-design`), or a diagram (`hyper-diagram`). The full list is in [references/routing-examples.md](references/routing-examples.md) §3.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Turn one request into a verified result via the shortest justified stage chain. |
| Trigger | Run an end-to-end development task without a named stage, or explicitly use hyper to select and execute a workflow. |
| Scope | Classify, select chain, sync `.hyper/workflows/<slug>/state.json` + `.md`, open `../<stage>/SKILL.md` (or skill loader), verify disk artifacts, and report. Edits/commits belong to stages. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Non-empty saved disk artifacts verified before advancing, plus the request phrase or file selecting each stage. |
| Tools | Capabilities mapped in [references/runtime-tool-map.md](references/runtime-tool-map.md): read/write/search files, shell (`bash <skill-dir>/scripts/hyper-workflow-state.sh`), ask user, load `../<stage>/SKILL.md`. |
| Loop | Each stage runs once; stages own internal loops. At most 1 re-route on output-shape mismatch. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Final stage verified on disk; or stage stopped with 1 unblock action; or missing stage reported with `npx skills add alpoxdev/hypercore --skill <stage>`. |
</instruction_contract>

<activation_examples>
Accept: run an end-to-end development task without a named stage, or explicitly use hyper to select and execute a workflow.
Reject: A single stage skill is named directly, or the request is a one-place edit, a commit/push-only task, a PRD/wireframe package, a diagram, or a plain Q&A question.
</activation_examples>

<trigger_conditions>
Deterministic chain-selection decision table (evaluate top to bottom; full signals in `rules/workflow-routing.md`):

| # | Request signal | Selected chain | Delivery / cap rule |
|---|---|---|---|
| 1 | `"이어서"` / `"continue"` with open memo, workflow state, or execute state | Resume lookup order (`memo` -> `workflows/<slug>/state.json` -> `execute/<slug>/state.json`) | Restart at first stage not `done`/`skipped` |
| 2 | Single-stage domain job (DB, MCP, Decision, Design, Frontend, SEO, GA4, GTM, Data, Cleanup, Review, Skill, Docs, Imagegen, Deploy, Handoff write/check) with no multi-module app rewrite | `[hyper-research ->]` `<domain-stage>` `[-> hyper-git]` `[-> hyper-deploy]` | Add `hyper-git` only on commit/push/merge words, after a non-delivering tail whose result is a tracked change |
| 3 | Runtime failure / flaky test ("왜 실패", "에러 원인") | `[hyper-research ->]` `hyper-debug` `[-> hyper-plan on handoff]` | `hyper-git` only if `fixed` + commit/push words |
| 4 | Product-language feedback ("피드백 반영", "기획 수정") | `[hyper-research ->]` `hyper-feedback` `[-> hyper-plan on handoff]` | Drop `hyper-git` if `hyper-plan` is appended |
| 5 | Issue registration or `#1~3` batch | `[hyper-research ->]` `hyper-issue` (`--from-hyper`) `-> hyper-plan` (`-> hyper-execute`) | Stop at `hyper-issue` only on `"등록만"` / `"명세만"` |
| 6 | Explicit dependency DAG ("의존성 그래프", "단계별 병렬") or multi-goal loop ("목표 다 끝날 때까지") | `[upstream ->]` `hyper-mass` OR `hyper-loop` `[-> hyper-git]` | Never combine with `hyper-plan` |
| 7 | Explicit adversarial words ("찬반으로 붙여서 계획", "red team this plan") | `[upstream ->]` `hyper-debate` (`-> hyper-execute`) `[-> hyper-deploy]` | Replaces `hyper-plan`; never run both |
| 8 | Multi-file feature, refactor, or migration | `[hyper-research ->]` `[audit/review stage ->]` `hyper-plan` (`-> hyper-execute`) `[-> hyper-deploy]` | Max 4 counted core stages; `--plan-only` stops after plan |
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
Each stage runs once; stages own internal loops. At most 1 re-route on output-shape mismatch.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/workflow-routing.md](rules/workflow-routing.md)
- [rules/stage-handoff.md](rules/stage-handoff.md)
- [references/runtime-tool-map.md](references/runtime-tool-map.md)
- [references/routing-examples.md](references/routing-examples.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 0. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 0 | Request + disk | Reconcile open runs → `resume` | Resume target verified on disk, or job class fixed | Prevents redoing finished stages or losing state after context compaction |
| 1 | `resume` | Choose the shortest justified chain → `route` | Ordered chain (<= 4 counted stages) with 1 cited signal per stage | Unanchored stages waste context and violate stage exclusivity |
| 2 | `route` | Resolve delivery flags → `delivery` | Delivery mode fixed with zero unrequested publish flags | Prevents unauthorized pushes, PRs, or premature execution |
| 3 | `delivery` | Initialize both workflow records → `state` | Both state files exist on disk and `[라우팅: ...]` line is printed | Gives durable recovery state before Stage 1 mutates anything |
| 4 | `state` | Enter each stage and load its contract → `stage` | Stage reaches its own terminal without orchestrator code edits | Memory-only execution skips stage gates and corrupts contracts |
| 5 | `stage` | Check the handoff before advancing → `artifact` | State updated on disk; `hyper-plan` `Auto-execute` reconciled without double-running `hyper-execute` | Chat claims without disk files cause broken downstream hand-offs |
| 6 | `artifact` | Verify the run and report → `final` | Closing report printed with all artifact paths and terminal proof | Blocks premature completion claims when a stage or delivery target was skipped |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Did I check existing handoff/workflow/execute state files on disk before starting? (Yes/No) | Step 0 |
| 2 | Does every chosen stage cite a concrete request phrase or inspected file, within the 4-stage cap and without pairing `hyper-plan` + `hyper-debate`? (Yes/No) | Step 1 |
| 3 | Were `.hyper/workflows/<slug>/state.json` and `.md` updated at every stage entry and exit with `[현재 단계: k/N ...]` printed? (Yes/No) | Step 3 |
| 4 | Did I open each stage's `SKILL.md` (verifying `name`) rather than applying stage rules from memory? (Yes/No) | Step 4 |
| 5 | Was every completed stage's artifact verified non-empty on disk, and did `hyper-plan` own its own `hyper-execute` transition without a duplicate execute call? (Yes/No) | Step 5 |
| 6 | Do delivery actions match the user's explicit words, with remote SHA/PR confirmation when `hyper-git` or `hyper-deploy` ran? (Yes/No) | Step 5 |

Output template (Korean):

```text
[라우팅: <stage-1> -> <stage-2> | 전달: <mode> | 상태 파일: .hyper/workflows/<slug>/state.json]
근거: <stage-1>=<signal>; <stage-2>=<signal>
[현재 단계: 1/N <stage-1> — 진행 중]
[현재 단계: 1/N <stage-1> — 완료 | 산출물: <artifact-path> | 다음: <stage-2|없음>]
[체크리스트: 1=예 2=예 3=예 4=예 5=예 6=예]
## 마무리 보고
- 실행 체인 및 상태: <stage statuses>
- 단계별 산출물 및 완료 근거: <verified disk paths + terminal lines>
- 전달 결과 / 남은 제약: <local | PR URL | remote SHAs | stop reason & unblock action>
```
</workflow>

<required>
- Print `[라우팅: ...]` and its `근거:` line before Stage 1 and `[현재 단계: k/N <stage> — ...]` on every stage entry and exit.
- Keep `.hyper/workflows/<slug>/state.json` and `.hyper/workflows/<slug>.md` synchronized at every transition.
- Verify every hand-off artifact exists and is non-empty on disk before starting the next stage.
- Pass delivery and report-only words unchanged to the owning stage, and report one exact unblock action on early stop.
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Starting `hyper-plan` right after `hyper-research` says "done" in chat without checking `.hyper/research/` -> Good: Verifying the report file is non-empty on disk via `bash <skill-dir>/scripts/hyper-workflow-state.sh complete` first.
- Bad: Calling `hyper-execute` again after `hyper-plan` returned `Auto-execute: yes` and already ran execution -> Good: Reading `.hyper/execute/<slug>/state.json` to reconcile completion without launching a second run.
- Bad: Running `hyper-architecture` from memory when `../hyper-architecture/SKILL.md` is missing -> Good: Stopping at that stage and reporting `npx skills add alpoxdev/hypercore --skill hyper-architecture`.
</forbidden>

<validation>
- [ ] Target and mode still match.
- [ ] Every applicable step has distinct proof.
- [ ] Required outputs exist and pass their own checks.
- [ ] State any unverified item and respect the mode terminal.
</validation>

## Sources

> Checked 2026-12-29.

`rules/execution.md`, `assets/runtime/check-steps.jq`, `instructions/harness-engineering/references/skill-common-rules.md` (LOCAL)
