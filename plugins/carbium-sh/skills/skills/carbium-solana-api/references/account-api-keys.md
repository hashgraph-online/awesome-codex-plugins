## Account API keys (run the account by API)

Contents, with the line each part starts on in this file:

- Rules an agent must follow: line 14
- Access: line 23
- Calls: line 31
- A key's record: line 68
- Refusals: line 72
- If a key leaks: line 85

An account API key lets a script or an agent run the account on `https://carbium.sh` without a session: it creates and retires service keys, sets their policies, manages webhooks, reads usage and can add credits (Access, below). It starts with `c_acct_`, is shown once, costs no credits to call, and is refused on every plane of `services.carbium.sh`.

### Rules an agent must follow

1. Send `Authorization: Bearer <c_acct_ key>` on every call.
2. Start with `GET /v1/api-key`. It answers the key's own record (`access`, `scopes`, `expires_at`). Every answer to a live key also carries `x-api-key-expires`: an RFC 3339 time, or `never`. A 401 carries none.
3. A key cannot make, list or revoke account API keys. A person makes one on the dashboard's ACCOUNT page (Create API key), or a session with `POST /v1/account/api-keys` (Calls, below), for example `{"name": "ci-agent", "access": "full", "expires_in_days": 90, "ip_allow": []}`. Store its `raw_key`, shown once, and never print it. An agent that signed in with its wallet makes its automation's key this way and keeps the wallet out of it.
4. One key may make 600 calls in each 10-minute window; past that a call answers 429 with `Retry-After`, the seconds left in the window. An address that sends 20 wrong keys in 10 minutes (an IPv6 caller counts by its /56) gets 429 `too many wrong keys from this address` for the rest of that window, its right key included: never guess or cycle keys. An account holds 5 live account API keys, on every plan.
5. Store a service key's `raw_key` when you create or rotate it. A key cannot read it again: `POST /v1/keys/{id}/secret` takes a session.
6. Card checkout, the billing portal, renewals and removing a module answer 401 to any account API key; `POST /v1/billing/crypto-intent` answers 403 to a Read only key and to a Full control key that asks for a plan or module instead of credits. Do not retry them: tell the person.

### Access

| Access | What it may do |
|---|---|
| Full control (`"access": "full"`) | every scope: `keys:read`, `keys:write`, `webhooks:read`, `webhooks:write`, `usage:read`, `account:read`, `modules:write`; and add credits in USDC or USDT |
| Read only (`"access": "read"`) | the four `:read` scopes |
| Never (a session only) | buy or upgrade a plan or a paid module; pay by card; the billing portal; cancel or resume a renewal; remove a module; make, list or revoke account API keys; link a wallet, log out or delete the account; read a service key's stored value; invoice documents |

### Calls

