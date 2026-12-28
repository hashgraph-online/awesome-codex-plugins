## WebSocket (JSON-RPC 2.0 subscriptions over WSS)

Contents, with the line each part starts on in this file:

- Rules an agent must follow: line 21
- Auth carriers (handshake): line 35
- Handshake refusals (HTTP, before the upgrade): line 49
- Limits: line 65
- Billing (credits): line 86
- Subscription methods served: line 103
- Coverage: what each subscription actually sees: line 149
- blockSubscribe: line 165
- signatureSubscribe semantics: line 176
- Errors inside an open socket (JSON-RPC replies to your request): line 184
- Server close codes: line 222
- Quick start: line 243
- Robust client (Node, `npm i ws@8.23.4`): line 289

Endpoint: `wss://services.carbium.sh` on port 443, the same domain and key as RPC. The wire protocol is Solana's (agave) pubsub: send `xSubscribe`, get back a numeric subscription id, then receive `xNotification` frames until you send `xUnsubscribe` or the socket closes.

### Rules an agent must follow

1. Authenticate with the **full raw key** (`c_serv_…`), not the dashboard's short prefix.
2. Open **one socket and reuse it** for up to 1,000 subscriptions; open another only past that, inside your plan's connection cap (see Limits).
3. **Wait for each subscribe's reply**: its `result` is the subscription id, and it always comes before the first notification for that id.
4. Route notifications by `params.subscription`, not by your request `id`.
5. Subscription ids are **not stable across connections**. After any reconnect, re-send every subscribe and map the new ids.
6. Nothing is replayed. After any disconnect, re-read the state you care about over HTTPS RPC (`getAccountInfo`, `getSignatureStatuses`, …).
7. Answer server pings (browsers, Node 22+ `WebSocket` and the `ws` package do it for you) and do not block the event loop for long.
8. Read fast: a socket whose outbound queue fills is closed `1013 slow_consumer`.
9. A `signatureSubscribe` ends itself after its one notification; do not unsubscribe it.
10. Send at most 500 subscribes per second per account, with about 32 unanswered requests per socket (see Limits).
11. Only the methods below and `getVersion` work over the socket; every other method answers `-32601 "method not found"`: send it over HTTPS.

### Auth carriers (handshake)

The server reads the first of these that is present:

| Order | Carrier | Example | Use when |
|---|---|---|---|
| 1 | header `x-api-key` | `x-api-key: <KEY>` | Node (`ws` package), any client that can set headers. Preferred. |
| 2 | query param `api-key`, `api_key` or `apiKey` | `wss://services.carbium.sh/?api-key=<KEY>` | Node 22 global WebSocket, web3.js, Kit, provider-URL migrations |
| 3 | subprotocol `Sec-WebSocket-Protocol: api-key.<KEY>` | `new WebSocket("wss://services.carbium.sh", ["api-key." + key])` | Browsers. This keeps the key out of the URL. |
| 4 | first path segment | `wss://services.carbium.sh/<KEY>` | QuickNode-style URLs |

- The subprotocol carrier reads the **last** comma-separated token, with `api-key.` stripped. If you offer other subprotocols too, put `api-key.<KEY>` last. The server echoes a non-key token when you offered one; if the key token is the only one offered, it echoes that.
- `authorization: Bearer` and `x-token` are **not** read on the WebSocket plane. They work only on RPC and gRPC.

### Handshake refusals (HTTP, before the upgrade)

A plain HTTP response with the body `{"error":{"message":"<text>"}}`, no JSON-RPC code. Browsers and the Node global `WebSocket` see only an `error` event and a close `1006`; the `ws` package shows the status in its `unexpected-response` event.

| HTTP | `error.message` | Retry-After | Meaning | What to do |
|---|---|---|---|---|
| 401 | `missing api key` | no | No carrier found | Attach the key. Do not retry unchanged. |
| 401 / 403 | any key refusal: `unknown api key`, `api key suspended: the plan term ended; renew on the dashboard`, `api key suspended; contact support`, `api key revoked`, `api key disabled; contact support`, `api key is not enabled for websocket`, or `client ip address is not on this api key's allowlist; add it on the dashboard or with PATCH /v1/keys/{id}/allowlist` | `1` on a 401 | The key, its scope or your address is refused | Do not retry, except after `api key suspended: the plan term ended; renew on the dashboard`: the account moves to Free within about a minute, and then the key works at Free limits; renew on the dashboard to keep the plan. Each message and its fix: Key states (`references/cross-plane.md`). |
| 429 | `rate limit exceeded` | ≥ `1` s | More than 500 handshakes/s per account (burst 1024) | Wait Retry-After, then retry with jittered backoff. |
| 429 | `connection or subscription cap exceeded` | `1` | The account already holds its tier's connection count (table below) | Close an unused socket, then retry with backoff. An uncleanly dropped socket holds its slot until the no-pong limit (about 5.5 minutes). |
| 429 | `overloaded or draining` | `1` | The server is restarting or shedding load | Retry with jittered backoff (1–5 s). |
| 429 | `free tier limit for your network reached: all free keys calling from one subnet share one request budget; retry after Retry-After, or upgrade for a limit of your own` | ≥ `1` s | Free plan: your network's shared free budget (each handshake and subscribe spends from it) | Wait Retry-After, then retry with jittered backoff, or upgrade. |
| 429 | `free tier at capacity on this node: all free traffic shares one budget; retry after Retry-After, or upgrade` | ≥ `1` s | Free plan: all free traffic shares one budget | Wait Retry-After, then retry with jittered backoff, or upgrade. |

