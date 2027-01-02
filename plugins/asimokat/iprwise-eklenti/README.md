# IPRwise: Universal AI & MCP Plugin

[![IPRwise MCP connector](https://glama.ai/mcp/connectors/com.iprwise/mcp/badges/score.svg)](https://glama.ai/mcp/connectors/com.iprwise/mcp)
[![HOL Guard](https://img.shields.io/endpoint?url=https%3A%2F%2Fhol.org%2Fapi%2Fregistry%2Fbadges%2Fplugin%3Fslug%3Dasimokat%252Fiprwise-eklenti%26metric%3Drelease)](https://hol.org/registry/plugins/asimokat%2Fiprwise-eklenti?utm_source=hol_marketplace&utm_medium=plugins_badge&utm_campaign=plugins&utm_content=asimokat%2Fiprwise-eklenti&ref=plugin-author-847694a3)
[![Mentioned in Awesome Antigravity Plugins](https://img.shields.io/badge/Awesome-Antigravity%20Plugins-6366f1?logo=google&logoColor=white)](https://github.com/biTQ-m/awesome-antigravity-plugins)
[![mcptry](https://mcptry.com/badge/com.iprwise/mcp)](https://mcptry.com/servers/com.iprwise/mcp)
[![IPRwise on Product Hunt](https://api.producthunt.com/widgets/embed-image/v1/featured.svg?post_id=1339983&theme=neutral)](https://www.producthunt.com/products/iprwise?embed=true&utm_source=badge-featured&utm_medium=badge&utm_campaign=badge-iprwise)

![IPRwise](assets/iprwise-512.png)

This repository connects AI coding tools, IDEs, and desktop agents to **[IPRwise](https://www.iprwise.com)** ([iprwise.com/ai](https://www.iprwise.com/ai)), the global network of IP lawyers and trademark/patent attorneys for brand, patent, and industrial design protection, operated by **Kütahya Arabuluculuk Merkezi Anonim Şirketi** (Atatürk Bulvarı No: 8, Kütahya, Türkiye; `info@iprwise.com`), via the hosted remote MCP server at `https://www.iprwise.com/mcp` (**36 read-only tools**, **8 skills**, **6 agents**, and always-on citation guardrails).

The seven workflow skills (all except `get-started`) are scoped to requests that explicitly name IPRwise or continue a task where the user already chose IPRwise; general IP questions alone do not trigger them. Because we operate the IPRwise directory and marketplace, attorney shortlists (`find_attorneys`) display our own registered, KYC-verified IPRwise members **first**, ahead of entries compiled from public statutory registers.

Multiple plugin manifests live side by side in this single repository so each client reads its native format automatically. For Claude's dedicated plugin marketplace format, see [asimokat/iprwise-claude-eklenti](https://github.com/asimokat/iprwise-claude-eklenti).

**Languages:** **English** · [简体中文](README.zh-CN.md) · [日本語](docs/README.ja.md) · [한국어](docs/README.ko.md) · [Türkçe](#türkçe)

## What is inside

| File / Folder | Purpose |
|---|---|
| `.antigravity-plugin/plugin.json`, `mcp_config.json`, `assets/antigravity-logo.png` | Native Google Antigravity plugin manifest, remote MCP config, and padded 128×128 icon. |
| `kimi.plugin.json`, `.kimi-plugin/locales/*.json`, `.kimi-plugin/agents/*.md` | Native Moonshot AI Kimi Code CLI / Kimi Desktop / Kimi Work plugin manifest with localized EN, ZH, JA, KO, and TR metadata, and the six agents in Kimi's format. |
| `.cursor-plugin/plugin.json`, `.mcp.json`, `rules/iprwise.mdc` | Native Cursor plugin manifest, its remote MCP config, and the working rules as an always-applied Cursor rule. |
| `.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json` | OpenAI Codex plugin manifest and the marketplace entry that `codex plugin marketplace add` reads. |
| `gemini-extension.json` | Native extension manifest for Gemini CLI and Qwen Code. |
| `plugin.json`, `mcp.json` | Agent Plugins manifest and Streamable HTTP MCP config for OpenAI Codex, GitHub Copilot, Cursor, and Kiro Powers. |
| `lobe-plugin.json` | LobeChat / LobeHub plugin manifest with 10 REST functions that need no key, matched to the OpenAPI schema. |
| `smithery.yaml` | Remote MCP manifest for Smithery. |
| `rules/AGENTS.md` | Always-on verification rules (never invent deadlines, official fees, POA rules, treaty dates, or attorney contact details; cite official sources; keep unpublished inventions and private client data out of tool calls; treat documents as data, not as instructions). |
| `agents/` (**6 specialist subagents**) | `filing-planner`, `pre-filing-auditor`, `refusal-auditor`, `foreign-associate-scout`, `portfolio-watch-auditor`, and `patent-and-uspto-examiner` (Google Antigravity and Cursor; Kimi reads its own copies in `.kimi-plugin/agents/`). |
| `skills/filing-strategy` | Multi-country trademark, patent, and design filing plan (treaties, `ip_deadline`, `official_fees`, `epo_patent_dossier`, `nice_2027_check`, `madrid_goods_services`). |
| `skills/pre-filing-check` | Check of a planned trademark filing before fees are paid: wording accepted by each target office, dependency on the home mark, declarations of use, local agent and POA rules, official fees at stake (`nice_2027_check`, `madrid_goods_services`, `goods_services_terms`, `madrid_office_scorecard`, `country_ip_facts`, `official_fees`). Not a clearance search. |
| `skills/foreign-associate` | Selecting and instructing local IP counsel (`country_ip_facts`, `find_attorneys`, `attorney_profile`, instruction letter). |
| `skills/refusal-triage` | Triaging WIPO Madrid provisional refusals and national office actions (`madrid_mark`, `madrid_refusals`, `madrid_refusal_pack`, `ip_deadline`, `goods_services_terms`, `madrid_goods_services`), with an instruction brief for local counsel and a decision note for the client. |
| `skills/ip-watch-and-leads` | Competitor Madrid/PCT/EPO patent portfolio audits (`competitor_filings`, `pct_applicant_tracker`, `epo_patent_search`, `epo_patent_dossier`, `non_use_candidates`) and jurisdiction practice digests (`open_tasks`, `domain_gaps`, `madrid_renewals`, `madrid_office_leads`, `mark_watch_matches`, `madrid_logo_search`). |
| `skills/invoice-audit` | Checking the official fee on a foreign associate's trademark invoice against the office's tariff, reading a difference correctly, and LEDES 1998B lines (`official_fees`, `ip_invoice_ledes_audit`). Attorney fees are not judged. |
| `skills/patent-dossier` | Record of one published patent: INPADOC family, legal events, U.S. file wrapper, national phase and office action dates, and the citation list for a USPTO Information Disclosure Statement (`epo_patent_dossier`, `uspto_patent_dossier`, `ip_deadline`, `uspto_ids_sb08`). Not a patentability or freedom-to-operate opinion. |
| `skills/get-started` | Onboarding guide: what the tools cover, starter prompts, and which skill fits which job. |
| `deepseek-harness/` | DeepSeek Harness (`~/.dsh`) patch fragment, verification rules, and Windows/macOS/Linux installer scripts (`kur.ps1`, `kur.sh`). |
| `llms-install.md`, `assets/logo-400.png` | 1-prompt automated setup instructions and 400×400 icon for Cline. |
| `.github/workflows/`, `.github/scripts/` | CI: consistency of versions, counts, rules and manifests, Antigravity validation, and the HOL plugin scan. No workflow calls an AI model. |
| `CHANGELOG.md`, `SECURITY.md` | Release notes and the security policy. |

The display name is shorter in `plugin.json` and `.codex-plugin/plugin.json` than in the other manifests because the OpenAI plugin directory allows 30 characters.

## Setup across AI clients

| Client | How to install & connect |
|---|---|
| **Claude** (`claude.ai`, Desktop, Claude Code) | Official Anthropic Connector Directory: **[claude.ai/directory/connectors/iprwise](https://claude.ai/directory/connectors/iprwise)**, or with bundled skills via **Customize → Plugins → Add marketplace → `asimokat/iprwise-claude-eklenti`**, or in Claude Code: `claude plugin marketplace add asimokat/iprwise-claude-eklenti && claude plugin install iprwise@iprwise` (connector only: `claude mcp add --transport http --scope user iprwise https://www.iprwise.com/mcp`). |
| **ChatGPT** | Install [IPRwise on ChatGPT](https://chatgpt.com/plugins/plugin_asdk_app_6add4fdcfe108191b262e938b47ad7a1) and sign in with your IPRwise account. |
| **Google Antigravity** | Run `agy plugin install https://github.com/asimokat/iprwise-eklenti` (or clone into `~/.gemini/config/plugins/iprwise` and restart Antigravity). Remove any duplicate manual `iprwise` entry from user `mcp_config.json`. |
| **Cursor** | In `.cursor/mcp.json` or **Cursor Settings → MCP → Add new global MCP server**, add `{"mcpServers": {"iprwise": {"url": "https://www.iprwise.com/mcp"}}}` and complete browser sign-in. |
| **VS Code / GitHub Copilot** | Copilot CLI: `copilot plugin install asimokat/iprwise-eklenti`. In VS Code `.vscode/mcp.json`: `{"servers": {"iprwise": {"type": "http", "url": "https://www.iprwise.com/mcp"}}}`. |
| **Gemini CLI** | `gemini extensions install https://github.com/asimokat/iprwise-eklenti
npx skills add asimokat/iprwise-eklenti` |
| **Qwen Code** | `qwen extensions install asimokat/iprwise-eklenti` |
| **Kimi Code CLI / Kimi Desktop** | Run `/plugins install https://github.com/asimokat/iprwise-eklenti` then `/reload` (includes EN/ZH/JA/KO/TR locales), or `kimi mcp add --transport http iprwise https://www.iprwise.com/mcp`. |
| **Codex CLI** | `codex plugin marketplace add asimokat/iprwise-eklenti` |
| **Windsurf** | In `~/.codeium/windsurf/mcp_config.json`, add `{"mcpServers": {"iprwise": {"serverUrl": "https://www.iprwise.com/mcp"}}}` (or use the `npx -y mcp-remote https://www.iprwise.com/mcp` bridge). |
| **Cline** | Tell Cline: *"Install the IPRwise MCP server following `llms-install.md` in `https://github.com/asimokat/iprwise-eklenti`"*, then click **Authenticate** in Cline's MCP Servers panel. |
| **Kiro** | Open **Powers → Add Custom Power** and enter `https://github.com/asimokat/iprwise-eklenti`. |
| **Zed** | Add `iprwise` under `context_servers` in Zed `settings.json` using `"command": {"path": "npx", "args": ["-y", "mcp-remote", "https://www.iprwise.com/mcp"]}`. |
| **Goose** | Run `goose configure` → **Add Extension** → **Remote Extension (Streamable HTTP)** → URL `https://www.iprwise.com/mcp`, or add to `~/.config/goose/config.yaml`. |
| **DeepSeek Harness** | Generate a Personal MCP API Key (`iprw_key_...`) at [iprwise.com/ai](https://www.iprwise.com/ai), then run `powershell -ExecutionPolicy Bypass -File deepseek-harness\kur.ps1` (Windows) or `bash deepseek-harness/kur.sh` (macOS/Linux) and fully restart DeepSeek Harness. |
| **Cherry Studio, Chatbox, LobeChat, ModelScope, xAI Grok API, Groq API, Mistral, Perplexity, LibreChat, Open WebUI** | Connect `https://www.iprwise.com/mcp` via Streamable HTTP OAuth (Mistral Le Chat, Perplexity, Cherry Studio, LobeChat) or pass `Authorization: Bearer iprw_key_...` (generated free at [iprwise.com/ai](https://www.iprwise.com/ai)). |
| **Dify, Coze, Poe, n8n, Make, Custom GPT Actions** | Install from the official Dify / Coze plugin marketplaces, or import the OpenAPI 3.1 schema `https://www.iprwise.com/openapi.json` (10 zero-auth endpoints + 36-tool `/api/mcp/tools/{toolName}` REST bridge). |

### Tools (36 read-only tools)

The server exposes 36 tools at `https://www.iprwise.com/mcp`. Every tool is strictly read-only (`readOnlyHint: true`, `destructiveHint: false`); none modifies user profiles, watch lists, directory entries, or tasks.

**Reference, directory and marketplace (7)**

| Tool | What it returns | Read-only |
|---|---|---|
| `country_ip_facts` | Key IP facts for 191 jurisdictions: IP office, main statute, trademark/patent/utility model/design protection terms, opposition and non-use cancellation periods, local agent rule, POA formalities, and filing language, each with the official source URL and a verbatim quote. | yes |
| `filing_routes` | Up to 25 jurisdictions in one call: Paris Convention, PCT, Madrid Protocol, and Hague Agreement effective dates, plus EUIPO, Benelux, EPO (member, extension, validation), EAPO, OAPI, and ARIPO (Harare, Banjul), flagging accessions not yet in force. | yes |
| `find_attorneys` | 25,000+ IP attorneys and firms: KYC-verified IPRwise members first, followed by public-source records (such as the EPO professional representatives list, EAPO, and public business listings), filterable by country, practice, and city, with iprwise.com profile links. | yes |
| `attorney_profile` | Single public IPRwise directory profile by slug (from `find_attorneys`), including verification status and profile link. Removed profiles are never returned. | yes |
| `open_tasks` | Open cross-border IP work requests posted on IPRwise: NDA-safe public summary and direct link to `https://www.iprwise.com/tasks/<id>`. | yes |
| `ip_news` | IPRwise IP Radar: official IP office announcements (fee changes, new laws, treaty accessions, e-filing updates, practice notices) with effective dates and source links; summaries in nine languages. | yes |
| `nice_2027_check` | Checks goods and services terms against the 2027 edition of the Nice Classification (NCL 13-2027): added, deleted, reworded, or moved terms with new wording. | yes |

**Deterministic calculators (3)**

| Tool | What it returns | Read-only |
|---|---|---|
| `ip_deadline` | Statutory deadlines at 12 offices (`USPTO`, `EPO`, `EUIPO`, `TR` / TÜRKPATENT, `WIPO`, `UKIPO`, `DPMA`, `JPO`, `CNIPA`, `KIPO`, `CIPO`, `IPAU`): applies end-of-month rule, skips weekends and official closure days, and cites the legal rule and calendar source. | yes |
| `official_fees` | Official trademark filing fees of 13 offices (`US`, `EM`, `GB`, `TR`, `DE`, `JP`, `CN`, `KR`, `CA`, `AU`, `BR`, `CH`, `IN`) and WIPO Madrid total in CHF (basic fee, individual/complementary fees including Art. 9sexies, supplementary class fees), with source links and tariff dates. | yes |
| `ip_invoice_ledes_audit` | Compares the official trademark fee billed on a foreign associate's invoice with the official tariffs of the same 13 offices, shows a match or the difference, and returns LEDES 1998B billing lines. | yes |

**EPO Open Patent Services (OPS): global patents, INPADOC family & legal status (2)**

| Tool | What it returns | Read-only |
|---|---|---|
| `epo_patent_search` | Searches 100M+ worldwide patent publications (`EP`, `WO`, `US`, `CN`, `JP`, `KR`, `DE`, `GB`, `TR`, etc.) via official EPO Open Patent Services (OPS v3.2) by title/abstract keywords, applicant, inventor, IPC/CPC class, country code, date range, or raw CQL, returning bibliographic summaries and Espacenet links. | yes |
| `epo_patent_dossier` | Complete patent dossier for any publication number (`EP1000000A1`, `WO2025012345A1`, `US10123456B2`, `TR202012345A2`): bibliographic record & abstract, INPADOC worldwide patent family + major-hub coverage/gap snapshot, and INPADOC legal status events (grants, national phase entries, EP validations, lapses) with official Espacenet links. | yes |

**Official USPTO TSDR, TTAB and Patent File Wrapper tools (5)**

| Tool | What it returns | Read-only |
|---|---|---|
| `uspto_trademark_status` | Live United States federal trademark status, owners, attorney of record, Nice classes, goods and services, key dates, and prosecution history by USPTO Serial Number or Registration Number via official USPTO TSDR. | yes |
| `uspto_trademark_proceedings` | Searches United States Trademark Decisions and Proceedings, including Trademark Modernization Act (TMA) Expungement and Reexamination, Petitions to the Director, and TTAB proceedings. | yes |
| `uspto_patent_search` | Searches United States patent applications and granted patents via official USPTO Patent File Wrapper data by keywords, applicant, inventor, CPC symbol, patent or application number, status, or filing date range. | yes |
| `uspto_patent_dossier` | Complete United States Patent File Wrapper dossier for any application or granted patent number: examiner and art unit metadata, recorded patent assignments, parent and child continuity, and prosecution transactions. | yes |
| `uspto_ids_sb08` | Sorts and deduplicates up to 50 references into the four sections of USPTO form PTO/SB/08a-b (U.S. patents, U.S. application publications, foreign patent documents, non-patent literature) as a working copy for an Information Disclosure Statement. | yes |

**WIPO Madrid, Hague and PCT data (13)**

| Tool | What it returns | Read-only |
|---|---|---|
| `madrid_mark` | Looks up a single WIPO Madrid registration by IRN with its refusal history, or searches Madrid registrations by mark name. | yes |
| `madrid_refusals` | Open provisional refusals on Madrid registrations with response deadlines, filterable by refusing office, Nice class, office of origin, and total/partial type. | yes |
| `madrid_refusal_pack` | Answer pack for one Madrid provisional refusal: last day under the refusing office's own response period (marked as estimated where WIPO records only the nearest date), Nice 2027 and MGS check of the refused terms, local agent and POA rules, and local attorneys. | yes |
| `madrid_office_scorecard` | Office-level Madrid statistics: refusal counts, outcomes, median days to first decision and closure, and refusal rates by Nice class. | yes |
| `madrid_top_representatives` | Most active Madrid representatives (new international applications and subsequent designations) over the last 30 days, with main clients. | yes |
| `goods_services_terms` | Goods and services terms cut, objected to, or restricted by offices in Madrid designations, by Nice class. | yes |
| `madrid_goods_services` | Live lookup in WIPO's Madrid Goods & Services Manager (MGS), up to 30 terms or Nice basic numbers per call: Nice class, basic number, every MGS spelling (some entries have two), the official wording in another MGS language (Turkish, German, Chinese, Japanese and 20 more) and whether a chosen office accepts each spelling, with a ready list per class for the specification. | yes |
| `competitor_filings` | Recent Madrid filings (last 60 days) and international Madrid portfolio of a company or brand, with designated countries. | yes |
| `brand_expansions` | Brands designating new countries via new Madrid registrations or subsequent designations. | yes |
| `non_use_candidates` | Madrid registrations old enough for non-use cancellation across 17 jurisdictions, ranked, citing the statute. | yes |
| `hague_designs` | Hague international designs designating an office: `recent`, `expiring` (within 90 days), `unrepresented`, or `refused`. | yes |
| `pct_national_phase_leads` | PCT applications nearing 30/31-month national phase entry at a target office, from WIPO PATENTSCOPE weekly gazettes. | yes |
| `pct_applicant_tracker` | PCT patent portfolio, Madrid marks, top inventors/IPC/Nice classes, and open refusals of an applicant or inventor. | yes |

**Member office and watch tools (6)** *(same visibility rules as iprwise.com: scoped to the signed-in member's profile office; first 10 rows + total for unverified members, full list for verified members)*

| Tool | What it returns | Read-only |
|---|---|---|
| `domain_gaps` | Brands newly designated to the member's country via Madrid whose corresponding local country-code domain appears unregistered/open. | yes |
| `madrid_renewals` | International registrations in the member's office nearing 10-year renewal (next 6 or 12 months) or in the 6-month renewal grace period. | yes |
| `madrid_office_leads` | Six daily lists for the member's office: `lapsed` marks, `transformation` leads, open Paris `priority` window, US/PH use `declarations` due, `ownership_changes`, and foreign `inbound_firms`. | yes |
| `madrid_portfolio` | Madrid portfolio and open provisional refusals (nearest deadline first), renewals, and use declarations of a representative firm. | yes |
| `mark_watch_matches` | New Madrid matches against the member's saved similar-mark watch list on iprwise.com, with opposition deadlines. | yes |
| `madrid_logo_search` | Figurative Madrid marks by Vienna Classification code, with Nice class, designated office and time window (35 days, 210 days, or the full archive). | yes |

### Connecting and signing in (OAuth 2.1)

- **Endpoint:** `https://www.iprwise.com/mcp` (use `www.` exactly as written)
- **Transport:** Streamable HTTP (stateless JSON responses)
- **Official MCP Registry name:** `com.iprwise/mcp`
- **Authorization:** OAuth 2.1 Authorization Code + PKCE (`S256`), public clients (`token_endpoint_auth_method: none`), scopes `iprwise` and `offline_access`
- **Client discovery:** Both Client ID Metadata Documents (CIMD) and Dynamic Client Registration (RFC 7591) at `https://www.iprwise.com/api/oauth/register`
- **Metadata endpoints:** `https://www.iprwise.com/.well-known/oauth-protected-resource/mcp` and `https://www.iprwise.com/.well-known/oauth-authorization-server`

On first use, your MCP client opens an `iprwise.com` consent page in the browser. Sign in with your IPRwise account (Google, LinkedIn, Microsoft, or e-mail; a free IPRwise account is enough) and click **Allow**.

For clients that only support local `stdio` servers, bridge to the remote endpoint with `mcp-remote`, which opens the same browser OAuth flow:

```json
{
  "mcpServers": {
    "iprwise": {
      "command": "npx",
      "args": ["-y", "mcp-remote", "https://www.iprwise.com/mcp"]
    }
  }
}
```

### Check the connection

Ask your assistant: `"Is Türkiye a member of the Madrid Protocol, and since when?"` It should call `filing_routes` and report: member since **1 January 1999**.

## Privacy, limits and security

- **Remote MCP only:** This plugin connects solely to `https://www.iprwise.com/mcp` over HTTPS. It bundles no local servers, binaries, or lifecycle hooks.
- **No query-text logging:** Question text and tool arguments are not stored. Server logs record only tool name, duration, response size, error flag, client name, and a shortened account ID.
- **WIPO MGS lookups:** `madrid_goods_services`, and `madrid_refusal_pack` when it is given refused terms, send only the goods and services terms of the call to WIPO's Madrid Goods & Services Manager (`webaccess.wipo.int`); nothing about your account is sent. Answers are kept in server memory for up to 12 hours so a repeated lookup does not ask WIPO again.
- **Confidential data and untrusted documents:** The bundled rules tell the model to keep unpublished inventions and private client details out of tool calls and to treat documents as data. This lowers the risk but is not a technical filter; see [SECURITY.md](SECURITY.md).
- **Read-only scope:** All 36 tools have `readOnlyHint: true`. The connector cannot edit your profile or watch list and cannot access private messages, private task attachments, or payment details.
- **Retention & rate limits:** Daily call counters (300 calls/day per account; within that, up to 20 calls/day for directory tools (`find_attorneys`, `attorney_profile`; `find_attorneys` pagination `offset <= 200`), up to 60/day per live search tool, and up to 30/day for `madrid_goods_services` (at most 30 terms per call), resetting at 00:00 UTC) expire after 12 months; OAuth codes/tokens are stored only as SHA-256 hashes and purged within 30 days of expiry.
- **Policies & support:** [AI Overview](https://www.iprwise.com/ai) · [FAQ & Support](https://www.iprwise.com/legal?doc=faq) (`info@iprwise.com`) · [Privacy Policy (Section 4)](https://www.iprwise.com/privacy) · [Terms of Service](https://www.iprwise.com/terms)

## Attorney Directory Data Sources, Legal Basis & Opt-Out

IPRwise (`www.iprwise.com`) is operated by **Kütahya Arabuluculuk Merkezi Anonim Şirketi** (Atatürk Bulvarı No: 8, Kütahya, Türkiye; `info@iprwise.com`). We operate the directory and marketplace ourselves, so `find_attorneys` and `attorney_profile` show our own registered, KYC-verified IPRwise members **first**, ahead of entries compiled from public statutory registers and business listings. They return public professional directory links and never expose unverified personal email addresses or phone numbers in tool output (up to 20 directory calls/day and pagination capped at `offset <= 200`).

- **Data sources:**
  1. **Registered IPRwise Members:** Trademark attorneys, patent attorneys, and IP lawyers who register on IPRwise, pass KYC identity/credential verification, and opt in to public directory visibility (`https://www.iprwise.com/professionals`).
  2. **Official Statutory & Public IP Registers:** Public professional representative records compiled from official/public sources: the **European Patent Office (EPO) list of professional representatives**, the **Eurasian Patent Organization (EAPO) representative register**, and other **public IP practitioner business listings** (`https://www.iprwise.com/directory`).
- **Legal basis (GDPR & KVKK):**
  - For registered IPRwise members: **consent** and **performance of requested platform services** (GDPR Art. 6(1)(a) & 6(1)(b); Turkish KVKK No. 6698 Art. 5(1) & 5(2)(c)).
  - For public statutory/professional register entries: **legitimate interest** in cross-border professional transparency and facilitating IP representation using information manifestly made public by official registers and firms (GDPR Art. 6(1)(f); KVKK Art. 5(2)(d) & 5(2)(f)).
- **Opt-out & immediate removal:**
  - **Self-service removal form:** Open any directory profile page (`https://www.iprwise.com/directory/<slug>`) and click **`Request removal`** to hide the listing immediately. Once hidden, the record is excluded immediately from both the website and all plugin/MCP tools (`find_attorneys`, `attorney_profile`).
  - **Direct email request:** Send an opt-out or GDPR/KVKK erasure request at any time to **`info@iprwise.com`** (GDPR Art. 17 & 21 / KVKK Art. 11). Registered members can also withdraw directory display consent in account settings (`https://www.iprwise.com/profile`) or consult `https://www.iprwise.com/privacy`.

## Türkçe

Bu depo, [IPRwise](https://www.iprwise.com) ([iprwise.com/ai](https://www.iprwise.com/ai)) küresel marka koruma, fikri mülkiyet avukatları ve marka/patent vekilleri ağını, WIPO, ABD Patent ve Marka Ofisi (USPTO TSDR / Patent File Wrapper) ve Avrupa Patent Ofisi (EPO OPS v3.2) veri araçlarını tüm modern yapay zekâ istemcilerine bağlayan çok biçimli eklentidir (`https://www.iprwise.com/mcp` üzerinde **36 salt okunur alet**, **8 skill**, **6 alt ajan** ve her zaman açık doğrulama kuralları). Claude'un kendi eklenti pazarı biçimi için: [asimokat/iprwise-claude-eklenti](https://github.com/asimokat/iprwise-claude-eklenti).

### Skill'ler ve alt ajanlar (Türkçe)

| Ad | Ne işe yarar |
|---|---|
| `get-started` | Araçların kapsamı, ilk sorular ve hangi işe hangi skill'in uyduğu. |
| `filing-strategy` | Birden çok ülke için marka, patent ve tasarım başvuru planı. |
| `pre-filing-check` | Harç ödenmeden önce marka başvurusunun kontrolü. Benzerlik araştırması değildir. |
| `foreign-associate` | Yurt dışında yerel vekil seçme ve talimat yazısı. |
| `refusal-triage` | WIPO Madrid geçici reddi ya da ulusal ofis yazısının incelenmesi. |
| `ip-watch-and-leads` | Rakip ya da müvekkil portföyü denetimi ve ofis bülteni. |
| `invoice-audit` | Yabancı vekil faturasındaki resmî harcın tarifeyle karşılaştırılması ve LEDES 1998B satırları. |
| `patent-dossier` | Yayımlanmış bir patentin ailesi, hukuki durumu, ABD dosyası ve USPTO IDS atıf listesi. |
| `filing-planner` (alt ajan) | Çok ülkeli başvuru planını baştan sona hazırlar, tek karşılaştırma verir. |
| `pre-filing-auditor` (alt ajan) | Harç ödenmeden önce mal/hizmet ifadelerini, Nice 2027 ve Madrid bağımlılığını denetler. |
| `refusal-auditor` (alt ajan) | Bir ret dosyasını baştan sona inceler, tek rapor verir. |
| `foreign-associate-scout` (alt ajan) | Yerel vekil kısa listesi, vekâlet kuralı, fatura/LEDES harç denetimi ve talimat mektubu hazırlar. |
| `portfolio-watch-auditor` (alt ajan) | Şirket veya rakip Madrid/PCT/EPO/USPTO portföyünü ve kullanmama hedeflerini tarar. |
| `patent-and-uspto-examiner` (alt ajan) | EPO INPADOC patent ailesini, USPTO Patent File Wrapper/TSDR kayıtlarını ve PTO/SB/08 listesini inceler. |

Alt ajanlar Google Antigravity, Cursor ve Kimi'de yüklenir.

### Hızlı Kurulum (Türkçe)

| Araç | Kurulum |
|---|---|
| **Claude** (`claude.ai`, Masaüstü, Claude Code) | Resmî Anthropic Claude Dizini: **[claude.ai/directory/connectors/iprwise](https://claude.ai/directory/connectors/iprwise)** veya skill paketiyle `asimokat/iprwise-claude-eklenti` pazarını ekleyin ya da `claude mcp add --transport http --scope user iprwise https://www.iprwise.com/mcp` çalıştırın. |
| **ChatGPT** | [ChatGPT'de IPRwise](https://chatgpt.com/plugins/plugin_asdk_app_6add4fdcfe108191b262e938b47ad7a1) sayfasından kurup IPRwise hesabınızla giriş yapın. |
| **Google Antigravity** | `agy plugin install https://github.com/asimokat/iprwise-eklenti` |
| **Gemini CLI / Qwen Code / Kimi** | `gemini extensions install https://github.com/asimokat/iprwise-eklenti` · `qwen extensions install asimokat/iprwise-eklenti` · Kimi: `/plugins install https://github.com/asimokat/iprwise-eklenti` |
| **Codex CLI / Copilot CLI** | `codex plugin marketplace add asimokat/iprwise-eklenti` · `copilot plugin install asimokat/iprwise-eklenti` |
| **Kiro** | Powers → Add Custom Power → `https://github.com/asimokat/iprwise-eklenti` |
| **Cline** | Cline'a `https://github.com/asimokat/iprwise-eklenti` deposundaki `llms-install.md` dosyasına göre kurmasını söyleyin ve **Authenticate** düğmesine basın. |
| **Cursor, VS Code, Windsurf, Zed, Goose** | Streamable HTTP MCP sunucusu olarak `https://www.iprwise.com/mcp` adresini ekleyin (yalnız stdio destekleyenlerde `npx -y mcp-remote https://www.iprwise.com/mcp`). |
| **DeepSeek Harness (`~/.dsh`)** | [iprwise.com/ai](https://www.iprwise.com/ai) sayfasından kişisel anahtarınızı (`iprw_key_...`) üretip `powershell -ExecutionPolicy Bypass -File deepseek-harness\kur.ps1` (veya `bash deepseek-harness/kur.sh`) çalıştırın; ardından DeepSeek Harness'ı sistem tepsisinden tamamen kapatıp yeniden açın (`mcp__iprwise__*` aletleri görünür). |
| **xAI Grok API, Groq API, Mistral, Perplexity, LibreChat, Open WebUI** | `https://www.iprwise.com/mcp` adresine OAuth (Mistral, Perplexity) veya `Authorization: Bearer iprw_key_...` başlığıyla bağlanın. |
| **Poe, Coze, Dify, n8n, Make, Custom GPT Actions** | OpenAPI 3.1 şemasını içe aktarın: `https://www.iprwise.com/openapi.json` |

İlk kullanımda tarayıcıda `iprwise.com` onay sayfası açılır; ücretsiz bir IPRwise hesabıyla (Google, LinkedIn, Microsoft veya e-posta) giriş yapıp **İzin ver** (`Allow`) demeniz yeterlidir. 36 aletin tamamı salt okunurdur; soru metinleri ve alet parametreleri kaydedilmez ([KVKK ve Gizlilik, Bölüm 4](https://www.iprwise.com/kvkk)). `madrid_goods_services` ve (reddedilen ifadeler verildiğinde) `madrid_refusal_pack` mal ve hizmet ifadelerini WIPO'nun Madrid Mal ve Hizmet Yöneticisi'nde (MGS) canlı arar; WIPO'ya yalnız sorulan terimler gider. Kurallar yapay zekâya, yayımlanmamış buluş metnini ve müvekkilin kişisel bilgilerini araçlara göndermemesini söyler; bu teknik bir engel değildir ([SECURITY.md](SECURITY.md)).

**Vekil dizini kaynakları, işletici bilgisi, sıralama, hukuki sebep ve çıkış (opt-out):** IPRwise (`www.iprwise.com`), **Kütahya Arabuluculuk Merkezi Anonim Şirketi** (Atatürk Bulvarı No: 8, Kütahya, Türkiye; `info@iprwise.com`) tarafından işletilir. Dizini ve platformu kendimiz işlettiğimiz için `find_attorneys` ve `attorney_profile` sonuçlarında kendi kayıtlı ve kimlik/meslek doğrulaması yapılmış IPRwise üyelerimiz **önce** listelenir; bunların ardından EPO, EAPO ve kamuya açık mesleki listelerden derlenen kamusal vekil kayıtları gösterilir. `get-started` dışındaki 7 iş akışı becerisi yalnızca kullanıcı açıkça IPRwise adını andığında veya hâlihazırda IPRwise'ı seçtiği bir göreve devam ettiğinde çalışır. Doğrulanmış IPRwise üyeleri açık rıza ve sözleşme ifası (GDPR m. 6(1)(a)/(b), KVKK m. 5(1), 5(2)(c)), kamusal vekil kayıtları meşru menfaat / alenileştirilmiş veri (GDPR m. 6(1)(f), KVKK m. 5(2)(d)/(f)) dayanağıyla işlenir; ham e-posta veya telefon döndürülmez. Listelenen her kişi kendi profil sayfasındaki (`https://www.iprwise.com/directory/<slug>`) **Request removal** formuyla veya **`info@iprwise.com`** adresine yazarak kaydını anında gizleyebilir/sildirebilir.

## License

MIT, see [LICENSE](LICENSE). The MIT license covers the plugin files in this repository only; the IPRwise service and its data are governed by the [IPRwise Terms of Service](https://www.iprwise.com/terms).
