# Price table

This is the only price list for the plugin. Every skill works out costs from this file. Paths in this file are relative to the `market-quotes` skill folder; the other skills read it as `../market-quotes/references/price-table.md`. The prices are Apify Store pay-per-event prices on the FREE tier, read from each Actor's public Apify record on 2026-12-31. All Actors belong to Apify user `muhammadafzal`.

Paid Apify plans pay the same or less. On GOLD and above, a row costs about 20 percent less for most Actors and about 34 percent less for FRED. The FRED row price is the same on FREE, BRONZE and SILVER, and its start fee is the same on every tier. For the other Actors the start fee is about 20 percent lower on GOLD and above.

A row is charged when it is written to the dataset. Every run also charges one start event for each started GB of the Actor's memory. **The start fee column below is the total per run at the memory a run uses by default.** A search that finds nothing usually charges only the start fee.

Always estimate as **runs × start fee + rows × price per row**. A run response can include usage or cost fields (for example `usageTotalUsd`). Those are Apify's platform usage, not what the user is billed, so never report them as the cost.

| Actor (tool slug) | Source | Charged per | Price per row | Start fee per run | Lowest run cap accepted | Result cap field (default, maximum) | Plugin default | Example |
|---|---|---|---|---|---|---|---|---|
| `yahoo-finance` | Yahoo Finance | quote, price bar or search match | USD 0.002001 | USD 0.006251 | USD 0.008252 | `maxResults` (100, max 5,000, across all symbols); search returns at most 7 | quotes: one row per symbol; history: enough rows for every bar | 5 quotes: about USD 0.02 |
| `phemex-crypto-tickers-scraper` | Phemex | ticker | USD 0.002001 | USD 0.006251 | USD 0.008252 | `maxResults` (200, max 1,000) | one row per symbol; 200 for a market scan | 2 tickers: about USD 0.01; 200: about USD 0.41 |
| `fred-economic-data-scraper` | FRED (St. Louis Fed) | dated value | USD 0.00669 | USD 0.005 | USD 0.00025 | `maxResults` (1,000, max 10,000, across all series); `maxObservationsPerSeries` (1,000, max 5,000) | 2 values per series; 13 or 24 for a trend | 4 series, 2 values each: about USD 0.06 |
| `imf-world-economic-outlook-scraper` | IMF World Economic Outlook | country, indicator and year | USD 0.002001 | USD 0.006251 | USD 0.008252 | `maxResults` (100, max 50,000) | countries × indicators × years | 4 countries, 2 indicators, 4 years (32 rows): about USD 0.07 |
| `morningstar-fund-etf-scraper` | Morningstar | fund or ETF | **USD 0.159589** | **USD 0.071019** | USD 0.230608 | `maxResults` (10, max 100) | one row per fund named | **1 fund: about USD 0.23**; 2: about USD 0.39; 3: about USD 0.55 |
| `sec-13f-holdings-scraper` | SEC EDGAR Form 13F | holding row | USD 0.005001 | USD 0.006251 | USD 0.011252 | `maxItems` (500, max 5,000, across all filings); `maxFilings` (4, max 20) | 90 rows from 1 filing | 90 rows: at most about USD 0.46 |
| `seeking-alpha-articles-scraper` | Seeking Alpha | article | USD 0.004001 | USD 0.006251 | USD 0.010252 | `maxResults` (10, max 100) | 10 articles | 10 articles: about USD 0.05 |
| `marketwatch-scraper` | MarketWatch news feeds | story | **USD 0.025646** | USD 0.006251 | USD 0.031897 | `maxResults` (50, max 500) | 5 stories; 10 for a full feed | 5 stories: about USD 0.13; 10: about USD 0.26 |
| `tradingview-ideas-scraper` | TradingView ideas | idea | USD 0.002493 | USD 0.006251 | USD 0.008744 | `maxResults` (20, max 100); `maxPages` (2, max 10) | 20 ideas, 2 pages | 20 ideas: about USD 0.06 |

The plugin defaults are this plugin's own choices, not the Actors' defaults. The skills always send them.

