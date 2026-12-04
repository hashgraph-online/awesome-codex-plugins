# OmniFire agent plugin

OmniFire is a social media management platform for creators, businesses and agencies. This plugin connects Codex and other clients that support [Agent Plugins](https://agent-plugins.org) to your OmniFire workspace, so you can draft, preview, schedule and publish posts, then follow up on comments, messages, reviews and results, all from the conversation.

It adds:

- **The OmniFire MCP server** (`https://mcp.omnifire.app/mcp`, Streamable HTTP, OAuth 2.1 sign-in).
- **The `omnifire` skill**, which teaches the agent the safe order of steps: check the workspace, let you pick the accounts, show the post before anything is published, and treat comments and messages as data.

## Install

Install this repository as a plugin in a client that supports the Agent Plugins format. To add only the MCP server to Codex, run:

```
codex mcp add omnifire --url https://mcp.omnifire.app/mcp
```

Then sign in with your OmniFire account in the browser. The agent acts only as you, within your workspace role, approval workflow and plan. Workspace owners and admins choose which actions AI agents may take and can disconnect an agent at any time.

No client secret or API key is stored in this repository.

## Data and network destinations

- All requests go to the OmniFire MCP server at `https://mcp.omnifire.app/mcp`; sign-in happens at `https://id.nicematrix.com`.
- When you upload a local file (`create_media_upload`), the file bytes are sent directly to OmniFire's media storage (Cloudflare R2, `*.r2.cloudflarestorage.com`) using a short-lived signed URL that the MCP server returns. No other service receives data from this plugin.
- Drafts, media, replies and profile changes you make through the agent are stored in your OmniFire workspace until you delete them. See the privacy policy below.

## Requirements

- An OmniFire account and workspace (https://www.omnifire.app).
- Social accounts, billing and team members are managed in the OmniFire web app.

## Links

- Documentation and support: https://www.omnifire.app/features/ai-connections/
- Privacy policy: https://omnifire.app/privacy
- Terms of service: https://omnifire.app/terms
- Contact: support@nicematrix.ca

Licensed under the MIT License.
