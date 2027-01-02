## Cross-plane: key states, credits, limits, retry

Contents, with the line each part starts on in this file:

- Key states (all `-32001`; `error.data.reason` names the state): line 10
- Credits: line 29
- Rate limits: line 36
- One retry and backoff policy (all planes): line 52

### Key states (all `-32001`; `error.data.reason` names the state)

| Message (exact) | HTTP (RPC/quote) | WS handshake | gRPC status | reason | What to do |
|---|---|---|---|---|---|
| `unknown api key` | 401 | 401 | UNAUTHENTICATED | `UNKNOWN_KEY` | Fix the carrier or send the whole key. A rotated key is unknown. Do not retry. |
| `api key suspended: the plan term ended; renew on the dashboard` | 401 | 401 | UNAUTHENTICATED | `KEY_SUSPENDED` (+`status_reason:"term_ended"`) | Rare: a key issued after a paid term ended, before the account moved to Free. Renew on the dashboard; once the account is on Free, its keys work at Free limits. |
| `api key suspended; contact support` | 401 | 401 | UNAUTHENTICATED | `KEY_SUSPENDED` | Stop and contact support. |
| `api key revoked` | 401 | 401 | UNAUTHENTICATED | `KEY_REVOKED` | The key was revoked or deleted. Stop and issue a new key. |
| `api key disabled; contact support` | 401 | 401 | UNAUTHENTICATED | `KEY_BANNED` | Stop and contact support. |
| `api key is not enabled for rpc` / `websocket` / `grpc` / `quote` / `das` | 401 | **403** (websocket) | UNAUTHENTICATED | `SCOPE_RPC_MISSING` / `SCOPE_WS_MISSING` / `SCOPE_GRPC_MISSING` / `SCOPE_QUOTE_MISSING` / `SCOPE_DAS_MISSING` | Add the scope to the key on the dashboard. |
| `client ip address is not on this api key's allowlist; add it on the dashboard or with PATCH /v1/keys/{id}/allowlist` | **403** | **403** | PERMISSION_DENIED | `IP_NOT_ALLOWED` | Call from a listed address, or add this one (IP allowlist, above). |
| `session expired` | 401 | 401 | UNAUTHENTICATED | `EXPIRED_SESSION` | Dashboard session tokens only: sign in again. |

A key that is revoked, rotated, suspended or banned, or whose account is deleted, also ends its open connections within about 2 s: WebSocket close `1008 key_revoked`, `key_suspended` or `key_banned`; a Carbon Stream ends UNAUTHENTICATED with the message above (`api key revoked` for a rotated key).

Scopes are per key (Keys, above); the 10 DAS methods need `das`. Quote-plane verbs need only `quote`, are never batched, and also need the account's quote module (403 `-32050`).

RPC body shape: `{"jsonrpc":"2.0","id":<your id>,"error":{"code":-32001,"message":"unknown api key","data":{"reason":"UNKNOWN_KEY","retryable":false}}}`. `error.data.retryable` is true exactly for a 429. A reply to an admitted call carries `x-request-id`; quote it to support. The WS handshake refusal body is `{"error":{"message":"..."}}`, not JSON-RPC.

### Credits

- `402`, `-32002`, `"credits exhausted"`, reason `CREDITS_EXHAUSTED`, `retryable:false`, `Retry-After: 1`: the remaining credits cannot cover the call. On WS the handshake does not check credits: a subscribe answers `-32002`, and a socket whose streamed bytes cannot be paid closes **1008 `credits_exhausted`**. On gRPC: `RESOURCE_EXHAUSTED` `credits exhausted` (`consumer_credits_exhausted` on an open stream). Do not retry (after a 1008 close, reconnect once after about 5 s): buy or upgrade a plan, or add credits to a running one (Adding credits, above; a Quote plan adds none). Near the end of a balance a 402 can come while the last credits are reserved elsewhere; they return within minutes.
- `429`, `-32005`, `"credits for this account are still loading on this node; retry after Retry-After"`, reason `CREDITS_PENDING`, `retryable:true`, `Retry-After: 1`, `retry-after-ms: 1000`: the credits have not reached this node yet (common on a new account's first calls). Not a 402: wait and send it again. WS: a subscribe reply `-32005` with `data.retryAfterMs` 1000, the socket stays open; gRPC: `RESOURCE_EXHAUSTED` with that message and `retry-after: 1`. A live stream can end on it too: WS close `1013 credits_pending`, gRPC `UNAVAILABLE` with that message and `retry-after: 1`; reconnect and re-subscribe after the wait. Bytes already sent are billed.
- Refused calls cost 0 credits, except a getTransactionsForAddress walk refused after it made upstream calls, which bills those calls, and a failed preflight send, which keeps its 1 credit.
- What spends credits: on RPC 1 credit per call, except the methods in the Credits table under Method catalogue in RPC (`references/rpc.md`); on WebSocket and the stream a charge per subscription plus 20 per MiB delivered (Billing in WebSocket (`references/websocket.md`) and stream (`references/carbon-stream.md`)). Quote plane calls (`quote`, `swap`, `prices`, `health`) cost 0 credits: they count against the quote plan and are answered even when the credits are spent, as is any call that costs 0 credits. The live price stream, `priceSubscribe`, is the exception: free to open, 20 credits per MiB sent.

### Rate limits

Rates are per account (all its keys share one bucket), in cells per second; every method's cells and the plan rates are in the RPC method catalogue (`references/rpc.md`). On RPC and the quote plane, a call over its plan rate that fits within 1 s waits and is served, and a call short of a concurrency slot waits up to 3 s for one; only then comes the 429. WebSocket and gRPC refuse at once. A 429 has `-32005` and `CREDITS_PENDING` (Credits, above) or one of these (each message's start; branch on the reason, never the text):

