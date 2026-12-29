---
name: hyper-seo
description: "Use this skill when asked to audit or improve a site's SEO, AEO, GEO, AI citations, search traffic, local or multilingual discovery, or plan search setup for launch. Do not use for writing one post, analytics installation alone, UI design, release gates, pure performance work, or research without a target."
compatibility: "Works best with live web access, browser inspection, local source search, Lighthouse or Core Web Vitals data when available, and read/write access for `.hyper/seo/[slug]/` artifacts plus Bash 3.2+ and jq."
---

# Hyper SEO

- **Purpose**: Deliver evidence-graded SEO/AEO/GEO/LLMO audits, launch setup plans, or bounded score-optimization loops for a named site or project.
- **Do not use when**: Designing UI/pages, running deployment go/no-go release gates, tuning pure non-search performance, or researching markets with no target site.
- **Input**: Named target URL/page/repo path, optional mode (`create`, `update`, `optimize`, `setup`), and available access channels.
- **Output**: `.hyper/seo/[slug]/` workspace (`report.md`, `sources.md`, plus `results.json`, `results.js`, `dashboard.html`, and `flow.json` in complex/optimize runs).

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Produce an evidence-graded SEO/AEO/GEO/LLMO audit and prioritized action plan, a phased launch setup plan, or a bounded score-improvement loop for a named target.
</purpose>

<routing_rule>
Start with the named page, site, planned service or content inventory. Audit only the requested surfaces. A blog post can be the **target** of an audit. Writing the post, configuring tags, planning implementation and publishing are separate deliverables. Accept research by path, verify the cited originals and pass findings by ID using [handoffs.md](references/handoffs.md). No other installation is required.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Produce an evidence-graded SEO/AEO/GEO/LLMO audit and prioritized action plan, a phased launch setup plan, or a bounded score-improvement loop for a named target. |
| Trigger | Audit or improve website search visibility across SEO, AEO, GEO and AI crawlers, or assess a site launch. |
| Scope | Target classification, measurement selection, technical/platform-policy/on-page/content/CWV/schema/AEO/GEO/LLMO assessment, scoring, recommendations, and `.hyper/seo/[slug]/`. Out of scope: edits outside the target, release gating, UI design, unpermitted console actions, or targetless market research. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Cite command output, URL, file path, or probe result on every `critical` and `warning` finding; mark unavailable checks `unknown` and irrelevant ones `not-applicable`; never invent scores, rankings, or AI citations. |
| Tools | Available file/search/web/browser tools plus `bash <skill-dir>/scripts/render-dashboard.sh <artifact-dir>`; disclose missing channels and fall back to lower-grade methods honestly. |
| Loop | `optimize` mode only: bounded `audit -> fix/recommend -> re-audit` (default 3 iterations), keeping changes only when comparable categories improve with zero regression and zero evidence-grade promotion. |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Audit/plan complete with graded evidence and zero unresolved critical gaps, or `optimize` hits target, budget, plateau, guard, or external credential boundary. |
</instruction_contract>

<activation_examples>
Accept: “Why are the translated product pages missing from search?” / “우리 병원 지점별 네이버·다음 노출과 AI 답변의 인용 근거를 점검해 주세요.”
Reject: “Write one sponsored blog post.” / “앱스토어 목록만 점검해 주세요.” / “Install analytics.”
Boundary: “Audit our article and prepare an editorial brief” returns evidence and editable fields. A standalone draft or a general AI market report stays outside this audit.
</activation_examples>

<trigger_conditions>
Bind the user's literal engine and surface **before** selecting checks. In Korean, “다음 웹문서 검색” means Daum web search (DAUM and wildcard rules, response and content restrictions). “네이버 검색” means Naver (Yeti and Search Advisor). An exclusive request excludes the other engine. A missing result without a prior audit starts `create`. Preserve the same engine in findings, tests and the handoff.

Split mixed measurement requests by field. For Google generative AI Search Console data, report supported aggregate clicks, impressions and CTR separately from unavailable exact prompts and average position. Do not reject the whole request because one field is missing.
Select a single mode from the request and the inspected target. Use its branch rules below.
Check these sections in the execution rules first: `complexity_routing`, `universal_intake`, `artifact_contract`, `audit_dimensions`, `scoring`
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
`optimize` mode only: bounded `audit -> fix/recommend -> re-audit` (default 3 iterations), keeping changes only when comparable categories improve with zero regression and zero evidence-grade promotion.
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/seo-workflow.md](rules/seo-workflow.md)
- [rules/validation.md](rules/validation.md)

By task

