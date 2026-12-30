# Measurement and experiments

Use when diagnosing a change, designing a test, measuring AI visibility or setting up monitoring. State the decision this measurement can change. Distinguish the site's audit score, the provider's reported metrics and business outcomes throughout.

## Define comparable observations

- Freeze property, search surface, canonical URL group, intended query cluster, user country, language, device, time zone, complete dates, data latency, units and filters. Save the extraction date, tool version and any sampling, privacy suppression, API truncation or tracking gaps.
- Record impressions and clicks from the same grouping. `CTR = sum(clicks) / sum(impressions)` when impressions are positive. Never average row percentages. Explain percentage points versus relative change. With a zero baseline leave relative change undefined. A missing day, suppressed row or failed export is not a measured zero.
- Search Console clicks, analytics sessions, verified crawler requests, conversions and cited answers use different units. Check consent, attribution model, redirects, tracking releases and referrer loss. Reconcile time zones and landing-page mapping before comparing. Do not join personal histories, infer the source of direct traffic, or add overlapping populations.
- If asked for both CTR and exact prompt positions, return aggregate CTR for the supported scope when authorized data exists. Mark only the unsupported breakdown unavailable. If the requested feature cannot be isolated from the broader AI report, state that scope difference before showing the aggregate.
- For Core Web Vitals record mobile and desktop separately, URL versus origin, field window and sample coverage. At p75 use LCP ≤ 2.5 s, INP ≤ 200 ms and CLS ≤ 0.1 for the good range. Missing URL-level data stays unknown at that level. Use a repeatable lab trace to isolate the LCP resource and delay, long interaction tasks or layout shifts. Lighthouse scores and TBT cannot replace field INP. Retest lab changes immediately and field outcomes after sufficient new observations.

## AI surfaces and answer accuracy

| Surface | Measure | Do not infer |
|---|---|---|
| Google AI Overviews and AI Mode | Search Console generative AI report for the appropriate property and type. Separate Insights query groups and impression share from API dimensions. | Exact prompts, answer text, citation position or unique citations from impressions. |
| Gemini app | If permitted, record product, available grounding mode, model, date, region, visible links and support for each claim. | Search Console coverage, or the app's behavior from a Google Search result. |
| Bing and Copilot | Use the AI Performance view where available. Record date range, reported citations, cited pages, sampled grounding queries and the definition of any preview metric. | One citation per answer, total prompt volume, ranking, all Copilot clients or downstream visits. |
| ChatGPT, Claude and Perplexity | Separate automatic discovery, user fetch and dated answer observations by product. Record changes of engine, browsing mode and authentication state. | A training allowance, bot hit or referral as proof that a particular answer cited the page. |

Freeze a small prompt panel before probing. Include branded and unbranded, information and purchase, regional variants and a negative control. Record literal sanitized prompts, run ID, model if disclosed, date, mode, locale, repetitions and target URL matching rules. Use fresh comparable sessions without hidden brand hints. Do not submit confidential questions or automate services without permission. If unavailable, save the panel as `not-run`.

For each successful answer distinguish `mention`, `linked`, `supports`, `contradicts` and `unreadable`. Open each cited URL, follow allowed redirects, identify the exact claim and compare it with a dated supporting passage. Check entity, quantity, geography and timeframe. A link to the right host can still misrepresent the source.

- `link rate = valid answers linking the target at least once / valid answers`. Report no-answer responses, refusals, timeouts and invalid runs separately, with the validity rule fixed before testing. Report both counts and rates. Zero valid answers means unknown.
- `support rate = supported claim–citation pairs / inspected pairs`. List inaccessible pairs separately and show inspection coverage. Keep unique cited pages, raw link count and answers with links distinct. Report variation across days, engines and prompts. Repeated samples from one prompt are clustered.
- Example: five attempts yield two timeouts, one answer linking twice, one mention only and one answer with neither. The valid-answer link rate is `1/3`, coverage is `3/5`, and two links still need claim checks. No trend follows from this panel alone.

## Diagnose a drop before recommending edits

