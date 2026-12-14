# Perform Action Toolkit

The `toolkit` Codex plugin contains Perform. Invoke `$toolkit:perform` to discover reusable actions, select an exact variant, bind required variables, and execute the displayed workflow through Codex.

Perform requires stable Codex CLI 0.137.0+ and Python 3.6+ using only the standard library. Git is an optional repository-discovery aid with a marker-walk fallback. It supports Ubuntu 18.04+ and macOS 14+; native Windows and WSL are not supported.

The plugin has no hosted service, authentication flow, telemetry collector, or external data store. Selected action definitions and the active Codex permissions govern file, tool, and network behavior. The separately installed `codex-perform` Python companion is optional and is not included in this plugin package.

- [Complete Perform guide](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/skills/codex_perform.md)
- [Installation](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/docs/plugins/installation.md)
- [Privacy](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/PRIVACY.md)
- [Terms](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/TERMS.md)
- [Security](https://github.com/pallgeuer/la-dev-codex-plugins/blob/main/SECURITY.md)
- [Support](https://github.com/pallgeuer/la-dev-codex-plugins/issues)
