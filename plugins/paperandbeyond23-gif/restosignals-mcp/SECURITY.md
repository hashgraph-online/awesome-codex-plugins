# Security policy

## Reporting a vulnerability

Email **support@restosignals.com** with the subject line `SECURITY: restosignals-mcp`. Please don't open public issues for security reports.

We acknowledge reports within 72 hours and aim to ship a fix or mitigation within 14 days for confirmed issues.

## What this repository contains

Configuration only: a Claude/Codex plugin manifest, an MCP client config (`.mcp.json`), the MCP Registry entry (`server.json`) and an agent skill (`skills/restosignals/SKILL.md`). There is no executable code, no build step and no dependencies.

The only network destination is the hosted server at `https://api.restosignals.com/mcp`.

## Credential handling

- MCP clients that support OAuth 2.1 sign in through the server's authorization endpoints; no key is stored in this repository.
- Clients without OAuth read an API key from the `RESTOSIGNALS_API_KEY` environment variable and send it as the `X-API-Key` header. Never commit a key.
- Keys and OAuth tokens can be revoked from the RestoSignals dashboard; OAuth tokens are also revoked on password change.

## Data

All tools are read-only except `watch_area`, which registers a webhook on the caller's own account. Data comes from public government records (state liquor authorities, city permit and health departments, business-filing registries).
