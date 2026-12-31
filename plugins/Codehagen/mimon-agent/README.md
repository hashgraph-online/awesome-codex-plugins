# Mimon for AI agents

Mimon runs coordinated Creator launches for software on X. This plugin connects your agent to Mimon's hosted MCP server, so it can:

- show a Brand its launches, the Creators who posted and what the posts brought
- start a launch for a Brand, and set its launch post once it is on X
- show a Creator their offers, posts and earnings
- hand in a Creator's post link, and say they're interested in a new launch

It never writes a Creator's post: every post is the Creator's own words. It never moves money, accepts an offer or posts to X.

## What it can do in your name

Most tools only read. These change something in Mimon, for the signed-in person only, and your agent asks before each one:

| Who | Tool | What it does |
| --- | --- | --- |
| Brand | `create_launch` | Creates a new launch, unpaid. Nothing is charged: you pay for it yourself in your Mimon workspace. |
| Brand | `set_launch_post` | Saves which post on X is your launch post. Mimon then emails the Creators who said yes that the launch is live. |
| Creator | `hand_in_post` | Hands in the link to the post you wrote on X, so Mimon can check it. |
| Creator | `say_interested` | Tells Mimon you're interested in a new launch, or takes it back. |
| Mimon staff | `create_launch_for_brand` | Creates a launch for a Brand and returns its payment link. |
| Mimon staff | `add_creator_to_launch` | Offers a Creator a place on a launch at a price, and returns the offer link staff send them. |
| Mimon staff | `record_past_launch` | Records a launch that already happened, with its posts and what the Creators were paid outside Mimon. Nothing is charged, paid or emailed. |
| Mimon staff | `update_launch` | Changes a launch's title, day, budget, brief and similar details. Overwrites the old values. |
| Mimon staff | `delete_launch` | Deletes a launch for good, only if no money has moved on it. |

Staff tools are only offered to Mimon staff accounts; Brands and Creators never see them. No tool pays anyone, changes who has access, or posts to X.

Requires a Mimon account ([getmimon.com](https://getmimon.com)).
## Install

| Agent | How |
| --- | --- |
| Claude Code | `/plugin install mimon --marketplace Codehagen/mimon-agent` |
| Cursor | Settings → MCP → add `https://getmimon.com/api/mcp` (a Marketplace listing is on its way) |
| Grok Build | `grok plugin marketplace add Codehagen/mimon-agent`, then `grok plugin install mimon` |
| Gemini CLI | `gemini extensions install https://github.com/Codehagen/mimon-agent` |
| Hermes Agent | See [Hermes Agent](#hermes-agent) below |
| Claude and ChatGPT | Add `https://getmimon.com/api/mcp` as a custom connector |

Any other MCP client can use the server directly:

```json
{
  "mcpServers": {
    "mimon": { "url": "https://getmimon.com/api/mcp" }
  }
}
```

## Hermes Agent

Hermes does not start OAuth by itself for a remote server in a plugin package, so add the server to `config.yaml` and sign in once:

1. Install and enable the plugin (skill and server settings):

   ```bash
   hermes plugins install mimon
   hermes plugins enable mimon
   ```

2. Add the server to `~/.hermes/config.yaml`:

   ```yaml
   mcp_servers:
     mimon:
       url: https://getmimon.com/api/mcp
       auth: oauth
       trust: untrusted
   ```

3. Sign in:

   ```bash
   hermes mcp login mimon
   ```

   A browser opens to Mimon's consent page. Without this step every tool call returns 401.

## What is in this repository

| Path | What |
| --- | --- |
| `mcp.json`, `plugin.json` | Agent Plugins v1 package (Hermes, Cursor) |
| `.cursor-plugin/` | Cursor Marketplace and Grok Bot |
| `.claude-plugin/` | Claude Code marketplace (the plugin is in `claude/`) |
| `claude/` | Claude plugin, as listed in the Claude directory |
| `.grok-plugin/` | Grok Build plugin and marketplace |
| `gemini-extension.json` | Gemini CLI extension |
| `skills/mimon/` | What Mimon does, its hard rules and three prompts to try |
| `assets/logo.png` | Mimon's icon, 512 px |
| `cli/` | `getmimon`, a separate terminal app: watch a simulated launch day and get a link to plan it. No plugin installs or runs it |

The plugin has no local code. Every tool call goes to Mimon's hosted server at `https://getmimon.com/api/mcp`.

## What the plugin does on your machine and network

- No local code, no shell commands and no background processes. Every tool call goes over HTTPS to `https://getmimon.com/api/mcp`.
- Sign-in is OAuth in the browser (in Hermes, after `hermes mcp login mimon`). Your agent stores the access and refresh token the way it stores any MCP sign-in; the plugin never reads tokens or files itself.
- Write tools are listed under [What it can do in your name](#what-it-can-do-in-your-name). Only Mimon staff can change or delete a launch. No tool moves money or posts to X.
- Each write takes a `requestId`: the same id again returns the first result instead of doing it twice.
- 60 tool calls a minute per person; Brands and Creators 500 a day.
- In Hermes the server is marked `untrusted`, so Hermes asks before each tool call until you choose to allow it.
- No telemetry beyond the requests the tools make.

## Sign-in

OAuth 2.1 with PKCE. Claude, ChatGPT, Cursor, Grok and Gemini CLI open a browser to sign in the first time the agent calls Mimon. Hermes needs the login step above (`hermes mcp login mimon`). On the consent page you Allow or Deny; the agent then acts as you, with what your account may do. Access renews every ten minutes while in use; unused for 30 days, it has to connect again. Remove the connection under Settings → Connected apps on getmimon.com.

## Links

- Documentation: https://getmimon.com/agents
- Privacy: https://getmimon.com/privacy
- Terms: https://getmimon.com/terms
- Support: hello@getmimon.com

## License

MIT
