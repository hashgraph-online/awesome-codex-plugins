# Security Policy (Codex Plugin Adapter)

This directory contains the OpenAI Codex plugin adapter for `lab-ops`. See the repository root `SECURITY.md` for full details.

## Security Model

- **Local-first & offline**: the bundled Dashboard MCP server (`mcp/lab_ops_mcp.py`) and single-file UI (`mcp/dashboard.html`) use Python 3.8+ stdlib only, make zero external network calls, and upload no telemetry or lab data.
- **Read-only dashboard**: the dashboard never writes to disk; record edits go through explicit user requests guarded by `lab_guard.py`.
- **Release safety**: automated privacy scanning and strict allowlist packaging run before every release.

## Reporting a Vulnerability

Report security issues or privacy leak risks privately via GitHub Security Advisories:

- https://github.com/ctsien-neuro/lab-ops/security/advisories/new

For non-sensitive bugs or hardening suggestions, open a GitHub Issue:

- https://github.com/ctsien-neuro/lab-ops/issues

Please avoid attaching real personal data, lab records, credentials, or private paths.
