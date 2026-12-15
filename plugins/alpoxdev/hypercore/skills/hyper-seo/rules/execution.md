# Mode and execution rules

Resolve code paths from the skill folder. Markdown links are relative to this file.

## Scope and modes

Use `hyper-seo` when the deliverable is an SEO/AEO/GEO/LLMO audit, optimization report, launch search-setup plan, or score-improvement loop for a named target.

Do not use when:
- designing landing/product UI
- running competitor/market/AI-trend research with no target site or content set
- issuing deployment go/no-go release verdicts or tuning non-search backend performance

| Situation | Mode |
|---|---|
| New full-site, single-page, technical/CWV, or AEO/GEO audit | `create` |
| Re-check after fixes or append dimensions to an existing `.hyper/seo/[slug]/` report | `update` |
| Iterative improvement toward highest achievable score | `optimize` |
| Pre-launch search and AI answer-engine setup plan for a new site | `setup` |

Ask once if no target site, page, or content inventory is named.

Positive:
- "Audit this site's SEO and check metadata and structured data."
- "Optimize our content so AI search engines can cite it."
- "Keep iterating fixes until the SEO score is as high as possible."
- "다음 달 새 홈페이지 오픈 전에 SEO·GEO·AI 크롤러 세팅 계획을 잡아줘."

Negative / Boundary:
- "Design this landing page." -> UI design deliverable.
- "Research competitor market positioning." -> market research without site audit.
- "Optimize this page's performance." -> use `hyper-seo` only when evaluated through SEO/Core Web Vitals impact.

### `complexity_routing`

| Complexity | Signals | Handling |
|---|---|---|
| **Simple** | Single-page review, one SEO element, quick metadata audit | **Direct**: write `report.md` and `sources.md` |
| **Complex** | Full-site audit, multi-page technical + content + CWV, competitor comparison, or `optimize` | **Tracked**: maintain `flow.json` across phases |

Record `Complexity: [simple/complex]`, `Mode: [create/update/optimize/setup]`, `Target: [site/page/path]`, and `Proof surface: [channels]` up front.

### `universal_intake`

Classify before scoring:
- `target_type`: `live-url`, `local-static`, `nextjs`, `react-spa`, `docs-site`, `ecommerce`, `blog`, or `app-with-marketing-pages`
- `access_level`: live URL, local files only, Search Console, analytics, field CWV, or AI citation probe
- `allowed_action`: `audit-only`, `recommend`, `edit-code`, or `optimize-loop`
- `measurement_confidence` and `evaluator` (comparable targets, rubric, tools/dates)

Assign every finding one `evidence_grade`: `official`, `live`, `field`, `tool`, `lab`, `synthetic`, or `heuristic`. Mark missing checks `unknown` and irrelevant ones `not-applicable` (excluded from denominators).

### `artifact_contract`

Use the file list and phase order in `<artifact_contract>` in `SKILL.md`.

### `audit_dimensions`

Audit relevant surfaces per [rules/seo-workflow.md](../rules/seo-workflow.md), [references/seo-checklist.md](../references/seo-checklist.md), [references/seo-fundamentals.md](../references/seo-fundamentals.md), and [references/aeo-geo-guide.md](../references/aeo-geo-guide.md): technical SEO (crawl/index, canonicals, sitemaps, robots, status/redirects); platform policy (Googlebot, Google-Extended, OAI-SearchBot, GPTBot, ChatGPT-User, Claude-SearchBot, ClaudeBot, PerplexityBot, WAF rules, snippet/X-Robots-Tag, plus target-gated Naver `Yeti`/Search Advisor and Bing/IndexNow); on-page SEO; content SEO; Core Web Vitals (LCP, INP, CLS); structured data (JSON-LD parity; separate Google FAQPage rich-result eligibility from answer-friendly visible FAQ copy); AEO; and GEO/LLMO (`llms.txt`, citable statistics, entity clarity, freshness). Evaluate Google AI features through ordinary SEO fundamentals.

### `scoring`

Use the weights in `<scoring>` in `SKILL.md` to compute the applicable denominator.

## Resources

- Read [rules/seo-workflow.md](../rules/seo-workflow.md) at run start and [rules/validation.md](../rules/validation.md) before completion.
- Read [references/seo-fundamentals.md](../references/seo-fundamentals.md) (E-E-A-T, CWV, schema), [references/aeo-geo-guide.md](../references/aeo-geo-guide.md) (AEO/GEO/LLMO, `llms.txt`), and [references/seo-checklist.md](../references/seo-checklist.md) during scanning; read [references/site-setup.md](../references/site-setup.md) only in `setup` mode.
- Read [references/artifact-spec.md](../references/artifact-spec.md) before writing `.hyper/seo/[slug]/`, [assets/report.template.md](../assets/report.template.md), and [assets/dashboard-template.html](../assets/dashboard-template.html) when rendering the dashboard.
- Render report prose and headings in Korean by default unless another language is requested. Keep the table column order and artifact keys; translate human-facing labels consistently rather than mixing their display labels with raw JSON keys.

