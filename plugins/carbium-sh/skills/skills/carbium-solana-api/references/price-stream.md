### `priceSubscribe`

Contents, with the line each part starts on in this file:


The `prices` table pushed as it changes, on `wss://services.carbium.sh` with the same key. `params`: none or `[]` for the whole table, or `[{"mints":[...]}]` with 1 to 1,000 base58 mints. The reply's `result` is the subscription id; `priceUnsubscribe` with `[<id>]` ends it. Each `priceNotification` carries in `params.result`:

- first `{"snapshot":true, solUsd, builtUnix, priced, stale, noroute, total, rows}`, rows in the `prices` shape `[mint, priceUsd | null, tvlUsd, quoteMint]`;
- then `{"snapshot":false, rows}` with the changed rows only. A `null` price: no price now; `[mint, null, null, null]`: the mint left the table;
- about once a minute the server re-reads the table, and that notification carries the header too.

A price change reaches you about 0.1 to 1.3 s after the table's rebuild, about every 5 s (Raydium AMM tokens within about 2 s); a mint leaving the table, a price going null and a tvl or quoteMint change alone can wait for the next re-read. `quote` stays the price to act on. It needs the quote module and QUOTE scope. Streams at once per account, by quote plan: free 0, starter 1, pro 2, elite 5. The subscribe is free; its bytes bill at 20 credits per MiB (a rebuild can re-send about 690 KB: name your mints). A reader too slow to answer pings is closed `1001 no_pong` within about 330 s: give it a socket of its own. Losing the price source for 30 s closes the socket `1012 stream_gap_reseed_required`, with every subscription on it: reconnect and subscribe again.

| code | message | What to do |
|---|---|---|
| -32050 | `module not enabled for this account` / `price streams are not included in this quote plan` | Get the module, or a quote plan with streams. Stop. |
| -32001 | `api key is not enabled for quote` | Give the key the QUOTE scope. Stop. |
| -32005 | `this account holds all the price streams its quote plan includes; close one first` | Unsubscribe one. |
| -32005 | `price stream upstream is unavailable, retry` | Resend after `data.retryAfterMs`. |
| -32602 | `priceSubscribe params accept only mints, or no params at all` / `mints must be an array of 1 to 1000 base58 32-byte pubkeys` | Fix the request. |

