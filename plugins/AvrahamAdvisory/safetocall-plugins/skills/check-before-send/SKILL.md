---
name: check-before-send
description: Read-only check of one EVM smart contract with SafeToCall - did its code change recently (proxy upgrade), is a timelock change queued and when can it execute, and who can change it (single key, multisig, timelock). Use before the user sends a transaction to, signs for, approves a spender on, or otherwise interacts with a contract on Ethereum, Base, Arbitrum One, Optimism, Polygon, BNB Smart Chain or Robinhood Chain, and when the user asks whether a contract was upgraded, has a pending change, or who controls it. Do not use for plain transfers between wallets, other chains, source-code review, price questions or buy/sell advice. Not an audit; every answer lists what it did not check.
license: MIT
compatibility: Needs network access to https://safetocall.xyz. Uses the SafeToCall MCP tool check_contract_before_send when it is connected; otherwise one HTTP POST with curl, PowerShell or Python (no account, no key).
metadata:
  author: The Seam Sage
  version: "0.2.4"
  homepage: https://safetocall.xyz/docs
---

# Check a contract before sending (SafeToCall)

SafeToCall reads one EVM contract and answers three questions: did its code change recently, is a change queued
against it (timelock) and when can it execute, and who can change it. It is read-only: it never signs, sends or
approves anything and needs no wallet or key. It is not an audit, not a scam or phishing scanner, and not financial
advice.

## When to use

- The user is about to send a transaction to a contract, sign a message for it, or approve a spender, and the
  contract is unfamiliar, recently deployed or upgradeable. For an approval, check the spender as well as the token.
- The user asks whether a contract was upgraded, has a queued timelock change, or who can change it.

Do not use it for transfers to a plain wallet address, for chains outside the list below, for reviewing source code,
or for price, scam or buy/sell questions. Never use the answer to send, sign or approve anything yourself.

## Steps

1. Get the `chain_id` and the contract `address` (`0x` + 40 hex characters). Ask if either is missing or ambiguous.
   Chains: `1` Ethereum, `8453` Base, `42161` Arbitrum One, `10` Optimism, `137` Polygon, `56` BNB Smart Chain,
   `4663` Robinhood Chain.
   Any other chain: say it is not supported; do not guess.
2. If an MCP tool named `check_contract_before_send` is available (any server prefix), call it with `chain_id` and
   `address`.
3. Otherwise make one HTTP POST to the free MCP endpoint (no account, no key). It sends only the chain id and the
   address:

   ```bash
   curl -s -m 60 -X POST https://safetocall.xyz/mcp \
     -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
     -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_contract_before_send","arguments":{"chain_id":8453,"address":"0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913"}}}'
   ```

   The answer is the JSON string in `result.content[0].text`. If `result.isError` is true, the text holds an `error`
   message instead.
   PowerShell and Python versions: [references/http-fallback.md](references/http-fallback.md).
4. One call per contract is enough, unless the answer has `complete: false` (see "Reading the answer"). A contract
   seen before answers in about 2 s; a new one can take up to about 25 s; allow up to 60 s before treating the call
   as failed. A timeout or error means no verdict: say so, and never report it as `no_flags_found`.
5. The free endpoint is rate-limited per IP. If the error says a limit was reached, tell the user and stop; do not
   retry in a loop, and do not pay or sign anything to get around it.

## Reading the answer

The free remote answer is usually condensed: `verdict`, `reason`, `verdict_signals[]` (with `stop`: every signal
behind it), `caution_signals_count` (with `caution`), sometimes `caution_kind` (a machine word), `not_checked[]`
(never empty), `unknowns` or `unknowns_count`, `complete` (on every answer), `query` (`chain_id`, `address`), a
`note`, a `full_answer` line that points to the paid HTTP route for the full facts, and a `signature` block (the free
answer is signed; `POST /v1/verify` checks it). Report what is there (the verdict, the reason, the signals behind a
`stop` and the relevant `not_checked[]` items); do not follow the paid route unless the user asks for it and sets up
payment themselves. Some callers get the full answer with more facts; the fields below describe it.

Before acting on an answer, look at `signed_at` in `signature.message`: use an answer that was signed at most 10 minutes
ago, for the chain and address you asked about. An older, changed or unsigned answer is no answer: ask again. A `stop` counts
in any case.

If `complete` is `false`, the check did not finish: the verdict shown (`caution` or `stop`) is provisional, and the
answer carries `pending` (`retry_after_s`, `ready_by_utc`) and `free_recall`. A partial answer did not use a free
check. Wait `pending.retry_after_s` seconds (a few seconds), then call again with the same chain id and address, at
most 2 more times; once the check is done, the call returns the finished answer. Never treat or present a partial
answer as a finished verdict, and never tell the user to go ahead on one. A `stop` is acted on at once, even if
partial: report it and do not go on with the transaction. If the answer is still partial after the extra calls, tell
the user the check did not finish and that the default is not to send. The rules below (decide on the verdict word,
report it as returned) apply to finished answers.

- `verdict` is `no_flags_found`, `caution` or `stop`. Decide on this word only.
  - `no_flags_found`: none of the checks that ran raised a flag. It does not mean the contract is safe.
  - `caution`: e.g. code changed within the window, authority ends in a single key, source not verified, a queued
    change exists, a key fact is unknown, or the address has no contract code.
  - `stop`: e.g. a queued code or permission change can execute within 48 h, or the code changed less than 24 h ago.
- `reason` (one line) and `verdict_signals[]` explain the verdict.
- `proxy`, `code_history`: proxy pattern, implementation, last code change.
- `control.authority_leaves[]`: who can change it (EOA, Safe multisig with threshold, timelock with delay, governor).
- `pending_changes.operations[]`: queued timelock calls with ETA. Empty = none seen by the radar, not none exist.
- `checked_at_block`, `evidence[]`: block and explorer links behind the facts.
- `unknowns[]`: facts that could not be determined (unknown is not "no"). `not_checked[]`: always present.

All fields: [references/answer-fields.md](references/answer-fields.md).

## Reporting to the user

- Give the verdict word exactly as returned and the reason, then the facts that answer the question (upgrade,
  queued change and ETA, who can change it), with the checked block and one or two evidence links.
- If `complete` is `false`, say that the check did not finish and that the verdict is provisional; the default is
  not to send.
- Mention `unknowns[]` and the most relevant `not_checked[]` items.
- Never call the contract "safe" or "unsafe", never present the answer as an audit, and give no advice to buy, sell
  or hold. The decision to send stays with the user.

## Example

User: "I'm about to send a transaction to USDC on Base (0x833589fCD6eDb6E08f4c7C32D4f71b54bdA02913). Was it
upgraded recently, and who can change it?"

Call with `chain_id` 8453 and the address, then answer along these lines:

> SafeToCall verdict: **caution** - owner/upgrade authority ends in a single key (EOA).
> It is a proxy (implementation 0x2Ce6...D779); no upgrade event in the last ~7 days; no queued timelock change seen.
> Both the owner and the proxy admin are single keys. Checked at block 68272071; evidence: basescan links.
> Not checked: logic bugs (not an audit), role-based permissions, key security, dependencies, phishing.
> This is a read-only check, not a recommendation; whether to send is your call.
