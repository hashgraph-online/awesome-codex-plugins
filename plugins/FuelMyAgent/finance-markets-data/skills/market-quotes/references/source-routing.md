# Source routing

Which Actor answers which question. Paths in this file are relative to the `market-quotes` skill folder; the other skills read it as `../market-quotes/references/source-routing.md`.

| The user wants | Actor | Skill |
|---|---|---|
| The latest price, day range or 52-week range of a stock, ETF, index or crypto pair | `yahoo-finance` with `operation: "quote"` | `market-quotes` |
| Past prices (open, high, low, close, volume) | `yahoo-finance` with `operation: "history"` | `market-quotes` |
| The ticker for a company, fund or index name | `yahoo-finance` with `operation: "search"` | `market-quotes` |
| Bid, ask, 24-hour change or turnover of a crypto market on Phemex | `phemex-crypto-tickers-scraper` with `marketType: "spot"` | `market-quotes` |
| Funding rate, mark price or open interest | `phemex-crypto-tickers-scraper` with `marketType: "perpetual"` | `market-quotes` |
| US GDP, inflation, jobs, interest or mortgage rates by date | `fred-economic-data-scraper` | `economic-data` |
| Growth, inflation, debt or unemployment by country and year, with projections | `imf-world-economic-outlook-scraper` | `economic-data` |
| A US fund's or ETF's star or sustainability rating | `morningstar-fund-etf-scraper` | `fund-research` |
| A US fund's or ETF's expense ratio, category, yield or assets | none at the moment: the Morningstar Actor returns these empty | `fund-research`, which links the free page |
| What an institutional manager reported holding | `sec-13f-holdings-scraper` | `institutional-holdings` |
| Articles about a ticker or theme | `seeking-alpha-articles-scraper` | `market-news` |
| Market headlines | `marketwatch-scraper` | `market-news` |
| Traders' published chart ideas | `tradingview-ideas-scraper` | `market-news` |

## Choosing between two sources

- **An ETF's price**: Yahoo Finance, about USD 0.01. Use Morningstar only for its ratings; fees, category, yield and assets are currently empty. It costs about USD 0.23 for one fund.
- **Crypto**: Yahoo Finance (`BTC-USD`) for a US dollar price or a price history. Phemex for bid and ask, 24-hour change, turnover and perpetuals. Phemex has no price history.
- **US economy**: FRED for monthly, weekly or daily values. IMF for one figure a year, for comparing countries, or for projections.
- **News on one ticker**: Seeking Alpha has ticker feeds. MarketWatch feeds cannot be searched by ticker.

## Not covered

Say so, and do not guess:

- company fundamentals, earnings, dividends, splits, analyst estimates and options chains;
- real-time or tick-level feeds, order books and trade history;
- company filings other than 13F, insider trades, and "which funds hold this stock" (the 13F Actor searches by manager, not by stock);
- a fund's holdings, its returns beyond one day, and Morningstar's Medalist Rating or analyst reports;
- funds listed outside the United States on Morningstar;
- crypto exchanges other than Phemex, wallets and on-chain data;
- FRED search by keyword, past data vintages, and unit changes made by FRED;
- quarterly or monthly IMF figures and past IMF releases;
- MarketWatch quotes, search and article pages, which the site blocks;
- the full text of premium Seeking Alpha articles.
