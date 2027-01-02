# <img src="https://safetocall.xyz/logo.png" alt="SafeToCall logo" width="32" height="32"> safetocall-plugins

Part of [SafeToCall](https://safetocall.xyz): token and contract risk check for AI agents before a swap, approval or
deposit: honeypot and rug-pull signals (owner powers; on Ethereum, Base and Arbitrum also a simulated buy/sell and taxes), recent proxy upgrades, queued
timelock changes, who can change the contract. Read-only. Not an audit; every answer lists `not_checked[]`.

[SafeToCall](https://safetocall.xyz) agent skill and plugin, in one repo, for Claude Code, Codex, Gemini CLI, GitHub Copilot, Cursor/Grok
Build and other agents that read [Agent Skills](https://agentskills.io).

## Skills

| Skill | What it does |
|---|---|
| [`review-diff-contract-addresses`](skills/review-diff-contract-addresses/SKILL.md) | Reviews the current branch before it is merged. Lists the EVM contract addresses the branch adds (`git diff` against the base branch, plus untracked files), works out the chain of each one from the code and config around it, checks each with SafeToCall and reports one table: address, chain, verdict, top reason, `not_checked` count. `stop` and `caution` rows are marked for a human look; the skill does not edit addresses or approve the merge. It can then add the [SafeToCall PR contract check](https://github.com/marketplace/actions/safetocall-pr-contract-check) GitHub Action, which runs the same check on every pull request and fails on `stop`. |
| [`check-before-send`](skills/check-before-send/SKILL.md) | Read-only check of one EVM contract before you send a transaction to it: recent code change (proxy upgrade), queued timelock change and its ETA, and who can change the contract (single key, multisig, timelock). |

Verdicts are `no_flags_found`, `caution` or `stop`, and every answer lists `not_checked[]`. Neither skill is an
audit, a phishing scanner or financial advice. Neither signs, sends or approves anything. The keyless remote MCP
returns a condensed answer (verdict, reason, `not_checked[]`); the full answer with facts and evidence links needs
a key on the MCP connection (a free developer key or a check-pack key) or the pay-per-call HTTP route, as described
in each skill.

Chains: Ethereum, Base, Arbitrum One, Optimism, Polygon, BNB Smart Chain; the MCP tool also answers for Robinhood
Chain (4663).

The MCP tool `check_contract_before_send` (bundled with the plugin) also returns the token checks for an ERC-20
address: owner powers and, on Ethereum, Base and Arbitrum only, a simulated buy/sell and taxes.

## Use it for

- **Check a token before a swap** - owner powers; on Ethereum, Base and Arbitrum also a simulated buy and sell and taxes: [safetocall.xyz/check/before-swap](https://safetocall.xyz/check/before-swap)
- **Is this token a honeypot?** - if the simulated sell reverts, the verdict is `stop`: [safetocall.xyz/check/honeypot](https://safetocall.xyz/check/honeypot)
- **Rug pull check** - what the owner can still do (mint, pause, blacklist, change fees) and the liquidity: [safetocall.xyz/check/rug-pull](https://safetocall.xyz/check/rug-pull)
- **Token risk check for an AI agent**: [safetocall.xyz/check/token-risk](https://safetocall.xyz/check/token-risk)
- **Check the spender before an approve** - recent upgrade, queued timelock change, single key / multisig / timelock: [safetocall.xyz/check/before-approve](https://safetocall.xyz/check/before-approve)
- **Contract upgrade check** - was the code changed recently (proxy upgrade), who can upgrade it: [safetocall.xyz/check/contract-upgrade](https://safetocall.xyz/check/contract-upgrade)
- **Timelock check** - queued changes and when they can execute: [safetocall.xyz/check/timelock](https://safetocall.xyz/check/timelock)
- **Any contract before a transaction**: [safetocall.xyz/check/before-transaction](https://safetocall.xyz/check/before-transaction)

## Install

| Agent | Command | What you get |
|---|---|---|
| Any skills-aware agent ([skills.sh](https://skills.sh)) | `npx skills add AvrahamAdvisory/safetocall-plugins --skill review-diff-contract-addresses` (or `--skill check-before-send`) | skill (pick agents with `-a`, e.g. `-a codex -a cursor`) |
| Claude Code | `claude plugin marketplace add AvrahamAdvisory/safetocall-plugins` then `claude plugin install safetocall@safetocall` | skill + MCP server |
| Codex | `codex plugin marketplace add AvrahamAdvisory/safetocall-plugins` then `codex plugin add safetocall@safetocall` | skill + MCP server |
| Gemini CLI | `gemini extensions install https://github.com/AvrahamAdvisory/safetocall-plugins` | skill + MCP server |
| GitHub Copilot (VS Code, CLI, coding agent) | `gh skill install AvrahamAdvisory/safetocall-plugins review-diff-contract-addresses` (or `check-before-send`) | skill in `.agents/skills/` |
| Cursor / Grok Build, OpenCode, Cline, Goose, ... | `npx skills add AvrahamAdvisory/safetocall-plugins --skill <skill name> -a <agent>` | skill |
| Manual | copy `skills/<skill name>/` into your agent's skills folder (`.claude/skills/`, `.agents/skills/`, `.github/skills/`, ...) | skill |

The skills work without the MCP server: when the tool is not connected, they tell the agent to make one HTTP POST
per address to the same free endpoint (see
[`references/http-fallback.md`](skills/check-before-send/references/http-fallback.md)). The plugin installs (Claude
Code, Codex, Gemini CLI, Copilot plugin) include both skills and the MCP server.

To add only the MCP server to any client: `https://safetocall.xyz/mcp` (streamable HTTP, no account), one read-only
tool `check_contract_before_send(chain_id, address)`. The remote MCP is free and rate-limited per IP.

## Layout

```
skills/review-diff-contract-addresses/       skill: review the contract addresses a branch adds (Agent Skills format)
  references/extract-added-addresses.md      read-only commands (Bash/Perl, PowerShell, Python) that list added addresses
  agents/openai.yaml                         Codex UI metadata + MCP dependency
skills/check-before-send/SKILL.md            skill: check one contract before a send (Agent Skills format)
skills/check-before-send/references/         answer fields, HTTP fallback
skills/check-before-send/agents/openai.yaml  Codex UI metadata + MCP dependency
.claude-plugin/plugin.json, marketplace.json Claude Code plugin + marketplace (plugin root = repo root)
.mcp.json                                    MCP server for Claude Code
plugin.json, mcp.json, assets/               portable plugin (agent-plugins.org; Codex/ChatGPT/Copilot)
.codex-plugin/plugin.json                    Codex legacy manifest (same content; the root plugin.json wins)
.agents/plugins/marketplace.json             Codex marketplace
gemini-extension.json                        Gemini CLI extension (bundles skills/)
skills.sh.json                               skills CLI discovery path
plugins/safetocall-diff-review/              path-scoped plugin: review-diff-contract-addresses + MCP server, nothing else
```

Every host reads `skills/`; `plugins/safetocall-diff-review/skills/` holds an identical copy of
`review-diff-contract-addresses` for that plugin's own listing. No install scripts, no hooks, no executables. Network:
`safetocall.xyz` for the checks, nothing else; the branch review may also run `git fetch` against your own git
remote to get the base branch. Releases are git tags `safetocall--vX.Y.Z`.

## What the answer means

`no_flags_found` = none of the checks that ran raised a flag, nothing more. Unknown facts are `null` with a reason
in `unknowns[]`. The decision to send a transaction stays with the user.

## Badge

If your agent runs this check before it sends, swaps into or approves a contract, you can show it in your README:

![checks contracts before sending: SafeToCall](assets/pre-send-check.svg)

```markdown
[![checks contracts before sending: SafeToCall](https://safetocall.xyz/badge/pre-send-check.svg)](https://safetocall.xyz/docs)
```

The badge describes what your agent does. It says nothing about any contract. A small working example:
[safetocall-demo-agent](https://github.com/AvrahamAdvisory/safetocall-demo-agent) (refuses on `stop`, asks on
`caution`, dry run only).

Docs: https://safetocall.xyz/docs - Support: https://safetocall.xyz/support - Security reports: privately via the
Security tab of this repo (see [SECURITY.md](SECURITY.md)).
