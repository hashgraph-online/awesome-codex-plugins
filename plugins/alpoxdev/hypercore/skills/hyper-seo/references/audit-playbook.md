# Search audit playbook

Use only applicable branches. Put observations in `sources.md` and decisions in `report.md`. The procedure is an audit method. Platform facts are tied to the dated sources below or the evidence map. Stop at the first missing proof for a conclusion, then continue other checks.

## Build a reproducible inventory

1. Define the business outcome, intended public URLs, language, country, device, engine and search surface. Separate an owned site, a hosted article, a marketplace listing and a map profile. Ask which location or property only if the target cannot be resolved.
2. Combine approved sitemap, navigation crawl, content export, landing pages and recent verified bot logs. Record which lists were missing. Keep original URL and final URL separately. Normalize scheme and host case and remove fragments for HTTP fetches. Preserve path case, trailing slashes and query semantics until equivalence is proven.
3. Group by template × locale × index intent. For a small set inspect all. Otherwise freeze a reproducible sample with the highest-value pages, recently changed entries, low-traffic tail, pagination, unavailable products and known exclusions. Include a healthy control per affected template. Save selection rule, counts, population and exclusions. A sample of failing URLs cannot establish a site-wide rate.
4. For each page capture `requested → status chain → final → canonical declared → canonical selected → index observation → appearance`. Record date, device, headers, raw HTML, rendered DOM and the source of each state. Use `unknown` for an inaccessible step. A browser, a bot log and a console inspection answer different questions.

## Diagnose the first broken transition

| Observation | Next check and decision | Retest |
|---|---|---|
| Published URL absent from crawl | Compare inventory with reachable internal links from the home page and relevant hubs. Separate true orphan candidates from crawler depth limits, blocked resources and external-only discovery. | Follow a descriptive `<a href>` without interacting. Compare shortest path, referring pages and broken targets before and after. |
| Discovery without fetch | Read the correct scheme, host and port's robots response and applicable user-agent group. Check DNS, redirects, capacity, CDN and verified request logs. Do not spoof identities or bypass controls. | Fetch an approved public URL normally. Confirm real crawler access separately. Private content requires access control, never a robots rule alone. |
| Fetch without content | Compare initial and rendered title, canonical, robots, visible text, links, images and structured data. Inspect failed assets, hydration, consent wall, click-only content, framework error pages and mobile parity. | Test the same URL and variant in both channels. Keep crawler rendering unknown without evidence from that engine. |
| Valid response, missing index | Compare header and HTML directives, canonical cluster, selected canonical, freshness, soft errors and engine inspection time. A blocked fetch can hide `noindex`. | Recheck the final response after deployment and the index after an observed recrawl. Do not expose private pages to diagnose exclusion. |
| Indexed, limited visibility | Split by query intent, locale, template, device, result type and date. Check demand, eligibility, competition, snippets, policy reports and tracking changes before assigning a cause. | Compare like-for-like impressions, clicks and downstream outcomes. A ranking change alone does not prove a penalty. |

### Architecture and migrations

- Define which facet combinations warrant stable, discoverable pages. Compare meaningful filters with sort, tracking, empty, calendar and session variations. Bound crawl space at the link generator. Preserve unique intent. Do not point every variant to a non-equivalent parent or block retrieval of directives the engine needs to see.
- Give paginated pages unique URLs and crawlable next links. Do not canonicalize the entire series to page one. Back infinite scroll with reachable pages. Compare item coverage, not scroll behavior alone.
- For moves, export an old → closest equivalent URL map, including valuable media and alternate languages. Test permanent one-hop redirects, link targets, canonicals, language clusters, sitemap membership and removal of staging blocks. A gone page without a replacement needs an appropriate missing response, not a redirect to home. Retain rollback ownership and compare old/new cohorts together through recrawl.
- Examine resource demand and server failures before recommending crawl-budget work. Estimate waste only from verified fetches on a defined host and window. A request count is not an index count.

### International and regional search

- Confirm distinct, stable URLs and translated primary content. Test direct requests without a locale cookie. Keep a visible language switch and avoid forcing location redirects that hide alternatives. Check fully qualified, reciprocal and self-referencing `hreflang`, language and optional region codes, optional `x-default`, same-language canonical intent and status of every returning target. Compare regional availability, currency and dates independently.
- **Naver (네이버 검색)**. Separate owned web pages from hosted Blog, Place and shopping. Check Yeti, Search Advisor ownership, robots responses, feeds, metadata and the source-description opt-out. On a server error an earlier valid robots policy can be reused temporarily. Check actual cache and request times. Keep uploads below the stated size and count boundaries. A representative image is a recommendation. Never infer an internal ranking score.
- **Daum (다음 웹문서 검색)**. Check the `DAUM` group and wildcard, page robots meta, fetch latency, errors, duplicate pages and content restrictions. Separate webmaster verification, a registration request and a dated observation of the result URL. A missing PIN, account or result is `unknown` for the unobserved step. Do not apply Naver ownership or thumbnail rules.
- **Bing**. Validate changed URLs, ownership and the receiving host before preparing IndexNow. Keep request receipt, verified crawl, index coverage and Copilot citations separate. Scope submission to changed URLs only. Never deploy the key or send the batch on audit permission.
- **Japan and China**. Identify the actual service, script and locale. Yahoo! JAPAN's URL-only result caveat illustrates why a crawl block cannot prove removal. Treat dated Baidu notices as historical context. Check a current local original before applying a policy. Absence of a translation is an evidence gap.

