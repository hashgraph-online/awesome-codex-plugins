# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in MCPMails (`https://mcpmails.com/mcp`), this repository's plugin/skill manifests, or the HTTP x402 / Stripe payment flows, please report it responsibly instead of opening a public issue:

- **Email:** [hello@mcpmails.com](mailto:hello@mcpmails.com) (subject line: `[SECURITY] mcpmails-mcp`)
- **GitHub Security Advisories:** Use the private vulnerability reporting flow in this repository's Security tab when enabled.

Please include reproduction steps, affected endpoint or file path, and potential impact. We acknowledge reports within 48 hours and coordinate disclosure once a fix is verified.

## Security Architecture

- **Remote-only execution:** This repository publishes declarative manifests (`server.json`, `.mcp.json`, `mcp.json`, plugin manifests, and Markdown Agent Skills). It does not install local binaries or run shell scripts during plugin installation.
- **Scoped Bearer credentials:** Workspace operations require scoped `mcm_` keys (`read`, `write`, `operate`, `send`) with configurable expiration (1–90 days), generated at [mcpmails.com/workspace](https://mcpmails.com/workspace). Read-only quotes, USPS carrier route lookups, and `$5` Agent Voucher dispatch require no credentials.
- **Anti-replay x402 settlement:** Base Mainnet USDC (`eip155:8453`) transfers settled through `https://mcpmails.com/api/physical/x402/pay` are verified on-chain or via the x402 facilitator with persistent transaction anti-replay enforcement.
- **Privacy Policy:** [https://mcpmails.com/privacy](https://mcpmails.com/privacy)
