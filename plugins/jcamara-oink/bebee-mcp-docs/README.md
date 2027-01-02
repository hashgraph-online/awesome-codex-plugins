# beBee Jobs & Salaries — Public Remote MCP Server & Open Labor Market Data (99 Countries)

<img src="./assets/bebee-mcp-icon-400.png" alt="beBee Jobs & Salaries MCP icon" width="72" height="72" align="right" />

[![beBee Jobs & Salaries MCP connector](https://glama.ai/mcp/connectors/io.github.jcamara-oink/bebee-jobs-salaries/badges/score.svg)](https://glama.ai/mcp/connectors/io.github.jcamara-oink/bebee-jobs-salaries)
[![Add to Claude](https://img.shields.io/badge/Add_to-Claude-D97757?logo=claude&logoColor=white)](https://claude.ai/customize/connectors?modal=add-custom-connector&connectorName=beBee%20Jobs%20%26%20Salaries&connectorUrl=https%3A%2F%2Fbebee.com%2Fmcp)

Official public documentation, 1-click client configs, and **CC BY 4.0 Open Labor Market Data (2026)** for **beBee Jobs & Salaries**, operated by **BEBEE PLATFORM SL** (`https://bebee.com`).

- **Public AI Apps Hub:** https://bebee.com/ai-apps
- **Global Salary & Skills Index 2026 (Research & Open Data):** https://bebee.com/us/research/global-salary-skills-index-2026
- **LLM / Automated Install Guide:** [`llms-install.md`](./llms-install.md)
- **Official 400×400 PNG Icon:** [`assets/bebee-mcp-icon-400.png`](./assets/bebee-mcp-icon-400.png)
- **Remote MCP Endpoint (Streamable HTTP):** `https://bebee.com/mcp`
- **Official MCP Registry:** [`io.github.jcamara-oink/bebee-jobs-salaries`](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.jcamara-oink/bebee-jobs-salaries) (`v1.0.1`)
- **Authentication:** None required (public, read-only, Zero-PII, zero cookies)
- **Tools:** **13 live read-only tools** across **99 countries** (including `us`, `es`, `gb`, `de`, `fr`, `mx`, `br`, `pt`, `ao`, `ca`, `au`, `jp`, `in`, and 86 more) and **41 languages**
- **Open Datasets Catalog (CC BY 4.0):** https://bebee.com/api/ai/datasets/index.json
- **OpenAPI 3.1 Spec (Custom GPTs / Copilot / Gemini):** https://bebee.com/api/ai/openapi.json
- **NLWeb Ask Endpoint:** https://bebee.com/api/nlweb/ask
- **A2A Agent Card:** https://bebee.com/.well-known/agent.json
- **Grok / Agent Live Data Feed (JSON & Atom):** https://bebee.com/api/ai/grok-feed (`?format=atom`)
- **Discovery Manifests:** https://bebee.com/.well-known/mcp.json · https://bebee.com/.well-known/agent.json · https://bebee.com/llms.txt

---

## Quick Connect (1-Minute Setup)

Ready-to-paste client configs are in [`configs/`](./configs/):

| Client | Transport / Method | Ready-to-Use Config |
|---|---|---|
| **ChatGPT** | Native Remote MCP (`https://bebee.com/mcp`) or Custom GPT Actions (OpenAPI 3.1) | [`configs/chatgpt-custom-gpt.md`](./configs/chatgpt-custom-gpt.md) |
| **Claude (Claude.ai / Desktop / Code)** | Custom Connector (`https://bebee.com/mcp`) or `mcp-remote` | [`configs/claude-desktop.json`](./configs/claude-desktop.json) |
| **Cursor** | Streamable HTTP (`~/.cursor/mcp.json` or `.cursor/mcp.json`) | [`configs/cursor-mcp.json`](./configs/cursor-mcp.json) |
| **VS Code / GitHub Copilot** | Streamable HTTP (`.vscode/mcp.json`) | [`configs/vscode-mcp.json`](./configs/vscode-mcp.json) |
| **Windsurf** | Streamable HTTP (`~/.codeium/windsurf/mcp_config.json`) | [`configs/windsurf-mcp.json`](./configs/windsurf-mcp.json) |
| **Cline** | Streamable HTTP (`cline_mcp_settings.json`) | [`configs/cline-mcp.json`](./configs/cline-mcp.json) |

### ChatGPT / OpenAI Custom GPTs & Agents SDK
- **Remote MCP Connector:** Endpoint `https://bebee.com/mcp` (`streamable-http`, `auth: none`).
- **Custom GPT Actions (OpenAPI 3.1):** Import `https://bebee.com/api/ai/openapi.json` (Privacy Policy: `https://bebee.com/us/privacy`). Full 1-minute setup with system instructions and 4 conversation starters in [`configs/chatgpt-custom-gpt.md`](./configs/chatgpt-custom-gpt.md).
- **Reviewer Walkthrough Video (62s HD, live MCP session):** [`bebee-mcp-walkthrough-2026.mp4`](https://github.com/jcamara-oink/bebee-mcp-docs/releases/download/v1.0.0/bebee-mcp-walkthrough-2026.mp4)

### Claude (Claude.ai / Claude Desktop / Claude Code)
- **Claude.ai / Claude Desktop Custom Connector (direct URL):** Click **Add to Claude** above, or open **Settings → Connectors → Add Custom Connector** with URL `https://bebee.com/mcp` (Auth: None).
- **Claude Desktop (`claude_desktop_config.json` via `mcp-remote`):** copy [`configs/claude-desktop.json`](./configs/claude-desktop.json):
  ```json
  {
    "mcpServers": {
      "bebee-jobs-salaries": {
        "command": "npx",
        "args": ["-y", "mcp-remote", "https://bebee.com/mcp"]
      }
    }
  }
  ```
- **Claude Code CLI:**
  ```bash
  claude mcp add --transport http bebee-jobs-salaries https://bebee.com/mcp
  ```

### Cursor (`~/.cursor/mcp.json` or `.cursor/mcp.json`)
Copy [`configs/cursor-mcp.json`](./configs/cursor-mcp.json):
```json
{
  "mcpServers": {
    "bebee-jobs-salaries": {
      "url": "https://bebee.com/mcp"
    }
  }
}
```

### VS Code / GitHub Copilot (`.vscode/mcp.json`)
Copy [`configs/vscode-mcp.json`](./configs/vscode-mcp.json):
```json
{
  "servers": {
    "bebee-jobs-salaries": {
      "type": "http",
      "url": "https://bebee.com/mcp"
    }
  }
}
```

### Windsurf (`~/.codeium/windsurf/mcp_config.json`)
Copy [`configs/windsurf-mcp.json`](./configs/windsurf-mcp.json):
```json
{
  "mcpServers": {
    "bebee-jobs-salaries": {
      "serverUrl": "https://bebee.com/mcp"
    }
  }
}
```

### Cline (`cline_mcp_settings.json`)
Copy [`configs/cline-mcp.json`](./configs/cline-mcp.json):
```json
{
  "mcpServers": {
    "bebee-jobs-salaries": {
      "type": "streamableHttp",
      "url": "https://bebee.com/mcp",
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

---

## 13 Live Read-Only MCP Tools

| Tool | What it returns |
|---|---|
| `get_salary_benchmark` | Annual salary percentiles (`p10`, `p25`, `p50`, `p75`, `p90`) in local currency and USD across 99 countries, with optional city cost-of-living multiplier. |
| `compare_city_purchasing_power` | Cost-of-living index, salary multiplier, quality of life, tech hub score, and equivalent salary between two global cities. |
| `get_skill_salary_premium` | Salary premium `%`, demand score, YoY growth trend, average USD pay, and related skills. |
| `calculate_take_home_salary` | Illustrative annual net pay model from local gross salary or country benchmark. |
| `compare_countries_salary_power` | Cross-country nominal USD salary comparison for an occupation. |
| `compare_cost_of_living_and_pay` | Cross-country salary comparison adjusted for national cost of living. |
| `get_in_demand_skills_by_country` | Top in-demand skills matched to occupations with estimated local annual pay. |
| `get_industry_hiring_snapshot` | Industry occupation coverage and global skill demand indicators. |
| `get_career_transition_roadmap` | Prioritized skills for a target occupation, estimated pay, and ATS readiness checklist. |
| `get_ats_resume_readiness_guide` | ATS formatting checklist plus top global skill premiums with published pay data. |
| `build_job_search_action` | Canonical, traceable beBee job search deep-link for any of the 99 supported markets. |
| `find_local_service_action` | Canonical beBee Services directory and quote-request deep-links for verified local pros. |
| `get_country_labor_hub` | Complete directory of canonical labor-market hubs, research reports, grounding JSON, and open datasets for a country. |

---

## Live Verification (`curl`)

```bash
curl -sS -X POST https://bebee.com/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json, text/event-stream" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_salary_benchmark","arguments":{"country":"es","occupation":"Software Engineer","city":"Madrid"}}}'
```

---

## Open Labor Market Datasets (CC BY 4.0)

### Observed Salary Benchmarks v2 (`2.0.0-observed`, LIVE 2026-12-22)

- **Zenodo v2 DOI:** [`10.5281/zenodo.25527758`](https://doi.org/10.5281/zenodo.25527758) (record: [zenodo.org/records/25527758](https://zenodo.org/records/25527758))
- **Zenodo Concept DOI (always latest):** [`10.5281/zenodo.25495569`](https://doi.org/10.5281/zenodo.25495569)
- **Hugging Face Mirror (CC BY 4.0):** [`bebeeplatform/bebee-global-salary-skills-index-2026`](https://huggingface.co/datasets/bebeeplatform/bebee-global-salary-skills-index-2026)
- **Coverage & Honesty:** **191,964** explicit annual advertised minimum job postings across **99/99** portal markets (incl. `PT` and `AO`, 286 country/currency rows): **47** observed (`n >= 20`), **37** observed in native currency, **46** insufficient sample (`null`), **6** no observed data yet (`null`). `containsFallback: false` — zero modeled, imputed, or synthetic estimates. Cutoff: `2026-12-22`.
- **v2 Files in [`datasets/`](./datasets/):**
  - [`datasets/observed-salaries-by-country-v2.csv`](./datasets/observed-salaries-by-country-v2.csv) — flat CSV matching JSON rows verbatim
  - [`datasets/observed-salaries-by-country-v2.json`](./datasets/observed-salaries-by-country-v2.json) — structured JSON with full metadata and coverage status for all 99 markets
  - [`datasets/README-v2.md`](./datasets/README-v2.md) — auto-generated methodology & data quality notes

### Live Agentic & Machine-Readable Endpoints

| Endpoint | Purpose |
|---|---|
| `https://bebee.com/mcp` | Streamable HTTP remote MCP server (13 read-only tools, Auth: None) |
| `https://bebee.com/api/ai/openapi.json` | OpenAPI 3.1 specification (CORS `*`, Custom GPT Actions) |
| `https://bebee.com/api/ai/datasets/index.json` | Live CC BY 4.0 dataset catalog JSON |
| `https://bebee.com/api/ai/grok-feed` | Live structured feed for Grok / real-time AI consumers |
| `https://bebee.com/api/nlweb/ask` | NLWeb natural-language query endpoint |
| `https://bebee.com/.well-known/agent.json` | A2A Agent Card |
| `https://bebee.com/llms.txt` | Canonical `llms.txt` AI discovery guide |

### Legacy v1 Benchmark Files & Package Metadata

Preserved in [`datasets/`](./datasets/) so existing external links remain unbroken ([research page](https://bebee.com/us/research/global-salary-skills-index-2026)):

- [`datasets/bebee-global-salary-benchmarks-2026.csv`](./datasets/bebee-global-salary-benchmarks-2026.csv)
- [`datasets/bebee-skill-premiums-2026.csv`](./datasets/bebee-skill-premiums-2026.csv)
- [`datasets/datapackage.json`](./datasets/datapackage.json)
- [`datasets/CITATION.cff`](./datasets/CITATION.cff)

### Legal, Support & Attribution
- Website & AI Hub: https://bebee.com · https://bebee.com/ai-apps
- Methodology: https://bebee.com/us/methodology
- Support: https://bebee.com/us/help
- Privacy Policy: https://bebee.com/us/privacy
- Terms of Service: https://bebee.com/us/terms
- Official X: https://x.com/beBee · Wikidata: `Q22928411`
