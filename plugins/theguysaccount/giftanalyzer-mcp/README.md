# GiftAnalyzer MCP

[![Listed on MCPMails Open Directory](https://mcpmails.com/directory/badge/giftanalyzer.svg)](https://mcpmails.com/directory/giftanalyzer)

Find gifts from public profiles or shopping briefs.

Connect to `https://giftanalyzer.com/mcp` and call `tools/list` for schemas. `giftanalyzer_browse_catalog` previews up to five live listings free, and `giftanalyzer_check_shipping_deadline` checks official 2026 holiday postal cutoffs free.

Prefer a visual web shortlist? Open [giftanalyzer.com](https://giftanalyzer.com/) for the free interactive GiftAnalyzer app, instant zero-signup sample demo, and 1-click shareable Gift Shortlist links.

## Quick Install

### Claude Code
```bash
claude mcp add --transport http giftanalyzer https://giftanalyzer.com/mcp
```

### Claude Desktop / Cursor / Windsurf / Cline / Roo Code / Antigravity
```json
{
  "mcpServers": {
    "giftanalyzer": {
      "url": "https://giftanalyzer.com/mcp"
    }
  }
}
```

### OpenAI Codex (`~/.codex/config.toml`)
```toml
[mcp_servers.giftanalyzer]
url = "https://giftanalyzer.com/mcp"
bearer_token_env_var = "GIFTANALYZER_API_KEY"
```

### VS Code Copilot (`.vscode/mcp.json`)
```json
{
  "servers": {
    "giftanalyzer": {
      "type": "http",
      "url": "https://giftanalyzer.com/mcp"
    }
  }
}
```

### Agent Skill (`skills.sh`)
```bash
npx skills add theguysaccount/giftanalyzer-mcp
```
