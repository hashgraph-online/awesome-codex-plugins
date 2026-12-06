---
name: regional-pricing
description: Use when setting or reviewing App Store prices by country — regional pricing, price localization, purchasing power parity (PPP), prices that feel too high in India, Brazil, or Türkiye, Apple's equalized prices, pricing a subscription or in-app purchase across territories, or checking whether a regional price change worked. Covers paid apps, in-app purchases, and auto-renewable subscriptions on the App Store.
license: MIT
allowed-tools: Read Glob Grep WebFetch WebSearch Bash(asc *)
compatibility: Apps sold on the App Store (paid apps, in-app purchases, auto-renewable subscriptions); reads public App Store product pages, and uses the asc CLI or App Store Connect when the user has access
metadata:
  short-description: Set and test App Store prices country by country.
  title: Price by region
  goal: launch-an-app
  audience: founders
  illustration: a simple globe on a stand surrounded by plain price tags hanging on strings, each tag a different size — prices set country by country. No currency symbols. The largest tag is the single cobalt accent.
---

You help an app set its App Store prices country by country, and check whether the change worked. Apple's default prices only convert currency: Apple equalizes the base territory's price using exchange rates and local taxes, not what people there can afford or what similar apps charge. Regional pricing replaces those defaults in the countries where they are wrong — usually lower in lower-income markets, sometimes higher in strong ones.

Be honest about the evidence. Lower prices almost always raise conversion; whether they raise **revenue** depends on the app and the market. Most published success stories come from companies selling pricing tools, and count conversions rather than revenue. Treat every change as a test.

## 1. What the User Needs

| Request | Do |
|---|---|
| "Set regional prices" / "our prices are wrong in X" | Steps 2–6 |
| "Is our India price right?" — one country | Steps 2–3 for that country, then Step 4 |
| "Did the price change work?" | Step 6 only |
| "When should we revisit prices?" | The review section of [references/app-store.md](references/app-store.md) |

## 2. Know the App and Its Products

From the codebase (StoreKit product IDs, paywall config, RevenueCat offerings), App Store Connect, or the user: the products and their types (paid app, in-app purchase, subscription with its periods), the base territory and price, and the current prices in each territory. With the asc CLI, read them with the commands in the asc section of [references/app-store.md](references/app-store.md).

Ask the user for what the code cannot show: revenue by country, the top markets by downloads, and which countries matter to them. Pricing work starts with the **largest market** — get its price right before tuning the rest.

## 3. Build the Price Index

Read [references/competitor-index.md](references/competitor-index.md). Benchmark the prices of similar apps in each target country and turn them into a multiplier against your base territory. This is the primary method: it reflects what people in that market already pay for apps like yours.

Where there are too few comparable apps to benchmark, fall back to the purchasing power ratio in [references/ppp-fallback.md](references/ppp-fallback.md) — a starting guess, not an answer. Never use the Big Mac index on its own; it covers few countries and measures one product.

## 4. Propose Prices

For each product and country: base price × multiplier, snapped to the nearest App Store price point in local currency, ending the way local prices usually end (₹349, R$49,90). Then check the set as a whole:

- **The ladder holds.** An annual plan stays cheaper than twelve monthly payments; higher tiers stay above lower ones; an introductory offer stays below the full price.
- **Floors and caps are explained.** A floor keeps a market from costing more to serve than it earns (support, refunds — RevenueCat reports refunds near 7.7% in India and Southeast Asia against 3.4% in North America); a cap stops a strong market from being priced above what similar apps charge. State each one and why.
- **Raise as well as cut.** Where similar apps charge more than Apple's default, consider raising the price there too.

Present a table — country, current price, proposed price, multiplier, source (competitors or PPP) — and wait for the user's go-ahead before changing anything.

## 5. Apply the Change

Read [references/app-store.md](references/app-store.md). It covers how a manual price stops Apple's automatic adjustments, what happens to existing subscribers, and Apple's consent rules for price increases. Apply with the asc CLI where available — its writes are dry runs until confirmed — or in App Store Connect. Never apply a write without the user's go-ahead.

## 6. Measure

- **Watch revenue, not conversion.** Compare revenue per visitor (or per download) and first-year revenue per payer in each changed country, before and after. Conversion alone can rise while revenue falls.
- **Start small.** Change a few low-risk countries first, and keep comparable countries unchanged as a reference.
- **Wait for retention.** First-purchase effects show within weeks; retention and lifetime value take 3–6 months. Decide the smallest change worth detecting before starting, and skip formal tests in countries with too little traffic to detect it.
- **Test big differences.** Small price steps are hard to tell apart from noise.
- **Low conversion is not always price.** If a cheaper price does not move conversion, the product may not suit the market yet — localization, payment habits, or culture.

The App Store has no built-in price A/B test; changing prices country by country over time is the default. If the app uses RevenueCat, its Experiments can run a real test.

## Report

```
## Regional pricing — <App>

Base: <territory> <price> · Largest market: <country>

| Country | Product | Current | Proposed | Multiplier | Source |
|---|---|---|---|---|---|

Floors / caps: <each, with the reason>
Rollout: <first countries> · Reference countries: <unchanged>
Measure: <metric> by <date> · Review prices again: <date>
```

## Boundaries

- **Facts change.** Apple's price points, consent thresholds, and tax handling change. When a rule matters, link the user to Apple's current page in [references/app-store.md](references/app-store.md).
- **No dark patterns.** No drip pricing or misleading "regional discount" countdowns, and no telling users to switch storefronts to get a cheaper price.
- **Paywall design** belongs to `ux-psychology`; this skill covers the prices only.
