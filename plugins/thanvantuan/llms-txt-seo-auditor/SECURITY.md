# Security Policy

## Supported Versions

Only the latest release on the `main` branch receives security updates.

## Reporting a Vulnerability

If you discover a security vulnerability (such as SSRF bypass, unsafe redirect handling, or input validation issue), please open a private security advisory on GitHub at `https://github.com/thanvantuan/llms-txt-seo-auditor/security/advisories/new`. Do not disclose unpatched vulnerabilities in public issues.

## Scope & Guardrails

- Target validation rejects `localhost`, `.local`/`.internal`/`.arpa` hostnames, direct IP literals, private IPv4 ranges, non-HTTP(S) schemes, non-standard ports, and credentials in URLs.
- Redirect hops (`> 3`) are capped and every redirect `Location` target is re-validated before fetching.
