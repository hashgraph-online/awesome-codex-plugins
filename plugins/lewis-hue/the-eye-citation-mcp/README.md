# the-eye-citation-mcp

[![Indexed on TensorBlock MCP Index](https://mcp-index.tensorblock.co/v1/servers/github-lewis-hue-the-eye-citation-mcp-6175b1b4/badge.svg)](https://www.tensorblock.co/mcp/servers/github-lewis-hue-the-eye-citation-mcp-6175b1b4)

Zero-key, zero-dependency **Model Context Protocol (MCP)** server for live academic citation verification, retraction checking, manuscript auditing, and citation formatting via **Crossref** and **OpenAlex**.

Built for **Claude Desktop**, **Cursor**, **Windsurf**, **VS Code**, and **Antigravity** so AI writing assistants and research agents can verify every DOI before citing it.

> Need a browser-based verifier or a full PDF-vault literature review workspace? Try the free [THE EYE Citation Verifier](https://app.anagumai.com/free-tools/citation-verifier) or [THE EYE by Anagum AI](https://app.anagumai.com).

## Why Use This MCP Server

LLMs frequently invent plausible-looking DOIs, swap publication years, attribute papers to the wrong authors, or cite retracted studies. `the-eye-citation-mcp` connects your AI assistant directly to authoritative open bibliographic registries with:

- **Zero API keys required:** queries the public Crossref and OpenAlex REST APIs directly.
- **Zero third-party Python dependencies:** pure Python 3.10+ standard library for fast startup via `uvx` or `python -m`.
- **Retraction and metadata checks:** flags retracted papers (Crossref `update-to` / `relation` and OpenAlex `is_retracted`), missing/fabricated DOIs, and claimed author or year mismatches.
- **Clean citation formatting:** generates APA 7th, IEEE, and BibTeX entries directly from verified DOI metadata.

## Tools Included

| Tool | Description |
| --- | --- |
| `verify_doi` | Live Crossref + OpenAlex DOI resolution, retraction check, open-access lookup, and optional author/year mismatch check. |
| `audit_citations_text` | Extracts all DOIs from a Markdown, BibTeX, LaTeX, or plain-text draft and batch-verifies them, flagging fabricated, missing, retracted, or mismatched citations. |
| `format_citation_from_doi` | Resolves a DOI and returns clean **APA 7th**, **IEEE**, and **BibTeX** formatted entries along with retraction status. |

## Installation and Client Setup

### Option 1: Run directly with `uvx` (no manual install)

Add this entry to your MCP client configuration (Claude Desktop `claude_desktop_config.json`, Cursor `.cursor/mcp.json`, Windsurf `mcp_config.json`, or Antigravity MCP settings):

```json
{
  "mcpServers": {
    "the-eye-citation": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/lewis-hue/the-eye-citation-mcp",
        "the-eye-citation-mcp"
      ]
    }
  }
}
```

### Option 2: Install with `pip` and run via `python -m`

```bash
pip install git+https://github.com/lewis-hue/the-eye-citation-mcp
```

Then point your MCP client at the installed module:

```json
{
  "mcpServers": {
    "the-eye-citation": {
      "command": "python",
      "args": ["-m", "the_eye_citation_mcp"]
    }
  }
}
```

Optional CLI flags:
- `--mailto you@example.org` adds your contact email to the `User-Agent` header to use Crossref and OpenAlex polite pools.
- `--timeout 15.0` sets the per-request HTTP timeout in seconds.
- `--delay 0.1` sets the delay between distinct DOI lookups during batch audits.

## Tool Reference

### 1. `verify_doi`

Verify a single DOI or `https://doi.org/...` URL and optionally compare claimed author and year metadata.

**Input:**

```json
{
  "doi": "10.1038/nature12373",
  "claimed_author": "Vidal",
  "claimed_year": 2013
}
```

**Output fields:** `status` (`VERIFIED`, `NOT_FOUND`, `RETRACTED`, or `MISMATCH`), `verified`, `title`, `year`, `official_years`, `venue`, `volume`, `issue`, `pages`, `authors`, `cited_by_count`, `is_open_access`, `oa_url`, `is_retracted`, `retraction_source`, `author_mismatch`, `year_mismatch`, `mismatch_details`, `crossref_found`, `openalex_found`, and `doi_url`.

### 2. `audit_citations_text`

Paste a Markdown section, LaTeX fragment, or `.bib` bibliography. In default `"auto"` mode, the server parses BibTeX entries (keeping `citation_key`, `claimed_author`, and `claimed_year` for mismatch detection) and extracts all inline DOIs (`10.xxxx/...`, `https://doi.org/...`, `\doi{...}`).

**Input:**

```json
{
  "text": "See https://doi.org/10.1038/nature12373 and 10.9999/fake.doi.2026.",
  "format": "auto"
}
```

**Output:** Returns `summary` (`total_claims`, `unique_dois`, `verified`, `not_found`, `retracted`, `mismatch`, `all_clean`), `flagged` (only non-verified items), and `results` (full per-claim report).

### 3. `format_citation_from_doi`

Resolve a DOI and format it cleanly in APA 7th, IEEE, and BibTeX.

**Input:**

```json
{
  "doi": "10.1038/nature12373",
  "styles": ["apa7", "ieee", "bibtex"]
}
```

**Output:** Returns `citations.apa7`, `citations.ieee`, `citations.bibtex`, `is_retracted`, and normalized bibliographic `metadata`.

## Development and Testing

```bash
git clone https://github.com/lewis-hue/the-eye-citation-mcp.git
cd the-eye-citation-mcp
pip install -e ".[dev]"
pytest -v
```

## Related Open-Source Tools from THE EYE

- [THE EYE Free Citation Verifier (Web)](https://app.anagumai.com/free-tools/citation-verifier) - Zero-upload browser citation checker
- [THE EYE Research Workspace](https://app.anagumai.com) - Full PDF-vault literature reviews with page-level citation receipts
- [eye-verify-citations](https://github.com/lewis-hue/eye-verify-citations) - Zero-dependency Python CLI and library for `.bib` and `.md` DOI verification
- [verify-citations-action](https://github.com/lewis-hue/verify-citations-action) - GitHub Action to audit pull request bibliographies
- [awesome-verifiable-research-ai](https://github.com/lewis-hue/awesome-verifiable-research-ai) - Curated directory of verifiable research AI tools

## MCP Directory Listing

Explore this server on [Glama MCP Servers](https://glama.ai/mcp/servers/@lewis-hue/the-eye-citation-mcp) to browse its tool schemas, check server metadata, or test calls online with the [MCP Inspector](https://glama.ai/mcp/inspector).

<a href="https://glama.ai/mcp/servers/@lewis-hue/the-eye-citation-mcp">
  <img width="380" height="200" src="https://glama.ai/mcp/servers/@lewis-hue/the-eye-citation-mcp/badge" alt="the-eye-citation-mcp MCP server" />
</a>

## License

[MIT](./LICENSE)
