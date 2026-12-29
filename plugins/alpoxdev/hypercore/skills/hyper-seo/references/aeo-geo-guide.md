# AEO/GEO/LLMO Strategy Guide

**Purpose**: AI search optimization reference for AEO/GEO phases.
**Last verified**: 2026-12-29 for provider controls and reporting. Individual older observations in the ledger retain their own dates.

## Contents

- Evidence Discipline
- Official Caveats
- Terminology
- SEO vs AEO vs GEO
- AEO Strategy
- GEO Strategy
- Platform Policy Matrix
- Search Console AI Inclusion Controls (`official`)
- Generative AI Performance Report (`official`)
- Bot Purpose vs Observed Access (`official` + `field`)
- llms.txt
- Measurement KPIs
- Practical Optimization Order
- Source Ledger

## Evidence Discipline

Label every AEO/GEO recommendation by evidence tier:

| Tier | Meaning | Examples |
|------|---------|----------|
| `official` | Platform/vendor documentation or policy | Google AI features guidance, OpenAI crawler docs |
| `live` | Dated observation of a public response | Final URL, served headers or visible result captured directly |
| `field` | Real user/search data from Search Console, analytics, server logs, or verified AI citations | Search Console performance, AI referral logs |
| `tool` | Deterministic tool output | Rich Results Test, PageSpeed Insights, schema validator |
| `lab` | Controlled but simulated measurement | Lighthouse, local crawler, static render checks |
| `synthetic` | Prompt/citation probes against AI engines | Repeated ChatGPT/Perplexity/Gemini citation prompt set |
| `heuristic` | Editorial inference | Whether a list or table would improve the answer |

Do not present heuristic or synthetic findings as guaranteed ranking/citation factors. Record confidence (`high`, `medium`, `low`) separately from severity.

## Official Caveats

- Google applies ordinary Search fundamentals to AI Overviews and AI Mode. Its current optimization guide does not require special schema, `llms.txt` or a fixed passage size. Check the actual page and property conditions below.
- A page still needs to be indexed and snippet-eligible to appear as a supporting link in Google AI features, and the property must be included in the Search Console generative AI setting.
- `nosnippet` and `max-snippet` also limit how much page content Google AI Overviews and AI Mode may use as direct input.
- Google's spam policies apply to attempts to manipulate generative AI responses (clarified 2026-05-15).
- Inspect only the tokens the provider documents. OpenAI and Anthropic describe separate purposes. Perplexity distinguishes search from user fetch. A training block does not prove search exclusion. Even a crawler block is not proof that no answer can mention a URL.
- `llms.txt` is an optional proposed content map. Google Search ignores it. A log study describes its own sample, not coverage of all services.

## Terminology

| Term | Full Name | Definition |
|------|-----------|------------|
| **AEO** | Answer Engine Optimization | Making visible page content easy to extract as a direct answer |
| **GEO** | Generative Engine Optimization | Improving the chance that AI-generated answers cite, mention, or ground on a source |
| **LLMO** | Large Language Model Optimization | Making content easier for LLMs and retrieval systems to parse, understand, and reuse accurately |
| **AIO** | AI Optimization | Umbrella term; avoid using it when AEO/GEO is more precise |

## SEO vs AEO vs GEO

| Criteria | SEO | AEO | GEO |
|----------|-----|-----|-----|
| **Goal** | Crawlability, indexability, ranking, search appearance, CTR | Direct answer/snippet/voice-style extraction | AI answer citation, brand mention, source selection |
| **Best evidence** | Search Console, crawl/index status, field CWV, structured data validation | Snippet controls, visible Q&A/answer blocks, FAQ/QAPage validity | Query/prompt probes, citation frequency, official crawler access, source diversity |
| **Risk** | No ranking/indexing guarantee | Google FAQ rich results are no longer shown (since 2026-05-07) | Black-box systems vary; results need confidence labels |

## AEO Strategy

### Direct answer blocks (`heuristic`)

- Put a concise answer near the top of sections that target question-like queries.
- Use question-matching H2/H3 headings when natural.
- Favor visible text, short paragraphs, lists, comparison tables, and definition/procedure blocks.
- Match the answer length to the question and preserve scope, evidence and qualifications when excerpted.

### FAQ and Q&A (`official` + `heuristic`)

