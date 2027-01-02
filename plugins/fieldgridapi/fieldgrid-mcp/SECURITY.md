# Security Policy

## Supported Versions

Only the latest release of `fieldgrid-mcp` (and the hosted remote MCP server at `https://fg-api.viewcourier.com/mcp`) receives security updates.

| Version | Supported |
| ------- | --------- |
| 0.1.x   | Yes       |

## Reporting a Vulnerability

Please do not open a public GitHub issue for security vulnerabilities.

Instead, report security issues privately using one of these channels:
- **GitHub Security Advisories** (preferred): https://github.com/fieldgridapi/fieldgrid-mcp/security/advisories/new
- **Email**: listings@viewcourier.com

Include a clear description of the issue, reproduction steps, and affected component (local stdio server, remote MCP endpoint, or skill manifests). We aim to acknowledge reports within 48 hours and publish a fix or mitigation promptly.

## Security Model

- All 20 remote MCP tools are read-only (`readOnlyHint: true`, `destructiveHint: false`) and query public web endpoints only.
- No API key is required for the free remote MCP tier (50 requests/IP/day). Optional Pro keys (`Authorization: Bearer ...`) are transmitted over HTTPS only and never logged.
- Local stdio mode reads `APIFY_TOKEN` from environment variables and enforces per-call `maxTotalChargeUsd` spend caps.
