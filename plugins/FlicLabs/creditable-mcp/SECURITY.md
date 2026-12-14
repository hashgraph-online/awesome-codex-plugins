# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in Creditable (`https://creditable.vc/mcp`) or this repository's plugin/skill manifests, please report it responsibly instead of opening a public issue:

- **Email:** [hello@creditable.vc](mailto:hello@creditable.vc) (subject line: `[SECURITY] creditable-mcp`)
- **GitHub Security Advisories:** Use the private vulnerability reporting flow in this repository's Security tab (`https://github.com/FlicLabs/creditable-mcp/security/advisories`).

Please include reproduction steps, affected endpoint or file path, and potential impact. We acknowledge reports within 48 hours and coordinate disclosure once a fix is verified.

## Local research

[Local research](research/README.md) uses stdio and an included public snapshot. Its four read-only tools cannot send applications, contact an investor, upload a deck or redeem benefits. Keep queries to public names and topics. The MCP host or model provider can retain input and results. Confirm current terms with the source independently. The optional maintainer refresh command reads public data from creditable.vc and never runs as part of a search.

## Security Architecture

- [Creditable Discovery](https://creditable.vc/agents#discovery) is read-only. It processes inputs and results for the duration of the request. Keyed in-memory rate counters expire after one minute. Hosting runtime logs are retained for one day. These periods apply only to the [Discovery endpoint](https://creditable.vc/agents#discovery-privacy). Separate applications go to a private review queue.
- **Declarative remote MCP manifests:** This repository publishes declarative manifests (`server.json`, `.mcp.json`, `mcp.json`, plugin manifests, and Markdown Agent Skills) pointing to `https://creditable.vc/mcp`.
- **Zero-auth public MCP endpoint:** Read and tool calls on this endpoint do not require an API key or account credentials.
- **Data use** — Public route searches and program lookups require no applicant data. Remote validation transmits the provided details to Creditable without saving an application. An explicitly confirmed submission is stored privately for application review and follow-up. Authorized reviewers can see the details and any materials. There is no public applicant directory.
- **Optional introductions** — Each person submits separately. Group and referral codes help reviewers connect applications. Sharing an invitation does not grant access to a peer’s answers or decision. Only include interests the applicant requests.
- **Applicant requests** — Keep the reference private. Contact [jack@creditable.vc](mailto:jack@creditable.vc) with the reference for corrections, access, deletion or to stop follow-up. See the [application notice](https://creditable.vc/apply#application-privacy).
