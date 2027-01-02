# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| 0.1.x | Yes |

## Architecture and Network Scope

`the-eye-citation-mcp` runs locally over stdio using only the Python 3.9+ standard library (`urllib.request`, `json`, `re`). It requires no API keys, stores no credentials, executes no shell subprocesses, and sends read-only HTTPS GET requests only to the public Crossref (`https://api.crossref.org`) and OpenAlex (`https://api.openalex.org`) metadata APIs.

## Reporting a Vulnerability

Please open a private security advisory on GitHub (`https://github.com/lewis-hue/the-eye-citation-mcp/security/advisories/new`) or open an issue tagged `[security]`. We aim to acknowledge reports within 48 hours and publish a fix for confirmed issues within 7 days.
