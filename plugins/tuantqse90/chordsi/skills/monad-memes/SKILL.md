---
name: monad-memes
description: >-
  Reads the nad.fun meme board on Monad. Board mode lists the biggest memes, the ones trading right now, brand-new
  launches on the bonding curve, or the Monad tokens moving most on Chord's own tape in the last hour, with price,
  market cap, holders, curve progress and a quick safety glance. Token mode gives one meme in full: bonding curve
  progress or graduated, holders, market cap against its high, a data-driven safety score (have real wallets sold, holder
  count, depth, two-sided flow) and its recent trades. Monad only. Use when the user asks about nad.fun, Monad memes,
  new launches, what is pumping on Monad, or one meme's curve, holders or trades. Not for buying or selling (swap),
  memes on other chains (meme-screen, trending), or a full contract audit (token-check). Read only.
license: MIT
compatibility: Needs python3 and HTTPS to api.getchord.xyz. Set CHORD_API_KEY (free at chordsi.xyz/me).
metadata:
  author: Chord (getchord.xyz)
  homepage: https://chordsi.xyz/s/monad-memes
  version: "1.0.0"
---

# Monad Memes

nad.fun is Monad's meme launchpad: a token starts on a bonding curve (buys and sells go through the curve) and
graduates to a DEX pool once the curve sells out. Chord reads nad.fun's board, the curve and DEX trades, and its own
trade tape, and puts a data-driven safety score on top: the strongest signal is whether real wallets have managed to sell.

## Run it

```bash
python3 scripts/monad_memes.py board [--view trending|top|active|new|movers] [--curve | --graduated] [--limit 15]
python3 scripts/monad_memes.py token ADDRESS [--trades 10]
```

- `--view`: `trending` (default: the biggest memes by market cap, ordered by lifetime volume), `top` (market cap),
  `active` (by latest trade: trading right now), `new` (brand-new launches), `movers` (Monad tokens moving on Chord's
  own tape in the last hour, with real 1h and 24h volume).
- `--curve`: only tokens still on the bonding curve. `--graduated`: only graduated ones. `--limit`: 1 to 48.
- `token ADDRESS`: the meme's full 0x address on Monad (a ticker is not enough: they are copied all the time).
  `--trades`: how many recent trades to list (0 to 40).

Example: `python3 scripts/monad_memes.py board --view active --limit 10`

## Read the answer

- Board `tokens`: `symbol`, `address`, `priceUsd`, `marketCapUsd`, `change24hPct`, `holders`, `lifetimeVolumeUsd`
  (nad.fun's cumulative volume, NOT 24h), `curve` (`graduated` or the share of the curve sold), `age`, `quickSafety`
  (a glance from feed figures). `movers` rows carry `change1hPct`, `volume1hUsd`, `makers1h`, `buyShare`, `liquidityUsd`.
- Token `market`: price, market cap, `athMarketCapUsd`, `fromAthPct`, holders. `curve`: `graduated`, `progressPct`.
- Token `safety`: `score` 0 to 100, `level` (`safe`, `caution`, `danger`), and each check with its detail.
  `walletsThatSold` = how many different wallets sold recently: zero sellers on an active token is the honeypot sign.
- Token `trades`: buys against sells in count and dollars, distinct wallets, `largest` and `recent` trades.
- `notes`: what to say about the data (unknown figures, one wallet making most of the volume).
- Exit 1 with "nad.fun did not answer": try again in a minute. Exit 2: not a nad.fun token.

## How to answer the user

1. Board: list the tokens with symbol, full address, market cap, 24h change, holders and curve state. Say which view it
   is and that lifetime volume is not daily volume.
2. Token: lead with the stage (on the curve and how far, or graduated), then market cap against its high, holders,
   the safety level with the checks that did not pass, then who has been buying and selling.
3. Most nad.fun launches go to zero. Say so when a token is new, thin or held by few wallets. Never call a meme safe
   to buy or predict its price; the safety score reads trading data, not the contract.
4. To buy or sell, hand over to the swap skill (chain monad, the token's address). For owner powers and taxes, token-check.

## Cost

One call per board, three per token (detail, safety, trades). `billableCalls` says how many it used. 10,000 calls a month
are free; then $0.0003 a call from your ChordSI credit. If the script exits with code 4, show the person the message:
their credit is empty or a limit was reached, and chordsi.xyz/me is where they top up.

## Chord endpoints it calls

- Board: `GET /v1/meme/trending`, `GET /v1/meme/tokens?sort=&filter=`, `GET /v1/snipe/new?source=nadfun_bc`,
  `GET /v1/markets/trending` (movers, filtered to Monad).
- Token: `GET /v1/meme/token/{address}`, `GET /v1/meme/token/{address}/safety`, `GET /v1/meme/token/{address}/trades`.
