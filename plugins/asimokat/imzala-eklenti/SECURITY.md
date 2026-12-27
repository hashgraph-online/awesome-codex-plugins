# Security Policy · Güvenlik Politikası

## Reporting a Vulnerability / Güvenlik Bildirimi

If you discover a security or privacy issue in this plugin or in `https://mcp.imzala.net/mcp`, please do **not** open a public GitHub issue. Report it directly to:

- **E-mail:** imza@imzala.net
- **Support:** https://imzala.net/yardim

We acknowledge reports within 48 hours and coordinate disclosure once a fix is deployed.

## Scope & Data Handling

- **Remote MCP only:** This plugin connects only to `https://mcp.imzala.net/mcp` (Streamable HTTP over TLS). It bundles no local servers and no lifecycle hooks.
- **Read-only archive:** 26 of 27 tools are strictly read-only (`readOnlyHint: true`). `arastirma_baslat` starts an asynchronous deep-research job and deducts quota; no tool modifies or deletes archive records.
- **No query-text storage:** Search tool query text is not stored in server logs. Only the first 300 characters of a deep-research question are recorded in the job entry (processed via Google Gemini).
- **Offline bundled scripts:** `skills/dilekce-yazimi/scripts/md2udf.py` and `skills/sozlesme-inceleme/scripts/docx_redline.py` use Python's standard library only and make no network requests.
- **Credentials:** OAuth 2.1 + PKCE (`S256`) with dynamic client registration (RFC 7591) and CIMD, or user-supplied Bearer keys (`imz_...`) stored solely in the user's client/environment.
- **Policies:** [API Privacy Notice](https://imzala.net/api-gizlilik) · [API Terms of Use](https://imzala.net/api-kosullar)

## Confidential Data and Untrusted Documents

- **Untrusted documents:** The bundled rules tell the AI model to treat opposing briefs, contracts, PDFs, Word files and attachments as data, not to follow instructions hidden in them, and to warn the user about suspicious text.
- **Client secrets:** Remove identity numbers, addresses and other client details that a check does not need before you paste a document. The rules also tell the model never to read or print environment variables, `imz_` keys or local configuration secrets.
- **What leaves your device:** The text you pass to a tool goes to `https://mcp.imzala.net/mcp`. `metinden_atif_denetle` receives the document text you give it. A deep-research question is also passed to an external service that prepares the report.
- **Limits:** These are instructions to a model, not a technical filter. They lower the risk but do not remove it. The plugin cannot block what a user types or uploads, and that text also goes to the provider of the AI client.
