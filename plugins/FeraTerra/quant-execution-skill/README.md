# `quant-execution-skill` — Agent Skill & Cursor Rules for Order-Book Backtesting

[![Validate Skill & C++23 Engine](https://github.com/FeraTerra/quant-execution-skill/actions/workflows/ci.yml/badge.svg)](https://github.com/FeraTerra/quant-execution-skill/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-emerald.svg)](LICENSE)

Portable **`SKILL.md`** and **Cursor `.mdc` rule** teaching **Claude Code**, **Cursor**, **Claude.ai**, and **Windsurf** how to audit quantitative trading bots for `touch = fill` queue starvation, cancel-window adverse selection, self-BBO feedback loops, Polymarket CTF collateral rules, and Hyperliquid `Alo` perp microstructure.

## Install in 1 Command

### Claude Code / Agent Skills CLI
```bash
npx skills add FeraTerra/quant-execution-skill
```

### Pair with the Local C++23 MCP Server
```bash
# Remote zero-install HTTP MCP or local npx / uvx stdio:
claude mcp add --transport http feraterra https://mcp.feraterra.app/mcp
claude mcp add feraterra -- npx -y mcp-server-feraterra
```

### Cursor Project Rule
Copy `.cursor/rules/quant-orderbook-backtesting.mdc` into your trading repository's `.cursor/rules/` directory.

## Links
- **Fera Terra C++23 Shadow-CLOB:** [https://feraterra.app](https://feraterra.app)
- **Live `0x` Wallet & Polymarket CSV Execution Audit:** [https://feraterra.app/audit](https://feraterra.app/audit)
- **Free Polymarket & Hyperliquid Fee / Queue Calculators:** [https://feraterra.app/tools](https://feraterra.app/tools)
- **Engineering Guides:** [https://feraterra.app/guides](https://feraterra.app/guides)
