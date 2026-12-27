# Security Policy

## Supported Versions

| Version | Supported |
| :--- | :---: |
| `0.4.x` | Yes |
| `< 0.4.0` | No |

## Reporting a Vulnerability

Please do **not** open a public GitHub issue for security vulnerabilities.

Email **hello@shortscutai.com** with:
- A concise description of the issue and affected tool or script
- Steps to reproduce (minimal local command or sample input)
- Expected impact

We will acknowledge receipt within 72 hours and work with you on a fix before public disclosure.

## Operational Scope

- `jepa-video-keyframe-mcp` runs locally over `stdio` with zero npm runtime dependencies and requires no API keys or network access for default `fast-patch` operation.
- Video exports are non-destructive (`-n`) and never overwrite existing source files.
