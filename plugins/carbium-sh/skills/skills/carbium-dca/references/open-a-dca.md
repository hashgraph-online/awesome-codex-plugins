## Open a DCA

Contents, with the line each part starts on in this file:

  - Open: fields: line 27
  - What a build answers: line 44
  - Open: the check: line 58
  - Run many DCAs: line 70
  - Max price steps: line 86
  - Tokens: line 96
  - Fees and deposits: line 104
  - A signer for each DCA: line 125

Links from this file to other files: #schedule-limits and #addresses are in SKILL.md; #check-sign-and-send is in references/check-sign-and-send.md; #close-the-check is in references/change-or-close-a-dca.md.

An unsigned transaction that opens a schedule, here 2 buys of 10 USDC, one a day.

```bash
curl -s -X POST "$DCA_API/open" -H 'content-type: application/json' \
  -d '{"owner":"'$OWNER'","inputMint":"'$IN_MINT'","outputMint":"'$OUT_MINT'","cycles":2,"amountPerCycle":"10000000","intervalSecs":86400,"certified":true}'
```

An opening is not safe to repeat: a build after the first one landed opens a second DCA and pays a second opening fee. With your own `index` that build answers `position_exists`.

Check: the wallet holds `cost.requiredLamports`, and the amounts in `summary` are the ones you sent.

#### Open: fields

Other bodies: `"totalAmount":"20000000","frequency":"daily"` in place of `amountPerCycle` and `intervalSecs`, `"maxPrice":"0.0014"` for a max price, the wrapped SOL mint for SOL.

