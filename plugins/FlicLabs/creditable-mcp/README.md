# Creditable — First Check Investor Atlas & Startup Builder MCP

[![FlicLabs/creditable-mcp MCP server](https://glama.ai/mcp/servers/FlicLabs/creditable-mcp/badges/score.svg)](https://glama.ai/mcp/servers/FlicLabs/creditable-mcp) [![skills.sh](https://img.shields.io/badge/skills.sh-creditable--mcp-111827)](https://skills.sh/fliclabs/creditable-mcp) [![MCP Registry](https://img.shields.io/badge/MCP%20Registry-io.github.FlicLabs%2Fcreditable-2563eb)](https://registry.modelcontextprotocol.io/v0/servers?search=creditable) [![Validate Manifests & Skills](https://github.com/FlicLabs/creditable-mcp/actions/workflows/validate.yml/badge.svg)](https://github.com/FlicLabs/creditable-mcp/actions/workflows/validate.yml) [![License: MIT](https://img.shields.io/badge/License-MIT-green.svg)](./LICENSE)

Find [pre-seed and seed pitch routes](https://creditable.vc/first-check), check [startup credits](https://creditable.vc/startup-credit-checker), or [apply to Creditable](https://creditable.vc/apply) with an app, agent skill, demo, repo, idea or deck. No API key or account is required. Only the `submit_project` tool saves an application, with the founder’s explicit permission.

[Open in Claude](https://claude.ai/directory/creditable) for read-only research. The [Discovery connection](https://creditable.vc/agents#discovery) offers three tools at `https://creditable.vc/mcp/discovery`. It has no application, messaging or private file access. Keep decks and personal details out of research queries. See the [Discovery privacy policy](https://creditable.vc/agents#discovery-privacy).

## Search offline

Run the [local research server](research/README.md) with Node.js, or use its command-line search. It includes 196 public pitch routes, [46 firm-specific guides](https://creditable.vc/first-check/investors) and [provider mentions by investor](https://creditable.vc/startup-credits-by-investor). Its five read-only tools use an included snapshot. No API key is required and the local server has no submission tools. [中文安装说明](research/README.zh-CN.md)

To start with a backer you know, use the [co-investor finder](https://creditable.vc/first-check/co-investors) or run this query in the installed `research` folder. It returns named leads and co-leads with pitch instructions on two or more rounds involving Kima Ventures.

```sh
node search.mjs find_co_investors '{"backer":"Kima Ventures","repeatOnly":true}'
```

## Check a software project for possible credits

[Stack Credits](plugins/stack-credits/README.md) reads selected `package.json` and Python requirements files locally with Node.js. It maps 250 ecosystem-specific package names to 48 startup programs, groups duplicate services and flags billing assumptions. Use it as an independent command or Copilot skill. No account, package installation or connection to the application service is required.

## Draft your application offline

Write in [a short Markdown template](packs/creditable/short.md) or [a more detailed template](packs/creditable/detailed.md). The [Applier pack](packs/creditable/README.md) also lets you track character limits and start from a blank copy. To use an existing project instead, [start from a public GitHub repository, README or SKILL.md](https://creditable.vc/apply#start-project). Choose **Use GitHub or a file** on the short form to preview a completed short Markdown template or a single application JSON file on your device. Select the answers to include. Links and contact details start unchecked. Choose your interests and permission on the form. Review and submit once.

## Validate or submit a founder-approved application

- **Remote MCP Endpoint:** `https://creditable.vc/mcp`
- **Live Server Info:** `creditable` `v1.2.0` (5 verified live tools)
- **Official MCP Registry:** `io.github.FlicLabs/creditable`
- **Website & Documentation:** [https://creditable.vc/agents](https://creditable.vc/agents)
- **Privacy & Security:** [https://github.com/FlicLabs/creditable-mcp/blob/main/SECURITY.md](https://github.com/FlicLabs/creditable-mcp/blob/main/SECURITY.md) · [SECURITY.md](./SECURITY.md)

---

## What can a founder ask?

- “Who led or co-led a pre-seed round and publishes pitch instructions? Cite one announcement and one pitch source per firm.”
- “Find pre-seed firms that publish a direct application route and show me the source for each.”
- “Help me compare startup credits. Can I apply without a referral?”
- “Show us how to [apply together](https://creditable.vc/refer) for a cohort. Keep each person’s application private.”
- “Check my application for Creditable. Show me the draft before sending anything.” Use the five-tool connection for validation.

Applying to Creditable is free and open to any stage, sector or geography. Selected builders can discuss a funded $200/month AI plan, the private network and help with eligible credits. The proposed 7% equity partnership requires a separate agreement. [Current perks and terms](https://creditable.vc/perks) · [Hackathon interest](https://creditable.vc/hackathons)

## For founders, organizers and maintainers

- [Find lead investors](https://creditable.vc/first-check/lead-investors) distinguishes explicit lead and co-lead roles from other named participants across a sample of 1,001 public rounds. The [directory file](https://creditable.vc/first-check/download/investor-roles-2026-12-14.json) covers 1,333 firms and fund vehicles. [Read the methodology](https://creditable.vc/first-check/methodology) before comparing counts.
- [Where to send a pitch deck](https://creditable.vc/where-to-send-a-pitch-deck) shows whether a firm asks for a deck, accepts a link, or has another route. The [source-linked data](https://creditable.vc/downloads/pitch-deck-routes.json) is public. Check the recipient's current requirements before sharing documents.
- [Apply with a group](https://creditable.vc/refer) to ask for the same cohort. Each person submits a separate private application. A specific example of collaboration can help a reviewer understand how the team works. A referral is optional.
- [See the program terms](https://creditable.vc/perks) or [check individual credit programs](https://creditable.vc/startup-credit-checker). Each provider makes its own eligibility decision.
- [Run a hackathon judging panel offline](hackathons/README.md). The scorecard uses project and judge codes, tracks recusals and combines three independent scores per project. It makes no requests and sends no results.
- [Browse build prompts](https://creditable.vc/hackathons) or [copy a listing, badge or QR code](https://creditable.vc/share) for your community. The [JSON kit](https://creditable.vc/downloads/share/listings.json) contains public links.

## Install as a Plugin or Agent Skill

### Claude Code Plugin Marketplace (MCP Server + Skill)
```text
/plugin install creditable --marketplace FlicLabs/creditable-mcp
```
Or add the marketplace first:
```text
/plugin marketplace add FlicLabs/creditable-mcp
/plugin install creditable@creditable
```

### Universal Agent Skills CLI (`npx skills`)
Works across Claude Code, Codex, Cursor, Windsurf, OpenClaw, OpenCode, Antigravity, and other Agent Skills clients:
```bash
npx skills add FlicLabs/creditable-mcp
```

### Validated Multi-Client Manifests Included
- **Official MCP Registry & Glama:** `server.json` (`io.github.FlicLabs/creditable`) + `glama.json`
- **Claude Code:** `.claude-plugin/marketplace.json` + `.claude-plugin/plugin.json` + `.mcp.json`
- **OpenAI Codex:** `.codex-plugin/plugin.json` + `.mcp.json`
- **Cursor:** `.cursor-plugin/marketplace.json` + `.cursor-plugin/plugin.json` + `mcp.json`
- **Open Agent Plugins 1.0.0:** `plugin.json` + `mcp.json` + `skills/creditable/SKILL.md`

---

## Connect the Remote MCP Server (All Clients)

> **Zero-Auth:** No API key or account signup is required to connect and call tools.

### Claude Code
```bash
claude mcp add --transport http creditable https://creditable.vc/mcp
```

### Claude Desktop

For [read-only discovery](https://claude.ai/directory/creditable), use the community connector. For validation or a founder-approved submission, use this separate endpoint.

1. Open **Settings → Connectors → Add custom connector** and enter `https://creditable.vc/mcp`.
2. Or add via `mcp-remote` in `claude_desktop_config.json`:
```json
{
  "mcpServers": {
    "creditable": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://creditable.vc/mcp"]
    }
  }
}
```

### OpenAI Codex
```bash
codex mcp add creditable --url https://creditable.vc/mcp
```
Or add to `~/.codex/config.toml`:
```toml
[mcp_servers.creditable]
url = "https://creditable.vc/mcp"
```

### Cursor
[![Install in Cursor](https://img.shields.io/badge/Cursor-Install%20Creditable%20MCP-111827)](https://cursor.com/en/install-mcp?name=creditable&config=eyJ1cmwiOiAiaHR0cHM6Ly9jcmVkaXRhYmxlLnZjL21jcCJ9)

Or add to `.cursor/mcp.json` (project) or `~/.cursor/mcp.json` (global):
```json
{
  "mcpServers": {
    "creditable": {
      "url": "https://creditable.vc/mcp"
    }
  }
}
```

### Windsurf
Add to `~/.codeium/windsurf/mcp_config.json`:
```json
{
  "mcpServers": {
    "creditable": {
      "serverUrl": "https://creditable.vc/mcp"
    }
  }
}
```

### Cline
Add to `cline_mcp_settings.json`:
```json
{
  "mcpServers": {
    "creditable": {
      "type": "streamableHttp",
      "url": "https://creditable.vc/mcp",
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
    "creditable": {
      "type": "streamable-http",
      "url": "https://creditable.vc/mcp"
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
    "creditable": {
      "type": "remote",
      "url": "https://creditable.vc/mcp",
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
      "creditable": {
        "url": "https://creditable.vc/mcp",
        "transport": "streamable-http"
      }
    }
  }
}
```

### VS Code (GitHub Copilot)
[![Install in VS Code](https://img.shields.io/badge/VS%20Code-Install%20Creditable%20MCP-007ACC)](https://vscode.dev/redirect/mcp/install?name=creditable&config=%7B%22name%22%3A%20%22creditable%22%2C%20%22type%22%3A%20%22http%22%2C%20%22url%22%3A%20%22https%3A//creditable.vc/mcp%22%7D)

Or add to `.vscode/mcp.json`:
```json
{
  "servers": {
    "creditable": {
      "type": "http",
      "url": "https://creditable.vc/mcp"
    }
  }
}
```

### Zed
Add to Zed `settings.json`:
```json
{
  "context_servers": {
    "creditable": {
      "url": "https://creditable.vc/mcp"
    }
  }
}
```

### Antigravity
Add to `~/.gemini/config/mcp_config.json`:
```json
{
  "mcpServers": {
    "creditable": {
      "url": "https://creditable.vc/mcp"
    }
  }
}
```


---

## Verified Live MCP Tools (5 Tools)

The live server identifies itself as `creditable` v1.2.0. Inspect `tools/list` for current input schemas.

| Tool | What it does |
| --- | --- |
| `search_investor_routes` | Searches pitch routes, deck instructions or firm-level evidence by role, stage and shared round. Past investments do not establish current eligibility. |
| `find_builder_resources` | Returns a public link for `startup_credits`, `builder_perks`, `apply_together`, `hackathons`, `submit_project`, `meet_investors`, `find_cofounder` or `join_startup`. |
| `read_program` | Reads the published benefits, eligibility and application requirements. |
| `validate_submission` | Checks founder-approved details without saving them as an application. |
| `submit_project` | Saves one approved submission for private review at Creditable. Requires a UUID idempotency key and explicit confirmation. |

### Find investors with evidence and published routes

```bash
curl -sS https://creditable.vc/mcp/discovery \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"search_investor_routes","arguments":{"view":"firms","stage":"pre-seed","role":"led","requirePitchRoute":true,"limit":2}}}'
```

`led` includes both leads and co-leads. Use `lead` or `co_lead` for a specific role. Inspect each result’s announcement and pitch source separately. For a specific pairing, use `{"view":"firms","firmId":"seedcamp","withInvestor":"connect-ventures"}`. A shared round alone says nothing about an introduction or a current mandate.

### Compare startup credits

```bash
curl -sS https://creditable.vc/mcp/discovery \
  -H 'Content-Type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"find_builder_resources","arguments":{"goal":"startup_credits"}}}'
```

### Validate without submitting

Only send real data with permission. This synthetic request checks the shape of an application with an optional demo and cohort interest. It never calls the submission tool.

```json
{
  "jsonrpc": "2.0",
  "id": 2,
  "method": "tools/call",
  "params": {
    "name": "validate_submission",
    "arguments": {
      "submission": {
        "applicant": { "name": "Example Founder", "email": "founder@example.invalid" },
        "project": { "name": "Demo", "summary": "An agent skill that turns a build log into a release checklist." },
        "materials": [{ "type": "demo", "url": "https://example.invalid/demo" }],
        "submitted_by": { "type": "agent", "founder_authorized": true },
        "consent": { "review_and_contact": true },
        "community": { "interests": ["cohort"] }
      }
    }
  }
}
```

For a real application, get the founder’s approval of the exact submission, including any links, interests and shared group code. Call `submit_project` with `submission`, a fresh UUID `idempotencyKey` and `confirmSubmission: true`. Report success only on `saved: true` with a reference. For a lost response, retry with the same payload and key. An application goes only to Creditable. Each person in a group submits separately. Use the [web form](https://creditable.vc/apply) for a file upload.

Only if the applicant asks, include these optional values inside the submission's `community` object.

| Applicant request | What to include |
| --- | --- |
| “Include my invitation in my receipt.” | Set `email_invitation` to `true`. The link goes to the applicant. Creditable does not email their contacts. |
| “Email me about AWS Activate.” | Add `credits` to `interests` and set `credit_program` to `aws`. Consult the current tool schema for other programs. Never include access keys, account IDs or redemption codes. |
| “Let me know when an event opens.” | Add `hackathon` to `interests` only after they opt in. |

Leave off unrequested options. Never infer consent from a campaign link, referral code or a previous tool call. Keep the reference and personal group links out of public directories.

Event interest is optional. It does not register anyone for a competition or imply a prize. See [the Skill](./skills/creditable/SKILL.md) for handling group and referral links.

---

## Optional file uploads

Founders can [apply directly](https://creditable.vc/apply) or authorize an agent to send a file. Use [the standalone Python client](./client/README.md) for a PDF up to 24 MiB, a PNG or JPEG up to 3 MiB, or a JSON application with approved links. It checks inputs locally by default, requires the approved digest to send, and reuses a private retry file to recover a receipt. This client uses the submission API separately from the MCP tools.

```sh
python3 client/creditable-submit.py client/example.json
```

The offline example cannot be sent. Keep private files outside this repository. See the [upload guide](https://creditable.vc/agents#upload) for consent and retry details.

## Machine Discovery Endpoints

| Standard | Live URL |
| --- | --- |
| Read-only discovery | [Connection and permissions](https://creditable.vc/agents#discovery) |
| Streamable HTTP MCP Endpoint | [`https://creditable.vc/mcp`](https://creditable.vc/mcp) |
| Plain-text instructions | [agents.md](https://creditable.vc/agents.md) |
| Server card | [mcp.json](https://creditable.vc/mcp.json) |
| Program facts | [creditable.json](https://creditable.vc/creditable.json) |
| OpenAPI Spec | [`https://creditable.vc/openapi.json`](https://creditable.vc/openapi.json) |
| LLM Documentation | [`https://creditable.vc/llms.txt`](https://creditable.vc/llms.txt) |

---

## Security, Privacy & License

- **Security:** See [SECURITY.md](./SECURITY.md) for responsible disclosure and architecture details.
- **Privacy:** [https://github.com/FlicLabs/creditable-mcp/blob/main/SECURITY.md](https://github.com/FlicLabs/creditable-mcp/blob/main/SECURITY.md)
- **Changelog:** See [CHANGELOG.md](./CHANGELOG.md)
- **License:** [MIT](./LICENSE)
