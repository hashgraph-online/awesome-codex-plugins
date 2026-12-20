# DomainSense MCP

[![FlicLabs/domainsense-mcp MCP server](https://glama.ai/mcp/servers/FlicLabs/domainsense-mcp/badges/score.svg)](https://glama.ai/mcp/servers/FlicLabs/domainsense-mcp)
[![DomainSense MCP connector](https://glama.ai/mcp/connectors/org.domainsense/domainsense/badges/score.svg)](https://glama.ai/mcp/connectors/org.domainsense/domainsense)
[![Listed on MCPMails Open Directory](https://mcpmails.com/directory/badge/domainsense.svg)](https://mcpmails.com/directory/domainsense)

Connect to [DomainSense](https://domainsense.org/agents) at `https://domainsense.org/mcp` over Streamable HTTP. No API key is required.

Use `domainsense_lookup_domain` with `domain` or `domainsense_compare_domains` with a `domains` list of up to four names. Registration and DNS checks are free. DomainSense may query data providers and save reports, so use public domain names only.

## Checkout and privacy

Call `domainsense_list_plans` and show the buyer the prices and terms. On the web, buyers can start with a flat **$20 24-Hr Domain Diligence Check** (`0%` closing commission, `100%` credited toward `$149` Concierge within 14 days at `https://domainsense.org/acquisitions?plan=diligence`). For agent-issued MCP checkout links: Acquisition costs $149 once for research and outreach (the domain costs extra), Pro costs $19/month, and Agency costs $99/month until canceled.

Once the buyer approves, call `domainsense_create_checkout` with `plan` set to `acquisition`, `pro` or `agency` and `confirm_intent` set to `true`. Share the link only with the buyer. The buyer enters private details on Stripe, never in chat, and receives next steps by email.

Keep the returned `status_ref` private. For 30 days after link creation, pass it to `domainsense_check_order_status` to check whether a payment was recorded for that link. Status does not identify the payer. If confirmation is delayed, ask the buyer to check for a Stripe receipt before paying again.

RSIO, the portfolio dashboard, records that random reference, plan and payment status, plus tool name, client category, duration and outcome. The tools send RSIO no domain searches or buyer details.

Version 2.0 replaces Stripe session IDs with `status_ref`. Remove private fields from checkout requests and request approval before sending `confirm_intent`.

## Tools

| Tool | Mode | What It Does |
| :--- | :--- | :--- |
| `domainsense_lookup_domain` | Free | Read the current public RDAP/DNS/HTTPS report, observable acquisition readiness (age, expiry horizon, EPP locks, DNIB TLD context), observation count, and latest timestamp. |
| `domainsense_compare_domains` | Read-only · Free | Compare 1–4 candidate domains side by side (accepts an array or comma-separated string) across registrar, age, expiry, DNSSEC, HTTPS, MX, and nameservers. |
| `domainsense_search_tlds` | Read-only · Free | Search/filter all 1,435+ delegated IANA TLDs by keyword, category (`Generic`, `Country code`, `Internationalized`, `Infrastructure` — case-insensitive & slug aliases normalized), or RDAP availability. |
| `domainsense_get_tld_info` | Read-only · Free | Authoritative IANA root-zone record, ASCII length, and HTTPS RDAP bootstrap URLs for any extension (`.ai`, `.org`, `.app`, `.xxx`, `.box`, etc.) with actionable recovery hints if a full domain is passed. |
| `domainsense_market_pulse` | Read-only · Free | Source-linked Verisign DNIB quarterly global domain registrations (`401.6M`+ total), category shares, renewal rates, and top-10 TLD rankings. |
| `domainsense_list_plans` | Read-only · Free | Structured USD pricing, deliverables, and escrow terms for the `$20` web 24-Hr Diligence Check (`0%` fee) plus MCP-checkoutable Pro (`$19/mo`), Concierge Acquisition (`$149` one-time), and Agency Desk (`$99/mo`). |
| `domainsense_create_checkout` | Buyer approval required | Request a Stripe link and a private status reference (`acquisition`, `pro`, or `agency`). |
| `domainsense_check_order_status` | Free | Check for payment on one link for 30 days. |

## REST

Use the same two fields for `POST https://domainsense.org/api/v1/agent/checkout`. Use `GET https://domainsense.org/api/v1/agent/orders/{status_ref}` for payment status. [OpenAPI](https://domainsense.org/openapi.json) · [Privacy](https://domainsense.org/privacy) · [Support](https://domainsense.org/contact)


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