| Field | Required | Description |
|---|---|---|
| `owner` | yes | The wallet that owns and signs |
| `inputMint`, `outputMint` | yes | The token you spend and the token you buy ([Tokens](#tokens)) |
| `cycles` | yes | Number of buys, 1 to 1,000,000 |
| `amountPerCycle` | yes, or `totalAmount` | One buy in input base units. `totalAmount` is split evenly in its place, rounded down: the remainder is not scheduled |
| `intervalSecs` | yes, or `frequency` | Seconds between buys, up to one year. `frequency` is one of `hourly`, `daily`, `weekly`, `biweekly`, `monthly` |
| `maxPrice` | no, or `minOutE6` | Your max price, in input tokens per whole output token: no buy runs above it ([Max price steps](#max-price-steps)) |
| `maxSlippageBps` | no | Default 50, at most 300 |
| `startAt` | no | Unix seconds of the first buy, up to 30 days ahead. 0 or absent: now |
| `certified` | no | `true` or `false`, accepted and changes nothing: every new DCA gets [a signer of its own](#a-signer-for-each-dca) |
| `index` | no | Which of the owner's DCAs for this output token, 0 to 255. Absent: the first of 0 to 15 that is free when the build runs |

#### What a build answers

| Field | Meaning |
|---|---|
| `txn_base64` | The unsigned transaction, to check, sign and send |
| `blockhash`, `last_valid_block_height` | Its blockhash and the last block height at which it can land |
| `position` | The DCA's address |
| `index`, `escrowAccount`, `authority` | `/open`: the index used, the escrow's address and the DCA's own authority |
| `signer` | `/open`, and an `/update` that leaves a DCA with a signer of its own running: `address`, the DCA's own signer, and `certificate`, the keeper's signature for it in base64 |
| `cost` | Lamports. `feeLamports` on every build. `/open` adds `signerDeposit`, `lamportsLocked`, `feeAccountRent`, `middleAccountsRent`, `wrapLamports` and `requiredLamports`, the least SOL the wallet must hold for this opening. `/close` adds `middleShortfall` ([Fees and deposits](#fees-and-deposits)) |
| `cost.wrapLamports` | Paying with SOL: the schedule plus the fee, plus the rent of a wrapped SOL account when the wallet has none. Else `"0"` |
| `summary` | Its addresses, mints, token programs and amounts are facts to compare with your request. `instructions` is a list of labels whose wording can change. A close adds `middleDebt` |
| `plan` | `/open`: what the transaction does, in fields |

#### Open: the check

- `refusals('open', fromB64(built.txn_base64), want, ctx)` returns no reason, with `want` and `ctx` as in [Check, sign and send](#check-sign-and-send).
- It is a v0 transaction with no lookup table, so every account is visible. The owner is the only signer and pays the network fee.
- It calls only the DCA program, the creation of the owner's own token accounts for the two tokens and of at most two for classic tokens the route passes through, each owned by the DCA's own authority, and an optional compute budget under a cap.
- Paid with SOL, it also wraps it: one transfer of exactly the schedule plus the fee from the wallet into its own wrapped SOL account, placed before the open, and a sync of that account.
- It may close that account back to the wallet after the DCA's instructions. The service leaves it open when the wallet already had one.
- It has exactly one `open` and one keeper setting, for your owner, tokens, amount, number of buys, interval, start and max price. With `want.minOutE6` at `0n`, only an open with no max price passes.
- The key it hands the DCA to is the signer Carbium's keeper vouches for, for this owner and this DCA, or the keeper itself when the answer has no `signer`. Any other key is refused.
- It has exactly one more SOL transfer, the deposit: from the wallet to that signer, at most 6,000,000 lamports and 5,000 for each buy.
- The fee rate it names is the `feeBps` you were quoted, at most 50 bps. The program itself takes no opening under 5, or under 0 between two of USDC, USDT, PYUSD, USDG, USD1 and USDS. The fee account is the one `ataOf` derives for Carbium's fee wallet and the input mint, and no token transfer rides beside the open.

#### Run many DCAs

Many schedules from one wallet, each opening safe to retry because you choose its `index`.

```bash
curl -s -X POST "$DCA_API/open" -H 'content-type: application/json' \
  -d '{"owner":"'$OWNER'","inputMint":"'$IN_MINT'","outputMint":"'$OUT_MINT'","cycles":2,"amountPerCycle":"10000000","intervalSecs":86400,"index":7,"certified":true}'
```

The answer: the `index` you passed and `position`, the address that comes from the owner, the token bought and `index`. The token paid with is not part of it.

- Sending the same signed transaction again is safe: it cannot land twice.
- One wallet can hold up to 256 DCAs for one token bought, and Carbium runs at most the wallet's cap of them ([Schedule limits](#schedule-limits)).
- Closing frees the index. A new DCA at that index has the same address, a new `openedSlot`, and buys that start again at cycle 1. Keep `openedSlot` with each DCA you follow.
- `GET /positions?owner=` answers up to 100 open DCAs in one call. Read `GET /position/{address}` for a DCA whose `cyclesDone` moved.

#### Max price steps

- `maxPrice` and `minOutE6` are one limit. `minOutE6` is the way the program stores it: the least output base units per 1,000,000 input base units.
- For no max price leave both out at `/open`, or send `maxPrice: null`. Each buy then runs at the price of its moment, inside your slippage limit.
- A `minOutE6` of 0, or a `maxPrice` so high that it is held as 0, is refused `min_out_zero`. `maxPrice: null` beside a `minOutE6` is `bad_request`.
- Where `rateE6` in the quote is small, the max price moves in steps of 1/`rateE6` (at `rateE6` 100 a step is 1%), and a `maxPrice` you send is held at the next step above it.
- `/open` and `/update` answer the price held as `summary.maxPriceHeld` (null for no max price), beside `summary.minOutE6`.
- A cheap token with many decimals paid into USDC or SOL is such a pair. Send `minOutE6` yourself to choose the step.
- Where `rateE6` is under 1 no max price sits over the price now: open such a pair with no max price.

#### Tokens

- A DCA takes any two different tokens that Carbium's router can route at your amount: classic SPL tokens, Token-2022 tokens, and SOL at either end. A pair it cannot route answers `no_route`.
- For SOL at either end pass the wrapped SOL mint ([Addresses](#addresses)): the wallet pays plain SOL and receives plain SOL.
- When the route at your amount passes through a Token-2022 token, the DCA asks again for a route straight from one token to the other and uses that. With none, the quote and the opening answer `middle_token_2022`.
- A Token-2022 token is refused, by name, when it charges a transfer fee, runs a transfer hook, cannot be transferred, starts its accounts frozen, is paused, or carries an extension the DCA does not know (the `token_*` codes).
- So is the owner's own Token-2022 account when it requires a memo or takes only confidential transfers, and the account the owner pays from when its CPI guard blocks program transfers (the `owner_*` codes).

#### Fees and deposits

The owner pays each of these except the router fee, which comes out of the buy.

| What | How much | Comes back |
|---|---|---|
| Opening fee | 5 bps (0.05%) of the whole schedule, in the input token, on top of the schedule. 0 between two dollar stablecoins: USDC, USDT, PYUSD, USDG, USD1, USDS | No, even when you close early |
| Router fee | By the pair, of each buy: 0 between USDC and USDT, and when USDC or SOL buys SPDR. 2 bps between SOL and USDC, and between any other two of the six stablecoins above. 5 bps on every other pair | No |
| Network fee | 5,000 lamports for each transaction the owner signs | No |
| Signer deposit | `cost.signerDeposit`: about 0.003 SOL, 0.008 SOL for 1,000 buys, 0.33 SOL for 65,535, 5.01 SOL for 1,000,000. It pays the network fee of each buy, 0.000005 SOL | What is left, when the DCA ends |
| Deposits | About 0.008 SOL of rent for the DCA's accounts, a little more for a Token-2022 token's. `cost.lamportsLocked` is the exact amount | At close, except the rent of your own account for the bought token if the opening created it: that account stays yours |
| Carbium's fee account | `cost.feeAccountRent`: about 0.0008 SOL for a classic token, more for a Token-2022 token with extensions, 0 when the account exists | No |
| Route accounts | `cost.middleAccountsRent`: about 0.0008 SOL each for up to two at opening, 0 for a direct route | At close, for the empty ones |
| Wrapped SOL account | About 0.0008 SOL, when you pay with SOL and the wallet has none | In the same transaction |

- `feeBps` in the quote is the opening fee rate. The program takes the fee itself, inside the open: `amountPerCycle` x `cycles` x `feeBps` / 10,000, rounded down, from the owner's input account to Carbium's fee account for the input token.
- Paying with SOL, the wallet needs the schedule plus the fee in SOL on top of the deposits. The opening wraps exactly the schedule plus the fee and nothing else.
- A route that passes through tokens other than SOL needs a token account for each of them, owned by the DCA's authority. If a later buy's route needs another one, the DCA's signer pays for it from the deposit and the DCA records that amount.
- Closing pays the signer back exactly that, and it returns to the wallet with the rest of the deposit: first from the DCA's authority account and the route accounts the close closes, then from the owner's wallet for the rest.
- That rest is `cost.middleShortfall`: `"0"` unless the DCA owes more than its authority account holds (about 0.003 SOL, part of the opening's deposits) plus the rent of the route accounts closed with it.

#### A signer for each DCA

Every new DCA has a signer made for it alone, opened on https://dex.carbium.io or through the API. No other DCA uses it.

- The opening puts a SOL deposit on it, larger with the number of buys ([Fees and deposits](#fees-and-deposits)). The signer pays the network fee of each buy from that deposit.
- What is left goes back to the owner's wallet by itself when the DCA ends: after its last buy, a withdrawal of everything, or a close. If the DCA still owes the signer for a route account, it goes back after the close.
- `crank` in a DCA's read is this signer while the DCA runs. The DCA program, Carbium's fee wallet and the schedule are public as before, so a DCA can still be recognised as a Carbium DCA.
- An older DCA without a signer of its own still runs on Carbium's keeper, which sends its buys and pays their network fee.

In your own integration:

1. Take `check.mjs` from this skill's `scripts/` folder. It has `keeperOf`.
2. Pass the answer's `signer` to `keeperOf`, for an opening and for an update, and use what it gives as `ctx.keeper`, with the same `signer` in `ctx` ([Check, sign and send](#check-sign-and-send)).
3. For a close, take `payer` from the DCA's own account ([Close: the check](#close-the-check)).

An older `check.mjs`, one without `keeperOf`, refuses every new opening. It also refuses to resume a DCA that has its own signer, or to close one that owes its signer for a route account.

