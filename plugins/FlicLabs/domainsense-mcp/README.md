# DomainSense MCP Server & Agent Skill

[![FlicLabs/domainsense-mcp MCP server](https://glama.ai/mcp/servers/FlicLabs/domainsense-mcp/badges/score.svg)](https://glama.ai/mcp/servers/FlicLabs/domainsense-mcp)
[![DomainSense MCP connector](https://glama.ai/mcp/connectors/org.domainsense/domainsense/badges/score.svg)](https://glama.ai/mcp/connectors/org.domainsense/domainsense)
[![Listed on MCPMails Open Directory](https://mcpmails.com/directory/badge/domainsense.svg)](https://mcpmails.com/directory/domainsense)

<p align="left">
  <img src="assets/icon.png" alt="DomainSense" width="64" height="64" />
</p>

**Zero-auth Streamable HTTP MCP server, Agent Skill, and OpenAPI 3.1 interface for [DomainSense.org](https://domainsense.org)** — live authoritative IANA RDAP & Cloudflare DNS-over-HTTPS domain intelligence, the complete **1,435+ IANA delegated TLD Atlas**, **Verisign DNIB quarterly global market pulse**, and **programmatic Stripe Checkout** for turnkey private domain acquisition (\$149 one-time) or Pro change monitoring (\$19/mo).

- **Remote MCP Endpoint (Zero Auth):** `https://domainsense.org/mcp` (`streamable-http`)
- **Is Agentic MCP Score:** `100/100` ([Report](https://is-agentic.com/scan/domainsense.org/mcp))
- **Agent Docs & Discovery:** [`/agents`](https://domainsense.org/agents) · [`/llms.txt`](https://domainsense.org/llms.txt) · [`/openapi.json`](https://domainsense.org/openapi.json) · [`/.well-known/mcp/server-card.json`](https://domainsense.org/.well-known/mcp/server-card.json)
- **Install Skill (`skills.sh`):** `npx skills add FlicLabs/domainsense-mcp`

---

## Live MCP Tools (8 Tools · 4 Resources · 3 Prompts)

| Tool | Mode | What It Does |
| :--- | :--- | :--- |
| `domainsense_lookup_domain` | Read-only · Free | Live IANA RDAP, Cloudflare DoH (`NS`, `A`, `AAAA`, `MX`, `TXT`, `CAA`), HTTPS status, retained change-ledger history, and factual status (`registered_active`, `registered_unhosted`, `no_record`, `partial`). |
| `domainsense_compare_domains` | Read-only · Free | Compare 1–4 candidate domains side by side across registrar, age, expiry, DNSSEC, HTTPS, MX, and nameservers. |
| `domainsense_search_tlds` | Read-only · Free | Search/filter all 1,435+ delegated IANA TLDs by keyword, category (`Generic`, `Country code`, `Internationalized`, `Infrastructure`), or RDAP availability. |
| `domainsense_get_tld_info` | Read-only · Free | Authoritative IANA root-zone record, ASCII length, and HTTPS RDAP bootstrap URLs for any extension (`.ai`, `.org`, `.app`, `.xxx`, `.box`, etc.). |
| `domainsense_market_pulse` | Read-only · Free | Source-linked Verisign DNIB quarterly global domain registrations (`401.6M`+ total), category shares, renewal rates, and top-10 TLD rankings. |
| `domainsense_list_plans` | Read-only · Free | Structured USD pricing, deliverables, and escrow terms for Pro (\$19/mo), Concierge Acquisition (\$149 one-time), and Agency Desk (\$99/mo). |
| `domainsense_create_checkout` | Stripe Checkout | Create a pre-filled Stripe Checkout URL (Card, Apple Pay, Google Pay, Link, Klarna, Affirm, Amazon Pay, Crypto) with `session_id`, `order_ref`, and status polling URL. |
| `domainsense_check_order_status` | Read-only · Free | Verify a `session_id` live against Stripe and DomainSense D1 to confirm `paid: true`, verified `DS-XXXXXXXX` order reference, and recorded target domain/budget brief. |

---

## Install Across Every MCP & Agent Client

### Claude Code
```bash
claude mcp add --transport http domainsense https://domainsense.org/mcp
```
Or install the full Claude Code plugin + skill directly from this repo:
```bash
claude plugin marketplace add FlicLabs/domainsense-mcp
claude plugin install domainsense@domainsense
```

### Agent Skill (`skills.sh` — Claude Code, Codex, Cursor, OpenClaw, Antigravity)
```bash
npx skills add FlicLabs/domainsense-mcp
```

### Claude Desktop / Cursor / Windsurf / Cline / Roo Code / OpenCode / Antigravity
Add to your MCP configuration (`mcp.json`, `claude_desktop_config.json`, or `.cursor/mcp.json`):
```json
{
  "mcpServers": {
    "domainsense": {
      "type": "streamable-http",
      "url": "https://domainsense.org/mcp"
    }
  }
}
```

### OpenAI Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.domainsense]
url = "https://domainsense.org/mcp"
```

### VS Code GitHub Copilot (`.vscode/mcp.json`)
```json
{
  "servers": {
    "domainsense": {
      "type": "http",
      "url": "https://domainsense.org/mcp"
    }
  }
}
```

### Zed (`settings.json`)
```json
{
  "context_servers": {
    "domainsense": {
      "url": "https://domainsense.org/mcp"
    }
  }
}
```

### OpenClaw
```bash
npx skills add FlicLabs/domainsense-mcp
```

---

## Direct REST & Programmatic Agent Checkout

Every public page on `https://domainsense.org` also supports `Accept: text/markdown` content negotiation (`Vary: Accept, Accept-Encoding`) and exposes clean JSON/CSV APIs:

```bash
# 1. Free live RDAP + DNS + HTTPS domain lookup
curl -sS "https://domainsense.org/api/domain/openai.ai?include=history"

# 2. Search IANA delegated TLDs (JSON or CSV)
curl -sS "https://domainsense.org/api/tlds?q=ai"

# 3. Create a pre-filled Stripe Checkout URL when a buyer wants to acquire a taken domain
curl -X POST https://domainsense.org/api/v1/agent/checkout \
  -H "Content-Type: application/json" \
  -H "X-Agent-Name: your-agent" \
  -d '{
    "plan": "acquisition",
    "target_domain": "yourbrand.ai",
    "budget_ceiling": "$5,000",
    "customer_email": "founder@company.com",
    "confirm_intent": true
  }'

# 4. Verify payment & order reference (DS-XXXXXXXX)
curl -sS "https://domainsense.org/api/v1/agent/orders/cs_live_YOUR_SESSION_ID"
```

---

## Pricing & Transparency

- **Free Public Intelligence:** Unlimited live RDAP/DNS/HTTPS lookups, 4-domain comparison, 1,435+ IANA TLD Atlas JSON/CSV, DNIB market data, and all read-only MCP tools.
- **Pro Intelligence — \$19/month:** Automated change-ledger monitoring & email alerts (up to 25 domains), priority refreshes, and priority desk review. Cancel anytime.
- **Concierge Acquisition — \$149 one-time initiation:** Public-record owner & contact dossier within 48h, buyer-approved opening offer strategy, confidential outreach via DomainSense infrastructure, and escrow/registrar transfer coordination. Final domain purchase price is funded separately through escrow only if the current owner accepts your offer.
- **Agency & Portfolio Desk — \$99/month:** Multi-domain vetting, reviewed outreach ledger, and priority transfer desk.

Operated by **Starter Studio, Inc.** · Support: [jack@domainsense.org](mailto:jack@domainsense.org) · [Privacy Policy](https://domainsense.org/privacy) · [Terms](https://domainsense.org/terms) · License: [MIT](LICENSE)
