# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in this repository or in The SEO Agent hosted MCP server (`https://www.theseoagent.ai/mcp`), please report it privately to `jeremy@theseoagent.ai` with steps to reproduce. We aim to acknowledge reports within 48 hours.

## Security Model

- All 12 skills under `skills/` are pure Markdown with zero local script execution.
- The hosted MCP server uses OAuth 2.1 with PKCE S256, Dynamic Client Registration (RFC 7591), and Client ID Metadata Documents (CIMD).
- Tool scopes are split into 15 read-only tools (`seo:read`), 8 write tools (`seo:write`), and 0 delete tools.
- Publishing to any connected CMS (`publish_article`) requires explicit two-step user confirmation.
