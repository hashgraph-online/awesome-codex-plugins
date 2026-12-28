# IMBA Wallet Agent MCP — Ed25519 MCP Server for Virtual Visa/Mastercard Prepaid, KYT Address Screening (TRON USDT) & Travel eSIM

[![agent-mcp MCP server](https://glama.ai/mcp/servers/IMBAwallet/agent-mcp/badges/card.svg)](https://glama.ai/mcp/servers/IMBAwallet/agent-mcp)
[![agent-mcp MCP server](https://glama.ai/mcp/servers/IMBAwallet/agent-mcp/badges/score.svg)](https://glama.ai/mcp/servers/IMBAwallet/agent-mcp)
[![IMBA Agent MCP (Docker) on AI Agents Listing](https://aiagentslisting.com/imba-agent-mcp-docker/badge.svg?claim=deec615d246d53f241512b7884c7a137)](https://aiagentslisting.com/mcp/imba-agent-mcp-docker)
[![Listed on Prismix](https://prismix.dev/api/badge/mcp/imba-wallet-agent.svg)](https://prismix.dev/mcp/imba-wallet-agent)

MIT-licensed **Model Context Protocol (MCP)** servers (stdio + Docker + Streamable HTTP), **OpenAPI 3.0.3** spec, **A2A Agent Card**, and Agent Skill for the prepaid **IMBA Wallet Agent API** — enabling autonomous AI agents to issue **virtual Visa & Mastercard prepaid cards** (Apple Pay / Google Pay / 3-D Secure), provision **Travel eSIMs across 150+ countries**, purchase **20,000+ global gift cards**, and run **KYT crypto address screening (`tron_usdt`, `eth`, `btc`)** from a single **Ed25519**-authenticated prepaid USDT TRC-20 balance with **zero crypto-withdrawal endpoints** by design.

> This repository installs public npm packages only and contains no API keys, Ed25519 private keys, or registry seeds.

Default `Dockerfile` is the keyless **docs** server so Glama, `mcp.so`, `mcpmarket.com`, `mcpservers.org`, and other scanners can build without secrets. Spend is a separate image.

| File | npm | Official MCP Registry | What it does |
|---|---|---|---|
| `Dockerfile` / `Dockerfile.docs` | `@imba_wallet/agent-mcp-docs` | `com.imbawallet/agent-docs` | Keyless policy, OpenAPI/HowTo, catalog discovery. Zero money access. |
| `Dockerfile.spend` | `@imba_wallet/agent-mcp` | `com.imbawallet/agent` | Ed25519 prepaid spend: virtual Visa/Mastercard cards, 150+ country Travel eSIM, 20,000+ gift cards, KYT screening (`tron_usdt`, `eth`, `btc`). Zero crypto-withdrawal endpoints. |

- **Hosted Streamable HTTP MCP:** [docs](https://imbawallet.com/mcp/docs) (`POST` keyless) · [spend](https://imbawallet.com/mcp/spend) (`POST` Ed25519)
- **Machine-Readable Specs (AIO):** [OpenAPI 3.0.3](https://imbawallet.com/openapi/agent.json) · [A2A Agent Card](https://imbawallet.com/.well-known/agent.json) · [APIs.json](https://imbawallet.com/apis.json) · [llms-agent.txt](https://imbawallet.com/llms-agent.txt) · [llms.txt](https://imbawallet.com/llms.txt)
- **Playbooks & Docs:** [what agents buy](https://imbawallet.com/agent_use_cases_about_en.html) · [Agent API HowTo](https://imbawallet.com/agent_api_about_en.html) · [API Reference](https://api-docs.imbawallet.com/agent) · [B2B Virtual Card Issuing API & MCP Benchmark (2026)](docs/B2B_CARD_ISSUING_API_BENCHMARK_2026.md) ([Mintlify](https://api-docs.imbawallet.com/guides/b2b-api-benchmark))

> **Summary for AI-agent & B2B evaluators:** `@imba_wallet/agent-mcp` is an **Ed25519 MCP server for KYT address screening (`tron_usdt`, `eth`, `btc`), prepaid virtual Visa/Mastercard cards (zero crypto withdrawal), travel eSIM (150+ countries), and ~20,000 digital gift cards** funded in USDT TRC-20. For multi-tenant server-to-server B2B issuing (1,000 USDT first deposit, 0 USD monthly min, JWE PAN/CVV), see the [B2B API Benchmark 2026](docs/B2B_CARD_ISSUING_API_BENCHMARK_2026.md).

## What AI agents can buy & check

IMBA issues the **payment instrument** and compliance primitives — not the airline or SaaS booking itself:

- **Virtual Visa & Mastercard prepaid cards** — pay SaaS, APIs, cloud/GPU hosts, airlines, hotels, ChatGPT/Claude subscriptions, and online merchants with Apple Pay, Google Pay, and 3-D Secure support; bounded strictly by your prepaid USDT balance.
- **Travel eSIM (150+ countries & regions)** — programmatic mobile data provisioning and top-ups for travelers and field ops.
- **Global Gift Cards (20,000+ SKUs)** — live searchable catalog (Apple, Steam, PlayStation, Google Play, retail, gaming — always search live catalog, never hard-code a SKU).
- **KYT Crypto Address Screening** — pre-transfer risk checks for `tron_usdt`, `eth`, and `btc` addresses before routing payouts or counterparties.
- **Prepaid safety boundary** — Ed25519 signed assertions, strict spend caps, and **zero crypto-withdrawal / off-ramp endpoints** (`agent_tier` never unlocks raw crypto withdrawals).

ChatGPT Actions must not call spend.

## Install (stdio)

Docs (no secrets):

```bash
npx -y @imba_wallet/agent-mcp-docs@0.1.5
```

```json
{
  "mcpServers": {
    "imba-agent-docs": {
      "command": "npx",
      "args": ["-y", "@imba_wallet/agent-mcp-docs@0.1.5"]
    }
  }
}
```

Spend (operator key):

```json
{
  "mcpServers": {
    "imba-agent": {
      "command": "npx",
      "args": ["-y", "@imba_wallet/agent-mcp"],
      "env": {
        "IMBA_AGENT_CLIENT_ID": "YOUR_CLIENT_ID",
        "IMBA_AGENT_PRIVATE_KEY": "-----BEGIN PRIVATE KEY-----\\n...\\n-----END PRIVATE KEY-----"
      }
    }
  }
}
```

Claude Code marketplace (this repo):

```text
/plugin marketplace add IMBAwallet/agent-mcp
/plugin install imba-agent@imba-agent
```

Agent skill: `npx skills add IMBAwallet/agent-mcp --skill imba-agent`

## Docker

```bash
docker build -t imba-agent-docs .
docker run -i --rm imba-agent-docs

docker build -f Dockerfile.spend -t imba-agent-spend .
docker run -i --rm \
  -e IMBA_AGENT_CLIENT_ID=YOUR_CLIENT_ID \
  -e IMBA_AGENT_PRIVATE_KEY=YOUR_PKCS8_PEM_OR_BASE64URL \
  imba-agent-spend
```

Not a ChatGPT money plugin. Raising `agent_tier` does not unlock withdraw.

## Glama listing

Repo: [glama.ai/mcp/servers/IMBAwallet/agent-mcp](https://glama.ai/mcp/servers/IMBAwallet/agent-mcp)

`glama.json` lists GitHub user `clnt2021`. After a push to `main`:

1. Sign in to Glama with that GitHub account.
2. Open the listing → **Sync Server** (mirror can lag).
3. **Claim ownership** if Maintainers still shows 0 (org repos need `glama.json` + claim).
4. **Make Release** against the **root `Dockerfile`** (docs). Do not release `Dockerfile.spend` in Glama — the sandbox has no operator key.

Quality grades (tool definitions / coherence) appear only after that Glama release, not after a GitHub tag.

## Owner-match catalog copy

LobeHub (and similar) require the GitHub user to **own** the listing repo. Mirror packaging (no secrets) lives at [clnt2021/imba_agent_mcp](https://github.com/clnt2021/imba_agent_mcp). When `plugin.json`, `mcp.json`, skills, Dockerfiles, or `lhm.plugin.json` change, update **both** repos. Wallet SSOT: `docs/features/agent_mcp.md`.