| Call | Needs | Request | Answer |
|---|---|---|---|
| `GET /v1/keys` | `keys:read` | none | your service keys, oldest first, revoked ones included: key_id, prefix, name, tier, scope, status, per_method_caps, max_connections, max_inflight, ip_allow, status_reason, created_at, rotated_at, revoked_at. Never a key's value |
| `POST /v1/keys` | `keys:write` | {name, scope}, both optional: name up to 48 characters, scope a list of rpc, ws, grpc, quote and das (rpc, ws, grpc and das when left out; quote needs the Quote module) | {key_id, prefix, raw_key, name}: the key's value, shown here once and mailed to the account's email address when it has one. 409 at your plan's count of service keys, or for quote without the module |
| `POST /v1/keys/{id}/rotate` | `keys:write` | none | {prefix, raw_key}: a new value for the same key, mailed like a new key's; the old one is refused at once |
| `POST /v1/keys/{id}/revoke` | `keys:write` | none | {applied}: true the first time, false on a repeat; every door refuses the key at once, and the first revoke mails a notice |
| `DELETE /v1/keys/{id}` | `keys:write` | none | {deleted}: the key is gone from the list, and a live one is refused at every door; a repeat is 404 |
| `POST /v1/keys/{id}/name` | `keys:write` | {name}: up to 48 characters, "" clears it | {name} |
| `PATCH /v1/keys/{id}/scope` | `keys:write` | {scope}: the whole new list of planes (rpc, ws, grpc, quote, das), at least one; a plane left out is removed | {key_id, scope}; the doors follow within a second |
| `PATCH /v1/keys/{id}/caps` | `keys:write` | {per_method_caps}: the whole new list of {method_class, rps_ceiling (0 or left out: no ceiling), allow (true when left out)}; [] clears every cap. method_class is o1_cached, bounded_read, bounded_slot, write_send, compute, bounded_disk, range, scan, gpa or das (the 10 DAS methods together); each group's methods are listed in /skill/account.md | the stored list; the doors follow at once |
| `PATCH /v1/keys/{id}/allowlist` | `keys:write` | {ip_allow}: the whole new list of IPv4 or IPv6 addresses and CIDRs, 16 at most; [] admits any address | {key_id, ip_allow}; a call from any other address is 403 at the door |
| `PATCH /v1/keys/{id}/limits` | `keys:write` | {max_connections, max_inflight}: 0 to 10,000 each; 0 or left out is the plan's own number, and both are replaced together | {max_connections, max_inflight}; stored on the key, not enforced: the doors apply the account's plan caps |
| `GET /v1/usage` | `usage:read` | none; ?from= and ?to= as YYYY-MM-DD, given together, both days included (the last 7 days when left out; over 90 days is 400), ?key_id=, ?group=key | [{utc_day, method, method_class, call_count, credits_charged}], oldest day first; with group=key each row also carries its key_id (null for calls made before a key was rotated, or by a key since deleted). A key_id that is not yours is 404, and an answer of more than 50,000 rows is 400: narrow the range or name a key. Answers are kept 15 s |
| `GET /v1/keys/usage` | `usage:read` | none | {period_start, period_end, account_credits, keys: [{key_id, credits, calls}]}: this calendar month (UTC) per service key, revoked ones included. Calls made before a key was rotated, or by a key since deleted, count in account_credits only; account_credits is null when the read failed |
| `GET /v1/keys/load` | `usage:read` | none | [{key_id, rps_current, class_rps}]: calls a second over 20 s, up to 6 s ago, for each live key, in all and per method class |
| `GET /v1/usage/hourly` | `usage:read` | none; ?from= and ?to= as RFC 3339 times, given together (the last 24 hours when left out; over 7 days is 400), ?key_id= | [{hour, key_id, method_class, calls, credits_charged, errors, resp_bytes}], kept 90 days; the newest hour can be two hours behind. Answers are kept 60 s |
| `GET /v1/usage/latency` | `usage:read` | none; the same ?from=, ?to= and ?key_id= | [{hour, key_id, method_class, calls, p50_ms, p95_ms, p99_ms}]: milliseconds with up to 3 decimals, kept 90 days. Answers are kept 60 s |
| `GET /v1/usage/quote` | `usage:read` | none; the same ?from=, ?to=, ?key_id= and ?group=key as GET /v1/usage | {hours_span, hours_known, unknown: [{from, to}], lines: [{method, upstream, calls, failed, refused, failed_by, refused_by, credits_charged, resp_bytes, p50_ms, p99_ms}], peak, plan, month}: one line per kind of quote, swap, prices and health call; upstream cquote_usd is a quote in USD, swap_gasless a gasless swap, cq1 the old GET quote path, prices_stream the price stream (prices: opens; wsStreamBytes: bytes sent, credits also in WebSocket usage), "" a call stopped before a route. failed is answered but not ok, refused stopped at the door, never both; refusals are counted on a method's "" line (refused null elsewhere), refused_by by reason ({"rate": 3}). failed_by counts failed calls by reason ({"lamports_short": 19}): the code or why error.data gave (where why is pair_unknown and direct_why is below_floor or dust_probe, that direct_why), a word for the error code when it gave none, temporary for any 5xx answer (retry). Calls from before reasons were kept have none, so it can sum to less than failed. With group=key there is one line per day, service key and kind of call, with utc_day and key_id (null: a key rotated or deleted since). p50_ms, p99_ms: ms over answered calls, else null. quote, swap and prices share the plan's rate: peak {rps, at, tried_rps, by_method} is the account's busiest second or null; plan {name, rps}. month {used, limit, added_left, resets_at, applies_from} counts this calendar month's quote and prices calls (UTC, all keys, swap calls never) against the plan's number: past it quotes run at 10 a second until resets_at, on the free plan they stop, and new swap calls with them, for each needs a quote; limit null is no number, added_left the added quotes left, used after the number and kept from month to month, applies_from the day a number begins, null once it holds. unknown lists the hours not counted yet; a number is never 0 for not known. A key_id that is not yours is 404. Answers are kept 60 s; with group=key each call reads afresh |
| `GET /v1/account` | `account:read` | none | {account_id, email, wallet, status, created_at, tier, term, payments}: the plan and its term, and the last 24 payments |
| `GET /v1/balance` | `account:read` | none | {granted, used, remaining, runway_secs}, in credits; runway_secs is how long the remaining credits last at the last 24 hours' use, in seconds, null with no use in 24 hours or when the use could not be read |
| `GET /v1/invoices` | `account:read` | none | [{period_start, period_end, granted, used, current}]: credits per month, the running month first |
| `GET /v1/payments` | `account:read` | none | your payments, newest first, 1,000 at most: id, amount_minor, currency, status, method, tier or module and plan, months, credits (true for a credits block, which has no months), quotes (the quotes a quotes block added, no months either), credits_granted, reference, paid_at |
| `GET /v1/modules` | `account:read` | none | every module with its plans and what the account holds of it |
| `GET /v1/billing/crypto-intent/{id}` | `account:read` | none | one on-chain payment of yours and its status: open, paid, held or expired |
| `POST /v1/modules/{module}` | `modules:write` | {plan}, or {} for the cheapest: a plan with no price (a priced one is 400 "plan '<name>' must be purchased") | the module as the account now holds it; 409 "module not available yet", 429 past the change limit |
| `GET /v1/api-key` | any key | none | the calling key's own record |
| `GET /v1/account/api-keys/{id}/activity` | a session, or that key | none; ?limit= (50, at most 200), ?before= (a Unix-ms time) | [{ts, action, request_id, detail}]: what the key changed, newest first; another key's id is 404 |
| `POST /v1/account/api-keys` | a session only | {name, access, expires_in_days, ip_allow}: name 1 to 48 characters and access "full" or "read", both required; expires_in_days 30, 90 or 365 (null or left out: no expiry); ip_allow up to 16 addresses or CIDRs (left out: any address) | the new key's record with its raw_key, this once; 409 at 5 live keys, 403 while the account is not active |
| `GET /v1/account/api-keys` | a session only | none | the live keys' records, newest first |
| `DELETE /v1/account/api-keys/{id}` | a session only | none | {api_key_id, revoked}; a repeat answers the same |

