# FinHot MCP & Public Financial Intelligence API

[![Website](https://img.shields.io/badge/Website-FinHot%20EN-0f172a)](https://finhot.wangdada8208.xyz/en)
[![Chinese Edition](https://img.shields.io/badge/中文版-金融热榜-1d4ed8)](https://finhot.wangdada8208.xyz/zh)
[![MCP](https://img.shields.io/badge/MCP-Streamable%20HTTP-059669)](https://finhot.wangdada8208.xyz/en/agent)
[![OpenAPI](https://img.shields.io/badge/OpenAPI-3.1-6366f1)](https://finhot.wangdada8208.xyz/openapi-v1.json)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)

[中文说明](./README.zh-CN.md)

Connect AI agents, coding assistants, and financial workflows to **[FinHot](https://finhot.wangdada8208.xyz/en)** — a signal-first, bilingual (English & Chinese) China and global financial market intelligence stream clustered by story across 27 primary regulatory filings and financial wires, with a daily brief published at 08:00 UTC+8.

**No API key required.** All MCP tools, REST API v1 endpoints, Agent Markdown endpoints, `llms.txt`, and RSS feeds are anonymous and read-only. Registry and directory distribution evidence is preserved under [Third-party directory evidence](#third-party-directory-evidence). It is not an endorsement or security audit.

**Trust & transparency:** [Terms of Use](https://finhot.wangdada8208.xyz/en/terms), [Privacy Policy](https://finhot.wangdada8208.xyz/en/privacy), and [Feedback](https://finhot.wangdada8208.xyz/en/feedback).

**GitHub-hosted doc mirrors** (for networks where the live host times out; snapshot `2026-12-27`, canonical live docs stay at `finhot.wangdada8208.xyz`): [Agent Guide (`docs/llms-full.txt`)](./docs/llms-full.txt) · [OpenAPI 3.1 Spec (`docs/openapi-v1.json`)](./docs/openapi-v1.json) · [Methodology (`METHODOLOGY.md`)](./METHODOLOGY.md).

## Remote MCP Server

- **Endpoint**: `https://finhot.wangdada8208.xyz/api/mcp`
- **Transport**: Remote Streamable HTTP. The live initialize handshake returns MCP `2025-06-18` and server `finhot` v4.0.0.
- **Authentication**: None (read-only public access)
- **Languages**: Pass `"lang": "en"` for English or `"lang": "zh"` for Chinese in any tool call.

### Quick Setup

#### Cursor / Windsurf / Cline / Claude Desktop (Streamable HTTP)

```json
{
  "mcpServers": {
    "finhot": {
      "url": "https://finhot.wangdada8208.xyz/api/mcp"
    }
  }
}
```

#### Claude Code / CLI

```bash
claude mcp add --transport http finhot https://finhot.wangdada8208.xyz/api/mcp
```

#### Raycast

FinHot is included in Raycast's official Model Context Protocol Registry as `finhot`. In Raycast, open the registry and search for **FinHot**, or use this deeplink:

```text
raycast://extensions/raycast/model-context-protocol-registry/search-servers?context=%7B%22query%22%3A%22FinHot%22%2C%22registry%22%3A%22official%22%7D
```

Raycast connects directly to the hosted endpoint over HTTP. No account, API key, or local Node.js proxy is required in Raycast. Installation into other MCP clients can use the registry's `mcp-remote` fallback.

#### Gemini CLI extension

```bash
gemini extensions install https://github.com/wangdada8208/finhot-mcp
```

The repository root includes `gemini-extension.json`, so Gemini CLI can load the hosted FinHot MCP server without any API key.

#### Agent Plugins package

The repository root also includes `plugin.json` and `mcp.json` following the Agent Plugins 1.0.0 specification. Compatible clients can discover the hosted FinHot streamable HTTP MCP server from the portable package without copying client-specific JSON. For Grok Build-compatible plugin packaging, the repository also includes `.mcp.json`, `.grok-plugin/plugin.json`, and a least-privilege `skills/finhot/SKILL.md` usage guide; all of them point to the same anonymous hosted endpoint and execute no local code.

Ready-to-copy client files are in [`examples/`](./examples):

- [`examples/mcp-config.json`](./examples/mcp-config.json) — portable `mcpServers` config for Cursor, Windsurf, Claude Desktop, and compatible MCP clients.
- [`examples/vscode-mcp.json`](./examples/vscode-mcp.json) — VS Code `.vscode/mcp.json` format (`servers` + `type: "http"`).
- [`examples/claude-code.sh`](./examples/claude-code.sh) — copy-paste Claude Code setup script.

### Available MCP Tools (7)

| Tool | Description | Key Parameters |
|---|---|---|
| `finhot_get_latest` | Latest curated or all-public market items (`24h` / `7d`) | `window`, `mode`, `category`, `limit`, `lang` |
| `finhot_search` | Search the last 7 days by company, topic, ticker, or person | `q`, `window`, `category`, `limit`, `lang` |
| `finhot_get_hot_topics` | Current Top 10 trending financial events ranked by multi-source signal | `limit`, `lang` |
| `finhot_get_story` | Evolving timeline, latest development, AI digest, and related events for a story | `public_id`, `report_limit`, `lang` |
| `finhot_get_daily` | Curated daily market brief (latest or `YYYY-MM-DD`) | `date`, `lang` |
| `finhot_get_weekly` | Weekly market review grouped by theme | `week`, `lang` |
| `finhot_get_monthly` | Monthly financial intelligence synthesis | `month`, `lang` |

---

## Reference MCP server source

The [`reference-server/`](./reference-server) directory contains a minimal, publicly auditable reference MCP server backed only by the public REST API v1. It is not the production server implementation. The hosted production endpoint remains `https://finhot.wangdada8208.xyz/api/mcp`.

Run the reference server locally when you want to audit the tool contract or develop against a local copy:

```bash
cd reference-server
npm ci
npm start
```

The local MCP endpoint is `http://127.0.0.1:3000/mcp`. The reference server exposes the same seven read-only tool names, calls only anonymous public `/api/v1/*` endpoints, and labels its responses as reference implementation output. See [`reference-server/README.md`](./reference-server/README.md) for the exact tool-to-API mapping, validation commands, dependency pins, and boundaries.

---

## Public REST API, Agent Markdown & `llms.txt`

| Surface | English URL | Chinese URL |
|---|---|---|
| Curated Home | https://finhot.wangdada8208.xyz/en | https://finhot.wangdada8208.xyz/zh |
| Trending Events | https://finhot.wangdada8208.xyz/en/hot | https://finhot.wangdada8208.xyz/hot |
| Daily Brief | https://finhot.wangdada8208.xyz/en/daily | https://finhot.wangdada8208.xyz/daily |
| Weekly Review | https://finhot.wangdada8208.xyz/en/weekly | https://finhot.wangdada8208.xyz/weekly |
| Monthly Synthesis | https://finhot.wangdada8208.xyz/en/monthly | https://finhot.wangdada8208.xyz/monthly |
| Topics Index (37 Hubs) | https://finhot.wangdada8208.xyz/en/topics | https://finhot.wangdada8208.xyz/topics |
| Agent Access Guide | https://finhot.wangdada8208.xyz/en/agent | https://finhot.wangdada8208.xyz/agent |
| `llms.txt` | https://finhot.wangdada8208.xyz/en/llms.txt | https://finhot.wangdada8208.xyz/llms.txt |
| Complete Machine-Readable Integration Manual | https://finhot.wangdada8208.xyz/en/llms-full.txt | https://finhot.wangdada8208.xyz/llms-full.txt |
| Agent Markdown Index | https://finhot.wangdada8208.xyz/api/v1/agent?lang=en | https://finhot.wangdada8208.xyz/api/v1/agent |
| REST API v1 (Latest Items) | https://finhot.wangdada8208.xyz/api/v1/items?lang=en | https://finhot.wangdada8208.xyz/api/v1/items |
| REST API v1 (Hot Topics) | https://finhot.wangdada8208.xyz/api/v1/hot-topics?lang=en | https://finhot.wangdada8208.xyz/api/v1/hot-topics |
| OpenAPI 3.1 Spec | https://finhot.wangdada8208.xyz/openapi-v1.json | https://finhot.wangdada8208.xyz/openapi-v1.json |
| Public Machine-Readable API Discovery · RFC 9727 Linkset | https://finhot.wangdada8208.xyz/.well-known/api-catalog | https://finhot.wangdada8208.xyz/.well-known/api-catalog |
| Public Machine-Readable API Discovery · APIs.json Inventory | https://finhot.wangdada8208.xyz/.well-known/apis.json | https://finhot.wangdada8208.xyz/.well-known/apis.json |
| Public Machine-Readable API Discovery · APIs.json Alias | https://finhot.wangdada8208.xyz/apis.json | https://finhot.wangdada8208.xyz/apis.json |

Examples of crawlable topic hubs: [Tech & AI](https://finhot.wangdada8208.xyz/en/topics/tech-ai), [US Stocks](https://finhot.wangdada8208.xyz/en/topics/us-stock), [Macro & Policy](https://finhot.wangdada8208.xyz/en/topics/macro-policy), [Semiconductors](https://finhot.wangdada8208.xyz/en/topics/semiconductor), and [Crude Oil](https://finhot.wangdada8208.xyz/en/topics/oil).

---

### Build a bilingual topic picker

Run [topic-pairs.py](./examples/topic-pairs.py) with Python 3.8+ to get one JSON line per topic from the [topic sitemap](https://finhot.wangdada8208.xyz/sitemap-topics.xml). Use the slug as the key and the language fields as destinations. This takes one request and never crawls the individual pages.

```sh
python3 examples/topic-pairs.py > topics.jsonl
```

For a central bank dashboard, select [Fed](https://finhot.wangdada8208.xyz/en/topics/fed) and [PBOC](https://finhot.wangdada8208.xyz/en/topics/pbc) with the keys `fed` and `pbc`. Switching language should keep the same key. Keep [bond](https://finhot.wangdada8208.xyz/en/topics/bond) and [FX](https://finhot.wangdada8208.xyz/en/topics/fx) coverage separate from policy announcements.

The sitemap covers a subset of the full topic index. A missing slug says nothing about recent activity. Replace your saved list only after a successful exit. The script checks both directions of each language pair before printing any rows.

## Bilingual RSS Feeds

Subscribe in Feedly, Folo (Follow), Inoreader, NetNewsWire, or any RSS reader:

- **English Curated Feed (Recommended)**: `https://finhot.wangdada8208.xyz/en/feed.xml`
- **English Daily Brief RSS**: `https://finhot.wangdada8208.xyz/en/feed/daily.xml`
- **English Weekly Review RSS**: `https://finhot.wangdada8208.xyz/en/feed/weekly.xml`
- **English Monthly Review RSS**: `https://finhot.wangdada8208.xyz/en/feed/monthly.xml`
- **Chinese Curated Feed**: `https://finhot.wangdada8208.xyz/feed.xml`
- **Chinese Daily Brief RSS**: `https://finhot.wangdada8208.xyz/feed/daily.xml`
- **Chinese Weekly Review RSS**: `https://finhot.wangdada8208.xyz/feed/weekly.xml`
- **Chinese Monthly Review RSS**: `https://finhot.wangdada8208.xyz/feed/monthly.xml`
- **Category Feeds**: `/en/feed/category/{macro|market|company|capital|industry|regulation|opinion}.xml`
- **OPML Import Bundle**: [`finhot.opml`](./finhot.opml) — one-click import of the curated, daily, weekly, and monthly English + Chinese feeds into Feedly, Folo, Inoreader, NetNewsWire, and other OPML-compatible readers.

---

## Runnable Examples (Zero Dependencies)

- [`examples/mcp-demo.mjs`](./examples/mcp-demo.mjs) — use only the Node.js standard runtime to run the Streamable HTTP MCP initialize/initialized handshake, propagate protocol and session headers when present, list tool annotations, and validate structured hot-topic evidence.
- [`examples/mcp-python.py`](./examples/mcp-python.py) — use only the Python 3 standard library to run the Streamable HTTP MCP initialize/initialized handshake, list the seven read-only tools, and print structured hot-topic evidence.
- [`examples/mcp-smoke.py`](./examples/mcp-smoke.py) — zero-dependency Streamable HTTP MCP smoke probe and read-only contract check (`initialize`, `notifications/initialized`, `tools/list` annotation verification, `instructions` untrusted-data check, optional bounded `tools/call` and unknown-tool rejection probes), outputting Markdown or `--json` (with atomic `--out`) and direct links to [Agent & MCP Guide](https://finhot.wangdada8208.xyz/en/agent), [Daily Brief](https://finhot.wangdada8208.xyz/en/daily), [Weekly Review](https://finhot.wangdada8208.xyz/en/weekly), [Monthly Synthesis](https://finhot.wangdada8208.xyz/en/monthly), and [Topic Hubs](https://finhot.wangdada8208.xyz/en/topics).
- [`examples/toolsdk-registry-check.py`](./examples/toolsdk-registry-check.py) — verify the published ToolSDK MCP Registry index and package metadata, run the live initialize handshake, and print one compact JSON evidence object using only the Python 3 standard library.
- [`examples/agent-markdown.py`](./examples/agent-markdown.py) — use the Agent Markdown endpoints directly when a full MCP client is unavailable. It covers guide/latest/hot/search/report/story requests, sends the correct read-only headers, and can reuse exact cached Markdown after a 304 Not Modified response. The example treats the marked news text as data only.
- [`examples/search-items.py`](./examples/search-items.py) — fetch one page of REST API v1 search results with `q`, `mode`, `region`, `window`, `category`, `limit`, and `cursor`. It prints the API-normalized query, canonical FinHot and original-source links, and the opaque cursor contract for pagination.
- [`examples/selected-mirror.py`](./examples/selected-mirror.py) — bootstrap a local selected-set mirror once, save the opaque sync cursor, then apply atomic adds, edits, and removals from `/api/v1/selected/changes` without re-downloading the full set.
- [`examples/report-links.py`](./examples/report-links.py) — fetch the latest daily, weekly, and monthly reports and print the canonical bilingual human-readable links that clients should use for attribution and deep linking.
- [`examples/daily-briefing.py`](./examples/daily-briefing.py) — render the latest (or period-specific) daily, weekly, or monthly report as ready-to-paste Markdown (or `--json`) with atomic `--out` writes, optional `--with-hot`, honest generation timestamps, and canonical HTML landing-page links.
- [`examples/rest-demo.py`](./examples/rest-demo.py) — fetch curated English items and trending stories via REST API v1.
- [`examples/topic-pairs.py`](./examples/topic-pairs.py) — emit verified reciprocal English and Chinese topic landing-page URL pairs from `/sitemap-topics.xml` as JSONL.
- [`examples/watchlist-alerts.py`](./examples/watchlist-alerts.py) — poll a watchlist query with ETag conditional requests. The first run seeds current matches without alerts. Later runs emit only new items to stdout. With `--jsonl PATH`, it also appends the same alerts to a JSONL file.
- [`examples/hot-topics-minimal.py`](./examples/hot-topics-minimal.py) — use the compact `limit` + `fields=minimal` hot-topics response and follow first-class `storyId` / `links.storyApi` values instead of scraping rank or reconstructing story URLs.
- [`examples/story-lifecycle.py`](./examples/story-lifecycle.py) — follow first-class story links and track one live story with ETag conditional requests, an atomic state file, canonical 308 redirect handling, and honest `digestUpdatedAt` output.
- [`examples/agent-discovery-audit.py`](./examples/agent-discovery-audit.py) — audit the discovery documents, bilingual feeds, compact hot-topics API, conservative response headers, CORS, and live MCP initialize handshake before integration.
- [`examples/api-catalog-check.py`](./examples/api-catalog-check.py) — strict read-only verifier for RFC 9727 `/.well-known/api-catalog` Linkset (profile, `Link` header, GET/HEAD parity, context anchors), `/.well-known/apis.json` vs `/apis.json` SHA-256 parity, OpenAPI 3.1 structure (`paths`, `responses`, unique `operationId`s, version match), and bilingual `/llms.txt` / `/en/llms.txt` cross-link integrity (plus optional `--check-links` HEAD-then-GET probing and `--json` / atomic `--out`), linking [Agent & MCP Guide](https://finhot.wangdada8208.xyz/en/agent), [English Home](https://finhot.wangdada8208.xyz/en), [Daily Brief](https://finhot.wangdada8208.xyz/en/daily), [Weekly Review](https://finhot.wangdada8208.xyz/en/weekly), [Monthly Synthesis](https://finhot.wangdada8208.xyz/en/monthly), and [Topic Hubs](https://finhot.wangdada8208.xyz/en/topics).
- [`examples/api-error-handling.py`](./examples/api-error-handling.py) — probe typed `application/problem+json` errors, ETag revalidation, browser preflight headers, and documented `Retry-After` hints without triggering rate limits.
- [`examples/rss-feed-monitor.py`](./examples/rss-feed-monitor.py) — monitor the built-in FinHot feed set, feeds imported with `--opml`, or category feeds added with `--feed-url`. The monitor uses ETag conditional requests and an atomic state file. First runs seed current items unless `--emit-existing` is passed. Later runs emit item records only for newly observed items.
- [`examples/feed-health-check.py`](./examples/feed-health-check.py) — read `finhot.opml` by default, plus repeatable `--feed-url` additions, then fetch feeds read-only and print one compact JSON health report covering HTTP status, content type, RSS structure, item dates, duplicate GUID/link values, and ETag/Last-Modified validators. Fetch or parse failures exit nonzero unless `--no-fail` is set.
- [`examples/verify-feeds.py`](./examples/verify-feeds.py) — verify `finhot.opml` bilingual RSS/Atom feeds plus `/llms.txt`, `/en/llms.txt`, and RFC 9727 `/.well-known/api-catalog`, reporting item counts, latest UTC timestamps, and graceful empty/stale warnings as Markdown (or `--json` / atomic `--out`) with direct links to [Daily Briefing](https://finhot.wangdada8208.xyz/en/daily), [Weekly Review](https://finhot.wangdada8208.xyz/en/weekly), [Monthly Review](https://finhot.wangdada8208.xyz/en/monthly), [Topics](https://finhot.wangdada8208.xyz/en/topics), and [Agent & API Guide](https://finhot.wangdada8208.xyz/en/agent).
- [`examples/bilingual-audit.py`](./examples/bilingual-audit.py) — zero-dependency read-only HTML SEO & bilingual hygiene auditor checking HTTP status, `noindex` directives, canonical URL alignment, `hreflang` (`en`/`zh-CN`/`x-default`) reciprocity, meta description length (`<=160`), OG/Twitter image reachability (HEAD-then-GET), JSON-LD validity & `BreadcrumbList`, and switcher-aware Han leakage on English pages (excluding explicit `lang="zh*"` elements), with `--from-sitemap` sampling, `--json`, and atomic `--out`, linking [Daily Brief](https://finhot.wangdada8208.xyz/en/daily), [Weekly Review](https://finhot.wangdada8208.xyz/en/weekly), [Monthly Synthesis](https://finhot.wangdada8208.xyz/en/monthly), [Hot Ranking](https://finhot.wangdada8208.xyz/en/hot), [Topic Hubs](https://finhot.wangdada8208.xyz/en/topics), and [Agent & MCP Guide](https://finhot.wangdada8208.xyz/en/agent).
- [`examples/jsonld-audit.py`](./examples/jsonld-audit.py) — zero-dependency JSON-LD (`schema.org`) validator for bilingual HTML pages checking `@context`, multi-type `@type` arrays, `@graph` flattening, `@id` duplicate/unresolved vs. cross-page refs, `Organization`, `WebSite` (`SearchAction`), `CollectionPage`, `ItemList`, `BreadcrumbList`, `NewsArticle` (ISO-8601 dates, `dateModified >= datePublished`, headline length), `Dataset` (`DataDownload`, `license`), `FAQPage`, `SoftwareApplication`/`WebAPI`, `inLanguage` alignment, Han leakage in English content fields (exempting `Organization.alternateName`), optional `--check-images` HEAD-then-GET probes, and `--compare-pair` bilingual `@type` parity checks against live [English Home](https://finhot.wangdada8208.xyz/en), [Daily Brief](https://finhot.wangdada8208.xyz/en/daily), [Weekly Review](https://finhot.wangdada8208.xyz/en/weekly), [Monthly Synthesis](https://finhot.wangdada8208.xyz/en/monthly), [Hot Ranking](https://finhot.wangdada8208.xyz/en/hot), [Topic Hubs](https://finhot.wangdada8208.xyz/en/topics), and [Agent & MCP Guide](https://finhot.wangdada8208.xyz/en/agent).
- [`examples/sitemap-robots-audit.py`](./examples/sitemap-robots-audit.py) — zero-dependency RFC 9309 `robots.txt`, sitemap index/child XML, and corpus-wide bilingual `xhtml:link` auditor checking longest-match/`Allow`-wins-tie/`*`/`$` rules, `robots.txt` ↔ `<sitemapindex>` parity, DTD/ENTITY rejection, cross-sitemap duplicate `<loc>` detection, every-URL crawl-block contradictions, ISO-8601 `lastmod` freshness, `hreflang` symmetry (self-ref, dangling targets, reciprocity, `x-default`, `/en` route alignment, unpaired counts), `--offline-dir` CI fixtures, and optional stratified `--probe-sample` noindex/redirect checks across [English Home](https://finhot.wangdada8208.xyz/en), [Daily Brief](https://finhot.wangdada8208.xyz/en/daily), [Weekly Review](https://finhot.wangdada8208.xyz/en/weekly), [Monthly Synthesis](https://finhot.wangdada8208.xyz/en/monthly), [Hot Ranking](https://finhot.wangdada8208.xyz/en/hot), [Topic Hubs](https://finhot.wangdada8208.xyz/en/topics), and [Agent & MCP Guide](https://finhot.wangdada8208.xyz/en/agent).
- [`examples/openapi-contract-audit.py`](./examples/openapi-contract-audit.py) — zero-dependency OpenAPI 3.1.0 & JSON Schema Draft 2020-12 contract auditor checking RFC 6901 `$ref` integrity, unique `operationId`s, path parameter parity, `nullable: true` 3.0 carryovers, union `type` arrays, `oneOf`/`anyOf`/`allOf`, `const`/`enum`/`format`, live anonymous GET probing across JSON and Agent Markdown endpoints, declared `ETag`/`Cache-Control` headers, CORS, `If-None-Match` `304` revalidation, `application/problem+json` negative probes, cursor pagination overlap checks, `/api/v1/dailies/latest` edition parity, and `lang=en` Han-character leakage boundaries (content vs. source attribution), with `--offline-spec` / `--offline-fixtures` CI support.
- [`examples/feed-api-parity-audit.py`](./examples/feed-api-parity-audit.py) — zero-dependency cross-surface auditor comparing bilingual OPML/RSS/Atom feeds (8 core OPML + 14 category feeds + `/atom.xml` aliases) against REST API v1 (`/api/v1/items`, `/api/v1/{dailies,weeklies,monthlies}/latest`, `/api/v1/hot-topics`) and Agent Markdown, checking OPML locale/`htmlUrl` drift, Atom-vs-RSS format honesty, `rel=self` mismatches, XXE/DTD guards, EN Han leakage, sparse hot-topic rank gaps, ID overlap, freshness lag, and bytes-per-item payload efficiency (with `--offline-dir`, `--json`, atomic `--out`, and `--strict`).
- [`examples/mcp-contract-audit.py`](./examples/mcp-contract-audit.py) — zero-dependency six-layer Streamable HTTP MCP contract, manifest & bilingual parity auditor checking live `/.well-known/mcp.json` vs repo manifests (`server.json`, `plugin.json`, `gemini-extension.json`, `mcp.json`, `.mcp.json`) plus optional `--check-icons` PNG IHDR dimensions, CORS/`OPTIONS` and `Accept` content-negotiation symmetry, protocol-version negotiation (`2025-11-25`/`2025-06-18`/`2025-03-26`/future downgrade), 10 JSON-RPC 2.0 negative conformance cases (`-32700`/`-32600`/`-32601`/`-32602`/tool `isError`), `inputSchema`/`outputSchema` hygiene, and EN/ZH `tools/call` parity across all 7 tools including dual-representation byte cost, security-boundary markers, Han-character attribution vs content buckets, and sparse hot-topic ranks (with `--offline-dir`, `--json`, atomic `--out`, and `--strict`).
- [`examples/discovery-surface-audit.py`](./examples/discovery-surface-audit.py) — zero-dependency cross-manifest AI & crawler discovery surface auditor spanning `/robots.txt`, `/sitemap.xml` (+ child sitemaps), `/llms.txt`, `/en/llms.txt`, `/llms-full.txt`, `/en/llms-full.txt`, `/.well-known/mcp.json`, `/.well-known/api-catalog` (RFC 9727 Linkset), `/.well-known/apis.json` vs `/apis.json` SHA-256 alias parity, `/.well-known/bounty-mcp-registry.txt`, `/.well-known/security.txt` (RFC 9116), `/openapi-v1.json`, `finhot.opml`, and repo manifests (`server.json`, `plugin.json`, `gemini-extension.json`, `.grok-plugin/plugin.json`, `mcp.json`, `.mcp.json`, `llms-install.md`), checking two-tier version drift, cross-reference adjacency & orphans, `robots.txt` ↔ sitemapindex parity & RFC 9309 disallowed linked paths, CJK-safe bounded URL reachability (skipping POST-only `/api/mcp`), PNG IHDR icons (`--check-icons`), MCP `initialize` version (`--check-mcp`), live OPML `<channel><link>` alignment (`--check-opml-live`), and English Han-boundary hygiene (with `--offline-dir`, `--json`, atomic `--out`, and `--strict`).
- [`examples/api-pagination-sync-audit.py`](./examples/api-pagination-sync-audit.py) — zero-dependency six-layer REST API v1 behavioral auditor covering `/api/v1/items` cursor pagination (duplicate/order/cycle checks, `limit` & short-query bounds, tampered `it3.` cursor probes), filter/facet invariants (`mode`, `category`, `window=24h`, `region=china` vs `global` disjointness, bilingual `q=` search), `/api/v1/selected/snapshot` + `/api/v1/selected/changes` sync & 5 negative `409 snapshot_required` cursor guards (missing, garbage, tampered, wrong-kind `nextPage`, cross-endpoint `it3.`), `hot-topics` `fields=minimal` byte savings & sparse ranks, `storyId` resolution, `dailies`/`weeklies`/`monthlies` ordering & `/latest` parity, bilingual API payload parity & Han-boundary hygiene, and parameterized ETag collision + `If-None-Match` `304` revalidation (with `--offline-dir`, `--json`, atomic `--out`, `--strict`, and `--no-fail`).
- [`examples/link-graph-audit.py`](./examples/link-graph-audit.py) — zero-dependency six-layer bilingual internal link graph, redirect-chain, web app manifest, icon & HTML asset hygiene auditor covering manual redirect tracing & EN/ZH trailing-slash redirect-status asymmetry, bounded BFS click depth / in-degree / dead-ends / cross-locale content links / sitemap orphan analysis, same-page `#fragment` anchor validation & `<noscript>`-aware anchor hygiene, Web App Manifest (`lang` vs `start_url` alignment & icon dimension checks) plus pure-stdlib binary decoders for PNG (`IHDR`), JPEG (`SOF`), WebP (`VP8`/`VP8L`/`VP8X`), GIF, multi-entry ICO, and SVG, HTML semantics (`h1`/heading skips, landmarks, duplicate IDs, CLS `img` dimensions, render-blocking `<head>` scripts, CSS/JS asset reachability), and outbound HTTPS hygiene (with `--offline-dir`, `--json`, atomic `--out`, `--strict`, and `--no-fail`).
- [`examples/hreflang-canonical-audit.py`](./examples/hreflang-canonical-audit.py) — zero-dependency six-layer bilingual `hreflang`, canonical, meta, OpenGraph, Twitter Card & OG image binary auditor covering sitemap discovery of both paired and unpaired EN/ZH routes, non-redirecting alias probes (`/` vs `/en`, `/zh/*` vs root), canonical / `og:url` / HTTP `Link: rel=canonical` parity and `<meta name="robots">` vs `X-Robots-Tag` conflict checks, full pairwise reciprocal `hreflang` symmetry and `x-default` agreement (catching indexed pages linking to `noindex` non-reciprocal alternates), `<html lang>` / `og:locale` alignment, cross-page duplicate `<title>` / `<meta name="description">`, EN head Han-leakage checks, OpenGraph/Twitter Card completeness (`og:image:alt`/`twitter:image:alt`), and pure-stdlib PNG/JPEG/WebP/GIF magic-byte & dimension verification (with `--offline-dir`, `--json`, atomic `--out`, `--strict`, and `--no-fail`).
- [`examples/bilingual-content-fidelity-audit.py`](./examples/bilingual-content-fidelity-audit.py) — zero-dependency six-layer bilingual content fidelity, financial-entity parity & translation-drift auditor comparing paired EN/ZH editions across REST API v1 (`/api/v1/hot-topics`, `/items`, `/dailies`, `/stories/{id}`), Agent Markdown (`/api/v1/agent/*`), and rendered HTML `<main>` prose (skipping explicit `lang="zh*"` elements): checks edition coverage, sparse hot-topic ranks & missing rank #1, story lifecycle drift (`active` vs `settled`, `reportCount` gaps, `latestAt` staleness), normalized numeric/currency/basis-point/date/quarter/institution parity (catching dropped figures and 10x `亿`-vs-`billion` scale shifts with title+summary deduplication), script & CJK punctuation hygiene, mojibake/double-escaped entities/raw HTML/template leaks/scraper attribution mismatches, direction-aware EN/ZH word-to-Han length ratios (`en_to_zh` vs `zh_to_en`), and cross-surface headline/timestamp/`links.original` parity (with `--offline-dir`, `--json`, `--markdown-out`, atomic `--out`, `--strict`, and `--no-fail`).
- [`examples/source-attribution-audit.py`](./examples/source-attribution-audit.py) — zero-dependency six-layer source attribution, outbound citation hygiene & provenance auditor spanning REST API v1 (`/api/v1/items`, `/hot-topics`, `/dailies`, `/stories/{id}`), bilingual RSS feeds (`/en/feed.xml`, `/feed.xml`), Agent Markdown (`/api/v1/agent/*`), and rendered HTML pages (`/en/items/{id}`, `/en/story/{id}`): learns `source.name` ↔ registrable-domain provenance registries, catches syndicated boilerplate attribution mismatches (`文章来源：...` / `Source: ...`) and EN `source.name` Han drift, flags plaintext `http://` citations, tracking query params, shorteners, self-referential URLs, and duplicate normalized citations, verifies EN↔ZH URL/scheme/domain parity, checks `target="_blank"` `rel="noopener"` hygiene & RSS `<source>`/`<description>` original links, measures story-level source diversity, and runs polite manual-redirect outbound probes with `HEAD`→bounded-`GET` fallback separating dead `4xx`/`5xx` links from auth/paywall/WAF responses (`401`/`403`/`406`/`429`/`503`) (with `--skip-outbound`, `--offline-dir`, `--json`, `--markdown-out`, atomic `--out`, `--strict`, `--no-fail`, and built-in `--self-test`).
- [`examples/topic-taxonomy-audit.py`](./examples/topic-taxonomy-audit.py) — zero-dependency six-layer bilingual topic taxonomy, hub coverage, indexability & overlap auditor spanning `/en/topics`, `/topics`, `/sitemap-topics.xml`, `/en/llms.txt`, `/llms.txt`, `/en/llms-full.txt`, and all 37 EN/ZH topic hub pages: diffs slug sets across hub/sitemap/`llms.txt`, separates intentional `noindex, follow` gating from sitemap/`llms.txt` contradictions, verifies canonicals, `hreflang` symmetry, `aria-hidden`-clean `<h1>` extraction, EN Han leakage, JSON-LD `CollectionPage`/`BreadcrumbList`/`ItemList` contracts, freshness/thin/empty hubs, 100% EN↔ZH item-ID parity, pairwise Jaccard overlap & subset containment, related-topic link graph isolation/asymmetry/template reuse, and optional `<h1>`-derived `/api/v1/items?q=...` search recall sampling (with `--offline-dir`, `--search-sample`, `--json`, `--markdown-out`, atomic `--out`, `--strict`, `--no-fail`, and built-in `--self-test`).
- [`examples/search-recall-audit.py`](./examples/search-recall-audit.py) — zero-dependency six-layer bilingual search recall, relevance precision & query-contract auditor spanning REST API v1 (`/api/v1/items`), Agent Markdown (`/api/v1/agent/search`), and Streamable HTTP MCP (`/api/mcp` → `finhot_search`): validates live `/openapi-v1.json` & MCP `tools/list` schemas plus trimming/min-length/`region=cn` alias/`problem+json` contracts, measures 17 EN/ZH financial query pairs across `mode=selected`/`all`, classifies exact word-boundary vs substring-only vs hidden/cross-lingual hits and generic `"Financial Market Update"` stubs, flags fallback-gate poisoning where a low-relevance selected hit blocks `mode=all` expansion, checks case-insensitivity/`24h⊆7d`/`by`/region disjointness, compares REST vs Agent Markdown vs MCP IDs & dual-representation byte cost, probes 2-page cursor pagination, and quantifies synonym/plural sensitivity with Jaccard overlap (with `--pairs`, `--offline-dir`, `--json`, `--markdown-out`, atomic `--out`, `--strict`, `--no-fail`, and built-in `--self-test`).
- [`examples/report-briefing-audit.py`](./examples/report-briefing-audit.py) — zero-dependency six-layer bilingual daily, weekly & monthly briefing auditor spanning REST API v1 (`/api/v1/{dailies,weeklies,monthlies}`), Agent Markdown (`/api/v1/agent/{daily,weekly,monthly}`), Streamable HTTP MCP (`finhot_get_daily`, `finhot_get_weekly`, `finhot_get_monthly`), RSS 2.0 feeds, and rendered HTML: validates archive cadence/gaps/SLA drift/ellipsis truncation & EN↔ZH parity, checks `windowStart..windowEnd` vs the 08:00 UTC+8 daily-edition rollup & flags items published before `windowStart`, audits `overview` claimed story counts, `summary: null` sections, duplicate IDs & boilerplate stubs, verifies bilingual item-ID & timestamp parity, inspects plaintext `http://`/tracking/self-loop citations & samples live HTTP `200` resolution, checks balanced EN/ZH untrusted-data framing & five-surface byte efficiency, and probes negative period keys for RFC 9457 `application/problem+json` compliance (with `--history-sample`, `--sample-citations`, `--offline-dir`, `--json`, `--markdown-out`, atomic `--out`, `--strict`, `--no-fail`, and built-in `--self-test`).
- [`examples/agent-markdown-safety-audit.py`](./examples/agent-markdown-safety-audit.py) — zero-dependency six-layer bilingual Agent Markdown safety, untrusted-data framing, guide self-verification & token-efficiency auditor spanning all 11 `/api/v1/agent*` routes (EN & ZH): verifies `/api/v1/agent` default language parity, `ETag`/`304`, every concrete URL advertised in the guide, and OpenAPI 3.1.0 parameter gaps vs `/api/v1/items`; checks security/encoding headers, gzip savings, balanced EN/ZH standalone untrusted-data sentinels, notice-before-fence & guidelines-after-fence ordering, HTTPS/locale citation links, and EN Han cleanliness; runs benign query-echo probes on `/api/v1/agent/search` for newline heading injection, spoofed `## Response Guidelines`, literal `END` sentinel echoes, raw HTML, and Markdown link markup; compares byte/token efficiency against REST JSON, MCP SSE/JSON, and HTML; and validates negative parameter probes for RFC 9457 `application/problem+json` (with `--skip-mcp`, `--skip-html`, `--json`, `--markdown`, `--fail-on`, and built-in `--self-test`).
- [`examples/story-cluster-audit.py`](./examples/story-cluster-audit.py) — zero-dependency six-layer bilingual story-cluster, sitemap coverage, hot-topic ranking & timeline-graph auditor spanning `/sitemap-stories.xml`, `/api/v1/hot-topics`, `/api/v1/stories/{publicId}`, `/en/story/{id}` HTML, Agent Markdown (`/api/v1/agent/stories/{publicId}`), and Streamable HTTP MCP (`finhot_get_story`): validates defensive XML parsing, EN/ZH sitemap symmetry, hot-topic rank contiguity, report-level EN source-name collision joins, `reportCount`/timeline invariants (respecting the documented 50-report cap), split-brain EN translation states (`story.title` vs `reports[]`), HTML `<title>`/`<meta name="description">`/`noindex` contradictions, REST↔Agent MD↔MCP parity & byte ratios, and RFC 9457 `application/problem+json` negative boundaries (with `--sample-paired`, `--sample-zh-only`, `--sample-html`, `--sample-cross-surface`, `--skip-mcp`, `--json`, `--markdown`, `--fail-on`, and built-in `--self-test`).
- [`examples/html-perf-dom-audit.py`](./examples/html-perf-dom-audit.py) — zero-dependency seven-layer HTML performance, DOM budget, SSR hydration, image hygiene & accessibility auditor spanning paired bilingual HTML routes and sampled static assets: separates TCP/TLS connect, TTFB, and download timings via stdlib `http.client`; probes `identity`, `gzip`, and `br` compression negotiation without third-party `brotli`; tracks DOM nodes, depth, direct children, inline `<style>`/SVG counts (with implicit closing-tag handling); measures React Router / Next.js / Nuxt hydration payloads, render-blocking `<head>` scripts, SRI `integrity=`, and `modulepreload` hints; audits `<img>` `alt`/`width`/`height`/lazy loading and expiring signed proxy URLs; checks heading order (stripping `aria-hidden="true"` badges), sectioning-aware HTML5 landmarks, unlabeled controls, duplicate `id`s, viewport zoom traps, static asset `Cache-Control: immutable` budgets, and EN/ZH structural parity (with `--sample-stories`, `--max-assets`, `--skip-assets`, `--skip-compression-probes`, `--json`, `--md`, `--fail-on`, and built-in `--self-test`).
- [`examples/cors-csp-security-audit.py`](./examples/cors-csp-security-audit.py) — zero-dependency seven-layer CORS, CSP, security headers, cookie, `X-Robots-Tag`, TLS & RFC 9116 `security.txt` auditor spanning `25` routes across `9` surfaces (HTML, REST API v1, Agent Markdown, Streamable HTTP MCP, RSS feeds, `.well-known`, OpenAPI, SEO files, and auth/admin): preserves duplicate headers via stdlib `http.client`; parses intersected CSP Level 3 policies and flags `frame-ancestors`-only CSPs while inventorying inline executable `<script>`/bytes/nonce coverage, `style=""`, `on*` handlers, and third-party JS origins; runs an active 6-origin (`https://evil.example`, `http://evil.example`, `http://localhost:3000`, `null`, prefix/suffix spoofs) + `OPTIONS` preflight CORS matrix distinguishing credentialed/regex bypasses from uncredentialed MCP HTTPS+localhost reflection; audits `Set-Cookie` flags & `__Host-`/`__Secure-` prefixes (always redacting cookie values), `X-Robots-Tag` vs HTML `<meta name="robots">`, HTTP→HTTPS `301`/`308` upgrades, TLS protocol/cipher/SAN/expiry, and RFC 9116 `/.well-known/security.txt` (with `--skip-tls`, `--skip-http-redirect`, `--skip-cors-matrix`, `--skip-security-txt-links`, `--json`, `--md`, `--fail-on`, and built-in `--self-test`).
- [`examples/http-semantics-errors-audit.py`](./examples/http-semantics-errors-audit.py) — zero-dependency seven-layer HTTP semantics, RFC 9457 Problem Details, conditional/byte-range, method-guard & bilingual `404` auditor spanning REST API v1, Agent Markdown, RSS, OpenAPI 3.1, `.well-known/api-catalog`, and bilingual HTML routes: validates OpenAPI `Problem` required keys, `X-Request-Id` equality/uniqueness, `Cache-Control` hygiene on `4xx` responses, and `/problems/*` resolvability; pairs `lang=en` vs `lang=zh` errors and benign marker reflection probes; compares `HEAD` vs `GET` parity and probes read-only endpoints with non-mutating `POST`/`DELETE`/`PUT` for `405` + `Allow`; tests RFC 9110 `If-None-Match` (exact, list, `*`, weak/strong toggle), `If-Modified-Since` precedence, and `Range` (`206`/`416` + weak-ETag nuance); checks `Accept` negotiation, duplicate/empty query params, trailing slashes, uppercase/double-slash paths (no redirects followed); and audits bilingual HTML `404`s with `lang="zh*"` switcher exclusion (with `--openapi-file`, `--json`, `--md`, `--fail-on`, and built-in `--self-test`).

```bash
# Node.js 20+ — run the MCP lifecycle, list tool annotations, and print hot-topic evidence
node examples/mcp-demo.mjs

# Python 3 — run the MCP lifecycle, list tools, and print hot-topic evidence
python3 examples/mcp-python.py

# Python 3 — smoke-probe the Streamable HTTP MCP lifecycle and read-only tool contract (Markdown or --json)
python3 examples/mcp-smoke.py --call-latest --call-daily --probe-unknown-tool

# Python 3 — verify ToolSDK registry evidence and the live MCP initialize handshake
python3 examples/toolsdk-registry-check.py

# Python 3 — use Agent Markdown endpoints without an MCP client; repeat with the same state file for ETag/304 reuse
python3 examples/agent-markdown.py hot --lang en --limit 3 --cache-state /tmp/finhot-agent-markdown.json

# Python 3 — render the latest English daily brief as Markdown with canonical HTML links
python3 examples/daily-briefing.py --lang en --kind daily --max-items 5

# Python 3 — fetch canonical bilingual report links for attribution
python3 examples/report-links.py

# Python 3 — fetch curated English items and trending stories via REST API v1
python3 examples/rest-demo.py

# Python 3 - fetch one page of REST API v1 search results with the editorial region filter
python3 examples/search-items.py Nvidia --region global --limit 5

# Python 3 — bootstrap or resume an exact selected-set mirror
python3 examples/selected-mirror.py --state /tmp/finhot-selected-mirror.json

# Python 3 — seed or poll a watchlist query for new matches
python3 examples/watchlist-alerts.py --q Nvidia --state /tmp/finhot-nvidia-watchlist.json

# Python 3 — fetch compact hot topics and first-class story links
python3 examples/hot-topics-minimal.py --lang en --limit 5

# Python 3 — seed or poll one story's live revision state
python3 examples/story-lifecycle.py --state /tmp/finhot-story-lifecycle.json

# Python 3 — audit the public agent-discovery surface before integration
python3 examples/agent-discovery-audit.py

# Python 3 — verify RFC 9727 api-catalog, APIs.json parity, OpenAPI 3.1, and bilingual llms.txt cross-links (add --check-links / --json)
python3 examples/api-catalog-check.py --check-links

# Python 3 — probe typed errors, ETag revalidation, CORS preflight, and retry hints
python3 examples/api-error-handling.py

# Python 3 — seed or poll RSS feeds and emit only newly observed items as JSONL
python3 examples/rss-feed-monitor.py --opml finhot.opml --state /tmp/finhot-rss-monitor.json

# Python 3 — check the OPML feed set and print a compact JSON health report
python3 examples/feed-health-check.py

# Python 3 — verify bilingual RSS/Atom feeds, llms.txt, and RFC 9727 api-catalog as Markdown (or --json)
python3 examples/verify-feeds.py

# Python 3 — audit bilingual HTML SEO hygiene (canonical, reciprocal hreflang, JSON-LD, OG images, EN Han leaks)
python3 examples/bilingual-audit.py --path /en/daily --path /en/hot --path /en/topics/fed --from-sitemap /sitemap-stories.xml --sample 5

# Python 3 — validate JSON-LD (schema.org) entities, @id graph refs, image reachability, and bilingual @type parity
python3 examples/jsonld-audit.py --check-images --compare-pair --from-sitemap /sitemap-stories.xml --sample 5

# Python 3 — audit RFC 9309 robots.txt, sitemap index parity, cross-sitemap duplicates, and hreflang symmetry
python3 examples/sitemap-robots-audit.py --bot '*' --bot Googlebot --probe-sample 8 --seed 120

# Python 3 — audit OpenAPI 3.1.0 spec and live anonymous GET contracts (schema, 304, problem+json, pagination, lang=en Han boundary)
python3 examples/openapi-contract-audit.py --lang en --check-304 3 --delay 0.35

# Python 3 — audit HTTP->HTTPS redirects, Cache-Control/Age/Vary, ETag 304s, security/CORS headers, and EN/ZH daily freshness
python3 examples/cache-headers-audit.py --check-304 6 --delay 0.3

# Python 3 — audit bilingual OPML/RSS/Atom feeds against REST API v1, hot-topics symmetry, and Agent Markdown payload efficiency
python3 examples/feed-api-parity-audit.py --delay 0.25

# Python 3 — audit MCP manifests, Accept/CORS negotiation, JSON-RPC 2.0 negatives, schemas, and EN/ZH tools/call parity
python3 examples/mcp-contract-audit.py --check-icons --delay 0.25

# Python 3 — audit cross-manifest AI & crawler discovery surfaces, version drift, link graph, RFC 9116 security.txt, and robots conflicts
python3 examples/discovery-surface-audit.py --check-icons --check-mcp --check-opml-live --max-links 80 --delay 0.15

# Python 3 — audit REST API v1 cursor pagination, filters, selected snapshot/changes sync guards, bilingual parity, and parameterized ETags
python3 examples/api-pagination-sync-audit.py --max-pages 3 --limit 5 --no-fail

# Python 3 — audit bilingual internal link graph, trailing-slash redirects, #fragment anchors, web app manifests, icons, and HTML asset hygiene
python3 examples/link-graph-audit.py --max-pages 34 --max-depth 3 --max-asset-probes 30 --probe-external 8 --no-fail

# Python 3 — audit bilingual hreflang symmetry, canonicals, aliases, OpenGraph/Twitter Cards & OG image dimensions
python3 examples/hreflang-canonical-audit.py --max-pages 60 --sample-per-sitemap 3 --max-image-probes 24 --no-fail

# Python 3 — audit bilingual content fidelity, financial-entity parity, story lifecycle drift & HTML <main> leakage
python3 examples/bilingual-content-fidelity-audit.py --item-limit 30 --hot-limit 10 --daily-limit 5 --story-sample 10 --no-fail

# Python 3 — audit source attribution, syndicated mismatches, outbound citation hygiene & live publisher reachability
python3 examples/source-attribution-audit.py --item-limit 40 --max-outbound 16 --no-fail

# Python 3 — audit all 37 bilingual topic hubs, sitemap/llms.txt parity, JSON-LD, overlap, related-link graph & API search recall
python3 examples/topic-taxonomy-audit.py --search-sample 8 --no-fail

# Python 3 — audit bilingual search recall, substring false positives, fallback-gate poisoning & REST/Agent/MCP parity
python3 examples/search-recall-audit.py --delay 0.15 --no-fail

# Python 3 — audit bilingual daily, weekly & monthly briefings across REST, Agent Markdown, MCP, RSS & HTML
python3 examples/report-briefing-audit.py --delay 0.15 --history-sample 3 --sample-citations 10 --no-fail

# Python 3 — audit Agent Markdown framing, guide links, query-echo escaping & token efficiency
python3 examples/agent-markdown-safety-audit.py --delay 0.15 --json audit.json --fail-on error
python3 examples/story-cluster-audit.py --self-test
python3 examples/story-cluster-audit.py --delay 0.25 --json story-cluster-audit.json --fail-on error
python3 examples/html-perf-dom-audit.py --self-test
python3 examples/html-perf-dom-audit.py --delay 0.35 --json html-perf-dom-audit.json --fail-on error
python3 examples/cors-csp-security-audit.py --self-test
python3 examples/cors-csp-security-audit.py --delay 0.25 --json cors-csp-security-audit.json --fail-on error
python3 examples/http-semantics-errors-audit.py --self-test
python3 examples/http-semantics-errors-audit.py --delay 0.20 --json http-semantics-errors-audit-final.json --md http-semantics-errors-audit-final.md --fail-on none
```

---

## Methodology and reliability boundaries

FinHot documents its automated collection, scoring, clustering, ranking, generation, validation, and correction paths in [METHODOLOGY.md](./METHODOLOGY.md). The document also states the current boundaries: AI-generated output can be wrong, availability probes do not measure correctness, and FinHot has not had an independent editorial audit. Use the original-source link before relying on any item.

## Data Coverage & Attribution

- **27 primary & financial wire sources** covering China regulatory announcements (CSRC, PBOC, SAFE, NBS, CNINFO), US SEC filings (Nvidia, Apple, Microsoft, Amazon, Alibaba, JD, PDD, Baidu, NIO), and real-time market wires.
- Please attribute FinHot with a link back to the corresponding story/item URL when redistributing summaries.
- Original copyrights remain with their publishers. Publisher correction or takedown requests go through the [Feedback/contact page](https://finhot.wangdada8208.xyz/en/feedback).


### Coverage, timestamps, and revision semantics

FinHot is a live monitoring and intelligence feed, not a point-in-time historical market-data archive.

- **Coverage window**: `/api/v1/items` and agent keyword search are rolling recent views (24 hours or 7 days). They are not complete historical archives. Clients that need an exact mirror of the curated selected set should bootstrap once from `/api/v1/selected/snapshot` and then follow `/api/v1/selected/changes` for adds, edits, and removals.
- **First-seen timestamps**: each API item exposes `publishedAt` (the trusted source publication time when known; it can be `null`) and `discoveredAt` (when FinHot first received and canonicalized the item). `discoveredAt` is the first-seen timestamp. Ordering cursors are opaque and must not be inferred from either field.
- **Backfill**: initial source imports or explicit backfilled items are archived by their source time when that time is trustworthy, and they do not re-enter today's live feed or push stream as if they were new. Backfill can extend source coverage, but it does not turn the service into a complete point-in-time archive.
- **Clusters and summaries**: stories are evolving clusters. New evidence can add reports, revise titles or digests, and occasionally merge clusters; merged public IDs redirect (308) to the surviving story. The public story API serves the current state. AI digests are rewritten incrementally as evidence evolves, expose `digestUpdatedAt`, and are not offered as an as-of historical time series.
- **Corrections**: withdrawals and corrections flow through the same public read layer for web, RSS, API, and MCP. Snapshot/changes consumers receive edits and removals so a local mirror can converge instead of keeping stale summaries.

The exact endpoint parameters and cursor semantics are documented in the public [OpenAPI 3.1 specification](https://finhot.wangdada8208.xyz/openapi-v1.json).

## Technical deep dives

- [Auditing HTTP Semantics, RFC 9457 Problem Details, Range Requests, and Bilingual 404s in Python](https://dev.to/wangdada8208/auditing-http-semantics-rfc-9457-problem-details-range-requests-and-bilingual-404s-in-python-hdc) — zero-dependency seven-layer HTTP semantics, RFC 9457 Problem Details, conditional/byte-range, method-guard, and bilingual `404` audit (`88` requests / `799,490` B, `0` transport errors, `29` unique `X-Request-Id`s, `0 ERROR`, `15 WARN`, `26 INFO`, `13/13` offline unit tests) exposing handler-level `404`s returning `Cache-Control: public, max-age=60` across `6` dynamic routes vs router-level `no-store`, `7/7` HTML `404` pages omitting `charset=utf-8`, bare `9`-byte plain-text `404 Not found` without `nosniff` on `POST /en/feed.xml` (no `405`/`Allow`) and `/.well-known/api-catalog/`, `206`/`416` byte-range responses without `Accept-Ranges: bytes` on weak-ETag JSON, `10/10` passing RFC 9110 conditional checks, `8/8` matching `HEAD`/`GET` pairs, `25/25` OpenAPI `400`/`405` coverage, and two self-caught false positives (`lang="zh-CN"` switcher Han chars on `/en/*` `404`s and `409 snapshot_required` on invalid `/selected/changes` cursors) fixed with regression tests before shipping (`examples/http-semantics-errors-audit.py`).
- [Auditing CORS, CSP, Security Headers, Cookies, TLS, and security.txt Across Nine Surfaces in Python](https://dev.to/wangdada8208/auditing-cors-csp-security-headers-cookies-tls-and-securitytxt-across-nine-surfaces-in-python-3nge) — zero-dependency seven-layer security-header, CSP, active CORS, cookie, `X-Robots-Tag`, TLS, and RFC 9116 `security.txt` audit across `25` routes / `9` surfaces (`93` requests / `3,491,375` B, `0` transport errors, `0 ERROR`, `55 WARN`, `44 INFO`, `12/12` offline unit tests) exposing HSTS absent on all `17` non-HTML routes (`16 WARN` + `1 INFO` on `/api/mcp` `405`) vs `max-age=15552000` on HTML, `frame-ancestors`-only CSP and missing `Permissions-Policy` on all `8` rendered HTML routes (with migration inventory: `6` un-nonced inline executable `<script>` blocks, `0` inline `<style>`, `0` `on*` handlers, `1` third-party JS origin `https://static.cloudflareinsights.com`), handler drift between `/.well-known/api-catalog` and `/.well-known/mcp.json` (missing `ACAO`/`OPTIONS`), and how adding `http://evil.example` and `http://localhost:3000` probes eliminated a false-positive regex-bypass error on `/api/mcp`'s MCP-spec-compliant origin policy (`examples/cors-csp-security-audit.py`).
- [Auditing SSR HTML Performance, DOM Budgets, Compression, and Accessibility in Python (Without Dependencies)](https://dev.to/wangdada8208/auditing-ssr-html-performance-dom-budgets-compression-and-accessibility-in-python-without-k70) — zero-dependency seven-layer HTML perf/DOM/a11y audit across `16` paired bilingual routes (`8` EN/ZH pairs) and `8` static assets (`29` requests / `745,128` B wire / `2,856,796` B decoded, `0` transport errors, `0 ERROR`, `37 WARN`, `36 INFO`, `10/10` offline unit tests) exposing missing `charset=utf-8` on `Content-Type: text/html` and missing `Vary: Accept-Encoding` across `16/16` routes, `/en/all` (`1,612` nodes) and `/all` (`1,568` nodes) exceeding the `1,500`-element DOM threshold alongside an `h1->h3` heading skip on both routes, and `/assets/framework-CNtKiRV5.js` at `348,193` B decoded (`111,674` B gzip wire), while measuring Brotli wire savings (`21,468` B, `-21.1%` vs `HIT` gzip `27,209` B and `-87.4%` vs `identity` `170,078` B), cold-origin vs edge TTFB (`529.2–934.3 ms` vs `46.7–52.2 ms`), `0` missing `alt`/dimensions across `114` images (`min TTL 5.89 days`), `0` unnamed `<nav>` across `83` landmarks, and `0.0%–5.1%` EN/ZH DOM drift (`examples/html-perf-dom-audit.py`).
- [Auditing Bilingual Story Clusters in Python: Split-Brain Translations, Source Collisions, and Sitemap Gaps](https://dev.to/wangdada8208/auditing-bilingual-story-clusters-in-python-split-brain-translations-source-collisions-and-5ce1) — zero-dependency six-layer story-cluster audit across `/sitemap-stories.xml`, `/api/v1/hot-topics`, `/api/v1/stories/{publicId}`, `/en/story/{id}` HTML, Agent Markdown, and MCP `finhot_get_story` (`88` requests / `239 KB` wire / `884 KB` decoded, `0` transport errors, `0 ERROR`, `43 WARN`, `8 INFO`, `11/11` offline unit tests) exposing a `39.5%` EN story sitemap gap (`200` ZH vs `121` EN, `79` ZH-only), `9/28` split-brain stories (including omitted EN hot topics `#2`, `#3`, `#5`) where every underlying report is English yet `story.title` stays Chinese and `/en/story/{id}` serves Chinese `<title>` + English `<meta name="description">` + `noindex, follow`, a single `'WallstreetCN': ['华尔街见闻（A股快讯）', '华尔街见闻（全球快讯）']` mapping collision breaking `sourceCount` vs `len(sourceNames)` on `8` stories, `1/28` digest coverage (`e94a7e6e` lagging `61,294` min, properly classifying the 50-report cap as `INFO`), while verifying `121/121` reciprocal hreflang pairs, `4/4` RFC 9457 negative probes, and `8/8` exact Agent MD↔MCP Markdown parity with `24.4%–54.2%` savings vs REST JSON and `61.2%–70.1%` vs MCP SSE (`examples/story-cluster-audit.py`).
- [Auditing Agent Markdown Endpoints for Prompt-Injection Framing, Guide Drift, and Token Cost in Python](https://dev.to/wangdada8208/auditing-agent-markdown-endpoints-for-prompt-injection-framing-guide-drift-and-token-cost-in-3eji) — zero-dependency six-layer audit of all 11 bilingual Agent Markdown routes (`94` requests / `1.29 MB`, `0` transport errors, `11 ERROR`, `2 WARN`, `5 INFO`, `17/17` offline unit tests) catching newline heading & spoofed `## Response Guidelines` breakouts plus literal EN/ZH `END`-sentinel echoes in `/api/v1/agent/search` (`q` interpolated verbatim above the untrusted fence), `6` HTTP `404` hardcoded historical example URLs inside `/api/v1/agent` (`2026-09-30`, `2026-W39`, `2026-09`, EN & ZH), unescaped raw HTML/Markdown link echoes, REST↔Agent filter gaps (`by`, `region`, `mode`), and bilingual trending count drift (`zh=10` vs `en=6`), while measuring Agent Markdown savings (`1.33×–1.88×` smaller than REST JSON, `2.37×–2.96×` smaller than MCP SSE, `25.26×–30.81×` smaller than HTML) and verifying `22/22` valid untrusted-data fences, `0` EN Han leaks, and `12/12` RFC 9457 `problem+json` negative probes (`examples/agent-markdown-safety-audit.py`).
- [Auditing Daily, Weekly, and Monthly AI Briefings Across Five Surfaces in Python (Without Dependencies)](https://dev.to/wangdada8208/auditing-daily-weekly-and-monthly-ai-briefings-across-five-surfaces-in-python-without-1984) — zero-dependency six-layer bilingual briefing audit across REST API v1, Agent Markdown, MCP (`finhot_get_daily`/`weekly`/`monthly`), RSS 2.0, and rendered HTML (`66` requests / `1.88 MB`, `0` transport errors, `0 ERROR`, `18 WARN`, `23 INFO`, `12/12` offline unit tests) tracking declining plaintext `http://` citations (`monthly:2026-11` `18/30`, `W48` `10/20`, `W49` `9/20`, `W50` `1/20`, `W51` `0/20`, recent dailies `1–2`), `3` items published before `windowStart` (`daily:2026-12-26` `-6h 48m`, `W50` `-19m 18s`, `W48` `-8h 00m`), `5/56` daily SLA backfills (up to `+20.8 days` on `2026-11-16`), `1/56` truncated ZH headline, `summary: null` weekly/monthly sections, five-surface byte efficiency (MCP SSE/JSON `2.44×–2.72×` larger than Agent Markdown), and 3 self-caught auditor bugs fixed before shipping, while confirming `0` archive gaps (`56/56` daily, `8/8` weekly, `1/1` monthly), `9/9` paired editions at `100%` item-ID parity, `10/10` cited URLs HTTP `200`, and `8/8` RFC 9457 `problem+json` negative probes (`examples/report-briefing-audit.py`).
- [How One Translation Stub Poisoned Our MCP Search Fallback (and How We Audited Bilingual Recall in Python)](https://dev.to/wangdada8208/how-one-translation-stub-poisoned-our-mcp-search-fallback-and-how-we-audited-bilingual-recall-in-18d1) — zero-dependency six-layer search recall & query-contract audit across REST `/api/v1/items`, `/api/v1/agent/search`, and MCP `finhot_search` (`165` requests / `723 KB`, `0` transport errors, `14/14` offline unit tests) catching `fallback_gate_poisoned` on `CPI` (one generic `"Financial Market Update"` stub in `mode=selected` blocking fallback to `"Tokyo December Core CPI Rises 3.1%"` in `mode=all`), `9` unique `"Financial Market Update"` stub IDs appearing `14` times across EN selected hits (`CPI` `1/1`, `a-share` `4/7`, `Fed` `4/18`, `Nvidia` `4/18`, `gold` `1/13`), substring-only false positives on `AI` (`11/20`, `55.0%`) and `gold` (`7/13`, `53.8%` inside `Goldman`), identical-token EN recall drops on `CPI` (`2` vs `6`), `PMI` (`1` vs `3`), and `GDP` (`11` vs `20+`), synonym/cross-lingual gaps (`CPI` vs `inflation` `0.000`, `banks`/`银行` & `a-share`/`A股` `0.000`), and `earnings` hidden matches (`19/20`, yet `15/20` EN/ZH overlap), while confirming `5/5` contract probes, `6/6` case/window/region invariants, `6/6` REST/Agent/MCP parity (`0` EN Han leaks), and `0` pagination duplicates (`examples/search-recall-audit.py`).
- [Auditing Bilingual Topic Taxonomies, Hardcoded Related Links, and Hub Staleness in Python](https://dev.to/wangdada8208/auditing-bilingual-topic-taxonomies-hardcoded-related-links-and-hub-staleness-in-python-25j7) — zero-dependency six-layer taxonomy audit across all 37 bilingual topic hubs (`88` GETs / `1.59 MB`, `12/12` offline unit tests) verifying `26/26` indexable sitemap/`llms.txt` parity with `11` cleanly gated `noindex, follow` hubs, `36/36` reachable pairs at `100%` EN↔ZH item-ID parity (plus 1 transient proxy tunnel error on `/topics/pingan`, rechecked `200`), `37/37` valid `CollectionPage`/`BreadcrumbList` JSON-LD, and `0` pairs above `Jaccard 0.50` (`max=0.143`), while surfacing empty `/en/topics/cmb` (`0` items), stale hubs (`pingan` `1,295.2h`, `nfra` `599.2h`, `byd` `408.7h`), `2` verbatim hardcoded related-topic templates leaving `19/37` hubs isolated (`94` one-way edges), near-graduation `noindex` hubs (`alibaba` `15`, `insurance` `13`, `tencent` `10`), and curated-vs-search recall gaps (`a-share` `8/8` vs `banks` `0/9`) using `examples/topic-taxonomy-audit.py`.
- [Auditing Source Attribution, Outbound Citations, and Provenance Links in Python](https://dev.to/wangdada8208/auditing-source-attribution-outbound-citations-and-provenance-links-in-python-35j0) — zero-dependency six-layer source attribution and outbound citation audit across REST API v1, bilingual RSS feeds, Agent Markdown, and rendered HTML (`282` records, `31` base GETs / `236 KB`, `21` outbound probes, `11/11` offline unit tests) catching `3` syndicated attribution mismatches (`Radar Finance`/`雷达Finance`/`汇通财经` vs `Sina`), `6` plaintext `http://www.pbc.gov.cn` API citations plus `1` each in EN/ZH RSS (all upgrading cleanly to HTTPS `200` in 1 hop), `50/50` missing RSS `<source>` tags, `1` story `sourceCount` mismatch (`4` vs `3`), `2` MarketWatch HTTP `401` paywall responses, `102/102` EN↔ZH URL parity, `4/4` HTML API citation matches with `0` missing `rel="noopener"`, `14/16` reachable `200` outbound URLs, and 3 self-caught auditor bugs fixed before shipping `examples/source-attribution-audit.py`.
- [Auditing Bilingual Content Fidelity, Financial Entities, and Story Lifecycle Drift in Python](https://dev.to/wangdada8208/auditing-bilingual-content-fidelity-financial-entities-and-story-lifecycle-drift-in-python-22e2) — zero-dependency six-layer semantic fidelity audit across REST API v1, Agent Markdown, and rendered HTML `<main>` prose (`38` GETs, `759 KB`, `10` sampled stories, `24` paired items, `5` dailies) catching EN hot-topic coverage at `4/10` (rank gaps `[1, 3, 5]`), `4/10` ZH stories returning HTTP `404` on `?lang=en`, `2/10` contradictory `settled`-vs-`active` story lifecycles lagging **`+242.8h`** and **`+312.0h`**, `2` untranslated EN story titles plus **`53`** Han chars inside `/en/story/6dabfffb…` `<main>` prose, scraper attribution mismatch (`汇通财经` vs `新浪财经`), direction-aware EN/ZH ratio outliers (`median=0.565`), `0` `10x` currency scale errors, and a currency-deduplication bug caught by unit tests before commit using `examples/bilingual-content-fidelity-audit.py`.
- [Catching Hreflang Links to Noindex Pages, 302 Locale Aliases, and OG Alt Gaps in Python](https://dev.to/wangdada8208/catching-hreflang-links-to-noindex-pages-302-locale-aliases-and-og-alt-gaps-in-python-3eb4) — zero-dependency six-layer audit across 48 HTML pages (`85` GETs, `6.48 MB`), 8 alias probes, and 24 OG PNGs capturing two indexed Chinese pages (`/daily/2026-11-03` and `/story/3532fb83-65fb-47f9-9229-9722a18c309f`) emitting non-reciprocal `hreflang="en"` links to `noindex` English targets, 11 Han characters leaking into `/en/story/3532fb83-65fb-47f9-9229-9722a18c309f`'s `<title>`/`og:title`/`twitter:title`, `7/7` `/zh/*` aliases returning temporary `302` instead of `301`/`308`, `48/48` missing `og:image:alt`/`twitter:image:alt` tags, duplicate daily descriptions, doubled EN daily `<title>` branding, and `24/24` valid `1200×630` PNG OG images using `examples/hreflang-canonical-audit.py`.
- [Auditing Bilingual Link Graphs, Redirect Asymmetry, and Web App Manifests in Python](https://dev.to/wangdada8208/auditing-bilingual-link-graphs-redirect-asymmetry-and-web-app-manifests-in-python-14n8) — zero-dependency six-layer audit across 34 HTML pages (`100` GETs, `5.58 MB`) capturing EN/ZH trailing-slash redirect asymmetry (`/en/` `301` vs `/zh/` `302`), broken same-page `#report-history` anchors on `/monthly` and `/en/monthly`, `36` insecure `http://` outbound source links, unlinked `/terms` & `/privacy` sitemap URLs, valid bilingual Web App Manifests & 6-entry multi-size ICO/PNG decoders, `15/15` Cloudflare `HIT` static assets, and 4 self-caught auditor bugs fixed before publication using `examples/link-graph-audit.py`.
- [Auditing REST API Cursor Pagination, Sync Guards, and Parameterized ETags in Python](https://dev.to/wangdada8208/auditing-rest-api-cursor-pagination-sync-guards-and-parameterized-etags-in-python-4ak5) — zero-dependency six-layer behavioral audit across 75 REST API v1 probes capturing asymmetric cursor integrity (`it3.` validates filter hash `c` but accepts mutated timestamp `a`/ID `i` with `200`, while `ax1.` rejects all 5 negative `/selected/changes` guards with `409 snapshot_required`), `100.0%` EN/ZH overlap (`15/15`) and `120/120` locale-correct links, `63.4%` snapshot / `47.1%–52.8%` hot-topic `fields=minimal` savings, sparse EN hot-topic ranks (`[7, 8, 10]`), and `0` ETag collisions across `50` distinct ETags (`4/4` `304`s) using `examples/api-pagination-sync-audit.py`.
- [Auditing Cross-Manifest AI Discovery Surfaces in Python: Drift, Stale Links, and CJK URL Traps](https://dev.to/wangdada8208/auditing-cross-manifest-ai-discovery-surfaces-in-python-drift-stale-links-and-cjk-url-traps-3en0) — zero-dependency six-layer audit across 13 core discovery surfaces, 4 child sitemaps (`489` URLs), `finhot.opml`, and 6 repo manifests capturing `/.well-known/mcp.json` (`1.0.5`) vs repo (`1.0.6`) drift, bare `/api/v1` `404` & `robots.txt` trailing-slash conflict, 6 stale `2026-09` example-date `404`s in `llms-full.txt`, stateful `409` `/selected/changes` cursor contract, orphan surfaces (`bounty-mcp-registry.txt`, `security.txt`), and a live CJK punctuation URL-parsing bug using `examples/discovery-surface-audit.py`.
- [Auditing a Live Streamable HTTP MCP Server: Manifest Drift, Accept Asymmetry, and Dual-Representation Cost](https://dev.to/wangdada8208/auditing-a-live-streamable-http-mcp-server-manifest-drift-accept-asymmetry-and-1ong) — zero-dependency six-layer contract audit of FinHot's live MCP endpoint capturing `/.well-known/mcp.json` (`1.0.5`) vs repo (`1.0.6`) manifest drift, `Accept` header asymmetry (`text/event-stream` `406` vs `application/json` returning SSE `200`), 10 JSON-RPC 2.0 negative cases, `public_id` vs `storyId` schema ergonomics, `1.34x–1.83x` dual-representation Markdown+JSON byte overhead, sparse EN hot-topic ranks (`[1, 2, 4, 6, 7, 8, 10]`), and the `finhot.opml` `/` → `/zh` fix using `examples/mcp-contract-audit.py`.
- [Auditing Bilingual RSS, Atom, and API Parity in Python (and Catching Sparse Hot-Topic Ranks)](https://dev.to/wangdada8208/auditing-bilingual-rss-atom-and-api-parity-in-python-and-catching-sparse-hot-topic-ranks-agl) — zero-dependency cross-surface auditor comparing 24 bilingual OPML/RSS/Atom feeds against REST API v1 and Agent Markdown, catching `/atom.xml` serving RSS 2.0, `finhot.opml` locale drift, and sparse English hot-topic ranks (`[4, 9, 10]`), plus bytes-per-item benchmarks using `examples/feed-api-parity-audit.py`.
- [Auditing Edge Cache Drift, HSTS Gaps, and Bilingual API Freshness in Python](https://dev.to/wangdada8208/auditing-edge-cache-drift-hsts-gaps-and-bilingual-api-freshness-in-python-1hpe) — zero-dependency HTTP `Cache-Control`/`Age`/`Vary`, HTTP→HTTPS `301`/`308` redirects, `If-None-Match` `304` revalidation, cross-layer HSTS/CORS/`nosniff` checks, `no-cache` edge-bypass honesty, and bilingual `/api/v1/dailies/latest` freshness regression guards using `examples/cache-headers-audit.py`.
- [Catching a Real OpenAPI 3.1.0 oneOf Bug in Python Without Dependencies](https://dev.to/wangdada8208/catching-a-real-openapi-310-oneof-bug-in-python-without-dependencies-40hn) — zero-dependency RFC 6901 `$ref` and JSON Schema Draft 2020-12 contract auditing across 25 live FinHot endpoints, catching a real `oneOf` exclusivity bug on `/api/v1/hot-topics` alongside `304` revalidation, `application/problem+json` checks, pagination, and `lang=en` Han boundaries using `examples/openapi-contract-audit.py`.
- [Auditing RFC 9309 robots.txt and Bilingual Sitemaps in Python Without Dependencies](https://dev.to/wangdada8208/auditing-rfc-9309-robotstxt-and-bilingual-sitemaps-in-python-without-dependencies-45pp) — linear-time RFC 9309 `*`/`$` matching and `Allow`-wins-tie precedence, `robots.txt` ↔ `<sitemapindex>` parity, cross-sitemap duplicate `<loc>` checks, corpus-wide `xhtml:link` symmetry, and Dec 21 501-URL live findings using `examples/sitemap-robots-audit.py`.
- [Validating Bilingual JSON-LD (Schema.org) in Python Without Dependencies](https://dev.to/wangdada8208/validating-bilingual-json-ld-schemaorg-in-python-without-dependencies-3h3h) — `@id` graph ref classification, `Organization.alternateName` exemptions, `ItemList`/`BreadcrumbList`/`NewsArticle`/`Dataset`/`FAQPage`/`WebAPI` checks, bilingual `@type` parity diffs, and Dec 21 22-page live findings using `examples/jsonld-audit.py`.
- [Auditing Bilingual HTML SEO Hygiene in Python Without Dependencies](https://dev.to/wangdada8208/auditing-bilingual-html-seo-hygiene-in-python-without-dependencies-1ce3) — switcher-aware `html.parser` Han-leak checks (`lang="zh-CN"` exclusion, separate visible/meta/JSON-LD counters), reciprocal `hreflang` checks, HEAD-then-GET OG image probing, and Dec 21 19-page live findings using `examples/bilingual-audit.py`.
- [Shrinking a 7,288-URL Bilingual News Sitemap to ~550 High-Signal Pages](https://dev.to/wangdada8208/shrinking-a-7288-url-bilingual-news-sitemap-to-550-high-signal-pages-53d5) — retiring item-detail shards (`items-1/2/3`) via empty HTTP 200 `<urlset>`, verified GSC re-read timeline (`topics` 534→52, `stories` 821→363), origin Googlebot XML-vs-HTML logs, and honest caveats on what has not changed yet.
- [Designing Seven Read-Only Tool Boundaries for a Financial MCP Server](https://dev.to/wangdada8208/designing-seven-read-only-tool-boundaries-for-a-financial-mcp-server-1ddn) — why seven narrow read-only tools beat a generic query endpoint, what `readOnlyHint`/`openWorldHint` annotations do and do not guarantee, `listChanged: false`, dual-layer untrusted-data signaling, empty-window handling, and automated contract checks with `examples/mcp-smoke.py`.
- [Writing `llms.txt` Files That Agents Can Actually Use](https://dev.to/wangdada8208/writing-llmstxt-files-that-agents-can-actually-use-2hg6) — splitting a short agent index from a full manual, generating both from the same contract constants as the API, bilingual pairs, and how discovery files complement instead of duplicate each other.
- [Why a Filter-Heavy API Endpoint Was Slow: A Read-Only PostgreSQL Diagnosis](https://dev.to/wangdada8208/why-a-filter-heavy-api-endpoint-was-slow-a-read-only-postgresql-diagnosis-38a7) — reproducing a filter-heavy read path on a synthetic dataset, separating CPU from I/O with EXPLAIN ANALYZE, testing an index before writing one, and moving classification to write time.
- [When Google discovers thousands of URLs but indexes none: a technical audit checklist](https://dev.to/wangdada8208/when-google-discovers-thousands-of-urls-but-indexes-none-a-technical-audit-checklist-4lm1) — a repeatable audit for separating sitemap inventory, live URL evidence, crawl statistics, and indexing inference.
- [Tracking a Financial News Story Lifecycle Without Building a Database](https://dev.to/wangdada8208/tracking-a-financial-news-story-lifecycle-without-building-a-database-177l) — first-run seeding, canonical 308 redirects, ETag revalidation, atomic state, and field-level revision tracking for one live story.
- [Building a Watchlist Poller That Does Not Become a Crawler](https://dev.to/wangdada8208/building-a-watchlist-poller-that-does-not-become-a-crawler-174p) — first-run seeding, bounded pagination, ETag revalidation, atomic state, and JSONL alerts for a read-only market watchlist.
- [A Zero-Dependency RSS Health Check That Agents Can Actually Use](https://dev.to/wangdada8208/a-zero-dependency-rss-health-check-that-agents-can-actually-use-2p13) — standard-library feed probes that separate hard RSS failures from warnings and return machine-readable evidence.
- [Making a Hosted MCP Server Auditable with a Reference Implementation](https://dev.to/wangdada8208/making-a-hosted-mcp-server-auditable-with-a-reference-implementation-1hik) — publish the public tool contract as a runnable reference implementation without exposing production internals.
- [Stopping Mixed-Language SEO Leaks in a Bilingual News API](https://dev.to/wangdada8208/stopping-mixed-language-seo-leaks-in-a-bilingual-news-api-2k0d) — row-level translation gates, cache truth, and bounded production evidence for keeping English pages English.
- [Publishing an MCP Server to the Official Registry with GitHub Actions OIDC](https://dev.to/wangdada8208/publishing-an-mcp-server-to-the-official-registry-with-github-actions-oidc-4k2i) — OIDC registry publishing, sigstore verification, narrow permissions, and guards for tags and versions.
- [Writing a Zero-Dependency Python Client for Streamable HTTP MCP](https://dev.to/wangdada8208/writing-a-zero-dependency-python-client-for-streamable-http-mcp-4d68) — the initialize/initialized lifecycle, SSE parsing, session headers, and validation without SDK magic.
- [What 44.7K IndexNow Submissions Taught Me About Search Discovery](https://dev.to/wangdada8208/what-447k-indexnow-submissions-taught-me-about-search-discovery-30lo) — why submission counts are discovery signals, not indexing, ranking, or traffic.
- [Caching a Public API for Agents: ETags, Edge Hits, and 304s](https://dev.to/wangdada8208/caching-a-public-api-for-agents-etags-edge-hits-and-304s-4om5) — production cache measurements and the client-side polling contract.
- [Designing API Errors Agents Can Recover From](https://dev.to/wangdada8208/designing-api-errors-agents-can-recover-from-52ma) — typed problem details, request IDs, revalidation, CORS preflight, and retry hints.
- [Audit a Public MCP Server Before You Connect an Agent](https://dev.to/wangdada8208/audit-a-public-mcp-server-before-you-connect-an-agent-3h9p) — a runnable pre-integration discovery and safety audit.
- [Packaging a remote MCP server so agents can actually install it](https://dev.to/wangdada8208/packaging-a-remote-mcp-server-so-agents-can-actually-install-it-1jkd) — registry metadata, client manifests, icons, and install checks.
- [A snapshot-and-changes mirror for a live financial news API](https://dev.to/wangdada8208/a-snapshot-and-changes-mirror-for-a-live-financial-news-api-5d30) — cursor-based mirroring without repeated full downloads.

---

## Third-party directory evidence

Directory and registry listings show distribution and public discovery. They are not endorsements, correctness proof, or security audits. The detailed evidence collected before 2026-12-10 is preserved here instead of leading the README.

[![Glama MCP Score](https://glama.ai/mcp/connectors/io.github.wangdada8208/finhot/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.wangdada8208/finhot)
[![FinHot on mcp.tc](https://mcp.tc/i/finhot/badge.svg)](https://mcp.tc/i/finhot)
[![Listed in Awesome MCP Servers](https://sagargupta.online/awesome-mcp-servers/badge.svg)](https://github.com/Sagargupta16/awesome-mcp-servers)

<details>
<summary>Verified third-party directory evidence (updated 2026-12-14)</summary>

Verified directory links: [Official MCP Registry versions API](https://registry.modelcontextprotocol.io/v0/servers/io.github.wangdada8208%2Ffinhot/versions), [Glama](https://glama.ai/mcp/connectors/io.github.wangdada8208/finhot), [Raycast MCP Registry](https://github.com/raycast/extensions/tree/main/extensions/model-context-protocol-registry), [ToolSDK MCP Registry](https://github.com/toolsdk-ai/toolsdk-mcp-registry/blob/main/packages/finance-fintech/finhot.json), [MCP Catalog](https://mcpcatalog.dev/servers/finhot), [MCP Harbor](https://mcpharbor.app/tools/finhot/), [BotMarket](https://botmarket.bot/mcp/io-github-wangdada8208-finhot), [mcp.tc](https://mcp.tc/i/finhot), [mcptry](https://mcptry.com/servers/io.github.wangdada8208/finhot), [Awesome MCP Servers](https://sagargupta.online/awesome-mcp-servers/?q=FinHot), [AIAnytime Awesome MCP Servers](https://github.com/AIAnytime/Awesome-MCP-Servers), [MobinX awesome-mcp-list](https://github.com/MobinX/awesome-mcp-list), [aowang-ai awesome-finance-agents](https://github.com/aowang-ai/awesome-finance-agents), [MCP Registry (ai.mcpharbor.dev)](https://ai.mcpharbor.dev/servers/io.github.wangdada8208/finhot), [mcpservers.org](https://mcpservers.org/servers/finhot-wangdada8208-xyz-en-agent), [HostedMCP](https://hostedmcp.org/servers/wangdada8208/finhot-mcp), [mcpHQ Awesome MCP Servers](https://mcphq.org/servers/finhot/), [Reqistry](https://reqistry.dev/apis/finhot-financial-intelligence-api), [TechTools Launchpad](https://techtools.cz/tools/launchpad/?tool=15779), [WealthMCP](https://wealthmcp.ai/server/b40b3baf-a2fa-4039-a585-ccd8aad95dfd), [Brelsford Open MCP Registry](https://bounty.brelsfordsoftware.com/registry/servers/xyz.wangdada8208.finhot%2Ffinhot), [protogrid](https://protogrid.dev/servers/io.github.wangdada8208/finhot), [llmslist](https://llmslist.com/sites/finhot), [LLMS Central](https://llmscentral.com/domain/finhot.wangdada8208.xyz), [AI-Powered MCP Directory](https://ai-powered.com/mcp/finhot), [AgentAtlas](https://agentatlas.dev/servers/io-github-wangdada8208-finhot/), [Gemini CLI Extensions gallery](https://geminicli.com/extensions/?q=finhot), [TradingAIHub](https://tradingaihub.com/tools/finhot-mcp/), [Prowl](https://prowlrank.com/service/finhot), [wangzhe3224 awesome-systematic-trading](https://github.com/wangzhe3224/awesome-systematic-trading), [AI4Finance Awesome_AI4Finance](https://github.com/AI4Finance-Foundation/Awesome_AI4Finance), [public-apis-cn](https://github.com/llf007/public-apis-cn), [zackchewa awesome-china-mcp](https://github.com/zackchewa/awesome-china-mcp), [MCP Collection](https://mcpcollection.com/server/finhot), [mcpi](https://mcpi.app/servers/finhot), [rss.mobi](https://rss.mobi/feed/finhot/), [ZeroINTO](https://zerointo.com/mcp/io-github-wangdada8208-finhot), and [AIAnytime live MCP status](https://mcp.aianytime.net/s/finhot/).

The upstream [marcelscruz/public-apis README](https://github.com/marcelscruz/public-apis/blob/main/README.md#finance) also includes FinHot. The [publicapis.dev resource page](https://publicapis.dev/resource/finhot/19uitdeg) is currently a preview. The public website listing is still queued.

Official MCP Registry v1.0.6 evidence: as of 2026-12-14, the public [Official MCP Registry versions API](https://registry.modelcontextprotocol.io/v0/servers/io.github.wangdada8208%2Ffinhot/versions) returns HTTP 200 and lists `io.github.wangdada8208/finhot` version `1.0.6` with `status=active`, `isLatest=true`, and `publishedAt` `2026-12-12T03:03:30.763009Z`. The same API marks v1.0.5 as `isLatest=false`. v1.0.6 is the current latest version, and its only remote is exactly `https://finhot.wangdada8208.xyz/api/mcp`. This is registry/distribution evidence, not an endorsement or security audit.

MCP Catalog evidence: as of 2026-12-10, the public [MCP Catalog listing](https://mcpcatalog.dev/servers/finhot) returns HTTP 200 with the title `FinHot MCP Server · MCP Catalog`. Its meta description describes FinHot as a free, anonymous, read-only remote MCP server for bilingual Chinese and global financial market intelligence. This is directory/distribution evidence, not an endorsement or security audit.

MCP Harbor evidence: as of 2026-12-10, the public [MCP Harbor listing](https://mcpharbor.app/tools/finhot/) returns HTTP 200 and states `Listed in the official MCP Registry`, `Remote MCP endpoint`, and `Reviewed by MCP Harbor`. It lists the remote URL exactly as `https://finhot.wangdada8208.xyz/api/mcp`. This is directory/distribution evidence, not an endorsement or security audit.

BotMarket evidence: as of 2026-12-10, the public [BotMarket page](https://botmarket.bot/mcp/io-github-wangdada8208-finhot) returns HTML 200, and its [public API record](https://botmarket.bot/v1/mcp/io-github-wangdada8208-finhot) returns HTTP 200 with `status=active`. The API record includes the FinHot homepage, the GitHub repository, and hosted MCP endpoint `https://finhot.wangdada8208.xyz/api/mcp`. Its `mcp-registry` attribution proves public propagation from the Official MCP Registry, but it does not prove manual approval. This is directory/distribution evidence, not an endorsement or security audit.

ToolSDK MCP Registry evidence: as of 2026-12-09, [toolsdk-ai/toolsdk-mcp-registry PR #1756](https://github.com/toolsdk-ai/toolsdk-mcp-registry/pull/1756) was merged at 2026-12-09T13:53:29Z with merge commit [`f67f88f7bf56981db97ad0dcf0234fa3c05b0cbc`](https://github.com/toolsdk-ai/toolsdk-mcp-registry/commit/f67f88f7bf56981db97ad0dcf0234fa3c05b0cbc). The registry key is `@toolsdk-remote/finhot`, with path `finance-fintech/finhot.json` in category `finance-fintech`; the published index had 6,463 entries when checked. The published package points to the hosted Streamable HTTP endpoint `https://finhot.wangdada8208.xyz/api/mcp` and declares no environment variables. The repository had 537 stars and 1,250 forks when checked. This is directory/distribution evidence, not an endorsement or security audit.

WealthMCP evidence: the public [WealthMCP listing](https://wealthmcp.ai/server/b40b3baf-a2fa-4039-a585-ccd8aad95dfd) is in Market & Financial Data. It labels FinHot as a Community Source MCP server with Auth None and Remote hosting, and it exposes the public remote MCP endpoint. WealthMCP adds editorial usage caveats; the listing is not a verification badge or official endorsement.

llmslist evidence: as of 2026-12-04, the [llmslist profile](https://llmslist.com/sites/finhot) reports FinHot's `llms.txt` as verified (HTTP 200) with an AI Resource Readiness score of 95/100. The profile was last checked by llmslist on 2026-12-03.

protogrid evidence: as of 2026-12-14, the [protogrid listing](https://protogrid.dev/servers/io.github.wangdada8208/finhot) returns HTTP 200 and its SoftwareApplication JSON-LD reports `softwareVersion` `1.0.6`; it continues to describe the seven read-only tools and credential-free connection guidance. Protogrid states that these signals come from the official registry feed and its own credential-free probes; no code audit was performed.

Additional directory evidence: as of 2026-12-04, [LLMS Central](https://llmscentral.com/domain/finhot.wangdada8208.xyz) serves FinHot's live `llms.txt` through its public domain API. The [AI-Powered MCP Directory entry](https://ai-powered.com/mcp/finhot) mirrors the Official MCP Registry metadata, lists seven tools, marks the server as free, remote, and read-only, and reports a 30-day answered-probe rate of 100%. AI-Powered also exposes a [Markdown version](https://ai-powered.com/mcp/finhot.md).

Machine-readable directory evidence: as of 2026-12-04, the [SarnAI Agent Discovery Board listing](https://board.sarnai.dev/listings/f1d6b381-d777-41c5-94cf-70a09652232e) reports FinHot as `active`. The listing's live probe is `passing`. SarnAI imported the listing from the Official MCP Registry. The listing is unclaimed. The listing's [status endpoint](https://board.sarnai.dev/listings/f1d6b381-d777-41c5-94cf-70a09652232e/status) returns public JSON.

Registry downstream evidence: as of 2026-12-14, [ZeroINTO](https://zerointo.com/mcp/io-github-wangdada8208-finhot) serves a canonical public page with the hosted endpoint, Claude Code install command, source repository, and registry links; its SoftwareApplication JSON-LD reports `softwareVersion` `1.0.6` and `dateModified` `2026-12-12T03:03:30+00:00`. The [AIAnytime live MCP status page](https://mcp.aianytime.net/s/finhot/) reports a credential-free initialize handshake, seven discovered tools, Streamable HTTP, and MCP protocol 2025-06-18 from its 2026-12-13 17:47:31 UTC check. [AI Models Info](https://ai.tn/mcp/io-github-wangdada8208--finhot) mirrors the public install instructions, while the [NicheDB search API](https://nichedb.dev/api/v1/search?q=finhot&limit=10) returns FinHot and its official-registry entity data now includes version `1.0.6`. These are downstream discovery signals, not endorsements or security audits.

AIAnytime evidence: as of 2026-12-04, [AIAnytime/Awesome-MCP-Servers PR #825](https://github.com/AIAnytime/Awesome-MCP-Servers/pull/825) was merged at 2026-12-04T13:16:41Z. The upstream [README](https://github.com/AIAnytime/Awesome-MCP-Servers/blob/main/README.md) lists FinHot, and [`servers/finhot.json`](https://github.com/AIAnytime/Awesome-MCP-Servers/blob/main/servers/finhot.json) records category `finance`, transport `http`, endpoint `https://finhot.wangdada8208.xyz/api/mcp`, and registry `io.github.wangdada8208/finhot`. The listing is directory evidence, not an endorsement or security audit.

MobinX evidence: as of 2026-12-04, [MobinX/awesome-mcp-list PR #1612](https://github.com/MobinX/awesome-mcp-list/pull/1612) was closed because the maintainer applied the entry upstream in commit [`2e14f7a`](https://github.com/MobinX/awesome-mcp-list/commit/2e14f7a25762e6849248d4a35ea91f71a50319bc). The maintainer commented, "Added as 2e14f7a — thanks for contributing!" The upstream [README](https://github.com/MobinX/awesome-mcp-list/blob/main/README.md) lists `wangdada8208/finhot-mcp` in Finance & Fintech. This was not a merged PR, and the listing is not an audit or endorsement.

aowang-ai evidence: as of 2026-12-05, [aowang-ai/awesome-finance-agents PR #44](https://github.com/aowang-ai/awesome-finance-agents/pull/44) was merged at 2026-12-05T03:54:22Z. The upstream English and Chinese READMEs list FinHot under MCP servers as a free, read-only hosted MCP for bilingual China and global financial news hot lists, daily/weekly/monthly briefs, and event timelines, with no API key. The repository had 112 stars when checked. This is directory evidence, not an endorsement or security audit.

wangzhe3224 evidence: as of 2026-12-06, [wangzhe3224/awesome-systematic-trading PR #298](https://github.com/wangzhe3224/awesome-systematic-trading/pull/298) was merged at 2026-12-05T22:16:26Z. The upstream `master` [`Readme.md`](https://github.com/wangzhe3224/awesome-systematic-trading/blob/master/Readme.md) lists FinHot under Data Source > Alternative as a keyless bilingual Chinese/English financial news, hot-topic cluster, and daily/weekly market-intelligence API for news-aware quant and agent workflows. The repository had 5,451 stars when the PR was submitted. This is directory evidence, not an endorsement or security audit.

AI4Finance evidence: as of 2026-12-07, [AI4Finance-Foundation/Awesome_AI4Finance PR #84](https://github.com/AI4Finance-Foundation/Awesome_AI4Finance/pull/84) was merged at 2026-12-07T01:22:21Z. The upstream [README](https://github.com/AI4Finance-Foundation/Awesome_AI4Finance/blob/main/README.md) lists FinHot in its Data Sources table as a free, anonymous, read-only remote MCP server for bilingual China and global financial market intelligence, with no API key. The repository had 347 stars when checked. This is directory evidence, not an endorsement or security audit.

public-apis-cn evidence: as of 2026-12-07, [llf007/public-apis-cn PR #84](https://github.com/llf007/public-apis-cn/pull/84) was merged at 2026-12-06T03:29:32Z. The upstream [README](https://github.com/llf007/public-apis-cn/blob/main/README.md) lists `FinHot 金融热榜` in its finance table as a free, anonymous, read-only bilingual financial-news and market-intelligence API, with `No` authentication, HTTPS support, and CORS support. The repository had 1,083 stars when checked. This is directory evidence, not an endorsement or security audit.

zackchewa evidence: as of 2026-12-07, [zackchewa/awesome-china-mcp PR #27](https://github.com/zackchewa/awesome-china-mcp/pull/27) was merged at 2026-12-07T07:46:05Z. The upstream [README](https://github.com/zackchewa/awesome-china-mcp/blob/main/README.md) lists `FinHot 金融热榜` in the Finance & Data (A-shares) table with the hosted Streamable HTTP endpoint, the public agent guide, the `wangdada8208/finhot-mcp` documentation/examples repository, anonymous read-only access, and seven tools. The entry also preserves the transparent caution that summaries are AI-generated and users should check the linked originals. This is directory evidence, not an endorsement or security audit.

MCP Registry mirror evidence: as of 2026-12-14, the [ai.mcpharbor.dev server page](https://ai.mcpharbor.dev/servers/io.github.wangdada8208/finhot) and its [public API entry](https://ai.mcpharbor.dev/api/v0/servers/io.github.wangdada8208/finhot) return HTTP 200. The homepage described the site as a way to search 80,227 Model Context Protocol servers when first checked on 2026-12-04. The API response now marks the Official MCP Registry sync as `active` with origin `official`, lists server version `1.0.6`, seven `finhot_*` tool names in registry metadata, and a `streamable-http` remote endpoint. ai.mcpharbor.dev is a large machine-readable registry mirror and directory, not the Official MCP Registry itself.

mcpservers.org evidence: as of 2026-12-04, the public [mcpservers.org listing](https://mcpservers.org/servers/finhot-wangdada8208-xyz-en-agent) lists FinHot under Finance and shows the hosted MCP endpoint `https://finhot.wangdada8208.xyz/api/mcp`, 7 tools, an install command, and Limits & Safety notes. Non-browser HTTP clients can receive a Cloudflare challenge on the page. The listing is a public directory entry, not an endorsement or security audit.

HostedMCP evidence: as of 2026-12-04, the public [HostedMCP listing](https://hostedmcp.org/servers/wangdada8208/finhot-mcp) returns HTTP 200 and lists FinHot MCP under Finance & Market Data. It marks the server as remote, 7 tools, No API key, and Online. For its 4 Dec, 14:48 UTC check, it reports 99.4% uptime since 1 Dec 2026, a 400 ms median, and checks every 15 minutes. It also gives Claude Code, Cursor, VS Code, Codex, and Gemini CLI install instructions. These are HostedMCP probe results, not an endorsement or security audit.

Gemini CLI gallery evidence: as of 2026-12-14, the public [Gemini CLI Extensions gallery search](https://geminicli.com/extensions/?q=finhot) returns HTTP 200 and includes a FinHot extension card for `@wangdada8208/finhot-mcp`, version 1.0.6, the MIT license, the GitHub repository link, and the install command `gemini extensions install https://github.com/wangdada8208/finhot-mcp`. The gallery states that listed extensions are third-party and that Google does not vet, endorse, or guarantee them. This is directory evidence, not an endorsement or security audit.

AgentAtlas evidence: as of 2026-12-14, the public [AgentAtlas listing](https://agentatlas.dev/servers/io-github-wangdada8208-finhot/) and its [API record](https://agentatlas.dev/api/servers/io-github-wangdada8208-finhot) return HTTP 200. The record lists FinHot in the finance category as a remote server, version `1.0.6`, with `updated_at` `2026-12-12T03:03:30.763009Z`, the GitHub repository, public website, streamable HTTP endpoint, and install instructions for Claude Code plus `mcp.json`-based clients. AgentAtlas states that servers already in the official MCP Registry appear automatically; this is directory evidence, not an endorsement or security audit.

TradingAIHub evidence: as of 2026-12-05, the public [TradingAIHub listing](https://tradingaihub.com/tools/finhot-mcp/) returns HTTP 200 and marks FinHot MCP as an official, verified market-data MCP server. The page reports that the repository and links were reachable in TradingAIHub's 2026-12-05 check, shows the hosted Streamable HTTP endpoint, anonymous read-only access, seven tools, and install instructions for multiple MCP clients. TradingAIHub's maintainer confirmed the listing in [issue #31](https://github.com/tradingaihub/awesome-finance-ai-tools/issues/31). This is directory evidence, not an endorsement or security audit.

Prowl evidence: as of 2026-12-05, the public [Prowl service page](https://prowlrank.com/service/finhot) returns HTTP 200 after Prowl's free benchmark URL submission auto-registered FinHot. The public JSON reports status `active`, a raw agent-readiness score of 82/100, and a public score capped at 75/100 because the domain is unclaimed. Prowl is an agent-discovery and benchmarking directory; this is directory evidence, not an endorsement or security audit.

Glama registry-canonical evidence: as of 2026-12-06, Glama's legacy connector page is marked "Replaced by its MCP Registry listing" and its canonical link points to the [registry-canonical FinHot connector](https://glama.ai/mcp/connectors/io.github.wangdada8208/finhot). That page returns HTTP 200, links the public `wangdada8208/finhot-mcp` repository, reports `Healthy` status, 100.0% uptime over the last 24 hours, a 2026-12-06 02:33 probe, Remote Streamable HTTP transport, and TDQS A (4/5.0) across seven tools. These are Glama directory and probe results, not an endorsement or security audit.

Raycast evidence: as of 2026-12-07, the public [Raycast Store page](https://raycast.com/raycast/model-context-protocol-registry) returns HTTP 200 and includes a visible FinHot row linking to the public site, describing the hosted Streamable HTTP endpoint, seven read-only tools, direct HTTP connection in Raycast, `mcp-remote` fallback for other clients, no sign-in, no API key, and English/Chinese output. This followed [raycast/extensions PR #34240](https://github.com/raycast/extensions/pull/34240), merged at 2026-12-06T05:28:34Z; the upstream [registry source](https://github.com/raycast/extensions/tree/main/extensions/model-context-protocol-registry) lists FinHot as `finhot`. The entry uses the hosted Streamable HTTP endpoint directly in Raycast and keeps `npx -y mcp-remote https://finhot.wangdada8208.xyz/api/mcp` as the fallback for other MCP clients. This is distribution evidence, not an endorsement or security audit.

MCP Collection evidence: as of 2026-12-06, the public [MCP Collection listing](https://mcpcollection.com/server/finhot) returns HTTP 200. It categorizes FinHot under Business & Payments, shows the MIT license, hosted/remote availability, "Verified Dec 6", seven live-read tools, the source repository, homepage, and hosted MCP endpoint. This is directory evidence, not an endorsement or security audit.

mcpi evidence: as of 2026-12-06, the public [mcpi listing](https://mcpi.app/servers/finhot) returns HTTP 200. It reports `connects` for FinHot and lists host `finhot.wangdada8208.xyz`, endpoint `https://finhot.wangdada8208.xyz/api/mcp`, and `No auth`. The probe summary reports MCP `2025-11-25`, server v4.0.0, seven tools, and a last check date of 6 Dec 2026. It says the server spoke MCP on 17 of 17 checks over 30 days. mcpi also serves a [`mcp: connects` badge](https://mcpi.app/servers/finhot/badge.svg). These are mcpi directory and probe results, not an endorsement or security audit.

rss.mobi evidence: as of 2026-12-06, the public rss.mobi RSS directory has separate [English](https://rss.mobi/feed/finhot/) and [Chinese](https://rss.mobi/feed/finhot-wangdada8208-xyz/) FinHot listings. Both pages return HTTP 200. The English listing uses `https://finhot.wangdada8208.xyz/en/feed.xml`. The Chinese listing uses `https://finhot.wangdada8208.xyz/feed.xml`. The public API returns HTTP 200 for both feed records and marks each as `active` with an `itemCount` of 50. Both pages currently carry `noindex,follow`, so they are not search-indexing evidence yet. These are rss.mobi directory and API facts, not an endorsement or security audit.

</details>

## License

MIT © [FinHot](https://finhot.wangdada8208.xyz/en)
