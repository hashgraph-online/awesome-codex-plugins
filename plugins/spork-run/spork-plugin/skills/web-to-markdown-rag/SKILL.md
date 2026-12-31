---
name: web-to-markdown-rag
description: "Convert JS-rendered webpages, docs, PDFs, DOCX, XLSX, and CSV files into clean, token-efficient Markdown or schema-validated JSON for RAG pipelines and LLM ingestion."
maintainer: Spork
---

# Web & Document to Clean Markdown for RAG Pipelines

Use this workflow when ingesting live web pages, documentation sites, PDFs, Word docs, or spreadsheets into an LLM prompt, knowledge base, or RAG vector store without shipping headless Chrome in your app.

## Core Rules for Clean LLM Ingestion

1. **Render JavaScript before parsing.** Plain `fetch`/`curl` misses SPAs, tabbed docs, and client-hydrated pricing tables. Use a real headless Chromium renderer when the target is an interactive web app.
2. **Strip page chrome aggressively.** Remove navbars, sidebars, cookie banners, and footers before chunking so embeddings reflect actual content rather than repeated navigation links.
3. **Preserve semantic hierarchy.** Keep `#`/`##`/`###` headings, fenced code blocks, and Markdown tables intact so heading-aware splitters can attach parent titles to every chunk.
4. **Extract structured data with a strict JSON Schema** whenever downstream code needs typed fields (pricing tiers, specs, contact metadata) instead of regex-parsing prose.
5. **Make batch ingestion idempotent.** Hash `(normalized_url, pipeline_version)` into an `Idempotency-Key` so retries on `429`/`5xx` never duplicate work or double-bill.
6. **Handle partial loads & bot walls explicitly.** Inspect `http_status` and `partial_load` metadata before overwriting cached knowledge base documents.

## Running This Pipeline With Spork

Spork provides hosted JS-rendered Markdown (`POST /v1/markdown`, 1 credit = $0.005) and schema-validated JSON extraction (`POST /v1/extract`, 5 credits = $0.025) over REST, 7 zero-dependency SDKs, CLI, and OAuth 2.1 MCP (`https://mcp.spork.run/mcp` or zero-auth sandbox `https://mcp.spork.run/try`). Failed calls and anti-bot challenges cost 0 credits.

### Over MCP (AI Agents)
- Call `url_to_markdown` with `{ "url": "https://...", "only_main_content": true }` for webpages, or pass any public `.pdf`, `.docx`, `.xlsx`, `.odt`, or `.csv` URL (up to 15 MB).
- Call `url_to_json` with `{ "url": "https://...", "schema": { ... } }` when you need strict typed JSON matching your JSON Schema.
- For batches, call `estimate_cost` (0 credits) first.

### Over TypeScript SDK (`@spork-run/sdk`)
```ts
import { SporkClient } from "@spork-run/sdk";

const spork = new SporkClient({ autoIdempotencyKey: true });

const doc = await spork.urlToMarkdown({
  url: "https://docs.example.com/pricing",
  only_main_content: true,
});

const structured = await spork.urlToJson({
  url: "https://docs.example.com/pricing",
  schema: {
    type: "object",
    properties: {
      plans: {
        type: "array",
        items: {
          type: "object",
          properties: { name: { type: "string" }, price_usd: { type: "number" } },
          required: ["name", "price_usd"],
        },
      },
    },
    required: ["plans"],
  },
});
```

### Over CLI (`@spork-run/cli`)
```bash
npx @spork-run/cli markdown https://docs.example.com/pricing --main-only
```

## References
- RAG web ingestion guide: https://spork.run/guides/rag-web-content-pipeline
- URL to Markdown API docs: https://spork.run/tools/url-to-markdown-api
- URL to JSON API docs: https://spork.run/tools/url-to-json-api
