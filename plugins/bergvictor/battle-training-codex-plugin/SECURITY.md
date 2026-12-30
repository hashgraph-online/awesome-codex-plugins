# Security Policy

## Reporting a Vulnerability

If you discover a security issue in this plugin package (manifest, skill instructions, or bundled scripts), please open a private security advisory on GitHub or report it via GitHub Issues on `bergvictor/battle-training-codex-plugin` without posting secrets or credentials.

## Security Guarantees

- Connects only to the official `battle.training` Streamable HTTP MCP endpoint (`https://api.battle.training/mcp`).
- Contains zero hardcoded API keys or credentials. Keep `battle.training` Bearer tokens outside git repositories.
- Bundled controller code runs strictly in-memory with zero network, shell, or filesystem access.
