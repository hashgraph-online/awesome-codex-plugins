## Carbon Stream (Yellowstone gRPC)

Contents, with the line each part starts on in this file:

- Endpoint and auth: line 22
- Who can stream, and how many streams: line 38
- The Subscribe request: rules an agent must follow: line 56
- Filters served: line 72
- What data exists: coverage: line 91
- Fields that are refused: line 109
- from_slot replay: line 119
- Keepalive: ping and pong: line 129
- Billing (credits): line 137
- Errors and what to do: line 152
- Unary helpers: line 202
- Reading frames in JS (v8): line 216
- Robust client (Node 20.18+, `@triton-one/yellowstone-grpc` v8): line 225
- grpcurl (debugging only): line 312

A Yellowstone/Dragon's Mouth compatible Geyser gRPC stream of slots, accounts, transactions, transaction statuses, blocks, block metadata and entries. Filtering happens on the server. Every stream passes the same key, rate and credit checks as RPC: one key, one domain, TLS on port 9443.

### Endpoint and auth

| Item | Value |
|---|---|
| Endpoint (URL-style clients: `@triton-one/yellowstone-grpc`, tonic, `yellowstone-grpc-client`) | `https://services.carbium.sh:9443` |
| Endpoint (host:port clients: grpcurl, raw grpc-js) | `services.carbium.sh:9443`, TLS |
| Service / method | `geyser.Geyser/Subscribe` (bidirectional stream) |
| Auth, form 1 | gRPC metadata `x-token: <FULL_KEY>` |
| Auth, form 2 | gRPC metadata `authorization: Bearer <FULL_KEY>` |
| Not accepted on the stream | `x-api-key`, `?api-key=`, or the key in the path. Those carriers only work for RPC and WebSocket |
| Key scope | `grpc` (Keys page > SCOPE, or `PATCH /v1/keys/{id}/scope` with the full list, e.g. `{"scope": ["rpc", "ws", "grpc", "das"]}`). Keys made on FREE lack it: add it after upgrading. |
| Response metadata | `x-subscription-id`: 32 hex chars, unique per Subscribe. Log it. |
| Server reflection | Not served (`UNIMPLEMENTED`). grpcurl needs the `.proto` files. |
| Compression | Server frames are sent uncompressed and metered as sent. Compressed requests (gzip, zstd) are accepted on `Subscribe` only. Send the unary helpers uncompressed. |
| Health (keyless) | `grpc.health.v1.Health/Check` answers `SERVING` with no key. Use it only as a liveness probe. |

### Who can stream, and how many streams

| Limit | Value |
|---|---|
| `Subscribe` allowed | DEV, BUSINESS and PRO. FREE is refused `PERMISSION_DENIED`. |
| Concurrent streams per account (all keys of the account combined; one `Subscribe` = one stream) | 0 / 5 / 25 / 100 concurrent streams (FREE / DEV / BUSINESS / PRO) |
| Of those, heavy streams per account (the shapes below; 0 = not on the plan) | 0 / 0 / 1 / 2 (FREE / DEV / BUSINESS / PRO) |
| Subscribe attempts per account | 500/s, burst 1024, on every plan |
| Unary helpers (`GetSlot` and the others below) | 5 / 30 / 100 / 500 req/s (FREE / DEV / BUSINESS / PRO) |

A Subscribe counts as heavy if it has any of the following:
- a `blocks` filter
- an `entry` filter
- a transaction firehose: `vote` or `failed` set, with no `account_include`, `account_required` or `signature`
- an `accounts` filter that names an `owner` and no `account`

Every other shape is light, resumed (`fromSlot`) or not: it opens on every paying plan and counts against no heavy limit.

### The Subscribe request: rules an agent must follow

1. Put everything in the first request message. The filters, `commitment`, `accounts_data_slice` and `from_slot` in that first message fix the stream for its whole life.
   - `@triton-one/yellowstone-grpc` v5 and later (N-API): `client.subscribe(request)`, or `client.subscribe()` and then `stream.write(request)` once.
   - v1 to v4 (grpc-js): `client.subscribe()` and then `stream.write(request)` once.
   - The stream opens before the request is read. Send it at once: a stream with no request for 10 s is closed.
