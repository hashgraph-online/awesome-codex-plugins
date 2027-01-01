# Output format

How rows are shown and saved. Paths in this file are relative to the `market-quotes` skill folder; the other skills read it as `../market-quotes/references/output-format.md`. Labels, times and what may be said are in `references/finance-rules.md`.

## Tables in chat

Show at most 15 rows. Leave out a column that is empty for every row. Keep the source's own number of decimals for prices, and shorten large values (USD 472.6 million) with the exact figure in the CSV.

| Topic | Columns |
|---|---|
| Quotes | Symbol, Name, Price, Currency, Price time, Day range, 52-week range, Exchange |
| Price history | Date, Open, High, Low, Close, Volume; for more than 15 bars, show first, last, highest and lowest close and offer a CSV |
| Phemex tickers | Market, Type, Last trade, Quote asset, Bid, Ask, 24h change, 24h turnover, Ticker time; add Mark, Index, Funding, Open interest for perpetuals |
| FRED | Series (ID), Value, Units, Observation date, Previous value, Adjustment, Updated, Link |
| IMF | Country, Indicator, one column per year with projections marked "P", Unit |
| Funds | Ticker, Name, Category, Expense ratio %, Yield %, Assets, Star rating, Price, As of, Link |
| 13F holdings | Issuer, Class, Shares or principal, Reported value USD, Weight %, Put or call |
| News | Source, Headline (linked), Published, Tickers, The author's point in one line |
| Ideas | Title (linked), Symbol, Author's label, The author's point in one line |

## Closing lines

End every answer with these, filled in:

```
Price times are shown in the table; fetched <time and zone> (<source>). <Delay or age sentence from finance-rules.md>
Data only, not investment advice.
Not covered: <what was asked and not found, or not available>
Apify cost: about USD X for N rows in M runs, billed to your Apify account.
```

Work the cost out from `references/price-table.md`. Never quote the usage or cost figures in a run response.

## CSV file

When the user wants a file, or there are more than 15 rows, write `market-data-<subject>-<YYYY-MM-DD>.csv` in the working folder (in a chat app, offer it as a download), one figure per line:

`section, source, id, name, figure, kind, value, unit_or_currency, figure_date, period, fetched_at, link, note`

- `section`: quotes, history, crypto, economy, funds, holdings, news or ideas.
- `id`: ticker, Phemex symbol, FRED series, IMF entity and indicator codes, or CUSIP.
- `figure`: the source's field name, for example `regularMarketPrice`. `kind`: the label from `references/finance-rules.md`.
- `figure_date`: the time of the price, observation or article. `period`: the 13F report period, the IMF year or the bar interval.
- `note`: "calculated by this plugin", "IMF projection", "publication time not shown" and the like.
- News and ideas: the headline in `name`, the tickers in `id`, no article text.

For price history alone, a plain table is easier to use: `symbol, date, open, high, low, close, volume, currency, interval, fetched_at`.

A cell that starts with `=`, `+`, `-` or `@` and is text, not a number, gets a leading apostrophe, so a spreadsheet does not run it as a formula.
