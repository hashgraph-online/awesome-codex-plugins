---
name: market-map
description: >-
  Shows where money moved in the last day across stock tokens and crypto on the chains Chord indexes: the most traded
  tokens, each one's share of every dollar traded, its price change, and whether buyers or sellers led. Use when the user
  asks where money went today, which stock tokens or coins lead, what the market is rotating into, or for a heatmap. Not
  for the whole crypto market or the whole US stock market and its sectors, one token's safety, a wallet, news or price
  predictions. Read only; never signs or moves funds.
license: MIT
compatibility: Needs python3 and HTTPS to api.getchord.xyz. Set CHORD_API_KEY (free at chordsi.xyz/me).
metadata:
  author: Chord (getchord.xyz)
  homepage: https://chordsi.xyz/s/market-map
  version: "1.2.0"
---

# Market Map

Where the dollars went today, token by token, from the trades Chord indexed in the last 24 hours: stock tokens and
coins on Robinhood Chain, Arc, Monad, Solana, Base, BNB Chain, Ethereum, Arbitrum and Avalanche.
Maps are rebuilt every few minutes. They cover trades on these chains, not trades on centralized exchanges, and there is
no map of the whole US stock market.

## Run it

```bash
python3 scripts/market_map.py [MARKET] [--limit N]
```

- `MARKET`: `stocks`, `crypto` or `all` (default `all`).
- `--limit`: tokens listed per map, default 12, max 40.

Example: `python3 scripts/market_map.py stocks`

## Read the answer

`maps` holds one entry per market.

- `totalUsd`: dollars traded on the chains Chord indexes. `up` / `down`: how many tokens rose or fell.
- `top`: the most traded tokens. `sharePct` is the token's share of every dollar traded, in percent. `change24hPct` is
  in percent. A stock is one row, its tokens on every chain added up. A coin that trades on several chains has one row per
  chain (WETH on Base and WETH on Ethereum).
- `buySharePct`: the share of the dollars that were buys, in percent (null where the chain does not split them, as on
  Monad). `signals` lists tokens where one side led clearly: `lead` is `buyers` or `sellers`.
- `rest`: everything past the listed tokens, as one figure.
- `asOf`: when the map was built, UTC.

## How to answer the user

1. Lead with where the money went: the two or three tokens with the largest share, with their share and price change,
   for example "NVDA took 22% of the dollars in stock tokens, up 2.7%".
2. Give dollar figures with units ($36.5B, $44M) and say the time they are from (`asOf`, UTC).
3. Stock figures are trades of stock tokens on these chains, not of shares on an exchange: say so. Say "on the chains
   Chord indexes" for every total: it is not the whole crypto market.
4. Describe; do not advise. No buy or sell calls and no price targets.

## Cost

One call per map: `all` (the default) is 2 calls, `stocks` or `crypto` is 1. 10,000 calls a
month are free; then $0.0003 a call from your ChordSI credit. If the script exits with code 4, show the person the
message: their credit is empty or a limit was reached, and chordsi.xyz/me is where they top up.
