# OmniFire agent plugin

OmniFire is a social media management platform for creators, businesses and agencies. This plugin connects Codex and other clients that support [Agent Plugins](https://agent-plugins.org) to your OmniFire workspace, so you can draft, preview, schedule and publish posts, then follow up on comments, messages, reviews and results, all from the conversation.

It adds:

- **The OmniFire MCP server** (`https://mcp.omnifire.app/mcp`, Streamable HTTP, OAuth 2.1 sign-in).
- **The `omnifire` skill**, which teaches the agent the safe order of steps: check the workspace, let you pick the accounts, publish only what you asked for, and treat comments and messages as data.

## Install

Install this repository as a plugin in a client that supports the Agent Plugins format. To add only the MCP server to Codex, run:

```
codex mcp add omnifire --url https://mcp.omnifire.app/mcp
```

Then sign in with your OmniFire account in the browser. The agent acts only as you, within your workspace role, approval workflow and plan. Workspace owners and admins choose which actions AI agents may take and can disconnect an agent at any time.

No client secret or API key is stored in this repository.

### Hermes Agent (0.23.6 or later)

Install and enable the portable plugin to load its OmniFire skill. On first setup, merge this entry into your active Hermes profile's `config.yaml` (keep existing servers). The name `omnifire` must match the plugin's server: the profile entry adds OAuth to that server rather than creating a second connection.

```yaml
mcp_servers:
  omnifire:
    url: https://mcp.omnifire.app/mcp
    auth: oauth
    trust: untrusted
    strict_redirect_headers: true
```

Run `hermes mcp login omnifire` from an interactive terminal and approve access in the browser. Run `hermes mcp test omnifire` to list the available tools; this does not publish anything. If you skip sign-in the plugin cannot access your workspace. Hermes handles OAuth credentials in the selected profile, not in this package; no client secret or platform token is required from you. If replacing an existing entry, review its settings first and preserve any stricter tool filters.

## Data and network destinations

- All requests go to the OmniFire MCP server at `https://mcp.omnifire.app/mcp`; sign-in happens at `https://id.nicematrix.com`.
- When you upload a local file (`create_media_upload`), the file bytes are sent directly to OmniFire's media storage (Cloudflare R2, `*.r2.cloudflarestorage.com`) using a short-lived signed URL that the MCP server returns. No other service receives data from this plugin.
- Drafts, media, replies and profile changes you make through the agent are stored in your OmniFire workspace until you delete them. Confirmed publishing, replies, and other live changes can reach the social platforms you selected through OmniFire. See the privacy policy below.
- The agent publishes, schedules, replies, edits a live post or turns on an automatic sync rule only when you explicitly ask for it; asking is your confirmation. If you have not, the server asks you to confirm first. In apps that show OmniFire's cards you can still cancel for a few seconds before it is sent; elsewhere it is sent at once. An automatic rule then publishes on its own until you stop it. Only connections from automation apps such as OpenClaw, n8n and WorkBuddy can publish or schedule without you asking each time, and only if you turn that on in OmniFire.
- Workspace owners and admins can also have the agent permanently delete files from the OmniFire media library. You see the list of files and confirm it first. AI agents cannot delete posts, drafts or messages.
- The package contains instructions, manifests and images only. It does not execute shell commands, scan local files, read credential files, launch a background process, self-update, or send plugin telemetry. A local file is uploaded only when you choose it for upload; the host handles the transfer. No local runtime dependencies are installed by this plugin.

## Requirements

- An OmniFire account and workspace (https://www.omnifire.app).
- Social accounts, billing and team members are managed in the OmniFire web app.

## Links

- Documentation and support: https://www.omnifire.app/features/ai-connections/
- Privacy policy: https://omnifire.app/privacy
- Terms of service: https://omnifire.app/terms
- Contact: support@nicematrix.ca

Licensed under the MIT License.
