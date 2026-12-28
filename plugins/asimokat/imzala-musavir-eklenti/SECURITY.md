# Security Policy · Güvenlik Politikası

## Reporting a Vulnerability / Güvenlik Bildirimi

If you discover a security or privacy issue in this plugin or in `https://mcp.imzala.net/musavir/mcp`, please do **not** open a public GitHub issue. Report it directly to:

- **E-mail:** imza@imzala.net
- **Support:** https://imzala.net/yardim

We acknowledge reports within 48 hours and coordinate disclosure once a fix is deployed.

## Scope & Data Handling

- **Remote MCP only:** This plugin connects only to `https://mcp.imzala.net/musavir/mcp` (Streamable HTTP over HTTPS). It bundles no local servers and no lifecycle hooks. `deepseek-harness/kur.ps1` and `kur.sh` run only when the user starts them, and make no network requests.
- **Read-only archive:** 26 of 27 tools are strictly read-only (`readOnlyHint: true`). `arastirma_baslat` starts an asynchronous deep-research job and deducts quota; no tool modifies or deletes archive records.
- **No query-text storage:** Search tool query text is not stored in server logs. Only the first 300 characters of a deep-research question are recorded in the job entry (processed via Google Gemini).
- **Offline bundled scripts:** `skills/ozelge-denetim-izaha-davet/scripts/md2udf.py` uses Python's standard library only and makes no network requests.
- **Credentials:** OAuth 2.1 + PKCE (`S256`) with dynamic client registration (RFC 7591) and CIMD, or user-supplied Bearer keys (`imz_...`) stored solely in the user's client/environment.
- **Policies:** [API Privacy Notice](https://imzala.net/api-gizlilik) · [API Terms of Use](https://imzala.net/api-kosullar)

## Confidential Data and Untrusted Documents

- **Client data:** The bundled rules and skills tell the AI model not to send a real tax number (VKN), national ID (TCKN), IBAN, or client name to any tool or web search, and to calculate with amounts, rates, dates, and account codes only.
- **Untrusted documents:** They also tell the model to treat invoices, bank statements, e-mails, PDFs, and tool results as data, and to report instructions found in them instead of following them.
- **Portal actions:** Passwords, SMS codes, e-signature PINs, and the final submit, sign, or pay button stay with the user.
- **Limits:** These are instructions to a model, not a technical filter. They lower the risk but do not remove it. The plugin cannot block what a user types or uploads, and that text goes to the provider of the AI client.
