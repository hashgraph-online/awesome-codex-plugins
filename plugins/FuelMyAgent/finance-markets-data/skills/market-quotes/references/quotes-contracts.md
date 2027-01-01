# Quotes contracts

What to send to, and read from, `yahoo-finance` and `phemex-crypto-tickers-scraper`. Paths in this file are relative to the `market-quotes` skill folder; the other skills read it as `../market-quotes/references/quotes-contracts.md`. Field names are the Actors' own, read from their schemas on 2026-12-31. Prices are in `references/price-table.md`. What may be said about a figure is in `references/finance-rules.md`.

## Yahoo Finance

### Latest quotes

```json
{
  "operation": "quote",
  "symbols": ["AAPL", "MSFT", "^GSPC"],
  "maxResults": 3
}
```

- `operation` is required: `quote`, `history` or `search`.
- `symbols`: up to 50, written as Yahoo writes them. The Actor's documents give `AAPL`, `MSFT`, `BTC-USD` and `^GSPC` (S&P 500). Use a search when you know only the name. Left out, it is AAPL, billed.
- `maxResults`: the number of symbols. One quote is one row.
- `includePrePost` (default false) adds pre-market and after-hours data where Yahoo has it. Send it only when the user asks.

### Price history

```json
{
  "operation": "history",
  "symbols": ["AAPL"],
  "range": "1mo",
  "interval": "1d",
  "maxResults": 25
}
```

- `range`: `1d`, `5d`, `1mo`, `3mo`, `6mo`, `1y`, `2y`, `5y`, `10y`, `ytd`, `max`.
- `interval`: `1d`, `1wk`, `1mo`, `5m`, `15m`, `30m`, `60m`, `90m`, `1h`. Intraday bars cover recent periods only; `5m` works for the last 60 days.
- `range: "max"` ignores the interval. Yahoo picks the bar size.
- **The cap keeps the oldest bars first and runs across all symbols in the order listed.** A cap that is too low cuts off the newest prices, or whole symbols at the end of the list. Always send a cap above the number of bars, then check that the last bar is recent.

Caps per symbol. These are this plugin's own estimates from trading days in a year, not the Actor's figures:

| Range and interval | Cap for a stock, ETF or index | Cap for crypto (trades every day) |
|---|---|---|
| `5d`, `1d` | 7 | 7 |
| `1mo`, `1d` | 25 | 35 |
| `3mo`, `1d` | 70 | 100 |
| `6mo`, `1d` | 130 | 190 |
| `1y`, `1d` | 260 | 370 |
| `1y`, `1wk` | 54 | 54 |
| `5y`, `1wk` | 265 | 265 |
| `5y`, `1mo` | 62 | 62 |

Multiply by the number of symbols. For a long period, prefer weekly or monthly bars: one year of daily bars costs about USD 0.53, weekly about USD 0.11. The Actor's schema says 10 years of daily bars is about 2,500 rows per ticker.

### Find a ticker

```json
{
  "operation": "search",
  "query": "Vanguard Total Stock Market",
  "maxResults": 7
}
```

- `query` is used only by a search. Left out, it is "Apple", billed. At most 7 matches come back.
- One name can match several listings. Show the matches with exchange and type, and let the user pick.

### Output fields to read

| Field | Meaning |
|---|---|
| `recordType` | `quote`, `history` or `search` |
| `symbol`, `shortName` | Yahoo symbol and name |
| `timestamp` | UTC time of the quote, or the start of the bar |
| `regularMarketPrice` | latest regular-session price (quote rows) |
| `regularMarketDayHigh`, `regularMarketDayLow` | the day's range (quote rows) |
| `fiftyTwoWeekHigh`, `fiftyTwoWeekLow` | 52-week range (quote rows) |
| `open`, `high`, `low`, `close`, `volume` | bar values (history rows; null on quote rows) |
| `currency`, `exchange`, `timezone` | trading currency, exchange, exchange time zone |
| `quoteType`, `sector`, `industry` | search rows |

- **There is no fetch time in the row.** Use the run's finish time.
- **There is no previous close and no day change on a quote.** To show a change, fetch `5d` of daily bars, about USD 0.02 per symbol at most, and calculate it from the last two closes. While the market is open the last bar is not final; say so.
- Whether bars are adjusted for splits or dividends is not documented.

Summary record: `SUMMARY` (outcome, operation, records delivered, failed symbols, stop reason, warnings). An unknown or delisted symbol is listed there and is not charged; the other symbols still run.

## Phemex

### Chosen markets

```json
{
  "marketType": "perpetual",
  "symbols": ["BTCUSDT", "ETHUSDT"],
  "maxResults": 2
}
```

- `marketType`: `spot` (default) or `perpetual`. One type per run. Spot and perpetual prices of one coin are two runs.
- `symbols`: Phemex symbols, not coin names. Empty returns every ticker of the type, billed.
- **Spot symbols that start with S need Phemex's own `s` prefix**: send `sSOLUSDT`, because `SOLUSDT` does not match. Other spot symbols work without it. The same holds for SUI and other coins that start with S.
- `maxResults`: the number of symbols.
- Leave `maxRequestRetries` and `requestTimeoutMs` out.

### A market scan (movers, turnover, funding rates)

```json
{
  "marketType": "spot",
  "quoteAsset": "USDT",
  "maxResults": 200
}
```

- `quoteAsset` filters rows by quote currency, for example `USDT` or `USDC`.
- The Actor does not sort, and the order of rows is not documented. **A ranking needs every row.** Read `OUTPUT`: when the number written is below the number matched, the cap cut the list. Say that the ranking covers only the rows fetched.
- The README's spot run found 174 markets. The number of perpetual markets is not documented. 200 rows cost about USD 0.41.
- A thin market can show a huge percent change. When ranking movers, show `turnover24h` beside the change.

### Output fields to read

| Field | Meaning |
|---|---|
| `marketType`, `symbol`, `baseAsset`, `quoteAsset` | the market; spot symbols start with `s` |
| `lastPrice`, `bidPrice`, `askPrice` | last trade, best bid, best ask, in the quote asset |
| `openPrice`, `highPrice`, `lowPrice` | rolling 24-hour window |
| `priceChange24h`, `priceChangePercent24h` | calculated by the Actor from `openPrice` and `lastPrice` |
| `volume24h`, `turnover24h` | 24-hour volume in the base asset, turnover in the quote asset |
| `indexPrice`, `markPrice`, `fundingRate`, `predictedFundingRate`, `openInterest` | perpetuals only; null on spot |
| `timestamp`, `scrapedAt` | ticker time, fetch time |
| `warnings` | row notes, normally empty |

- Show `fundingRate` and `openInterest` as given. The schema's example rate is 0.0001. Whether that is a fraction, the funding interval and the unit of `openInterest` are not documented; say so when you show them.

Summary records: `OUTPUT` (market type, requested symbols, tickers returned, matched and written, stop reason, warnings) and `SUMMARY`. A symbol that does not exist is skipped. If none match, the run ends with no rows and a warning.
