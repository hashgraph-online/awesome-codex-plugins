## RPC (JSON-RPC 2.0 over HTTPS)

Contents, with the line each part starts on in this file:

- Wire rules (follow all of them): line 23
- How to read any answer (decision order): line 42
- Method catalogue: line 50
- Not served, refused or absent: line 91
- Priority fees: getPriorityFeeEstimate, qn_estimatePriorityFees: line 103
- Scans: getProgramAccounts, getTokenAccountsByOwner, getTokenAccountsByDelegate, getTokenLargestAccounts: line 110
- getSupply and getLargestAccounts: line 148
- Point reads: getAccountInfo, getMultipleAccounts: line 156
- History: getTransaction, getBlock, getSignaturesForAddress, getTransactionsForAddress: line 162
- Commitment and minContextSlot: line 190
- Batching: line 195
- Sending and simulating: line 202
- Limits: line 212
- Error playbook: line 227
- JavaScript clients: line 294

Endpoint: `POST https://services.carbium.sh` (port 443). One request is one JSON object, or a JSON array of up to 100 objects for a batch. Every answer is JSON-RPC 2.0, and `id` echoes yours.

### Wire rules (follow all of them)

| Rule | Value | If broken |
|---|---|---|
| HTTP method | `POST` only. `GET`/`HEAD /livez` is the keyless health check (bodiless 204). `OPTIONS` is the CORS preflight (204). `GET /cq1/quote` is the old quote path: use the `quote` method (Quote and router (`references/quote-and-swap.md`)). Any other non-POST gets a bodiless 404. | 404 (no body) |
| Credential | The full raw key (`c_serv_...`). Carriers, in read order: `x-api-key` header, `authorization: Bearer <key>`, first path segment `https://services.carbium.sh/<key>`, query `?api-key=` / `?api_key=` / `?apiKey=`, then `x-token` header. No key: `quote`, `swap`, `prices`, `health`, `getHealth`, `getVersion`, `getSlot`, `getBlockHeight`, `getEpochInfo`, `getLatestBlockhash`, `isBlockhashValid`, `getGenesisHash` only, 30 calls a minute per IP address (IPv6: per /56) in all, then 429 `PUBLIC_LIMITED`; batch calls each count, a batch over 30 gets 401 `KEY_REQUIRED`. | 401 `-32001` |
| Body size | at most 50 KB (1 KB = 1,024 bytes) | HTTP 413, `-32600` `request body exceeds the byte cap` |
| Key order | `"method"` must come BEFORE `"params"` in each request object, and must sit within the first 1,024 bytes of the object. A single `"method"` key per object. | HTTP 400 `-32600` `params before method` / `method beyond position cap` / `duplicate method key` |
| `params` | A JSON array (positional), as agave expects. The exceptions take an object: `getPriorityFeeEstimate` and `qn_estimatePriorityFees` (or a one-element array holding it), the ten DAS methods (`getAsset` also takes `["<id>"]`), and `quote`, `swap` and `prices`. | 200 `-32602` `invalid params` |
| Batch | 1 to 100 elements. An empty array `[]` is malformed. | 400 `-32600` `batch exceeds the cardinality cap` / `malformed json-rpc body` |
| Compression | Send `accept-encoding: gzip` (or `zstd`). Bodies of 1,400 bytes or more come back compressed. Node `fetch` decodes gzip by itself. | (none) |
| Connection | Reuse one keep-alive connection, and close it once it has rested for 110 s, as `keep-alive: timeout=110` on every HTTP/1.1 answer says. Node `fetch` does so by itself. An `https.Agent` needs both `keepAlive: true` and `timeout: 120_000`. | A call sent just as a connection ends, after 120 s of rest on port 443 and 600 s on port 2053, gets `ECONNRESET` |
| CORS (browser) | Allowed request headers: `content-type, x-api-key, x-token, authorization, solana-client`. Readable response headers: `x-request-id, retry-after` only. A browser cannot read `retry-after-ms`. | (none) |

Response headers to use:
- `x-request-id`: present on every admitted call. Quote it when you report a problem.
- `retry-after` (whole seconds) and `retry-after-ms` (exact ms) on refusals that waiting can fix. Prefer `retry-after-ms`.
- `cache-control: public, max-age=31536000, s-maxage=31536000, immutable` on finalized `getBlock`/`getTransaction`/`getBlockTime` answers. Those results never change, so cache them yourself.

### How to read any answer (decision order)

1. A non-200 HTTP status means the API refused the call or the upstream failed. Act on the status and `error.code` (playbook below).
2. HTTP 200 with `error` is a method-level answer from the validator, the API's index or an API policy.
3. `error.data.reason` is UPPER_SNAKE on API refusals, lower case on quote refusals. With `error.data.retryable: true`, waiting can change the answer. With `false`, it cannot: fix the request or stop.
4. Seven codes collide with agave's numbering (`-32001`, `-32002`, `-32004`, `-32005`, `-32010`, `-32011`, `-32012`). Tell them apart by HTTP status and `data.reason`, never by the code alone.
5. Refusals and error answers cost 0 credits, with two exceptions: a `getTransactionsForAddress` walk refused after it made upstream calls bills those calls (see History), and a `sendTransaction` whose preflight simulation failed keeps its 1 credit. Every admitted call spends rate cells, including one that errors.

### Method catalogue

Cells are the admission charge against your rate bucket; credits are the billing charge. Req/s = the plan's cells per second for the method's rate class ÷ the method's cells, not rounded; the table shows the result. Rates are per ACCOUNT: all of an account's keys share one bucket per class.

