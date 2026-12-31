# Security Policy

## Scope & Research Preview Notice

`maraca` and [maraca.dev](https://maraca.dev) are unofficial community projects (not affiliated with Anthropic) built around upstream Rattle and AnTT, which are unaudited research previews. Do not use `maraca`, `maraca.dev`, or Rattle/AnTT in production or to verify untrusted code.

## Supported Versions

Security fixes are released on the latest `0.1.x` tag (currently `v0.1.32`).

| Version | Supported |
| ------- | --------- |
| Latest `0.1.x` | Yes |
| Older `0.1.x` | Please upgrade (`brew upgrade maraca` or re-run `install.sh` / `install.ps1`) |

## Reporting a Vulnerability

Please report security issues privately rather than opening a public GitHub issue:

- Use [GitHub Private Vulnerability Reporting](https://github.com/apenugon/maraca/security/advisories/new) on `apenugon/maraca`.
- Include reproduction steps, affected CLI version (`maraca --version`), OS/architecture, and any relevant proof/sandbox or MCP details.

We aim to acknowledge reports within 48 hours and publish coordinated fixes plus OSV 1.6.0 advisories on `https://maraca.dev/#/advisories` when a registry package is affected.
