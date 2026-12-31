# Carbium for Grok Build

The guide in your language: [Español](https://carbium.sh/es/sdk/plugins) · [日本語](https://carbium.sh/ja/sdk/plugins) · [Português](https://carbium.sh/pt/sdk/plugins) · [한국어](https://carbium.sh/ko/sdk/plugins) · [简体中文](https://carbium.sh/zh/sdk/plugins) · [Bahasa Indonesia](https://carbium.sh/id/sdk/plugins) · [Deutsch](https://carbium.sh/de/sdk/plugins) · [Français](https://carbium.sh/fr/sdk/plugins) · [Italiano](https://carbium.sh/it/sdk/plugins)

Solana mainnet for your coding agent, from [Carbium](https://carbium.sh). The plugin holds two skills and one MCP
server.

## What you get

- **Start with no key.** Docs search, quotes, prices and eight Solana read methods answer at once, at up to 30 calls a
  minute per IP address.
- **Quote and router.** First on Solana for quoting new coins: 99.5 percent of the quote requests in
  [OpenChainBench's public test](https://openchainbench.com/benchmarks/token-quote-coverage/solana) came back with a
  price over 24 hours, read on 24 December 2026. One call quotes a route across 32 on-chain venue families, and one
  more returns an unsigned transaction for your own wallet.
- **Carbon Stream.** Slots, accounts, transactions and blocks over Yellowstone gRPC, filtered on the server. It works
  with the common Yellowstone clients, on the DEV, BUSINESS and PRO plans.
- **Webhooks.** A signed HTTPS POST for each finalized transaction that touches your addresses, with retries and a
  delivery log, on the DEV, BUSINESS and PRO plans.
- **RPC, DAS and WebSocket** on the same key and the same domain.

The skills teach the agent every one of these. The MCP server lets it call the docs search, RPC, DAS and the quote and
router itself. It never holds a private key, signs or sends.

| Part | What it is |
|---|---|
| `carbium-solana-api` | skill: RPC, DAS, WebSocket, Carbon Stream, quote and router, webhooks and the account API |
| `carbium-dca` | skill: the DCA API |
| `carbium` | MCP server: [`@carbium/mcp`](https://www.npmjs.com/package/@carbium/mcp), started with `npx` at an exact version; needs Node 22.12 or later |

## Install

In the terminal:

```sh
grok plugin marketplace add carbium-sh/skills
grok plugin install carbium --trust
```

In the desktop app, open "Customize", import `carbium-sh/skills` with "From GitHub Repository", then install `carbium`.

Then ask: "Get a quote for 1 SOL to USDC on Carbium and explain the route".

## Keys

Every key is optional. Set it in the environment Grok Build starts from, then restart it. No key goes in a plugin file.

| Variable | What it adds |
|---|---|
| `CARBIUM_KEY` | A service key (`c_serv_`), free at [carbium.sh](https://carbium.sh): every read method the RPC serves, DAS, and quotes at your plan's rate. Quotes with a key need its quote scope and the free Quote module on the account. |
| `CARBIUM_ACCOUNT_KEY` | An account key (`c_acct_`): lets the agent read your usage, balance, keys and webhooks. A read-only key is enough. |

## Hosts it calls

- `services.carbium.sh`: RPC, DAS, quote and router. Gets `CARBIUM_KEY` when it is set.
- `carbium.sh`: the docs, with no key, and the account API, with `CARBIUM_ACCOUNT_KEY` when it is set.
- `registry.npmjs.org`: `npx` downloads the server from it.

The skills also describe `dex.carbium.io`, the DCA API. The MCP server here does not call it.

## Links

[API docs](https://carbium.sh/docs) | [Plans](https://carbium.sh/pricing.md) | [Source and issues](https://github.com/carbium-sh/skills) | support@carbium.sh
