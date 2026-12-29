# Security Policy

## Scope and threat model

`hyperliquid-api-mcp` is strictly read-only. It queries public Hyperliquid mainnet and testnet market data and public `0x` address state via `@siebly/hyperliquid-api` without requiring private keys, API secrets, or signing permissions.

## Guidance if you fork or extend for trading

If you extend this server to submit signed exchange actions:

1. Use a dedicated Hyperliquid API/agent wallet with zero withdrawal permissions rather than your main wallet key.
2. Grant only the minimum permissions needed for the required capabilities.
3. Enforce strict IP whitelists wherever exchange API keys are used.
4. Keep private keys and secrets out of MCP client JSON files committed to source control; pass them through environment variables or a secret manager.

## Reporting a vulnerability

Please open a private security advisory on GitHub or report the issue via the repository's issue tracker without including live credentials or sensitive payloads.
