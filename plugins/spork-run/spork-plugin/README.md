# Spork Plugin, Skill & Remote MCP Bundle

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-spork-run-spork-plugin-b34c99e8/badge.svg)](https://www.tensorblock.co/mcp/servers/github-spork-run-spork-plugin-b34c99e8)

One hosted MCP server and agent skill giving AI coding assistants and chat agents 8 everyday web and media tools behind one credit wallet (`$0.005` per standard call, 1,000 free trial credits on signup, no card required, 0 credits charged on failures):

- **Website Screenshot** (`screenshot_website`) — desktop, mobile, full-page, element selector, ad/banner blocking
- **URL & Document to Markdown** (`url_to_markdown`) — JS-rendered webpages plus PDF/DOCX/XLSX/CSV
- **URL to Structured JSON** (`url_to_json`) — schema-validated extraction from live webpages
- **HTML / URL to PDF** (`html_to_pdf`) — print-ready PDFs with headers, footers, margins, and CSS
- **Background Removal** (`remove_background`) — crisp BiRefNet cutouts with optional crop or solid/image backdrop
- **Image Transform & Upscale** (`image_transform`) — resize, crop, convert (AVIF/WebP/PNG/JPEG), watermark, ESRGAN upscale
- **Audio Transcription** (`transcribe_audio`) — zero-retention Whisper Large v3 Turbo with SRT/VTT/word timestamps
- **FLUX.2 Image Generation** (`generate_image`) — fast `klein-4b`, HD `klein-9b`, Pro `dev`, reference edits, transparent PNG

Remote MCP Endpoint (Streamable HTTP, OAuth 2.1 + PKCE + Dynamic Client Registration, or Bearer API Key):

```text
https://mcp.spork.run/mcp
```

No-account sandbox (10 free credits/week): `https://mcp.spork.run/try`

## Quick Install

### Skills (`skills.sh` — Claude Code, Codex, Antigravity, Cursor, OpenClaw, Hermes)

```bash
npx skills add spork-run/spork-plugin
```

Included skills:
- `spork-run` — Core MCP & REST setup across all 8 Spork tools
- `web-to-markdown-rag` — JS-rendered webpages, PDFs, DOCX, and XLSX to clean Markdown / JSON Schema for RAG pipelines
- `html-to-pdf-invoices` — Print-ready A4/Letter HTML-to-PDF invoices and reports (`@page` CSS + `store: false` zero-retention streaming)
- `ecommerce-product-photos` — Product photo cutouts, tight cropping, AVIF/WebP compression, AI upscaling, and FLUX.2 generation
- `audio-srt-subtitles` — Zero-retention Whisper Large v3 Turbo transcripts, word timestamps, SRT/VTT captions, and translation

### Gemini CLI Extension

```bash
gemini extensions install https://github.com/spork-run/spork-plugin
```

### Claude Code / Claude Directory

Add via the plugin marketplace or register the remote MCP server directly:

```bash
/plugin marketplace add spork-run/spork-plugin
# or directly over Streamable HTTP:
claude mcp add --transport http spork https://mcp.spork.run/mcp
```

The `claude-plugin/` folder in this repository contains the paired Anthropic Directory Plugin Bundle (pointing to the non-generative `https://mcp.spork.run/mcp/core` endpoint).

### Cline

See [`llms-install.md`](./llms-install.md) for autonomous one-click setup in Cline.

### Generic MCP JSON (`mcpServers`)

```json
{
  "mcpServers": {
    "spork": {
      "type": "http",
      "url": "https://mcp.spork.run/mcp"
    }
  }
}
```

## Links

- Website: https://spork.run
- MCP Documentation: https://spork.run/docs/mcp
- Agent Setup Guides: https://spork.run/agents
- Official MCP Registry: `run.spork/mcp`
- Official SDKs (TS/JS, Python, Go, PHP, Ruby, Rust, CLI): https://github.com/spork-run
- Privacy Policy: https://spork.run/legal/privacy
- Terms of Service: https://spork.run/legal/terms
