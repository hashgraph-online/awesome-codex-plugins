# Security policy

## Reporting a vulnerability

Email **support@aymu.dev** with "Security" in the subject. Include what you found, how to reproduce it, and what it affects (this repository, the MCP server at `https://mcp.aymu.dev/mcp`, or the `aymu` CLI). Please don't open a public issue for a security problem.

We reply within 3 working days and keep you updated until it is fixed.

## Scope

- The plugin manifests, skill and setup files in this repository
- The hosted MCP server `https://mcp.aymu.dev/mcp` (OAuth 2.1, dynamic client registration, PKCE)
- The `aymu` installer on npm ([source](https://github.com/aymu-dev/aymu-cli))

## How the pieces protect you

- No API key or secret is stored in any config file; clients sign in with OAuth in the browser.
- Install grants are single-use and short-lived.
- The installer checks each release's signature and checksums, shows the planned file changes, and never overwrites a file without your approval.
