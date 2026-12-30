---
name: quorumproof-verify
description: Run offline SHA-256/Ed25519 release evidence verification, .NET vs SQL Server banker's rounding tie-outs, or connect to QuorumProof's free zero-auth deterministic MCP server (https://quorumproof.com/mcp).
---

# QuorumProof Verify Skill

Deterministic, zero-LLM software release and data verification.

## Capabilities
1. **Offline Evidence Verification (`quorumproof-verify` CLI):** Verify air-gapped SHA-256 hash chains and `MANIFEST.sha256` files using Python 3.10+ stdlib (optional `cryptography` extra for detached Ed25519 signatures).
2. **Batch Rounding Parity:** Catch silent half-cent drift between C# `Decimal.Round(MidpointRounding.ToEven)` and SQL Server `ROUND` across single invoices or batch CSV/JSON exports.
3. **Free Read-Only MCP Server (`https://quorumproof.com/mcp`):** Zero-auth Streamable HTTP MCP (`com.quorumproof/quorumproof-mcp`) exposing 8 live deterministic tools (DNS/DMARC/SPF/DNSSEC/CAA/MTA-STS audits, rounding drift checks, and AWS RDS/SQL Server Extended Support calculators).

## Quick Commands
```bash
quorumproof-verify rounding --amount 1110.00 --rate 5.75 --rate-unit percent
quorumproof-verify manifest verify . --manifest ./MANIFEST.sha256
```

Docs: https://quorumproof.com/docs/
