# Mode and execution rules

Resolve code paths from the skill folder. Markdown links are relative to this file.

## Scope and modes

Use this skill when the deliverable is store discoverability or conversion for a named app: an ASO audit, store-listing setup plan, locale/keyword/creative recommendations, or an ASO optimize loop.

Do not use when:
- auditing website SEO/AEO/GEO (Universal Links / App Links / Smart App Banner belong here only inside an app-store audit)
- issuing App Store / Play compliance or rejection verdicts, managing paid Apple Ads / Google App bids, designing in-app UI, or running targetless market research

| Situation | Mode |
|---|---|
| Full or surface-focused ASO audit of a live app | `create` |
| Re-check after listing edits/experiments or adding a store/locale | `update` |
| Store-listing setup plan for a pre-launch app | `setup` |
| Iterative improvement toward best achievable store listing | `optimize` |

Ask once for the app identity (name, bundle ID/package name, or store URL) if omitted.

Positive:
- "Audit our iOS app's App Store listing and tell me what to fix first."
- "플레이스토어 등록정보 ASO 점검해 줘. 키워드랑 스크린샷 위주로."
- "We launch on both stores next month; give me the store listing setup plan for ko-KR and en-US."
- "앱스토어 키워드 필드 100자 어떻게 채울지 한국어로 제안해 줘."

Negative / Boundary:
- "Audit our website's SEO." -> web search-visibility deliverable.
- "Why was our app rejected under guideline 4.3?" -> compliance verdict.
- "Raise our Apple Ads bids on these keywords." -> paid campaign management.
- "Research the top fitness apps' ASO." -> use `hyper-aso` only when tied to the user's named app.

### `complexity_routing`

| Complexity | Signals | Handling |
|---|---|---|
| **Simple** | One store, one locale, one surface (keywords only or screenshots only) | **Direct**: write `report.md` and `sources.md` |
| **Complex** | Both stores, multi-locale, full audit, competitor comparison, or `optimize` | **Tracked**: maintain `flow.json` across phases |

Record `Complexity`, `Mode`, `App`, `Stores`, `Locales`, and `Proof surface` before scoring.

### `universal_intake`

Classify before scoring: `stores` (`app_store`, `google_play`, both, plus `one_store` only when named), `app_state` (`pre-launch`, `live`, `relaunch`), `locales`, `access_level` (public page, exports, App Store Connect, Play Console, third-party ASO tool, none), `allowed_action` (`audit-only`, `recommend`, `draft-copy`, `optimize-loop`), and `evaluator`. Grade every input as `official`, `live`, `console`, `tool`, `synthetic`, or `heuristic`.

### `artifact_contract`

Use the file list and phase order in `<artifact_contract>` in `SKILL.md`.

### `scoring`

Use the weights in `<scoring>` in `SKILL.md` to compute the applicable denominator.

## Resources

- Read [rules/aso-workflow.md](../rules/aso-workflow.md) at start, [rules/apple.md](../rules/apple.md) for App Store, [rules/google-play.md](../rules/google-play.md) for Google Play, [rules/listing-assets.md](../rules/listing-assets.md) for creatives, and [rules/localization.md](../rules/localization.md) for multi-locale/Korean/ONE store.
- Read [references/policy-limits.md](../references/policy-limits.md) before stating any field/asset limit, [references/keyword-research.md](../references/keyword-research.md) before keyword proposals, [references/metrics.md](../references/metrics.md) before console metrics, and [references/web-and-ai-surfaces.md](../references/web-and-ai-surfaces.md) when web-to-app links or AI surfaces apply.
- Read [references/artifact-spec.md](../references/artifact-spec.md) and [assets/report.template.md](../assets/report.template.md) before writing `.hyper/aso/[slug]/`, [references/sources.md](../references/sources.md) for claim lineage, and [rules/validation.md](../rules/validation.md) before closing.
- Render report headings and prose in Korean by default unless another language is requested. Keep field placeholders, identifiers, and values such as status tokens unchanged.

1. This `SKILL.md`, `rules/aso-workflow.md`, and store rules (`rules/apple.md`, `rules/google-play.md`).
2. `references/policy-limits.md`, `references/keyword-research.md`, `references/metrics.md`, plus `rules/listing-assets.md`, `rules/localization.md`, and `references/web-and-ai-surfaces.md` as needed.
3. `references/artifact-spec.md`, `assets/report.template.md`, `assets/runtime/check-results.jq`, and `rules/validation.md`.

## Resume and commands

