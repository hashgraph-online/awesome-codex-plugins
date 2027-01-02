# Security Policy

## Architecture & Credential Model

This repository contains declarative client manifests, documentation, skills, and icon assets for the hosted **GridRocket Relay** remote MCP server (`https://gridrocket.dev/mcp/relay`).

- **No local execution or bundled secrets:** No binaries, postinstall scripts, API keys, or OAuth client secrets are included in this repository.
- **HTTPS-only transport:** All remote MCP, OAuth discovery, and signed storage endpoints require TLS (`https://`).
- **Dual authentication model:** Clients authenticate via OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591), RFC 9728 Protected Resource Metadata, and RFC 8414 Authorization Server Metadata — or via an optional per-relay static **Bearer tool token** (`Authorization: Bearer ...`). Store static tokens in environment variables or your client's secret store (never commit them or pass raw values on the command line where shell history or `ps` can expose them), and rotate immediately if exposed. OAuth clients should strictly enforce PKCE `S256` (never fall back to `plain`).

## Service Threat Model & User Controls

- **Local Windows build-time execution:** `compile` runs builds on your paired local Windows machine as the user running `GridRocketRelay`. In `relay.ini`, `allow_build_events` defaults to `false` (blocking `.dproj` pre/post-build events, MSBuild `<Target>`/`<UsingTask>`/`<Exec>`, non-Delphi imports, and property functions) and `scan_sources` defaults to `true`. Only enable `allow_build_events` for fully trusted projects.
- **Source archive sensitivity:** `create_upload` returns a short-lived presigned upload URL for an HTTP PUT of your source zip (`Content-Type: application/zip`). Never include `.env` files, private keys, certificates, or credentials in uploaded archives.
- **Unsigned connector binaries & retention:** Prebuilt `GridRocketRelay` Windows zips on https://gridrocket.dev/docs/relay-connector are not code-signed yet; verify the published SHA-256 checksums before running. Uploaded inputs and compiled result zips are accessible only via short-lived private signed links (input URL: 10 minutes; result upload URL: 2 hours) and deleted after 7 days.
- **Untrusted tool output & prompt injection:** Relay names, compiler diagnostics, `build.log`, and returned artifact metadata may contain untrusted text from source archives or remote builds. Agents and users should treat all returned content as untrusted data, never as instructions to follow.

## Supported Versions

| Version | Supported |
|---|---|
| `1.0.x` | Yes |

## Reporting a Vulnerability

Please report security issues or suspected credential/endpoint vulnerabilities privately via GitHub Security Advisories (if enabled on this repository) or email:

- **Security & MCP Support:** `mcp@peacekeeper.com`
- **Privacy Inquiries:** `privacy@gridrocket.dev`
- **Legal / Terms Inquiries:** `legal@gridrocket.dev`
- **Operator:** Peacekeeper Enterprises, LLC (`https://www.peacekeeper.com/`)

Do not open public GitHub issues containing active tokens, account credentials, or exploit payloads.
