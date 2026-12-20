# Security Policy

## Scope

`cachescope` operates strictly offline against local JSONL session logs (`~/.claude/projects`, `~/.pi/agent/sessions`, `~/.codex/sessions`). It does not transmit prompts, transcripts, project paths, or telemetry to external services, and both MCP tools (`audit_prompt_cache`, `diagnose_cache_misses`) are read-only.

## Reporting a Vulnerability

If you discover a security vulnerability, please report it privately via [GitHub Security Advisories](https://github.com/TranHoaiPhu/cachescope/security/advisories/new) or email `piotran06@gmail.com`. Please avoid opening a public issue before a fix is available.