- [audit-playbook.md](references/audit-playbook.md) for crawl sampling, locale, intent, local, commerce, spam and recovery decisions.
- [measurement.md](references/measurement.md) for traffic changes, citation sampling, experiments, automation and monitoring.
- [handoffs.md](references/handoffs.md) for incoming research, editorial, engineering and reporting deliverables.
- [evidence-map.md](references/evidence-map.md) for claim-level references and refresh triggers. Filter [sources.jsonl](assets/sources.jsonl) by topic or ID only when tracing evidence. Never load the full catalog as instructions.
- [sources.template.md](assets/sources.template.md) for every evidence ledger. Use [setup.template.md](assets/setup.template.md) for launch planning.
- [seo-fundamentals.md](references/seo-fundamentals.md)
- [aeo-geo-guide.md](references/aeo-geo-guide.md)
- [seo-checklist.md](references/seo-checklist.md)
- [site-setup.md](references/site-setup.md)
- [artifact-spec.md](references/artifact-spec.md)
- [report.template.md](assets/report.template.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 0. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 0 | Request + disk | Fix site, mode and complexity → `scope` | Brief names target, permissions, locales, engines, templates and exclusions. Start `flow.json` only for tracked audits | Prevents scoring without target context or capability bounds |
| 1 | `scope` | Identify measurement methods → `channels` | `measurement_methods` recorded | Stops static/lab checks from masquerading as live/field data |
| 2 | `channels` | Capture raw observations → `sources` | Raw evidence and `sources.md` rows logged | Unbacked findings violate evidence gating |
| 3 | `sources` | Trace sample URLs through discovery, fetch, render, index and display → `dimensions` | Record findings, affected population, exceptions and applicable platform checks. Update tracked phases | Partial scans miss crawl blocks or AI bot policies |
| 4 | `dimensions` | Grade evidence and exclusions → `grades` | Graded findings and denominator exclusions set | Mixing heuristics with official rules corrupts the 100-point score |
| 5 | `grades` | Validate report, source links and requested handoff → `artifacts` | Every action names evidence, owner, retest and limits. Render only a scored dashboard with a valid payload | Prevents confusing a plan or a recommendation with a measured outcome |
| 6 | `artifacts` | Recheck scoped changes if requested → `iteration` | Final `report.md` passes [rules/validation.md](rules/validation.md) | Ensures comparable re-measurement before claiming score gains |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Did I check `.hyper/seo/[slug]/` on start/resume and record `Complexity`, `Mode`, `Target`, `Proof surface`, and `<universal_intake>` before scoring? (Yes/No) | Step 0 |
| 2 | Does every `critical` and `warning` finding cite a concrete file/URL/command and carry an exact `evidence_grade` without promoting heuristics to `official`? (Yes/No) | Step 4 |
| 3 | Were `unknown` and `not-applicable` categories excluded from the denominator rather than guessed, and did `render-dashboard.sh` exit `0` when `results.json` was written? (Yes/No) | Step 5 |
| 4 | Are `sources.md` and `report.md` saved on disk with zero promised rankings/AI citations, and (in `optimize`) baseline, guards, discarded passes, and stop reason recorded? (Yes/No) | Step 6 |
</workflow>

<artifact_contract>
```text
.hyper/seo/[slug]/
├── dashboard.html      # Browser-readable dashboard (rendered via render-dashboard.sh)
├── results.json        # Structured audit results
├── results.js          # file:// fallback payload
├── report.md           # Korean Markdown report (render from assets/report.template.md)
├── sources.md          # Source ledger (URL, date, claim, evidence class, limitation)
└── flow.json           # Phase tracker for complex/optimize modes
```

Simple audits and `setup` plans require `report.md` and `sources.md`. Keep a launch plan unscored. A separately requested audit of an existing build follows the audit contract. In complex audits or `optimize` mode, produce all six files. `flow.json` tracks phases in order: `scope` → `measurement` → `technical` → `platform_policy` → `onpage` → `content` → `aeo` → `geo` → `report`. Render `dashboard.html` with `bash <skill-dir>/scripts/render-dashboard.sh <artifact-dir>`. On failure fix the reported field before handoff. Missing tools leave the dashboard unverified.
</artifact_contract>

<scoring>
Use a transparent 100-point score when enough evidence exists:

- Technical SEO: 20
- On-page SEO: 20
- Content SEO: 15
- Core Web Vitals: 15
- Structured data: 10
- AEO readiness: 10
- GEO/LLMO readiness: 10

Freeze applicable checks and pass conditions before collecting results. Mark incomplete categories `unknown` and irrelevant ones `not-applicable`. Report measured weight and missing categories beside the normalized score. With no measured weight, return no score or grade. A critical block remains visible regardless of the total. See [artifact-spec.md](references/artifact-spec.md) for the formula and reset rules.
</scoring>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Guessing Core Web Vitals or live crawler status from static source files to reach a 100-point denominator -> Good: Marking unmeasured categories `unknown`, excluding `not-applicable` from the denominator, and labeling static checks `tool` or `heuristic`.
- Bad: Treating word-count or `llms.txt` heuristics as official Google ranking requirements -> Good: Grading heuristics as `heuristic` and evaluating Google AI features through ordinary SEO fundamentals.
- Bad: Claiming an `optimize` iteration improved SEO without re-auditing on comparable categories -> Good: Recording baseline, guards, re-audit delta, and `discarded` iterations in `.hyper/seo/[slug]/`.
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
