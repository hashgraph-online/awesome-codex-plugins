# Security policy

This repository holds connector manifests and Agent Skills for the MimikFlow remote MCP server (`https://mimikflow.com/api/mcp`). It contains no executable code, no local MCP server and no secrets: the plugins only point MCP clients to the remote server, which authenticates with OAuth 2.1 (PKCE S256).

## Reporting a vulnerability

Email **hello@mimikflow.com** with the subject "Security", a description of the issue and steps to reproduce. Please do not open a public issue for a vulnerability.

We acknowledge reports within 3 business days and keep you informed until the issue is fixed. Reports about the MimikFlow service itself (mimikflow.com, the MCP server, OAuth) are welcome at the same address.

## Supported versions

Only the latest version on the `main` branch is supported.
