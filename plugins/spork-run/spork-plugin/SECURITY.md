# Security Policy

## Reporting a Vulnerability

Please report security issues privately to **security@spork.run**. Do not open public GitHub issues for suspected security vulnerabilities.

We aim to acknowledge reports within 48 hours and provide a remediation timeline shortly after reproducing the issue.

## Scope & Security Controls

This repository contains plugin manifests, agent skills, and remote MCP server configuration pointing to **Spork** (`https://mcp.spork.run/mcp` and `https://api.spork.run`):

- **Zero local code execution:** Spork runs as a hosted Streamable HTTP MCP server. Installing this plugin installs no binaries, no lifecycle scripts, and no background daemons.
- **OAuth 2.1 + PKCE + Spend Caps:** Interactive clients authenticate over OAuth 2.1 (`S256`) with per-connection tool allowlists, per-call credit caps, and daily spend ceilings enforced server-side before tool execution.
- **SSRF & Zero-Retention Protections:** Hosted web tools block private IP ranges, loopback (`localhost`), and cloud metadata endpoints. Callers can pass `store: false` on REST endpoints for zero-storage streaming responses, and Whisper transcription runs zero-retention by default.
- **Revocation:** Any OAuth connection or scoped MCP Bearer key can be revoked immediately in the Spork dashboard (`https://spork.run/app/connections` or `https://spork.run/app/keys`).
