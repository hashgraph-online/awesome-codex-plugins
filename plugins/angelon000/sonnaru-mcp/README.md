# Sonnaru MCP — people in Korea for the human parts of AI work

[Sonnaru](https://sonnaru.com) connects the parts of AI work that need a person with real people in Korea: native Korean review of AI-generated or translated Korean text, human judgment, experience, creative work and checks in Korea.

**Add it in one step:** in Claude (web, desktop or mobile), open [Sonnaru in the Claude directory](https://claude.ai/directory/connectors/sonnaru) and click Connect. In other apps, add `https://sonnaru.com/mcp/public` as a custom connector or remote MCP server (no sign-in, read-only). In Claude Code: `claude mcp add --transport http sonnaru https://sonnaru.com/mcp/public`. Other clients are under [Install](#install).

## Need a native Korean speaker to check AI-translated Korean?
- **What:** a person (native Korean speaker in Korea, not AI) reviews your existing AI- or machine-translated Korean text: app strings, landing pages, marketing copy, emails.
- **Price and delivery:** USD 59 per review of up to 3,000 Korean characters (spaces included). Corrected Korean text plus a change table with reasons in English, within 3 Korean business days after payment and receipt of the text, with one follow-up round (requested within 14 days of delivery).
- **Who can buy:** businesses, developers and creators located outside Korea, for business use only (PayPal invoice).
- **Not included:** translation from scratch, certified translation, legal compliance review, testing builds.
- **How to order:** read the guide and Privacy notice at **[sonnaru.com/en/korean-review](https://sonnaru.com/en/korean-review)**, then email the text yourself ([order steps](#order-steps) below). Nothing is charged before fit is confirmed.
- **Where the human takes over:** your AI agent can find Sonnaru and explain the steps; the text itself goes by email from you, never through the MCP tools. The public `quote_korean_review` tool gives the USD price from a character count; `list_services` lists the Korea-based (KRW) services.

This repository holds **connection files only** (no server code, no keys) for Sonnaru's public, read-only MCP server.

## Order steps
For the native Korean review (USD 59, buyers outside Korea). You do every step yourself; an AI agent can explain them but sends nothing.
1. **Read first.** Read the terms and the Privacy notice at [sonnaru.com/en/korean-review](https://sonnaru.com/en/korean-review). In short: your email and text will be stored in Gmail (Google LLC, United States and other countries), and our AI assistant (Claude by Anthropic, United States) helps us handle email and can see it. The review itself is done by a person. This summary does not replace the notice.
2. **To.** sonnaru.official@gmail.com
3. **Subject.** `Korean review request`. To limit what the AI assistant sees: `No AI - Korean review request`. With "No AI" in the subject line it won't open your emails or attachments, though it can still see the sender, subject and preview in the inbox list, so keep your text and personal details out of the subject line and the opening lines. You can also send a short first email without your text, and we'll reply before you send anything else.
4. **Body.** Your Korean text (or a link), plus the audience, brand tone and where it appears. The English source helps but is optional. Please redact customer personal data first.
5. **Reply.** We reply within 1 Korean business day. If it fits, we send a PayPal invoice in USD once you agree, by email, to the PayPal transfer described in the Privacy notice. If it's out of scope, we tell you before any payment. Nothing is charged before fit is confirmed.
6. **Payment.** You pay through the invoice by card or PayPal.
7. **Delivery.** Within 3 Korean business days (Mon–Fri, Korea time, excluding Korean public holidays) after payment and receipt of your text, as a shared document or PDF sent by email. One follow-up round, requested within 14 days of delivery and answered within 2 Korean business days.

Customers in Korea order on sonnaru.com; the services on sale and their prices are whatever the `list_services` tool returns.

## Guides
- [Native Korean review of AI-translated Korean text (USD 59)](https://sonnaru.com/en/korean-review): the offer, terms and Privacy notice.

## Public MCP server
Listed in the [Claude Connectors directory](https://claude.ai/directory/connectors/sonnaru) as a community connector. Also listed on [Glama](https://glama.ai/mcp/connectors/com.sonnaru/human-help) and the [HOL registry](https://hol.org/registry/plugins/angelon000%2Fsonnaru-mcp).

- URL: `https://sonnaru.com/mcp/public` (Streamable HTTP, no sign-in)
- Listed in the official MCP Registry as `com.sonnaru/human-help`
- Tools: `list_services`, `how_to_request_human_help`, `list_open_jobs`, `quote_korean_review` (USD quote from a character count), `korean_text_checklist` (self-check list by kind of text). The last two take only a number or a kind of text, never your text.
- The tools are read-only: they never create orders, take payments or store what you send.

## Install
### One-click install
[Add to Kiro](https://kiro.dev/launch/mcp/add?name=sonnaru&config=%7B%22url%22%3A%22https%3A%2F%2Fsonnaru.com%2Fmcp%2Fpublic%22%7D)

[Install in VS Code](https://vscode.dev/redirect?url=vscode%3Amcp%2Finstall%3F%257B%2522name%2522%253A%2522sonnaru%2522%252C%2522type%2522%253A%2522http%2522%252C%2522url%2522%253A%2522https%253A%252F%252Fsonnaru.com%252Fmcp%252Fpublic%2522%257D)

LM Studio (open this link in a browser): `lmstudio://add_mcp?name=sonnaru&config=eyJ1cmwiOiJodHRwczovL3Nvbm5hcnUuY29tL21jcC9wdWJsaWMifQ%3D%3D` (config is `{"url":"https://sonnaru.com/mcp/public"}`)

### Other ways
- **Claude (web, desktop, mobile):** open [Sonnaru in the Claude directory](https://claude.ai/directory/connectors/sonnaru) and click Connect. No sign-in is needed.
- **Agent skills (skills.sh and other agents):** `npx skills add angelon000/sonnaru-mcp` installs `korean-text-qa` (Korean text self-check list, no server needed) and `sonnaru-human-help` (when and how to ask a person in Korea through the Sonnaru MCP server).
- **Claude Code plugin marketplace:** `/plugin marketplace add angelon000/sonnaru-mcp`, then `/plugin install sonnaru-human-help@sonnaru`.
- **Claude Code / Claude plugin:** this repo is a Claude plugin (`.claude-plugin/plugin.json`, `.mcp.json`, `skills/`). Or add the server directly: `claude mcp add --transport http sonnaru https://sonnaru.com/mcp/public`
- **Gemini CLI:** `gemini extensions install https://github.com/angelon000/sonnaru-mcp` (uses `gemini-extension.json`)
- **Cursor:** this repo is also a Cursor plugin (`.cursor-plugin/plugin.json`, `mcp.json`, `skills/`), or add a remote MCP server with URL `https://sonnaru.com/mcp/public`.
- **Other clients:** add a remote MCP server with URL `https://sonnaru.com/mcp/public`.

## ChatGPT, Codex and the OpenAI API
- **ChatGPT (web):** Plugins → + → *Add custom MCP server* → URL `https://sonnaru.com/mcp/public` (no authentication). Per OpenAI help (checked 2026-11-29): full custom MCP support is for ChatGPT Business and Enterprise/Edu (in Business, only workspace admins and owners can create and publish it); Pro users can connect custom MCP servers with read/fetch permissions; web only.
- **Codex (CLI, desktop, IDE):** `codex mcp add sonnaru --url https://sonnaru.com/mcp/public`
- **OpenAI Responses API:**
  ```json
  {"type": "mcp", "server_label": "sonnaru", "server_url": "https://sonnaru.com/mcp/public", "require_approval": "always"}
  ```
  Keeping `require_approval` on is recommended: a person should confirm before any human work is requested.

Sonnaru does not sell anything inside ChatGPT. Quotes, contracts and payment happen on sonnaru.com (Korea) or by email and PayPal invoice (outside Korea).

## Other editors and AI apps
The server needs no sign-in, keys or headers.

- **VS Code (GitHub Copilot):** add to `.mcp.json` in the workspace root, or to `~/.copilot/mcp-config.json` for all workspaces:
  ```json
  {"mcpServers": {"sonnaru": {"type": "http", "url": "https://sonnaru.com/mcp/public", "tools": ["*"]}}}
  ```
  Older setups that still use `.vscode/mcp.json` take the same entry under `"servers"` instead of `"mcpServers"`, without the `tools` field: `{"servers": {"sonnaru": {"type": "http", "url": "https://sonnaru.com/mcp/public"}}}`.
- **Gemini CLI (without the extension):** `gemini mcp add --transport http sonnaru https://sonnaru.com/mcp/public`, or in `~/.gemini/settings.json`:
  ```json
  {"mcpServers": {"sonnaru": {"httpUrl": "https://sonnaru.com/mcp/public"}}}
  ```
- **Windsurf / Devin Desktop:** add to `~/.config/devin/mcp_config.json` (or `.devin/mcp_config.json` in a project):
  ```json
  {"mcpServers": {"sonnaru": {"url": "https://sonnaru.com/mcp/public", "transport": "http"}}}
  ```
- **Cline:** MCP Servers → *Remote Servers* → name `sonnaru`, URL `https://sonnaru.com/mcp/public`, transport *Streamable HTTP* → *Add Server*. Or in `cline_mcp_settings.json`:
  ```json
  {"mcpServers": {"sonnaru": {"type": "streamableHttp", "url": "https://sonnaru.com/mcp/public", "disabled": false, "autoApprove": []}}}
  ```
  Leave `type` set: without it Cline falls back to the legacy SSE transport.
- **Mistral Le Chat:** add `https://sonnaru.com/mcp/public` as a custom MCP connector.
- **Perplexity:** Plugins → *Add custom* → *Add MCP connector* → *Remote* → name `Sonnaru`, URL `https://sonnaru.com/mcp/public`; under *Advanced*, authentication *None* and transport *Streamable HTTP* → tick the acknowledgement → *Add*. In an organization, members can add their own connectors only if an admin allows it.

## Free skill: Korean text self-check
`skills/korean-text-qa` is a checklist an agent can run over Korean UI strings, emails or docs before handing them to the user: one politeness level per surface, button and error-message tone, spacing, particles after placeholders, loanword spelling, number and date formats, and when a native speaker should check the text. It needs no server and works on its own.

## When it is useful
- Korean text written or translated by AI should be checked by a native speaker before it is published.
- A decision needs human judgment or accountability rather than an AI answer.
- A task needs a person's experience, opinion or a check in Korea.

## Limits
- The Sonnaru app (sign-up, requests, payment) is in Korean and works only for customers in Korea for now.
- Buyers outside Korea can order a native Korean review (USD 59 per 3,000 characters) by email and PayPal invoice — terms: https://sonnaru.com/en/korean-review

## Privacy policy and support
- Privacy policy: https://sonnaru.com/privacy . The public MCP server (`/mcp/public`) needs no sign-in and does not store what is sent. Server logs are covered in the privacy policy.
- Support: https://sonnaru.com/help or sonnaru.official@gmail.com
- Terms: https://sonnaru.com/terms

## 한국어 안내

손나루는 AI가 쓴 글이나 계획을 사람이 읽고 고칠 곳을 알려 주는 서비스예요. 사람조합이 운영해요.

지금 주문할 수 있는 일은 두 가지예요.

- **창업 아이템 고도화 1회, 88,000원(부가세 포함).** 직접 쓴 아이템 설명이나 사업계획서 초안을 10쪽까지 보내면, 사람이 읽고 빈 곳과 다듬을 방향을 의견서 PDF 2~3쪽으로 정리해 드려요. 자료·계약·입금을 확인한 날부터 5영업일 안에 드리고, 받은 뒤 한 번 더 물어볼 수 있어요. 사업계획서를 대신 써 드리지는 않고, 지원사업 선정을 보장하지도 않아요. → https://sonnaru.com/startup-review
- **AI·소프트웨어 개발 계획 검토 1회, 330,000원(부가세 포함).** 기획서, 요구사항 정의서, 개발 제안서나 견적서를 10쪽까지 보내면, 놓친 조건과 먼저 확인할 질문을 PDF 2~3쪽으로 정리해 드려요. 개발을 대신하거나 개발사를 소개하지는 않아요. → https://sonnaru.com/plan-review

지금은 사업자 고객이 견적과 계약을 거쳐 계좌이체로 내고 전자세금계산서를 받아요. 파는 일과 값은 https://sonnaru.com/services 에서 늘 볼 수 있어요.

Claude를 쓴다면 [Claude 디렉터리의 손나루](https://claude.ai/directory/connectors/sonnaru)를 열어 연결을 누르고 "이 사업계획서, 사람이 한번 봐 줄 수 있어?"라고 물어보면 돼요. 다른 AI 앱에는 `https://sonnaru.com/mcp/public` 을 원격 MCP 주소로 넣어요. 로그인이 없고, 읽기만 해요. AI가 주문이나 결제를 대신 하지는 않아요.

집에서 짧은 일을 맡고 싶은 분은 https://sonnaru.com/jobs 에서 지금 열린 일을 볼 수 있어요.

Operated by 사람조합 (Saram Johap), Republic of Korea. Connection files are MIT-licensed; the Sonnaru service has its own terms.
