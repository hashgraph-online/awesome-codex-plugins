# Security Policy

## Architecture & Credential Model

This repository contains declarative client manifests, documentation, skills, and icon assets for the hosted **GridRocket Relay** remote MCP server (`https://gridrocket.dev/mcp/relay`).

- **No local execution or bundled secrets:** No binaries, postinstall scripts, API keys, or OAuth client secrets are included in this repository.
- **HTTPS-only transport:** All remote MCP and OAuth discovery endpoints require TLS (`https://`).
- **OAuth 2.1 security:** Clients authenticate via OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591), RFC 9728 Protected Resource Metadata, and RFC 8414 Authorization Server Metadata.

## Supported Versions

| Version | Supported |
|---|---|
| `1.0.x` | Yes |

## Reporting a Vulnerability

Please report security issues or suspected credential/endpoint vulnerabilities privately to:

- **Email:** `mcp@peacekeeper.com`
- **Operator:** Peacekeeper Enterprises, LLC (`https://www.peacekeeper.com/`)

Do not open public GitHub issues containing active tokens, account credentials, or exploit payloads.
