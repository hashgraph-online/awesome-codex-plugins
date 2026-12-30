# AI Science Tracker plugin for ChatGPT and Codex

Why the tracker exists: [read the manifesto](https://aisciencetracker.org/manifesto.html).

Agent Plugins package for the OpenAI plugin directory: the remote MCP server at `https://mcp.aisciencetracker.org/mcp` (no authentication) plus a short skill on citing sources. Run this command from the repository root at the approved commit to build the submission ZIP.

```sh
git archive --format=zip --output=ai-science-tracker.zip HEAD:plugins/chatgpt-ai-science-tracker plugin.json mcp.json skills assets LICENSE
```

For a release, build from the approved commit and update the existing plugin in the publisher dashboard. See the [release checklist](../../mcp/release.md). Keep `version` equal to `mcp/server.json`.
