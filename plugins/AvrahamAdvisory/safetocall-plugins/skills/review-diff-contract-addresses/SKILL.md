---
name: review-diff-contract-addresses
description: Review the current branch for EVM contract addresses it adds before it is merged. Collects every 0x address on an added line of the branch diff (git diff against the base branch, plus untracked files), works out the chain of each from the code and config around it, checks each chain and address with the SafeToCall MCP tool check_contract_before_send, and reports one table (address, chain, verdict, top reason, not_checked count) with the rows that need a human look. Use when the user asks to review a branch or pull request that adds or changes contract addresses (address books, deployment files, .env examples, constants, Foundry or Hardhat output), or asks which new addresses in a diff need a closer look. Not for a single address the user names directly, source-code review or audits. Read-only; it never signs or sends.
license: MIT
compatibility: Needs git and the base branch in the local clone. Uses the SafeToCall MCP tool check_contract_before_send (remote MCP https://safetocall.xyz/mcp, no account) or one HTTP POST per address to the same endpoint.
metadata:
  author: The Seam Sage
  homepage: https://safetocall.xyz/llms.txt
---

# Review a branch diff for new contract addresses (SafeToCall)

A branch that adds a contract address to an address book, a deployment file or a constant is a branch that will
later send transactions to that address. This skill reviews those additions before the merge: it lists the EVM
addresses the branch adds, works out the chain of each one, checks each with SafeToCall and gives the reviewer one
table. It reads the repository and public chain data. It never signs, sends or approves anything, and it does not
edit, remove or replace an address on its own.

## Step 1: find the base and the diff

- Base branch: the target branch if the user names one (for a pull request, its base). Otherwise the remote
  default branch: `git symbolic-ref --short refs/remotes/origin/HEAD` (for example `origin/main`). If neither
  resolves, ask the user; do not pick between `main`, `master` and `develop` on your own.
- Merge base: `BASE=$(git merge-base HEAD origin/main)` (PowerShell: `$BASE = git merge-base HEAD origin/main`).
  If the base branch is not in the clone, run `git fetch origin main` (it changes no file in the working tree) or
  ask.
- Diff: `git diff -U0 "$BASE"` compares the merge base with the working tree, so committed, staged and unstaged
  edits are all in it. Untracked new files are not: list them with `git ls-files --others --exclude-standard` and
  treat every line in them as added. If the user wants committed changes alone, use `git diff -U0 "$BASE" HEAD`.

## Step 2: collect the added addresses

- Read the added lines (they start with `+`; skip the `+++` file headers) and the untracked files. An address is
  `0x` followed by exactly 40 hex characters with no hex character directly before or after it, so 32-byte
  hashes, selectors and bytecode do not count. Keep the file and the line number of each match.
- Ready-made read-only commands for Bash (Perl), PowerShell and Python that print `file:line:address`:
  [references/extract-added-addresses.md](references/extract-added-addresses.md).
- Compare addresses case-insensitively. One address in several places is one check per chain; list every place.
- Set these aside, list each with its reason, and do not send them:
  - the zero address and precompile-style addresses (`0x00...01` to `0x00...ff`);
  - placeholders and sentinels: `0xEeeeeEeeeEeEeeEeEeEeeEEEeeeeEeeeeeeeEEeE` (native coin), `...dEaD` burn
    addresses, repeated or sequential digits (`0x1111...1111`, `0x1234...`);
  - moved or reformatted: the same address also appears on a removed (`-`) line of the diff. Check it anyway if
    its chain changed (for example it moved from a Base file to an Arbitrum file) or if the user asks;
  - test files, fixtures, mocks, vendored code, lock files, build output, `node_modules`: list them, check them
    if the user asks;
  - addresses inside comments or documentation: list them, check them if the user asks.
- A mixed-case address whose EIP-55 checksum is wrong can be a typo. If a checksum tool is available (for example
  `cast to-check-sum-address`), list such addresses under "needs a human look". Do not correct them yourself.

## Step 3: work out the chain of each address

The diff has no context lines, so open the file around each match. Go down the rules below in order, stop at
the earliest one that gives an answer, and record which rule decided ("chain from"):

1. A chain id or network name next to the address, on the same line or in the same object: `chainId: 8453`,
   `"chain_id": 10`, `network: "arbitrum"`.
2. A parent key or section: `{"base": {"router": "0x..."}}`, `{"8453": {...}}`, a YAML `arbitrum:` block, a TOML
   `[bsc]` table, a map keyed by chain in TypeScript or Python.
3. The file path: `deployments/base/...`, Foundry `broadcast/<Script>.s.sol/<chain id>/run-latest.json`,
   `addresses.arbitrum.json`.
4. A name on the same line: `BASE_ROUTER=0x...`, `OPTIMISM_POOL`, `[arbitrum.id]: "0x..."`.
5. The project's own network config that maps a network name to a chain id (Hardhat `networks`, Foundry
   `[rpc_endpoints]`, viem or wagmi chain imports).

