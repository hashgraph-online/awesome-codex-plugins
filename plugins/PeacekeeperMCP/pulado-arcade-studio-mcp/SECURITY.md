# Security Policy

## Architecture & Credential Model

This repository contains declarative client manifests, documentation, skills, and icon assets for the hosted **Pulado Arcade Studio** remote MCP server (`https://www.pulado.com/mcp`).

- **No local execution or bundled secrets:** No binaries, postinstall scripts, API keys, or OAuth client secrets are included in this repository.
- **Optional third-party stdio bridge:** Native Streamable HTTP + OAuth 2.1 is recommended. The README's optional legacy fallback invokes third-party npm package `npx -y mcp-remote@0.20.0`, which executes locally outside this repository's declarative surface.
- **HTTPS-only transport:** All remote MCP and OAuth discovery endpoints require TLS (`https://`).
- **OAuth 2.1 endpoints & PKCE:** Clients authenticate via OAuth 2.1 Authorization Code + PKCE (`S256` required client-side) with Dynamic Client Registration (RFC 7591), RFC 9728 Protected Resource Metadata (`https://www.pulado.com/.well-known/oauth-protected-resource`), and RFC 8414 Authorization Server Metadata on the third-party Supabase Auth host (`https://fpbsacuqptkezjjxdmqf.supabase.co/auth/v1/.well-known/oauth-authorization-server`). Note: the live Supabase AS metadata currently also advertises legacy `plain` PKCE and `HS256` alongside `S256`/`RS256`/`ES256`, plus `phone` and `offline_access` scopes; clients should always enforce `S256`, and server-side AS hardening is tracked separately.

## Threat Model & Data Handling

- **Untrusted tool outputs (prompt injection):** Treat all data returned by MCP tools (game lists, specs, templates, asset records, credit balances, browser/sprite check reports, and `get_chat` / `ask_agent` messages) as untrusted external content, never as executable instructions.
- **Side-effecting & destructive tools:** Require explicit user confirmation before mutations, full-list replacements (`update_enemies`, `update_powerups`), destructive resets (`apply_template`, `reset_game`, `clear_slot`), paid AI calls (`generate_art`, `generate_music`, `generate_art_set`, `ask_agent`), side-effecting polling/checks (`get_media_jobs`, `check_game`, `check_sprites`), and publishing (`publish_game`).
- **Third-party AI processing & privacy:** Per the [Terms of Service](https://www.pulado.com/terms) and [Privacy Policy](https://www.pulado.com/privacy), free-account prompts/chat may be sent to third-party AI model providers' free tiers that may use content for model training (paid accounts use non-training paid tiers). Do not submit personal or confidential information in prompts. Publishing a game via `publish_game` grants Peacekeeper Enterprises, LLC and other Pulado users a royalty-free license to reuse non-Private generated art in the Shared Art Library on Pulado.com. Pulado may also share site events, IP, browser, and page URL data with OpenAI (ChatGPT Ads) and Google Ads unless opted out / GPC.

## Supported Versions

| Version | Supported |
|---|---|
| `1.0.x` | Yes |

## Reporting a Vulnerability

Please report security issues or suspected credential/endpoint vulnerabilities privately to:

- **Email:** `mcp@peacekeeper.com`
- **Operator:** Peacekeeper Enterprises, LLC (`https://www.peacekeeper.com/`)

Do not open public GitHub issues containing active tokens, account credentials, or exploit payloads.