2. Filters cannot change mid-stream: a later request that changes them is silently ignored, with no error frame. To change filters, open a new Subscribe, then close the old one. A later `from_slot` gets `INVALID_ARGUMENT` `from_slot is only supported on the initial subscribe request`.
3. The only later message applied is a ping (`ping: { id }`); filters or commitment sent with it are ignored (see Keepalive).
4. With the TypeScript client, every map and list must be present (`accounts, slots, transactions, transactionsStatus, blocks, blocksMeta, entry, accountsDataSlice, blockFooter`). Empty maps are not sent on the wire. `blockFooter` must stay `{}`.
5. Filter keys are names you choose. Each update's `filters` array lists the keys it matched.
6. A request that names nothing (no filter, no ping, no `from_slot`) is not your first request yet: v8 and later send one at `client.subscribe()`, and the stream waits for the `stream.write(request)` that names the filters, within the 10 s. A stream that ends with only an empty request is refused `PERMISSION_DENIED` `filter not in v1 coverage; request provisioning`.
7. Keep each request under 4 MiB. That is the server's default decode limit.
8. Set the client's max receive size to at least 64 MiB. Block and transaction frames can be several MiB, and the grpc-js default of 4 MiB fails on them.
   - v5 and later: `{ grpcMaxDecodingMessageSize: 64 * 1024 * 1024 }`
   - v1 to v4: `{ "grpc.max_receive_message_length": 64 * 1024 * 1024 }`

### Filters served

`commitment` is one subscription-level field: `PROCESSED = 0`, `CONFIRMED = 1`, `FINALIZED = 2`. Unset means processed. Every filter is served at the commitment you set; only `fromSlot` replay is limited to processed.

| Filter (TS key) | Fields that work | Subscribe credits | Heavy? |
|---|---|---|---|
| `slots` | `filterByCommitment`, `interslotUpdates` | 1 | no |
| `accounts` with `account: [pubkeys]` | `account`, `filters` (`memcmp` {offset, bytes / base58 / base64}, `datasize`, `tokenAccountState`, `lamports` {eq / ne / lt / gt}), `nonemptyTxnSignature`, top-level `accountsDataSlice` | 1 | no |
| `accounts` with `owner: [programs]` (no `account`) | `owner` plus the same `filters`. Every owner must be in the list of programs below. | 10 | yes |
| `accounts` with both `account` and `owner` | ANDed, so it narrows the account list. The owner coverage check is skipped. | 10 | no |
| `transactions`, narrowed | `accountInclude` (any of; to follow token payments to a wallet, add its token accounts), `accountRequired` (all of), `accountExclude`, `vote`, `failed`, or a single `signature` | 1 | no |
| `transactions` firehose | `vote` and/or `failed` set with no include, required or signature: `{vote:false, failed:false}` = all successful transactions; `{failed:true}` = failed; `{vote:true}` delivers nothing: no vote transactions are carried | 10 | yes |
| `transactionsStatus` | same shape as `transactions`, with an account or a signature named; each frame carries only status (slot, signature, isVote, index, err) | 1 | no |
| `blocksMeta` | `{}` | 10 | no |
| `blocks` | `accountInclude`, `includeTransactions`. A block frame carries only the transactions of the 9 on-chain liquidity programs listed below. `accounts` and `entries` arrive empty. | 10 | yes |
| `entry` | `{}`. Very high volume. | 10 | yes |

A bare transaction filter with nothing set (`{}`, or every field empty) is refused. Name at least one account, a signature, or set `vote`/`failed`.

### What data exists: coverage

A filter returns only what the feed carries.

