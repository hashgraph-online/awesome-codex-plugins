---
name: llms-txt-seo-auditor
description: Audit any public website against 10 Technical SEO & AI-Search (/llms.txt, Schema JSON-LD, RFC 9309 robots.txt for GPTBot/ClaudeBot/PerplexityBot, sitemap.xml) criteria, check Vietnam e-invoice XML summaries, and reconcile Shopee/TikTok ND 117 settlement CSVs in seconds.
---

# `llms-txt-seo-auditor`

Zero-dependency Technical SEO, AI-Search readiness & Vietnam e-commerce ND 117/2025 settlement audit skill + Official MCP Registry server (`io.github.thanvantuan/vn-seller-nd117-xml-mcp`).

## Tools & Endpoints

- **Scoped Remote SEO MCP Endpoint (`.mcp.json`, single tool `audit_website_seo_ai`, no auth):**
  `https://radar-day-gia.radardaygia.workers.dev/mcp/seo`
- **Full Remote Streamable HTTP MCP Endpoint (6 tools, no auth):**
  `https://radar-day-gia.radardaygia.workers.dev/mcp`
  - `audit_website_seo_ai(url)`: Scans 10 live SEO & AI-Search signals (`HTTPS`, `<title>`, meta description, `<h1>`, `canonical`, OpenGraph, `Schema.org JSON-LD`, `robots.txt`, `sitemap.xml`, `/llms.txt`) with SSRF & redirect validation.
  - `calculate_marketplace_net_profit(sellPrice, costPrice, platformFeePct)`: Computes net margin & break-even selling price.
  - `reconcile_shopee_nd117_csv(csvText)`: Reconciles Shopee/TikTok settlement CSV rows under ND 117/2025 (`1%` VAT + `0.5%` PIT withholding) and flags negative-margin orders.
  - `estimate_sku_nd117_break_even(sellPriceVnd, costPriceVnd, platformFeePct, taxWithholdPct)`: Calculates SKU break-even price including marketplace fees & ND 117 withholding.
  - `check_einvoice_xml_summary(xmlText)`: Parses Vietnam GDT e-invoice XML (`NĐ 123` / `QĐ 1450` / `NĐ 70` POS) summary totals and line items.
  - `get_upgrade_checkout_urls()`: Returns checkout & web toolkit links.
- **Run via CLI (Node.js >= 20, from pinned release tag `v1.2.0` checkout):**
  ```bash
  node ./bin/cli.mjs example.com
  ```
- **Free Browser Tools (0-server-upload RAM processing):**
  - English AI-Search & Technical SEO Auditor ($9 Fix-Pack Unlock): https://thanvantuan.github.io/cong-cu-chu-shop-2026/ai-seo-llms-txt-auditor.html
  - Vietnamese Technical SEO & AI-Search Auditor (99k VietQR): https://thanvantuan.github.io/cong-cu-chu-shop-2026/kiem-tra-seo-ai-website.html
  - Vietnam E-Invoice XML/ZIP Merger (`NĐ 70`): https://thanvantuan.github.io/cong-cu-chu-shop-2026/gop-hoa-don-dien-tu-xml-sang-excel.html
  - Shopee/TikTok Margin & ND 117 Tax Scanner: https://thanvantuan.github.io/cong-cu-chu-shop-2026/tinh-phi-san-shopee-2026.html
- **GitHub Action CI/CD Gate:** `uses: thanvantuan/llms-txt-seo-auditor@v1` with `url` and optional `min-score` (`0`–`100`).
- **Pro Packs (`$9 USD` on Gumroad):**
  - Agency 5-File SEO & AI-Search Fix-Pack: https://hd58devtools.gumroad.com/l/eyudjc
  - VN E-Invoice XML Pro (`500 XML` batch merge): https://hd58devtools.gumroad.com/l/vn-einvoice-xml-pro
