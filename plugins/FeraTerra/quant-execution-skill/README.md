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
claude mcp add feraterra -- uvx --from git+https://github.com/FeraTerra/mcp-server-feraterra.git mcp-server-feraterra
```

### Cursor Project Rule
Copy `.cursor/rules/quant-orderbook-backtesting.mdc` into your trading repository's `.cursor/rules/` directory.

## Links
- **Fera Terra C++23 Shadow-CLOB:** [https://feraterra.app](https://feraterra.app)
- **Free Polymarket & Hyperliquid Fee / Queue Calculators:** [https://feraterra.app/tools](https://feraterra.app/tools)
- **Engineering Guides:** [https://feraterra.app/guides](https://feraterra.app/guides)
