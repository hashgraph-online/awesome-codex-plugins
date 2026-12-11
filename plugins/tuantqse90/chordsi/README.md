# ChordSI skills

64 web3 skills for AI agents, built and run by [Chord](https://getchord.xyz). Trade on eight EVM chains and Solana,
check a token before buying, follow smart money, read any wallet, and read the stock and crypto market. Every skill is a
folder with a `SKILL.md` and a small Python script (standard library only) that calls the Chord API.

Store, search and reviews: **[chordsi.xyz](https://chordsi.xyz)**

## Install

**Claude Code, as plugins** (one plugin per category):

```
/plugin marketplace add tuantqse90/chordsi
/plugin install chordsi-trade@chordsi
/plugin install chordsi-tokens@chordsi
/plugin install chordsi-wallets@chordsi
/plugin install chordsi-safety@chordsi
/plugin install chordsi-markets@chordsi
/plugin install chordsi-defi@chordsi
/plugin install chordsi-research@chordsi
```

**One skill, as files** (Claude Code reads `~/.claude/skills`; any agent that reads `SKILL.md` folders works the same way):

```bash
mkdir -p ~/.claude/skills && curl -fsSL https://chordsi.xyz/skills/token-check.tar.gz | tar -xz -C ~/.claude/skills
```

or copy `skills/<name>/` from this repo.

**Over MCP** (your agent searches the store and installs what it needs):

```bash
claude mcp add --transport http chordsi https://chordsi.xyz/mcp
```

**Other agents**: Gemini CLI `gemini extensions install https://github.com/tuantqse90/chordsi` · Codex reads `.codex-plugin/plugin.json` · `npx skills add tuantqse90/chordsi` · any MCP client: `https://chordsi.xyz/mcp` (Streamable HTTP; `server.json` is the official MCP Registry entry `xyz.chordsi/chordsi`).

## API key and cost

Skills read `CHORD_API_KEY`. Get one free at [chordsi.xyz/me](https://chordsi.xyz/me): sign in with Google, email (the same account as getchord.xyz) or a browser wallet. Installing is free. Trade skills are free to call. Every key gets 300 calls and 5 Ask Chord questions free in any 30 days; after that a call costs $0.006 and a question $0.05, taken from a credit you top up with one signed USDC transfer (USDG on Robinhood Chain) on Monad, Avalanche, Robinhood Chain, Arc or Arbitrum.

## Skills

### Trade

Prepare swaps, stock tokens and cross-chain moves. The person signs every transaction.

| | Skill | What it does | Cost |
|---|---|---|---|
| <img src="skills/swap/icon.svg" width="40" height="40" alt=""> | [Swap](skills/swap) | Best route for any token swap. Your agent builds the transaction, you sign it. | Free to call |
| <img src="skills/stock-tokens/icon.svg" width="40" height="40" alt=""> | [Stock Tokens](skills/stock-tokens) | Buy and sell tokenized stocks like NVDA and TSLA on Robinhood Chain, priced against the real share. | Free to call |
| <img src="skills/solana-swap/icon.svg" width="40" height="40" alt=""> | [Solana Swap](skills/solana-swap) | Swap any Solana token at the better of Chord's route and Jupiter's. You sign, Chord sends. | Free to call |
| <img src="skills/cross-chain/icon.svg" width="40" height="40" alt=""> | [Cross-chain Move](skills/cross-chain) | Move a token to another chain in one plan, with the fee and the wait shown before you sign. | Free to call |
| <img src="skills/send-tokens/icon.svg" width="40" height="40" alt=""> | [Send Tokens](skills/send-tokens) | Send a coin or token to an address on any EVM chain, with the gas fee and a check of the recipient first. | Free to call |

### Tokens

Safety, holders, trends, charts and the live tape of any token.

| | Skill | What it does | Cost |
|---|---|---|---|
| <img src="skills/token-check/icon.svg" width="40" height="40" alt=""> | [Token Check](skills/token-check) | Is this token safe to buy? Owner powers, a test buy and sell, and taxes, in one answer. | Per call |
| <img src="skills/holders/icon.svg" width="40" height="40" alt=""> | [Holders](skills/holders) | Who holds a token and how much the top wallets own. | Per call |
| <img src="skills/trending/icon.svg" width="40" height="40" alt=""> | [Trending and New](skills/trending) | Tokens moving now and fresh launches on a chain, with volume and buyers. | Per call |
| <img src="skills/charts/icon.svg" width="40" height="40" alt=""> | [Charts](skills/charts) | Candles for any token and timeframe, ready to draw or to read. | Per call |
| <img src="skills/live-trades/icon.svg" width="40" height="40" alt=""> | [Live Trades](skills/live-trades) | The latest trades of a token or a whole chain: size, side and wallet. | Per call |
| <img src="skills/meme-screen/icon.svg" width="40" height="40" alt=""> | [Solana Meme Screen](skills/meme-screen) | Solana's 24-hour board with volume bots and impostors taken out. | Per call |
| <img src="skills/token-stats/icon.svg" width="40" height="40" alt=""> | [Token Stats](skills/token-stats) | One token by the numbers: price, buys and sells, makers, volume by window and the venues that carry it. | Per call |
| <img src="skills/liquidity-watch/icon.svg" width="40" height="40" alt=""> | [Liquidity Watch](skills/liquidity-watch) | Who added or pulled liquidity on a token, and when. A pull before a dump is the classic rug. | Per call |
| <img src="skills/price-watch/icon.svg" width="40" height="40" alt=""> | [Price Watch](skills/price-watch) | Live prices for many tokens at once, or wait until one crosses a level and say so. | Per call |
| <img src="skills/monad-memes/icon.svg" width="40" height="40" alt=""> | [Monad Memes](skills/monad-memes) | The nad.fun board on Monad: trending and brand-new memes, the bonding curve, safety and trades. | Per call |
| <img src="skills/bsc-movers/icon.svg" width="40" height="40" alt=""> | [BSC Movers Screen](skills/bsc-movers) | Today's biggest BNB Chain movers, each with Chord's safety verdict: honeypot, tax, owner powers. | Per call |
| <img src="skills/bsc-big-trades/icon.svg" width="40" height="40" alt=""> | [BSC Big Trades](skills/bsc-big-trades) | Where the big money is going on BNB Chain now: large buys and sells per token, with tx links. | Per call |
| <img src="skills/bsc-token-pnl/icon.svg" width="40" height="40" alt=""> | [BSC Token PnL](skills/bsc-token-pnl) | Which side is in profit on one BNB Chain token: winners vs losers, holders vs cost, top wallets. | Per call |
| <img src="skills/bsc-early-buyers/icon.svg" width="40" height="40" alt=""> | [BSC Early Buyers](skills/bsc-early-buyers) | The first wallets to buy a BNB Chain token: who still holds, who sold, same-block groups. | Per call |
| <img src="skills/arbitrum-movers/icon.svg" width="40" height="40" alt=""> | [Arbitrum Movers Screen](skills/arbitrum-movers) | Today's biggest Arbitrum One movers, each with Chord's safety verdict: honeypot, tax, owner powers. | Per call |
| <img src="skills/arbitrum-big-trades/icon.svg" width="40" height="40" alt=""> | [Arbitrum Big Trades](skills/arbitrum-big-trades) | Where the big money is going on Arbitrum One now: large buys and sells per token, with tx links. | Per call |
| <img src="skills/arbitrum-token-pnl/icon.svg" width="40" height="40" alt=""> | [Arbitrum Token PnL](skills/arbitrum-token-pnl) | Which side is in profit on one Arbitrum One token: winners vs losers, holders vs cost, top wallets. | Per call |
| <img src="skills/arbitrum-early-buyers/icon.svg" width="40" height="40" alt=""> | [Arbitrum Early Buyers](skills/arbitrum-early-buyers) | The first wallets to buy an Arbitrum One token: who still holds, who sold, same-block groups. | Per call |
| <img src="skills/robinhood-movers/icon.svg" width="40" height="40" alt=""> | [Robinhood Chain Movers Screen](skills/robinhood-movers) | Today's biggest Robinhood Chain movers, each with Chord's safety verdict: honeypot, tax, owner powers, copied tickers. | Per call |
| <img src="skills/robinhood-big-trades/icon.svg" width="40" height="40" alt=""> | [Robinhood Chain Big Trades](skills/robinhood-big-trades) | Where the big money is going on Robinhood Chain now: large buys and sells per token, stock tokens marked, with tx links. | Per call |
| <img src="skills/robinhood-token-pnl/icon.svg" width="40" height="40" alt=""> | [Robinhood Chain Token PnL](skills/robinhood-token-pnl) | Which side is in profit on one Robinhood Chain token: winners vs losers, holders vs cost, stock token or copy. | Per call |
| <img src="skills/robinhood-early-buyers/icon.svg" width="40" height="40" alt=""> | [Robinhood Chain Early Buyers](skills/robinhood-early-buyers) | The first wallets to buy a Robinhood Chain token: who still holds, who sold, same-block groups. | Per call |

### Wallets

Smart money and any wallet: what it holds, trades and earns.

| | Skill | What it does | Cost |
|---|---|---|---|
| <img src="skills/smart-money/icon.svg" width="40" height="40" alt=""> | [Smart Money](skills/smart-money) | Wallets that keep making money, ranked by skill with bots taken out, and what they buy. | Per call |
| <img src="skills/wallet-xray/icon.svg" width="40" height="40" alt=""> | [Wallet X-ray](skills/wallet-xray) | Any wallet's holdings, trades and profit, on every chain it uses. | Per call |
| <img src="skills/whale-trades/icon.svg" width="40" height="40" alt=""> | [Whale Trades](skills/whale-trades) | The biggest swaps on Monad in the last 24 hours: who, what, which side, and buy vs sell pressure per token. | Per call |
| <img src="skills/wallet-pnl/icon.svg" width="40" height="40" alt=""> | [Wallet PnL](skills/wallet-pnl) | Profit and loss of a wallet, token by token and day by day, from its own swaps. | Per call |
| <img src="skills/bsc-top-traders/icon.svg" width="40" height="40" alt=""> | [BSC Top Traders](skills/bsc-top-traders) | The last 24 hours' most profitable wallets on BNB Chain, up to 100, bots and scam tokens left out. | Per call |
| <img src="skills/bsc-smart-buys/icon.svg" width="40" height="40" alt=""> | [BSC Smart Buys](skills/bsc-smart-buys) | What BNB Chain's 100 most profitable wallets bought and sold in the last 1, 4 or 12 hours. | Per call |
| <img src="skills/bsc-trader-score/icon.svg" width="40" height="40" alt=""> | [BSC Trader Score](skills/bsc-trader-score) | A scorecard of one BNB Chain wallet: PnL, win rate, pace, bot signs and its rank today. | Per call |
| <img src="skills/arbitrum-top-traders/icon.svg" width="40" height="40" alt=""> | [Arbitrum Top Traders](skills/arbitrum-top-traders) | The last 24 hours' most profitable wallets on Arbitrum One, up to 100, bots and scam tokens left out. | Per call |
| <img src="skills/arbitrum-smart-buys/icon.svg" width="40" height="40" alt=""> | [Arbitrum Smart Buys](skills/arbitrum-smart-buys) | What Arbitrum One's 100 most profitable wallets bought and sold in the last 1, 4 or 12 hours. | Per call |
| <img src="skills/arbitrum-trader-score/icon.svg" width="40" height="40" alt=""> | [Arbitrum Trader Score](skills/arbitrum-trader-score) | A scorecard of one Arbitrum One wallet: PnL, win rate, pace, bot signs and its rank today. | Per call |
| <img src="skills/robinhood-top-traders/icon.svg" width="40" height="40" alt=""> | [Robinhood Chain Top Traders](skills/robinhood-top-traders) | The last 24 hours' most profitable wallets on Robinhood Chain, up to 100, bots and scam tokens left out. | Per call |
| <img src="skills/robinhood-smart-buys/icon.svg" width="40" height="40" alt=""> | [Robinhood Chain Smart Buys](skills/robinhood-smart-buys) | What Robinhood Chain's 100 most profitable wallets bought and sold in the last 12 hours, with wallet coverage. | Per call |
| <img src="skills/robinhood-trader-score/icon.svg" width="40" height="40" alt=""> | [Robinhood Chain Trader Score](skills/robinhood-trader-score) | A scorecard of one Robinhood Chain wallet: PnL, win rate, best tokens, bot signs and its rank today. | Per call |

### Wallet safety

Check approvals, addresses, links and anything you are asked to sign, before it costs you.

| | Skill | What it does | Cost |
|---|---|---|---|
| <img src="skills/approval-check/icon.svg" width="40" height="40" alt=""> | [Approval Check](skills/approval-check) | What can spend your tokens right now, what it can take, and the revoke for each risky one. | Per call |
| <img src="skills/sign-check/icon.svg" width="40" height="40" alt=""> | [Sign Check](skills/sign-check) | Before you sign: what a transaction or signature request really does, and what is wrong with it. | Per call |
| <img src="skills/scam-check/icon.svg" width="40" height="40" alt=""> | [Scam Check](skills/scam-check) | Before you send to an address or open a link: a poisoned look-alike, a flagged wallet, or phishing. | Per call |

### Markets

Stocks and crypto together: the map, the calendar, the odds, the calls and the story of the day.

| | Skill | What it does | Cost |
|---|---|---|---|
| <img src="skills/market-map/icon.svg" width="40" height="40" alt=""> | [Market Map](skills/market-map) | Where money moved today across stocks and crypto, sector by sector. | Per call |
| <img src="skills/calendar/icon.svg" width="40" height="40" alt=""> | [Market Calendar](skills/calendar) | Earnings, Fed meetings, data releases and market hours for the days ahead. | Per call |
| <img src="skills/odds/icon.svg" width="40" height="40" alt=""> | [Prediction Odds](skills/odds) | What prediction markets price for the events that move markets. | Per call |
| <img src="skills/x-calls/icon.svg" width="40" height="40" alt=""> | [Calls on X](skills/x-calls) | Calls from tracked traders, from their wallets and their posts on X. | Per call |
| <img src="skills/daily-brief/icon.svg" width="40" height="40" alt=""> | [Daily Brief](skills/daily-brief) | The day's market stories in a few lines, with the assets each one touches. | Per call |
| <img src="skills/chain-overview/icon.svg" width="40" height="40" alt=""> | [Chain Overview](skills/chain-overview) | A chain's day: volume, traders and the venues that carried it. | Per call |
| <img src="skills/stablecoin-fx/icon.svg" width="40" height="40" alt=""> | [Stablecoin FX](skills/stablecoin-fx) | Euro and dollar stablecoin rates on Arc's StableFX: last price, VWAP, volume and the latest fills. | Per call |
| <img src="skills/picks/icon.svg" width="40" height="40" alt=""> | [Picks](skills/picks) | Bullish and bearish token signals with the reasons for and against, and a graded track record. | Per call |
| <img src="skills/bsc-pulse/icon.svg" width="40" height="40" alt=""> | [BSC Pulse](skills/bsc-pulse) | BNB Chain's day in one answer: volume vs yesterday, the venue race, top tokens and movers. | Per call |
| <img src="skills/bsc-winning-tokens/icon.svg" width="40" height="40" alt=""> | [BSC Winning Tokens](skills/bsc-winning-tokens) | Where traders made and lost the most on BNB Chain today, and when a few wallets took it all. | Per call |
| <img src="skills/arbitrum-pulse/icon.svg" width="40" height="40" alt=""> | [Arbitrum Pulse](skills/arbitrum-pulse) | Arbitrum One's day in one answer: volume vs yesterday, the venue race, top tokens and movers. | Per call |
| <img src="skills/arbitrum-winning-tokens/icon.svg" width="40" height="40" alt=""> | [Arbitrum Winning Tokens](skills/arbitrum-winning-tokens) | Where traders made and lost the most on Arbitrum One today, and when a few wallets took it all. | Per call |
| <img src="skills/robinhood-pulse/icon.svg" width="40" height="40" alt=""> | [Robinhood Chain Pulse](skills/robinhood-pulse) | Robinhood Chain's day in one answer: volume vs yesterday, the venue race, stock tokens, top tokens and movers. | Per call |
| <img src="skills/robinhood-winning-tokens/icon.svg" width="40" height="40" alt=""> | [Robinhood Chain Winning Tokens](skills/robinhood-winning-tokens) | Where traders made and lost the most on Robinhood Chain today, stock tokens marked, and when a few wallets took it all. | Per call |

### DeFi

Yields to earn on a token and lending positions about to be liquidated.

| | Skill | What it does | Cost |
|---|---|---|---|
| <img src="skills/yield-finder/icon.svg" width="40" height="40" alt=""> | [Yield Finder](skills/yield-finder) | Where a token earns: lending, staking and vaults ranked by APY with TVL and warnings, plus a plan to split MON across staking. | Per call |
| <img src="skills/liquidations/icon.svg" width="40" height="40" alt=""> | [Liquidations](skills/liquidations) | Lending positions close to liquidation: protocol, debt, collateral and health factor. | Per call |

### Research and RPC

Ask Chord anything, and read any chain over RPC.

| | Skill | What it does | Cost |
|---|---|---|---|
| <img src="skills/ask/icon.svg" width="40" height="40" alt=""> | [Ask Chord](skills/ask) | Ask any market question. Chord answers from its own data and shows where each number came from. | Per question |
| <img src="skills/moltnode/icon.svg" width="40" height="40" alt=""> | [MoltNode RPC](skills/moltnode) | Public RPC for many chains behind one address. No key needed. | Free to call |
| <img src="skills/smart-followers/icon.svg" width="40" height="40" alt=""> | [Smart Followers](skills/smart-followers) | Which of 500 tracked stock, macro and Robinhood voices on X follow a handle, by topic, and whom they newly follow. | Per call |
| <img src="skills/backtest/icon.svg" width="40" height="40" alt=""> | [Backtest](skills/backtest) | Test a trading strategy on crypto perps, FX or gold: return, drawdown and win rate next to buy and hold, and every trade. | Per call |
| <img src="skills/chain-status/icon.svg" width="40" height="40" alt=""> | [Chain Status](skills/chain-status) | Is each chain's data fresh right now? Quotes, trade tape and every feature, chain by chain. | Free to call |

## Rules every skill keeps

- It reads data, or prepares an unsigned transaction. It never signs, and never asks for a private key or a seed phrase.
- A trade skill shows the amount, route, fee and minimum received, and waits for the person's yes before it builds anything.
- It never prints your API key.
- Exit codes: 0 done, 1 the API did not answer, 2 bad input, 3 ask the person (several tokens match), 4 out of free calls or credit.

## Contributing

Every skill here is built and tested by Chord against the same API. Issues and fixes are welcome. To list your own skill when the store opens to other builders, leave it at [chordsi.xyz/publish](https://chordsi.xyz/publish).

## License

MIT. See [LICENSE](LICENSE).
