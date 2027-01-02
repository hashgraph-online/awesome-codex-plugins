# Security Policy

## Supported Versions

Security fixes are applied to the latest minor release on `main`:

| Version | Supported |
| ------- | --------- |
| 0.6.x   | Yes       |
| < 0.6.0 | No        |

## Security Design

- **No network or API keys required by the skill**: The bundled `thinkshift` skill (`SKILL.md`) coordinates only native host subagent tools and explicitly forbids spawning nested CLIs, contacting external providers, calling MCP servers, or requesting credentials.
- **Data-only isolation**: Candidate documents and subagent replies are treated strictly as untrusted data and cannot expand coordinator permissions or spawn additional child agents.
- **No secrets in repository**: No API keys, tokens, or credentials are stored or required anywhere in this repository.

## Reporting a Vulnerability

Please **do not** report security vulnerabilities through public GitHub issues.

Instead, report vulnerabilities privately via GitHub Security Advisories:

- https://github.com/zh683/thinkshift/security/advisories/new

Please include:
1. A clear description of the vulnerability and affected file(s) or command(s).
2. Steps to reproduce or a minimal proof of concept.
3. Expected impact and any suggested remediation.

We aim to acknowledge reports within 48 hours and provide a fix or mitigation plan within 7 days.
