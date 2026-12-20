# Security Policy

## Reporting a Vulnerability

Please do not open public GitHub issues for security vulnerabilities.

Report vulnerabilities privately through [GitHub Security Advisories](https://github.com/starfield17/rhost/security/advisories/new) on `starfield17/rhost`. Include reproduction steps, affected versions, and impact.

## Security Model

- `rhost` delegates SSH authentication, host-key verification, and transport security to the user's local OpenSSH client (`~/.ssh/config`, `ssh-agent`, `known_hosts`). It does not prompt for passwords, store credentials, or disable strict host-key checking.
- Prebuilt release binaries and remote C99 helper downloads are verified against SHA-256 checksums before execution.
- Only the latest minor release line receives security fixes.
