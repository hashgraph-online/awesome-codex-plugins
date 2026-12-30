# Security Policy

## Reporting a vulnerability

Please report security issues **privately** via GitHub Security Advisories:

https://github.com/terry2010/claude-free-search/security/advisories/new

Do not open public issues for security reports. We aim to acknowledge reports within a few days.

## Scope

- The plugin code in `plugins/free-search/` and its skill definitions
- MCP server wiring in `.mcp.json` / `mcp.json`

## Notes

- free-search is a client-side tool: it sends queries to public search engines and returns results. It does not run a hosted service, collect credentials, or store user data server-side.
- Dependencies (`@free-search/mcp`, `free-search-core`) are published separately; report issues affecting them to this repository and they will be routed appropriately.
