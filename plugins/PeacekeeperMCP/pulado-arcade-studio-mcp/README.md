# Pulado Arcade Studio MCP

<meta name="mcpmails-verify" content="pulado-arcade-studio">

<div align="center">
<img src="./assets/icon.svg"> 
</div>

[![HOL Guard Scanner](https://img.shields.io/badge/HOL%20Guard-configured-00a67e)](https://github.com/hashgraph-online/hol-guard)
[![MCP Transport](https://img.shields.io/badge/MCP-Streamable%20HTTP-blue)](https://www.pulado.com/mcp)
[![Official MCP Registry](https://img.shields.io/badge/Official%20Registry-io.github.PeacekeeperMCP%2Fpulado--arcade--studio-informational)](https://registry.modelcontextprotocol.io/v0.1/servers?search=PeacekeeperMCP)

Official remote MCP server for Pulado Arcade Studio. Design, customize, play-test, and publish HTML5 browser arcade games through 35 MCP tools. Browse games, apply templates, edit player/enemy/level/power-up specs and mods, wire sprites and music, play-test drafts, and publish live pulado.app links.

> **Declarative Wrapper Repository:** This public repository contains the official client manifests, plugin definitions, skills, icon assets, and documentation for the hosted **Pulado Arcade Studio** remote MCP service (`io.github.PeacekeeperMCP/pulado-arcade-studio`) operated by **Peacekeeper Enterprises, LLC** ([peacekeeper.com](https://www.peacekeeper.com/) / GitHub [`fmxexpress`](https://github.com/fmxexpress)). No API keys, OAuth secrets, or credentials are stored in this repository.

- **Remote MCP Endpoint:** `https://www.pulado.com/mcp` (Streamable HTTP + OAuth 2.1)
- **Website:** https://www.pulado.com
- **Connection & Setup Docs:** https://www.pulado.com/connect
- **Official MCP Registry ID:** `io.github.PeacekeeperMCP/pulado-arcade-studio`
- **Account & Pricing:** Free to start (includes starter credits, 3 free art generations, and up to 3 free games; paid plans from $10/mo founding price).

---

## Installation

### VS Code (`.vscode/mcp.json`)
```json
{
  "servers": {
    "pulado-arcade-studio": {
      "type": "http",
      "url": "https://www.pulado.com/mcp"
    }
  }
}
```

### Cursor / GitHub Copilot CLI / Generic MCP Client (`.mcp.json` / `~/.copilot/mcp-config.json`)
```json
{
  "mcpServers": {
    "pulado-arcade-studio": {
      "type": "http",
      "url": "https://www.pulado.com/mcp"
    }
  }
}
```

### Google Antigravity (`agy` CLI / IDE)
Add as a remote Streamable HTTP MCP server:
```bash
agy mcp add --type http pulado-arcade-studio https://www.pulado.com/mcp
```
Then run `/mcp` inside `agy` and select **Authenticate** to complete OAuth 2.1, or install this repository directly as a plugin:
```bash
agy plugin install https://github.com/PeacekeeperMCP/pulado-arcade-studio-mcp
```
Global/workspace config (`~/.gemini/config/mcp_config.json` or `.agents/mcp_config.json`, also shipped in [`mcp_config.json`](./mcp_config.json)):
```json
{
  "mcpServers": {
    "pulado-arcade-studio": {
      "serverUrl": "https://www.pulado.com/mcp"
    }
  }
}
```

### Claude Code
```bash
claude mcp add --scope user --transport http pulado-arcade-studio https://www.pulado.com/mcp
```
Or install as a Claude Code plugin marketplace from this repository:
```text
/plugin marketplace add PeacekeeperMCP/pulado-arcade-studio-mcp
/plugin install pulado-arcade-studio@pulado-arcade-studio-marketplace
```

### OpenAI Codex CLI
```bash
codex mcp add pulado-arcade-studio --url https://www.pulado.com/mcp
```
Or install the plugin directly from [`awesome-codex-plugins`](https://github.com/hashgraph-online/awesome-codex-plugins) / this repository.

### Gemini CLI
```bash
gemini extensions install https://github.com/PeacekeeperMCP/pulado-arcade-studio-mcp
```

### Kimi Code CLI (`kimi`)
```bash
kimi mcp add --transport http --auth oauth pulado-arcade-studio https://www.pulado.com/mcp
kimi mcp auth pulado-arcade-studio
```
Or install directly as a Kimi plugin inside the TUI (configured via [`.kimi-plugin/plugin.json`](./.kimi-plugin/plugin.json)):
```text
/plugins install https://github.com/PeacekeeperMCP/pulado-arcade-studio-mcp
/reload
```

### DeepSeek Harness (`dsh`)
Install this bundle directly from GitHub (`dsh` 0.3+):
```bash
dsh plugin --profile web add github:PeacekeeperMCP/pulado-arcade-studio-mcp
```
This repository ships [`package.json`](./package.json) (`dsh.bundle.patch`) and [`cordis.patch.yml`](./cordis.patch.yml) registering the remote Streamable HTTP endpoint via `@deepseek-ai/dsh-mcp-manager/server`:
```yaml
- insert:
    - id: mcp-server-pulado-arcade-studio
      name: '@deepseek-ai/dsh-mcp-manager/server'
      config:
        serverName: pulado-arcade-studio
        transport: streamable-http
        url: https://www.pulado.com/mcp
        oauth:
          credentialKey: mcp-client/pulado-arcade-studio
```
OAuth 2.1 DCR + PKCE is configured via `oauth.credentialKey` (`mcp-client/pulado-arcade-studio`). Requires DeepSeek Harness `0.3+`.

### Hermes Agent
Install from the Hermes plugin catalog (requires Hermes `>=1.0.0`), then sign in with OAuth 2.1:
```bash
hermes plugins install pulado-arcade-studio
hermes mcp login pulado-arcade-studio
```
This repository declares `extensions["com.nousresearch.hermes"].servers.pulado-arcade-studio.trust = "untrusted"` in [`plugin.json`](./plugin.json) so mutating calls prompt for approval and are refused in unattended runs. Read-only tools emit `readOnlyHint: true`.

### Kiro IDE / CLI
Import this repository URL directly in Kiro (**Powers -> Add Custom Power -> Import from GitHub**) or install via the Kiro Powers Registry once listed.

### Windsurf / Devin Desktop (`mcp_config.json`)
```json
{
  "mcpServers": {
    "pulado-arcade-studio": {
      "serverUrl": "https://www.pulado.com/mcp"
    }
  }
}
```

### ChatGPT & Claude Web / Desktop Connectors
Add `https://www.pulado.com/mcp` as a custom remote MCP connector and complete the OAuth 2.1 browser sign-in flow.

### Legacy Stdio-Only Clients (Optional Fallback)
Modern MCP clients support native Streamable HTTP + OAuth 2.1 directly and **do not** need a local wrapper process. Only if your client strictly requires `stdio` (e.g., file-based `claude_desktop_config.json`), use pinned `mcp-remote` (and do **not** enable both native HTTP and the stdio bridge at the same time):

```json
{
  "mcpServers": {
    "pulado-arcade-studio": {
      "command": "npx",
      "args": ["-y", "mcp-remote@0.19.0", "https://www.pulado.com/mcp", "--transport", "http-only"]
    }
  }
}
```

---

## Usage Examples

- **Read & Inspect:** "List my Pulado Arcade Studio games and inspect a game's scene, mechanics, and mods."
- **Guided Workflow:** Review read-only output first, then explicitly confirm any mutating or credit-consuming action before proceeding.

---

## Available Tools

All **35 live MCP tools** (verified via `tools/list`, with explicit `readOnlyHint` annotations on every tool):

| Tool | Mode | Description |
|---|---|---|
| `list_games` | Read-only | List arcade games owned by the signed-in Pulado user, newest first. |
| `get_game` | Read-only | Read one game: title, publish state, links, and current game spec. |
| `get_credit_balance` | Read-only | Return the signed-in user's remaining Pulado credits. |
| `describe_game` | Read-only | Summarize the game's current spec. |
| `describe_mods` | Read-only | List engine-verified gameplay mods usable with `set_mod`. |
| `describe_scene` | Read-only | Describe the game's scene profile (style, palette, mood, backgrounds). |
| `describe_mechanics` | Read-only | Describe camera, scrolling, movement, and gravity mechanics. |
| `search_templates` | Read-only | Find starting templates for an idea; returns IDs for `apply_template`. |
| `pick_asset` | Read-only | Search built-in asset library (`pfx`, `wfx`, `sfx`, `mfx`, `lfx`, `efx`, `pufx`, `gfx`). |
| `get_chat` | Read-only | Read the game's builder chat and status of any `ask_agent` turn. |
| `create_game` | Write | Create a new Pulado arcade game from a one-line idea. |
| `publish_game` | Write (confirm) | Publish one game to its own public `pulado.app` address. |
| `apply_template` | Write (destructive, confirm) | Replace the game's spec with a template's. |
| `reset_game` | Write (destructive, confirm) | Reset the game's spec to a basic preset (`shooter`, `invaders`, `swarm`, `bullet_hell`). |
| `update_settings` | Write | Merge a patch into game settings. |
| `update_player` | Write | Merge a patch into the player spec. |
| `update_enemies` | Write | Replace the enemy list. |
| `update_enemy` | Write | Edit one enemy by ID, merging the patch. |
| `update_level` | Write | Merge a patch into the level spec. |
| `update_layer` | Write | Merge a patch into a background layer by slot. |
| `set_mod` | Write | Add or change one gameplay mod by type code. |
| `update_powerups` | Write | Replace the power-up list. |
| `set_sound` | Write | Set a sound slot to an asset ID or `/media` URL. |
| `set_graphic` | Write | Set a graphic slot to an asset ID or `/media` URL. |
| `set_cutscene` | Write | Set a cutscene's kind, text lines, colour, and size. |
| `set_wardrobe` | Write | For dress-up games: set doll picture and clothing pieces. |
| `set_scene_profile` | Write | Switch the game's art scene profile by key. |
| `clear_slot` | Write (destructive, confirm) | Clear an inherited art/sound/cutscene slot. |
| `generate_art` | Write (confirm) | Queue a paid AI generation for art/sprites/backgrounds/sounds/animations. |
| `generate_music` | Write (confirm) | Queue a paid AI music track. |
| `generate_art_set` | Write (confirm) | Queue all art (and optionally music) for a game in one call. |
| `get_media_jobs` | Action (`readOnlyHint: false`) | Check art/music job status; completed targeted jobs auto-wire into the game. |
| `check_game` | Action (`readOnlyHint: false`) | Load draft in a real browser, press keys, and return screenshots & sprite sheet. |
| `check_sprites` | Action (`readOnlyHint: false`) | Check sprite orientation/facing via vision and engine checks. |
| `ask_agent` | Write (confirm) | Send a message to the game's in-app builder agent (credit charges apply). |

---

## Authentication & Network Endpoints

- **Transport:** MCP Streamable HTTP (`https://www.pulado.com/mcp`)
- **Protected Resource Metadata (RFC 9728):** `https://www.pulado.com/.well-known/oauth-protected-resource`
- **Authorization Server Metadata (RFC 8414):** `https://fpbsacuqptkezjjxdmqf.supabase.co/auth/v1/.well-known/oauth-authorization-server`
- **OAuth Flow:** OAuth 2.1 Authorization Code + PKCE (`S256`) with Dynamic Client Registration (RFC 7591). All tokens are negotiated and stored locally by your MCP client — never committed here.
- **Pricing & Quotas:** Free to start (includes starter credits, 3 free art generations, and up to 3 free games; paid plans from $10/mo founding price).

---

## Privacy Policy, Terms & Support

- **Privacy Policy:** https://www.pulado.com/privacy
- **Terms of Service:** https://www.pulado.com/terms
- **Support & Security Contact:** `mcp@peacekeeper.com` (see [SECURITY.md](./SECURITY.md))
- **Operator:** Peacekeeper Enterprises, LLC ([https://www.peacekeeper.com/](https://www.peacekeeper.com/))

---

## License

The wrapper configuration files, plugin manifests, skills, documentation, and icon assets in this repository are licensed under the [MIT License](./LICENSE). Use of the hosted Pulado Arcade Studio service is governed by its [Terms of Service](https://www.pulado.com/terms) and [Privacy Policy](https://www.pulado.com/privacy).
