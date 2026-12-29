# Security Policy

## Supported Versions

Security updates and fixes apply to the latest release on the `main` branch of `lukeckprobierts/hemmingway-skills`.

| Version | Supported |
| --- | --- |
| `main` (latest) | Yes |
| Older snapshots | No |

## Reporting a Vulnerability

Please report suspected security vulnerabilities privately by emailing **founder@hemmingway.io** with:

- A clear description of the issue and affected file(s)
- Steps to reproduce or proof-of-concept details
- Potential impact and any suggested remediation

Please do **not** open a public GitHub issue for security vulnerabilities.

## Response Timeline

- **Acknowledgment**: Within 48 hours of receipt
- **Triage & Initial Assessment**: Within 5 business days
- **Remediation & Disclosure**: Coordinated fix and release as quickly as possible based on severity

## Scope & Credential Handling

- `use-hemmingway` reads the Hemmingway API key from `HEMMINGWAY_API_KEY` or `~/.config/hemmingway/api_key` (user-only permissions) and sends requests only to `hemmingway.io` endpoints.
- Never commit API keys, tokens, or credentials to repositories, issues, or pull requests.
