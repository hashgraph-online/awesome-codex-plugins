---
name: picks
description: >-
  Lists the tokens whose trading stands out right now on Chord's own tape, each with its reasons in plain words and the
  numbers behind them: the buy or sell share of the last hour, its volume against the six hours before, and the share of
  the day's buying done by bots and routers. Covers the busiest tokens on Arc, Robinhood Chain, Base, BNB Chain,
  Avalanche, Arbitrum and Ethereum, rebuilt every 4 hours, biggest last hour first. Filters by chain. Use when the user
  asks which tokens have unusual buying or selling, what is moving right now, or for today's picks. Not for Monad or
  Solana, stocks, a call on where a price goes, price targets, or one token's safety (use token-check). Read only.
license: MIT
compatibility: Needs python3 and HTTPS to api.getchord.xyz. Set CHORD_API_KEY (free at chordsi.xyz/me).
metadata:
  author: Chord (getchord.xyz)
  homepage: https://chordsi.xyz/s/picks
  version: "2.0.0"
---

# Picks

Every 4 hours Chord reads the busiest tokens on each covered chain from its own trade tape and lists those whose trading
is unusual: buys or sells far over half of the last hour, a last hour far above or below the six before it, or buying
done mostly by bots and routers. Each row says why in plain words, with the numbers. No language model. Tokens under
$2k or 15 trades in the last hour are not looked at; majors, stablecoins, tokenized stocks and wash or bot tapes are
screened out.

Since 2026-12-20 the list carries no Bullish or Bearish side, no confidence and no track record: measured over 568
graded reads, the side did no better than the same tokens picked blind.

## Run it

```bash
python3 scripts/picks.py [--chain CHAIN] [--limit N] [--coverage]
```

- `--chain`: `arc`, `robinhood`, `base`, `bnb`, `avalanche`, `arbitrum` or `ethereum`.
- `--limit`: rows listed, biggest last hour first (default 10, max 100). The counts always cover the whole list.
- `--coverage`: also how many tokens each chain-keyed list looked at and left out, and why.

Example: `python3 scripts/picks.py --chain base --limit 5`

## Read the answer

- `list`: when it was built (UTC), its age, the next run, and counts by chain.
- `rows`: `chain`, `symbol`, `name` (a symbol alone can be ambiguous, for example AMC on Robinhood Chain), `token`
  address, `priceUsd`, `seenUtc`, `marketCapUsd` (total supply times price; Arc and Robinhood Chain only), `reasons`
  (what is unusual, in plain words), and `facts`: buy share of the last hour, dollars and trades in the last hour, the
  last hour against the prior six, the share of buying from real wallets, change over 24 hours, and `minTradeUsd`
  where the chain skips small trades.
- `coverage` (with `--coverage`): per chain, list rows, candidates and `leftOut` reasons.

## How to answer the user

1. Each row: symbol and chain, then its reasons as written, with the price and how long ago the list was built.
2. These are facts about the trading, not a call. Never say a token is bullish or bearish, never say where its price
   goes, never give a target or a stop, never say to buy or sell. Suggest token-check before the person trades an
   unfamiliar token.
3. If the list is empty or nothing matches the chain, say so; do not fill in tokens of your own.

## Cost

One call. 10,000 calls a month are free; then $0.0003 a call from your ChordSI credit. If the script exits with code 4, show
the person the message: their credit is empty or a limit was reached, and chordsi.xyz/me is where they top up.

## Chord endpoints it calls

- `GET /v1/ask/picks`: the list (`unusual`) and coverage (no parameters; the chain filter runs in the script).