- **Transactions are complete.** The feed carries every transaction, successful and failed. Any narrowed `transactions` or `transactionsStatus` filter sees all matching transactions on any account, including wallets and programs that are not in the list below.
- **Owner-scoped account streams** (`owner` without `account`) are accepted for the programs in [stream-programs.txt](https://carbium.sh/stream-programs.txt), one program a line, its id and then its name where we know it: System, Stake, SPL Token and Token-2022, the DEXes, and nearly every program in use on mainnet. A filter that names any other owner is refused `PERMISSION_DENIED` `filter not in v1 coverage; request provisioning` before any charge. Ask support to add one.
- Not in the list: the Vote program `Vote111111111111111111111111111111111111111`, the program loaders (`BPFLoaderUpgradeab1e11111111111111111111111` and the older ones), and a few programs that write megabytes a second: `EtrnLzgbS7nMMy5fbD42kXiUzGg8XQzJ972Xtk1cjWih`, `phDEVv4w6BcfkLrLNeXr8HhhgQxnxziVGXpGPcaadMf`, `GPPnw16FoEXZyfWb1oUtU7YWidSByfmdw1RZ48BQw5S3`, `HFn8GnPADiny6XqUoWE8uRPPxb29ikn4yTuPa9MF2fWJ`, `GpraCzoKRwVb3WfucGxCStTftB42qkoSJtpRLxshFoGF`.
- One program is carried in part: Meteora DLMM `LBUZKhRxPF3XUpBCjp4YzTKgLccjZhTSDM9YuVaPwxo`, only its 904-byte accounts (the pairs, LbPair).
- **Account-list streams** (`account: [...]`) are admitted for any pubkey, and deliver writes to the accounts the feed carries:
  - every account owned by a program in the list: wallets (the System Program owns them, so an update carries the SOL balance as `lamports`), stake accounts, token accounts, pools
  - Vote accounts holding more than 1,000,000 SOL
  - the six sysvars: `SysvarC1ock…`, `SysvarEpochSchedu1e…`, `SysvarRent…`, `SysvarS1otHashes…`, `SysvarS1otHistory…`, `SysvarStakeHistory…`

  Any other account (a smaller vote account, a Meteora DLMM position or bin array, an account of a program that is not in the list) is admitted, then stays silent.
- An owner filter on the System Program is every wallet that a transaction touches, about 2,000 updates a second. To follow some wallets, name them in `account`.
- **No startup snapshot.** An account stream sends only writes made after it opens. Load the current state with RPC `getMultipleAccounts` (up to 100 keys per call on DEV and BUSINESS, 300 on PRO; see Point reads in the RPC section (`references/rpc.md`)) first. Then apply stream updates, keeping the highest `(slot, writeVersion)` per pubkey.
- **Blocks are program-scoped.** A `blocks` frame carries only the transactions that touch these programs: `675kPX9M…`, `CAMMCzo5…`, `CPMMoo8L…`, `whirLbMi…`, `LBUZKhRx…`, `Eo7WjKq6…`, `cpamdpZC…`, `pAMMBay6…`, `PhoeNiXZ…`. `executedTransactionCount` still states the full block count. For full blocks, use RPC `getBlock` with `maxSupportedTransactionVersion: 1`.

### Fields that are refused

These fields are refused before any charge with `PERMISSION_DENIED` `token_accounts, cuckoo filters and block_footer are not supported: remove the field`:
- `transactions[*].tokenAccounts` and `transactionsStatus[*].tokenAccounts`
- any cuckoo filter (`accounts[*].cuckooAccountsFilter`, `transactions[*].cuckooAccountInclude`, `blocks[*].cuckooAccountInclude`)
- a non-empty `blockFooter`
- `entry[*].includeUpdateParent` (the message does not name this field)

Do not use the client's `CompressedAccountFilterSet` (v5 and later), because it emits a cuckoo filter. Send explicit `account` lists instead.

### from_slot replay

- Replay works only on the first request, only at processed commitment (`commitment` unset or `PROCESSED`). Asking at confirmed or finalized is refused `PERMISSION_DENIED` `from_slot replay is available only at processed commitment`.
- The retained window is bounded by bytes, not by a slot count, so its length in slots changes with traffic. Before replaying, call the unary `SubscribeReplayInfo` (`client.subscribeReplayInfo()` → `{ firstAvailable }`) and use `fromSlot >= firstAvailable`.
- A `fromSlot` below the floor ends the stream with `OUT_OF_RANGE` `gap: re-seed required`, and keeps its subscribe charge (see Billing).
- Replay can start one slot before `fromSlot`, and it overlaps whatever you already have. Dedupe on transaction `(slot, signature)` and account `(pubkey, slot, writeVersion)`.
- A `fromSlot` Subscribe is classed by its filters, like any other, and counts against the resume limit in the limits table.
- The v5 client's auto reconnect (fourth constructor argument) resubscribes with `fromSlot`. It works for light filters on every paying plan. A refusal that carries a retry-after is held that long, so the client retries every 2 s, silently, until admitted, then backfills. A heavy filter on a plan with no heavy streams is refused for good: turn the option off, reconnect yourself and re-seed over RPC.
- `uint64` values are decimal strings in the JS client: `fromSlot: "454966788"`.

### Keepalive: ping and pong

- The server sends an `update.ping` frame on every stream every 15 s. Ignore it.
- The server also sends an HTTP/2 PING every 20 s and closes the connection if no answer comes within 10 s. Your HTTP/2 library answers it on its own; just keep reading the connection.
- Send your own ping every 10 s on the same stream: `stream.write({ ...EMPTY, ping: { id: 1 } })`. The server answers with `update.pong` `{ id }`. A ping that carries `fromSlot` ends the stream with `INVALID_ARGUMENT`.
- The unary `Ping(count)` RPC costs 1 credit per call. Prefer in-stream pings.
- Do not flood writes: the control queue holds 8 messages, and a ping that finds it full ends the stream with `cfan control backlog full`.

### Billing (credits)

The subscribe charge depends on the heaviest filter in the request:

| Subscribe class | Shapes | Credits |
|---|---|---|
| slot | `slots` only; `transactions`/`transactionsStatus` with only `signature` | 1 |
| account | `accounts` with an `account` list (no owner); `transactions`/`transactionsStatus` with `accountInclude` or `accountRequired` | 1 |
| program | any `accounts` filter with `owner`; `blocksMeta`; `entry`; `blocks`; a transaction firehose | 10 |

- **Subscribe charge:** taken once at admission. A stream that delivers no data frame (nothing, or only pings and pongs) books 0 credits: the charge is refunded and its ping bytes are not billed. A `fromSlot` gap probe is the exception and keeps the charge. A refused Subscribe (auth, filter, field, tier, cap) is never charged.
- **Egress:** 20 credits per MiB (1,048,576 bytes) of frames your client actually reads, counted as the protobuf bytes of each `SubscribeUpdate`, server pings and pongs included on a stream that delivers data. It is billed every second. Formula: `credits = floor(bytes × 20 / 1,048,576)`. Example: 10 MiB/s sustained ≈ 200 credits/s ≈ 720,000 credits/hour.
- **Unary helpers:** 1 credit per call.
- **Out of credits:** see the error table.

### Errors and what to do

How the clients surface a status:
- **grpc-js clients** (`@triton-one/yellowstone-grpc` v1 to v4): the numeric `code`, `details` and `metadata` (`retry-after`) are on the error.
- **N-API client (v5 and later):**
  - A refused key (unknown or disabled, no gRPC scope, outside its IP allowlist) makes `await client.subscribe()` throw: `message` = `failed to open subscribe stream`, `code` = `GenericFailure`.
  - Every other refusal (plan, filter, limits, credits) and every mid-stream error comes on the `error` event with `message` `subscribe stream receive failed`. Handle both.
  - In both cases, `err.cause.message` reads `gRPC status: code: '<status text>', message: "<message>"`. Map the status text: `The request does not have valid authentication credentials` = UNAUTHENTICATED, `The caller does not have permission to execute the specified operation` = PERMISSION_DENIED, `Some resource has been exhausted` = RESOURCE_EXHAUSTED, `The service is currently unavailable` = UNAVAILABLE, `Operation was attempted past the valid range` = OUT_OF_RANGE, `Client specified an invalid argument` = INVALID_ARGUMENT, `Internal error` = INTERNAL.
  - It hides `retry-after`: use the table's value. The server holds a refusal that has a retry-after for that long before answering, so an immediate retry is paced for you. Refusals without one answer at once.

| gRPC status (code) | Message (exact) | When | retry-after | Agent action |
|---|---|---|---|---|
| UNAUTHENTICATED (16) | `unknown api key` | no key, wrong key, key in the wrong carrier, prefix only, rotated key | 2 | Stop. Send the full key as `x-token` or `authorization: Bearer`. |
| UNAUTHENTICATED (16) | `api key is not enabled for grpc` | key lacks the grpc scope | 2 | Stop. Add the `grpc` scope (Key scope above), then reconnect. |
| UNAUTHENTICATED (16) | `api key suspended: the plan term ended; renew on the dashboard` | plan term ended | 2 | Stop: the account moves to Free within about a minute, and Free has no stream. Renew on the dashboard. |
| UNAUTHENTICATED (16) | `api key suspended; contact support` / `api key revoked` / `api key disabled; contact support` / `session expired` | key state, at Subscribe or mid-stream: an open stream ends within about 2 s of a revoke, rotate (reads `api key revoked`), suspend or ban | 2 | Stop. Mint a new key, contact support, or refresh the session. |
| PERMISSION_DENIED (7) | `streaming is not included in this tier; upgrade the plan` | FREE account | none | Stop. Upgrade to DEV, BUSINESS or PRO. |
| PERMISSION_DENIED (7) | `heavy streams are not included in this plan; upgrade to BUSINESS` | a heavy Subscribe on a plan with no heavy streams | none | Stop. Use a non-heavy shape (an `account` list instead of `owner`, a narrowed transaction filter instead of the firehose, `blocksMeta` instead of `blocks`), or upgrade. |
| PERMISSION_DENIED (7) | `filter not in v1 coverage; request provisioning` | owner not in the covered list; bare or empty transaction filter; empty request | none | Stop. Fix the filter (narrow it, or use a covered owner) or request provisioning. |
| PERMISSION_DENIED (7) | `accounts filter names no account and no owner: firehose shape, not sold in v1` | `accounts` filter with no `account` and no `owner` | none | Stop. Name accounts or a covered owner. |
| PERMISSION_DENIED (7) | `token_accounts, cuckoo filters and block_footer are not supported: remove the field` | refused field present | none | Stop. Remove the field. |
| PERMISSION_DENIED (7) | `from_slot replay is available only at processed commitment` | `fromSlot` with confirmed or finalized | none | Stop. Use processed, or drop `fromSlot`. |
| PERMISSION_DENIED (7) | `client ip address is not on this api key's allowlist; add it on the dashboard or with PATCH /v1/keys/{id}/allowlist` | the key has an IP allowlist and the caller's address is not on it (Subscribe and the unary helpers) | none | Stop. Call from a listed address, or add this one. |
| INVALID_ARGUMENT (3) | `empty subscribe request stream` | stream half-closed before the first request | none | Fix the client: send the request. |
| DEADLINE_EXCEEDED (4) | `no subscribe request within 10 s` | stream opened and no request sent | none | Fix the client: send the request with the open or right after it. |
| INVALID_ARGUMENT (3) | `from_slot is only supported on the initial subscribe request` | `fromSlot` in a later write | none | Reconnect with `fromSlot` in the first request. |
| RESOURCE_EXHAUSTED (8) | `rate limit exceeded` | more than 500 Subscribes/s per account, or unary calls above the tier rate | ≥1 (from the limiter) | Wait the retry-after, then back off exponentially. |
| RESOURCE_EXHAUSTED (8) | `max subscription limit exceeded` | account already holds its plan's concurrent streams: 0 / 5 / 25 / 100 concurrent streams (FREE / DEV / BUSINESS / PRO) | 2 | Close idle streams, merge filters into fewer Subscribes, or upgrade. Retry only after a stream closes. |
| RESOURCE_EXHAUSTED (8) | `overloaded` | the heavy stream slots are taken for the moment | 2 | Retry with backoff from 2 s to 30 s, or switch to a non-heavy shape (see the heavy-plan row). |
| RESOURCE_EXHAUSTED (8) | `this account holds its share of the heavy stream slots; close one of its heavy streams first` | the account already holds its plan's number of heavy streams | 2 | Close one of the account's heavy streams, or use a non-heavy shape. Retry only after one closes. |
| RESOURCE_EXHAUSTED (8) | `too many streams are resuming from a past slot; retry shortly` | many streams are resuming (`fromSlot`) at this moment | 2 | Retry with backoff from 2 s, or open a plain Subscribe and re-seed over RPC. |
| RESOURCE_EXHAUSTED (8) | `credits exhausted` | the account's remaining credits cannot cover the Subscribe | 1 | Stop: buy a plan or upgrade. Do not loop. |
| RESOURCE_EXHAUSTED (8) | `credits for this account are still loading on this node; retry after Retry-After` | the account's credits are not loaded on this server yet, at Subscribe or a unary call | 1 | Wait the retry-after, then retry. Not charged; do not buy anything. |
| UNAVAILABLE (14) | `credits for this account are still loading on this node; retry after Retry-After` | an open stream the server cannot bill yet, though the account has credits; the bytes already sent are billed | 1 | Resubscribe after the retry-after. Do not buy anything. |
| RESOURCE_EXHAUSTED (8) | `consumer_credits_exhausted: stream egress budget spent; buy a plan or upgrade` | balance hit 0 mid-stream | 2 | Stop: buy a plan or upgrade. |
| RESOURCE_EXHAUSTED (8) | `consumer_lagged: your stream fell behind the ring; reduce filters or read faster` (+ metadata `x-egress-bps`) | client read too slowly | 2 | Reconnect after 2 s. Read faster: hand frames to a queue and never block the `data` handler. Or narrow the filters. |
| RESOURCE_EXHAUSTED (8) | `cfan control backlog full` | a ping arrived while the server's control queue was full; the stream ends | none | Reconnect. Ping no more than every 10 s and do not flood writes. |
| (stall cut) CANCELLED (1) `Call cancelled` in grpc-js; INTERNAL `Unexpected EOF decoding stream.` in v8 | (client-side text) | the client took no frame for 10 s, so the server closed the stream | none | Same as `consumer_lagged`: reconnect after 2 s and fix the slow reader. |
| OUT_OF_RANGE (11) | `gap: re-seed required` | `fromSlot` below the retained floor, or the upstream feed had a gap or source cutover | none | Reload state over RPC, then resubscribe with no `fromSlot` (or with `fromSlot >= firstAvailable`). |
| UNAVAILABLE (14) | `server shutting down, reconnect` | server restart or deploy; open streams drain within 10 s | 2 | Reconnect with backoff from 2 s. With processed commitment, resume with `fromSlot` = last seen slot. |
| UNAVAILABLE (14) | `cfan downstream unavailable` | upstream feed not reachable at open (subscribe charge refunded) | none | Retry with jittered backoff from 2 s to 30 s. |
| UNAVAILABLE (14) | `stream closed with updates undelivered, reconnect` | stream closed while frames were still queued | none | Reconnect. The tail was not delivered and not billed, so re-seed if you need it. |
| UNAVAILABLE (14) | `warm start: filling` | upstream feed just restarted | none | Retry after 2 s or more. |
| UNAVAILABLE (14) (HTTP 503 at the edge) | (empty or edge text) | stream backend down between restarts | none | Retry with jittered backoff. |
| OK / clean end | — | the server ended the stream | — | Reconnect after 1 s or more. Treat it as a possible gap. |
| UNIMPLEMENTED (12) | — | method not served (reflection, `SubscribeDeshred`) | none | Stop. Use `Subscribe` and the unary helpers below. |
| INVALID_ARGUMENT (3) | `invalid commitment N` | unary call with a commitment other than 0, 1 or 2 | none | Fix the request. |

Refusals are checked in this order: key (its state, the GRPC scope, then its IP allowlist), then filter shape, then the subscribe rate, then the FREE bar, then for a heavy shape the plan's bar, the account's heavy number and the heavy stream slots, then for a resume the resume limit, then the stream cap, then credits. A FREE key with a bad filter therefore sees the filter error first.

### Unary helpers

Same endpoint and metadata, 1 credit per call, rate as in the limits table.

| RPC (JS v8 method) | Returns (sample) |
|---|---|
| `GetSlot` (`getSlot(commitment)`) | `{ slot: "454966888" }` |
| `GetBlockHeight` (`getBlockHeight(commitment)`) | `{ blockHeight: "433004140" }` |
| `GetLatestBlockhash` (`getLatestBlockhash(commitment)`) | `{ slot, blockhash, lastValidBlockHeight }` |
| `IsBlockhashValid` (`isBlockhashValid(hash, commitment)`) | `{ slot, valid: true }` |
| `GetVersion` (`getVersion()`) | JSON string with the server, proto and Solana versions |
| `Ping` (`ping(count)`) | `{ count }` |
| `SubscribeReplayInfo` (`subscribeReplayInfo()`) | `{ firstAvailable: "454966574" }` (the replay floor) |

### Reading frames in JS (v8)

- Each update has a `filters: string[]` field and exactly one payload field: `slot`, `account`, `transaction`, `transactionStatus`, `block`, `blockMeta`, `entry`, `ping` or `pong`.
- `uint64` values are decimal strings. Use `BigInt(...)` for arithmetic.
- Pubkeys, signatures and account data are `Uint8Array` or Buffer. Get base58 with `getBase58Decoder().decode(bytes)` from `@solana/kit`.
- `update.slot.status` values: `0` PROCESSED, `1` CONFIRMED, `2` FINALIZED, `3` FIRST_SHRED_RECEIVED, `4` COMPLETED, `5` CREATED_BANK, `6` DEAD (`SlotStatus` enum).
- `update.account.account`: `{ pubkey, lamports, owner, executable, rentEpoch, data, writeVersion, txnSignature }`, plus `update.account.slot`.
- `update.transaction.transaction`: `{ signature, isVote, transaction, meta, index }`. `meta.err` is set on failed transactions. Every transaction version is carried, and the stream has no `maxSupportedTransactionVersion` parameter.

### Robust client (Node 20.18+, `@triton-one/yellowstone-grpc` v8)

```js
// In a project of its own, since @carbium/sdk goes with version 10: npm i @triton-one/yellowstone-grpc@8.0.0 @solana/kit@8.7.0
import Client, { CommitmentLevel } from "@triton-one/yellowstone-grpc";
import { getBase58Decoder } from "@solana/kit";

const ENDPOINT = "https://services.carbium.sh:9443";
const KEY = process.env.CARBIUM_KEY?.trim();      // full key, never the c_serv_xxxx prefix
if (/[^!-~]/.test(KEY ?? "")) throw new Error("CARBIUM_KEY holds a character no key has"); // grpc-js (v1 to v4) would print the key
const b58 = getBase58Decoder();

// Every map and list must be present (the TS type requires it); empty ones are not sent on the wire.
const EMPTY = { accounts: {}, slots: {}, transactions: {}, transactionsStatus: {}, blocks: {},
                blocksMeta: {}, entry: {}, accountsDataSlice: [], blockFooter: {} };

const REQUEST = {
  ...EMPTY,
  commitment: CommitmentLevel.CONFIRMED,
  slots: { s: { filterByCommitment: true } },
  transactions: { dex: { vote: false, failed: false, accountExclude: [], accountRequired: [],
    accountInclude: ["675kPX9MHTjS2zt1qfr1NYHuzeLXfQM9H24wFSUt1Mp8"] } },
};

// Pull "<status text>" and "<message>" out of either client generation.
const STATUS = { "valid authentication credentials": "UNAUTHENTICATED", "does not have permission": "PERMISSION_DENIED",
  "resource has been exhausted": "RESOURCE_EXHAUSTED", "currently unavailable": "UNAVAILABLE",
  "past the valid range": "OUT_OF_RANGE", "invalid argument": "INVALID_ARGUMENT", "not implemented": "UNIMPLEMENTED",
  "was cancelled": "CANCELLED", "Internal error": "INTERNAL", "data loss": "DATA_LOSS", "Deadline expired": "DEADLINE_EXCEEDED" };
const NUM = { 1: "CANCELLED", 3: "INVALID_ARGUMENT", 4: "DEADLINE_EXCEEDED", 7: "PERMISSION_DENIED", 8: "RESOURCE_EXHAUSTED",
  11: "OUT_OF_RANGE", 12: "UNIMPLEMENTED", 13: "INTERNAL", 14: "UNAVAILABLE", 15: "DATA_LOSS", 16: "UNAUTHENTICATED" };
function grpcError(e) {
  if (typeof e?.code === "number") return { code: NUM[e.code] ?? String(e.code), msg: e.details ?? "" };
  const text = String(e?.cause?.message ?? e?.message ?? e);
  const code = Object.entries(STATUS).find(([k]) => text.includes(k))?.[1] ?? "UNKNOWN";
  return { code, msg: (text.match(/message: "(.*)"$/) ?? [])[1] ?? text };
}

// What to do with a terminal status. "stop" = fix the request, key or plan; do not retry.
function decide({ code, msg }) {
  if (code === "UNAUTHENTICATED" || code === "PERMISSION_DENIED" || code === "INVALID_ARGUMENT" || code === "UNIMPLEMENTED") return "stop";
  if (code === "OUT_OF_RANGE") return "reseed";                        // gap: re-seed required
  if (msg.startsWith("consumer_credits_exhausted") || msg === "credits exhausted") return "stop"; // buy a plan or upgrade first
  return "retry";                                                     // rate, overloaded, lag, credits loading, restart, transport
}

let backoffMs = 2000;                                                 // the server's retry-after is 1-2 s; start at 2 s
let lastSlot = 0n;

async function runOnce() {
  const client = new Client(ENDPOINT, KEY, { grpcMaxDecodingMessageSize: 64 * 1024 * 1024 });
  await client.connect();
  const stream = await client.subscribe(REQUEST);                    // a refused key throws here; other refusals end the stream
  const pinger = setInterval(() => stream.write({ ...EMPTY, ping: { id: 1 } }), 10_000);
  return new Promise((resolve) => {
    const done = (how) => { clearInterval(pinger); stream.destroy(); resolve(how); };
    stream.on("data", (u) => {
      backoffMs = 2000;                                               // healthy again
      if (u.ping || u.pong) return;                                   // server ping every 15 s; pong answers ours
      if (u.slot) lastSlot = BigInt(u.slot.slot);
      if (u.transaction) {
        const t = u.transaction.transaction;
        console.log("tx", u.transaction.slot, b58.decode(t.signature), t.meta?.err ? "failed" : "ok");
      }
    });
    stream.on("error", (e) => done(grpcError(e)));
    stream.on("end", () => done({ code: "OK", msg: "server ended the stream" }));
  });
}

for (;;) {
  let how;
  try { how = await runOnce(); } catch (e) { how = grpcError(e); }
  const action = decide(how);
  console.error(new Date().toISOString(), how.code, how.msg, "->", action);
  if (action === "stop") process.exit(1);
  if (action === "reseed") { /* reload state over RPC (getMultipleAccounts / getSignaturesForAddress) before resuming */ }
  await new Promise((r) => setTimeout(r, backoffMs + Math.random() * 1000));
  backoffMs = Math.min(backoffMs * 2, 30_000);
}
```

Notes on the client:
- **grpc-js client (v1 to v4):** omit `blockFooter` from the request; open it as in rule 1, set rule 8's receive size, read errors as under Errors.
- **Resuming without loss at processed commitment:** on reconnect, call `subscribeReplayInfo()`. If `lastSlot >= BigInt(firstAvailable)`, set `fromSlot: String(lastSlot)` in the request and dedupe the overlap. Otherwise re-seed over RPC.
  - An answer with no `firstAvailable` means nothing is retained to replay: re-seed over RPC at once and subscribe with no `fromSlot`.

### grpcurl (debugging only)

There is no reflection, so pass the proto files from the `rpcpool/yellowstone-grpc` repo (`yellowstone-grpc-proto/proto/geyser.proto` and `solana-storage.proto`):

```bash
grpcurl -import-path ./proto -proto geyser.proto \
  -H "x-token: $CARBIUM_KEY" \
  -d '{"slots":{"s":{}}}' \
  services.carbium.sh:9443 geyser.Geyser/Subscribe
```

