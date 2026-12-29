---
name: smart-money
description: >-
  Ranks the wallets that keep making money on a chain, from Chord's own trade tape, by a score that adjusts profit for
  skill and luck: routers, bots, snipers, scalpers and the extra wallets of a group that moves as one are removed first, and the answer
  says how many. Each wallet comes with profit, realized and open, volume, win rate, style and its best token. Optional:
  read the newest swaps of the top wallets and sum what they are buying. Covers Monad, Robinhood Chain, Arc and Solana.
  Use when the user asks "who are the best traders on X", "what is smart money buying", "wallets to follow", "top
  traders this week". Not for one wallet's full record (use wallet-xray) or a token's holders (use holders). Read only;
  never signs or moves funds.
license: MIT
compatibility: Needs python3 and HTTPS to api.getchord.xyz. Set CHORD_API_KEY (free at chordsi.xyz/me).
metadata:
  author: Chord (getchord.xyz)
  homepage: https://chordsi.xyz/s/smart-money
  version: "1.0.0"
---

# Smart Money

Wallets ranked by repeated, verifiable profit on Chord's tape, not by one lucky trade. Boards exist for Monad, Robinhood
Chain and Arc (every venue, rebuilt every 15 minutes for 24h and hourly for longer windows) and for Solana (rebuilt every 10
minutes, 1, 3 or 7 days). Avalanche, Base, BNB Chain, Arbitrum and Ethereum have no board yet.

## Run it

```bash
python3 scripts/smart_money.py CHAIN [--window W] [--category C] [--sort S] [--limit N] [--buys K]
```

- `CHAIN`: monad, robinhood, arc or solana.
- `--window`: 24h, 7d, 30d or all on Monad, Robinhood Chain and Arc; 24h, 3d or 7d on Solana (default 7d).
- `--category`: all, memes or majors (Monad, Robinhood Chain, Arc). `--sort`: score, pnl, roi or winrate (Solana).
- `--limit`: wallets, 1 to 100 (default 10).
- `--buys K`: also read the newest 50 swaps of the top K wallets (1 to 10) and sum the tokens they bought.

Example: `python3 scripts/smart_money.py monad --window 7d --buys 5`

## Read the answer

- `wallets`: rank, wallet, score, `pnlUsd` (or `realizedPnlUsd` on Solana), realized and unrealized profit, volume, trades,
  `winRatePct`, style (`degen`, `bluechip`), `bestToken` and its profit, last activity in UTC. Solana adds `roiPct`,
  `profitableDays`, `medianHoldMinutes` and `heldValueUsd`.
- `botsRemoved` / `checked.removedBy`: how many wallets each rule took out before ranking.
- `whatTheyBuy`: per token, how many of the read wallets bought it, how many buys, dollars bought and the last buy. Stablecoin
  buys are left out (they are the cash side of a sale). These are each wallet's newest swaps, whenever they were.

## How to answer the user

1. Name the chain and the window, then the top wallets with profit in dollars, win rate and their best token.
2. Say how many wallets were removed as bots, and that profit includes open positions at current prices where it does.
3. For "what are they buying", name the tokens several wallets bought, with dollars and the time of the last buy in UTC.
4. Past profit does not repeat on its own. Never tell the person to copy a wallet or buy a token.

## Cost

One run is one call, plus one per wallet read with `--buys` (so `--buys 5` is six calls). 10,000 calls a month are free; then
$0.0003 a call from your ChordSI credit. If the script exits with code 4, show the person the message: their credit is empty
or a limit was reached, and chordsi.xyz/me is where they top up.
