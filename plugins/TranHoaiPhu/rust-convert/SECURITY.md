# Security Policy

## Scope

`rust-convert` performs local static analysis, local test-integrity hashing, and user-directed differential command/HTTP replay. It makes no outbound telemetry calls and requires zero third-party runtime dependencies.

## Handling Sensitive Payloads

When running differential verification against production or customer-derived corpora, pass `--redact` to `rust-convert oracle`. Redacted mode logs only SHA-256 case prefixes, first differing byte offset, payload lengths, and structural trap classes—never raw request inputs or response bodies.

## Reporting a Vulnerability

Please report security issues privately via GitHub Security Advisories on the repository rather than opening a public issue. Include reproduction steps and affected version.