Chains SafeToCall answers for: `1` Ethereum, `8453` Base, `42161` Arbitrum One, `10` Optimism, `137` Polygon,
`56` BNB Smart Chain, `4663` Robinhood Chain.

- Testnets (`sepolia`, `base-sepolia`, ...), local networks and other chains: list as "chain not supported".
  Never send a testnet address under a mainnet chain id.
- No hint, or hints that disagree (for example `POLYGON_ARBITRUM_BRIDGE`): list the address and ask the user for
  the chain. Do not guess.
- "base" names the chain, except in words such as `BASE_URL`, `baseToken`, `baseFee`, `basePath` and in source
  folders such as `src/base/`.

## Step 4: check each chain and address

- Call `check_contract_before_send(chain_id, address)` (any server prefix) once per unique chain and address.
- The keyless remote endpoint allows 10 checks a minute and 30 a day per IP. Before making more than 10 calls,
  show the list and ask the user which to check. On a limit error, stop, report what was checked, and list the
  rest as "not checked (limit)". Do not retry in a loop, and do not pay or sign anything to get around a limit.
- A contract seen before answers in about 2 s, a new one in up to about 25 s; treat a call as failed after 60 s.
- If the answer says the check has not finished yet, call again with the same chain and address after the wait
  it states, at most 2 more times; if it is still unfinished, report "not finished" with the verdict so far.
- An error or a timeout is "no answer". Never report a missing or unfinished answer as `no_flags_found`.
- What each answer field means: https://safetocall.xyz/llms.txt. This skill reads the verdict word, the one-line
  reason, the list of what was not checked and whether the check finished.
- If the tool is not connected, send one HTTP POST per address instead. It sends the chain id and the address and
  nothing from the repository; the answer is the JSON string in `result.content[0].text`:

  ```bash
  curl -s -m 60 -X POST https://safetocall.xyz/mcp \
    -H "Content-Type: application/json" -H "Accept: application/json, text/event-stream" \
    -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"check_contract_before_send","arguments":{"chain_id":8453,"address":"0x2626664c2603336E57B271c5C0b26F421741e481"}}}'
  ```

## Step 5: report

One table, rows ordered `stop`, `caution`, not finished, no answer, `no_flags_found`:

| Address | Chain (from) | Where | Verdict | Top reason | not_checked |
|---|---|---|---|---|---|

- Verdict: the word exactly as returned (`stop`, `caution`, `no_flags_found`), or "not finished" or
  "no answer". Write `no_flags_found` as "no flags found in the checks that ran".
- Top reason: the one-line reason from the answer.
- not_checked: how many items the answer lists as not checked. Below the table, quote the items that matter for
  that kind of contract (for example role-based permissions, or contracts it calls).
- Never call an address "safe", "verified", "approved", "trusted" or "clean", and never present the review
  as an audit.

Then two lists:

- **Needs a human look**: every `stop`, `caution`, not finished and no-answer row, plus checksum mismatches, each
  with its reason. The reviewer decides what to do. Do not remove or change the address, and do not approve or
  block the merge yourself.
- **Not sent**: each address set aside in steps 2 and 3, with its reason (zero address, placeholder, moved, test
  file, comment, no chain hint, chain not supported, limit).

