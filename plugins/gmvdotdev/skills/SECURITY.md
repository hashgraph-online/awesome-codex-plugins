# Security Policy

## Security Model

All 28 Agent Skills in `gmvdotdev/skills` are designed to be strictly read-only on live merchant store data:

- **No store mutations:** Store Ops skills consume exported or read-only CSV/JSON inputs and generate local HTML/JSON/CSV/Liquid review artifacts without modifying live storefront, order, or customer records.
- **No embedded credentials:** No API keys, OAuth tokens, or secrets are stored in this repository. Optional image/video skills use user-supplied environment variables only when explicitly invoked outside `--dry-run` mode.
- **De-identified fixtures:** All sample datasets in this repository are synthetic and contain no real customer PII.

## Supported Versions

Security fixes are applied to the latest release on the `main` branch.

| Version | Supported |
| --- | --- |
| `1.1.x` (`main`) | Yes |
| `< 1.1.0` | No |

## Reporting a Vulnerability

Please do not open public GitHub issues for undisclosed security vulnerabilities.

Instead, report vulnerabilities privately through [GitHub Security Advisories](https://github.com/gmvdotdev/skills/security/advisories/new) or email `security@gmv.dev` with:

- The affected skill slug or file path
- Minimal reproduction steps or proof of concept
- Impact assessment and any suggested remediation

We acknowledge reports within 48 hours and aim to publish verified fixes within 7 days.
