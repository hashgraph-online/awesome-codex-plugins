---
name: au-privacy-adm-compliance
description: "Audit Australian software, AI workflows, invoices, and voice agents against Privacy Act 1988 APP 1.7-1.9 Automated Decision-Making (effective 10 Dec 2026), APP 8 cross-border disclosures, ATO Modulus-89 ABN & s 29-70 10% GST rules, and Australian state call-recording consent laws. Use when shipping AI or automation features for Australian organisations."
---

# Australian Privacy Act (APP 1.7-1.9 & APP 8), ATO GST & Voice Compliance Audit Skill

Use this skill when reviewing or implementing AI features, privacy policies, accounts-payable integrations (Xero, MYOB, Cin7, NetSuite), or AI phone agents for Australian organisations.

> **Scope notice:** This skill provides deterministic engineering checklists and statutory references, not formal legal or tax advice. Final privacy policy wording and regulatory sign-off must be confirmed with qualified Australian privacy or tax counsel.

## 1. Privacy Act 1988: APP 1.7 to 1.9 (Automated Decision-Making, Effective 10 Dec 2026)

Check all four statutory triggers before shipping any workflow that scores, ranks, screens, prices, or routes outcomes about individuals:

1. **Entity coverage:** Does the Privacy Act 1988 apply? (Private businesses > AUD 3 million annual turnover, private-sector health service providers at any turnover, credit reporting / TFN handlers, Commonwealth contractors, or data traders.)
2. **Personal information input:** Does personal information about an individual enter the model, rules engine, or prompt?
3. **Computer program role:** Does the program make the decision solely (`APP 1.8(b)`), OR substantially and directly assist a human decision-maker (`APP 1.8(c)`)? Under OAIC Chapter 1 Guidelines, keeping a human in the loop does NOT automatically exclude workflows where software scoring or shortlisting substantially shapes the outcome.
4. **Significant effect (`APP 1.9`):** Could the decision reasonably be expected to significantly affect an individual's rights or interests (employment/hiring, credit/pricing, tenancy, insurance/claims, health/NDIS access, legal eligibility)?

### Mandatory APP 1.8 Privacy Policy Audit Checklist
- [ ] **APP 1.8(a):** Names the kinds of personal information used in operating computer programs for ADM.
- [ ] **APP 1.8(b):** Lists the kinds of decisions made solely by computer programs (or states clearly that none are made solely without human review).
- [ ] **APP 1.8(c):** Lists the kinds of decisions where a computer program performs an action substantially and directly related to making the decision.
- [ ] **Internal vs public separation:** Confirm an internal workplace AI policy is NOT treated as fulfilling the public APP 1.7-1.9 privacy policy requirement.
- [ ] **APP 8 cross-border check:** Map every overseas model/API subprocessor, confirm zero-data-retention (ZDR) and no-model-training commercial terms, and verify Australian data-residency boundaries (noting whether inference still routes offshore).

## 2. ATO Tax Invoice & ABN Validation (Xero / MYOB / Cin7 / ERP)

Never rely on LLM arithmetic for Australian GST or ABN fields. Enforce deterministic code gates before creating bills or invoices:

- **ABN Modulus-89 checksum:** Subtract 1 from the first digit of the 11-digit ABN, multiply digits by `[10, 1, 3, 5, 7, 9, 11, 13, 15, 17, 19]`, and verify `sum % 89 === 0`. Quarantine failures for human review (probable OCR digit swap; risks 47% No-ABN PAYG withholding).
- **Integer-cents 10% GST checks:** Never apply naive `total / 11` across mixed taxable + GST-free lines or 100%-GST customs/import entries. Compute in integer cents per line.
- **ATO s 29-70 & s 29-80 invoice thresholds:**
  - Wholly GST-free supplies: no GST tax invoice required (standard invoice/receipt).
  - Taxable supplies `<= AUD 82.50` inc-GST: exempt from formal tax invoice requirement under s 29-80.
  - Taxable supplies `> AUD 82.50` and `< AUD 1,000` inc-GST: seller identity, seller ABN, date, description, and GST treatment required.
  - Taxable supplies `>= AUD 1,000` inc-GST: buyer identity or buyer ABN ALSO required on the tax invoice.

## 3. Australian AI Voice & Call-Recording Consent Rules

Before enabling recording, transcription, or LLM processing on Australian phone calls:
- **Federal baseline:** `Telecommunications (Interception and Access) Act 1979 (Cth) ss 6-7`.
- **All-party consent jurisdictions:** `NSW`, `WA`, `SA`, `TAS`, `ACT` (and recommended default for interstate/unknown callers) - play an upfront AI & recording disclosure and wait for affirmative consent before audio capture/transcription, with an unrecorded human fallback.
- **Emergency Triple Zero (`000`) hard interrupt:** Immediately instruct callers reporting life-threatening, fire, gas, electrical, or medical emergencies to hang up and dial `000`.

## 4. Deterministic Tooling & Open Benchmarks

You can run every check above deterministically without API keys using the open MCP server or read-only JSON APIs published by The AI Consultancy Australia:

- **Hosted Streamable HTTP MCP:** `https://theaiconsultancy.com.au/api/mcp`
- **Local MIT Stdio MCP (8 offline tools and 11 read-only HTTPS proxies):** `npx -y au-compliance-mcp`
- **Public zero-auth CORS JSON APIs:**
  - `GET https://theaiconsultancy.com.au/api/v1/abn?abn=51824753556&total_inc_gst=1100`
  - `GET https://theaiconsultancy.com.au/api/v1/app17?entity_type=over_3m&program_role=substantial&significant_effect=yes`
  - `GET https://theaiconsultancy.com.au/api/v1/ai-laws?turnover_tier=over_threshold&sector=financial_apra&ai_decision_use=solely_automated`
  - `GET https://theaiconsultancy.com.au/api/v1/call-recording?state=NSW`
  - `GET https://theaiconsultancy.com.au/api/v1/benchmarks?sector=finserv`
- **Documentation, AI Laws Mapper & 19 Open Datasets:** https://theaiconsultancy.com.au/mcp-server/, https://theaiconsultancy.com.au/ai-laws-australia/, and https://theaiconsultancy.com.au/datasets/
