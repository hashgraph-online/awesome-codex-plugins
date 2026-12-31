# Economic data contracts

What to send to, and read from, `fred-economic-data-scraper` and `imf-world-economic-outlook-scraper`. Paths in this file are relative to the `economic-data` skill folder. Field names are the Actors' own, read from their schemas on 2026-12-31. Prices are in `../market-quotes/references/price-table.md`. What may be said is in `../market-quotes/references/finance-rules.md`.

## FRED

### The latest value and the one before

```json
{
  "seriesIds": ["UNRATE", "FEDFUNDS", "DGS10", "GDP"],
  "startDate": "2024-01-01",
  "sortOrder": "descending",
  "maxObservationsPerSeries": 2,
  "maxResults": 8
}
```

- `seriesIds` (1 to 50) is required and takes IDs only: no keywords and no URLs. Its default is GDP, CPIAUCSL and UNRATE.
- `startDate` and `endDate` are observation dates, `YYYY-MM-DD`. The start defaults to 2020-01-01, so send an earlier date for older data. Leave `endDate` out for the latest value.
- `sortOrder`: `descending` puts the newest first, `ascending` (the default) the oldest. With a cap, the order decides which values are kept.
- `maxObservationsPerSeries` (1 to 5,000) and `maxResults` (1 to 10,000): always send both. `maxResults` = series × values per series. **Left out, both are 1,000**, which can cost about USD 6.70.
- `includeMissingValues` stays false.
- Add no other field: the Actor rejects unknown ones.

### Change over a year

CPI is an index, not a rate. Fetch 13 monthly values and calculate the yearly change from the newest and the one 12 months earlier.

```json
{
  "seriesIds": ["CPIAUCSL"],
  "startDate": "2024-01-01",
  "sortOrder": "descending",
  "maxObservationsPerSeries": 13,
  "maxResults": 13
}
```

Match the two values by `observationDate`, not by position, because a month can be missing. Label the result "calculated by this plugin from CPIAUCSL". The official headline rate can use a differently adjusted series, so it can differ slightly.

### Series IDs

Named in the Actor's documents:

| ID | Series | Rhythm |
|---|---|---|
| `GDP` | Gross domestic product, current dollars | quarterly |
| `CPIAUCSL` | Consumer price index, all items | monthly |
| `UNRATE` | Unemployment rate | monthly |
| `FEDFUNDS` | Federal funds rate | monthly |
| `DGS10` | 10-year Treasury yield | not stated; read `frequency` |
| `MORTGAGE30US` | 30-year mortgage rate | weekly |

Other IDs this plugin suggests. They are FRED's own names, not from the Actor's documents and not tested: `GDPC1` (real GDP), `CPILFESL` (core CPI), `PCEPI` (PCE price index), `PAYEMS` (nonfarm payrolls), `ICSA` (initial jobless claims), `DGS2` (2-year Treasury yield), `INDPRO` (industrial production), `HOUST` (housing starts). For anything else, ask the user for the code at the end of the series page address on fred.stlouisfed.org. **Always check that the returned `title` is the series you meant** before you show a value.

### Output fields to read

| Field | Meaning |
|---|---|
| `seriesId`, `title` | the series |
| `observationDate`, `value`, `rawValue` | date, number, and the text as published |
| `units`, `seasonalAdjustment`, `frequency` | always show units and adjustment |
| `source`, `release` | who publishes it |
| `notes` | long; read it for copyright or method, never paste it |
| `lastUpdated`, `observationStart`, `observationEnd` | update time, full range of the series |
| `sourceUrl` | the FRED page to link |
| `scrapedAt` | fetch time, UTC |

- For monthly and quarterly series, FRED dates a value with the first day of its period: a GDP row dated 2026-07-01 is the third quarter of 2026. This is FRED's habit, not stated by the Actor.
- When FRED's site fails, values come from ALFRED, its archive, and `source`, `release` and `notes` are empty.
- Requests are one second apart, so 50 series take about two minutes.

Summary record: `OUTPUT` (status, series requested and succeeded, rows, whether the cap cut the data, warnings). One failed series does not stop the others. A run where every request failed ends as `FAILED` with no row charges.

## IMF World Economic Outlook

```json
{
  "entityCodes": ["USA", "CHN", "IND", "DEU"],
  "indicatorCodes": ["NGDP_RPCH", "PCPIPCH"],
  "startYear": 2025,
  "endYear": 2028,
  "includeProjections": true,
  "maxResults": 32
}
```

- `entityCodes` (1 to 100): three-letter country codes, and group codes. The documents name `WEOWORLD` (world), `ADVEC` (advanced economies), `EURO` (euro area) and `WEQ` (a region). Defaults to USA and CHN, billed.
- `indicatorCodes` (1 to 20): from the 15 below. Defaults to growth and inflation, billed.
- `startYear` and `endYear`: defaults 2024 and 2027, at most 100 years apart. Always send both.
- `includeProjections`: true by default. Send false for "actual figures only".
- `maxResults` (default 100, maximum 50,000): entities × indicators × years. The order of rows is not documented, so a lower cap can drop a whole country.
- **One unknown code stops the run** before any row is written; the status message names the bad codes and only the start fee is charged.

| Indicator code | Meaning |
|---|---|
| `NGDP_RPCH` | real GDP growth |
| `NGDPD`, `NGDPDPC` | GDP and GDP per capita, US dollars |
| `PPPGDP`, `PPPPC`, `PPPSH`, `PPPEX` | GDP at purchasing power parity, per capita, share of world GDP, conversion rate |
| `PCPIPCH`, `PCPIEPCH` | inflation, average and end of period |
| `LUR` | unemployment rate |
| `LP` | population |
| `BCA`, `BCA_NGDPD` | current account balance, and as a percent of GDP |
| `GGXCNL_NGDP`, `GGXWDG_NGDP` | government net lending and gross debt, percent of GDP |

### Output fields to read

| Field | Meaning |
|---|---|
| `entityCode`, `entityName`, `entityType` | `country`, `region` or `group` |
| `indicatorCode`, `indicatorName`, `unit` | always show the unit from the row |
| `year`, `value` | one figure a year |
| `isProjection`, `projectionStartYear` | true means an IMF staff projection, not a result |
| `source`, `vintage`, `lastModified` | the release, for example "October 2026" |
| `sourceUrl`, `retrievedAt` | link, fetch time |

- A missing IMF value gives no row. Show "no IMF value", never zero.
- A row with `isProjection` false can still be an IMF estimate: the schema calls these "historical/estimated".
- Annual figures from the current release only.

Summary record: `OUTPUT` (outcome `DATA`, `EMPTY`, `REJECTED` or `FAILED`, delivered count, whether capped, warnings, `failedIndicators`).
