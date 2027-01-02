# hyperliquid-api-mcp

[![npm version](https://img.shields.io/npm/v/hyperliquid-api-mcp.svg)](https://www.npmjs.com/package/hyperliquid-api-mcp)
[![CI](https://github.com/harbourlark/hyperliquid-api-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/harbourlark/hyperliquid-api-mcp/actions/workflows/ci.yml)
[![Licence: MIT](https://img.shields.io/badge/Licence-MIT-blue.svg)](https://github.com/harbourlark/hyperliquid-api-mcp/blob/main/package.json)
[![Node.js >= 20](https://img.shields.io/badge/node-%3E%3D20-brightgreen.svg)](https://nodejs.org/)
[![hyperliquid-api-mcp MCP server](https://glama.ai/mcp/servers/harbourlark/hyperliquid-api-mcp/badges/score.svg)](https://glama.ai/mcp/servers/harbourlark/hyperliquid-api-mcp)
[![Official MCP Registry](https://img.shields.io/badge/MCP%20Registry-io.github.harbourlark%2Fhyperliquid--api--mcp-1f6feb)](https://registry.modelcontextprotocol.io/v0/servers?search=harbourlark)

A lightweight, strictly read-only Model Context Protocol (MCP) server for querying live Hyperliquid perpetual and spot market data, L2 order books, funding rates, OHLCV candles, recent trades, and public `0x` account state from Claude Desktop, Claude Code, OpenAI Codex CLI, Gemini CLI, OpenCode, Cursor, Windsurf, VS Code, or any MCP-compatible client.

Built in TypeScript on top of [`@siebly/hyperliquid-api`](https://github.com/sieblyio/hyperliquid-api) ([Hyperliquid API SDK documentation](https://docs.siebly.com/hyperliquid/), [Siebly overview](https://siebly.io/sdk/hyperliquid/javascript), [siebly.com](https://siebly.com)) and `@modelcontextprotocol/sdk`.

Need cross-exchange market data beyond Hyperliquid? See the companion multi-exchange MCP server [`crypto-exchange-mcp-server`](https://github.com/harbourlark/crypto-exchange-mcp-server), which covers all 10 active [Siebly](https://siebly.com) TypeScript SDKs (`@siebly/hyperliquid-api`, `binance`, `bybit-api`, `okx-api`, `bitget-api`, `kucoin-api`, `gateio-api`, `coinbase-api`, `@siebly/kraken-api`, and `@siebly/htx-api`).

## Why use this server

- **Zero API keys required**: connects to Hyperliquid public mainnet or testnet endpoints through `@siebly/hyperliquid-api` with no wallet private keys or secrets.
- **28 focused, typed tools**: Zod-validated inputs for mids, L2 books, perp contexts, funding history, cross-venue predicted funding, candles, trades, public `0x` account inspection, portfolio and account history, order slippage estimates, funding rate screening, and order book imbalance.
- **HIP-3 market coverage**: `get_all_mids`, `get_perp_market_summary`, `get_top_funding_rates`, `get_account_summary` and `get_open_orders` include every HIP-3 perp DEX by default, and an optional `dex` limits them to one HIP-3 DEX.
- **Built-in market analysis**: estimate market order slippage from the live L2 book, screen the highest positive and most negative funding rates, and measure bid versus ask liquidity.
- **Single-command install**: runs directly via `npx -y hyperliquid-api-mcp` on Node.js 20+ with no build step.

## Quick start (npx)

Requires Node.js 20+.

```bash
npx -y hyperliquid-api-mcp
```

### Claude Desktop

Add to `claude_desktop_config.json` (also saved in [`examples/claude_desktop_config.json`](./examples/claude_desktop_config.json)):

```json
{
  "mcpServers": {
    "hyperliquid": {
      "command": "npx",
      "args": ["-y", "hyperliquid-api-mcp"]
    }
  }
}
```

### Claude Code

```bash
claude mcp add hyperliquid -- npx -y hyperliquid-api-mcp
```

### OpenAI Codex CLI

```bash
codex mcp add hyperliquid -- npx -y hyperliquid-api-mcp
```

### Gemini CLI

Install directly as a Gemini CLI extension:

```bash
gemini extensions install https://github.com/harbourlark/hyperliquid-api-mcp
```

Or add manually to `~/.gemini/settings.json`:

```json
{
  "mcpServers": {
    "hyperliquid": {
      "command": "npx",
      "args": ["-y", "hyperliquid-api-mcp"]
    }
  }
}
```

### OpenCode

Add to `opencode.json`:

```json
{
  "mcp": {
    "hyperliquid": {
      "type": "local",
      "command": ["npx", "-y", "hyperliquid-api-mcp"]
    }
  }
}
```

### Cursor

Add to `.cursor/mcp.json` (also saved in [`examples/cursor-mcp.json`](./examples/cursor-mcp.json)):

```json
{
  "mcpServers": {
    "hyperliquid": {
      "command": "npx",
      "args": ["-y", "hyperliquid-api-mcp"]
    }
  }
}
```

### Kiro

[![Add to Kiro](https://kiro.dev/images/add-to-kiro.svg)](https://kiro.dev/launch/mcp/add?name=hyperliquid&config=%7B%22command%22%3A%22npx%22%2C%22args%22%3A%5B%22-y%22%2C%22hyperliquid-api-mcp%22%5D%2C%22disabled%22%3Afalse%2C%22autoApprove%22%3A%5B%5D%7D)

Or add the server to `~/.kiro/settings/mcp.json` (all projects) or `.kiro/settings/mcp.json` (one project):

```json
{
  "mcpServers": {
    "hyperliquid": {
      "command": "npx",
      "args": ["-y", "hyperliquid-api-mcp"],
      "disabled": false,
      "autoApprove": []
    }
  }
}
```

### VS Code

Add to `.vscode/mcp.json` (also saved in [`examples/vscode-mcp.json`](./examples/vscode-mcp.json)):

```json
{
  "servers": {
    "hyperliquid": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "hyperliquid-api-mcp"]
    }
  }
}
```

### Windsurf

Add the same `mcpServers.hyperliquid` block shown above to your Windsurf `mcp_config.json`.

### Zed

Add the server under `context_servers` in your Zed `settings.json` (or via **Settings > AI > MCP Servers > Add Local Server**):

```json
{
  "context_servers": {
    "hyperliquid": {
      "command": "npx",
      "args": ["-y", "hyperliquid-api-mcp"],
      "env": {}
    }
  }
}
```

### Test interactively with MCP Inspector

```bash
npx @modelcontextprotocol/inspector npx -y hyperliquid-api-mcp
```

## Tools reference

All 47 tools return pretty-printed JSON payloads with `network: "mainnet" | "testnet"` and structured `isError: true` responses on failure.

| Tool | Parameters | Description |
| --- | --- | --- |
| `get_all_mids` | `coins?: string[]`, `dex?: string` | Live mid prices across default perp, spot, outcome and all HIP-3 markets (optional coin filter, or one HIP-3 `dex`). |
| `get_order_book` | `coin: string`, `depth?: 1..20` (default `10`), `nSigFigs?: 2 | 3 | 4 | 5` | Live L2 order book snapshot with bids, asks, and exchange timestamp. |
| `get_perp_market_summary` | `coins?: string[]`, `limit?: 1..100` (default `20`), `dex?: string` | Perp metadata and live asset contexts (mark/oracle/mid price, funding, open interest, 24h notional volume) across the default DEX and all HIP-3 DEXs, sorted by 24h volume. |
| `get_funding_history` | `coin: string`, `hours?: 1..720` (default `24`) | Historical hourly funding rates for a perpetual market. |
| `get_predicted_fundings` | `coins?: string[]` | Predicted funding rates across venues (defaults to first 25 entries when unfiltered). |
| `get_candles` | `coin: string`, `interval: 1m..1M`, `hours?: 1..2160` (default `24`) | OHLCV candle snapshots supporting `1m`, `3m`, `5m`, `15m`, `30m`, `1h`, `2h`, `4h`, `8h`, `12h`, `1d`, `3d`, `1w`, and `1M`. |
| `get_recent_trades` | `coin: string`, `limit?: 1..100` (default `20`) | Most recent public trades for a coin. |
| `get_account_summary` | `user: 0x...`, `dex?: string` | Public perp margin summary, open positions on the default DEX and every HIP-3 DEX, and spot balances for any 42-character `0x` EVM address. |
| `get_open_orders` | `user: 0x...`, `dex?: string` | Currently open orders, including HIP-3 DEX orders, for any public `0x` EVM address. |
| `get_user_fills` | `user: 0x...`, `limit?: 1..100` (default `25`) | Recent public trade fills for any `0x` EVM address. |
| `get_portfolio` | `user: 0x...`, `period?: day \| week \| month \| allTime \| perpDay \| perpWeek \| perpMonth \| perpAllTime`, `maxPoints?: 0 \| 2..100` | Historical account value, PnL and trading volume for a public wallet or vault. |
| `get_account_history` | `user: 0x...`, `kind: fills \| funding \| ledger`, `days?: 1..365` or `start`, `end`, `coin`, `ledgerTypes`, `limit?: 0..100`, `offset?` | Paginated fills, funding payments or ledger events, with summaries over the requested window. |
| `estimate_order_slippage` | `coin: string`, `side: buy \| sell`, `size?: number` or `notionalUsd?: number`, `nSigFigs?: 2 \| 3 \| 4 \| 5` | Walks the live L2 book to estimate VWAP fill price, best bid and ask, spread in bps, slippage versus mid in bps, price impact versus the best price, levels walked, and base tier maker and taker fees. |
| `get_top_funding_rates` | `limit?: 1..50` (default `10`), `minDayNotionalVolumeUsd?: number`, `minOpenInterestUsd?: number`, `dex?: string` | Highest positive and most negative live hourly and annualised funding rates across the default DEX and all HIP-3 DEXs, with mark price, open interest, and 24h notional volume. |
| `get_order_book_imbalance` | `coin: string`, `depth?: 1..20` (default `10`), `bandBps?: number`, `nSigFigs?: 2 \| 3 \| 4 \| 5` | Resting bid and ask depth in coin units and USD, imbalance ratio from -1 to 1, spread in bps, and optional imbalance within a price band around the mid. |
| `get_spot_markets` | `search?`, `quote?`, `limit?: 1..100`, `offset?` | Paginated Spot markets with readable pairs, token IDs, prices, volume and supply. |
| `get_vault_details` | `vaultAddress: 0x...`, `user?: 0x...`, `followersLimit?: 0..50` | Public vault details, followers, default perpetual DEX positions and portfolio values. |
| `get_vaults_and_staking` | `user: 0x...`, `limit?: 0..100` | Public vault deposits, led vaults, HYPE staking, validator delegations and staking history. |
| `get_subaccounts` | `user: 0x...`, `limit?: 1..50`, `offset?` | Paginated subaccounts with Spot balances and perpetual positions on every DEX. |
| `get_prediction_markets` | `search?`, `venue?`, `question?`, `limit?: 1..50`, `offset?` | Paginated HIP-4 prediction markets with prices for both sides and parent questions. |
| `get_prediction_market_details` | `outcome: number`, `depth?: 1..20` | Prediction market order book, recent trades, related outcomes or settlement payouts. |
| `get_prediction_market_account` | `user: 0x...`, `limit?: 1..50`, `offset?` | Public prediction market holdings, valuations, mergeable pairs and open orders. |
| `get_twap_history` | `user: 0x...`, `coin?`, `limit?: 1..50`, `offset?` | Public TWAP orders with execution progress, average price and recent slice fills. |
| `get_order_history` | `user: 0x...`, `coin?`, `status?`, `side?: buy or sell`, `limit?: 1..50`, `offset?` | Paginated order history with the latest status of each order. |
| `get_order_details` | `user: 0x...`, `orderId` | One order by order ID or client order ID, with fills and average fill price. |
| `get_token_details` | `token` | Spot token supply, market capitalisation, deployer, HyperEVM contract and trading pairs. |
| `get_lending` | `token?`, `user?: 0x...`, `interestDays?: 0..30` | Lending reserves and interest rates, with optional public account positions and interest history. |
| `compare_candles` | `coins`, optional interval and hours | Compare closed candles across up to 10 markets: price changes, volume, volatility, drawdown and correlation. |
| `get_validators` | optional search, user, status, period, sort, maxCommissionPct, limit, offset | Compare Hyperliquid validators by stake, uptime, predicted staking APR and commission, with optional public account delegations. |
| `get_technical_indicators` | `coins`, optional `intervals`, `history`: 0..20 | SMA, EMA, RSI, MACD, Bollinger Bands, ATR and relative volume from closed candles across multiple timeframes. |
| `watch_live_markets` | `coins`, optional `durationSeconds`: 1..30, `channels`, `interval`, `minTradeNotional`, `limit` | Capture live WebSocket data for up to 5 markets: trade flow, top taker wallets, spreads, order book depth, funding, open interest and candles. |
| `get_market_specifications` | `markets`, optional `priceRounding`, `sizeRounding` | Get asset IDs, price and size increments, minimum orders, margin tiers and open interest caps for up to 10 markets, and preview rounded orders. |
| `get_account_access` | `user`, optional `wallet`, `expiryWarningDays`: 1..90 | Inspect account role, request limits, API wallet expiry and multisig configuration. |
| `search_markets` | optional `query`, `category`, `dexs`, `minVolume`, `includeDelisted`, `sort`, `limit`, `offset`, `includeDescriptions` | Find perpetual markets by name, keyword or category across the default DEX and HIP-3 DEXs, with current market data. |
| `get_perp_dexs` | optional `dex`, `limit`: 1..20, `marketLimit`: 1..50 | List perpetual DEXs with deployers, collateral, open interest limits, net deposits and exchange status. |
| `watch_live_accounts` | `users`, optional `durationSeconds`: 1..30, `channels`, `coins`, `dexs`, `limit`: 1..50, `stopOnActivity`, `includeInitialData` | Monitor live positions, fills, orders, Spot balances, funding, ledger entries and TWAPs for up to 5 public accounts. |
| `analyse_position_risk` | `users`, optional `dexs`, `scenarios`, `liquidationWarningPct`, `coins`, `sort`, `limit`: 0..100, `offset` | Analyse exposure, maintenance margin, liquidation distance, protective orders, funding and price-change scenarios for up to 3 public accounts. |
| `get_volume_profile` | `coins`, optional `interval`, `hours`, `endTime`, `bins`, `valueAreaPct` | Estimate volume profiles, point of control, value areas and VWAP from closed candles for up to 5 markets. |
| `get_fibonacci_retracement` | `coins`, optional `intervals`, `count`, `pivot`, `direction`, `endTime`, `from`, `to` | Calculate Fibonacci retracements and extensions for up to 5 markets across multiple timeframes. |
| `get_rsi_divergence` | `coins`, optional `intervals`, `count`, `period`, `pivot`, `source`, `types`, `minChange`, `endTime`, `limit`, `includeSeries` | Detect regular and hidden RSI divergence for up to 5 markets across multiple timeframes. |
| `get_golden_cross` | `coins`, optional `intervals`, `count`, `fast`, `slow`, `average`, `endTime`, `limit`, `includeSeries` | Detect golden crosses and death crosses between moving averages for up to 5 markets across multiple timeframes. |
| `get_macd` | `coins`, optional `intervals`, `count`, `fast`, `slow`, `signal`, `pivot`, `endTime`, `limit`, `includeSeries` | Calculate MACD, signal line and zero-line crosses and regular MACD divergence for up to 5 markets across multiple timeframes. |
| `get_support_resistance` | `coins`, optional `intervals`, `count`, `pivot`, `tolerance`, `endTime`, `limit`, `maxZones`, `includeSeries` | Find support and resistance zones, breakouts, retests and classic pivot points for up to 5 markets across multiple timeframes. |
| `get_order_blocks` | `coins`, optional `intervals`, `count`, `structure`, `displacement`, `endTime`, `limit`, `maxZones`, `includeSeries` | Detect bullish and bearish order blocks, retests and breaker blocks for up to 5 markets across multiple timeframes. |
| `get_fair_value_gaps` | `coins`, optional `intervals`, `count`, `minSize`, `endTime`, `limit`, `maxZones`, `includeSeries` | Detect bullish and bearish fair value gaps, fills and inverse fair value gaps for up to 5 markets across multiple timeframes. |
| `get_head_and_shoulders` | `coins`, optional `intervals`, `count`, `shoulderTolerance`, `endTime`, `limit`, `maxPatterns`, `includeSeries` | Detect head and shoulders and inverse patterns, neckline breakouts and retests for up to 5 markets across multiple timeframes. |
| `get_trend_lines` | `coins`, optional `intervals`, `count`, `tolerance`, `endTime`, `limit`, `maxPatterns`, `includeSeries` | Draw rising and falling trend lines and channels and detect breakouts for up to 5 markets across multiple timeframes. |


### Coin names

Every coin argument is resolved with the SDK [`resolveAsset()`](https://docs.siebly.com/hyperliquid/) helper from `@siebly/hyperliquid-api`, which knows perpetual, spot, HIP-3 and outcome markets.

- Perpetual markets use the base ticker, for example `BTC`, `ETH`, `HYPE` or `kPEPE`, not `BTCUSDT`.
- Spot pairs use `PURR/USDC`, the pair name such as `HYPE/USDC`, or the `@<index>` form, for example `@107` for HYPE/USDC. Responses report the canonical name, so `HYPE/USDC` returns `@107`.
- HIP-3 perp markets use `<dex>:<coin>`, for example `xyz:NVDA`. A bare HIP-3 ticker such as `NVDA` is not a market on its own; the error or `hint` names the full markets that use it (`xyz:NVDA` or `io:NVDA`).
- Letter case is ignored everywhere, so `btc`, `kpepe`, `hype/usdc` and `XYZ:nvda` resolve to `BTC`, `kPEPE`, `@107` and `xyz:NVDA`.
- Delisted perpetuals such as `MATIC` return an error saying the market is delisted, instead of an empty order book or an empty candle list.
- An unknown coin returns an error that names the coin and lists the accepted formats. In the `coins` filters, coins that did not match are listed in `unmatchedCoins` with a `hint`. An unknown `dex`, or an unknown DEX prefix in a coin, returns an error listing the known HIP-3 DEX names. `dex` also accepts upper case, for example `XYZ`.

### HIP-3 markets

HIP-3 builder deployed perpetual DEXs (`xyz`, `io`, `para` and others) list markets such as `xyz:XYZ100`, `xyz:NVDA` and `io:TSLA`. On 28 December 2026 there were 391 active perpetuals: 177 on the default DEX and 214 on HIP-3 DEXs.

- `get_all_mids`, `get_perp_market_summary` and `get_top_funding_rates` cover the default DEX and every HIP-3 DEX when `dex` is omitted. Pass `dex` to limit the response to one HIP-3 DEX.
- `get_account_summary` and `get_open_orders` include HIP-3 positions and orders when `dex` is omitted. `get_account_summary` adds a `hip3` object with `positionCount`, per-DEX `accounts` and `positions` (each tagged with its `dex`); `perpSummary` stays the default DEX account. `get_open_orders` adds `countByDex`.
- `get_user_fills` already returns HIP-3 fills, whose `coin` starts with the DEX name. `get_account_history` also includes HIP-3 fills and funding payments.
- Order books, candles, recent trades, funding history, slippage estimates and book imbalance accept HIP-3 coins directly.
- `get_predicted_fundings` reports Hyperliquid predicted funding for default DEX perpetuals only, because the underlying endpoint does not list HIP-3 markets.

The order book, candle, recent trade, slippage and imbalance responses include `market` (`perp`, `spot`, `hip3` or `outcome`), and HIP-3 responses include `dex`.

Example: [`examples/hip3-and-symbols.ts`](./examples/hip3-and-symbols.ts) (`npm run example:hip3-and-symbols`, type checked with `npm run typecheck:examples`). Output captured over MCP stdio from public read-only mainnet data on 28 December 2026 at about 00:42 UK:

```text
Symbol resolution through the SDK resolveAsset() helper
  get_order_book btc        -> BTC        (perp) best bid 49097.0, best ask 49098.0
  get_order_book KPEPE      -> kPEPE      (perp) best bid 0.003755, best ask 0.003756
  get_order_book hype/usdc  -> @107       (spot) best bid 69.28, best ask 69.281
  get_order_book PURR/USDC  -> PURR/USDC  (spot) best bid 0.075745, best ask 0.075849
  get_order_book XYZ:nvda   -> xyz:NVDA   (hip3) best bid 142.01, best ask 142.02
  get_all_mids [HYPE/USDC, xyz:NVDA, io:NVDA, NVDA] -> {"@107":"69.2875","xyz:NVDA":"142.025","io:NVDA":"141.96"}
    unmatchedCoins ["NVDA"]: Use a perpetual ticker such as BTC, a spot pair such as PURR/USDC, HYPE/USDC or @107, or a HIP-3 coin such as xyz:AAPL. Letter case is ignored. "NVDA" is a HIP-3 ticker; use xyz:NVDA or io:NVDA.

HIP-3 coverage across tools (no dex argument)
  get_perp_market_summary top 10 of 391 active perpetuals by 24h volume:
    BTC          dex=default  24h volume $2,190,091,904
    ETH          dex=default  24h volume $530,964,152
    ZEC          dex=default  24h volume $191,550,692
    HYPE         dex=default  24h volume $133,086,436
    xyz:XYZ100   dex=xyz      24h volume $130,044,785
    SOL          dex=default  24h volume $102,710,316
    xyz:SP500    dex=xyz      24h volume $81,170,996
    xyz:ANT      dex=xyz      24h volume $45,753,003
    xyz:NVDA     dex=xyz      24h volume $45,003,609
    PUMP         dex=default  24h volume $38,829,668
  get_top_funding_rates screened 95 markets with at least $1m 24h volume; highest positive: io:KRAK 273.586% annualised, xyz:SOXS 190.146% annualised, xyz:USAR 153.968% annualised
  get_account_summary 0x46921f6961bdb411b756c9712f6bdb58fbd9164f: 0 default DEX positions, 22 HIP-3 positions (xyz: 22)
  get_open_orders: 90 open orders {"default":0,"xyz":90}

Readable errors
  get_order_book {"coin":"NVDA"} -> error: Hyperliquid request failed: "NVDA" is a HIP-3 ticker. Use the full HIP-3 name: xyz:NVDA or io:NVDA.
  get_order_book {"coin":"MATIC"} -> error: Hyperliquid request failed: "MATIC" is a delisted Hyperliquid perpetual market, so it has no live order book, trades or candles.
  get_order_book {"coin":"NOPE"} -> error: Hyperliquid request failed: Unknown Hyperliquid coin "NOPE". Use a perpetual ticker such as BTC, a spot pair such as PURR/USDC, HYPE/USDC or @107, or a HIP-3 coin such as xyz:AAPL. Letter case is ignored.
  get_funding_history {"coin":"HYPE/USDC"} -> error: Hyperliquid request failed: "HYPE/USDC" is a spot pair (@107). Funding history is only available for perpetual markets.
  get_perp_market_summary {"dex":"nope"} -> error: Hyperliquid request failed: Unknown HIP-3 perp DEX "nope". Known DEX names: xyz, flx, vntl, hyna, km, abcd, cash, para, mkts, io. Omit dex to cover the default perpetual markets and every HIP-3 DEX.
```

Timestamps (`time`, `t`, `T`) are Unix milliseconds. Prices and sizes from Hyperliquid are decimal strings; the analysis tools return rounded numbers.

The examples below were captured from public read-only Hyperliquid mainnet endpoints on 27 December 2026 at about 12:54 UK. Values change with the market, and long arrays are shortened with `"..."`.

### `get_all_mids`

**Output**: `network`, `mids` (coin to mid price). Without `coins`, also `count`. Without `dex`, the unfiltered response includes default perpetual coins, spot entries (`@<index>` and `PURR/USDC`), outcome entries (`#<id>`) and every HIP-3 market (`<dex>:<coin>`), and lists `hip3Dexes`.

Example call: `{ "coins": ["BTC", "ETH", "SOL", "HYPE"] }`

```json
{
  "network": "mainnet",
  "mids": {
    "BTC": "49832.5",
    "ETH": "1592.95",
    "HYPE": "69.0975",
    "SOL": "60.4355"
  }
}
```

### `get_order_book`

**Output**: `network`, `coin` (the canonical name, so `HYPE/USDC` returns `@107`), `time`, `bids` and `asks`. Each level has `px` (price), `sz` (total size in coin units) and `n` (number of orders). Best level first, up to 20 levels per side. `nSigFigs` aggregates prices into coarser buckets.

Example call: `{ "coin": "ETH", "depth": 2 }`

```json
{
  "network": "mainnet",
  "coin": "ETH",
  "time": 1798376019402,
  "bids": [
    { "px": "1592.9", "sz": "271.9291", "n": 38 },
    { "px": "1592.8", "sz": "93.5528", "n": 14 }
  ],
  "asks": [
    { "px": "1593.0", "sz": "74.824", "n": 8 },
    { "px": "1593.1", "sz": "281.7504", "n": 19 }
  ]
}
```

### `get_perp_market_summary`

**Output**: `network`, `dex`, `dexes` (the DEXs covered), `count`, `marketsAvailable` (active markets across those DEXs) and `markets[]`, sorted by 24h notional volume. Each market also has `dex` (`null` for the default DEX). Delisted markets are left out of the ranked list, but a delisted coin named in `coins` is returned with `isDelisted: true`. Each market has `coin`, `maxLeverage`, `szDecimals` (size decimals), `markPx`, `oraclePx`, `midPx`, `funding` (current hourly funding rate as a fraction), `openInterest` (in coin units) and `dayNtlVlm` (24h notional volume in USD). With `coins`, `limit` is ignored and every matching market is returned.

Example call: `{ "coins": ["BTC", "HYPE"] }`

```json
{
  "network": "mainnet",
  "count": 2,
  "markets": [
    {
      "coin": "BTC",
      "maxLeverage": 40,
      "szDecimals": 5,
      "markPx": "49833.0",
      "oraclePx": "49855.0",
      "midPx": "49832.5",
      "funding": "0.000009658",
      "openInterest": "50722.83448",
      "dayNtlVlm": "1411833274.9190692902"
    },
    {
      "coin": "HYPE",
      "maxLeverage": 10,
      "szDecimals": 2,
      "markPx": "69.098",
      "oraclePx": "69.0559",
      "midPx": "69.0975",
      "funding": "0.0000125",
      "openInterest": "19043497.8400000073",
      "dayNtlVlm": "82432844.030920282"
    }
  ]
}
```

### `get_funding_history`

**Output**: `network`, `coin`, `count` and `history[]` of hourly entries with `coin`, `fundingRate` (hourly rate as a fraction), `premium` and `time`, oldest first. Automatically paginates through the whole requested window (up to `hours: 720`, or 30 days) and removes duplicate entries. Perpetual markets only; a spot pair returns an error.

Example call: `{ "coin": "BTC", "hours": 3 }`

```json
{
  "network": "mainnet",
  "coin": "BTC",
  "count": 3,
  "history": [
    { "coin": "BTC", "fundingRate": "0.0000125", "premium": "-0.0003360193", "time": 1798365600037 },
    { "coin": "BTC", "fundingRate": "0.0000125", "premium": "-0.0003806106", "time": 1798369200022 },
    { "coin": "BTC", "fundingRate": "0.0000125", "premium": "-0.0003585561", "time": 1798372800082 }
  ]
}
```

### `get_predicted_fundings`

**Output**: `network`, `count` and `predicted`, a list of `[coin, venues]` tuples. Each venue is a `[venue, quote]` tuple, where `quote` has `fundingRate`, `nextFundingTime` and `fundingIntervalHours`, or is `null` when that venue has no predicted rate. Venue names include `HlPerp`, `BinPerp` and `BybitPerp`. Without `coins`, the first 25 entries are returned.

Example call: `{ "coins": ["BTC"] }`

```json
{
  "network": "mainnet",
  "count": 1,
  "predicted": [
    [
      "BTC",
      [
        ["BinPerp", { "fundingRate": "0.00000174", "nextFundingTime": 1798387200000, "fundingIntervalHours": 8 }],
        ["HlPerp", { "fundingRate": "0.000009661", "nextFundingTime": 1798372800000, "fundingIntervalHours": 1 }],
        ["BybitPerp", { "fundingRate": "0.00001524", "nextFundingTime": 1798387200000, "fundingIntervalHours": 8 }]
      ]
    ]
  ]
}
```

### `get_candles`

**Output**: `network`, `coin`, `interval`, `count` and `candles[]`, oldest first. Each candle has `t` (open time), `T` (close time), `s` (coin), `i` (interval), `o`, `h`, `l`, `c` (open, high, low, close), `v` (volume in coin units) and `n` (number of trades). The last candle is the one still open. Hyperliquid keeps roughly the latest 5000 candles per interval.

Example call: `{ "coin": "BTC", "interval": "1h", "hours": 3 }`

```json
{
  "network": "mainnet",
  "coin": "BTC",
  "interval": "1h",
  "count": 4,
  "candles": [
    { "t": 1798362000000, "T": 1798365599999, "s": "BTC", "i": "1h", "o": "49752.0", "c": "49652.0", "h": "49915.0", "l": "49652.0", "v": "1127.34081", "n": 11251 },
    { "t": 1798365600000, "T": 1798369199999, "s": "BTC", "i": "1h", "o": "49653.0", "c": "49775.0", "h": "49850.0", "l": "49562.0", "v": "742.82248", "n": 9013 },
    "..."
  ]
}
```

### `get_recent_trades`

**Output**: `network`, `coin`, `count` and `trades[]`, newest first. Each trade has `coin`, `side` (`B` for a buy by the taker, `A` for a sell by the taker), `px`, `sz`, `time`, `hash`, `tid` and `users` (buyer and seller addresses).

Example call: `{ "coin": "BTC", "limit": 2 }`

```json
{
  "network": "mainnet",
  "coin": "BTC",
  "count": 2,
  "trades": [
    {
      "coin": "BTC",
      "side": "B",
      "px": "49833.0",
      "sz": "0.00024",
      "time": 1798376021379,
      "hash": "0xda775a9b6b6e29fedbf1044be269c601a0007281066148d07e4005ee2a6203e9",
      "tid": 303335081281766,
      "users": [
        "0xe4d8d3da627aac2d752f61bf282c9750a43144ac",
        "0xa2b02d3c81fa827393c53fe12e25c0d5a4721b88"
      ]
    },
    "..."
  ]
}
```

### `get_account_summary`

**Output**: `network`, `user`, `dex`, `perpSummary`, `hip3` (when `dex` is omitted) and `spotBalances`. `perpSummary` has `marginSummary` and `crossMarginSummary` (each with `accountValue`, `totalNtlPos`, `totalRawUsd` and `totalMarginUsed`), `crossMaintenanceMarginUsed`, `withdrawable`, `time` and `assetPositions[]`. Each position has `coin`, `szi` (signed size, negative for short), `leverage`, `entryPx`, `positionValue`, `unrealizedPnl`, `returnOnEquity`, `liquidationPx`, `marginUsed`, `maxLeverage` and `cumFunding`. `spotBalances.balances[]` has `coin`, `token`, `total`, `hold` and `entryNtl`. Only the public address is needed.

Example call: `{ "user": "0xe92cdf7b804a836a71219cda2b00274d57ac030f" }` (shortened)

```json
{
  "network": "mainnet",
  "user": "0xe92cdf7b804a836a71219cda2b00274d57ac030f",
  "perpSummary": {
    "marginSummary": {
      "accountValue": "42124.856823",
      "totalNtlPos": "20366.55257",
      "totalRawUsd": "62491.409393",
      "totalMarginUsed": "1603.152869"
    },
    "withdrawable": "38852.916566",
    "assetPositions": [
      {
        "type": "oneWay",
        "position": {
          "coin": "BTC",
          "szi": "-0.23478",
          "leverage": { "type": "cross", "value": 10 },
          "entryPx": "49829.1",
          "positionValue": "11696.50482",
          "unrealizedPnl": "2.387699",
          "liquidationPx": "225682.0861473678",
          "marginUsed": "1169.650482"
        }
      },
      "..."
    ],
    "time": 1798376080108
  },
  "spotBalances": {
    "balances": [
      { "coin": "USDC", "token": 0, "total": "0.00653", "hold": "0.0", "entryNtl": "0.0" }
    ]
  }
}
```

### `get_open_orders`

**Output**: `network`, `user`, `dex`, `count`, `countByDex` (when `dex` is omitted) and `orders[]`. Each order has `coin`, `side` (`B` bid, `A` ask), `limitPx`, `sz` (remaining size), `origSz`, `oid`, `timestamp` and optionally `cloid`.

Example call: `{ "user": "0xe92cdf7b804a836a71219cda2b00274d57ac030f" }`

```json
{
  "network": "mainnet",
  "user": "0xe92cdf7b804a836a71219cda2b00274d57ac030f",
  "count": 7,
  "orders": [
    {
      "coin": "BTC",
      "side": "A",
      "limitPx": "49819.0",
      "sz": "0.16",
      "oid": 643792316300,
      "timestamp": 1798376076087,
      "origSz": "0.16",
      "cloid": "0x00000000000000000006639d0f2d0d50"
    },
    "..."
  ]
}
```

### `get_user_fills`

**Output**: `network`, `user`, `count` and `fills[]`, newest first. Each fill has `coin`, `px`, `sz`, `side` (`B` buy, `A` sell), `time`, `startPosition`, `dir` (for example `Open Long` or `Close Short`), `closedPnl`, `hash`, `oid`, `crossed` (true when the fill took liquidity), `fee`, `feeToken`, `tid` and `twapId`.

Example call: `{ "user": "0xe92cdf7b804a836a71219cda2b00274d57ac030f", "limit": 2 }`

```json
{
  "network": "mainnet",
  "user": "0xe92cdf7b804a836a71219cda2b00274d57ac030f",
  "count": 2,
  "fills": [
    {
      "coin": "ETH",
      "px": "1592.9",
      "sz": "0.2223",
      "side": "B",
      "time": 1798376072714,
      "startPosition": "-5.6666",
      "dir": "Close Short",
      "closedPnl": "0.04446",
      "hash": "0x61fa9c8e035b72ee6374044be26c640201e100739e5e91c005c347e0c25f4cd9",
      "oid": 643792068449,
      "crossed": false,
      "fee": "-0.007082",
      "tid": 158157195417409,
      "cloid": "0x00000000000000000006639d0b65617a",
      "feeToken": "USDC",
      "twapId": null
    },
    "..."
  ]
}
```

### `get_portfolio`

Without `period`, returns eight summaries: the last day, week, month and all time, each for the whole account and for perpetuals only. All amounts are in USD. `accountValueChange` includes deposits and withdrawals; `pnl` comes from the PnL history. `maxPnlDecline` is the largest fall from a peak in that PnL series.

Example call: `{ "user": "0xe92cdf7b804a836a71219cda2b00274d57ac030f", "period": "week", "maxPoints": 3 }`

```json
{
  "network": "mainnet",
  "user": "0xe92cdf7b804a836a71219cda2b00274d57ac030f",
  "periods": [
    {
      "period": "week",
      "start": {
        "timeUtc": "2026-12-22T20:54:00.028Z",
        "value": 36132.002876
      },
      "end": {
        "timeUtc": "2026-12-29T21:03:03.091Z",
        "value": 45785.707925
      },
      "accountValueChange": 9653.705049,
      "minAccountValue": 36132.002876,
      "maxAccountValue": 45848.442961,
      "pnl": 4222.754579,
      "maxPnlDecline": 529.538626,
      "volume": 160716383.6,
      "history": [
        {
          "timeUtc": "2026-12-22T20:54:00.028Z",
          "accountValue": 36132.002876,
          "pnl": 0
        },
        {
          "timeUtc": "2026-12-26T16:14:00.016Z",
          "accountValue": 42009.30047,
          "pnl": 2456.084853
        },
        {
          "timeUtc": "2026-12-29T21:03:03.091Z",
          "accountValue": 45785.707925,
          "pnl": 4222.754579
        }
      ]
    }
  ]
}
```

### `get_account_history`

Set `kind` to `fills`, `funding` or `ledger`. The default window is the last 7 days. Pass `days` or an explicit `start` and `end`, up to 365 days. Both ends of the window are inclusive. A date without a time, such as `2026-12-01`, means 00:00 UTC.

The server fetches pages automatically, up to 3 pages for fills (newest first) and 5 pages for funding and ledger events (oldest first). If `complete` is `false`, repeat the request with `end` set to `nextEndTime` for fills, or `start` set to `nextStartTime` for funding or ledger events. The continuation is inclusive, so entries at that exact timestamp can appear in both responses. Hyperliquid only provides the 10,000 most recent fills for an account.

`summary` covers every matching retrieved entry. Displayed `entries` are newest first; use `offset` to display more, or `"limit": 0` to return only the summary. Positive funding amounts are payments received by the account and negative amounts are payments made. HIP-3 markets are included.

Example call: `{ "user": "0xe92cdf7b804a836a71219cda2b00274d57ac030f", "kind": "funding", "days": 90, "limit": 1 }`

```json
{
  "network": "mainnet",
  "user": "0xe92cdf7b804a836a71219cda2b00274d57ac030f",
  "kind": "funding",
  "start": "2026-09-30T21:03:04.339Z",
  "end": "2026-12-29T21:03:04.339Z",
  "complete": true,
  "retrievedCount": 508,
  "matchingCount": 508,
  "summary": {
    "receivedUsdc": 75.899866,
    "paidUsdc": 48.277184,
    "netUsdc": 27.622682,
    "byCoin": [
      {
        "coin": "BTC",
        "entries": 272,
        "receivedUsdc": 63.843331,
        "paidUsdc": 38.029372,
        "netUsdc": 25.813959
      },
      {
        "coin": "ETH",
        "entries": 236,
        "receivedUsdc": 12.056535,
        "paidUsdc": 10.247812,
        "netUsdc": 1.808723
      }
    ]
  },
  "count": 1,
  "entries": [
    {
      "time": 1798578000005,
      "hash": "0x0000000000000000000000000000000000000000000000000000000000000000",
      "delta": {
        "type": "funding",
        "coin": "ETH",
        "usdc": "0.111993",
        "szi": "-5.8374",
        "fundingRate": "0.0000125",
        "nSamples": null
      },
      "timeUtc": "2026-12-29T21:00:00.005Z"
    }
  ],
  "nextOffset": 1
}
```

These tools use `getPortfolio()`, `getUserFillsByTime()`, `getUserFundingHistory()` and `getUserNonFundingLedgerUpdates()` from `@siebly/hyperliquid-api`. See the [Hyperliquid SDK documentation](https://docs.siebly.com/hyperliquid/) to use the same calls in your own application.

## Market analysis tools (v1.1.0)

Version 1.1.0 adds three read-only analysis tools built on the same live Hyperliquid data from [`@siebly/hyperliquid-api`](https://github.com/sieblyio/hyperliquid-api).

### `estimate_order_slippage`

Walks the live L2 order book (asks for a buy, bids for a sell) for a size in coin units or a USD notional, and reports the volume weighted average fill price. `estimatedSlippageBps` compares the VWAP with the mid price, and `priceImpactBps` compares it with the best price on the side being taken. Fees use Hyperliquid base tier perpetual rates (taker 0.045%, maker 0.015%). When an order is larger than the visible 20 levels, `fullyFilled` is `false` and the unfilled remainder is reported.

**Output**: `network`, `time`, `coin`, `side`, `requestedSize`, `requestedNotionalUsd`, `filledSize`, `filledNotionalUsd`, `fullyFilled`, `unfilledSize`, `unfilledNotionalUsd`, `bestBid`, `bestAsk`, `midPrice`, `spreadBps`, `vwapFillPrice`, `worstFillPrice`, `estimatedSlippageBps`, `priceImpactBps`, `levelsWalked`, `fills[]` (`px`, `size`, `notionalUsd` per level), `estimatedTakerFeeUsd`, `estimatedMakerFeeUsd`, `feeBasis`, `visibleDepthSize`, `visibleDepthNotionalUsd` and `note`. Provide exactly one of `size` or `notionalUsd`; otherwise the call returns `Invalid input: Provide exactly one of size or notionalUsd`.

Example call: `{ "coin": "BTC", "side": "buy", "notionalUsd": 250000 }`

```json
{
  "network": "mainnet",
  "time": 1798376081380,
  "coin": "BTC",
  "side": "buy",
  "requestedSize": null,
  "requestedNotionalUsd": 250000,
  "filledSize": 5.01816576,
  "filledNotionalUsd": 250000,
  "fullyFilled": true,
  "unfilledSize": null,
  "unfilledNotionalUsd": 0,
  "bestBid": 49818,
  "bestAsk": 49819,
  "midPrice": 49818.5,
  "spreadBps": 0.201,
  "vwapFillPrice": 49819,
  "worstFillPrice": 49819,
  "estimatedSlippageBps": 0.1,
  "priceImpactBps": 0,
  "levelsWalked": 1,
  "fills": [
    {
      "px": 49819,
      "size": 5.01816576,
      "notionalUsd": 250000
    }
  ],
  "estimatedTakerFeeUsd": 112.5,
  "estimatedMakerFeeUsd": 37.5,
  "feeBasis": "Hyperliquid base tier perpetual fees: taker 0.045%, maker 0.015%",
  "visibleDepthSize": 30.67693,
  "visibleDepthNotionalUsd": 1528293.98,
  "note": "Hyperliquid L2 snapshots return up to 20 levels per side, so very large orders may exceed visible depth."
}
```

Example call: `{ "coin": "ETH", "side": "sell", "size": 500 }`

```json
{
  "network": "mainnet",
  "time": 1798376207239,
  "coin": "ETH",
  "side": "sell",
  "requestedSize": 500,
  "requestedNotionalUsd": null,
  "filledSize": 500,
  "filledNotionalUsd": 795936.54,
  "fullyFilled": true,
  "unfilledSize": 0,
  "unfilledNotionalUsd": null,
  "bestBid": 1592,
  "bestAsk": 1592.1,
  "midPrice": 1592.05,
  "spreadBps": 0.628,
  "vwapFillPrice": 1591.87307062,
  "worstFillPrice": 1591.6,
  "estimatedSlippageBps": 1.111,
  "priceImpactBps": 0.797,
  "levelsWalked": 5,
  "fills": [
    {
      "px": 1592,
      "size": 185.6145,
      "notionalUsd": 295498.28
    },
    {
      "px": 1591.9,
      "size": 100.2397,
      "notionalUsd": 159571.58
    },
    {
      "px": 1591.8,
      "size": 127.6527,
      "notionalUsd": 203197.57
    },
    {
      "px": 1591.7,
      "size": 66.8706,
      "notionalUsd": 106437.93
    },
    {
      "px": 1591.6,
      "size": 19.6225,
      "notionalUsd": 31231.17
    }
  ],
  "estimatedTakerFeeUsd": 358.1714,
  "estimatedMakerFeeUsd": 119.3905,
  "feeBasis": "Hyperliquid base tier perpetual fees: taker 0.045%, maker 0.015%",
  "visibleDepthSize": 618.3362,
  "visibleDepthNotionalUsd": 984280.43,
  "note": "Hyperliquid L2 snapshots return up to 20 levels per side, so very large orders may exceed visible depth."
}
```

### `get_top_funding_rates`

Screens live perpetual asset contexts and ranks markets by current hourly funding. Positive rates mean shorts receive funding, and negative rates mean longs receive funding. Annualised rates are the hourly rate multiplied by 24 x 365. Use `minDayNotionalVolumeUsd` or `minOpenInterestUsd` to focus on liquid markets, and `dex` for a HIP-3 perp DEX.

**Output**: `network`, `dex`, `filters`, `annualisation`, `marketsScreened` (markets left after the filters, delisted markets excluded), `highestPositive[]` and `mostNegative[]`. Each row has `coin`, `fundingRateHourly`, `fundingRateHourlyPct`, `fundingRateAnnualisedPct`, `markPx`, `openInterest`, `openInterestUsd`, `dayNotionalVolumeUsd`, `premium` and `carrySide`.

Example call: `{ "limit": 2, "minDayNotionalVolumeUsd": 1000000 }`

```json
{
  "network": "mainnet",
  "dex": null,
  "filters": {
    "limit": 2,
    "minDayNotionalVolumeUsd": 1000000,
    "minOpenInterestUsd": 0
  },
  "annualisation": "hourly rate x 24 x 365",
  "marketsScreened": 37,
  "highestPositive": [
    {
      "coin": "USELESS",
      "fundingRateHourly": 0.0000297636,
      "fundingRateHourlyPct": 0.002976,
      "fundingRateAnnualisedPct": 26.073,
      "markPx": 0.12628,
      "openInterest": 53375202,
      "openInterestUsd": 6740220.51,
      "dayNotionalVolumeUsd": 1449774.64,
      "premium": 0.0004122404,
      "carrySide": "short receives funding"
    },
    {
      "coin": "BNB",
      "fundingRateHourly": 0.0000125,
      "fundingRateHourlyPct": 0.00125,
      "fundingRateAnnualisedPct": 10.95,
      "markPx": 469.34,
      "openInterest": 43860.406,
      "openInterestUsd": 20585442.95,
      "dayNotionalVolumeUsd": 1710216.55,
      "premium": -0.0003386589,
      "carrySide": "short receives funding"
    }
  ],
  "mostNegative": [
    {
      "coin": "INIT",
      "fundingRateHourly": -0.005,
      "fundingRateHourlyPct": -0.5,
      "fundingRateAnnualisedPct": -4380,
      "markPx": 0.23996,
      "openInterest": 5907972,
      "openInterestUsd": 1417676.96,
      "dayNotionalVolumeUsd": 5762043.38,
      "premium": -0.0671493947,
      "carrySide": "long receives funding"
    },
    {
      "coin": "BIGTIME",
      "fundingRateHourly": -0.0035174252,
      "fundingRateHourlyPct": -0.351743,
      "fundingRateAnnualisedPct": -3081.264,
      "markPx": 0.005208,
      "openInterest": 229451722,
      "openInterestUsd": 1194984.57,
      "dayNotionalVolumeUsd": 3382194.71,
      "premium": -0.0303030303,
      "carrySide": "long receives funding"
    }
  ]
}
```

### `get_order_book_imbalance`

Sums resting bid and ask liquidity across the chosen depth and returns `imbalance = (bidUsd - askUsd) / (bidUsd + askUsd)`, where values above `0.1` are labelled `bid heavy`, below `-0.1` `ask heavy`, and otherwise `balanced`. Pass `bandBps` for a second reading limited to prices within that many basis points of the mid.

**Output**: `network`, `coin`, `time`, `depth`, `bestBid`, `bestAsk`, `midPrice`, `spread`, `spreadBps`, `bids` and `asks` (each with `levels`, `size`, `notionalUsd` and `orders`), `imbalance`, `bidSharePct`, `pressure` and, when `bandBps` is set, `band` (`bandBps`, `lowerPrice`, `upperPrice`, `bids`, `asks`, `imbalance`).

Example call: `{ "coin": "BTC", "depth": 10, "bandBps": 5 }`

```json
{
  "network": "mainnet",
  "coin": "BTC",
  "time": 1798376082484,
  "depth": 10,
  "bestBid": 49818,
  "bestAsk": 49819,
  "midPrice": 49818.5,
  "spread": 1,
  "spreadBps": 0.201,
  "bids": {
    "levels": 10,
    "size": 19.36951,
    "notionalUsd": 964852.18,
    "orders": 89
  },
  "asks": {
    "levels": 10,
    "size": 45.44703,
    "notionalUsd": 2264231.41,
    "orders": 119
  },
  "imbalance": -0.4024,
  "bidSharePct": 29.88,
  "pressure": "ask heavy",
  "band": {
    "bandBps": 5,
    "lowerPrice": 49793.59075,
    "upperPrice": 49843.40925,
    "bids": {
      "levels": 20,
      "size": 64.54524,
      "notionalUsd": 3214767.26,
      "orders": 194
    },
    "asks": {
      "levels": 20,
      "size": 87.12472,
      "notionalUsd": 4341179.38,
      "orders": 210
    },
    "imbalance": -0.1491
  }
}
```

The example output above was captured from live Hyperliquid mainnet snapshots on 27 December 2026 at about 12:54 UK and changes with the market.

## Spot markets, vaults, staking and subaccounts

Call `get_spot_markets` with `{"search": "HYPE", "quote": "USDC"}` to find Spot pairs with readable names. Use the returned `coin` or `pair` with the order book, candle and trade tools.

Call `get_vault_details` with `{"vaultAddress": "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303"}` to inspect HLP. Its positions cover the default perpetual DEX. Use `get_portfolio` for earlier portfolio values. See the [Hyperliquid SDK documentation](https://docs.siebly.com/hyperliquid/) for the underlying SDK methods.

Call `get_vaults_and_staking` and `get_subaccounts` with a public account address to read vault and staking holdings and the state of each subaccount. These tools are available from this repository's current source; the published npm release may not yet include them.

## Prediction markets and TWAP orders

Call `get_prediction_markets` with `{"search": "BTC"}` to find Hyperliquid HIP-4 prediction markets, then pass an outcome ID to `get_prediction_market_details`. Use the returned `coin`, such as `#14880`, with the other market data tools. `get_prediction_market_account` and `get_twap_history` read public account data only. These tools are available from this repository's current source; the published npm release may not yet include them. See the [Hyperliquid prediction markets API guide](https://docs.siebly.com/hyperliquid/guides/hyperliquid-prediction-markets-api.html) and [Siebly](https://siebly.io/).

## Order history, tokens and lending

Call `get_order_history` with a public account address to see filled and cancelled orders, then pass an order's `oid` to `get_order_details` as `orderId`. `get_token_details` accepts a token name such as `HYPE`, a token ID or a Spot pair. `get_lending` lists borrowing and lending reserves; add a public `user` to include that account's positions. See the [Hyperliquid lending API guide](https://docs.siebly.com/hyperliquid/guides/hyperliquid-lending-api.html) and [Hyperliquid Spot API guide](https://docs.siebly.com/hyperliquid/guides/hyperliquid-spot-api.html) to build the same reads with the Siebly SDK. These tools are available from this repository's current source; the published npm release may not yet include them.

## Compare historical market data

Call `compare_candles` with `{"coins": ["BTC", "ETH", "HYPE/USDC"], "interval": "1h", "hours": 168}` to compare a week of closed hourly candles. The current unfinished candle is excluded. Volatility and correlation use logarithmic returns between consecutive candle closes. Maximum drawdown is measured on closing prices, and approximate quote volume uses each candle volume multiplied by the average of its high, low and close. See the [crypto correlation API guide](https://docs.siebly.com/hyperliquid/guides/crypto-correlation-api.html) to build a similar comparison with the Siebly SDK.

## Compare staking validators

Call `get_validators` with `{"sort": "uptime", "period": "month", "limit": 10}` to compare active Hyperliquid validators. Add a public `user` address to see which validators that account delegates to. Further reading: [Hyperliquid SDK documentation](https://docs.siebly.com/hyperliquid/) and [Siebly Hyperliquid SDK](https://siebly.com/sdk/hyperliquid/). This tool is available from the current source; the published npm release may not yet include it.

## Calculate technical indicators across timeframes

Call `get_technical_indicators` with `{"coins": ["BTC", "HYPE/USDC"], "intervals": ["15m", "1h", "4h"], "history": 3}` to calculate indicators for two markets on three timeframes. The tool uses up to 500 closed candles per market and interval. `null` means there is not enough continuous data, or the Bollinger bands have zero width when calculating percentage B. If candles are missing, calculations restart after the last gap. `history` contains the values preceding `latest`, oldest first.

RSI and ATR use Wilder smoothing over 14 periods. MACD uses 12 and 26 period exponential moving averages with a 9 period signal line. Bollinger Bands use a 20 period simple moving average and two population standard deviations. Relative volume compares the latest candle with the average volume of the previous 20 candles. This tool is available from the current source; the published npm release may not yet include it.

## Watch live Hyperliquid markets over WebSocket

Call `watch_live_markets` with `{"coins": ["BTC", "HYPE/USDC", "xyz:NVDA"], "durationSeconds": 10, "minTradeNotional": 10000}` to monitor three markets for ten seconds. It opens one public WebSocket connection using `WebsocketClient` from `@siebly/hyperliquid-api` and closes it when the capture finishes or is cancelled. No API key or wallet is needed. The tool uses the same mainnet or testnet setting as the rest of the server.

By default, the tool subscribes to `trades`, `bbo`, `l2Book`, `activeAssetCtx` and `candle`. Pass `channels` to select a subset. The first trades message for each market contains recent trades from before the subscription; the tool reports that message as `initialSnapshot` and excludes it from the trade statistics. Buy and sell sides refer to the taker. Notional values are price multiplied by size in the market's quote currency, so compare them only between markets with the same quote currency. Average spreads are calculated across received best bid and offer updates.

Duplicate market aliases are merged. Unknown markets are listed in `failedMarkets` without discarding the other markets. `channelsWithoutData` lists selected channels that sent no messages, which can happen in quiet markets. Up to two captures can run at once. See the [Hyperliquid SDK documentation](https://docs.siebly.com/hyperliquid/) and [Siebly Hyperliquid SDK](https://siebly.io/sdk/hyperliquid/). This tool is available from the current source; the published npm release may not yet include it.

## Hyperliquid market specifications and order precision

Call `get_market_specifications` with `{"markets": [{"coin": "BTC", "quoteAmount": "100", "leverage": 3}, {"coin": "HYPE/USDC", "price": "50.12345", "size": "1"}, {"coin": "xyz:NVDA"}]}` to inspect market rules and preview two orders. Each entry needs a `coin` and can include `price`, either `size` or `quoteAmount`, and `leverage` for perpetual markets. Pass numeric strings so calculations use exact decimals. If the price is omitted, the tool uses the current mid price or, when there is no mid price, the mark price.

Prices are rounded to the nearest valid value by default and sizes are rounded down. Set `priceRounding` or `sizeRounding` to `down`, `up` or `nearest` to change this. The result reports precision issues in the input and separately checks the rounded preview against minimum order values and leverage limits. Delisted markets still return their specifications. A failed market does not discard the others, and unavailable optional data is listed as a warning. No API key or wallet is needed, and no order is submitted. See [Siebly](https://siebly.com/) and the [Hyperliquid SDK documentation](https://docs.siebly.com/hyperliquid/). This tool is available from the current source; the published npm release may not yet include it.

## Hyperliquid API wallets and account request limits

Call `get_account_access` with a public account address in `user`, or an API wallet address to resolve its owning account. Add `wallet` with another public address to check whether that wallet is listed for the account.

API wallets are marked active, expiring soon, expired, or without a reported expiry. The default warning period is seven days; change it with `expiryWarningDays`. Request limits are the address-based counts reported by Hyperliquid, with the surplus reported separately. If one section cannot be retrieved, the others are still returned and the failure appears in `warnings`. Use minimum permissions for trading credentials and strict IP whitelists where supported. Never pass a private key to this tool. See the [Hyperliquid SDK documentation](https://docs.siebly.com/hyperliquid/). This tool is available from the current source; the published npm release may not yet include it.

## Search Hyperliquid perpetual markets by name and category

Call `search_markets` with `{"category": "stocks", "sort": "volume", "limit": 10}` to list stock perpetual markets by 24h volume. Use `query` to search coin names, display names, categories and keywords. Restrict the search with `dexs`, for example `["default", "xyz"]`, or omit it to search every perpetual DEX.

The response includes category counts, exact coin names for use with other tools, and `nextOffset` for the next page. Delisted markets are excluded unless `includeDelisted` is true. Set `includeDescriptions` to true with a `limit` of 10 or fewer to retrieve market descriptions. If an optional request or one DEX fails, the remaining data is returned with warnings. No API key or wallet is needed. See [Siebly](https://siebly.io/) and the [Hyperliquid SDK documentation](https://docs.siebly.com/hyperliquid/). This tool is available from the current source; the published npm release may not yet include it.

## Inspect Hyperliquid perpetual DEXs and their limits

Call `get_perp_dexs` with `{"dex": "xyz", "marketLimit": 10}` to read one HIP-3 DEX. Use `default` for the main Hyperliquid DEX, or omit `dex` to read the first DEXs in the order returned by Hyperliquid. Each DEX includes its deployer, collateral token, active and delisted market counts, open interest, 24h volume and net deposits. HIP-3 DEXs also report their open interest caps and maximum transfer notional. Each DEX reports values in its own collateral token, so totals are kept separate. If a request for one section fails, the tool returns the remaining data with warnings. This tool is read-only and needs no wallet. See [Siebly](https://siebly.com/) and the [Hyperliquid SDK documentation](https://docs.siebly.com/hyperliquid/). This tool is available from the current source; the published npm release may not yet include it.

## Monitor live Hyperliquid accounts over WebSocket

`watch_live_accounts` watches up to five public accounts, subaccounts or vaults for 1 to 30 seconds. For example, call it with `{"users": ["0xdfc24b077bc1425ad1dea75bcb6f8158e10df303"], "durationSeconds": 10}`. An API wallet address resolves to the account that owns it. Duplicate addresses and API wallets belonging to the same account are merged.

The tool uses `WebsocketClient` from `@siebly/hyperliquid-api`. By default it captures `positions`, `fills`, `orders`, `spot`, `funding`, `ledger` and `twaps`; pass `channels` to choose a subset. Positions are grouped by perpetual DEX, including HIP-3 DEXs, because each DEX can use different collateral. Fills are summarised by market, and liquidation fills are marked with `liquidation: true`. New activity from all accounts appears in `timeline`.

Hyperliquid sends recent history when a subscription starts. This history is excluded from live counts and summaries. Set `includeInitialData` to `true` to return some of those earlier records separately. Duplicate fills, order updates, funding payments and ledger entries are ignored.

Use `coins` to filter markets, such as `["BTC", "HYPE/USDC", "xyz:NVDA"]`, and `dexs` for up to three DEXs, using `default` for the main DEX. Without a DEX filter, positions, fills, funding and order history cover every DEX, while current open orders and active TWAPs cover the default DEX. Spot balances and account-wide ledger entries ignore the market filter. They are included only when there is no DEX filter or when `default` is selected.

Set `stopOnActivity` to `true` to return when the first matching live event arrives. If no event arrives, the tool returns at the end of the capture duration. The connection closes when the capture ends, fails or is cancelled. Up to two account captures can run at once. Only public addresses are needed; never pass a private key. See the [Hyperliquid SDK documentation](https://docs.siebly.com/hyperliquid/) and [Siebly](https://siebly.io/). This tool is available from the current source; the published npm release may not yet include it.

## Analyse Hyperliquid liquidation risk and price scenarios

`analyse_position_risk` reads perpetual positions on the default DEX and every HIP-3 DEX for up to three public accounts, subaccounts or vaults. It reports long and short exposure, effective leverage, estimated 24-hour funding costs and the distance from each position to its exchange-reported liquidation price. Totals are grouped by collateral token. Use `dexs` to check selected DEXs only, for example `["default"]`; this reduces the number of requests on Testnet, which has many HIP-3 DEXs.

```json
{
  "users": [
    "0xdfc24b077bc1425ad1dea75bcb6f8158e10df303"
  ],
  "scenarios": [
    {
      "name": "Market decline",
      "defaultChangePct": -15
    },
    {
      "name": "BTC decline, ETH rise",
      "coinChanges": [
        {
          "coin": "BTC",
          "changePct": -10
        },
        {
          "coin": "ETH",
          "changePct": 5
        }
      ]
    }
  ],
  "liquidationWarningPct": 10
}
```

Without `scenarios`, the tool tests market-wide price changes of -20%, -10%, -5%, 5%, 10% and 20%. Pass an empty array to skip scenarios. Each custom scenario can set `defaultChangePct`, `coinChanges` or both. Coin-specific changes override the default; other markets remain unchanged if no default is given. The tool recalculates equity and tiered maintenance margin separately for cross positions on each DEX and for each isolated position. Scenarios do not simulate order execution, slippage or future funding.

The tool also lists active stop-loss and take-profit orders and calculates how much of each position they cover. Stop-loss orders that trigger only at or beyond the liquidation price are flagged and excluded from stop-loss coverage. Positions are sorted by proximity to liquidation unless `sort` is `size`. Use `coins` to filter the displayed positions; account summaries and scenarios still include every position.

If a request fails, `complete` is `false` and `warnings` describes the missing data. Unified accounts and portfolio margin accounts can use additional collateral that these estimates do not include. The tool only reads public data and does not place or change orders. It uses the [`@siebly/hyperliquid-api`](https://github.com/sieblyio/hyperliquid-api) SDK; see the [Hyperliquid SDK documentation](https://docs.siebly.com/hyperliquid/). This tool is available from the current source; the published npm release may not yet include it.

## Volume profiles from Hyperliquid candles

`get_volume_profile` returns the estimated volume traded at different prices for up to five perpetual, Spot or HIP-3 markets. It uses closed candles only. The point of control is the price bin with the most volume. The value area starts there and expands into neighbouring bins until it contains the requested share of volume, 70% by default.

```json
{
  "coins": ["BTC", "ETH", "HYPE/USDC"],
  "interval": "1h",
  "hours": 168,
  "bins": 20,
  "valueAreaPct": 70
}
```

Set `endTime` to analyse an earlier period. Each candle's volume is spread evenly between its low and high prices, so the result and its VWAP are approximations. See the [Hyperliquid SDK documentation](https://docs.siebly.com/hyperliquid/). This tool is available from the current source; the published npm release may not yet include it.

## Fibonacci retracement across Hyperliquid timeframes

`get_fibonacci_retracement` calculates retracement and extension levels from closed candles for perpetual, Spot and HIP-3 markets. It finds swing highs and lows automatically. A larger `pivot` requires more candles on each side of a swing to confirm it.

```json
{
  "coins": ["BTC", "ETH"],
  "intervals": ["1h", "4h", "1d"],
  "count": 200,
  "pivot": 3
}
```

The result includes the levels above and below the latest close, the number of candles that traded through each retracement after the swing ended, and levels within 0.25% across different timeframes. Set `endTime` for a historical period. For one market and one interval, set `from` and `to` to the opening times of two candles to choose the swing yourself. These levels are calculated from past prices and do not predict future prices. See the [crypto Fibonacci retracement API guide](https://docs.siebly.com/hyperliquid/guides/crypto-fibonacci-retracement-api.html). This tool is available from the current source; the published npm release may not yet include it.

## RSI divergence across Hyperliquid timeframes

`get_rsi_divergence` detects regular and hidden bullish and bearish RSI divergence from closed candles for perpetual, Spot and HIP-3 markets. It uses a 14-period RSI by default and reports when each divergence was confirmed and whether a later close invalidated it.

```json
{
  "coins": ["BTC", "ETH"],
  "intervals": ["1h", "4h", "1d"],
  "count": 200,
  "types": ["regular-bullish", "regular-bearish"]
}
```

The `agreement` field lists matching recent divergences across different timeframes of the same market. Set `includeSeries` to receive the closing price and RSI for each candle, or `endTime` to analyse an earlier period. See the [crypto RSI divergence API guide](https://docs.siebly.com/hyperliquid/guides/crypto-rsi-divergence-api.html). This tool is available from the current source; the published npm release may not yet include it.

## Golden crosses and death crosses on Hyperliquid

`get_golden_cross` compares the 50-period and 200-period moving averages of closed candles for perpetual, Spot and HIP-3 markets. It reports each crossover when its candle closes and groups timeframes by whether the fast average is currently above or below the slow average.

```json
{
  "coins": ["BTC", "ETH"],
  "intervals": ["4h", "1d"],
  "fast": 50,
  "slow": 200,
  "average": "sma"
}
```

Set `average` to `ema` for exponential moving averages, or `endTime` to analyse an earlier period. See the [crypto golden cross API guide](https://docs.siebly.com/hyperliquid/guides/crypto-golden-cross-api.html). This tool is available from the current source; the published npm release may not yet include it.

## MACD on Hyperliquid

`get_macd` calculates the 12, 26 and 9 period MACD from closed candles for perpetual, Spot and HIP-3 markets. It returns the histogram, signal line and zero-line crossings, and regular bullish and bearish divergence. The comparison groups timeframes by whether MACD is above or below its signal line.

```json
{
  "coins": ["BTC", "ETH"],
  "intervals": ["4h", "1d"],
  "fast": 12,
  "slow": 26,
  "signal": 9
}
```

Use `pivot` to change how many candles confirm a divergence turning point, or `endTime` to analyse an earlier period. See the [crypto MACD API guide](https://docs.siebly.com/hyperliquid/guides/crypto-macd-api.html). This tool is available from the current source; the published npm release may not yet include it.

## Support and resistance on Hyperliquid

`get_support_resistance` finds swing highs and swing lows in closed candles for perpetual, Spot and HIP-3 markets, then groups nearby swings into zones. It returns the nearest support and resistance, breakouts and retests, and classic pivot points for the following interval.

```json
{
  "coins": [
    "BTC",
    "ETH"
  ],
  "intervals": [
    "4h",
    "1d"
  ],
  "pivot": 3,
  "tolerance": 1
}
```

Set `tolerance` to the maximum zone width as a percentage (default 1), or `endTime` to analyse an earlier period. See the [crypto support and resistance API guide](https://docs.siebly.com/hyperliquid/guides/crypto-support-resistance-api.html). This tool is available from the current source; the published npm release may not yet include it.

## Order blocks on Hyperliquid

`get_order_blocks` finds the last opposing candle before a large price move in closed candles for perpetual, Spot and HIP-3 markets. It returns the nearest active bullish and bearish order blocks, retests and breaker blocks.

```json
{"coins":["BTC","ETH"],"intervals":["4h","1d"],"structure":3,"displacement":1.5}
```

Set `displacement` to the minimum candle body as a multiple of average true range (default 1.5), or `endTime` to analyse an earlier period. See the [crypto order blocks API guide](https://docs.siebly.com/hyperliquid/guides/crypto-order-blocks-api.html). This tool is available from the current source; the published npm release may not yet include it.

## Fair value gaps on Hyperliquid

`get_fair_value_gaps` finds price gaps between the first and third candles of three consecutive closed candles for perpetual, Spot and HIP-3 markets. It returns the percentage filled, the remaining price range and any inverse fair value gaps.

```json
{"coins":["BTC","ETH"],"intervals":["4h","1d"],"minSize":0.1}
```

Set `minSize` to the minimum gap size as a percentage of the middle candle's closing price (default 0.1), or `endTime` to analyse an earlier period. See the [crypto fair value gap API guide](https://docs.siebly.com/hyperliquid/guides/crypto-fair-value-gaps-api.html). This tool is available from the current source; the published npm release may not yet include it.

## Head and shoulders on Hyperliquid

`get_head_and_shoulders` finds head and shoulders and inverse head and shoulders patterns in closed candles for perpetual, Spot and HIP-3 markets. It returns both shoulders, the head, the neckline, the measured-move level and any breakout or retest.

```json
{"coins":["BTC","ETH"],"intervals":["4h","1d"],"shoulderTolerance":3}
```

Set `shoulderTolerance` to the maximum difference between shoulder prices as a percentage of their average (default 3), or `endTime` to analyse an earlier period. See the [crypto head and shoulders pattern API guide](https://docs.siebly.com/hyperliquid/guides/crypto-head-and-shoulders-api.html). This tool is available from the current source; the published npm release may not yet include it.

## Trend lines on Hyperliquid

`get_trend_lines` draws rising trend lines through higher swing lows and falling trend lines through lower swing highs in closed candles. It works with perpetual, Spot and HIP-3 markets and returns the anchors, touches, parallel channel and any breakout, retest or false break.

```json
{"coins":["BTC","ETH"],"intervals":["4h","1d"],"tolerance":0.5}
```

Set `tolerance` to the touch and break threshold as a percentage of the line price (default 0.5), or `endTime` to analyse an earlier period. See the [crypto trend lines API guide](https://docs.siebly.com/hyperliquid/guides/crypto-trend-lines-api.html). This tool is available from the current source; the published npm release may not yet include it.

## Example prompts

Once connected in Claude Desktop, Cursor, or VS Code, try prompts like:

1. "Show the top 10 Hyperliquid perpetual markets by 24h volume with their current funding rates and open interest." (`get_perp_market_summary`)
2. "Fetch the top 10 bid and ask levels on the Hyperliquid ETH order book and calculate the spread in basis points." (`get_order_book`)
3. "Compare Hyperliquid predicted funding rates for BTC, ETH, SOL, and HYPE against other venues." (`get_predicted_fundings`)
4. "Pull the last 48 hours of hourly BTC funding history and 4h candles on Hyperliquid." (`get_funding_history`, `get_candles`)
5. "Inspect the public perp margin summary and spot balances for `0xe92cdf7b804a836a71219cda2b00274d57ac030f`." (`get_account_summary`)
6. "Estimate the slippage and fees for buying 250,000 USD of BTC on Hyperliquid right now." (`estimate_order_slippage`)
7. "Which Hyperliquid perpetual markets have the highest positive and most negative funding rates among markets with over 1 million USD daily volume?" (`get_top_funding_rates`)
8. "Is the Hyperliquid BTC order book bid heavy or ask heavy within 5 bps of the mid?" (`get_order_book_imbalance`)
9. "How much funding has this Hyperliquid wallet paid and received over the last 30 days, and how has its portfolio value changed this week?" (`get_account_history`, `get_portfolio`)

## Testnet mode

Pass `--testnet` in `args` or set `HYPERLIQUID_TESTNET=true` in `env`:

```json
{
  "mcpServers": {
    "hyperliquid-testnet": {
      "command": "npx",
      "args": ["-y", "hyperliquid-api-mcp", "--testnet"]
    }
  }
}
```

## Local development and live smoke test

```bash
git clone https://github.com/harbourlark/hyperliquid-api-mcp.git
cd hyperliquid-api-mcp
npm install
npm run typecheck
npm run build
npm run smoke
```

`npm run example:hip3-and-symbols` runs the spot and HIP-3 walkthrough in [`examples/hip3-and-symbols.ts`](./examples/hip3-and-symbols.ts). `npm run smoke` runs [`examples/mcp-client-demo.mjs`](./examples/mcp-client-demo.mjs), which spawns `dist/index.js` over real MCP stdio JSON-RPC using `@modelcontextprotocol/sdk/client`, checks that all 19 tools are listed, and exercises live read-only mainnet queries without any API keys.

## Troubleshooting and FAQ

- **Server fails to start with syntax or ESM errors**: confirm `node -v` is `v20.0.0` or newer.
- **Client cannot find `npx`**: GUI apps such as Claude Desktop on macOS may not see your shell `PATH`. Use the full path to `npx` (for example `/usr/local/bin/npx`) as `command`, or build locally and set `command` to `node` with the absolute path to `dist/index.js` as the argument.
- **Invalid JSON-RPC output in an MCP client**: MCP stdio servers reserve `stdout` strictly for JSON-RPC frames. If you fork this repo, log diagnostics only to `stderr` (`console.error`), never `console.log`.
- **Server starts but no tools appear**: the server speaks MCP over stdio only. Running it in a terminal shows no output; check the client's MCP logs for startup errors instead.
- **`Expected a 42-character 0x EVM address`**: `get_account_summary`, `get_open_orders`, `get_user_fills`, `get_portfolio` and `get_account_history` validate `user` against `/^0x[a-fA-F0-9]{40}$/`. Pass the public account address, not an API wallet address, when you want the main account's positions.
- **`Unknown Hyperliquid coin "..."`**: use the base ticker for perpetuals (`BTC`, not `BTCUSDT`), `PURR/USDC` or `@<index>` for spot pairs, and `<dex>:<coin>` for HIP-3 markets. See [Coin names](#coin-names).
- **A `coins` filter returns fewer markets than expected**: coins that did not match are listed in `unmatchedCoins`. On a HIP-3 `dex`, use either the full `xyz:AAPL` name or the bare `AAPL` ticker. Without `dex`, use the full HIP-3 name.
- **`"NVDA" is a HIP-3 ticker`**: HIP-3 markets need the DEX prefix, for example `xyz:NVDA` or `io:NVDA`.
- **`"MATIC" is a delisted Hyperliquid perpetual market`**: delisted markets have no live order book, trades or candles. `get_funding_history` still returns their past funding.
- **`Unknown HIP-3 perp DEX "..."`**: the error lists the known DEX names. Omit `dex` to cover the default perpetual markets and every HIP-3 DEX.
- **`"..." is a spot pair`**: `get_funding_history` only works for perpetual markets, because spot pairs have no funding.
- **`Invalid input: Provide exactly one of size or notionalUsd`**: `estimate_order_slippage` needs either `size` (coin units) or `notionalUsd`, not both and not neither.
- **Fewer order book levels than requested**: Hyperliquid L2 snapshots return at most 20 levels per side. Use `nSigFigs` to aggregate prices and see liquidity further from the mid.
- **Responses come from testnet unexpectedly**: check whether `--testnet` is in `args` or `HYPERLIQUID_TESTNET=true` is set in `env`. Every response includes `network`.

### FAQ

**Do I need an API key or wallet?** No. All 33 tools read public info endpoints, and account tools only need a public `0x` address.

**Can this server place orders or move funds?** No. It has no signing code and no exchange action calls. `estimate_order_slippage` only walks the public order book.

**Which SDK does it use?** [`@siebly/hyperliquid-api`](https://github.com/sieblyio/hyperliquid-api), the Siebly Hyperliquid API SDK for TypeScript and JavaScript. See the [Hyperliquid API SDK documentation](https://docs.siebly.com/hyperliquid/).

**Is it on the Official MCP Registry?** Yes, as `io.github.harbourlark/hyperliquid-api-mcp`, version 1.1.0, matching the npm package.

**Can I run it in Docker?** Yes. The included `Dockerfile` builds a Node.js image that runs the stdio server.

## Security

This server is strictly read-only. It uses public Hyperliquid endpoints, needs no private keys or API secrets, and contains no signing or order placement code.

If you fork or extend it with authenticated account or trading tools:

- Start read-only, and keep the read-only tools working before adding anything that signs requests.
- Test on testnet first (`--testnet` or `HYPERLIQUID_TESTNET=true`), then move to mainnet with small sizes.
- Use a dedicated Hyperliquid API wallet (agent wallet) approved by your account instead of your main wallet private key. An API wallet can trade for the account but cannot withdraw.
- Grant only the minimum permissions needed, and never give any key or wallet withdrawal or transfer permission.
- Apply strict IP whitelists wherever an exchange API key supports them, limited to the machine that runs the server.
- Keep private keys out of committed files, browser bundles and MCP configs you share. Pass secrets through the client's `env` block or a secret manager.
- Treat tool output as untrusted market data before passing it to code that signs or submits anything.

See [`SECURITY.md`](./SECURITY.md) for reporting vulnerabilities.

## Glama listing

[![hyperliquid-api-mcp MCP server](https://glama.ai/mcp/servers/harbourlark/hyperliquid-api-mcp/badges/score.svg)](https://glama.ai/mcp/servers/harbourlark/hyperliquid-api-mcp)

The [Glama MCP server listing for hyperliquid-api-mcp](https://glama.ai/mcp/servers/harbourlark/hyperliquid-api-mcp) lets you browse the server's tools, check its quality score, and try the server online with [MCP Inspector](https://glama.ai/mcp/inspector) before installing it.

## Related links

- SDK repository: [`sieblyio/hyperliquid-api`](https://github.com/sieblyio/hyperliquid-api)
- Hyperliquid API SDK documentation: [`docs.siebly.com/hyperliquid/`](https://docs.siebly.com/hyperliquid/)
- Glama listing: [glama.ai/mcp/servers/harbourlark/hyperliquid-api-mcp](https://glama.ai/mcp/servers/harbourlark/hyperliquid-api-mcp)
- Official MCP Registry: [`io.github.harbourlark/hyperliquid-api-mcp`](https://registry.modelcontextprotocol.io/v0/servers?search=harbourlark)
- Full docs portal: [`docs.siebly.com`](https://docs.siebly.com/)
- Siebly sites: [`siebly.io`](https://siebly.io) and [`siebly.com`](https://siebly.com)
- Multi-exchange MCP server (all 10 Siebly SDKs): [`harbourlark/crypto-exchange-mcp-server`](https://github.com/harbourlark/crypto-exchange-mcp-server)

## Support and privacy

- Support: open an issue at https://github.com/harbourlark/hyperliquid-api-mcp/issues or visit [Siebly support](https://siebly.io/support).
- Privacy Policy: [https://siebly.com/privacy/](https://siebly.com/privacy/)

## Licence

MIT
