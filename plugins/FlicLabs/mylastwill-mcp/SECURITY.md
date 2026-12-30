# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in MyLastWill (`https://mylastwill.org/mcp`) or this repository's plugin/skill manifests, please report it responsibly instead of opening a public issue:

- **Email:** [hello@mylastwill.org](mailto:hello@mylastwill.org) (subject line: `[SECURITY] mylastwill-mcp`)
- **GitHub Security Advisories:** Use the private vulnerability reporting flow in this repository's Security tab (`https://github.com/FlicLabs/mylastwill-mcp/security/advisories`).

Please include reproduction steps, affected endpoint or file path, and potential impact. We acknowledge reports within 48 hours and coordinate disclosure once a fix is verified.

## Security Architecture

- **Declarative remote MCP manifests:** This repository publishes declarative manifests (`server.json`, `.mcp.json`, `mcp.json`, plugin manifests, and Markdown Agent Skills) pointing to `https://mylastwill.org/mcp`.
- **Zero-auth public MCP endpoint:** Read and tool calls on this endpoint do not require an API key or account credentials.
- **Privacy Policy:** [https://mylastwill.org/privacy](https://mylastwill.org/privacy)
