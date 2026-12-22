# PACKOPT Remote MCP Server

[![bittee/packopt-mcp MCP server](https://glama.ai/mcp/servers/bittee/packopt-mcp/badges/score.svg)](https://glama.ai/mcp/servers/bittee/packopt-mcp)
[![Security: A — Skills Directory](https://www.skillsdirectory.com/api/skills/bittee-packopt/badge)](https://www.skillsdirectory.com/skills/bittee-packopt)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/bittee/packopt-mcp)
[![Public APIs](https://img.shields.io/badge/publicapis.dev-Listed-111214)](https://publicapis.dev/resource/packopt/sswkmd6n)
[![Dev Resources](https://img.shields.io/badge/devresourc.es-Listed-111214)](https://devresourc.es)
[![SuperPublic](https://img.shields.io/badge/SuperPublic-Live-0F7652)](https://superpublic.org/tools/packopt)
[![LibHunt](https://img.shields.io/badge/LibHunt-3D%20Bin%20Packing-111214)](https://www.libhunt.com/r/packopt-mcp)
[![Agents.NET](https://img.shields.io/badge/Agents.NET-Live-0F7652)](https://agents.net/directory/3117)
[![AI-Powered MCP](https://img.shields.io/badge/AI--Powered-MCP%20Live-111214)](https://ai-powered.com/mcp/packopt)
[![Awesome Lists Merged](https://img.shields.io/badge/Awesome%20Lists-10%20Merged-0F7652)](https://github.com/toolsdk-ai/toolsdk-mcp-registry)
[![Install in Cursor](https://img.shields.io/badge/Cursor-1--Click%20Install-000000?logo=cursor)](cursor://anysphere.cursor-deeplink/mcp/install?name=packopt&config=eyJ1cmwiOiJodHRwczovL3BhY2tvcHQueHl6L21jcCJ9)
[![Install in VS Code](https://img.shields.io/badge/VS%20Code-1--Click%20Install-007ACC?logo=visualstudiocode)](https://insiders.vscode.dev/redirect/mcp/install?name=packopt&config=%7B%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A%2F%2Fpackopt.xyz%2Fmcp%22%7D)

Deterministic, sub-millisecond pure-Rust 3D bin-packing, 2027 multi-carrier DIM/Cubic freight rating, zero-overhang Pallet Ti-Hi layout, mixed 3D pallet/container loading, and Regulation (EU) 2025/40 PPWR Art. 24 empty-space compliance — exposed as a hosted remote MCP server.

**Choosing which shipping boxes to reorder?** [Run a free carton check in your browser](https://packopt.xyz/carton-audit) · [Watch the 48s live walkthrough](https://packopt.xyz/demo-walkthrough/). No developer setup required.

- **Remote MCP Endpoint:** `https://packopt.xyz/mcp`
- **Transport:** Streamable HTTP JSON-RPC 2.0 (`protocolVersion: 2025-03-26`)
- **Local Install Required:** None (connect directly via URL)
- **Verified Scale & Latency (`bench_1m`):** **1,297,288 real-SKU orders evaluated / 972,681 full 3D solves in 17.68 s** on 16 vCPUs (`98 MB` peak RSS, **`0 / 972,681` invariant failures** across 11 physics & integer-cent checks) — full 98,644 unmodified Kaggle Olist orders at **375K–602K orders/sec** (`p50 20–31 µs`, `p99 87–180 µs`) + **1,000,000 multi-item US baskets** at **60.8K orders/sec** (`17.43%` / `$8.86M` net savings)
- **Discovery Manifests:** [`/.well-known/mcp.json`](https://packopt.xyz/.well-known/mcp.json) · [`/openapi.json`](https://packopt.xyz/openapi.json) · [`/llms.txt`](https://packopt.xyz/llms.txt) · [`/llms-full.txt`](https://packopt.xyz/llms-full.txt)
- **Copy-Paste REST, Shopify, WooCommerce, Pre-Label Middleware, CI Packaging Gate, n8n & 3PL Big & Bulky / FBA Starters:** [`bittee/packopt-api-examples`](https://github.com/bittee/packopt-api-examples)
- **Agent Skill, Claude Code & Codex Plugin & Verified Indexes:** `/plugin marketplace add bittee/packopt-mcp` · `npx -y skills add bittee/packopt-mcp --skill packopt` ([Official MCP Registry `xyz.packopt/packopt@2.3.0`](https://registry.modelcontextprotocol.io) · [Skills Directory — Security Grade A 100/100](https://www.skillsdirectory.com/skills/bittee-packopt) · HOL Plugin Scanner `94/100 A` · Live on [Glama](https://glama.ai/mcp/servers/bittee/packopt-mcp), [mcpservers.org](https://mcpservers.org/servers/bittee/packopt-mcp), [MCPSDK.dev](https://github.com/toolsdk-ai/toolsdk-mcp-registry), [mcpHQ.org](https://github.com/mcpHQ/awesome-mcp-servers), [Agents.NET](https://agents.net/directory/3117), [AI-Powered](https://ai-powered.com/mcp/packopt), and 11 merged GitHub lists)
- **Repository Scope:** This repository contains integration documentation and MCP registry manifests only. The hosted PackOpt optimization engine (Rust solver, API server, billing) is proprietary and is **not** included in this repository.

---

## Free Developer API Key ($0/mo · 100 live solves/mo)

`https://packopt.xyz/mcp` accepts zero-auth sandbox tool calls out of the box. For 100 monthly live solves and a persisted workspace (custom cartons, negotiated rate cards, SKU Vault), mint a free `pk_free_*` key with no credit card:

```bash
curl -sS -X POST https://packopt.xyz/api/v1/billing/free-key \
  -H "Content-Type: application/json" \
  -d '{}'
```

Pass the returned key as `Authorization: Bearer <YOUR_KEY>` in any MCP client or REST call.

---

## Client Setup

### Agent Skill (Claude Code / Cursor / Codex / Gemini CLI)

```bash
npx -y skills add bittee/packopt-mcp --skill packopt
```

### Gemini CLI

```bash
gemini mcp add --transport http packopt https://packopt.xyz/mcp
```

### Claude Code (Plugin Marketplace or Direct MCP)

```bash
# Option 1: Install as a Claude Code plugin (MCP server + cartonization skill)
/plugin marketplace add bittee/packopt-mcp
/plugin install packopt@packopt

# Option 2: Direct zero-auth Streamable HTTP MCP
claude mcp add --transport http packopt https://packopt.xyz/mcp

# With optional free/pro Bearer key
claude mcp add --transport http packopt https://packopt.xyz/mcp \
  --header "Authorization: Bearer pk_free_your_key"
```

### Claude Desktop / Claude.ai

1. Open **Settings → Connectors → Add custom connector**.
2. Set **Name** to `PACKOPT` and **Remote MCP server URL** to `https://packopt.xyz/mcp`.

Guide: [`https://packopt.xyz/mcp/claude`](https://packopt.xyz/mcp/claude) · [`https://packopt.xyz/mcp/claude-code`](https://packopt.xyz/mcp/claude-code)

### ChatGPT (Custom GPT OpenAPI 3.1 & Remote MCP)

- **Remote MCP Connector:** Add `https://packopt.xyz/mcp` in ChatGPT Connectors / Developer Mode.
- **Custom GPT Action (OpenAPI 3.1):** In **Configure → Actions → Import from URL**, import:

```text
https://packopt.xyz/openapi.json
```

Set Authentication to **None** (sandbox) or **API Key → Bearer** with your `pk_free_*` / `pk_live_*` key. Guide: [`https://packopt.xyz/mcp/chatgpt`](https://packopt.xyz/mcp/chatgpt)

### Antigravity (`mcp_config.json`)

Add to `~/.gemini/antigravity/mcp_config.json`:

```json
{
  "mcpServers": {
    "packopt": {
      "url": "https://packopt.xyz/mcp",
      "headers": {
        "Authorization": "Bearer pk_free_your_key"
      }
    }
  }
}
```

Omit `"headers"` for zero-auth sandbox access. Guide: [`https://packopt.xyz/mcp/antigravity`](https://packopt.xyz/mcp/antigravity)

### Cursor / Windsurf / VS Code

**Cursor** (`.cursor/mcp.json` or `~/.cursor/mcp.json`):

```json
{
  "mcpServers": {
    "packopt": {
      "url": "https://packopt.xyz/mcp"
    }
  }
}
```

**Windsurf** (`~/.codeium/windsurf/mcp_config.json`):

```json
{
  "mcpServers": {
    "packopt": {
      "serverUrl": "https://packopt.xyz/mcp"
    }
  }
}
```

**VS Code** (`.vscode/mcp.json`):

```json
{
  "servers": {
    "packopt": {
      "type": "http",
      "url": "https://packopt.xyz/mcp"
    }
  }
}
```

Guide: [`https://packopt.xyz/mcp/ide-suite`](https://packopt.xyz/mcp/ide-suite)

### n8n / Python / curl

**n8n:** Add an **MCP Client Tool** node with **Endpoint** `https://packopt.xyz/mcp` and **Transport** `HTTP Streamable` (guide: [`https://packopt.xyz/mcp/n8n-make`](https://packopt.xyz/mcp/n8n-make)).

**curl — Zero-Auth 5-Second Test (Dec 21, 2026 UPS 50-lb AHS-Dim Cliff & EU PPWR Art. 24):**

```bash
# 1. Test a 50×10×10 in (1270×254×254 mm), 14 lb (6350 g) carton against the Dec 21 UPS 50-lb AHS-Dim cliff
curl -sS -X POST https://packopt.xyz/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "compare_carrier_dim",
      "arguments": {
        "outer_l_mm": 1270,
        "outer_w_mm": 254,
        "outer_h_mm": 254,
        "gross_weight_g": 6350,
        "region": "us",
        "zone": 5,
        "is_rigid": true,
        "residential": true
      }
    }
  }'

# 2. Run a live EU PPWR Art. 24(3) <=50% empty-space fleet compliance audit (sample EU orders)
curl -sS -X POST https://packopt.xyz/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"audit_ppwr_compliance","arguments":{}}}'
```

**curl (JSON-RPC 2.0 `calculate_pallet_tihi`):**

```bash
curl -sS -X POST https://packopt.xyz/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
      "name": "calculate_pallet_tihi",
      "arguments": {
        "standard": "euro_epal",
        "carton_l_mm": 400,
        "carton_w_mm": 300,
        "carton_h_mm": 250,
        "carton_gross_weight_g": 8000
      }
    }
  }'
```

**Python (`urllib.request`, zero dependencies):**

```python
import json
import urllib.request

payload = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "tools/call",
    "params": {
        "name": "compare_carrier_dim",
        "arguments": {
            "outer_l_mm": 305,
            "outer_w_mm": 254,
            "outer_h_mm": 178,
            "gross_weight_g": 1400,
            "region": "us",
            "zone": 5,
            "is_rigid": True,
            "residential": True,
        },
    },
}

req = urllib.request.Request(
    "https://packopt.xyz/mcp",
    data=json.dumps(payload).encode(),
    headers={
        "Content-Type": "application/json",
        "Accept": "application/json, text/event-stream",
    },
)
with urllib.request.urlopen(req) as resp:
    print(json.loads(resp.read().decode()))
```

---

## Tools (8)

| Tool | Required Arguments | Purpose |
| --- | --- | --- |
| `pack_order` | `order` | Exact 3D bin-packing witness (`x,y,z,dx,dy,dz`), multi-box split arbitrage, 11 physics/accounting invariants, and net landed cost (freight + carton + dunnage + labor) across US, EU, UK, CA, and AU. |
| `audit_order_batch` | `csv` | Audit a merchant order CSV (up to 100 orders free, 2,500 Pro, 50,000 Fleet) to quantify net shipping savings, DIM-139 traps eliminated, EU PPWR compliance, and optimal K-box stock fleet. |
| `compare_carrier_dim` | `outer_l_mm`, `outer_w_mm`, `outer_h_mm`, `gross_weight_g` | Compare US (USPS Cubic/Ground/Soft-Pack, UPS Ground DIM-139 + AHS, FedEx Home), EU/UK (DHL/DPD/GLS/Royal Mail), Canada Post, or Australia Post eParcel rates and surcharge cliffs. |
| `optimize_box_fleet` | *(none; optional `csv`)* | Compute optimal K=2..7 stock box-fleet Pareto curve and standard US/EU/CA/AU corrugated carton catalog over a supplied order CSV or benchmark sample. |
| `lookup_sku_dimensions` | `query` | Look up exact workspace SKU Vault entry first, falling back to curated median retail packaging dimensions (mm, g, upright lock, fragile padding). |
| `calculate_pallet_tihi` | `carton_l_mm`, `carton_w_mm`, `carton_h_mm`, `carton_gross_weight_g` | Calculate exact zero-overhang 2D pallet Ti-Hi layer layout (Pure Grid, 2-Block Guillotine, 5-Block Pinwheel), height/weight ceilings, vertical CoG, and pallets required for US GMA, Euro EPAL, UK ISO, or custom pallets. |
| `audit_ppwr_compliance` | *(optional `order` or `csv`)* | Audit Regulation (EU) 2025/40 PPWR Art. 24(3) ≤50% empty-space ratio compliance on a single order or merchant CSV, quantifying raw-product void % and compliant K-box stock plans. |
| `pack_mixed_pallet` | `cartons` | Exact 3D mixed-SKU palletization & ocean container / highway trailer load plans (US GMA, Euro EPAL, UK ISO, 20ft/40ft/40ft HC containers, 53ft trailer, or custom) with gravity support, cumulative crush limits, CoG centering, front/rear & left/right axle weight distribution %, and 6-invariant physics verification. |

---

## Compatibility Matrix

| Domain / Platform | Coverage |
| --- | --- |
| **USPS Cubic & Soft-Pack** | DMM 223.1.4.3 quarter-inch downward truncation, Priority Mail Cubic (0.1–0.5 cu ft), Ground Advantage Cubic (0.1–1.0 cu ft), Soft-Pack (`L + W <= 36 in`), 18 in / 20 lb limits |
| **UPS & FedEx 2027 Tariffs** | 139 DIM divisor (with custom negotiated divisor override `100–250`), Additional Handling Surcharge (AHS: longest > 48 in, 2nd > 30 in, `L+2W+2H > 105 in`, or > 50 lb), Large Package Surcharge (LPS), residential vs commercial |
| **US Geographic Zones** | Exact US ZIP3 origin-to-destination geographic zone matrix |
| **EU & UK Carriers** | DHL, DPD, GLS, and Royal Mail tariff & size-tier rules (`EUR`, `GBP`, `CHF`) |
| **Canada & Australia** | Canada Post (`CAD`) and Australia Post eParcel (`AUD`) postal zone & dimensional rating |
| **EU PPWR Art. 24(1)/(3)** | Regulation (EU) 2025/40 ≤50% maximum empty-space ratio with void fill (bubble wrap, air pillows, paper, foam) counted as empty space per Art. 24(3) |
| **Zero-Overhang Pallet Ti-Hi** | US GMA (`48×40 in`), Euro EPAL (`1200×800 mm`), UK ISO (`1200×1000 mm`), and custom decks; Pure Grid, 2-Block Guillotine, and 5-Block Pinwheel patterns |
| **Shopify CarrierService** | `POST https://packopt.xyz/api/v1/shopify/carrier-rates` (HMAC-SHA256 verified live checkout rates, HTTP 503 backup fallback) |
| **ShipStation & EasyPost Splits** | `POST https://packopt.xyz/api/v1/integrations/shipstation/pack` (multi-box split packing + BYOK live rate passthrough) |
| **WooCommerce / Magento** | `POST https://packopt.xyz/api/v1/integrations/woocommerce/rates` (cart packing & exact integer-bps FX) |

> **Scope note:** PACKOPT is engineered for parcel cartonization (≤70 kg), multi-box split arbitrage, stock box-fleet optimization, EU PPWR compliance, 2D pallet Ti-Hi layouts, and mixed 3D pallet / 20ft–40ft ocean container / 53ft trailer load planning with axle weight distribution. It does not perform multi-stop FTL route optimization.

---

## Calculators, Comparisons & Reference Docs

**Free Interactive Calculators**
- [2027 UPS 50-lb AHS-Dim & +5.9% GRI Checker (Effective Dec 21, 2026)](https://packopt.xyz/carton-audit)
- [2027 DIM Weight Calculator (UPS, FedEx, USPS Cubic)](https://packopt.xyz/calculators/dim-weight)
- [USPS Cubic & Soft-Pack Calculator (DMM 223.1.4.3)](https://packopt.xyz/calculators/usps-cubic)
- [Zero-Overhang Pallet Ti-Hi Calculator (GMA, EPAL, UK ISO)](https://packopt.xyz/calculators/pallet-tihi)
- [EU PPWR Art. 24 50% Empty-Space Calculator](https://packopt.xyz/calculators/eu-ppwr)
- [Glama MCP Connector Listing](https://glama.ai/mcp/connectors/xyz.packopt/packopt)

**Pricing, OEM Source Licensing & Full Acquisition**
- **Self-Serve SaaS & API:** `$0/mo` Free Dev Key (100 live solves/mo) · **`$49` one-time** Box-Fleet CSV Audit Blueprint (14-day refund guarantee) · **`$79/mo`** Pro API (10,000 live solves/mo) · **`$199/mo`** 3PL Fleet Suite — [View Pricing](https://packopt.xyz/pricing).
- **For WMS, 3PL Software & EU PPWR Compliance Platforms:** Embed the pure-Rust `packopt-core` 3D cartonization + EU PPWR Art. 24 engine via **OEM Source License (`$1,500` one-time)** or inquire about **Full Asset Acquisition (`$2,500` buyout)** — see the live technical data room at [packopt.xyz/acquire](https://packopt.xyz/acquire) or email `support@packopt.xyz`.

**Honest Comparisons**
- [PACKOPT vs Paccurate](https://packopt.xyz/compare/paccurate)
- [PACKOPT vs Boxify](https://packopt.xyz/compare/boxify)
- [PACKOPT vs 3DBinPacking](https://packopt.xyz/compare/3dbinpacking)

**Machine-Readable Specifications**
- [LLM Concise Index (`/llms.txt`)](https://packopt.xyz/llms.txt)
- [Full Engineering Fact Sheet & Benchmarks (`/llms-full.txt`)](https://packopt.xyz/llms-full.txt)
- [OpenAPI 3.1 Specification (`/openapi.json`)](https://packopt.xyz/openapi.json)
- [MCP Discovery Manifest (`/.well-known/mcp.json`)](https://packopt.xyz/.well-known/mcp.json)

---

## License

Metadata and documentation in this repository are released under the [MIT License](LICENSE).

## Interactive 3D Embeds & Video Export
- Public showcase & snippet builder: `https://packopt.xyz/embed`
- Embeddable 60 FPS viewer: `https://packopt.xyz/embed/box`
- Every `POST /api/v1/pack` response returns `embed.url` & `embed.iframe_html` (Pro `$79/mo` & Fleet `$199/mo` include HMAC-signed white-label embeds).
