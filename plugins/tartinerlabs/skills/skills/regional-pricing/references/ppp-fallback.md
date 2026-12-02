# Purchasing Power Fallback

For countries where too few comparable apps exist to build a competitor index. A purchasing power ratio says how expensive a country is relative to the base territory; it does not say what people pay for apps. Use it as a starting guess, then move towards what competitors charge once you can see it.

## The Ratio

The World Bank publishes both halves through its free API, with no key:

- `PA.NUS.PRVT.PP` — PPP conversion factor for private consumption (local currency per international dollar). Prefer it over `PA.NUS.PPP` (the GDP-based factor): it measures what households pay.
- `PA.NUS.FCRF` — official exchange rate (local currency per US dollar, period average)

```
https://api.worldbank.org/v2/country/IND;BRA;TUR/indicator/PA.NUS.PRVT.PP?format=json&mrnev=1
https://api.worldbank.org/v2/country/IND;BRA;TUR/indicator/PA.NUS.FCRF?format=json&mrnev=1
```

`mrnev=1` returns the most recent year with a value. The country codes are ISO alpha-3, the same codes App Store Connect uses for territories.

**Ratio = PPP factor ÷ exchange rate.** Below 1, the country is cheaper than the US. With 2025 values, India comes out near 0.23, Brazil near 0.46, Türkiye near 0.45 and the UK near 0.92.

For a base territory other than the US, divide each country's ratio by the base territory's ratio.

## Limits

- **It lags.** The data is annual and comes out late. In countries with fast inflation or a falling currency (Türkiye, Argentina, Egypt), last year's ratio can be far off; check the exchange rate's recent movement before trusting it.
- **It is not willingness to pay.** Apps are global products. Most apps price well above the raw ratio in the cheapest countries, so apply a floor (for example 0.25–0.35 of the base price) and say why.
- **Coverage gaps.** Some territories have no recent value. Use a similar neighbouring country, and say so.

The Big Mac index (The Economist) covers only about 55 countries and one product. Use it at most as a sanity check, never as the source.
