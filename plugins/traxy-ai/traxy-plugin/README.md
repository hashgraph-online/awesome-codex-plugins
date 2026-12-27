# traxy

Skills and the MCP connector for traxy. One package works with Claude Code, Cursor, Grok Bot, Codex, and ChatGPT.

The MCP server is `https://api.traxy.ai/api/v1/mcp`. Sign-in is OAuth, using the metadata the server publishes. This package has no API key, no client secret, and no request headers.

Seven skills are included:

- `skills/traxy-outbound` runs outreach: audience, campaign draft, messages, replies, and results.
- `skills/traxy-client-report` builds a client report from traxy data.
- `skills/traxy-account` audits the account each week: ideal customer and sender connection limits.
- `skills/traxy-lead-flow` checks each day that lead volume is on pace for the day's target.
- `skills/traxy-creators` finds creators to track and drops ones that produce no leads.
- `skills/traxy-leads` keeps lead lists tidy: duplicates, bad fits, and lists.
- `skills/traxy-workspace` covers the team, billing, and integrations.

The version of this package matches the outbound skill (`1.6.28`).

## Claude Code

The marketplace file is `.claude-plugin/marketplace.json`. Its plugin source is `./claude`, so this installs the Claude directory folder:

```text
/plugin marketplace add traxy-ai/traxy-plugin
```

The same addition from the shell, as documented for Claude Code:

```bash
claude plugin marketplace add traxy-ai/traxy-plugin
```

Install the plugin id `traxy@traxy`. For a Claude plugin directory submission, submit the `claude/` subfolder, not the repository root. That folder is version 0.2.1, the same version as `chatgpt/`, with the same four skills. It holds `.claude-plugin/plugin.json`, the icon, Markdown skills, a README, and the license. The MCP server is inline in that plugin file (`type` `http`, `https://api.traxy.ai/api/v1/mcp/claude`), with no headers and no `network` field. The root `.mcp.json` stays on `https://api.traxy.ai/api/v1/mcp` for a checkout of the whole package. Cursor, Grok Bot, and Codex keep using the root layout.

## Cursor and Grok Bot

Both clients document the same plugin file, `.cursor-plugin/plugin.json`, plus `skills/` and an MCP server entry. This package sets `skills` to `./skills/` and `mcpServers.traxy.url` to the server above, with no headers. The logo is `assets/logo.png`.

Listing on the marketplace is a submission of this public repository:

- Cursor: https://cursor.com/marketplace/publish
- Grok, Grok Bot, and Cursor: https://grok.com/marketplace/submit-a-plugin

A root `plugin.json` is also included, in the Agent Plugins format those clients load.

## Codex

The portable package is the root `plugin.json` (Agent Plugins schema, with OpenAI presentation under `extensions.com.openai`) and `mcp.json`. Skills are in `skills/`. There is no `.codex-plugin/plugin.json`: OpenAI's packaging docs say an `extensions.com.openai` object replaces that file rather than merging with it.

To connect the MCP server without a plugin install, add this to `~/.codex/config.toml` (or a project `.codex/config.toml` in a trusted project). These are the documented remote-server fields. OAuth is the client's default. Do not add a bearer token or a client secret.

```toml
[mcp_servers.traxy]
url = "https://api.traxy.ai/api/v1/mcp"
```

`codex plugin marketplace add` loads a marketplace described by `.agents/plugins/marketplace.json`. This repository does not include that file. The documented local path is relative to the `.agents/plugins` directory and must stay inside it, so it cannot point at this repository's root. Use the config block above, or install this directory as a portable plugin where your client accepts a `plugin.json` folder.

## ChatGPT

The ChatGPT submission is the `chatgpt/` folder, not this repository root. That folder is its own portable plugin (`plugin.json` with `extensions.com.openai`, `mcp.json`, and `skills/`) at version 0.2.1. Its MCP server is:

```text
https://api.traxy.ai/api/v1/mcp/chatgpt
```

Sign-in is OAuth. The listing is for research and campaigns on imported lists. Every message needs your approval, and campaigns launch in the traxy app. Skills in that folder are the account, imported lists, the workspace, and the client report. Cursor, Grok Bot, and Codex keep using this repository root and `https://api.traxy.ai/api/v1/mcp`.

ChatGPT's docs for a custom connector are [Connect and test your plugin](https://developers.openai.com/plugins/deploy/connect-chatgpt) and [Add a custom MCP server](https://developers.openai.com/api/docs/guides/custom-mcp-server). This repository does not submit itself to OpenAI.

## Sign-in

The server is OAuth only. Clients discover the authorization server from the MCP metadata and register with dynamic client registration. Nothing in this repository is a credential.

traxy accepts these callbacks without an extra allowlist entry:

- Claude on the web: `https://claude.ai/api/mcp/auth_callback` and `https://claude.com/api/mcp/auth_callback`
- ChatGPT, the stable redirect: `https://chatgpt.com/connector_platform_oauth_redirect`
- ChatGPT, a per-connection callback: origin exactly `https://chatgpt.com` and a path of `/connector/oauth` or `/connector/oauth/<rest>` (no query, no fragment, no other host)
- Grok Bot, from the shared Cursor/Grok OAuth client: `https://grok.com/connectors-oauth-exchange-code/` (exact, including the final slash)
- Cursor: `cursor://anysphere.cursor-mcp/oauth/callback`, `https://www.cursor.com/agents/mcp/oauth/callback` and `https://www.cursor.com/bot/mcp/oauth/callback`
- Zapier Public Directory app 253651: `https://zapier.com/dashboard/auth/oauth/return/App253651CLIAPI/` (exact, including the final slash)
- A loopback redirect on `localhost` or `127.0.0.1` with an explicit port (Claude Code, Codex, and the Cursor desktop app use this shape)

If sign-in stops with a redirect error, the client used a callback traxy has not allowed yet. Another https origin can be added with `CUSTOMER_MCP_OAUTH_ALLOWED_REDIRECT_ORIGINS`. That list is extra: the callbacks above do not need an entry.

## Docs and support

Documentation is at https://docs.traxy.ai. Email support@traxy.ai, or use the contact form at https://traxy.ai/contact.

The client-report skill uses Playwright or a browser to read a site's branding and to render the report PDF.