| Methods | Cells per call | FREE | DEV | BUSINESS | PRO (req/s per account) |
|---|---|---|---|---|---|
| getHealth getVersion getSlot getBlockHeight getEpochInfo getBalance getLatestBlockhash getEpochSchedule getFeeForMessage getFirstAvailableBlock getGenesisHash getAgGenesisCert getHighestSnapshotSlot getIdentity getInflationGovernor getInflationRate getMaxRetransmitSlot getMaxShredInsertSlot getMinimumBalanceForRentExemption getSlotLeader getStakeMinimumDelegation getTransactionCount isBlockhashValid minimumLedgerSlot getBlockCommitment | 1 | 5 | 30 | 100 | 500 |
| getBlockProduction getBlockTime getLeaderSchedule getRecentPerformanceSamples getRecentPrioritizationFees getSignatureStatuses getSlotLeaders getPriorityFeeEstimate qn_estimatePriorityFees | 5 | 1 | 6 | 20 | 100 |
| getVoteAccounts getInflationReward | 50 | 0.1 | 0.6 | 2 | 10 |
| getClusterNodes | 100 | 0.05 | 0.3 | 1 | 5 |
| getAccountInfo getMultipleAccounts getTokenAccountBalance getTokenSupply | 10 | 0.5 | 15 | 50 | 400 |
| getBlocks getBlocksWithLimit | 50 | 0.5 | 3 | 5 | 20 |
| getTransaction getTransactionsForAddress | 50 | 0.24 | 1.2 | 5 | 25 |
| getSignaturesForAddress | 50 | 0.24 | 25 | 100 | 500 |
| getBlock | 250 | 0.048 | 0.24 | 1 | 5 |
| sendTransaction `skipPreflight: true` | 20 | 0.25 | 1.5 | 5 | 25 |
| sendTransaction with preflight | 70 | 0.071 | 0.428 | 1.4 | 7.1 |
| simulateTransaction | 50 | 0.5 | 1.2 | 1.5 | 5 |
| getProgramAccounts (a program marked `index` in /scan-programs.txt) | 500 | 0.004 | 10 | 50 | 100 |
| getProgramAccounts (a program marked `validator` there) | 500 | 0.004 | 0.03 | 0.074 | 0.3 |
| getTokenAccountsByOwner getTokenAccountsByDelegate getTokenLargestAccounts | 200 | 0.01 | 25 | 125 | 250 |
| getLargestAccounts getSupply | 200 | 0.005 | 0.005 | 100 | 250 |
| getAsset getAssets getAssetBatch getAssetsByOwner getAssetsByGroup getAssetsByCreator getAssetsByAuthority searchAssets getNftEditions getTokenAccounts | 1 | 3 | 15 | 75 | 150 |

The getSignaturesForAddress row is for a call the address index answers; a batch, or a page the index does not answer, runs at the getTransaction row's rate.

Cache age: up to 150 ms for getSlot, getBlockHeight, getLatestBlockhash, getEpochInfo, isBlockhashValid, getSlotLeader, getMaxRetransmitSlot, getMaxShredInsertSlot, getHighestSnapshotSlot, getTransactionCount, getFeeForMessage, getRecentPrioritizationFees, getVoteAccounts, getBlockProduction and getAgGenesisCert; up to 1 s for getVersion, getIdentity, getGenesisHash, getEpochSchedule, getInflationGovernor, getInflationRate, getMinimumBalanceForRentExemption, getStakeMinimumDelegation, getBlockCommitment, minimumLedgerSlot, getFirstAvailableBlock and getClusterNodes. getBalance and getHealth are read live on every call. The DAS and quote methods have their own files: DAS (`references/das.md`) and Quote and router (`references/quote-and-swap.md`).

