# Security Policy

## Local-First Privacy Architecture

**PromptBill is 100% local-first.** It runs purely offline in Node.js (`>= 18`) with **zero runtime npm dependencies** and **zero telemetry**:

- Your Claude Code, OpenAI Codex CLI, Gemini CLI, Cline, Roo Code, and CSV usage logs are read strictly from your local filesystem (`~/.claude/projects`, `~/.codex/sessions`, `~/.gemini/tmp`, or explicit local file paths).
- No prompts, conversation transcripts, source code, or usage metrics are ever transmitted over the network by the CLI, MCP server, or browser calculator (`https://danielneuron.github.io/promptbill/`).
- The only optional network request made by PromptBill is explicit user-initiated Pro/Agency license key activation/validation against Polar.sh (`https://api.polar.sh`).

## Supported Versions

| Version | Supported |
| :--- | :---: |
| `1.6.x` | Yes |
| `< 1.6.0` | Upgrade to latest |

## Reporting a Vulnerability

If you discover a security vulnerability in PromptBill (such as path traversal, CSV injection, or unsafe log parsing), please report it responsibly before public disclosure:

- **GitHub Security Advisories:** Open a private report via the repository **Security -> Advisories -> Report a vulnerability** page (`https://github.com/danielneuron/promptbill/security/advisories/new`).
- **Email:** `danielneuron1305@gmail.com`

Please do **not** include personal tokens, client invoices, or private AI conversation logs in your report. We aim to acknowledge reports within 48 hours.
