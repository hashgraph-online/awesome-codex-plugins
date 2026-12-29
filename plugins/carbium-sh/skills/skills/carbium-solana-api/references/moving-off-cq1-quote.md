### Moving off `GET /cq1/quote`

Contents, with the line each part starts on in this file:


Send the same `src_mint`, `dst_mint`, `amount_in` and `slippage_bps` as `quote` params on `POST https://services.carbium.sh`, then call `swap` with the `quoteId`.

| Old path | Here |
|---|---|
| `fee_bps`, `treasury` | The same names on `quote`: aliases of `integrator_fee_bps` and `integrator_fee_account` |
| `user_account` | `swap`'s `user_pubkey` |
| `txn` | `swap`'s `transaction` |
| `destAmountOutMin` | `minAmountOut` |
| `feeBps` (the router's plus yours) | `platformFee.feeBps` and `integratorFee.feeBps` |
| `fee_payer` | `swap`'s `fee_payer` as a string: not with an integrator fee; an unlisted payer or the user is refused, not ignored |

Fees differ: here `integrator_fee_bps` is 0 to 5000, both values or neither, paid in the router fee's token and side, and the swap opens the fee wallet's token account when it has none (see Integrator fee).