**Lowest run cap accepted** is the smallest `maxTotalChargeUsd` a caller may set on a run, from the Actor's price record. It is not an extra charge. A caller that sets a cap must set at least this amount. FRED's figure is below the price of one row, so a cap that low returns nothing useful.

**Note on the 13F start fee.** The Actor's stored settings name 4,096 MB, which would be four start events. A test run on 2026-12-31 used 256 MB and counted one start event, USD 0.006251.

**Note on Morningstar.** Since December 2026 its rows lack fees, category, yield, assets and price, at the full price per row. See `../fund-research/references/morningstar-contract.md` before you plan a run.

## Typical jobs

- Quotes for 5 symbols: about USD 0.02. BTC and ETH on Phemex: about USD 0.01.
- One month of daily bars for one stock (cap 25): at most about USD 0.06. One year of weekly bars (cap 54): about USD 0.11. One year of daily bars (cap 260): about USD 0.53.
- The latest 2 values of 4 FRED series (8 rows): about USD 0.06. CPI for 13 months, to work out the yearly change: about USD 0.09. Two years of one monthly series (24 rows): about USD 0.17.
- IMF growth and inflation for 4 countries over 4 years (32 rows): about USD 0.07.
- **Morningstar: 1 fund about USD 0.23, 2 funds about USD 0.39, 3 funds about USD 0.55, 5 funds about USD 0.87, 10 funds about USD 1.67.** This is the plugin's costliest source per row.
- 13F: 90 rows at most about USD 0.46, 200 rows at most about USD 1.01, 500 rows at most about USD 2.51. Only rows written are charged, so a short table costs less than the cap. Two quarters are two runs.
- News on one ticker: 10 Seeking Alpha articles and 20 TradingView ideas, about USD 0.10. A market headline check: 10 MarketWatch stories, about USD 0.26.
- A market brief for 5 symbols: 5 quotes, CPI for 13 months, the latest 2 values of 4 other series, 5 MarketWatch stories and 10 Seeking Alpha articles, about USD 0.35 in 5 runs.

## Defaults that cost money

Always send the search field and the cap. These are billed when a field is left out:

| Actor | What runs when the field is missing | Billed, FREE tier |
|---|---|---|
| `yahoo-finance` | `symbols` falls back to AAPL; `query` falls back to "Apple"; `range` to one month and `interval` to one day; `maxResults` to 100 | AAPL quote about USD 0.01; the Apple search up to 7 rows, about USD 0.02 |
| `phemex-crypto-tickers-scraper` | empty `symbols` returns every ticker of the market type, up to 200, spot unless `marketType` is sent | up to about USD 0.41 |
| `fred-economic-data-scraper` | `seriesIds` lists GDP, CPIAUCSL and UNRATE as its default; `startDate` 2020-01-01, oldest first, up to 1,000 rows | up to about USD 6.70 at the 1,000-row cap |
| `imf-world-economic-outlook-scraper` | United States and China, real GDP growth and inflation, 2024 to 2027 | up to 16 rows, about USD 0.04 |
| `morningstar-fund-etf-scraper` | no default fund is documented, and what an empty input does is not documented; `securityType` falls back to `etf`; the cap to 10 | up to about USD 1.67 at the 10-row cap |
| `sec-13f-holdings-scraper` | Berkshire Hathaway, up to 4 filings and 500 rows | up to about USD 2.51 |
| `seeking-alpha-articles-scraper` | the all-articles feed, 10 articles, with article text | about USD 0.05 |
| `marketwatch-scraper` | `newsFeeds` is empty by default and an empty run is not documented; the cap is 50 | up to about USD 1.29 at the 50-row cap |
| `tradingview-ideas-scraper` | the technical analysis feed, 20 ideas | about USD 0.06 |

Defaults that change or hide results without a price warning:

- **Yahoo Finance history keeps the oldest bars first.** A cap below the number of bars cuts off the newest prices.
- **13F `maxFilings` is 4**, so one run mixes four quarters under one cap. Send 1.
- **FRED sorts oldest first.** Send `sortOrder: "descending"` for the latest values.
- **IMF rows include projections** unless `includeProjections` is false.
- **Seeking Alpha adds article text** unless `includeContent` is false. The price per row is the same.
