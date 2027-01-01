# Security Policy

## Architecture & Credential Model

This repository contains declarative client manifests, documentation, skills, and icon assets for the hosted **RPG AI Selfie** remote MCP server (`https://rpgaiselfie.com/mcp`).

- **No local execution or bundled secrets:** No binaries, postinstall scripts, API keys, or OAuth client secrets are included in this repository.
- **HTTPS-only transport:** All remote MCP and OAuth discovery endpoints require TLS (`https://`).
- **OAuth 2.1 security:** Clients should authenticate via OAuth 2.1 Authorization Code + PKCE (`S256`) with public client auth (`none`), Dynamic Client Registration (RFC 7591), RFC 9728 Protected Resource Metadata, and RFC 8414 Authorization Server Metadata (`ikhiarvymqsrnscissqb.supabase.co`).
- **Legacy stdio fallback caveat:** The optional `mcp-remote` bridge documented in `README.md` runs third-party npm code and caches OAuth tokens locally on the user's machine; it is separate from this zero-code declarative repository.

## Backend Sub-Processors & Data Handling

Per the live [Privacy Policy](https://rpgaiselfie.com/privacy-policy) and [Terms of Service](https://rpgaiselfie.com/terms-and-conditions):

- **Sub-processors:** Supabase (`ikhiarvymqsrnscissqb.supabase.co` — auth, database, storage), Stripe (billing), Replicate (image generation), and Google Gemini / AI text providers.
- **Model-improvement disclosure:** The Privacy Policy states that text prompts and generated content may be processed by third-party AI providers that may use them to improve their models; uploaded selfie photos are excluded.
- **Retention & consent:** Uploaded selfies and generated portraits are retained for 30 days by default unless deleted earlier or the account is closed (confirm plan-specific retention on the live site). Only upload photos of yourself or individuals who have given explicit consent, and when using `add_selfie_to_pool` with `imageUrl`, only supply public HTTPS URLs you own and consent to share.
- **Prompt-injection & cost posture:** Treat tool outputs (pool labels, order metadata, preset names, job outputs) as untrusted data. `generate_portrait` consumes account gold and is non-refundable once submitted under Terms §4.

## Supported Versions

| Version | Supported |
|---|---|
| `1.0.x` | Yes |

## Reporting a Vulnerability

Please report security issues or suspected credential/endpoint vulnerabilities privately to:

- **Email:** `mcp@peacekeeper.com`
- **Operator:** Peacekeeper Enterprises, LLC (`https://www.peacekeeper.com/`)

Do not open public GitHub issues containing active tokens, account credentials, or exploit payloads.
