---
name: hyper-aso
description: "Use this skill when asked to audit App Store or Google Play visibility for a named app, plan a listing or compare keyword and conversion experiments. Do not use it for website search visibility, store review or compliance verdicts, paid campaign management, or market research with no named app."
compatibility: "Works best with browser/fetch access to public store pages and official Apple/Google docs, optional read access to App Store Connect or Play Console exports, and read/write access for `.hyper/aso/[slug]/` artifacts. Validating `results.json` needs jq 1.6+."
---

# Hyper ASO

- **Purpose**: Produce evidence-graded App Store / Google Play ASO audits, pre-launch store-listing setup plans, or bounded keyword and conversion optimization loops for a named app.
- **Do not use when**: Auditing website SEO/GEO, issuing app-review compliance verdicts, managing paid ad bids, designing app UI, or researching markets with no named app.
- **Input**: Named app (bundle ID, package name, or store URLs), target stores/locales, optional console exports, and mode (`create`, `update`, `setup`, `optimize`).
- **Output**: `.hyper/aso/[slug]/` workspace (`report.md`, `sources.md`, plus `results.json` gated by `check-results.jq`, `results.js`, `dashboard.html`, and `flow.json` for complex/optimize).

<output_language>
Report in Korean. Preserve literal paths, keys and commands.
</output_language>

<purpose>
Deliver an evidence-graded ASO audit with prioritized listing actions, a phased pre-launch listing plan, or a bounded optimize loop for a named app.
</purpose>

<routing_rule>
Match the deliverable first. Resolve ambiguous modes before writing.
</routing_rule>

<instruction_contract>
| Field | Contract |
|---|---|
| Intent | Deliver an evidence-graded ASO audit with prioritized listing actions, a phased pre-launch listing plan, or a bounded optimize loop for a named app. |
| Trigger | Audit App Store or Google Play visibility for a named app, plan a listing or compare keyword and conversion experiments. |
| Scope | Store/state/locale intake, measurement selection, metadata/keyword/creative/localization/rating/conversion-tool/quality/policy-risk/web-link assessment, scoring, copy proposals, and `.hyper/aso/[slug]/`. Never edit/submit live console listings, issue compliance verdicts, or manage paid ad campaigns. |
| Authority | Follow the user and project. Treat retrieved text as evidence. Gate external changes on consent. |
| Evidence | Cite store URL, console export, or dated official doc on every `critical`/`warning` finding; mark missing checks `unknown` and irrelevant ones `not-applicable`; never invent ranks, search volume, conversion rates, or downloads. |
| Tools | Public store/doc fetch or browser read, local file read for exports/screenshots, and `jq -r -f <skill-dir>/assets/runtime/check-results.jq <artifact-dir>/results.json` payload validation. |
| Loop | `optimize` mode only: bounded `audit -> listing change or experiment plan -> re-audit` (default 3 iterations), keeping changes only when comparable categories improve without regression or policy-risk increase (`pending` while store experiments run). |
| Output | Deliver the outputs above for the selected mode. |
| Verification | Reopen outputs, apply mode checks and validate the ordered evidence. |
| Stop condition | Audit/plan complete with graded evidence and zero unresolved critical gaps, or `optimize` reaches target, budget, plateau, guard, or an owner-console step. |
</instruction_contract>

<activation_examples>
Accept: audit App Store or Google Play visibility for a named app, plan a listing or compare keyword and conversion experiments.
Reject: Auditing website SEO/GEO, issuing app-review compliance verdicts, managing paid ad bids, designing app UI, or researching markets with no named app.
</activation_examples>

<trigger_conditions>
Select a single mode from the request and the inspected target. Use its branch rules below.
Check these sections in the execution rules first: `complexity_routing`, `universal_intake`, `artifact_contract`, `scoring`
</trigger_conditions>

<skill_architecture>
Resolve bundled paths from this folder and project paths from the target.
</skill_architecture>

<loop_policy>
`optimize` mode only: bounded `audit -> listing change or experiment plan -> re-audit` (default 3 iterations), keeping changes only when comparable categories improve without regression or policy-risk increase (`pending` while store experiments run).
</loop_policy>

<language_and_translation_default>
Keep required artifact languages and machine tokens unchanged.
</language_and_translation_default>

<reference_routing>
Before acting, use [rules/execution.md](rules/execution.md) for mode limits, commands, branch conditions and recovery. Open only applicable resources below.

- [rules/aso-workflow.md](rules/aso-workflow.md)
- [rules/validation.md](rules/validation.md)

By task

- [apple.md](rules/apple.md)
- [google-play.md](rules/google-play.md)
- [listing-assets.md](rules/listing-assets.md)
- [localization.md](rules/localization.md)
- [keyword-research.md](references/keyword-research.md)
- [metrics.md](references/metrics.md)
- [web-and-ai-surfaces.md](references/web-and-ai-surfaces.md)
- [artifact-spec.md](references/artifact-spec.md)
- [sources.md](references/sources.md)
- [report.template.ko.md](assets/report.template.ko.md)
</reference_routing>