Resume procedure: Before Step 0, inspect `.hyper/aso/[slug]/` (`flow.json`, `results.json`, `report.md`, `sources.md`). If an interrupted run or prior `update`/`optimize` baseline exists on disk, load `flow.json` and `results.json` first and resume from the first unfinished phase without erasing baseline or `pending` experiment records.


- **0 · `app`** Fix app identity (or ask once), stores, `app_state`, locales, mode, complexity, and `<universal_intake>`; init `flow.json` if complex/optimize
- **1 · `channels`** Establish measurement channels and confidence limits ([references/metrics.md](../references/metrics.md))
- **2 · `listings`** Collect live store pages, exported metadata, console exports, and dated limits ([references/policy-limits.md](../references/policy-limits.md))
- **3 · `findings`** Assess metadata/keywords, creatives/conversion tools, ratings/quality signals, policy risk, and web-to-app links per store/locale
- **4 · `score`** Compute observed 100-point score, verify proposed copy lengths in each store's unit (chars vs bytes), write `results.json`, and run `check-results.jq`
- **5 · `validation`** In `optimize` mode, run `<= 3` non-regressing passes (marking unfinished experiments `pending`); write final `report.md` + `sources.md`

## Limits and checks

- System/user instructions > owner console exports and live store pages > official Apple/Google policy and docs > this skill > vendor/practitioner estimates. Never promote third-party tool estimates to official rules.
- `.hyper/aso/[slug]/` with `report.md` and `sources.md` minimum, plus `results.json`, `results.js`, `dashboard.html`, and `flow.json` in complex/optimize modes.
- [rules/validation.md](../rules/validation.md) plus `check-results.jq` returning `ok` on `results.json`.

Only `optimize` mode loops (default cap: 3 iterations). Record baseline, evaluator, budget, and guards first; store experiments (`Product Page Optimization`, `Store Listing Experiments`) count only after finishing on store statistics (`pending` until then, never `kept`). Keep only non-regressing, policy-safe improvements ([rules/aso-workflow.md](../rules/aso-workflow.md)).

| Category | Required |
|---|---|
| Target & Limits | Named app + store IDs, intake fields, and dated official sources ([references/policy-limits.md](../references/policy-limits.md)) for every limit |
| Evidence & Scoring | Concrete URL/export/observation + `evidence_grade` on every `critical`/`warning` finding; denominator restricted to observed categories |
| Copy & Gate | Proposed copy measured in each store's own unit (characters vs bytes) and `results.json` passing `check-results.jq` |

- Inventing ranks/volumes/conversion rates, promoting vendor folklore to `official` rules, promising rank/featuring/approval outcomes, recommending keyword stuffing or competitor brand names or incentivized ratings, or editing live console listings without permission.

- [ ] `.hyper/aso/[slug]/` state was checked on start/resume, and app identity, stores, locales, mode, and intake were recorded first.
- [ ] Every `critical` and `warning` finding carries concrete evidence and an accurate `evidence_grade`.
- [ ] Every field/asset limit cites a dated official source, and proposed listing copy fits each store's exact unit limit.
- [ ] Scores derive solely from observed categories (`25/20/15/10/10/10/5/5`), excluding `unknown` and `not-applicable`.
- [ ] `check-results.jq` printed `ok` when `results.json` was produced, and `sources.md` + `report.md` exist on disk.
- [ ] In `optimize` mode, baseline, evaluator, budget, guards, `pending`/`discarded` iterations, and stop reason are recorded.

## Completion receipt

Use one JSON object. Keep it in existing run evidence or pass it in memory for read-only and chat work. Never add a file to a read-only target.

`skill` = `hyper-aso`

`target` and `mode` identify this run. For each key below, supply one `steps` object with `key` and a distinct `evidence` string (file and observed value, command result, or mode exclusion with reason).
List every required artifact in `outputs` with its `path` and observed `check`. For chat use the answer section as the path. All leaf values are nonblank strings.

`app` → `channels` → `listings` → `findings` → `score` → `validation`

`jq -se -f <skill-dir>/assets/runtime/check-steps.jq`

Check the real output against the requirements above first. The filter checks structure and order only. Exit 0 prints the checked keys. A missing key, duplicate proof or empty output fails. If jq 1.6+ is unavailable, compare manually and disclose the unrun check. Never change a domain failure to success.

## Sources

> Checked 2026-11-22. Modes, 100-point weights, and optimize guards follow user instruction (2026-11-22); external store limits and claims carry dated sources in [references/policy-limits.md](../references/policy-limits.md) and [references/sources.md](../references/sources.md) per `instructions/skill/SKILL_AUTHORING.md`.
