# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :---: |
| `main` (`1.4.x`) | Yes |
| Older snapshots | No |

## Reporting a Vulnerability

Please do **not** open a public GitHub issue for security vulnerabilities or unsafe command patterns.

Email **hello@shortscutai.com** with:
- The affected skill folder (`skills/<slug>/SKILL.md`) or manifest file
- A concise description of the issue and minimal reproduction details
- Expected impact or suggested remediation

We will acknowledge receipt within 72 hours and coordinate a fix before public disclosure.

## Operational Scope

- `ai-video-agent-skills` is a documentation and workflow-instruction collection (`skills/*/SKILL.md`) licensed under MIT with zero bundled executable binaries or runtime packages.
- All FFmpeg and media workflows are written to operate non-destructively (preserving untouched source recordings and requiring explicit user confirmation before installing tools or invoking paid APIs).
