<div align="center">
  <img src="./assets/logo.svg" width="56" height="56" alt="GetAPI Logo" />
  <h1>GetAPI MCP Server</h1>
  <p>Official Model Context Protocol (MCP) server for unified access to GetAPI.</p>
  <p>
    <strong>English</strong> · <a href="./README.zh-CN.md">简体中文</a>
  </p>
  <p>
    <a href="https://github.com/getapi-pro/getapi-mcp-server/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/getapi-pro/getapi-mcp-server/ci.yml?style=flat-square&label=CI" alt="CI" /></a>
    <a href="https://www.npmjs.com/package/getapi-mcp-server"><img src="https://img.shields.io/npm/v/getapi-mcp-server?style=flat-square&color=0d9488" alt="npm version" /></a>
    <a href="https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.getapi-pro/getapi-mcp-server"><img src="https://img.shields.io/badge/MCP_Registry-active-0f766e?style=flat-square" alt="MCP Registry" /></a>
    <a href="https://glama.ai/mcp/servers/getapi-pro/getapi-mcp-server"><img src="https://glama.ai/mcp/servers/getapi-pro/getapi-mcp-server/badges/score.svg" alt="Glama Quality Score" height="20" /></a>
    [![M8ven Score](https://m8ven.ai/badge/mcp/getapi-pro-getapi-mcp-server-up269j?v=b0ae7361b22892b6fe9ed05d5992d8be)](https://m8ven.ai/mcp/getapi-pro-getapi-mcp-server-up269j?s=readme)
    <a href="./LICENSE"><img src="https://img.shields.io/badge/License-MIT-334155?style=flat-square" alt="MIT License" /></a>
  </p>
  <p>
    <a href="https://cursor.com/install-mcp?name=getapi&config=eyJjb21tYW5kIjoibnB4IiwiYXJncyI6WyIteSIsImdldGFwaS1tY3Atc2VydmVyIl19"><img src="https://img.shields.io/badge/Cursor-Add_MCP_Server-111827?style=for-the-badge&logo=cursor&logoColor=white" alt="Install in Cursor" /></a>&nbsp;&nbsp;<a href="https://vscode.dev/redirect?url=vscode:mcp/install?%7B%22name%22%3A%22getapi%22%2C%22command%22%3A%22npx%22%2C%22args%22%3A%5B%22-y%22%2C%22getapi-mcp-server%22%5D%7D"><img src="https://img.shields.io/badge/VS_Code-Add_MCP_Server-007ACC?style=for-the-badge&logo=visualstudiocode&logoColor=white" alt="Install in VS Code" /></a>
  </p>
  <p>
    <a href="#quick-start">Quick Start</a> · <a href="#common-workflows">Workflows</a> · <a href="#tools--permissions">Tools</a> · <a href="#security--privacy">Security</a>
  </p>
</div>

---

## Capabilities

Works with any standard MCP client, including Cursor, VS Code, Claude Code, OpenAI Codex CLI, Gemini CLI, Windsurf, Cline / Roo Code, Claude Desktop, Cherry Studio, and OpenCode. Model IDs, wire names, and routing protocols are resolved dynamically from the live [GetAPI catalog](https://getapi.pro/api/public/catalog) (5-minute cache with automatic refresh), so newly launched models are available without upgrading this package.

| Area | Summary |
| :--- | :--- |
| **Live USD Pricing & Estimation** | Query published models, official vendor comparisons, prompt cache tiers, and workload cost estimates without an API key. |
| **Multi-Protocol Text & Reasoning** | Unified access to OpenAI `/v1/chat/completions`, OpenAI `/v1/responses`, and Anthropic `/v1/messages` with multi-turn support and prompt caching. |
| **Image, Video & Audio Generation** | Nano Banana (including local reference image edits), GPT-Image, MiniMax H3 Image, Qwen Image, async video (Seedance, Kling, Wan, HappyWan, MiniMax H3), TTS, and ASR. |
| **Receipt Auditing & Tool Safety** | Verify settled USD charges and cache hits via `/v1/generation`; read-only tools declare `readOnlyHint: true`. |

---

## Quick Start

> [!TIP]
> **Zero-key mode is enabled by default.** Leave `GETAPI_API_KEY` unset to browse live models and estimate USD pricing immediately. Add a key from [getapi.pro/keys](https://getapi.pro/keys) when you need inference, media generation, or receipt auditing.

### 1. Configure Your Client

#### One-Click Editor Installation

Select **Cursor** or **VS Code** at the top of this page to open the native MCP installation confirmation dialog.

#### Terminal Clients

```bash
# Claude Code (add "-e GETAPI_API_KEY=<YOUR_KEY>" before "--" to enable all tools)
claude mcp add getapi -- npx -y getapi-mcp-server

# OpenAI Codex CLI (add "--env GETAPI_API_KEY=<YOUR_KEY>" before "--" to enable all tools)
codex mcp add getapi -- npx -y getapi-mcp-server

# Gemini CLI (add "-e GETAPI_API_KEY=<YOUR_KEY>" before "--" to enable all tools)
gemini mcp add getapi -- npx -y getapi-mcp-server
```

#### Configuration Files & Desktop Clients

Expand the section matching your client and merge the entry into the indicated file. Omit the environment variable block if you only require pricing and discovery tools.

<details>
<summary><strong>Cursor</strong> · <code>~/.cursor/mcp.json</code> or project <code>.cursor/mcp.json</code></summary>

```json
{
  "mcpServers": {
    "getapi": {
      "command": "npx",
      "args": ["-y", "getapi-mcp-server"],
      "env": {
        "GETAPI_API_KEY": "sk-getapi-your-key"
      }
    }
  }
}
```
</details>

<details>
<summary><strong>VS Code / GitHub Copilot</strong> · <code>.vscode/mcp.json</code></summary>

```json
{
  "servers": {
    "getapi": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "getapi-mcp-server"],
      "env": {
        "GETAPI_API_KEY": "${input:getapi_api_key}"
      }
    }
  }
}
```
</details>

<details>
<summary><strong>Windsurf</strong> · <code>~/.codeium/windsurf/mcp_config.json</code></summary>

```json
{
  "mcpServers": {
    "getapi": {
      "command": "npx",
      "args": ["-y", "getapi-mcp-server"],
      "env": {
        "GETAPI_API_KEY": "sk-getapi-your-key"
      }
    }
  }
}
```
</details>

<details>
<summary><strong>Cline / Roo Code</strong> · <code>cline_mcp_settings.json</code></summary>

```json
{
  "mcpServers": {
    "getapi": {
      "command": "npx",
      "args": ["-y", "getapi-mcp-server"],
      "env": {
        "GETAPI_API_KEY": "sk-getapi-your-key"
      }
    }
  }
}
```
</details>

<details>
<summary><strong>Claude Desktop</strong> · Windows: <code>%APPDATA%\Claude\claude_desktop_config.json</code> | macOS: <code>~/Library/Application Support/Claude/claude_desktop_config.json</code></summary>

```json
{
  "mcpServers": {
    "getapi": {
      "command": "npx",
      "args": ["-y", "getapi-mcp-server"],
      "env": {
        "GETAPI_API_KEY": "sk-getapi-your-key"
      }
    }
  }
}
```
</details>

<details>
<summary><strong>Cherry Studio</strong> · Settings / MCP Servers / Add Server</summary>

| Field | Value |
| :--- | :--- |
| Name | `getapi` |
| Type | `STDIO` |
| Command | `npx` |
| Arguments | `-y getapi-mcp-server` |
| Environment Variables | `GETAPI_API_KEY=sk-getapi-your-key` (optional) |
</details>

<details>
<summary><strong>OpenCode</strong> · <code>opencode.json</code> or <code>~/.config/opencode/opencode.json</code></summary>

```json
{
  "$schema": "https://opencode.ai/config.json",
  "mcp": {
    "servers": {
      "getapi": {
        "type": "local",
        "command": ["npx", "-y", "getapi-mcp-server"],
        "environment": {
          "GETAPI_API_KEY": "{env:GETAPI_API_KEY}"
        }
      }
    }
  }
}
```
</details>

<details>
<summary><strong>OpenAI Codex CLI (TOML)</strong> · <code>~/.codex/config.toml</code></summary>

```toml
[mcp_servers.getapi]
command = "npx"
args = ["-y", "getapi-mcp-server"]

[mcp_servers.getapi.env]
GETAPI_API_KEY = "sk-getapi-your-key"
```
</details>

To print an OS-specific configuration snippet (read-only; never modifies local files):

```bash
npx getapi-mcp-server config <client> --with-key
```

> [!NOTE]
> **Startup Performance & Windows Notes**
> - Install globally with `npm install -g getapi-mcp-server` and pass `--global` to `config` to invoke the local binary directly instead of `npx`, reducing cold-start latency.
> - If a Windows desktop client cannot resolve `npx`, configure `"command": "cmd", "args": ["/c", "npx", "-y", "getapi-mcp-server"]`.

### 2. Verify Connection

Send the following prompt in your MCP client:

```text
Check the live USD prices on GetAPI for Claude Sonnet 4.6 and Nano Banana 3.
```

Receiving live USD rates confirms the connection is active. For connectivity, Node.js version, or API key diagnostics, run:

```bash
npx getapi-mcp-server doctor
```

---

## Common Workflows

Once configured, describe requests in plain language without memorizing tool names or schema fields.

| Scenario | Example Prompt | Result |
| :--- | :--- | :--- |
| **Pricing & Cost Estimation** | Estimate the cost on GetAPI for sonnet 4.6 with 2M cached input tokens and 200k output tokens. | Live USD rates, official comparison, and itemized estimate |
| **Image Generation & Editing** | Use nano banana 3 to transform `./draft.png` into a 16:9 product banner and save it to `./banner.png`. | Inline image preview, local file, and `generationId` |
| **Image-to-Video Pipeline** | Animate `./banner.png` into a 5-second video using seedance 2.5. | Immediate `taskId` with follow-up status check and MP4 download |
| **Speech Synthesis & ASR** | Generate a voiceover for this script using minimax speech and save it to `./intro.mp3`. | Saved local audio file and `generationId` |
| **Billing Verification** | Audit the settled USD charge and cache hits for generation ID `gen_xxx`. | Exact billing breakdown from `/v1/generation` |

---

## Tools & Permissions

Read-only tools declare `readOnlyHint: true` so compatible MCP clients can execute lookups without repeated approval prompts.

| Tool | Auth | Read-only | Description |
| :--- | :--- | :---: | :--- |
| `getapi_list_models` | Public | Yes | List live published models with USD rates, protocols, and context limits. |
| `getapi_compare_pricing` | Public | Yes | Compare GetAPI USD rates against official vendor pricing with optional `usage` estimation. |
| `getapi_chat_completion` | `GETAPI_API_KEY` | No | Invoke `/v1/chat/completions`, `/v1/responses`, or `/v1/messages` with multi-turn `messages` and prompt caching. |
| `getapi_generate_image` | `GETAPI_API_KEY` | No | Generate or edit images across Nano Banana, GPT-Image (`/v1/images/*`), MiniMax H3 Image, and Qwen Image. |
| `getapi_generate_video` | `GETAPI_API_KEY` | No | Submit async video jobs (Seedance, Kling, Wan, HappyWan, MiniMax H3) from text or `first_frame_image_path`. |
| `getapi_get_video_status` | `GETAPI_API_KEY` | Yes | Poll async video status and optionally download the completed MP4 to `output_path`. |
| `getapi_text_to_speech` | `GETAPI_API_KEY` | No | Synthesize speech via MiniMax `/v1/t2a_v2` or Qwen/OpenAI `/v1/audio/speech` and save `.mp3`/`.wav`. |
| `getapi_transcribe_audio` | `GETAPI_API_KEY` | No | Transcribe local audio files (up to 25 MB) via `/v1/audio/transcriptions`. |
| `getapi_get_generation_receipt` | `GETAPI_API_KEY` | Yes | Audit exact USD billing, token usage, and cache hits via `/v1/generation`. |

**MCP Resources** (loaded on demand with zero idle context overhead):

- `getapi://catalog/summary`: Published model counts by modality and sample IDs.
- `getapi://guides/setup`: Environment variables and diagnostic command reference.

---

## Read-Only CLI Utilities

```bash
npx getapi-mcp-server doctor                      # Verify Node.js version, catalog/gateway latency, and API key auth
npx getapi-mcp-server config list                 # List all 10 supported clients
npx getapi-mcp-server config <client>             # Print OS-specific configuration snippet (zero-key default)
npx getapi-mcp-server config <client> --with-key  # Include GETAPI_API_KEY placeholder
npx getapi-mcp-server config <client> --global    # Emit global binary command instead of npx
```

---

## Environment Variables

| Variable | Required | Default | Purpose |
| :--- | :---: | :--- | :--- |
| `GETAPI_API_KEY` | Inference & receipt tools only | — | API key created at [getapi.pro/keys](https://getapi.pro/keys). |
| `GETAPI_BASE_URL` | No | `https://api.getapi.pro` | Gateway HTTPS endpoint. |
| `GETAPI_CATALOG_URL` | No | `https://getapi.pro/api/public/catalog` | Public catalog HTTPS endpoint (5-minute cache). |
| `GETAPI_ALLOWED_WORKDIR` | No | — | Optional directory boundary restricting local media file reads and writes. |

---

## Try Online with Glama

This server is listed on [Glama MCP Servers](https://glama.ai/mcp/servers/getapi-pro/getapi-mcp-server), where you can:

- browse all 9 tool schemas and check its live quality score (**TDQS Grade A**)
- test the server online using [MCP Inspector](https://glama.ai/mcp/inspector) before installing locally

[![getapi-mcp-server MCP server](https://glama.ai/mcp/servers/getapi-pro/getapi-mcp-server/badge)](https://glama.ai/mcp/servers/getapi-pro/getapi-mcp-server)

---

## Security & Privacy

- **Zero telemetry**: no analytics, tracking, or crash reporting.
- **Verifiable supply chain**: published via GitHub Actions **npm OIDC Trusted Publishing** with SLSA provenance attestation.
- **Strict URL validation**: enforces HTTPS and blocks embedded credentials, query/fragment injection, path traversal, and private/loopback download hosts.
- **Local file boundary**: blocks sensitive OS and credential directories (`.ssh`, `.aws`, `.gnupg`, `/etc`, `C:\Windows`), validates media extensions and size limits (`20 MB` image / `25 MB` audio / `250 MB` video downloads), and supports `GETAPI_ALLOWED_WORKDIR`.
- **Secret redaction**: redacts `sk-*` patterns and `GETAPI_API_KEY` from all error outputs.
- **Minimal runtime dependencies**: `@modelcontextprotocol/sdk` and `zod` only.

---

## Links

- [MCP Server Setup Guide](https://getapi.pro/docs/mcp)
- [Quickstart & Documentation](https://getapi.pro/docs/quickstart)
- [Live Model Directory](https://getapi.pro/models)
- [USD Pricing](https://getapi.pro/pricing)
- [API Key Management](https://getapi.pro/keys)
- [Changelog](./CHANGELOG.md)
- [Official Agent Skills (`getapi-pro/skills`)](https://github.com/getapi-pro/skills) | [Skills Hub](https://getapi.pro/skills)
- [Cache Audit CLI (`llm-cache-audit`)](https://github.com/getapi-pro/llm-cache-audit)
- [n8n Node](https://github.com/getapi-pro/n8n-nodes-getapi) | [ComfyUI Nodes](https://github.com/getapi-pro/getapi-comfyui-nodes)
- [Issue Tracker](https://github.com/getapi-pro/getapi-mcp-server/issues)
- [X (`@getapi_pro`)](https://x.com/getapi_pro)
- [Telegram (`@getapipro`)](https://t.me/getapipro)

## License

MIT