1. Confirm the export is complete, compare matched weekdays and seasonal periods, check the measurement deployment and identify the first affected segment. Keep an unaffected comparison group.
2. Split demand and visibility (impressions), selection (clicks/CTR), landing sessions and conversion. Inspect indexing and canonical changes, template releases, outages, device shifts, result features, market demand and policy notices. Describe competing explanations with evidence for and against each.
3. Prioritize a measured block before speculative copy changes. State what next observation would change the diagnosis. If unrelated changes coincide, report association and uncertainty.

## Design an experiment

- Predeclare hypothesis, unit of assignment, eligibility, pre-period, primary metric, minimum useful effect, uncertainty method, exposure and stopping rule. Keep allocation, exclusions and the planned analysis before seeing outcomes. Without traffic or variance estimates, label feasibility unknown.
- For an SEO test use comparable URL or template clusters. Stratify by history, intent, locale and volume. Randomize clusters when feasible. Check balance, pre-trends, spillover from links, competing pages and differential recrawl. Distinguish a user-level conversion A/B test from a search-visibility experiment. Never target bots with different content.
- For alternate-URL user tests, follow the engine's temporary redirect and canonical guidance, limit duration and remove variants afterward. Do not canonicalize distinct pages in an SEO cluster test to the control.
- Record exposure from actual deployment and recrawl. Compare equal complete windows. For comparable group means an illustrative difference-in-differences is `(test_after − test_before) − (control_after − control_before)`. Report units, group sizes, assumptions, confidence interval with clustering at the assignment unit and concurrent changes. Without credible parallel trends this contrast is descriptive. Avoid repeated unplanned significance checks.
- Decide keep, revert or inconclusive. Guard indexability, conversions, latency, accessibility, consent and policy. A null result does not prove equivalence. A higher internal score alone cannot establish causal lift. Never promise an effect from a case study.

## Monitoring and automation

Use authorized read-only exports by default. Save a sanitized request manifest and immutable observations. Check API scope, pagination, row limits, aggregation and time zone. Stop on denied access. Honor rate limits and `Retry-After`, cap retries and mark partial runs. Never commit credentials, automate unapproved queries, alter console settings or submit URLs as part of monitoring.

For the Search Analytics query method, `scope: "generativeAi"` is a **subset** of overall traffic. Use `type` of `web`, `webMultimodal` or `discover`. A report can use `page`, `country`, `device`, `date`, clicks, impressions and CTR. Omit `query` and position. The December release states that historical data starts 2026-05-18. Check current limits on every integration. A request shape for a permitted property follows.

```json
{"startDate":"2026-12-01","endDate":"2026-12-07","type":"web","scope":"generativeAi","dimensions":["page","date"],"rowLimit":1000,"startRow":0}
```

Recommended starting cadence, adjustable to traffic and change frequency: on releases compare response, robots, canonical and schema fixtures. Daily flag widespread blocks and failed exports. Weekly compare complete cohorts, links, clicks and selected AI answers. Monthly reassess content decay, local facts, experiments and policy changes. For each alert record denominator, baseline, minimum volume, tolerance, duration, owner, next check and rollback trigger. Test a known broken and a healthy sample before enabling any alert.

## Sources

> Checked 2026-12-29. S1–S11, S31–S36 and S38–S40 in the evidence map. Rates, experiment design and cadence above are local operating conventions.

- [Search Analytics query](https://developers.google.com/webmaster-tools/v1/searchanalytics/query), [December API release](https://developers.google.com/search/blog/2026/12/search-console-api-ai-platforms) and [reporting changes](https://developers.google.com/search/blog/2026/12/search-generative-ai-insights).
- [Web Vitals](https://web.dev/articles/vitals), [CrUX methodology](https://developer.chrome.com/docs/crux/methodology), [Google website testing](https://developers.google.com/search/docs/crawling-indexing/website-testing) and [a controlled link experiment](https://www.searchpilot.com/resources/case-studies/server-side-rendering-internal-links). The experiment applies to its own treatment and population.
