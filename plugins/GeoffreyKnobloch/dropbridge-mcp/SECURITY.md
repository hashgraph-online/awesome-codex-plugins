# Security Policy

## Reporting a Vulnerability

Please report security issues privately to **contact@neant.tv** instead of opening a public issue. We acknowledge reports within 48 hours and coordinate a fix before public disclosure.

## Security Model

- **Allowlisted local roots only** (`DROPBRIDGE_ALLOWED_ROOTS`): every file path is canonicalized with `realpath` and verified to remain inside configured allowlisted directories (blocks path traversal and symlink escapes).
- **Magic-byte MIME and pixel validation**: uploaded assets are validated against magic bytes and optional pixel/aspect-ratio/size guards before touching the browser.
- **Origin allowlisting & audit trail**: supports optional `DROPBRIDGE_ALLOWED_ORIGINS` domain guards and append-only JSONL SHA-256 audit logs (`DROPBRIDGE_AUDIT_LOG`).
- **Zero runtime dependencies**: auditable Node.js 22+ standard-library code over official Chrome DevTools Protocol (CDP).
