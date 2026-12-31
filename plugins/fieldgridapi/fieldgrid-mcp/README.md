# fieldgrid-mcp

<!-- mcp-name: io.github.fieldgridapi/fieldgrid-mcp -->

[![license: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![MCP](https://img.shields.io/badge/MCP-server-8A2BE2.svg)](https://modelcontextprotocol.io)
[![Add to Claude](https://img.shields.io/badge/Add_to-Claude-D97757?logo=claude&logoColor=white)](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=FieldGrid&connectorUrl=https%3A%2F%2Ffg-api.viewcourier.com%2Fmcp)
[![Live Playground](https://img.shields.io/badge/Try_Live-Playground-38bdf8.svg)](https://fieldgrid-mcp.pages.dev/playground)
[![skills.sh](https://skills.sh/b/fieldgridapi/fieldgrid-mcp)](https://skills.sh/fieldgridapi/fieldgrid-mcp)
[![Apify](https://img.shields.io/badge/Apify-FieldGrid%20Actors-97D700.svg)](https://apify.com/fieldgrid)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-fieldgridapi-fieldgrid-mcp-094b68fd/badge.svg)](https://www.tensorblock.co/mcp/servers/github-fieldgridapi-fieldgrid-mcp-094b68fd)


**Key-free remote MCP: Google Ads Transparency, App Store/Play, Shopify, Chrome Web Store, Bluesky, YC, ATS jobs, HN (20 tools)** at `https://fg-api.viewcourier.com/mcp` ([try all 20 tools live](https://fieldgrid-mcp.pages.dev/playground) · [$9 one-time Credit Pack or $19/mo Pro](https://fieldgrid-mcp.pages.dev/#pricing)), plus a local Apify-backed server.

A [Model Context Protocol](https://modelcontextprotocol.io) server that gives Claude Desktop, Cursor, Windsurf, Claude Code, Hermes and any other MCP client direct access to the [FieldGrid Actors on Apify](https://apify.com/fieldgrid): Shopify store leads, Google Ads Transparency, Shopify App Store, Apple App Store and Google Play data. More tools are coming.

## Remote server (no API key)

A hosted, key-less MCP server is available over Streamable HTTP at **https://fg-api.viewcourier.com/mcp**. Nothing to install and no Apify account. It exposes **20 read-only tools**: Google Ads Transparency Center (`google_ads_search`, `google_ads_advertisers`), Apple App Store (`app_store_reviews`, `app_store_app`, `app_store_search`), Google Play (`google_play_app`, `google_play_reviews`, `google_play_search`), Shopify (`shopify_store`, `shopify_app_store_app`, `shopify_app_store_reviews`, `shopify_app_store_search`), Chrome Web Store (`chrome_extension`, `chrome_reviews`), Bluesky (`bluesky_search`), Greenhouse/Lever/Ashby jobs (`ats_jobs`), Y Combinator (`yc_companies`, `yc_company`), and Hacker News (`hn_stories`, `hn_hiring`).

```bash
# Claude Code
claude mcp add --transport http fieldgrid https://fg-api.viewcourier.com/mcp
```

```json
// Cursor (~/.cursor/mcp.json) and other clients that take a URL
{ "mcpServers": { "fieldgrid": { "url": "https://fg-api.viewcourier.com/mcp" } } }
```

The free tier is **50 tool calls per day per IP** (plus a shared daily cap across all users). For higher volume inside MCP or direct REST, get an instant API key at [fieldgrid-mcp.pages.dev/#pricing](https://fieldgrid-mcp.pages.dev/#pricing) — either the **$9 one-time Credit Pack** (5,000 calls, never expires, no subscription) or **FieldGrid Pro ($19/mo, 10,000 calls/month)** — and pass it via the `Authorization: Bearer <KEY>` HTTP header (never in URL query strings). Also available on RapidAPI: [Google Ads Transparency](https://rapidapi.com/fieldgrid/api/google-ads-transparency-api11), [jobs, YC and Hacker News](https://rapidapi.com/fieldgrid/api/fieldgrid-jobs-startup-data), and [app reviews and Shopify data](https://rapidapi.com/fieldgrid/api/fieldgrid-app-reviews-shopify-data). The Apify-backed local server below is for Actor-based tools (Shopify leads, Google Ads Transparency) with your own `APIFY_TOKEN`.

- **6 tools**: 5 backed by live, pay-per-event Apify Actors (you only pay for the data you get) plus a free `apify_usage` budget check.
- **Hard spend cap on every call**: `maxTotalChargeUsd` defaults to **$0.25** and is enforced by Apify, so an agent cannot run up a bill.
- **Clean JSON summaries**: every result carries the Actor, item counts, the cap used and the items, trimmed to fit your model's context.
- **Runs on your own Apify account** with your `APIFY_TOKEN`. No FieldGrid account, no proxy, no middleman. Apify's free plan includes monthly credits to try it.

## Agent Skills (Claude Code, Codex, Cursor, Gemini CLI)

This repository also ships 3 [Agent Skills](https://agentskills.io/) (`SKILL.md` playbooks) under `skills/` — and the remote MCP server (`https://fg-api.viewcourier.com/mcp`) serves all 3 natively via **Skills over MCP** (MCP `2026-07-28` / `io.modelcontextprotocol/skills`, `server/discover`, `skills/list`, `skills/get`, `resources/read`) alongside 3 MCP workflow prompts (`competitor_app_review_audit`, `startup_hiring_signals`, `shopify_store_intel`):

- [`skills/fieldgrid-web-data`](skills/fieldgrid-web-data/SKILL.md) — full routing guide across all 20 read-only web data tools
- [`skills/app-store-review-intelligence`](skills/app-store-review-intelligence/SKILL.md) — competitive review mining for Apple App Store, Google Play, Chrome Web Store & Shopify App Store
- [`skills/startup-jobs-intel`](skills/startup-jobs-intel/SKILL.md) — hiring and startup research across Greenhouse, Lever, Ashby, Y Combinator & Hacker News

Install all 3 skills in one command with the [skills CLI](https://skills.sh):

```bash
npx skills add fieldgridapi/fieldgrid-mcp
```

## Prefer a plain REST API? (no Apify account)

The data behind the upcoming jobs, Y Combinator, Hacker News, Bluesky, Chrome Web Store and Substack tools is also available today as one REST API on RapidAPI: [FieldGrid Jobs & Startup Data](https://rapidapi.com/fieldgrid/api/fieldgrid-jobs-startup-data). No Apify account or MCP client needed, and the BASIC plan is free (100 requests/month).

- **Jobs**: Greenhouse, Lever and Ashby postings in one normalized shape (`/v1/jobs`)
- **YC companies** (`/v1/yc/companies`, `/v1/yc/company`) and **Hacker News** "Who is hiring?" posts parsed into company, role, location, remote and salary (`/v1/hn/hiring`, `/v1/hn/stories`)
- **Bluesky** profiles, posts and search, **Chrome Web Store** extensions and reviews, **Substack** posts

```bash
curl -s "https://fieldgrid-jobs-startup-data.p.rapidapi.com/v1/jobs?ats=greenhouse&company=stripe&limit=3" \
  -H "X-RapidAPI-Key: YOUR_RAPIDAPI_KEY" \
  -H "X-RapidAPI-Host: fieldgrid-jobs-startup-data.p.rapidapi.com"
```

Paid plans start at $19/month (PRO, 10,000 requests). Subscribe or try the endpoints in the browser: [rapidapi.com/fieldgrid/api/fieldgrid-jobs-startup-data](https://rapidapi.com/fieldgrid/api/fieldgrid-jobs-startup-data).

There is a second REST API for app and e-commerce data: [FieldGrid App Reviews & Shopify Data](https://rapidapi.com/fieldgrid/api/fieldgrid-app-reviews-shopify-data). It covers Shopify store profiles and products, Shopify App Store listings and reviews, and Apple App Store and Google Play app details, search and reviews. The BASIC plan is free (100 requests/month).

```bash
curl -s "https://fieldgrid-app-reviews-shopify-data.p.rapidapi.com/v1/shopify/store?domain=allbirds.com" \
  -H "X-RapidAPI-Key: ***" \
  -H "X-RapidAPI-Host: fieldgrid-app-reviews-shopify-data.p.rapidapi.com"
```

If you only need one thing, there are two single-purpose listings with the same free BASIC plan (100 requests/month) and $19/month PRO (10,000 requests):

- **Job postings only**: [Greenhouse, Lever & Ashby Jobs API](https://rapidapi.com/fieldgrid/api/greenhouse-lever-ashby-jobs-api), one normalized `/v1/jobs` endpoint.

```bash
curl -s "https://greenhouse-lever-ashby-jobs-api.p.rapidapi.com/v1/jobs?ats=greenhouse&company=stripe&limit=3" \
  -H "X-RapidAPI-Key: ***" \
  -H "X-RapidAPI-Host: greenhouse-lever-ashby-jobs-api.p.rapidapi.com"
```

- **Apple App Store reviews only**: [App Store Reviews & Ratings API](https://rapidapi.com/fieldgrid/api/app-store-reviews-ratings-api), with reviews, search and app details (`/v1/appstore/reviews`, `/v1/appstore/search`, `/v1/appstore/app`).

```bash
curl -s "https://app-store-reviews-ratings-api.p.rapidapi.com/v1/appstore/reviews?id=310633997&country=us" \
  -H "X-RapidAPI-Key: ***" \
  -H "X-RapidAPI-Host: app-store-reviews-ratings-api.p.rapidapi.com"
```

## Quick start

1. Get a token: [console.apify.com/account/integrations](https://console.apify.com/account/integrations) (free account is enough).
2. Add the server to your MCP client (`npx -y github:fieldgridapi/fieldgrid-mcp#v0.1.8`, Node 18+) with `APIFY_TOKEN` set. Copy-paste configs below.
> **npm 12+ note:** newer npm versions refuse to install from Git by default. If `npx -y github:fieldgridapi/fieldgrid-mcp#v0.1.8` fails with "Fetching packages of type git have been disabled", use `npx -y --allow-git=all github:fieldgridapi/fieldgrid-mcp#v0.1.8`, or clone the repo and run `npm install && node bin/fieldgrid-mcp.js`.

3. Ask: *"Which Shopify apps does allbirds.com run, and what's their contact email?"* or *"Pull the 1-2 star Apple App Store reviews for Spotify in the US."*

## Tools

| Tool | What it does | Apify Actor |
|---|---|---|
| `shopify_store_intel` | Store leads: business emails, phones, socials, 40+ detected apps/pixels, and products | [fieldgrid/shopify-store-intelligence](https://apify.com/fieldgrid/shopify-store-intelligence) |
| `google_ads_transparency` | Competitor Google Ads text/image/video creatives and advertiser profiles | [fieldgrid/google-ads-transparency-scraper](https://apify.com/fieldgrid/google-ads-transparency-scraper) |
| `shopify_app_store` | Shopify App Store profiles, pricing plans and merchant reviews | [fieldgrid/shopify-app-store-scraper](https://apify.com/fieldgrid/shopify-app-store-scraper) |
| `apple_app_store_reviews` | Apple App Store metadata and multi-country customer reviews | [fieldgrid/apple-app-store-reviews](https://apify.com/fieldgrid/apple-app-store-reviews) |
| `google_play_store` | Google Play app details and reviews | [fieldgrid/google-play-store-scraper](https://apify.com/fieldgrid/google-play-store-scraper) |
| `apify_usage` | Free, read-only budget check: billing-cycle spend, monthly limit and remaining USD on your Apify account | Apify account limits API (no Actor run, costs nothing) |

More FieldGrid tools (jobs, Y Combinator, Substack, Chrome Web Store, Bluesky, Hacker News) are coming as their Actors go public on the Apify Store. Maintainers can preview them early with `FIELDGRID_INCLUDE_PREVIEW=1`; those Actors are not public yet, so the calls fail for other users.

Every Actor tool also accepts these optional arguments (`apify_usage` takes none):

| Argument | Default | Meaning |
|---|---|---|
| `maxTotalChargeUsd` | `0.25` | Hard spend cap in USD for this call (max 50). Apify stops the run when reached. |
| `maxItems` | `50` | Max dataset items returned to the model (response trimming only; cost is bounded by `maxTotalChargeUsd`). |
| `timeoutSecs` | `120` | Run timeout, max 300 (Apify's synchronous limit). |

Set `FIELDGRID_DEFAULT_MAX_CHARGE_USD` to change the default cap for every call.

## Install in your client

### Claude Desktop

Edit `claude_desktop_config.json` (macOS: `~/Library/Application Support/Claude/`, Windows: `%APPDATA%\Claude\`):

```json
{
  "mcpServers": {
    "fieldgrid": {
      "command": "npx",
      "args": ["-y", "github:fieldgridapi/fieldgrid-mcp#v0.1.8"],
      "env": { "APIFY_TOKEN": "your_apify_token" }
    }
  }
}
```

### Cursor

`~/.cursor/mcp.json` (or `.cursor/mcp.json` in a project):

```json
{
  "mcpServers": {
    "fieldgrid": {
      "command": "npx",
      "args": ["-y", "github:fieldgridapi/fieldgrid-mcp#v0.1.8"],
      "env": { "APIFY_TOKEN": "your_apify_token" }
    }
  }
}
```

### Claude Code

```bash
claude mcp add fieldgrid -e APIFY_TOKEN=your_apify_token -- npx -y github:fieldgridapi/fieldgrid-mcp#v0.1.8
```

### Windsurf

`~/.codeium/windsurf/mcp_config.json`:

```json
{
  "mcpServers": {
    "fieldgrid": {
      "command": "npx",
      "args": ["-y", "github:fieldgridapi/fieldgrid-mcp#v0.1.8"],
      "env": { "APIFY_TOKEN": "your_apify_token" }
    }
  }
}
```

### Hermes Agent

Add to `~/.hermes/config.yaml`, then restart Hermes:

```yaml
mcp_servers:
  fieldgrid:
    command: npx
    args: ["-y", "github:fieldgridapi/fieldgrid-mcp#v0.1.8"]
    env:
      APIFY_TOKEN: your_apify_token
```

### Apify hosted MCP (no local install)

Apify runs a hosted MCP server at `https://mcp.apify.com` that can expose any Actor. Point a remote-capable client at it with your token as a Bearer header and select the FieldGrid Actors you want:

```json
{
  "mcpServers": {
    "fieldgrid-apify": {
      "url": "https://mcp.apify.com/?actors=fieldgrid/shopify-store-intelligence,fieldgrid/google-ads-transparency-scraper",
      "headers": { "Authorization": "Bearer your_apify_token" }
    }
  }
}
```

The hosted server passes the full Actor input schema through; `fieldgrid-mcp` adds friendlier tool names, a default spend cap on every call and compact JSON summaries.

## Glama listing

[![fieldgridapi/fieldgrid-mcp MCP server](https://glama.ai/mcp/servers/fieldgridapi/fieldgrid-mcp/badges/score.svg)](https://glama.ai/mcp/servers/fieldgridapi/fieldgrid-mcp)

FieldGrid MCP is listed on [Glama](https://glama.ai/mcp/servers/fieldgridapi/fieldgrid-mcp). There you can browse the server's tools, check its quality score, and try it online with [MCP Inspector](https://glama.ai/mcp/inspector).

## Pricing

FieldGrid Actors use Apify's pay-per-event model and you are billed by Apify to your own account. No subscription, no minimums. Prices (USD) at the time of writing; each Actor's Store page is the source of truth.

| Tool | Billable events (USD) |
|---|---|
| `shopify_store_intel` | Run start: $0.001 · Store profile & leads: $0.005 · Product item: $0.0005 |
| `google_ads_transparency` | Run start: $0.001 · Ad creative: $0.002 · Advertiser profile: $0.003 |
| `shopify_app_store` | Run start: $0.001 · App profile: $0.005 · Review: $0.00015 |
| `apple_app_store_reviews` | Run start: $0.001 · App profile: $0.003 · Review: $0.00015 |
| `google_play_store` | Run start: $0.001 · App profile: $0.002 · Review: $0.0001 |

Example: `apple_app_store_reviews` for one app profile plus 200 reviews costs $0.001 + $0.003 + 200 x $0.00015 = **$0.034**. If a request would cost more than your cap, Apify stops charging at the cap and you get the items collected so far.

## Safety notes

- The token is read from the environment and sent only to `api.apify.com` in an `Authorization` header. It is never put in a URL or logged.
- The Actor tools are marked as billable (not read-only) so clients can ask for confirmation; `apify_usage` is read-only and free, so agents can check remaining budget first. Keep the default cap low and raise it deliberately.
- Synchronous runs end after 300 seconds. For very large jobs, split the request or run the Actor directly from the Apify console.

## Troubleshooting

| Message | Fix |
|---|---|
| `APIFY_TOKEN is not set` | Add the token to the `env` block of your MCP config and restart the client. |
| `rejected the token (401)` | Copy a fresh token from [Apify integrations](https://console.apify.com/account/integrations). |
| `insufficient credits (402)` | Top up at [Apify billing](https://console.apify.com/billing). |
| `408 ... synchronous time limit` | Ask for fewer items/URLs, or raise `timeoutSecs` (max 300). |

## Development

```bash
npm install
npm test        # unit tests + a stdio JSON-RPC round trip (initialize, tools/list, tools/call)
npm start       # stdio server
```

## Support & Privacy

- **Live Playground & Docs**: [fieldgrid-mcp.pages.dev](https://fieldgrid-mcp.pages.dev) · [Interactive Playground](https://fieldgrid-mcp.pages.dev/playground)
- **Support**: Open an issue on [GitHub Issues](https://github.com/fieldgridapi/fieldgrid-mcp/issues)
- **Privacy Policy**: [fieldgrid-mcp.pages.dev/privacy](https://fieldgrid-mcp.pages.dev/privacy)
- **Terms**: [fieldgrid-mcp.pages.dev/terms](https://fieldgrid-mcp.pages.dev/terms)

## License

[MIT](LICENSE) (c) 2026 FieldGrid. Actors and Store pages: [apify.com/fieldgrid](https://apify.com/fieldgrid).