The webhook calls (`webhooks:read` lists and reads webhooks and their delivery logs, `webhooks:write` does the rest) are in Webhooks (`references/webhooks.md`); adding credits with a Full control key is under Adding credits, above.

Times in the usage reads are UTC.

### A key's record

`{"api_key_id": 12, "name": "ci-agent", "prefix": "c_acct_AbCd", "access": "full", "scopes": ["keys:read", "keys:write", …], "ip_allow": [], "created_at": "2026-11-18T15:10:00Z", "expires_at": "2027-02-16T15:10:00Z", "last_used_at": null}`. `expires_at` is `null` for a key with no expiry. The create answer adds `raw_key`.

### Refusals

| HTTP | Message | What to do |
|---|---|---|
| 401 | `authentication required` | The key is unknown, revoked or expired, or the call is closed to account API keys. |
| 403 | `this key is read only` | Use a Full control key. |
| 403 | `this key may not be used from this address` | Call from an address on the key's list. |
| 403 | `account is not active` | The account is suspended, banned or closed. The person sees the dashboard or contacts support. |
| 409 | `account API key limit reached (5)` | On create: revoke a key first. |
| 429 | | Rule 4: wait `Retry-After` seconds, then send it again. |
| 429 | `too many wrong keys from this address` | Rule 4: wait for the window to end. |
| 429 | `too many key changes` | More than 120 service-key changes of the account in 10 minutes (webhooks: `too many webhook changes`). Wait, then send it again. |

### If a key leaks

The person revokes it on the ACCOUNT page; its next call answers 401. Until then its holder can do what its access allows (Full control: make, rotate or revoke service keys and spend credits through them, re-point or delete webhooks), never the Never row, and cannot read a signing secret or a webhook's Authorization header in use. `GET /v1/account/api-keys/{id}/activity` lists every change the key made.

