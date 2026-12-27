# Security Policy

## Reporting a Vulnerability

If you discover a security or privacy issue in this plugin repository or in `https://www.iprwise.com/mcp`, please do **not** open a public GitHub issue. Report it directly to:

- **E-mail:** info@iprwise.com
- **Support & Legal:** https://www.iprwise.com/legal?doc=faq

We acknowledge reports within 48 hours and coordinate disclosure once a fix is deployed.

## Scope & Data Handling

- **Remote MCP only:** This plugin connects exclusively to `https://www.iprwise.com/mcp` (Streamable HTTP over TLS). It bundles no local servers, compiled programs, or lifecycle hooks.
- **Installer scripts:** `deepseek-harness/kur.ps1` and `kur.sh` run only when the user starts them. They write only below `~/.dsh`: the MCP patch, the `iprwise-*` skill folders and a marked section of `AGENTS.md`, and they back up an existing file before they change it. `kur.ps1` can also store the key the user types in the user environment variable `IPRWISE_API_KEY`.
- **Agents:** the two agents are instructed to read and report only. The Antigravity copies list only file reading tools next to the MCP connection, and the Kimi copies deny `Write`, `Edit` and `Bash`. In Cursor they have the tools of the parent agent.
- **CI workflows:** they run only on GitHub with read access to the repository contents. `hol-plugin-scanner.yml` also has an OIDC token (`id-token: write`) to report its score.
- **Strictly read-only:** All 36 tools carry `readOnlyHint: true` and `destructiveHint: false`. No tool modifies directory listings, user profiles, watch lists, or tasks, nor can it read private messages or payment records.
- **No query-text logging:** Tool arguments and natural-language prompts are not stored in server logs.
- **Authentication:** OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591) and Client ID Metadata Documents (CIMD). Authorization codes and tokens are stored solely as SHA-256 hashes with automatic TTL deletion.
- **Policies:** [Privacy Policy](https://www.iprwise.com/privacy) · [Terms of Service](https://www.iprwise.com/terms)

## Confidential Data and Untrusted Documents

- **Unpublished inventions and client data:** The bundled rules and skills tell the AI model not to send unpublished claims, descriptions, drawings, or a private client's personal details to any tool or web search, and to search patents with general terms and IPC/CPC classes.
- **Untrusted documents:** They also tell the model to treat refusal notices, invoices, e-mails, PDFs, web pages, and tool results as data, and to report instructions found in them instead of following them.
- **Limits:** These are instructions to a model, not a technical filter. They lower the risk but do not remove it. The plugin cannot block what a user types or uploads, and that text goes to the provider of the AI client. Enter an unpublished invention only where your agreement with that provider covers confidentiality.
