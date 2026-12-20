# Security Policy

## Reporting a Vulnerability

DomainSense (`https://domainsense.org`) is operated by Starter Studio, Inc.

If you discover a security issue in the DomainSense MCP server (`https://domainsense.org/mcp`), REST APIs, Stripe checkout verification flow, or plugin manifests in this repository, please email **jack@domainsense.org** with:

- Affected endpoint or file path
- Minimal reproduction steps or request/response sample
- Potential impact

Please do not open a public GitHub issue for unpatched security vulnerabilities. We acknowledge reports within 2 business days and coordinate responsible disclosure.

## Scope Notes

- Public read-only domain intelligence tools require zero authentication and return strictly public IANA RDAP, Cloudflare DNS-over-HTTPS, and bounded HTTPS records.
- Payment cards are handled exclusively by Stripe Checkout; DomainSense servers never process or store payment card numbers.
