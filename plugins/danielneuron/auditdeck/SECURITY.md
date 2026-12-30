# Security Policy

## Local-First Architecture & Secret Masking

**AuditDeck is 100% local-first.** It runs purely offline in Node.js (`>= 18`) with **zero runtime npm dependencies** and **zero telemetry**:

- Local CLI & MCP scans inspect only the local directory path you specify. No source code, repository tree, or findings leave your machine.
- Any potential API keys or credentials detected during repository audits are **immediately redacted/masked** (first 4 + last 3 characters) and are never emitted in plaintext by CLI, MCP, or browser scans (`https://danielneuron.github.io/auditdeck/`).
- The only optional network request made by AuditDeck is explicit user-initiated Pro/Agency license key activation/validation against Polar.sh (`https://api.polar.sh`).

## Supported Versions

| Version | Supported |
| :--- | :---: |
| `1.1.x` | Yes |
| `< 1.1.0` | Upgrade to latest |

## Reporting a Vulnerability

If you discover a security vulnerability in AuditDeck (such as path traversal, CSV formula escaping edge cases, or false-negative secret masking), please report it responsibly before public disclosure:

- **GitHub Security Advisories:** Open a private report via the repository **Security -> Advisories -> Report a vulnerability** page (`https://github.com/danielneuron/auditdeck/security/advisories/new`).
- **Email:** `danielneuron1305@gmail.com`

Please do **not** include live production credentials in your issue report. We aim to acknowledge reports within 48 hours.
