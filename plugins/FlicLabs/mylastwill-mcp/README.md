# MyLastWill — Free Nonprofit U.S. Wills, Codicils & Estate Rules MCP

[![FlicLabs/mylastwill-mcp MCP server](https://glama.ai/mcp/servers/FlicLabs/mylastwill-mcp/badges/score.svg)](https://glama.ai/mcp/servers/FlicLabs/mylastwill-mcp) [![skills.sh](https://img.shields.io/badge/skills.sh-mylastwill--mcp-111827)](https://skills.sh/fliclabs/mylastwill-mcp) [![MCP Registry](https://img.shields.io/badge/MCP%20Registry-io.github.FlicLabs%2Fmylastwill-2563eb)](https://registry.modelcontextprotocol.io/v0/servers?search=mylastwill) [![Validate Manifests & Skills](https://github.com/FlicLabs/mylastwill-mcp/actions/workflows/validate.yml/badge.svg)](https://github.com/FlicLabs/mylastwill-mcp/actions/workflows/validate.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

Zero-auth Streamable HTTP MCP server for MyLastWill.org (mylastwill v1.1.0, 15 live tools, operated by 501(c)(3) nonprofit Systemic Altruism Foundation): draft U.S. wills, codicils, and charitable bequest wording; look up IRS 501(c)(3) EINs; check 50-state will signing, intestacy, and probate thresholds; audit shadow-estate beneficiary conflicts; and model estate taxes and IRA charitable tax efficiency.

- **Remote MCP Endpoint:** `https://mylastwill.org/mcp`
- **Live Server Info:** `mylastwill` `v1.1.0` (15 verified live tools)
- **Official MCP Registry:** `io.github.FlicLabs/mylastwill`
- **Website & Documentation:** [https://mylastwill.org/agents/](https://mylastwill.org/agents/)
- **Privacy & Security:** [https://mylastwill.org/privacy](https://mylastwill.org/privacy) · [SECURITY.md](./SECURITY.md)

---

## Access and privacy

MyLastWill offers free U.S. will drafting and estate planning information. It cannot draft wills for residents of Louisiana or North Carolina. No MyLastWill account required. Your AI provider may charge.

https://mylastwill.org/mcp has 15 tools including will drafting. For 12 information tools without drafting, use https://mylastwill.org/mcp/guide. Send one tool call per request. The request body limit is 64 KiB.

Share only details you’re authorized to disclose. MyLastWill counts requests, errors and signs of automated scanning without saving your answers. For charity searches it can’t answer locally, MyLastWill sends the charity name or EIN and any state filter to ProPublica. Anyone with a builder link can see the state or giving choices in it. Calculator links omit balances and tax rates.

Review your draft and follow the signing instructions. MyLastWill does not provide legal advice.

## Install as a Plugin or Agent Skill

### Claude Code Plugin Marketplace (MCP Server + Skill)
```text
/plugin install mylastwill --marketplace FlicLabs/mylastwill-mcp
```
Or add the marketplace first:
```text
/plugin marketplace add FlicLabs/mylastwill-mcp
/plugin install mylastwill@mylastwill
```

### Universal Agent Skills CLI (`npx skills`)
Works across Claude Code, Codex, Cursor, Windsurf, OpenClaw, OpenCode, Antigravity, and other Agent Skills clients:
```bash
npx skills add FlicLabs/mylastwill-mcp
```

### Validated Multi-Client Manifests Included
- **Official MCP Registry & Glama:** `server.json` (`io.github.FlicLabs/mylastwill`) + `glama.json`
- **Claude Code:** `.claude-plugin/marketplace.json` + `.claude-plugin/plugin.json` + `.mcp.json`
- **OpenAI Codex:** `.codex-plugin/plugin.json` + `.mcp.json`
- **Cursor:** `.cursor-plugin/marketplace.json` + `.cursor-plugin/plugin.json` + `mcp.json`
- **Open Agent Plugins 1.0.0:** `plugin.json` + `mcp.json` + `skills/mylastwill/SKILL.md`

---

## Connect the Remote MCP Server (All Clients)

> **Zero-Auth:** No API key or account signup is required to connect and call tools.

### Claude Code
```bash
claude mcp add --transport http mylastwill https://mylastwill.org/mcp
```

### Claude Desktop
1. Open **Settings → Connectors → Add custom connector** and enter `https://mylastwill.org/mcp`.
2. Or add via `mcp-remote` in `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "mylastwill": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://mylastwill.org/mcp"]
    }
  }
}
```

### OpenAI Codex
```bash
codex mcp add mylastwill --url https://mylastwill.org/mcp
```
Or add to `~/.codex/config.toml`:
```toml
[mcp_servers.mylastwill]
url = "https://mylastwill.org/mcp"
```

### Cursor
[![Install in Cursor](https://img.shields.io/badge/Cursor-Install%20MyLastWill%20MCP-111827)](https://cursor.com/en/install-mcp?name=mylastwill&config=eyJ1cmwiOiAiaHR0cHM6Ly9teWxhc3R3aWxsLm9yZy9tY3AifQ%3D%3D)

Or add to `.cursor/mcp.json` (project) or `~/.cursor/mcp.json` (global):
```json
{
  "mcpServers": {
    "mylastwill": {
      "url": "https://mylastwill.org/mcp"
    }
  }
}
```

### Windsurf
Add to `~/.codeium/windsurf/mcp_config.json`:
```json
{
  "mcpServers": {
    "mylastwill": {
      "serverUrl": "https://mylastwill.org/mcp"
    }
  }
}
```

### Cline
Add to `cline_mcp_settings.json`:
```json
{
  "mcpServers": {
    "mylastwill": {
      "type": "streamableHttp",
      "url": "https://mylastwill.org/mcp",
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
    "mylastwill": {
      "type": "streamable-http",
      "url": "https://mylastwill.org/mcp"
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
    "mylastwill": {
      "type": "remote",
      "url": "https://mylastwill.org/mcp",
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
      "mylastwill": {
        "url": "https://mylastwill.org/mcp",
        "transport": "streamable-http"
      }
    }
  }
}
```

### VS Code (GitHub Copilot)
[![Install in VS Code](https://img.shields.io/badge/VS%20Code-Install%20MyLastWill%20MCP-007ACC)](https://vscode.dev/redirect/mcp/install?name=mylastwill&config=%7B%22name%22%3A%20%22mylastwill%22%2C%20%22type%22%3A%20%22http%22%2C%20%22url%22%3A%20%22https%3A//mylastwill.org/mcp%22%7D)

Or add to `.vscode/mcp.json`:
```json
{
  "servers": {
    "mylastwill": {
      "type": "http",
      "url": "https://mylastwill.org/mcp"
    }
  }
}
```

### Zed
Add to Zed `settings.json`:
```json
{
  "context_servers": {
    "mylastwill": {
      "url": "https://mylastwill.org/mcp"
    }
  }
}
```

### Antigravity
Add to `~/.gemini/config/mcp_config.json`:
```json
{
  "mcpServers": {
    "mylastwill": {
      "url": "https://mylastwill.org/mcp"
    }
  }
}
```


---

## Verified Live MCP Tools (15 Tools)

Documented directly from live `POST https://mylastwill.org/mcp` JSON-RPC `tools/list` (`mylastwill` v1.1.0):

| Tool | Parameters (`*` required) | Description |
| --- | --- | --- |
| `create_will` | `person`*, `family`, `executor`, `backup_executor`, `guardian`, `backup_guardian`, +9 more | Draft a complete U.S. last will and testament, optionally with charitable gifts to causes the person chooses. For people who want to make, write or update a will. Every name and fact in… |
| `add_charity_to_existing_will` | `person`*, `existing_will_date`, `charitable_share_percent`, `charitable_gift_amount`, `estate_estimate`, `causes`*, +3 more | Draft a codicil (a short signed amendment) that adds a charitable gift to a will the person already has, plus gift wording to give their attorney. Use when someone already has a will and… |
| `charity_beneficiary_designations` | `person`*, `accounts`, `charitable_share_percent`*, `estate_estimate`, `causes`*, `giving_method`, +1 more | Prepare instructions for naming charities as beneficiaries of retirement accounts, life insurance, bank (payable-on-death) or brokerage (transfer-on-death) accounts, with the percentages… |
| `get_bequest_language` | `percent`, `amount`, `state`, `causes`*, `giving_method`, `fund` | Return sample bequest wording for a will or trust that gives a percentage or dollar amount to causes or named charities, for the person or their attorney to adapt. Use for quick questions… |
| `get_state_will_requirements` | `state`* | Look up how to sign a valid will in a U.S. state: witnesses, notarization and self-proving affidavits, handwritten (holographic) wills, electronic wills and remote online notarization… |
| `lookup_charity` | `query`, `ein`, `state` | Find a U.S. charity's exact legal name, EIN (federal tax ID), city and state, and 501(c)(3) status from IRS filings (via ProPublica Nonprofit Explorer), with ready-to-use bequest and… |
| `estimate_estate_tax` | `estate_value`*, `married`, `state`, `charitable_gift`, `lifetime_taxable_gifts` | Estimate U.S. federal estate tax for deaths in 2027 and whether the person's state estate or inheritance tax may apply, including how much a charitable gift in the will saves. Federal tax… |
| `list_causes` | *(none)* | List the cause areas MyLastWill supports for charitable gifts (e.g. cancer research, rare diseases, education, animal welfare, global health), with what each gift would be used for. |
| `search` | `query`* | Search MyLastWill.org's plain-English guides, state will requirements, FAQ and glossary about wills, estates, charitable bequests, estate tax and online signing. Returns result ids for… |
| `fetch` | `id`* | Fetch the full text of a guide, state page, FAQ answer or glossary entry by the id returned from search. |
| `get_state_intestacy_rules` | `state`* | Return verified statutory intestacy distribution rules for a U.S. state (who inherits when someone dies without a will, including community property status… |
| `audit_shadow_estate` | `state`, `items`* | Deterministic conflict audit for accounts and family situations that bypass or override a written will: joint bank accounts (JTWROS convenience signers), POD/TOD probate liquidity… |
| `check_inherited_ira_rules` | `beneficiary_type`*, `account_type`, `owner_reached_rbd` | Deterministic lookup of federal IRS Publication 590-B rules for an inherited IRA or 401(k): non-spouse rollover prohibition (avoiding immediate 100% taxation), SECURE Act 10-year… |
| `get_state_probate_rules` | `state`* | Return verified statutory small-estate affidavit / summary probate thresholds, real-property eligibility, waiting periods, and Transfer-on-Death Deed (TODD / Beneficiary Deed) or Enhanced… |
| `compare_ira_charitable_tax_alpha` | `traditional_ira_balance`*, `other_assets_balance`, `charitable_percent_of_estate`, `heir_federal_tax_bracket`, `heir_state_tax_rate` | Compare leaving a charitable gift from cash or property in a will versus naming a 501(c)(3) charity on a pre-tax Traditional IRA or 401(k). Computes federal and state Income in Respect of… |

---

## Machine Discovery Endpoints

| Standard | Live URL |
| --- | --- |
| Streamable HTTP MCP Endpoint | [`https://mylastwill.org/mcp`](https://mylastwill.org/mcp) |
| MCP Discovery Manifest | [`https://mylastwill.org/.well-known/mcp.json`](https://mylastwill.org/.well-known/mcp.json) |
| MCP Server Card | [`https://mylastwill.org/.well-known/mcp/server-card.json`](https://mylastwill.org/.well-known/mcp/server-card.json) |
| OpenAPI Spec | [`https://mylastwill.org/openapi.json`](https://mylastwill.org/openapi.json) |
| LLM Documentation | [`https://mylastwill.org/llms.txt`](https://mylastwill.org/llms.txt) |

---

## Security, Privacy & License

- **Security:** See [SECURITY.md](./SECURITY.md) for responsible disclosure and architecture details.
- **Privacy:** [https://mylastwill.org/privacy](https://mylastwill.org/privacy)
- **Changelog:** See [CHANGELOG.md](./CHANGELOG.md)
- **License:** [MIT](./LICENSE)
