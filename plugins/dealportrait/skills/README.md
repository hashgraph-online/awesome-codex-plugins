# DealPortrait Agent Skills

[![skills.sh](https://img.shields.io/badge/skills.sh-npx%20skills%20add%20dealportrait%2Fskills-E8381B?style=flat-square)](https://skills.sh/)
[![Official MCP Registry](https://img.shields.io/badge/MCP%20Registry-com.dealportrait%2Fmcp%20v1.5.2-111110?style=flat-square)](https://registry.modelcontextprotocol.io/v0.1/servers?search=com.dealportrait/mcp)
[![Glama MCP Connector](https://img.shields.io/badge/Glama-Verified%20MCP%20Connector-2563EB?style=flat-square)](https://glama.ai/mcp/connectors/com.dealportrait/mcp)
[![License: MIT](https://img.shields.io/badge/License-MIT-16A34A?style=flat-square)](./LICENSE)

Open, auditable **Agent Skills (`SKILL.md`)** that teach AI coding and business agents (**Claude Code**, **Cursor**, **Codex**, **Antigravity**, **OpenClaw**, and any [Agent Skills](https://agentskills.io) compatible client) how to turn a prospect URL and discovery notes into studio-grade B2B sales proposals, agency retainer pitches, audit-to-offer decks, and CFO-ready SaaS ROI business cases.

**Dual-mode by design:**
- **Standalone mode (zero setup):** Every skill produces a complete, grounded commercial brief, executive proposal, scope matrix, or transparent ROI model in clean Markdown or standalone interactive HTML without requiring any external account.
- **Interactive publishing mode (optional free MCP):** When connected to the hosted **DealPortrait MCP** (`https://mcp.dealportrait.com/mcp`, OAuth 2.1, free tier with 2 live rooms), the same skill extracts the prospect's real Brand Kit, builds a hosted interactive proposal web app with live `<RoiCalculator />` and `<ScopeBuilder mode="accept" />`, runs desktop/mobile screenshot QA, and tracks buyer engagement and `?u=` forwards.

Pure Markdown and clean reference playbooks. Zero obfuscated scripts, zero telemetry, zero remote prompt fetching.

## Quick Install

### All Skills (`skills.sh` / Vercel Skills CLI)

Works across Claude Code, Cursor, Codex, Antigravity, Windsurf, Goose, and 30+ agent runtimes:

```bash
npx skills add dealportrait/skills -g
```

### Install a Single Skill

```bash
# Flagship B2B proposal architect
npx skills add dealportrait/skills --skill b2b-sales-proposal -g

# Agency, studio, and fractional retainer pitches
npx skills add dealportrait/skills --skill agency-retainer-pitch -g

# Technical, SEO, UX, AI, or security audit -> paid implementation offer
npx skills add dealportrait/skills --skill audit-to-offer -g

# CFO-ready SaaS business case & interactive ROI calculator
npx skills add dealportrait/skills --skill saas-roi-business-case -g

# End-to-end B2B proposal pipeline + buyer-signal follow-up autopilot (CLI or MCP)
npx skills add dealportrait/skills --skill proposal-autopilot -g

# 1:1 ABM outbound proposal campaign & Master Blueprint batch builder (5 to 25+ accounts)
npx skills add dealportrait/skills --skill abm-proposal-campaign -g
```

### Claude Code Plugin Marketplace

```text
/plugin marketplace add dealportrait/skills
```

### OpenClaw / ClawHub

```bash
clawhub install b2b-sales-proposal
clawhub install proposal-autopilot
clawhub install abm-proposal-campaign
```

## Example Prompts (Standalone or Connected to DealPortrait MCP / CLI)

### 1. Standalone Proposal or CFO Business Case (Zero Account Required)
```text
Use the saas-roi-business-case skill. Read ./discovery-notes.md and https://taktfleet.io,
then build a CFO-ready business case in Markdown with a conservative/base/upside payback
table and separate executive summaries for Operations, Finance, and IT Security.
```

### 2. Live Co-Branded Retainer Deal Room (With Free DealPortrait MCP or CLI)
```text
Use the agency-retainer-pitch skill with my DealPortrait MCP tools:
1. Call get_seller_playbook and upsert_prospect for "TaktFleet" (https://taktfleet.io).
2. Draft an unpublished interactive retainer room (auto_publish: false) with 90-day
   milestones, Good/Better/Best ScopeBuilder tiers, and F5 fullscreen call slides.
3. Run lint_deck and desktop + mobile preview_deck_screenshot before returning the link.
```

### 3. Curated 10-to-25 Account ABM Wave via CLI (Zero Extra LLM Cost Per Room)
```bash
npm install -g dealportrait
dealportrait login
dealportrait blueprints dry-run <blueprint_id> --file ./cohort-accounts.json
dealportrait blueprints render <blueprint_id> --file ./cohort-accounts.json --json
```

## Included Skills

| Skill | Best For | Key Commercial Playbook | References |
| :--- | :--- | :--- | :--- |
| [`b2b-sales-proposal`](./skills/b2b-sales-proposal/SKILL.md) | Founders, AEs, consultancies, and agencies pitching bespoke B2B deals | 6-step workflow: seller grounding, prospect intelligence, 70/30 structure, interactive ROI & click-to-accept scope, editorial design canon, and visual QA | [`design-and-copy-canon.md`](./skills/b2b-sales-proposal/references/design-and-copy-canon.md) · [`dealportrait-mcp-publish.md`](./skills/b2b-sales-proposal/references/dealportrait-mcp-publish.md) |
| [`agency-retainer-pitch`](./skills/agency-retainer-pitch/SKILL.md) | Dev shops, design studios, AI consultancies, and fractional advisors | Dedicated squad & 90-day milestone framing, Good/Better/Best interactive scope tiers, team bios, and clean handover guarantees | [`retainer-scope-patterns.md`](./skills/agency-retainer-pitch/references/retainer-scope-patterns.md) |
| [`audit-to-offer`](./skills/audit-to-offer/SKILL.md) | Agencies and specialists converting free or paid audits into retainers | Evidence-first scorecard, inline SVG architecture/diagnostic visuals, P0/P1/P2 remediation roadmap, and Phase 1 / Phase 2 commercial bridge | [`scorecard-and-svg-guide.md`](./skills/audit-to-offer/references/scorecard-and-svg-guide.md) |
| [`saas-roi-business-case`](./skills/saas-roi-business-case/SKILL.md) | B2B SaaS AEs, solutions engineers, and Champions selling to CFOs | Grounded Cost-of-Inaction model, conservative/base/upside sensitivity table, transparent ROI formula sliders, and buying-committee role tabs | [`roi-assumptions-playbook.md`](./skills/saas-roi-business-case/references/roi-assumptions-playbook.md) |
| [`proposal-autopilot`](./skills/proposal-autopilot/SKILL.md) | Agencies, consultancies, founders, and OpenClaw / Claude Code users running recurring outbound & follow-ups | Closed-loop pipeline: account research, 70/30 draft generation, lint + screenshot QA, privacy-redacted buyer-signal monitoring, and human-approved warm follow-up drafts (CLI or MCP) | [`signal-followup-playbook.md`](./skills/proposal-autopilot/references/signal-followup-playbook.md) |
| [`abm-proposal-campaign`](./skills/abm-proposal-campaign/SKILL.md) | GTM/RevOps agencies, outbound teams, and founders pitching a vertical cohort (5 to 25+ accounts) | Cohort Offer Playbook isolation, verified shortlist gate, 5-tier blocked-site Brand Kit fallback, Master Blueprint sign-off, deterministic batch rendering, Contact Sheet QA, and RFC-4180 sequencer CSV export | [`campaign-blueprint-playbook.md`](./skills/abm-proposal-campaign/references/campaign-blueprint-playbook.md) |

## See Live Output (No Signup Required)

Explore three real interactive Buyer Rooms built with these exact workflows (scroll the web view, press **F5** for fullscreen slides, test the ROI calculator, and inspect scope selection):

| Live Sample Room | Matching Skill | Live URL |
| :--- | :--- | :--- |
| **Formwerk Studio / TaktFleet** (Berlin & Zurich engineering squad retainer) | `agency-retainer-pitch` | https://dealportrait.com/agency-retainer |
| **Northern Clinics AB** (Multi-site Nordic healthcare SaaS business case) | `saas-roi-business-case` | https://dealportrait.com/northern-clinics |
| **Claire Vance Advisory / Brevik Treasury** (Fractional 90-day product & pricing reset) | `b2b-sales-proposal` / `audit-to-offer` | https://dealportrait.com/fractional-advisory |

## Optional: Pair with DealPortrait MCP (Free Tier)

Skills give your agent commercial craft (**know-how**). The hosted DealPortrait MCP gives your agent live publishing, Brand Kit extraction, Visual Studio editing, and buyer signal tracking (**hands**).

Add this to your MCP config (Cursor, Claude Code, Antigravity, Windsurf, or any Streamable HTTP MCP client):

```json
{
  "mcpServers": {
    "dealportrait": {
      "type": "http",
      "url": "https://mcp.dealportrait.com/mcp"
    }
  }
}
```

On first tool call, your client completes OAuth 2.1 + PKCE sign-in automatically (no API keys to paste). Create a free workspace (2 live rooms included, no card required) at [app.dealportrait.com/register](https://app.dealportrait.com/register).

For full MCP plugin manifests (`.mcp.json`, Cursor `.mdc` rules, slash commands, and `server.json`), see [dealportrait/dealportrait-mcp](https://github.com/dealportrait/dealportrait-mcp).

## Optional: Pair with DealPortrait CLI (Local Shell Agents)

For terminal and local agent runtimes (**OpenClaw**, **Claude Code**, **Codex CLI**, or CI) without configuring MCP JSON, use the official MIT-licensed CLI:

```bash
npm install -g dealportrait
dealportrait login
```

See [dealportrait/cli](https://github.com/dealportrait/cli) and [CLI Documentation](https://dealportrait.com/docs/cli/).

## Why Skills + MCP Work Better Together

| Layer | What It Provides |
| :--- | :--- |
| **Agent Skills (`dealportrait/skills`)** | Progressive-disclosure commercial playbooks, editorial anti-slop typography and contrast rules, stakeholder mapping, and conservative ROI modeling. |
| **DealPortrait MCP (`mcp.dealportrait.com/mcp`)** | Prospect website scraping and WCAG Brand Kit extraction, 70/30 Master Offer cloning, live hosted web proposals with F5 slide mode, interactive `<RoiCalculator />` and `<ScopeBuilder mode="accept" />`, Visual Studio editability, desktop/mobile screenshot QA, and `?u=` forward telemetry. |

## Links & Support

- **Agent Skills Documentation:** https://dealportrait.com/docs/agent-skills/
- **Official CLI (`npm install -g dealportrait`):** https://github.com/dealportrait/cli
- **CLI Documentation:** https://dealportrait.com/docs/cli/
- **MCP Server Documentation:** https://dealportrait.com/docs/mcp-server/
- **MCP & Open Plugin Repository:** https://github.com/dealportrait/dealportrait-mcp
- **Website:** https://dealportrait.com
- **Create Free Account:** https://app.dealportrait.com/register
- **LLM Knowledge Index:** https://dealportrait.com/llms.txt
- **Support:** hello@dealportrait.com
