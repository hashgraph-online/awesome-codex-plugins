# <img src="https://safetocall.xyz/logo.png" alt="SafeToCall logo" width="32" height="32"> safetocall-plugins

Part of [SafeToCall](https://safetocall.xyz): check the contract before your agent sends. Read-only; not an audit.

[SafeToCall](https://safetocall.xyz) agent skill and plugin, in one repo, for Claude Code, Codex, Gemini CLI, GitHub Copilot, Cursor/Grok
Build and other agents that read [Agent Skills](https://agentskills.io).

The skill `check-before-send` runs a read-only check of one EVM contract before you send a transaction to it:
recent code change (proxy upgrade), queued timelock change and its ETA, and who can change the contract (single key,
multisig, timelock). Verdicts are `no_flags_found`, `caution` or `stop`, and every answer lists `not_checked[]`.
It is not an audit, not a scam scanner and not financial advice. It never signs, sends or approves anything.

Chains: Ethereum, Base, Arbitrum One, Optimism, Polygon, BNB Smart Chain.

## Install

| Agent | Command | What you get |
|---|---|---|
| Any skills-aware agent ([skills.sh](https://skills.sh)) | `npx skills add AvrahamAdvisory/safetocall-plugins --skill check-before-send` | skill (pick agents with `-a`, e.g. `-a codex -a cursor`) |
| Claude Code | `claude plugin marketplace add AvrahamAdvisory/safetocall-plugins` then `claude plugin install safetocall@safetocall` | skill + MCP server |
| Codex | `codex plugin marketplace add AvrahamAdvisory/safetocall-plugins` then `codex plugin add safetocall@safetocall` | skill + MCP server |
| Gemini CLI | `gemini extensions install https://github.com/AvrahamAdvisory/safetocall-plugins` | skill + MCP server |
| GitHub Copilot (VS Code, CLI, coding agent) | `gh skill install AvrahamAdvisory/safetocall-plugins check-before-send` | skill in `.agents/skills/` |
| Cursor / Grok Build, OpenCode, Cline, Goose, ... | `npx skills add AvrahamAdvisory/safetocall-plugins --skill check-before-send -a <agent>` | skill |
| Manual | copy `skills/check-before-send/` into your agent's skills folder (`.claude/skills/`, `.agents/skills/`, `.github/skills/`, ...) | skill |

The skill works without the MCP server: when the tool is not connected, it tells the agent to make one HTTP POST
to the same free endpoint with curl, PowerShell or Python (see
[`references/http-fallback.md`](skills/check-before-send/references/http-fallback.md)).

To add only the MCP server to any client: `https://safetocall.xyz/mcp` (streamable HTTP, no account), one read-only
tool `check_contract_before_send(chain_id, address)`. The remote MCP is free and rate-limited per IP.

## Layout

```
skills/check-before-send/SKILL.md            the skill (Agent Skills format)
skills/check-before-send/references/         answer fields, HTTP fallback
skills/check-before-send/agents/openai.yaml  Codex UI metadata + MCP dependency
.claude-plugin/plugin.json, marketplace.json Claude Code plugin + marketplace (plugin root = repo root)
.mcp.json                                    MCP server for Claude Code
plugin.json, mcp.json, assets/               portable plugin (agent-plugins.org; Codex/ChatGPT/Copilot)
.codex-plugin/plugin.json                    Codex legacy manifest (same content; the root plugin.json wins)
.agents/plugins/marketplace.json             Codex marketplace
gemini-extension.json                        Gemini CLI extension (bundles skills/)
skills.sh.json                               skills CLI discovery path
```

There is one copy of the skill; every host reads `skills/`. No install scripts, no hooks, no executables. The only
host contacted is `safetocall.xyz`. Releases are git tags `safetocall--vX.Y.Z`.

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
