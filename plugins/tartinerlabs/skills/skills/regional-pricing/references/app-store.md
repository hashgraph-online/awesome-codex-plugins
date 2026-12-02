# Applying Prices on the App Store

## How Apple Sets Prices

Each app, in-app purchase, and subscription has a **base territory**. Apple turns the base price into prices for every other territory — equalization — using exchange rates, certain taxes, and each territory's price points and rounding. A price you set yourself in a territory is a **manual price**; the rest are automatic.

- **Manual prices stop following Apple.** Apple adjusts automatic prices when exchange rates or taxes change, announcing it in App Store Connect at least 14 days ahead. It never adjusts a manual price. Once a country is priced by hand, nobody re-checks it unless you do — see "Review" below.
- **Subscriptions never change by themselves.** Apple does not adjust auto-renewable subscription prices in any territory; every change is yours.
- **Prices are price points, not free amounts.** Each territory has a fixed ladder of customer prices. Snap a proposed price to the nearest point.

Sources, checked December 2026: https://developer.apple.com/help/app-store-connect/manage-app-pricing/set-a-price and https://developer.apple.com/documentation/appstoreconnectapi/configuring-subscription-prices-across-territories

## Existing Subscribers

- **Price cuts:** existing subscribers can keep their current price or move to the new one. Keeping them on their old price is usually right when the cut is a test — prices that move back and forth confuse people and raise cancellations.
- **Price increases:** Apple notifies subscribers in advance. Above Apple's thresholds, more than once a year, or where local law requires it, subscribers must **opt in**, and those who do not stop renewing. Germany, Austria, Poland, and Korea require consent for every increase. The thresholds are set per territory and change; check Apple's table before raising a price: https://developer.apple.com/help/app-store-connect/reference/in-app-purchases-and-subscriptions/auto-renewable-subscription-price-increase-thresholds/
- **New subscribers only** is the safer default for a test: raise or cut the price for new customers and leave the current ones where they are.

## With the asc CLI

The `asc` CLI ([tartinerlabs/mcp](https://github.com/tartinerlabs/mcp)) reads and writes prices with your own App Store Connect API key. Every write is a dry run until `--yes`; show the user the dry run before applying.

| Task | Command |
|---|---|
| Read an app's prices | `asc pricing <app-id>` |
| Read an in-app purchase or subscription | `asc iap show <iap-id>` · `asc subscriptions show <subscription-id>` |
| Set an app's price with country overrides | `asc pricing set <app-id> --base-territory USA --price 4.99 --override IND=1.99 --override BRA=2.99` |
| Same for an in-app purchase | `asc iap price <iap-id> --base-territory USA --price 4.99 --override IND=1.99` |
| Same for a subscription | `asc subscriptions price <subscription-id> --base-territory USA --price 9.99 --override IND=2.99` |

Overrides are matched to the nearest price point, and the dry run shows the match. `pricing set` and `iap price` replace the whole schedule but keep later scheduled changes unless `--drop-scheduled`; `--start-date` schedules the change. `subscriptions price` keeps existing subscribers on their price unless `--no-preserve-current-price`.

## Without the CLI

In App Store Connect: the app → **Pricing and Availability** (for the app), or the in-app purchase or subscription → **Price Schedule** / **Subscription Prices** → edit a country's price. Apple shows the equalized price next to each country; any price you change there becomes manual.

## Review

Manual prices drift as exchange rates and inflation move. Set a review date when applying the change — every 6 months, and sooner for countries whose currency moves fast (Türkiye, Argentina, Egypt, Nigeria). At each review, rebuild the index, compare it with the current prices, and change only countries where the gap is large: frequent small changes cost more in confusion than they gain.
