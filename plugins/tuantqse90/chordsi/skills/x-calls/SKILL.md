---
name: x-calls
description: >-
  Shows the calls tracked traders made over the last 7 days, graded by what the price did since. Two sources: posts on
  X by the market commentators Chord tracks (a model keeps only posts where the author takes a side on a listed
  company, with the quote and a link), and trades by wallets with a booked profit record on Robinhood Chain, Arc and
  Monad (what they bought or sold, how much, their record, whether they still hold). Also the tokens most called and
  whether those calls went the caller's way. Use when the user asks what traders or influencers are calling, who is
  buying a stock token, what smart wallets bought this week, or how a caller's picks did. Not for one wallet's full
  history, token safety, or advice to copy a trade. Read only; never signs or moves funds.
license: MIT
compatibility: Needs python3 and HTTPS to api.getchord.xyz. Set CHORD_API_KEY (free at chordsi.xyz/me).
metadata:
  author: Chord (getchord.xyz)
  homepage: https://chordsi.xyz/s/x-calls
  version: "1.0.0"
---

# Calls on X

Calls from people with a record, each with its move since and graded 48 hours after it. Calls from posts: Chord reads new posts of the 120 US
stock accounts it tracks every two hours; a model keeps a post only when the author's own words take a long or short
side on a company, and the quote must be in the post. Crypto has no tracked accounts yet. Calls from wallets: a
wallet's trades in one token within one sitting (no gap over six hours) count as a call when they net at least $500
and 60% of the dollars went one way; the wallet must have booked at least $250 of profit. Rebuilt every ten minutes.

## Run it

```bash
python3 scripts/x_calls.py MARKET [--source wallets|posts|both] [--symbol T] [--limit N]
```

- `MARKET`: `stocks` or `crypto`.
- `--source`: `posts` (X), `wallets` (on-chain trades) or `both` (default).
- `--symbol NVDA,AMZN`: only calls on these symbols or tickers.
- `--limit`: calls listed per source, newest first (default 15, max 100).

Example: `python3 scripts/x_calls.py stocks`

## Read the answer

`calls` holds one entry per source.

- `totals`: calls in the window, longs or buys against shorts or sells, and `rightWayPct`: of the `graded` calls, the
  share that had gone the caller's way 48 hours after the call, in percent. `open` calls are newer and not counted.
- `blindPct`: the same tokens in the same direction at every hour of those days, the share a blind call gets. Say it beside
  `rightWayPct`: a share close to it shows where the market went, not that the callers knew.
- `standouts`: the tokens most called (posts: by two accounts or more), with each side's callers and average move.
- Posts: `handle`, `quote` (the author's words) and `url` (the post), `side` long or short, `ticker`, `postedUtc`,
  `entryUsd` (the price when Chord read the post, `readUtc`, not when it was posted), `priceUsd` now, `movePct`.
- Wallets: `wallet`, `chain`, `side` buy or sell, `usd` (net dollars), `entryUsd` (average price), `movePct`, `held`
  (`all`, `part` or `none` of a buy still held), `tx`, and `record`: profit the wallet booked (`bookedUsd`), its share
  of tokens in profit (`winRatePct`), over `window`.
- `after48h`: the price 48 hours after the call and the move to it; null while the 48 hours are not over.
- `streak`: of a caller's graded calls in the window, how many were right after 48 hours (shown from three).
- `asOf`: when the list was built, UTC. A `note` says when a market has no tracked accounts, or when Chord is not reading
  its wallet calls at the moment: an empty list then does not mean that nobody traded. Say so.

## How to answer the user

1. Name the caller (handle or short wallet), the side, the asset and the move since: "@Stephanie_Link went long PWR;
   up 9.5% since Chord read the post".
2. For posts, quote the author's words and give the link. For wallets, give the dollars and the booked record.
3. Say the window (7 days) and the time of the list. A call that went the right way says nothing about the next one.
4. Never tell the user to copy a call or trade.

## Cost

One call per source: the default (`both`) is 2 calls. 10,000 calls a month are free; then $0.0003 a call from your ChordSI
credit. If the script exits with code 4, show the person the message: their credit is empty or a limit was reached,
and chordsi.xyz/me is where they top up. A `WARMING` error means the list is being built; try again in a few minutes.
