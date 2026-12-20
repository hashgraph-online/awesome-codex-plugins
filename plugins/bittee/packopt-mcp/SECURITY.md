# Security Policy

## Supported Versions

This repository publishes the manifest, Agent Plugin configuration, and documentation for the hosted PackOpt Streamable HTTP MCP server (`https://packopt.xyz/mcp`).

| Version | Supported |
| --- | --- |
| 2.3.x | Yes |

## Security Posture

- **Stateless & read-only:** All 8 MCP tools perform deterministic mathematical and geometric optimization (3D bin-packing, dimensional-weight rating, Ti-Hi palletizing, and EU PPWR Article 24 empty-space auditing). No tool executes local code, reads local files, or mutates external carrier or store accounts.
- **No required credentials on free tier:** Interactive and low-volume tool calls work without API keys or cookies. Optional commercial keys use a standard `Authorization: Bearer <token>` header.
- **Data minimization:** Send only item dimensions, weights, box catalogs, and region codes. Do not embed customer PII, street addresses, or secrets in SKU names or order identifiers.

## Reporting a Vulnerability

Please report security issues privately by emailing **support@packopt.xyz** with reproduction steps and impact details. We acknowledge reports within 48 hours and coordinate disclosure once a fix is verified in production.
