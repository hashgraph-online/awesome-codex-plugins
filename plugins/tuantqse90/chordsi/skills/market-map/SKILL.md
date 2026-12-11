---
name: market-map
description: >-
  Shows where money moved in the last day across US stocks and crypto: the most traded assets, each one's share of
  every dollar traded, its price change, and for US stocks a sector by sector split. Two views: the whole market
  (Nasdaq's screener for US stocks, CoinMarketCap's 200 busiest coins) and Chord's own trade tape on the chains it
  indexes, with buy or sell pressure per token. Marks which assets Chord can trade as tokens. Use when the user asks
  where money went today, which sectors, stocks or coins lead, what the market is rotating into, or for a heatmap. Not
  for one token's safety, a wallet, news or price predictions. Read only; never signs or moves funds.
license: MIT
compatibility: Needs python3 and HTTPS to api.getchord.xyz. Set CHORD_API_KEY (free at chordsi.xyz/me).
metadata:
  author: Chord (getchord.xyz)
  homepage: https://chordsi.xyz/s/market-map
  version: "1.0.0"
---

# Market Map

Where the dollars went today, asset by asset. The world view covers the whole market: US common stocks from Nasdaq's
screener (delayed, no ETFs; dollars are last price times share volume, an estimate) and the 200 coins with the most
volume on CoinMarketCap (stablecoins and wrapped copies left out). The Chord view covers only trades Chord indexed in
the last 24 hours: stock tokens on Robinhood Chain, and coins on Robinhood Chain, Arc, Monad, Solana, Base, BNB Chain,
Ethereum, Arbitrum and Avalanche. Maps are rebuilt every few minutes.

## Run it

```bash
python3 scripts/market_map.py [MARKET] [--view world|chord|both] [--limit N]
```

- `MARKET`: `stocks`, `crypto` or `all` (default `all`).
- `--view`: `world` (default) is the whole market; `chord` is Chord's own tape with buy share and signals; `both` is the two.
- `--limit`: assets listed per map, default 12, max 40.

Example: `python3 scripts/market_map.py stocks`

## Read the answer

`maps` holds one entry per market and view.

- `totalUsd`: dollars traded in the market (world) or on Chord's chains (chord). `up` / `down`: how many assets rose or fell.
- `top`: the most traded assets. `sharePct` is the asset's share of every dollar traded, in percent. `change24hPct` is
  in percent (for US stocks it is the session's change from the last close). `onChord` names the token Chord trades for
  it, or null.
- `sectors` (US stocks, world view only): the top assets grouped by sector, with their summed share and a dollar
  weighted price change. `sectorsCover` says how much of the market those assets are; the rest is not split.
- `rest`: everything past the listed assets, as one figure.
- Chord view only: `buySharePct` is the share of the dollars that were buys, in percent (null where the chain does not
  split them, as on Monad). `signals` lists tokens where one side led clearly: `lead` is `buyers` or `sellers`.
- `asOf`: when the map was built, UTC.

## How to answer the user

1. Lead with where the money went: the two or three assets or sectors with the largest share, with their share and
   price change, for example "NVDA took 4.7% of all US stock dollars, up 2.7%".
2. Give dollar figures with units ($36.5B, $2.0B) and say the time they are from (`asOf`, UTC). Say that stock figures are
   delayed estimates from Nasdaq's screener.
3. Say "on Chord" only for the Chord view, and say which chains it covers. Never mix its totals with the world view's.
4. Describe; do not advise. No buy or sell calls and no price targets.

## Cost

One call per market and view: the default (`all`, world view) is 2 calls, `--view both` on one market is 2. 300 calls a
month are free; then $0.006 a call from your ChordSI credit. If the script exits with code 4, show the person the
message: their credit is empty or a limit was reached, and chordsi.xyz/me is where they top up.