- Use visible FAQ content when the page genuinely answers common questions.
- Google FAQ rich results are no longer shown in Google Search as of 2026-05-07. FAQ content may still help users and answer extraction, but do not promise Google FAQ rich results.
- Use `QAPage` instead of `FAQPage` when users can submit multiple answers to one question.
- Structured data must match visible content and must not mark up hidden, irrelevant, or misleading information.

## GEO Strategy

Treat GEO tactics as experiments. The original GEO benchmark, C-SEO Bench and the two-market citation study use different tasks, retrieval systems and measures (S38–S40). The latter separates retrieval from source selection. Do not transfer a benchmark lift, a correlation or a null result to a live site.

### GEO CORE Framework (`heuristic`)
This is a local audit mnemonic, not an official platform framework or validated ranking model.

| Dimension | What to inspect | Evidence examples |
|-----------|-----------------|-------------------|
| Context | Complete background, definitions, related concepts | Topic coverage map, query fan-out gaps |
| Organization | Extractable hierarchy, tables/lists, short sections | H2/H3 scan, answer block detector |
| Reliability | Sources, dates, author/site trust, factual verifiability | Citations, author bio, organization schema, external references |
| Exclusivity | Original research, proprietary data, unique examples | First-party benchmarks, case studies, original screenshots/data |

### Citation-ready content (`synthetic`/`heuristic` unless probed)

- Write short, self-contained statements that can be cited without surrounding context.
- Add dates, source names, and links for factual claims.
- Prefer original data, comparisons, benchmark tables, and clearly scoped definitions.
- Avoid creating pages only to manipulate AI answers; keep people-first usefulness as the primary goal.

### Query fan-out simulator

When a coverage experiment is useful, generate a proportionate subquery set across the following categories. `10–30` is an optional working range for broad topics, not a required platform behavior:

- definitions and beginner questions
- comparisons and alternatives
- pricing, risk, limitations, and implementation questions
- entity/brand/product questions
- local, industry, or YMYL-specific variants when relevant

Record uncovered subtopics in `results.json.query_fanout` and turn them into prioritized content recommendations.

### AI citation probe

If the runtime and user permissions allow it, run a stable prompt set across AI search engines and record:

- engine, date, region/language, prompt text, and sample size
- cited URLs, brand mentions, sentiment, and competitor share of voice
- repeated-run volatility and confidence. Count answers with links separately from mentions, supported claim pairs and errors. See [measurement.md](measurement.md) for units, exclusions and a worked example.

If probing is unavailable, save the prompt pack as `not-run` rather than pretending the signal exists. Do not infer ChatGPT citations from Google rankings; the overlap is partial and engine retrieval differs.

## Platform Policy Matrix

| Platform / bot | Primary purpose | Optimization implication |
|----------------|-----------------|--------------------------|
| Googlebot | Google crawling/indexing/search snippets | Must allow important indexable pages and resources unless intentionally excluded |
| Google-Extended | Controls specified training and grounding uses outside Search, including applicable Gemini uses | Check the current token scope. Keep Search Console participation, Gemini app tests and search rankings separate |
| OAI-SearchBot | ChatGPT Search inclusion | Allow when ChatGPT Search visibility is desired |
| GPTBot | OpenAI model training | Can be allowed or blocked independently from OAI-SearchBot |
| ChatGPT-User | User-triggered fetches | Not a normal automatic search crawler; robots.txt may not apply; document separately |
| Claude-SearchBot / ClaudeBot / Claude-User | Anthropic search indexing / model training / user-triggered fetches | Allow Claude-SearchBot for Claude search visibility; ClaudeBot is a separate training decision |
| PerplexityBot / Perplexity-User | Perplexity search results (not model training) / user-triggered fetches | Allow PerplexityBot for Perplexity visibility; Perplexity-User generally ignores robots.txt |
| Applebot-Extended / Meta-ExternalAgent / CCBot | Additional provider-specific uses, including downstream reuse | Verify each current policy before classifying. A usage token need not issue its own requests. Common Crawl access does not establish a particular model’s use |
| CDN or WAF bot rules | Edge-level allow, block, or charge decisions | A CDN default that blocks AI crawlers can override robots.txt intent; check the edge separately |

## Search Console AI Inclusion Controls (`official`)

Google surfaces generative AI inclusion as a per-property setting, not a ranking signal.

