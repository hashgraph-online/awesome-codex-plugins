# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :---: |
| `0.1.x` | Yes |

## Reporting a Vulnerability

Please do **not** open a public GitHub issue for security vulnerabilities.

Email **hello@shortscutai.com** with:
- A concise description of the issue and affected MCP tool or CLI subcommand
- Minimal local reproduction steps
- Expected impact

We will acknowledge receipt within 72 hours and coordinate a fix before public disclosure.

## Operational Scope

- `podcast-srt-mcp` runs 100% locally over `stdio` with zero npm runtime dependencies and requires no API keys or network calls.
- Output subtitle and audio files use non-destructive writes and never overwrite source recordings.
