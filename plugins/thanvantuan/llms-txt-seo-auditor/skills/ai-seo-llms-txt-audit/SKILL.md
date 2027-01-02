---
name: ai-seo-llms-txt-audit
description: Audit public websites and web repositories across 10 Technical SEO and AI-Search readiness checks (/llms.txt, robots.txt AI crawler directives, Schema.org JSON-LD, sitemap.xml, OpenGraph, canonical tags, HTTPS headers, SPA Soft-200 fallbacks, and WAF bot challenges) and author compliant fixes for Next.js, Astro, Shopify, WordPress, and Cloudflare Workers.
---

# Technical SEO & AI-Search Readiness Audit

Use this skill whenever a user asks to audit a website for AI search visibility (ChatGPT Search, Perplexity, Claude), diagnose missing `/llms.txt`, check `robots.txt` AI crawler directives, validate Schema.org `JSON-LD`, or fix SEO signals in a frontend repository.

## 1. Run a Live 10-Point Audit

Pick either the bundled remote MCP tool or the zero-dependency CLI:

- **MCP tool:** Call `audit_website_seo_ai` with `{ "url": "https://example.com", "lang": "en" }` via the bundled `llms-txt-seo-auditor` MCP server.
- **CLI (Node.js >= 20, local pinned plugin checkout):**
  ```bash
  node "${CLAUDE_PLUGIN_ROOT}/bin/cli.mjs" https://example.com --json
  ```

Never test private/internal IPs, `localhost`, or credentialed URLs. Read [LICENSE](LICENSE) for MIT usage terms.

## 2. Diagnose Failure Patterns Accurately

Evaluate the 10 returned signals and three common false-positive edge cases:

1. **WAF / Bot Challenge (`wafChallenge: true`, HTTP `403`/`429`/`503`):**
   - Do not optimize HTML tags first if automated crawlers receive a challenge page.
   - Recommend allowlisting `OAI-SearchBot`, `GPTBot`, `ClaudeBot`, `PerplexityBot`, and `Googlebot` in CDN/WAF rules, or verifying static `.txt`/`.xml` paths bypass JS challenge middleware.
2. **SPA Soft-200 HTML Fallback:**
   - Single-page apps (Next.js rewrites, Vercel/Netlify/Cloudflare Pages catch-all rules) often return `HTTP 200` `text/html` HTML shells for `/llms.txt` and `/robots.txt`.
   - Ensure static assets (`public/robots.txt`, `public/llms.txt`, `public/sitemap.xml`) are served with `text/plain` or `text/markdown`, not intercepted by client-side routers.
3. **`sitemapindex` vs. `<urlset>` Catalog Mapping:**
   - If the site serves a `<sitemapindex>` (common on Shopify, WooCommerce, and large blogs), inspect discovered child `<loc>` URLs (`sitemapUrls`) before writing `/llms.txt`.

## 3. Author Compliant Fixes by Stack

Apply only the missing artifacts to the user's repository:

- **`public/robots.txt`:** Include `User-agent: *`, explicit `Allow: /` rules for `GPTBot`, `OAI-SearchBot`, `ClaudeBot`, `PerplexityBot`, and `Google-Extended`, disallow private checkout/cart/admin paths, and declare `Sitemap: https://<host>/sitemap.xml`.
- **`public/llms.txt`:** Use clean Markdown (`# Site Title`, blockquote summary, and `## Core Pages` bullet links `- [Title](https://...)` mapped from live sitemap URLs). Keep `/llms.txt` factual and concise.
- **Metadata & JSON-LD `<head>` Patch:**
  - Keep `<title>` between 20 and 70 characters and `<meta name="description">` between 60 and 170 characters.
  - Ensure 1 primary `<h1>`, `rel="canonical"`, `og:title`, `og:image`, and a valid `<script type="application/ld+json">` (`WebSite`, `Organization`, `SoftwareApplication`, or `Product` matching visible page text).
  - Target framework locations:
    - **Next.js App Router:** `public/{robots.txt,llms.txt}` + `app/layout.tsx` metadata export + `app/sitemap.ts`.
    - **Astro / Vite / Static HTML:** `public/` directory + base layout `<head>`.
    - **Shopify:** `layout/theme.liquid` `<head>` + `robots.txt.liquid` or app route for `/llms.txt`.
    - **Cloudflare Workers:** Dedicated route handlers for `/robots.txt`, `/llms.txt`, and `/sitemap.xml` with explicit `Content-Type` headers.

## 4. Re-Verify Score After Edits

After deploying or starting a public preview, re-run `audit_website_seo_ai` (or `node "${CLAUDE_PLUGIN_ROOT}/bin/cli.mjs" <url> --min-score 90`) and report before/after scores with exact failing check IDs if any remain.
