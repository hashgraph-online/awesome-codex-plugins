# Security Policy

## Reporting a Vulnerability

Please report security issues affecting `giftanalyzer.com`, `https://giftanalyzer.com/mcp`, or the USDC payment endpoints to **hello@giftanalyzer.com**.

## Payments and privacy

Stripe hosts card checkout. Keep checkout IDs, keys and signatures private. A direct USDC receipt requires a signature from the sending wallet. Each payment covers one call within 30 days. Automatic x402 settlement is unavailable.

The payment ledger records transaction references, products and usage counts but excludes gift briefs.
