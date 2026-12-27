---
name: token-check
description: >-
  Checks whether a token is safe to buy before a trade: can it be sold (honeypot), buy / sell / transfer tax, owner powers
  (mint, blacklist, pause, upgradeable proxy), unverified source, top-10 holder share, the creator's other tokens, wash
  trading and impostor tickers. One verdict (ok, caution, avoid) with every check and its source. Covers Monad, Robinhood
  Chain, Arc, Avalanche, Base, BNB Chain, Arbitrum, Ethereum and Solana. Use when the user asks "is this token safe",
  "is it a scam / honeypot / rug", "what is the tax", or before helping them buy an unknown token. Not for wallets,
  contracts that are not tokens, or price predictions. Never signs or moves funds.
license: MIT
compatibility: Needs python3 and HTTPS to api.getchord.xyz. Set CHORD_API_KEY (free at chordsi.xyz/me).
metadata:
  author: Chord (getchord.xyz)
  homepage: https://chordsi.xyz/s/token-check
  version: "1.2.0"
---

# Token Check

Chord's safety report for one token. It runs its own buy-and-sell simulation where it can, reads the contract, and
merges what GoPlus, the chain's explorer and Chord's own trade tape say. Every check says where its answer came from.

## Run it

```bash
python3 scripts/token_check.py CHAIN TOKEN
```

- `CHAIN`: monad, robinhood, arc, avalanche, base, bnb, arbitrum, ethereum or solana.
- `TOKEN`: a contract address (best) or a listed symbol. On Solana, the mint address, exactly as written (case matters).

Example: `python3 scripts/token_check.py monad 0x754704bc059f8c67012fed69bc8a327a5aafb603`

## Read the answer

- `verdict`: `ok`, `caution` or `avoid`. `score` is 0 to 100.
- `failed` / `warnings`: the checks that did not pass, each with the source that said so. Say these first.
- `unknown`: checks no source could answer. Unknown is not a pass: say so when it matters (an unknown sell tax on a new token).
- `facts`: taxes in percent, holders, top-10 share, owner, whether the owner renounced, proxy, the simulation result.

## How to answer the user

1. Lead with the verdict in plain words, then the two or three reasons that decide it.
2. Quote taxes and the top-10 share as numbers. Name the source of a failed check.
3. If the verdict is `avoid`, say so plainly; do not soften it. If it is `caution`, say what to watch.
4. Never say a token is safe to hold or will go up. This is a check of the contract and its trading, not advice.

## Cost

10,000 calls a month are free; then $0.0003 a check from your ChordSI credit. If the script exits with code 4, show the
person the message: their credit is empty or a limit was reached, and chordsi.xyz/me is where they top up.