| message | `error.data.reason` |
|---|---|
| `rate limit exceeded` | `RATE_LIMITED` |
| `this month's quotes of your plan are used up: …` (a paid quote plan, `quote` and `prices` only) | `QUOTES_SPENT` |
| `heavy-class rate limit exceeded` | `HEAVY_CLASS_LIMITED` |
| `blocking-slot capacity exceeded: <pool> pool`, a lane at capacity (`scan-index lane …`, `DAS lane …`, `quote lane …`, `free quote plan at capacity: …`) or `one getSignaturesForAddress at a time …` | `SLOT_CAP_EXCEEDED` |
| `overloaded` | `LOAD_SHED` |
| `free tier limit for your network reached: …` (free keys from one network share one budget; free plan and free quote plan) | `FREE_SUBNET_LIMITED` |
| `free tier at capacity on this node: …` (all free traffic shares one budget; free plan and free quote plan) | `FREE_TIER_BUSY` |

The one 429 with another code is `-32010` `scan index temporarily unavailable, retry` (`CHOT_INDEX_UNAVAILABLE`). On RPC and the quote plane a 429 carries `Retry-After` in whole seconds and, when refused at admission, the exact `retry-after-ms`: read it when present (a browser can read only `Retry-After`). gRPC: `RESOURCE_EXHAUSTED` with `retry-after` metadata in seconds. A WS handshake: 429 with `Retry-After`, also for `connection or subscription cap exceeded` and `overloaded or draining`.

### One retry and backoff policy (all planes)

Backoff means: wait the larger of the server's hint (`retry-after-ms`, else `Retry-After` × 1000) and `250 ms × 2^(attempt−1)` capped at 4 s, plus 0 to 250 ms of random jitter. Never cut a server hint to 4 s. Stop after 4 attempts unless the row says otherwise.

| Error class | Where | Retry? | How | When to stop |
|---|---|---|---|---|
| 400 / -32600 / -32602 (malformed, bad params, batch refused, body over 50 KB with HTTP 413) | RPC, quote, swap, prices | No | Fix the request. | Immediately. |
| 401 / -32001, 403 / -32001 `IP_NOT_ALLOWED`, WS 401/403, gRPC UNAUTHENTICATED | all | No | Fix or renew the key, add the scope, or call from an allowed address. | Immediately. |
| 403 / -32050 `module not enabled for this account` | quote, swap, prices, health | No | Add the quote module: `POST https://carbium.sh/v1/modules/quote` `{"plan": "free"}` (a session or a Full control key), or MODULES. | Immediately. |
| 402 / -32002, WS subscribe `-32002`, gRPC RESOURCE_EXHAUSTED `credits exhausted` / `consumer_credits_exhausted` | RPC, WS, gRPC | No | Buy a plan or upgrade. | Immediately. |
| 402 / -32002 `FREE_QUOTES_SPENT` | `quote`, `prices` | No | The free quote plan's quotes of this month are used up: wait for the 1st, 00:00 UTC, or take a quote plan. Credits do not help. | Immediately. |
| 429 / -32005 (every reason in Rate limits), gRPC RESOURCE_EXHAUSTED (rate, or credits loading) | all | Yes | Back off, honouring `retry-after-ms`. Lower concurrency (quote: at most 8 in flight per key). | 4 attempts, then lower your request rate. |
| 503 / -32011 and other 503s (breaker, upstream down, `cooling down`, `stale`) | RPC, quote, swap, prices | Yes | Back off, honouring `Retry-After`. | 4 attempts. |
| Network error or timeout, no response | all | Yes | Back off. | 4 attempts. A `sendTransaction` with no response may have landed: check the signature status before sending again. |

Codes of one plane only, with their retry rules, are in that plane's part: RPC (`-32601`, `-32010`, 504) in RPC (`references/rpc.md`); Quote and router codes and failures after a send in Quote and router (`references/quote-and-swap.md`); close codes (`1008 credits_exhausted` and `1013 credits_pending` too) in WebSocket (`references/websocket.md`); gRPC statuses in stream (`references/carbon-stream.md`).
