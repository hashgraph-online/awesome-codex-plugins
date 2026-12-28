---
name: meme-screen
description: >-
  Screens Solana's 24-hour token board: volume bots (wallets trading with themselves), impostor tickers, rugs, buyer
  clusters, no-exit tokens and one-wallet tapes are taken out by Chord, and the answer says how many were removed for
  each reason and how much of the board's volume they made. Can keep launchpad tokens only (pump.fun, PumpSwap, Meteora
  DBC, Raydium LaunchLab). For one mint it reads the wallets that traded it: how much of the volume went one way, how
  concentrated it is, net buyers and sellers. Use when the user asks "which Solana memecoins are real", "is this volume
  fake", "what memes have real buyers today", "new Solana launches worth a look". Solana only; for other chains use
  trending. Read only; never signs or moves funds.
license: MIT
compatibility: Needs python3 and HTTPS to api.getchord.xyz. Set CHORD_API_KEY (free at chordsi.xyz/me).
metadata:
  author: Chord (getchord.xyz)
  homepage: https://chordsi.xyz/s/meme-screen
  version: "1.0.0"
---

# Solana Meme Screen

Most of Solana's busiest tokens are wallets trading with themselves. Chord's Solana tape screens its 24-hour board before
ranking: a token whose volume comes almost all from wallets that buy and sell back and forth is a volume bot and is removed,
and so are impostor tickers, rugs, buyer clusters, no-exit tokens and tokens traded by a handful of wallets. Solana only.
The screen gives counts per reason, not the names of the tokens it removed.

## Run it

```bash
python3 scripts/meme_screen.py [--sort volume|change|new|trades] [--limit N] [--min-liquidity USD] [--launchpad]
python3 scripts/meme_screen.py MINT [--hours N] [--limit N]
```

- No argument: the screened board. `--sort` (default volume; `new` = first seen in the last 24 hours), `--limit` 1 to 100
  (default 15), `--min-liquidity` in dollars, `--launchpad` = only tokens whose main pool is a launchpad.
- `MINT`: one token, exactly as written (case matters). `--hours` 1 to 48 (default 24), `--limit` wallets to list (default 10).

Example: `python3 scripts/meme_screen.py --launchpad --limit 10`

## Read the answer

- Board `tokens`: symbol, mint, price, `change24hPct`, `volume24hUsd`, `oneWayPct` (share of the volume from wallets that went
  one way: real buying or selling), `buyVolumePct`, trades, liquidity, market cap, `ageHours`, `mainVenue`, `launchpad`.
  `keptBecause` = a low `oneWayPct` token kept because its SOL or stablecoin liquidity is deep.
- `filteredOut`: tokens removed, their volume, `byReason` (each with its rule) and, on the volume sort, `shareOfBoardVolumePct`
  (how much of the board's volume the removed tokens made). `measured: false` = the screen did not run: bots may be on the board.
- One mint: `boardScreen` (`passes`, a reason, or `not seen`), then `wallets` over the top 100 wallets by volume:
  `oneWayVolumePct`, `top1VolumePct`, `top5VolumePct`, `roundTripWallets`, `netBuyers`, `netSellers`,
  `walletsOver300Trades`, and `topWallets` with each wallet's bought, sold, trades and realized PnL.

## How to answer the user

1. Say it is Solana, the last 24 hours, and how many tokens Chord removed and why, with the share of volume they made.
2. For each token you name, give volume in dollars, `oneWayPct`, liquidity and age, and the mint address: tickers are copied
   all the time on Solana.
3. For one mint: under 10 % one-way volume means most of the volume is wallets trading back and forth. Say it plainly.
4. Passing the screen is not a safety check (use token-check for that) and never a reason to buy. No investment advice.

## Cost

The board is one call. One mint is two calls (its screen verdict and its wallets), one when the tape has not seen it.
10,000 calls a month are free; then $0.0003 a call from your ChordSI credit. If the script exits with code 4, show the person
the message: their credit is empty or a limit was reached, and chordsi.xyz/me is where they top up.