## Content, entities and commercial intent

1. Group real queries by task, stage, locale and expected result format. Tie each cluster to a primary landing page, evidence for demand, next user action and relevant internal links. Without query data use marked hypotheses. Inspect overlapping query-to-page pairs over the same window. Consolidate only interchangeable intent, preserving distinct purchase, support and comparison tasks.
2. Assess who produced the content, how they know, first-hand evidence, named sources, correction path, review date, sponsorship and limitations. E-E-A-T is a quality lens. For health, financial and safety decisions require qualified review and dated primary evidence. Never invent credentials, personal use, customer quotes or a numeric authority score.
3. Give a concise visible answer followed by qualifications, a primary citation and a useful next link. Check that a quotation would remain accurate without surrounding prose. For images use meaningful alternatives, stable fetchable files and actual intrinsic dimensions. For media check the watch page, thumbnail, player access, captions and transcripts where relevant. Match names, identifiers and dates across visible copy and markup.
4. Compare backlinks and references for relevance and provenance. Distinguish earned mentions from paid, affiliate and user-submitted links. Check disclosures and appropriate `rel` values. Do not buy links, generate doorway locations or recommend mass removal based on a tool's toxicity score.

### Location and commerce branches

| Target | Match and inspect | Failure handling |
|---|---|---|
| Local branch or service area | Compare actual location, public name, phone, address or real service area, time zone, exceptions to opening hours, map destination, landing page, profile and `LocalBusiness` data. Test location-specific navigation and booking. | Flag inconsistent facts by source. Do not expose a private address, fabricate branches or infer profile suspension from a missing map result. |
| Reviews | Check who wrote the review, whether it is visible, its subject, incentives, disclosure, rating scale and count. Check the engine's self-serving review restrictions. | Escalate hidden incentives or suppressed negative reviews for owner review. Do not promise stars from valid markup. |
| Product and offers | Match stable product and variant IDs, language, target country, currency, price, availability, shipping, return policy and image rights across landing page, rendered selection, structured data and dated feed. Check applicable synthetic-image labeling rules at the destination. | Distinguish a stale feed from a bad variant or currency switch. Recheck the same variant after refresh. Mark account diagnostics unknown without access. |
| Category and variants | Check crawlable variant choices and navigation. On a shared page link variants to the group. Across pages make each page's markup self-contained. Separate editorial product snippets from purchasable merchant listings. | Distinguish temporary stockouts from permanently removed items. No blanket canonical or deletion based on stock alone. |

### Spam, remediation and privacy

Record policy URL, version, jurisdiction, observed example, affected pattern, contrary example and confidence. Check scaled abuse, copied affiliate pages, reputation abuse, expired domains, cloaking, deceptive redirects and intrusive navigation. Separate suspected violations, manual-action notices and security notices. Confirm the actual property and affected paths before claiming a manual action. Fix the pattern and verify a fresh sample before preparing evidence for an authorized reconsideration. Keep submission and recovery separate. Redact queries, customer identifiers, tokens and private logs. Refer unresolved disclosure, copyright or consent obligations to a qualified owner.

## Sources

> Checked 2026-12-29. The evidence map covers S12–S30, S36–S37 and S41–S43. The sampling and recovery sequence is local guidance.

- [Search navigation and pagination](https://developers.google.com/search/docs/specialty/ecommerce/pagination-and-incremental-page-loading), [moves](https://developers.google.com/search/docs/crawling-indexing/site-move-with-url-changes), [preview directives](https://developers.google.com/search/docs/crawling-indexing/robots-meta-tag) and [traffic drops](https://developers.google.com/search/docs/monitor-debug/debugging-search-traffic-drops).
- [Local business](https://developers.google.com/search/docs/appearance/structured-data/local-business), [reviews](https://developers.google.com/search/docs/appearance/structured-data/review-snippet), [merchant listings](https://developers.google.com/search/docs/appearance/structured-data/merchant-listing) and [Schema.org ProductGroup](https://schema.org/ProductGroup). Vocabulary and engine eligibility have different scopes.
