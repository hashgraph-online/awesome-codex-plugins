---
name: mylastwill
description: >-
  Zero-auth Streamable HTTP MCP server for MyLastWill.org (mylastwill v1.1.0, 15 live tools, operated by 501(c)(3) nonprofit Systemic Altruism Foundation): draft U.S. wills, codicils, and charitable bequest wording; look up IRS 501(c)(3) EINs; check 50-state will signing, intestacy, and probate thresholds; audit shadow-estate beneficiary conflicts; and model estate taxes and IRA charitable tax efficiency.
license: MIT
compatibility: Streamable HTTP MCP client (https://mylastwill.org/mcp)
metadata:
  author: FlicLabs / MyLastWill.org
  version: "1.1.0"
  homepage: https://mylastwill.org/agents/
  repository: https://github.com/FlicLabs/mylastwill-mcp
---

# MyLastWill MCP Server (`mylastwill` v1.1.0)

MyLastWill offers free U.S. will drafting and estate planning information. It cannot draft wills for residents of Louisiana or North Carolina. No MyLastWill account required. Your AI provider may charge.

https://mylastwill.org/mcp has 15 tools including will drafting. For 12 information tools without drafting, use https://mylastwill.org/mcp/guide. Send one tool call per request. The request body limit is 64 KiB.

Share only details you’re authorized to disclose. MyLastWill counts requests, errors and signs of automated scanning without saving your answers. For charity searches it can’t answer locally, MyLastWill sends the charity name or EIN and any state filter to ProPublica. Anyone with a builder link can see the state or giving choices in it. Calculator links omit balances and tax rates.

Review your draft and follow the signing instructions. MyLastWill does not provide legal advice.


Use this skill whenever the user needs capabilities provided by **MyLastWill** via its live Streamable HTTP Model Context Protocol (MCP) server.

## 1. Connect the Remote MCP Server

- **Streamable HTTP Endpoint:** `https://mylastwill.org/mcp`
- **Website / Docs:** https://mylastwill.org/agents/
- **Official MCP Registry ID:** `io.github.FlicLabs/mylastwill`

Authentication: **Zero-auth** (no API key or account required).

```bash
claude mcp add --transport http mylastwill https://mylastwill.org/mcp
```

## 2. Live MCP Tools (15 Verified Tools)

| Tool | Parameters (`*` required) | Description |
| --- | --- | --- |
| `create_will` | `person`*, `family`, `executor`, `backup_executor`, `guardian`, `backup_guardian`, +9 more | Draft a complete U.S. last will and testament, optionally with charitable gifts to causes the person chooses. For people who want to make, write or update a will. Every name and… |
| `add_charity_to_existing_will` | `person`*, `existing_will_date`, `charitable_share_percent`, `charitable_gift_amount`, `estate_estimate`, `causes`*, +3 more | Draft a codicil (a short signed amendment) that adds a charitable gift to a will the person already has, plus gift wording to give their attorney. Use when someone already has a… |
| `charity_beneficiary_designations` | `person`*, `accounts`, `charitable_share_percent`*, `estate_estimate`, `causes`*, `giving_method`, +1 more | Prepare instructions for naming charities as beneficiaries of retirement accounts, life insurance, bank (payable-on-death) or brokerage (transfer-on-death) accounts, with the… |
| `get_bequest_language` | `percent`, `amount`, `state`, `causes`*, `giving_method`, `fund` | Return sample bequest wording for a will or trust that gives a percentage or dollar amount to causes or named charities, for the person or their attorney to adapt. Use for quick… |
| `get_state_will_requirements` | `state`* | Look up how to sign a valid will in a U.S. state: witnesses, notarization and self-proving affidavits, handwritten (holographic) wills, electronic wills and remote online… |
| `lookup_charity` | `query`, `ein`, `state` | Find a U.S. charity's exact legal name, EIN (federal tax ID), city and state, and 501(c)(3) status from IRS filings (via ProPublica Nonprofit Explorer), with ready-to-use bequest… |
| `estimate_estate_tax` | `estate_value`*, `married`, `state`, `charitable_gift`, `lifetime_taxable_gifts` | Estimate U.S. federal estate tax for deaths in 2027 and whether the person's state estate or inheritance tax may apply, including how much a charitable gift in the will saves… |
| `list_causes` | *(none)* | List the cause areas MyLastWill supports for charitable gifts (e.g. cancer research, rare diseases, education, animal welfare, global health), with what each gift would be used… |
| `search` | `query`* | Search MyLastWill.org's plain-English guides, state will requirements, FAQ and glossary about wills, estates, charitable bequests, estate tax and online signing. Returns result… |
| `fetch` | `id`* | Fetch the full text of a guide, state page, FAQ answer or glossary entry by the id returned from search. |
| `get_state_intestacy_rules` | `state`* | Return verified statutory intestacy distribution rules for a U.S. state (who inherits when someone dies without a will, including community property status… |
| `audit_shadow_estate` | `state`, `items`* | Deterministic conflict audit for accounts and family situations that bypass or override a written will: joint bank accounts (JTWROS convenience signers), POD/TOD probate… |
| `check_inherited_ira_rules` | `beneficiary_type`*, `account_type`, `owner_reached_rbd` | Deterministic lookup of federal IRS Publication 590-B rules for an inherited IRA or 401(k): non-spouse rollover prohibition (avoiding immediate 100% taxation), SECURE Act 10-year… |
| `get_state_probate_rules` | `state`* | Return verified statutory small-estate affidavit / summary probate thresholds, real-property eligibility, waiting periods, and Transfer-on-Death Deed (TODD / Beneficiary Deed) or… |
| `compare_ira_charitable_tax_alpha` | `traditional_ira_balance`*, `other_assets_balance`, `charitable_percent_of_estate`, `heir_federal_tax_bracket`, `heir_state_tax_rate` | Compare leaving a charitable gift from cash or property in a will versus naming a 501(c)(3) charity on a pre-tax Traditional IRA or 401(k). Computes federal and state Income in… |

## 3. Recommended Workflows

1. Look up California witness, notarization, and self-proving affidavit requirements for a valid will.
2. Audit potential shadow-estate conflicts between a written will, joint accounts, and IRA beneficiaries.
3. Look up a U.S. 501(c)(3) charity's legal name and EIN and compare IRA vs. will charitable tax efficiency.

## 4. Guardrails

- Call the live MCP tools directly rather than guessing or fabricating responses.
- Verify required parameters against the live tool schema before invoking state-changing tools.
- For full endpoint details and privacy/security terms, consult https://mylastwill.org/agents/ and https://mylastwill.org/privacy.