A GET without `Upgrade: websocket` goes to the RPC plane and gets a bodiless `404`.

### Limits

| Limit | Value |
|---|---|
| Connections and subscriptions per account (all keys) | 5 / 150 / 250 / 1,000 connections and 10 / 5,000 / 20,000 / 50,000 subscriptions (FREE / DEV / BUSINESS / PRO) |
| Subscriptions per connection | 1,000 |
| Subscribes, and handshakes (a separate bucket), per account | 500/s each, burst 1,024 |

| Socket property | Value |
|---|---|
| Max inbound frame (your request) | 65,536 bytes. A larger frame drops the connection, and you see close `1006`. |
| Outbound queue per socket | 4,096 notifications or 64 MiB unread, whichever comes first (8 MiB while the server is short of memory). While a `blockSubscribe` or `priceSubscribe` is live on the socket: 8,192 frames and 8 MiB. Overflow closes `1013 slow_consumer`. |
| Unread control replies per socket | 64. Overflow closes `1013 slow_consumer`. |
| Server write stall | 10 s per write. Past that the TCP connection is dropped, and you see `1006`. |
| Upstream bind timeout per subscribe | 5 s. Past that: `-32005 "upstream subscription acceptance timed out"`, not charged. |
| Server ping interval | 30 s (first ping 30 s after open, empty payload) |
| Close if no pong | more than 300 s since your last pong, checked on each 30 s ping tick, so 300–330 s → `1001 no_pong` |
| Close if no inbound frame at all | 900 s → `1001 idle_timeout`. Pongs count as inbound frames, so a client that answers pings never hits this, and a silent client hits `no_pong` first. |

An unsubscribe, or a signature subscription's final notification, frees its slot at once. Close cleanly (`ws.close(1000)`) so the socket's connection slot frees at once too.

### Billing (credits)

Two charges, both from the account's credits:

1. **Per subscribe**, once, when it is accepted (table below). An unsubscribe does not refund it.
2. **Per byte**: 20 credits per MiB (1,048,576 bytes) of text frames sent to you, notifications and replies alike, metered every second as `wsStreamBytes`.

| Subscribe | Credits |
|---|---|
| `slotSubscribe`, `rootSubscribe`, `signatureSubscribe` | 1 |
| `accountSubscribe`, `slotsUpdatesSubscribe`, `logsSubscribe` with `{"mentions":[…]}` | 1 |
| `programSubscribe`, `logsSubscribe` with `"all"` / `"allWithVotes"`, `blockSubscribe` | 10 |
| `priceSubscribe` | 0 (its bytes are billed as above) |

Not charged: any refused subscribe, an upstream bind that timed out or failed, and an `accountSubscribe` that never notified (refunded at close). Refused subscribes still spend the subscribe rate. When the byte meter cannot debit, the socket closes `1008 credits_exhausted` or `1013 credits_pending` (see Server close codes).
A cold burst (the first subscribes after an idle period) is admitted against a 50,000-credit allowance until your balance is confirmed, about 1 s later; past that it can get `-32005` `CREDITS_PENDING`: resend after `error.data.retryAfterMs` (1000). A `blockSubscribe("all")` with `full` details can send MB-sized frames.

### Subscription methods served

Commitment values accepted: `processed`, `confirmed`, `finalized`. The legacy names `recent`, `single` and `max` are refused with `-32602`. When omitted, commitment defaults to `finalized`.