Bursts: each class bucket holds max(1,024 cells, one second of the plan's rate), 32,000 cells for PRO account reads and 150 cells for the DAS methods on every plan. An empty bucket refills at the class's plan rate. On FREE the shared network budget (see Limits) can stop a burst before the bucket is empty.

Credits: 1 per call, except:

| Methods | Credits |
|---|---|
| getInflationReward, getBlock, getProgramAccounts, getTokenLargestAccounts, getSupply, getLargestAccounts | 10 |
| getMultipleAccounts | 1 per pubkey |
| getSignatureStatuses | 1 per call (up to 256 signatures); with `searchTransactionHistory: true`, 1 per signature |
| getTokenAccountsByOwner, getTokenAccountsByDelegate | 1 for up to 20 rows, then +1 per row (10,000 rows = 9,981) |
| getTransactionsForAddress | 1 for one descending page of signatures with no filter; any other call is a walk (see History) |
| quote, swap, prices, health | 0 (the quote plan meters them; only the live price stream, `priceSubscribe` on WebSocket, costs credits: free to open, 20 per MiB sent; see Quote and router (`references/quote-and-swap.md`)) |

### Not served, refused or absent

| Call | Answer | Agent action |
|---|---|---|
| `requestAirdrop` | 200 `-32601` `method not served`, reason `METHOD_NOT_SERVED` | Mainnet only, no faucet. Stop. |
| `getProgramAccountsV2` | 200 `-32601` `method not served` | Use `getProgramAccounts` with filters. There is no pagination cursor. |
| DAS proof and signature methods (`getAssetProof`, `getAssetProofBatch`, `getAssetProofs`, `getAssetSignatures`, `getSignaturesForAsset`) | 200 `-32601` `method not found`, reason `UNKNOWN_METHOD` | Not served: compressed NFTs are not indexed, so there is no proof or asset signature list to give. A final answer that costs nothing; do not retry or loop over them. |
| Compressed NFTs (Bubblegum) | absent from every DAS answer | Not indexed. No DAS method returns them; do not page looking for them. |
| Any unknown name | 200 `-32601` `method not found`, reason `UNKNOWN_METHOD` | Check the spelling. The answer is final and costs nothing, so retrying the same name never changes it. |
| `getLargestAccounts` with `filter: circulating\|nonCirculating` | 501 `-32004`, reason `UNSUPPORTED_SHAPE`, message begins `getLargestAccounts filter=circulating\|nonCirculating is not served` | Use the unfiltered form, or `getSupply` for the circulating and non-circulating totals. |
| Enhanced-transactions REST, Metis REST paths | absent | Read `getTransaction`, `getSignaturesForAddress` or `getTransactionsForAddress`. For push, use WSS, the gRPC stream or a webhook (see Webhooks (`references/webhooks.md`)). |

### Priority fees: getPriorityFeeEstimate, qn_estimatePriorityFees

Single requests only. Both answer in micro-lamports per compute unit, from what successful transactions paid in recent slots.
- `getPriorityFeeEstimate` (Helius shape). Params are `[{accountKeys?: string[] (≤128), transaction?: string, options?: {priorityLevel?: "Min"|"Low"|"Medium"|"High"|"VeryHigh"|"UnsafeMax", includeAllPriorityFeeLevels?: bool, recommended?: bool, lookbackSlots?: n (≤150), transactionEncoding?: "base58"|"base64"}}]`. It answers `{"priorityFeeEstimate":n,"priorityFeeLevels":{min,low,medium,high,veryHigh,unsafeMax}}` in micro-lamports per compute unit. The levels are the 0/25/50/75/95/100th percentiles of what successful transactions that write-locked the accounts paid per compute unit over the last `lookbackSlots` slots (150 by default). A transaction that set no price counts as 0. With no accounts, or for an account no recent transaction write-locked (a program id), they rank every transaction; with several accounts, each level is the highest of theirs. The default estimate is `medium`; `recommended: true` returns `medium`, at least 10,000.
- `qn_estimatePriorityFees` (QuickNode shape). Params are `{last_n_blocks?, account?, api_version?}`. It answers `{context:{slot}, per_compute_unit:{extreme,high,medium,low,percentiles{0,5,...,100}}, per_transaction:{...}, recommended}`, over the same prices: `low`, `medium`, `high` and `extreme` are the 25th, 50th, 75th and 90th percentiles, and `recommended` is `medium`, at least 10,000.
- When no recent fee data is ready (a few seconds after a restart), both answer 503 `-32011` at 0 credits: retry. Bad params get 400 `-32602` (the message says what to fix). In a batch they get 400 `-32602` `this method is not batchable`: send them alone.

### Scans: getProgramAccounts, getTokenAccountsByOwner, getTokenAccountsByDelegate, getTokenLargestAccounts

Rules:
- Send scans as single requests. In a batch they get 400 `-32600` `scan index method is not batchable; send it as a single request` (`SCAN_NOT_BATCHABLE`).
- In getProgramAccounts and the two token account scans, always set `encoding` to `base64`, `base64+zstd` or `jsonParsed`. With base58, any account over 128 bytes (every 165-byte token account, for example) gets 200 `-32600` `Encoded binary (base 58) data should be less than 128 bytes, please use Base64 encoding.`
- A getProgramAccounts or token account scan result holds at most 10,000 accounts. Over that, the answer is 200 `-32012` `result exceeds this tier's 10000-account cap. 10000 is the page ceiling, not the program's total ...`. Narrow with `dataSize`/`memcmp` filters (gPA) or a `mint` filter (token scans). `dataSlice` does not reduce the row count. There is no paging. A scan that runs out of time first answers 200 `-32012` `scan stopped at its time limit: ...`: nobody counted its accounts, so narrow it the same way.
- Program index lag: 429 `-32010` `scan index temporarily unavailable, retry`, reason `CHOT_INDEX_UNAVAILABLE`, `retryable: true`, `Retry-After` (no `retry-after-ms`). Back off (see the wrapper below) for at most 4 attempts, then surface the error.

Accepted config keys (on the first three, any other key is dropped silently, as agave does, but for `sortResults` on getProgramAccounts, below):

| Method | Config keys |
|---|---|
| getProgramAccounts `[programId, config]` | `commitment`, `encoding`, `dataSlice {offset, length}` (both integers, both required), `minContextSlot`, `filters`, `withContext` |
| getTokenAccountsByOwner/ByDelegate `[owner\|delegate, filter, config]` | `filter` = exactly one of `{"mint": <pubkey>}` or `{"programId": <pubkey>}`. Config keys: `commitment`, `encoding`, `dataSlice`, `minContextSlot`. The answer always carries `context`. |
| getTokenLargestAccounts `[mint, config?]` | Config key: `commitment` only (`processed`, `confirmed` or `finalized`); any other key gets 501 `-32004`. The exact top 20 token accounts of a mint with up to 80,000 of them, ranked after every one is read, as agave ranks (amount, then address, descending; empty accounts fill a short list). A bigger mint may still answer; otherwise it gets a final 200 `-32012`, as an unknown mint does: page the holders with `getTokenAccounts`. A read past 3 s also answers `-32012`; a retry may succeed. |

Filters (gPA): at most 4 entries in total, at most one `{"dataSize": n}`, and any number of `{"memcmp": {"offset": n, "bytes": "<string>", "encoding"?: "base58"|"base64"}}`. `bytes` must decode to 128 bytes or fewer, and the default encoding is base58.

| Request | Answer |
|---|---|
| 5+ filters, bad offset, undecodable or over-128-byte `bytes`, malformed `dataSlice` | 200 `-32602` `invalid params` |
| `sortResults` (any value, null included) | 501 `-32004` `sortResults is not served for getProgramAccounts; omit it`, data `{"reason":"UNSUPPORTED_SHAPE","field":"sortResults","served":[]}` |
| `commitment` other than processed/confirmed/finalized | 501 `-32004` `commitment 'root' is not served for getProgramAccounts; use processed, confirmed or finalized`, data includes `"value":"root","served":[...]` |
| `encoding` binary/json | 501 `-32004` naming the served set `base58, base64, base64+zstd, jsonParsed` |
| `jsonParsed` together with `dataSlice` | 501 `-32004`, served `base58, base64, base64+zstd` |
| memcmp `bytes` as a number array, a second `dataSize`, any other filter type, memcmp keys other than offset/bytes/encoding | 501 `-32004` `filters '<what>' is not served for getProgramAccounts; use one dataSize or memcmp with base58 or base64 string bytes` |
| Token scan with no usable mint/programId | 200 `-32010` `program not provisioned for scan; contact support to request provisioning for this program`, reason `CLASSIC_SPL_SCAN` |

How to read the 501 answer: `error.data.field` names what to change, `error.data.served` lists the accepted values (`[]` means remove the field), and `error.data.value` is what you sent. Fix the request and resend once. Never retry it unchanged.

`withContext: true` returns `{context:{slot, apiVersion}, value:[{pubkey, account}]}`. Without it, the answer is a bare array.

Programs: every one in [scan-programs.txt](https://carbium.sh/scan-programs.txt), one a line: its id, who answers it, then its name where we know it. `index` is our own index, at your plan's full scan rate; `validator` is the validator, at the low rate of its own row in the rate table. Filter SPL Token and Token-2022 by a 32-byte `memcmp` of the owner at offset 32, of the mint at offset 0, or both, and add any other filter beside them. `dataSize: 165` is optional there: it leaves out the Token-2022 accounts that carry extensions.

Any other program gets 200 `-32010` `program not provisioned for scan; contact support to request provisioning for this program`, reason `PROGRAM_NOT_PROVISIONED`, at no credits. Do not retry; contact support to add the program.

Token scans are billed by rows (see the Credits table under Method catalogue). The extra is taken before the body is sent. If the account cannot cover it, the call gets 402 `-32002` `credits exhausted` unserved and the base charge is refunded.

### getSupply and getLargestAccounts

- Send them as single requests; in a batch they get 400 `-32600` `getSupply and getLargestAccounts are not batchable; send them as single requests`.
- getLargestAccounts answers from our own index: one ranking for every `commitment`, dated by `context.slot`. A 429 `-32010` means ask again after `Retry-After`; with `minContextSlot` above that slot it answers the same 429, so lower it or leave it out.
- getSupply answers from a stored count of the whole ledger: one copy for each value of `excludeNonCirculatingAccountsList`, the same for every `commitment`. `context.slot` dates it and the `Age` header gives its age in seconds. A copy refreshes at most once every 600 s, when a call asks for it, so treat the values as approximate. A copy not filled yet answers 503 `-32005` with `Retry-After` (up to 30 s): wait and retry.
- With `minContextSlot` above the slot of getSupply's copy, the call answers 200 `-32016` with `data.contextSlot` and starts a refresh. That answer can repeat for up to about 10 minutes.
- Accepted keys: getSupply `commitment`, `excludeNonCirculatingAccountsList`, `minContextSlot`. getLargestAccounts `commitment`, `minContextSlot`; `filter` gets the 501 described earlier.

### Point reads: getAccountInfo, getMultipleAccounts

- Config keys: `commitment`, `encoding` (`base58`, `base64`, `base64+zstd`, `jsonParsed`), `dataSlice`, `minContextSlot`.
- getMultipleAccounts: the validator caps it at 300 pubkeys, and each pubkey costs 10 cells. A call must fit your burst bucket (1,024 cells on FREE/DEV/BUSINESS, so 100 pubkeys or fewer per call; 32,000 on PRO).
- Concurrency: see Limits. Beyond it, the API waits up to 3 s for a free slot, then answers 429 `SLOT_CAP_EXCEEDED` with `retry-after-ms: 100`.

### History: getTransaction, getBlock, getSignaturesForAddress, getTransactionsForAddress

- Retention: `getSignaturesForAddress` pages come from our own address index, which keeps up to 30 days. A page the index does not hold can get 429 `SLOT_CAP_EXCEEDED` with `Retry-After: 1`. While the index is briefly unavailable a page gets 503 `HISTORY_INDEX_UNAVAILABLE`, never a short list (see Error playbook). In a batch that error sits in the page's own element, at no charge for the page, and the other answers stand.
- `getTransaction` and `getBlock` end at the validator's ledger floor. Read it live with `getFirstAvailableBlock` (1 credit); it moves continuously. A signature from the 30-day index can be older than that slot: `getTransaction` then answers `null`.
- Below the floor, `getBlock` answers 200 `-32001` `Block <slot> cleaned up, does not exist on node. First available block: <slot>`. Do not retry.
- Always send `"maxSupportedTransactionVersion": 1` on `getTransaction` and `getBlock` (and `blockSubscribe`). Mainnet carries version-0 and version-1 transactions. With the key absent both are refused, with 0 version 1 is: 200 `-32015` `Transaction version (1) is not supported by the requesting client. Please try the request again with the following configuration parameter: "maxSupportedTransactionVersion": 1` (the message names the version it met first; 1 takes every version).

  ```js
  await rpc("getBlock", [slot, { encoding: "base64", maxSupportedTransactionVersion: 1 }]);
  ```

- getBlock config: `commitment`, `encoding`, `transactionDetails` (`full`, `accounts`, `signatures`, `none`), `rewards`, `maxSupportedTransactionVersion`. Use `transactionDetails: "signatures"` or `"none"` and `rewards: false` when you do not need bodies; a full block is several MB.
- getTransaction config: `commitment`, `encoding`, `maxSupportedTransactionVersion`.
- getSignaturesForAddress: `[address, {limit ≤1000, before, until, commitment, minContextSlot}]`, standard agave semantics. Page with `before` set to the last signature you received.
- getTransactionsForAddress (Helius shape). Params: `[address, {limit 1..1000 (default 1000), transactionDetails: "signatures"|"full", sortOrder: "desc"|"asc", paginationToken, commitment, minContextSlot, encoding, maxSupportedTransactionVersion, filters: {slot:{gte,gt,lte,lt,eq}, blockTime:{...}, status:"succeeded"|"failed"|"any", tokenAccounts:"none"|"balanceChanged"|"all", tokenTransfer:{with, mint, direction:"in"|"out"|"any", amount:{gte,...}}}}]`.
  - A token payment into an account that exists names that token account, not its wallet. To read what a wallet was paid, ask this method with the wallet and `filters: {tokenAccounts: "balanceChanged"}`: the page then holds the transactions that name the wallet and those that changed the balance of a token account it owned, closed accounts included. `"all"` adds the ones that only touched such an account. With `"none"`, the default, a page holds only the transactions that name the address, as `getSignaturesForAddress` does: ask that one with the token account, from `getTokenAccountsByOwner`.
  - `tokenTransfer` keeps the transactions that changed the address's own balance of one mint; the address may be a wallet or a token account. `direction` and `amount` (base units) are its net change of that mint in the transaction, `mint` names the mint, and `with` is a wallet or token account whose balance of the same mint changed the other way. With `transactionDetails: "full"`, `meta.preTokenBalances` and `meta.postTokenBalances` hold the amounts.
  - Result: `{"data":[...], "paginationToken": <string|null>, "historyFloor": <slot>}`. `historyFloor` is the ledger floor, as `getFirstAvailableBlock` reads it, and is left out when the API has not read it within the last 2 minutes. `paginationToken: null` means done, down to `historyFloor`: this call reads no further back, one to two days. For older payments, up to 30 days, ask `getSignaturesForAddress` with each token account. A token account closed since is not in `getTokenAccountsByOwner`: its payments are missed unless you ask with its address. Below `historyFloor` `getTransaction` answers `null`, so you get signatures without amounts. A payment not found this way is unknown, never "not made". Pass a non-null token back to get the next page.
  - In `full` mode, rows are `{slot, transactionIndex, blockTime, transaction, meta, version}`, and `droppedRows` counts rows left out because their transaction could not be fetched, with `tokenTransfer` too.
  - One call examines at most 25,000 signatures (`limit` with `tokenTransfer`) and stops paging after 45 s (in `full` mode its body fetch can run to 67.5 s), then answers what it found, which can be fewer rows than `limit` or none, with a live `paginationToken`. Keep paging until `paginationToken` is null.
  - Price: one descending page of signatures with no filter is one upstream call, 1 credit. Any other call (`transactionDetails: "full"`, `sortOrder: "asc"` or any filter) is a walk: 1 credit plus 1 for each upstream call after the first that answers (each page of up to 1,000 signatures, and each transaction fetched for `full` or `tokenTransfer`). The API holds the walk's worst case before its first call and gives back the unused part: 25 pages for an ascending walk, or for one with a slot, blockTime or status filter (otherwise, and with `tokenTransfer`, 1 page), plus one fetch per row of `limit` for `full` or `tokenTransfer`, so 25 credits for 25 pages and up to 1,025 at `limit` 1000. With a token filter it is never more than 1 credit plus `limit`, and `tokenAccounts` alone costs 1 credit a page of signatures. An account whose credits cannot cover that worst case gets 402 `credits exhausted`, unserved: lower `limit` when the walk fetches bodies, otherwise buy a plan or upgrade.
  - `sortOrder: "asc"` without a lower slot bound gets 200 `-32602` `sortOrder "asc" requires a lower slot bound (filters.slot.gte, .gt or .eq): ...`.
  - `sortOrder: "asc"` with a token filter (`filters.tokenAccounts` or `filters.tokenTransfer`) gets 200 `-32602` `sortOrder "asc" is not supported with a token filter ...` and costs 0 credits. Page descending instead.
  - An ascending walk that cannot reach its slot floor within 45 s or 25,000 signatures, or meets a page the validator does not answer, gets 200 `-32602` `this ascending walk did not reach its slot floor: ...` and is billed for the upstream calls it made. Raise `filters.slot.gte` and send it again (with `filters.slot.eq`, page descending instead); never resend it unchanged.
  - A walk that read no history gets 200 `-32602` `the walk read no history: ...`, billed only for upstream calls that answered. Retry it; if it repeats, check the address and `paginationToken`. With a token filter the message names the address history index: check the address, `commitment` and `paginationToken` instead of retrying.
  - `filters.signature` gets 200 `-32602` `filters.signature is not supported: ...`. Use `filters.slot` or `filters.blockTime` instead.
  - Not batchable.

### Commitment and minContextSlot

- `confirmed` and `finalized` work on every method. `processed` works on reads of current state; `getBlock`, `getBlocks`, `getBlocksWithLimit`, `getTransaction`, `getSignaturesForAddress` and `getTransactionsForAddress` take `confirmed` or `finalized`, as on every Solana node. The deprecated aliases (`recent`, `single`, `singleGossip`, `root`, `max`) pass through to the validator on ordinary methods but get 501 on scans. Use `confirmed` for reads and `finalized` for history you will cache.
- An unmet `minContextSlot` answers HTTP 200 `-32016` `Minimum context slot has not been reached` with `error.data.contextSlot` (the slot the API is at). Retry after about 220 ms per missing slot, or lower your floor.

### Batching

- At most 100 elements; the whole batch's cells are charged in one check.
- Any element that is refused refuses the whole batch: every element comes back with the same error and its own `id`. Upstream method errors and a history page's `HISTORY_INDEX_UNAVAILABLE` stay per element.
- At most 2 elements per batch may hold a validator permit: `getAccountInfo`, `getMultipleAccounts`, `getTokenAccountBalance`, `getTokenSupply`, `getTransaction`, `getSignaturesForAddress`, `getBlocks`, `getBlocksWithLimit`, `getLeaderSchedule`, `getSlotLeaders`, `getInflationReward` and a history `getSignatureStatuses`. A batch with a third is refused whole with 400 `-32600` `a batch holds at most 2 calls that need a validator permit; split it` (`BATCH_PERMIT_CAP`, `retryable: false`): split the batch. The same answer, with its own message, meets a batch with more than 1 call that needs a compute permit (`simulateTransaction`, `sendTransaction` with preflight) or more than 2 `getBlock` calls.
- Never batch: `getProgramAccounts`, `getTokenAccountsByOwner`, `getTokenAccountsByDelegate`, `getTokenLargestAccounts`, `getSupply`, `getLargestAccounts`, `getTransactionsForAddress`, `getPriorityFeeEstimate`, `qn_estimatePriorityFees`, `quote`, `swap`, `prices`, `health`.

### Sending and simulating

- `sendTransaction [base64Tx, {encoding: "base64", skipPreflight, preflightCommitment, maxRetries, minContextSlot}]`. Both v0 and v1 transactions are accepted (v1 can be up to 4,096 bytes).
- `skipPreflight: true` costs 1 credit and has the higher send rate. Preflight also costs 1 credit, allows one in flight per key, and draws on a compute pool shared by all customers. A failed preflight answers 200 `-32002` `Transaction simulation failed: ...` with agave's `data` (`err`, `logs`, `unitsConsumed`) and keeps its 1 credit, as `simulateTransaction` bills the same failure. That `data` has no `reason`, which tells it apart from the 402 refusal.
- The API forwards a send exactly once, with no retries, and the upstream write deadline is 30 s. On 502, 503 or 504 after a send, the transaction may already have landed. Do not re-sign. Poll `getSignatureStatuses`, and resend the SAME signed bytes (same signature, which cannot execute twice) until `getBlockHeight` passes the blockhash's `lastValidBlockHeight`. Only then build a new transaction with a fresh blockhash.
- `simulateTransaction [base64Tx, {encoding: "base64", sigVerify, replaceRecentBlockhash, commitment, accounts, innerInstructions}]` costs 1 credit. One is in flight per key, and simulations share a pool with all customers, so 429 `HEAVY_CLASS_LIMITED` can happen at low volume: honor `retry-after-ms`. An undecodable transaction gets 200 `-32602` `failed to deserialize transaction`, and a string that is not the encoding you named gets `invalid base64 encoding: ...`.
- Confirming: `getSignatureStatuses [[sig, ...]]` (1 credit per call, up to 256 signatures; with `searchTransactionHistory: true`, 1 credit and 3 cells per signature) returns `confirmationStatus` `processed`/`confirmed`/`finalized` and `err`. Or use `signatureSubscribe` on WSS. Get a blockhash with `getLatestBlockhash [{commitment: "confirmed"}]` (1 credit, cached 150 ms).
- Fees: `getRecentPrioritizationFees [[writableAccounts]]`, or the two methods under Priority fees. All are in micro-lamports per compute unit.
- 0-RTT: when a send or simulate arrives as TLS early data, the API answers 425 `-32600` `early data not permitted for non-idempotent method`. Resend after the handshake completes.

### Limits

| Limit | FREE | DEV | BUSINESS | PRO |
|---|---|---|---|---|
| Index-served reads in flight per key (account reads, getSignaturesForAddress, scans, walks) | 1 | 1 | 24 | 48 |
| Validator permit reads in flight per key | 2 | 2 | 2 | 2 |
| Simulate / preflight send in flight per key | 1 | 1 | 1 | 1 |
| getProgramAccounts only the validator can answer, in flight per key | 1 | 1 | 1 | 1 |

Some pools (simulate, preflight sends, scans only the validator can answer, getBlock, uncached history pages) are shared by all customers, so `SLOT_CAP_EXCEEDED` or `HEAVY_CLASS_LIMITED` can come at low volume: honor `retry-after-ms`, else `Retry-After`. Validator-heavy work (simulate, those scans) is capped at 250 cells/s per key, burst 600.

- Rate: a call over its rate that fits within 1 s waits and is served; a longer shortfall gets 429 `RATE_LIMITED`. A request larger than the whole burst always gets 429 with `retry-after-ms` 1000: split it.
- Credits: 402 `CREDITS_EXHAUSTED` means stop, and buy or renew a plan on the dashboard. Near the end of a balance a 402 can come while the last credits sit reserved elsewhere; they return within minutes. 429 `CREDITS_PENDING` means the account has credits that are still loading (a new account's first calls, a burst, or just after a restart): wait `retry-after-ms` (1000) and resend. It costs 0 credits and is not a 402.
- Free budgets: FREE keys, and quote calls on the free quote plan, share two budgets by client address. One IPv4 /24 (IPv6 /56) shares 20 requests/s, burst 20, each batch element counting (over it: `FREE_SUBNET_LIMITED`); all free traffic shares 1,000 requests/s (over it: `FREE_TIER_BUSY`). Wait `retry-after-ms`, or move to a paid plan (a paid quote plan, for quote calls), which neither budget touches.

### Error playbook

API refusals. Every one carries `error.data.reason` and `retryable`:

| HTTP | code | message | reason | Do |
|---|---|---|---|---|
| 401 / 403 | -32001 | any key refusal | UNKNOWN_KEY, KEY_SUSPENDED, KEY_REVOKED, KEY_BANNED, SCOPE_*_MISSING, EXPIRED_SESSION, IP_NOT_ALLOWED | Do not retry, except after `api key suspended: the plan term ended; renew on the dashboard`: the account moves to Free within about a minute, and then the key works at Free limits; renew on the dashboard to keep the plan. Each message and its fix: Key states (`references/cross-plane.md`). |
| 400 | -32600 | `malformed json-rpc body` / `params before method` / `duplicate method key` / `method beyond position cap` / `batch exceeds the cardinality cap` | MALFORMED_BODY / PARAMS_BEFORE_METHOD / DUPLICATE_METHOD_KEY / METHOD_POSITION_CAP / BATCH_TOO_LARGE | Fix the body. |
| 400 | -32600 | `scan index method is not batchable; send it as a single request` / `quote is not batchable` | SCAN_NOT_BATCHABLE / QUOTE_NOT_BATCHABLE | Send it single. |
| 400 | -32600 | `a batch holds at most 2 calls that need a validator permit; split it` / `a batch holds more calls that need a compute permit than one key may run at once; split it` / `a batch holds more getBlock calls than the door runs at once; split it` | BATCH_PERMIT_CAP | Split the batch: in each, at most 2 calls that need a validator permit, 1 that needs a compute permit and 2 `getBlock`. |
| 200 | -32601 | `method not found` / `method not served` | UNKNOWN_METHOD / METHOD_NOT_SERVED | Stop. Do not probe. |
| 200 | -32010 | `program not provisioned for scan; contact support to request provisioning for this program` | PROGRAM_NOT_PROVISIONED / CLASSIC_SPL_SCAN | Add a mint/programId filter (token scans), or ask support. Do not retry. |
| 402 | -32002 | `credits exhausted` | CREDITS_EXHAUSTED | Do not retry: buy a plan or upgrade. |
| 429 | -32005 | `credits for this account are still loading on this node; retry after Retry-After` | CREDITS_PENDING | Wait `retry-after-ms` (1000) and resend; it is not a 402 (see Limits). |
| 403 | -32050 | `module not enabled for this account` | MODULE_NOT_ENABLED | Quote/swap/prices/health need the quote module. Add it with `POST https://carbium.sh/v1/modules/quote`, your session or a Full control account API key, and the JSON body `{"plan": "free"}` (the free plan), or on the dashboard's MODULES page. |
| 429 | -32005 | `rate limit exceeded` | RATE_LIMITED | Wait `retry-after-ms` plus jitter. |
| 429 | -32005 | `heavy-class rate limit exceeded` | HEAVY_CLASS_LIMITED | Wait `retry-after-ms`. Shared with other customers for simulate. |
| 429 | -32005 | `blocking-slot capacity exceeded: <external\|compute\|scan\|get_block> pool`, `scan-index lane capacity exceeded: chot_lane`, `DAS lane capacity exceeded: das_lane` | SLOT_CAP_EXCEEDED | Lower your concurrency and retry after 100 ms. |
| 429 | -32005 | `one getSignaturesForAddress at a time reaches this host's validator and the turn stayed taken; retry` | SLOT_CAP_EXCEEDED | A history page the address index does not hold waits for this host's one validator turn. Wait `Retry-After` (1 s; this answer has no `retry-after-ms`) and retry. |
| 503 | -32011 | `address history index temporarily unavailable, retry` | HISTORY_INDEX_UNAVAILABLE | Not charged. Wait `Retry-After` (1 s), then back off, at most 4 attempts; if it repeats, ask for a smaller `limit`. In a batch (HTTP 200), retry that element. |
| 429 | -32005 | `overloaded` | LOAD_SHED | Wait `retry-after-ms`, then back off. |
| 429 | -32005 | `free tier limit for your network reached: ...` | FREE_SUBNET_LIMITED | Wait `retry-after-ms`, or upgrade (see Limits). |
| 429 | -32005 | `free tier at capacity on this node: ...` | FREE_TIER_BUSY | Wait `retry-after-ms`, or upgrade (see Limits). |
| 429 | -32010 | `scan index temporarily unavailable, retry` | CHOT_INDEX_UNAVAILABLE | Back off and retry, at most 4 attempts. |
| 501 | -32004 | `<field> '<value>' is not served for <method>; use ...` (+`field`, `value`, `served`) | UNSUPPORTED_SHAPE | Change the field per `served`. Do not retry unchanged. |
| 501 | -32004 | `getLargestAccounts filter=circulating\|nonCirculating is not served: ...` | UNSUPPORTED_SHAPE | Drop `filter`, or use getSupply. |

Transport and API answers (no `data.reason`):

| HTTP | code | message | Do |
|---|---|---|---|
| 413 | -32600 | `request body exceeds the byte cap` | Keep the body ≤ 50 KB; split the batch or gMA. |
| 200 | -32602 | `invalid params` | Fix the param types and arity (see scans). |
| 503 | -32005 | `served from cache only; the cache is filling, retry after Retry-After` | Wait `Retry-After` (up to 30 s) and retry. |
| 200 | -32010 | `this method is not served from the validator on this host; only the local index answers it` | Not served here. Do not retry; use a provisioned program or contact support. |
| 200 | -32010 | `this method is served from the peer door's cache only, and the peer refused the copy (...); asked again after the hold` | getSupply or getLargestAccounts only: retry after about 20 s; if it repeats, contact support. |
| 503 | -32005 | `overloaded` (Retry-After 1) | Retry after Retry-After with jitter. |
| 503 | -32011 | `upstream RPC unavailable, retry later` (Retry-After 2) | The validator is failing, so calls to it pause briefly. Wait `Retry-After`, then back off; at most 4 attempts. |
| 504 | -32000 | `gateway timeout` (95 s) | Retry an idempotent read once. For sends, check status first. |
| 504 | -32000 | `upstream_slow` (Retry-After 90) | The scan ran past 90 s or 64 MiB. Narrow it; never resend it unchanged. |
| 502 | -32603 | `upstream unavailable` / `upstream response error` / `upstream omitted required context` | Retry idempotent reads with backoff. For sends, check status first. |
| 425 | -32600 | `early data not permitted for non-idempotent method` | Resend after the TLS handshake. |
| 200 | -32012 | `result exceeds this tier's 10000-account cap. ...` | Narrow the filters. Never retry unchanged. |
| 200 | -32012 | `scan too large: ...` | The answer is over 32 MiB, or the accounts it matches hold over 128 MiB. Add a filter or a `dataSlice`. Never retry unchanged. |
| 200 | -32012 | `scan stopped at its time limit: ...` | On a token program filter by the owner, the mint or both, elsewhere by a `dataSize` or a `memcmp`. Never retry unchanged. |
| 200 | -32016 | `Minimum context slot has not been reached` + `data.contextSlot` | Wait, or lower minContextSlot. |
| 200 | -32600 | `Encoded binary (base 58) data should be less than 128 bytes, please use Base64 encoding.` | Use base64. |

Validator answers (HTTP 200, agave's codes, passed through):

| code | meaning | Do |
|---|---|---|
| -32001 | `Block N cleaned up, does not exist on node. First available block: M` | Below the ledger floor. Stop. |
| -32002 | `Transaction simulation failed: ...` (preflight) | Nothing was sent. Read `data.err` and `data.logs` and fix the transaction; for `Blockhash not found`, sign again with a new blockhash. A `custom program error: 0x...` is the code of the program named in the first log line `Program <id> failed`: https://carbium.sh/docs/errors/programs.md says what it means. |
| -32004 | block not available for slot | Not produced or confirmed yet. Retry in 1 to 2 s. A skipped slot answers this too until it is final, then -32007. |
| -32005 | node unhealthy / behind | Retry with backoff. |
| -32007 | slot skipped | No block at that slot. Move on. |
| -32010 | `<key> excluded from account secondary indexes; this RPC method unavailable for key` | Program not indexed. Contact support. |
| -32014 | block status not yet available | Retry in 1 s. |
| -32015 | `Transaction version (0) is not supported ...`, or `(1)` | Send `maxSupportedTransactionVersion: 1`: it takes every version. |
| -32016 | min context slot not reached (+`data.contextSlot`) | Wait, or lower the floor. |
| -32017 | `Epoch rewards period still active at slot N` (`getInflationReward`) | The epoch's rewards are still being paid out. Ask again once they are. |
| -32018 | `Rewards cannot be found because slot N is not the epoch boundary...` (`getInflationReward`) | Ask for a newer epoch. |
| -32020 | `Transaction <signature> not found` (`getSignaturesForAddress`) | The `before` or `until` signature is not on the node. Check it, or page from a newer one. |
| -32022 | `Node <identity> was not in the leader schedule for specified epoch` (`getLeaderSchedule`) | Check the identity, or ask for another epoch. |
| -32602 | invalid params (agave's text) | Fix the params. |

### JavaScript clients

Fetch wrapper (Node 18+, no dependencies). It retries only what waiting can fix: a 429 unless `retryable: false`, a 5xx on a read (a 504 `gateway timeout` once, never `upstream_slow`), the validator's not-yet codes at HTTP 200 (`-32004` block not available, `-32014` block status not yet available, `-32016` minimum context slot not reached) and its `-32005` node behind, and `the walk read no history` unless it names a token filter. It waits the larger of the server's hint and 250 ms doubling to 4 s, plus 0 to 250 ms of jitter, for at most 4 attempts.

```js
// carbium-rpc.mjs
const ENDPOINT = "https://services.carbium.sh";
const KEY = process.env.CARBIUM_KEY?.trim(); // full raw key, c_serv_...
if (/[^!-~]/.test(KEY ?? "")) throw new Error("CARBIUM_KEY holds a character no key has"); // fetch would print the key
let nextId = 0;
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

export class RpcError extends Error {
  constructor(http, error) {
    super(`${error.code}: ${error.message}`);
    this.http = http;
    this.code = error.code;
    this.data = error.data;
    this.reason = error.data?.reason; // set only on API refusals
  }
}

// the larger of the server's hint and 250 ms doubling to 4 s, plus 0 to 250 ms of jitter
function delayMs(res, attempt) {
  const hint = Number(res.headers.get("retry-after-ms")) || 1000 * Number(res.headers.get("retry-after")) || 0;
  return Math.max(hint, Math.min(250 * 2 ** attempt, 4000)) + Math.floor(Math.random() * 250);
}

// write: true for sendTransaction / simulateTransaction: never auto-retried on 5xx.
export async function rpc(method, params = [], { write = false, maxRetries = 3 } = {}) {
  const body = JSON.stringify({ jsonrpc: "2.0", id: ++nextId, method, params }); // method before params
  for (let attempt = 0; ; attempt++) {
    const res = await fetch(ENDPOINT, {
      method: "POST",
      headers: { "content-type": "application/json", "x-api-key": KEY },
      body,
    });
    const j = await res.json().catch(() => ({ error: { code: -32700, message: `HTTP ${res.status}, non-JSON body` } }));
    if (!j.error && res.ok) return j.result;
    const e = j.error;
    const retry =
      (res.status === 429 && e.data?.retryable !== false) ||
      (!write && (res.status === 502 || res.status === 503 || (res.status === 504 && e.message !== "upstream_slow" && attempt === 0))) ||
      (res.status === 200 && [-32004, -32005, -32014, -32016].includes(e.code)) ||
      (res.status === 200 && e.code === -32602 && e.message?.startsWith("the walk read no history") && !e.message.startsWith("the walk read no history: a token filter"));
    if (!retry || attempt >= maxRetries) throw new RpcError(res.status, e);
    await sleep(delayMs(res, attempt));
  }
}

// Batch: up to 100 calls, at most 2 permit methods, no scans or aggregates. Returns results or RpcError per element, in order.
export async function rpcBatch(calls) {
  const body = JSON.stringify(calls.map(([method, params = []], id) => ({ jsonrpc: "2.0", id, method, params })));
  const res = await fetch(ENDPOINT, {
    method: "POST",
    headers: { "content-type": "application/json", "x-api-key": KEY },
    body,
  });
  const out = await res.json();
  if (!Array.isArray(out)) throw new RpcError(res.status, out.error); // whole-batch refusal, id null
  const byId = new Map(out.map((r) => [r.id, r]));
  return calls.map((_, id) => {
    const r = byId.get(id);
    return r?.error ? new RpcError(res.status, r.error) : r?.result;
  });
}

// examples
const slot = await rpc("getSlot", [{ commitment: "confirmed" }]);
const tx = await rpc("getTransaction", [sig, { encoding: "base64", maxSupportedTransactionVersion: 1 }]);
const owned = await rpc("getTokenAccountsByOwner", [owner, { mint }, { encoding: "jsonParsed" }]);
const pools = await rpc("getProgramAccounts", [
  "whirLbMiicVdio4qvUfM5KAg6Ct8VwpYzGff3uctyCc",
  { encoding: "base64", withContext: true, filters: [{ dataSize: 653 }, { memcmp: { offset: 101, bytes: mint } }] },
]);
```

Send and confirm (with the wrapper above; `wire` is your signed transaction as base64):

```js
const { value: { blockhash, lastValidBlockHeight } } = await rpc("getLatestBlockhash", [{ commitment: "confirmed" }]);
// ...build the transaction with `blockhash`, sign it, serialize it to base64 `wire`...
const send = () => rpc("sendTransaction", [wire, { encoding: "base64", skipPreflight: true, maxRetries: 0 }], { write: true });
const sig = await send();
for (;;) {
  const [st] = (await rpc("getSignatureStatuses", [[sig]])).value;
  if (st?.err) throw new Error("failed on chain: " + JSON.stringify(st.err));
  if (st?.confirmationStatus === "confirmed" || st?.confirmationStatus === "finalized") break;
  if ((await rpc("getBlockHeight", [{ commitment: "confirmed" }])) > lastValidBlockHeight) throw new Error("expired: rebuild with a fresh blockhash");
  await sleep(2000);
  await send().catch(() => {}); // same bytes, same signature: safe to rebroadcast
}
```

@solana/web3.js v1:

```js
import { Connection, PublicKey } from "@solana/web3.js";
const KEY = process.env.CARBIUM_KEY?.trim();
if (/[^!-~]/.test(KEY ?? "")) throw new Error("CARBIUM_KEY holds a character no key has"); // fetch would print the key
const connection = new Connection("https://services.carbium.sh", {
  commitment: "confirmed",
  httpHeaders: { "x-api-key": KEY }, // key stays out of the URL
  wsEndpoint: "wss://services.carbium.sh/?api-key=" + KEY, // web3.js derives ws from http, so set it
});
const slot = await connection.getSlot();
const info = await connection.getAccountInfo(new PublicKey("EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v"));
```

web3.js retries 429 on its own (500 ms doubling, ignoring Retry-After). Pass `disableRetryOnRateLimit: true` if you use your own backoff. For `getTransaction`/`getBlock` that can return version-1 transactions, use the raw `rpc()` above with `maxSupportedTransactionVersion: 1`; the SDK's typed decoders may reject version 1.

@solana/kit:

```js
import { createSolanaRpc, address } from "@solana/kit";
const KEY = process.env.CARBIUM_KEY?.trim();
if (/[^!-~]/.test(KEY ?? "")) throw new Error("CARBIUM_KEY holds a character no key has"); // fetch would print the key
const rpc = createSolanaRpc("https://services.carbium.sh", { headers: { "x-api-key": KEY } });
const slot = await rpc.getSlot({ commitment: "confirmed" }).send(); // bigint
const { value: lamports } = await rpc.getBalance(address("vines1vzrYbzLMRdu58ou5XTby4qAqVRLmqo36NKPTg")).send();
```

Kit returns u64 values as `bigint`. Kit builds `{id, jsonrpc, method, params}`, so the key order is already right.


