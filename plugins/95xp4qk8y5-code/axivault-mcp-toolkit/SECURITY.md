# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| `2.3.x` | Yes |
| `< 2.3.0` | Upgrade to latest `main` |

## Security Architecture

- **Zero Third-Party Dependencies**: `axivault_mcp.py` uses only the Python 3.10+ standard library (`json`, `urllib`, `ipaddress`, `socket`, `re`, `base64`), eliminating transitive dependency supply-chain risks.
- **Zero Credential Storage**: No API keys, private keys, or wallet seeds are read, stored, or transmitted by this MCP server or plugin.
- **SSRF Protection**: Outbound URL inspection (`preflight_x402_endpoint_local`) enforces `https://` only and resolves DNS records before connection to block loopback, RFC 1918 private LAN, link-local metadata, CGNAT/Tailscale, and multicast IP ranges.
- **Pre-Settlement Validation**: Remote x402 endpoints on `https://x402.0xyyf.com` validate input schemas and complete engine execution before settling EIP-3009 Base USDC payments.

## Reporting a Vulnerability

Please report security vulnerabilities privately via email rather than public GitHub issues:

- **Security Contact**: `mailto:sec@0xyyf.com`
- **RFC 9116 Security Manifest**: `https://x402.0xyyf.com/.well-known/security.txt`

We acknowledge verified security reports within 48 hours and ship patches promptly.