| Subscribe / Unsubscribe | Notification `method` | params | Options (in `params[1]`) | Credits |
|---|---|---|---|---|
| `accountSubscribe` / `accountUnsubscribe` | `accountNotification` | `[pubkey, opts?]` | `commitment`, `encoding` (`base64`, `base58`, `binary`, `jsonParsed`, `base64+zstd`), `dataSlice` `{offset,length}` (not with `jsonParsed`) | 1 |
| `programSubscribe` / `programUnsubscribe` | `programNotification` | `[programId, opts?]` | `commitment`, `encoding`, `dataSlice`, `filters` (at most 4) | 10 |
| `logsSubscribe` / `logsUnsubscribe` | `logsNotification` | `["all" \| "allWithVotes" \| {"mentions":[one address]}, opts?]` | `commitment` only | 1 mentions, 10 all |
| `signatureSubscribe` / `signatureUnsubscribe` | `signatureNotification` | `[signature, opts?]` | `commitment`; `enableReceivedNotification` only `false` | 1 |
| `slotSubscribe` / `slotUnsubscribe` | `slotNotification` | none, or `[]` | none | 1 |
| `rootSubscribe` / `rootUnsubscribe` | `rootNotification` | none, or `[]` | none | 1 |
| `slotsUpdatesSubscribe` / `slotsUpdatesUnsubscribe` | `slotsUpdatesNotification` | none, or `[]` | none | 1 |
| `priceSubscribe` / `priceUnsubscribe` | `priceNotification` | none, `[]`, or `[{"mints":[...]}]` with 1 to 1,000 mints | none | 0; needs the quote module, see Quote and router (`references/quote-and-swap.md`) |
| `blockSubscribe` / `blockUnsubscribe` | `blockNotification` | `["all" \| {"mentionsAccountOrProgram": pubkey}, opts?]` | `commitment` (`confirmed`/`finalized` only, default `finalized`), `encoding` (`json` default, `base64`, `base58`), `transactionDetails` (`full` default, `signatures`, `none`), `showRewards` (default `true`), `maxSupportedTransactionVersion` | 10 |
| `getVersion` | (reply only) | none | none | 0 |

Option rules:
- Any option not listed is refused `-32602` (`withContext`, `sortResults`, `enableReceivedNotification: true`, unknown keys; `blockSubscribe` has its own messages). `minContextSlot` is accepted and ignored.
- `slotSubscribe`, `rootSubscribe` and `slotsUpdatesSubscribe` take **no** params; a config object gets `-32602 "subscribe takes at most 2 params"`.
- `programSubscribe` filters: each element is exactly one of `{"dataSize": <u64>}` or `{"memcmp": {"offset": <u64>, "bytes": "<string>", "encoding"?: "base58" | "base64" | "bytes"}}`. Order matters.
- Send `encoding` explicitly. `base64` is the most compact for account data.

Request and reply framing:

```json
> {"jsonrpc":"2.0","id":1,"method":"slotSubscribe"}
< {"jsonrpc":"2.0","result":719,"id":1}
< {"jsonrpc":"2.0","method":"slotNotification","params":{"subscription":719,"result":{"slot":485971268,"parent":485971267,"root":485971266}}}
> {"jsonrpc":"2.0","id":2,"method":"slotUnsubscribe","params":[719]}
< {"jsonrpc":"2.0","result":true,"id":2}
```

Notification `params.result` shapes (the key order in `params` is `subscription`, then `result`):

| Notification | `params.result` |
|---|---|
| `slotNotification` | `{"slot":485971268,"parent":485971267,"root":485971266}`: one per slot, about every 220 ms |
| `rootNotification` | `454967364` (a bare number) |
| `slotsUpdatesNotification` | `{"type":"firstShredReceived","slot":454967397,"timestamp":1791572468894}`. `type` is one of agave's slot lifecycle types (`firstShredReceived`, `completed`, `createdBank`, `frozen`, `dead`, `optimisticConfirmation`, `root`), with extra fields per type. |
| `accountNotification` | `{"context":{"slot":454967398},"value":{"lamports":1169280,"data":["ZkAeGwAAAAA=","base64"],"owner":"Sysvar1111111111111111111111111111111111111","executable":false,"rentEpoch":18446744073709551615,"space":40}}`. With `jsonParsed`, `data` is `{"program":…,"parsed":{…},"space":40}` for token accounts, mints, sysvars and the other accounts with a parser; a token account's amount is `parsed.info.tokenAmount`. An account no parser knows arrives as `["<b64>","base64"]`, so test `Array.isArray(data)`. A parsed token account notice is mostly 15 to 35% larger than the base64 one, and egress is billed by size. |
| `programNotification` | `{"context":{"slot":N},"value":{"pubkey":"<base58>","account":{"lamports":2039280,"data":["<b64>","base64"],"owner":"TokenkegQfeZyiNwAJbNbGKPFXCWuBvf9Ss623VQ5DA","executable":false,"rentEpoch":18446744073709551615,"space":165}}}`. With `jsonParsed`, `data` is as in `accountNotification`; on the Token and Token-2022 programs an account that does not parse is left out, as on a Solana node. |
| `logsNotification` | `{"context":{"slot":N},"value":{"signature":"<base58>","err":null \| {…},"logs":["Program … invoke [1]", …]}}`. Failed transactions are included (`err` non-null). |
| `signatureNotification` | `{"context":{"slot":N},"value":{"err":null}}`, or `{"err":{…}}` for a failed transaction. This is the only notification: the subscription ends with it. |
| `blockNotification` | `{"context":{"slot":N},"value":{"slot":N,"err":null,"block":{"previousBlockhash","blockhash","parentSlot","transactions" or "signatures","rewards","blockTime","blockHeight"}}}` |

