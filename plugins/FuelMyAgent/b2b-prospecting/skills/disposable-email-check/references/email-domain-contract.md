# Email domain contract

What to send to, and read from, `disposable-email-domains-scraper`. Paths in this file are relative to the `disposable-email-check` skill folder. Field names are the Actor's own, read from its schemas and README on 2026-12-31. Prices are in `../linkedin-lookup/references/price-table.md`; what may be shown is in `../linkedin-lookup/references/people-rules.md`.

## Input

```json
{
  "operation": "check",
  "listType": "normal",
  "queries": ["mailinator.com", "gmail.com"],
  "includeNotListed": true,
  "maxResults": 2
}
```

- `operation`: `scrape` or `check`, default `scrape`. **Always send `check`.** `scrape` ignores `queries` and exports paid list rows.
- `listType`: `normal` or `strict`, default `normal`. `normal` is known throwaway mailbox services. `strict` adds alias, forwarding and free-mail domains, which real customers use too. Send `strict` only when the user asks for it.
- `queries`: 1 to 10,000 domains or emails. **Send domains only**: take the part after the `@`, lowercase it, remove duplicates. That keeps personal addresses out of the run and pays once per domain. One malformed value rejects the whole run, so set aside anything that is not a plain domain and report it.
- `includeNotListed`: default true. True returns and charges a row for every domain. False returns and charges matches only.
- `maxResults`: 1 to 150,000, default 100. **Send the number of domains**, always: a lower cap silently drops rows.
- `offset` is for `scrape` only. Leave it out.

Defaults of this plugin: up to 20 domains, `includeNotListed: true`. Above 20, `includeNotListed: false`; then a domain without a row is "not on the list", but only when the run succeeded and `SUMMARY` shows that every query was received.

## Output fields to read

| Field | Meaning |
|---|---|
| `query`, `domain` | what was sent, and the domain checked |
| `isDisposable` | whether the domain or a parent domain is on the selected list |
| `classification` | `normal` (throwaway service), `strict-only` (only on the strict list) or `not-listed` |
| `matchedDomain`, `isSubdomainMatch` | the list entry that matched, and whether it is a parent domain |
| `sourceList` | `normal`, `strict` or `none` |
| `sourceUrl`, `sourceUpdatedAt` | the public list on GitHub and when it was last updated |
| `scrapedAt` | when it was checked (UTC) |

Summary record: key-value store `SUMMARY` (outcome, list sizes, queries received and matched, rows delivered, list update time, warnings). Its cost estimate is the Actor's own; quote the price table instead.

## What the check does not say

- It is a **list check**. There is no DNS, MX or SMTP lookup. `not-listed` does not mean that the address exists, is well formed or belongs to a real customer.
- New throwaway services can be missing. A `strict-only` domain is not a sign of fraud.
- A listed domain says nothing about the person behind the address.

## Do not export the list

The full list has about 98,500 domains. Exporting it through the Actor would cost about USD 1,083.50 at the FREE tier. The list is open source: give the user the `sourceUrl` from a row, `https://raw.githubusercontent.com/disposable/disposable-email-domains/master/domains.txt`, to download it free. A user with a few domains can also search that file by hand.
