# MCPMails — Physical USPS Mail & Bare-Metal Agent Email MCP Server (+ HTTP x402)

[![FlicLabs/mcpmails-mcp MCP server](https://glama.ai/mcp/servers/FlicLabs/mcpmails-mcp/badges/score.svg)](https://glama.ai/mcp/servers/FlicLabs/mcpmails-mcp) [![MCPMails MCP connector](https://glama.ai/mcp/connectors/com.mcpmails/mcpmails/badges/score.svg)](https://glama.ai/mcp/connectors/com.mcpmails/mcpmails) [![skills.sh](https://img.shields.io/badge/skills.sh-mcpmails--mcp-111827)](https://skills.sh/fliclabs/mcpmails-mcp) [![MCP Registry](https://img.shields.io/badge/MCP%20Registry-com.mcpmails%2Fmcpmails-2563eb)](https://registry.modelcontextprotocol.io/v0.1/servers?search=mcpmails) [![Validate Manifests & Skills](https://github.com/FlicLabs/mcpmails-mcp/actions/workflows/validate.yml/badge.svg)](https://github.com/FlicLabs/mcpmails-mcp/actions/workflows/validate.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

Give **Claude Code, Claude Desktop, Codex, Cursor, Windsurf, Cline, Roo Code, OpenCode, OpenClaw, VS Code Copilot, Zed, or Antigravity** the ability to design, proof, pay for, and ship **real physical USPS mail** (photo postcards, First-Class letters, real-ink Handwritten Letters in windowless Forever-stamp envelopes, Certified Mail with Electronic Return Receipt, MICR checks, bulk CSV batches, and neighborhood EDDM street drops) — plus manage bare-metal custom-domain email fleets and omnichannel E-Mail + P-Mail sequences — over **Streamable HTTP MCP**.

- **Full Remote MCP Endpoint:** `https://mcpmails.com/mcp`
- **Zero-Auth Physical USPS MCP (19 focused tools, zero API key):** `https://mcpmails.com/mcp/physical` ([`FlicLabs/usps-mail-mcp`](https://github.com/FlicLabs/usps-mail-mcp))
- **HTTP x402 Payment Endpoint (Base Mainnet USDC):** `https://mcpmails.com/api/physical/x402/pay`
- **Official MCP Registry:** `com.mcpmails/mcpmails` · `com.mcpmails/usps-certified-handwritten-postcards`
- **Zero-Login Web Studio:** [mcpmails.com/physical](https://mcpmails.com/physical) · [Handwritten Letters ($5.99)](https://mcpmails.com/send/handwritten-letter) · [Prepaid Packs & Mail Pro ($29/mo)](https://mcpmails.com/pricing#mail-memberships)
- **Redeem a $5 Agent Mail Voucher:** [mcpmails.com/claim](https://mcpmails.com/claim)
- **Documentation & 1-Click Sandbox:** [mcpmails.com/docs](https://mcpmails.com/docs) · [Privacy Policy](https://mcpmails.com/privacy)

---

## Install as a Plugin or Agent Skill Pack

### Claude Code Plugin Marketplace (MCP Server + All 3 Skills)
```text
/plugin install mcpmails --marketplace FlicLabs/mcpmails-mcp
```
Or add the marketplace first:
```text
/plugin marketplace add FlicLabs/mcpmails-mcp
/plugin install mcpmails@mcpmails
```

### Universal Agent Skills CLI (`npx skills`)
Works across Claude Code, Codex, Cursor, Windsurf, OpenClaw, OpenCode, Antigravity, and other Agent Skills clients:
```bash
# Install all 3 MCPMails skills
npx skills add FlicLabs/mcpmails-mcp

# Or install individual skills
npx skills add FlicLabs/mcpmails-mcp --skill mcpmails-physical
npx skills add FlicLabs/mcpmails-mcp --skill mcpmails-hyper-abm
npx skills add FlicLabs/mcpmails-mcp --skill mcpmails-bespoke-negotiator
```

### Open Plugins & Multi-Client Plugin Manifests
This repository ships validated manifests for:
- **Claude Code:** `.claude-plugin/marketplace.json` + `.claude-plugin/plugin.json` + `.mcp.json`
- **OpenAI Codex:** `.codex-plugin/plugin.json` + `.mcp.json`
- **Cursor:** `.cursor-plugin/marketplace.json` + `.cursor-plugin/plugin.json` + `mcp.json`
- **Open Agent Plugins 1.0.0:** `plugin.json` + `mcp.json` + `skills/*/SKILL.md`
- **Official MCP Registry & Glama:** `server.json` + `glama.json`

---

## Connect the Remote MCP Server (All Clients)

> **Zero-Auth vs. Full Workspace Access:** Read-only postage quotes, USPS carrier route lookups, and `$5` Agent Mail Voucher dispatch work with **no API key**. For full workspace operations (Certified Mail, bulk CSV, EDDM campaigns, QR attribution pages, and bare-metal custom-domain email), add the header `"Authorization": "Bearer YOUR_MCPMAILS_AGENT_KEY"` (create a scoped key at [mcpmails.com/workspace](https://mcpmails.com/workspace) or generate an instant 24-hour sandbox key at [mcpmails.com/docs#mcp-sandbox](https://mcpmails.com/docs#mcp-sandbox)).

### Claude Code
```bash
# Zero-auth (quotes, USPS routes & $5 voucher dispatch)
claude mcp add --transport http mcpmails https://mcpmails.com/mcp

# Full workspace access
claude mcp add --transport http mcpmails https://mcpmails.com/mcp \
  --header "Authorization: Bearer YOUR_MCPMAILS_AGENT_KEY"
```

### Claude Desktop
1. Open **Settings → Connectors → Add custom connector** and enter `https://mcpmails.com/mcp`.
2. Or add via `mcp-remote` in `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "mcpmails": {
      "command": "npx",
      "args": [
        "-y",
        "mcp-remote",
        "https://mcpmails.com/mcp"
      ]
    }
  }
}
```

### OpenAI Codex
```bash
codex mcp add mcpmails --url https://mcpmails.com/mcp
```
Or add to `~/.codex/config.toml`:
```toml
[mcp_servers.mcpmails]
url = "https://mcpmails.com/mcp"
# Optional for full workspace operations:
# bearer_token_env_var = "MCPMAILS_AGENT_KEY"
```

### Cursor
[![Install in Cursor](https://img.shields.io/badge/Cursor-Install%20MCPMails%20MCP-111827)](https://cursor.com/en/install-mcp?name=mcpmails&config=eyJ1cmwiOiJodHRwczovL21jcG1haWxzLmNvbS9tY3AifQ%3D%3D)

Or add to `.cursor/mcp.json` (project) or `~/.cursor/mcp.json` (global):
```json
{
  "mcpServers": {
    "mcpmails": {
      "url": "https://mcpmails.com/mcp"
    }
  }
}
```

### Windsurf
Add to `~/.codeium/windsurf/mcp_config.json`:
```json
{
  "mcpServers": {
    "mcpmails": {
      "serverUrl": "https://mcpmails.com/mcp"
    }
  }
}
```

### Cline
Add to `cline_mcp_settings.json`:
```json
{
  "mcpServers": {
    "mcpmails": {
      "type": "streamableHttp",
      "url": "https://mcpmails.com/mcp",
      "disabled": false
    }
  }
}
```

### Roo Code
Add to `.roo/mcp.json` or `mcp_settings.json`:
```json
{
  "mcpServers": {
    "mcpmails": {
      "type": "streamable-http",
      "url": "https://mcpmails.com/mcp"
    }
  }
}
```

### OpenCode
Add to `opencode.json`:
```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "mcpmails": {
      "type": "remote",
      "url": "https://mcpmails.com/mcp",
      "enabled": true
    }
  }
}
```

### OpenClaw
Add to `~/.openclaw/openclaw.json`:
```json
{
  "mcp": {
    "servers": {
      "mcpmails": {
        "url": "https://mcpmails.com/mcp",
        "transport": "streamable-http"
      }
    }
  }
}
```

### VS Code (GitHub Copilot)
[![Install in VS Code](https://img.shields.io/badge/VS%20Code-Install%20MCPMails%20MCP-007ACC)](https://vscode.dev/redirect/mcp/install?name=mcpmails&config=%7B%22name%22%3A%22mcpmails%22%2C%22type%22%3A%22http%22%2C%22url%22%3A%22https%3A//mcpmails.com/mcp%22%7D)

Or add to `.vscode/mcp.json`:
```json
{
  "servers": {
    "mcpmails": {
      "type": "http",
      "url": "https://mcpmails.com/mcp"
    }
  }
}
```

### Zed
Add to Zed `settings.json`:
```json
{
  "context_servers": {
    "mcpmails": {
      "url": "https://mcpmails.com/mcp"
    }
  }
}
```

### Antigravity
Add to `~/.gemini/config/mcp_config.json`:
```json
{
  "mcpServers": {
    "mcpmails": {
      "url": "https://mcpmails.com/mcp"
    }
  }
}
```

---

## Published All-In Pricing (July 12, 2026 USPS Rates · Zero Subscription)

| Format | Standard (1 pc) | With Corner Watermark (-25%) | Settlement |
| --- | --- | --- | --- |
| 4" × 6" Full-Bleed Photo Postcard | **$1.99** | **$1.49** | HTTP x402 Base USDC · Stripe · $5 Voucher |
| 6" × 9" Full-Bleed QR Postcard | **$2.49** | **$1.87** | HTTP x402 Base USDC · Stripe · $5 Voucher |
| 8.5" × 11" First-Class Letter (#10 Window) | **$2.49** | **$1.87** | HTTP x402 Base USDC · Stripe · $5 Voucher |
| 8.5" × 11" Handwritten Letter (Windowless + Forever Stamp) | **$5.99** | **$4.49** | HTTP x402 Base USDC · Stripe · Prepaid Packs |
| USPS Certified Mail + Electronic Return Receipt | **$12.99** (`$12.49` for 2 · `$11.99` for 3+) | **$12.05** | HTTP x402 Base USDC · Stripe |
| USPS EDDM Retail Saturation Drop (200+ homes) | **$0.260/pc postage** (`$0.55–$0.79/pc` all-in) | — | HTTP x402 Base USDC · Stripe |

### Optional Prepaid Credit Packs & Auto-Refill Memberships (Save up to 37%)
- **Handwritten Packs:** 10-Pack **`$49.99`** (`$5.00/ea`) · 25-Pack **`$109.99`** (`$4.40/ea`)
- **Certified & Letter Packs:** 3-Certified **`$36.99`** · 5-Certified **`$59.99`** (`$12.00/ea`) · 7-Letter **`$13.99`** (`$2.00/ea`) · 10-Postcard **`$14.99`** (`$1.50/ea`)
- **Physical Mail Pro (`$29/mo` or `$279/yr`):** 4 Handwritten Letters + 5 First-Class Letters + 5 Photo Postcards every cycle (12-mo rollover)
- **Physical Mail Agency (`$79/mo` or `$749/yr`):** 10 Handwritten Letters + 2 Certified Mail + Return Receipt + 10 Photo Postcards every cycle

Every order includes **300 DPI edge PDF proofs**, **USPS CASS/DPV address verification**, **automated USPS email tracking updates** (`Dispatched → Mailed → In Transit → Local Area → Delivered`), and a signed **Delivery Evidence Vault** (`/proof/{id}?t=...`).

---

## Key MCP Tools (85+ Tools · 19 Zero-Auth Physical Tools on `/mcp/physical`)

- **Zero-Auth Physical, Packs & Voucher Tools:** `physical_list_products`, `physical_list_handwriting_styles`, `physical_list_credit_packs`, `physical_create_pack_checkout`, `physical_estimate_postage`, `physical_estimate_route`, `physical_check_voucher`, `physical_send_with_voucher`
- **Physical Print & Dispatch:** `physical_verify_address`, `physical_create_handwritten_letter`, `physical_preview_handwritten_letter`, `physical_create_postcard`, `physical_create_letter`, `physical_create_self_mailer`, `physical_create_check`, `physical_create_bulk_campaign`, `physical_lookup_eddm_routes`, `physical_create_eddm_plan`
- **Autonomous Settlement:** `physical_create_crypto_payment` (HTTP x402 Base Mainnet USDC), `physical_settle_crypto_payment`, `physical_create_checkout` (Stripe Link / Apple Pay)
- **QR Attribution, Bespoke Sourcing & Omnichannel:** `physical_create_qr_landing`, `physical_list_qr_scans`, `physical_quote_bespoke`, `physical_create_bespoke_project`, `physical_log_bespoke_quote`, `automation_list_playbooks` (5 playbooks incl. `handwritten_vip_closer`), `automation_create_sequence`, `automation_enroll_contact`
- **Bare-Metal Agent Email (Stalwart):** `managed_provision_domain`, `managed_provision_mailbox`, `managed_verify_dns_activate`, `mail_warmup_overview`, `fleet_health_check`

---

## Machine Discovery Endpoints

| Standard | Live URL |
| --- | --- |
| MCP Discovery Manifest | [`https://mcpmails.com/.well-known/mcp.json`](https://mcpmails.com/.well-known/mcp.json) |
| MCP Server Card | [`https://mcpmails.com/.well-known/mcp/server-card.json`](https://mcpmails.com/.well-known/mcp/server-card.json) |
| MCP Registry Manifest | [`https://mcpmails.com/server.json`](https://mcpmails.com/server.json) |
| HTTP x402 Payment Discovery | [`https://mcpmails.com/.well-known/x402.json`](https://mcpmails.com/.well-known/x402.json) · [`/.well-known/x402`](https://mcpmails.com/.well-known/x402) |
| A2A Agent Card | [`https://mcpmails.com/.well-known/agent.json`](https://mcpmails.com/.well-known/agent.json) · [`/.well-known/agent-card.json`](https://mcpmails.com/.well-known/agent-card.json) |
| OpenAPI 3.1 Spec | [`https://mcpmails.com/openapi.json`](https://mcpmails.com/openapi.json) |
| LLM Documentation | [`https://mcpmails.com/llms.txt`](https://mcpmails.com/llms.txt) |

---

## Security, Privacy & License

- **Security:** See [SECURITY.md](./SECURITY.md) for responsible disclosure and credential architecture.
- **Privacy Policy:** [https://mcpmails.com/privacy](https://mcpmails.com/privacy)
- **Changelog:** See [CHANGELOG.md](./CHANGELOG.md)
- **License:** [MIT](./LICENSE)
