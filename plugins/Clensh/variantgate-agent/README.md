# VariantGate approvals for Codex

A Codex plugin that asks a person before Codex runs a shell command. The person approves or denies it from the VariantGate inbox, Slack, Teams, Telegram or email, and standing rules answer the routine commands. Every decision is recorded.

## Install

You need a VariantGate workspace (free for 100 requests a month, at [variantgate.com](https://variantgate.com/login)). Sign in once from the terminal, or set `VARIANTGATE_KEY` to an agent key from the Agents page:

```sh
npx -y https://variantgate.com/sdk/variantgate-agent-0.27.0.tgz login
codex plugin marketplace add Clensh/variantgate-agent
codex plugin add variantgate@variantgate
```

Then start Codex and trust the hook under `/hooks`. Codex runs no plugin hook until you do.

## What it does

- A `PreToolUse` hook for `Bash` runs the open-source `variantgate` command from [`packages/agent`](../../packages/agent) through `npx`, pinned to one version. It sends the command and its folder to the approvals API and waits up to two minutes for an answer.
- A yes lets the command run. A no, no answer in time, a missing key or an unreachable approvals service blocks it, and Codex is told why.
- Two skills: `adding-approvals-to-code` for putting approval checks in an agent you are building, and `asking-for-approval`, which needs the approvals MCP server from the [Codex guide](https://variantgate.com/docs/integrations/codex).

If you also added the hook to `~/.codex/config.toml` with `variantgate setup codex`, remove that entry: with both, every command is asked about twice.

Security policy: [SECURITY.md](SECURITY.md). License: MIT.
