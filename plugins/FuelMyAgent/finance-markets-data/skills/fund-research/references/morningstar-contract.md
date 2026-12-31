# Morningstar contract

What to send to, and read from, `morningstar-fund-etf-scraper`. Paths in this file are relative to the `fund-research` skill folder. Field names are the Actor's own, read from its schemas on 2026-12-31. Prices are in `../market-quotes/references/price-table.md`. What may be said is in `../market-quotes/references/finance-rules.md`.

**This is the costliest source in the plugin: about USD 0.23 for one fund, USD 0.39 for two, USD 0.55 for three.** Name the funds before the run, and send a cap equal to their number.

## Known fault: most fields are empty

Morningstar changed its quote page in December 2026, and the Actor does not read the new layout yet. In runs on 2026-12-26 and 2026-12-31 (SPY, VTI), rows held only `name`, `ticker`, `securityId`, `securityType`, `starRating`, `sustainabilityRating`, `url` and sometimes `currency`. **`expenseRatio`, `category`, `yield`, `assets`, `price`, `asOf` and `performance.day1` were all null, and the row was charged in full.** Mutual funds were not tested.

- Do not run the Actor for one of the missing fields. Say that the source does not return it at the moment, and give the fund's quote page, which shows it for free: `https://www.morningstar.com/etfs/arcx/vti/quote` for an ETF on NYSE Arca (`arcx`) or Nasdaq (`xnas`), `https://www.morningstar.com/funds/xnas/vfiax/quote` for a mutual fund.
- Run it only when the user wants the star or sustainability rating and agrees after hearing what will be missing.
- If a run does return the missing fields, the fault is fixed: use them as described below.

## ETFs by ticker

```json
{
  "identifiers": ["VTI", "QQQ"],
  "securityType": "etf",
  "maxResults": 2
}
```

## Mutual funds by ticker

```json
{
  "identifiers": ["VFIAX"],
  "securityType": "mutual-fund",
  "maxResults": 1
}
```

## One exact quote page

```json
{
  "startUrls": [{ "url": "https://www.morningstar.com/etfs/arcx/spy/quote" }],
  "maxResults": 1
}
```

- `identifiers`: US tickers. ETF tickers are tried on NYSE Arca, Nasdaq, Cboe BZX and NYSE until a page exists. Mutual funds use the Nasdaq fund pages.
- `securityType`: `etf` (the default) or `mutual-fund`. It applies to every identifier in the run, so ETFs and mutual funds are two runs, each with its own start fee. To save a start fee, send the funds of one kind as Morningstar quote URLs that the user pastes.
- `startUrls`: use a quote page address the user pasted, or the documented SPY one. It is the most reliable input. Never send search, screener or fund-family pages: they follow links to many funds at about USD 0.16 each, and that mode was not tested recently.
- `maxResults` (default 10, maximum 100): the number of funds named.
- Never send an empty input. What it does is not documented.

## Output fields to read

| Field | Meaning |
|---|---|
| `name`, `ticker`, `isin`, `securityId` | the fund |
| `securityType` | `etf` or `mutual-fund` |
| `category` | Morningstar Category, for example "Large Blend" |
| `starRating` | Morningstar's star rating, 1 to 5, when the page shows it |
| `sustainabilityRating` | Morningstar's sustainability rating, 1 to 5, when public |
| `price`, `currency`, `asOf` | ETF market price or fund NAV, its currency and its date |
| `expenseRatio` | net expense ratio, in percent: 0.03 means 0.03 percent |
| `yield` | trailing 12-month distribution yield, in percent |
| `assets` | total fund assets, in the listed currency |
| `performance.day1` | one-day return, in percent |
| `url`, `scrapedAt` | quote page, fetch time |

- `medalistRating` is for subscribers and is normally null. Do not show it as "not rated".
- Longer returns, holdings and analyst reports are not on the quote page.
- A null field was not returned. It does not mean that the page lacks it. Never fill it from memory.
- Compare fees and assets only between funds of the same `category`, or say that the categories differ. A star rating is Morningstar's own measure; it is not advice.
- A fee example is allowed as plain arithmetic: 0.03 percent of USD 10,000 is USD 3 a year. Label it as calculated.

## When it returns less

- A ticker with no quote page is listed in `SUMMARY.notFound` and is not charged. Check `securityType` first: a mutual fund ticker sent as `etf` is not found.
- Morningstar sometimes answers with a bot check. The Actor retries once from another network and does not solve the check. The run then ends as `Partial`, or as failed when nothing was delivered. Only delivered records are charged, plus the start fee.

Summary record: `SUMMARY` (records, charged events, blocked flag, `notFound`, warnings). The two-fund example took about 12 seconds.
