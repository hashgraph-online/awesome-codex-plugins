# au-compliance-mcp

[![au-compliance-mcp MCP server](https://glama.ai/mcp/servers/jeremy665/au-compliance-mcp/badges/score.svg)](https://glama.ai/mcp/servers/jeremy665/au-compliance-mcp)

Zero-dependency **Model Context Protocol (MCP)** server (`MIT`, Node.js >= 18) available both as a **stdio package** (`npx -y au-compliance-mcp`) and as a zero-auth hosted **Streamable HTTP endpoint** (`https://theaiconsultancy.com.au/api/mcp`) for **Australian business compliance, active AU AI laws mapping (Privacy Act ss 6D-6E, APP 1.7-1.9, APP 8, APRA CPS 230, TGA CDSS, Fair Work, ACL/ASIC), the 167-org Australian Automated Decision Review Register (26/117 customer review, 21 explicit human + 5 review-request route; 19/117 AU query incl. P&N Bank; 23/117 internal oversight only; ANU Commonwealth Privacy Act note), the 20-department Queensland Government SME Payment Benchmark (August 2025 policy, fixed 12.43% p.a. FY 2026-27 QRO rate independent of financing rate, GST-ex A$20 min, fewer than 20 employees, any value), the 46-agency Federal Government AI Transparency Register (13 PGPA portfolio groups, 12 DTA Standard v2.2 checks incl. defence_nic scope, 34 named / 12 not named on-page AO role titles, 24/46 restrict/no autonomous decision AI), the 134 AusTender AI and automation-related contract notices (Dataset #12, RMG 423 reported maximum contract values, GRDC PGPA Rule s 30, 3 verbatim Anthropic PBC vs 2 ASD Anthropic Team T1, 59 AU private/specialist [52 firms], 7/6/4 Copilot split, 12 Appendix A exemptions restored, +15.95% net / +81.52% amended subset), the 133 Queensland Government Digital & IT Projects (Dataset #13, 21 active departments, Active 129 A$2.24B vs Closed 4 A$336.2M, 0/133 explicit AI disclosed, QH blank-cell caveat), ATO tax invoice validation, Australian call-recording consent rules (6 states and 2 territories), 3-year Australian AI automation TCO modelling, official ABS 8165.0 business demography, and December 2026 Australian empirical AI benchmarks (740 readable AU organisations across 14 studies + 13 open CSV/JSON datasets)**.

Published by [The AI Consultancy Australia](https://theaiconsultancy.com.au/) | [MCP Server & Public JSON API Docs](https://theaiconsultancy.com.au/mcp-server/) | [Open Data Catalog (13 CSV/JSON Datasets)](https://theaiconsultancy.com.au/datasets/).

## Glama MCP Server Listing

[![au-compliance-mcp MCP server card](https://glama.ai/mcp/servers/jeremy665/au-compliance-mcp/badges/card.svg)](https://glama.ai/mcp/servers/jeremy665/au-compliance-mcp)

Try `au-compliance-mcp` on [Glama](https://glama.ai/mcp/servers/jeremy665/au-compliance-mcp) before installing it locally:

- Browse all 13 tools, 10 JSON resources, and the server quality score on the [Glama MCP Server listing](https://glama.ai/mcp/servers/jeremy665/au-compliance-mcp).
- Test the server online using [MCP Inspector](https://glama.ai/mcp/inspector).

## Quick Start (Hosted Streamable HTTP or Offline Local Stdio)

### Option A: Zero-Install Hosted Streamable HTTP (Claude Code, Cursor, VS Code, Raycast)

No API keys, no account required, CORS enabled, zero payload logging:

```bash
claude mcp add --transport http au-compliance https://theaiconsultancy.com.au/api/mcp
```

```json
{
  "mcpServers": {
    "au-compliance": {
      "url": "https://theaiconsultancy.com.au/api/mcp"
    }
  }
}
```

Companion zero-auth public REST JSON APIs: `/api/v1/benchmarks`, `/api/v1/abn`, `/api/v1/call-recording`, `/api/v1/app17`, `/api/v1/ai-laws`, `/api/v1/adm-register`, `/api/v1/qld-payments`, `/api/v1/gov-ai-transparency`, `/api/v1/austender-ai-spend`, and `/api/v1/qld-digital-projects` (documented at [theaiconsultancy.com.au/mcp-server/](https://theaiconsultancy.com.au/mcp-server/)).

### Option B: Local Stdio (`npx -y au-compliance-mcp`)

No API keys and no external dependencies. The 8 core compliance and benchmark tools run 100% offline with zero outbound network calls; the 5 live register tools (`lookup_au_adm_register`, `lookup_qld_gov_payments`, `lookup_au_fed_gov_ai`, `lookup_au_austender_ai`, `lookup_au_qld_digital_projects`) perform read-only `GET` proxy calls to `/api/v1/adm-register`, `/api/v1/qld-payments`, `/api/v1/gov-ai-transparency`, `/api/v1/austender-ai-spend`, and `/api/v1/qld-digital-projects` (override base URL with `AU_COMPLIANCE_API_BASE`). Also ships an installable Agent Skill at `skills/au-privacy-adm-compliance/SKILL.md`.

### Claude Desktop (`claude_desktop_config.json`)

```json
{
  "mcpServers": {
    "au-compliance": {
      "command": "npx",
      "args": ["-y", "au-compliance-mcp"]
    }
  }
}
```

### Cursor (`.cursor/mcp.json`) & Windsurf (`mcp_config.json`)

```json
{
  "mcpServers": {
    "au-compliance": {
      "command": "npx",
      "args": ["-y", "au-compliance-mcp"]
    }
  }
}
```

### Claude Code CLI

```bash
claude mcp add au-compliance -- npx -y au-compliance-mcp
```

## Tools Exposed (13 Deterministic Australian Compliance & Benchmark Tools)

| Tool | Purpose | Key Checks & Verified Data |
| --- | --- | --- |
| `validate_au_abn` | Official ATO weighted Modulus-89 11-digit ABN validator | Formats `XX XXX XXX XXX`, checks Mod-89 remainder, detects 9-digit ACN confusion, OCR swaps, and 47% No-ABN PAYG withholding risk over A$75 ex-GST. |
| `validate_au_gst_invoice` | ATO GST Act 1999 s 29-70 tax invoice & mixed GST checker | Line-level taxable (10%), GST-free (0%), input-taxed, BAS-excluded, and 100%-GST import lines; detects naive `Total / 11` overclaim errors, s 29-70 buyer ID rules (`>= A$1,000`), GSTR 2000/17 A$0.05 rounding drift, fuzzy duplicate numbers, credit notes, and Xero/MYOB/Cin7 tax codes. |
| `audit_app_17_adm_clause` | Privacy Act 1988 APP 1.7-1.9 ADM & APP 8 policy auditor | Scores privacy policy text (0 to 100) against APP 1.7-1.9 (commenced 10 December 2026), APP 1.8(a)-(c), APP 8 cross-border disclosure, zero-training/ZDR terms, and AU residency; includes ready-to-adapt clause draft and Dec 2026 358-policy AU benchmark stats. |
| `check_au_ai_laws` | Active Australian AI laws & regulatory duties mapper (17 Dec 2026) | Maps applicable obligations across 9 Australian regimes: National AI Plan & Essential AI Practices, Privacy Act ss 6D-6E / APP 1.7-1.9 / APP 8 / Part IIIC NDB, ACL s 18 / ASIC Act s 12DA, Fair Work consultation, TIA Act call recording, APRA CPS 230, and TGA 10 Nov 2026 CDSS Sch 4 Pt 2 item 2.15. |
| `estimate_au_ai_tco` | 3-Year Australian AI automation TCO & vendor lock-in modeller | Compares rented agency retainer + Zapier/Make/n8n/GoHighLevel metering against client-owned Australian cloud code over 36 months, exit rebuild penalties, and break-even month. |
| `get_au_state_ai_benchmark` | Jurisdiction-level ABS 8165.0 state counts & public-sector AI policies | Exact actively trading business counts (`2,814,778` nationally), YoY growth %, 4-year survival %, and state/territory public-sector AI governance policy links (`NSW`, `VIC`, `QLD`, `WA`, `SA`, `TAS`, `ACT`, `NT`, or `ALL`). |
| `get_au_sector_ai_benchmark` | Industry-vertical empirical AI governance studies (740 AU orgs) | Returns verified AI adoption vs human-gate/zero-train/APP 1.7 gaps across 13 observational studies (740 readable AU organisations from 1,034 checked URLs: Financial Services & APRA CPS 230, Manufacturing/Agribusiness, Property/Strata, Retail/Hospitality Payroll, Universities/TAFE/RTOs, Health/NDIS, Legal/Accounting, Construction, Supply Chain/Mining, Wholesale, Agencies, Accounting/ERP, and APP 1.7-1.9 ADM). |
| `get_au_open_dataset_manifest` | Static CSV/JSON open dataset catalog & SHA-256 manifest | Returns direct download URLs, row counts, byte sizes, MIT/CC-BY-4.0/CC-BY-3.0-AU/Other (Open) licence metadata, and SHA-256 integrity checksums for all 13 open Australian datasets (26 CSV/JSON files, updated 19 December 2026) hosted at `theaiconsultancy.com.au/datasets/`. |
| `lookup_au_adm_register` | Live read-only proxy: Australian Automated Decision Review Register (167 orgs) | Proxies `GET /api/v1/adm-register` across 167 manually verified AU privacy policies and 7 sectors (observed 19 Dec 2026, CC-BY-4.0: 128 ADM wording = 117 active + 11 non-use, 26/117 express AU customer review [21 explicit human + 5 review-request route], 19/117 AU query [incl. P&N Bank], 23/117 internal oversight only, 0/16 super express review, ANU Commonwealth Privacy Act note); filter by `q`, `sector`, `tier`, `explicit_app17`, `limit`. |
| `lookup_qld_gov_payments` | Live read-only proxy: QLD Government SME Payment Benchmark (20 depts) | Proxies `GET /api/v1/qld-payments` derived from `data.qld.gov.au` (CC-BY-4.0): 20 active departments, 96,923 of 815,275 reported small-business invoices late worth A$648.56M (FY 2024-25 to FY 2026-27 Q1); August 2025 policy covers fewer than 20 employees, eligible invoices of any value, written claim, A$20 GST-ex min, fixed 12.43% p.a. FY 2026-27 QRO unpaid tax interest rate (independent of financing rate). |
| `lookup_au_fed_gov_ai` | Live read-only proxy: Federal Government AI Transparency Register (46 agencies) | Proxies `GET /api/v1/gov-ai-transparency` (observed 19 Dec 2026, CC-BY-4.0): 46 manually verified Commonwealth agency AI Transparency Statements across 13 PGPA portfolio groups under 12 DTA Standard v2.2 checks incl. `defence_nic` scope (168 checked, 40,249 words audited verbatim, 34 named / 12 not named on-page AO role titles, 24/46 restrict/no autonomous decision AI; DTA scorer keeps website publication mandatory, global menu link optional, and defaults absent/null/empty `entityScope` to `unverified`). |
| `lookup_au_austender_ai` | Live read-only proxy: Federal Government AI Contracts Benchmark (Dataset #12, 134 notices) | Proxies `GET /api/v1/austender-ai-spend` (1 Jan 2025 to 19 Dec 2026, AusTender OCDS CC-BY; RMG 423 reported maximum contract values; GRDC PGPA Rule s 30; 3 verbatim `Anthropic PBC` vs 2 ASD `Anthropic Team T1`; Nous Group in `au_large_corp_and_resellers`; 59 AU private/specialist [52 firms]; 7/6/4 Copilot split; 12 Appendix A exemptions restored [25 recorded, 35 blank]; +15.95% net / +81.52% amended subset). |
| `lookup_au_qld_digital_projects` | Live read-only proxy: Queensland Government Digital & IT Projects (Dataset #13, 133 initiatives) | Proxies `GET /api/v1/qld-digital-projects` across 21 active QLD departments (15 reporting + 6 nil returns; 19 CC-BY-4.0, QH CC-BY-3.0-AU, DPI Other Open): Active 129 (`A$2.24B`) vs Closed 4 (`A$336.2M`), `0/133` explicit AI disclosed, QH blank-cell variance caveat; filter by `q`, `dept`, `stage`, `status`, `active_only`, `ai_tier`, `flag`, `sort`, `limit`. |

## MCP Resources Exposed (10 Machine-Readable JSON Datasets)

- `au-compliance://benchmarks/abs-states-dec-2026` (ABS 8165.0 June 2026 national + 6 states and 2 territories + public-sector AI frameworks)
- `au-compliance://benchmarks/cross-sector-dec-2026` (13 observational Dec 2026 Australian empirical AI studies, 740 readable organisations from 1,034 URLs + 24 ATO invoice fixtures)
- `au-compliance://datasets/manifest-dec-2026` (SHA-256 verified offline manifest of all 13 static CSV/JSON open datasets / 26 files updated 19 December 2026)
- `au-compliance://laws/australia-2026` (Nine-regime Australian statutory and regulatory AI reference verified 17 December 2026)
- `au-compliance://references/assets-index` (Canonical index of the National Research Hub, Open Data Catalog, Assets #1-#14, and Australian buyer calculators)
- `tac://adm-register/australia-2026` (Day-9 summary and 7-sector breakdown of 167 verified AU privacy policies, proxied from `GET /api/v1/adm-register`)
- `tac://qld-payments/australia-2026` (20 active QLD departments, 815,275 SME invoices and 7-year longitudinal cohort, proxied from `GET /api/v1/qld-payments`)
- `tac://fed-gov-ai/australia-2026` (46 manually verified Commonwealth agency AI transparency statements across 13 PGPA portfolio groups under 12 DTA Standard v2.2 checks incl. `defence_nic` scope, 34 named / 12 not named on-page AO role titles, 24/46 restrict/no autonomous decision AI, proxied from `GET /api/v1/gov-ai-transparency`)
- `au-compliance://austender-ai-spend` (134 audited AI and automation-related Commonwealth contract notices from AusTender OCDS 2025-2026, RMG 423 reported maximum contract values, +15.95% net / +81.52% amended subset, proxied from `GET /api/v1/austender-ai-spend`)
- `au-compliance://datasets/qld-digital-projects` (133 named Queensland Government Digital & IT Projects across 21 active departments, Active 129 `A$2.24B` vs Closed 4 `A$336.2M`, 0/133 explicit AI disclosed, QH blank-cell caveat, per-dept licences, proxied from `GET /api/v1/qld-digital-projects`)

## Static Open Datasets & Interactive Australian Tools (Zero Signup)

All static CSV/JSON downloads, interactive browser calculators, and full empirical Australian studies are published openly by [The AI Consultancy Australia](https://theaiconsultancy.com.au/):

- **Open Data Catalog (13 Static CSV/JSON Datasets / 26 Files + SHA-256 Manifest):** [theaiconsultancy.com.au/datasets/](https://theaiconsultancy.com.au/datasets/)
- **National Research Hub & Journalist Press Kit (740 Audited AU Orgs, 14 Studies):** [theaiconsultancy.com.au/research/](https://theaiconsultancy.com.au/research/)
- **Hub & Australian AI ROI Calculator:** [theaiconsultancy.com.au](https://theaiconsultancy.com.au/)
- **Claude Pricing Australia (AUD, 10% GST & APP 8 Calculator):** [theaiconsultancy.com.au/claude-pricing-australia/](https://theaiconsultancy.com.au/claude-pricing-australia/)
- **ChatGPT Pricing Australia (AUD Business/Enterprise & APP 8 Calculator):** [theaiconsultancy.com.au/chatgpt-pricing-australia/](https://theaiconsultancy.com.au/chatgpt-pricing-australia/)
- **AI Agents Australia (Delegated Authority & Governance Planner):** [theaiconsultancy.com.au/ai-agents-australia/](https://theaiconsultancy.com.au/ai-agents-australia/)
- **AI Consulting Sydney & NSW (APRA CPS 230, Xero/ERP & Governance):** [theaiconsultancy.com.au/ai-consulting-sydney/](https://theaiconsultancy.com.au/ai-consulting-sydney/)
- **Asset #1:** [APP 1.7-1.9 ADM Compliance Checker & 16 Dec APP 1.8 Substance Study](https://theaiconsultancy.com.au/app-1-7-adm-compliance-checker-australia/)
- **Asset #2:** [Xero, MYOB & Cin7 AI Invoice GST Benchmark (Blind 24-Invoice Lab + 39 ERP Sites)](https://theaiconsultancy.com.au/xero-myob-cin7-ai-invoice-gst-benchmark-australia/)
- **Asset #3:** [AI Automation Agency 3-Year TCO & Lock-In Benchmark (52 AU Sites)](https://theaiconsultancy.com.au/ai-automation-agency-tco-lockin-benchmark-australia/)
- **Asset #4:** [NDIS & Healthcare AI Privacy Benchmark (58 AU Policies)](https://theaiconsultancy.com.au/ndis-healthcare-ai-privacy-benchmark-australia/)
- **Asset #5:** [Australian Law & Accounting AI Confidentiality, APES 110 & Privilege Benchmark (58 AU Policies)](https://theaiconsultancy.com.au/legal-accounting-ai-confidentiality-benchmark-australia/)
- **Asset #6:** [Australian Construction, Civil & Trades AI Quoting & Margin-Control Benchmark (59 AU Sites)](https://theaiconsultancy.com.au/construction-trades-ai-quoting-benchmark-australia/)
- **Asset #7:** [Australian Supply Chain, Freight & Mining AI ERP, Docket & CoR Benchmark (54 AU Sites)](https://theaiconsultancy.com.au/supply-chain-mining-ai-erp-benchmark-australia/)
- **Asset #8:** [Australian B2B Wholesale, Foodservice & E-Commerce AI Order Entry Benchmark (51 AU Sites)](https://theaiconsultancy.com.au/wholesale-ecommerce-ai-order-benchmark-australia/)
- **Asset #9:** [Australian State-by-State AI Adoption & ABS 8165.0 Business Benchmark (6 States & 2 Territories)](https://theaiconsultancy.com.au/australia-state-ai-adoption-benchmark-2026/)
- **Asset #10:** [Australian Real Estate, Strata & PropTech AI & Trust-Accounting Privacy Benchmark (66 AU Orgs)](https://theaiconsultancy.com.au/real-estate-strata-ai-privacy-benchmark-australia/)
- **Asset #11:** [Australian Retail, Hospitality & Franchise AI Rostering, Award Payroll & Privacy Benchmark (69 AU Orgs)](https://theaiconsultancy.com.au/retail-hospitality-payroll-ai-benchmark-australia/)
- **Asset #12:** [Australian Universities, TAFE & RTO AI Governance, TEQSA/ASQA & Privacy Benchmark (61 AU Orgs)](https://theaiconsultancy.com.au/education-tafe-rto-ai-governance-benchmark-australia/)
- **Asset #13:** [Australian Financial Services, Mortgage & Insurance AI Governance & APRA CPS 230 Benchmark (63 AU Orgs)](https://theaiconsultancy.com.au/financial-services-apra-cps230-ai-benchmark-australia/)
- **Asset #14:** [Australian Manufacturing, Agribusiness & Food Processing AI Automation Benchmark (66 AU Orgs)](https://theaiconsultancy.com.au/manufacturing-agribusiness-ai-benchmark-australia/)

## Programmatic ES Module Usage

```js
import {
  validateAuAbn,
  validateAuGstInvoice,
  auditApp17AdmClause,
  checkAuAiLaws,
  estimateAuAiTco,
  getAuStateAiBenchmark,
  getAuSectorAiBenchmark,
  getAuOpenDatasetManifest,
  lookupAuAdmRegister,
  lookupQldGovPayments,
  lookupAuFedGovAi,
  lookupAuAusTenderAi,
  lookupAuQldDigitalProjects,
  AU_REGISTER_SNAPSHOTS_DEC_2026,
} from 'au-compliance-mcp';

console.log(validateAuAbn({ abn: '51824753556' }));
console.log(checkAuAiLaws({ turnover_tier: 'over_threshold', sector: 'financial_apra', ai_decision_use: 'solely_automated' }));
console.log(getAuOpenDatasetManifest({ format: 'csv' }));
console.log(await lookupAuAdmRegister({ explicit_app17: true }));
console.log(await lookupQldGovPayments({ sort: 'late_rate_desc' }));
console.log(await lookupAuFedGovAi({ public_facing: true }));
console.log(await lookupAuAusTenderAi({ method: 'limited' }));
console.log(await lookupAuQldDigitalProjects({ active_only: true, status: 'R' }));
console.log(AU_REGISTER_SNAPSHOTS_DEC_2026.qldDigitalProjects);
```

## Development & Verification

```bash
npm test
```

Runs the automated end-to-end stdio JSON-RPC test suite (`test/mcp.test.mjs`), spawning `bin/au-compliance-mcp.js` and verifying `initialize`, `notifications/initialized`, `ping`, `resources/list`, `resources/read`, `tools/list`, and all 13 tools (including mocked local HTTP proxy tests for `lookup_au_adm_register`, `lookup_qld_gov_payments`, `lookup_au_fed_gov_ai`, `lookup_au_austender_ai`, and `lookup_au_qld_digital_projects`).

## Notice & Licence

Operational engineering validation helpers and empirical benchmark data only; not legal, tax, BAS, or financial advice. Confirm statutory GST and Privacy Act obligations with qualified Australian advisers.

Licensed under the [MIT License](LICENSE). Open datasets are published at [theaiconsultancy.com.au/datasets/](https://theaiconsultancy.com.au/datasets/), archived on [CERN Zenodo](https://doi.org/10.5281/zenodo.25075440), and documented on [Read the Docs](https://au-smb-ai-automation-benchmark-2026.readthedocs.io/en/latest/).

<!-- tac-sprint8-p2-sync-2026-12-17 -->
## 19 December 2026 Release (v1.6.0)

- **[Australian Automated Decision Review Register (/automated-decision-register-australia/)](https://theaiconsultancy.com.au/automated-decision-register-australia/)**: Day-9 verification of 167 Australian privacy policies across 7 sectors (`370` URLs checked, `203` excluded, CC-BY-4.0), exposed via `lookup_au_adm_register`, `GET /api/v1/adm-register`, and `tac://adm-register/australia-2026`. Records `128` ADM wording (`117` active operational ADM + `11` non-use), `26/117` (`22%`) express AU customer review (`21` explicit human + `5` general review-request route without explicit human word in excerpt), `19/117` (`16%`) AU query (incl. P&N Bank recoded to `customer_au_query`), `23/117` (`20%`) internal oversight only, `3/167` citing APP 1.7-1.9 by number, `0/16` super funds expressing human review (`6` internal oversight incl. REST Super), and `2` active + `1` non-use super query routes. ANU is expressly covered by the Commonwealth Privacy Act 1988 per OAIC guidance (unlike state-established public universities). Privacy Act APP 1.7-1.9 sets conditional transparency duties (APP 1.8) and does not create a standalone statutory human-review right.
- **[Queensland Government On-Time SME Payment Benchmark (/qld-government-sme-payment-benchmark/)](https://theaiconsultancy.com.au/qld-government-sme-payment-benchmark/)**: Official `data.qld.gov.au` open-data synthesis (CC-BY-4.0) across 20 active departments (FY 2024-25 to FY 2026-27 Q1; QLD Health FY 2024-25 XLSX; 11 supplied all 9 quarters, 1 supplied 1, 1 excluded due to Cloudflare challenge), exposed via `lookup_qld_gov_payments`, `GET /api/v1/qld-payments`, and `tac://qld-payments/australia-2026`. Shows 96,923 of 815,275 reported small-business invoices paid late worth A$648.56M (11.89% of invoice count), A$11,129.64 penalty interest paid across 26 claims (14 of 20 paid A$0; 6 supplied all 9 quarters). Under the August 2025 policy (fewer than 20 employees, eligible invoices of any value), penalty interest requires a written claim, A$20 GST-ex minimum, fixed 12.43% p.a. FY 2026-27 QRO unpaid tax interest rate (independent of user financing rate), and non-exempt status.
- **[Australian Federal Government AI Transparency Register (/australian-government-ai-transparency-register/)](https://theaiconsultancy.com.au/australian-government-ai-transparency-register/)**: Manual full-text audit of 46 live Commonwealth agency AI Transparency Statements across 13 PGPA portfolio groups under 12 DTA Standard v2.2 mandatory content, language, publication, and maintenance checks incl. `defence_nic` scope (`168` agencies checked, `40,249` words audited verbatim, observed 19 Dec 2026, CC-BY-4.0), exposed via `lookup_au_fed_gov_ai`, `GET /api/v1/gov-ai-transparency`, and `tac://fed-gov-ai/australia-2026`. Finds `34/46` name / `12/46` omit an on-page Accountable Official role title (Standard v2.2 does not mandate printing it), `6/46` disclose public-facing AI, `24/46` restrict or state no autonomous decision AI, `10/46` disclose decision support with oversight, `10/46` mention the Privacy Act, and `0/46` specifically cite APP 1.7. The DTA scorer treats public website publication as mandatory, global navigation menu link as optional, and defaults absent/null/empty `entityScope` to `unverified`.
- **[Australian Federal Government AI Contracts Benchmark (Dataset #12, AusTender OCDS 2025-2026)](https://theaiconsultancy.com.au/australian-government-ai-spend-austender-benchmark/)**: 134 audited AI and automation-related Commonwealth contract notices reviewed from 111,423 AusTender OCDS notices (1 Jan 2025 to 19 Dec 2026, CC-BY; RMG 423 reported maximum contract values; GRDC prescribed under PGPA Rule 2014 s 30; 3 verbatim `Anthropic PBC` vs 2 ASD `Anthropic Team T1` analyst-normalised; Nous Group in `au_large_corp_and_resellers`; `59` AU private/specialist contracts [`52` firms]; `7/6/4` Copilot split across 17 notices; 12 Appendix A exemptions restored [`25` recorded reasons/exemptions, `35` blank]; `+15.95%` net / `+81.52%` amended subset), exposed via `lookup_au_austender_ai`, `GET /api/v1/austender-ai-spend`, and `au-compliance://austender-ai-spend`.
- **[Queensland Government Digital & IT Projects Benchmark (Dataset #13, 133 Initiatives)](https://theaiconsultancy.com.au/qld-government-digital-it-projects-benchmark/)**: Forensic audit of all 21 active Queensland Government departments on `data.qld.gov.au` (15 reporting 133 named initiatives, 6 nil returns; 19 CC-BY-4.0, QH CC-BY-3.0-AU, DPI Other Open), strictly separating Active in-flight (`129`, `A$2.24B` approved) from Closed (`4`, `A$336.2M` approved), documenting `0/133` explicit AI disclosures and the QH blank-cell variance convention caveat. Exposed via `lookup_au_qld_digital_projects`, `GET /api/v1/qld-digital-projects`, and `au-compliance://datasets/qld-digital-projects`.
- **[Free Streamable HTTP MCP Server & Public JSON API (/mcp-server/)](https://theaiconsultancy.com.au/mcp-server/)**: Hosted Streamable HTTP MCP tools (`POST https://theaiconsultancy.com.au/api/mcp`) and zero-auth `/api/v1/*` CORS JSON routes incl. `/api/v1/austender-ai-spend` and `/api/v1/qld-digital-projects`.
- **[Open Datasets Catalog (13 Datasets, CSV/JSON)](https://theaiconsultancy.com.au/datasets/)** & **[Machine-Readable Full Reference (llms-full.txt)](https://theaiconsultancy.com.au/llms-full.txt)**
