# Content Distributor plugin

Connect your AI agent to **Content Distributor by ZHITONG** (https://app.xingyuzhitong.com) so it can draft, publish, and schedule posts to your own social accounts: TikTok, Instagram, Facebook, Threads, X, LinkedIn, Pinterest, Bluesky, Mastodon, Tumblr, and Telegram. Everything goes through each platform's official API.

## What you get

- A remote MCP server (`https://app.xingyuzhitong.com/api/agent/mcp`) with tools for accounts, account groups, media upload, drafts, publishing and scheduling, publish status and alerts, analytics, and comment and DM replies.
- A `social-publishing` skill that teaches the agent the safe workflow: draft first, show you exactly what will be posted, and publish only after you confirm.

## Setup

Claude Code:

```
/plugin install content-distributor --marketplace HUHANWEN09/zhitong-agent-plugins
```

Codex: `codex plugin marketplace add HUHANWEN09/zhitong-agent-plugins`, then install Content Distributor from the Plugins directory.

1. Install the plugin. The first time a tool is used, your client opens a browser window to sign in with your ZHITONG account and approve the permissions you want to grant (publishing and comment/DM replies are optional).
2. Connect your social accounts in Content Distributor, or ask the agent for a connection link.

## Privacy and safety

Content Distributor never sees your social media passwords. Your agent receives a short-lived token scoped to the permissions you approved; you can revoke it at any time. Privacy policy: https://app.xingyuzhitong.com/privacy. Terms: https://app.xingyuzhitong.com/terms.

## Support

See https://app.xingyuzhitong.com/support or email huhuwen09@gmail.com.

Content Distributor is operated by Hanwen Hu, an individual developer (200 Spectrum Center Dr, Irvine, CA 92618, USA), under the ZHITONG brand.
