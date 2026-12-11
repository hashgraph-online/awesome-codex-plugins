# Security Policy

## Reporting a Vulnerability

If you discover a security or privacy issue in this plugin repository or in `https://www.iprwise.com/mcp`, please do **not** open a public GitHub issue. Report it directly to:

- **E-mail:** info@iprwise.com
- **Support & Legal:** https://www.iprwise.com/legal?doc=faq

We acknowledge reports within 48 hours and coordinate disclosure once a fix is deployed.

## Scope & Data Handling

- **Remote MCP only:** This plugin connects exclusively to `https://www.iprwise.com/mcp` (Streamable HTTP over TLS). It bundles no local servers, executables, or lifecycle hooks.
- **Strictly read-only:** All 27 tools carry `readOnlyHint: true` and `destructiveHint: false`. No tool modifies directory listings, user profiles, watch lists, or tasks, nor can it read private messages or payment records.
- **No query-text logging:** Tool arguments and natural-language prompts are not stored in server logs.
- **Authentication:** OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591) and Client ID Metadata Documents (CIMD). Authorization codes and tokens are stored solely as SHA-256 hashes with automatic TTL deletion.
- **Policies:** [Privacy Policy](https://www.iprwise.com/privacy) · [Terms of Service](https://www.iprwise.com/terms)
