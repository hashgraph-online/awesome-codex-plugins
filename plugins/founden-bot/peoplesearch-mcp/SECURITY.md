# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in the PeopleSearch.im MCP server (`peoplesearch-mcp`) or the PeopleSearch.im API (`https://peoplesearch.im`), please report it privately rather than opening a public issue.

- **Email:** hello@peoplesearch.im
- **Subject:** `[Security] Brief description of the issue`

Please include steps to reproduce, the affected endpoint or package version, and any relevant impact details. We will acknowledge your report within 2 business days and coordinate a fix before public disclosure.

## Supported Versions

Only the latest published release on npm (`peoplesearch-mcp`) and the live hosted endpoint (`https://peoplesearch.im/api/mcp`) receive security updates.

## Authentication & Transport Security

- All hosted MCP and API traffic uses HTTPS (TLS).
- Remote MCP supports OAuth 2.1 with PKCE and scoped Bearer API keys (`ps_...`).
- API keys are passed via environment variables (`PEOPLESEARCH_API_KEY`) or `Authorization: Bearer` headers and are never logged in responses.
