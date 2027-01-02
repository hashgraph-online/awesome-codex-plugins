# Security Policy

## Reporting a Vulnerability

Please report any security issues affecting Neant TV or `https://neant.tv/mcp` privately to **contact@neant.tv**. We acknowledge reports within 48 hours and remediate before public disclosure.

## Security Model

- **Public read/create isolation**: 11 public zero-auth tools are strictly isolated from private user accounts, DMs, and credentials.
- **Optional OAuth 2.1 with PKCE**: the 3 account-scoped tools (`cast_to_smart_tv`, `create_mix_draft`, `get_my_for_you_picks`) require explicit user consent via OAuth 2.1 over HTTPS.
- **Transport**: TLS-only Streamable HTTP at `https://neant.tv/mcp`.
