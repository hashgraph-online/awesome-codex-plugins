# Security policy

## Reporting a vulnerability

Please email hello@scrapingrabbit.com with "Security" in the subject. Include the plugin version (in `.claude-plugin/plugin.json` or `.codex-plugin/plugin.json`), steps to reproduce, and what an attacker could do.

Please do not open a public GitHub issue for a security problem. We will tell you when a fix is released.

## Supported versions

Only the latest version on the default branch gets fixes. The plugin starts one exact version of the MCP server (`npx -y scrapingrabbit-mcp@<version>`), so a new server release cannot change what runs on your machine until you update the plugin. Server fixes reach you with a plugin update. Server issues can also be reported in [scrapingrabbit-mcp](https://github.com/scrapingrabbit/scrapingrabbit-mcp/blob/main/SECURITY.md).

## How the plugin handles your key

- This repository holds no keys or secrets.
- Claude Code asks for the API key when you enable the plugin and keeps it in its secure storage. Codex passes `SCRAPINGRABBIT_API_KEY` from your environment to the server.
- The MCP server sends the key only to `api.scrapingrabbit.com` over HTTPS, never in logs, error messages or request URLs.
- Every tool is read-only: it fetches public data and changes nothing on your machine or account.
