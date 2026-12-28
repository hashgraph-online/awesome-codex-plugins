# Security Policy

## Supported Versions

| Version | Supported |
| ------- | --------- |
| 0.2.x   | Yes       |
| < 0.2.0 | No        |

## Reporting a Vulnerability

If you discover a security vulnerability in `getapi-mcp-server`, please report it privately before opening a public issue:

- **Email**: [support@getapi.pro](mailto:support@getapi.pro)
- **Subject**: `[Security] getapi-mcp-server: <short summary>`

Please include steps to reproduce, the affected version, and any potential impact.

## Response Timeline

- Initial acknowledgment within **48 hours**
- Status update and remediation plan within **5 business days**
- Coordinated fix and release notice once resolved

## Scope & Safe Operation

- Never commit or paste live `GETAPI_API_KEY` values into issues, pull requests, or logs.
- Catalog and pricing lookup tools operate without an API key; inference tools require `GETAPI_API_KEY` passed via environment variable.
- Local media reads and writes can be confined with `GETAPI_ALLOWED_WORKDIR`.
- All outbound API requests default to HTTPS (`https://api.getapi.pro`).
