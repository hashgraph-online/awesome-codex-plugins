# Competitor Price Index

The primary way to set a country's price: look at what similar apps charge there, and price relative to that. RevenueCat's price localization guide recommends this over indexes like PPP or the Big Mac index, because it reflects what people in that market already pay for apps.

Source, checked December 2026: https://www.revenuecat.com/blog/growth/price-localization-for-apps

## Pick the Benchmark Apps

About **10 apps**, chosen with the user:

- Direct competitors in the same category
- Well-known subscription apps users already compare against (the category leaders)
- Local competitors in each target country, where they exist

Use apps sold with the same model — subscription against subscription, one-time against one-time — and the same period (monthly against monthly).

## Read Their Prices

Each App Store product page lists an app's in-app purchases and subscriptions with prices in that storefront's currency:

```
https://apps.apple.com/<country>/app/id<app-id>
```

`<country>` is the two-letter storefront code (`in`, `br`, `tr`, `gb`). The in-app purchase list appears in the page's data as name and price pairs. A paid app's own price also comes from the iTunes Lookup API: `https://itunes.apple.com/lookup?id=<app-id>&country=<country>`.

Caveats:

- The page shows the most popular in-app purchases, not all of them, and product names do not always say the period. Match products by name and price level, and say when a match is a guess.
- Prices include tax in most storefronts. Compare like with like: your own customer prices, not your proceeds.

## Build the Index

For each benchmark app and country, divide its local price — converted to the base currency at today's exchange rate — by its price in your base territory. That is the app's ratio for the country.

The country's multiplier is the **median** ratio across the benchmark apps: one outlier should not move it. Record how many apps it rests on. With fewer than about four comparable apps, treat the multiplier as weak and cross-check it against `ppp-fallback.md`.

## What It Usually Shows

RevenueCat reports, as of its 2025 guide: in India, Apple's equalized price sits about 21% below the US price, while most apps go 50–80% lower. In the UK, Apple's equalized price is about 26% above the US, while most apps charge about 10% less. The gap between Apple's defaults and what the market charges is largest in lower-income countries.
