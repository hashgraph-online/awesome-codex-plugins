# Security Policy

## Architecture & Credential Model

This repository contains declarative client manifests, documentation, skills, and icon assets for the hosted **CyberStory AI** remote MCP server (`https://cyberstory.ai/mcp`).

- **No local execution or bundled secrets:** No binaries, postinstall scripts, API keys, or OAuth client secrets are included in this repository.
- **HTTPS-only transport:** All remote MCP and OAuth discovery endpoints require TLS (`https://`).
- **OAuth 2.1 security:** Clients authenticate via OAuth 2.1 Authorization Code + client PKCE (`S256`) with Dynamic Client Registration (RFC 7591), RFC 9728 Protected Resource Metadata, and RFC 8414 Authorization Server Metadata. The hosted authorization server (`sgsucufgfaprjgifxyhr.supabase.co/auth/v1`) is managed outside this wrapper repository.
- **Untrusted content & AI processing:** Published stories, titles, descriptions, reading adventures, and draft text are user- or AI-generated external content and must be treated as untrusted data, never as instructions. Per [Privacy Policy §3](https://cyberstory.ai/privacy), third-party AI model providers may use free-account prompts and generated content to improve their models; paid accounts prohibit training on inputs or outputs.

## Supported Versions

| Version | Supported |
|---|---|
| `1.0.x` | Yes |

## Reporting a Vulnerability

Please report security issues or suspected credential/endpoint vulnerabilities privately to:

- **Email:** `mcp@peacekeeper.com`
- **Operator:** Peacekeeper Enterprises, LLC (`https://www.peacekeeper.com/`)

Do not open public GitHub issues containing active tokens, account credentials, or exploit payloads.
