# Security Policy — ZeroBloc MCP

## Security Architecture

ZeroBloc MCP is designed to run locally on a developer's machine with zero telemetry and strict guardrails:

1. **Canonical Realpath Workspace Jail**: Every file scaffold, `.neant` compilation output, Poly Haven download, Blender GLB export, and playtest screenshot is resolved and verified against the configured `--workspace` / `ZEROBLOC_WORKSPACE_ROOT` using `fs.realpathSync`. Path traversal (`..`), UNC network shares, null bytes, and symlinks pointing outside the workspace fail closed.
2. **Localhost-Only Playtest Target**: `zerobloc_audit_game` and `zerobloc_playtest_session` refuse remote origins and non-HTTP protocols, permitting only `localhost` / `127.0.0.1` / `[::1]` dev servers or local directories served on ephemeral loopback ports.
3. **Silent & Ephemeral Headless Chrome**: Automated browser runs always launch in an isolated temporary profile directory with `--headless=new --mute-audio` (never reading your personal Chrome profile or cookies), close cleanly via CDP `Browser.close` in `finally`, and delete the temporary profile directory on exit.
4. **BYOK Optional API Key**: `FAL_KEY` is strictly optional, read only from environment variables, never logged to stdout/stderr, and never written to project files. Free CC0 Poly Haven lookups require zero credentials.

## Reporting a Vulnerability

Please open a private security advisory on GitHub (<https://github.com/GeoffreyKnobloch/zerobloc-mcp/security/advisories/new>) or email `contact@neant.tv` with reproduction steps.

