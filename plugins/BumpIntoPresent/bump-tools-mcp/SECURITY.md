# Security Policy

## Authentication & Privacy
- Every MCP `tools/call` invocation requires a cryptographically signed Bearer token (`bump_mcp_v1...`) issued only after verifying an active Bump.fm Artist Account.
- Remote MCP audio payloads are processed transiently in memory (up to 12 MB WAV) and are never persisted to disk or shared with third parties.
- Private and loopback network addresses are blocked for `audioUrl` fetches to prevent SSRF.

## Reporting a Vulnerability
Please report security issues privately to `security@bump.fm` or `hello@bump.fm`. We acknowledge reports within 48 hours.
