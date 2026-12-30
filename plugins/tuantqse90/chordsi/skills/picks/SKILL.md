---
name: picks
description: >-
  Shows Chord's current board of bullish and bearish token signals, each with its confidence, the reasons for it, the
  strongest reasons against it and the tape facts behind it (buy share, real buyers, VWAP, volume, holders), next to
  the board's measured track record: how many past picks moved their way and the average move. Covers the busiest
  tokens on Arc, Robinhood Chain, Base, BNB Chain, Avalanche, Arbitrum and Ethereum, rebuilt every 4 hours. Filters
  by side, chain and confidence. Use when the user asks for bullish or bearish setups, token ideas or signals right
  now, or how often Chord's picks are right. Not for Monad or Solana, stocks, price targets, one token's safety (use
  token-check), or a promise that a pick will work: these are signals with a hit rate, not advice. Read only.
license: MIT
compatibility: Needs python3 and HTTPS to api.getchord.xyz. Set CHORD_API_KEY (free at chordsi.xyz/me).
metadata:
  author: Chord (getchord.xyz)
  homepage: https://chordsi.xyz/s/picks
  version: "1.0.0"
---

# Picks

Every 4 hours Chord scores the busiest tokens on each covered chain from its own trade tape: momentum, buy share, the
share of buying from wallets that are not bots or routers, holder spread, distance to the day's VWAP, and penalties
for a thin or risky tape. No language model. Tokens under $2k or 15 trades in the last hour are not scored; majors,
stablecoins, tokenized stocks and wash or bot tapes are screened out. Each pick is recorded with its price and graded
later against hourly candles, so the board carries its own record. Targets and stops are used inside the grading but
are not published.

## Run it

```bash
python3 scripts/picks.py [--side bullish|bearish] [--chain CHAIN] [--confidence low|medium|high] [--limit N] [--coverage]
```

- `--side`: only bullish or only bearish. `--confidence`: that level or higher.
- `--chain`: `arc`, `robinhood`, `base`, `bnb`, `avalanche`, `arbitrum` or `ethereum`.
- `--limit`: picks listed, strongest first (default 10, max 100). The counts always cover the whole board.
- `--coverage`: also how many tokens each chain-keyed board looked at, scored and left out, and why.

Example: `python3 scripts/picks.py --side bullish --limit 5`

## Read the answer

- `trackRecord`: `picksGraded`, `stillOpen`, `rightWayPct` (share of graded picks whose price moved the pick's way
  from the pick price to the latest hourly close, up to 48 hours on), `avgMovePct` (that move, averaged; positive = the
  pick's way). `caveats` say when the record covers far less than 7 days or most picks are still under 48 hours old:
  pass them on.
- `board`: when it was built (UTC), its age, the next run, and counts by side and chain.
- `picks`: `chain`, `symbol`, `name` (a symbol alone can be ambiguous, for example AMC on Robinhood Chain), `token`
  address, `side`, `confidence`, `score` (sign = side, size = strength), `priceAtPickUsd`, `pickedUtc`,
  `marketCapUsd` (total supply times price; Arc and Robinhood Chain only), `why`, `against`, and `facts`: change over
  24 hours, buy share of the last hour and day, `realBuyerPct`, `top10HoldersPct`, `vsVwapPct`, last hour against the
  prior six, volume, traders, and `minTradeUsd` where the chain skips small trades.
- `coverage` (with `--coverage`): per chain, board rows, candidates, scored, picks and `leftOut` reasons.

## How to answer the user

1. Start with the record: "Of the last 120 picks, 60% moved their way, by +0.5% on average; most are still under
   48 hours old." Never quote the picks without it.
2. Then each pick: symbol and chain, side and confidence, the top two reasons and the strongest reason against, with
   the price at the pick and how long ago it was made.
3. Call them signals with a measured hit rate. Never call one a sure thing, never give a target or a stop, never say
   to buy or sell. Suggest token-check before the person trades an unfamiliar token.
4. If the board is empty or nothing matches the filters, say so; do not fill in picks of your own.

## Cost

One call. 300 calls a month are free; then $0.006 a call from your ChordSI credit. If the script exits with code 4, show
the person the message: their credit is empty or a limit was reached, and chordsi.xyz/me is where they top up.

## Chord endpoints it calls

- `GET /v1/ask/picks`: the board, its 7-day track record and coverage (no parameters; the filters run in the script).
