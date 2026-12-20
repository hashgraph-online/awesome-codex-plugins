---
name: sanctions-screening
description: Sanctions and restricted-party screening for companies and people before you pay, onboard, ship to or sign with them. Checks OFAC SDN and non-SDN, UN Security Council, EU, UK, Canada and Australia sanctions lists plus the US restricted lists (DoD 1260H Chinese military companies, FAR Section 889, FCC Covered List, UFLPA Entity List, BIOSECURE), applies the OFAC 50 Percent Rule and BIS Affiliates Rule through ownership chains, and answers point-in-time "was it listed on this date" with signed evidence. Use for KYB, KYC, vendor onboarding, export compliance, payments compliance, supplier due diligence and procurement checks.
---

# Sanctions screening

Screens names through the Tensorust restricted-parties service (hosted MCP server `com.tensorust/sanctions-screening` and REST API at `https://feed.tensorust.com`). Every answer cites the list, the listing date and the source document.

## When to use

- The user asks whether a company or person is sanctioned, restricted, blocked or "safe to do business with".
- The user has a vendor, customer or supplier list (CSV, spreadsheet, AP export) to screen.
- The user needs to know if a company is owned 50% or more by a listed party (OFAC 50 Percent Rule, BIS Affiliates Rule, EU and UK ownership and control tests).
- The user needs to prove what a list said on a past date (audit, dispute, onboarding record).

Do not use it to make the final legal call. Report the decision and the evidence; a compliance officer decides on `review` results.

## Connect

MCP (streamable HTTP): `https://feed.tensorust.com/mcp`

```bash
claude mcp add --transport http tensorust-restricted-parties https://feed.tensorust.com/mcp
```

Without MCP, send JSON-RPC over HTTP:

```bash
curl -s https://feed.tensorust.com/mcp \
  -H 'content-type: application/json' -H 'accept: application/json, text/event-stream' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_name","arguments":{"name":"Hikvision"}}}'
```

OpenAPI: `https://feed.tensorust.com/openapi.json`.

## Tools

| Tool | Key | Use it for |
|---|---|---|
| `check_name` | free, no key | one company name against the five US lists, exact and near-exact matches, with list, listing date and source |
| `screen_entities` | key | up to 100 companies or people: decision `hit` / `review` / `clear`, scored matches with reasons, ownership exposure with the path |
| `kyb_check` | global plan key | a company plus up to 50 owners and officers against OFAC, UN, EU, UK, Canada, Australia and US lists, with OFAC 50% (aggregated) and EU/UK ownership-and-control tests |
| `ownership_exposure` | key | whether listed owners hold 50% or more in aggregate, each contributing owner and the companies under it |
| `listed_on_date` / `global_listed_on_date` | key | was it listed on a date, with a signed evidence record per hit |
| `watchlist_add` / `watchlist_alerts` | feed plan | monitor up to 1,000 companies; new hits, new subsidiaries and Federal Register notices since a cursor |

REST equivalents: `GET /v1/screen?name=...`, `POST /v1/screen` (up to 25), `POST /v1/screen/batch` (CSV or JSON), `POST /v1/kyb`, `GET /v1/exposure?name=...`, `GET /v1/as-of?name=...&date=YYYY-MM-DD`.

## Paying for a call

- With a key: `Authorization: Bearer <key>` (or `X-API-Key`). Plans and trial: https://tensorust.com/restricted-parties
- Without a key, an agent with a wallet can pay per call: `GET https://feed.tensorust.com/v1/screen?name=...` answers HTTP 402 with an x402 payment requirement (USDC on Base). Pay it and retry with the `PAYMENT-SIGNATURE` header. Paid single-name screens include the global sanctions lists.

## Steps

1. Start with `check_name` for a single company when no key is configured. A `listed-name-match` is a real hit; no match is not a clearance against OFAC or the global lists.
2. For lists of names, people, or anything that needs ownership or global sanctions coverage, use `screen_entities` or `kyb_check` with a key, or the x402 route.
3. Pass `country` (ISO alpha-2) and, for people, `dob` when you have them: they cut false positives.
4. Report per name: the decision, the matched list entries with listing dates and source links, and any ownership path. Lead with hits, then reviews, then the count cleared.
5. For an audit trail, call `listed_on_date` and keep the evidence record (entry as it stood, release hashes, Ed25519 signature).
