# Technical SEO & AI Crawler Checks

`scripts/site_seo_aeo_check.py` covers automated public-HTML checks using Python's standard library. Use this reference to interpret findings and cover manual checks the script cannot inspect.

## Interpreting `site-check.json`

### 1. AI crawler access (`robots.txt` + live CDN probe)
- **Search / citation crawlers (usually allow if you want visibility):** `OAI-SearchBot`, `ChatGPT-User`, `Claude-SearchBot`, `Claude-User`, `PerplexityBot`, `Googlebot`, `Bingbot`.
- **Training crawlers (business policy choice):** `GPTBot`, `ClaudeBot`, `Google-Extended`, `Applebot-Extended`, `CCBot`. Blocking training crawlers does not automatically block search bots if search bots are explicitly allowed, EXCEPT when a wildcard `User-agent: *` disallow or WAF rule blocks them too.
- **Silent CDN blocks:** Many hosts leave `robots.txt` open while a firewall or bot-mitigation rule returns HTTP `403`, `429`, `503`, or a JS challenge page to AI crawler user agents. The live probe catches this mismatch directly.

### 2. JS-only rendering and SPA catch-alls
- Many AI crawlers fetch raw HTML without executing heavy client-side JavaScript.
- If two distinct URLs return byte-identical HTML, or the raw HTML contains an empty `<div id="root"></div>` with fewer than ~80 visible words, flag **client-side rendering risk** rather than reporting "duplicate title tags".

### 3. Pricing as plain text
- Buyers constantly ask AI about pricing and plan limits.
- If `/pricing` returns no currency/price signals in raw HTML (for example because a JS calculator or pricing image loads after hydration), AI engines either skip the brand on price prompts or pull stale prices from third-party review sites.

### 4. On-page SEO hygiene across crawled pages
- **Status codes:** Flag any 4xx/5xx URLs still listed in the XML sitemap or linked internally.
- **Titles & meta descriptions:** Flag missing, duplicate across non-SPA pages, or truncated (`> 65` chars title, `> 165` chars meta).
- **Headings:** Flag missing `<h1>` or multiple `<h1>` tags.
- **Canonicals & indexability:** Flag missing canonicals, canonical URLs pointing to the wrong host or unrelated page, and accidental `noindex` meta or `X-Robots-Tag` headers on money pages.
- **Structured data (JSON-LD):** Confirm valid JSON-LD (`Organization`, `SoftwareApplication`/`Product`, `FAQPage`, `Article`, `BreadcrumbList`) matching visible on-page copy. Flag syntax errors.
- **Internal links:** Flag thin pages (<300 words of real copy), dead-end pages (0 internal outlinks), and orphan pages (0 internal inlinks from other crawled pages).

### 5. `llms.txt` and XML sitemaps
- `llms.txt` is low-effort to maintain (a concise Markdown index of key product, pricing, docs, and comparison URLs), though major crawlers still rely primarily on standard HTML, sitemaps, and links. Note whether `/llms.txt` exists without overstating its impact.
- Sitemaps should return HTTP 200, list only canonical indexable URLs, and avoid fake `lastmod` timestamps stamped identically on every URL.

## Manual checks the script cannot see

Mention these clearly under site checks / next steps if relevant:
1. **Google Search Console:** Indexing exclusions ("Crawled - currently not indexed", soft 404s, manual actions) and real query impressions/clicks.
2. **Bing Webmaster Tools:** Index coverage matters because multiple AI search surfaces draw from Bing's index alongside their own crawlers.
3. **Server / CDN access logs:** Confirm real hits (HTTP 200 vs 403/404) from `OAI-SearchBot`, `ClaudeBot`, `PerplexityBot`, and `Googlebot`.
4. **Dead URLs still cited by AI:** Check only verified public `https://` URLs belonging to the user's canonical domain (never follow unverified third-party destinations, localhost/private IPs, or URLs containing embedded credentials) to confirm none return 404 or redirect to an unrelated homepage.

## Manual checks without Python

Ask for the public homepage, robots file and sitemap from the site owner or inspect their supplied copies. Compare the declared paths and page titles to the supplied HTML. Mark unavailable pages, live crawler responses and unsampled URLs as unmeasured. Keep third-party sitemap addresses out of the crawl.
