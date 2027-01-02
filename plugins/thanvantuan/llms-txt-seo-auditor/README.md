# `llms-txt-seo-auditor`

[![Listed on MCPMails Open Directory](https://mcpmails.com/directory/badge/llms-txt-seo-auditor.svg)](https://mcpmails.com/directory/llms-txt-seo-auditor)

Zero-dependency Node.js CLI (`>= 20`) to audit **Technical SEO & AI-Search readiness** (`llms.txt`, Schema.org `JSON-LD`, `robots.txt` for `GPTBot`/`ClaudeBot`/`PerplexityBot`, `sitemap.xml`, HTTPS security headers, `<title>`, meta description, `<h1>`, canonical, OpenGraph) for any public website in seconds — with built-in SSRF and redirect-hop validation.

> **Use online with zero installation:**
> - **English Live Web Auditor (`$9` 5-File Fix-Pack Unlock):** https://thanvantuan.github.io/cong-cu-chu-shop-2026/ai-seo-llms-txt-auditor.html
> - **Vietnamese Web Auditor (`99k` VietQR T+0):** https://thanvantuan.github.io/cong-cu-chu-shop-2026/kiem-tra-seo-ai-website.html
> - **Interactive Toolkit & Checkout Hub:** https://radar-day-gia.radardaygia.workers.dev/#tab-audit
> - **Direct Agency 5-File Fix-Pack (`$9 USD` on Gumroad):** https://hd58devtools.gumroad.com/l/eyudjc?wanted=true
> - **Done-For-You Storefront Fix (From `$19 USD` on Toku):** https://www.toku.agency/agents/haidangdevtools
> - **Write-up on DEV.to:** https://dev.to/thang_lai_7aa7acb63f4fc84/i-built-a-zero-dependency-nodejs-cli-browser-tool-to-audit-llmstxt-technical-seo-in-3-seconds-31b

---

## Run via Pinned Release Tag (`v1.2.0`)

```bash
npx -y github:thanvantuan/llms-txt-seo-auditor#v1.2.0 example.com
```

## GitHub Actions CI/CD Quality Gate (`@v1`)

Fail or report builds whenever `/llms.txt`, `GPTBot`/`ClaudeBot` crawler rules, Schema JSON-LD, or `sitemap.xml` drop below your threshold:

```yaml
- uses: thanvantuan/llms-txt-seo-auditor@v1
  with:
    url: https://example.com
    min-score: "80"
```

---

## Remote MCP Server (`6` Stateless Tools — Cursor / Claude Desktop / Windsurf)

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-thanvantuan-llms-txt-seo-auditor-bc60d94c/badge.svg)](https://www.tensorblock.co/mcp/servers/github-thanvantuan-llms-txt-seo-auditor-bc60d94c)

[![vn-seller-nd117-xml-mcp MCP server](https://glama.ai/mcp/servers/thanvantuan/llms-txt-seo-auditor/badges/score.svg)](https://glama.ai/mcp/servers/thanvantuan/llms-txt-seo-auditor)

### Try Online on Glama & MCP Inspector

- Browse our 6 verified tools & endpoint uptime score on [Glama MCP Server Directory](https://glama.ai/mcp/servers/thanvantuan/llms-txt-seo-auditor) and [Glama Connector Registry](https://glama.ai/mcp/connectors/io.github.thanvantuan/vn-seller-nd117-xml-mcp)
- Test tools live without local setup using [MCP Inspector](https://glama.ai/mcp/inspector) (`https://radar-day-gia.radardaygia.workers.dev/mcp/seo` for single-tool SEO audit, or `https://radar-day-gia.radardaygia.workers.dev/mcp` for the full 6-tool suite)

Connect directly to the zero-install stateless Streamable HTTP MCP endpoint:

```json
{
  "mcpServers": {
    "vn-seller-nd117-xml-mcp": {
      "url": "https://radar-day-gia.radardaygia.workers.dev/mcp"
    }
  }
}
```

Included tools:
- `audit_website_seo_ai`
- `calculate_marketplace_net_profit`
- `reconcile_shopee_nd117_csv`
- `estimate_sku_nd117_break_even`
- `check_einvoice_xml_summary`
- `get_upgrade_checkout_urls`

Upgrade packs (`$9 USD` on Gumroad or instant `$0.10 USDC` Base `x402` API):
- VN E-Invoice XML Pro (`500 XML` batch merge & ND 117 cross-check): https://hd58devtools.gumroad.com/l/vn-einvoice-xml-pro?wanted=true
- Agency 5-File SEO & AI-Search Fix-Pack (`robots.txt` / `llms.txt` / JSON-LD / `sitemap.xml`): https://hd58devtools.gumroad.com/l/eyudjc?wanted=true
- Instant Autonomous Agent API (`x402 v2`, `$0.10 USDC` Base `eip155:8453`, no API key): `https://radar-day-gia.radardaygia.workers.dev/api/x402/seo-fix-pack?url=https://example.com` ([OpenAPI 3.1 Spec](https://radar-day-gia.radardaygia.workers.dev/openapi.json) | [Free Sample](https://radar-day-gia.radardaygia.workers.dev/api/x402/sample))

### Run Locally via Stdio MCP or Docker (Zero Dependencies)

```json
{
  "mcpServers": {
    "llms-txt-seo-auditor": {
      "command": "npx",
      "args": ["-y", "--package=github:thanvantuan/llms-txt-seo-auditor#v1.2.0", "llms-seo-mcp"]
    }
  }
}
```

Or with Docker:

```bash
docker build -t llms-txt-seo-auditor .
docker run -i --rm llms-txt-seo-auditor
```

---

## Quick Start / Chạy nhanh bằng Node.js

```bash
git clone https://github.com/thanvantuan/llms-txt-seo-auditor.git
cd llms-txt-seo-auditor
node bin/cli.mjs example.com
```

Export starter `robots.txt`, `llms.txt`, and `schema.jsonld` templates locally:

```bash
node bin/cli.mjs yourdomain.com --write-sample
```

Output raw JSON or enforce a minimum CI gate score (`0–100`):

```bash
node bin/cli.mjs yourdomain.com --json
node bin/cli.mjs yourdomain.com --min-score 80
```

---

## 10 Checks Included / 10 Tiêu Chí Kiểm Tra

1. **HTTPS & Security Headers** (`Strict-Transport-Security` / `X-Content-Type-Options`)
2. **`<title>` Length** (`20–70` chars)
3. **Meta Description Length** (`60–170` chars)
4. **Primary `<h1>` Structure** (`1–2` tags)
5. **`rel="canonical"`** URL declaration
6. **OpenGraph Tags** (`og:title` & `og:image`)
7. **Schema.org JSON-LD** structured data block
8. **`/robots.txt`** verifying open access for `Googlebot`, `GPTBot`, `ClaudeBot`, `PerplexityBot`
9. **Valid `/sitemap.xml`** (`<urlset>` / `<sitemapindex>`)
10. **AI-Search `/llms.txt`** Markdown directory readiness

## 1-Click Agent Skill & Plugin Install

Install the bundled `ai-seo-llms-txt-audit` Agent Skill and Streamable HTTP MCP server across GitHub Copilot CLI, Claude Code, Codex, and Cursor:

```bash
# Agent Skills CLI (live on https://www.skills.sh/thanvantuan/llms-txt-seo-auditor/llms-txt-seo-auditor)
npx skills add thanvantuan/llms-txt-seo-auditor

# Gemini CLI Extension
gemini extensions install https://github.com/thanvantuan/llms-txt-seo-auditor

# Claude Code / Scoped Single-Tool SEO HTTP MCP (matches .mcp.json)
claude mcp add --transport http ai-seo-auditor https://radar-day-gia.radardaygia.workers.dev/mcp/seo
```

## Run Tests

```bash
npm test
```

## License

MIT
