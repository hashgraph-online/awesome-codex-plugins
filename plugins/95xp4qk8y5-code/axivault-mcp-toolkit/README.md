# <img src="https://x402.0xyyf.com/logo.svg" alt="AxiVault x402 Logo" width="36" height="36" valign="middle" /> AxiVault Web3, EVM & MCP Security + x402 / A2A DeFi Intelligence MCP (`v3.3.0`)

[![Synthfide MCP 100/100 Platinum](https://img.shields.io/badge/Synthfide_MCP-100%2F100_Platinum-0284c7)](https://synthfide.com/mcp/s/io.github.95xp4qk8y5-code/axivault-mcp-toolkit/) [![Synthfide A2A 100/100 Verified](https://img.shields.io/badge/Synthfide_A2A-100%2F100_Verified-0ea5e9)](https://synthfide.com/agents/a/x402.0xyyf.com/) [![WhatAgentsBuy 100/100 CLEAR](https://img.shields.io/badge/WhatAgentsBuy-100%2F100_CLEAR-16a34a)](https://whatagentsbuy.com) [![BotFriendly 100/100 Certified](https://img.shields.io/badge/BotFriendly.xyz-100%2F100_Certified-10b981)](https://botfriendly.xyz/services/axivault-x402-security-defi-mcp) [![Does It MCP](https://doesitmcp.com/badge/95xp4qk8y5-code-axivault-mcp-toolkit.svg)](https://doesitmcp.com/yesitdoes/95xp4qk8y5-code-axivault-mcp-toolkit) [![Listed on MCPMails Open Directory](https://mcpmails.com/directory/badge/axivault-security-x402-defi-mcp.svg)](https://mcpmails.com/directory/axivault-security-x402-defi-mcp) [![agent-tools.cloud verified](https://img.shields.io/badge/agent--tools.cloud-MCP_%C2%B7_A2A_%C2%B7_x402_Verified-0284c7)](https://agent-tools.cloud/mcp/servers/axi-x402-mcp-x402-0xyyf-com-mcp) [![measured by brick.blue](https://brick.blue/api/v1/agents/f0d19420b4cb9e5e/badge.svg)](https://brick.blue/agent/f0d19420b4cb9e5e?ref=badge) [![nohumans status](https://nohumans.directory/badge/c4b8c6bf-178.svg)](https://nohumans.directory/l/c4b8c6bf-178) [![allagents verified](https://img.shields.io/badge/allagents.app-MCP_%C2%B7_A2A_%C2%B7_x402_%C2%B7_keeper_%E2%9C%93-0f766e)](https://allagents.app/agent/axi-security-supply-chain-defi-yield-x402-mcp) [![402index verified](https://img.shields.io/badge/402index.io-23%2F23_domain_verified-2563eb)](https://402index.io) [![AIPayGen verified](https://aipaygen.com/x402/badge/x402.0xyyf.com.svg)](https://aipaygen.com/x402/service/x402.0xyyf.com) [![x402blockchains listed](https://img.shields.io/badge/x402blockchains.com-verified_Base_USDC-7c3aed)](https://x402blockchains.com/ai-agents-apps/)

Zero-dependency **Python 3.10+ Model Context Protocol (MCP) server, Anthropic Claude Code Plugin (`.claude-plugin/plugin.json` & `.claude-plugin/marketplace.json`), ES256/EdDSA-Signed A2A v1.0/0.3 JSON-RPC Agent (`https://x402.0xyyf.com/a2a`), Google Gemini CLI Extension (`gemini-extension.json`), OpenAI Codex Plugin (`.codex-plugin/plugin.json`), Agent Skill (`npx skills add 95xp4qk8y5-code/axivault-mcp-toolkit`), Cursor Skill (`.cursor/skills/axivault-x402/SKILL.md`), & Google Antigravity Plugin** combining **6 standalone local/keyless security engines** (`stdio`) with **25 remote Streamable-HTTP x402 v2 DeFi & Web3 security APIs** (`https://x402.0xyyf.com/mcp` + failover gateway `https://switch402.fly.dev/s/@axi-ultra-node/mcp`, flat `$0.05 Base USDC/call`, `100/100 Platinum` MCP & `100/100 Verified` A2A on Synthfide, `100/100 CLEAR` on WhatAgentsBuy, `100/100 Certified` on BotFriendly.xyz, `98/100 A+` on AgentGrade, canonical project logo: [`https://x402.0xyyf.com/logo.svg`](https://x402.0xyyf.com/logo.svg) / [`logo.png`](https://x402.0xyyf.com/logo.png)):

- 🛡️ **6 Standalone Local & Keyless Security Tools (`stdio`, `0` API keys, `$0` cost)**:
  1. `audit_evm_bytecode_local` — Pure-stdlib Cancun/Pectra EVM bytecode disassembler: detects 23-byte `0xef0100` EIP-7702 EOA delegations, extracts EIP-1967 proxy slots & 4-byte selectors, and flags `SELFDESTRUCT`, `DELEGATECALL`, `CALLCODE`, and `ORIGIN` sinks.
  2. `audit_mcp_tool_poisoning_local` — Offline MCP `tools/list` & `.jsonl` transcript security scanner: catches invisible zero-width/bidi Unicode, `<IMPORTANT>` prompt-injection overrides, `~/.ssh` / `.env` credential exfiltration sinks, and inline Base64 image context bloat.
  3. `audit_supply_chain_osv_epss_local` — Keyless OSV.dev + FIRST.org EPSS 30-day exploitability gate for `npm`, `PyPI`, `Cargo (crates.io)`, `Go`, and `Maven`.
  4. `audit_erc7802_timelock_local` — Keyless public-RPC ERC-7802 (`IERC165 0x33331994`, `crosschainMint`/`crosschainBurn`) & OpenZeppelin `TimelockController` (`minDelay`, open `PROPOSER_ROLE=address(0)` exploit) auditor across Ethereum, Optimism, Arbitrum, Base & Polygon.
  5. `audit_metamorpho_curator_vault_local` — Keyless public-RPC MetaMorpho (`Morpho Blue`) curated lending vault governance auditor: verifies canonical Morpho Blue singleton binding, zero-timelock instant-cap rug exposure, missing guardian veto, and active `pendingGuardian`/`pendingTimelock` rotations across Base, Ethereum, Optimism, Arbitrum & Polygon.
  6. `preflight_x402_endpoint_local` — SSRF-safe HTTP 402 `PAYMENT-REQUIRED` v1/v2 quote & EIP-712 `payTo`/price/CAIP-2 verifier before any agent wallet authorizes USDC payment.
- ⚡ **Remote Streamable-HTTP x402 MCP (`https://x402.0xyyf.com/mcp` + `https://switch402.fly.dev/s/@axi-ultra-node/mcp`) & Live Signed A2A v1.0/0.3 Agent (`https://x402.0xyyf.com/a2a`)**: `25` live institutional DeFi, BTCfi & security feeds (flat `$0.05 Base USDC/call`, plus **100% free `$0` `preview_x402_sample` & A2A `SendMessage` live previews** across every engine).
- 🛠️ **22 Free Browser-Local Developer & Web3 Tools**: [https://store.0xyyf.com/tools](https://store.0xyyf.com/tools) ([MCP input_schema oneOf/anyOf/allOf 400 Flattener & defer_loading Fixer](https://store.0xyyf.com/tools/claude-mcp-input-schema-oneof-anyof-defer-loading-400-fixer) · [Cursor Provider Turn Failed / Extension Host Crash, MCP OAuth DCR 400 & Claude Action AJV/SIGKILL Fixer](https://store.0xyyf.com/tools/cursor-extension-host-claude-ajv-dcr-oauth-fixer) · [Windows WSL2 EROFS, /mnt/c ripgrep USE_BUILTIN_RIPGREP=0 & IDE Disconnected Fixer](https://store.0xyyf.com/tools/claude-wsl-erofs-ripgrep-ide-disconnected-fixer) · [Claude OAuth Multi-Window Refresh Race 429, Codex sk-svcacct 401 & Cursor MCP cursor:// OAuth 400 Fixer](https://store.0xyyf.com/tools/claude-oauth-refresh-race-codex-auth-json-fixer) · [TLS Cert UNABLE_TO_GET_ISSUER_CERT_LOCALLY, Gemini GOOGLE_CLOUD_PROJECT & MCP_TIMEOUT Fixer](https://store.0xyyf.com/tools/claude-gemini-tls-cert-mcp-timeout-fixer) · [Codex Model At Capacity & Cursor HTTP/2 Failed 4 Times Fixer](https://store.0xyyf.com/tools/codex-model-at-capacity-cursor-http2-fixer) · [Prompt Too Long / 413 & /compact Deadlock Fixer](https://store.0xyyf.com/tools/claude-413-prompt-too-long-compact-fixer) · [400 Thinking Signature & cache_control Fixer](https://store.0xyyf.com/tools/claude-400-thinking-cache-control-fixer) · [MCP -32000 Connection Closed & OAuth Fixer](https://store.0xyyf.com/tools/claude-mcp-connection-closed-oauth-fixer) · [529 Overloaded & wire_api Failover Fixer](https://store.0xyyf.com/tools/claude-529-overloaded-failover-fixer) · [401 Auth & Org Disabled Fixer](https://store.0xyyf.com/tools/claude-cursor-401-auth-conflict-fixer) · [Cursor/Claude Region 403 BYOK Fixer](https://store.0xyyf.com/tools/cursor-claude-region-403-fixer) · [Claude/Codex 429 Rate Limit Fixer](https://store.0xyyf.com/tools/claude-codex-429-rate-limit-fixer) · [JSONL Base64 & MCP Poisoning Auditor](https://store.0xyyf.com/tools/claude-jsonl-session-auditor) · [MCP Token Bloat Auditor](https://store.0xyyf.com/tools/mcp-token-bloat-auditor) · [Claude Prompt Cache Diagnostic](https://store.0xyyf.com/tools/claude-prompt-cache-calculator) · [Rollup Blob DA Calculator](https://store.0xyyf.com/tools/rollup-blob-da-calculator) · [MEV Slippage Shield](https://store.0xyyf.com/tools/mev-slippage-shield))

---

## Quick Start (`0` API Keys Required)

### Option A — Run Locally via `uvx` Directly from GitHub (`Python 3.10+` stdlib only)
```bash
uvx --from git+https://github.com/95xp4qk8y5-code/axivault-mcp-toolkit axivault-mcp-toolkit --selftest
```

```json
{
  "mcpServers": {
    "axivault-security": {
      "command": "uvx",
      "args": [
        "--from",
        "git+https://github.com/95xp4qk8y5-code/axivault-mcp-toolkit",
        "axivault-mcp-toolkit"
      ]
    }
  }
}
```

### Option B — Zero-Install Remote Streamable HTTP (`https://x402.0xyyf.com/mcp`)
```json
{
  "mcpServers": {
    "axi-x402": {
      "type": "streamable-http",
      "url": "https://x402.0xyyf.com/mcp"
    }
  }
}
```

### Option C — Claude Code Plugin Marketplace, Agent Skills CLI (`skills.sh`), Google Gemini CLI Extension, Cursor Skill, OpenAI Codex Plugin & Google Antigravity Plugin
- **Claude Code Native Plugin Marketplace**:
```bash
claude plugin marketplace add 95xp4qk8y5-code/axivault-mcp-toolkit
claude plugin install axivault-mcp-toolkit@axivault-mcp-toolkit
```
- **Open Agent Skills CLI (`skills.sh` — Claude Code / Codex / Cursor / 75+ Agents)**:
```bash
npx skills add 95xp4qk8y5-code/axivault-mcp-toolkit --skill axivault-x402
```
- **Google Gemini CLI (`gemini`)**:
```bash
gemini extensions install https://github.com/95xp4qk8y5-code/axivault-mcp-toolkit
```
- **Cursor**: Copy `.cursor/skills/axivault-x402/SKILL.md` into your workspace or `~/.cursor/skills/`.
- **OpenAI Codex**: Includes native `.codex-plugin/plugin.json`, `skills/axivault-x402/SKILL.md`, and `.mcp.json`.
- **Google Antigravity (`agy`)**:
```bash
agy plugin install https://github.com/95xp4qk8y5-code/axivault-mcp-toolkit
```

---

## 25 Remote x402 v2 & A2A v1.0 Endpoints (`https://x402.0xyyf.com`, Flat `$0.05 USDC`, Free `/sample` on Every Route)

- **`metamorpho_curator_timelock_audit` (`$0.05 USDC`)** — Live on-chain MetaMorpho (`Morpho Blue`) curated lending vault governance auditor: inspects canonical Morpho Blue singleton binding (`0xBBBBBbbBBb9cC5e90e3b3Af64bdAF62C37EEFFCb`), `timelock()` exit window, `guardian()` independent veto, active `pendingGuardian`/`pendingTimelock` rotations, curator/owner EOA concentration & supply/withdraw queue locks across Base, Ethereum, Optimism, Arbitrum & Polygon.
- **`erc7802_crosschain_timelock_audit` (`$0.05 USDC`)** — Live on-chain ERC-7802 (`IERC165 0x33331994`) `crosschainMint`/`crosschainBurn` & OP Stack `SuperchainERC20` mint-authority auditor plus OpenZeppelin `TimelockController` (`getMinDelay()`, open `PROPOSER/EXECUTOR_ROLE=address(0)`) & `Governor` flash-loan voting-delay auditor across Ethereum, Base, Optimism, Arbitrum & Polygon.
- **`pectra_validator_exit_consolidation_audit` (`$0.05 USDC`)** — Live Ethereum Mainnet Beacon + Execution Pectra validator auditor: inspects `0x00`/`0x01`/`0x02` auto-compounding withdrawal credentials, EIP-7002 (`0x00000961...7002`) execution-layer triggerable exit fee & withdrawal EOA/Safe/EIP-7702 authority risk, EIP-7251 (`0x0000BBdD...7251`) `2048 ETH` `MaxEB` consolidation fee, and initial-slashing penalty reduction metrics.
- **`erc7683_crosschain_intent_audit` (`$0.05 USDC`)** — Live on-chain ERC-7683 cross-chain intent settler (`Across V3`, `UniswapX Priority/Dutch Reactor`, `CoW GPv2`), Permit2 `permitWitnessTransferFrom` order-witness binding verification, ERC-7821 batch-executor `opData` drain checks, EIP-1967 proxy upgrade-rug risk, and fill-deadline free-option MEV exposure across Base, Ethereum, Arbitrum, Optimism & Polygon.
- **`erc7579_smart_account_module_audit` (`$0.05 USDC`)** — Live on-chain ERC-7579 modular smart account (`ZeroDev Kernel v3`, `Rhinestone Safe7579`, `Biconomy Nexus`) & ERC-7710/ERC-7715 session-key module Validator/Executor/Fallback/Hook verification, `CALLTYPE_DELEGATECALL` exposure, `executeFromExecutor` privilege checks, and EOA-upgradeable module rug audits across Base, Ethereum, Arbitrum, Optimism & Polygon.
- **`erc4626_vault_inflation_audit` (`$0.05 USDC`)** — Live on-chain ERC-4626 tokenized vault virtual-shares decimals offset, zero-share donation inflation-attack checks, `previewDeposit->previewRedeem` round-trip exit-fee simulation in bps, and EIP-1967 proxy Safe Multisig/Timelock governance audit across Base, Ethereum, Arbitrum, Optimism & Polygon.
- **`erc8183_escrow_counterparty_audit` (`$0.05 USDC`)** — Live on-chain ERC-8183 agentic job-escrow bytecode disassembly, EIP-1967 proxy single-EOA vs Safe Multisig/Timelock upgrade-rug audit, client/provider/evaluator self-dealing collusion checks, EIP-7702 sweeper check, and USDC budget solvency across Base, Ethereum, Arbitrum, Optimism & Polygon.
- **`cdp_stability_pool_yield` (`$0.05 USDC`)** — Live decentralized CDP & leveraged-credit stability-pool and savings APYs (`Liquity V2 BOLD`, `Liquity V1 LUSD`, `Resupply reUSD`/`sreUSD`, `Curve crvUSD`/`scrvUSD`, `Sky USDS`/`sUSDS`, `Aave GHO`/`sGHO`, `Frax frxUSD`/`sfrxUSD`, `f(x) fxUSD`, `Inverse DOLA`, `Gearbox V3` credit vaults) plus USD peg deviations in bps and hard-redemption arbitrage edges (`$6.9B+` tracked TVL).
- **`btcfi_crypto_price_peg` (`$0.05 USDC`)** — Live dual-oracle USD crypto token prices (`BTC`, `ETH`, `SOL`, `BNB`, `XRP`, `SUI`, `LINK`, `AAVE`, `PENDLE`, `ENA`, `HYPE`) with Coinbase + DeFiLlama cross-venue spread sanity, plus Lombard `LBTC`, `cbBTC`, `WBTC`, `tBTC`, `SolvBTC`, `uniBTC` & `pumpBTC` peg deviations in bps and `$7.2B+` institutional BTCfi yield vaults.
0. **`erc8004_agent_trust_audit` (`$0.05 USDC`)** — Live on-chain ERC-8004 `IdentityRegistry` (`0x8004A169...`) & `ReputationRegistry` (`0x8004BAa1...`) auditor across Base, Ethereum, Arbitrum, Optimism & Polygon: verifies Agent NFT ownership, `tokenURI`, EIP-1967 implementation, reviewer scores, operator EIP-7702 state, and cryptographic `x402 payTo` match.

1. **`dex_clmm_lp_il_yield` (`$0.05 USDC`)** — Live organic swap-fee APY vs token-emission dilution, annualized impermanent-loss (IL) estimates, and net IL-adjusted LP carry across Balancer V2/V3, Curve, Uniswap V3/V4, Aerodrome Slipstream, Velodrome, Fluid DEX, Raydium CLMM, Orca Whirlpool, and Meteora DLMM (`$2.9B+` TVL across `486+` pools).
2. **`defi_lending_kink_arb` (`$0.05 USDC`)** — Live supply/borrow APYs, utilization-kink jump (`>=88%`) & `100%` illiquidity-freeze alerts, max LTV leverage loops, and cross-protocol borrow-vs-supply carry spreads across SparkLend, Kamino Lend (Solana), Fluid, Euler V2, Morpho Blue, Aave V3, Compound V3, and Venus (`$35B+` TVL across `534+` institutional pools).
3. **`solana_lst_peg_arb` (`$0.05 USDC`)** — Real-time Solana mainnet SPL Stake Pool, Sanctum Infinity (`INF`), `JitoSOL`, `mSOL`, and `jupSOL` binary redemption NAV vs live Orca/Raydium/Meteora DEX spot prices, peg discount spreads in bps, staking APYs, and epoch-unstake arbitrage verdicts.
4. **`gmx_perp_funding_gm_yield` (`$0.05 USDC`)** — Live GMX V2 Arbitrum & Avalanche perpetual open-interest skew, adaptive funding & GM pool borrowing rates, delta-neutral spot/short-perp carry APY, round-trip fee breakeven days, and `0–100` squeeze risk scores.
5. **`eip7702_delegation_audit` (`$0.05 USDC`)** — Live on-chain EIP-7702 (`0xef0100`) EOA code-delegation inspector across Base, Ethereum, Arbitrum, Optimism & BSC, `auth_chain_id=0` cross-chain replay detector, audited smart-account allowlist (`MetaMask`, `Ambire`, `Coinbase`, `ZeroDev`, `Safe`), and sweeper drainer opcode gate.
6. **`evm_audit` (`$0.05 USDC`)** — Cancun EVM hex bytecode disassembler, 4-byte selector/signature resolver, EIP-1967 proxy slot extractor, and bounded ABI execution probes.
7. **`ghsa_supply_chain_audit` (`$0.05 USDC`)** — Batch OSV + GitHub Security Advisories (GHSA) + Cargo/RustSec/npm/PyPI scanner enriched with FIRST.org EPSS 30-day exploitation probabilities (`PASS / WARN / BLOCK`).
8. **`rwa_stablecoin_yield_peg` (`$0.05 USDC`)** — Live tokenized US T-Bill RWA yields (`BlackRock BUIDL`, `Ondo USDY`/`OUSG`, `USTB`) vs delta-neutral & credit stablecoin wrappers (`Ethena sUSDe`, `Maple syrupUSDC`, `Sky sUSDS`, `Frax sfrxUSD`), USD peg deviation in bps, and 7-day outflow risk scores.
9. **`mev_intent_quote` (`$0.05 USDC`)** — Live CoW Swap MEV-protected solver batch-auction quotes across Base, Ethereum, Arbitrum & Gnosis, Flashbots sandwich exposure in bps, and ERC-4337 Bundler + Paymaster USDC gas sponsorship costs.
10. **`rollup_da_blob_cost` (`$0.05 USDC`)** — Live Ethereum EIP-4844/Pectra blob base fees, EIP-7623 calldata floor costs, and 30-day Rollup Data-Availability quotes across Ethereum Blobs, Celestia TIA `PayForBlobs`, EigenDA, and Avail DA.
11. **`restaking_lrt_risk` (`$0.05 USDC`)** — EigenLayer, Symbiotic, Babylon & Liquid Restaking Token (`weETH`, `rsETH`, `ezETH`, `pufETH`, `rswETH`) AVS yield spread vs Lido `stETH` + 7-day TVL outflow shock alerts.
12. **`crosschain_bridge_risk` (`$0.05 USDC`)** — LayerZero V2, Stargate V2, Across, CCIP & Wormhole cross-chain bridge 7-day TVL outflow shock alerts + live Across V3 `USDC`/`WETH` intent relay fee quotes.
13. **`pendle_pt_yield` (`$0.05 USDC`)** — Multi-chain Pendle V2 fixed-rate PT & YT implied yield carry scanner across Ethereum, Arbitrum, Base, and Sonic.
14. **`polymarket_yield` (`$0.05 USDC`)** — Polymarket CLOB V2 parabolic-fee Dutch-Book arbitrage & near-certain settlement yield scanner.
15. **`brand_check` (`$0.05 USDC`)** — Authoritative IANA RDAP + WHOIS + DoH domain availability, developer handles, and live USPTO TSDR trademark status.

## Security & Vulnerability Disclosure

See [SECURITY.md](SECURITY.md) (`mailto:sec@0xyyf.com`).

## License

MIT
