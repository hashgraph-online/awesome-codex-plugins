# SafeToCall answer fields (schema `safetocall/v0.2`)

Field names follow the service's SCHEMA.md. A fact that could not be determined is `null` and listed in `unknowns[]`.

| Field | Meaning |
|---|---|
| `verdict` | `no_flags_found` / `caution` / `stop`. `no_flags_found` = none of the checks that ran raised a flag; never a safety guarantee |
| `reason` | the first verdict signal (or the no_flags_found text) |
| `checked_at_block` | block all chain reads were pinned to |
| `evidence[]` | `{label, what, url}` explorer links (address, implementation, authority, last code change, queued operations); `label` == `what` |
| `schema` | `safetocall/v0.2` |
| `query` | `{chain_id, chain, address, window_days}` |
| `generated_at` | ISO time |
| `account` | `type` (`contract`, `eoa`, `eoa-eip7702-delegated`, ...), `code_size_bytes`, `code_hash`, `nonce` |
| `proxy` | `is_proxy`, `pattern` (eip1967, eip1967-beacon, eip1822, oz-legacy-zos, eip1167-minimal-clone, gnosis-safe-proxy, eip2535-diamond, instadapp-infinite-proxy), `implementation`, `admin_slot_value`, `beacon`, `note` |
| `control` | `owner`, `proxy_admin`, `beacon_owner`, `authority_leaves[]` (kinds: eoa, eoa-eip7702-delegated, safe-multisig with `safe_threshold` / `single_key`, timelock-oz / timelock-compound with `timelock_delay_seconds`, `timelock_short_delay`, `timelock_bypassable_by[]`, governor, contract-unrecognized, cycle) |
| `code_history` | `last_upgrade_event`, `event_coverage`, `creation` {block, timestamp, tx, creator, source}, `last_code_change`, `code_age_days`, `code_newer_than_window`, `code_changed_last_24h`, `upgraded_last_7d` |
| `source_verification` | verified source for `address` and `implementation` (Etherscan, then Sourcify) |
| `hidden_paths` | bytecode heuristics, no source needed: `signals[]` (e.g. `delegatecall_storage_target`, `selfdestruct`, `opcode_origin`), per-code opcode counts and call targets, `admin_functions` |
| `token` | ERC-20 only (else `null`): `owner_powers`, `pools_found[]`, `main_pool`, `lp`, `lp_owner`, `simulation` (buy, sell next block, after 1 h, after 7 d, other coinbase/gas price, transfer to a fresh wallet), `checks_passed`, `checks_not_passed[]`. A token answer is `no_flags_found` only if `checks_passed` is true |
| `pending_changes` | `operations[]` (queued timelock operations targeting the address, ETA, live on-chain status), `other_queued_calls_to_this_address[]`, `recently_executed_matched[]`, `radar_covers_chain`, `coverage_note` |
| `monitoring` | `monitored`, `watched_reads`, `last_checked_at`, `reads_changed_since_baseline`, `last_trigger_event` |
| `flags` | `unverified_source`, `upgraded_last_7d`, `change_pending_48h`, `admin_is_eoa`, `watched_read_changed_last_7d`, ... |
| `verdict_signals[]` | every stop reason first, then caution reasons |
| `unknowns[]` | `{field, reason}` for every fact that could not be determined |
| `not_checked[]` | always present, never empty: what this answer did not check (fixed items such as logic bugs, roles, key security, dependencies, front-end/phishing, plus per-answer items) |
| `disclaimer` | not an audit, not financial advice |
| `sources[]`, `cache`, `latency_ms` | where the data came from; cache state; timing |
| `billing` | `tier`: `x402` (paid), `free` (free tier), `internal` (remote MCP / own ACP provider, not charged) |
| `signature` | added last: `scheme` "EIP-191 personal_sign", `signer`, `message` (canonical JSON: address, block, chain_id, response_sha256, schema, service, signed_at, verdict), `signature`, `verify`. `response_sha256` covers the whole answer without the signature block. Check with `POST /v1/verify` (whole answer) or `GET /v1/verify?message=...&signature=...`; service address at `GET /v1/signer` |

Query parameters: only `days` (1-365, default 7). `deep=true` is not offered in the public API (any unknown query
parameter returns HTTP 400).

Evidence entries are `{label, what, url}`; `label` and `what` carry the same text (answers made before 2026-12-09
carry only `what`, so read `label` first, then `what`).

Decide on the `verdict` word only. `reason` and `verdict_signals[]` are texts for people and can be reworded. Token
texts you may see, all with verdict `caution`:
- `token: not all token checks passed - deep check recommended: <what did not pass>` (`token.checks_passed` is false)
- a pool contract text ending `... - deep check recommended`
- `liquidity owner not determined (<reason>)`
- `liquidity is not locked - normal for large tokens` (still `caution`, never `no_flags_found`)

Not covered: logic bugs, phishing/scam/malware reputation, off-chain key custody, financial advice.
Queued calls that only move value through the contract (e.g. a timelock calling `transfer`) are listed in
`other_queued_calls_to_this_address` and do not affect the verdict.
