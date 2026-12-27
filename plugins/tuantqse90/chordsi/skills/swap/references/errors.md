# Errors and warnings

## Exit codes

| Code | Meaning | What to do |
| --- | --- | --- |
| 1 | The API or the network failed | Try again in a minute. Never read it as "no route" or as a clean safety check |
| 2 | Bad input, refused, or a problem with the answer | Read `error` or `problems`; fix the input or do not sign |
| 3 | `AMBIGUOUS` / `NO_MATCH` token, or `STALE_QUOTE` | Ask which token (full addresses), ask for the address, or quote again |
| 4 | Payment needed (only the billable safety check can cause it) | Show the message; the person tops up at chordsi.xyz/me |

## `fallbackReason` (when `provider` is not `chord`)

`no_route`, `insufficient_liquidity`: Chord's router found nothing and another aggregator answered. `taxed_token`: the
token takes a tax on transfer; say so. `value_guard`: Chord's own route lost too much value and was refused.
`engine_error`, `engine_timeout`, `engine_down`, `route_stale`, `build_failed`, `simulation_failed`, `chain_not_live`: a
passing problem on Chord's side. The other aggregator's quote is still checked against its known router address; tell
the person who routes it.

## `NO_SELL_BACK` (nothing is quoted or built)

Another aggregator offers the token, but it could not be sold again for at least 70 % of what it costs. Say so as it is, and
do not look for another way to buy it. A smaller amount may work.

## `problems` (never sign when one is present)

- The transaction or the approval targets a contract that is not the provider's known router.
- The transaction is for another chain than the one quoted.
- The simulation reverted, or a third-party route has no passing simulation.
- `INSUFFICIENT_BALANCE`: the wallet holds less than the input. Tell the person how much they are short.
- The provider changed, or the minimum received fell, since the quote they said yes to: show the new numbers and ask again.

## Warnings (say them, then let the person decide)

- Price impact or value loss of 2 % or more. At 5 % or more, recommend a smaller amount.
- The minimum received is further under the expected amount than the slippage asked: one leg of the route cannot be
  checked on chain before the trade, so the router keeps a wider floor.
- A token is not on Chord's curated list for the chain: show its full address.
- `apiWarnings` from the API (for example `UNPRICED`): read them out as they are.

## Simulation

- `ok: true`: run from the wallet now, the transaction succeeds and delivers `amountOut`.
- `ok: false` with "the router cannot pull the input token yet": expected before the approval lands, or the wallet does
  not hold the amount. Check the balance, approve, then simulate again.
- `ok: false` otherwise: do not send. Quote again.
- Exit 1 "simulation unavailable": no verdict either way. Say so, and suggest a small test amount first.