### Coverage: what each subscription actually sees

The socket is fed from the API's own stream, not a full validator pubsub. **Transactions are complete**: `logsSubscribe`, `signatureSubscribe` and `blockSubscribe` see every transaction, failed ones included. Mainnet blocks carry no vote transactions, so no subscription sees votes. **Accounts are covered by owner:**

- `programSubscribe` is accepted for the programs in [stream-programs.txt](https://carbium.sh/stream-programs.txt), one program a line, its id and then its name where we know it: System, Stake, SPL Token and Token-2022, the DEXes, and nearly every program in use on mainnet. Any other program answers `-32010 "filter not in v1 coverage; request provisioning"` (`data.reason` `PROGRAM_NOT_PROVISIONED`), and is not charged. Ask support to add one.
- Not in the list: the Vote program `Vote111111111111111111111111111111111111111`, the program loaders (`BPFLoaderUpgradeab1e11111111111111111111111` and the older ones), and a few programs that write megabytes a second: `EtrnLzgbS7nMMy5fbD42kXiUzGg8XQzJ972Xtk1cjWih`, `phDEVv4w6BcfkLrLNeXr8HhhgQxnxziVGXpGPcaadMf`, `GPPnw16FoEXZyfWb1oUtU7YWidSByfmdw1RZ48BQw5S3`, `HFn8GnPADiny6XqUoWE8uRPPxb29ikn4yTuPa9MF2fWJ`, `GpraCzoKRwVb3WfucGxCStTftB42qkoSJtpRLxshFoGF`.
- One program is carried in part: Meteora DLMM `LBUZKhRxPF3XUpBCjp4YzTKgLccjZhTSDM9YuVaPwxo`, only its 904-byte accounts (the pairs, LbPair).
- `accountSubscribe` accepts any address and notifies for the accounts the stream carries:
  - every account owned by a program in the list: wallets (the System Program owns them), stake accounts, token accounts, pools;
  - the sysvars Clock, EpochSchedule, Rent, SlotHashes, SlotHistory and StakeHistory;
  - Vote accounts holding more than 1,000,000 SOL.

  For any other account (a smaller vote account, a Meteora DLMM position or bin array, an account of a program that is not in the list) the subscribe is acked, **no notification arrives**, and its 1 credit is refunded at close.
- To watch a wallet's SOL balance, `accountSubscribe` the wallet and read `value.lamports`. Its token accounts are separate accounts: subscribe each one. To see the transactions that name it, use `logsSubscribe` with `{"mentions":["<wallet>"]}`, and one more for each token account whose payments you follow: a token payment names the recipient's token account.
- Some programs send large accounts: a Deriverse order book is about 800 KB, 1.1 MB as base64, several times a second. Send a `dataSlice` with only the bytes you need, or read fast enough to keep under the outbound queue's byte bound (Limits).

### blockSubscribe

- `blockSubscribe` filter: `"all"`, or `{"mentionsAccountOrProgram":"<pubkey>"}`. With a mentions filter, a notification is sent only for blocks that contain a matching transaction, and it carries only the matching transactions.
- **Always send `"maxSupportedTransactionVersion": 1`.** Mainnet carries version-1 transactions. With it set, each `full` transaction carries `"version"` (`"legacy"`, `0` or `1`). With `0`, a block holding a v1 transaction arrives as `{"slot":N,"block":null,"err":{"UnsupportedTransactionVersion":1}}`.
- Use `transactionDetails: "signatures"` or `"none"` plus `showRewards: false` unless you need full transactions. Smaller frames cost fewer byte credits and risk less `1013`.
- If the stream feeding the socket loses continuity, every socket with a live subscription of any kind (not only `blockSubscribe`) is closed `1012 stream_gap_reseed_required`.

```json
{"jsonrpc":"2.0","id":1,"method":"blockSubscribe","params":[{"mentionsAccountOrProgram":"EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"},{"commitment":"confirmed","transactionDetails":"signatures","showRewards":false,"maxSupportedTransactionVersion":1}]}
```

### signatureSubscribe semantics

- You get one notification at the requested commitment. Then the server ends the subscription and frees its slot. The 1 credit stays charged.
- `signatureUnsubscribe` answers `true` before the notification, and `-32602 "Invalid subscription id."` after it: treat that as success.
- There is no early `receivedSignature` frame (`enableReceivedNotification: true` is refused).
- Subscribe **before** you send the transaction. If you subscribe after it may already have landed, or after a reconnect, also call `getSignatureStatuses` over RPC: a notification is not guaranteed for a signature that confirmed before the subscription existed.
- Bound the wait. If no notification arrives before the transaction's `lastValidBlockHeight` passes, check `getSignatureStatuses`. If it is not found, the transaction expired.

### Errors inside an open socket (JSON-RPC replies to your request)

Shape: `{"jsonrpc":"2.0","error":{"code":C,"message":"…","data":{…}?},"id":<your id>}`. Refusals that name a `data.reason` in the table below carry `data` = `{"reason":"…","retryable":bool,"retryAfterMs"?:n}`. The other errors carry no `data`.

| code | message (exact) | `data.reason` | When | What to do |
|---|---|---|---|---|
| -32005 | `rate limit exceeded` | `RATE_LIMITED` (retryable, `retryAfterMs`) | More than 500 subscribes/s per account past the 1,024 burst | Wait `retryAfterMs`, resend. Pace subscribes. |
| -32005 | `connection or subscription cap exceeded` | `SLOT_CAP_EXCEEDED` (retryable, no `retryAfterMs`) | The socket's cap (1,000) or the account's subscription cap (see Limits) is reached | Do not loop. Unsubscribe unused ids. At the socket cap, open another socket. At the account cap, upgrade. |
| -32005 | `overloaded or draining` | `LOAD_SHED` (retryable, `retryAfterMs` 1000) | Server shedding | Wait `retryAfterMs`, resend. |
| -32005 | `free tier limit for your network reached: ...` | `FREE_SUBNET_LIMITED` (retryable, `retryAfterMs`) | Free plan: your network's shared free budget is spent | Wait `retryAfterMs`, resend, or upgrade. |
| -32005 | `free tier at capacity on this node: ...` | `FREE_TIER_BUSY` (retryable, `retryAfterMs`) | Free plan: the shared free budget is spent | Wait `retryAfterMs`, resend, or upgrade. |
| -32005 | `credits for this account are still loading on this node; retry after Retry-After` | `CREDITS_PENDING` (retryable, `retryAfterMs` 1000) | The account's credits are still loading. The socket stays open. | Wait `retryAfterMs`, resend. |
| -32001 | `client ip address is not on this api key's allowlist; ...` | `IP_NOT_ALLOWED` (not retryable) | The key's allowlist changed after this socket opened and no longer holds the address it connected from | Add the address, or reconnect from a listed address. Do not resend unchanged. |
| -32005 | `upstream subscription acceptance timed out` | none | The upstream did not ack within 5 s (not charged) | Resend after 1–5 s with backoff. |
| -32005 | `upstream subscription unavailable, retry` | none | Upstream feed reconnecting (not charged) | Resend after 1–5 s with backoff. |
| -32005 | `synthesised subscription upstream is unavailable, retry` | none | Block feed not ready (not charged) | Resend after 1–5 s with backoff. |
| -32002 | `credits exhausted` | `CREDITS_EXHAUSTED` (not retryable, `retryAfterMs` 1000) | The account's remaining credits cannot cover the subscribe | Buy a plan or upgrade. |
| -32010 | `filter not in v1 coverage; request provisioning` | `PROGRAM_NOT_PROVISIONED` | `programSubscribe` owner outside coverage | Ask support to provision the program. Meanwhile use `logsSubscribe` mentions or the gRPC stream. |
| -32601 | `method not found` | none | Any method other than those listed (e.g. `getSlot`, `transactionSubscribe`) | Send RPC methods over HTTPS. Use the methods above for push. |
| -32601 | `blockSubscribe not enabled` | `METHOD_NOT_SERVED` | `blockSubscribe` is turned off | Use the gRPC stream or RPC `getBlock`. |
| -32601 | `voteSubscribe not served: Alpenglow removes vote transactions from blocks` | `METHOD_NOT_SERVED` | `voteSubscribe` | Mainnet blocks carry no votes; read slot status for finality. |
| -32600 | `invalid request: no method` | none | Frame has no `method`, or is not JSON (then `id` is `null`) | Fix the frame. |
| -32600 | `invalid request` | none | `method` is not a string | Fix the frame. |
| -32602 | `params must be a JSON array` | none | `params` not an array | Fix. |
| -32602 | `subscribe requires a params selector` | none | Missing pubkey, signature or filter | Fix. |
| -32602 | `subscribe takes at most 2 params` | none | More than 2 params, or any params on slot/root/slotsUpdates | Fix. |
| -32602 | `subscription config must use supported field types` | none | `params[1]` not an object, or a wrong type in `dataSlice` / `filters` | Fix. |
| -32602 | `invalid base58 address or signature` | none | Selector is not a 32-byte (64-byte for signatures) base58 string | Fix. |
| -32602 | `logs filter must be "all", "allWithVotes", or {"mentions":[one address]}` | none | Bad logs filter, or more than one mention | Use exactly one address per subscription. |
| -32602 | `encoding must be binary, base58, base64, jsonParsed or base64+zstd` | none | Bad account/program encoding | Fix. |
| -32602 | `commitment must be processed, confirmed, or finalized` | none | Bad commitment | Fix. |
| -32602 | `at most 4 filters` | none | More than 4 `programSubscribe` filters | Fix. |
| -32602 | `requested subscription option is not supported` | none | Unknown option, `withContext`, `sortResults`, `enableReceivedNotification:true`, or `dataSlice` with `jsonParsed` | Remove the option. |
| -32602 | `blockSubscribe ...`, one message per bad params array, filter, config, commitment, encoding, `transactionDetails`, `showRewards`, `maxSupportedTransactionVersion` or option | none | Bad block params | Fix as the message says; `confirmed` or `finalized` only. |
| -32602 | `Invalid subscription id.` | none | `signatureUnsubscribe` for an ended or unknown id | Ignore: it is already gone. |

`xUnsubscribe` for an id you do not hold (any method except signature) answers `{"result":false}`. `getVersion` answers the node's own version, as over HTTP: `{"solana-core":"<version>","feature-set":<number>,"carbium":"csocket"}`.

### Server close codes

Every close the server starts carries a code and a reason string. Close codes are read in `onclose` / `on("close")`.

| Code | Reason | Cause | What the client must do |
|---|---|---|---|
| 1013 | `slow_consumer` | Your outbound queue overflowed: more than 4,096 queued notifications or 64 MiB unread (8,192 frames or 8 MiB while a `blockSubscribe` or `priceSubscribe` is live), or more than 64 unread replies | Reconnect with backoff, resubscribe, re-read state. Then read faster, split over more sockets, narrow filters, or use `base64` / `signatures`. |
| 1013 | `delivery_overload_retry` | Server ordered-delivery capacity was exhausted. The socket is closed rather than delivering out of order. | Reconnect with jittered backoff (≥ 1 s), resubscribe, re-read state. |
| 1013 | `credits_pending` | The byte meter could not debit while the account's credits are still loading. The bytes already sent are billed. | Reconnect after about 1 s and resubscribe; if a subscribe answers `CREDITS_PENDING`, wait `retryAfterMs` and resend. |
| 1001 | `no_pong` | No pong for more than 300 s | Reconnect, resubscribe. Make sure pings are answered and the event loop is not blocked. |
| 1001 | `idle_timeout` | No inbound frame of any kind for 900 s | Reconnect, resubscribe. |
| 1001 | `server_shutdown` | Planned shutdown | Reconnect with jitter, resubscribe, re-read state. |
| 1012 | `draining` | Server restart or redeploy | Reconnect after 250–1000 ms jitter, resubscribe, re-read state. |
| 1012 | `stream_gap_reseed_required` | The upstream feed lost continuity. Your subscriptions are gone and anything in the gap is lost. | Reconnect, resubscribe, and **re-read all derived state over RPC** before trusting new notifications. |
| 1008 | `credits_exhausted` | The per-byte meter could not debit the account | Reconnect once after about 5 s. If the subscribes answer `-32002`, stop and buy a plan or upgrade; if `CREDITS_PENDING`, wait `retryAfterMs` and resend. |
| 1008 | `key_revoked` | The socket's key was revoked, rotated or deleted, or its account was deleted (the socket closes within about 2 s) | Stop. Reconnect only with a live key. |
| 1008 | `key_suspended` | The socket's key or its account was suspended | Stop. A reconnect is refused with the reason (see Key states (`references/cross-plane.md`)): renew, or contact support. |
| 1008 | `key_banned` | The socket's key or its account was disabled | Stop and contact support. |
| 1000 | (empty) | Echo of your own close | Nothing. |
| 1006 | (no close frame) | Network drop, a frame you sent over 65,536 bytes, a server write stalled over 10 s, or a refused handshake seen from a browser or the Node global WebSocket | Reconnect with exponential backoff (0.5 s doubling to 30 s, with jitter). |

### Quick start

Node 22+ global `WebSocket` (no headers possible, so use the query carrier):

```js
const ws = new WebSocket("wss://services.carbium.sh/?api-key=" + process.env.CARBIUM_KEY);
ws.onopen = () => ws.send(JSON.stringify({ jsonrpc: "2.0", id: 1, method: "slotSubscribe" }));
ws.onmessage = (e) => {
  const m = JSON.parse(e.data);
  if (m.id === 1) return m.error ? console.error(m.error) : console.log("sub id", m.result);
  if (m.method === "slotNotification") console.log(m.params.result.slot);
};
ws.onclose = (e) => console.log("closed", e.code, e.reason); // see the close-code table
```

Browser (headers cannot be set; the key rides the subprotocol, not the URL):

```js
const ws = new WebSocket("wss://services.carbium.sh", ["api-key." + key]);
```

`@solana/web3.js` v1: set `wsEndpoint` explicitly.

```js
import { Connection, PublicKey } from "@solana/web3.js";
const KEY = process.env.CARBIUM_KEY?.trim();
if (/[^!-~]/.test(KEY ?? "")) throw new Error("CARBIUM_KEY holds a character no key has"); // fetch would print the key
const conn = new Connection("https://services.carbium.sh", {
  httpHeaders: { "x-api-key": KEY }, // a header keeps the key out of URLs and logs
  wsEndpoint: "wss://services.carbium.sh/?api-key=" + KEY, // web3.js cannot set WebSocket headers
  commitment: "confirmed",
});
const id = conn.onAccountChange(new PublicKey("SysvarC1ock11111111111111111111111111111111"), (acc, ctx) => console.log(ctx.slot, acc.lamports), { commitment: "confirmed", encoding: "base64" });
// later: await conn.removeAccountChangeListener(id);
```

`@solana/kit`:

```js
import { createSolanaRpcSubscriptions } from "@solana/kit";
const subs = createSolanaRpcSubscriptions("wss://services.carbium.sh/?api-key=" + process.env.CARBIUM_KEY);
const abort = new AbortController();
const slots = await subs.slotNotifications().subscribe({ abortSignal: abort.signal });
for await (const n of slots) console.log(n.slot); // the loop throws when the socket drops: re-create the subscription
```

### Robust client (Node, `npm i ws@8.23.4`)

It reconnects with backoff, resubscribes and handles every close code and refusal above.


```js
// carbium-ws.mjs: a reconnecting subscription client for wss://services.carbium.sh
// Node 18+, `npm i ws@8.23.4`.
import WebSocket from "ws";

const URL = "wss://services.carbium.sh";
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const RETRY_REASONS = new Set(["RATE_LIMITED", "LOAD_SHED", "FREE_SUBNET_LIMITED", "FREE_TIER_BUSY", "CREDITS_PENDING"]); // -32005 with these reasons: wait data.retryAfterMs, resend

export class CarbiumWS {
  constructor(key, { onReseed = () => {}, onFatal = (e) => console.error("fatal:", e.message) } = {}) {
    this.key = key;
    this.onReseed = onReseed; // after a reconnect: notifications sent while you were away are gone; re-read state over RPC
    this.onFatal = onFatal;   // bad key, key not enabled for websocket, credits exhausted
    this.rpcId = 0;
    this.pending = new Map();    // json-rpc id -> { resolve, reject }
    this.subs = new Map();       // local handle -> { method, params, cb, serverId }
    this.byServerId = new Map(); // server subscription id -> local handle
    this.nextHandle = 0;
    this.attempt = 0;
    this.stopped = false;
    this.reconnected = false;
    this.#open();
  }

  subscribe(method, params, cb) {
    const h = ++this.nextHandle;
    this.subs.set(h, { method, params, cb, serverId: undefined });
    if (this.ws.readyState === WebSocket.OPEN) this.#bind(h).catch((e) => this.subs.delete(h) && console.error(method, e.message));
    return h; // stable across reconnects; the server id is not
  }

  async unsubscribe(h) {
    const s = this.subs.get(h);
    this.subs.delete(h);
    if (!s || s.serverId === undefined) return;
    this.byServerId.delete(s.serverId);
    try {
      await this.#call(s.method.replace("Subscribe", "Unsubscribe"), [s.serverId]);
    } catch (e) {
      if (e.code !== -32602) throw e; // -32602 "Invalid subscription id.": already ended (signature) or never held
    }
  }

  close() {
    this.stopped = true;
    if (this.ws.readyState === WebSocket.OPEN) this.ws.close(1000); // a clean close frees the connection slot at once
    else this.ws.terminate();
  }

  #open() {
    const ws = (this.ws = new WebSocket(URL, { headers: { "x-api-key": this.key } }));
    let watchdog;
    const alive = () => {
      clearTimeout(watchdog);
      watchdog = setTimeout(() => ws.terminate(), 75_000); // the server pings every 30 s
    };

    // Refused before the upgrade (401/403/429). ws emits no 'close' after this event, so handle it here.
    ws.on("unexpected-response", (req, res) => {
      let body = "";
      res.on("data", (c) => (body += c));
      res.on("end", () => {
        req.destroy();
        const retryAfterMs = 1000 * Number(res.headers["retry-after"] ?? 1);
        if (res.statusCode === 401 || res.statusCode === 403) return this.#fatal(new Error(`handshake ${res.statusCode} ${body}`));
        this.reconnected = true;
        this.#retry(Math.max(retryAfterMs, this.#backoff())); // 429: rate, connection cap, draining
      });
    });
    ws.on("error", () => {}); // 'close' always follows
    ws.on("ping", alive);       // ws answers the pong itself
    ws.on("open", async () => {
      this.attempt = 0;
      alive();
      const handles = [...this.subs.keys()];
      for (let i = 0; i < handles.length; i += 32) {
        // at most 32 in flight; the account limit is 500 subscribes/s, burst 1024
        await Promise.all(handles.slice(i, i + 32).map((h) => this.#bind(h).catch((e) => console.error(e.message))));
      }
      if (this.reconnected) this.onReseed();
    });
    ws.on("message", (data) => {
      const m = JSON.parse(data);
      if (m.id != null && this.pending.has(m.id)) {
        const p = this.pending.get(m.id);
        this.pending.delete(m.id);
        return m.error ? p.reject(Object.assign(new Error(m.error.message), m.error)) : p.resolve(m.result);
      }
      if (!m.method || !m.params) return; // e.g. {"id":null,"error":...} for an unparsable frame
      const h = this.byServerId.get(m.params.subscription);
      const s = h && this.subs.get(h);
      if (!s) return;
      s.cb(m.params.result, m.method);
      if (m.method === "signatureNotification" && typeof m.params.result?.value === "object") {
        this.byServerId.delete(s.serverId); // final: the server ended it, do not unsubscribe
        this.subs.delete(h);
      }
    });
    ws.on("close", (code, reasonBuf) => {
      clearTimeout(watchdog);
      const reason = reasonBuf.toString();
      for (const p of this.pending.values()) p.reject(new Error(`socket closed ${code} ${reason}`));
      this.pending.clear();
      this.byServerId.clear();
      for (const s of this.subs.values()) s.serverId = undefined;
      if (this.stopped) return;
      // 1008 key_revoked / key_suspended / key_banned: the key is dead, so stop.
      if (code === 1008 && reason.startsWith("key_")) return this.#fatal(new Error(`socket closed ${code} ${reason}`));
      this.reconnected = true;
      // 1001 no_pong / idle_timeout, 1012 draining / stream_gap_reseed_required: reconnect soon.
      // 1013 slow_consumer / delivery_overload_retry, 1006 network: back off; 1013 credits_pending: about 1 s. 1008 credits_exhausted: one slow retry;
      // its subscribes answer -32002 if the balance is really empty, which stops the client.
      const delay = code === 1001 || code === 1012 ? 250 + Math.random() * 750 : code === 1008 ? 5000 : reason === "credits_pending" ? 1000 + Math.random() * 500 : this.#backoff();
      this.#retry(delay);
    });
  }

  #backoff() {
    const base = Math.min(30_000, 500 * 2 ** this.attempt++);
    return base / 2 + Math.random() * (base / 2);
  }

  #retry(ms) {
    setTimeout(() => !this.stopped && this.#open(), ms);
  }

  #fatal(e) {
    this.stopped = true;
    if (this.ws.readyState === WebSocket.OPEN) this.ws.close(1000);
    this.onFatal(e);
  }

  #call(method, params) {
    return new Promise((resolve, reject) => {
      if (this.ws.readyState !== WebSocket.OPEN) return reject(new Error("not connected"));
      const id = ++this.rpcId;
      this.pending.set(id, { resolve, reject });
      this.ws.send(JSON.stringify(params === undefined ? { jsonrpc: "2.0", id, method } : { jsonrpc: "2.0", id, method, params }));
    });
  }

  async #bind(h) {
    for (;;) {
      const s = this.subs.get(h);
      if (!s || s.serverId !== undefined) return;
      try {
        const id = await this.#call(s.method, s.params);
        if (!this.subs.has(h)) return void this.#call(s.method.replace("Subscribe", "Unsubscribe"), [id]).catch(() => {});
        s.serverId = id;
        this.byServerId.set(id, h);
        return;
      } catch (e) {
        if (e.code === undefined) return; // socket closed: the next 'open' rebinds
        const reason = e.data?.reason;
        if (e.code === -32005 && (RETRY_REASONS.has(reason) || reason === undefined)) {
          await sleep(e.data?.retryAfterMs ?? 1000); // reason undefined: upstream bind timed out or unavailable
          continue;
        }
        if (e.code === -32002) this.#fatal(e); // CREDITS_EXHAUSTED: buy a plan or upgrade
        throw e; // SLOT_CAP_EXCEEDED, -32602 bad params, -32601 not served, -32010 not covered: fix, do not resend
      }
    }
  }
}

// Usage
const c = new CarbiumWS(process.env.CARBIUM_KEY, {
  onReseed: () => console.log("reconnected: re-read state with getAccountInfo / getSignatureStatuses"),
});
c.subscribe("slotSubscribe", undefined, (r) => console.log("slot", r.slot));
c.subscribe("accountSubscribe", ["SysvarC1ock11111111111111111111111111111111", { encoding: "jsonParsed", commitment: "confirmed" }],
  (r) => console.log("clock", r.context.slot, r.value.data.parsed.info.unixTimestamp));
process.on("SIGINT", () => c.close());
```

Confirming a sent transaction with the client above (subscribe first, then send):

```js
function confirm(c, signature, commitment = "confirmed", ms = 90_000) {
  return new Promise((resolve, reject) => {
    const t = setTimeout(() => { c.unsubscribe(h).catch(() => {}); reject(new Error("no notification: check getSignatureStatuses")); }, ms);
    const h = c.subscribe("signatureSubscribe", [signature, { commitment }], (r) => {
      clearTimeout(t);
      r.value.err ? reject(Object.assign(new Error("transaction failed"), { err: r.value.err })) : resolve(r.context.slot);
    });
  });
}
```

