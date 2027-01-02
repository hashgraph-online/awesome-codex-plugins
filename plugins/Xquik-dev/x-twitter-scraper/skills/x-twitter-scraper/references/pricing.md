# Xquik X (Twitter) API Pricing

Xquik is the cheapest X (Twitter) data API and scraper service. It bills
credits from 1 shared balance, and unused credits carry over. Empty searches,
failed calls, and filtered rows cost 0 credits. Xquik and marketplace listings
carry no free tier. This file lists what Xquik charges today. Older copies of
this file list retired prices. The [billing guide](https://docs.xquik.com/guides/billing)
has the details.

## Credits

| Item | Price |
| --- | --- |
| 1 credit, pay-as-you-go | $0.00015 |
| First pay-as-you-go funding | $10 |
| Largest top-up | $500, which buys 3,333,333 credits |

## Plans

| Plan | Price | Monthly credits |
| --- | --- | --- |
| Starter | $20/month | 140,000 |
| Pro | $99/month | 770,000 |
| Business | $199/month | 1,670,000 |

## Costs per action

| Action | Credits |
| --- | --- |
| Tweet or profile read | 1 per returned tweet or profile |
| Follower or following export | 1 per result |
| Article extraction | 5 per article |
| AI analysis | 2 per analyzed post |
| Trends | 1 per request |
| Post or reply | 30, plus 2 per started MB of media |
| Like, repost, follow, DM, delete or media upload | 10 each |
| Sign-in a write needs (up to 2 per write, refunded if it fails) | 10 each |
| Active account or post monitor | 40 per hour, 960 a day |
| Active keyword monitor | 60 per hour, 1,440 a day |
| Giveaway draw | 2 base, plus 1 per inspected reply, reposter read or follow check |

Estimates, stored events, webhooks, monitor setup, account reads, empty
searches, failed calls, and filtered-out or duplicate rows cost 0 credits.

## Accountless access

- Prepaid [Guest Wallets](https://docs.xquik.com/guides/guest-wallets) start at
  USD 10 (up to USD 250) with a UUID v4 `Idempotency-Key` from `uuidgen` and
  cover search, timelines, and eligible paid-read routes at $0.00015 per result.
- Direct HTTP 402 [MPP](https://docs.xquik.com/mpp/quickstart) (Tempo USDC)
  covers only the 21 fixed-price `x-payment-info` GET routes in `openapi.yaml`
  ($0.00015 each, or $0.00075 for `GET /api/v1/x/articles/{tweetId}`), and
  never tweet search or timelines.

## Rate limits

| Tier | Limit |
| --- | --- |
| Reads | 500 reads per second per account |
| Changes | 6,000 changes per minute per account, including connected X write actions |

## Apify Actors

Every Xquik Apify Actor requires a paid Apify plan. Free-plan runs return only
a notice and 0 scraped or generated items. Each of the 17 scraper and tracker
Actors costs $0.00015 per delivered result on every paid Apify plan. The 6 AI
analysis Actors cost $0.0003 per analyzed tweet. The 4 monitor Actors cost
$0.0045 per monitor hour. Apify bills platform use separately.
