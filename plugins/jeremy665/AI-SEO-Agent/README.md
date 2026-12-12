# AI SEO Agent: Free Open-Source SEO + AEO Skill for Claude Code

[![SPONSORED BY E2B FOR STARTUPS](https://img.shields.io/badge/SPONSORED%20BY-E2B%20FOR%20STARTUPS-ff3001?style=for-the-badge&labelColor=black)](https://e2b.dev/startups)

Run a complete technical SEO and AI search (AEO) audit directly from your coding agent. Zero API keys, zero accounts, zero paid tools. MIT licensed.

## Install in Claude Code (2 lines)

```text
/plugin marketplace add jeremy665/AI-SEO-Agent
/plugin install seo-aeo-audit@the-seo-agent
```

Then ask Claude Code:

```text
run an SEO + AEO audit for example.com
```

Or run `/seo-aeo-audit` directly.

### Install from terminal

```bash
claude plugin marketplace add jeremy665/AI-SEO-Agent
claude plugin install seo-aeo-audit@the-seo-agent
```

### Run for $0 with OpenCode CLI (No Paid Claude)

Want to run `seo-overnight-loop` and `seo-aeo-audit` at **$0.00 token cost** with zero API keys and zero credit card? Install OpenCode CLI and pass `--agent opencode` with `--fallback-models`:

```bash
curl -fsSL https://opencode.ai/install | bash
python3 skills/seo-overnight-loop/scripts/run_loop.py \
  --agent opencode \
  --model opencode/flint-40b-free \
  --fallback-models opencode/tinsel-alpha-free,opencode/seaglass-alpha-free \
  --repo . --dist ./dist --origin https://yoursite.com \
  --build-cmd "npm run build" --verify-cmd "npm run check" \
  --out ./seo-loop-free --rounds 20
```

See the full tested setup guide, starter [`opencode/opencode.json`](opencode/opencode.json), and 20-round `$0` vs Paid Claude head-to-head breakdown in [`docs/opencode-zero-dollar.md`](docs/opencode-zero-dollar.md).

### Other coding agents (Cursor, Codex, Antigravity, skills CLI)

Install all skills via the skills CLI:

```bash
npx skills add jeremy665/AI-SEO-Agent
```

Or clone this repo and point your agent at `skills/seo-aeo-audit/SKILL.md` or `skills/seo-overnight-loop/SKILL.md`. All included Python helper scripts use only the Python 3 standard library. Run their unit tests anytime:

```bash
python3 -I skills/seo-aeo-audit/scripts/tests/test_scripts.py
python3 -I skills/seo-overnight-loop/scripts/tests/test_scripts.py
```

## What `seo-aeo-audit` checks (SEO + AEO in one pass)

| Step | What it runs |
| --- | --- |
| Technical SEO & AI crawlers | Checks `robots.txt` per path for `GPTBot`, `OAI-SearchBot`, `ChatGPT-User`, `ClaudeBot`, `Claude-SearchBot`, `Claude-User`, `PerplexityBot`, `Google-Extended`, `Googlebot`, and `Bingbot`, probes your live CDN for silent 403/JS-challenge blocks, flags JS-only SPA shells, checks `<title>`, meta descriptions, H1s, canonicals, `noindex`, JSON-LD schema, pricing-as-plain-text, `llms.txt`, sitemaps, thin pages, and orphan pages across up to 40 crawled URLs. |
| Buyer-question prompts | Builds 20 to 30 unbranded discovery questions split into **buyer words** vs **category words** (covering persona, budget, country, `"best X"`, `"alternatives to"`, `"X vs Y"`, and pricing), plus 5 separate branded accuracy questions. Stops once for you to approve or edit. |
| AI answers | Runs every question through a clean Claude CLI session (empty folder, zero local memory contamination) and generates `seo-audit/paste-pack.md` for ChatGPT, Gemini, Perplexity, Google AI Mode, and Copilot, with 3-sample variance checks on your highest-intent prompts. |
| Scoreboard & share of voice | Separates **mentions**, **own-site citations**, and actual **recommendations** (filtering homonym brand confusion), computes first-place rate, average position, share of voice vs competitors, buyer-word vs category-word gaps, untracked competitors, and open prompts where no vendor wins. |
| Branded fact-check | Compares what AI engines claim about your pricing, tiers, features, and limits against your live site, tracing every wrong claim back to the third-party page cited. |
| Competitor source gaps | Compares cited competitor pages with yours, checks Google organic overlap, and finds the YouTube videos, Reddit threads, best-of lists, and directories recommending competitors without naming you. |
| Ranked fix list & drafts | Writes `seo-audit/report.md` with 5 to 15 evidence-backed SEO + AEO actions, then drafts ready-to-paste buyer-question pages, honest comparison/alternatives pages, FAQ blocks, `robots.txt`/schema patches, and outreach emails under `seo-audit/fixes/`. |
| Rerun over time | Saves everything locally in `seo-audit/` so you can rerun the exact same prompts after shipping fixes and diff what moved. |

## All included MIT skills

| Skill | What it does |
| --- | --- |
| `seo-overnight-loop` | Deterministic autonomous SEO + AEO fix loop with a 10-pillar 0 to 100 scorer, hard regression guardrails, and automatic git keep/revert commits (`rounds.jsonl`, `kept-fixes.diff`, `reverted-diffs/`). |
| `seo-aeo-audit` | Flagship complete SEO + AEO audit: technical SEO, AI crawlers, 20 to 30 buyer-question AI visibility run, competitor source gaps, ranked fix list, and ready-to-paste drafts. |
| `ai-overview-visibility` | Focused check on whether Google's AI Overview cites your site for buyer queries, with verbatim source excerpts and rewrite instructions. |
| `core-update-check` | Audits 12 to 20 live pages against Google core update quality and structure signals, sorting URLs into fix, merge/prune, strengthen, or keep. |
| `seo-workflow` | One full SEO pass: site audit, keyword research, a 30-day calendar, one finished article, and an HTML dashboard with CSV export. |
| `seo-site-audit` | Fast on-page SEO check for titles, metas, H1s, thin pages, and internal links. |
| `seo-keyword-research` | Finds buying-intent keywords with Google Autocomplete, web search, and optional Search Console exports. |
| `seo-content-writing` | Drafts one source-checked article in the format the search query expects. |
| `seo-content-review` | Audits a draft for AI tells, unsupported claims, and keyword stuffing. |
| `seo-backlink-swaps` | Finds relevant sites for link swaps or guest contributions with contact paths. |
| `seo-article-export` | Formats an article into clean Markdown, HTML, and CMS metadata fields. |
| `seo-publish` | Auto-detects Next.js, Astro, Hugo, Jekyll, or Docusaurus blog layout, runs SEO and MDX safety checks, and opens a clean GitHub Pull Request (or publishes via connected MCP CMS tools). |

Every skill is completely standalone. None of the free audit steps call our servers or require an API key.

## What this repo does not do

These skills run one careful snapshot locally on demand. They do not run weekly multi-engine schedules, monitor changes with history, write 30 source-checked SEO + AEO articles a month from live search data, or auto-publish to WordPress, Shopify, Webflow, Wix, Ghost, Framer, or webhooks.

That automated workflow is what [The SEO Agent](https://www.theseoagent.ai/?utm_source=free-skill&utm_medium=github) builds for US$99/mo flat (new accounts can [Start for US$1](https://www.theseoagent.ai/onboarding?utm_source=free-skill&utm_medium=github) for 3 days and their first 3 articles, or install our **live official connector** in one click from the [Claude Directory](https://claude.ai/directory/connectors/the-seo-agent) / [Claude SEO Connector & MCP](https://www.theseoagent.ai/claude-seo-connector)). Each `seo-audit/report.md` includes a single clearly labeled note at the end from our team, and nothing in the free skill depends on a paid account.

## Contributing

Issues and pull requests are welcome: new crawler checks, improved scoring rules, or fixes when search and AI engines change behavior.

## License

MIT. See [LICENSE](LICENSE).
