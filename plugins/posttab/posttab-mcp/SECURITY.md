# Security Policy

## Supported Versions

| Version | Supported |
| ------- | --------- |
| 2.x     | Yes       |
| < 2.0   | No        |

## Security Architecture

PostTab is designed as a **local-first** publishing bridge between your AI coding agent and your own browser:

- **Loopback-only bridge**: `posttab-mcp` runs locally over `stdio` and binds its WebSocket bridge exclusively to `127.0.0.1` (default port `19428`, configurable via `POSTTAB_BRIDGE_PORT`). It never listens on public or LAN interfaces.
- **Optional bridge authentication**: Users can configure a shared secret via `POSTTAB_BRIDGE_TOKEN` to authenticate local WebSocket connections between `posttab-mcp` and the PostTab browser extension.
- **Zero social media API keys or cloud credential storage**: PostTab operates inside your real, signed-in browser tabs. Browser cookies, session tokens, and passwords never leave your machine and are never transmitted to `posttab.app` servers.
- **Local data ownership**: Drafts, published post records, comments, swipe-file items, and analytics snapshots are stored locally in per-browser SQLite ledgers under `~/.posttab/`.
- **Anti-ban readback safeguards**: On-demand reads reuse browser tabs sequentially, cap batch sizes, enforce per-platform cooldowns, and stop immediately if a login or verification wall is encountered.

## Reporting a Vulnerability

If you discover a security vulnerability in `posttab-mcp`, the bundled Agent Skills, or the PostTab browser extension, please report it privately rather than opening a public GitHub issue:

- **Email**: [support@posttab.app](mailto:support@posttab.app)
- **Subject**: `[Security] Brief summary of the issue`

Please include:
1. Affected component and version (`posttab-mcp`, extension version, or skill name).
2. Clear reproduction steps or a minimal proof of concept.
3. Potential impact and any suggested remediation.

### Response Timeline

- **Acknowledgment**: Within 48 hours of receipt.
- **Triage & status update**: Within 5 business days.
- **Coordinated disclosure**: We will work with you to verify a fix and coordinate public disclosure after a patched release is available.
