---
name: reverse-engineer-trader
description: Reverse-engineer a Solana trader's memecoin playbook from their real on-chain fills, for any wallet address or FOMO trader handle. Use when the user asks to reverse-engineer a trader or wallet, decode their strategy, find the rules they trade by, say whether they are skilled or lucky, or what setup, entry, exit and risk habits their wins share. Also answers to "reverse engineer wallet". Research only; never places or copies trades.
argument-hint: <Solana wallet address or trader handle>
---

# Reverse-engineer this trader

Rebuild how a Solana trader actually makes (or loses) money, from their fills on chain: **the setups they take, how they enter and exit, how they size and cut, and whether the edge is skill or luck.** Use the StalkChain connector. This is research only: it never copies, places or schedules a trade.

For a quick "should I copy them" check use **trader-check**; for habits from a tracked trader's closed positions use **trader-playbook**. This skill goes further: it works on any wallet, writes the rules out from the fills, and, if the user agrees to the decode, tests the edge against chance.

## 1. Pin down the wallet

- **A Solana address:** use it as is. A `0x` address is not supported here; say so and offer **trader-playbook** for a tracked handle.
- **A handle or name:** `stalkchain_fomo_search` with `q` and `type: "traders"` (250 credits) returns the trader's wallets and PnL. Confirm the account if several match. Use the Solana wallet with the most activity; mention the others.

## 2. Price the plan, then gather the record

Prices from StalkChain's catalog: trader search 250, `stalkchain_wallet_pnl` 500 (250 is charged with `includeHoldings: false`, but the quote reserves 500), `stalkchain_wallet_trades` 250 per page (one page by default, up to 5), one token's history 250, `stalkchain_token_early_buyers` 500, `stalkchain_wallet_decode` 2,500. Prices can change, so the free `stalkchain_quote` is the source of truth.

**Budget.** The ceiling is 1,500 credits unless the user names another. Keep a running total of what has been charged and what is still planned.

- **Before every call that can charge**, call `stalkchain_quote` (free) with that tool and the exact arguments you will send. Add its estimate to the running total. If the total would pass the ceiling, stop and ask first: name the call, its price and the new total. Make the call only after a clear yes.
- **The decode is opt-in.** At 2,500 credits it is over the default ceiling on its own, so it never runs inside the default plan. Offer it once the cheap pass is done: "The skill-versus-luck test, its written rule and linked wallets cost 2,500 more (about N in total). Run it?" If the user says no, or doesn't answer, don't call it and don't retry it; give the playbook without a verdict.
- **Decode retries.** A wallet never decoded answers "call again in 30–60 seconds" the first time and is not charged. Wait and call again, at most twice, and quote each call again first. Don't switch tools.
- **Each extra page and each per-token history** is quoted and added to the total before the call.

**The default pass (750–1,000 credits by the quotes; usually 500–750 charged).** Tell the user the plan and its total before starting:

1. A handle needs `stalkchain_fomo_search` first (250).
2. `stalkchain_wallet_pnl` with `wallet`, `includeHoldings: false` and a fixed window in UTC, for example `start` 30 days ago and `end` today, both `YYYY-MM-DD` (quoted 500, charged 250): realised and unrealised profit, win rate and total invested for that window.
3. `stalkchain_wallet_trades` with `wallet` and `limit: 500` (250, one page): the newest buys and sells in USD with price and time, grouped by token.
4. Only if it fits the budget: `stalkchain_wallet_trades` with `wallet` and `token` (250 each) for at most two trades that explain the playbook, showing the holding before and after each fill.
5. Only if the rule hinges on launch timing and it fits the budget: `stalkchain_token_early_buyers` with one example mint (500).

**Evidence window.** Name it every time: the PnL window's dates in UTC, and the first and last fill actually read ("fills from 14 Nov 09:12 to 14 Dec 22:40 UTC"). One page holds the newest fills only, so say when older history was not read. Tokens that arrived by transfer are not buys: list them apart, with no entry price, and keep them out of sizing and win rate.

## 3. Work it out

From the fills, compute and keep the sample in view ("312 fills on 74 tokens, 3 Oct to 22 Nov"):

- **Sizing:** median buy in USD, the range, and whether size grows after wins or losses.
- **Entry timing:** how soon after a token's first trades they buy, and the market cap at entry *only where the data gives it*.
- **Adding:** how often a position is added to, and whether adds come on the way up or down.
- **Exits:** hold time (median, and the share closed within an hour, a day, a week), selling in parts versus all at once, and how fast losers are cut.
- **Results:** win rate, average win against average loss, expectancy per trade, and how much of the profit the best three trades carry.
- **Consistency:** does it hold across the period, or did one stretch make it all?
- **Archetype:** sniper, momentum, scalper, swing, copy-trader, or a mix, as a *hypothesis* from the pattern. Never call anyone an insider: say what the timing shows ("bought in the first minute on 9 of 12 winners") and stop there.

Use the decode's skill-versus-luck verdict and its confidence as given; don't upgrade it. Without a decode there is no verdict: say it was not tested, never guess one from win rate.

## 4. Answer in this shape

**Playbook in one line:** e.g. "Buys Solana launches in the first five minutes at under $100K market cap, sells half on a double, cuts at −40%."

**Verdict:** skilled, lucky or unclear, with the decode's confidence and the sample size. Without a decode: "Not tested (the 2,500-credit decode was not run)."

**The rules:** a short table, rule then evidence, for setup, entry, size, adding, take profit, stop and hold time. Every row cites numbers from the fills.

**Three trades that show it:** token, entry and exit in USD, hold time, result, and which rule it illustrates.

**Linked wallets:** any the decode found, with what links them, as observations. Leave this section out when the decode was not run.

**Evidence window:** the PnL dates and the first and last fill read, in UTC.

**What the data can't show:** gaps such as fills older than the page read, missing market cap at entry, transfers rather than buys, or too few trades.

Then one line: *"Past behaviour doesn't predict future results. This is data, not financial advice."*

## Rules

- Never set up, suggest or place copy trades or alerts to mirror a wallet. If asked, say this plugin is read-only.
- A missing value is `null`, never zero, and a guess is never presented as data. Tokens received rather than bought have no entry price: leave them out of sizing and win rate.
- Archetypes and linked wallets are hypotheses from public data, not accusations.
- Keep raw JSON out of the answer and report credits used at the end, against the ceiling.