| Aspect | What to record | Why it matters |
|--------|----------------|----------------|
| Location | Settings > Search generative AI in the property | This is where inclusion is controlled, not in robots.txt |
| States | Included, excluded, or inherited from a parent property | Record the observed state and whether it was set locally or inherited |
| Targets | AI Overviews, AI Mode, Discover | One property can be included in one surface and excluded from another |
| Default | A property is included or inherits unless someone excluded it | Absence of an explicit choice is not evidence of exclusion |
| Separation | Distinct from `Google-Extended`, which governs AI product and training use | Blocking training is not an inclusion decision, and inclusion is not a training allowance |
| Ranking | Not a ranking or inclusion signal for ordinary Search | Do not present it as an SEO lever |

Audit the policy and the live setting as two separate items. Per-property access conditions can leave the setting unreadable, so a missing value is `unknown`, not a finding that inclusion is disabled.

## Generative AI Performance Report (`official`)

Use the current [Search Analytics method](https://developers.google.com/webmaster-tools/v1/searchanalytics/query) and [measurement procedure](measurement.md). A reported impression, a click and an observed citation are distinct events.

| Aspect | What to record | Why it matters |
|--------|----------------|----------------|
| Dimensions | Page, country, date, device | Individual queries and average position are unavailable for this scope |
| Date handling | Record the reporting time zone and complete dates | Keep incomplete days and missing rows separate from zero |
| Availability | Verify permission, property, search type and history | The December release documents history from 2026-05-18. An unavailable report remains unknown |
| Aggregation | `generativeAi` is a subset of overall traffic for eligible types | Never add the subset back to the total |
| Collection | Search Analytics API `scope: "generativeAi"` with `web`, `webMultimodal` or `discover` | Use only authorized reads. Check filters and aggregation before comparing |
| Export caveat | Preserve the provider’s missing-value markers before export | Do not treat a placeholder converted to zero as a measured value |
| Meaning | Impressions, clicks and CTR. Insights also groups queries and reports impression share | Do not reconstruct raw prompts or treat these metrics as verified citations |

## Bot Purpose vs Observed Access (`official` + `field`)

Keep four channels separate, because each one answers a different question.

| Channel | Evidence tier | Question it answers |
|---------|---------------|---------------------|
| Published policy | `official` | What the vendor says the bot is for |
| Crawl configuration | `tool` | What the site currently allows in robots.txt, meta, or headers |
| Observed requests | `field` | What actually reached the origin |
| Observed citations | `synthetic` | Whether answers cited the source |

- A robots allowance is not evidence of crawling, and crawling is not evidence of citation.
- `OAI-SearchBot`, `GPTBot`, and `ChatGPT-User` have different purposes. `ChatGPT-User` is not an automatic crawler, so absent requests from it are not a defect.
- Exclude `OAI-AdsBot` from search-visibility findings.
- For an irrelevant service record `not-applicable`. For an applicable service without evidence record `unknown`.

## llms.txt

Use `llms.txt` as an optional, low-risk content map:

```text
# llms.txt
> Site: example.com
> Description: One-line site description

## Core pages
- /about: Company overview
- /docs: Technical documentation
- /blog/key-topic: Best overview of the topic
```

Rules:

- Do not mark missing `llms.txt` as critical by default, and never score its presence as a ranking or citation factor.
- Consider it for documentation sites, developer tools, API references, or content-heavy products only when a maintained content map has clear user or retrieval value for coding agents.
- Keep it aligned with canonical URLs and sitemap priorities.
- Check verified access logs before claiming a fetch. Logs do not establish downstream use.

## Measurement KPIs

| KPI | Description | Preferred evidence |
|-----|-------------|--------------------|
| AI Citation Frequency | How often target URLs are cited in AI answers | Synthetic probes or AI visibility tools |
| Brand Mention Rate | Valid answers naming the entity / valid answers | Dated prompt panel with entity disambiguation. A referral alone cannot show an answer mentioned the brand |
| Share of Voice | Citation/mention share vs competitors | Repeated prompt set with competitors |
| AI Overview Inclusion | Whether Google AI features include links to the site | Search Console generative AI performance report plus manual SERP evidence |
| Bing AI Citations | Citations, cited pages, and grounding queries in Copilot and Bing AI answers | Bing Webmaster Tools AI Performance and Citation Share (preview) |
| Citation Sentiment | Positive/neutral/negative framing | Manual or tool-assisted review |
| AI-referred Conversion | Conversions from AI/search referrers | Analytics custom channel for AI assistants and server logs; AI app traffic often arrives as direct |

## Practical Optimization Order

1. Ensure indexability, crawlability, canonical correctness, and snippet eligibility.
2. Verify visible content quality, trust signals, and structured data parity.
3. Add answer blocks and Q&A content where useful to humans.
4. Build citation-ready sections with sources, original data, and clear entities.
5. Audit platform crawler policies with search and training tokens kept apart (OAI-SearchBot vs GPTBot, Claude-SearchBot vs ClaudeBot), and check the CDN or WAF layer.
6. Optionally add `llms.txt` for content maps.
7. Run query fan-out and citation probes when access allows, then iterate using `score_history` and `best_run`.

## Source Ledger

| Source | Accessed | Supports | Caveat |
|---|---|---|---|
| https://developers.google.com/search/blog/2026/12/search-generative-ai-insights | 2026-12-29 | Clicks, CTR and Insights query groups | Aggregations only |
| https://developers.google.com/search/blog/2026/12/search-console-api-ai-platforms | 2026-12-29 | Generative AI data in the Search Analytics API | Check search type and history |
| https://developers.google.com/webmaster-tools/v1/searchanalytics/query | 2026-12-29 | Current scope, aggregation and response fields | Access required for real measurements |
| https://developers.google.com/search/docs/fundamentals/gen-ai-controls | 2026-12-29 | Training, grounding and Search controls | Not a ranking factor |
| https://developers.openai.com/api/docs/bots | 2026-07-28 | OAI-SearchBot/GPTBot/ChatGPT-User purpose separation | Bot strings and policies can change |
| https://llmstxt.org/ | 2026-07-28 | Format and stated intent of the llms.txt proposal | Proposal, not a standards-body or ranking contract |
| https://arxiv.org/abs/2311.09735 | 2026-07-28 | Origin and benchmark scope of GEO research | 2023 benchmark result is not a live-engine guarantee |
| https://support.google.com/webmasters/answer/16908024 | 2026-09-21 | Search Console generative AI inclusion controls and their per-property states | A setting audit is not a ranking or traffic guarantee; unreadable settings stay `unknown` |
| https://support.google.com/webmasters/answer/16984139 | 2026-09-21 | Historical reporting and export behavior | Exposure counts are not citation measurements; exported `0` may be an unset value |
| https://developers.google.com/search/docs/fundamentals/ai-optimization-guide | 2026-12-29 | Generative AI optimization is still SEO; chunking and llms.txt can be ignored; inclusion setting is required | Google surfaces only |
| https://developers.google.com/search/updates | 2026-11-03 | Spam policies apply to generative AI responses (2026-05-15) | Changelog wording is brief |
| https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler | 2026-11-03 | ClaudeBot, Claude-SearchBot, and Claude-User purposes | Bot strings and policies can change |
| https://docs.perplexity.ai/docs/resources/perplexity-crawlers | 2026-12-29 | PerplexityBot is not used for model training; Perplexity-User generally ignores robots.txt | Vendor statement |
| https://blogs.bing.com/webmaster/2026/2/Introducing-AI-Performance-in-Bing-Webmaster-Tools-Public-Preview/ | 2026-11-03 | Bing AI Performance citation reporting | Public preview |
| https://arxiv.org/abs/2506.11097 | 2026-11-03 | Most conversational SEO methods are ineffective; traditional SEO stays effective | Benchmark setting |
| https://arxiv.org/abs/2610.15033 | 2026-11-03 | Retrieval explains about 32% of ChatGPT citation variation against 2.8% for page properties | Preprint, two markets |
| https://ahrefs.com/blog/how-stable-are-ai-citations/ | 2026-11-03 | 50-83% of citations disappear the next day; about 75% return within 20 days | Vendor study |
| https://ahrefs.com/blog/llmstxt-study/ | 2026-11-03 | 97% of published llms.txt files received no requests in May 2026 | Vendor study |

## Sources

> Checked 2026-12-29. The source ledger above is the dated record. See [the evidence map](evidence-map.md) for current controls, reporting and contrary research. Historical rows do not supersede later corrections.
