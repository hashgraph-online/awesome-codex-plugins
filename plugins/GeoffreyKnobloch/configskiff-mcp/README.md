[![ConfigSkiff MCP by NEANT TV. Pick your tools and preview the TOML.](./docs/social.png)](https://geoffreyknobloch.github.io/configskiff-mcp/)

# ConfigSkiff MCP by NEANT TV

[![npm](https://img.shields.io/npm/v/configskiff-mcp)](https://www.npmjs.com/package/configskiff-mcp)
[![GeoffreyKnobloch/configskiff-mcp MCP server](https://glama.ai/mcp/servers/GeoffreyKnobloch/configskiff-mcp/badges/score.svg)](https://glama.ai/mcp/servers/GeoffreyKnobloch/configskiff-mcp)
[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-geoffreyknobloch-configskiff-mcp-f1ec65e3/badge.svg)](https://www.tensorblock.co/mcp/servers/github-geoffreyknobloch-configskiff-mcp-f1ec65e3)
[![Listed on mcpservers.org](https://mcpservers.org/badge.svg)](https://mcpservers.org/servers/geoffreyknobloch/configskiff-mcp)
[![HOL Guard](https://hol.org/api/registry/badges/plugin?slug=io.github.geoffreyknobloch%2Fconfigskiff-mcp&metric=release&format=svg)](https://hol.org/registry/plugins/io.github.geoffreyknobloch%2Fconfigskiff-mcp?utm_source=hol_marketplace&utm_medium=plugins_badge&utm_campaign=plugins&utm_content=io.github.geoffreyknobloch%2Fconfigskiff-mcp)


Move a remote MCP server from **Antigravity to Codex** without sharing a login. ConfigSkiff reads a local `mcp_config.json`, checks an endpoint you supply, and prints one TOML block with only the tools you select. You decide what to paste. Works offline as a CLI or a read-only stdio MCP server. Zero runtime dependencies.

**[Official docs](https://neant.tv/tools/configskiff-mcp)** · **[npm package](https://www.npmjs.com/package/configskiff-mcp)** · **[Try the interactive demo](https://geoffreyknobloch.github.io/configskiff-mcp/)** · [Download the MCP bundle (.mcpb)](https://github.com/GeoffreyKnobloch/configskiff-mcp/releases/download/v1.0.2/configskiff-mcp.mcpb) · [Release and checksums](https://github.com/GeoffreyKnobloch/configskiff-mcp/releases/latest) · [MIT license](LICENSE)

## Quick Start (CLI)

With Node.js 22 or later, run the synthetic demo straight from npm:

```sh
npx -y configskiff-mcp demo
```

Or inspect and export from a local registry directory:

```sh
npx -y configskiff-mcp list ./example
npx -y configskiff-mcp export ./example plugin/metrics/monitor https://monitor.example/mcp telemetry list_metrics,read_summary
```

Prefer to inspect the code first? Run the same example straight from source:

```sh
git clone https://github.com/GeoffreyKnobloch/configskiff-mcp.git
cd configskiff-mcp
node bin/handoff.mjs list ./example
node bin/handoff.mjs export ./example plugin/metrics/monitor https://monitor.example/mcp telemetry list_metrics,read_summary
```

```toml
[mcp_servers.telemetry]
url = "https://monitor.example/mcp"
enabled_tools = ["list_metrics","read_summary"]
default_tools_approval_mode = "prompt"
```

The example host and tools are fictional. ConfigSkiff makes no network requests during conversion.

## Convert your own entry

1. Replace `./example` in the commands above with a trusted registry directory. ConfigSkiff reads `mcp_config.json` and `plugins/<id>/mcp_config.json` under that directory. The inventory shows labels and status. Treat labels as potentially private.
2. Choose a `review` entry such as `main/monitor` or `plugin/metrics/monitor`. Independently verify the exact HTTPS URL and available tool names with the provider. The status describes format compatibility only.
3. Run `export` with that label, the verified endpoint, an unused alias and comma-separated tool names. Check the permissions each tool needs. Tool names alone cannot prove a tool is read-only.
4. Review the output and add the block once to your [Codex configuration](https://developers.openai.com/codex/config-reference/) in `~/.codex/config.toml`. Check for an existing alias and any approval overrides. Leave prompts enabled.
5. Sign in separately in the destination client if required. For OAuth servers use `codex mcp login ALIAS` and check the requested scopes. To disconnect, revoke the grant and remove the block.

### Supported entries

- One of `serverUrl`, `httpUrl` or `url` with a lowercase HTTPS domain and path `/mcp` or `/mcp/`. A single simple `utm_source` parameter is stripped. Timeout metadata is ignored.
- Local commands, disabled entries, custom headers, environment settings, embedded credentials, alternate paths, custom ports, IP addresses, tool restrictions and other query strings are skipped. Keep those configurations separate.
- Files up to 1 MiB. Linked manifests and linked plugin folders are skipped. Use a directory under your control. No endpoint discovery, automatic edits, credential transfer or execution of discovered commands.

## Use as a local MCP server

Add ConfigSkiff to your MCP client config (`mcp_config.json`) via `npx`:

```json
{
  "mcpServers": {
    "configskiff": {
      "command": "npx",
      "args": ["-y", "configskiff-mcp", "serve", "/absolute/path/registry"]
    }
  }
}
```

Or install the [MCPB bundle (`.mcpb`)](https://github.com/GeoffreyKnobloch/configskiff-mcp/releases/download/v1.0.2/configskiff-mcp.mcpb) in a compatible desktop client and select a trusted registry directory, run the bundled `Dockerfile` (`docker build -t configskiff-mcp . && docker run -i --rm configskiff-mcp`), or point `"command": "node"` at your local checkout (`bin/handoff.mjs`). Full docs live at [neant.tv/tools/configskiff-mcp](https://neant.tv/tools/configskiff-mcp).

| Tool | Arguments | Result |
| --- | --- | --- |
| `list_entries` | `{}` | Labels and eligibility for up to 500 entries |
| `preview_toml` | `{"source":"plugin/metrics/monitor","endpoint":"https://monitor.example/mcp","alias":"telemetry","tools":["list_metrics"]}` | A TOML block for review |

The directory is fixed at startup. The client can see labels and selected endpoints, and may transmit them to a model. Use the CLI by itself to keep that information local. Never send secrets to a tool or put them in command arguments. See [security and reporting](SECURITY.md).

## Install as a Google Antigravity Plugin

```sh
agy plugin install https://github.com/GeoffreyKnobloch/configskiff-mcp
```

## Add the Agent Skill (skills.sh)

```sh
npx skills add GeoffreyKnobloch/configskiff-mcp
```

## Inspect on Glama

View the [ConfigSkiff MCP listing on Glama](https://glama.ai/mcp/servers/GeoffreyKnobloch/configskiff-mcp) to:

- browse the server's tools and check its quality score
- test the server online using [MCP Inspector](https://glama.ai/mcp/inspector)

## Contribute

Run `node --test` from the repository root. Please use synthetic fixtures for bug reports. If a format is missing, [open an issue](https://github.com/GeoffreyKnobloch/configskiff-mcp/issues/new) with a minimal fictional entry and expected behavior. Please star the repository if it saved you time.

## More Free Zero-Dep Tools by Neant TV

| Project | What It Does |
| :--- | :--- |
| **[ZeroBloc MCP](https://github.com/GeoffreyKnobloch/zerobloc-mcp)** | Zero-dependency AI game studio MCP & CLI: 6 playable 3D/2D starters, level reachability prover, offline PBR/sprite/SFX/music synths, GLB audit & itch.io ZIP export. |
| **[DropBridge MCP](https://github.com/GeoffreyKnobloch/dropbridge-mcp)** | Zero-dependency, sandbox-jailed MCP server for reliable AI browser file uploads, file-chooser interception & HTML5 drag-and-drop over official CDP. |
| **[ConfigSkiff MCP](https://github.com/GeoffreyKnobloch/configskiff-mcp)** | Offline CLI & read-only MCP server that converts Antigravity `mcp_config.json` entries into selective Codex TOML blocks with zero dependencies. |
| **[Neant Boost](https://github.com/GeoffreyKnobloch/neant-boost)** | Free, zero-telemetry MIT Windows 10/11 PC & Developer Optimizer (213 KB): 0-100 score, 1-click Express Boost, EDID Hz unlocker, Standby RAM purge & instant rollback. |
| **[Neant TV MCP](https://github.com/GeoffreyKnobloch/neant-tv-mcp-skill)** | Official Streamable HTTP MCP server & skill for Watch Together rooms (up to 5,000 viewers), hidden-gem live discovery, 8-language Secret Santa & Smart TV casting. |
| **[Play Car Soccer on neant.tv](https://neant.tv/game/soccer-pro)** | Jump straight into zero-download browser 3D Car Soccer and the Game Vault directly on [neant.tv](https://neant.tv). |

---
Built by [NEANT TV](https://neant.tv/) · [Official Docs](https://neant.tv/tools/configskiff-mcp) · [All Open-Source Tools](https://neant.tv/tools) · [DropBridge MCP](https://neant.tv/tools/dropbridge-mcp) · Independent project with no affiliation to the client vendors.
