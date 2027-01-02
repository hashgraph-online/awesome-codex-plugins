# plori Codex plugin

Use [Plori](https://plori.ai) in Codex to search public X and Reddit posts.
Find a voice for each speaker, generate speech and create images.
Render HTML scenes as MP4 videos.
Check your prepaid balance.

The plugin connects Codex to 9 tools at `https://api.plori.ai/mcp` through `.mcp.json`.
Sign in with OAuth 2.1 or use a Plori API key.
The [bundled skill](skills/plori/SKILL.md) explains how to connect and use the tools.
It matches the [skill served by Plori](https://plori.ai/.well-known/agent-skills/plori/SKILL.md).

## Install

Add this marketplace, then install the plugin:

```
codex plugin marketplace add plori-ai/codex-plugin
codex plugin add plori@plori
```

For OAuth, approve the one-time email sign-in when the browser opens.
To verify the connection for free, ask Codex to show your Plori balance with `get_credits`.
Plori charges your prepaid balance at cost for speech and image generation.

### Or connect the MCP server directly (no plugin)

The plugin is a convenience wrapper. You can also add the remote server on its own:

```
codex mcp add plori --url https://api.plori.ai/mcp
codex mcp login plori
```

## Make a narrated video

1. Call `prepare_video` for the HTML scene guide and upload URL.
2. Choose a voice with `speech_voices`. Generate narration with `speech_generate` and use the word timings for captions.
3. Send the HTML scene to `render_video`.
4. Pass the returned job ID to `get_media_result` to check progress and download the MP4.

## MCP timeout settings

To allow longer tool calls, add the Plori server to
`~/.codex/config.toml` yourself, as in
[Or connect the MCP server directly](#or-connect-the-mcp-server-directly-no-plugin),
and set `tool_timeout_sec` on that entry:

```toml
[mcp_servers.plori]
url = "https://api.plori.ai/mcp"
tool_timeout_sec = 900
```

This plugin does not ship that value. The documented fields for a plugin-bundled
remote MCP server are `type`, `url`, and `headers`; none of them set a timeout. The
plugin-scoped config keys (`plugins."plori".mcp_servers.plori.*`) cover enabling a
server, its tool allowlists, and tool approval, not timeouts.

## What is inside

```
.codex-plugin/plugin.json           # the plugin manifest
.mcp.json                           # remote MCP server (api.plori.ai/mcp)
skills/plori/SKILL.md               # the plori skill
.agents/plugins/marketplace.json    # self-marketplace (lists this plugin at ./)
SECURITY.md                         # vulnerability disclosure policy
```

Nothing here runs local code or installs third-party software: the plugin only points
Codex at the hosted plori MCP server and adds the skill text.

## Links

- Site: https://plori.ai
- MCP connect guide: https://plori.ai/mcp
- Agent guide: https://plori.ai/agents.md
- CLI on npm: https://www.npmjs.com/package/@plori/cli
- Questions: dev@plori.ai

## License

MIT