End with the limits of the review: an address built at run time (an environment variable set elsewhere, a
registry lookup, CREATE2) is not in the diff and was not checked; a verdict describes the contract at the
moment of the check, and the contract can change after the merge.

## Step 6: offer a check on every future pull request

Suggest the GitHub Action `safetocall/pr-contract-check` (GitHub Marketplace: "SafeToCall PR contract check",
https://github.com/marketplace/actions/safetocall-pr-contract-check; source and full input list:
https://github.com/safetocall/pr-contract-check).
On each pull request it reads the diff, works out the chain of each added address with similar rules, checks each
one, writes one PR comment with the same kind of table, and fails the job on `stop` (configurable). Create the
workflow file if the user agrees, not before:

```yaml
# .github/workflows/safetocall.yml
on: pull_request
permissions: { contents: read, pull-requests: write }
jobs:
  safetocall:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with: { fetch-depth: 2 }
      - uses: safetocall/pr-contract-check@v0
        with: { default-chain: "8453" }
```

- `default-chain` is optional: without it, an address with no chain hint is listed, not checked. Pin a release
  tag or commit SHA instead of `@v0` if the repository pins its actions.
- Use the `pull_request` event, not `pull_request_target`.
- Without a key the action uses the keyless tier (condensed answers, at most 10 addresses per run). A key is
  optional, from a repository secret: `api-key: ${{ secrets.SAFETOCALL_API_KEY }}`.

## The free answer is condensed

Without a key, the remote MCP returns a condensed answer: the verdict, the reason and what was not checked. That
is enough to sort the addresses for review, but not to explain a `caution` or `stop` row in detail; the facts and
evidence links are in the full answer (field meanings: https://safetocall.xyz/llms.txt). If the reviewer needs
them, tell the user the options and let them choose; do not create a key, pay, or edit their MCP configuration
yourself:

- a free developer key (`POST https://safetocall.xyz/v1/keys/free`, no account, 100 checks a day) or a check-pack
  key, sent as the header `Authorization: Bearer <key>` on the MCP connection. Keep the key in the MCP client
  configuration or a secret store, never in the repository;
- the pay-per-call HTTP route over x402: `GET https://safetocall.xyz/v1/check?chain_id=...&address=...`.

## Example

User: "Review this branch before I open the PR: does it add any contract addresses I should look at?"

After steps 1 to 4 (answers recorded from the keyless MCP and the demo route on 2026-12-14), the report looks
like this:

> | Address | Chain (from) | Where | Verdict | Top reason | not_checked |
> |---|---|---|---|---|---|
> | `0x348BB716bc4378560cD269F4A039aba957E24d1B` | Ethereum, 1 (parent key "ethereum") | `config/addresses.json:7` | **stop** | simulated sell reverts (honeypot): Error(transfer failed) | 15 |
> | `0xcA2E8f1F656CD25C01F05d0b243Ab1ecd4a8ffb6` | Ethereum, 1 (path `deployments/ethereum/`) | `deployments/ethereum/acl.json:2` | **caution** | upgrade authority 0xB6D6...1Ef3 is a contract of a type not identified | 9 |
> | `0x2626664c2603336E57B271c5C0b26F421741e481` | Base, 8453 (parent key "base") | `config/addresses.json:4`, `.env.example:2` | no flags found in the checks that ran | no warning signal found in the checks that ran | 10 |
>
> **Needs a human look:** the `stop` row (a simulated sell of this token reverts) and the `caution` row (the
> contract that can upgrade it is of a type SafeToCall did not identify). Not checked for these include role-based
> permissions and the contracts they call.
>
> **Not sent:** `0x0000...0000` in `config/addresses.json:8` (zero address);
> `0x4200...0006` in `config/addresses.json:3` (already on a removed line: reformatted, not new);
> `0x8AC7...580d` in `test/fixtures/a.json:1` (test fixture).
>
> Addresses built at run time are not in the diff. A verdict describes the contract at the time of the check.
> To check every future pull request the same way, I can add the SafeToCall PR contract check action to
> `.github/workflows/`. Want me to?