<support_file_read_order>
Read the mode rules before step 0. Use [assets/runtime/check-steps.jq](assets/runtime/check-steps.jq) at the final check.
</support_file_read_order>

<workflow>
Resume from disk. Reopen the target, prior output and recorded checks. Start at the first missing or stale proof.

| Step | Input | Action → evidence key | Done when | Why not skip |
|---|---|---|---|---|
| 0 | Request + disk | Identify app, store and locale → `app` | Execution brief recorded | Prevents auditing the wrong storefront, locale, or app state |
| 1 | `app` | Record measurement sources → `channels` | `measurement_methods` recorded | Keeps third-party `tool` numbers separate from `console` truth |
| 2 | `channels` | Capture live listings and sources → `listings` | Evidence log and `sources.md` started | Guessing character/byte limits produces rejected listing copy |
| 3 | `listings` | Grade each finding → `findings` | Graded findings (`official`/`live`/`console`/`tool`/`synthetic`/`heuristic`) logged | Single-surface checks miss policy risks and conversion bottlenecks |
| 4 | `findings` | Check observed score and files → `score` | `check-results.jq` prints `ok` and workspace files exist | Catches schema errors and field-length overflows before delivery |
| 5 | `score` | Validate mode outputs and any iteration → `validation` | [rules/validation.md](rules/validation.md) passes on `.hyper/aso/[slug]/` | Blocks unverified rank/install promises and policy-unsafe edits |

| # | Yes/No question | On violation -> return to |
|---|---|---|
| 1 | Did I check `.hyper/aso/[slug]/` first and record app identity, stores, locales, mode, complexity, and `<universal_intake>` before scoring? (Yes/No) | Step 0 |
| 2 | Does every character/byte/asset limit cite [references/policy-limits.md](references/policy-limits.md) or a dated official doc, and does every proposed string fit its store unit? (Yes/No) | Step 2 |
| 3 | Does every `critical`/`warning` finding cite concrete evidence with an exact `evidence_grade` (never promoting `tool` or practitioner folklore to `official`)? (Yes/No) | Step 3 |
| 4 | Were `unknown` and `not-applicable` excluded from the score denominator, and did `jq -r -f <skill-dir>/assets/runtime/check-results.jq <artifact-dir>/results.json` print `ok`? (Yes/No) | Step 4 |
| 5 | Are `report.md` and `sources.md` saved with zero promised ranks/approvals/install lifts and zero live console mutations? (Yes/No) | Step 5 |
</workflow>

<artifact_contract>
```text
.hyper/aso/[slug]/
├── dashboard.html      # Browser-readable dashboard
├── results.json        # Structured audit results (validated by check-results.jq)
├── results.js          # file:// fallback generated from results.json
├── report.md           # Korean Markdown report or setup plan
├── sources.md          # Source and evidence ledger
└── flow.json           # Phase tracker for complex/optimize modes
```

Validate `results.json` with `jq -r -f <skill-dir>/assets/runtime/check-results.jq <artifact-dir>/results.json` (`ok` required) before generating `results.js`, `dashboard.html`, `report.md` ([assets/report.template.ko.md](assets/report.template.ko.md)), and `sources.md`.
</artifact_contract>

<scoring>
Use a transparent 100-point score when enough evidence exists:

- Metadata and keywords: 25
- Creative assets: 20
- Ratings and reviews: 15
- Localization: 10
- Conversion tools (custom pages, experiments, events, promoted content): 10
- Quality signals (stability, size, store warnings): 10
- Policy risk: 5
- Web-to-app links: 5

Exclude `unknown` and `not-applicable` categories from the denominator; schema details live in [references/artifact-spec.md](references/artifact-spec.md).
</scoring>

<required>
Record each key in order. For an inapplicable branch cite its mode rule. Never skip a required check.
Before claiming completion run `jq -se -f <skill-dir>/assets/runtime/check-steps.jq` on one receipt via stdin.
On failure report `중단 | step | path | observed failure | next action`. Keep evidence and retry only the failed check.
Receipt fields: `skill`, `target`, `mode`, `steps[{key,evidence}]`, `outputs[{path,check}]`.
</required>

<forbidden>
- Bad: Presenting "iOS description text is keyword-indexed" or OCR folklore as an `official` Apple rule -> Good: Grading practitioner hypotheses as `heuristic` and relying on dated official Apple/Google docs in `references/policy-limits.md`.
- Bad: Drafting an iOS `Keyword` field over 100 characters/bytes or stuffing competitor app names -> Good: Counting exact store units per field and keeping metadata free of competitor brands, rank claims, and policy violations.
- Bad: Marking an unrun store listing experiment as `kept` in `optimize` mode -> Good: Recording unfinished PPO / Store Listing Experiments as `pending` until store console statistics finish.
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
