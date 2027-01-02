# Security Policy

## Reporting a vulnerability

Email **hi@agentiqa.com** with the subject line `Security: agentiqa-plugin`.
Please don't open a public issue for a security problem.

Include what you found, the affected file or package and version, and the steps to reproduce it.

## Supported versions

Security fixes go into the latest published version only. Older versions don't get fixes; update to the latest.

| Package | Latest version |
| --- | --- |
| Claude Code plugin (`.claude-plugin/plugin.json`) | 0.11.2 |
| Codex plugin (`.codex-plugin/plugin.json`) | 0.2.2 |
| Cursor plugin (`.cursor-plugin/plugin.json`) | 0.2.2 |
| Antigravity plugin (`.antigravity-plugin/plugin.json`) | 0.2.2 |
| VS Code extension (`vscode/package.json`) | 0.2.2 |

The plugin runs the `agentiqa` CLI from npm. Report CLI issues to the same address.
