# `quant-execution-skill`: Agent Skill & Cursor Rules for Order-Book Backtesting

[![Validate Skill & C++23 Engine](https://github.com/FeraTerra/quant-execution-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/FeraTerra/quant-execution-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-emerald.svg)](LICENSE)

Portable **`SKILL.md`** and **Cursor `.mdc` rule** teaching **Claude Code**, **Cursor**, **Claude.ai**, **Codex**, and **Windsurf** how to audit quantitative trading bots for `touch = fill` queue starvation, cancel-window adverse selection, non-atomic two-book arbitrage legging risk (`YES + NO < $1.00` & spot/perp basis), `0x` whale copy-trade follower bleed, self-BBO feedback loops, Polymarket CTF collateral rules, and Hyperliquid `Alo` perp microstructure.

## Install in 1 Command

### Claude Code / Agent Skills CLI
```bash
npx skills add FeraTerra/quant-execution-skill
```

### Pair with the C++23 MCP Server (`v1.3.9+`)
```bash
# Remote zero-install HTTP MCP or local npx / uvx stdio:
claude mcp add --transport http feraterra https://mcp.feraterra.app/mcp
claude mcp add feraterra -- npx -y mcp-server-feraterra
claude mcp add feraterra -- uvx mcp-server-feraterra
```

### Cursor Project Rule
Copy `.cursor/rules/quant-orderbook-backtesting.mdc` into your trading repository's `.cursor/rules/` directory.

## Links
- **Setup & Operations Manual:** [https://feraterra.app/docs](https://feraterra.app/docs)
- **Fera Terra C++23 Shadow-CLOB:** [https://feraterra.app](https://feraterra.app)
- **Live Hyperliquid & Polymarket L2 Book-Walk Scanner:** [https://feraterra.app/tools/live-market-scanner](https://feraterra.app/tools/live-market-scanner)
- **Live `0x` Wallet Audit, Whale Copy-Sim & Auto-Tuner:** [https://feraterra.app/audit](https://feraterra.app/audit)
- **Two-Book Arbitrage & Basis Legging-Risk Simulator (Live Venue Books):** [https://feraterra.app/tools/arbitrage-legging-calculator](https://feraterra.app/tools/arbitrage-legging-calculator)
- **Free Polymarket & Hyperliquid Fee / Queue Calculators:** [https://feraterra.app/tools](https://feraterra.app/tools)
- **Engineering Guides:** [https://feraterra.app/guides](https://feraterra.app/guides)

- **Empirical 1,250-Fill Whale Copy-Trading Study:** [https://feraterra.app/guides/polymarket-hyperliquid-copy-trading-slippage](https://feraterra.app/guides/polymarket-hyperliquid-copy-trading-slippage)
