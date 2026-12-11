# Aymu agent kit

Lets AI coding tools search the [Aymu](https://aymu.dev) library of Astro + Tailwind CSS website templates and
sections, and install the one you pick into your project.

- **MCP server:** `https://mcp.aymu.dev/mcp` (Streamable HTTP, OAuth sign-in in the browser; no API key in any
  config file).
- **Installer:** [`aymu`](https://www.npmjs.com/package/aymu) on npm. It verifies each release's signature and
  checksums, shows the planned file changes, and never overwrites a file without your approval.
- **Skill:** `skills/aymu-astro/SKILL.md` teaches the agent the search → pick → install flow.

Search works with a free Aymu account. Designs marked Free install with it too; other designs install when your
purchase or plan covers them.

## Install

### Claude Code

```sh
/plugin marketplace add aymu-dev/aymu-agent-kit
/plugin install aymu@aymu
```

Or add only the server:

```sh
claude mcp add --transport http aymu https://mcp.aymu.dev/mcp
```

### Codex

Add the server to `~/.codex/config.toml`:

```toml
[mcp_servers.aymu]
url = "https://mcp.aymu.dev/mcp"
```

### Cursor, VS Code and others

Add a remote MCP server with the URL `https://mcp.aymu.dev/mcp`. Full steps per tool:
[aymu.dev/docs/mcp](https://aymu.dev/docs/mcp).

The first time the tool calls the server, a browser page opens where you sign in to Aymu and choose what the tool
may do. You can disconnect it any time from your Aymu dashboard.

## Try it

- "Find a dark, minimal hero section for my SaaS landing page and install it."
- "Show me three pricing sections with a monthly/yearly toggle."
- "Start a new Astro site from a portfolio template in ./my-portfolio."

## What is in this repository

| Path | For |
|---|---|
| `.claude-plugin/plugin.json`, `.claude-plugin/marketplace.json`, `.mcp.json` | Claude Code plugin and marketplace |
| `plugin.json`, `mcp.json`, `.codex-plugin/plugin.json` | OpenAI (ChatGPT and Codex) plugin |
| `.cursor-plugin/plugin.json`, `mcp.json` | Cursor plugin |
| `skills/aymu-astro/` | The usage skill shared by all of them |
| `registry/server.json` | Official MCP Registry entry |
| `llms-install.md` | Setup steps for agents (Cline and others) |

## Support

[aymu.dev/contact](https://aymu.dev/contact) · [Privacy](https://aymu.dev/privacy) · [Terms](https://aymu.dev/terms)

## License

MIT for the files in this repository. Aymu designs are licensed separately: see
[aymu.dev/license](https://aymu.dev/license).
