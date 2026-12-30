# AgentDrives

Look up a SaaS tool, API or provider before your agent picks it. AgentDrives drives real products the way an agent would: it signs up, gets a key, does the work, tries to pay and leaves. For each product the record shows its agent level (L0 to L5), where our agent stopped and whether an agent can sign up, get a key and pay on its own.

This repository packages the AgentDrives MCP server and the `check-agent-access` skill for Claude Code, Codex, Cursor, Gemini CLI and any agent that reads Agent Skills.

## MCP server

`https://agentdrives.com/api/mcp`

Streamable HTTP. Directory lookups need no key. Account and order tools are also available.

| Tool | Use it when |
|---|---|
| `choose_provider_for_task` | You must pick a tool or provider for a task ("send an invoice") |
| `search_tools` | You have a product's name, domain or kind in mind |
| `get_provider` | You are about to use or recommend one product |
| `get_agent_surfaces` | You picked a product and need its API, MCP server, CLI, SDK, docs and payment |
| `compare_providers` | You are deciding between 2 or 3 products for one task |
| `list_best_providers` | You want the products in a category ranked by agent level |
| `list_categories` | You need a category id |
| `get_category` | You want a category's top 10 by level |
| `list_changes` | You need to know what changed at a product, or across the record lately |

## Install

**Claude Code**

```
/plugin marketplace add AgentDrives/agentdrives-mcp
/plugin install agentdrives@agentdrives
```

The server alone: `claude mcp add --transport http agentdrives https://agentdrives.com/api/mcp`

**Cursor**

Add to `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "agentdrives": { "url": "https://agentdrives.com/api/mcp" }
  }
}
```

**Gemini CLI**

```
gemini extensions install https://github.com/AgentDrives/agentdrives-mcp
```

**The skill, for any agent**

```
npx skills add AgentDrives/agentdrives-mcp
```

**Other MCP clients**

```json
{
  "mcpServers": {
    "agentdrives": { "type": "http", "url": "https://agentdrives.com/api/mcp" }
  }
}
```

## Current levels ([method v2](https://agentdrives.com/method))

| Level | What an agent can do |
|---|---|
| L0 Closed | The agent cannot find usable docs or prices. |
| L1 Readable | It can read docs or prices. |
| L2 Usable | It can try the product without an account. |
| L3 Self-serve | It can start independently through sign-up or pay per use. |
| L4 Agent-ready | It can complete real work and pay. |
| L5 Agent-native | It can also manage the account, check billing, export data, get support and leave. |

## What's here

- `plugin.json` and `mcp.json`: the plugin in the shared Agent Plugins format
- `.claude-plugin/` and `.mcp.json`: the Claude Code plugin and its marketplace entry
- `.codex-plugin/`: the Codex plugin
- `.cursor-plugin/`: the Cursor plugin
- `gemini-extension.json`: the Gemini CLI extension
- `skills/check-agent-access/SKILL.md`: the skill, the same file agentdrives.com publishes at `/.well-known/agent-skills/check-agent-access/SKILL.md`. A daily workflow keeps the copy here in step.

## Security

See [SECURITY.md](SECURITY.md).

## Licence

The packaging in this repository is MIT. The data the server returns is CC BY 4.0: see [agentdrives.com/data/licence](https://agentdrives.com/data/licence).

Docs: [agentdrives.com/docs/mcp](https://agentdrives.com/docs/mcp)
