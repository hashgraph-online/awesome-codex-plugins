## Quote and router (`quote`, `swap`, `prices`, `health`)

Contents, with the line each part starts on in this file:

- `quote`: params: line 40
- Venue families (`dex` labels): line 60
- `quote`: result: line 106
- On-chain router fee (`platformFee`): line 139
- Integrator fee (`integratorFee`): line 154
- `quote`: errors: line 166
  - `-32051` `error.data.why`: what an agent can act on: line 192
- `swap`: params: line 223
- `swap`: result: line 232
- Signing, sending and confirming: line 281
- Adding a tip or an instruction of your own: line 290
- `swap`: refusals: line 294
- `prices`: line 331
- `health`: line 343
- Quote plans and what counts: line 347
- Agent checklist (quote plane): line 368

Links from this file to other files: #quotes-over-grpc-carbon-quotes is in references/quotes-over-grpc.md.

The quote plane uses JSON-RPC 2.0 over HTTPS at `POST https://services.carbium.sh`, on RPC's endpoint with RPC's key carriers, or with no key at 30 calls a minute per IP address. It has four verbs: `quote`, `swap`, `prices` and `health`, served over gRPC too ([Quotes over gRPC](#quotes-over-grpc-carbon-quotes)). `POST /quote` answers the same calls: the method name in the JSON body counts, not the path. `GET /cq1/quote` is the old path: move to `quote` (see Moving off `GET /cq1/quote`).

Rules an agent must follow:
- Send one quote-plane call per HTTP request. A batch that contains `quote`, `swap` or `prices` is refused whole with HTTP 400 `-32600 "quote is not batchable"`, and each element of the batch gets that error. A batch with `health` gets the same, with `-32602`.
- Params are snake_case, except `txVersion`, `swapTag` and `maxAccounts`. You can send them positionally (`"params":[{...}]`) or by name (`"params":{...}`). Results are camelCase.
- Every amount is a decimal string in base units (atoms or lamports). Parse amounts with `BigInt`, never `Number`.
- Do not treat HTTP 200 as success: answers about the pair itself (no route, no live pool, an input past what the pool pays, some `swap` refusals) come as HTTP 200 with an `error`: read `error.code` with the HTTP status. `swap`'s `-32093` at HTTP 503: retry with backoff. At HTTP 200 it is a final answer about this quote or wallet, so act on `error.data.code`: the `token_*` codes, `lamports_short`, `payer_absent` and `payer_not_system` are final (the wallet cannot pay), and with `fee_payer` so are the `gasless_payer_*` codes, `gasless_unsupported`, `gasless_not_to_sol`, `fee_payer_short` and `integrator_fee_invalid`; `gasless_out_short` needs a larger amount or less slippage; any other code means quote again.
- A name not listed here goes to the router as you sent it, with `quote` and with `swap`. The router does nothing with a name it does not know, or refuses it (`-32602` with its reason in `error.data.code`), so a misspelled option can have no effect: check the answer. Refused with `-32602` before the router: another spelling of a name listed here (`inputMint`, `amount`, `slippageBps`; for `platformFeeBps` with `feeAccount`, use `integrator_fee_bps` with `integrator_fee_account`), a name an API key travels under, a name sent twice, more than 8 such names, a name over 32 or a value over 512 characters, and a value that is an object, an array or a string with anything but letters, digits, `.`, `_`, `-` and commas. `fft`, in any letter case, is dropped.

A first quote (0.01 SOL to USDC); the full quote, swap, sign and send flow is the Recipe below:

```bash
curl -s https://services.carbium.sh -H "x-api-key: $CARBIUM_KEY" -H 'content-type: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"quote","params":{"src_mint":"So11111111111111111111111111111111111111112","dst_mint":"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v","amount_in":"10000000","slippage_bps":50}}'
```

### `quote`: params

| Param | Type | Rule |
|---|---|---|
| `src_mint` | base58 string | The input mint. Must decode to exactly 32 bytes. |
| `dst_mint` | base58 string | The output mint. Must differ from `src_mint`. |
| `amount_in` | u64, as a JSON number or a decimal string | The input amount, in base units. Must be non-zero. Use a string above 2^53. |
| `slippage_bps` | integer 0 to 5000 | Sets `minAmountOut`: 50 means 0.5%. Values above 5000 are refused. |
| `dex` (optional; `dexes` is an alias) | a label string, or an array of 1 to 64 labels | Restricts the quote to these venue families (labels from the venue table), one hop from `src_mint` to `dst_mint` (it may split across their pools), never falling back to another venue. Each label is at most 32 characters from `[A-Za-z0-9._-]` and matches case-insensitively. Send `dex` or `dexes`, never both. Omit it to search every family, multi-hop and split. |
| `txVersion` (optional) | number, 0 or 1 | 0 (default): a v0 transaction with address lookup tables, at most 1,232 B. 1: a v1 transaction with every address inline (no lookup tables), at most 4,096 B, for routes v0 cannot fit. v1 lifts the byte limit, not the 64-account limit: a route that needs more than 64 accounts is refused in both versions. v1 is built for every family; it has not yet been landed on `r-cpmm`, `m-dbc` or `m-dbc-hook` routes. Any other value is refused: `-32602` `txVersion must be 0 or 1`. |
| `swapTag` (optional) | number, 0 or 1 | 0 (default): the router picks its instruction's form. 1: the plain form: its data starts with tag `0x01` and has no middle block, and each middle token account is created by its own idempotent instruction, paid and owned by your wallet and left open. Route, price, fee and floor are the same. v0 only: with `txVersion: 1` the quote is refused `-32602` `the quote upstream refused the request` with `error.data.code` `swap_tag_format`. Any other value is refused: `-32602` `swapTag must be 0 or 1`. |
| `maxAccounts` (optional) | number, 1 to 64 | Account cap: the transaction loads, or the router instruction lists, at most this many. Omitted: none, but 64 under `swapTag: 1`. Out of range, it is refused `-32602` `the quote upstream refused the request` with `error.data.code` `bad_max_accounts`; any value that is not a whole number is refused `-32602` `maxAccounts must be a whole number`. |
| `integrator_fee_bps` (optional; `fee_bps` is an alias) | whole number 0 to 5000, as a JSON number or a decimal string | Your own fee, in basis points: 50 is 0.5%. 0 means no fee. Send it with `integrator_fee_account`, or send neither. Above 0, not with `swapTag: 1`. |
| `integrator_fee_account` (optional; `treasury` is an alias) | base58, 32 bytes | The wallet that receives your fee: a wallet address, not a token account. |
| `xmm` (optional) | number, 0 or 1 | 0 keeps the xMM venue out of the route. 1 or omitted: the router may take an xMM leg (SOL/USDC) where it pays more. A quote with `txVersion: 1`, `swapTag: 1` or an integrator fee never takes one, so `dex: "xmm"` finds no route there. Any other value is refused `-32602`. |
| `user_pubkey` (optional) | base58, 32 bytes | The wallet that will sign the swap. One on Carbium's fee list is quoted with no router fee (`platformFee` absent, `feeSkipped` `waived`), except on a quote with an integrator fee, which always pays it. Any other wallet gets the quote it would get without `user_pubkey`, except a buy of a token whose hook admits only holders of a gate token this wallet lacks: `-32098`. Not a valid key: `-32602`. |
| `usd` (optional) | `true` or `false` | `true` adds `srcAmountUsd` and `dstAmountUsd` to the result, and to the `error.data` of a refusal from the router (`-32051`, `-32053`, or a `-32602` such as amount too small) its `srcAmountUsd`, or `usdUnavailable: true` when unpriced. Still one quote, but slower: ask it only where you show the value. |

Wrapped SOL is `So11111111111111111111111111111111111111112`. Use it for SOL at either end.

### Venue families (`dex` labels)

| Label | Venue |
|---|---|
| `r-amm` | Raydium AMM v4 |
| `r-cpmm` | Raydium CPMM |
| `r-clmm` | Raydium CLMM |
| `r-lpad` | Raydium LaunchLab |
| `o-whirlpool` | Orca Whirlpool |
| `o-orca-v1` | Orca legacy pools (token-swap v1) |
| `o-orca-v2` | Orca legacy pools (token-swap v2) |
| `m-dlmm` | Meteora DLMM |
| `m-damm` | Meteora DAMM v1 |
| `m-damm-v2` | Meteora DAMM v2 |
| `m-dbc` | Meteora Dynamic Bonding Curve |
| `m-dbc-hook` | Meteora DBC, Token-2022 transfer-hook mints |
| `pump-curve` | pump.fun bonding curve |
| `pump-amm` | PumpSwap |
| `manifest` | Manifest |
| `pancakeswap-v3` | PancakeSwap v3 |
| `byreal` | Byreal CLMM |
| `xmm` | Carbium xMM (SOL/USDC) |
| `caracal` | Caracal stable-coin pools |
| `saber` | Saber stable-swap pools |
| `metadao` | MetaDAO futarchy pools |
| `sendfun-curve` | send.fun bonding curve |
| `sendfun-amm` | send.fun AMM |
| `zerofi` | ZeroFi |
| `bonkswap` | Bonkswap |
| `guacswap` | GuacSwap |
| `saros` | Saros |
| `cropper` | Cropper |
| `fluxbeam` | FluxBeam |
| `dexyos` | 1DEX |
| `ordr` | ORDR |
| `sanctum-lst` | Stake pool deposit: into a staked coin's own stake pool, always a route's last leg |

Pin one family with `"dex":"o-whirlpool"` or several with `"dex":["o-whirlpool","r-clmm"]`. The same labels appear in `routePlan[].swapInfo.label`. An unpinned quote searches every family the router serves. The router decides which labels exist: a label it does not serve answers `-32052`, and its `error.data.known_dex` lists the labels it serves.

Bonding-curve pools:
- A token quotes on its curve and, after it migrates, on its pool (for example `pump-curve`, then `pump-amm`); no parameter is needed.
- A token on its curve can be the first or the last hop of a longer route (USDC, then SOL, then the curve), and a route can go from one curve token to another. Each comes back from `swap` as one transaction; no parameter is needed.
- Just after a curve completes, `quote` waits briefly for the new pool (250 ms on `pump-curve`, 600 ms on `r-lpad` and `m-dbc`). If it is not serving yet: HTTP 503 `-32011` `quote upstream stale`, `error.data.why` `graduating`; retry after `Retry-After`.
- A `pump-curve` pin on a migrated token answers `-32051` why `no_route_in_pinned_dex`: drop the pin, or pin `pump-amm`.
- A chain of pump hops (a PumpSwap pool or a SOL curve, then curves quoted in each other) is quoted and lands as ONE pump multi_hop_swap step: `routePlan` still lists each hop, with the one-step amounts (the protocol fee at the SOL-end hop, nothing on the curves in between, and the creator fee at the hop farthest from SOL, plus the LP fee when that hop is a `pump-amm` pool).

### `quote`: result

| Field | Type | Meaning |
|---|---|---|
| `srcAmountIn` | string | The input amount, gross: what the wallet is debited. On a partial fill it is the part that fills. |
| `destAmountOut` | string | The amount received, net of `platformFee`, of `integratorFee` when you asked one, and of any Token-2022 transfer fee on the route's mints. Do not subtract them again. |
| `minAmountOut` | string | The floor `swap` lays, exactly, rounded down. When the fee comes off the input (see On-chain router fee) it is `floor(destAmountOut × (10000 − slippageBps) / 10000)`. When it comes off the output the slippage is taken on the gross output (`destAmountOut + platformFee.amount`), `G = floor(gross × (10000 − slippageBps) / 10000)`, then the fee, `G − floor(G × feeBps / 10000)`. With an `integratorFee` both fees come off `G` together: `floor(G × (10000 − feeBps − integratorFee.feeBps) / 10000)`, the gross output being `destAmountOut + platformFee.amount + integratorFee.amount`. |
| `slippageBps` | number | Your slippage. |
| `swapMode` | string | Always `"BaseIn"` (exact in). |
| `inputMint`, `outputMint` | base58 | The pair. |
| `routePlan[]` | array | One entry per leg: `{hop, percent, swapInfo:{ammKey, label, inputMint, outputMint, inAmount, outAmount}}`. `hop` is the depth: 0 is the first stage, 1 spends the output of hop 0, and so on. `percent` is a string giving that leg's share of its hop's input. Legs in the same hop are a split. |
| `quoteId` | 32 lowercase hex | The handle `swap` takes. It is valid for 30 s, can be evicted sooner under load and is forgotten when the service restarts. Reusable within 30 s, e.g. to rebuild at another priority price. |
| `platformFee` | object, present only when a fee is charged | `{amount, feeBps, mint}`: the router fee (see On-chain router fee). |
| `integratorFee` | object, present only when you asked a fee above 0 | `{amount, feeBps, mint, account}`: your own fee (see Integrator fee). `amount` is a string in base units of `mint`; `account` is the wallet you sent. |
| `feeSkipped` | string, present only when the route carries no router fee | `waived`: `user_pubkey` is on Carbium's fee list. `no_sol`: no router fee is due on this route. |
| `txVersion` | number, present only on a v1 quote | `1`: the transaction built from it is v1. |
| `swapTag` | number, present only on a tagged quote | `1`: the transaction built from it is the plain form. |
| `srcAmountUsd`, `dstAmountUsd` | number or `null`; `usd: true` only | USD value of `amount_in` and of `destAmountOut` (net of fees). `null`: that side has no market price, and `dstAmountUsd` on a partial fill. |
| `usdUnavailable` | `true`; `usd: true` only | The router could not price this quote: it is served without either USD field. |
| `partial`, `requestedAmountIn` | `true`, string; present only on a partial fill | Only part of your `amount_in` can fill: an input past what its one pool can pay (any venue family; the part is that bound less 3%), or a route with SOL in that cannot fill it whole (why `first_hop_unfilled`; asked again at half the amount, up to 6 times, down to 1/64, and the first part that fills is served). `srcAmountIn` is that part, `requestedAmountIn` is what you asked for, and `swap` builds the part. |

Example: 0.01 SOL to USDC.

```json
{"srcAmountIn":"10000000","destAmountOut":"594941","minAmountOut":"591966","slippageBps":50,"swapMode":"BaseIn",
 "inputMint":"So11111111111111111111111111111111111111112","outputMint":"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
 "routePlan":[{"hop":0,"percent":"100","swapInfo":{"ammKey":"<pool address>","label":"dexyos",
   "inputMint":"So11111111111111111111111111111111111111112","outputMint":"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
   "inAmount":"9998000","outAmount":"594941"}}],
 "quoteId":"4579cc7e1b1ec3ead63e9c1cbbfe8e19",
 "platformFee":{"amount":"2000","feeBps":2,"mint":"So11111111111111111111111111111111111111112"}}
```

### On-chain router fee (`platformFee`)

The router fee goes by the pair. It is 0 between USDC and USDT, either way, and when SOL or USDC buys SPDR (`SPDRqi64yCd5seujmhHs6sdzCkkS5BqgJ4BN3arDDWA`). It is 2 bps (0.02%) between SOL and USDC, either way, and between any other two of these six: USDC, USDT, PYUSD, USDG, USD1 and USDS. Every other pair pays 5 bps (0.05%), selling SPDR included. It is an on-chain fee inside the transaction your software signs and sends: `platformFee.feeBps` names the rate, and `destAmountOut` is what you receive.

| Route | Fee | How the quote shows it |
|---|---|---|
| SOL in (`src_mint` = wSOL) | `floor(amount_in × feeBps / 10000)` lamports, taken before the route | `srcAmountIn` = `amount_in` (gross). The hop-0 `inAmount` values add up to `amount_in − fee`. Example: 10,000,000 in at 2 bps gives a fee of 2,000 and the leg routes 9,998,000. |
| SOL out (`dst_mint` = wSOL) | `floor(gross_out × feeBps / 10000)` lamports | `destAmountOut` and `minAmountOut` are net of the fee. The last leg's `outAmount` is gross. Example at 5 bps: leg out 9,144,480, fee 4,572, `destAmountOut` 9,139,908. |
| USDC or USDT out (no wSOL at either end) | `floor(gross_out × feeBps / 10000)` in `dst_mint` | `platformFee.mint` is `dst_mint`; `destAmountOut` and `minAmountOut` are net of the fee. Example: 5 PYUSD -> USDC at 2 bps, gross 5,000,585, fee 1,000, `destAmountOut` 4,999,585. |
| Any other token route (no wSOL at either end, destination not USDC or USDT) | `floor(amount_in × feeBps / 10000)` in `src_mint`, taken before the route | `platformFee.mint` is `src_mint`. `srcAmountIn` = `amount_in` (gross); the hop-0 `inAmount` values add up to `amount_in − fee`. |

The fee is 0, and the quote carries no `platformFee`, in three cases: when the pair's rate is 0, when it rounds down to 0 atoms (a fee base under 2,000 atoms at 5 bps, under 5,000 at 2 bps: `amount_in` when the fee comes off the input, the gross output when it comes off the output), and on a route with no wSOL at either end and a destination other than USDC or USDT, when the input is a Token-2022 mint with a transfer hook program set (an empty hook still pays), frozen by default, or non-transferable. With SOL at either end, or USDC or USDT out, such a token still pays the fee.

The fee is paid inside the router instruction of the built transaction, at the quoted bps; there is no separate transfer instruction for it. On SOL out, and on USDC or USDT out with no SOL in, it is a share of the output the route actually delivers, so a fill better than the quote pays slightly more than `platformFee.amount` and a worse one (slippage, or a reroute) slightly less.

### Integrator fee (`integratorFee`)

Send `integrator_fee_bps` with `integrator_fee_account` on `quote`, and the transaction built from that quote pays your wallet that share on chain, beside the router fee. `swap` takes nothing new: it carries the fee from the quote.

- Token and side follow the router fee's rule (the table above); `integratorFee.mint` names the token.
- Amount: `floor(base × integrator_fee_bps / 10000)`, on the router fee's base (`amount_in` off the input, the gross output off the output). The router fee does not change. `integratorFee` is present whenever the bps is above 0, even when `amount` is `"0"`.
- Off the input, `srcAmountIn` stays gross and the hop-0 `inAmount` values add up to `amount_in` less both fees. Off the output, `destAmountOut` is net of both.
- A SOL fee is paid to the wallet in lamports. A token fee is paid to the wallet's associated token account for `integratorFee.mint`. When the wallet has none, the swap opens it and the signer pays its rent, once; `ataCreates` and `rentLamports` count it.
- Skipped, never failed: when that token account cannot receive, or a SOL fee would leave the wallet below the rent-exempt minimum (a fee under 329,600 lamports to a wallet that holds no SOL), the fee is not paid, the transaction still lands and the signer keeps the amount. The same holds, for both fees, when the fee is due in an input token that is a Token-2022 mint with a transfer hook program set, frozen by default or non-transferable (the tokens that pay no router fee, above). `integratorFee` shows the amount in every one of these cases.
- Off the output the fee is a share of the output the route actually delivers, so `integratorFee.amount` is an estimate there and exact off the input, where it is what leaves the input: a Token-2022 input mint's own transfer fee is held back from what reaches the wallet.
- The fee wallet is one more account in the instruction, on v0 and v1, and counts toward `maxAccounts`.

### `quote`: errors

| HTTP | code | message (exact) | What to do |
|---|---|---|---|
| 400 | -32602 | a params message: a missing, malformed, misspelled or out-of-range param, an alias sent beside its name, or `swapTag 1 carries no integrator fee` | Fix the request: the message names the param and its rule (see the params table). |
| 400 | -32602 | `dex must be a venue-family label, or an array of them, matching [A-Za-z0-9._-]` | Fix the shape: 1 to 64 labels, each at most 32 characters. |
| 400 | -32602 | `amount too small: the output rounds to nothing` | `error.data` = `{status, code, why?, min_out_atoms?, min_amount_in?, srcAmountUsd?, usdUnavailable?}`; `code` `dust_amount` (`why` `out_within_rounding`, `min_out_atoms` = the smallest output that fills) or `sell_below_one_atom`: send at least `error.data.min_amount_in`, or clearly more. |
| 400 | -32602 | `the quote upstream refused the request` | The router refused this request; `error.data.code` says why (`amount_exceeds_max_fill`: past what one transaction fills; quote at most `error.data.max_amount_in`). Change it before resending. |
| 400 | -32052 | `dex names a venue family the quote upstream does not have` | `error.data.known_dex` lists the labels the router serves now: pin one of them or leave out `dex`. |
| 400 | -32600 | `quote is not batchable` | Send one quote per request. |
| 401 | -32001 | `unknown api key` / `api key is not enabled for quote` / other key states (see Key states (`references/cross-plane.md`)) | Fix the key. Do not retry. |
| 403 | -32050 | `module not enabled for this account` | The account lacks the quote module. Add it (see the retry table (`references/cross-plane.md`)). Do not retry until it is added. |
| 429 | -32005 | `rate limit exceeded` | Over your rate. A call that fits within 1 s waits and is served instead of getting this. Wait `retry-after-ms` (or `Retry-After`), then retry. |
| 429 | -32005 | `this month's quotes of your plan are used up: …` (`QUOTES_SPENT`) | A paid quote plan past its month's number: `quote` and `prices` run at 10 a second until the 1st of the next month, 00:00 UTC. `swap` is not counted and not slowed, but each new one needs a quote, so up to 10 new ones a second. Wait `retry-after-ms`, then retry; add quotes or take a larger plan for the full rate now. |
| 402 | -32002 | `this month's quotes of the free plan are used up: …` (`FREE_QUOTES_SPENT`) | The free quote plan's number is used: `quote` and `prices` stop until the 1st of the next month, 00:00 UTC. A `swap` with a quote you still hold is built; a new one needs a quote. Do not retry; take a quote plan. |
| 429 | -32005 | `quote lane capacity exceeded: quote_lane` | More than 8 quote-plane calls were in flight on this key and none finished within 3 s. Lower your concurrency, wait `retry-after-ms` (100), then retry. |
| 429 | -32005 | `free tier limit for your network reached: …` / `free tier at capacity on this node: …` / `free quote plan at capacity: …` | Free quote plan only. Wait `Retry-After`, or buy a plan. Free keys on one network share 20 req/s (/24, /56 on IPv6). |
| 200 | -32051 | `no route` | No path for this pair and size. `error.data` = `{reason, why, direct_why?, message?, srcAmountUsd?, usdUnavailable?}`; act on `why` (table below). `message`: the router's reason, for logs. |
| 200 | -32053 | `sell exceeds what the curve can pay` | `error.data` = `{code:"sell_exceeds_real_sol", why?, requested?, max_amount_in?, max_out?, real_sol_reserves?, real_quote_reserves?, quote_mint?, srcAmountUsd?, usdUnavailable?}`. An input past what its one pool can pay, any venue family; its `partial` try (`max_amount_in` less 3%) failed too. `max_out` is the most it pays at `max_amount_in`. If `why` is `partial_below_fee`, that part pays less than the transaction costs to land: stop. If `max_amount_in` is 0, nothing pays: stop. With no `why`, that part did not route or the bound moved: quote again well under `max_amount_in`, or stop. |
| 200 | -32054 | `token has no live pool` | Nothing routes this token (`why:"no_live_pool"`). Stop polling it; check again after minutes, not seconds. |
| 200 | -32055 | `no route fits the account cap` | The cap (`maxAccounts`, or 64 under `swapTag: 1`) left no route (`error.data.why` `accounts_over_cap`). Raise `maxAccounts` (at most 64), lower `amount_in`, or quote without both `maxAccounts` and `swapTag`; even then the pair may have no route. |
| 200 | -32098 | `token's hook admits only a wallet holding its gate token` | Only with `user_pubkey`. `error.data` = `{code:"hook_token_gate", gate_mint, gate_min, holding, gate_decimals}`; `gate_min` and `holding` are in base units of `gate_mint`. Final for this wallet: hold at least `gate_min` of `gate_mint`, then quote again. |
| 503 | -32011 | `quote upstream ` and one of `stale`, `refused`, `cooling down`, `timed out`, `unreachable`, `error`, `response shape`, `response too large`, `read failed` | Momentary. Retry with jittered backoff after `Retry-After`, at most 4 tries. `error.data` names the cause, for logs (`graduating`: a bonding curve just migrated). |
| 503 | -32011 | `quote upstream not configured` (`swap upstream not configured` on `swap`; `quote plane upstream not configured` on `prices` and `health`) | This endpoint has no quote service behind it. Stop. |
| 503 | -32057 | `the upstream has the integrator fee switched off` | Retry later, or quote without the fee. |

#### `-32051` `error.data.why`: what an agent can act on

| why | Meaning | What to do |
|---|---|---|
| `hook_launch_window` | The token's transfer hook admits only allowlisted wallets for now. | Retry later, no faster than every 30 s, or stop. |
| `hook_market_closed` | The token's transfer hook allows transfers only on a schedule its issuer sets, in both directions. | Retry when the schedule allows. |
| `hook_sells_only` | The token's transfer hook allows routes out of the token only. | Do not quote into this token; routes out of it may still be served. |
| `hook_sell_refused` | The token's transfer hook refuses routes out of the token. | Stop: this direction has no route. |
| `hook_not_tradable`, `hook_program_refused`, `hook_program_not_admitted` | The token's hook program is not supported by this router. | Stop. |
| `below_floor` | Every pool of the token that the router can value is under USD 500, and none could fill this request. The router uses such a pool mostly when no larger one can fill. It must have a swap on record in the last 3 days and be deep enough for the size. | Do not repeat the same request. Try a different `amount_in` once, or ask again after 10 minutes or more: a new swap in the pool can make it usable. |
| `route_below_floor` | Every route runs through a pool under USD 500, and that pool could not fill this swap (same rule). | Try another pair or a different `amount_in` once, or ask again after 10 minutes or more. |
| `no_way_back` | A route into SOL whose only pools (m-dlmm) cannot pay a leg's cost at this size or at any tenth of it. | Stop. |
| `leg_one_way` | A non-SOL route whose leg back through SOL does not price. | Try another pair; do not re-ask the same mint, side and amount within 2 s. |
| `pair_unknown` | No pool is known for this pair (`direct_why:"no_body"` is the common form). | Check the mints and try another pair. Retry no faster than every 30 s. |
| `insufficient_liquidity` | The route's pools are too thin for this size: at this size the quote would keep under 1 % of the small-size price. `max_amount_in`, when present, is the largest input that passes. | Ask again at or under `max_amount_in`, or stop. |
| `no_candidate`, `hub_refused`, `hub_none_fits`, `hub_leg_too_wide`, `partner_no_liquidity`, `via_sol_unchained` | No path at this size right now. | Try a smaller `amount_in` once. Otherwise retry no faster than every 30 s, or stop. |
| `first_hop_unfilled`, `tail_unfilled`, `curve_room_exceeded` | The route cannot fill this amount (`curve_room_exceeded`: the amount is more than the bonding curve has left before it completes). With SOL in, any part that fills is already served as a `partial` quote, so there `first_hop_unfilled` means no part filled, or the part that filled spends less SOL than the transaction's fee. | With SOL in, quote under 1/64 of this `amount_in` or stop for this pair. Otherwise quote a smaller `amount_in`. |
| `transaction_too_large`, `legs_over_cap`, `trace_too_long` | The route does not fit in one transaction. `direct_why`, if sent, says why the direct route was not served. | Quote a smaller `amount_in`, or pin fewer families with `dex`. For `transaction_too_large`, also try `txVersion: 1`. |
| `xmm_state_unfit`, `xmm_leg_unlandable` | The xMM leg no longer pays its floor, or cannot be built with this route. | Quote again; for the second, with `xmm: 0`. |
| `pool_dead` | The route needs a pool that is held out for 30 s after a failed build. | Retry after 30 s, or try another pair. |
| `no_route_in_pinned_dex` | No one-hop route from `src_mint` to `dst_mint` in the families you pinned; a pin never falls back to another venue. With one family pinned, `direct_why` may say: `insufficient_liquidity` (ask less), `zero_floor` (ask more), `accounts_over_cap` (raise `maxAccounts`). | Ask again once after a second: an order book exchange such as `ordr` can have no order for a moment, while its market maker renews them. Else drop the pin, or pin other families. |
| `dust_gate` | Every pool for this token holds under 0.001 SOL on its SOL side; a route into this token would drain it. `direct_why` names the pool and its reserve (`pool <address> sol_reserve <n> lamports`). | Stop for this token; check again after minutes, not seconds. |
| `dust_reserve` | The pool for this pair is under the liquidity floor, whatever the size: its SOL, USDC or USDT side, valued twice, is under USD 500 (Meteora DAMM v2, into the token: the paid-out token side at the pool's price, doubled). | Stop for this pair; check again after minutes, not seconds. |
| `drained` | A pool of this token was emptied or closed, and no other route is left. | Stop for this pair; check again after minutes, not seconds. |
| `dead_one_sided` | The Manifest order book for this pair has orders on one side only and has not changed for about a day. | Stop for this pair; check again after minutes, not seconds. |
| `sell_exceeds_real_quote` | The route runs through several pump pools that cannot pay out this amount. | Try a smaller `amount_in` once; if the amount is tiny, try a larger one. Otherwise stop. |
| `hook_amount_cap` | The token's transfer hook caps how much can move in one transfer, and this amount is over it. `swap` can answer it too, as `error.data.code`. | Quote a smaller `amount_in`. |
| `t22_unadmitted` | A Token-2022 mint whose extensions the router has not judged yet. | Retry after a few minutes: the mint then quotes, or answers `t22_void` or `t22_fee_over_cutoff`. |
| `t22_fee_over_cutoff`, `t22_void`, `lpad_t22_drop`, `unregistered_quote_mint`, `quote_mint_on_curve` | The router's safeguards: a Token-2022 mint it does not admit (a transfer fee over the cutoff, or a mint LaunchLab does not support), a pump curve 3 or more curves from SOL, or a bonding curve that is not chainable. | Stop for this pair. |
| any other value | No path. | Treat it as `pair_unknown`. |

### `swap`: params

| Param | Type | Rule |
|---|---|---|
| `quote_id` | 32 lowercase hex | The `quoteId` from a `quote` less than 30 s old. |
| `user_pubkey` | base58, 32 bytes | The wallet that signs, pays fees (unless `fee_payer`) and owns the token accounts. |
| `compute_unit_price_micro_lamports` | whole JSON number 0 to 300000, optional (`null` means absent) | The priority price per compute unit. When you omit it, `swap` sets it from the network: the 75th percentile of recent priority fees on the pools the router serves most, refreshed every 10 s, kept between 10,000 and 300,000 micro-lamports per compute unit, and 10,000 when the sample is more than 60 s old. A value you pass always wins (with `fee_payer`, a price over 100,000, yours or the network's, is laid as 100,000, not refused). A string, a fraction, a duplicate key or a value above 300000 is refused `-32602`, never clamped. |
| `fee_payer` | base58, 32 bytes, or `{"key": "<base58, 32 bytes>", "repaid": false}`, optional (`null` means absent) | As a string: a payer on Carbium's list, for a gasless swap to SOL: it signs key 0, pays the fees and is paid back from your SOL out. As the object, exactly these two fields: your own payer, on any pair; it pays the network fee and every account rent for the user and is not paid back (see Fee payer). |

### `swap`: result

| Field | Type | Meaning |
|---|---|---|
| `transaction` | base64 string | One unsigned transaction: v0 (with lookup tables) by default, v1 (no lookup tables) when the quote asked `txVersion: 1`. `user_pubkey` is the fee payer and the only signer (1 signature); with `fee_payer`, 2: key 0 the payer, key 1 `user_pubkey`. |
| `blockhash` | string | The blockhash it was built on. |
| `lastValidBlockHeight` | number | The transaction is dead once the block height (commitment `confirmed`) passes this value. |
| `minAmountOut` | string | The floor the transaction enforces. It equals the quote's `minAmountOut`, after a reroute too. |
| `computeUnitLimit` | number | The compute limit set in the transaction. |
| `priorityFeeLamports` | string | The priority fee the transaction pays: `computeUnitLimit × price / 1,000,000`, rounded up on v0 and down on v1 (a v1 transaction carries the fee in lamports in its config). Example: 161,000 CU at 10,000 micro-lamports per CU is 1,610 lamports. |
| `rentLamports` | string or null | An upper bound on the rent of every account the transaction opens or grows at the wallet's cost: the token accounts it creates, whose rent comes back when you close them, and a program's own accounts on a wallet's first use of it (Pump's volume account on a first buy), which stay open. `null` when unknown. |
| `ataCreates` | number | How many token accounts it creates. |
| `txVersion` | number, present only on a v1 build | `1`. |
| `routeRerouted` | object, present only after a reroute | `{why, deadPool, quotedOut, reroutedOut, floor}`, the three amounts as strings; see Reroute. |
| `swapTag` | number, present only on a tagged build | `1`. A route that has no plain form is refused `-32093` with `error.data.code` `swap_tag_unroutable`: pin `dex`, change the amount, or quote without `swapTag`. |
| `feePayer` | string, present only with `fee_payer` | The payer. |
| `gaslessAdvanceLamports`, `gaslessReimburseLamports` | string, present only with `fee_payer` as a string | The lamports the payer advances and what the swap pays it back. |
| `repaid` | boolean, present only with `fee_payer` as the object | `false`. |
| `networkFeeLamports`, `lendLamports`, `payerMaxLamports` | string, present only with `fee_payer` as the object | The network fee (two signatures and the priority fee), what the router lends the user during the swap, and the most the payer can be out: both, and the rents in `payerAccounts`. |
| `payerAccounts` | array, present only with `fee_payer` as the object | Each token account the payer opens itself: `{address, owner, mint, lamports}`, `lamports` its rent as a string. |
| `feeSkipped` | string, present only when the transaction carries no router fee | As in the `quote` result. |

**Reroute.**
- Trigger: a quoted pool is gone at build time (closed, a pump curve migrated, or its keys or a fee recipient's token account missing; that pool is held out of every quote for 30 s), or the build is too large or over the account cap (that route shape is held out for 60 s), or a leg cannot be laid in this build (an `xmm` leg with `fee_payer` as the object, for example).
- `swap` then quotes once more with the same params and builds only if `srcAmountIn` holds, the held pool or route is avoided and the floor is at least the original `minAmountOut`. The transaction no longer follows `routePlan`: it can deliver less than `destAmountOut`, never less than `minAmountOut`.
- Success: `routeRerouted` = `{why, deadPool, quotedOut, reroutedOut, floor}`. `why` is the refusal that set it off (`pool_state_missing`, `pool_keys_missing`, `fee_recipient_ata_missing`, `pcurve_graduated`, `transaction_too_large`, `accounts_over_cap`; a leg this build cannot lay, `xmm_leg_unlandable` or `caracal_leg_unlandable`, or whose state no longer fits the quote, `xmm_state_unfit` or `caracal_state_unfit`; `gasless_out_short`; or `gasless`: a build with `fee_payer` as a string always takes a fresh route at the quote's floor, and a further reroute names its own). The list is open: read any other word as the name of the refusal behind the reroute. `deadPool` is the pool held out, absent when no pool was held out. `quotedOut` is the quote's `destAmountOut`, `reroutedOut` the new route's expected out, `floor` the floor held (equal to `minAmountOut`).
- Failure: the first build's refusal at HTTP 200: `-32081` (`pool_state_missing`), `-32083` (`transaction_too_large`), `-32055` (`accounts_over_cap`), or `-32093` with `error.data` = `{status: 422, code}` for any other word but one. Quote again (with `xmm: 0` after `xmm_leg_unlandable`). The one is `gasless_out_short`, `-32093` with `{status: 200, code}`: quoting the same ask again does not change it, so act on it as in the wallet codes below.

Without `fee_payer`, a v0 build holds 3 instructions: SetComputeUnitLimit, SetComputeUnitPrice and the router's, on program `cqXpiki8fwAWY72xtzqPLmstzf3MZ4kjJBhRatZrWMs`; some add an idempotent token-account create.

Without `fee_payer`, the swap costs the wallet: the input amount (if the input is SOL), the 5,000-lamport signature fee, `priorityFeeLamports` and `rentLamports`. While it runs, a swap with SOL as input, output or a step in between needs more in the wallet: the rent of a temporary wrapped SOL account (`getMinimumBalanceForRentExemption` of 165 bytes, 754,475 lamports on 25 December 2026), which comes back in the same transaction. A wallet without it can get a transaction that fails, so check for it, or simulate, before you send.

**Fee payer.** Both forms give a transaction with two signatures: the payer's (key 0) and the user's (key 1, `user_pubkey`).

As a string, a gasless swap to SOL, paid back from the SOL out:
- Only on a quote to SOL without `txVersion: 1`, `swapTag: 1`, `maxAccounts`, an integrator fee or a `dex: "xmm"` pin (else `gasless_unsupported`; a quote with an xMM leg is built from a fresh route without it). The payer must be on Carbium's list (else `gasless_payer_unlisted`).
- Instruction 2 (from 0) is the payer's advance, if any, and the last instruction repays it from your SOL out.
- Sign only when both checks in `@carbium/sdk` 0.2.11 or later, given `feePayer`, return no reason. They hold: payer at key 0 and you at key 1, both writable, no other signer; the payer named only in the advance and the last-instruction repayment, the router just before it; your token-account creates paid and owned by you; one compute-unit limit; a repayment of at most the advance plus 10,000 lamports and the priority fee; and every check of a plain build.
- In the recipe's `swap`, add `fee_payer` to the call and `feePayer` to `check`, then `await tx.sign([payer, wallet])`.

As `{"key": "<your payer>", "repaid": false}`, your app pays for its user, on any pair:
- The user needs no SOL, or on a swap from SOL only the SOL being sold. The payer is any key of yours but `user_pubkey`. `txVersion: 1`, `swapTag: 1`, `maxAccounts` and an integrator fee work as on any swap, and that fee may go to the payer.
- The payer pays the network fee and the rent of every account the swap leaves open, and gets neither back. `payerMaxLamports` is the most one swap can cost it; keep that and a wallet's rent minimum in it (else `fee_payer_short`). What is left of `lendLamports` returns to it in the same transaction. A transaction that fails on chain costs it the network fee and nothing else.
- An account opened for the user is the user's, who can close it and keep its rent: set a limit on what you pay per user.
- Before the payer signs, read the bytes, with every lookup table resolved from the chain, and sign only when all of this holds: exactly two signatures, the payer at key 0 and the user at key 1; no program but the compute budget, the associated token account program and the router, the router once and last; the fee in the bytes equal to `networkFeeLamports`: 10,000 lamports for the two signatures plus the priority fee, on v0 the compute unit limit × the price / 1,000,000, rounded up, with a price of at most 100,000 micro-lamports per compute unit, and on v1 the priority fee in lamports the transaction's config carries, at most the config's compute unit limit × 100,000 / 1,000,000, rounded down; every token-account create funded by the payer and named in `payerAccounts` with the same address, owner and mint; the router's data starting with byte `0x06`, then `lendLamports` as a little-endian u64; the payer named nowhere else but as the last account but one of the router's instruction, and, when it takes the integrator fee, as the fee's account or that account's owner.
- Before the user signs, your app checks the swap itself, since the list above covers only what the payer spends. After its first 9 bytes the router's data is a plain build's: hold it to the quote as for a plain build, that is the amount in, `minAmountOut`, the router fee and your integrator fee, the input and output mints, and the user's own token accounts. Or simulate the transaction and compare the user's balances before and after: the input down by no more than `srcAmountIn`, the output up by at least `minAmountOut`, nothing else of the user's down. Show the user those amounts.
- `@carbium/sdk` 0.2.12 or later checks this by itself, for the payer and the user alike. Sign only when both return no reason: `swapRefusals(transaction, { user, quote, feePayer, repaid: false, maxLamportsSpent })` reads the bytes, and `await swapBalanceRefusals(rpc, transaction, { user, quote, feePayer, repaid: false, maxLamportsSpent })` simulates both wallets' balances on an RPC you trust. `maxLamportsSpent` is the most lamports you let the payer spend on this swap (10,000,000 when left out): they hold the fee, the loan and up to 1,000,000 for each account opened to that total, and do not compare `networkFeeLamports` and `payerAccounts` one by one. With an integrator fee, add `integrator: { account, bps }`.
- Both signatures are needed, the payer's and the user's, over the same bytes and in either order: the network refuses the transaction with one missing. Send it once both are in.

### Signing, sending and confirming

1. Decode `transaction` from base64 as a **VersionedTransaction (v0 or v1, the version the quote asked for)**. For v1 the wire order is the message, then the signatures, so sign it with a v1-capable SDK (web3.js 3.0, kit 8.4). Sign it with the `user_pubkey` keypair only, after checking it (`swapRefusals` and `swapBalanceRefusals` in `@carbium/sdk` 0.2.11 or later return no reason; they read v0 and v1 builds, and take `integrator: { account, bps }` when you asked a fee: they check the bps, not the account the fee is paid into; for a `fee_payer` build see Fee payer). Do not change our instructions or the blockhash; if you do, the floor and the fee are no longer the quoted ones. To add a tip, see [the section below](#adding-a-tip-or-an-instruction-of-your-own).
2. Send it with `sendTransaction`, on the same endpoint or through any other Solana RPC: `[base64, {"encoding":"base64","skipPreflight":true}]`. On this endpoint it costs 20 cells and 1 credit. Without `skipPreflight:true` the call is admitted as a preflight send (70 cells, still 1 credit) and runs slower.
3. Confirm by polling `getSignatureStatuses([[sig]])` until `confirmationStatus` is `confirmed` or `finalized`, or until `err` is non-null. Alternatively, subscribe with `signatureSubscribe` over WSS (one notification, then the subscription closes). For full detail, call `getTransaction(sig, {"encoding":"base64","maxSupportedTransactionVersion":1,"commitment":"confirmed"})`.
4. Expiry: while you are not confirmed, read `getBlockHeight({commitment:"confirmed"})`. Once it is above `lastValidBlockHeight`, make one last status check with `searchTransactionHistory:true`. If the transaction still has not landed, it never will. **Quote again**; do not re-sign the old message.
5. Resending the *same signed bytes* before expiry is safe because it has the same signature and cannot execute twice. Never re-sign a rebuilt transaction while the first one might still land.
6. On-chain failure `{"InstructionError":[i,{"Custom":6004}]}` is the router's own error: the output was under the slippage floor (the price moved). Quote again, and widen `slippage_bps` only if you mean to. Any other `Custom` code belongs to the program named in the first log line `Program <id> failed`, the router or a venue it calls, and https://carbium.sh/docs/errors/programs.md says what it means: quote again and resend. On insufficient funds, stop and fund the wallet.

### Adding a tip or an instruction of your own

On a build without `fee_payer` you may add instructions before you sign. Put them after ours, leave ours and the blockhash as they are, and compile with the same lookup tables: the minimum output and both fees sit inside the router's instruction, so they stay as quoted. A transfer to one new address takes 80 bytes of the 1,232 a v0 transaction holds; keep a tip account out of lookup tables. Run `swapRefusals` on our bytes before you add anything. Or leave our transaction untouched and put the tip into a second transaction of the same bundle.

### `swap`: refusals

| code | HTTP | message (exact) | What to do |
|---|---|---|---|
| -32602 | 400 | `params must carry quote_id and user_pubkey` / `params reads quote_id, user_pubkey, compute_unit_price_micro_lamports, fee_payer, each under its own name; the fee and the slippage are the quote's, and another spelling of one, an api key, a name sent twice or a value that is not plain is refused` / `user_pubkey must be a base58 32-byte pubkey` / `fee_payer must be a base58 32-byte pubkey` / `fee_payer must be a base58 32-byte pubkey, or an object of exactly key (that pubkey) and repaid (false)` / `quote_id must be the 32-character quoteId of a served quote` / `compute_unit_price_micro_lamports must be a whole number from 0 to 300000` | Fix the request. |
| -32095 | 400 | `swap quote_id is unknown or expired; request a new quote` | Quote again. |
| -32074 | 400 | `swap quote route carries a leg family the builder refuses` | Quote again, pinning other families with `dex`. |
| -32081 | 200 | `swap route pool state is not loaded upstream` | Quote again. |
| -32082 | 200 | `swap route mint is not resolvable on chain` | Quote again. If it repeats, stop for this pair. |
| -32083 | 200 | `swap transaction exceeds the size limit` | Quote again, with a smaller size or with `dex` pinned to fewer families (fewer legs). |
| -32096 | 200 | `swap route has a leg the on-chain router cannot execute` | Quote again, pinning other families. |
| -32098 | 200 | `swap route's token hook admits only a wallet holding its gate token` | As for `quote`'s `-32098`: final for this wallet. |
| -32099 | 200 | `swap route has a hook account the builder cannot derive` | Final: stop for this token. |
| -32055 | 200 | `swap route needs more accounts than the quote's account cap` | Already re-routed once under the cap. Quote again with a higher `maxAccounts` (at most 64) or a smaller `amount_in`. |
| -32093 | 200 or 503 | `swap upstream refused for an unmapped reason`; for `lamports_short`, `the wallet does not hold enough SOL for this swap`; for `fee_payer_short`, `the fee payer does not hold payerMaxLamports and a wallet's rent minimum, or is not a plain wallet` | `error.data` = `{status, code}`. At HTTP 200, act on `error.data.code` (rules at the top; with `xmm: 0` after `xmm_leg_unlandable`). At HTTP 503, retry with backoff. |
| -32094 | 503 | `swap upstream returned a floor that is not the one sent` | Retry once with backoff. If it repeats, quote again. |
| -32065 | 200 | `swap quote floor is zero` | Final for this quote: its floor is zero at this amount and slippage. Quote a larger `amount_in` or a wider `slippage_bps`. |
| -32056, -32058 … -32064, -32066 … -32073, -32075 … -32080 | 503 | the build disagrees with its quote | Quote again. |
| -32057, -32084 … -32092, -32097 | 503 | the builder is temporarily unavailable | Retry with backoff after `Retry-After`; quote again if more than 30 s have passed since the quote. |
| -32011 | 503 | `swap upstream ` and one of `timed out` (5 s bound), `unreachable`, `response shape`, `status disagrees with its body`, `response too large`, `read failed`, `not configured` | Retry with backoff. Stop after 4 tries. |
| -32001 / -32050 / -32005 | 401 / 403 / 429 | as for `quote` | as for `quote` |

Wallet codes of `-32093` at HTTP 200. `swap` does not check every wallet, so a transaction it returns is no proof that the wallet can pay: check, or simulate, before you send.

| error.data.code | Meaning | What to do |
|---|---|---|
| `token_short` | The wallet's account for the input token holds less than the input amount. | Quote a smaller `amount_in`, or fund the wallet and quote again. |
| `token_account_absent` | The wallet has no token account of its own for the input token. | Stop for this wallet until it holds the token. |
| `token_frozen` | The wallet's account for the input token is frozen. | Stop for this wallet and token. |
| `gasless_payer_is_user` | `fee_payer` is the same wallet as `user_pubkey`. | Leave out `fee_payer`, or name another payer (as a string, one on Carbium's list). |
| `gasless_payer_in_route` | The payer is an account of the swap itself. | Name another payer. |
| `fee_payer_short` | With `fee_payer` as the object: the payer does not hold `payerMaxLamports` and a wallet's rent minimum, or is not a plain wallet. | Fund the payer, then call `swap` again. |
| `gasless_out_short` | As a string: the SOL out does not cover what the payer is paid back. As the object: the swap would leave the user with some SOL, but less than a wallet's rent minimum. | Quote a larger amount or less slippage; with the object on a swap from SOL, sell all of it or leave the minimum. |
| `integrator_fee_invalid` | With `fee_payer` as the object: the integrator fee goes to an account of the user's that this swap closes. | Quote with another `integrator_fee_account`. |

The Moving off `GET /cq1/quote` part of this section is in `references/moving-off-cq1-quote.md`.

### `prices`

The params are none, `{}`, or `{"mints":[...]}` with at most 64 base58 mints. The result is `{solUsd, builtUnix, priced, stale, noroute, total, rows}`. Each row is `[mint, priceUsd | null, tvlUsd, quoteMint]`. A mint the table lacks is absent from `rows`, not an error. The table is periodic, not a per-call price oracle: rebuilt about every 5 s, first served about 0.2 to 2 s after its build (`builtUnix`), and cached for 1 s. `total` is `priced` plus `stale`; `noroute` counts the tokens the table tracks that had no route at that rebuild, and those are not in `rows` or `total`. Poll it on a timer and never call it once per quote, or take it pushed as it changes with `priceSubscribe` below. Errors:

| HTTP | code | message | What to do |
|---|---|---|---|
| 400 | -32602 | `params accepts only mints, or no params at all` | Fix the request. |
| 400 | -32602 | `mints must be an array of at most 64 base58 32-byte pubkeys` | Send at most 64, or omit `mints` to get the whole table. |
| 503 | -32011 | `prices upstream unreachable` / `timed out` / `read failed` / `response too large` (4 MiB ceiling) / `prices upstream response shape` / `prices upstream row shape` | Retry with backoff. |

The `priceSubscribe` part of this section is in `references/price-stream.md`.

### `health`

There are no params. The result is `{ok, quoteUpstream, canBuild, families[], poolStore, chainRpc, priced, total, stale, tableAgeSecs, quote_refusal_ratio}`, cached for 2 s. It reports the quote plane's own readiness. `getHealth` is the validator's liveness, which is a different question. A dependency that is down shows up as `ok:false` with its own fields zeroed, never as a 503. It costs 1 cell at your subscription tier's cached-read rate, 5 / 30 / 100 / 500 req/s (FREE / DEV / BUSINESS / PRO), and needs the quote module and the QUOTE scope. **It is advisory.** Do not gate a `swap` call on `canBuild`; call `swap` and act on its answer.

### Quote plans and what counts

Each `quote`, `swap` and `prices` call spends 60 cells of the quote plan's rate. Each `quote` and `prices` call that is not refused also counts as one of the month's quotes; `swap` and `health` calls do not. The plan is shared by all the account's keys and is the same at every subscription tier.

| Quote plan | Price | Calls per account, up to (burst: one second of it) | Quotes a month |
|---|---|---|---|
| FREE | $0 | 10 / s | 1.3 million |
| STARTER | $7 | 50 / s | 10 million |
| PRO | $28 | 150 / s | 40 million |
| ELITE | $104 | 500 / s | 150 million |

- Prices are a month, in US dollars; `GET /v1/plans` lists the same in `quote[]`.
- The rate is the plan's highest speed, on capacity all customers share.
- **Quotes a month** are counted by calendar month in UTC. Past the number, `quote` and `prices` of a paid plan run at up to 10 a second until the month turns, quotes are added or a larger plan is bought. On the Free plan, which is there to try and test, they get HTTP 402 (`FREE_QUOTES_SPENT`) until the month turns or a plan is bought: stop, do not retry. A `swap` needs a quote less than 30 s old, so no new one can start either. On a paid plan `swap` keeps the plan's rate, each with a quote of its own. Every plan's number starts on 1 January 2027.
- **More quotes** can be added to a running paid quote plan (Adding quotes in account.md (`references/account-and-billing.md`)). They are used after the month's number and stay until they are used. Nothing is bought by itself.
- Concurrency: at most **8 quote-plane calls in flight per key**.
- Free quote plan: the free budgets in the free-tier 429 row of `quote`: errors also apply; a paid quote plan has none.
- Quote-plane calls cost **0 credits**; the plan is the meter, so they are answered even when the account's credits are spent. The exception is the live price stream, `priceSubscribe`: free to open, 20 credits per MiB sent. The `sendTransaction`, `getSignatureStatuses` and `getBlockHeight` calls, and the check's `simulateTransaction` (1 credit, one in flight per key), are ordinary RPC and spend credits and RPC rate.

The Recipe part of this section is in `references/quote-and-swap-recipe.md`.

### Agent checklist (quote plane)

- [ ] The key has the QUOTE scope and the account has the quote module.
- [ ] Check with `swapRefusals` and `swapBalanceRefusals`, then sign only as `user_pubkey`; never change our instructions or the blockhash (a tip of your own goes after them).
- [ ] Respect `partial`: the transaction spends `srcAmountIn`, not what you asked for.
- [ ] At most 8 quote-plane calls in flight per key.

