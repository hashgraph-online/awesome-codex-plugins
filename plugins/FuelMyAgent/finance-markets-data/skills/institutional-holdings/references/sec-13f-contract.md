# SEC 13F contract

What to send to, and read from, `sec-13f-holdings-scraper`. Paths in this file are relative to the `institutional-holdings` skill folder. Field names are the Actor's own, read from its schemas on 2026-12-31. Prices are in `../market-quotes/references/price-table.md`. What may be said is in `../market-quotes/references/finance-rules.md`.

## The newest filing of one manager

```json
{
  "cik": "0001067983",
  "maxFilings": 1,
  "maxItems": 90,
  "includeAmendments": false
}
```

## One quarter

```json
{
  "cik": "0002026053",
  "periodOfReport": "2026-09-30",
  "maxFilings": 1,
  "maxItems": 90,
  "includeAmendments": false
}
```

- `cik`: the manager's SEC number, up to 10 digits. Checked on 2026-12-31: `0001067983` (Berkshire Hathaway) and `0002026053` (Pershing Square Inc.) both returned their filing for 2026-09-30. It is the reliable input and wins when both are sent. It is not a ticker.
- **A manager can change its CIK.** Pershing Square's older number, `0001336528`, still answers, but its newest filing there is for 2026-03-31. When the newest period is more than one quarter behind, say so and look for a newer filer before you call it the latest filing.
- `managerName`: use it only when the CIK is unknown. The name search can pick the wrong filer, so check `managerName` and `cik` in the rows before you show anything, and say which filer it matched.
- **Send one of the two in every run.** With neither, the Actor reads Berkshire Hathaway, up to 4 filings and 500 rows, about USD 2.51.
- `maxFilings`: 1. The default of 4 mixes quarters under one cap.
- `maxItems` (default 500, maximum 5,000): the cap on rows and cost.
- `periodOfReport`: a quarter end, `YYYY-MM-DD`: 03-31, 06-30, 09-30 or 12-31. Only the manager's recent filings are searched, so an old quarter can return nothing.
- `filingAccession`: one exact filing, in the form `0001193125-26-226661`. It needs `cik` or `managerName` too.
- `includeAmendments`: false. When true, amended filings (`13F-HR/A`) come as separate rows and are not merged. Never add them to the original.

## The cap can hide the largest positions

Rows are in the filing's own order, not by value: in test runs the first row was a position of 0.07 to 3.1 percent. **Do not call the first rows the top holdings.** Sort by `marketValueUsd` yourself, and check that the table is complete:

1. Read `OUTPUT` for the stop reason and the rows returned.
2. Add up `portfolioWeightPct` for the filing. It is each row's share of the whole filing, so a complete table adds up to about 100. This check is the plugin's own.
3. When the sum is clearly below 100, say "these rows cover about X percent of the reported value" and do not give a top-10 list as if it were complete. Offer a second run with a higher cap, and say that rows already read are charged again.

Only written rows are charged, so a high cap costs nothing extra when the table is short. For a manager known to hold hundreds of positions, offer the higher cap first: 200 rows at most about USD 1.01, 500 rows at most about USD 2.51.

## Output fields to read

| Field | Meaning |
|---|---|
| `managerName`, `cik` | the filer |
| `formType`, `accessionNumber`, `filingDate`, `periodOfReport` | `13F-HR` or `13F-HR/A`, filing number, date filed, quarter end |
| `nameOfIssuer`, `titleOfClass`, `cusip` | the security; there is no ticker field |
| `marketValueUsd` | reported value at quarter end, in whole dollars |
| `portfolioWeightPct` | share of the filing's total value, calculated by the Actor |
| `sharesOrPrincipal`, `securityType` | `SH` for shares, `PRN` for a principal amount |
| `putCall` | set when the position is an option, otherwise null |
| `investmentDiscretion`, `otherManager` | reported codes |
| `votingSole`, `votingShared`, `votingNone` | voting authority; show only when asked |
| `filingUrl`, `informationTableUrl` | link `filingUrl` in every answer |
| `scrapedAt`, `warnings` | fetch time, row notes |

- **One security can span several rows**, one per discretion type and group of managers. Add up shares and value by `cusip`, but keep options (`putCall`) and `PRN` rows apart from shares.
- Use `marketValueUsd`, not `valueThousands`. Filings before 2023-01-03 report thousands of dollars, and the Actor converts them.
- A ticker is not in the data. If you add one from general knowledge, say so, or leave it out.

## Comparing two quarters

Run each quarter on its own, with its own `periodOfReport` and the same cap. Both tables must be complete. Match by `cusip`, `titleOfClass` and `putCall`, and compare **shares**, not value, because value also moves with price. Use the words "reported in both", "new in the later filing", "no longer reported", "more shares reported" and "fewer shares reported". Do not write "bought" or "sold": a share count can change through a split, a transfer or a confidential filing.

## Limits to state

- A 13F is a delayed quarterly report. In the README's example, a filing for 2026-09-30 was made on 2026-11-16, 47 days later.
- It covers Section 13(f) securities only. No short positions, no trades and no other holdings.
- A manager that filed only a notice (`13F-NT`) for a quarter returns no rows. So does a manager with no 13F. Say which one the status message names, if it does.
- The Actor cannot search by stock, so "which funds hold NVIDIA" is not covered.

Summary record: `OUTPUT` (status, stop reason, CIK, filings processed, records returned, warnings).
