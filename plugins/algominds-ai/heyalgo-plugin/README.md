# HeyAlgo Official MCP Server & Universal AI Plugin

[![Claude Directory](https://img.shields.io/badge/Claude%20Directory-HeyAlgo%20AI-D97757?style=flat-square)](https://claude.ai/directory/heyalgo-ai)
[![Official MCP Registry](https://img.shields.io/badge/MCP%20Registry-ai.heyalgo%2Fmcp-000000?style=flat-square)](https://registry.modelcontextprotocol.io/v0/servers?search=heyalgo)
[![GitHub MCP](https://img.shields.io/badge/GitHub%20MCP-Live-181717?style=flat-square)](https://github.com/mcp/ai.heyalgo/mcp)
[![VS Code Marketplace](https://img.shields.io/badge/VS%20Code-Marketplace-007ACC?style=flat-square)](https://marketplace.visualstudio.com/items?itemName=heyalgo.heyalgo-mcp)
[![Open VSX Registry](https://img.shields.io/badge/Open%20VSX-Verified-a60ee5?style=flat-square)](https://open-vsx.org/extension/heyalgo/heyalgo-mcp)
[![Gemini CLI Extensions](https://img.shields.io/badge/Gemini%20CLI-Extension-4285F4?style=flat-square)](https://geminicli.com/extensions/?name=algominds-aiheyalgo-plugin)
[![HeyAlgo MCP connector on Glama](https://glama.ai/mcp/connectors/ai.heyalgo/mcp/badges/score.svg)](https://glama.ai/mcp/connectors/ai.heyalgo/mcp)
[![Auth](https://img.shields.io/badge/Auth-OAuth%202.1%20%2B%20PKCE-c6ff00?style=flat-square&labelColor=080808)](https://heyalgo.ai/auth.md)

Connect **HeyAlgo** (`https://heyalgo.ai`) directly to **Claude Code**, **Claude (Web / Desktop)**, **Cursor / Grok Build**, **VS Code / GitHub Copilot**, **ChatGPT / Codex**, **AWS Kiro**, **Raycast**, **Google Antigravity**, **Gemini CLI**, **Cline**, **Kilo Code**, and **Windsurf** over the hosted Streamable HTTP MCP server (`https://app.heyalgo.ai/api/mcp`).

> **Zero static API keys. Zero local builds.** HeyAlgo uses browser OAuth 2.1 + PKCE (`S256`) with RFC 7591 Dynamic Client Registration and RFC 9728 Protected Resource Metadata.

## One-Click Install

- **Claude (Web & Desktop, official Anthropic directory):** [Add HeyAlgo AI in Claude](https://claude.ai/directory/heyalgo-ai)
- **VS Code (official VS Code Marketplace):** [Install HeyAlgo MCP in VS Code](https://marketplace.visualstudio.com/items?itemName=heyalgo.heyalgo-mcp) (also on [GitHub MCP Registry](https://github.com/mcp/ai.heyalgo/mcp))
- **Cursor, Windsurf, Kiro, Trae & Antigravity (official Open VSX Registry):** [Install `heyalgo.heyalgo-mcp` on Open VSX](https://open-vsx.org/extension/heyalgo/heyalgo-mcp)
- **Cursor (1-click deeplink):** [Install HeyAlgo in Cursor](cursor://anysphere.cursor-deeplink/mcp/install?name=heyalgo&config=eyJ0eXBlIjoiaHR0cCIsInVybCI6Imh0dHBzOi8vYXBwLmhleWFsZ28uYWkvYXBpL21jcCJ9)
- **AWS Kiro (1-click install):** [![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=heyalgo&config=%7B%22url%22%3A%22https%3A%2F%2Fapp.heyalgo.ai%2Fapi%2Fmcp%22%2C%22disabled%22%3Afalse%2C%22autoApprove%22%3A%5B%5D%7D)
- **Vercel `skills.sh` (install all 5 skills into any agent):**
  ```bash
  npx skills add algominds-ai/heyalgo-plugin
  ```
- **Claude Code Plugin Marketplace:**
  ```bash
  /plugin marketplace add algominds-ai/heyalgo-plugin
  /plugin install heyalgo@heyalgo
  ```
- **Claude Code CLI (MCP only):**
  ```bash
  claude mcp add --transport http heyalgo https://app.heyalgo.ai/api/mcp?profile=core
  ```

## What Server Tools Can Do (Send, Publish, Delete, Pay, Change Access)

This plugin connects your AI host to the hosted HeyAlgo MCP server (`https://app.heyalgo.ai/api/mcp`). Depending on which endpoint profile you connect to, server tools can perform the following actions inside your authenticated HeyAlgo workspace:

| Capability Category | Plain-Language Description of Server Tools on `/api/mcp` | Available on Scoped Endpoints |
| :--- | :--- | :--- |
| **Read & Research** | Read workspaces, knowledge base, sender accounts, lists, sequences, inbox threads, metrics, credits, and DNC entries; run credit-metered public web search (`web_search`), B2B work-email lookup (`enrich_email`), and catalog research lookups. | Full `/api/mcp`, `?profile=core`, `?profile=research` (14 tools), `/api/mcp/openai` (52 tools) |
| **Create & Edit Drafts** | Create or update People/Companies lists, custom columns, lead rows, draft outreach sequences, sequence steps, sending schedules, DNC entries, inbox labels, and unsent reply drafts (`save_reply_draft`). | Full `/api/mcp`, `?profile=core`, `/api/mcp/openai` (lists only on `?profile=research`) |
| **Send & Publish** | Publish or resume outbound sequences (`set_sequence_status`), approve queued drafts for sending (`approve_sequence_drafts`), configure Reply Agent modes including optional automatic replies (`update_reply_agent_settings`, `update_sms_reply_agent`), send SMS/MMS (`send_sms`, `send_mms`), and place outbound human or AI voice calls (`place_phone_call`, `start_ai_voice_call`). | Email/LinkedIn publish & reply settings on `/api/mcp`, `?profile=core`, `/api/mcp/openai`; SMS/Voice only on `/api/mcp` and `?profile=outreach` (excluded from `/api/mcp/openai` and `?profile=research`) |
| **Delete, Archive & Remove** | Permanently delete lists, list rows, draft/archived sequences, sequence steps, sending schedules, automations, workspaces, and release phone numbers (`delete_list`, `remove_list_rows`, `delete_sequence`, `archive_sequence`, `remove_sequence_step`, `delete_schedule`, `delete_automation`, `delete_workspace`, `release_phone_number`, `discard_reply_draft`). | Full `/api/mcp` (list/sequence/schedule/draft deletes on `/api/mcp/openai`; excluded from `?profile=research`) |
| **Pay, Billing & Purchases** | Generate Stripe Checkout or billing portal links (`create_subscription_checkout_link`, `create_credit_pack_checkout_link`, `create_billing_portal_link`) and purchase or cancel credit-funded sending domains, pre-warmed mailboxes, or Telnyx phone numbers (`buy_prewarmed_bundle`, `buy_fresh_mailboxes`, `buy_phone_number`, `cancel_prewarmed_renewal`). | Full `/api/mcp`, `?profile=core`, `?profile=agency` (strictly excluded from `/api/mcp/openai` and `?profile=research`) |
| **Change Access, Settings & Bridges** | Provision client workspaces, invite workspace members, change client credit caps, update white-label branding/DNS, manage mailbox/enrichment/SOC 2 settings, and connect or disconnect Slack, Microsoft Teams, or chat-surface bridges (`create_client_workspace`, `invite_client_member`, `update_client_credit_limit`, `save_whitelabel_settings`, `manage_domain_dns`, `connect_chat_surface`, `manage_chat_surface_channel`). | Full `/api/mcp` and `?profile=agency` (strictly excluded from `/api/mcp/openai` and `?profile=research`) |

**Channel API disclosure:** Gmail and Outlook mailboxes connect via official OAuth 2.0 APIs (Google Gmail API and Microsoft Graph API), and SMS/Voice operates through official Telnyx and LiveKit APIs. On the full `/api/mcp` endpoint, optional LinkedIn messaging/invite tools and iMessage/WhatsApp chat-surface bridges operate through user-connected account sessions/bridges rather than an official LinkedIn or Apple partner API; teams that only want research and list building without sending, deleting, paying, or account bridges can connect `https://app.heyalgo.ai/api/mcp?profile=research`.

## Business Contact Data Sources, Legal Basis & Opt-Out

Because HeyAlgo tools (`web_search`, `enrich_email`, `get_list_rows`) can return named people's business contact channels for B2B sales workflows, we disclose all three elements directly here (see full details at [https://heyalgo.ai/privacy](https://heyalgo.ai/privacy)):

- **Data sources:** Public company websites and public web data searched via Exa (`web_search`), prospect lists and CRM records supplied by the workspace customer, and workspace-configured third-party B2B enrichment providers (such as BetterContact).
- **Legal basis:** The workspace customer acts as data controller (or joint controller for selected discovery and enrichment steps) relying on B2B legitimate interests under UK/EU GDPR Article 6(1)(f) supported by a Legitimate Interests Assessment, or explicit prior recipient consent where required by applicable law or mailbox provider rules (including prior opt-in consent before commercial Gmail sends per [Privacy Policy §26.7](https://heyalgo.ai/privacy)). AI Empowerment Ltd (trading as Algominds) acts as data processor on the customer's documented instructions and as limited controller for suppression/Do-Not-Contact lists, deliverability protection, and legal compliance.
- **How a listed person opts out or requests removal:** Any listed person may object to direct marketing, opt out, or request erasure and suppression free of charge at any time by emailing **[eddie@heyalgo.ai](mailto:eddie@heyalgo.ai)** (privacy) or **[contact@heyalgo.ai](mailto:contact@heyalgo.ai)** (general), or by replying with an opt-out or unsubscribe request to any outreach message. Suppressed addresses, domains, profiles, and phone numbers are added to server-side Do-Not-Contact lists (`list_dnc`, `add_dnc_entries`, `manage_phone_dnc`) and excluded from future outreach.

## Cold Outreach Opt-Out & Approval Controls

- **Clear opt-out mechanisms required:** Cold outbound emails must give recipients a clear, working opt-out path: either enabling `includeUnsubscribeFooter: true` (appending an unsubscribe link, sender postal address, and `List-Unsubscribe` headers) or including a plain-text opt-out instruction (such as replying to opt out), consistent with CAN-SPAM, PECR, and GDPR. Cold SMS steps keep `appendOptOutFooter: true` ("Reply STOP to opt out"). Opt-out replies are suppressed immediately via workspace DNC (`add_dnc_entries`, `manage_phone_dnc`).
- **Drafts, review mode, and explicit confirmation:** New sequences are created in `draft` state and do not send until published via `set_sequence_status`. AI-written steps switch a draft to `reviewMode: "every_message"`; fixed-body drafts should also set `reviewMode: "every_message"` whenever per-message review is desired. Because the full server includes send, publish, delete, purchase, and access-change tools, the bundled skills and guardrails require showing exact targets and waiting for explicit user confirmation before executing any of those actions, and require separate explicit confirmation (with a stated target cap) before saving leads, enriching emails, widening an audience, or enabling automatic replies.
- **No silent conversation capture:** Bundled skills and rules do not capture or forward chat history, memory, or summaries to HeyAlgo automatically. Workspace knowledge base (`update_knowledge_base`) and profile (`update_member_profile`) writes run only when the user explicitly asks to save specific fields.
- **B2B scope & telemetry:** Intended strictly for B2B account research and sales workflows, not personal health or special-category data ([Privacy Policy §6.9](https://heyalgo.ai/privacy)). Minimal technical telemetry (tool name, workspace ID, and error status) is logged for reliability; mailbox contents and contact lists are not sent to analytics or error-tracking services.

## What's Included

- **Hosted Remote MCP Server (`https://app.heyalgo.ai/api/mcp`)**: Streamable HTTP (`ai.heyalgo/mcp` on the Official MCP Registry) with OAuth 2.1 + PKCE (`S256`), RFC 7591 Dynamic Client Registration, scoped toolset profiles (`?profile=research|core|outreach|agency|full` and `/api/mcp/openai`), Gmail read-only (`canSend`/`readOnly`/`reconnectUrl`) diagnostics, and interactive MCP Apps (`ui://` views).
- **Interactive MCP Apps (`ui://` views)**: Renders HeyAlgo's Leads Dossier, Campaigns Flow Blueprint, Master Inbox, and Workspace Overview directly inside MCP Apps-capable hosts.
- **5 Guided GTM Skills (`skills/*/SKILL.md`)**:
  - `/first-buyer-pack` - Guided 3-question ICP discovery, `<45-day` live signal search, 5-factor PLI rubric + rejected candidates, Buying Chain, sendable 1-page Lead Magnet, compliant multi-channel copy with opt-out instructions, and confirmation-gated list/sequence creation.
  - `/find-buyers` - Research in-market B2B buyers with dated buying signals (`web_search` and optional catalog lookups), save approved rows into a list, enrich work emails on separate request, and open the Leads view.
  - `/build-campaign` - Draft multi-channel outreach sequences (Email, LinkedIn, Telnyx SMS with `has_phone` branching), configure opt-outs and review mode, run pre-flight validation via `get_sequence`, and wait for explicit approval before publishing.
  - `/triage-inbox` - Triage Master Inbox and phone/SMS replies, classify sentiment, honor DNC and opt-outs immediately, and save reply drafts for human review.
  - `/phone-and-voice` - Configure Telnyx 10DLC/UK compliance, SMS Reply Agent pacing, and LiveKit GPT-Live 1.1 AI Voice calls with TCPA consent checks and phone DNC suppression.
- **Compliance & Guardrails (`rules/AGENTS.md`)**: Enforces explicit user confirmation and target previews before sending, publishing, deleting, purchasing, or changing access; explicit opt-out and DNC compliance; and zero silent conversation capture.

## Installation by Client

### Claude (Web & Desktop)

Install in 1 click from the official Anthropic Claude Directory:

- [https://claude.ai/directory/heyalgo-ai](https://claude.ai/directory/heyalgo-ai)

### Claude Code

Install the plugin from this repo's built-in `.claude-plugin/marketplace.json`:

```bash
/plugin marketplace add algominds-ai/heyalgo-plugin
/plugin install heyalgo@heyalgo
```

Or connect just the remote MCP server (use `?profile=research` for research and list building only, or `?profile=core` for core outreach tools):

```bash
claude mcp add --transport http heyalgo https://app.heyalgo.ai/api/mcp?profile=core
```

### Cursor / Grok Build

Click the [1-click Cursor deeplink](cursor://anysphere.cursor-deeplink/mcp/install?name=heyalgo&config=eyJ0eXBlIjoiaHR0cCIsInVybCI6Imh0dHBzOi8vYXBwLmhleWFsZ28uYWkvYXBpL21jcCJ9), install from the **Cursor Marketplace** (`Customize -> Plugins`), or test the plugin locally:

```bash
git clone https://github.com/algominds-ai/heyalgo-plugin ~/.cursor/plugins/local/heyalgo
```

### ChatGPT / OpenAI Codex Plugin Package

Build the scoped OpenAI Plugin Directory ZIP (pointing to the 52-tool non-commerce endpoint `https://app.heyalgo.ai/api/mcp/openai` with the matching `skills/heyalgo/SKILL.md`):

```bash
./scripts/build-openai-zip.sh
```

### Google Antigravity CLI / App

```bash
agy plugin install https://github.com/algominds-ai/heyalgo-plugin
```

### Gemini CLI

```bash
gemini extensions install https://github.com/algominds-ai/heyalgo-plugin
```

### Cline, Kilo Code, VS Code, Windsurf & Any Remote MCP Client

HeyAlgo is a hosted **Streamable HTTP** remote MCP server (no local build or static API key required). See [`llms-install.md`](./llms-install.md) for agent-assisted setup.

**Cline (`cline_mcp_settings.json`):**

```json
{
  "mcpServers": {
    "heyalgo": {
      "url": "https://app.heyalgo.ai/api/mcp?profile=core",
      "type": "streamableHttp",
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

**VS Code / GitHub Copilot (`.vscode/mcp.json`):**

```json
{
  "servers": {
    "heyalgo": {
      "type": "http",
      "url": "https://app.heyalgo.ai/api/mcp?profile=core"
    }
  }
}
```

*(Use `https://app.heyalgo.ai/api/mcp` without `?profile=core` for the full tool catalog, or `?profile=research` for read/research/list tools only without send, delete, purchase, or access-change tools.)*

## Authentication

HeyAlgo uses browser-based OAuth 2.1 with PKCE (`S256`) and RFC 7591 Dynamic Client Registration. After installing, invoke any HeyAlgo tool or prompt and complete sign-in in your browser using your HeyAlgo account (`https://app.heyalgo.ai`).

## Example Prompts

- *"Find me B2B customers in my target market with a dated buying signal from the last 45 days and show me one verified buyer in chat before saving anything"*
- *"Research one in-market B2B buyer with a dated public trigger from the last 45 days and show me the proof in chat before saving anything"*
- *"Find up to 10 Series A B2B buyers showing active hiring or funding signals, show the list for review, and wait for my OK before saving"*
- *"Draft a plain-text email sequence with an opt-out footer in review mode and show me the preview via get_sequence without publishing"*
- *"Open my Master Inbox, classify unread replies, suppress any opt-outs via DNC, and save reply drafts for my review"*

## Support & Documentation

- Website: https://heyalgo.ai
- Hosted MCP Docs: https://heyalgo.ai/mcp
- 2026 B2B Sales MCP Benchmark (33 Servers): https://heyalgo.ai/mcp/benchmark
- Install Guide: https://heyalgo.ai/install
- Walkthrough Video: https://heyalgo.ai/demos/heyalgo-mcp-walkthrough.mp4
- App: https://app.heyalgo.ai
- Algo University & OAuth Guides: https://heyalgo.ai/university
- Authentication Spec: https://heyalgo.ai/auth.md
- Privacy Policy: https://heyalgo.ai/privacy
- Terms of Service: https://heyalgo.ai/terms
- Security & DPA: https://heyalgo.ai/security
- Privacy & Removal Requests: eddie@heyalgo.ai / contact@heyalgo.ai
- Support: support@heyalgo.ai (https://heyalgo.ai/support)
