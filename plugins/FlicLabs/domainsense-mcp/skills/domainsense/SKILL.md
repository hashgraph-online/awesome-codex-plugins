---
name: domainsense
description: >-
  Compare domain registration and DNS records, check TLDs and review acquisition plans.
license: MIT
compatibility: Works with any MCP Streamable HTTP client (Claude Code, Claude Desktop, Codex, Cursor, Windsurf, Cline, VS Code Copilot, OpenClaw, Antigravity) or standard HTTPS curl/fetch.
metadata:
  author: FlicLabs
  version: "2.0.0"
  homepage: https://domainsense.org
  repository: https://github.com/FlicLabs/domainsense-mcp
---

# DomainSense MCP

Use `domainsense_lookup_domain` with `domain` (returns live RDAP/DNS/HTTPS + observable acquisition readiness) or `domainsense_compare_domains` with a `domains` list (array or comma-separated string of up to four names). Use `domainsense_search_tlds` (supports case-insensitive/slug categories like `country-code`) or `domainsense_get_tld_info` (pass only the TLD label like `ai`, not a full domain). Registration and DNS checks are free. DomainSense may query data providers and save reports, so use public domain names only.

Call `domainsense_list_plans` and show the buyer the prices and terms. Web buyers can start with a flat $20 24-Hr Domain Diligence Check (`0%` closing fee, `100%` credited toward $149 Concierge within 14 days at `https://domainsense.org/acquisitions?plan=diligence`). For agent-issued MCP checkout links: Acquisition costs $149 once for research and outreach (the domain costs extra), Pro costs $19/month, and Agency costs $99/month until canceled.

Once the buyer approves, call `domainsense_create_checkout` with `plan` set to `acquisition`, `pro` or `agency` and `confirm_intent` set to `true`. Share the link only with the buyer. The buyer enters private details on Stripe, never in chat, and receives next steps by email.

Keep the returned `status_ref` private. For 30 days after link creation, pass it to `domainsense_check_order_status` to check whether a payment was recorded for that link. Status does not identify the payer. If confirmation is delayed, ask the buyer to check for a Stripe receipt before paying again.

RSIO, the portfolio dashboard, records that random reference, plan and payment status, plus tool name, client category, duration and outcome. The tools send RSIO no domain searches or buyer details.

## Zero-Auth Connection

- **Streamable HTTP MCP endpoint:** `https://domainsense.org/mcp` (no API key required)
- **REST OpenAPI spec:** `https://domainsense.org/openapi.json`
- **Agent discovery guide:** `https://domainsense.org/llms.txt`
- **Markdown content negotiation:** Send `Accept: text/markdown` to any page on `https://domainsense.org` for token-light Markdown output.