1. This `SKILL.md` and `rules/seo-workflow.md`.
2. `references/seo-fundamentals.md`, `references/aeo-geo-guide.md`, `references/seo-checklist.md` (or `references/site-setup.md` in `setup`).
3. `references/artifact-spec.md`, `assets/report.template.md`, `assets/dashboard-template.html`, and `rules/validation.md`.

## Resume and commands

Resume procedure: Before Step 0, inspect `.hyper/seo/[slug]/` (`flow.json`, `results.json`, `report.md`, `sources.md`). If an interrupted run or `update`/`optimize` history exists, read `flow.json` and `results.json` from disk first and resume from the first unfinished phase rather than overwriting baseline history.


- **0 · `scope`** Record `Complexity`, `Mode`, `Target`, `Proof surface`, and `<universal_intake>` fields; initialize `flow.json` for complex/optimize
- **1 · `channels`** Establish available measurement channels and confidence limits
- **2 · `sources`** Collect evidence from repo files, rendered pages, headers/robots, and official docs
- **3 · `dimensions`** Audit technical SEO, crawler/platform policy, on-page, content, CWV, schema, AEO, and GEO/LLMO
- **4 · `grades`** Grade every finding (`official`/`live`/`field`/`tool`/`lab`/`synthetic`/`heuristic`) and prioritize actions
- **5 · `artifacts`** Write `results.json`, run `scripts/render-dashboard.sh` (complex/optimize), and write `report.md` + `sources.md`
- **6 · `iteration`** In `optimize` mode, run `<= 3` fix + re-audit passes keeping non-regressing gains; summarize score, limits, and next steps

## Limits and checks

- System/user instructions > target files and live observations > official platform docs > this skill > heuristics. Never promote tool/lab/synthetic/heuristic checks to official requirements.
- `.hyper/seo/[slug]/` with `report.md` and `sources.md` minimum, plus `results.json`, `results.js`, `dashboard.html`, and `flow.json` in complex/optimize modes.
- [rules/validation.md](../rules/validation.md) plus `render-dashboard.sh` schema check on `results.json`.

Only `optimize` mode loops (default cap: 3 iterations). Record baseline, evaluator, budget, and guards before editing; keep an iteration only when comparable categories improve with zero regression and zero evidence-grade promotion, marking rejected passes `discarded` ([rules/seo-workflow.md](../rules/seo-workflow.md)).

| Category | Required |
|---|---|
| Target & Intake | Named target plus mode, complexity, proof surface, and `<universal_intake>` recorded before scoring |
| Evidence | Command, URL, file path, or probe result + `evidence_grade` + `source_tier` on every `critical`/`warning` finding |
| Scoring | Total computed strictly from observed categories, excluding `unknown` and `not-applicable` |
| Output | Mode-appropriate `.hyper/seo/[slug]/` artifacts validated by `render-dashboard.sh` and `sources.md` ledger |

- Inventing scores/rankings/citations, filling `unknown` categories with guesses, promoting heuristics or lab scores to `official` requirements, guaranteeing rankings/AI citations, or acting outside target scope.

- [ ] `.hyper/seo/[slug]/` state was checked on start/resume, and target, mode, complexity, and intake fields were recorded before scoring.
- [ ] Every `critical` and `warning` finding cites concrete evidence, `evidence_grade`, `source_tier`, owner surface, and an actionable fix.
- [ ] Category scores derive solely from observed evidence (`20/20/15/15/10/10/10` weights), with `unknown` and `not-applicable` handled explicitly.
- [ ] Google AI features use ordinary SEO fundamentals, and FAQPage guidance separates rich-result eligibility from visible answer copy.
- [ ] `sources.md` records URL, date, claim, evidence class, and limits, and `render-dashboard.sh` exited `0` for complex/optimize runs.
- [ ] In `optimize` mode, baseline, evaluator, finite budget, guards, re-audit evidence, discarded iterations, and stop reason are recorded.

## Completion receipt

Use one JSON object. Keep it in existing run evidence or pass it in memory for read-only and chat work. Never add a file to a read-only target.

`skill` = `hyper-seo`

`target` and `mode` identify this run. For each key below, supply one `steps` object with `key` and a distinct `evidence` string (file and observed value, command result, or mode exclusion with reason).
List every required artifact in `outputs` with its `path` and observed `check`. For chat use the answer section as the path. All leaf values are nonblank strings.

`scope` → `channels` → `sources` → `dimensions` → `grades` → `artifacts` → `iteration`

`jq -se -f <skill-dir>/assets/runtime/check-steps.jq`

Check the real output against the requirements above first. The filter checks structure and order only. Exit 0 prints the checked keys. A missing key, duplicate proof or empty output fails. If jq 1.6+ is unavailable, compare manually and disclose the unrun check. Never change a domain failure to success.

## Sources

> Checked 2026-11-09. Modes, 100-point weights, and optimize guards follow user instruction (2026-08-20) and [rules/seo-workflow.md](../rules/seo-workflow.md); external platform facts carry per-claim dates in `references/*.md` per `instructions/skill/SKILL_AUTHORING.md`.
